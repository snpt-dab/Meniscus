"""The reworked Roster tab, tried outside the game.

The player (0.1.810, with a screenshot): "i want to rework the roster; it's
far too busy", and in it an alt played within the hour with every figure
at 0. Then (0.1.811): "are we still sure that we can't see core stats on a
character?" Two things are run here against stand-ins:

  1. Alts.lua's reader (the block "Reading this character"). The saved file
     of a real logout showed the character gone at that moment: a plain 0
     for every figure, no weapon skills, no professions. Such a reading
     must write nothing but the time; what moves in play is read as it
     changes; a list is never replaced by an empty reading; the moments
     around leaving are written down; and a character's own attributes
     come from its last reading or from the account's table by class, race
     and level.
  2. Character.lua's Roster view (the block "Roster, reworked"): the rail
     and its sorting, the bar for the level, gear by slot, the emblems for
     what it can wear and hold, the bag grid, what goes to the graph card,
     that a record of zeros shows no false figures, and that it shows its
     attributes all the same where the table has them.
  3. Alts.lua whole, wired to its events: a session from the login
     reading through changes in play to a real logout, as the game sends
     it.

    PYTHONPATH=<folder with lupa> python dist/tests/roster_view.py [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
ALTS = io.open(os.path.join(ADDON, 'Alts.lua'), encoding='utf-8').read()
CHAR = io.open(os.path.join(ADDON, 'Character.lua'), encoding='utf-8').read()
THEME = io.open(os.path.join(ADDON, 'Theme.lua'), encoding='utf-8').read()
fails, n = [], [0]
def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL', what, extra)

# ── 1. the reader ───────────────────────────────────────────────────────────
S0 = ALTS.index('-- ── Reading this character')
S1 = ALTS.index('-- ── end of reading this character')
WORLD = r"""
HIDDEN = {}
function secret(v) return v == HIDDEN end
function plainStr(v) return type(v) == "string" and v ~= "" end
function plainNum(v) return type(v) == "number" end
BOOK = {}
function realmBook(create) return BOOK, "Me" end
MARKS = {}
function mark(k, v) MARKS[k] = v end
function kind(v) return type(v) end
NOW = 1000
function time() return NOW end
function date() return "12-02 12:14" end
GEAR_SLOTS, WEAPON_SKILL = { 16 }, { [4] = 54, [5] = 160, [7] = 43 }
A = { ReadSkills = function(old) if W.skilllist then return { "Maces", 60, 80, 0 } end return nil end }
ns = { BestArmor = function() return 3 end, version = "test" }
MinimalUIDB = {}
TIMERS = {}
C_Timer = { After = function(d, f) TIMERS[#TIMERS + 1] = { d, f } end }
function runTimers() local t = TIMERS TIMERS = {} for _, x in ipairs(t) do x[2]() end end
function here()
  W = { hp = 320, mp = 150, armor = 410, money = 12345, stats = { 30, 20, 35, 25, 28 }, pos = { 4, 0, 9, 1, 0 }, neg = { 0, 0, 0, 0, -2 },
        res = 12, zone = "Ironforge", xp = 300, xpmax = 1000, rested = 250, level = 16, class = "SHAMAN", gear = true,
        skills = { [54] = 80, [160] = 80 }, profs = { 1, 2 }, skilllist = true }
end
-- as the saved file of a real logout showed it: everything a plain 0, nothing listed
function gone()
  W = { hp = 0, mp = 0, armor = 0, money = 0, stats = { 0, 0, 0, 0, 0 }, pos = { 0, 0, 0, 0, 0 }, neg = { 0, 0, 0, 0, 0 },
        res = 0, zone = "Ironforge", xp = 0, xpmax = 0, rested = nil, level = 0, class = "SHAMAN", gear = false,
        skills = {}, profs = {}, skilllist = false }
end
here()
MONEY_ASKED = 0
function UnitClass() return "Shaman", W.class end
function UnitLevel() return W.level end
function UnitName() return "Me" end
function GetRealmName() return "Realm" end
function UnitFactionGroup() return "Alliance" end
function GetInventoryItemLink() return W.gear and "|cff1eff00|Hitem:1::::::::|h[Hammer]|h|r" or nil end
function UnitRace() return "Dwarf", "Dwarf", 3 end
function UnitSex() return 2 end
function UnitResistance() return 0, 0, W.res, 0 end
function GetRealZoneText() return W.zone end
function GetZoneText() return W.zone end
function GetMoney() MONEY_ASKED = MONEY_ASKED + 1 return W.money end
function UnitHealthMax() return W.hp end
function UnitPowerMax() return W.mp end
function UnitPowerType() return 0, "MANA" end
function UnitArmor() return 0, W.armor end
function UnitXP() return W.xp end
function UnitXPMax() return W.xpmax end
function GetXPExhaustion() return W.rested end
function UnitStat(_, i)
  if W.stats == HIDDEN then return HIDDEN, HIDDEN, HIDDEN, HIDDEN end
  return W.stats[i], W.stats[i], W.pos[i], W.neg[i]
end
C_SkillInfo = {
  GetSkillLineInfoByID = function(id) local r = W.skills[id] return r and { rank = r, maxRank = r } or nil end,
  GetNumSkillLines = function() local n = 0 for _ in pairs(W.skills) do n = n + 1 end return n end,
}
PROF = { { "Mining", 40, 75 }, { "Cooking", 12, 75 } }
function GetProfessions() return W.profs[1], W.profs[2] end
function GetProfessionInfo(i) local p = PROF[i] return p[1], "icon", p[2], p[3] end
"""
lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute(WORLD)
lua.execute(ALTS[S0:S1] + '\nSNAP, GLANCE, SOON, NOTE = snapshot, glance, glanceSoon, noteLeave function AWAY(v) away = v end')
def me(): return lua.eval('BOOK.Me')
def wkinds(): return sorted(k for k in lua.eval('BOOK.Me.w or {}').keys())
def profs(): return [v for v in lua.eval('BOOK.Me.pr or {}').values()]

check('a reading with the character there answers true', lua.eval('SNAP(false, "login")') is True)
check('... its figures are kept',
      me().hp == 320 and me().m == 12345 and me().ar == 410 and me().s[3] == 35 and me().rs[2] == 12 and me().z == 'Ironforge' and me().l == 16,
      (me().hp, me().m, me().ar))
check('... its own attributes too: the total less what was added and taken away',
      me().sb is not None and [me().sb[i] for i in range(1, 6)] == [26, 20, 26, 24, 30], me().sb and [me().sb[i] for i in range(1, 6)])
check('... the weapon kinds, the professions, rested, and the race as the files spell it',
      wkinds() == [4, 5] and profs() == ['Mining', 40, 75, 'Cooking', 12, 75] and me().rx == 250 and me().rf == 'Dwarf', (wkinds(), profs(), me().rx))
check('... and the race number is learned for the table', lua.eval('MinimalUIDB.raceFile[3]') == 'Dwarf')

# the reading a real logout takes
lua.execute('gone() NOW = 2000 GOT = SNAP(false, "logout")')
check('a reading on the way out (everything a plain 0) answers false', lua.eval('GOT') is False)
check('... health and power stay', me().hp == 320 and me().mp == 150, (me().hp, me().mp))
check('... money and armour stay', me().m == 12345 and me().ar == 410, (me().m, me().ar))
check('... the five attributes, its own of them and the resistances stay',
      me().s[1] == 30 and me().s[3] == 35 and me().sb[3] == 26 and me().rs[2] == 12, (me().s[3], me().sb[3], me().rs[2]))
check('... how far into the level and the level stay', me().xp == 30 and me().l == 16, (me().xp, me().l))
check('... the rested state stays', me().rx == 250, me().rx)
check('... the weapon kinds stay (0.1.811 let them go)', wkinds() == [4, 5], wkinds())
check('... the professions stay (0.1.811 let them go)', profs() == ['Mining', 40, 75, 'Cooking', 12, 75], profs())
check('... the skill list stays', lua.eval('BOOK.Me.sk and BOOK.Me.sk[1]') == 'Maces')
check('... what is worn stays', lua.eval('BOOK.Me.g[16]') is not None)
check('... only the time moves: it was played until then', me().t == 2000, me().t)
check('... and the record says why', 'not there' in str(lua.eval('MARKS.figures')), lua.eval('MARKS.figures'))
lua.execute('SAVED = BOOK BOOK = {} gone() SNAP(false, "logout") EMPTY = next(BOOK) == nil BOOK = SAVED')
check('a character gone and not on file: no empty record is made', lua.eval('EMPTY') is True)

# there, but the game has no skills or professions yet (right after login)
lua.execute('here() W.skills, W.profs, W.skilllist, W.gear = {}, {}, false, false NOW = 3000 GOT = SNAP(false, "login")')
check('there, the lists not ready: the reading is taken', lua.eval('GOT') is True and me().t == 3000)
check('... an empty reading of weapon kinds does not replace the ones on file', wkinds() == [4, 5], wkinds())
check('... nor one of professions', profs() == ['Mining', 40, 75, 'Cooking', 12, 75], profs())
check('... nor one of the gear', lua.eval('BOOK.Me.g[16]') is not None)
lua.execute('here() W.profs = { 2 } SNAP(false, "SKILL_LINES_CHANGED")')
check('a profession dropped, another kept: the list follows', profs() == ['Cooking', 12, 75], profs())
lua.execute('here() W.hp, W.mp, W.armor, W.money, W.stats, W.res, W.rested = 400, 0, 0, 0, { 31, 20, 36, 25, 28 }, 0, nil SNAP(false, "x")')
check('there, and truly with no money, armour, power or rest: the zeros are kept',
      me().hp == 400 and me().m == 0 and me().ar == 0 and me().mp == 0 and me().s[3] == 36 and me().rx == 0)

# what moves in play
lua.execute('here() SNAP(false, "x") W.money, W.xp, W.zone, W.level, W.skills, W.profs = 99, 500, "Loch Modan", 17, {}, {} NOW = 4000 GOT = GLANCE("money")')
check('a look in play answers true and moves money, level bar, place, level and time',
      lua.eval('GOT') is True and me().m == 99 and me().xp == 50 and me().z == 'Loch Modan' and me().l == 17 and me().t == 4000,
      (me().m, me().xp, me().z, me().l, me().t))
check('... and touches no list', wkinds() == [4, 5] and profs() == ['Mining', 40, 75, 'Cooking', 12, 75] and lua.eval('BOOK.Me.g[16]') is not None)
lua.execute('gone() NOW = 5000 GOT = GLANCE("xp")')
check('a look with the character gone writes nothing', lua.eval('GOT') is False and me().m == 99 and me().hp == 320 and me().t == 4000, (me().m, me().t))
lua.execute('here() W.hp, W.stats, W.money = HIDDEN, HIDDEN, 77 NOW = 6000 GOT = GLANCE("xp")')
check('in a fight (health and attributes hidden): it is there; money moves, the hidden ones stay',
      lua.eval('GOT') is True and me().m == 77 and me().hp == 320 and me().s[3] == 35 and me().sb[3] == 26, (me().m, me().hp))
lua.execute('SAVED = BOOK BOOK = {} here()')
lua.execute(ALTS[S0:S1] + '\nGOT = glance("money") EMPTY = next(BOOK) == nil')
lua.execute('BOOK = SAVED')
check('a look before the first whole reading of a session writes nowhere', lua.eval('GOT') is False and lua.eval('EMPTY') is True)
lua.execute('here() TIMERS = {} MONEY_ASKED = 0 SOON("money")')
check('a change is read at once', lua.eval('MONEY_ASKED') == 1 and lua.eval('#TIMERS') == 1, lua.eval('MONEY_ASKED'))
lua.execute('SOON("xp") SOON("xp") SOON("rested") W.money = 5')
check('more changes within the few seconds wait', lua.eval('MONEY_ASKED') == 1 and lua.eval('#TIMERS') == 1 and me().m == 12345)
lua.execute('runTimers()')
check('... and are read once at their end', lua.eval('MONEY_ASKED') == 2 and me().m == 5 and lua.eval('#TIMERS') == 1, lua.eval('MONEY_ASKED'))
lua.execute('runTimers()')
check('... after which nothing is left waiting', lua.eval('MONEY_ASKED') == 2 and lua.eval('#TIMERS') == 0)
lua.execute('AWAY(true) W.money = 6 SOON("money")')
check('between leaving the world and entering it again, a change is not read', lua.eval('MONEY_ASKED') == 2 and me().m == 5 and lua.eval('#TIMERS') == 0,
      (lua.eval('MONEY_ASKED'), me().m))
lua.execute('AWAY(false) SOON("money") runTimers()')
check('... and is again once the world is entered', me().m == 6, me().m)

# what each moment around leaving could read
lua.execute('here() NOTE("login") NOTE("camping") gone() NOTE("leaving world") NOTE("leaving world") NOTE("logout")')
line = lua.eval('MinimalUIDB.altleave[#MinimalUIDB.altleave]')
check('the moments around leaving: one line a session, with class and level and no name',
      lua.eval('#MinimalUIDB.altleave') == 1 and line.startswith('12-02 12:14 test SHAMAN 16: '), line)
check('... each moment says whether the character was there and what could be read',
      'login there (health+ money+ level+ next+ stamina+ skills+ weapon+)' in line
      and 'logout gone (health0 money0 level0 next0 stamina0 skills0 weapon-)' in line, line)
check('... a moment that came twice is said once, with its count', line.count('leaving world gone') == 1 and 'x2' in line, line)
check('... and how the looks in play fared', 'in play' in line and ' there, ' in line and line.rstrip().endswith('gone'), line)
lua.execute('for i = 1, 20 do MinimalUIDB.altleave[#MinimalUIDB.altleave + 1] = "old " .. i end')
lua.execute(ALTS[S0:S1] + '\nNOTE2 = noteLeave here() NOTE2("login")')
check('twelve sessions are kept at most', lua.eval('#MinimalUIDB.altleave') == 12 and 'login there' in lua.eval('MinimalUIDB.altleave[12]'),
      lua.eval('#MinimalUIDB.altleave'))

# a character's own attributes, from its reading or from the table
lua.execute("""
MinimalUIDB.baseStats = { ["WARLOCK|Gnome"] = { [9] = "17,26,24,33,31", [10] = "18,26,25,34,32" }, ["ROGUE|Scourge"] = { [8] = "0,0,0,0,0" },
                          ["HUNTER|Dwarf"] = { [12] = "27,32,33,25,27" } }
MinimalUIDB.raceFile = { [3] = "Dwarf" }
C_CreatureInfo = { GetRaceInfo = function(id) if id == 7 then return { raceName = "Gnome", clientFileString = "Gnome", raceID = 7 } end end }
function base(ch) local b, from = A.BaseOf(ch) return b and table.concat({ b[1], b[2], b[3], b[4], b[5] }, ",") or nil, from end
""")
check('its own attributes: from its own reading first', lua.eval('{ base({ c = "WARLOCK", l = 10, ri = 7, sb = { 1, 2, 3, 4, 5 } }) }')[1] == '1,2,3,4,5'
      and lua.eval('select(2, base({ c = "WARLOCK", l = 10, ri = 7, sb = { 1, 2, 3, 4, 5 } }))') == 'own')
check('... else from the table for its class, race and level (the race asked of the game by its number)',
      lua.eval('{ base({ c = "WARLOCK", l = 10, ri = 7 }) }')[1] == '18,26,25,34,32' and lua.eval('select(2, base({ c = "WARLOCK", l = 10, ri = 7 }))') == 'table')
check('... the race by its number as learned from a character played', lua.eval('{ base({ c = "HUNTER", l = 12, ri = 3 }) }')[1] == '27,32,33,25,27')
check('... or as the record itself spells it', lua.eval('{ base({ c = "HUNTER", l = 12, rf = "Dwarf" }) }')[1] == '27,32,33,25,27')
lua.execute('MinimalUIDB.baseStats["DRUID|NightElf"] = { [4] = "20,26,21,25,25" } MinimalUIDB.baseStats["ROGUE|Human"] = { [8] = "9,9,9,9,9" }')
check('... or, where nobody says, by the race\'s own name as the table spells it for that class',
      lua.eval('{ base({ c = "DRUID", l = 4, r = "Night Elf" }) }')[1] == '20,26,21,25,25')
check('... never another race of that class', lua.eval('(base({ c = "ROGUE", l = 8, r = "Undead" }))') is None)
check('... a level the table has not: nothing (no guess from another level)', lua.eval('(base({ c = "WARLOCK", l = 11, ri = 7 }))') is None)
check('... a race nobody can name: nothing', lua.eval('(base({ c = "WARLOCK", l = 10, ri = 99 }))') is None)
check('... a line of zeros in the table is no base', lua.eval('(base({ c = "ROGUE", l = 8, rf = "Scourge" }))') is None)
check('... a reading of zeros kept as its own is no base either', lua.eval('(base({ c = "ROGUE", l = 8, rf = "Scourge", sb = { 0, 0, 0, 0, 0 } }))') is None)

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
  function w:CreateLine() return widget(self) end
  function w:GetParent() return self.parent end
  function w:SetFrameLevel(l) self.level = l end
  function w:GetFrameLevel() return self.level or 1 end
  return setmetatable(w, { __index = function(_, k) if type(k) == "string" and k:match("^%u") then return noop end end })
end
FRAMES = {}
function CreateFrame(kind, name, parent) local w = widget(parent) FRAMES[#FRAMES + 1] = w return w end
UIParent = widget()
PILL_OFF, PILL_HOVER = { 0.15, 0.15, 0.17, 1 }, { 0.21, 0.21, 0.24, 1 }
function text(parent) return widget(parent) end
function plain(v) return type(v) == "number" end
function plainNum(v) return type(v) == "number" end
function plainStr(v) return type(v) == "string" and v ~= "" end
function secret() return false end
function call(f, ...) if not f then return nil end local r = { pcall(f, ...) } if r[1] then return unpack(r, 2) end end
MEDIA, CARD, FILL = "M/", { 0.1, 0.1, 0.1, 0.9 }, { 0.06, 0.06, 0.07, 1 }
W, H, PAGE_TOP = 720, 526, 142
T = { border = { 0.2, 0.2, 0.2 }, text = { 0.9, 0.9, 0.9 }, textDim = { 0.6, 0.6, 0.6 }, accent = { 0.3, 0.6, 0.9 } }
Theme = T
win = widget()
C = { db = {}, tab = "roster" }
FILLED = nil
function C.FillOtherCard(card, unit, base, gear, rows, res, buff) FILLED = { unit = unit, base = base, gear = gear, rows = rows, res = res, buff = buff } end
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
function ns:SetFont() end
function ns.EasePaint(b, paint) return paint end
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
# the addon's own dropdown, as Theme.lua has it
lua.execute(THEME[THEME.index('-- \u2500\u2500 Dropdown (shared, 0.1.818)'):THEME.index('-- \u2500\u2500 end of the dropdown')])
lua.execute(ALTS[W0:W1])
lua.execute(ALTS[ALTS.index('local function raceFileOf(ch)'):ALTS.index('-- ── end of reading this character')])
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
check('emblems: a name and nothing under it ("take out the random oddly phrased sublabels")', all(m[2] is None for m in mk), mk)
lua.execute('GUESS = C.RosterMarks({ c = "WARRIOR", a = 4 })')
check('emblems: weapons guessed from the class say so, and only those',
      lua.eval('GUESS[1][3]') is None and lua.eval('#GUESS') > 1 and lua.eval('GUESS[2][3]') == 'Guessed from its class',
      (lua.eval('#GUESS'), lua.eval('GUESS[2] and GUESS[2][3]')))
check('emblems: fist weapons only where the class can hold them (the skill behind them is everyone\'s)',
      not any(m[0] == 'wpn_fist' for m in mk) and len(mk) == 2, mk)
mz = marks('Zed')
check('emblems: with no skills on file, what the class can learn, and it says so',
      [m[0] for m in mz] == ['wpn_sword', 'wpn_mace', 'wpn_dagger', 'wpn_fist', 'wpn_bow', 'wpn_crossbow', 'wpn_gun', 'wpn_thrown']
      and mz[0][2] == 'Guessed from its class', mz)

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

# how the rail is sorted: one dropdown (0.1.818), opened and picked from as the player would
lua.execute('''
SORT = VV.sort
function menuRows() local o = {} for _, f in ipairs(FRAMES) do if f.dot and f.key ~= nil and f.shown then o[#o + 1] = f end end return o end
function menuOpen() local r = menuRows() return #r > 0 and r[1].parent.shown or false end
function menuSays() local o = {} for _, r in ipairs(menuRows()) do o[#o + 1] = (r.dot.shown and "*" or "") .. tostring(r.text.text) end return table.concat(o, ",") end
function pickRow(key) for _, r in ipairs(menuRows()) do if r.key == key then r.scripts.OnClick(r) return true end end end
function cardsSay() local o = {} for i = 1, 3 do o[i] = CARDS[i].e and CARDS[i].e.who or "-" end return table.concat(o, ",") end
''')
check('sort: one dropdown, no row of buttons', lua.eval('SORT ~= nil and VV.sortPills == nil') is True)
check('sort: it says the way in use', lua.eval('SORT.fs.text') == 'By level', lua.eval('SORT.fs.text'))
check('sort: nothing is open until it is clicked', lua.eval('menuOpen()') is False)
lua.execute('SORT.scripts.OnClick(SORT)')
check('sort: a click opens the list of ways, the one in use marked', lua.eval('menuOpen()') is True
      and lua.eval('menuSays()') == '*By level,By name,Last played', lua.eval('menuSays()'))
lua.execute('SORT.scripts.OnClick(SORT)')
check('sort: a second click on it closes the list', lua.eval('menuOpen()') is False)
lua.execute('SORT.scripts.OnClick(SORT) PICKEDROW = pickRow("name")')
check('sort: picking "By name" sorts the cards by name', lua.eval('PICKEDROW') is True and lua.eval('C.db.rosterSort') == 'name'
      and lua.eval('cardsSay()') == 'Ann,Bea,Zed', lua.eval('cardsSay()'))
check('sort: ... the list closes and the dropdown says the new way', lua.eval('menuOpen()') is False and lua.eval('SORT.fs.text') == 'By name',
      lua.eval('SORT.fs.text'))
lua.execute('SORT.scripts.OnClick(SORT)')
check('sort: opened again, the new way is the one marked', lua.eval('menuSays()') == 'By level,*By name,Last played', lua.eval('menuSays()'))
lua.execute('pickRow("recent")')
check('sort: "Last played": you first, then the latest seen, then by name', lua.eval('cardsSay()') == 'Bea,Zed,Ann'
      and lua.eval('SORT.fs.text') == 'Last played', lua.eval('cardsSay()'))
lua.execute('SORT.scripts.OnClick(SORT) for _, f in ipairs(FRAMES) do if f.parent == UIParent and f.scripts.OnClick and f.shown then f.scripts.OnClick(f) end end')
check('sort: a click anywhere else closes the list and changes nothing', lua.eval('menuOpen()') is False and lua.eval('C.db.rosterSort') == 'recent')
lua.execute('SORT.scripts.OnClick(SORT) SORT.scripts.OnHide(SORT)')
check('sort: the list does not outlive its dropdown', lua.eval('menuOpen()') is False)
# the menu is the addon's one menu: another owner (a settings dropdown) with a shorter list of its own
lua.execute('''
OTHER, GOT = widget(widget()), nil
ns.OpenMenu(OTHER, { { key = "a", label = "First" }, { key = "b", label = "Second" } }, "b", function(k) GOT = k end, 200)
''')
check('menu: another owner\'s shorter list takes the same menu over', lua.eval('menuSays()') == 'First,*Second', lua.eval('menuSays()'))
lua.execute('pickRow("a")')
check('menu: ... and its pick goes to it alone', lua.eval('GOT') == 'a' and lua.eval('C.db.rosterSort') == 'recent', lua.eval('GOT'))
lua.execute('SORT.scripts.OnClick(SORT)')
check('menu: back on the roster, its own three ways again', lua.eval('menuSays()') == 'By level,By name,*Last played', lua.eval('menuSays()'))
lua.execute('pickRow("level")')
check('menu: ... and a pick there is the roster\'s', lua.eval('GOT') == 'a' and lua.eval('cardsSay()') == 'Zed,Ann,Bea', lua.eval('cardsSay()'))
lua.execute('C.db.rosterSort = "name" C.RefreshRoster()')
check('sort: a way changed from elsewhere shows on the dropdown', lua.eval('SORT.fs.text') == 'By name', lua.eval('SORT.fs.text'))
lua.execute('C.db.rosterSort = "by shoe size" C.RefreshRoster()')
check('sort: a way on file that is not known: by level, and it says so', lua.eval('cardsSay()') == 'Zed,Ann,Bea' and lua.eval('SORT.fs.text') == 'By level',
      (lua.eval('cardsSay()'), lua.eval('SORT.fs.text')))
lua.execute('C.db.rosterSort = nil C.RefreshRoster()')

# which faction is shown (0.1.858): a second dropdown beside the sort. Asked for: "let's add Faction as a filter please".
lua.execute('''
SIDE = VV.side
function shownSay() local o = {} for i = 1, 4 do if CARDS[i].e then o[#o + 1] = CARDS[i].e.who end end return table.concat(o, ",") end
C.db.rosterSide = "Horde" C.RefreshRoster()
''')
check('faction: an update taken without its other half (no word on sides) hides nobody', lua.eval('shownSay()') == 'Zed,Ann,Bea', lua.eval('shownSay()'))
lua.execute('C.db.rosterSide = nil')
# the real answer to "which side", out of Alts.lua; Bea wrote hers down, Zed's is known by his race, Ann's not at all
lua.globals().SIDESRC = ('local function plainStr(v) return type(v) == "string" end local function plainNum(v) return type(v) == "number" end '
                         + ALTS[ALTS.index('local function sideOf(ch)'):ALTS.index('local function sameSide(ch)')])
lua.execute('''
RACE_SIDE = { [2] = "Horde", [3] = "Alliance" }
C_CreatureInfo = { GetFactionInfo = function(ri)
  if RACE_SIDE == "refuses" then error("no") end
  return RACE_SIDE[ri] and { groupTag = RACE_SIDE[ri] } or nil
end }
assert(loadstring(SIDESRC, "Alts.lua"))()
ROSTER[1].ch.fa = "Alliance" ROSTER[2].ch.ri = 2
C.RefreshRoster()
''')
check('faction: a second dropdown beside the sort', lua.eval('SIDE ~= nil and SIDE ~= SORT') is True)
check('faction: everyone to start with, and it says so in a short word', lua.eval('shownSay()') == 'Zed,Ann,Bea' and lua.eval('SIDE.fs.text') == 'All',
      (lua.eval('shownSay()'), lua.eval('SIDE.fs.text')))
lua.execute('SIDE.scripts.OnClick(SIDE)')
check('faction: a click opens its list, the one in use marked, in full words', lua.eval('menuSays()') == '*All factions,Alliance,Horde', lua.eval('menuSays()'))
lua.execute('clickCard("Bea") SIDE.scripts.OnClick(SIDE) SIDE.scripts.OnClick(SIDE) PICKEDROW = pickRow("Horde")')
check('faction: Horde picked: the Horde character, and the one whose side nobody knows', lua.eval('PICKEDROW') is True
      and lua.eval('shownSay()') == 'Zed,Ann' and lua.eval('C.db.rosterSide') == 'Horde', (lua.eval('shownSay()'), lua.eval('C.db.rosterSide')))
check('faction: ... the dropdown says Horde and the list is closed', lua.eval('SIDE.fs.text') == 'Horde' and lua.eval('menuOpen()') is False, lua.eval('SIDE.fs.text'))
check('faction: ... and the character looked at, now out of the list, gives way to one that is in it', lua.eval('VV.e and VV.e.who') == 'Zed', lua.eval('VV.e and VV.e.who'))
check('faction: the sort\'s own dropdown is as it was', lua.eval('SORT.fs.text') == 'By level' and lua.eval('C.db.rosterSort') is None)
lua.execute('SIDE.scripts.OnClick(SIDE)')
check('faction: opened again, Horde is the one marked', lua.eval('menuSays()') == 'All factions,Alliance,*Horde', lua.eval('menuSays()'))
lua.execute('pickRow("Alliance")')
check('faction: Alliance picked: its characters in the sort\'s order, the unknown one among them', lua.eval('shownSay()') == 'Ann,Bea'
      and lua.eval('SIDE.fs.text') == 'Alliance', lua.eval('shownSay()'))
lua.execute('C.db.rosterSort = "recent" C.RefreshRoster()')
check('faction: ... and in another order when the sort changes', lua.eval('shownSay()') == 'Bea,Ann', lua.eval('shownSay()'))
lua.execute('C.db.rosterSort = nil ROSTER[3].ch.fa = "Horde" C.RefreshRoster()')
check('faction: a side written down counts', lua.eval('shownSay()') == 'Bea', lua.eval('shownSay()'))
lua.execute('ROSTER[3].ch.fa = nil ROSTER[3].ch.ri = 2 C.RefreshRoster()')
check('faction: so does the side of a race, where none was written down', lua.eval('shownSay()') == 'Bea', lua.eval('shownSay()'))
lua.execute('SAVER = RACE_SIDE RACE_SIDE = "refuses" C.RefreshRoster()')
check('faction: a game that will not say of a race: those characters are shown', lua.eval('shownSay()') == 'Zed,Ann,Bea', lua.eval('shownSay()'))
lua.execute('RACE_SIDE = SAVER ROSTER[3].ch.ri = nil SIDE.scripts.OnClick(SIDE) pickRow("all")')
check('faction: "All factions" picked: everyone again, and nothing kept on file for it', lua.eval('shownSay()') == 'Zed,Ann,Bea'
      and lua.eval('C.db.rosterSide') is None and lua.eval('SIDE.fs.text') == 'All', (lua.eval('shownSay()'), lua.eval('C.db.rosterSide')))
lua.execute('C.db.rosterSide = "Horde" C.RefreshRoster()')
check('faction: a choice changed from elsewhere shows on the dropdown', lua.eval('SIDE.fs.text') == 'Horde' and lua.eval('shownSay()') == 'Zed,Ann')
lua.execute('REALSIDE = A.SideOf A.SideOf = function() error("no") end OKR = pcall(C.RefreshRoster) SAIDR = shownSay() A.SideOf = REALSIDE')
check('faction: the asking itself failing hides nobody and breaks nothing', lua.eval('OKR') is True and lua.eval('SAIDR') == 'Zed,Ann,Bea', lua.eval('SAIDR'))
lua.execute('C.db.rosterSide = "Pirates" C.RefreshRoster()')
check('faction: a choice on file that is not known: everyone', lua.eval('shownSay()') == 'Zed,Ann,Bea' and lua.eval('SIDE.fs.text') == 'All', lua.eval('shownSay()'))
lua.execute('ROSTER[2].ch.fa, ROSTER[3].ch.fa = "Alliance", "Alliance" C.db.rosterSide = "Horde" C.RefreshRoster()')
check('faction: nobody of that side: it says so in words', lua.eval('shownSay()') == '' and lua.eval('VV.none.shown') is True
      and lua.eval('VV.none.text') == 'No Horde characters on file.', (lua.eval('shownSay()'), lua.eval('VV.none.text')))
lua.execute('SAVEROSTER = ROSTER ROSTER = {} C.db.rosterSide = nil C.RefreshRoster()')
check('faction: nobody at all, no filter: the old words', lua.eval('VV.none.shown') is True and lua.eval('VV.none.text') == 'No characters on file yet.', lua.eval('VV.none.text'))
lua.execute('ROSTER = SAVEROSTER ROSTER[2].ch.fa, ROSTER[3].ch.fa, ROSTER[1].ch.fa, ROSTER[2].ch.ri = nil, nil, nil, nil A.SideOf = nil clickCard("Zed") C.RefreshRoster()')
check('faction: everyone back, the middle shown again', lua.eval('shownSay()') == 'Zed,Ann,Bea' and lua.eval('VV.none.shown') is False, lua.eval('shownSay()'))
check('a card: name, level, race and when', lua.eval('CARDS[1].name.text') == 'Zed' and lua.eval('CARDS[1].level.text') == '22'
      and lua.eval('CARDS[1].sub.text') == 'Orc  ·  4 days', lua.eval('CARDS[1].sub.text'))
check('a card: yours says so', lua.eval('CARDS[3].sub.text').endswith('you, now'), lua.eval('CARDS[3].sub.text'))
check('a card: the bar is as long as the level is far along', abs(lua.eval('CARDS[1].bar.w') - 136 * 0.75) < 0.01 and lua.eval('CARDS[1].bar.shown'),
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

# its attributes all the same, where they are on file
lua.execute("""
MinimalUIDB.baseStats = { ["WARLOCK|Gnome"] = { [10] = "18,26,25,34,32" } }
C_CreatureInfo = { GetRaceInfo = function(id) if id == 7 then return { raceName = "Gnome", clientFileString = "Gnome", raceID = 7 } end end }
ROSTER[#ROSTER + 1] = { who = "Gil", ch = { c = "WARLOCK", l = 10, r = "Gnome", ri = 7, a = 1, t = 2, hp = 0, mp = 0, ar = 0, m = 0,
    s = { 0, 0, 0, 0, 0 }, g = { [16] = "|cff1eff00|Hitem:1::::::::|h[Hammer]|h|r" } } }
ROSTER[#ROSTER + 1] = { who = "Kay", ch = { c = "PALADIN", l = 12, r = "Dwarf", rf = "Dwarf", ri = 3, a = 3, t = 1, hp = 654, mp = 389, ar = 1000, m = 503,
    s = { 43, 23, 58, 28, 28 }, sb = { 36, 23, 36, 26, 28 }, g = { [16] = "|cff1eff00|Hitem:1::::::::|h[Hammer]|h|r" } } }
