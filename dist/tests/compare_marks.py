"""The emblems on the comparison card's gain and loss lines, tried outside the game.

The part of Tooltip.lua that marks those lines (gapLine, deltaMark,
markDeltaLine, markStats, stale, afterTick) is run against a stand-in
tooltip, through the order of events written down in game in the auction
house (records of 0.1.790 and 0.1.791), FRAME BY FRAME:

  in the game's own tooltip tick (five times a second there):
  * the card is cleared and its item lines written; our look made at that
    moment (the item post-call) sees no gains or losses yet;
  * the game writes "If you replace this item..." and each gain or loss
    with GameTooltip_AddHighlightLine, which we follow line by line;
  * the game's refill ends and we look again, the card whole;
  * the card is then cleared and filled once more by a road none of our
    hooks see, with the game's plain words: only the mid-fill look runs;
  then, still before anything is drawn (the record's times say so):
  * the end of the tick, where afterTick hangs;
  THE FRAME IS DRAWN: this is what the player sees, and what is checked;
  * one frame later the late looks run.

The emblem stands IN FRONT of the words, in a gap of blanks written into
the line. A tooltip line is as wide as its card (seen 0.1.792), so only its
left end says where the words are.

    PYTHONPATH=<folder with lupa> python dist/tests/compare_marks.py [-v] [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Tooltip.lua'), encoding='utf-8').read()
A = SRC.index('local GAP_PX')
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
SPACE_W = 3      -- how wide a blank is in the tooltip's typeface
FLAG = true      -- our own "cleared" hook runs (sets the card's __menDirty)
function plainOf(s) return (s:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")) end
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
function F:GetText() READS = (READS or 0) + 1 return self.text end
function F:SetText(s) self.text = s; WROTE = (WROTE or 0) + 1 end
function F:GetStringWidth()
  local s = plainOf(self.text or "")
  local blanks = select(2, s:gsub(" ", ""))
  return blanks * SPACE_W + (#s - blanks) * 7
end
function F:GetWidth() return CARD_W end
function newTip(name)
  local tip = { name = name, n = 0, made = 0, shown = true, laidOut = 0 }
  function tip:GetName() return self.name end
  function tip:NumLines() return self.n end
  function tip:IsShown() return self.shown end
  function tip:Show() self.laidOut = self.laidOut + 1 end
  function tip:CreateTexture() self.made = self.made + 1 return setmetatable({ shown = true }, T) end
  function tip:line(i)
    local k = self.name .. "TextLeft" .. i
    if not _G[k] then _G[k] = setmetatable({ i = i }, F) end
    return _G[k]
  end
  function tip:clear()
    for i = 1, self.n do self:line(i).text = nil end
    self.n = 0
    if FLAG then self.__menDirty = true end
  end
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
-- WHAT THE PLAYER SEES when a frame is drawn. deltas: the gains and losses
-- the game wrote, which are the card's last lines. Returns "" when all is
-- right, else what is wrong.
function drawn(tip, deltas)
  local faults = {}
  local first = tip.n - #deltas + 1
  for i = 1, tip.n do
    local text = tip:line(i).text or ""
    local mark
    for _, t in pairs(tip.__menMarks or {}) do
      if t.shown and t.point[2].i == i then mark = t end
    end
    local d = (#deltas > 0 and i >= first) and deltas[i - first + 1] or nil
    local stat = d and plainOf(d):match("^[+-]?[%d,%.]+%s+(.+)$")
    if stat and ns.StatMarkParts(stat) then
      if text ~= PADNOW() .. d then faults[#faults + 1] = "line " .. i .. ": no gap in front of the words" end
      if not mark then
        faults[#faults + 1] = "line " .. i .. ": no emblem"
      elseif not (mark.point[1] == "LEFT" and mark.point[3] == "LEFT" and mark.point[4] == 0) then
        faults[#faults + 1] = "line " .. i .. ": emblem not at the line's left end"
      end
      local room = #PADNOW() * SPACE_W
      if room < 17 then faults[#faults + 1] = "line " .. i .. ": the gap is only " .. room .. " wide" end
    else
      if #text > 1 and text:sub(1, 1) == " " then faults[#faults + 1] = "line " .. i .. ": a gap where no emblem goes" end
      if mark then faults[#faults + 1] = "line " .. i .. ": an emblem where none goes" end
    end
  end
  for _, t in pairs(tip.__menMarks or {}) do
    if t.shown and t.point[2].i > tip.n then faults[#faults + 1] = "an emblem below the last line" end
  end
  return table.concat(faults, "; ")
end
'''

lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute(HEAD)
lua.execute('function load_chunk()\n' + CHUNK + '''
deltaMark_, markDeltaLine_, markStats_, stale_, afterTick_ = deltaMark, markDeltaLine, markStats, stale, afterTick
function PADNOW() return PAD end
end
load_chunk()''')
G = lua.globals()
fails, n = [], [0]


def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' (' + str(extra) + ')') if extra != '' and not ok else ''))


lua.execute(r'''
card = newTip("ShoppingTooltip1")
ShoppingTooltip1 = card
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
-- the fill none of our hooks see: the game's plain words, only the mid-fill look runs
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
-- one tick of the game's tooltip in the auction house, up to the drawing
function tick(deltas) gameFill(deltas) blindFill(deltas) afterTick_("tick") end
-- a frame in which the game does nothing to the tooltip
function quiet() afterTick_("tick") afterTick_("card") end
function late() markStats_(card, true) end
TWO = { "|cff00ff00+18|r Armor", "|cff00ff00+2|r Strength" }
ONE = { "|cffff2020-3|r Agility" }
''')

# 1. One tick in the auction house, as recorded.
lua.execute('tick(TWO)')
W = lua.eval('where(card)')
check('a tick in the auction house: the drawn frame is right', lua.eval('drawn(card, TWO)') == '', lua.eval('drawn(card, TWO)'))
check('an emblem at the front of each gain line', W == '09:micro_shield@0 10:micro_arm@0', W)
lua.execute('late()')
check('after the late look: still right', lua.eval('drawn(card, TWO)') == '', lua.eval('drawn(card, TWO)'))

# 2. The test bites: without the look at the tick's end, the drawn frame is
#    the blink of 0.1.791 (plain words, the emblem lying over them).
lua.execute('gameFill(TWO) blindFill(TWO)')
bad = lua.eval('drawn(card, TWO)')
check('WITHOUT the look at the tick\'s end the drawn frame is wrong (this test can fail)', 'no gap' in bad, bad)
lua.execute('afterTick_("card")')
check('the card\'s own frame puts it right too', lua.eval('drawn(card, TWO)') == '', lua.eval('drawn(card, TWO)'))
lua.execute('gameFill(TWO) blindFill(TWO) afterTick_("show")')
check('and so does the main tooltip coming up', lua.eval('drawn(card, TWO)') == '', lua.eval('drawn(card, TWO)'))

# 3. Five more ticks: right at every drawn frame, the same pictures, few writes.
made = G.card.made
ok, writes = True, []
for _ in range(5):
    lua.execute('WROTE = 0 tick(TWO)')
    ok = ok and lua.eval('drawn(card, TWO)') == '' and lua.eval('where(card)') == W
    writes.append(G.WROTE)
    lua.execute('late()')
    ok = ok and lua.eval('drawn(card, TWO)') == ''
check('five ticks: right at every drawn frame', ok)
check('five ticks: the same two pictures reused', G.card.made == made == 2, G.card.made)
check('five ticks: each line written once per fill, no more', writes == [4] * 5, writes)

# 4. Frames between ticks cost nothing: no look, no write, no layout.
lua.execute('WROTE = 0 READS = 0 for i = 1, 20 do quiet() end')
check('quiet frames: nothing written, nothing laid out', G.WROTE == 0 and G.card.laidOut == 0, (G.WROTE, G.card.laidOut))
check('quiet frames: only the emblems\' own lines are read', G.READS == 20 * 2 * 2, G.READS)

# 5. Should our "cleared" hook not run, the words themselves give the refill away.
lua.execute('FLAG = false tick(TWO)')
check('without the cleared hook: still right at the drawn frame', lua.eval('drawn(card, TWO)') == '', lua.eval('drawn(card, TWO)'))
lua.execute('FLAG = true')

# 6. The look made mid-fill never takes an emblem down (the lesson of 0.1.793).
lua.execute('gameFill(TWO) card:clear() for _, s in ipairs(ITEM) do card:add(s) end markStats_(card)')
up = lua.eval('(function() local c = 0 for _, t in pairs(card.__menMarks) do if t.shown then c = c + 1 end end return c end)()')
check('a look at a half-filled card leaves the emblems up', up == 2, up)

# 7. Another item under the mouse: one loss only.
lua.execute('tick(ONE)')
check('another item: right at the drawn frame, the old second emblem gone', lua.eval('drawn(card, ONE)') == '' and lua.eval('where(card)') == '09:micro_bolt@0', (lua.eval('drawn(card, ONE)'), lua.eval('where(card)')))
lua.execute('late() tick(ONE)')
check('and it stays', lua.eval('drawn(card, ONE)') == '', lua.eval('drawn(card, ONE)'))

# 8. An item with nothing gained or lost: no emblem, no gap anywhere.
lua.execute('NONE = {} tick(NONE)')
check('no gains or losses: no emblem, no gap', lua.eval('drawn(card, NONE)') == '' and lua.eval('where(card)') == '', (lua.eval('drawn(card, NONE)'), lua.eval('where(card)')))

# 9. A stat we have no emblem for keeps its words where they were.
lua.execute('MIX = { "|cff00ff00+5|r Bananas", "|cff00ff00+1|r Stamina" } tick(MIX)')
check('an unknown stat: no gap and no emblem; the known one beside it right', lua.eval('drawn(card, MIX)') == '' and lua.eval('where(card)') == '10:micro_heart@0', (lua.eval('drawn(card, MIX)'), lua.eval('where(card)')))

# 10. Only the comparison cards: the same line on the main tooltip is left alone.
lua.execute('main = newTip("GameTooltip") main:add("x") main:add("|cff00ff00+2|r Strength") markDeltaLine_(main, "|cff00ff00+2|r Strength")')
check('the main tooltip gets none from the line hook', lua.eval('where(main)') == '' and lua.eval('main:line(2).text') == '|cff00ff00+2|r Strength')

# 11. Another typeface: narrower blanks. The gap is counted again and holds.
lua.execute('SPACE_W = 2 tick(TWO)')
check('narrow blanks: more of them, the gap still wide enough', lua.eval('drawn(card, TWO)') == '' and lua.eval('#PADNOW()') == 9, (lua.eval('drawn(card, TWO)'), lua.eval('#PADNOW()')))
lua.execute('WROTE = 0 tick(TWO) tick(TWO)')
check('and it settles: no line written twice in a fill', G.WROTE == 8 and lua.eval('#PADNOW()') == 9, (G.WROTE, lua.eval('#PADNOW()')))
lua.execute('SPACE_W = 3 tick(TWO) tick(TWO)')
check('the usual typeface back: six blanks again', lua.eval('drawn(card, TWO)') == '' and lua.eval('#PADNOW()') == 6, (lua.eval('drawn(card, TWO)'), lua.eval('#PADNOW()')))

# 12. A gapped line wider than its card: the card is laid out again, once per fill.
lua.execute('card.laidOut = 0 tick(TWO)')
check('lines that fit: the card is not laid out again', G.card.laidOut == 0, G.card.laidOut)
lua.execute('CARD_W = 70 card.laidOut = 0 tick(TWO)')
check('a line that outgrew its card: laid out again, once', G.card.laidOut == 1, G.card.laidOut)
lua.execute('quiet() quiet()')
check('and not again in the frames after', G.card.laidOut == 1, G.card.laidOut)
lua.execute('CARD_W = 400')

# 13. A card that is not up is left alone.
lua.execute('card.shown = false gameFill(TWO) blindFill(TWO) WROTE = 0 afterTick_("tick")')
check('a card that is not up: not touched', G.WROTE == 0, G.WROTE)
lua.execute('card.shown = true afterTick_("tick")')
check('up again: put right', lua.eval('drawn(card, TWO)') == '', lua.eval('drawn(card, TWO)'))

# 14. "Emblems for words" switched on: the old way writes into the text; no pictures.
lua.execute('TT.db.statMarks = true other = newTip("ShoppingTooltip2") other:add("x") other:add("|cff00ff00+2|r Strength") markDeltaLine_(other, "|cff00ff00+2|r Strength")')
check('with emblems-for-words on: the line hook stands back', lua.eval('where(other)') == '' and lua.eval('other:line(2).text') == '|cff00ff00+2|r Strength')

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
