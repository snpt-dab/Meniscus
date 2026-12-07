"""The gathering-node pills on the world map, tried outside the game.

Reported with a picture of the map (0.1.862): three pills on the band under
the map (Earthroot 9, Mageroyal 1, Peacebloom 9) and none for a herb with
nine rings on that very map. The saved list had six kinds of herb on that
map; the band had room for three pills and the rest were dropped silently.

Extras.lua's node map (from "local NODE_SPELL" to "local function
buildNodes") is run whole against a stand-in map, with the addon's real menu
out of Theme.lua. A pill is as wide as its words (as ns.Pill makes it).

Since 0.1.870 (the player, having used the list: "none of the node pills
are shown; i like the flyout only, with a node pill only shown if it's
selected from the list") there is one pill, "N kinds", that opens the list
of every kind on the map.

What is checked: no kind has a pill until it is picked; every kind on the
map is a line of the list, once, in order; the list opens upward; a kind
picked from it is shown alone and gets the only kind pill, with the rest
behind "N more"; a click on that pill brings everything back. Every line
carries the picture and colour its kind has as a pill (0.1.869), and a list
without pictures opened on the same rows afterwards shows none.

    PYTHONPATH=<folder with lupa> python dist/tests/node_pills.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
SRC = io.open(os.path.join(ADDON, 'Extras.lua'), encoding='utf-8').read()
THEME = io.open(os.path.join(ADDON, 'Theme.lua'), encoding='utf-8').read()
BLOCK = SRC[SRC.index('local NODE_SPELL = {'):SRC.index('local function buildNodes()')]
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
  return setmetatable(w, { __index = function(_, k) if type(k) == "string" and k:match("^%u") then return noop end end })
end
function CreateFrame(kind, name, parent) local w = widget(parent) FRAMES[#FRAMES + 1] = w return w end
UIParent = widget()
function wipe(t) for k in pairs(t) do t[k] = nil end return t end
function unpack2(t) return unpack(t) end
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
'''

TAIL = r'''
BUILD = buildNodeMap
function build()
  OKB, ERRB = pcall(BUILD, DB)
  for _, f in ipairs(FRAMES) do if f.parent == canvas and f.scripts.OnUpdate then LAYER = f end end
  HIDE = PILLS[1]
end
function tick() LAYER.scripts.OnUpdate(LAYER, 1) end
function isList(p) local l = tostring(p.label) return (l:find("^%d+ more$") or l:find("^%d+ kinds?$")) and true or false end
function morePill() for _, p in ipairs(PILLS) do if p.shown and p ~= HIDE and isList(p) then return p end end end
-- the kind pills showing, in the order they were laid
function kindPills()
  local o = {}
  for _, p in ipairs(PILLS) do
    if p.shown and p ~= HIDE and p.key and not isList(p) then o[#o + 1] = p end
  end
  return o
end
function band()
  local o = {}
  for _, p in ipairs(kindPills()) do o[#o + 1] = (p.selected and "*" or "") .. p.label end
  return table.concat(o, "|")
end
function used()
  local s = 0
  for _, p in ipairs(kindPills()) do s = s + p.w + 6 end
  local m = morePill()
  if m then s = s + m.w + 6 end
  return s
end
function room() return HOSTW - 250 - HIDE.w end
function menuRows() local o = {} for _, f in ipairs(FRAMES) do if f.dot and f.text and f.key ~= nil and f.shown and f.parent ~= canvas then o[#o + 1] = f end end return o end
function menuOpen() local r = menuRows() return #r > 0 and r[1].parent.shown or false end
function menuSays() if not menuOpen() then return "" end local o = {} for _, r in ipairs(menuRows()) do o[#o + 1] = tostring(r.text.text) end return table.concat(o, "|") end
function menuAt() local r = menuRows() local m = r[1] and r[1].parent return m and m.pt end
function pickRow(key) for _, r in ipairs(menuRows()) do if r.key == key then r.scripts.OnClick(r) return true end end end
-- a line's or a pill's picture in words: "Name=file:r,g,b"
function tintOf(t) if not t then return "none" end return string.format("%.2f,%.2f,%.2f", t[1], t[2], t[3]) end
function rowMarks()
  local o = {}
  for _, r in ipairs(menuRows()) do
    o[#o + 1] = tostring(r.key) .. "=" .. (r.icon.shown and (tostring(r.icon.tex) .. ":" .. tintOf(r.icon.vc)) or "none") .. (r.dot.shown and "+dot" or "")
  end
  return table.concat(o, "|")
end
function pillMarks()
  local o = {}
  for _, p in ipairs(kindPills()) do o[#o + 1] = p.key .. "=" .. tostring(p.dot.tex) .. ":" .. tintOf(p.dot.vc) end
  return table.concat(o, "|")
end
function dots() local c = 0 for _, f in ipairs(FRAMES) do if f.parent == LAYER and f.shown and f.tex then c = c + 1 end end return c end
-- each chain of anchors starts at the hide pill and runs left to right
function chained()
  local prev = HIDE
  local list = kindPills()
  local m = morePill()
  if m then list[#list + 1] = m end
  for i, p in ipairs(list) do
    if not p.pt or p.pt[1] ~= "LEFT" or p.pt[2] ~= prev or p.pt[3] ~= "RIGHT" then return false, i end
    prev = p
  end
  return true
end
'''

ELWYNN = '{ "herb", "Peacebloom", 9, "herb", "Silverleaf", 9, "herb", "Earthroot", 9, "herb", "Mageroyal", 1, "herb", "Wilted Peacebloom", 3, "herb", "Stunted Silverleaf", 2 }'
ALL6 = sorted(['Earthroot  9', 'Mageroyal  1', 'Peacebloom  9', 'Silverleaf  9', 'Stunted Silverleaf  2', 'Wilted Peacebloom  3'])


def world(width=650, foot=True, data=ELWYNN, pre=''):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(HEAD)
    lua.execute(MENU)
    lua.execute(BLOCK + TAIL)
    lua.execute('HOSTW, FOOT_ON = %d, %s nodes(%s) %s build() tick()' % (width, 'true' if foot else 'false', data, pre))
    return lua


def listed(lua):
    """every kind the map says: its pills, then the lines of the "more" list"""
    pills = [p for p in lua.eval('band()').replace('*', '').split('|') if p]
    rest = []
    if lua.eval('morePill() ~= nil'):
        lua.execute('local m = morePill() m.scripts.OnClick(m)')
        rest = [p for p in lua.eval('menuSays()').split('|') if p]
        lua.execute('ns.CloseMenu()')
    return pills, rest


KINDS = ['Earthroot', 'Mageroyal', 'Peacebloom', 'Silverleaf', 'Stunted Silverleaf', 'Wilted Peacebloom']


def pick(lua, key):
    lua.execute('local m = morePill() m.scripts.OnClick(m) PICKED = pickRow("%s") tick()' % key)


# ── 1. the map of the report: the list alone ───────────────────────────────
lua = world()
check('the map is built', lua.eval('OKB') is True, lua.eval('tostring(ERRB)'))
check('thirty-three rings on the map', lua.eval('dots()') == 33, lua.eval('dots()'))
check('no kind has a pill', lua.eval('band()') == '', lua.eval('band()'))
check('one pill stands for them, and says how many kinds', lua.eval('morePill() ~= nil') and lua.eval('morePill().label') == '6 kinds', lua.eval('morePill() and morePill().label'))
pills, rest = listed(lua)
check('every kind on the map is a line of its list, once, in the order of the alphabet', pills == [] and rest == ALL6, (pills, rest))
check('the herb of the first report is listed, with its nine', 'Silverleaf  9' in rest, rest)
check('it stands right after the hide pill', lua.eval('chained()') is True, lua.eval('select(2, chained())'))
check('on record: six kinds, no pill', lua.eval('MinimalUIDB.nodemap.kinds') == 6 and lua.eval('MinimalUIDB.nodemap.pills') == 0,
      (lua.eval('MinimalUIDB.nodemap.kinds'), lua.eval('MinimalUIDB.nodemap.pills')))

# ── 2. the list ─────────────────────────────────────────────────────────────
lua.execute('local m = morePill() m.scripts.OnClick(m)')
at = lua.eval('menuAt()')
check('a click on it opens the list', lua.eval('menuOpen()') is True and lua.eval('menuSays()') == '|'.join(ALL6), lua.eval('menuSays()'))
check('... upward, from the pill\'s left end (the band is the window\'s foot)', at is not None and at[1] == 'BOTTOMLEFT' and lua.eval('menuAt()[2] == morePill()') and at[3] == 'TOPLEFT'
      and at[5] > 0, at and (at[1], at[3], at[5]))
lua.execute('local m = morePill() m.scripts.OnClick(m)')
check('a second click closes it', lua.eval('menuOpen()') is False)
pick(lua, 'Silverleaf')
check('a kind picked from the list is the one shown', lua.eval('PICKED') is True and lua.eval('EX.db.nodeOnly') == 'Silverleaf' and lua.eval('EX.db.nodeOnlyKind') == 'herb',
      (lua.eval('EX.db.nodeOnly'), lua.eval('EX.db.nodeOnlyKind')))
check('... only its nine rings are on the map', lua.eval('dots()') == 9, lua.eval('dots()'))
check('... it has a pill now, the only one, marked', lua.eval('band()') == '*Silverleaf  9', lua.eval('band()'))
check('... the list pill says how many more', lua.eval('morePill().label') == '5 more', lua.eval('morePill().label'))
check('... the list is closed', lua.eval('menuOpen()') is False)
pills2, rest2 = listed(lua)
check('... and holds the other five, in order', rest2 == [k for k in ALL6 if k != 'Silverleaf  9'], rest2)
check('... hide pill, the kind\'s pill, the list pill, in a row', lua.eval('chained()') is True, lua.eval('select(2, chained())'))
check('... inside the band\'s room', lua.eval('used()') <= lua.eval('room()'), (lua.eval('used()'), lua.eval('room()')))
check('... on record: one pill', lua.eval('MinimalUIDB.nodemap.pills') == 1, lua.eval('MinimalUIDB.nodemap.pills'))
pick(lua, 'Earthroot')
pills3, rest3 = listed(lua)
check('another kind picked from the list takes its place: still one pill', lua.eval('band()') == '*Earthroot  9' and lua.eval('dots()') == 9, lua.eval('band()'))
check('... and the first is a line of the list again', rest3 == [k for k in ALL6 if k != 'Earthroot  9'] and lua.eval('morePill().label') == '5 more', rest3)
lua.execute('local p = kindPills()[1] p.scripts.OnClick(p) tick()')
check('a click on the pill: everything again, and no kind pill', lua.eval('EX.db.nodeOnly') is None and lua.eval('dots()') == 33
      and lua.eval('band()') == '' and lua.eval('morePill().label') == '6 kinds', (lua.eval('band()'), lua.eval('morePill().label')))
check('... the list has all six again', listed(lua)[1] == ALL6)
check('... the list pill back beside the hide pill', lua.eval('chained()') is True)

# a list left open does not outlive what it speaks of
lua.execute('local m = morePill() m.scripts.OnClick(m) MAPID = 1430 tick()')
check('another map: the open list is put away', lua.eval('menuOpen()') is False)
lua.execute('MAPID = 1429 tick() local m = morePill() m.scripts.OnClick(m)')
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

# ── 3. the list's pictures (0.1.869) ───────────────────────────────────────
# what each kind has as a pill: picked, one at a time
ASPILL = {}
for k in KINDS:
    w = world()
    pick(w, k)
    m = w.eval('pillMarks()')
    if m and '|' not in m:
        ASPILL[m.split('=')[0]] = m.split('=')[1]
check('(the stand-in) each kind, picked, has a pill with a ring in a colour', sorted(ASPILL) == KINDS and all(v.startswith('M/micro_node.tga:') and 'none' not in v
                                                                                                         for v in ASPILL.values()), ASPILL)
check('(the stand-in) the kinds are not all one colour', len(set(ASPILL.values())) > 1, ASPILL)


def marks(lua):
    lua.execute('local m = morePill() m.scripts.OnClick(m)')
    got = [m.split('=') for m in lua.eval('rowMarks()').split('|') if m]
    lua.execute('ns.CloseMenu()')
    return got


lua = world()
got = marks(lua)
check('every line of the list has a picture', len(got) == 6 and all(not v.startswith('none') for _, v in got), got)
check('... the one its kind has as a pill, in the same colour', dict(got) == ASPILL, [(k, v, ASPILL.get(k)) for k, v in got if ASPILL.get(k) != v])
check('... and no selection dot beside it', not any('+dot' in v for _, v in got), got)
lua.execute('local m = morePill() m.scripts.OnClick(m)')
check('... 13 wide like a pill\'s, ending before the words begin', lua.eval('menuRows()[1].icon.w') == 13
      and lua.eval('menuRows()[1].icon.pt[2]') + 13 < lua.eval('menuRows()[1].text.pt[2]'), (lua.eval('menuRows()[1].icon.pt[2]'), lua.eval('menuRows()[1].text.pt[2]')))
lua.execute('ns.CloseMenu()')
# the lines change as a kind is picked: each still has its own kind's
pick(lua, 'Silverleaf')
got = marks(lua)
check('after a pick the list is the other kinds: each line still has its own kind\'s picture', len(got) == 5 and all(ASPILL.get(k) == v for k, v in got) and 'Silverleaf' not in dict(got), got)
# ore is a diamond; where the game does not have that file, the ring
MIXED = '{ "ore", "Copper Vein", 3, "ore", "Tin Vein", 2, "herb", "Peacebloom", 4 }'
lua = world(data=MIXED)
check('ore and herbs on one map: "3 kinds", ore first in the list', lua.eval('morePill().label') == '3 kinds' and listed(lua)[1] == ['Copper Vein  3', 'Tin Vein  2', 'Peacebloom  4'], listed(lua)[1])
got = dict(marks(lua))
check('ore in the list: a diamond, herbs a ring', got.get('Copper Vein', '').startswith('M/micro_node_ore.tga:') and got.get('Tin Vein', '').startswith('M/micro_node_ore.tga:')
      and got.get('Peacebloom', '').startswith('M/micro_node.tga:'), got)
check('... copper and tin in their own colours', got.get('Copper Vein') != got.get('Tin Vein'), got)
pick(lua, 'Tin Vein')
check('... tin picked: its pill has the diamond in the list line\'s colour', lua.eval('pillMarks()') == 'Tin Vein=' + got.get('Tin Vein', '?'), lua.eval('pillMarks()'))
lua = world(data=MIXED, pre='NOFILE["M/micro_node_ore.tga"] = true')
got = dict(marks(lua))
check('a game without the diamond\'s file: the ring stands in, in the kind\'s colour', got.get('Copper Vein', '').startswith('M/micro_node.tga:') and 'none' not in got.get('Copper Vein', 'none'), got)
# the rows are every list's: one without pictures shows none
lua = world()
marks(lua)
lua.execute('OTHER = widget(widget()) ns.OpenMenu(OTHER, { { key = "a", label = "First" }, { key = "b", label = "Second" } }, "b", function() end, 100)')
check('a list without pictures, opened on the same rows: none, and its dot on the chosen line', lua.eval('rowMarks()') == 'a=none|b=none+dot', lua.eval('rowMarks()'))
lua.execute('ns.CloseMenu() ns.OpenMenu(OTHER, { { key = "a", label = "First", icon = "M/x.tga" }, { key = "b", label = "Second", icon = "M/y.tga", tint = { 0.5, 0.25, 1 } } }, "b", function() end, 100)')
check('a picture with no colour given is drawn as it is; the chosen line has its picture, no dot', lua.eval('rowMarks()') == 'a=M/x.tga:1.00,1.00,1.00|b=M/y.tga:0.50,0.25,1.00',
      lua.eval('rowMarks()'))
lua.execute('ns.CloseMenu()')

# ── 4. any width of band ───────────────────────────────────────────────────
bare, lost, chain, lone = [], [], [], []
for width in range(300, 1500, 50):
    lua = world(width)
    if lua.eval('band()') != '' or lua.eval('morePill().label') != '6 kinds': bare.append((width, lua.eval('band()')))
    if listed(lua)[1] != ALL6: lost.append(width)
    if lua.eval('chained()') is not True: chain.append(width)
    pick(lua, 'Wilted Peacebloom')
    if lua.eval('band()') != '*Wilted Peacebloom  3' or lua.eval('morePill().label') != '5 more' or lua.eval('chained()') is not True: lone.append((width, lua.eval('band()')))
check('a band of any width: no kind pill, "6 kinds"', not bare, bare[:3])
check('... every kind in the list, once, in order', not lost, lost[:3])
check('... the list pill beside the hide pill', not chain, chain[:5])
check('... a kind picked: its pill and "5 more", in a row', not lone, lone[:3])

# how many kinds, in words
lua = world(data='{ "herb", "Peacebloom", 4 }')
check('one kind on the map: "1 kind", and it is in the list, not a pill', lua.eval('morePill().label') == '1 kind' and lua.eval('band()') == '' and listed(lua)[1] == ['Peacebloom  4'],
      lua.eval('morePill().label'))
pick(lua, 'Peacebloom')
check('... picked: its pill, and no list pill with nothing more to list', lua.eval('band()') == '*Peacebloom  4' and lua.eval('morePill() == nil'), lua.eval('band()'))
lua.execute('local p = kindPills()[1] p.scripts.OnClick(p) tick()')
check('... its pill clicked: "1 kind" again', lua.eval('band()') == '' and lua.eval('morePill().label') == '1 kind', lua.eval('band()'))
lua = world(data='{ }')
check('nothing on the map: no pill of any kind', lua.eval('band()') == '' and lua.eval('morePill() == nil'), lua.eval('band()'))

# the kind asked for alone, with none on this map: said so, and always a pill
lua = world(pre='EX.db.nodeOnly, EX.db.nodeOnlyKind = "Tin Vein", "ore"')
check('only tin asked for, none here: "Tin Vein  0", marked, and no rings', lua.eval('band()') == '*Tin Vein  0' and lua.eval('dots()') == 0, lua.eval('band()'))
check('... the map\'s six behind "6 more"', lua.eval('morePill().label') == '6 more' and listed(lua)[1] == ALL6, lua.eval('morePill().label'))
lua = world(pre='EX.db.nodeOnly, EX.db.nodeOnlyKind = "Wilted Peacebloom", "herb"')
check('a kind looked at alone from the session before: it has the pill at once', lua.eval('band()') == '*Wilted Peacebloom  3' and lua.eval('dots()') == 3, lua.eval('band()'))
pills, rest = listed(lua)
check('... the rest in the list', sorted(pills + rest) == ALL6 and len(rest) == 5, (pills, rest))

# ── 5. over the map's corner (the full-screen map: no band) ────────────────
lua = world(foot=False)
at = lua.eval('morePill().pt')
check('no band: the list pill alone at the corner\'s foot', lua.eval('band()') == '' and lua.eval('morePill().label') == '6 kinds' and at[1] == 'BOTTOMLEFT' and at[5] == 64, (at[1], at[5]))
check('... with all six', listed(lua)[1] == ALL6)
pick(lua, 'Mageroyal')
check('... a kind picked: its pill over the list pill, 21 apart', lua.eval('band()') == '*Mageroyal  1' and lua.eval('kindPills()[1].pt[5]') == 85 and lua.eval('morePill().pt[5]') == 64,
      (lua.eval('kindPills()[1].pt[5]'), lua.eval('morePill().pt[5]')))
MANY = '{ ' + ', '.join('"herb", "Herb %02d", 1' % i for i in range(1, 21)) + ' }'
lua = world(foot=False, data=MANY)
pills, rest = listed(lua)
check('twenty kinds: "20 kinds", all twenty in the list, once', lua.eval('morePill().label') == '20 kinds' and pills == [] and len(rest) == 20 and len(set(rest)) == 20, len(rest))
lua = world(2000, data=MANY)
check('twenty kinds on a wide band: still no kind pill', lua.eval('band()') == '' and lua.eval('morePill().label') == '20 kinds', lua.eval('band()'))

# the band coming and going (the map made full screen and small again)
lua = world()
pick(lua, 'Earthroot')
lua.execute('FOOT_ON = false for _, h in ipairs(foot.modeHooks) do h(false) end')
check('made full screen with a kind picked: the pill over the list pill', lua.eval('band()') == '*Earthroot  9' and lua.eval('kindPills()[1].pt[1]') == 'BOTTOMLEFT'
      and lua.eval('morePill().pt[1]') == 'BOTTOMLEFT', (lua.eval('band()'), lua.eval('kindPills()[1].pt[1]')))
lua.execute('FOOT_ON = true for _, h in ipairs(foot.modeHooks) do h(true) end')
pills, rest = listed(lua)
check('made small again: in a row on the band, the other five in the list', pills == ['Earthroot  9'] and len(rest) == 5 and lua.eval('chained()') is True, (pills, rest))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
