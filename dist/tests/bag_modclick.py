"""A click on a bag tile with a key held (0.1.1134).

Reported: "we need to make sure we can shift+click an item in bags and have it
write to the chat log like in vanilla. right now it equips it straight to the
character".

Run here: the tile's own three scripts (PreClick, PostClick, the OnClick hook)
cut out of Bags.lua as they stand, with the two blocks they call ("a spell
waits", "a key held"), against the game's click path for a secure action
button written down from its source (Blizzard_FrameXML/SecureTemplates.lua:
the modifier prefix, the five places an attribute is looked for, the word for
"none here", the "item" action that EQUIPS what can be worn) and the game's
`HandleModifiedItemClick` and its modified clicks (Bindings_Camelot.xml: a
link is Shift and the LEFT button, the dressing room Ctrl and the left, a
split Shift, the loot switch Shift).

    PYTHONPATH=<folder with lupa> python dist/tests/bag_modclick.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
BAGS = io.open(os.path.join(ADDON, 'Bags.lua'), encoding='utf-8').read()


def cut(src, a, b):
    i = src.index(a)
    return src[i:src.index(b, i)]


AIM = cut(BAGS, '-- ── A click on a tile while a spell waits', '-- ── end of a click on a tile while a spell waits')
try:
    MOD = cut(BAGS, '-- ── A click on a tile with a key held', '-- ── end of a click on a tile with a key held')
except ValueError:
    MOD = ''  # (the code of before: the tile is played as it was)
SCRIPTS = cut(BAGS, '    b:SetScript("PreClick", function(self, button, down)', '    -- (a slip of the mouse while a spell waits for a click is not a drag)')

n, fails = [0], []


def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' | got ' + str(got)))


HEAD = r'''
MinimalUIDB = {}
B = {}
ns = { modules = {} }
combat = false
ITEMS = { ["1 3"] = { name = "Rusty Helm", wear = true }, ["1 4"] = { name = "Linen Cloth", n = 5 },
          ["2 5"] = { name = "Haunch of Meat" }, ["2 7"] = { name = "Small Clam", loot = true }, ["-1 2"] = { name = "Old Key" } }
LOG, WAIT, CURSOR, CHAT = {}, nil, false, false
SHIFT, CTRL, ALT, NOW = false, false, false, nil
local function log(s) LOG[#LOG + 1] = s end
function said() return table.concat(LOG, "; ") end
function clear() LOG = {} end
function keys(s) SHIFT, CTRL, ALT = s:find("shift") ~= nil, s:find("ctrl") ~= nil, s:find("alt") ~= nil end
function GetTime() return 100 end
function InCombatLockdown() return combat end
function IsShiftKeyDown() return SHIFT end
function CursorHasItem() return CURSOR end
function ClearCursor() CURSOR = false end
function SpellCanTargetItem() return WAIT ~= nil end
function SpellCanTargetItemID() return false end
-- the game's modified clicks (Bindings_Camelot.xml)
function IsModifiedClick(what)
  if what == nil then return SHIFT or CTRL or ALT end
  if what == "CHATLINK" then return SHIFT and NOW == "LeftButton" end
  if what == "DRESSUP" then return CTRL and NOW == "LeftButton" end
  if what == "EXPANDITEM" then return SHIFT and NOW == "RightButton" end
  if what == "SPLITSTACK" or what == "AUTOLOOTTOGGLE" then return SHIFT end
  return false
end
ChatFrameUtil = { GetActiveWindow = function() return CHAT and {} or nil end }
-- (Blizzard_ItemButton: a link into the open chat box, the dressing room, else no)
function HandleModifiedItemClick(link)
  if not link then return false end
  if IsModifiedClick("CHATLINK") and CHAT then log("linked " .. link) return true end
  if IsModifiedClick("DRESSUP") then log("dressing room " .. link) return true end
  return false
end
StackSplitFrame = { OpenStackSplitFrame = function(self, n) log("split box " .. n) end }
UIErrorsFrame = { AddMessage = function(self, s) log("red line: " .. s) end }
function AutoEquipCursorItem() log("PUT ON (the piece clicked)") CURSOR = false end
function PickupMerchantItem() log("sold") CURSOR = false end
C_Container = { UseContainerItem = function(bag, slot)
  local it = ITEMS[bag .. " " .. slot]
  if WAIT then log(WAIT .. " given " .. bag .. " " .. slot) WAIT = nil
  elseif it and it.loot then log("opened " .. bag .. " " .. slot)
  else log("used " .. bag .. " " .. slot) end
end }
C_Item = {
  IsEquippableItem = function(name) for _, it in pairs(ITEMS) do if it.name == name and it.wear then return true end end return false end,
  IsEquippedItem = function() return false end,
  EquipItemByName = function(name) log("PUT ON by name " .. name) end,
}
-- a secure action button: the modifier prefix and the five places an attribute is looked for
local SUFFIX = { LeftButton = "1", RightButton = "2", MiddleButton = "3" }
local function prefix()
  local p = ""
  if SHIFT then p = "shift-" .. p end
  if CTRL then p = "ctrl-" .. p end
  if ALT then p = "alt-" .. p end
  return p
end
local function modified(b, name, button)
  local s, p, a = SUFFIX[button] or "", prefix(), b.attr
  local v = a[p .. name .. s]
  if v == nil then v = a["*" .. name .. s] end
  if v == nil then v = a[p .. name .. "*"] end
  if v == nil then v = a["*" .. name .. "*"] end
  if v == nil then v = a[name] end
  if v == "" then v = nil end -- ATTRIBUTE_NOOP
  return v
end
local function act(b, button)
  local kind = modified(b, "type", button)
  if kind == "item" then
    local item = modified(b, "item", button)
    local it = ITEMS[item]
    if it and it.wear then C_Item.EquipItemByName(it.name)
    elseif item then C_Container.UseContainerItem(b.bag, b.slot) end
  end
  if SpellCanTargetItem() then
    local bag, slot = modified(b, "target-bag", button), modified(b, "target-slot", button)
    if slot and bag then C_Container.UseContainerItem(bag, slot) end
  end
end
-- our file's own helpers, as the tile's scripts name them
function call(f, ...) if f then return f(...) end end
function itemInfo(bag, slot)
  local it = ITEMS[bag .. " " .. slot]
  if not it then return nil end
  return { hyperlink = "[" .. it.name .. "]", stackCount = it.n or 1, hasLoot = it.loot or false, isLocked = it.locked or false,
           hasNoValue = false, itemID = 1 }
end
function equipsDirectly(bag, slot) local it = ITEMS[bag .. " " .. slot] return it and it.wear or false end
function pickup(bag, slot) log((CURSOR and "put down at " or "picked up ") .. bag .. " " .. slot) CURSOR = not CURSOR end
function secret() return false end
function num(v) return type(v) == "number" end
function newTile(bag, slot)
  local b = { bag = bag, slot = slot, attr = {}, scripts = {}, hooks = {} }
  function b:SetAttribute(k, v)
    if combat then error("attributes can't be changed in a fight") end
    self.attr[k] = v
  end
  function b:GetAttribute(k) return self.attr[k] end
  function b:SetScript(k, f) self.scripts[k] = f end
  function b:HookScript(k, f) self.hooks[k] = f end
  return b
end
-- a click of the mouse: press, then release; acted on at the release. `skip`: the release is outside the tile.
function click(b, button, skip)
  NOW = button
  for _, down in ipairs({ true, false }) do
    if not (skip and not down) then
      b.scripts.PreClick(b, button, down)
      if not down then
        local ok, err = pcall(act, b, button)
        if not ok then log("THE GAME RAISED: " .. tostring(err)) end
      end
      b.hooks.OnClick(b, button, down)
      b.scripts.PostClick(b, button, down)
    end
  end
  NOW = nil
end
'''


def game():
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(HEAD)
    for name, src in (('aim', AIM), ('mod', MOD)):
        if src:
            lua.globals().SRC = src
            lua.execute('assert(loadstring(SRC, "Bags.lua"))()')
    lua.globals().SCRIPTS = SCRIPTS
    lua.execute('''
    local dress = assert(loadstring("local b = ...\\n" .. SCRIPTS, "Bags.lua tile"))
    function tile(bag, slot)
      local b = newTile(bag, slot)
      if bag >= 0 then
        if B.interact then b:SetAttribute("*type2", nil) else b:SetAttribute("*type2", "item") end
        b:SetAttribute("item", bag .. " " .. slot)
        B.AimAttrs(b, bag, slot)
        if B.ModAttrs then B.ModAttrs(b) end
      end
      dress(b)
      return b
    end
    function go(b, button, held, skip) clear() keys(held or "") local ok, err = pcall(click, b, button, skip) keys("") if not ok then return "RAISED " .. tostring(err) end return said() end
    function counted(what) return MinimalUIDB.bagmod and MinimalUIDB.bagmod[what] or 0 end
    ''')
    return lua


lua = game()
ev = lua.eval
lua.execute('HELM, CLOTH, MEAT, CLAM, KEY, EMPTY = tile(1, 3), tile(1, 4), tile(2, 5), tile(2, 7), tile(-1, 2), tile(3, 9)')

# ── 1. the report: Shift and a click on a piece of gear
lua.execute('CHAT = true')
r = ev('go(HELM, "LeftButton", "shift")')
check('Shift and a left click on gear, the chat box open: its link goes into the chat box, nothing else', r == 'linked [Rusty Helm]', r)
r = ev('go(HELM, "RightButton", "shift")')
check('Shift and a right click on gear, the chat box open: NOT put on (the game links by the left button only: nothing)', r == '', r)
lua.execute('CHAT = false')
r = ev('go(HELM, "RightButton", "shift")')
check('Shift and a right click on gear, no chat box: NOT put on, nothing', r == '', r)
r = ev('go(HELM, "LeftButton", "shift")')
check('Shift and a left click on gear, no chat box: nothing, and not picked up', r == '' and ev('CURSOR') is False, r)
check('... each said in the record', ev('counted("left click, a key held: taken by the game (a link in the chat box, the dressing room)")') == 1
      and ev('counted("right click, a key held: nothing done (a chat box was open)")') == 1
      and ev('counted("right click, a key held: nothing done (no chat box was open)")') == 1
      and ev('counted("left click, a key held: nothing done (no chat box was open)")') == 1, lua.eval('MinimalUIDB.bagmod'))

# ── 2. the other keys, and stacks
for held in ('ctrl', 'alt', 'ctrl shift', 'alt shift', 'alt ctrl', 'alt ctrl shift'):
    r = ev('go(HELM, "RightButton", "%s")' % held)
    check('%s and a right click on gear: not put on' % held, r == '', r)
    r = ev('go(MEAT, "RightButton", "%s")' % held)
    check('%s and a right click on food: not eaten' % held, r == '', r)
r = ev('go(HELM, "LeftButton", "ctrl")')
check('Ctrl and a left click on gear: the dressing room, not picked up', r == 'dressing room [Rusty Helm]', r)
r = ev('go(HELM, "LeftButton", "alt")')
check('Alt and a left click: nothing, not picked up', r == '', r)
r = ev('go(CLOTH, "LeftButton", "shift")')
check('Shift and a left click on a stack, no chat box: the split box', r == 'split box 5', r)
r = ev('go(CLOTH, "RightButton", "shift")')
check('Shift and a right click on a stack: the split box too (the game splits by Shift with either button), nothing used', r == 'split box 5', r)
lua.execute('CHAT = true')
r = ev('go(CLOTH, "LeftButton", "shift")')
check('Shift and a left click on a stack, the chat box open: the link comes first', r == 'linked [Linen Cloth]', r)
lua.execute('CHAT = false; ITEMS["1 4"].locked = true')
r = ev('go(CLOTH, "LeftButton", "shift")')
check('a stack that is locked: no split box', r == '', r)
lua.execute('ITEMS["1 4"].locked = nil; CURSOR = true')
r = ev('go(CLOTH, "RightButton", "shift")')
check('something on the cursor: no split box', r == '', r)
r = ev('go(CLOTH, "LeftButton", "shift")')
check('... and a left click still puts it down, a key held or not', r == 'put down at 1 4', r)
lua.execute('CURSOR = true')
r = ev('go(EMPTY, "LeftButton", "shift")')
check('... on an empty slot too', r == 'put down at 3 9', r)
lua.execute('CURSOR, CHAT = true, true')
r = ev('go(HELM, "LeftButton", "shift")')
check('something on the cursor and the chat box open: the link, and the cursor keeps what it holds', r == 'linked [Rusty Helm]' and ev('CURSOR') is True, r)
lua.execute('CURSOR, CHAT = false, false')
r = ev('go(CLOTH, "LeftButton", "alt")')
check('Alt and a left click on a stack: no split box (Shift is the key for it)', r == '', r)

r = ev('go(EMPTY, "LeftButton", "shift")')
check('an empty slot, nothing on the cursor, a key held: nothing', r == '' and ev('CURSOR') is False, r)
lua.execute('CHAT = true')
r = ev('go(KEY, "LeftButton", "shift")')
check('a key on the keyring, Shift and a left click, the chat box open: linked', r == 'linked [Old Key]', r)
lua.execute('CHAT = false')

# ── 3. no key held: as ever
r = ev('go(HELM, "RightButton")')
check('a plain right click on gear puts on the piece clicked', r == 'picked up 1 3; PUT ON (the piece clicked)', r)
check('... and the tile is as it was after it', ev('HELM.attr["*type2"]') == 'item' and ev('HELM.savedType2') is None)
r = ev('go(MEAT, "RightButton")')
check('a plain right click on food uses it', r == 'used 2 5', r)
r = ev('go(HELM, "LeftButton")')
check('a plain left click picks up', r == 'picked up 1 3', r)
lua.execute('CURSOR = false')
r = ev('go(CLAM, "RightButton")')
check('a plain right click on a clam opens it', r == 'opened 2 7', r)

# ── 4. what holds loot: Shift and a right click still opens it (the game's own exception)
lua.execute('BEFORE = 0; for _, v in pairs(MinimalUIDB.bagmod) do BEFORE = BEFORE + v end')
r = ev('go(CLAM, "RightButton", "shift")')
check('Shift and a right click on a clam: opened', r == 'opened 2 7', r)
lua.execute('AFTER = 0; for _, v in pairs(MinimalUIDB.bagmod) do AFTER = AFTER + v end')
check('... and the block is back on the tile after it', ev('CLAM.attr["shift-type2"]') == '' and ev('CLAM.modOpen') is None)
check('... nothing said of it in the record (it was no click of ours)', ev('AFTER') == ev('BEFORE'), '%s %s' % (ev('BEFORE'), ev('AFTER')))
r = ev('go(CLAM, "RightButton", "ctrl")')
check('Ctrl is not the loot key: a clam is not opened by it', r == '', r)
r = ev('go(CLAM, "LeftButton", "shift")')
check('Shift and a LEFT click on a clam: not opened', r == '', r)
r = ev('go(CLAM, "RightButton", "shift", true)')
check('the release outside the tile: nothing opened', r == '', r)
lua.execute('ITEMS["2 7"] = { name = "Rusty Helm", wear = true }')
r = ev('go(CLAM, "RightButton", "shift")')
check('... and the block is put back at the next press: gear now in that slot is not put on', r == '' and ev('CLAM.attr["shift-type2"]') == '', r)
lua.execute('ITEMS["2 7"] = { name = "Small Clam", loot = true }')

# ── 5. in a fight nothing of a tile can be changed, and nothing needs to be
lua.execute('combat = true')
r = ev('go(HELM, "RightButton", "shift")')
check('in a fight, Shift and a right click on gear: not put on, nothing raised', r == '', r)
r = ev('go(CLAM, "RightButton", "shift")')
check('in a fight, Shift and a right click on a clam: nothing (the block can\'t be lifted there), nothing raised', r == '', r)
r = ev('go(HELM, "LeftButton", "shift")')
check('in a fight, Shift and a left click, no chat box: nothing', r == '', r)
r = ev('go(MEAT, "RightButton")')
check('in a fight, a plain right click on food: used', r == 'used 2 5', r)
lua.execute('combat = false')

# ── 6. at a vendor, and with a spell waiting
lua.execute('B.interact, B.sellMode = "sell", true; for _, t in ipairs({ HELM, CLOTH, MEAT, CLAM }) do t:SetAttribute("*type2", nil) end')
r = ev('go(HELM, "RightButton")')
check('at a vendor a plain right click sells', r == 'picked up 1 3; sold', r)
r = ev('go(HELM, "RightButton", "shift")')
check('at a vendor Shift and a right click does not sell', r == '', r)
lua.execute('B.interact, B.sellMode = nil, nil; for _, t in ipairs({ HELM, CLOTH, MEAT, CLAM }) do t:SetAttribute("*type2", "item") end')
lua.execute('WAIT = "Disenchant"')
r = ev('go(HELM, "LeftButton", "shift")')
check('a spell waiting for an item, Shift and a left click: the spell is given the piece, as before', r == 'Disenchant given 1 3', r)

# ── 7. the pieces
check('the right button\'s block is under every key\'s name the game can ask by', sorted(lua.eval('B.MOD_KEYS').values()) ==
      sorted(['shift-', 'ctrl-', 'alt-', 'ctrl-shift-', 'alt-shift-', 'alt-ctrl-', 'alt-ctrl-shift-']))
check('... and is the game\'s word for "none here", on the right button alone',
      all(ev('HELM.attr["%stype2"]' % k) == '' and ev('HELM.attr["%stype1"]' % k) is None for k in lua.eval('B.MOD_KEYS').values()))
check('the keyring\'s tiles carry none of it', ev('KEY.attr["shift-type2"]') is None)
lua.execute('MinimalUIDB = nil')
r = ev('go(HELM, "RightButton", "shift")')
check('no saved settings yet: the click still goes, nothing raised', r == '', r)
lua.execute('MinimalUIDB = {}; ChatFrameUtil = nil')
r = ev('go(HELM, "LeftButton", "shift")')
check('a game with no word on its chat box: nothing raised', r == '', r)
check('a tile is given the block as it is made (Bags.lua as written)', cut(BAGS, 'local function newButton(bag, slot)', 'b.SplitStack = splitStack').count('B.ModAttrs(b)') == 1)

print('passed %d of %d' % (n[0] - len(fails), n[0]))
sys.exit(1 if fails else 0)
