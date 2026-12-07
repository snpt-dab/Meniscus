"""Cards inside a tooltip (Tooltip.lua ns.TipCards), tried outside the game.

The "An upgrade for" list is drawn as one card per character, laid over
blank lines of the tooltip. Nothing here can say how it LOOKS; what is
checked is the arithmetic a look depends on: the cards lie inside the room
the blank lines make, under the heading, do not overlap, no text of a row
runs into the text at the row's other end, the tooltip is held wide enough,
and all of it goes away when the tooltip is cleared.

    PYTHONPATH=<folder with lupa> python dist/tests/tip_cards.py [-v] [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Tooltip.lua'), encoding='utf-8').read()
A = SRC.index('-- ── Cards inside a tooltip')
B = SRC.index('function TT:OnInit(db)', A)
CHUNK = 'local T, CreateFrame = T, CreateFrame\n' + SRC[A:B]

HEAD = r'''
LH = 12                      -- a tooltip line's height; two between lines
function issecretvalue() return false end
T = { border = { 0.2, 0.2, 0.22 }, text = { 0.9, 0.9, 0.92 }, textDim = { 0.6, 0.6, 0.65 } }
MinimalUIDB = {}
ALL = {}
local function widget(kind, parent)
  local w = { kind = kind, parent = parent, points = {}, shown = true, w = 0, h = 0 }
  function w:SetPoint(p, rel, rp, x, y)
    if type(rel) == "number" then rel, rp, x, y = self.parent, p, rel, rp end
    self.points[#self.points + 1] = { p, rel or self.parent, rp or p, x or 0, y or 0 }
  end
  function w:ClearAllPoints() self.points = {} end
  function w:SetSize(a, b) self.w, self.h = a, b end
  function w:SetHeight(b) self.h = b end
  function w:Show() self.shown = true end
  function w:Hide() self.shown = false end
  function w:SetShown(s) self.shown = s and true or false end
  function w:SetFrameLevel(l) self.level = l end
  function w:SetWidth(a) self.w = a end
  function w:SetScript(s, f) self.scripts = self.scripts or {} self.scripts[s] = f end
  function w:SetTextColor(r, g, b) self.color = { r, g, b } end
  function w:SetTexture(t) self.texture = t end
  function w:GetFrameLevel() return self.level or 1 end
  function w:SetVertexColor(r, g, b) self.tint = r .. "," .. g .. "," .. b end
  function w:SetWordWrap() end
  function w:SetText(t) self.text = t or "" end
  -- six to a letter; markup colours cost nothing, a picture is its size
  function w:GetStringWidth()
    if UNKNOWN then return 0 end -- (0.1.828: widths not yet known, as on the first tooltip after a reload)
    local t = (self.text or ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
    local pics = 0
    t = t:gsub("|T.-|t", function() pics = pics + 16 return "" end)
    return #t * 6 + pics
  end
  function w:GetLineHeight() return LH end
  function w:CreateTexture() return widget("Texture", self) end
  function w:CreateFontString() local f = widget("FontString", self) f.h = 12 return f end
  ALL[#ALL + 1] = w
  return w
end
function CreateFrame(kind, name, parent) return widget(kind, parent) end
ns = { RoundedRect = function() return function() end end }
function ns:SetFont(fs, size) fs.size = size end
function newTip(noMin)
  local tip = widget("GameTooltip")
  tip.lines, tip.hooks, tip.minW, tip.level = {}, {}, 0, 10
  function tip:NumLines() return #self.lines end
  function tip:AddLine(t)
    local fs = widget("FontString", self)
    fs.text, fs.h, fs.line = t, LH, #self.lines + 1
    function fs:GetLeft() return tip.laid and 10 or nil end
    self.lines[#self.lines + 1] = fs
  end
  function tip:GetLeftLine(i) return self.lines[i] end
  function tip:HasScript() return true end
  function tip:HookScript(s, f) self.hooks[s] = self.hooks[s] or {} table.insert(self.hooks[s], f) end
  function tip:fire(s) for _, f in ipairs(self.hooks[s] or {}) do f(self) end end
  function tip:ClearLines() self.lines = {} self:fire("OnTooltipCleared") end
  -- (0.1.808: no edges before the first Show, as in the game)
  function tip:GetLeft() return self.laid and 0 or nil end
  function tip:GetWidth() return tipWidth(self) end
  function tip:Show() self.laid = true self:fire("OnShow") self:fire("OnSizeChanged") end
  if not noMin then function tip:SetMinimumWidth(w) self.minW = w end end
  return tip
end
-- Where things are, from the tooltip's top left corner (x right, y down).
EXTRA = 16
function tipWidth(tip)
  local w = tip.minW > 0 and tip.minW + EXTRA or 0
  for _, fs in ipairs(tip.lines) do w = math.max(w, fs:GetStringWidth() + 20) end
  return w
end
function tipHeight(tip) return 20 + #tip.lines * LH + (#tip.lines - 1) * 2 end
local AX = { LEFT = 0, CENTER = 0.5, RIGHT = 1 }
local function fx(p) return p:find("LEFT") and 0 or p:find("RIGHT") and 1 or 0.5 end
local function fy(p) return p:find("TOP") and 0 or p:find("BOTTOM") and 1 or 0.5 end
function rect(w, tip)           -- left, top, right, bottom
  if w == tip then return 0, 0, tipWidth(tip), tipHeight(tip) end
  if w.line then
    local y = 10 + (w.line - 1) * (LH + 2)
    return 10, y, 10 + w:GetStringWidth(), y + LH
  end
  local W = w.kind == "FontString" and w:GetStringWidth() or w.w
  local H = w.h
  local l, t, r, b
  for _, pt in ipairs(w.points) do
    local rl, rt, rr, rb = rect(pt[2], tip)
    local ax = rl + (rr - rl) * fx(pt[3]) + pt[4]
    local ay = rt + (rb - rt) * fy(pt[3]) - pt[5]
    if #w.points == 1 then
      l, t = ax - W * fx(pt[1]), ay - H * fy(pt[1])
      r, b = l + W, t + H
    else
      if fx(pt[1]) == 0 then l = ax elseif fx(pt[1]) == 1 then r = ax end
      if fy(pt[1]) == 0 then t = ay elseif fy(pt[1]) == 1 then b = ay end
    end
  end
  if b == nil then b = t + H end
  if r == nil then r = l + W end
  return l, t, r, b
end
function R(w, tip) local l, t, r, b = rect(w, tip) return { l, t, r, b } end
'''

lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute(HEAD)
lua.execute(CHUNK)
G = lua.globals()
fails, n = [], [0]

def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' (' + str(extra) + ')') if extra and not ok else ''))

def R(expr):
    r = lua.eval('R(%s, tip)' % expr)
    return [r[i] for i in range(1, 5)]

PIC = '|TInterface/AddOns/Meniscus/Media/micro_stat_armor.tga:16:16:0:0:32:32:0:32:0:32:200:200:200|t'
lua.execute('''
tip = newTip()
tip:AddLine("An upgrade for")
LIST = {
  { badge = 3, badgeColor = { 1, 0, 0 }, icon = "class_a.tga", iconColor = { 0.2, 0.8, 0.9 },
    title = "|cff3fc7ebOne|r", corner = "seen 2 days ago", label = "Cloak",
    body = "%s |cff73d980+2|r" },
  { badge = 1, icon = "class_b.tga", title = "|cfffff569Another Longname|r", corner = "seen 15 h ago", label = "Cloak",
    body = "|cff8fd19eNothing equipped there|r", note = "from level 4" },
}
RES = ns.TipCards(tip, LIST)
st = tip.__muiCards
tip:Show()
''' % PIC)
check('two cards: made', G.RES is True, G.MinimalUIDB['tipcards'])
check('two cards: both shown, the stack shown', bool(lua.eval('st.holder.shown and st.cards[1].shown and st.cards[2].shown')))
hold, t = R('st.holder'), R('tip')
head = R('tip.lines[1]')
last = R('tip.lines[#tip.lines]')
check('the stack starts under the heading', hold[1] >= head[3] + 2, (hold, head))
check('the stack ends inside the room made for it', hold[3] <= last[3] + 0.01, (hold, last))
check('the stack is inside the tooltip', hold[0] >= 10 and hold[2] <= t[2] - 10 + 0.01 and hold[3] <= t[3] - 10 + 0.01, (hold, t))
check('the same margin right as left (seen: sixteen more on the right)', abs((t[2] - hold[2]) - hold[0]) < 0.6, (hold, t))
c1, c2 = R('st.cards[1]'), R('st.cards[2]')
check('the cards are apart, the first above', c1[3] + 3 <= c2[1], (c1, c2))
check('the cards are inside the stack', c1[1] >= hold[1] - 0.01 and c2[3] <= hold[3] + 0.01 and c1[0] == hold[0] and c1[2] == hold[2], (c1, c2, hold))
check('the stack fills its room to within a line', hold[3] - c2[3] < 2 and last[3] - hold[3] < 1, (hold, c2, last))
check('a card is at least two rows high', c1[3] - c1[1] >= 38 and c2[3] - c2[1] >= 38, (c1, c2))

def rows_ok(k):
    c = R('st.cards[%d]' % k)
    g = lambda f: R('st.cards[%d].%s' % (k, f))
    title, corner, label, body, note, ring, icon = g('title'), g('corner'), g('label'), g('body'), g('note'), g('ring'), g('icon')
    bad = []
    if not (ring[2] + 5 <= icon[0]): bad.append('disc into emblem')
    if not (icon[2] + 4 <= title[0]): bad.append('emblem into title')
    if not (abs((icon[1] + icon[3]) / 2 - (title[1] + title[3]) / 2) < 0.6): bad.append('emblem not level with the title')
    if not (title[2] + 13 <= corner[0]): bad.append('title into corner')
    if not (label[2] + 7 <= body[0]): bad.append('label into body')
    if not (body[2] + 13 <= note[0]): bad.append('body into note')
    if not (corner[2] <= c[2] - 7 and note[2] <= c[2] - 7): bad.append('right text past the pad')
    if not (icon[0] == label[0]): bad.append('second row not under the emblem')
    if not (title[3] <= label[1] + 0.01): bad.append('rows overlap')
    if not (title[1] >= c[1] + 3 and label[3] <= c[3] - 3): bad.append('rows past the card')
    return bad
check('card 1: nothing runs into anything', rows_ok(1) == [], rows_ok(1))
check('card 2 (the long one): nothing runs into anything', rows_ok(2) == [], rows_ok(2))
check('the tooltip is held wide enough for the widest row', G.tip.minW >= lua.eval('st.wide') + 20, G.tip.minW)
check('a level too low for the piece is in its colour, the other as the text',
      list(lua.eval('st.cards[1].badge.color').values()) == [1, 0, 0] and list(lua.eval('st.cards[2].badge.color').values()) == [0.9, 0.9, 0.92])
check('each card has its emblem', lua.eval('st.cards[1].icon.texture') == 'class_a.tga' and lua.eval('st.cards[2].icon.texture') == 'class_b.tga'
      and bool(lua.eval('st.cards[1].icon.shown')))
# The game adding nothing, or more: still inside, still even.
for extra in (0, 40):
    lua.execute('EXTRA = %d tip:ClearLines() tip:AddLine("An upgrade for") ns.TipCards(tip, LIST) tip:Show()' % extra)
    hh, tt = R('st.holder'), R('tip')
    check('the game adding %d to the least width: inside, and no narrower than the rows' % extra,
          hh[2] <= tt[2] - 10 + 0.01 or extra == 0 and hh[2] - hh[0] == lua.eval('st.wide'), (hh, tt))
    check('the game adding %d: nothing runs into anything' % extra, rows_ok(1) == [] and rows_ok(2) == [], (rows_ok(1), rows_ok(2)))
lua.execute('EXTRA = 16 tip:ClearLines() tip:AddLine("An upgrade for") ns.TipCards(tip, LIST) tip:Show()')
# A tooltip shown again at the size it had fires nothing: the next frame fits it.
lua.execute('tip:ClearLines() tip:AddLine("An upgrade for") ns.TipCards(tip, LIST)')
lua.execute('st.holder.w = st.wide st.late = true st.holder.scripts.OnUpdate()')
hh, tt = R('st.holder'), R('tip')
check('no size event: fitted on the next frame', abs((tt[2] - hh[2]) - hh[0]) < 0.6, (hh, tt))

# Cleared: gone, and the width let go.
lua.execute('tip:ClearLines()')
check('cleared: the stack is hidden', not lua.eval('st.holder.shown'))
check('cleared: the width is let go', G.tip.minW == 0)

# Filled again with one card, no disc, no corner or note.
lua.execute('tip:AddLine("Some item") tip:AddLine("An upgrade for") RES = ns.TipCards(tip, { { title = "Solo", label = "Chest", body = "+5" } })')
check('one card: made, the second put away', G.RES is True and bool(lua.eval('st.cards[1].shown and not st.cards[2].shown and st.holder.shown')))
check('one card: under its heading', R('st.holder')[1] >= R('tip.lines[2]')[3] + 2)
check('one card: no disc, no emblem, the title at the pad', not lua.eval('st.cards[1].ring.shown') and not lua.eval('st.cards[1].icon.shown')
      and R('st.cards[1].title')[0] == R('st.cards[1]')[0] + 8)
check('one card: the least width holds', R('st.cards[1]')[2] - R('st.cards[1]')[0] >= 190)
lua.execute('tip:fire("OnHide")')
check('hidden: the stack is hidden', not lua.eval('st.holder.shown') and G.tip.minW == 0)

# Taller lines: still inside its room.
lua.execute('LH = 15 tip2 = newTip() tip2:AddLine("An upgrade for") RES = ns.TipCards(tip2, LIST)')
h2 = lua.eval('R(tip2.__muiCards.holder, tip2)'); l2 = lua.eval('R(tip2.lines[#tip2.lines], tip2)')
check('taller lines: inside its room', G.RES is True and h2[4] <= l2[4] + 0.01, (list(h2.values()), list(l2.values())))
lua.execute('LH = 12')

# (0.1.828, seen once, on the first tooltip after a reload: "Legs" with the
# gain drawn over it.) Widths that read as nothing while the cards are
# filled, and are known by the time they are drawn.
lua.execute('MinimalUIDB.tipzero = nil UNKNOWN = true tip = newTip() tip:AddLine("An upgrade for") RES = ns.TipCards(tip, LIST) st = tip.__muiCards tip:Show() UNKNOWN = nil')
lb, bd = R('st.cards[1].label'), R('st.cards[1].body')
check('widths unknown at the fill: the gain still stands clear of the slot\'s name', G.RES is True and lb[2] + 7 <= bd[0], (lb, bd))
check('and level with it', abs((lb[1] + lb[3]) / 2 - (bd[1] + bd[3]) / 2) < 0.6, (lb, bd))
check('and it is written down that a label read as nothing wide', G.MinimalUIDB['tipzero'] == 2, G.MinimalUIDB['tipzero'])
lua.execute('tip = newTip() tip:AddLine("x") RES = ns.TipCards(tip, { { title = "Solo", body = "+5" } }) st = tip.__muiCards tip:Show()')
check('a card with no label: the body at the row\'s start', R('st.cards[1].body')[0] == R('st.cards[1]')[0] + 8, R('st.cards[1].body'))

# A tooltip that can't be held wide: no cards, and no line written.
lua.execute('tip3 = newTip(true) tip3:AddLine("An upgrade for") RES = ns.TipCards(tip3, LIST)')
check('no width call: refused, nothing written', G.RES is False and lua.eval('#tip3.lines') == 1)
lua.execute('RES = ns.TipCards(tip, {})')
check('an empty list: refused', G.RES is False)

# (0.1.874) a thing's own picture, by its number: shown, in its own colours
lua.execute('tip:ClearLines() tip:AddLine("Feed pet") RES = ns.TipCards(tip, { { icon = 133972, title = "Tough Jerky", corner = "25 left", label = "Click to feed" }, { icon = "emblem.tga", title = "Eats" } })')
check('a picture given by its number is shown, untinted', G.RES is True and bool(lua.eval('st.cards[1].icon.shown')) and lua.eval('st.cards[1].icon.texture') == 133972
      and lua.eval('st.cards[1].icon.tint') == '1,1,1', lua.eval('st.cards[1].icon.tint'))
check('an emblem of ours keeps the text\'s tint', lua.eval('st.cards[2].icon.tint') != '1,1,1' and lua.eval('st.cards[2].icon.texture') == 'emblem.tga', lua.eval('st.cards[2].icon.tint'))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
