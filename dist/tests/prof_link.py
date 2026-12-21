"""Shift and a click in the professions window: a link into the chat box (0.1.1139).

Reported: "shift+left click to link in chat doesn't work from our profession
windows, for recipe materials specifically, or recipes themselves".

Run here: the block of Professions.lua between "A click with a key held: a
link into the chat box" and its end, and the three click scripts cut out of
the file as they stand (a recipe's row, a material's tile, the picture of what
is made), against a game written down from its source: NO global GetItemInfo
(it is C_Item.GetItemInfo), `HandleModifiedItemClick` (a link goes into a chat
box that is open; Ctrl is the dressing room), and the game's own road for a
recipe (`C_TradeSkillUI.GetRecipeLink`).

    PYTHONPATH=<folder with lupa> python dist/tests/prof_link.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
SRC = io.open(os.path.join(ADDON, 'Professions.lua'), encoding='utf-8').read()


def cut(a, b, src=SRC):
    i = src.index(a)
    return src[i:src.index(b, i)]


A = '-- ── A click with a key held: a link into the chat box'
NEW = A in SRC
BLOCK = cut(A, '-- ── end of a click with a key held') if NEW else ''
ROW = cut('    r:SetScript("OnClick", function(self)', '    return r\nend')
TILE = cut('        t:SetScript("OnMouseUp", function(self', '        t:Hide()\n        d.tiles[i] = t')
try:
    PICTURE = cut('    d.box:SetScript("OnMouseUp", function(', '    d.makes = text(d.box, 10, true)')
except ValueError:
    PICTURE = ''

n, fails = [0], []


def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' | got ' + str(got)))


HEAD = r'''
MinimalUIDB = {}
P = { db = { collapsed = {} }, Refresh = function() LOG[#LOG + 1] = "list drawn again" end }
BD = { Unask = function() end }
rows = {}
function paintRow() end
function showDetail() LOG[#LOG + 1] = "detail shown" end
function call(f, ...) if type(f) ~= "function" then return end local r = { pcall(f, ...) } if r[1] then return unpack(r, 2) end end
SECRET = {}
function issecretvalue(v) return SECRET[v] == true end
LOG, CHAT, SHIFT, CTRL, ALT, NOW = {}, false, false, false, false, "LeftButton"
function said() return table.concat(LOG, "; ") end
-- the game (Bindings_Camelot.xml, ItemButtonTemplate.lua, ChatFrameUtilOverrides.lua)
function IsModifiedClick(what)
  if what == nil then return SHIFT or CTRL or ALT end
  if what == "CHATLINK" then return SHIFT and NOW == "LeftButton" end
  if what == "DRESSUP" then return CTRL and NOW == "LeftButton" end
  return false
end
ChatFrameUtil = { GetActiveWindow = function() return CHAT and {} or nil end,
                  InsertLink = function(link) if not CHAT then return false end LOG[#LOG + 1] = "linked " .. link return true end }
ChatEdit_InsertLink = ChatFrameUtil.InsertLink
function HandleModifiedItemClick(link)
  if not link then return false end
  if IsModifiedClick("CHATLINK") and ChatFrameUtil.InsertLink(link) then return true end
  if IsModifiedClick("DRESSUP") then LOG[#LOG + 1] = "dressing room " .. link return true end
  return false
end
ITEMS = { [2589] = "[Linen Cloth]", [2320] = "[Coarse Thread]", [2568] = "[Brown Linen Vest]" }
C_Item = { GetItemInfo = function(id) local l = ITEMS[id] if l == "RAISE" then error("no") end if l then return (l:gsub("[%[%]]", "")), l end end,
           RequestLoadItemDataByID = function(id) LOG[#LOG + 1] = "asked for item " .. id end }
RECIPES = { [100] = { link = "[Tailoring: Brown Linen Vest]", out = { hyperlink = "[Brown Linen Vest]", itemID = 2568 } } }
C_TradeSkillUI = {
  GetRecipeLink = function(id) local r = RECIPES[id] if r and r.link == "RAISE" then error("no") end return r and r.link end,
  GetRecipeOutputItemData = function(id) local r = RECIPES[id] return r and r.out end,
  GetRecipeItemLink = function(id) local r = RECIPES[id] return r and r.itemLink end,
}
function newFrame()
  local f = { scripts = {} }
  function f:SetScript(k, fn) self.scripts[k] = fn end
  function f:Hide() end
  return f
end
function keys(s) SHIFT, CTRL, ALT = s:find("shift") ~= nil, s:find("ctrl") ~= nil, s:find("alt") ~= nil end
function counted(what) local t = MinimalUIDB and MinimalUIDB.proflink or {} return t[what] or 0 end
function total() local n = 0 for _, v in pairs(MinimalUIDB and MinimalUIDB.proflink or {}) do n = n + v end return n end
'''

lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute(HEAD)
if BLOCK:
    lua.globals().SRC = BLOCK
    lua.execute('assert(loadstring(SRC, "Professions.lua"))(); LK = P.Link')
lua.globals().ROW, lua.globals().TILE, lua.globals().PICTURE = ROW, TILE, PICTURE
lua.execute('''
R = newFrame(); assert(loadstring("local r = ...\\n" .. ROW, "row"))(R)
TL = newFrame(); TL.name = { GetText = function() return "" end }
assert(loadstring("local t, d, i = ...\\n" .. TILE, "tile"))(TL, { tiles = {} }, 1)
D = { box = newFrame() }
if PICTURE ~= "" then assert(loadstring("local d = ...\\n" .. PICTURE, "picture"))(D) end
function row(e, held, button) LOG = {}; keys(held or ""); NOW = button or "LeftButton"; R.entry = e; R.scripts.OnClick(R, NOW); keys("") return said() end
function tile(id, held, button) LOG = {}; keys(held or ""); NOW = button or "LeftButton"; TL.itemID = id; TL.scripts.OnMouseUp(TL, NOW); keys("") return said() end
function picture(e, held, button) LOG = {}; keys(held or ""); NOW = button or "LeftButton"; current = e; if D.box.scripts.OnMouseUp then D.box.scripts.OnMouseUp(D.box, NOW) end keys("") return said() end
VEST = { id = 100, name = "Brown Linen Vest" }
''')
ev = lua.eval

# ── 1. the report: a material
lua.execute('CHAT = true')
r = ev('tile(2589, "shift")')
check('Shift and a left click on a material, the chat box open: its link goes into the chat box', r == 'linked [Linen Cloth]', r)
# ── 2. the report: a recipe
lua.execute('current = nil')
r = ev('row(VEST, "shift")')
check('Shift and a left click on a recipe, the chat box open: the recipe\'s link goes into the chat box', r == 'linked [Tailoring: Brown Linen Vest]', r)
check('... and the recipe is not picked by that click (as in the game\'s own window)', ev('current') is None and ev('P.selected') is None)

if NEW:
    check('... each on record', ev('counted("material: taken by the game (a link in the chat box, the dressing room)")') == 1
          and ev('counted("recipe: taken by the game (a link in the chat box, the dressing room)")') == 1, lua.eval('MinimalUIDB.proflink'))
    # ── 3. a recipe's row
    r = ev('row(VEST)')
    check('no key held: the recipe is picked as ever', r == 'detail shown' and ev('current == VEST') and ev('P.selected') == 100 and ev('P.qty') == 1, r)
    lua.execute('current, P.selected = nil, nil; CHAT = false')
    r = ev('row(VEST, "shift")')
    check('no chat box open: nothing written, the recipe not picked', r == '' and ev('current') is None, r)
    check('... said so in the record', ev('counted("recipe: not taken (no chat box was open)")') == 1, lua.eval('MinimalUIDB.proflink'))
    lua.execute('CHAT = true')
    r = ev('row(VEST, "alt")')
    check('Alt and a click: not a link, not picked; the record says a chat box was open', r == '' and ev('current') is None and ev('counted("recipe: not taken (a chat box was open)")') == 1, r)
    r = ev('row({ header = true, name = "Armor" }, "shift")')
    check('a heading with a key held folds as ever', r == 'list drawn again' and ev('P.db.collapsed.Armor') is True, r)
    r = ev('row(nil, "shift")')
    check('a row with nothing in it: nothing, nothing raised', r == '', r)
    lua.execute('RECIPES[101] = { out = { hyperlink = "[Linen Belt]" } }')
    r = ev('row({ id = 101 }, "shift")')
    check('the game gives no recipe link: the link of what it makes', r == 'linked [Linen Belt]' and ev('counted("recipe, by the link of what it makes: taken by the game (a link in the chat box, the dressing room)")') == 1, r)
    lua.execute('RECIPES[102] = { link = "RAISE", out = { itemID = 2568 } }')
    r = ev('row({ id = 102 }, "shift")')
    check('the game raises on the recipe link, and what is made has only its number: that item\'s link', r == 'linked [Brown Linen Vest]', r)
    lua.execute('RECIPES[103] = { itemLink = "[Linen Bag]" }')
    r = ev('row({ id = 103 }, "shift")')
    check('... or the game\'s older call for the made item', r == 'linked [Linen Bag]', r)
    lua.execute('RECIPES[104] = {}')
    r = ev('row({ id = 104 }, "shift")')
    check('no link of any kind: nothing, said in the record, the recipe still not picked', r == '' and ev('current') is None and ev('counted("recipe: the game gave no link for it")') == 1, r)
    lua.execute('RECIPES[105] = { link = "" , out = { hyperlink = "[Linen Boots]" } }')
    r = ev('row({ id = 105 }, "shift")')
    check('an empty recipe link is no link', r == 'linked [Linen Boots]', r)
    lua.execute('SECRET["hidden link"] = true; RECIPES[106] = { link = "hidden link" }')
    r = ev('row({ id = 106 }, "shift")')
    check('a hidden link is not handed on', r == '', r)
    lua.execute('local g = C_TradeSkillUI.GetRecipeLink; C_TradeSkillUI.GetRecipeLink = nil; OUT = row(VEST, "shift"); C_TradeSkillUI.GetRecipeLink = g')
    check('a game with no recipe link call: the made item\'s link', ev('OUT') == 'linked [Brown Linen Vest]', ev('OUT'))
    r = ev('row(VEST, "ctrl")')
    check('Ctrl and a left click: the game\'s dressing room, as its own window does', r == 'dressing room [Tailoring: Brown Linen Vest]', r)

    # ── 4. a material's tile
    before = ev('total()')
    r = ev('tile(2589)')
    check('a plain click on a material: nothing, and nothing asked of the game', r == '' and ev('total()') == before, r)
    r = ev('tile(2589, "shift", "RightButton")')
    check('the right button: nothing, and nothing asked of the game', r == '' and ev('total()') == before, r)
    r = ev('tile(nil, "shift")')
    check('a tile with no item: nothing', r == '', r)
    r = ev('tile(9999, "shift")')
    check('an item the game does not know yet: asked for, said in the record', r == 'asked for item 9999' and ev('counted("material: the game gave no link for it")') == 1, r)
    lua.execute('ITEMS[7777] = "RAISE"')
    r = ev('tile(7777, "shift")')
    check('the game raises on an item: nothing raised here', r == 'asked for item 7777', r)
    lua.execute('CHAT = false')
    r = ev('tile(2589, "shift")')
    check('no chat box open: nothing written', r == '' and ev('counted("material: not taken (no chat box was open)")') == 1, r)
    lua.execute('CHAT = true')
    r = ev('tile(2568, "ctrl")')
    check('Ctrl and a left click on a material: the dressing room', r == 'dressing room [Brown Linen Vest]', r)
    check('the global the game does not have is asked nowhere in the tile', 'GetItemInfo' not in TILE and ev('GetItemInfo') is None)

    # ── 5. the picture of what is made
    r = ev('picture(VEST, "shift")')
    check('Shift and a left click on the made item\'s picture: its link', r == 'linked [Brown Linen Vest]' and ev('counted("what is made: taken by the game (a link in the chat box, the dressing room)")') == 1, r)
    r = ev('picture(VEST)')
    check('a plain click on it: nothing', r == '', r)
    before = ev('total()')
    r = ev('picture(VEST, "shift", "RightButton")')
    check('the right button on it: nothing, and nothing asked of the game', r == '' and ev('total()') == before, r)
    r = ev('picture(nil, "shift")')
    check('no recipe picked: nothing, nothing raised', r == '', r)
    r = ev('picture({ id = 104 }, "shift")')
    check('a recipe that makes no item: nothing, said in the record', r == '' and ev('counted("what is made: the game gave no link for it")') == 1, r)

    # ── 6. the pieces
    lua.execute('MinimalUIDB = nil')
    r = ev('tile(2589, "shift")')
    check('no saved settings yet: linked all the same', r == 'linked [Linen Cloth]', r)
    lua.execute('MinimalUIDB = {}; local h = HandleModifiedItemClick; HandleModifiedItemClick = nil; OUT = tile(2589, "shift"); HandleModifiedItemClick = h')
    check('a game with no handler: nothing raised, said as not taken', ev('OUT') == '' and ev('counted("material: not taken (a chat box was open)")') == 1, ev('OUT'))
    lua.execute('local c = ChatFrameUtil; ChatFrameUtil = nil; HandleModifiedItemClick = function() return false end; OUT = tile(2589, "shift"); ChatFrameUtil = c')
    check('a game with no word on its chat box: nothing raised', ev('OUT') == '', ev('OUT'))

print('passed %d of %d' % (n[0] - len(fails), n[0]))
sys.exit(1 if fails else 0)
