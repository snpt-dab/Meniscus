"""The emblems on the comparison card's gain and loss lines, tried outside the game.

The part of Tooltip.lua that marks those lines (deltaMark, markDeltaLine,
markStats) is run against a stand-in tooltip, through the order of events
written down in game in the auction house (records of 0.1.790 and 0.1.791):

  * the card is cleared and its item lines written; our look made at that
    moment (the item post-call) sees no gains or losses yet;
  * the game writes "If you replace this item..." and each gain or loss
    with GameTooltip_AddHighlightLine, which we follow line by line;
  * the game's refill ends and we look again, the card whole;
  * the card is then cleared and filled once more by a road none of our
    hooks see, with the same words: only the mid-fill look runs;
  * a frame is drawn; one frame later the late looks run.

A tooltip line is as wide as its card (seen 0.1.792), so its right end says
nothing about where its words end: GetStringWidth does.

    PYTHONPATH=<folder with lupa> python dist/tests/compare_marks.py [-v]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Tooltip.lua'), encoding='utf-8').read()
A = SRC.index('local function deltaMark(')
B = SRC.index('-- (0.1.722, redone 0.1.723)')
CHUNK = SRC[A:B]

HEAD = r'''
ITEM_DELTA_DESCRIPTION = "If you replace this item, the following stat changes will occur:"
SECRET = {}
function issecretvalue(v) return v == SECRET end
TT = { db = {} }
ns = {}
local MARK = { armor = "shield", strength = "arm", agility = "bolt", spirit = "star", stamina = "heart" }
function ns.StatMarkParts(name)
  local m = MARK[name:lower()]
  if m then return "micro_" .. m, 0.5, 0.6, 0.7 end
end
function ns.StatMarkByName(name) local m = MARK[name:lower()] return m and ("|T" .. m .. "|t") end
CARD_W = 400
local function plainOf(s) return (s:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")) end
local T = {}
T.__index = T
function T:SetSize() end
function T:ClearAllPoints() self.point = nil end
function T:SetPoint(p, rel, rp, x, y) self.point = { p, rel, rp, x, y } end
function T:SetTexture(f) self.file = f end
function T:SetVertexColor() end
function T:Show() self.shown = true end
function T:Hide() self.shown = false end
function T:IsShown() return self.shown end
local F = {}
F.__index = F
function F:GetText() return self.text end
function F:SetText(s) self.text = s; WROTE = (WROTE or 0) + 1 end
function F:GetStringWidth() if self.w0 then return self.w0 end return #plainOf(self.text or "") * 7 end
function newTip(name)
  local tip = { name = name, n = 0, made = 0 }
  function tip:GetName() return self.name end
  function tip:NumLines() return self.n end
  function tip:CreateTexture() self.made = self.made + 1 return setmetatable({ shown = true }, T) end
  function tip:line(i)
    local k = self.name .. "TextLeft" .. i
    if not _G[k] then _G[k] = setmetatable({ i = i }, F) end
    return _G[k]
  end
  function tip:clear() self.n = 0 end
  function tip:add(text)
    self.n = self.n + 1
    self:line(self.n).text = text
  end
  return tip
end
-- where an emblem stands: the line it hangs on and how far from that line's left
function where(tip)
  local out = {}
  for i, t in pairs(tip.__menMarks or {}) do
    if t.shown then out[#out + 1] = string.format("%02d:%s@%d", t.point[2].i, t.file, t.point[4]) end
  end
  table.sort(out)
  return table.concat(out, " ")
end
function anchors(tip)
  for _, t in pairs(tip.__menMarks or {}) do
    if t.shown and not (t.point[1] == "LEFT" and t.point[3] == "LEFT") then return false end
  end
  return true
end
'''

lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute(HEAD)
lua.execute('function load_chunk()\n' + CHUNK + '\ndeltaMark_, markDeltaLine_, markStats_ = deltaMark, markDeltaLine, markStats\nend\nload_chunk()')
G = lua.globals()
fails, n = [], [0]


def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' (' + str(extra) + ')') if extra and not ok else ''))


lua.execute(r'''
card = newTip("ShoppingTooltip1")
ITEM = { "Brass-studded Bracers", "Soulbound", "Wrist", "45 Armor", "Durability 20 / 20", "Sell Price: 44" }
-- the game's own refill, as its Lua does it: item lines, our mid-fill look,
-- then the gains and losses, each followed by our line hook
function gameFill(deltas)
  card:clear()
  for _, s in ipairs(ITEM) do card:add(s) end
  markStats_(card)                       -- (the item post-call, mid-fill)
  if #deltas > 0 then
    card:add(" ")
    card:add(ITEM_DELTA_DESCRIPTION)
    for _, s in ipairs(deltas) do card:add(s); markDeltaLine_(card, s) end
  end
  markStats_(card, true)                 -- (the refill has ended: the card is whole)
end
-- the fill none of our hooks see: same words, only the mid-fill look runs
function blindFill(deltas)
  card:clear()
  for _, s in ipairs(ITEM) do card:add(s) end
  markStats_(card)
  if #deltas > 0 then
    card:add(" ")
    card:add(ITEM_DELTA_DESCRIPTION)
    for _, s in ipairs(deltas) do card:add(s) end
  end
end
function late() markStats_(card, true) end
TWO = { "|cff00ff00+18|r Armor", "|cff00ff00+2|r Strength" }
''')
W = lua.eval('where(card)')

# 1. One refresh in the auction house, as recorded.
lua.execute('WROTE = 0 gameFill(TWO)')
W = lua.eval('where(card)')
check('after the game\'s refill: an emblem on each gain line', W == '09:micro_shield@68 10:micro_arm@82', W)
check('they stand after the WORDS (by their width), not at the line\'s end', lua.eval('anchors(card)') is True)
check('the game\'s words are never rewritten', G.WROTE == 0, G.WROTE)
lua.execute('blindFill(TWO)')
check('after the fill we can\'t see, at the drawn frame: still up, same places', lua.eval('where(card)') == W, lua.eval('where(card)'))
lua.execute('late()')
check('after the late look: still up, same places', lua.eval('where(card)') == W, lua.eval('where(card)'))

# 2. Five more refreshes: never down at a drawn frame, no new pictures made.
made = G.card.made
ok = True
for _ in range(5):
    lua.execute('gameFill(TWO)')
    ok = ok and lua.eval('where(card)') == W
    lua.execute('blindFill(TWO)')
    ok = ok and lua.eval('where(card)') == W
    lua.execute('late()')
    ok = ok and lua.eval('where(card)') == W
check('five refreshes: up at every step', ok)
check('five refreshes: the same two pictures reused', G.card.made == made == 2, G.card.made)

# 3. Another item under the mouse: one loss only.
lua.execute('gameFill({ "|cffff2020-3|r Agility" })')
check('another item: its one emblem, the old second one gone at once', lua.eval('where(card)') == '09:micro_bolt@75', lua.eval('where(card)'))
lua.execute('blindFill({ "|cffff2020-3|r Agility" }) late()')
check('and it stays', lua.eval('where(card)') == '09:micro_bolt@75', lua.eval('where(card)'))

# 4. An item with nothing gained or lost: none.
lua.execute('gameFill({})')
check('no gains or losses: no emblem', lua.eval('where(card)') == '', lua.eval('where(card)'))

# 5. A stat we have no emblem for, and a line that is not a gain or loss.
lua.execute('gameFill({ "|cff00ff00+5|r Bananas", "|cff00ff00+1|r Stamina" })')
check('an unknown stat gets none, the known one does', lua.eval('where(card)') == '10:micro_heart@75', lua.eval('where(card)'))

# 6. Only the comparison cards: the same line on the main tooltip is left alone.
lua.execute('main = newTip("GameTooltip") main:add("x") main:add("|cff00ff00+2|r Strength") markDeltaLine_(main, "|cff00ff00+2|r Strength")')
check('the main tooltip gets none from the line hook', lua.eval('where(main)') == '')

# 7. A width that can't be had: no emblem rather than one in the wrong place.
lua.execute('gameFill(TWO) card:line(9).w0 = 0 late()')
check('no width: that emblem is down, the other up', lua.eval('where(card)') == '10:micro_arm@82', lua.eval('where(card)'))
lua.execute('card:line(9).w0 = SECRET late()')
check('a hidden width: likewise', lua.eval('where(card)') == '10:micro_arm@82', lua.eval('where(card)'))
lua.execute('card:line(9).w0 = nil late()')
check('the width back: both up', lua.eval('where(card)') == W, lua.eval('where(card)'))

# 8. "Emblems for words" switched on: the old way writes into the text; no pictures.
lua.execute('TT.db.statMarks = true other = newTip("ShoppingTooltip2") other:add("x") other:add("|cff00ff00+2|r Strength") markDeltaLine_(other, "|cff00ff00+2|r Strength")')
check('with emblems-for-words on: the line hook stands back', lua.eval('where(other)') == '')

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
