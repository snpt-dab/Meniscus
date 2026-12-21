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
ns = { commands = {} }
PRINTS = {}
function ns:Print(s) PRINTS[#PRINTS + 1] = s end
MinimalUIDB = {}
function wipe(t) for k in pairs(t) do t[k] = nil end return t end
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
-- (0.1.827) widths by character where CHARW names one (a typeface whose
-- "1" is narrow and whose "+" is wide, as the screenshot's), 7 otherwise; a
-- spacer picture takes the room it is given, times SPACER_TAKES.
CHARW, SPACER_TAKES = {}, 1
-- (0.1.828) what the game makes of a picture asked for 3.50 wide: "taken",
-- "cut" (3), or "raw" (the markup is not understood and shows as letters)
FRACTIONS = "taken"
TOL = 0.011      -- how far apart the numbers' ends, and the words' starts, may be
SP_PAT = "|TInterface/AddOns/Meniscus/Media/blank%.tga:1:([%d%.]+)|t"
function widthOfText(text)
  local s = plainOf(text or "")
  local room = 0
  s = s:gsub(SP_PAT, function(px)
    local v = tonumber(px)
    if px:find(".", 1, true) then
      if FRACTIONS == "cut" then v = math.floor(v) elseif FRACTIONS == "raw" then v = 7 * (#px + 40) end
    end
    room = room + v * SPACER_TAKES
    return ""
  end)
  local w = room
  for c in s:gmatch(".") do
    if c == " " then w = w + SPACE_W else w = w + (CHARW[c] or 7) end
  end
  return w
end
function F:GetStringWidth() return widthOfText(self.text) end
FONT = { "Fonts/One.ttf", 12, "" }
function F:GetFont() return FONT[1], FONT[2], FONT[3] end
METERS, MEASURED = 0, 0
function CreateFrame()
  TRIED = (TRIED or 0) + 1
  if NO_FRAMES then error("no frames") end
  local fr = {}
  function fr:CreateFontString()
    METERS = METERS + 1
    local m = {}
    function m:SetFont(file, size, flags) self.font = file end
    function m:SetText(s) self.text = s; MEASURED = MEASURED + 1 end
    function m:GetStringWidth() return widthOfText(self.text) end
    return m
  end
  return fr
end
-- what a gain or loss line must say where nothing but the gap stands in
-- front of it (no column wanted, one line alone, or the widest number's
-- line); nil where the line's front is the column's business
function plainWanted(deltas, k)
  local widest, mine, count = 0, nil, 0
  for j, d in ipairs(deltas) do
    local p = plainOf(d)
    local num, stat = p:match("^([+-]?[%d,%.]+)%s+(.+)$")
    if stat and ns.StatMarkParts(stat) then
      local w = widthOfText(num)
      count = count + 1
      if w > widest then widest = w end
      if j == k then mine = w end
    end
  end
  local d = deltas[k]
  if COLS_OFF or count < 2 or not mine or widest - mine < 0.05 then return PADNOW() .. d end
  return nil
end
-- where each emblem line's WORD starts, from the line's left
function wordStarts(tip, deltas)
  local out = {}
  local first = tip.n - #deltas + 1
  for k, d in ipairs(deltas) do
    local stat = plainOf(d):match("^[+-]?[%d,%.]+%s+(.+)$")
    if stat and ns.StatMarkParts(stat) then
      local text = tip:line(first + k - 1).text or ""
      local at = text:find(stat, 1, true)
      out[#out + 1] = at and widthOfText(text:sub(1, at - 1)) or -1
    end
  end
  return out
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
  local ends = {}   -- where each number ends, from its line's left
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
      local want = plainWanted(deltas, i - first + 1)
      if text:sub(1, 1) ~= " " then
        faults[#faults + 1] = "line " .. i .. ": no gap in front of the words"
      elseif want and text ~= want then
        faults[#faults + 1] = "line " .. i .. ": says [" .. text .. "] for [" .. want .. "]"
      elseif text:sub(-#d) ~= d then
        -- (the picture belongs IN FRONT of the number: the game's words whole at the line's end)
        faults[#faults + 1] = "line " .. i .. ": the game's words are not whole at the line's end [" .. text .. "]"
      else
        local lead = text:sub(1, #text - #d)
        if (lead:gsub(" ", ""):gsub(SP_PAT, "")) ~= "" then
          faults[#faults + 1] = "line " .. i .. ": something else in front of the words [" .. lead .. "]"
        end
        local room = widthOfText(lead)
        if room < 17 then faults[#faults + 1] = "line " .. i .. ": the gap is only " .. room .. " wide" end
        ends[#ends + 1] = room + widthOfText(plainOf(d):match("^[+-]?[%d,%.]+"))
      end
      if not mark then
        faults[#faults + 1] = "line " .. i .. ": no emblem"
      elseif not (mark.point[1] == "LEFT" and mark.point[3] == "LEFT" and mark.point[4] == 0) then
        faults[#faults + 1] = "line " .. i .. ": emblem not at the line's left end"
      end
    else
      if #text > 1 and text:sub(1, 1) == " " then faults[#faults + 1] = "line " .. i .. ": a gap where no emblem goes" end
      if mark then faults[#faults + 1] = "line " .. i .. ": an emblem where none goes" end
    end
  end
  for _, t in pairs(tip.__menMarks or {}) do
    if t.shown and t.point[2].i > tip.n then faults[#faults + 1] = "an emblem below the last line" end
  end
  -- (0.1.827) the words after the numbers start at one place; (0.1.828)
  -- and the numbers END at one place, each word as close to its number as
  -- the game wrote it
  if not COLS_OFF then
    local ws = wordStarts(tip, deltas)
    for k = 2, #ws do
      if math.abs(ws[k] - ws[1]) > TOL then faults[#faults + 1] = "the words start at " .. table.concat(ws, ", ") break end
    end
    for k = 2, #ends do
      if math.abs(ends[k] - ends[1]) > TOL then faults[#faults + 1] = "the numbers end at " .. table.concat(ends, ", ") break end
    end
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
# (0.1.827: five, not four. The line hook writes each line's gap as the
# line is written; the narrower number's line gets its spacer when the card
# is whole and its widest number known. The unseen fill is put right with
# one write a line.)
check('five ticks: each line written once per fill, and once more for the spacer', writes == [5] * 5, writes)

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
check('and it settles: no line written twice in a fill but for the spacer', G.WROTE == 10 and lua.eval('#PADNOW()') == 9, (G.WROTE, lua.eval('#PADNOW()')))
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

lua.execute('TT.db.statMarks = nil')

# 15. (0.1.827) The report: "why are the stat icons and values scattered a
#     bit". A typeface like the screenshot's: "-4", "-1", "-3", "+2" come
#     out 13, 11, 13, 16 wide, and each word starts after its number.
lua.execute('''
FONT = { "Fonts/Shot.ttf", 12, "" }
CHARW = { ["1"] = 5, ["-"] = 6, ["+"] = 9 }
FOUR = { "|cffff2020-4|r Armor", "|cffff2020-1|r Agility", "|cffff2020-3|r Spirit", "|cff00ff00+2|r Stamina" }
tick(FOUR)
''')
check('the report: right at the drawn frame', lua.eval('drawn(card, FOUR)') == '', lua.eval('drawn(card, FOUR)'))
ws = list(lua.eval('wordStarts(card, FOUR)').values())
check('the four words start at one place', len(ws) == 4 and max(ws) - min(ws) <= 0.5, ws)
check('the widest number\'s line has no spacer', '|T' not in lua.eval('card:line(12).text'), lua.eval('card:line(12).text'))
check('the narrowest has one of five, in front of its number', lua.eval('card:line(10).text') == lua.eval('PADNOW()') + '|TInterface/AddOns/Meniscus/Media/blank.tga:1:5.00|t|cffff2020-1|r Agility', lua.eval('card:line(10).text'))
check('the game\'s words are all still there', lua.eval('(plainOf(card:line(10).text):gsub("|T.-|t", ""))') == lua.eval('PADNOW()') + '-1 Agility', lua.eval('card:line(10).text'))
check('four emblems, each at its line\'s left end', lua.eval('where(card)') == '09:micro_shield@0 10:micro_bolt@0 11:micro_star@0 12:micro_heart@0', lua.eval('where(card)'))
lua.execute('WROTE = 0 for i = 1, 20 do quiet() end late()')
check('quiet frames and a late look: nothing written, emblems up', G.WROTE == 0 and lua.eval('drawn(card, FOUR)') == '', (G.WROTE, lua.eval('drawn(card, FOUR)')))
lua.execute('WROTE = 0 tick(FOUR)')
check('a tick: the unseen fill is put right with one write a line', G.WROTE == 4 + 3 + 4, G.WROTE)
check('numbers are measured once each, not at every fill', G.MEASURED <= 4 + 4 + 16 + 3, G.MEASURED)
check('one line of our own to measure on', G.METERS == 1, G.METERS)
rec = lua.eval('MinimalUIDB.cmpcols')
check('the record: cards counted', rec is not None and (rec['cards with the words in one column'] or 0) >= 2, rec and dict(rec))
took = list(rec['took'].values()) if rec is not None and rec['took'] is not None else []
check('the record: what room the pictures took', '6 blanks, picture 7.00: 7.00 wider than the gap alone' in took and len(took) == 8, took)
check('the record: the game was asked once whether it takes parts of a unit', 'parts of a unit are taken' in (rec['fractions'] or ''), rec['fractions'])

# 16. The test bites: left as the game wrote them, the words start all over.
lua.execute('COLS_OFF = true MinimalUIDB.cmpcolsOld = true tick(FOUR)')
ws = list(lua.eval('wordStarts(card, FOUR)').values())
check('WITHOUT the column the words start in four places (this test can fail)', max(ws) - min(ws) >= 4 and '|T' not in lua.eval('card:line(10).text'), ws)
check('/men cmpcols old: the gap and the emblems as before', lua.eval('drawn(card, FOUR)') == '', lua.eval('drawn(card, FOUR)'))
lua.execute('COLS_OFF = nil ns.commands.cmpcols("new") afterTick_("tick")')
check('/men cmpcols new: the card under the mouse is put in columns at once', lua.eval('drawn(card, FOUR)') == '' and G.MinimalUIDB.cmpcolsOld is None, lua.eval('drawn(card, FOUR)'))
lua.execute('ns.commands.cmpcols("old") afterTick_("tick")')
check('/men cmpcols old: and taken out of them at once', '|T' not in lua.eval('card:line(10).text') and G.MinimalUIDB.cmpcolsOld is True, lua.eval('card:line(10).text'))
lua.execute('ns.commands.cmpcols("new")')
check('the command says which it is', 'one column' in list(G.PRINTS.values())[-1] or any('one column' in s for s in list(G.PRINTS.values())[-12:]), list(G.PRINTS.values())[-3:])

# 17. One gain alone: nothing to line up with, no spacer.
lua.execute('tick(ONE)')
check('one loss alone: no spacer', lua.eval('drawn(card, ONE)') == '' and '|T' not in lua.eval('card:line(9).text'), lua.eval('card:line(9).text'))

# 18. A stat with no emblem among them: left alone, and not counted for the column.
lua.execute('MIX2 = { "|cff00ff00+1234|r Bananas", "|cff00ff00+1|r Stamina", "|cff00ff00+18|r Armor" } tick(MIX2)')
check('an unknown stat with the longest number: untouched, the others in one column', lua.eval('drawn(card, MIX2)') == '' and lua.eval('card:line(9).text') == '|cff00ff00+1234|r Bananas', (lua.eval('drawn(card, MIX2)'), lua.eval('card:line(9).text')))

# 19. Another typeface: the numbers are measured again.
lua.execute('FONT = { "Fonts/Two.ttf", 14, "" } CHARW = { ["1"] = 3, ["-"] = 4, ["+"] = 11 } tick(FOUR)')
check('another typeface: measured again, one column still', lua.eval('drawn(card, FOUR)') == '', lua.eval('drawn(card, FOUR)'))
lua.execute('FONT = { "Fonts/Shot.ttf", 12, "" } CHARW = { ["1"] = 5, ["-"] = 6, ["+"] = 9 } tick(FOUR)')

# 20. Narrower blanks with the widest number LAST: the count of blanks is
#     taken on its line, and the lines before it are written again with it
#     (in a fill none of our hooks saw: the look at the tick's end does it all).
lua.execute('LAST = { "|cffff2020-1|r Agility", "|cff00ff00+2|r Stamina" } tick(LAST) SPACE_W = 2 blindFill(LAST) afterTick_("tick")')
check('blanks counted on the last line: every line holds the new gap', lua.eval('drawn(card, LAST)') == '' and lua.eval('#PADNOW()') == 9, (lua.eval('drawn(card, LAST)'), lua.eval('#PADNOW()')))
lua.execute('SPACE_W = 3 tick(LAST) tick(LAST)')
check('and back', lua.eval('drawn(card, LAST)') == '' and lua.eval('#PADNOW()') == 6, (lua.eval('drawn(card, LAST)'), lua.eval('#PADNOW()')))

# 21. A wider line that outgrows its card is laid out again, as a gapped one is.
lua.execute('CARD_W = 78 card.laidOut = 0 tick(LAST)')
check('a spacer that makes a line outgrow its card: laid out again, once', G.card.laidOut == 1, G.card.laidOut)
lua.execute('CARD_W = 400')

# 22. The whole number in one colour with its word, and no colour at all.
lua.execute('WHOLE = { "|cffff2020-1 Agility|r", "+12 Stamina" } tick(WHOLE)')
ws = list(lua.eval('wordStarts(card, WHOLE)').values())
check('other ways of colouring the line: one column', len(ws) == 2 and abs(ws[0] - ws[1]) <= 0.5 and lua.eval('where(card)') == '09:micro_bolt@0 10:micro_heart@0', (ws, lua.eval('card:line(9).text')))

# 23. A typeface that can't be read: the gap and the emblems as before, no column, no error.
lua.execute('FONT = {} MinimalUIDB.cmpcols = nil COLS_OFF = true tick(FOUR)')
check('no typeface to measure in: gap and emblems, no spacer', lua.eval('drawn(card, FOUR)') == '' and '|T' not in lua.eval('card:line(10).text'), lua.eval('drawn(card, FOUR)'))
check('and the record says so', (lua.eval('MinimalUIDB.cmpcols')['could not measure'] or 0) >= 1)
lua.execute('FONT = { "Fonts/Shot.ttf", 12, "" } COLS_OFF = nil tick(FOUR)')
check('readable again: one column again', lua.eval('drawn(card, FOUR)') == '', lua.eval('drawn(card, FOUR)'))

# 24. A game that will not make us a frame to measure on: asked once, never an error.
lua2 = L.LuaRuntime(unpack_returned_tuples=True)
lua2.execute(HEAD)
lua2.execute('NO_FRAMES = true\nfunction load_chunk()\n' + CHUNK + '''
markStats_, afterTick_ = markStats, afterTick
function PADNOW() return PAD end
end
load_chunk()
card = newTip("ShoppingTooltip1")
ShoppingTooltip1 = card
FOUR = { "|cffff2020-4|r Armor", "|cffff2020-1|r Agility", "|cffff2020-3|r Spirit", "|cff00ff00+2|r Stamina" }
function fill()
  card:clear()
  card:add("Boots") card:add(" ") card:add(ITEM_DELTA_DESCRIPTION)
  for _, s in ipairs(FOUR) do card:add(s) end
end
COLS_OFF = true
OK1, E1 = pcall(function() fill() afterTick_("tick") end)
OK2, E2 = pcall(function() fill() afterTick_("tick") fill() afterTick_("tick") end)
''')
g2 = lua2.globals()
check('no frame to measure on: no error', g2.OK1 and g2.OK2, (g2.E1, g2.E2))
check('the gap and the emblems as before', lua2.eval('drawn(card, FOUR)') == '' and lua2.eval('where(card)') == '04:micro_shield@0 05:micro_bolt@0 06:micro_star@0 07:micro_heart@0', (lua2.eval('drawn(card, FOUR)'), lua2.eval('where(card)')))
check('a frame is asked for once, not at every look', g2.TRIED == 1, g2.TRIED)

# 25. (0.1.828) Seen in game on 0.1.827: one column to within a pixel each
#     way only, a unit of ours being two pixels there and the picture asked
#     for in whole units; and the number-to-word room uneven. A typeface with
#     widths in parts of a unit: "-4", "-1", "-3", "+2" are 12.6, 9.9, 12.6
#     and 16.1 wide.
PARTS = 'FONT = { "Fonts/Parts.ttf", 13, "" } CHARW = { ["1"] = 4.3, ["-"] = 5.6, ["+"] = 9.1 } '
lua.execute(PARTS + 'tick(FOUR)')
check('widths in parts of a unit: the numbers end at one place, exactly', lua.eval('drawn(card, FOUR)') == '', lua.eval('drawn(card, FOUR)'))
check('the picture is asked for to the hundredth', 'blank.tga:1:6.20|t' in lua.eval('card:line(10).text') and 'blank.tga:1:3.50|t' in lua.eval('card:line(9).text'), (lua.eval('card:line(9).text'), lua.eval('card:line(10).text')))
ws = list(lua.eval('wordStarts(card, FOUR)').values())
check('and every word follows its number by one blank', max(ws) - min(ws) < 0.011 and abs(ws[0] - (lua.eval('#PADNOW()') * 3 + 16.1 + 3)) < 0.011, ws)
lua.execute('WROTE = 0 for i = 1, 20 do quiet() end late()')
check('quiet frames: nothing written', G.WROTE == 0 and lua.eval('drawn(card, FOUR)') == '', G.WROTE)
measured = G.MEASURED
lua.execute('tick(FOUR) tick(FOUR)')
check('the game is not asked again about parts of a unit', G.MEASURED == measured, (measured, G.MEASURED))


# 26, 27. A game that takes whole units only (it cuts the part off, or does
#     not understand the markup at all): never a part asked for on the card,
#     and a blank more or fewer in the gap makes up the part.
def whole_units(mode):
    l = L.LuaRuntime(unpack_returned_tuples=True)
    l.execute(HEAD)
    l.execute('FRACTIONS = "%s" SPACE_W = 3.4 TOL = 0.3\nfunction load_chunk()\n' % mode + CHUNK + '''
markStats_, afterTick_ = markStats, afterTick
function PADNOW() return PAD end
end
load_chunk()
card = newTip("ShoppingTooltip1")
ShoppingTooltip1 = card
FOUR = { "|cffff2020-4|r Armor", "|cffff2020-1|r Agility", "|cffff2020-3|r Spirit", "|cff00ff00+2|r Stamina" }
function fill(deltas)
  card:clear()
  card:add("Boots") card:add(" ") card:add(ITEM_DELTA_DESCRIPTION)
  for _, s in ipairs(deltas) do card:add(s) end
end
''' + PARTS + '''
fill(FOUR) afterTick_("tick")
''')
    lines = [l.eval('card:line(%d).text' % i) for i in range(4, 8)]
    check('%s: the numbers end at one place to within a third of a unit' % mode, l.eval('drawn(card, FOUR)') == '', (l.eval('drawn(card, FOUR)'), lines))
    check('%s: no part of a unit is asked for on the card' % mode, not any('.' in s.split('blank.tga:1:')[1].split('|t')[0] for s in lines if 'blank.tga' in s), lines)
    check('%s: the record says whole units only' % mode, 'whole units only' in (l.eval('MinimalUIDB.cmpcols.fractions') or ''), l.eval('MinimalUIDB.cmpcols.fractions'))
    l.execute('WROTE = 0 fill(FOUR) afterTick_("tick") W1 = WROTE WROTE = 0 afterTick_("tick") afterTick_("card")')
    check('%s: a refill is put right with one write a line, and then left alone' % mode, l.eval('W1') == 4 and l.eval('WROTE') == 0 and l.eval('drawn(card, FOUR)') == '', (l.eval('W1'), l.eval('WROTE')))
    # whole numbers of units: no blank is moved for nothing
    l.execute('FONT = { "Fonts/Shot.ttf", 12, "" } CHARW = { ["1"] = 5, ["-"] = 6, ["+"] = 9 } fill(FOUR) afterTick_("tick")')
    check('%s: widths in whole units: the gap\'s blanks are left as they are' % mode, l.eval('drawn(card, FOUR)') == '' and l.eval('card:line(5).text') == l.eval('PADNOW()') + '|TInterface/AddOns/Meniscus/Media/blank.tga:1:5|t|cffff2020-1|r Agility', l.eval('card:line(5).text'))


whole_units('cut')
whole_units('raw')


# 28. (0.1.1143) The card a chat link opens. Reported: an item linked in
#     chat, clicked, its card pointed at: "icons flash over and over just
#     like we saw in the auction house a while ago". The game's own code
#     (ItemRef.lua): that card has a pair of comparison cards of its own,
#     ItemRefShoppingTooltip1 / 2, and while the mouse is on it its OnUpdate
#     fills them anew every 0.2 s. Here the looks are hung by the addon's own
#     code (TT.HangLooks) on stand-in frames, and the game's tick runs as a
#     script of the chat link's card, frame by frame; what is DRAWN is
#     checked at every frame. The main tooltip is not up.
REF = r"""
FRAMES = {}
local function scripted(f)
  f.scripts = {}
  function f:HookScript(what, fn) self.scripts[what] = self.scripts[what] or {} table.insert(self.scripts[what], fn) end
  function f:SetScript(what, fn) self.scripts[what] = { fn } end
  function f:run(what) for _, fn in ipairs(self.scripts[what] or {}) do fn(self) end end
  return f
end
local meterFrame = CreateFrame
function CreateFrame(kind, name, parent)
  local fr = scripted(meterFrame())
  fr.parent = parent
  if parent then FRAMES[#FRAMES + 1] = fr end
  return fr
end
function owner(name, shown)
  local f = scripted({ name = name, shown = shown })
  function f:IsShown() return self.shown end
  _G[name] = f
  return f
end
main = owner("GameTooltip", false)
ref = owner("ItemRefTooltip", true)
card = newTip("ShoppingTooltip1")          ShoppingTooltip1 = card          card.shown = false
c1 = newTip("ItemRefShoppingTooltip1")     ItemRefShoppingTooltip1 = c1     c1.shown = false
c2 = newTip("ItemRefShoppingTooltip2")     ItemRefShoppingTooltip2 = c2     c2.shown = false
ITEM = { "Brass-studded Bracers", "Soulbound", "Wrist", "45 Armor", "Durability 20 / 20", "Sell Price: 44" }
LATE = {}
-- one card filled by the game's Lua: the item's lines, our look at the
-- item (mid-fill, and once more a frame later), then the gains and losses,
-- each followed by our hook on the line's writer
function fillCard(tip, deltas, seen)
  tip:clear()
  if not DOWN then tip.shown = true end   -- (DOWN: a card filled while it is not up)
  for _, s in ipairs(ITEM) do tip:add(s) end
  markStats_(tip)
  LATE[#LATE + 1] = tip
  if #deltas > 0 then
    tip:add(" ")
    tip:add(ITEM_DELTA_DESCRIPTION)
    for _, s in ipairs(deltas) do tip:add(s) if seen then TT.LineWritten(tip, s) end end
  end
end
-- GameTooltip_ShowCompareItem: the pair filled, then our hook on the
-- refill's end; BLIND: and once more by a road none of our hooks see
function compare(pair, deltas)
  for _, tip in ipairs(pair) do fillCard(tip, deltas[tip], true) end
  TT.CardsRefilled()
  if BLIND then for _, tip in ipairs(pair) do fillCard(tip, deltas[tip], false) end end
end
DT, HOVER, PAIR, DELTAS, FILLS = 0.1, false, { c1 }, {}, 0
ref.timer = 0
-- the game's own script on the chat link's card (ItemRefTooltipMixin:OnUpdate)
ref:SetScript("OnUpdate", function(self)
  if not HOVER then return end
  self.timer = self.timer - DT
  if self.timer > 0 then return end
  self.timer = 0.2
  FILLS = FILLS + 1
  compare(PAIR, DELTAS)
end)
-- the main tooltip's own tick, rebuilding itself and its card (the auction house)
main:SetScript("OnUpdate", function() if MAINFILL then compare({ card }, DELTAS) end end)
if TT.HangLooks then
  TT.HangLooks()
  HUNG = true
else
  -- the code before: the main tooltip's pair only, by name
  main:HookScript("OnUpdate", function() afterTick_("tick") end)
  main:HookScript("OnShow", function() afterTick_("show") end)
  CreateFrame("Frame", nil, card):SetScript("OnUpdate", function() afterTick_("card") end)
  TT.LineWritten = markDeltaLine_
  function TT.CardsRefilled()
    for _, nm in ipairs({ "ShoppingTooltip1", "ShoppingTooltip2" }) do
      if _G[nm] then markStats_(_G[nm], true) end
    end
  end
end
-- One frame. order: whose OnUpdate runs first, the tooltips' or the cards'
-- own frames (the game does not say). Returns what is wrong when drawn.
function frame(order)
  local late = LATE
  LATE = {}
  for _, tip in ipairs(late) do if tip.shown then markStats_(tip, true) end end
  local function owners()
    for _, f in ipairs({ main, ref }) do if f.shown then f:run("OnUpdate") end end
  end
  local function children()
    for _, f in ipairs(FRAMES) do if f.parent.shown then f:run("OnUpdate") end end
  end
  if order == "cards first" then children() owners() else owners() children() end
  local out = {}
  for _, tip in ipairs({ card, c1, c2 }) do
    if tip.shown then
      local bad = drawn(tip, DELTAS[tip] or {})
      if bad ~= "" then out[#out + 1] = tip.name .. ": " .. bad end
    end
  end
  return table.concat(out, " | ")
end
function frames(count, order)
  local faults, bad = 0, ""
  for i = 1, count do
    local f = frame(order)
    if f ~= "" then faults = faults + 1 if bad == "" then bad = "frame " .. i .. ": " .. f end end
  end
  return faults, bad
end
function leave() HOVER = false for _, tip in ipairs({ c1, c2 }) do tip.shown = false end end
function looks(what)
  local t = MinimalUIDB.cmplook
  return type(t) == "table" and t[what] or 0
end
TWO = { "|cff00ff00+18|r Armor", "|cff00ff00+2|r Strength" }
ONE = { "|cffff2020-3|r Agility" }
"""
lua3 = L.LuaRuntime(unpack_returned_tuples=True)
lua3.execute(HEAD)
lua3.execute('function load_chunk()\n' + CHUNK + """
markStats_, afterTick_, markDeltaLine_ = markStats, afterTick, markDeltaLine
function PADNOW() return PAD end
end
load_chunk()""" + REF)
g3 = lua3.globals()
check('the looks are hung by the addon\'s own code', g3.HUNG is True)
for order in ('tooltips first', 'cards first'):
    lua3.execute('leave() ref.timer = 0 HOVER = true PAIR = { c1 } DELTAS = { [c1] = TWO } BLIND = false FILLS = 0')
    faults, bad = lua3.eval('frames(12, "%s")' % order)
    check('%s: the mouse on a chat link\'s card: right at every drawn frame' % order, faults == 0 and g3.FILLS == 6, (faults, g3.FILLS, bad))
    check('%s: an emblem at the front of each gain line' % order, lua3.eval('where(c1)') == '09:micro_shield@0 10:micro_arm@0', lua3.eval('where(c1)'))
    lua3.execute('BLIND = true FILLS = 0')
    faults, bad = lua3.eval('frames(12, "%s")' % order)
    check('%s: with a second fill none of our hooks see: right at every drawn frame' % order, faults == 0 and g3.FILLS == 6, (faults, bad))
    lua3.execute('PAIR = { c1, c2 } DELTAS = { [c1] = TWO, [c2] = ONE } FILLS = 0')
    faults, bad = lua3.eval('frames(12, "%s")' % order)
    check('%s: two pieces compared (rings): both cards right at every drawn frame' % order, faults == 0 and g3.FILLS == 6, (faults, bad))
    check('%s: the second card\'s emblem' % order, lua3.eval('where(c2)') == '09:micro_bolt@0', lua3.eval('where(c2)'))
    lua3.execute('BLIND = false')
# the record says which look had to put a card right
check('the record: the chat link\'s card put right at the tick\'s end', lua3.eval('looks("ItemRefShoppingTooltip1: put right at the tick\'s end")') >= 6, lua3.eval('looks("ItemRefShoppingTooltip1: put right at the tick\'s end")'))
check('the record: the second card too', lua3.eval('looks("ItemRefShoppingTooltip2: put right at the tick\'s end")') >= 6)
# the frames between the game's fills cost nothing
lua3.execute('leave() ref.timer = 0 HOVER = true PAIR = { c1 } DELTAS = { [c1] = TWO } frame() frame() WROTE = 0 ref.timer = 99 L0 = c1.laidOut')
faults, bad = lua3.eval('frames(20)')
check('frames between two fills: nothing written, nothing laid out', faults == 0 and g3.WROTE == 0 and lua3.eval('c1.laidOut == L0'), (faults, g3.WROTE))
# a piece with no gains or losses: looked at after every fill, nothing to put right
lua3.execute('function total() local n = 0 for _, v in pairs(MinimalUIDB.cmplook) do n = n + v end return n end'
             ' leave() ref.timer = 0 HOVER = true BLIND = true DELTAS = { [c1] = {} } frame() T0 = total()')
faults, bad = lua3.eval('frames(8)')
check('no gains or losses: right when drawn, and the record counts nothing put right', faults == 0 and lua3.eval('total() == T0'), (faults, bad, lua3.eval('total() - T0')))
lua3.execute('BLIND = false DELTAS = { [c1] = TWO }')
# the mouse leaves: the pair is taken down and left alone
lua3.execute('leave() WROTE = 0')
faults, bad = lua3.eval('frames(5)')
check('the mouse gone: the cards down, nothing written', faults == 0 and g3.WROTE == 0, (faults, g3.WROTE))
# each of the looks alone puts a fill right before it is drawn
lua3.execute('BLIND = false c1.shown = true compare({ c1 }, { [c1] = TWO }) LATE = {}')
check('the game\'s own refill ended: right before any other look', lua3.eval('drawn(c1, TWO)') == '', lua3.eval('drawn(c1, TWO)'))
lua3.execute('c1.shown = false DOWN = true compare({ c1 }, { [c1] = TWO }) DOWN = false c1.shown = true LATE = {}')
check('and so for a card not yet up again at that moment', lua3.eval('drawn(c1, TWO)') == '', lua3.eval('drawn(c1, TWO)'))
lua3.execute('BLIND = true c1.shown = true compare({ c1 }, { [c1] = TWO }) LATE = {}')
bad = lua3.eval('drawn(c1, TWO)')
check('the second fill alone leaves plain words under the emblems (this test can fail)', 'no gap' in bad, bad)
lua3.execute('for _, f in ipairs(FRAMES) do if f.parent == c1 then f:run("OnUpdate") end end')
check('the card\'s own frame puts it right', lua3.eval('drawn(c1, TWO)') == '', lua3.eval('drawn(c1, TWO)'))
check('the record: put right at the card\'s own frame', lua3.eval('looks("ItemRefShoppingTooltip1: put right at the card\'s own frame")') == 1)
lua3.execute('compare({ c1 }, { [c1] = TWO }) LATE = {} ref:run("OnShow")')
check('and so does the chat link\'s card coming up', lua3.eval('drawn(c1, TWO)') == '', lua3.eval('drawn(c1, TWO)'))
lua3.execute('N = 0 for _, f in ipairs(FRAMES) do if f.parent == c1 or f.parent == card then N = N + 1 end end')
check('one frame of its own on each pair\'s first card, none on the second', g3.N == 2 and len(g3.FRAMES) == 2, (g3.N, len(g3.FRAMES)))
# the main tooltip's pair as before, with a chat link's card open beside it
lua3.execute('leave() BLIND = true main.shown = true MAINFILL = true DELTAS = { [card] = TWO }')
for order in ('tooltips first', 'cards first'):
    faults, bad = lua3.eval('frames(6, "%s")' % order)
    check('%s: the main tooltip\'s card, rebuilt at every frame: right when drawn' % order, faults == 0 and lua3.eval('where(card)') == '09:micro_shield@0 10:micro_arm@0', (faults, bad))
lua3.execute('MAINFILL = false main.shown = false card.shown = false BLIND = false')
# what counts as a card
check('the line hook knows all four cards and no other tooltip', all(lua3.eval('TT.IsCard("%s")' % nm) for nm in
      ('ShoppingTooltip1', 'ShoppingTooltip2', 'ItemRefShoppingTooltip1', 'ItemRefShoppingTooltip2'))
      and not lua3.eval('TT.IsCard("GameTooltip")') and not lua3.eval('TT.IsCard("ItemRefTooltip")'))
lua3.execute('other = newTip("ItemRefTooltip") other:add("x") other:add("|cff00ff00+2|r Strength") TT.LineWritten(other, "|cff00ff00+2|r Strength")')
check('the chat link\'s card itself gets nothing from the line hook', lua3.eval('where(other)') == '' and lua3.eval('other:line(2).text') == '|cff00ff00+2|r Strength')
lua3.execute('c1.__menDirty = nil c2.__menDirty = nil ns.commands.cmpcols("")')
check('/men cmpcols: the chat link\'s cards are looked at anew as well', lua3.eval('c1.__menDirty == true and c2.__menDirty == true'))
# a game with no chat link card, or one that will not be hooked: no error
lua3.execute('ItemRefTooltip = nil ItemRefShoppingTooltip1 = nil OK = pcall(TT.HangLooks)')
check('no chat link card in the game: the looks are hung all the same', g3.OK is True)
lua3.execute('ItemRefTooltip = { HookScript = function() error("refused") end } OK = pcall(TT.HangLooks)')
check('a tooltip that refuses the hook: no error', g3.OK is True)
# the rest of the file: both pairs dressed, the looks hung at the start
REST = SRC[B:]
check('the file: both of the chat link\'s cards are among the tooltips dressed', '"ItemRefShoppingTooltip1", "ItemRefShoppingTooltip2",' in SRC[:A])
check('the file: the looks are hung at the start, the refill followed for every card',
      REST.count('TT.HangLooks()') == 1 and 'hooksecurefunc, TooltipComparisonManager, "RefreshItems", TT.CardsRefilled)' in REST)
check('the file: nothing goes by the main pair\'s name alone any more', 'find("^ShoppingTooltip")' not in SRC and 'IS_CARD[name] and not self.__menMarking' in REST)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
