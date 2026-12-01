"""The trade window's dress (Skins.lua, dressTrade), run outside the game.

It can't show how the window LOOKS: that is for the game. It checks that
the code runs to its end against frames laid out as the game's file lays
them (TradeFrame.xml, build 1.60.1 71091: 344 by 446, slots 153 by 37, the
player's money boxes closed to addons), that every row ends up inside its
card, that nothing closed to addons is touched, and that the game's own
"accepted" signal (its highlight frames showing and hiding) turns the
card's edge green and the line under the name to "Accepted", and back.

    PYTHONPATH=<folder with lupa> python dist/tests/trade_dress.py [-v] [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Skins.lua'), encoding='utf-8').read()
A = SRC.index('local function dressTrade(f)')
B = SRC.index('-- name = options (strip: fade BACKGROUND/BORDER on the frame, big: fade')
CHUNK = SRC[A:B] + '\nDRESS = dressTrade\n'

HEAD = r'''
ALL, FADED, TOUCHED_SHUT, PORTRAITS = {}, {}, {}, {}
function issecretvalue() return false end
local M = {}
M.__index = function(t, k)
  if rawget(t, "shut") and k ~= "IsForbidden" then TOUCHED_SHUT[#TOUCHED_SHUT + 1] = tostring(t.name) .. ":" .. tostring(k) end
  return M[k]
end
function widget(kind, name, parent)
  local w = setmetatable({ kind = kind, name = name, parent = parent, points = {}, shown = true, level = 1,
                           regions = {}, kids = {}, scripts = {} }, M)
  ALL[#ALL + 1] = w
  if name then _G[name] = w end
  if parent then
    if kind == "Texture" or kind == "FontString" or kind == "MaskTexture" then parent.regions[#parent.regions + 1] = w
    else parent.kids[#parent.kids + 1] = w; w.level = parent.level + 1 end
  end
  return w
end
function M:IsForbidden() return rawget(self, "shut") or false end
function M:IsObjectType(k) return self.kind == k or (k == "Frame" and self.kind == "Button") end
function M:GetRegions() return unpack(self.regions) end
function M:GetChildren() return unpack(self.kids) end
function M:GetFrameLevel() return self.level end
function M:SetFrameLevel(n) assert(type(n) == "number") self.level = n end
function M:GetWidth() return self.w end
function M:SetWidth(w) assert(type(w) == "number") self.w = w end
function M:SetHeight(h) assert(type(h) == "number") self.h = h end
function M:SetSize(w, h) assert(type(w) == "number" and type(h) == "number") self.w, self.h = w, h end
function M:ClearAllPoints() self.points = {} end
function M:SetPoint(point, rel, relPoint, x, y)
  assert(type(point) == "string", "SetPoint: a point")
  if type(rel) == "number" then rel, relPoint, x, y = self.parent, point, rel, relPoint end
  if rel == nil then rel, relPoint, x, y = self.parent, point, 0, 0 end
  assert(type(rel) == "table" and type(relPoint) == "string", "SetPoint: frame, point")
  self.points[#self.points + 1] = { point, rel, relPoint, x or 0, y or 0 }
end
function M:SetAllPoints(rel)
  rel = rel or self.parent
  self.points = { { "TOPLEFT", rel, "TOPLEFT", 0, 0 }, { "BOTTOMRIGHT", rel, "BOTTOMRIGHT", 0, 0 } }
end
function M:CreateTexture() return widget("Texture", nil, self) end
function M:CreateFontString() return widget("FontString", nil, self) end
function M:CreateMaskTexture() return widget("MaskTexture", nil, self) end
function M:SetTexture(v) self.texture = v end
function M:SetColorTexture(r, g, b, a) self.color = { r, g, b, a } end
function M:AddMaskTexture(m) assert(type(m) == "table" and m.kind == "MaskTexture") end
function M:SetText(s) self.text = s end
function M:SetTextColor(r, g, b) assert(type(r) == "number" and type(g) == "number" and type(b) == "number") self.tc = { r, g, b } end
function M:SetJustifyH() end
function M:SetWordWrap() end
function M:GetStringWidth() return #(self.text or "") * (self.fsize or 12) * 0.56 end
function M:HookScript(k, fn) self.scripts[k] = fn end
function M:IsVisible() return self.shown end
function M:GetNormalTexture() return self.normal end
function M:Show() self.shown = true if self.scripts.OnShow then self.scripts.OnShow(self) end end
function M:Hide() self.shown = false if self.scripts.OnHide then self.scripts.OnHide(self) end end

-- what Skins.lua gives the block
T = { border = { 0.2, 0.2, 0.22 }, text = { 1, 1, 1 }, textDim = { 0.6, 0.6, 0.65 } }
CIRCLE = "circle"
CreateFrame = function(kind, name, parent) return widget(kind, name, parent) end
function fade(o) if o then FADED[o] = true end end
function ours(f) f.__muiOurs = true return f end
ns = {}
function ns:SetFont(fs, size) assert(type(fs) == "table" and type(size) == "number") fs.fsize = size end
function ns.BandNoise(band, radius, top) assert(band and radius and top == true) end
function ns.RoundedRect(f, sub, inset, radius, r, g, b, a)
  assert(type(f) == "table" and type(sub) == "number" and type(inset) == "number" and type(radius) == "number")
  assert(type(r) == "number" and type(g) == "number" and type(b) == "number" and type(a) == "number", "RoundedRect: a colour")
  local box = { f = f, inset = inset, col = { r, g, b, a } }
  f.boxes = f.boxes or {}
  f.boxes[#f.boxes + 1] = box
  return function(nr, ng, nb, na) box.col = { nr, ng, nb, na } end
end
HOOKS = {}
function hooksecurefunc(name, fn) assert(type(name) == "string" and type(fn) == "function") HOOKS[name] = fn end
function SetPortraitTexture(tex, unit) assert(type(tex) == "table" and tex.kind == "Texture") PORTRAITS[unit] = tex end
function TradeFrame_Update() end

-- The game's window, as its file lays it out.
TradeFrame = widget("Frame", "TradeFrame")
TradeFrame.w, TradeFrame.h, TradeFrame.level = 344, 446, 10
TradeFrame.points = { { "TOPLEFT", TradeFrame, "TOPLEFT", 0, 0 } }
TradeFrame.RecipientOverlay = widget("Frame", nil, TradeFrame)
TradeFrame.RecipientOverlay.portrait = widget("Texture", nil, TradeFrame.RecipientOverlay)
TradeFrame.RecipientOverlay.portraitFrame = widget("Texture", nil, TradeFrame.RecipientOverlay)
local names = widget("Frame", nil, TradeFrame)
for _, k in ipairs({ "TradeFramePlayerNameText", "TradeFrameRecipientNameText", "TradeFramePlayerEnchantText", "TradeFrameRecipientEnchantText" }) do
  widget("FontString", k, names)
end
TradeFramePlayerNameText.text, TradeFrameRecipientNameText.text = "Tester", "Averyverylongname"
for _, k in ipairs({ "TradePlayerItemsInset", "TradeRecipientItemsInset", "TradePlayerEnchantInset",
                     "TradeRecipientEnchantInset", "TradePlayerInputMoneyInset", "TradeRecipientMoneyInset" }) do
  local i = widget("Frame", k, TradeFrame)
  i.NineSlice, i.Bg = widget("Frame", nil, i), widget("Texture", nil, i)
end
for _, k in ipairs({ "TradeHighlightPlayer", "TradeHighlightRecipient", "TradeHighlightPlayerEnchant", "TradeHighlightRecipientEnchant" }) do
  local h = widget("Frame", k, TradeFrame)
  h.shown = false
  for _ = 1, 3 do widget("Texture", nil, h) end
end
local X0 = { Player = 14, Recipient = 182 }
for _, who in ipairs({ "Player", "Recipient" }) do
  for i = 1, 7 do
    local key = "Trade" .. who .. "Item" .. i
    local s = widget("Frame", key, TradeFrame)
    s.w, s.h = 153, 37
    if i == 1 then s:SetPoint("TOPLEFT", TradeFrame, "TOPLEFT", X0[who], -89)
    else s:SetPoint("TOPLEFT", _G["Trade" .. who .. "Item" .. (i - 1)], "BOTTOMLEFT", 0, i == 7 and -28 or -7) end
    s.SlotTexture = widget("Texture", key .. "SlotTexture", s)
    widget("Texture", key .. "NameFrame", s)
    widget("FontString", key .. "Name", s)
    if i == 7 then s.mark = widget("Texture", nil, s) end
    local b = widget("Button", key .. "ItemButton", s)
    b.normal = widget("Texture", nil, b)
  end
end
widget("Frame", "TradeRecipientMoneyFrame", TradeFrame).points = { { "TOPRIGHT", TradeFrame, "TOPRIGHT", -5, -64 } }
-- (closed to addons by the game's own OnLoad)
local money = widget("Frame", "TradePlayerInputMoneyFrame", TradeFrame)
money.shut = true
for _, c in ipairs({ "Gold", "Silver", "Copper" }) do widget("EditBox", "TradePlayerInputMoneyFrame" .. c, money).shut = true end

-- Where a frame is, from its anchors (y grows downward from the window's top: 0 .. -446).
local function pt(r, name)
  local x = name:find("LEFT") and r[1] or name:find("RIGHT") and r[2] or (r[1] + r[2]) / 2
  local y = name:find("TOP") and r[3] or name:find("BOTTOM") and r[4] or (r[3] + r[4]) / 2
  return x, y
end
function rect(w)
  if w == TradeFrame then return { 0, 344, 0, -446 } end
  local p = w.points
  assert(#p > 0, "no anchor: " .. tostring(w.name or w.kind))
  if #p >= 2 then
    local l, t, r, b
    for _, a in ipairs(p) do
      local x, y = pt(rect(a[2]), a[3])
      x, y = x + a[4], y + a[5]
      if a[1]:find("LEFT") then l = x end
      if a[1]:find("RIGHT") then r = x end
      if a[1]:find("TOP") then t = y end
      if a[1]:find("BOTTOM") then b = y end
    end
    return { l, r, t, b }
  end
  local a = p[1]
  local x, y = pt(rect(a[2]), a[3])
  x, y = x + a[4], y + a[5]
  local wd, ht = w.w or 0, w.h or 0
  local l = a[1]:find("LEFT") and x or a[1]:find("RIGHT") and x - wd or x - wd / 2
  local t = a[1]:find("TOP") and y or a[1]:find("BOTTOM") and y + ht or y + ht / 2
  return { l, l + wd, t, t - ht }
end
-- A row's plate: the row's place, grown by its widest box.
function plate(key)
  local s, r = _G[key], rect(_G[key])
  local g = 0
  for _, b in ipairs(s.boxes or {}) do g = math.max(g, -b.inset) end
  return { r[1] - g, r[2] + g, r[3] + g, r[4] - g }
end
function cards()
  local out = {}
  for _, w in ipairs(ALL) do
    if w.parent == TradeFrame and w.__muiOurs and w.boxes and #w.points == 2 and w.points[2][1] == "BOTTOMRIGHT" then out[#out + 1] = w end
  end
  return out
end
function edgeOf(c) return c.boxes[1].col end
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
    r = lua.eval(expr)
    return [r[i] for i in range(1, 5)]

ok, err = lua.eval('(function() local ok, e = pcall(DRESS, TradeFrame) return ok, tostring(e) end)()')
check('the dress runs to its end', ok is True, err)
check('nothing closed to addons was touched', len(G.TOUCHED_SHUT) == 0, [G.TOUCHED_SHUT[i] for i in range(1, len(G.TOUCHED_SHUT) + 1)])

cs = lua.eval('cards()')
cards = [R('rect(cards()[%d])' % i) for i in range(1, len(cs) + 1)]
check('four cards', len(cards) == 4, cards)
def inside(inner, outer, pad=1):
    return inner[0] >= outer[0] + pad and inner[1] <= outer[1] - pad and inner[2] <= outer[2] - pad and inner[3] >= outer[3] + pad
def home(key):
    p = R('plate(%r)' % key)
    return [c for c in cards if inside(p, c)]
bad = []
for who in ('Player', 'Recipient'):
    for i in range(1, 8):
        if len(home('Trade%sItem%d' % (who, i))) != 1:
            bad.append((who, i, R('plate(%r)' % ('Trade%sItem%d' % (who, i)))))
check('every row lies inside one card, clear of its edge', not bad, (bad, cards))
l = R('plate("TradePlayerItem1")'); r = R('plate("TradeRecipientItem1")')
cl = home('TradePlayerItem1')[0]; cr = home('TradeRecipientItem1')[0]
check('both columns sit alike in their cards', abs((l[0] - cl[0]) - (r[0] - cr[0])) <= 1 and abs((cl[1] - l[1]) - (cr[1] - r[1])) <= 1,
      (l, cl, r, cr))
check('rows do not touch one another', R('plate("TradePlayerItem1")')[3] > R('plate("TradePlayerItem2")')[2])
check('the cards do not overlap', all(a is b or a[1] <= b[0] or b[1] <= a[0] or a[3] >= b[2] or b[3] >= a[2] for a in cards for b in cards), cards)
check('the cards start below the band', all(c[2] <= -55 for c in cards), cards)
check('the cards end above the buttons', all(c[3] >= -419 for c in cards), cards)

mr = lua.eval('TradeRecipientMoneyFrame.points[1]')
check("their money ends inside their card", mr[1] == 'TOPRIGHT' and cr[0] < mr[4] <= cr[1] - 4 and cr[3] < mr[5] < cr[2], (mr[4], mr[5], cr))

# The stock art on the rows is taken out, ours is not.
check('slot art faded', lua.eval('FADED[TradePlayerItem3.SlotTexture] and FADED[TradePlayerItem3NameFrame] and FADED[TradeRecipientItem7.mark] and FADED[TradePlayerItem1ItemButton.normal]') is True)
check('our own row textures are not faded', lua.eval('(function() for o in pairs(FADED) do if o.parent == TradePlayerItem1 and o ~= TradePlayerItem1.SlotTexture and o ~= TradePlayerItem1NameFrame then return false end end return true end)()') is True)
check('inset art faded, no general card', lua.eval('FADED[TradePlayerItemsInset.NineSlice] and TradePlayerItemsInset.__muiCard') is True)

# Names: in the band, clear of each other and of the close button; a long one shrinks.
pn, rn = R('rect(TradeFramePlayerNameText)'), R('rect(TradeFrameRecipientNameText)')
check('names in the band', pn[2] <= -8 and rn[2] <= -8 and pn[2] > -30)
check('your name ends before theirs begins', pn[1] <= 175 and rn[0] >= 175, (pn, rn))
check("their name ends short of the close button", rn[1] <= 344 - 28, rn)
check('a long name gets smaller letters', G.TradeFrameRecipientNameText.fsize < G.TradeFramePlayerNameText.fsize == 13,
      (G.TradeFrameRecipientNameText.fsize, G.TradeFramePlayerNameText.fsize))
check('portraits asked for: you and the other', lua.eval('PORTRAITS.player ~= nil and PORTRAITS.NPC ~= nil') is True)
lua.execute('PORTRAITS = {} HOOKS.TradeFrame_Update()')
check('and again whenever the game fills the window', lua.eval('PORTRAITS.player ~= nil and PORTRAITS.NPC ~= nil') is True)

# "Accepted": the game shows its highlight frame; our card and line follow.
lua.execute('''subOf = function(words) for _, w in ipairs(ALL) do if w.kind == "FontString" and w.__muiOurs and (w.text == words or w.was == words) then w.was = words return w end end end
yours, theirs = subOf("Your offer"), subOf("Their offer")''')
check('lines under the names', G.yours is not None and G.theirs is not None)
def edge_green(i):
    c = lua.eval('edgeOf(cards()[%d])' % i)
    return c[2] > 0.8 and c[1] < 0.5
def which(key):
    k = home(key)[0]
    return cards.index(k) + 1
iL, iR, iLe, iRe = which('TradePlayerItem1'), which('TradeRecipientItem1'), which('TradePlayerItem7'), which('TradeRecipientItem7')
check('at rest: no card is green', not any(edge_green(i) for i in (iL, iR, iLe, iRe)))
lua.execute('TradeHighlightRecipient:Show() TradeHighlightRecipientEnchant:Show()')
check('they accept: their two cards turn green, yours do not', edge_green(iR) and edge_green(iRe) and not edge_green(iL) and not edge_green(iLe))
check('they accept: the line says so', G.theirs.text == 'Accepted' and G.yours.text == 'Your offer', (G.theirs.text, G.yours.text))
lua.execute('TradeHighlightPlayer:Show() TradeHighlightPlayerEnchant:Show()')
check('you accept too: all four', all(edge_green(i) for i in (iL, iR, iLe, iRe)) and G.yours.text == 'Accepted')
lua.execute('for _, k in ipairs({ "TradeHighlightPlayer", "TradeHighlightRecipient", "TradeHighlightPlayerEnchant", "TradeHighlightRecipientEnchant" }) do _G[k]:Hide() end')
check('offer changed: back to plain', not any(edge_green(i) for i in (iL, iR, iLe, iRe)) and G.theirs.text == 'Their offer' and G.yours.text == 'Your offer')
check('the green art of the game is faded', lua.eval('(function() for _, r in ipairs(TradeHighlightPlayer.regions) do if not FADED[r] then return false end end return true end)()') is True)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
