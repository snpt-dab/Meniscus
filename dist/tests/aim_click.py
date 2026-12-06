"""A left click on a bag tile while a spell waits for an item (0.1.859).

Reported: "i'm trying to disenchant an item in my bags, but left-clicking
while having a disenchant cursor active, equips the item instead of
disenchanting it".

The stand-in is the game's own click path for a secure action button, written
down from its source (Blizzard_FrameXML/SecureTemplates.lua): how an attribute
is looked up for a button and modifier, the "item" action (which EQUIPS what
can be worn and is not worn, and only otherwise uses the slot), and the step
after every click that hands "target-bag" / "target-slot" to a spell that can
take an item. Against it run the real `B.Aiming`, `B.AimAttrs`, `B.AimPre` and
`B.AimAfter` out of Bags.lua. The way of before 0.1.859 (the left button given
the "item" action for the wait) is played too, and equips: the report.

    PYTHONPATH=<folder with lupa> python dist/tests/aim_click.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
BAGS = io.open(os.path.join(ADDON, 'Bags.lua'), encoding='utf-8').read()


def cut(src, a, b):
    i = src.index(a)
    return src[i:src.index(b, i)]


BLOCK = cut(BAGS, '-- ── A click on a tile while a spell waits', '-- ── end of a click on a tile while a spell waits')

n, fails = [0], []


def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' | got ' + str(got)))


HEAD = r'''
MinimalUIDB = {}
B = {}
combat = false
-- the game: what lies where, what a spell waits for, and what was done
ITEMS = { ["1 3"] = { name = "Rusty Helm", wear = true }, ["0 1"] = { name = "Rusty Helm", wear = true },
          ["2 5"] = { name = "Haunch of Meat" }, ["-1 2"] = { name = "Old Key" } }
WAIT, WAITID, LOG = nil, nil, {}
local function log(s) LOG[#LOG + 1] = s end
function said() return table.concat(LOG, "; ") end
function clear() LOG = {} end
function SpellCanTargetItem() if WAIT == "raises" then error("no") end return WAIT ~= nil end
if HAS_ID then function SpellCanTargetItemID() return WAITID ~= nil end end
function SpellIsTargeting() return WAIT ~= nil or WAITID ~= nil end
function InCombatLockdown() return combat end
C_Container = { UseContainerItem = function(bag, slot)
  local it = ITEMS[bag .. " " .. slot]
  if WAIT or WAITID then
    log((WAIT or WAITID) .. " given " .. bag .. " " .. slot .. (it and "" or " (empty)"))
    if it then WAIT, WAITID = nil, nil end
  else
    log("used " .. bag .. " " .. slot)
  end
end }
C_Item = {
  IsEquippableItem = function(name) for _, it in pairs(ITEMS) do if it.name == name and it.wear then return true end end return false end,
  IsEquippedItem = function(name) return false end,
  EquipItemByName = function(name) log("EQUIPPED " .. name) end,
}
-- SecureCmdItemParse / SecureCmdUseItem, for "bag slot"
local function parse(item)
  local bag, slot = item:match("^(%-?%d+) (%d+)$")
  bag, slot = tonumber(bag), tonumber(slot)
  local it = ITEMS[item]
  return it and it.name or item, bag, slot
end
-- a secure action button: attributes, and the lookup the game does for a button and the modifier held
MOD = ""
local SUFFIX = { LeftButton = "1", RightButton = "2", MiddleButton = "3" }
function newTile(bag, slot)
  local b = { bag = bag, slot = slot, attr = {} }
  function b:SetAttribute(k, v)
    if combat then error("attributes can't be changed in a fight") end
    self.attr[k] = v
  end
  function b:GetAttribute(k) return self.attr[k] end
  return b
end
local function modified(b, name, button)
  local s = SUFFIX[button] or ""
  local a = b.attr
  local v = a[MOD .. name .. s]
  if v == nil then v = a["*" .. name .. s] end
  if v == nil then v = a[MOD .. name .. "*"] end
  if v == nil then v = a["*" .. name .. "*"] end
  if v == nil then v = a[name] end
  return v
end
local ACTIONS = {}
function ACTIONS.item(b, button)
  local item = modified(b, "item", button)
  if item then
    local name, bag, slot = parse(item)
    if C_Item.IsEquippableItem(name) and not C_Item.IsEquippedItem(name) then
      C_Item.EquipItemByName(name)
    else
      C_Container.UseContainerItem(bag, slot)
    end
  end
end
local function act(b, button)
  local kind = modified(b, "type", button)
  if kind and ACTIONS[kind] then ACTIONS[kind](b, button) end
  -- "Target predefined item, if we just cast a spell that targets an item"
  if SpellCanTargetItem() or SpellCanTargetItemID() then
    local bag, slot = modified(b, "target-bag", button), modified(b, "target-slot", button)
    if slot then
      if bag then C_Container.UseContainerItem(bag, slot) else log("used worn " .. slot) end
    end
  end
end
-- a click of the mouse: press, then release; a real mouse click is acted on at the release
-- (EDGE = "down": a click sent by code, acted on at the press). `pre` / `hook` are our tile's scripts.
EDGE = "up"
function click(b, button, pre, hook)
  for _, down in ipairs({ true, false }) do
    pre(b, button, down)
    if (EDGE == "down") == down then
      local ok, err = pcall(act, b, button)
      if not ok then log("THE GAME RAISED: " .. tostring(err)) end
    end
    hook(b, button, down)
  end
end
'''


def game(has_id=True, src=BLOCK):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.globals().HAS_ID = has_id
    lua.execute(HEAD)
    if not has_id:
        # the game's own step calls it unguarded; a game without it never reaches that line with a spell that way
        lua.execute('SCI = nil')
    lua.globals().SRC = src
    lua.execute('assert(loadstring(SRC, "Bags.lua"))()')
    lua.execute('''
    -- our tile, as newButton makes it and as its scripts go about a click
    function tile(bag, slot)
      local b = newTile(bag, slot)
      if bag >= 0 then
        b:SetAttribute("*type2", "item")
        b:SetAttribute("item", bag .. " " .. slot)
        B.AimAttrs(b, bag, slot)
      end
      return b
    end
    function pre(b, button, down) return B.AimPre(b, button, down) end
    function hook(b, button, down)
      if b.aimed then B.AimAfter(b, down) return end
      if down then return end
      if button == "LeftButton" then LOG[#LOG + 1] = "picked up " .. b.bag .. " " .. b.slot end
      if button == "RightButton" then LOG[#LOG + 1] = "our own right click" end
    end
    function go(b, button) clear() click(b, button or "LeftButton", pre, hook) return said() end
    -- the tile of before 0.1.859: the left button given the "item" action while a spell waited
    function oldTile(bag, slot)
      local b = newTile(bag, slot)
      b:SetAttribute("*type2", "item") b:SetAttribute("item", bag .. " " .. slot)
      return b
    end
    function oldGo(b)
      clear()
      b:SetAttribute("type1", WAIT and "item" or nil)
      click(b, "LeftButton", function(s, button, down) local now = WAIT ~= nil if down then s.aimed = now else s.aimed = s.aimed or now end end,
        function(s, button, down) if s.aimed then return end if down then return end LOG[#LOG + 1] = "picked up " .. s.bag .. " " .. s.slot end)
      return said()
    end
    ''')
    return lua


lua = game()
# ── 1. the report, and the way of before
lua.execute('HELM = oldTile(1, 3) WAIT = "Disenchant"')
check('the way of before, a piece of gear clicked with Disenchant waiting: put on (the report)', lua.eval('oldGo(HELM)') == 'EQUIPPED Rusty Helm', lua.eval('said()'))
lua.execute('MEAT = oldTile(2, 5) WAIT = "Feed Pet"')
check('the way of before, food clicked with Feed Pet waiting: given (why it was never noticed)', lua.eval('oldGo(MEAT)') == 'Feed Pet given 2 5', lua.eval('said()'))

# ── 2. now
lua.execute('HELM, MEAT, PACK, KEY = tile(1, 3), tile(2, 5), tile(0, 1), tile(-1, 2) WAIT = "Disenchant"')
r = lua.eval('go(HELM)')
check('gear clicked with Disenchant waiting: the spell is given THAT piece, and nothing is put on', r == 'Disenchant given 1 3', r)
check('... the spell no longer waits', lua.eval('WAIT') is None)
check('... and the record says the spell took it', lua.eval('MinimalUIDB.aimclick["a tile clicked for a waiting spell: the spell took it"]') == 1)
r = lua.eval('go(HELM)')
check('the next click, no spell waiting: the piece is picked up as ever, nothing used', r == 'picked up 1 3', r)
lua.execute('WAIT = "Feed Pet"')
r = lua.eval('go(MEAT)')
check('food clicked with Feed Pet waiting: given, as before', r == 'Feed Pet given 2 5', r)
lua.execute('WAIT = "Disenchant"')
r = lua.eval('go(PACK)')
check('a piece in the backpack (bag nought is a bag): given', r == 'Disenchant given 0 1', r)
lua.execute('WAIT = "Disenchant" MOD = "shift-"')
r = lua.eval('go(HELM)')
check('with Shift held: given all the same', r == 'Disenchant given 1 3', r)
lua.execute('MOD = "" WAIT = "Disenchant" EDGE = "down"')
r = lua.eval('go(HELM)')
check('a click acted on at the press: given once, nothing picked up at the release', r == 'Disenchant given 1 3', r)
lua.execute('EDGE = "up" WAIT = "Disenchant" combat = true')
r = lua.eval('go(HELM)')
check('in a fight: given, with nothing of the tile changed for it', r == 'Disenchant given 1 3', r)
lua.execute('combat = false')
check('the left button has no action of its own', lua.eval('HELM.attr.type1') is None and lua.eval('HELM.attr["*type1"]') is None)

# ── 3. what is left alone
lua.execute('WAIT = nil')
r = lua.eval('go(HELM, "RightButton")')
check('a right click with no spell waiting is the game\'s own use of the item still', r == 'EQUIPPED Rusty Helm; our own right click', r)
r = lua.eval('go(MEAT, "RightButton")')
check('... food: used', r == 'used 2 5; our own right click', r)
lua.execute('WAIT = "Feed Pet"')
r = lua.eval('go(MEAT, "RightButton")')
check('a right click with a spell waiting: given once, not twice, and the rest of a right click as ever', r == 'Feed Pet given 2 5; our own right click', r)
lua.execute('WAIT = "Disenchant"')
r = lua.eval('go(HELM, "RightButton")')
check('a right click on gear with Disenchant waiting is as it was (put on), and the spell is NOT given what then lies in that slot',
      r == 'EQUIPPED Rusty Helm; our own right click' and lua.eval('WAIT') == 'Disenchant', r)
lua.execute('WAIT = "Disenchant"')
r = lua.eval('go(KEY)')
check('the keyring\'s tiles are as they were: a click picks the key up', r == 'picked up -1 2' and lua.eval('KEY.attr["*target-slot1"]') is None, r)
lua.execute('EMPTY = tile(3, 9) WAIT = "Disenchant"')
r = lua.eval('go(EMPTY)')
check('an empty slot clicked: nothing given, nothing picked up, the spell still waits', r == 'Disenchant given 3 9 (empty)' and lua.eval('WAIT') == 'Disenchant', r)
check('... and the record says so', lua.eval('MinimalUIDB.aimclick["a tile clicked for a waiting spell: the spell still waits (not taken)"]') == 1)

# ── 4. "is a spell waiting", the game's own test
lua.execute('WAIT, WAITID = nil, nil')
check('no spell: no', lua.eval('B.Aiming()') is False)
lua.execute('WAIT = "Disenchant"')
check('a spell that takes an item: yes', lua.eval('B.Aiming()') is True)
lua.execute('WAIT, WAITID = nil, "Use Key"')
check('a spell that takes one kind of item: yes', lua.eval('B.Aiming()') is True)
r = lua.eval('go(HELM)')
check('... and a click gives it', r == 'Use Key given 1 3', r)
lua.execute('WAIT = "raises"')
check('a game that will not say: no, and nothing raised', lua.eval('B.Aiming()') is False)
lua.execute('WAIT = nil')
lua2 = game(False)
lua2.execute('WAIT = "Disenchant"')
check('a game without the second question: the first is enough', lua2.eval('B.Aiming()') is True)
lua2.execute('WAIT = nil')
check('... and no without a spell', lua2.eval('B.Aiming()') is False)
lua.execute('MinimalUIDB = nil WAIT = "Disenchant" OKN = pcall(go, HELM) MinimalUIDB = {}')
check('no saved settings yet: the click still goes, nothing raised', lua.eval('OKN') is True and lua.eval('said()') == 'Disenchant given 1 3', lua.eval('said()'))

# ── 5. the tile itself is wired to all this (Bags.lua as written)
i = BAGS.index('local function newButton(bag, slot)')
NB = BAGS[i:BAGS.index('b.ring = ns.RoundedRect', i)]
check('a tile is given its bag and slot as it is made', NB.count('B.AimAttrs(b, bag, slot)') == 1)
check('its click asks first whether a spell is to have the item', NB.count('local now = B.AimPre(self, button, down)') == 1)
check('... and then does nothing else with that click', NB.count('if self.aimed then B.AimAfter(self, down) return end') == 1)
check('a drag begun while a spell waits picks nothing up', NB.count('if B.Aiming() then return end pickup(self.bag, self.slot)') == 1)
check('nowhere is the left button given the game\'s "item" action', '"type1", "item"' not in BAGS and '"type1", on and "item"' not in BAGS
      and '"*type1", "item"' not in BAGS)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
