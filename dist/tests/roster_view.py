"""The reworked Roster tab, tried outside the game.

The player (0.1.810, with a screenshot): "i want to rework the roster; it's
far too busy", and in it an alt played within the hour with every figure
at 0. Two things are run here against stand-ins:

  1. Alts.lua's snapshot: a reading taken with the character already gone
     (the game answers a plain 0 for everything on the way out) must leave
     the last good figures on file. The old code fails this.
  2. Character.lua's Roster view (the block "Roster, reworked"): the rail
     and its sorting, the bar for the level, gear by slot, the emblems for
     what it can wear and hold, the bag grid, what goes to the graph card,
     and that a record of zeros shows no false figures.

    PYTHONPATH=<folder with lupa> python dist/tests/roster_view.py [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
ALTS = io.open(os.path.join(ADDON, 'Alts.lua'), encoding='utf-8').read()
CHAR = io.open(os.path.join(ADDON, 'Character.lua'), encoding='utf-8').read()
fails, n = [], [0]
def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL', what, extra)

# ── 1. the snapshot ─────────────────────────────────────────────────────────
S0 = ALTS.index('local function snapshot(fromChange)')
S1 = ALTS.index('local snapN = 0')
lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute(r'''
function secret() return false end
function plainStr(v) return type(v) == "string" and v ~= "" end
function plainNum(v) return type(v) == "number" end
BOOK = {}
function realmBook() return BOOK, "Me" end
MARKS = {}
function mark(k, v) MARKS[k] = v end
function kind(v) return type(v) end
function time() return 1000 end
GEAR_SLOTS, WEAPON_SKILL = { 16 }, {}
A = { ReadSkills = function() return nil end }
ns = { BestArmor = function() return 3 end }
W = { hp = 320, mp = 150, armor = 410, money = 12345, stats = { 30, 20, 35, 25, 28 }, res = 12, zone = "Ironforge", xp = 300 }
function UnitClass() return "Shaman", "SHAMAN" end
function UnitLevel() return 16 end
function UnitFactionGroup() return "Alliance" end
function GetInventoryItemLink() return W.hp > 0 and "|cff1eff00|Hitem:1::::::::|h[Hammer]|h|r" or nil end
function UnitRace() return "Dwarf", "Dwarf", 3 end
function UnitSex() return 2 end
function UnitResistance() return 0, 0, W.res, 0 end
function GetRealZoneText() return W.zone end
function GetZoneText() return W.zone end
function GetMoney() return W.money end
function UnitHealthMax() return W.hp end
function UnitPowerMax() return W.mp end
function UnitPowerType() return 0, "MANA" end
function UnitArmor() return 0, W.armor end
function UnitXP() return W.xp end
function UnitXPMax() return 1000 end
function GetXPExhaustion() return 0 end
function UnitStat(_, i) return W.stats[i], W.stats[i] end
''')
lua.execute(ALTS[S0:S1] + '\nSNAP = snapshot')
lua.execute('SNAP(false)')
me = lua.eval('BOOK.Me')
check('a reading with the character there: its figures are kept',
      me.hp == 320 and me.m == 12345 and me.ar == 410 and me.s[3] == 35 and me.rs[2] == 12 and me.z == 'Ironforge',
      (me.hp, me.m, me.ar))
lua.execute('W.hp, W.mp, W.armor, W.money, W.stats, W.res, W.xp = 0, 0, 0, 0, { 0, 0, 0, 0, 0 }, 0, 0 SNAP(false)')
me = lua.eval('BOOK.Me')
check('a reading on the way out (everything a plain 0): health and power stay', me.hp == 320 and me.mp == 150, (me.hp, me.mp))
check('... money and armour stay', me.m == 12345 and me.ar == 410, (me.m, me.ar))
check('... the five attributes and the resistances stay', me.s[1] == 30 and me.s[3] == 35 and me.rs[2] == 12, (me.s[3], me.rs[2]))
check('... how far into the level stays', me.xp == 30, me.xp)
check('... and the record says why', 'not there' in str(lua.eval('MARKS.figures')), lua.eval('MARKS.figures'))
check('... what is worn stays (an empty reading does not replace a full one)', lua.eval('BOOK.Me.g[16]') is not None)
lua.execute('W.hp, W.mp, W.armor, W.money, W.stats, W.res, W.xp = 400, 0, 0, 0, { 31, 20, 36, 25, 28 }, 0, 0 SNAP(false)')
me = lua.eval('BOOK.Me')
check('there, and truly with no money, armour or power: the zeros are kept', me.hp == 400 and me.m == 0 and me.ar == 0 and me.mp == 0 and me.s[3] == 36)

# ── 2. the view ─────────────────────────────────────────────────────────────
V0 = CHAR.index('-- ── Roster, reworked (0.1.811)')
V1 = CHAR.index('local function buildListPage(page)')
W0 = ALTS.index('local function set(...)')
W1 = ALTS.index('local TOOL =')
HEAD = r'''
MADE, QUEUE, TIP = 0, {}, {}
local function noop() end
function widget(parent)
  local w = { parent = parent, shown = true, scripts = {}, w = 0, h = 0 }
  MADE = MADE + 1
  function w:Show() self.shown = true end
  function w:Hide() self.shown = false end
  function w:SetShown(s) self.shown = s and true or false end
  function w:IsShown() return self.shown end
  function w:SetScript(s, f) self.scripts[s] = f end
  function w:SetSize(a, b) self.w, self.h = a, b end
  function w:SetWidth(a) self.w = a end
  function w:SetHeight(a) self.h = a end
  function w:GetWidth() return self.w end
  function w:GetHeight() return self.h end
  function w:SetText(t) self.text = t end
  function w:SetTexture(t) self.tex = t end
  function w:SetTextColor(r, g, b) self.color = { r, g, b } end
  function w:SetColorTexture(r, g, b, a) self.fillc = { r, g, b, a } end
  function w:SetVertexColor(r, g, b, a) self.vc = { r, g, b, a } end
  function w:CreateTexture() return widget(self) end
  function w:CreateFontString() return widget(self) end
  function w:CreateMaskTexture() return widget(self) end
  return setmetatable(w, { __index = function(_, k) if type(k) == "string" and k:match("^%u") then return noop end end })
end
function CreateFrame(kind, name, parent) return widget(parent) end
function text(parent) return widget(parent) end
function plain(v) return type(v) == "number" end
function secret() return false end
function call(f, ...) if not f then return nil end local r = { pcall(f, ...) } if r[1] then return unpack(r, 2) end end
MEDIA, CARD, FILL = "M/", { 0.1, 0.1, 0.1, 0.9 }, { 0.06, 0.06, 0.07, 1 }
W, H, PAGE_TOP = 720, 526, 142
T = { border = { 0.2, 0.2, 0.2 }, text = { 0.9, 0.9, 0.9 }, textDim = { 0.6, 0.6, 0.6 }, accent = { 0.3, 0.6, 0.9 } }
win = widget()
C = { db = {}, tab = "roster" }
FILLED = nil
function C.FillOtherCard(card, unit, base, gear, rows, res, buff) FILLED = { unit = unit, base = base, gear = gear, rows = rows, res = res } end
STATS_FAIL = false
function makeStatsCard(page, top) if STATS_FAIL then error("no card today") end return widget(page) end
RAID_CLASS_COLORS = { PALADIN = { r = 0.96, g = 0.55, b = 0.73 }, ROGUE = { r = 1, g = 0.96, b = 0.41 } }
ITEM_QUALITY_COLORS = { [2] = { r = 0.1, g = 1, b = 0 }, [3] = { r = 0, g = 0.4, b = 0.9 } }
ITEMS = {}       -- id -> { name, quality }
C_Item = {
  GetItemInfoInstant = function(x) return nil, nil, nil, nil, "icon-of-" .. tostring(type(x) == "string" and x:match("item:(%d+)") or x) end,
  GetItemQualityByID = function(link) local id = tonumber(link:match("item:(%d+)")) return ITEMS[id] and ITEMS[id][2] or 1 end,
  GetItemInfo = function(id) local it = ITEMS[id] if it then return it[1], "link" .. id, it[2] end end,
  GetItemSubClassInfo = function(cls, sub) return "kind" .. sub end,
  RequestLoadItemDataByID = function() end,
}
function GetInventorySlotInfo(name) return 1, "slot-art-" .. name end
C_Timer = { After = function(d, f) QUEUE[#QUEUE + 1] = f end }
GameTooltip = setmetatable({}, { __index = function(_, k) return function(self, t) if k == "SetText" or k == "AddLine" then TIP[#TIP + 1] = t end end end })
MinimalUIDB = { inv = {} }
ns = { version = "test" }
function ns:RealmName() return "Realm" end
function ns.ClassEmblem(token) return "M/micro_class_" .. tostring(token):lower() .. ".tga", 0.5, 0.6, 0.7 end
function ns.ItemStats(link)
  local id = tonumber(link:match("item:(%d+)"))
  if id == 1 then return { ITEM_MOD_STAMINA_SHORT = 4, ITEM_MOD_STRENGTH_SHORT = 2, RESISTANCE2_NAME = 5 } end
  return {}
end
function ns.Money(c) return c .. "c" end
function ns.TipAnchor() end
function ns.RoundedRect()
  return setmetatable({}, { __call = function(self, r, g, b, a) self.c = { r, g, b, a } end })
end
function ns.Pill(parent, label, onClick)
  local b = widget(parent)
  b.label, b.click, b.w = label, onClick, 50
  function b:Repaint() end
  return b
end
A = { on = true, SLOT_ORDER = { 16, 17, 18, 1, 2, 3, 15, 5, 9, 10, 6, 7, 8, 11, 12, 13, 14 } }
function A.SlotName(slot) return "slot" .. slot end
function A.Ago(t) return t == 1 and "within the hour" or "4 days ago" end
ns.Alts = A
local function link(id, name) return "|cff1eff00|Hitem:" .. id .. "::::::::|h[" .. name .. "]|h|r" end
ROSTER = {
  { who = "Bea", me = true, ch = { c = "PALADIN", l = 13, r = "Dwarf", a = 3, t = 1, z = "Loch Modan", m = 5000, hp = 300, mp = 200, pt = "MANA",
      ar = 250, xp = 40, rx = 0, s = { 30, 12, 34, 20, 22 }, rs = { [2] = 5, [3] = 0, [4] = 0, [5] = 0, [6] = 0 },
      w = { [4] = true, [5] = true, [13] = true }, g = { [16] = link(1, "Hammer"), [5] = link(2, "Tunic") },
      pr = { "Mining", 40, 75 } } },
  { who = "Zed", ch = { c = "ROGUE", l = 22, r = "Orc", t = 2, xp = 75, rx = 10, hp = 500, s = { 20, 40, 30, 10, 12 }, m = 7 } },
  { who = "Ann", ch = { c = "PALADIN", l = 16, r = "Dwarf", a = 3, t = 1, z = "Ironforge", m = 0, hp = 0, mp = 0, ar = 0,
      s = { 0, 0, 0, 0, 0 }, rs = { [2] = 0, [3] = 0, [4] = 0, [5] = 0, [6] = 0 }, g = { [16] = link(1, "Hammer") } } },
}
function A.Roster() local o = {} for i, e in ipairs(ROSTER) do o[i] = e end return o end
'''
lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute(HEAD)
lua.execute(ALTS[W0:W1])
lua.execute(CHAR[V0:V1] + '\nVIEW, ERR = C.BuildRoster(widget())')
check('the view is made', lua.eval('VIEW') is not None, lua.eval('tostring(ERR)'))
lua.execute('''
OK, ERR2 = pcall(C.RefreshRoster)
-- the view's parts, found by what they are
function order() local o = {} for _, e in ipairs(C.RosterSorted()) do o[#o + 1] = e.who end return table.concat(o, ",") end
''')
check('the view fills', lua.eval('OK') is True, lua.eval('tostring(ERR2)'))
check('sorted by level to start with, highest first', lua.eval('order()') == 'Zed,Ann,Bea', lua.eval('order()'))
lua.execute('C.db.rosterSort = "name"')
check('sorted by name when asked', lua.eval('order()') == 'Ann,Bea,Zed', lua.eval('order()'))
lua.execute('C.db.rosterSort = nil C.RefreshRoster()')
check('the card filled is yours to start with', lua.eval('FILLED and FILLED.unit') == 'none' and lua.eval('FILLED.base[3]') == 30,
      lua.eval('FILLED and FILLED.base and FILLED.base[3]'))
check('your own attributes: the saved figure less what the gear gives', lua.eval('FILLED.base[1]') == 28 and lua.eval('FILLED.gear[3]') == 4)
check('resistances as saved', lua.eval('FILLED.res[2]') == 5)
def rows():
    return [str(r.label or r.text) + '=' + str(r.value) for r in lua.eval('FILLED.rows').values()]
check('Details: health, power, armour and the professions', rows() == ['As you stand=None', 'Health=300', 'Mana=200', 'Armor=250',
      'Professions=None', 'Mining=40 / 75'], rows())

# the emblems
def marks(who):
    lua.execute('MK = nil for _, e in ipairs(ROSTER) do if e.who == "%s" then MK = C.RosterMarks(e.ch) end end' % who)
    return [(m[1], m[2], m[3]) for m in lua.eval('MK').values()]
mk = marks('Bea')
check('emblems: the heaviest armour first', mk[0][0] == 'armor_mail' and mk[0][1] == 'Mail armor', mk)
check('emblems: one per kind of weapon, both sizes named on it', mk[1][0] == 'wpn_mace' and mk[1][1] == 'kind4, kind5', mk)
check('emblems: fist weapons only where the class can hold them (the skill behind them is everyone\'s)',
      not any(m[0] == 'wpn_fist' for m in mk) and len(mk) == 2, mk)
mz = marks('Zed')
check('emblems: with no skills on file, what the class can learn, and it says so',
      [m[0] for m in mz] == ['wpn_sword', 'wpn_mace', 'wpn_dagger', 'wpn_fist', 'wpn_bow', 'wpn_crossbow', 'wpn_gun', 'wpn_thrown']
      and 'class can learn' in mz[0][2], mz)

# a record of zeros shows no false figures
lua.execute('PICKED = nil for _, e in ipairs(ROSTER) do if e.who == "Ann" then PICKED = e end end')
# The view keeps its parts to itself: they are reached as its own refresh holds them, and a card is
# clicked through its own OnClick, as the player would.
lua.execute('''
CARDS = {}
local i = 1
while true do
  local name, val = debug.getupvalue(C.RefreshRoster, i)
  if not name then break end
  if name == "V" then VV = val end
  i = i + 1
end
CARDS = VV.cards
function clickCard(who) for _, b in ipairs(CARDS) do if b.e and b.e.who == who then b.scripts.OnClick(b) return true end end end
''')
check('seven cards fit the rail', lua.eval('#CARDS') == 7, lua.eval('#CARDS'))
check('the rail: a card per character, in order', [lua.eval('CARDS[%d].e and CARDS[%d].e.who' % (i, i)) for i in (1, 2, 3, 4)] == ['Zed', 'Ann', 'Bea', None])
check('a card: name, level, race and when', lua.eval('CARDS[1].name.text') == 'Zed' and lua.eval('CARDS[1].level.text') == '22'
      and lua.eval('CARDS[1].sub.text') == 'Orc  ·  4 days', lua.eval('CARDS[1].sub.text'))
check('a card: yours says so', lua.eval('CARDS[3].sub.text').endswith('you, now'), lua.eval('CARDS[3].sub.text'))
check('a card: the bar is as long as the level is far along', abs(lua.eval('CARDS[1].bar.w') - 140 * 0.75) < 0.01 and lua.eval('CARDS[1].bar.shown'),
      lua.eval('CARDS[1].bar.w'))
check('a card: blue while rested, not otherwise', lua.eval('CARDS[1].bar.fillc[3]') == 0.90 and lua.eval('CARDS[3].bar.fillc[3]') == 0.90
      and lua.eval('CARDS[1].bar.fillc[1]') == 0.35 and lua.eval('CARDS[3].bar.fillc[1]') == 0.66,
      (lua.eval('CARDS[1].bar.fillc[1]'), lua.eval('CARDS[3].bar.fillc[1]')))
check('a card: no bar where nothing is known of the level', not lua.eval('CARDS[2].track.shown') and not lua.eval('CARDS[2].bar.shown'))
check('the picked card stands out', lua.eval('CARDS[3].ring.c[1]') == 0.62 and lua.eval('CARDS[1].ring.c[1]') == 0.2)

check('a click picks a character', lua.eval('clickCard("Ann")') is True and lua.eval('VV.e.who') == 'Ann')
check('a record of zeros: no money shown', lua.eval('VV.money.text') == '', lua.eval('VV.money.text'))
check('a record of zeros: no attributes of its own (gear alone goes to the tiles)', lua.eval('FILLED.base') is None and lua.eval('FILLED.gear[3]') == 4)
check('a record of zeros: Details says to play it once', any('Play this character once' in r for r in rows()), rows())
check('a record of zeros: resistances from the gear, not the saved zeros', lua.eval('FILLED.res[2]') == 5)

# gear by slot
lua.execute('clickCard("Bea")')
g1 = lua.eval('VV.gear[1]')
check('gear: a line per slot, the slot\'s picture first', lua.eval('#VV.gear') == 17 and g1.slotIcon.tex == 'slot-art-MainHandSlot', g1.slotIcon.tex)
check('gear: then the piece, its icon and its name in its colour', g1.icon.shown and g1.icon.tex == 'icon-of-1' and g1.name.text == 'Hammer'
      and g1.link is not None, (g1.icon.tex, g1.name.text))
g2 = lua.eval('VV.gear[2]')
check('gear: an empty slot keeps its picture and shows a dash', g2.slotIcon.tex == 'slot-art-SecondaryHandSlot' and not g2.icon.shown
      and g2.link is None and g2.name.text == '—', g2.name.text)
check('gear shows first; the grid does not', lua.eval('VV.gearBox.shown') and not lua.eval('VV.grid.shown'))

# the grids
lua.execute('''
ITEMS = { [10] = { "Linen Cloth", 1 }, [11] = { "Bolt", 1 }, [12] = { "Green Thing", 2 }, [13] = { "Blue Thing", 3 } }
MinimalUIDB.inv["Bea-Realm"] = { bags = { [10] = 40, [11] = 1, [12] = 2, [13] = 1 }, bank = {} }
VV.partPills.bags.click()
function tiles() local o = {} for _, b in ipairs(VV.tiles) do if b.shown and b.it then o[#o + 1] = b.it.id .. ":" .. tostring(b.count.text) end end return table.concat(o, ",") end
''')
check('bags: a grid, best first, then by name; counts only above one', lua.eval('tiles()') == '13:,12:2,11:,10:40', lua.eval('tiles()'))
check('bags: the grid shows, the gear does not', lua.eval('VV.grid.shown') and not lua.eval('VV.gearBox.shown'))
check('bags: a better piece has its colour on the rim', lua.eval('VV.tiles[1].ring.c[3]') == 0.9 and lua.eval('VV.tiles[4].ring.c[1]') == 0.2)
check('bags: eight across', lua.eval('#VV.tiles') % 8 == 0 and lua.eval('#VV.tiles') >= 64, lua.eval('#VV.tiles'))
lua.execute('VV.partPills.bank.click()')
check('bank: on file and empty says "Empty."', lua.eval('VV.gridEmpty.shown') and lua.eval('VV.gridEmpty.text') == 'Empty.', lua.eval('VV.gridEmpty.text'))
lua.execute('clickCard("Zed") VV.partPills.bank.click()')
check('bank: none on file says how it gets there', 'opens it' in lua.eval('VV.gridEmpty.text'), lua.eval('VV.gridEmpty.text'))
lua.execute('''
local many = {}
for i = 1, 150 do ITEMS[100 + i] = { string.format("Item %03d", i), 1 } many[100 + i] = i end
MinimalUIDB.inv["Zed-Realm"] = { bags = many, bank = {} }
VV.partPills.bags.click()
for _ = 1, 40 do VV.grid.scripts.OnMouseWheel(VV.grid, -1) end
LASTROW = 0
for i, b in ipairs(VV.tiles) do if b.shown and b.it then LASTROW = math.max(LASTROW, b.it.id) end end
''')
check('a long list scrolls to its end and no further', lua.eval('LASTROW') == 250 and lua.eval('VV.thumb.shown'), lua.eval('LASTROW'))
lua.execute('ITEMS[999] = nil MinimalUIDB.inv["Zed-Realm"].bags[999] = 3 QUEUE = {} VV.partPills.bags.click()')
check('a name the game has not loaded: looked at again a moment on', lua.eval('#QUEUE') == 1)

# the way back, and a view that can't be made
lua.execute('C.db.rosterOld = true')
check('"/men roster old" is heard', lua.eval('C.RosterOld()') is True)
lua.execute('STATS_FAIL = true V2, E2 = C.BuildRoster(widget())')
check('a view that fails to build: none, the reason, and nothing left filling', lua.eval('V2') is None and 'no card today' in str(lua.eval('E2'))
      and lua.eval('pcall(C.RefreshRoster)') is True)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
