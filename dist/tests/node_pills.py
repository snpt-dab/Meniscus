"""The gathering-node lists on the world map, tried outside the game.

Reported with a picture of the map (0.1.862): three pills on the band under
the map and none for a herb with nine rings on that very map; the band had
room for three of six kinds. 0.1.870 made it one list pill ("none of the
node pills are shown; i like the flyout only, with a node pill only shown
if it's selected from the list").

Since 0.1.871 (the player: "let's sort it instead by multiple flyouts for
herbs, mineral deposits, and treasure") there is a list pill for each of
those that has something on the open map, and treasure is remembered at all
(until then only what Mining and herb gathering came off on was kept).

Extras.lua's node code (from "local NODE_SPELL" to the flight timer) is run
whole against a stand-in map and game, with the addon's real menu out of
Theme.lua. A pill is as wide as its words (as ns.Pill makes it).

What is checked: no kind has a pill until it is picked; every kind on the
map is a line of its own sort's list, once, in order; a list opens upward;
a kind picked is shown alone and gets the only kind pill, after the list
pills; picked again, or its pill clicked, everything comes back. Every line
carries the mark and colour its kind has as a pill. Short of room the list
pills keep their marks and lose their words. Then the remembering: an
opening cast and an object's loot make a treasure node; a quest's crate, a
catch, a herb's own loot and a late or missing cast do not.

    PYTHONPATH=<folder with lupa> python dist/tests/node_pills.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
SRC = io.open(os.path.join(ADDON, 'Extras.lua'), encoding='utf-8').read()
THEME = io.open(os.path.join(ADDON, 'Theme.lua'), encoding='utf-8').read()
BLOCK = SRC[SRC.index('local NODE_SPELL = {'):SRC.index('-- ── Flight timer')]
MENU = THEME[THEME.index('-- ── Dropdown (shared, 0.1.818)'):THEME.index('-- ── end of the dropdown')]

n, fails = [0], []


def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' | got ' + str(got)))


HEAD = r'''
FRAMES, PILLS, NOFILE = {}, {}, {}
local function noop() end
function widget(parent)
  local w = { parent = parent, shown = true, scripts = {}, w = 0, h = 0 }
  function w:Show() self.shown = true end
  function w:Hide() if self.shown and self.scripts.OnHide then self.shown = false self.scripts.OnHide(self) end self.shown = false end
  function w:SetShown(s) if s then self:Show() else self:Hide() end end
  function w:IsShown() return self.shown end
  function w:SetScript(s, f) self.scripts[s] = f end
  function w:SetSize(a, b) self.w, self.h = a, b end
  function w:SetWidth(a) self.w = a end
  function w:SetHeight(a) self.h = a end
  function w:GetWidth() return self.w end
  function w:GetHeight() return self.h end
  function w:GetSize() return self.w, self.h end
  function w:GetScale() return 1 end
  function w:SetText(t) self.text = t end
  function w:SetTextColor(r, g, b) self.tc = { r, g, b } end
  function w:GetStringWidth() return #tostring(self.text or "") * 4.5 end
  function w:SetTexture(t) if NOFILE[t] then return false end self.tex = t end
  function w:SetVertexColor(r, g, b, a) self.vc = { r, g, b, a } end
  function w:CreateTexture() return widget(self) end
  function w:CreateFontString() return widget(self) end
  function w:GetParent() return self.parent end
  function w:SetFrameLevel(l) self.level = l end
  function w:GetFrameLevel() return self.level or 1 end
  function w:ClearAllPoints() self.pt = nil end
  function w:SetPoint(p, rel, rp, x, y) self.pt = self.pt or { p, rel, rp, x, y } end
  function w:RegisterEvent(e) self.events = self.events or {} self.events[e] = true end
  function w:RegisterUnitEvent(e) self.events = self.events or {} self.events[e] = true end
  function w:EnableMouse(on) self.mouse = on end
  return setmetatable(w, { __index = function(_, k) if type(k) == "string" and k:match("^%u") then return noop end end })
end
function CreateFrame(kind, name, parent) local w = widget(parent) FRAMES[#FRAMES + 1] = w return w end
UIParent = widget()
function wipe(t) for k in pairs(t) do t[k] = nil end return t end
MEDIA = "M/"
T = { border = { 0.2, 0.2, 0.2 }, text = { 0.9, 0.9, 0.9 }, accent = { 0.3, 0.6, 0.9 } }
Theme = T
PILL_OFF, PILL_HOVER = { 0.15, 0.15, 0.17, 1 }, { 0.21, 0.21, 0.24, 1 }
MinimalUIDB = {}
ns = { version = "test" }
function ns:SetFont() end
function ns.RoundedRect() return noop end
-- a pill as Theme.lua makes it: as wide as its words and its padding, 44 at least
function ns.Pill(parent, label, onClick, opts)
  local b = widget(parent)
  b.fs = widget(b)
  b.pad = opts.pad or 24
  function b:SetLabel(l) self.label = l self.fs.text = l self.w = math.max(#l * 4.5 + self.pad, 44) end
  function b:Repaint() end
  b.scripts.OnClick = onClick
  b:SetLabel(label or "")
  PILLS[#PILLS + 1] = b
  return b
end
GameTooltip = widget()
function secret() return false end
function num(v) return type(v) == "number" end
-- ns.Call: the results, or nothing where there is no such call or it raised
function call(f, ...)
  if not f then return end
  local r = { pcall(f, ...) }
  if r[1] then return unpack(r, 2) end
end
EX = { db = {} }
-- the map: a place in the world is its thousandth on the open map
MAPID, HOSTW, FOOT_ON = 1429, 650, true
canvas = widget()
canvas.w, canvas.h = 1000, 700
host = widget()
function host:GetWidth() return HOSTW end
host.Child = canvas
WorldMapFrame = widget()
WorldMapFrame.ScrollContainer = host
function WorldMapFrame:GetMapID() return MAPID end
function CreateVector2D(a, b) return { x = a, y = b } end
C_Map = { GetMapPosFromWorldPos = function(inst, v, map)
  if inst ~= 0 then return nil end
  return map, { GetXY = function() return v.x / 1000, v.y / 1000 end }
end }
foot = widget()
foot.modeHooks = {}
function foot.IsOn() return FOOT_ON end
function ns.MapFooter() return foot end
DB = { nodes = { [0] = {} } }
function nodes(list)
  DB.nodes[0] = {}
  local k = 0
  for i = 1, #list, 3 do
    for _ = 1, list[i + 2] do
      k = k + 1
      DB.nodes[0][k] = { 10 + k * 7, 10 + (k * 13) % 900, list[i], list[i + 1] }
    end
  end
end
-- the game, for what is remembered: a clock, a place, spells by number, a loot window
NOW, POS, FISHING, LOOT = 100, { 100, 200, 0 }, false, {}
function GetTime() return NOW end
function UnitPosition() if not POS then return nil end return POS[2], POS[1], 0, POS[3] end
SPELLS = { "Opening", "Opening - No Text", "Mining", "Herb Gathering", "Smite" }
C_Spell = { GetSpellName = function(id) return SPELLS[id] end }
function GetNumLootItems() return #LOOT end
function GetLootSourceInfo(slot) if LOOT.raise then error("no") end return LOOT[slot].src, 1 end
function GetLootSlotInfo(slot) return "tex", "thing", 1, nil, 1, false, LOOT[slot].quest end
function IsFishingLoot() return FISHING end
Minimap = widget()
'''

TAIL = r'''
BUILD, RECORD = buildNodeMap, buildNodes
function build()
  OKB, ERRB = pcall(BUILD, DB)
  for _, f in ipairs(FRAMES) do if f.parent == canvas and f.scripts.OnUpdate then LAYER = f end end
  HIDE = PILLS[1]
end
-- the whole of it, as the addon starts it: what is remembered, then the map
function record()
  MinimalUIDB.nodes = {}
  OKR, ERRR = pcall(RECORD)
  for _, f in ipairs(FRAMES) do
    if f.parent == canvas and f.scripts.OnUpdate then LAYER = f end
    if f.scripts.OnEvent and f.events and f.events.UNIT_SPELLCAST_SUCCEEDED then EV = f end
  end
  HIDE = PILLS[1]
end
function tick() LAYER.scripts.OnUpdate(LAYER, 1) end
function send(e, ...) return pcall(EV.scripts.OnEvent, EV, e, ...) end
function cast(id, target, other)
  send("UNIT_SPELLCAST_SENT", "player", target, other or ("g" .. id), id)
  return send("UNIT_SPELLCAST_SUCCEEDED", "player", "g" .. id, id)
end
function loot(list) LOOT = list return send("LOOT_OPENED", true, false) end
OBJ, QUEST, BEAST = { src = "GameObject-0-1-2" }, { src = "GameObject-0-1-2", quest = true }, { src = "Creature-0-1-2" }
function kept() local o = {} for _, n in ipairs(MinimalUIDB.nodes[0] or {}) do o[#o + 1] = n[3] .. ":" .. tostring(n[4]) .. "@" .. n[1] .. "," .. n[2] end return table.concat(o, "|") end
function said(what) local t = MinimalUIDB.treasure return t and t.n and t.n[what] or 0 end

function shownPills() local o = {} for _, p in ipairs(PILLS) do if p.shown and p ~= HIDE then o[#o + 1] = p end end return o end
-- what follows the hide pill along the band, each pill hung on the one before
function rowPills()
  local o, prev = {}, HIDE
  for _ = 1, 12 do
    local nxt
    for _, p in ipairs(shownPills()) do
      if p.pt and p.pt[1] == "LEFT" and p.pt[2] == prev and p.pt[3] == "RIGHT" and p.pt[4] == (prev == HIDE and 10 or 6) then nxt = p end
    end
    if not nxt then break end
    o[#o + 1] = nxt
    prev = nxt
  end
  return o
end
-- a pill in words: a list pill its word ("<Herbs>" with the mark alone), the kind's pill "*Name  9"
function says(p)
  if p.word then
    if p.bare then return (p.label == "" and "<" or "?<") .. p.word .. ">" end
    return p.label == p.word and p.word or ("?" .. tostring(p.label))
  end
  return (p.selected and "*" or "") .. tostring(p.label)
end
function row() local o = {} for _, p in ipairs(rowPills()) do o[#o + 1] = says(p) end return table.concat(o, "|") end
function all() local o = {} for _, p in ipairs(shownPills()) do o[#o + 1] = says(p) end table.sort(o) return table.concat(o, "|") end
function chained() return #rowPills() == #shownPills() end
function listPill(word) for _, p in ipairs(shownPills()) do if p.word == word then return p end end end
function kindPill() for _, p in ipairs(shownPills()) do if not p.word then return p end end end
-- the column over the map's corner, from the top down: "word@height"
function column()
  local list = shownPills()
  table.sort(list, function(a, b) return (a.pt and a.pt[5] or 0) > (b.pt and b.pt[5] or 0) end)
  local o = {}
  for _, p in ipairs(list) do o[#o + 1] = says(p) .. "@" .. tostring(p.pt and p.pt[1] == "BOTTOMLEFT" and p.pt[2] == host and p.pt[4] == 10 and p.pt[5]) end
  return table.concat(o, "|")
end
function used() local s = 0 for _, p in ipairs(rowPills()) do s = s + p.w + 6 end return s end
function room() return HOSTW - 250 - HIDE.w end
function menuRows() local o = {} for _, f in ipairs(FRAMES) do if f.dot and f.text and f.key ~= nil and f.shown and f.parent ~= canvas then o[#o + 1] = f end end return o end
function menuOpen() local r = menuRows() return #r > 0 and r[1].parent.shown or false end
function menuSays() if not menuOpen() then return "" end local o = {} for _, r in ipairs(menuRows()) do o[#o + 1] = tostring(r.text.text) end return table.concat(o, "|") end
function menuAt() local r = menuRows() local m = r[1] and r[1].parent return m and m.pt end
function menuOwner() local r = menuRows() local m = r[1] and r[1].parent return m and m.owner end
function pickRow(key) for _, r in ipairs(menuRows()) do if r.key == key then r.scripts.OnClick(r) return true end end end
function click(p) p.scripts.OnClick(p) end
-- the lines written in the accent's colour (the one chosen)
function chosen()
  local o = {}
  for _, r in ipairs(menuRows()) do if r.text.tc and r.text.tc[1] == T.accent[1] and r.text.tc[3] == T.accent[3] then o[#o + 1] = tostring(r.key) end end
  return table.concat(o, "|")
end
-- a line's or a pill's mark in words: "Name=file:r,g,b"
function tintOf(t) if not t then return "none" end return string.format("%.2f,%.2f,%.2f", t[1], t[2], t[3]) end
function markOf(p) return tostring(p.dot.tex) .. ":" .. tintOf(p.dot.vc) end
function rowMarks()
  local o = {}
  for _, r in ipairs(menuRows()) do
    o[#o + 1] = tostring(r.key) .. "=" .. (r.icon.shown and (tostring(r.icon.tex) .. ":" .. tintOf(r.icon.vc)) or "none") .. (r.dot.shown and "+dot" or "")
  end
  return table.concat(o, "|")
end
function dots() local c = 0 for _, f in ipairs(FRAMES) do if f.parent == LAYER and f.shown and f.tex then c = c + 1 end end return c end
-- The mouse on the map (0.1.914): what the game says it is on (FOCUS: the
-- bare canvas), where the cursor is in parts of the canvas (CUR), and a
-- tooltip that keeps its owner, its words and whether it is up.
FOCUS, OVER, CUR, SCALE = true, true, nil, 1
function host:IsMouseMotionFocus() return FOCUS end
function host:IsMouseOver() return OVER end
function canvas:GetScale() return SCALE end
function WorldMapFrame:GetNormalizedCursorPosition() if CUR then return CUR[1], CUR[2] end end
TIP = { up = false, hides = 0, shows = 0 }
SAID = {}
function GameTooltip:SetOwner(o) TIP.owner = o TIP.up = false SAID = {} end
function GameTooltip:IsOwned(o) return TIP.owner == o end
function GameTooltip:SetText(t) SAID[#SAID + 1] = t end
function GameTooltip:AddLine(t) SAID[#SAID + 1] = t end
function GameTooltip:Show() TIP.up = true TIP.shows = TIP.shows + 1 end
function GameTooltip:Hide() TIP.up = false TIP.owner = nil TIP.hides = TIP.hides + 1 end
function tipSays() return TIP.up and table.concat(SAID, "|") or "" end
function dot(i) local k = 0 for _, f in ipairs(FRAMES) do if f.parent == LAYER and f.shown and f.tex then k = k + 1 if k == i then return f end end end end
-- (the cursor put dx, dy canvas units off a mark's middle, then a look)
function mouseAt(i, dx, dy)
  local f = dot(i)
  CUR = { f.px + (dx or 0) / canvas.w, f.py + (dy or 0) / canvas.h }
  tick()
  return tipSays()
end
function mouseOff() CUR = { 0.999, 0.999 } tick() return tipSays() end
function dotSays(i)
  local f = dot(i)
  local said = mouseAt(i)
  mouseOff()
  return tostring(f.tex.tex) .. "|" .. said
end
-- (does anything among the marks take the mouse, or listen for it)
function mouseTakers()
  local c = 0
  for _, f in ipairs(FRAMES) do
    if f.parent == LAYER and f.tex and (f.mouse ~= false or f.scripts.OnEnter or f.scripts.OnLeave or f.scripts.OnMouseUp or f.scripts.OnMouseDown) then c = c + 1 end
  end
  return c
end
'''

ELWYNN = '{ "herb", "Peacebloom", 9, "herb", "Silverleaf", 9, "herb", "Earthroot", 9, "herb", "Mageroyal", 1, "herb", "Wilted Peacebloom", 3, "herb", "Stunted Silverleaf", 2 }'
ALL6 = sorted(['Earthroot  9', 'Mageroyal  1', 'Peacebloom  9', 'Silverleaf  9', 'Stunted Silverleaf  2', 'Wilted Peacebloom  3'])
KINDS = ['Earthroot', 'Mageroyal', 'Peacebloom', 'Silverleaf', 'Stunted Silverleaf', 'Wilted Peacebloom']
MIXED = '{ "ore", "Tin Vein", 2, "treasure", "Battered Chest", 2, "herb", "Peacebloom", 4, "ore", "Copper Vein", 3, "herb", "Earthroot", 1, "treasure", "Solid Chest", 1 }'
RING, DIAMOND, SQUARE = 'M/micro_node.tga', 'M/micro_node_ore.tga', 'M/micro_node_chest.tga'


def world(width=650, foot=True, data=ELWYNN, pre='', start='build()'):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(HEAD)
    lua.execute(MENU)
    lua.execute(BLOCK + TAIL)
    lua.execute('HOSTW, FOOT_ON = %d, %s nodes(%s) %s %s tick()' % (width, 'true' if foot else 'false', data, pre, start))
    return lua


def lines(lua, word):
    """the lines of one list, as written"""
    if not lua.eval('listPill("%s") ~= nil' % word):
        return None
    lua.execute('click(listPill("%s"))' % word)
    got = [p for p in lua.eval('menuSays()').split('|') if p]
    lua.execute('ns.CloseMenu()')
    return got


def marks(lua, word):
    lua.execute('click(listPill("%s"))' % word)
    got = [m.split('=') for m in lua.eval('rowMarks()').split('|') if m]
    lua.execute('ns.CloseMenu()')
    return got


def pick(lua, word, key):
    lua.execute('click(listPill("%s")) PICKED = pickRow("%s") tick()' % (word, key))


# ── 1. the map of the report: herbs alone ──────────────────────────────────
lua = world()
check('the map is built', lua.eval('OKB') is True, lua.eval('tostring(ERRB)'))
check('thirty-three rings on the map', lua.eval('dots()') == 33, lua.eval('dots()'))
check('one pill, "Herbs": no kind has a pill, and no list for what the map has none of', lua.eval('all()') == 'Herbs', lua.eval('all()'))
check('every kind on the map is a line of its list, once, in the order of the alphabet', lines(lua, 'Herbs') == ALL6, lines(lua, 'Herbs'))
check('the herb of the first report is listed, with its nine', 'Silverleaf  9' in lines(lua, 'Herbs'))
check('it stands right after the hide pill', lua.eval('row()') == 'Herbs', lua.eval('row()'))
check('the list pill has the herbs\' ring in the herbs\' green', lua.eval('markOf(listPill("Herbs"))') == RING + ':0.50,0.85,0.45', lua.eval('markOf(listPill("Herbs"))'))
check('on record: six kinds, one list, no pill', (lua.eval('MinimalUIDB.nodemap.kinds'), lua.eval('MinimalUIDB.nodemap.lists'), lua.eval('MinimalUIDB.nodemap.pills')) == (6, 1, 0),
      (lua.eval('MinimalUIDB.nodemap.kinds'), lua.eval('MinimalUIDB.nodemap.lists'), lua.eval('MinimalUIDB.nodemap.pills')))

# ── 2. a list ───────────────────────────────────────────────────────────────
lua.execute('click(listPill("Herbs"))')
at = lua.eval('menuAt()')
check('a click on it opens the list', lua.eval('menuOpen()') is True and lua.eval('menuSays()') == '|'.join(ALL6), lua.eval('menuSays()'))
check('... upward, from the pill\'s left end (the band is the window\'s foot)', at is not None and at[1] == 'BOTTOMLEFT' and lua.eval('menuAt()[2] == listPill("Herbs")') and at[3] == 'TOPLEFT'
      and at[5] > 0, at and (at[1], at[3], at[5]))
check('... no line written as the chosen one', lua.eval('chosen()') == '', lua.eval('chosen()'))
lua.execute('click(listPill("Herbs"))')
check('a second click closes it', lua.eval('menuOpen()') is False)
pick(lua, 'Herbs', 'Silverleaf')
check('a kind picked from the list is the one shown', lua.eval('PICKED') is True and lua.eval('EX.db.nodeOnly') == 'Silverleaf' and lua.eval('EX.db.nodeOnlyKind') == 'herb',
      (lua.eval('EX.db.nodeOnly'), lua.eval('EX.db.nodeOnlyKind')))
check('... only its nine rings are on the map', lua.eval('dots()') == 9, lua.eval('dots()'))
check('... it has a pill now, the only one, marked, AFTER the list pill (which has not moved)', lua.eval('row()') == 'Herbs|*Silverleaf  9' and lua.eval('chained()') is True, lua.eval('row()'))
check('... the list is closed', lua.eval('menuOpen()') is False)
check('... and still holds all six', lines(lua, 'Herbs') == ALL6, lines(lua, 'Herbs'))
lua.execute('click(listPill("Herbs"))')
check('... the kind looked at written in the accent\'s colour, and only that one', lua.eval('chosen()') == 'Silverleaf', lua.eval('chosen()'))
lua.execute('ns.CloseMenu()')
check('... inside the band\'s room', lua.eval('used()') <= lua.eval('room()'), (lua.eval('used()'), lua.eval('room()')))
check('... on record: one pill', lua.eval('MinimalUIDB.nodemap.pills') == 1, lua.eval('MinimalUIDB.nodemap.pills'))
pick(lua, 'Herbs', 'Earthroot')
check('another kind picked takes its place: still one kind pill', lua.eval('row()') == 'Herbs|*Earthroot  9' and lua.eval('dots()') == 9, lua.eval('row()'))
pick(lua, 'Herbs', 'Earthroot')
check('the kind looked at, picked again: everything, and no kind pill', lua.eval('EX.db.nodeOnly') is None and lua.eval('EX.db.nodeOnlyKind') is None and lua.eval('dots()') == 33
      and lua.eval('all()') == 'Herbs', (lua.eval('EX.db.nodeOnly'), lua.eval('all()')))
pick(lua, 'Herbs', 'Mageroyal')
lua.execute('click(kindPill()) tick()')
check('a click on the kind\'s pill: everything again, and no kind pill', lua.eval('EX.db.nodeOnly') is None and lua.eval('EX.db.nodeOnlyKind') is None and lua.eval('dots()') == 33
      and lua.eval('all()') == 'Herbs' and lua.eval('row()') == 'Herbs', (lua.eval('all()'), lua.eval('dots()')))
check('... the list has all six still', lines(lua, 'Herbs') == ALL6)

# a list left open does not outlive what it speaks of
lua.execute('click(listPill("Herbs")) MAPID = 1430 tick()')
check('another map: the open list is put away', lua.eval('menuOpen()') is False)
lua.execute('MAPID = 1429 tick() click(listPill("Herbs"))')
holders = 'for _, f in ipairs(FRAMES) do if f.parent == WorldMapFrame and f.scripts.OnHide then f:Hide() end end'
lua.execute(holders)
check('the nodes hidden: the open list is put away', lua.eval('menuOpen()') is False)
lua.execute('for _, f in ipairs(FRAMES) do if f.parent == WorldMapFrame and f.scripts.OnHide then f:Show() end end')
lua.execute('OTHER = widget(widget()) ns.OpenMenu(OTHER, { { key = "a", label = "First" } }, nil, function() end, 100) MAPID = 1430 tick()')
check('a list of someone else\'s is left open by a change of map', lua.eval('menuOpen()') is True and lua.eval('menuSays()') == 'First', lua.eval('menuSays()'))
lua.execute(holders)
check('... and by the nodes being hidden', lua.eval('menuOpen()') is True)
lua.execute('ns.CloseMenu()')

# the menu itself: under its owner as ever, over it when asked
lua.execute('OTHER = widget(widget()) ns.OpenMenu(OTHER, { { key = "a", label = "First" } }, nil, function() end, 100, true)')
at = lua.eval('menuAt()')
check('the menu, as before: under its owner\'s left end', (at[1], at[3], at[5]) == ('TOPLEFT', 'BOTTOMLEFT', -4), (at[1], at[3], at[5]))
lua.execute('ns.CloseMenu() ns.OpenMenu(OTHER, { { key = "a", label = "First" } }, nil, function() end, 100)')
at = lua.eval('menuAt()')
check('... or its right end', (at[1], at[3], at[5]) == ('TOPRIGHT', 'BOTTOMRIGHT', -4), (at[1], at[3], at[5]))
lua.execute('ns.CloseMenu() ns.OpenMenu(OTHER, { { key = "a", label = "First" } }, nil, function() end, 100, false, true)')
at = lua.eval('menuAt()')
check('... over its right end when asked upward', (at[1], at[3], at[5]) == ('BOTTOMRIGHT', 'TOPRIGHT', 4), (at[1], at[3], at[5]))
lua.execute('ns.CloseMenu()')

# ── 3. herbs, deposits and treasure on one map ─────────────────────────────
lua = world(1200, data=MIXED)
check('three sorts on the map: three list pills in the order asked for, and no kind pill', lua.eval('row()') == 'Herbs|Deposits|Treasure' and lua.eval('chained()') is True, lua.eval('row()'))
check('... thirteen marks on the map', lua.eval('dots()') == 13, lua.eval('dots()'))
check('... each list holds its own sort, by name', (lines(lua, 'Herbs'), lines(lua, 'Deposits'), lines(lua, 'Treasure'))
      == (['Earthroot  1', 'Peacebloom  4'], ['Copper Vein  3', 'Tin Vein  2'], ['Battered Chest  2', 'Solid Chest  1']), (lines(lua, 'Herbs'), lines(lua, 'Deposits'), lines(lua, 'Treasure')))
check('... the list pills: a ring in green, a diamond in amber, a square in pale gold',
      (lua.eval('markOf(listPill("Herbs"))'), lua.eval('markOf(listPill("Deposits"))'), lua.eval('markOf(listPill("Treasure"))'))
      == (RING + ':0.50,0.85,0.45', DIAMOND + ':0.95,0.72,0.32', SQUARE + ':1.00,0.86,0.42'),
      (lua.eval('markOf(listPill("Herbs"))'), lua.eval('markOf(listPill("Deposits"))'), lua.eval('markOf(listPill("Treasure"))')))
check('... on record: six kinds, three lists', (lua.eval('MinimalUIDB.nodemap.kinds'), lua.eval('MinimalUIDB.nodemap.lists')) == (6, 3))
lua.execute('click(listPill("Deposits"))')
check('each list opens over its own pill', lua.eval('menuOwner() == listPill("Deposits")') and lua.eval('menuAt()[2] == listPill("Deposits")'))
lua.execute('click(listPill("Treasure"))')
check('... a click on another list pill opens that one', lua.eval('menuOpen()') is True and lua.eval('menuOwner() == listPill("Treasure")') and lua.eval('menuSays()') == 'Battered Chest  2|Solid Chest  1',
      lua.eval('menuSays()'))
lua.execute('MAPID = 1430 tick()')
check('... another map: that one is put away too, whichever list it was', lua.eval('menuOpen()') is False)
got = dict(marks(lua, 'Deposits'))
check('deposits in their list: a diamond each, copper and tin in their own colours', got.get('Copper Vein', '').startswith(DIAMOND + ':') and got.get('Tin Vein', '').startswith(DIAMOND + ':')
      and got.get('Copper Vein') != got.get('Tin Vein'), got)
gotT = dict(marks(lua, 'Treasure'))
check('treasure in its list: a square each, in the one pale gold', gotT == {'Battered Chest': SQUARE + ':1.00,0.86,0.42', 'Solid Chest': SQUARE + ':1.00,0.86,0.42'}, gotT)
gotH = dict(marks(lua, 'Herbs'))
check('herbs in their list: a ring each', all(v.startswith(RING + ':') for v in gotH.values()) and len(gotH) == 2, gotH)
pick(lua, 'Deposits', 'Tin Vein')
check('tin picked: its pill after the three list pills, with the diamond in its line\'s colour', lua.eval('row()') == 'Herbs|Deposits|Treasure|*Tin Vein  2'
      and lua.eval('markOf(kindPill())') == got.get('Tin Vein') and lua.eval('EX.db.nodeOnlyKind') == 'ore', (lua.eval('row()'), lua.eval('markOf(kindPill())')))
check('... two marks on the map', lua.eval('dots()') == 2, lua.eval('dots()'))
lua.execute('click(listPill("Herbs"))')
check('... no line of another list is written as chosen', lua.eval('chosen()') == '', lua.eval('chosen()'))
lua.execute('ns.CloseMenu()')
pick(lua, 'Treasure', 'Battered Chest')
check('a chest picked from the treasure list takes the pill: square, pale gold', lua.eval('row()') == 'Herbs|Deposits|Treasure|*Battered Chest  2'
      and lua.eval('markOf(kindPill())') == SQUARE + ':1.00,0.86,0.42' and lua.eval('EX.db.nodeOnlyKind') == 'treasure' and lua.eval('dots()') == 2, (lua.eval('row()'), lua.eval('markOf(kindPill())')))
check('... its mark on the map is the square, and says what was done there', lua.eval('dotSays(1)') == SQUARE + '|Battered Chest|You opened one here before.', lua.eval('dotSays(1)'))
pick(lua, 'Herbs', 'Peacebloom')
check('... a herb\'s mark says it was gathered', lua.eval('dotSays(1)') == RING + '|Peacebloom|You gathered here before.', lua.eval('dotSays(1)'))
lua = world(1200, data='{ "ore", "Copper Vein", 3, "treasure", "Solid Chest", 1 }')
check('no herbs on the map: deposits and treasure only, in that order', lua.eval('row()') == 'Deposits|Treasure' and lines(lua, 'Herbs') is None, lua.eval('row()'))
lua = world(1200, data='{ "gas", "Windy Cloud", 2, "herb", "Peacebloom", 1 }')
check('a sort of node not known counts with the deposits', lines(lua, 'Deposits') == ['Windy Cloud  2'] and lua.eval('row()') == 'Herbs|Deposits', lua.eval('row()'))
lua = world(1200, data='{ "treasure", nil, 2, "herb", nil, 1, "ore", nil, 1 }'.replace('nil', 'false'))
check('nodes with no name on file go by their sort\'s word', (lines(lua, 'Herbs'), lines(lua, 'Deposits'), lines(lua, 'Treasure')) == (['Herb  1'], ['Ore  1'], ['Treasure  2']),
      (lines(lua, 'Herbs'), lines(lua, 'Deposits'), lines(lua, 'Treasure')))
lua = world(1200, data='{ "treasure", "Silver-bound Chest", 1, "ore", "Silver Vein", 1 }')
check('a chest with an ore\'s word in its name keeps treasure\'s colour', dict(marks(lua, 'Treasure')).get('Silver-bound Chest') == SQUARE + ':1.00,0.86,0.42'
      and dict(marks(lua, 'Deposits')).get('Silver Vein') == DIAMOND + ':1.00,1.00,1.00', (marks(lua, 'Treasure'), marks(lua, 'Deposits')))

# ── 4. the lists' marks ────────────────────────────────────────────────────
# what each kind has as a pill: picked, one at a time
ASPILL = {}
for k in KINDS:
    w = world()
    pick(w, 'Herbs', k)
    if w.eval('kindPill() ~= nil'):
        ASPILL[w.eval('kindPill().key')] = w.eval('markOf(kindPill())')
check('(the stand-in) each kind, picked, has a pill with a ring in a colour', sorted(ASPILL) == KINDS and all(v.startswith(RING + ':') and 'none' not in v for v in ASPILL.values()), ASPILL)
check('(the stand-in) the kinds are not all one colour', len(set(ASPILL.values())) > 1, ASPILL)
lua = world()
got = marks(lua, 'Herbs')
check('every line of the list has a mark', len(got) == 6 and all(not v.startswith('none') for _, v in got), got)
check('... the one its kind has as a pill, in the same colour', dict(got) == ASPILL, [(k, v, ASPILL.get(k)) for k, v in got if ASPILL.get(k) != v])
check('... and no selection dot beside it', not any('+dot' in v for _, v in got), got)
lua.execute('click(listPill("Herbs"))')
check('... 13 wide like a pill\'s, ending before the words begin', lua.eval('menuRows()[1].icon.w') == 13
      and lua.eval('menuRows()[1].icon.pt[2]') + 13 < lua.eval('menuRows()[1].text.pt[2]'), (lua.eval('menuRows()[1].icon.pt[2]'), lua.eval('menuRows()[1].text.pt[2]')))
lua.execute('ns.CloseMenu()')
pick(lua, 'Herbs', 'Silverleaf')
got = marks(lua, 'Herbs')
check('after a pick each line still has its own kind\'s mark, the chosen one too, and no dot', len(got) == 6 and dict(got) == ASPILL, got)
lua = world(1200, data=MIXED, pre='NOFILE["%s"] = true NOFILE["%s"] = true' % (DIAMOND, SQUARE))
got = dict(marks(lua, 'Deposits'))
gotT = dict(marks(lua, 'Treasure'))
check('a game without the diamond\'s and the square\'s files: the ring stands in, in the kind\'s colour', got.get('Copper Vein', '').startswith(RING + ':') and 'none' not in got.get('Copper Vein', 'none')
      and gotT.get('Solid Chest') == RING + ':1.00,0.86,0.42', (got, gotT))
check('... on the list pills too', lua.eval('markOf(listPill("Deposits"))') == RING + ':0.95,0.72,0.32' and lua.eval('markOf(listPill("Treasure"))') == RING + ':1.00,0.86,0.42',
      (lua.eval('markOf(listPill("Deposits"))'), lua.eval('markOf(listPill("Treasure"))')))
# the rows are every list's: one without pictures shows none
lua = world()
marks(lua, 'Herbs')
lua.execute('OTHER = widget(widget()) ns.OpenMenu(OTHER, { { key = "a", label = "First" }, { key = "b", label = "Second" } }, "b", function() end, 100)')
check('a list without pictures, opened on the same rows: none, and its dot on the chosen line', lua.eval('rowMarks()') == 'a=none|b=none+dot', lua.eval('rowMarks()'))
lua.execute('ns.CloseMenu() ns.OpenMenu(OTHER, { { key = "a", label = "First", icon = "M/x.tga" }, { key = "b", label = "Second", icon = "M/y.tga", tint = { 0.5, 0.25, 1 } } }, "b", function() end, 100)')
check('a picture with no colour given is drawn as it is; the chosen line has its picture, no dot', lua.eval('rowMarks()') == 'a=M/x.tga:1.00,1.00,1.00|b=M/y.tga:0.50,0.25,1.00',
      lua.eval('rowMarks()'))
lua.execute('ns.CloseMenu()')

# ── 5. the band's room ─────────────────────────────────────────────────────
# (the stand-in's widths: the hide pill 63; Herbs 58.5, Deposits 72, Treasure 72;
# a list pill with its mark alone 44; "Stunted Silverleaf  2" 130.5)
WORDS = {'Herbs': 58.5, 'Deposits': 72.0, 'Treasure': 72.0}
THREE = MIXED[:-2] + ', "herb", "Stunted Silverleaf", 2 }'
wrong, loose, over, mark = [], [], [], []
for width in range(300, 1500, 25):
    lua = world(width, data=THREE)
    pick(lua, 'Herbs', 'Stunted Silverleaf')
    room = width - 250 - 63
    words = sum(v + 6 for v in WORDS.values()) + 130.5 + 6
    want = 'Herbs|Deposits|Treasure' if words <= room else '<Herbs>|<Deposits>|<Treasure>'
    if lua.eval('row()') != want + '|*Stunted Silverleaf  2': wrong.append((width, lua.eval('row()')))
    if lua.eval('chained()') is not True: loose.append(width)
    if 3 * 50 + 136.5 <= room and lua.eval('used()') > lua.eval('room()'): over.append((width, lua.eval('used()'), lua.eval('room()')))
    at = lua.eval('listPill("Deposits").dot.pt')
    if (at[1], at[2]) != (('LEFT', 5) if words <= room else ('CENTER', 0)): mark.append((width, at[1], at[2]))
check('a band of any width, three lists and a long kind picked: the words where they fit, else the marks alone', not wrong, wrong[:3])
check('... always one row hung on the hide pill', not loose, loose[:5])
check('... inside the room wherever the marks alone would fit', not over, over[:3])
check('... a mark alone stands in its pill\'s middle, with words at its left end', not mark, mark[:3])
lua = world(620, data=THREE)
check('(the stand-in) at 620 the three words fit with no kind picked', lua.eval('row()') == 'Herbs|Deposits|Treasure' and lua.eval('used()') <= lua.eval('room()'), (lua.eval('row()'), lua.eval('used()'), lua.eval('room()')))
pick(lua, 'Herbs', 'Stunted Silverleaf')
check('... a long kind picked: the lists give up their words, and it fits', lua.eval('row()') == '<Herbs>|<Deposits>|<Treasure>|*Stunted Silverleaf  2' and lua.eval('used()') <= lua.eval('room()'),
      (lua.eval('row()'), lua.eval('used()'), lua.eval('room()')))
check('... the lists still open, and say what they said', lines(lua, 'Deposits') == ['Copper Vein  3', 'Tin Vein  2'], lines(lua, 'Deposits'))
check('... on record', lua.eval('MinimalUIDB.nodemap.bare') is True)
lua.execute('MAPID = 1430 tick()')
check('... laid again (another map with the same on it): still the marks alone', lua.eval('row()') == '<Herbs>|<Deposits>|<Treasure>|*Stunted Silverleaf  2', lua.eval('row()'))
lua.execute('click(kindPill()) tick()')
check('... the kind let go: the words are back', lua.eval('row()') == 'Herbs|Deposits|Treasure' and lua.eval('MinimalUIDB.nodemap.bare') is None, lua.eval('row()'))
bare = []
for width in range(300, 1500, 50):
    lua = world(width)
    if lua.eval('all()') != ('Herbs' if 64.5 <= width - 313 else '<Herbs>') or lines(lua, 'Herbs') != ALL6: bare.append((width, lua.eval('all()')))
check('the report\'s map at any width: one list pill, every kind in it', not bare, bare[:3])

lua = world(data='{ "herb", "Peacebloom", 4 }')
check('one kind on the map: it is in its list, not a pill', lua.eval('all()') == 'Herbs' and lines(lua, 'Herbs') == ['Peacebloom  4'], lua.eval('all()'))
pick(lua, 'Herbs', 'Peacebloom')
check('... picked: its pill beside the list pill', lua.eval('row()') == 'Herbs|*Peacebloom  4', lua.eval('row()'))
lua = world(data='{ }')
check('nothing on the map: no pill of any kind', lua.eval('all()') == '', lua.eval('all()'))
lua.execute('nodes(%s) MAPID = 1430 tick()' % ELWYNN)
check('... then a map with herbs: the list pill comes', lua.eval('all()') == 'Herbs', lua.eval('all()'))
lua.execute('nodes({ }) MAPID = 1431 tick()')
check('... and goes with them', lua.eval('all()') == '', lua.eval('all()'))

# the kind asked for alone, with none on this map: said so, and always a pill
lua = world(pre='EX.db.nodeOnly, EX.db.nodeOnlyKind = "Tin Vein", "ore"')
check('only tin asked for, none here: "Tin Vein  0", marked, after the herbs\' list, and no rings', lua.eval('row()') == 'Herbs|*Tin Vein  0' and lua.eval('dots()') == 0, lua.eval('row()'))
check('... with tin\'s diamond in tin\'s colour', lua.eval('markOf(kindPill())') == DIAMOND + ':0.74,0.86,0.96', lua.eval('markOf(kindPill())'))
check('... it is no line of any list, and the map has no deposits list', lines(lua, 'Herbs') == ALL6 and lines(lua, 'Deposits') is None, lines(lua, 'Herbs'))
lua.execute('click(kindPill()) tick()')
check('... its pill clicked: the map\'s herbs again', lua.eval('all()') == 'Herbs' and lua.eval('dots()') == 33, lua.eval('all()'))
lua = world(data='{ }', pre='EX.db.nodeOnly, EX.db.nodeOnlyKind = "Solid Chest", "treasure"')
check('a chest asked for on a map with nothing: its pill alone, right after the hide pill', lua.eval('row()') == '*Solid Chest  0' and lua.eval('markOf(kindPill())') == SQUARE + ':1.00,0.86,0.42',
      (lua.eval('row()'), lua.eval('all()')))
lua = world(pre='EX.db.nodeOnly, EX.db.nodeOnlyKind = "Wilted Peacebloom", "herb"')
check('a kind looked at alone from the session before: it has the pill at once', lua.eval('row()') == 'Herbs|*Wilted Peacebloom  3' and lua.eval('dots()') == 3, lua.eval('row()'))

# ── 6. over the map's corner (the full-screen map: no band) ────────────────
lua = world(foot=False)
check('no band: the list pill alone at the corner\'s foot', lua.eval('column()') == 'Herbs@64', lua.eval('column()'))
check('... with all six', lines(lua, 'Herbs') == ALL6)
pick(lua, 'Herbs', 'Mageroyal')
check('... a kind picked: its pill over the list pill, 21 apart', lua.eval('column()') == '*Mageroyal  1@85|Herbs@64', lua.eval('column()'))
lua = world(foot=False, data=THREE)
check('three lists with no band: a column in the order asked for, 21 apart, with their words whatever the width', lua.eval('column()') == 'Herbs@106|Deposits@85|Treasure@64', lua.eval('column()'))
pick(lua, 'Treasure', 'Solid Chest')
check('... a kind picked: its pill on top, the lists where they were', lua.eval('column()') == '*Solid Chest  1@127|Herbs@106|Deposits@85|Treasure@64', lua.eval('column()'))
lua = world(320, foot=False, data=THREE)
check('... a narrow map with no band keeps the words', lua.eval('column()') == 'Herbs@106|Deposits@85|Treasure@64', lua.eval('column()'))
MANY = '{ ' + ', '.join('"herb", "Herb %02d", 1' % i for i in range(1, 21)) + ' }'
lua = world(foot=False, data=MANY)
rest = lines(lua, 'Herbs')
check('twenty kinds of herb: all twenty in the one list, once', lua.eval('all()') == 'Herbs' and len(rest) == 20 and len(set(rest)) == 20, len(rest))
lua.execute('nodes(%s) MAPID = 1430 tick()' % ELWYNN)
check('... then a map with six: the list has six lines, not twenty', lines(lua, 'Herbs') == ALL6, lines(lua, 'Herbs'))

# the band coming and going (the map made full screen and small again)
lua = world(1200, data=MIXED)
pick(lua, 'Herbs', 'Earthroot')
lua.execute('FOOT_ON = false for _, h in ipairs(foot.modeHooks) do h(false) end')
check('made full screen with a kind picked: a column, the kind\'s pill on top', lua.eval('column()') == '*Earthroot  1@127|Herbs@106|Deposits@85|Treasure@64', lua.eval('column()'))
lua.execute('FOOT_ON = true for _, h in ipairs(foot.modeHooks) do h(true) end')
check('made small again: in a row on the band', lua.eval('row()') == 'Herbs|Deposits|Treasure|*Earthroot  1' and lua.eval('chained()') is True, lua.eval('row()'))

# ── 7. treasure, remembered ────────────────────────────────────────────────
def game(pre=''):
    return world(1200, data='{ }', pre=pre, start='record()')


lua = game()
check('the remembering starts, and listens for loot', lua.eval('OKR') is True and lua.eval('EV ~= nil') and lua.eval('EV.events.LOOT_OPENED') is True, lua.eval('tostring(ERRR)'))
lua.execute('cast(1, "Battered Chest") NOW = NOW + 1 loot({ OBJ, OBJ }) tick()')
check('an opening cast, then an object\'s loot: a treasure node where you stood, by the thing\'s name', lua.eval('kept()') == 'treasure:Battered Chest@100,200', lua.eval('kept()'))
check('... the map has its square, and a Treasure list with it', lua.eval('dots()') == 1 and lua.eval('row()') == 'Treasure' and lines(lua, 'Treasure') == ['Battered Chest  1']
      and lua.eval('dotSays(1)') == SQUARE + '|Battered Chest|You opened one here before.', (lua.eval('row()'), lua.eval('dotSays(1)')))
check('... on record: kept, with the spell', lua.eval('said("kept")') == 1 and lua.eval('MinimalUIDB.treasure.list[1]') == 'Battered Chest (Opening)', lua.eval('MinimalUIDB.treasure.list[1]'))
lua.execute('NOW = NOW + 60 POS = { 108, 200, 0 } cast(1, "Battered Chest") loot({ OBJ })')
check('the same chest opened again, eight yards off: still one node', lua.eval('kept()') == 'treasure:Battered Chest@100,200', lua.eval('kept()'))
lua.execute('NOW = NOW + 60 POS = { 130.26, 200, 0 } cast(2, "Solid Chest") loot({ OBJ }) tick()')
check('another, thirty yards off, by the other opening spell: a second node', lua.eval('kept()') == 'treasure:Battered Chest@100,200|treasure:Solid Chest@130.2,200', lua.eval('kept()'))
check('... both in the list', lines(lua, 'Treasure') == ['Battered Chest  1', 'Solid Chest  1'] and lua.eval('MinimalUIDB.treasure.list[3]') == 'Solid Chest (Opening - No Text)',
      (lines(lua, 'Treasure'), lua.eval('MinimalUIDB.treasure.list[3]')))

lua = game()
lua.execute('cast(1, "Supply Crate") loot({ QUEST, QUEST })')
check('a crate with only a quest\'s things in it is not treasure, and that is on record', lua.eval('kept()') == '' and lua.eval('said("left out: only a quest\'s things in it")') == 1, lua.eval('kept()'))
lua.execute('NOW = NOW + 60 cast(1, "Old Footlocker") loot({ QUEST, OBJ })')
check('... one with a quest\'s thing and something else is', lua.eval('kept()') == 'treasure:Old Footlocker@100,200', lua.eval('kept()'))
lua.execute('NOW = NOW + 60 POS = { 400, 200, 0 } cast(1, "Worn Chest") loot({ OBJ, QUEST })')
check('... in whichever order they lie', 'treasure:Worn Chest@400,200' in lua.eval('kept()'), lua.eval('kept()'))

lua = game()
lua.execute('cast(1, "Lever") loot({ BEAST })')
check('an opening cast, then a creature\'s loot: nothing', lua.eval('kept()') == '' and lua.eval('MinimalUIDB.treasure == nil'), lua.eval('kept()'))
lua = game()
lua.execute('FISHING = true cast(1, "Bobber") loot({ OBJ })')
check('a catch is not treasure, and nothing is said of it', lua.eval('kept()') == '' and lua.eval('MinimalUIDB.treasure == nil'), lua.eval('kept()'))
lua = game()
lua.execute('cast(1, "Battered Chest") NOW = NOW + 6 loot({ OBJ })')
check('loot six seconds after the opening cast is not that cast\'s', lua.eval('kept()') == '' and lua.eval('said("an object\'s loot with no opening cast before it")') == 1
      and lua.eval('MinimalUIDB.treasure.after["no cast"]') == 1, lua.eval('kept()'))
lua = game()
lua.execute('cast(5, "Kobold") NOW = NOW + 1 loot({ OBJ }) NOW = NOW + 30 cast(5, "Kobold") loot({ OBJ })')
check('an object\'s loot after another cast: not kept, and the cast is on record to learn from', lua.eval('kept()') == '' and lua.eval('MinimalUIDB.treasure.after["Smite"]') == 2,
      lua.eval('kept()'))
lua = game()
lua.execute('cast(1, "Battered Chest") loot({ OBJ }) NOW = NOW + 1 loot({ OBJ })')
check('one opening is one treasure: a second loot window right after it is not', lua.eval('said("kept")') == 1 and lua.eval('said("an object\'s loot with no opening cast before it")') == 1,
      (lua.eval('said("kept")'), lua.eval('kept()')))

# herbs and deposits as ever, and their loot is their own
lua = game()
lua.execute('cast(4, "Peacebloom") loot({ OBJ }) tick()')
check('a herb gathered: a herb node by its name, as before', lua.eval('kept()') == 'herb:Peacebloom@100,200' and lua.eval('row()') == 'Herbs', (lua.eval('kept()'), lua.eval('row()')))
check('... its loot is no treasure, and nothing is said of it', lua.eval('MinimalUIDB.treasure == nil'))
lua.execute('NOW = NOW + 60 POS = { 300, 200, 0 } cast(3, "Copper Vein") loot({ OBJ }) NOW = NOW + 60 cast(3, "Copper Vein") tick()')
check('a deposit mined twice: one deposit node', lua.eval('kept()') == 'herb:Peacebloom@100,200|ore:Copper Vein@300,200' and lua.eval('row()') == 'Herbs|Deposits', lua.eval('kept()'))
lua.execute('NOW = NOW + 60 POS = { 500, 200, 0 } cast(1, "Empty Chest") NOW = NOW + 2 cast(3, "Tin Vein") loot({ OBJ })')
check('an opening with no loot, then a vein mined: the vein\'s loot is the vein\'s', lua.eval('kept()') == 'herb:Peacebloom@100,200|ore:Copper Vein@300,200|ore:Tin Vein@500,200'
      and lua.eval('MinimalUIDB.treasure == nil'), lua.eval('kept()'))
lua.execute('NOW = NOW + 60 cast(4, "Peacebloom", "another cast") tick()')
check('a herb whose name could not be read: on file by its sort alone', 'herb:nil@500,200' in lua.eval('kept()'), lua.eval('kept()'))
lua.execute('NOW = NOW + 60 cast(4, "Mageroyal")')
check('... gathered again with a name: the node takes it', 'herb:Mageroyal@500,200' in lua.eval('kept()') and 'herb:nil' not in lua.eval('kept()'), lua.eval('kept()'))

# what can't be read
lua = game()
lua.execute('cast(1, "Battered Chest", "another cast") loot({ OBJ }) tick()')
check('a chest whose name could not be read: kept as "Treasure", and that is on record', lua.eval('kept()') == 'treasure:nil@100,200' and lines(lua, 'Treasure') == ['Treasure  1']
      and lua.eval('said("kept, its name not known")') == 1 and lua.eval('MinimalUIDB.treasure.list[1]') == '? (Opening)', (lua.eval('kept()'), lines(lua, 'Treasure')))
lua = game()
lua.execute('POS = nil OKC = cast(1, "Battered Chest") OKL = loot({ OBJ })')
check('where the place can\'t be read (a dungeon): nothing kept, nothing raised, on record', lua.eval('kept()') == '' and lua.eval('OKC') is True and lua.eval('OKL') is True
      and lua.eval('said("an opening cast where the place can\'t be read")') == 1, lua.eval('kept()'))
lua = game()
lua.execute('cast(1, "Battered Chest") OKL = loot({ OBJ, raise = true })')
check('a loot window that can\'t be read: nothing kept, nothing raised', lua.eval('kept()') == '' and lua.eval('OKL') is True, lua.eval('kept()'))
lua = game()
lua.execute('EX.Treasure.Say = function() error("a fault") end cast(1, "Battered Chest") OKL = loot({ OBJ })')
check('a fault in the reading itself: nothing raised out of the loot event', lua.eval('OKL') is True, lua.eval('kept()'))
lua = game(pre='GetLootSourceInfo = nil')
lua.execute('cast(1, "Battered Chest") OKL = loot({ OBJ })')
check('a game that does not say where loot came from: nothing kept, nothing raised', lua.eval('kept()') == '' and lua.eval('OKL') is True, lua.eval('kept()'))
lua = game()
lua.execute('for i = 1, 14 do NOW = NOW + 60 POS = { 100 + i * 40, 200, 0 } cast(1, "Chest " .. i) loot({ OBJ }) end')
check('fourteen kept: the record holds the last twelve', lua.eval('#MinimalUIDB.treasure.list') == 12 and lua.eval('MinimalUIDB.treasure.list[12]') == 'Chest 14 (Opening)'
      and lua.eval('said("kept")') == 14, lua.eval('#MinimalUIDB.treasure.list'))
lua = game()
lua.execute('for i = 1, 15 do NOW = NOW + 60 SPELLS[5] = "Spell " .. i cast(5, "x") loot({ OBJ }) end local c = 0 for _ in pairs(MinimalUIDB.treasure.after) do c = c + 1 end AFTER = c')
check('the casts on record are a dozen names at most', lua.eval('AFTER') == 12, lua.eval('AFTER'))

# ── the mouse on the map (0.1.914) ─────────────────────────────────────────
# Reported: "i need to be able to click through the gathering node icons on
# the map, it's very difficult to find empty space to zoom in to a zone".
# A mark takes no mouse; what it says is found from where the cursor is.
# Three marks on a canvas of 1000 by 700: a herb at (300, 140), a vein 12 to
# its right, a chest at (700, 420); each 20 across.
TRIO = 'DB.nodes[0] = { { 200, 300, "herb", "Peacebloom" }, { 200, 312, "ore", "Tin Vein" }, { 600, 700, "treasure", "Solid Chest" } }'
HERB, VEIN, CHEST = 'Peacebloom|You gathered here before.', 'Tin Vein|You gathered here before.', 'Solid Chest|You opened one here before.'
NOTE = 'MinimalUIDB.nodetip and MinimalUIDB.nodetip["%s"]'
lua = world(data='{ }', pre=TRIO)
check('M1 three marks, and not one takes the mouse or listens for it', lua.eval('dots()') == 3 and lua.eval('mouseTakers()') == 0, (lua.eval('dots()'), lua.eval('mouseTakers()')))
check('M2 the cursor on a mark\'s middle: its tooltip, owned by that mark', lua.eval('mouseAt(3)') == CHEST and lua.eval('TIP.owner == dot(3)'), lua.eval('tipSays()'))
check('M3 still up at the next looks, and not written anew each time', lua.eval('mouseAt(3)') == CHEST and lua.eval('mouseAt(3)') == CHEST and lua.eval('TIP.shows') == 1, lua.eval('TIP.shows'))
check('M4 nine to the side is on it, eleven is off it', lua.eval('mouseAt(3, 9, 0)') == CHEST and lua.eval('mouseAt(3, 11, 0)') == '' and lua.eval('mouseAt(3, -9, 0)') == CHEST and lua.eval('mouseAt(3, -11, 0)') == '')
check('M5 the same up and down (the canvas is not square)', lua.eval('mouseAt(3, 0, 9)') == CHEST and lua.eval('mouseAt(3, 0, 11)') == '' and lua.eval('mouseAt(3, 0, -9)') == CHEST and lua.eval('mouseAt(3, 0, -11)') == '')
check('M6 a mark is round: eight across and eight down is off it', lua.eval('mouseAt(3, 8, 8)') == '' and lua.eval('mouseAt(3, 6, 6)') == CHEST)
check('M7 two marks under the cursor: the nearer one speaks', lua.eval('mouseAt(1, 5, 0)') == HERB and lua.eval('mouseAt(1, 7, 0)') == VEIN and lua.eval('TIP.owner == dot(2)'), lua.eval('tipSays()'))
lua.execute('mouseAt(3) H0 = TIP.hides mouseOff()')
check('M8 the cursor leaves: the tooltip is taken down, once', lua.eval('tipSays()') == '' and lua.eval('TIP.hides - H0') == 1 and lua.eval('TIP.owner == nil'), lua.eval('TIP.hides - H0'))
lua.execute('mouseOff() mouseOff()')
check('M9 ... and nothing more is taken down while it is away', lua.eval('TIP.hides - H0') == 1, lua.eval('TIP.hides - H0'))
lua.execute('FOCUS = false')
check('M10 something else under the mouse (a pin of the game\'s, a pill): the mark says nothing', lua.eval('mouseAt(3)') == '')
lua.execute('FOCUS = true mouseAt(3) FOCUS = false tick()')
check('M11 ... and a tooltip of ours that was up is taken down', lua.eval('tipSays()') == '' and lua.eval('TIP.owner == nil'))
lua.execute('FOCUS = true mouseAt(3) OTHER = widget() GameTooltip:SetOwner(OTHER) GameTooltip:SetText("a pin") GameTooltip:Show() H1 = TIP.hides mouseOff()')
check('M12 a tooltip somebody else has taken since is not ours to take down', lua.eval('TIP.hides - H1') == 0 and lua.eval('tipSays()') == 'a pin' and lua.eval('TIP.owner == OTHER'), lua.eval('tipSays()'))
check('M13 every showing is counted on record', lua.eval(NOTE % "a mark's tooltip shown") == lua.eval('TIP.shows - 1') and lua.eval('TIP.shows') > 8, (lua.eval(NOTE % "a mark's tooltip shown"), lua.eval('TIP.shows')))

lua = world(data='{ }', pre=TRIO)
lua.execute('mouseAt(1) click(HIDE)')
check('M14 the marks hidden with a tooltip up: it goes with them', lua.eval('tipSays()') == '' and lua.eval('TIP.owner == nil') and lua.eval('LAYER.shown') is False)
lua.execute('click(HIDE) tick()')
check('M15 ... and shown again they speak again', lua.eval('mouseAt(1)') == HERB, lua.eval('tipSays()'))
lua.execute('DB.nodes[0] = { { 200, 300, "ore", "Copper Vein" } } MAPID = 7 tick()')
check('M16 another map with the cursor still there: the mark says what it stands for now', lua.eval('tipSays()') == 'Copper Vein|You gathered here before.' and lua.eval('dots()') == 1, lua.eval('tipSays()'))

lua = world(data='{ }', pre=TRIO)
lua.execute('SCALE, canvas.w, canvas.h = 2, 2000, 1400 tick()')
check('M17 zoomed in twice a mark is half as wide on the canvas: four off is on it, six is not', lua.eval('dot(3).half') == 5 and lua.eval('mouseAt(3, 4, 0)') == CHEST and lua.eval('mouseAt(3, 6, 0)') == '' and lua.eval('mouseAt(3, 0, 4)') == CHEST and lua.eval('mouseAt(3, 0, 6)') == '',
      lua.eval('dot(3).half'))

lua = world(data='{ }', pre=TRIO)
pick(lua, 'Herbs', 'Peacebloom')
check('M18 a kind looked at alone: its mark is larger (twelve off is on it) ...', lua.eval('dots()') == 1 and lua.eval('mouseAt(1, 12, 0)') == HERB and lua.eval('mouseAt(1, 14, 0)') == '', (lua.eval('dots()'), lua.eval('tipSays()')))
lua.execute('CUR = { 0.700, 0.600 } tick()')
check('M19 ... and where a mark of another kind would be, nothing speaks', lua.eval('tipSays()') == '')

lua = world(data='{ }', pre=TRIO)
lua.execute('host.IsMouseMotionFocus = false')
check('M20 a game that can\'t say what the mouse is on: by the map\'s box', lua.eval('mouseAt(3)') == CHEST and lua.eval(NOTE % "what the mouse is on can't be asked here: gone by the map's box") == 1, lua.eval('tipSays()'))
lua.execute('OVER = false')
check('M21 ... and off the map nothing speaks', lua.eval('mouseAt(3)') == '')
lua.execute('OVER = true mouseAt(3) mouseAt(1) mouseAt(3)')
check('M22 ... said once on record however often it is looked at', lua.eval(NOTE % "what the mouse is on can't be asked here: gone by the map's box") == 1)
lua.execute('host.IsMouseMotionFocus = function() error("no") end')
check('M23 a call that raises is no answer: by the box again', lua.eval('mouseAt(3)') == CHEST, lua.eval('tipSays()'))

lua = world(data='{ }', pre=TRIO)
lua.execute('mouseAt(3) CUR = nil tick() tick() tick()')
check('M24 a map that will not say where the cursor is: nothing speaks, what was up goes, said once', lua.eval('tipSays()') == '' and lua.eval(NOTE % "the map would not say where the cursor is") == 1,
      (lua.eval('tipSays()'), lua.eval(NOTE % "the map would not say where the cursor is")))
lua.execute('CUR = { "x", 0.6 } tick()')
check('M25 ... nor one that says something that is no number', lua.eval('tipSays()') == '')

lua = world(data='{ }')
lua.execute('CUR = nil tick() tick()')
check('M26 a map with no marks asks nothing at all', lua.eval('dots()') == 0 and lua.eval('MinimalUIDB.nodetip == nil'), lua.eval('dots()'))
check('M27 the nearest of none is none; a gap in the list is stepped over', lua.eval('EX.NodeUnder({}, 0, 0.5, 0.5, 1000, 700) == nil')
      and lua.eval('EX.NodeUnder({ false, { px = 0.5, py = 0.5, half = 10 } }, 2, 0.5, 0.5, 1000, 700) ~= nil') and lua.eval('EX.NodeUnder({ { px = 0.5, py = 0.5, half = 10 } }, 0, 0.5, 0.5, 1000, 700) == nil'))
check('M28 no map frame to ask: the mouse is not on it', lua.eval('EX.NodeMouse(nil)') is False)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
