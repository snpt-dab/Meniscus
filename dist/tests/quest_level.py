"""A quest's level in an NPC's list (Dialogs.lua, "A quest's level in a list").

Asked for on 0.1.851 with a screenshot of a list whose one quest had no level
chip: "can we add quest level to the initial quest view?"

The chip was there already, fed by what the list says and else by what the
game knows of the quest itself; that quest had neither. Now the game is asked
to load the quest, and the chip is filled in on the card still showing when
the game says it has. Run here: the block itself against a stand-in for the
game's quest calls and for a card.

    PYTHONPATH=<folder with lupa> python dist/tests/quest_level.py [-v] [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
SRC = io.open(os.path.join(ADDON, 'Dialogs.lua'), encoding='utf-8').read()
A, B = "-- ── A quest's level in a list", "-- ── end of a quest's level in a list"
BLOCK = SRC[SRC.index(A):SRC.index(B)] if A in SRC and B in SRC else None

n, fails = [0], []


def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' (' + str(extra) + ')') if extra != '' and not ok else ''))


if BLOCK is None:
    check('the block is there', False)
    print('%d checks, %d failed' % (n[0], len(fails)))
    sys.exit(1)

HEAD = r'''
SECRET = {}
function secret(v) return v == SECRET end
function call(f, ...)
  if type(f) ~= "function" then return end
  local ok, a, b, c, d, e = pcall(f, ...)
  if ok then return a, b, c, d, e end
end
function diffColor(l) return 1, 0.8, 0.1 end
D, MinimalUIDB = {}, {}
LEVELS, ASKS, REFUSE = {}, {}, false
C_QuestLog = {
  GetQuestDifficultyLevel = function(id) return LEVELS[id] or 0 end,
  RequestLoadQuestByID = function(id)
    if REFUSE then error("no") end
    ASKS[#ASKS + 1] = id
  end,
}
function card()
  local c = { shown = true, chip = {}, chipText = {}, title = { points = {} } }
  function c.chipPaint(r, g, b, a) c.paint = { r, g, b, a } end
  function c.chipText:SetTextColor(r, g, b) self.color = { r, g, b } end
  function c.chipText:SetText(t) self.text = t end
  function c.chip:SetShown(s) self.shown = s and true or false end
  function c.title:ClearAllPoints() self.points = {} end
  function c.title:SetPoint(p, rel, rp, x, y) self.points[p] = { rel = rel, rp = rp, x = x } end
  function c:IsShown() return self.shown end
  return c
end
function notes(k) return (MinimalUIDB.questlvl or {})[k] or 0 end
'''


def game():
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(HEAD)
    lua.execute(BLOCK + '\nQL_ = QL')
    return lua


# 1. What the list says, then what the game knows of the quest.
lua = game()
check('1a the list has the level: that one', lua.eval('QL_.Of({ questLevel = 12, questID = 7 })') == 12)
check('1b nothing was asked of the game for it', lua.eval('#ASKS') == 0 and lua.eval('notes("in the list")') == 1)
lua.execute('LEVELS[8] = 14')
check('1c none in the list, the quest itself known: that level', lua.eval('QL_.Of({ questLevel = 0, questID = 8 })') == 14
      and lua.eval('#ASKS') == 0 and lua.eval('notes("not in the list, known of the quest itself")') == 1)
for said in ('0', '-1', 'nil', 'SECRET', '"12"'):
    lua = game()
    check('1d the list says %s and the game knows no level: none, and the game is asked for the quest' % said,
          lua.eval('QL_.Of({ questLevel = %s, questID = 9 })' % said) is None and lua.eval('#ASKS') == 1 and lua.eval('ASKS[1]') == 9
          and lua.eval('notes("neither: the game was asked for the quest")') == 1)
lua = game()
lua.execute('for i = 1, 5 do QL_.Of({ questLevel = 0, questID = 9 }) end')
check('1e asked once while the answer is awaited, however often the list is drawn', lua.eval('#ASKS') == 1)
lua = game()
lua.execute('LEVELS[9] = SECRET')
check('1f a hidden level of the quest itself counts as none', lua.eval('QL_.Of({ questLevel = 0, questID = 9 })') is None and lua.eval('#ASKS') == 1)

# 2. The answer arrives.
lua = game()
lua.execute('C = card() C.questID = 9 QL_.cards[9] = C QL_.Chip(C, QL_.Of({ questLevel = 0, questID = 9 }), nil)')
check('2a no level yet: the chip is unseen and the title starts at the card\'s edge',
      lua.eval('C.chip.shown') is False and lua.eval('C.chipText.text') == '' and lua.eval('C.title.points.LEFT.rel == C and C.title.points.LEFT.x == 14'))
lua.execute('LEVELS[9] = 16 QL_.Arrived(9, true)')
check('2b the game has loaded it: the chip shows the level', lua.eval('C.chip.shown') is True and lua.eval('C.chipText.text') == 16)
check('2c and the title makes room for it', lua.eval('C.title.points.LEFT.rel == C.chip and C.title.points.RIGHT ~= nil'))
check('2d on record', lua.eval('notes("after the asking: the level came")') == 1)
lua.execute('C.chipText.text = "x" QL_.Arrived(9, true)')
check('2e a second word about the same quest does nothing', lua.eval('C.chipText.text') == 'x' and lua.eval('notes("after the asking: the level came")') == 1)
check('2f after the answer the list knows the level without asking', lua.eval('QL_.Of({ questLevel = 0, questID = 9 })') == 16 and lua.eval('#ASKS') == 1)

lua = game()
lua.execute('C = card() C.questID = 9 QL_.cards[9] = C QL_.Chip(C, QL_.Of({ questID = 9 }), nil) QL_.Arrived(9, true)')
check('2g loaded and still no level: nothing shown, on record', lua.eval('C.chip.shown') is False and lua.eval('notes("after the asking: still no level")') == 1)
lua.execute('QL_.Of({ questID = 9 })')
check('2h and the game may be asked again at the next drawing', lua.eval('#ASKS') == 2)

lua = game()
lua.execute('C = card() C.questID = 9 QL_.cards[9] = C QL_.Chip(C, QL_.Of({ questID = 9 }), nil) LEVELS[9] = 16 QL_.Arrived(9, false)')
check('2i the game says it could not load it: nothing shown, on record', lua.eval('C.chip.shown') is False and lua.eval('notes("after the asking: the game could not load the quest")') == 1)

lua = game()
lua.execute('C = card() C.questID = 9 QL_.cards[9] = C QL_.Of({ questID = 9 }) C.questID = 10 QL_.Chip(C, nil, nil) LEVELS[9] = 16 QL_.Arrived(9, true)')
check('2j the card has gone to another quest meanwhile: left alone', lua.eval('C.chip.shown') is False)
lua = game()
lua.execute('C = card() C.questID = 9 QL_.cards[9] = C QL_.Of({ questID = 9 }) QL_.Chip(C, nil, nil) C.shown = false LEVELS[9] = 16 QL_.Arrived(9, true)')
check('2k the card is put away meanwhile: left alone', lua.eval('C.chip.shown') is False)
lua = game()
lua.execute('C = card() C.questID = 9 QL_.cards[9] = C QL_.Chip(C, nil, nil) LEVELS[9] = 16 QL_.Arrived(9, true)')
check('2l a quest nobody asked for: nothing done, nothing noted', lua.eval('C.chip.shown') is False and lua.eval('MinimalUIDB.questlvl') is None)
lua = game()
check('2m a word with no quest number: no error', lua.eval('pcall(QL_.Arrived, nil, true)') and lua.eval('pcall(QL_.Arrived, SECRET, true)') and lua.eval('pcall(QL_.Arrived, "9", true)'))
lua = game()
lua.execute('C = card() C.questID = 9 C.trivial = true QL_.cards[9] = C QL_.Of({ questID = 9 }) LEVELS[9] = 16 QL_.Arrived(9, true)')
check('2n a trivial quest keeps its grey when the level arrives', [round(v, 2) for v in lua.eval('C.chipText.color').values()] == [0.6, 0.6, 0.62])

# 3. What can't be done.
lua = game()
lua.execute('C_QuestLog.RequestLoadQuestByID = nil')
check('3a a game with no way to ask: none, on record, no error', lua.eval('QL_.Of({ questLevel = 0, questID = 9 })') is None and lua.eval('notes("neither, and no way to ask for the quest")') == 1)
lua = game()
lua.execute('REFUSE = true')
check('3b the asking refused: none, on record', lua.eval('QL_.Of({ questID = 9 })') is None and lua.eval('notes("neither: asking for the quest was refused")') == 1)
lua.execute('REFUSE = false QL_.Of({ questID = 9 })')
check('3c and asked again the next time', lua.eval('#ASKS') == 1)
for qid in ('nil', '0', 'SECRET', '"9"'):
    lua = game()
    check('3d a quest whose number is %s: none, nothing asked, on record' % qid, lua.eval('QL_.Of({ questLevel = 0, questID = %s })' % qid) is None
          and lua.eval('#ASKS') == 0 and lua.eval('notes("neither, and the quest has no number")') == 1)
lua = game()
lua.execute('C_QuestLog = nil')
check('3e no quest calls at all: none, no error', lua.eval('QL_.Of({ questLevel = 0, questID = 9 })') is None and lua.eval('QL_.Of({ questLevel = 5, questID = 9 })') == 5)
lua = game()
lua.execute('MinimalUIDB = nil')
check('3f before the saved table is there: no error', lua.eval('QL_.Of({ questLevel = 0, questID = 9 })') is None and lua.eval('#ASKS') == 1)

# 4. The pages use it.
check('4a an NPC\'s list hands each card its quest', SRC.count('q.isTrivial, q.questID)') == 2)
check('4b a card remembers its quest, and none when it has none', 'c.questID, c.trivial = isQuest(id) and id or nil, trivial' in SRC and 'if c.questID then QL.cards[c.questID] = c end' in SRC)
check('4c the other kind of list too, by the game\'s own numbers for its quests',
      'local _, _, _, _, id = call(_G.GetAvailableQuestInfo, i)' in SRC and 'local id = call(_G.GetActiveQuestID, i)' in SRC
      and SRC.count('lvl = questLevel({ questLevel = lvl, questID = id })') == 2)
check('4d the game\'s word that a quest is loaded is listened for, on a frame of its own',
      'pcall(ql.RegisterEvent, ql, "QUEST_DATA_LOAD_RESULT")' in SRC and 'ql:SetScript("OnEvent", function(_, _, id, ok) pcall(QL.Arrived, id, ok) end)' in SRC)
check('4e the lists go by this block', 'local questLevel = QL.Of' in SRC)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