C.RefreshRoster()
function five(t) return t and table.concat({ t[1], t[2], t[3], t[4], t[5] }, ",") or nil end
""")
check('a record of zeros whose class, race and level are in the table: its own attributes go to the tiles',
      lua.eval('clickCard("Gil")') is True and lua.eval('five(FILLED.base)') == '18,26,25,34,32', lua.eval('five(FILLED.base)'))
check('... with its gear on top and nothing made up beyond', lua.eval('five(FILLED.gear)') == '2,0,4,0,0' and lua.eval('FILLED.buff') is None,
      lua.eval('five(FILLED.gear)'))
check('... Details asks only for what is still missing', any('Play it once for health, power and armor' in r for r in rows())
      and not any('Health=' in r for r in rows()), rows())
check('... and still no money shown from the zeros', lua.eval('VV.money.text') == '', lua.eval('VV.money.text'))
check('a record read with the character there: its own attributes as read, its gear, and what the reading had over the two',
      lua.eval('clickCard("Kay")') is True and lua.eval('five(FILLED.base)') == '36,23,36,26,28' and lua.eval('five(FILLED.gear)') == '2,0,4,0,0'
      and lua.eval('five(FILLED.buff)') == '5,0,18,2,0', (lua.eval('five(FILLED.base)'), lua.eval('five(FILLED.buff)')))
check('... the three add up to the sheet as it was read', lua.eval('FILLED.base[3] + FILLED.gear[3] + FILLED.buff[3]') == 58)
check('where each character\'s attributes came from is on record', 'its own reading 1' in str(lua.eval('MinimalUIDB.rosterbase'))
      and 'table 1' in str(lua.eval('MinimalUIDB.rosterbase')) and 'neither 3' in str(lua.eval('MinimalUIDB.rosterbase')), lua.eval('MinimalUIDB.rosterbase'))

# ── the bags as they lie, and the rail's panel (0.1.817) ────────────────────
# "an accurate representation of 'single-bag inventory' complete with empty
# bag slots, as well as bag inventory to show missing bags, bag sizes, bag
# types"; and "we need a 'panel' or something we can have a scrollbar in,
# for the alt tiles". Extras.lua's reader is run against stand-in bags, and
# what it writes is what the view is then shown.
EXTRAS = io.open(os.path.join(ADDON, 'Extras.lua'), encoding='utf-8').read()
# (0.1.826: which bag numbers are the bank's is asked of Core.lua's own answer.)
CORE = io.open(os.path.join(ADDON, 'Core.lua') if os.path.exists(os.path.join(ADDON, 'Core.lua'))
               else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Core.lua'), encoding='utf-8').read()
lua.execute(CORE[CORE.index('function ns.BagLast()'):CORE.index('-- ── end of bag numbers')])
lua.execute(r"""
function num(v) return type(v) == "number" end
function wipe(t) for k in pairs(t) do t[k] = nil end return t end
EX = {}
REC = { bags = { [6948] = 1, [2589] = 40, [765] = 3 }, bank = { [2589] = 60 } }
function invRecord() return REC end
-- bags: [container] = { size, item, family, slots = { [slot] = { id, count } } }
BAGS = {
  [0] = { size = 16, item = 0, family = 0, slots = { [1] = { 6948, 1 }, [3] = { 2589, 20 }, [16] = { 2589, 20 } } },
  [1] = { size = 6, item = 4496, family = 0, slots = { [2] = { 4306, 5 } } },
  [3] = { size = 12, item = 22250, family = 32, slots = { [1] = { 765, 3 } } },
  [-1] = { size = 24, item = 0, family = 0, slots = { [24] = { 2589, 20 } } },
  [5] = { size = 8, item = 4498, family = 0, slots = { [1] = { 2589, 20 }, [2] = { 2589, 20 } } },
}
NUM_BAG_SLOTS, NUM_BANKBAGSLOTS, BANK_CONTAINER = 4, 6, -1
function GetNumBankSlots() return 2, false end
INFO_TABLES, PLACES = 0, 0
CC = {
  GetContainerNumSlots = function(bag) return BAGS[bag] and BAGS[bag].size or 0 end,
  GetContainerItemID = function(bag, slot) local s = BAGS[bag] and BAGS[bag].slots[slot] return s and s[1] end,
  GetContainerNumFreeSlots = function(bag)
    local b = BAGS[bag]
    if not b then return 0, 0 end
    local used = 0
    for _ in pairs(b.slots) do used = used + 1 end
    return b.size - used, b.family
  end,
  ContainerIDToInventoryID = function(bag) return 100 + bag end,
  GetContainerItemInfo = function(bag, slot)
    INFO_TABLES = INFO_TABLES + 1
    local s = BAGS[bag] and BAGS[bag].slots[slot]
    return s and { itemID = s[1], stackCount = s[2] } or nil
  end,
}
function GetInventoryItemID(unit, inv) local b = BAGS[inv - 100] return b and b.item or nil end
C_Item.GetStackCount = function(place) return BAGS[place.bag].slots[place.slot][2] end
ItemLocation = { CreateEmpty = function() PLACES = PLACES + 1 return { SetBagAndSlot = function(self, b, s) self.bag, self.slot = b, s end } end }
""")
lua.globals().LAYSRC = EXTRAS[EXTRAS.index('-- ── Where each thing lies'):EXTRAS.index('-- ── end of where each thing lies')]
lua.execute('assert(loadstring(LAYSRC, "Extras.lua"))() LAY = EX.Layout')
check('bags read: the backpack slot for slot, empty ones too, stacks with their count',
      lua.eval('LAY.scan(false)') is True and lua.eval('REC.lay[0]') == '0;16;0;6948,,2589x20,,,,,,,,,,,,,2589x20', lua.eval('REC.lay[0]'))
check('bags read: each bag with its own item, its size and its kind', lua.eval('REC.lay[1]') == '4496;6;0;,4306x5,,,,'
      and lua.eval('REC.lay[3]') == '22250;12;32;765x3,,,,,,,,,,,', (lua.eval('REC.lay[1]'), lua.eval('REC.lay[3]')))
check('bags read: a bag slot with no bag has no line; how many slots the game has is kept',
      lua.eval('REC.lay[2]') is None and lua.eval('REC.lay[4]') is None and lua.eval('REC.lay.n') == 4)
check('bags read: no table made per slot, one place reused', lua.eval('INFO_TABLES') == 0 and lua.eval('PLACES') == 1, (lua.eval('INFO_TABLES'), lua.eval('PLACES')))
lua.execute('KEPT = REC.lay[0] SAVED = BAGS[0] BAGS[0] = nil GONE = LAY.scan(false) BAGS[0] = SAVED')
check('bags read: a character on its way out (the backpack reads no slots) writes nothing', lua.eval('GONE') is False and lua.eval('REC.lay[0]') == lua.eval('KEPT')
      and lua.eval('REC.lay[1]') is not None)
lua.execute('IL, ItemLocation = ItemLocation, nil OLD = REC.lay[0] REC.lay = nil LAY.scan(false)')
check('bags read: a game without item places gives the same lines', lua.eval('REC.lay[0]') == lua.eval('OLD') and lua.eval('INFO_TABLES') > 0)
lua.execute('ItemLocation = IL')
check('bank read: its own slots, its bags, and how many bag slots are paid for',
      lua.eval('LAY.scan(true)') is True and lua.eval('REC.blay[0]') == '0;24;0;' + ',' * 23 + '2589x20'
      and lua.eval('REC.blay[1]') == '4498;8;0;2589x20,2589x20,,,,,,' and lua.eval('REC.blay[2]') is None
      and lua.eval('REC.blay.bought') == 2 and lua.eval('REC.blay.n') == 6, (lua.eval('REC.blay[0]'), lua.eval('REC.blay[1]')))
lua.execute('SAVED = BAGS[-1] BAGS[-1] = nil SHUT = LAY.scan(true) BAGS[-1] = SAVED')
check('bank read: with the bank shut nothing is written', lua.eval('SHUT') is False and lua.eval('REC.blay[1]') is not None)

# ... and shown
lua.execute("""
ITEMS[6948] = { "Hearthstone", 1 } ITEMS[2589] = { "Linen Cloth", 1 } ITEMS[4306] = { "Silk Cloth", 1 } ITEMS[765] = { "Silverleaf", 2 }
MinimalUIDB.inv["Bea-Realm"] = REC
C.db.rosterOld = nil
clickCard("Bea") VV.partPills.bags.click()
function slots()
  local o = {}
  for _, b in ipairs(VV.tiles) do
    if b.shown then o[#o + 1] = b.it and (b.it.id .. (b.count.text ~= "" and ("x" .. b.count.text) or "")) or "-" end
  end
  return o
end
function bagrow()
  local o = {}
  for _, t in ipairs(VV.bagTiles) do
    if t.shown then o[#o + 1] = t.d.bag and (tostring(t.count.text) .. (t.d.bag.special and "*" or "")) or t.d.note end
  end
  return table.concat(o, " | ")
end
function hover(t) TIP = {} t.scripts.OnEnter(t) return table.concat(TIP, " / ") end
""")
sl = list(lua.eval('slots()').values())
check('shown: every slot of every bag, end to end, the empty ones too', len(sl) == 34 and sl[:3] == ['6948', '-', '2589x20'] and sl[15] == '2589x20'
      and sl[16:18] == ['-', '4306x5'] and sl[22] == '765x3', sl)
check('shown: the bags themselves, each with its size, a place for each missing one, a mark on a bag for one kind of thing',
      lua.eval('bagrow()') == '16 | 6 | No bag | 12* | No bag', lua.eval('bagrow()'))
check('shown: how much room is left, in ordinary bags only', lua.eval('VV.free.shown') and lua.eval('VV.free.text') == '18 of 22 free', lua.eval('VV.free.text'))
check('shown: an empty slot is there with nothing in it', lua.eval('VV.tiles[2].shown') and not lua.eval('VV.tiles[2].icon.shown')
      and lua.eval('VV.tiles[2].it') is None and lua.eval('VV.tiles[2].count.text') == '')
check('shown: an empty slot of a bag for one kind of thing has that bag\'s tint, a plain one has not',
      lua.eval('VV.tiles[24].ring.c[2]') != lua.eval('VV.tiles[2].ring.c[2]') and lua.eval('VV.tiles[2].ring.c[1]') == 0.2, lua.eval('VV.tiles[24].ring.c'))
check('shown: quality still colours the rim of what is there', lua.eval('VV.tiles[23].ring.c[2]') == 1, lua.eval('VV.tiles[23].ring.c'))
tip = lua.eval('hover(VV.bagTiles[2])')
check('a bag under the mouse: its own tooltip, how full it is, and its slots lit', '5 of 6 slots free' in tip
      and lua.eval('VV.tiles[17].ring.c[3]') == 0.9 and lua.eval('VV.tiles[22].ring.c[3]') == 0.9 and lua.eval('VV.tiles[16].ring.c[3]') != 0.9
      and lua.eval('VV.tiles[23].ring.c[3]') != 0.9, tip)
lua.execute('VV.bagTiles[2].scripts.OnLeave(VV.bagTiles[2])')
check('... and unlit when the mouse leaves', lua.eval('VV.tiles[17].ring.c[3]') != 0.9)
tip = lua.eval('hover(VV.bagTiles[3])')
check('a missing bag under the mouse says which slot and that it is empty', tip == 'Bag slot 2 / No bag', tip)
check('the backpack is named', lua.eval('hover(VV.bagTiles[1])') == 'Backpack / 13 of 16 slots free', lua.eval('hover(VV.bagTiles[1])'))
lua.execute('TIP = {} VV.tiles[3].scripts.OnEnter(VV.tiles[3])')
check('a stack under the mouse: how many it has in all, not only in that slot', 'Bea has 40 in the bags' in lua.eval('table.concat(TIP, " / ")'), lua.eval('table.concat(TIP, " / ")'))
lua.execute('VV.partPills.bank.click()')
bk = list(lua.eval('slots()').values())
check('bank: its own slots and its bags the same way', lua.eval('bagrow()') == '24 | 8 | No bag | Not bought | Not bought | Not bought | Not bought'
      and lua.eval('VV.free.text') == '29 of 32 free', (lua.eval('bagrow()'), lua.eval('VV.free.text')))
check('bank: more rows than fit scroll, to the last slot and no further', lua.eval('VV.thumb.shown') or len(bk) == 32, len(bk))
check('bank: the first place is named for the bank', lua.eval('hover(VV.bagTiles[1])') == 'Bank / 23 of 24 slots free', lua.eval('hover(VV.bagTiles[1])'))
lua.execute('VV.partPills.gear.click()')
check('gear: no bag row, no count of room', not lua.eval('VV.bagRow.shown') and not lua.eval('VV.free.shown') and not lua.eval('VV.gridNote.shown'))
lua.execute('clickCard("Zed") VV.partPills.bags.click()')
check('a character with counts on file but no layout: the counts, best first, and a line saying so',
      not lua.eval('VV.bagRow.shown') and lua.eval('VV.gridNote.shown') and 'real layout' in lua.eval('VV.gridNote.text')
      and lua.eval('VV.tiles[1].it') is not None, lua.eval('VV.gridNote.text'))
lua.execute('REC.lay[1] = "what is this" REC.lay[3] = "22250;12;32;765x3,junk" clickCard("Bea") OKL, ERRL = pcall(VV.partPills.bags.click)')
sl = list(lua.eval('slots()').values())
check('a line that can\'t be read is a missing bag, a line cut short is empty from there on; no error',
      lua.eval('OKL') is True and len(sl) == 28 and sl[16] == '765x3' and sl[17] == '-' and lua.eval('bagrow()') == '16 | No bag | No bag | 12* | No bag',
      (lua.eval('tostring(ERRL)'), len(sl), lua.eval('bagrow()')))

# ── A bank kept in tabs (0.1.857) ───────────────────────────────────────────
# Seen in game: the Roster's bank began with 32 empty slots (the keyring,
# which is container -1 on this game) and showed the one tab as a bag named
# "Character Bank Tab Bag (DNT)"; and the saved counts were double, each tab
# having been read once by its number and once as a tab.
SCAN = (EXTRAS[EXTRAS.index('local function scanBag(t, bag)'):EXTRAS.index('-- The same walk, for which items')]
        + EXTRAS[EXTRAS.index('-- ── The bank, each container once'):EXTRAS.index('-- ── end of the bank, each container once')])
lua.execute(r"""
Enum = { BagIndex = { Keyring = -1 }, BankType = { Character = 7 } }
BANK_CONTAINER = nil
TABS = { { ID = 6, name = "Bank Tab 1", icon = 133633 }, { ID = 7, name = "Ore", icon = 134000 } }
C_Bank = { FetchPurchasedBankTabData = function(t)
             if t ~= 7 then return nil end
             local o = {} for i, v in ipairs(TABS) do o[i] = v end return o
           end,
           FetchMaxNumBankTabs = function() return 5 end }
BAGS[-1] = { size = 32, item = 0, family = 0, slots = { [1] = { 5020, 1 } } }      -- the keyring, a key in it
BAGS[5] = nil
BAGS[6] = { size = 12, item = 242709, family = 0, slots = { [1] = { 2589, 20 }, [2] = { 2589, 20 }, [5] = { 765, 3 } } }
BAGS[7] = { size = 6, item = 242709, family = 0, slots = { [6] = { 4306, 5 } } }
""")
lua.globals().SCANSRC = SCAN
lua.execute('assert(loadstring(SCANSRC, "Extras.lua"))() EX.ScanBank()')
check('tabs, counted: each tab once (they were double), the keyring not at all',
      lua.eval('REC.bank[2589]') == 40 and lua.eval('REC.bank[765]') == 3 and lua.eval('REC.bank[4306]') == 5 and lua.eval('REC.bank[5020]') is None,
      (lua.eval('REC.bank[2589]'), lua.eval('REC.bank[5020]')))
lua.execute('SAVEN = NUM_BANKBAGSLOTS NUM_BANKBAGSLOTS = 0 EX.ScanBank() NUM_BANKBAGSLOTS = SAVEN')
check('tabs, counted: the same at a second look, and where no numbered walk reaches the tabs',
      lua.eval('REC.bank[2589]') == 40 and lua.eval('REC.bank[4306]') == 5, lua.eval('REC.bank[2589]'))
lua.execute('EX.ScanBank()')
check('tabs, counted: and at a third', lua.eval('REC.bank[2589]') == 40 and lua.eval('REC.bank[765]') == 3, lua.eval('REC.bank[2589]'))
check('tabs, read: a line for each tab, no slots of the bank\'s own, the tab\'s name and picture, how many the game sells',
      lua.eval('LAY.scan(true)') is True and lua.eval('REC.blay[0]') is None and lua.eval('REC.blay.tabs') == 2
      and lua.eval('REC.blay[1]') == '0;12;0;2589x20,2589x20,,,765x3,,,,,,,' and lua.eval('REC.blay[2]') == '0;6;0;,,,,,4306x5'
      and lua.eval('REC.blay.name1') == 'Bank Tab 1' and lua.eval('REC.blay.icon2') == 134000 and lua.eval('REC.blay.max') == 5
      and lua.eval('REC.blay.n') is None and lua.eval('REC.blay.bought') is None, (lua.eval('REC.blay[0]'), lua.eval('REC.blay[1]'), lua.eval('REC.blay.tabs')))
lua.execute('S6, S7 = BAGS[6], BAGS[7] BAGS[6], BAGS[7] = nil, nil SHUT = LAY.scan(true) BAGS[6], BAGS[7] = S6, S7')
check('tabs, read: with the bank shut nothing is written', lua.eval('SHUT') is False and lua.eval('REC.blay[1]') is not None and lua.eval('REC.blay.tabs') == 2)
lua.execute("""
for i, t in ipairs(VV.bagTiles) do t.SetPoint = function(self, p, rel, rp, x, y) self.x = x end end
clickCard("Bea") VV.partPills.bank.click()
""")
bk = list(lua.eval('slots()').values())
check('tabs, shown: a place for each tab bought and each still to buy, and no bank bag before them',
      lua.eval('bagrow()') == '12 | 6 | Not bought | Not bought | Not bought' and lua.eval('VV.free.text') == '14 of 18 free',
      (lua.eval('bagrow()'), lua.eval('VV.free.text')))
check('tabs, shown: the grid is the tabs end to end, starting with what is in the first (no 32 empty slots in front)',
      (len(bk) == 18 or lua.eval('VV.thumb.shown')) and bk[:5] == ['2589x20', '2589x20', '-', '-', '765x3'], bk[:6])
check('tabs, shown: a tab under its own name, with how full it is; not the game\'s name for the bag it is kept as',
      lua.eval('hover(VV.bagTiles[1])') == 'Bank Tab 1 / 9 of 12 slots free' and lua.eval('hover(VV.bagTiles[2])') == 'Ore / 5 of 6 slots free',
      lua.eval('hover(VV.bagTiles[1])'))
check('tabs, shown: the tab\'s own picture', lua.eval('VV.bagTiles[1].icon.tex') == 133633 and lua.eval('VV.bagTiles[2].icon.tex') == 134000)
check('tabs, shown: a tab not bought says so', lua.eval('hover(VV.bagTiles[3])') == 'Bank tab 3 / Not bought', lua.eval('hover(VV.bagTiles[3])'))
# (0.1.896) the game's question mark, or no picture on file: our emblem
lua.execute("""
function faces() local o = {} for i = 1, 3 do local t = VV.bagTiles[i] o[i] = (t.icon.shown and "picture" or "-") .. "/" .. (t.mark.shown and "emblem" or "-") end return table.concat(o, " ") end
""")
check('tabs, shown: a tab with a picture of its own wears it, and no emblem of ours', lua.eval('faces()') == 'picture/- picture/- -/-', lua.eval('faces()'))
lua.execute('KEEPI1, KEEPI2 = REC.blay.icon1, REC.blay.icon2 REC.blay.icon1 = 134400 REC.blay.icon2 = nil VV.partPills.gear.click() VV.partPills.bank.click()')
check('tabs, shown: the game\'s question mark, and no picture on file, are our emblem; a place not bought has neither',
      lua.eval('faces()') == '-/emblem -/emblem -/-', lua.eval('faces()'))
check('tabs, shown: the emblem is our file, and the tile still says its size and name',
      str(lua.eval('VV.bagTiles[1].mark.tex')).endswith('/micro_bank_tab.tga') and lua.eval('bagrow()').startswith('12 | 6 | Not bought')
      and lua.eval('hover(VV.bagTiles[1])') == 'Bank Tab 1 / 9 of 12 slots free', (lua.eval('VV.bagTiles[1].mark.tex'), lua.eval('bagrow()')))
lua.execute('VV.bagTiles[1].scripts.OnLeave(VV.bagTiles[1]) VV.partPills.bags.click()')
check('tabs, shown: over to the carried bags, no emblem stays on a tile', 'emblem' not in lua.eval('faces()') and lua.eval('VV.bagTiles[1].icon.shown') is True, lua.eval('faces()'))
lua.execute('VV.partPills.bank.click()')
check('tabs, shown: ... and back on the bank it is there again', lua.eval('faces()') == '-/emblem -/emblem -/-', lua.eval('faces()'))
lua.execute('REC.blay.icon1, REC.blay.icon2 = KEEPI1, KEEPI2 VV.partPills.gear.click() VV.partPills.bank.click()')
check('tabs, shown: a picture chosen since takes the emblem\'s place', lua.eval('faces()') == 'picture/- picture/- -/-', lua.eval('faces()'))
lua.execute('hover(VV.bagTiles[1])')
check('tabs, shown: a tab under the mouse lights its own slots and no others',
      lua.eval('VV.tiles[1].ring.c[3]') == 0.9 and lua.eval('VV.tiles[12].ring.c[3]') == 0.9 and lua.eval('VV.tiles[13].ring.c[3]') != 0.9)
lua.execute('VV.bagTiles[1].scripts.OnLeave(VV.bagTiles[1])')
check('tabs, shown: the places stand evenly (no gap after the first, which is no backpack)',
      lua.eval('VV.bagTiles[1].x') == 0 and lua.eval('VV.bagTiles[2].x') == 25 and lua.eval('VV.bagTiles[3].x') == 50, lua.eval('VV.bagTiles[2].x'))
lua.execute('REC.blay[0] = "0;32;0;5020" .. string.rep(",", 31) VV.partPills.gear.click() VV.partPills.bank.click()')
bk0 = list(lua.eval('slots()').values())
check('tabs, shown: a line of own slots left beside the tabs is not shown',
      bk0[:2] == ['2589x20', '2589x20'] and lua.eval('VV.free.text') == '14 of 18 free' and lua.eval('bagrow()').startswith('12 | 6 |'),
      (bk0[:2], lua.eval('VV.free.text')))
lua.execute('REC.blay[0] = nil REC.lay.tabs = 1 VV.partPills.bags.click()')
check('tabs: the carried bags are never read as tabs', lua.eval('hover(VV.bagTiles[1])').startswith('Backpack'), lua.eval('hover(VV.bagTiles[1])'))
lua.execute('REC.lay.tabs = nil VV.partPills.gear.click() VV.partPills.bags.click()')
check('tabs: the carried bags keep their gap after the backpack', lua.eval('VV.bagTiles[1].x') == 0 and lua.eval('VV.bagTiles[2].x') == 30
      and lua.eval('hover(VV.bagTiles[1])').startswith('Backpack'), lua.eval('VV.bagTiles[2].x'))
# a record written before 0.1.857: the keyring as the bank's own slots, the tab as a bag, the counts double
lua.execute("""
OLD = { bags = {}, bank = { [2589] = 80, [765] = 6, [5020] = 1 },
        blay = { n = 7, [0] = "0;32;0;5020" .. string.rep(",", 31), [1] = "242709;12;0;2589x20,2589x20,,,765x3,,,,,,," } }
MinimalUIDB.inv["Old-Realm"] = OLD
KEEP1 = REC.blay[1]
MENDED = LAY.mend(MinimalUIDB)
""")
check('an old record is mended once: the keyring out, the tab a tab, the counts made again from what lies there',
      lua.eval('MENDED') == 1 and lua.eval('OLD.blay[0]') is None and lua.eval('OLD.blay.tabs') == 1 and lua.eval('OLD.blay.n') is None
      and lua.eval('OLD.blay[1]') == '0;12;0;2589x20,2589x20,,,765x3,,,,,,,' and lua.eval('OLD.bank[2589]') == 40
      and lua.eval('OLD.bank[765]') == 3 and lua.eval('OLD.bank[5020]') is None, (lua.eval('MENDED'), lua.eval('OLD.blay[1]'), lua.eval('OLD.bank[2589]')))
check('... a record already in tabs is left alone, and a second mending finds nothing', lua.eval('REC.blay[1]') == lua.eval('KEEP1')
      and lua.eval('REC.bank[2589]') == 40 and lua.eval('LAY.mend(MinimalUIDB)') == 0)
check('... and the saved record says how many were mended', lua.eval('MinimalUIDB.bankmend') == 1, lua.eval('MinimalUIDB.bankmend'))
i = EXTRAS.index('local function buildOwned()')
check('... done as the reading of the bags is set up at login', EXTRAS[i:i + 200].count('pcall(LAY.mend, MinimalUIDB)') == 1)
lua.execute("""
SAVEC = C_Bank C_Bank = nil
OLD2 = { bags = {}, bank = { [2589] = 60 }, blay = { n = 6, [0] = "0;24;0;" .. string.rep(",", 23), [1] = "4498;8;0;2589x20,2589x20,,,,,," } }
MinimalUIDB.inv["Classic-Realm"] = OLD2
MENDED2 = LAY.mend(MinimalUIDB)
C_Bank = SAVEC
MinimalUIDB.inv["Classic-Realm"] = nil
""")
check('... and on a game whose bank is not in tabs nothing is mended', lua.eval('MENDED2') == 0 and lua.eval('OLD2.blay[0]') is not None and lua.eval('OLD2.bank[2589]') == 60)
lua.execute('SAVET = TABS TABS = {} NONE = LAY.scan(true) TABS = SAVET')
check('no tab to be read and no bank of the old kind (the keyring is not one): nothing is written',
      lua.eval('NONE') is False and lua.eval('REC.blay.tabs') == 2)
# a game that knows of tabs, has sold none, and keeps a bank of the old kind
lua.execute('''
SAVET, SAVEK = TABS, Enum.BagIndex.Keyring
TABS, Enum.BagIndex.Keyring, BANK_CONTAINER = {}, nil, -1
SAVEB = BAGS[-1]
BAGS[-1] = { size = 24, item = 0, family = 0, slots = { [2] = { 765, 4 } } }
CLASSIC = LAY.scan(true)
C0, CT = REC.blay[0], REC.blay.tabs
TABS, Enum.BagIndex.Keyring, BANK_CONTAINER, BAGS[-1] = SAVET, SAVEK, nil, SAVEB
LAY.scan(true)
''')
check('no tabs bought on a game with a bank of the old kind: that bank is laid out as before',
      lua.eval('CLASSIC') is True and (lua.eval('C0') or '').startswith('0;24;0;,765x4,') and lua.eval('CT') is None, (lua.eval('CLASSIC'), lua.eval('C0')))
check('... and the tabs again afterwards', lua.eval('REC.blay[0]') is None and lua.eval('REC.blay.tabs') == 2)
lua.execute('MinimalUIDB.inv["Old-Realm"] = nil VV.partPills.gear.click()')

# the rail's panel
check('the rail: few characters, no scrollbar', not lua.eval('VV.railThumb.shown') and not lua.eval('VV.railTrack.shown'))
lua.execute("""
KEEP = ROSTER
ROSTER = {}
for i = 1, 12 do ROSTER[i] = { who = string.format("Alt%02d", i), ch = { c = "ROGUE", l = 30 - i, t = 2 } } end
VV.railThumb.SetPoint = function(self, p, rel, rp, x, y) self.y = y end
VV.railThumb.GetEffectiveScale = function() return 1 end
C.RefreshRoster()
function firstCard() return CARDS[1].e and CARDS[1].e.who end
TRACK = VV.railTrackH
""")
check('the rail: more characters than cards, a bar as long as the share you see, at the top',
      lua.eval('VV.railThumb.shown') and abs(lua.eval('VV.railThumb.h') - lua.eval('TRACK') * 7 / 12) < 0.01 and lua.eval('VV.railThumb.y') == -5
      and lua.eval('firstCard()') == 'Alt01', (lua.eval('VV.railThumb.h'), lua.eval('VV.railThumb.y')))
lua.execute('VV.railPanel.scripts.OnMouseWheel(VV.railPanel, -1)')
check('the rail: the wheel moves it a card', lua.eval('firstCard()') == 'Alt02' and lua.eval('VV.railThumb.y') < -5, lua.eval('firstCard()'))
lua.execute('for _ = 1, 30 do VV.railPanel.scripts.OnMouseWheel(VV.railPanel, -1) end')
check('the rail: to the last character and no further, the bar at the bottom', lua.eval('CARDS[7].e.who') == 'Alt12'
      and abs(lua.eval('VV.railThumb.y') + 5 + lua.eval('TRACK') - lua.eval('VV.railThumb.h')) < 0.01, lua.eval('VV.railThumb.y'))
lua.execute("""
CURSOR, DOWN = 500, true
function GetCursorPosition() return 0, CURSOR end
function IsMouseButtonDown() return DOWN end
local th = VV.railThumb
th.scripts.OnMouseDown(th)
CURSOR = 500 + (TRACK - th.h)      -- dragged all the way up
th.scripts.OnUpdate(th)
UP = firstCard()
CURSOR = 500 + (TRACK - th.h) / 2  -- and half way back down
th.scripts.OnUpdate(th)
HALF = firstCard()
DOWN = false
th.scripts.OnUpdate(th)
CURSOR = 0
th.scripts.OnUpdate(th)
AFTER = firstCard()
""")
check('the rail: the bar can be dragged, and lets go with the mouse button',
      lua.eval('UP') == 'Alt01' and lua.eval('HALF') in ('Alt03', 'Alt04') and lua.eval('AFTER') == lua.eval('HALF'),
      (lua.eval('UP'), lua.eval('HALF'), lua.eval('AFTER')))
lua.execute('ROSTER = KEEP C.RefreshRoster()')

# Forget (the pill beside the money): never for the character you are on, a confirm first, then the list anew
lua.execute("""
SAVE3 = {} for i, e in ipairs(ROSTER) do SAVE3[i] = e end
POPS, FORGOT, SAID = {}, {}, {}
StaticPopupDialogs = {}
function StaticPopup_Show(which, a1, a2, data) POPS[#POPS + 1] = { which = which, words = a1, data = data } end
FORGET_OK = true
function A.Forget(who, how)
  if not FORGET_OK then return false, "you are on that character" end
  FORGOT[#FORGOT + 1] = who .. "|" .. tostring(how)
  for i, e in ipairs(ROSTER) do if e.who == who then table.remove(ROSTER, i) break end end
  return true, 3
end
function ns:Print(...) SAID[#SAID + 1] = table.concat({ ... }, " ") end
LOCALIZED_CLASS_NAMES_MALE = { ROGUE = "Rogue", PALADIN = "Paladin" }
VV.money.pts = {}
VV.money.ClearAllPoints = function(self) self.pts = {} end
VV.money.SetPoint = function(self, p, rel, rp, x, y) self.pts[#self.pts + 1] = { p, rel, rp, x, y } end
function moneyAt() local p = VV.money.pts[1] return #VV.money.pts == 1 and p or {} end
clickCard("Bea") C.RefreshRoster()
""")
check('forget: a pill reading Forget', lua.eval('VV.forget ~= nil and VV.forget.label') == 'Forget')
check('forget: not there for the character you are on, the money at the row\'s end',
      lua.eval('VV.forget.shown') is False and lua.eval('moneyAt()[1]') == 'TOPRIGHT' and lua.eval('moneyAt()[2] == VV.mid') is True
      and lua.eval('moneyAt()[4]') == -2, lua.eval('moneyAt()[1]'))
lua.execute('VV.forget.click()')
check('forget: a click that reaches it on your own character asks nothing', lua.eval('#POPS') == 0)
lua.execute('clickCard("Zed")')
check('forget: there for another, the money left of it',
      lua.eval('VV.forget.shown') is True and lua.eval('moneyAt()[1]') == 'RIGHT' and lua.eval('moneyAt()[2] == VV.forget') is True
      and lua.eval('moneyAt()[3]') == 'LEFT' and lua.eval('moneyAt()[4]') == -6, lua.eval('moneyAt()[1]'))
lua.execute('VV.forget.click() DLG = StaticPopupDialogs.MENISCUS_FORGET_ALT')
check('forget: a click asks first, naming it by level and class', lua.eval('#POPS') == 1 and lua.eval('POPS[1].which') == 'MENISCUS_FORGET_ALT'
      and lua.eval('POPS[1].words') == 'Zed (level 22 Rogue)' and lua.eval('POPS[1].data') == 'Zed', lua.eval('POPS[1] and POPS[1].words'))
check('forget: nothing is forgotten by the click', lua.eval('#FORGOT') == 0 and lua.eval('cardsSay()') == 'Zed,Ann,Bea', lua.eval('cardsSay()'))
check('forget: the question has a Forget and a way out, the alert mark, and no other doing',
      lua.eval('DLG.button1') == 'Forget' and lua.eval('DLG.button2 ~= nil') is True and lua.eval('DLG.showAlert') is True
      and lua.eval('DLG.OnCancel == nil') is True and lua.eval('(DLG.text:find("Forget %s?", 1, true))') == 1 and lua.eval('DLG.hideOnEscape') is True)
lua.execute('DLG.OnAccept(nil, 5) DLG.OnAccept(nil, nil)')
check('forget: an answer that names nobody does nothing', lua.eval('#FORGOT') == 0)
lua.execute('DLG.OnAccept(nil, "Zed")')
check('forget: a yes takes it off the file, by the pill', lua.eval('#FORGOT') == 1 and lua.eval('FORGOT[1]') == 'Zed|by the pill', lua.eval('FORGOT[1]'))
check('forget: the rail is made anew without it, and your own is the one picked', lua.eval('cardsSay()') == 'Ann,Bea,Kay'
      and lua.eval('VV.e and VV.e.who') == 'Bea' and lua.eval('VV.forget.shown') is False, (lua.eval('cardsSay()'), lua.eval('VV.e and VV.e.who')))
lua.execute('clickCard("Ann") VV.forget.click()')
check('forget: the question is made once', lua.eval('StaticPopupDialogs.MENISCUS_FORGET_ALT == DLG') is True and lua.eval('#POPS') == 2
      and lua.eval('POPS[2].words') == 'Ann (level 16 Paladin)', lua.eval('POPS[2] and POPS[2].words'))
lua.execute('FORGET_OK = false DLG.OnAccept(nil, "Ann")')
check('forget: a refusal is said, and nothing goes', lua.eval('#FORGOT') == 1 and lua.eval('cardsSay()') == 'Ann,Bea,Kay'
      and lua.eval('SAID[#SAID]') == 'Roster: not done: you are on that character.', lua.eval('SAID[#SAID]'))
check('forget: the words without a class, without a level, with neither',
      lua.eval('C.ForgetWords("Ann", { l = 16 })') == 'Ann (level 16)' and lua.eval('C.ForgetWords("Ann", { c = "ROGUE" })') == 'Ann (Rogue)'
      and lua.eval('C.ForgetWords("Ann")') == 'Ann' and lua.eval('C.ForgetWords("Ann", { c = "DEMON", l = 3 })') == 'Ann (level 3)',
      lua.eval('C.ForgetWords("Ann", { c = "ROGUE" })'))
lua.execute('FORGET_OK = true StaticPopup_Show = nil N0 = #SAID VV.forget.click()')
check('forget: with nothing to ask with it is not done, and says the command', lua.eval('#FORGOT') == 1 and lua.eval('#SAID') == lua.eval('N0') + 1
      and 'forget Ann' in str(lua.eval('SAID[#SAID]')), lua.eval('SAID[#SAID]'))
lua.execute('ROSTER = SAVE3 A.Forget = nil StaticPopupDialogs = nil VV.money.ClearAllPoints, VV.money.SetPoint = nil, nil clickCard("Zed") C.RefreshRoster()')

# the way back, and a view that can't be made
lua.execute('C.db.rosterOld = true')
check('"/men roster old" is heard', lua.eval('C.RosterOld()') is True)
lua.execute('STATS_FAIL = true V2, E2 = C.BuildRoster(widget())')
check('a view that fails to build: none, the reason, and nothing left filling', lua.eval('V2') is None and 'no card today' in str(lua.eval('E2'))
      and lua.eval('pcall(C.RefreshRoster)') is True)

# ── 3. the whole file, wired: a session from login to a real logout ─────────
lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute(WORLD)
lua.execute(r"""
function issecretvalue(v) return v == HIDDEN end
function wipe(t) for k in pairs(t) do t[k] = nil end return t end
HANDLER, EVENTS = nil, {}
function CreateFrame()
  local f = {}
  function f:RegisterEvent(e) EVENTS[e] = true end
  function f:SetScript(what, fn) if what == "OnEvent" then HANDLER = fn end end
  return f
end
ns.commands = {}
function ns:NewModule() return {} end
function ns:RealmName() return "Realm" end
C_SkillInfo.GetSkillLineInfo = function() return nil end
function send(e) assert(EVENTS[e], e .. " is not listened for") HANDLER(nil, e) end
-- the timers set for a given wait, run; the others stay
function runDelay(d)
  local t = TIMERS
  TIMERS = {}
  local keep = {}
  for _, x in ipairs(t) do if x[1] == d then x[2]() else keep[#keep + 1] = x end end
  for _, x in ipairs(TIMERS) do keep[#keep + 1] = x end
  TIMERS = keep
end
function rec() return MinimalUIDB.roster and MinimalUIDB.roster.Realm and MinimalUIDB.roster.Realm.Me end
""")
lua.globals().SRC = ALTS
lua.execute('assert(loadstring(SRC, "Alts.lua"))("Meniscus", ns) ns.Alts:OnInit({})')
def rec(): return lua.eval('rec()')
def rkinds(): return sorted(k for k in lua.eval('rec().w or {}').keys())
def rprofs(): return [v for v in lua.eval('rec().pr or {}').values()]
check('wired: nothing on file before the login reading', rec() is None)
lua.execute('W.money = 1 send("PLAYER_MONEY")')
check('wired: a change before the login reading makes no record', rec() is None)
lua.execute('W.money = 12345 runDelay(6)')
check('wired: the login reading puts the character on file, whole',
      rec() is not None and rec().hp == 320 and rec().m == 12345 and rkinds() == [4, 5] and rprofs() == ['Mining', 40, 75, 'Cooking', 12, 75]
      and rec().sb[3] == 26, rec() and (rec().hp, rec().m))
check('wired: with the character there it is not asked for again', not any(x[1] == 10 for x in lua.eval('TIMERS').values()))
lua.execute('runDelay(4) W.money, W.xp = 500, 900 send("PLAYER_XP_UPDATE")')
check('wired: money and the level bar moving are read at once', rec().m == 500 and rec().xp == 90, (rec().m, rec().xp))
lua.execute('runDelay(4) send("PLAYER_LEAVING_WORLD") W.money = 1 send("PLAYER_MONEY") runDelay(4)')
check('wired: nothing is read once the world is left', rec().m == 500, rec().m)
lua.execute('send("PLAYER_ENTERING_WORLD") send("PLAYER_MONEY") runDelay(4)')
check('wired: and it is again once the world is entered', rec().m == 1, rec().m)
lua.execute('W.gear = false send("PLAYER_EQUIPMENT_CHANGED") runDelay(1)')
check('wired: everything taken off is believed after a change of gear', lua.eval('next(rec().g)') is None)
lua.execute('W.gear = true send("PLAYER_EQUIPMENT_CHANGED") runDelay(1) W.money = 2 send("PLAYER_CAMPING")')
check('wired: a logout counting down is read at once', rec().m == 2 and lua.eval('rec().g[16]') is not None, rec().m)
lua.execute('gone() NOW = 9000 send("PLAYER_LEAVING_WORLD") send("PLAYER_MONEY") send("PLAYER_LOGOUT")')
check('wired: a real logout leaves the record whole',
      rec().m == 2 and rec().hp == 320 and rec().ar == 410 and rec().s[3] == 35 and rec().rx == 250 and rkinds() == [4, 5]
      and rprofs() == ['Mining', 40, 75, 'Cooking', 12, 75] and lua.eval('rec().g[16]') is not None and rec().l == 16,
      (rec().m, rec().hp, rkinds(), rprofs()))
check('wired: ... and moves only the time', rec().t == 9000, rec().t)
line = str(lua.eval('MinimalUIDB.altleave and MinimalUIDB.altleave[1]'))
check('wired: the session\'s line tells the login, the countdown, leaving the world and the logout apart',
      all(x in line for x in ('login there', 'camping there', 'leaving world gone', 'logout gone')) and line.index('login') < line.index('logout'), line)


# the "An upgrade for" list: highest level first (asked 0.1.813)
lua.execute("""
UP = { { who = "Bea", l = 13 }, { who = "Eli", l = 3 }, { who = "Fay", l = 3 }, { who = "Hal", l = 10 }, { who = "Quin", l = 12 }, { who = "Abe", l = 3 } }
table.sort(UP, ns.Alts.UpgradeOrder)
ORDER = {}
for i, a in ipairs(UP) do ORDER[i] = a.who .. a.l end
""")
check('"An upgrade for": by level, highest first, and by name within a level',
      lua.eval('table.concat(ORDER, " ")') == 'Bea13 Quin12 Hal10 Abe3 Eli3 Fay3', lua.eval('table.concat(ORDER, " ")'))

# an attribute tile of a character read from the file (0.1.895): with no
# figure of its own it says "?" and what the gear adds, never "+3" / "+0"
O0 = CHAR.index('C.GAIN = string.format(')
O1 = CHAR.index('local function buildGear(page)')
lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute("""
local GREEN = { 0.40, 0.85, 0.45, 1 }
local C = {}
local T = { text = { 1, 1, 1 }, textDim = { 0.5, 0.5, 0.5 } }
local NO_GEAR = {}
local function plain(...) for i = 1, select("#", ...) do if type((select(i, ...))) ~= "number" then return false end end return true end
local function call(fn, ...) if fn then return fn(...) end end
local function buffColor(pos, neg) if (pos or 0) > 0 then return GREEN end end
local function updateRadar(card, unit, gear) RADAR = gear end
LIVE = nil
-- (0.1.1042) As the game: stat, effective, bonus, penalty; the first is
-- NOT the base (this stand-in gave the base there). LIVE is the base.
function UnitStat(unit, i) if LIVE then return LIVE[i] + 2, LIVE[i] + 2, 2, 0 end return 0, 0, 0, -9 end
function UnitResistance() return 0, 0, 0, 0 end
""" + CHAR[CHAR.index('function C.AttrBase(stat, pos, neg)'):CHAR.index("-- The lines under a tile's top row")] + CHAR[O0:O1] + CHAR[CHAR.index('function C.NoPicture(tex)'):CHAR.index('do\n    local RAIL_W, CARD_H, CARD_GAP')] + """
OA, FILL, TEXT, DIM = C.OtherAttr, C.FillOtherCard, T.text, T.textDim
NOPIC, FACE = C.NoPicture, C.TabFace
function tile(mark)
    local t = { icon = { on = "untouched" } }
    function t.icon:SetShown(v) self.on = v end
    if mark then t.mark = { on = "untouched" } function t.mark:SetShown(v) self.on = v end end
    return t
end
function face(b, tex, nomark)
    local t = tile(not nomark)
    local ours = FACE(t, b, tex)
    return tostring(ours) .. " " .. tostring(t.icon.on) .. " " .. tostring(t.mark and t.mark.on)
end
CARD = { attrs = {}, resists = {}, setResists = function() end, list = { SetData = function() end } }
for i = 1, 5 do
    local t = { Show = function() end }
    t.value = { SetText = function(_, s) t.said = s end, SetTextColor = function(_, r, g, b) t.col = r .. " " .. g .. " " .. b end }
    CARD.attrs[i] = t
end
function said() local o = {} for i = 1, 5 do o[i] = tostring(CARD.attrs[i].said) end return table.concat(o, " ") end
function flags(k) local o = {} for i = 1, 5 do o[i] = tostring(CARD.attrs[i][k]) end return table.concat(o, " ") end
""")
GAIN = '|cff66d872'
check('a tile: its own figure known: the total, base and bonus as before', lua.eval('{ OA(20, 3, nil) }')[1] == '23'
      and [lua.eval('(select(%d, OA(20, 3, nil)))' % k) for k in (2, 3, 4, 5, 6)] == ['text', 20, 23, 3, False])
check('... what the buffs add goes on the gear\'s part', [lua.eval('(select(%d, OA(20, 3, 2)))' % k) for k in (1, 3, 4, 5)] == ['25', 20, 25, 5])
check('... known with nothing worn: the plain figure', [lua.eval('(select(%d, OA(20, nil, nil)))' % k) for k in (1, 4, 5, 6)] == ['20', 20, 0, False])
check('a tile: its own figure NOT known, gear adds: "?" and the gear\'s part in green behind it',
      lua.eval('(OA(nil, 3, nil))') == '?' + GAIN + '+3|r', lua.eval('(OA(nil, 3, nil))'))
check('... dim, no total, no base, the bonus kept for the tooltip, and marked unknown',
      [lua.eval('(select(%d, OA(nil, 3, nil)))' % k) for k in (2, 3, 4, 5, 6)] == ['dim', None, None, 3, True])
check('... gear adds nothing: "?" alone, never "+0"', lua.eval('(OA(nil, 0, nil))') == '?' and lua.eval('(select(6, OA(nil, 0, nil)))') is True
      and lua.eval('(select(5, OA(nil, 0, nil)))') == 0)
check('... nothing known at all: "?" alone', lua.eval('(OA(nil, nil, nil))') == '?' and lua.eval('(select(5, OA(nil, nil, nil)))') is None
      and lua.eval('(select(6, OA(nil, nil, nil)))') is True)
check('... a buff with no gear still shows as what is added', lua.eval('(OA(nil, 0, 2))') == '?' + GAIN + '+2|r')
check('... the unknown figure is never a number (it read as the attribute: "0 agility")',
      all(not str(lua.eval('(OA(nil, %s, nil))' % g)).lstrip('+').isdigit() for g in ('0', '3', 'nil')))

lua.execute('FILL(CARD, "none", nil, { 3, 0, 1, 0, 2 }, {}, nil, nil)')
check('the card of a character with nothing on file: every tile a "?", the gear\'s part where there is one',
      lua.eval('said()') == ' '.join(['?' + GAIN + '+3|r', '?', '?' + GAIN + '+1|r', '?', '?' + GAIN + '+2|r']), lua.eval('said()'))
check('... each marked unknown (the tooltip then says to play it once)', lua.eval('flags("unknown")') == 'true true true true true')
check('... dim, with no total to draw a graph from', lua.eval('flags("eff")') == 'nil nil nil nil nil' and lua.eval('CARD.attrs[2].col') == '0.5 0.5 0.5')
check('... the gear\'s part kept as the bonus', lua.eval('flags("pos")') == '3 0 1 0 2' and lua.eval('flags("neg")') == '0 0 0 0 0')
lua.execute('FILL(CARD, "none", { 20, 21, 22, 23, 24 }, { 3, 0, 1, 0, 2 }, {}, nil, nil)')
check('the same card filled for one with figures: totals, and no tile left marked unknown',
      lua.eval('said()') == '23 21 23 23 26' and lua.eval('flags("unknown")') == 'nil nil nil nil nil', (lua.eval('said()'), lua.eval('flags("unknown")')))
check('... in the plain colour', lua.eval('CARD.attrs[1].col') == '1 1 1')
lua.execute('FILL(CARD, "target", nil, { 3, 0, 1, 0, 2 }, {}, nil, nil)')
# (0.1.920; the player on another player's sheet reading "?+5 ?+14 ?+7 ? ?": "some weirdness with stats")
check('someone looked at with no figures: only what the gear adds, no "?", and not told to be played once',
      lua.eval('said()') == ' '.join([GAIN + '+3|r', '+0', GAIN + '+1|r', '+0', GAIN + '+2|r']) and lua.eval('flags("unknown")') == 'nil nil nil nil nil', lua.eval('said()'))
check('... each tile marked as the added part only (its tooltip says so), dim, with no total', lua.eval('flags("added")') == 'true true true true true'
      and lua.eval('flags("eff")') == 'nil nil nil nil nil' and lua.eval('flags("pos")') == '3 0 1 0 2' and lua.eval('CARD.attrs[2].col') == '0.5 0.5 0.5')
lua.execute('FILL(CARD, "target", nil, { 3, 0, 1, 0, 2 }, {}, nil, { 2, 0, 0, 4, 0 })')
check('... their buffs go on the gear\'s part', lua.eval('said()') == ' '.join([GAIN + '+5|r', '+0', GAIN + '+1|r', GAIN + '+4|r', GAIN + '+2|r']), lua.eval('said()'))
lua.execute('FILL(CARD, "target", nil, nil, {}, nil, nil)')
check('... their gear not read at all: "?" still, nothing claimed', lua.eval('said()') == '? ? ? ? ?' and lua.eval('flags("added")') == 'nil nil nil nil nil')
lua.execute('FILL(CARD, "target", { 20, 21, 22, 23, 24 }, { 3, 0, 1, 0, 2 }, {}, nil, nil)')
check('... their own figures known (a class and race on file): totals, nothing marked', lua.eval('said()') == '23 21 23 23 26' and lua.eval('flags("added")') == 'nil nil nil nil nil')
lua.execute('FILL(CARD, "target", nil, { 3, 0, 1, 0, 2 }, {}, nil, nil) FILL(CARD, "none", nil, { 3, 0, 1, 0, 2 }, {}, nil, nil)')
check('the card filled for someone looked at and then for a character on file: "?" back, the mark gone',
      lua.eval('said()') == ' '.join(['?' + GAIN + '+3|r', '?', '?' + GAIN + '+1|r', '?', '?' + GAIN + '+2|r']) and lua.eval('flags("added")') == 'nil nil nil nil nil' and lua.eval('flags("unknown")') == 'true true true true true')
lua.execute('FILL(CARD, "target", nil, { 3, 0, 1, 0, 2 }, {}, nil, nil) LIVE = { 30, 31, 32, 33, 34 } FILL(CARD, "target", nil, nil, {}, nil, nil) LIVE = nil')
check('... and then for a unit the game tells: the mark gone', lua.eval('flags("added")') == 'nil nil nil nil nil')
check('the rule itself: looked at, gear adds something / nothing / was not read', lua.eval('(OA(nil, 3, nil, true))') == GAIN + '+3|r' and lua.eval('(OA(nil, 0, nil, true))') == '+0'
      and lua.eval('(OA(nil, nil, nil, true))') == '?' and lua.eval('(select(5, OA(nil, 0, nil, true)))') == 0 and lua.eval('(select(6, OA(nil, 0, nil, true)))') is True
      and lua.eval('(OA(20, 3, nil, true))') == '23')
check('the tooltip of such a tile says it is only the added part', 'if self.added then GameTooltip:AddLine("Only what their gear and buffs add. The game does not tell another player\'s own figure."' in CHAR)
check('the sheet\'s note says the same', 'note(rows, "Attributes: only what gear and buffs add")' in io.open(os.path.join(ADDON, 'Inspect.lua'), encoding='utf-8').read())
lua.execute('FILL(CARD, "none", nil, nil, {}, nil, nil)')
check('nothing on file and nothing worn: "?" all round, with no bonus and no penalty made up',
      lua.eval('said()') == '? ? ? ? ?' and lua.eval('flags("pos")') == 'nil nil nil nil nil' and lua.eval('flags("neg")') == 'nil nil nil nil nil',
      (lua.eval('said()'), lua.eval('flags("neg")')))
lua.execute('LIVE = { 30, 31, 32, 33, 34 } FILL(CARD, "target", nil, nil, {}, nil, nil) LIVE = nil')
check('a unit the game tells: its own reading, nothing marked', lua.eval('said()') == '32 33 34 35 36' and lua.eval('flags("unknown")') == 'nil nil nil nil nil')
check('... and its base is the figure less its bonus, not the game\'s first value', lua.eval('flags("base")') == '30 31 32 33 34', lua.eval('flags("base")'))
TIPLINE = 'if self.unknown then GameTooltip:AddLine("Not on file for this character yet. Play it once."'
check('both attribute tiles\' tooltips say why (the tiles and the graph\'s corners)', CHAR.count(TIPLINE) == 2, CHAR.count(TIPLINE))
# (0.1.920: the line for someone looked at follows it. 0.1.1040: the figure
# is on the top row with the name now, so both come right under that row.)
check('... each right under the top row, the name and its figure', all(CHAR[i:].split('\n')[1].strip().startswith('if self.added then GameTooltip:AddLine(')
      and CHAR[:i].rstrip().split('\n')[-1].strip().startswith('C.TipHead(GameTooltip, a[2], fmt(self.eff, "%d"),')
      and not CHAR[i:].split('\n')[2].strip().startswith('if self.eff ~= nil')
      for i in [CHAR.index(TIPLINE), CHAR.rindex(TIPLINE)]))
check('the graph\'s corner takes the mark from its tile', 'tile.index, tile.unknown = eff, pos, neg, src.unit, src.index, src.unknown' in CHAR)
check('... and the mark of someone looked at', 'tile.added = src.added\n' in CHAR)
check('your own sheet never keeps either mark', 'tile.unit, tile.index, tile.unknown, tile.added = unit or "player", i, nil, nil\n' in CHAR)

# a bank tab's tile (0.1.896): the game's question mark, or no picture on
# file, is our strongbox; a picture the player chose stays
check('no picture: none on file, the game\'s question mark by its number, and by its file however it is spelled',
      all(lua.eval('NOPIC(%s)' % v) is True for v in ('nil', '0', '134400', '"INTERFACE\\\\ICONS\\\\INV_MISC_QUESTIONMARK.BLP"',
                                                     '"Interface/Icons/INV_Misc_QuestionMark"')))
check('... a picture of the player\'s choosing is a picture', all(lua.eval('NOPIC(%s)' % v) is False for v in ('133633', '134401', '1', '"Interface/Icons/INV_Misc_Bag_08"')))
check('... and nothing else passes for none', all(not lua.eval('NOPIC(%s)' % v) for v in ('true', '{}', '""', '"question"')))
check('a tab with the game\'s question mark: our emblem, the picture put away', lua.eval('face({ tab = true }, 134400)') == 'true false true', lua.eval('face({ tab = true }, 134400)'))
check('a tab with no picture on file yet: our emblem too', lua.eval('face({ tab = true }, nil)') == 'true false true')
check('a tab with its own picture: the picture, no emblem', lua.eval('face({ tab = true }, 133633)') == 'false true false')
check('a bag is never dressed as a tab, with a picture or with none', lua.eval('face({ item = 4496 }, 133633)') == 'false true false'
      and lua.eval('face({ item = 0 }, nil)') == 'false true false')
check('an empty place: no emblem left from the tab shown before, its picture not touched', lua.eval('face(nil, nil)') == 'false untouched false'
      and lua.eval('face(nil, 134400)') == 'false untouched false')
check('a tile made without the emblem keeps its picture', lua.eval('face({ tab = true }, 134400, true)') == 'false true nil')
check('the tab tiles go through it: with what lies there', 't.icon:SetTexture(tex or BAG_ICON)\n                    C.TabFace(t, b, tex)' in CHAR)
check('... and with nothing there', 't.icon:Hide()\n                    C.TabFace(t, nil)' in CHAR)
check('the emblem is a file, made on every tile, small, in the middle, and put away at its making',
      os.path.isfile(os.path.join(ADDON, 'Media', 'micro_bank_tab.tga'))
      and 't.mark:SetTexture(MEDIA .. "micro_bank_tab.tga")\n        t.mark:SetSize(14, 14)\n        t.mark:SetPoint("CENTER")' in CHAR
      and 't.mark:Hide()\n        t.count = text(t, 9, true)' in CHAR)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
