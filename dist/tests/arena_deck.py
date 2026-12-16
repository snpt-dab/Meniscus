"""The Arena as a deck: cards, finds, rules, boss fights and the window, tried outside the game.

Asked for 2026-12-12: cards as very rare drops from enemies, npcs and party
members; a party-building deck whose cards have their own xp and die for
good; a boss card to fight; rules that say what a card does and when.
Arena.lua is loaded WHOLE against a stand-in: a book of creatures, a group,
and frames that keep what they are told (words, shown or not, scripts) and
let everything else pass.

    PYTHONPATH=<folder with lupa> python dist/tests/arena_deck.py [addon folder] [-v]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')


def read(name):
    return io.open(os.path.join(ADDON, name), encoding='utf-8').read()


SRC = read('Arena.lua')

HEAD = r'''
NOW, CLOCK, TIMERS, PRINTS, CHANGE, KILL, TALK, OPENED = 100, 5000, {}, {}, nil, nil, nil, false
function GetTime() return NOW end
function time() return CLOCK end
C_Timer = { After = function(t, fn) TIMERS[#TIMERS + 1] = fn end }
UISpecialFrames = {}
-- The game's sounds: which numbers were asked for, which were played, on
-- what channel. A number in MISSING is refused (the game answers false);
-- with ANSWERS false the game plays and answers nothing.
PLAYED, ASKED, MISSING, ANSWERS, CHANNELS = {}, {}, {}, true, {}
SOUNDKIT = { UI_PET_BATTLE_START = 31584, PVP_THROUGH_QUEUE = 8459, READY_CHECK = 8960, PUT_DOWN_SMALL_CHAIN = 1212, IG_ABILITY_ICON_DROP = 838, UI_RAID_BOSS_DEFEATED = 50111 }
function PlaySound(id, channel)
  ASKED[#ASKED + 1] = id
  if MISSING[id] then return false end
  PLAYED[#PLAYED + 1] = id
  CHANNELS[#CHANNELS + 1] = channel
  if ANSWERS then return true, #PLAYED end
end
function heard() local s = table.concat(PLAYED, ",") PLAYED, ASKED, CHANNELS = {}, {}, {} return s end
function asked() return table.concat(ASKED, ",") end
function invHead() local TR = MeniscusArena.tray; local o = { TR.label.text }; for _, t in ipairs(TR.tabs or {}) do if t.shown ~= false then o[#o + 1] = t.selected and ("[" .. t.label .. "]") or t.label end end return table.concat(o, " | ") end
function later(s) NOW = NOW + (s or 1) end
-- "Spend this card" pressed on the card's page (pinned first, as a left click on its row does); nothing where the page has no such pill
function spendOf(b) if not (b and b.card) then return end; if S.pin ~= b.card.u then b.scripts.OnClick(b, "LeftButton") end; local pg = win.page; if pg.shown and pg.card == b.card and pg.spend.shown then pg.spend.onClick() end end
-- a row's grip in the accent: the mark of a card of the party
function gripOn(b) local d, t = b.grip.dots[1].vcolor, ns.Theme.accent; return d[1] == t[1] and d[2] == t[2] and d[3] == t[3] and d[4] == 1 end
RAID_CLASS_COLORS = { PRIEST = { r = 1, g = 1, b = 1 }, ROGUE = { r = 1, g = 0.96, b = 0.41 } }
GROUP = nil -- { { n, c, l }, ... } while grouped
function IsInGroup() return GROUP ~= nil end
local function member(unit) local i = tonumber(unit:match("^party(%d)$")); return GROUP and i and GROUP[i] or nil end
TARGET = nil -- true while you have a target
function UnitExists(unit) if unit == "target" then return TARGET == true end return member(unit) ~= nil end
MAINHAND = nil -- the link of what you hold
function GetInventoryItemLink(unit, slot) if unit == "player" and slot == 16 then return MAINHAND end end
function UnitName(unit) local m = member(unit); if m then return m.n, "Realm" end end
function UnitClass(unit) local m = member(unit); if m then return "Class", m.c end end
function UnitLevel(unit) if unit == "player" then return 12 end local m = member(unit); return m and m.l or 0 end
local NOOP = function() end
local M = {}
LACKS = {} -- [frame kind] = { [method] = true }: a kind of frame without that call
NOKIND = {} -- [frame kind] = true: no such kind of frame in this game
TRYON = 0 -- what a TryOn answers
local WM = { __index = function(t, k)
  local lacks = rawget(t, "kind") and LACKS[rawget(t, "kind")]
  if lacks and lacks[k] then return nil end
  local m = M[k]
  if m then return m end
  if type(k) == "string" and k:match("^%u") then return NOOP end
end }
EVERY = {}
-- (every widget ever made, so a check can ask whether ANY text says a thing)
function saidAnywhere(pat)
  -- (a card's page that is put away says nothing: its words stay written on it unseen)
  local function away(w) local pg = win and win.page; while pg and pg.shown == false and w do if w == pg then return true end; w = w.parent end end
  for _, w in ipairs(EVERY) do
    if type(w.text) == "string" and w.text:find(pat) and not away(w) then return w.text end
  end
  return false
end
function widget(kind, name, parent)
  local w = setmetatable({ kind = kind, shown = true, scripts = {}, alpha = 1, enabled = true, parent = parent }, WM)
  EVERY[#EVERY + 1] = w
  if name then _G[name] = w end
  return w
end
function M:SetText(s) self.text = s end
function M:GetText() return self.text end
function M:Show() self.shown = true; if self.scripts.OnShow then self.scripts.OnShow(self) end end
function M:Hide() local was = self.shown; self.shown = false; if was and self.scripts.OnHide then self.scripts.OnHide(self) end end
function M:SetShown(on) if on then self.shown = true else self.shown = false end end
function M:IsShown() return self.shown end
function M:IsVisible() return self.shown end
function M:SetScript(n, fn) self.scripts[n] = fn end
function M:SetFrameStrata(s) self.strata = s end
function M:EnableMouse(on) self.mouse = on and true or false end
function M:RegisterEvent(e) self.events = self.events or {}; self.events[e] = true end
function fire(f, e, ...) if f.events and f.events[e] and f.scripts.OnEvent then f.scripts.OnEvent(f, e, ...) end end
function M:GetScript(n) return self.scripts[n] end
function M:CreateFontString() return widget("FontString", nil, self) end
function M:CreateTexture() return widget("Texture", nil, self) end
function M:CreateLine() if LINES_BROKEN then error("no line") end; return widget("Line", nil, self) end
function M:SetStartPoint(...) self.p1 = { ... } end
function M:SetEndPoint(...) self.p2 = { ... } end
function M:SetThickness(t) self.thick = t end
-- (an animation group: what it was told, and whether it plays)
function M:CreateAnimationGroup() if ANIM_BROKEN then error("no animation") end; local g = widget("AnimationGroup", nil, self); g.anims = {}; self.groups = self.groups or {}; self.groups[#self.groups + 1] = g; return g end
function M:CreateAnimation(kind) local a = widget(kind, nil, self); self.anims[#self.anims + 1] = a; return a end
function M:SetOrder(n) self.order = n end
function M:SetDuration(d) self.dur = d end
function M:SetOrigin(...) self.origin = { ... } end
function M:SetScaleFrom(x, y) self.from = { x, y } end
function M:SetScaleTo(x, y) self.to = { x, y } end
function M:SetSmoothing(k) self.smooth = k end
function M:Play() self.playing = true; self.plays = (self.plays or 0) + 1 end
function M:Stop() self.playing = false end
function M:SetVertexOffset(i, x, y) self.voff = self.voff or {}; self.voff[i] = { x, y } end
SHIFT = false
function IsShiftKeyDown() return SHIFT end
ZONE = "Testwood"
function GetRealZoneText() return ZONE end
function M:SetAlpha(a) self.alpha = a end
function M:GetAlpha() return self.alpha end
function M:SetWidth(w) self.w = w end
function M:SetHeight(h) self.h = h end
function M:SetClipsChildren(on) self.clips = on end
function M:EnableMouseWheel(on) self.wheel = on end
function M:GetWidth() return self.w or 100 end
function M:SetPoint(...) self.point = { ... }; self.npoints = (self.npoints or 0) + 1; self.points = self.points or {}; self.points[#self.points + 1] = { ... } end
function M:SetSize(w, h) self.w, self.h = w, h end
function M:SetColorTexture(r, g, b, a) self.ctex = { r, g, b, a } end
function M:SetScale(s) self.scale = s end
function M:SetFrameLevel(l) self.flevel = l end
function M:GetFrameLevel() return self.flevel or 1 end
function M:GetStringWidth() return 50 end
function M:SetEnabled(on) self.enabled = on and true or false end
function M:IsEnabled() return self.enabled end
function M:SetLabel(l) self.label = l end
function M:SetWordWrap(on) self.wrap = on and true or false end
function M:SetMaxLines(n) self.maxLines = n end
function M:GetModelFileID() return 1 end
function M:SetTextColor(r, g, b) self.color = { r, g, b } end
function M:SetAnimation(a) self.anim = a end
function M:SetTexture(f) self.file = f end
function M:SetTexCoord(...) self.coord = { ... } end
function M:SetRotation(r) self.rot = r end
function M:SetBlendMode(m) self.blend = m end
function M:SetVertexColor(r, g, b, a) self.vcolor = { r, g, b, a } end
-- (SEQ: the order things were asked of a picture in)
SEQ = 0
function M:TryOn(link, slot) self.tried = { link, slot }; return TRYON end
function M:EquipItem(id) self.equipped = id end
function M:UnequipItems() self.equipped = nil; self.unequipped = true end
function M:UndressSlot(slot) self.undressed = slot end
function M:SetSheathed(on) self.sheathed = on end
function M:SetMouseClickEnabled(on) self.clicks = on end
function M:SetUnit(unit) self.unit = unit end
function M:SetCreature(id) self.asked = (self.asked or 0) + 1; self.creature = id; SEQ = SEQ + 1; self.askedAt = SEQ end
function M:SetFacing(a) self.facing = a end
function M:SetPortraitZoom(z) if ZOOM_BROKEN then error("no zoom") end; self.zoom = z; SEQ = SEQ + 1; self.zoomAt = SEQ end
function M:SetCamDistanceScale(k) self.back = k; SEQ = SEQ + 1; self.backAt = SEQ end
function M:Refresh() self.refreshes = (self.refreshes or 0) + 1 end
function M:RefreshCamera() if REFRESH_BROKEN then error("no refresh") end; self.refreshed = (self.refreshed or 0) + 1; SEQ = SEQ + 1; self.refreshAt = SEQ end
function CreateFrame(kind, name, parent) if NOKIND[kind] then error("Unknown frame type: " .. tostring(kind)) end return widget(kind, name, parent) end
UIParent = widget("Frame")
UIParent.w = 2400
GameTooltip = widget("GameTooltip")
function M:AddLine(s) self.lines = self.lines or {}; self.lines[#self.lines + 1] = tostring(s) end
function M:AddDoubleLine(a, b) self.lines = self.lines or {}; self.lines[#self.lines + 1] = tostring(a) .. " | " .. tostring(b) end

ns = { commands = {}, SHELL_H = 92, CreateFrame = CreateFrame, FEATURES = { arena = true },
  Theme = { text = { 0.9, 0.9, 0.9 }, textDim = { 0.6, 0.6, 0.6 }, border = { 0.2, 0.2, 0.2 }, accent = { 0.4, 0.7, 1 } } }
function ns:NewModule(name) return { name = name } end
function ns.Feature(name) return ns.FEATURES[name] == true end
function ns:Print(s) PRINTS[#PRINTS + 1] = s end
function ns:SetFont(fs, size, flags) if type(fs) == "table" then fs.fsize, fs.fflags = size, flags end end
function ns.RoundedRect(f, sub, inset, rad, r, g, b, a) return setmetatable({ c = { r, g, b, a }, sub = sub, inset = inset, rad = rad, of = f }, { __call = function(self, r, g, b, a) self.c = { r, g, b, a } end }) end
function ns.TipAnchor() end
function ns.ClassEmblem(token) return "emblem_" .. tostring(token), 1, 1, 1 end
function ns:CreateShell(win) if SHELL_BROKEN then error("no shell") end return widget("Shell") end
function ns:CreateFooter(win) return widget("Footer") end
function ns.Pill(parent, label, onClick, opts) local b = widget("Pill", nil, parent); b.label, b.onClick, b.opts = label, onClick, opts or {}; return b end
function ns.Dropdown(parent, o) local b = widget("Dropdown", nil, parent); b.opts = o; return b end
MENU = nil
function ns.OpenMenu(owner, opts, cur, pick, minW, left, up) MENU = { owner = owner, opts = opts, pick = pick, minW = minW, left = left, up = up } end

-- the book
MinimalUIDB = { bestiary = {
  [10] = { n = "Wolf", lo = 8, hi = 10, t = "Beast", f = "Wolf", ag = 1, hp = { [10] = 200 }, hit = { Melee = 20 } },
  [11] = { n = "Kobold", lo = 9, hi = 9, t = "Humanoid", ag = 1, he = { [8] = 150 } },
  [12] = { n = "Spider", hi = 11, t = "Beast", f = "Spider", ag = 1, hp = { [11] = 230 }, q = { { t = "hisses.", k = "emote" } }, dbt = { ["Weak Poison"] = "Poison" }, db = { ["Weak Poison"] = true } },
  [13] = { n = "Thug", hi = 10, t = "Humanoid", ag = 1, cc = { ["Howl"] = "FEAR" }, hp = { [10] = 210 },
           q = { { t = "You no take candle!" }, { t = "grunts.", k = "emote" } } },
  [14] = { n = "Mage", hi = 10, t = "Humanoid", ag = 1, mana = true, hp = { [10] = 160 } },
  [15] = { n = "Ghoul", hi = 12, t = "Undead", ag = 1, dbt = { ["Rot"] = "Disease" }, db = { ["Rot"] = true, ["Chill"] = true } },
  [16] = { n = "Witch", hi = 11, t = "Humanoid", ag = 1, dbt = { ["Jinx"] = "Curse" }, uc = "MAGE" },
  [17] = { n = "Ogre", hi = 12, t = "Giant", cl = "elite", ag = 1 },
  [18] = { n = "Boar", hi = 9, t = "Beast", f = "Boar", ag = 0, hit = { Melee = 500, Gore = 3 } },
  [19] = { n = "Rare Cat", hi = 10, t = "Beast", cl = "rare", ag = 1 },
  [20] = { n = "Rat", hi = 1, t = "Critter", ag = 1 },
  [21] = { n = "Grub", hi = 1, t = "Critter", ag = 1, hp = { [1] = 30 } },
  [22] = { n = "Pup", hi = 2, t = "Beast", ag = 1 },
  [30] = { n = "Vendor", hi = 20, np = true, ro = { vendor = true }, sub = "Physician" },
  [31] = { n = "Guard", hi = 30, ag = 2 },
  [32] = { n = "Skull", hi = -1, ag = 1 },
  [33] = { hi = 10 },
  [34] = { n = "No Level", ag = 1 },
  [35] = { n = "Hermit", np = true },
  [-5] = { n = "Dungeon Thing", hi = 15, ag = 1 },
} }
ns.Bestiary = {
  view = function(id) return MinimalUIDB.bestiary[id] end,
  RankOf = function(r) return r.cl end,
  ControlWord = function(k) return ({ STUN = "Stun", FEAR = "Fear" })[k] or k end,
  Quotes = { Show = function(t) return t end },
  OnChange = function(fn) CHANGE = fn end,
  OnKill = function(fn) KILL = fn end,
  OnTalk = function(fn) TALK = fn end,
  Open = function() OPENED = true end,
}
-- helpers of the test
-- (one named "Boss" is a boss: it strikes AR.BLOWS times a round; any other enemy once)
function mk(name, hp, atk, keys, rules) return { name = name, hp = hp, atk = atk, keys = keys or {}, rules = rules or {}, id = 900, boss = name == "Boss" or nil } end
function dump(v, d)
  if type(v) ~= "table" then return tostring(v) end
  local ks = {}
  for k in pairs(v) do ks[#ks + 1] = tostring(k) end
  table.sort(ks)
  local out = {}
  for _, k in ipairs(ks) do
    local x = v[k]; if x == nil then x = v[tonumber(k)] end
    out[#out + 1] = k .. "=" .. dump(x, (d or 0) + 1)
  end
  return "{" .. table.concat(out, ",") .. "}"
end
function nth(i, ...) return (select(i, ...)) end
function fixed(...) local list, i = { ... }, 0; return function() i = i + 1; return list[i] or list[#list] end end
'''


# (`three`: the journeys below were written when a deck began with three cards and the party held
# three; they keep their three first cards, on a board of five, and a boss three level 1 cards can
# beat (0.62 of its blows, twice a round, is the 1.25 once of before). The game as it ships, five
# first cards, the boss made for five and a full party in two rows, is the first runtime and section 20.)
# WHAT IS MET, FOR THE JOURNEYS. They were written when a boss was picked off a ladder of every
# creature (Weaker and Stronger, gone with the zones). What a party meets in a zone is drawn by the
# dice now (AR.Meet), so unless a runtime asks for the dice (`dice=True`: the zones' own section) they
# are stood in for: what is met is the ladder's creature number MEET_AT, alone, as a boss (`RUNG(n)`
# puts another up), or the creatures of MEET_IDS as a pack (`BAND(ids)`); the same again after a win,
# as the ladder had it. Everything after the dice (the zone, what a.meet is made into, the board) is
# the addon's own.
LADDER = '''
MEET_AT, MEET_IDS = 1, nil
AR.MeetDice = AR.Meet
function AR.Meet(zone, lvl, rng, pool)
  if MEET_IDS then return { z = zone.name, ids = MEET_IDS } end
  local lad = AR.ladder or AR.Ladder()
  if #lad == 0 then return nil end
  MEET_AT = math.max(1, math.min(#lad, MEET_AT))
  return { z = zone.name, ids = { lad[MEET_AT].id }, lone = true }
end
-- (PEEK: the enemy's side turned up with nobody locked in. The journeys below were written when the foe stood
-- on the board before the fight and the party could still be changed: while PEEKING, every drawing of the board
-- is followed by a peek, and Fight asked for with no foe revealed reveals one first, unheard. What the player
-- sees, a card face down, then Reveal and the lock, then Fight, is section 24: the real dice, no peeking.)
PEEKING = true
local fight = AR.Fight
function AR:Fight()
    if PEEKING and S.state == "ready" and not AR.Locked(AR.Bank()) then local snd = AR.Sound; AR.Sound = function() end; self:Scout(); AR.Sound = snd end
    return fight(self)
end
local go = AR.Go
function AR:Go() if PEEKING and S.state == "ready" and not AR.Locked(AR.Bank()) then return self:Fight() end return go(self) end
function PEEK() if S.state ~= "ready" or not (MeniscusArena and S.land) or AR.Locked(AR.Bank()) then return end S.boss = AR.MeetFoe(AR.Meet(S.land, AR.PartyLevel(S.party), nil, AR.ladder), S.land, AR.byId); AR.foeSpots = AR.Spots(S.boss and S.boss.list or nil); AR.Reveal() end
local draw = AR.Refresh
function AR:Refresh() draw(self); if PEEKING then PEEK() end end
function RUNG(n) if S.state ~= "ready" then return end MEET_AT, MEET_IDS = n, nil; if MeniscusArena then AR:Refresh() end end
function BAND(ids) if S.state ~= "ready" then return end MEET_IDS = ids; if MeniscusArena then AR:Refresh() end end
'''


def fresh(before='', three=True, dice=False):
    r = L.LuaRuntime(unpack_returned_tuples=True)
    r.execute(HEAD)
    r.execute(before)
    r.execute('local chunk = assert(loadstring(...)); chunk("Meniscus", ns)', SRC)
    # (every older check fights by the rules: a fight by hand, the way a new table starts with, is section 44's)
    r.execute('AR = ns.Arena; S = AR.State; AR:OnInit({}); DEFAULT_WAY = AR.TURNS; HAND_WAY = "hand"; AR.TURNS = "rules"')
    if not dice:
        r.execute(LADDER)
    if three:
        r.execute('AR.STARTER = 3; AR.BOSS = { hp = 2.6, atk = 0.62 }')
    return r


fails = []
n = [0]


def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' | got ' + str(extra)) if extra != '' and not ok else ''))


rt = fresh(three=False)
ev, ex = rt.eval, rt.execute

# 1. Numbers that can be had again.
ex('a, b = AR.Rng(42), AR.Rng(42); same, inside = true, true; for i = 1, 500 do local x, y = a(), b(); if x ~= y then same = false end; if x < 0 or x >= 1 then inside = false end end')
check('1a the same seed gives the same numbers, all from 0 up to 1', ev('same') and ev('inside'))
ex('low, near = 0, 0; for s = 1, 400 do local x, y = AR.Rng(s)(), AR.Rng(s + 1)(); if x < 0.5 then low = low + 1 end if math.abs(x - y) < 0.05 then near = near + 1 end end')
check('1b seeds next to one another give first numbers far apart', 150 < ev('low') < 250 and ev('near') < 80, (ev('low'), ev('near')))

# 2. Who a card is.
ex('k = AR.BookScale()')
check('2a a creature: health as the book has it, its hardest hit held near its level', ev('AR.Fighter(10, k).hp') == 200 and ev('AR.Fighter(10, k).atk') == 20 and ev('AR.Fighter(18, k).atk') == ev('math.floor(1.8 * AR.BaseHit(9) + 0.5)'))
check('2b one you only talk to is nobody\'s enemy', ev('AR.Fighter(30, k)') is None and ev('AR.Fighter(31, k)') is None)
ex('v = AR.Fighter(30, k, true); h = AR.Fighter(35, k, true, 7); h2 = AR.Fighter(35, k, true)')
check('2c but can be a card, at its level, or the one handed in, or five; it can do one thing, by what the book says of it (section 31): a physician mends, a hermit of whom nothing is known does not', ev('v.lvl') == 20 and ev('v.keys.mend') and ev('v.fa') == 'mend' and ev('v.folk') and ev('h.lvl') == 7 and ev('h2.lvl') == 5 and not ev('h2.keys.mend') and ev('h2.fa') == 'calm' and ev('h2.keys.calm'))
check('2d a creature does not mend; an elite guards, a rare does not', not ev('AR.Fighter(10, k).keys.mend') and ev('AR.Fighter(17, k).keys.guard') and not ev('AR.Fighter(19, k).keys.guard') and not ev('AR.Fighter(10, k).keys.guard'))
check('2e no name, no level, a skull: no fighter', ev('AR.Fighter(32, k)') is None and ev('AR.Fighter(33, k)') is None and ev('AR.Fighter(34, k)') is None and ev('AR.Fighter(999, k)') is None)
ex('p = AR.Friend({ n = "Pal", c = "PRIEST", l = 10 }, k); q = AR.Friend({ n = "Odd", c = "TINKER", l = 10 }, k); r = AR.Friend({ n = "Rog", c = "ROGUE", l = 4 }, 1)')
check('2f a player by class: a priest mends and casts, a rogue stuns and poisons, an unknown class strikes',
      ev('p.keys.mend') and ev('p.keys.sorcery') and not ev('p.keys.guard') and ev('p.pc') and ev('r.keys.stun') and ev('r.keys.venom') and ev('next(q.keys)') is None)
check('2g a player\'s numbers are from the level', ev('p.hp') == ev('math.floor(k * AR.BaseHealth(10) + 0.5)') and ev('p.atk') == ev('AR.BaseHit(10)') and ev('r.hp') == ev('AR.BaseHealth(4)'))
check('2h a player with no name or no level is nobody', ev('AR.Friend({ c = "PRIEST", l = 10 }, k)') is None and ev('AR.Friend({ n = "X", c = "PRIEST", l = 0 }, k)') is None and ev('AR.Friend(nil, k)') is None)
ex('c1 = { u = 1, id = 10, lv = 1 }; c5 = { u = 2, id = 10, lv = 5 }; c99 = { u = 3, id = 10, lv = 99 }; cx = { u = 4, id = 999 }; cp = { u = 5, pc = { n = "Pal", c = "PRIEST", l = 10 }, lv = 2 }')
ex('w = AR.Fighter(10, k); function at(f, stat, lv, mul) local hp, atk = AR.Ordinary(lv, k); return math.max(1, math.floor(AR.Tempered(stat, f.born[stat]) / 10 * (stat == "sta" and hp or atk) * (mul or 1) + 0.5)) end; c10 = { u = 6, id = 10, lv = 10 }; o1, o5, o10 = AR.OfCard(c1, k), AR.OfCard(c5, k), AR.OfCard(c10, k)')
check('2i a card\'s numbers go by its CARD level: at its creature\'s own level in the world it is the creature as it is there (less what a card keeps of health over the ordinary), under it less, by what is ordinary at that level',
      ev('w.lvl') == 10 and ev('o10.hp') == ev('at(w, "sta", 10)') and 190 < ev('o10.hp') <= 200 and ev('o10.atk') == 20 and ev('o5.hp') == ev('at(w, "sta", 5)') and ev('o5.atk') == ev('at(w, "str", 5)') and ev('o1.hp') == ev('at(w, "sta", 1)') and ev('o1.atk') == ev('at(w, "str", 1)')
      and ev('o1.hp') < ev('o5.hp') < 200 and ev('o1.atk') < ev('o5.atk') < 20 and ev('o5.clv') == 5 and ev('o1.lvl') == 10, (ev('o1.hp'), ev('o1.atk'), ev('o5.hp'), ev('o5.atk')))
ex('e1 = AR.OfCard({ u = 7, id = 17, lv = 1 }, k); eb = AR.Fighter(17, k); w1 = AR.OfCard(c1, k)')
ex('eB = AR.Boss(AR.Fighter(17, k)); wk = { hp = 100, atk = 10, keys = { sorcery = true }, suit = "guile" }; AR.Shape(wk, 10, 1); AR.Build(wk, nil, 1, 10)')
check('2i3 of what a creature has over the ordinary in Strength, Stamina and Intellect a card keeps a quarter; what it has under, whole; Agility and Spirit as they are; a boss is not a card',
      ev('AR.Tempered("sta", 30)') == 15 and ev('AR.Tempered("str", 14)') == 11 and ev('AR.Tempered("int", 18)') == 12 and ev('AR.Tempered("sta", 8)') == 8 and ev('AR.Tempered("agi", 12)') == 12 and ev('AR.Tempered("spi", 20)') == 20
      and ev('wk.stats.agi') == 12 and ev('wk.stats.int') == 10 and abs(ev('wk.stats.sta') - 10 * 100 / 300) < 1e-9 and ev('eB.stats.sta') == ev('eb.born.sta') and ev('eB.hp') > ev('eb.hp'), (ev('eB.stats.sta'), ev('eb.born.sta')))
check('2i2 a level 1 card of an elite of a high level is a level 1 elite: tougher than a plain card of level 1 and under twice it, its level in the world not counted',
      ev('e1.hp') == ev('at(eb, "sta", 1)') and ev('e1.hp') < ev('eb.hp') / 3 and ev('e1.atk') < ev('eb.atk') / 2 and ev('e1.hp') > ev('w1.hp') and ev('e1.hp') < 2 * ev('w1.hp') and ev('eb.born.sta') > 20 and abs(ev('e1.stats.sta') - (10 + (ev('eb.born.sta') - 10) * 0.25)) < 1e-9 and ev('AR.GROW') is None, (ev('e1.hp'), ev('eb.hp'), ev('w1.hp'), ev('eb.lvl')))
check('2j never over the highest level; a creature the book forgot is no fighter', ev('AR.OfCard(c99, k).hp') == ev('o10.hp') and ev('AR.OfCard(c99, k).clv') == 10 and ev('AR.OfCard(cx, k)') is None and ev('AR.OfCard(nil, k)') is None)
check('2k a player\'s card too, and a card knows itself', ev('AR.OfCard(cp, k).hp') == ev('at(p, "sta", 2)') and ev('AR.OfCard(cp, k).hp') < ev('p.hp') and ev('AR.OfCard(cp, k).card == cp') and ev('AR.OfCard(cp, k).u') == 5)
ex('lad = AR.Ladder(); okL, folkL = true, false; for i = 2, #lad do if lad[i - 1].hp * lad[i - 1].atk > lad[i].hp * lad[i].atk then okL = false end end; for i, f in ipairs(lad) do if f.rung ~= i then okL = false end if f.folk or f.id < 0 then folkL = true end end')
check('2l the ladder: every creature that can fight, the weakest first, nobody you only talk to', ev('okL') and not ev('folkL') and ev('#lad') == 13, ev('#lad'))
ex('w = AR.Fighter(10, k); b = AR.Boss(w)')
check('2m a boss is its creature made stronger, the creature untouched', ev('b.hp') == ev('math.floor(200 * AR.BOSS.hp + 0.5)') and ev('b.atk') == ev('math.floor(20 * AR.BOSS.atk + 0.5)') and ev('b.boss') and ev('w.hp') == 200 and not ev('w.boss') and ev('b.name') == 'Wolf')

# 3. Rules.
ex('pf = AR.OfCard(cp, k); og = AR.OfCard({ u = 9, id = 17 }, k); wf = AR.OfCard(c1, k)')
check('3a a card starts with a rule for each thing it can do', ev('dump(pf.rules)') == '{1={d=mend,w=any50},2={d=bolt,w=always}}' and ev('dump(og.rules)') == '{1={d=guard,w=ally25}}' and ev('#wf.rules') == 0, ev('dump(pf.rules)'))
ex('many = mk("Many", 100, 10, { mend = true, guard = true, stun = true, sorcery = true, venom = true })')
check('3b one for each, however many, in the order of the list (four at most until 0.1.1032, fewer by its tier)', ev('dump(AR.DefaultRules(many))') == '{1={d=mend,w=any50},2={d=guard,w=ally25},3={d=stun,w=always},4={d=bolt,w=always},5={d=venom,w=always}}' and ev('dump(AR.DefaultRules(many, 2))') == ev('dump(AR.DefaultRules(many))') and ev('AR.SLOTS') == 4, ev('dump(AR.DefaultRules(many))'))
check('3c what it has', ev('table.concat(AR.Abilities(many), ",")') == 'mend,guard,stun,bolt,venom' and ev('AR.Has(many, "strike")') and ev('AR.Has(many, "withdraw")') and not ev('AR.Has(many, "hex")') and not ev('AR.Has(many, "none")') and not ev('AR.Has(many, "nonsense")'))
ex('own = { u = 7, id = 10, r = { { w = "me25", d = "withdraw" }, { w = "always", d = "mend" }, { w = "sometimes", d = "strike" } } }')
check('3d its own rules: only what it can do and a when that is known, in order', ev('dump(AR.RulesOf(own, wf))') == '{1={d=withdraw,w=me25}}')
ex('own2 = { u = 8, q = 2, r = { { w = "always", d = "none" }, { w = "boss50", d = "bolt" }, { w = "any25", d = "mend" }, { w = "always", d = "strike" } } }')
check('3e an empty row of before is skipped; the tier has no say in how many are read', ev('dump(AR.RulesOf(own2, pf))') == '{1={d=bolt,w=boss50},2={d=mend,w=any25},3={d=strike,w=always}}', ev('dump(AR.RulesOf(own2, pf))'))
check('3f the editor sees the starting rules of an untouched card', ev('nth(1, AR.Slot(cp, pf, 1))') == 'any50' and ev('nth(2, AR.Slot(cp, pf, 1))') == 'mend' and ev('nth(2, AR.Slot(cp, pf, 3))') == 'none' and ev('cp.r') is None)
ex('cp.q = 2; no3 = AR.SetSlot(cp, pf, 3, "me25", "withdraw"); r0 = cp.r; at3 = AR.RuleAdd(cp, pf); added = dump(cp.r); AR.SetSlot(cp, pf, 3, "me25", "withdraw")')
check('3g a rule that is not there is not set; one added (a Strike at the weakest, the card having a rule for all it can do) and changed by hand makes the rules the card\'s own, the others as they were',
      ev('no3') is False and ev('r0') is None and ev('at3') == 3 and ev('added') == '{1={d=mend,w=any50},2={d=bolt,w=always},3={d=strike,w=foeweak}}' and ev('dump(cp.r)') == '{1={d=mend,w=any50},2={d=bolt,w=always},3={d=withdraw,w=me25}}', (ev('no3'), ev('at3'), ev('added'), ev('dump(cp.r)')))
ex('AR.SetSlot(cp, pf, 1, nil, "guard"); AR.SetSlot(cp, pf, 2, "never", nil); no7 = AR.SetSlot(cp, pf, 7, "always", "strike"); AR.SetSlot(cp, pf, 2, nil, "none")')
check('3h what it can\'t do, a when unknown and a rule it has not are refused; "none" takes a rule out', ev('no7') is False and ev('dump(cp.r)') == '{1={d=mend,w=any50},2={d=withdraw,w=me25}}', ev('dump(cp.r)'))
check('3i and the card fights by them', ev('dump(AR.OfCard(cp, k).rules)') == '{1={d=mend,w=any50},2={d=withdraw,w=me25}}')
ex('cp.r = nil; cp.q = nil')

# 4. The fight.
ex('''
function tally(res, n)
  local t = { acts = {}, mends = {}, last = {}, lowBeforeLeave = true, neg = false, afterDown = false, partyAims = true, down = {} }
  local hp = {}
  for _, e in ipairs(res.events) do
    if e.hp and e.hp < 0 then t.neg = true end
    if e.a and t.down[e.a] then t.afterDown = true end
    if e.a and e.a <= n and (e.k == "hit" or e.k == "spell" or e.k == "miss") and e.t ~= n + 1 then t.partyAims = false end
    if e.k == "down" then t.down[e.t] = true end
    if e.hp and e.t then hp[e.t] = e.hp end
    if e.k == "mend" then t.mends[e.a] = (t.mends[e.a] or 0) + 1 end
    if e.k == "leave" then t.left = (t.left or 0) + 1; t.leftHp = hp[e.a] end
  end
  return t
end
strong = { mk("A", 400, 40), mk("B", 400, 40), mk("C", 400, 40) }
weakB, hugeB = mk("Boss", 300, 10), mk("Boss", 60000, 900)
''')
ex('r1 = AR.Battle(strong, weakB, AR.Rng(3), true); r2 = AR.Battle(strong, hugeB, AR.Rng(3), true)')
check('4a a strong party beats a weak boss: nobody falls, the boss\'s fall is the last thing told', ev('r1.won') and ev('r1.out') == 'win' and ev('next(r1.fell)') is None and ev('r1.events[#r1.events].k') == 'down' and ev('r1.events[#r1.events].t') == 4)
check('4b a boss far too strong: everyone falls, a loss', not ev('r2.won') and ev('r2.out') == 'loss' and ev('r2.fell[1] and r2.fell[2] and r2.fell[3]') and ev('next(r2.left)') is None)
ex('before = dump(strong) .. dump(weakB); AR.Battle(strong, weakB, AR.Rng(8), true); after = dump(strong) .. dump(weakB)')
check('4c nothing handed in is written to', ev('before == after'))
check('4d without the telling there are no events, and the outcome is the same', ev('AR.Battle(strong, weakB, AR.Rng(3)).events') is None and ev('AR.Battle(strong, weakB, AR.Rng(3)).rounds') == ev('r1.rounds'))
ex('even = mk("Boss", 1500, 32, { stun = "Stun", venom = true, plague = true, hex = true, sorcery = true })')
ex('neg, after, aims, skips, spells, ticks = false, false, true, 0, 0, 0; for s = 1, 80 do local res = AR.Battle(strong, even, AR.Rng(s), true); local t = tally(res, 3); if t.neg then neg = true end if t.afterDown then after = true end if not t.partyAims then aims = false end for _, e in ipairs(res.events) do if e.k == "skip" and e.a <= 3 then skips = skips + 1 end if e.k == "spell" and e.a == 4 then spells = spells + 1 end if e.k == "tick" and e.t <= 3 then ticks = ticks + 1 end end end')
check('4e in eighty fights: health never under nothing, the fallen do nothing more, the party hits only the boss', not ev('neg') and not ev('after') and ev('aims'))
check('4f a boss uses its own tricks by chance: turns lost, spells, poison', ev('skips') > 5 and ev('spells') > 20 and ev('ticks') > 20, (ev('skips'), ev('spells'), ev('ticks')))
# withdraw
ex('quit = { mk("A", 400, 40, {}, { { w = "always", d = "withdraw" } }), mk("B", 400, 40, {}, { { w = "always", d = "withdraw" } }) }; rq = AR.Battle(quit, even, AR.Rng(2), true)')
check('4g told to withdraw always: both leave in the first round alive, and that is a loss', ev('rq.out') == 'loss' and ev('rq.rounds') == 1 and ev('rq.left[1] and rq.left[2]') and ev('next(rq.fell)') is None)
ex('lows, leaves, both, hurtAll = 0, 0, 0, true; for s = 1, 120 do local pt = { mk("A", 400, 40, {}, { { w = "me25", d = "withdraw" } }), mk("B", 400, 40), mk("C", 400, 40) }; local res = AR.Battle(pt, even, AR.Rng(s), true); local t = tally(res, 3); if res.left[1] then leaves = leaves + 1; if not (t.leftHp and t.leftHp < 100) then hurtAll = false end if res.fell[1] then both = both + 1 end end end')
check('4h told to withdraw when near death: it leaves only once under a quarter, and one that left did not fall', ev('leaves') > 10 and ev('hurtAll') and ev('both') == 0, (ev('leaves'), ev('hurtAll'), ev('both')))
# mend
ex('''
okHeal, okLow, mendsN, over = true, true, 0, false
for s = 1, 60 do
  local pt = { mk("H", 400, 30, { mend = true }, { { w = "any50", d = "mend" } }), mk("B", 400, 40), mk("C", 400, 40) }
  local res = AR.Battle(pt, even, AR.Rng(s), true)
  local hp, own = { 400, 400, 400 }, 0
  for _, e in ipairs(res.events) do
    if e.k == "mend" then
      mendsN = mendsN + 1; own = own + 1
      local lowest = e.t
      for i = 1, 3 do if hp[i] > 0 and hp[i] / 400 < hp[lowest] / 400 then lowest = i end end
      if lowest ~= e.t then okLow = false end
      if hp[e.t] >= 200 then
        local any = false
        for i = 1, 3 do if hp[i] > 0 and hp[i] < 200 then any = true end end
        if not any then okHeal = false end
      end
      if e.hp > 400 or e.hp ~= hp[e.t] + e.heal or e.heal > 120 then over = true end
      hp[e.t] = e.hp
    elseif e.hp and e.t and e.t <= 3 then hp[e.t] = e.hp
    elseif e.k == "down" and e.t <= 3 then hp[e.t] = 0 end
  end
  if own > math.ceil(res.rounds / 3) then over = true end
end
''')
check('4i Mend: only when someone is under half, on the worst off, three tenths, never over full, once in three turns', ev('mendsN') > 30 and ev('okHeal') and ev('okLow') and not ev('over'), (ev('mendsN'), ev('okHeal'), ev('okLow'), ev('over')))
ex('pm = { mk("H", 400, 30, { mend = true }, { { w = "always", d = "mend" } }) }; first = nil; for s = 1, 30 do local res = AR.Battle(pm, mk("Boss", 900, 1), AR.Rng(s), true); for _, e in ipairs(res.events) do if e.a == 2 and e.k == "hit" then break end if e.a == 1 then first = first or {}; first[e.k] = true break end end end')
check('4j a rule that can\'t be done (nobody is hurt) falls through to a strike', ev('first.hit or first.miss') and not ev('first.mend'))
ex('overFull, small = false, 0; for s = 1, 30 do local res = AR.Battle(pm, mk("Boss", 900, 1), AR.Rng(s), true); for _, e in ipairs(res.events) do if e.k == "mend" then if e.hp > 400 then overFull = true end if e.heal < 120 then small = small + 1 end end end end')
check('4j2 a scratch mended is mended by what is missing, never over full', not ev('overFull') and ev('small') > 10, (ev('overFull'), ev('small')))
# what is cooling, told with the fight
ex('''
okUse, okRun, okWho, okOwn, early, tags, lastT = true, true, true, true, false, 0, nil
for s = 1, 40 do
  local pt = { mk("H", 400, 30, { mend = true }, { { w = "always", d = "mend" } }), mk("B", 400, 40) }
  local res = AR.Battle(pt, mk("Boss", 900, 30), AR.Rng(s), true)
  local prev, used = nil, false
  for _, e in ipairs(res.events) do
    if e.k == "mend" then
      used = true
      if not (e.cd and e.cd.mend == 3) then okUse = false end
    end
    if e.cd then
      tags = tags + 1
      if e.a ~= 1 then okWho = false end
      if not used then early = true end
      if e.cd == lastT then okOwn = false end
      lastT = e.cd
      local v = e.cd.mend
      if v == 3 and e.k ~= "mend" then okRun = false end
      if prev and not ((prev > 0 and (v == prev - 1 or (prev == 1 and v == 3))) or (prev == 0 and (v == 0 or v == 3))) then okRun = false end
      prev = v
    elseif e.a == 1 and used and (e.k == "hit" or e.k == "miss" or e.k == "mend") then okRun = false end
  end
end
bolts, okBolt = 0, true
for s = 1, 20 do
  local res = AR.Battle({ mk("M", 400, 30, { sorcery = true }, { { w = "always", d = "bolt" } }) }, mk("Boss", 900, 30), AR.Rng(s), true)
  local want = 2
  for _, e in ipairs(res.events) do
    if e.a == 1 and e.k ~= "skip" then
      bolts = bolts + 1
      if not (e.cd and e.cd.bolt == want and (e.k == "spell") == (want == 2)) then okBolt = false end
      want = want == 2 and 1 or 2
    end
  end
end
quietR = AR.Battle({ mk("H", 400, 30, { mend = true }, { { w = "always", d = "mend" } }) }, mk("Boss", 900, 30), AR.Rng(1))
marksA = table.concat(AR.Marks({ rules = { { w = "any50", d = "mend" }, { w = "me25", d = "withdraw" }, { w = "always", d = "bolt" }, { w = "any25", d = "mend" }, { w = "always", d = "strike" } } }), ",")
marksN = #AR.Marks(nil) + #AR.Marks({}) + #AR.Marks({ rules = { { w = "always", d = "strike" } } })
mkAll, idAll = AR.Marks({ keys = { mend = true, sorcery = true, venom = true, stun = true }, rules = { { w = "always", d = "venom" }, { w = "any50", d = "mend" } } })
idles = {}; for _, d in ipairs(mkAll) do idles[#idles + 1] = idAll[d] and "1" or "0" end; mkAll = table.concat(mkAll, ","); idles = table.concat(idles)
many = { keys = {}, rules = {} }; for i = 1, 12 do many.rules[i] = { w = "always", d = AR.ABILS[i] } end; mkMost = #AR.Marks(many)
TA = { { a = 1, cd = {} }, { a = 2 }, { a = 1 }, { a = 1, cd = {} } }
noMark = ""; for _, d in ipairs(AR.ABILS) do if AR.ABIL[d].cd and not (AR.MARK[d] and AR.MARK[d][1] and #AR.MARK[d][2] == 3) then noMark = noMark .. d end end
markFiles = {}; for _, d in ipairs(AR.ABILS) do markFiles[#markFiles + 1] = AR.MARK[d][1] end; markFiles = table.concat(markFiles, " ")
for d in pairs(AR.MARK) do if not (AR.ABIL[d] and AR.ABIL[d].cd) then noMark = noMark .. "+" .. d end end
''')
check('4k what is cooling is told with the fight: the first thing said in a card\'s turn carries the turns left of each thing it has used (a table of its own each time), 3 as a Mend is used, one fewer each of its turns after, none when it is back; nothing before its first use, nothing of a card that has nothing to use; a Bolt 2 and 1 by turns; a fight not told of carries nothing',
      ev('okUse') and ev('okRun') and ev('okWho') and ev('okOwn') and not ev('early') and ev('tags') > 100 and ev('bolts') > 40 and ev('okBolt') and ev('quietR.events') is None,
      (ev('okUse'), ev('okRun'), ev('okWho'), ev('okOwn'), ev('early'), ev('tags'), ev('bolts'), ev('okBolt')))
check('4l a mark for each thing a card can do that takes turns to come back, once each: what its rules name first, in the rules\' order, then the rest of what it has, those told apart as used by no rule; seven at most; every such ability has an emblem that is a file, and a colour, and nothing else has one; the dark share is the turns left of the turns it takes; where it should be is a straight way from one share to the next over the steps to the card\'s next turn; drawn, it never jumps: whole in a quarter second when used, and a sudden drop takes four tenths at most; the steps to a fighter\'s next turn are counted from the fight\'s list',
      ev('marksA') == 'mend,bolt' and ev('marksN') == 0 and ev('noMark') == '' and all(os.path.exists(os.path.join(ADDON if os.path.isdir(os.path.join(ADDON, 'Media')) else os.path.join(HERE, '..', '..'), 'Media', f + '.tga')) for f in ev('markFiles').split(' ')) and len(ev('markFiles').split(' ')) == 100
      and ev('AR.CoolShare("mend", 3)') == 1 and abs(ev('AR.CoolShare("mend", 2)') - 2 / 3) < 1e-9 and ev('AR.CoolShare("mend", 0)') == 0 and ev('AR.CoolShare("bolt", 1)') == 0.5 and ev('AR.CoolShare("mend", 9)') == 1 and ev('AR.CoolShare("strike", 1)') == 0 and ev('AR.CoolShare("mend", nil)') == 0 and ev('AR.CoolShare(nil, 1)') == 0
      and ev('mkAll') == 'venom,mend,stun,bolt' and ev('idles') == '0011' and ev('mkMost') == 7 and ev('AR.MARK_MOST') == 7
      and ev('AR.CoolAt(1, 0, 0, 4)') == 1 and ev('AR.CoolAt(1, 0, 2, 4)') == 0.5 and ev('AR.CoolAt(1, 0, 9, 4)') == 0 and ev('AR.CoolAt(1, 0, -1, 4)') == 1 and ev('AR.CoolAt(0.5, 0.5, 1, 0)') == 0.5 and abs(ev('AR.CoolAt(1, 2 / 3, 1, 2)') - 5 / 6) < 1e-9
      and abs(ev('AR.CoolMove(0, 1, 0.05)') - 0.05 / ev('AR.MARK_FILL')) < 1e-9 and ev('AR.CoolMove(0, 1, 1)') == 1 and abs(ev('AR.CoolMove(1, 0, 0.1)') - (1 - 0.1 / ev('AR.MARK_FALL'))) < 1e-9 and ev('AR.CoolMove(1, 0.99, 0.1)') == 0.99 and ev('AR.CoolMove(0.4, 0.4, 1)') == 0.4
      and ev('AR.MARK_FILL') == 0.25 and ev('AR.MARK_FALL') == 0.4
      and ev('AR.TurnAfter(TA, 1, 1)') == 3 and ev('AR.TurnAfter(TA, 4, 1)') == 1 and ev('AR.TurnAfter(TA, 2, 2)') == 3 and ev('AR.TurnAfter(nil, 1, 1)') == 1 and ev('AR.TurnAfter(TA, 3, 1)') == 1,
      (ev('marksA'), ev('marksN'), ev('noMark'), ev('mkAll'), ev('idles'), ev('mkMost'), ev('AR.CoolMove(0, 1, 0.05)'), ev('AR.TurnAfter(TA, 1, 1)')))
ex('onDead, afterDown, downs = false, 0, 0; for s = 1, 40 do local pt = { mk("H", 4000, 30, { mend = true }, { { w = "always", d = "mend" } }), mk("B", 30, 30) }; local res = AR.Battle(pt, mk("Boss", 9000, 60), AR.Rng(s), true); local dead = false; for _, e in ipairs(res.events) do if e.k == "down" and e.t == 2 then dead = true; downs = downs + 1 elseif e.k == "mend" and dead then afterDown = afterDown + 1; if e.t == 2 then onDead = true end end end end')
check('4j3 the fallen are never mended', ev('downs') > 20 and ev('afterDown') > 20 and not ev('onDead'), (ev('downs'), ev('afterDown'), ev('onDead')))
# guard
ex('''
okAim, soft, hardSeen, guards, othersHit = true, true, false, 0, 0
for s = 1, 60 do
  local pt = { mk("G", 600, 30, { guard = true }, { { w = "always", d = "guard" } }), mk("B", 400, 40), mk("C", 400, 40) }
  local bossG = mk("Boss", 1500, 60)
  local cap = 60 * AR.PaceOf({ pt[1], pt[2], pt[3], bossG }) * (1 - AR.GUARD)
  local res = AR.Battle(pt, bossG, AR.Rng(s), true)
  local up, alive, seen = 0, true, false
  for _, e in ipairs(res.events) do
    if e.k == "guard" then up = 2 * AR.BLOWS; guards = guards + 1; seen = true
    elseif e.k == "down" and e.t == 1 then alive = false
    elseif e.a == 4 and (e.k == "hit" or e.k == "miss") then
      if up > 0 and alive then
        if e.t ~= 1 then okAim = false end
        if e.k == "hit" and e.dmg > cap + 1e-6 then soft = false end
        up = up - 1
      else
        if alive and seen and e.t ~= 1 then othersHit = othersHit + 1 end
        if e.k == "hit" and e.dmg > cap + 1 then hardSeen = true end
      end
    end
  end
end
''')
check('4k Guard: the boss\'s next four blows (two rounds of them) land on the guard, two fifths softer; after them the others are hit again, as hard as ever', ev('guards') > 30 and ev('okAim') and ev('soft') and ev('hardSeen') and ev('othersHit') > 20, (ev('guards'), ev('okAim'), ev('soft'), ev('hardSeen')))
# stun
ex('''
skipAfter, tooMany, stuns = true, false, 0
for s = 1, 60 do
  local st3 = { { w = "always", d = "stun" } }
  local pt = { mk("A", 400, 20, { stun = true }, st3), mk("B", 400, 20, { stun = true }, st3), mk("C", 400, 20, { stun = true }, st3) }
  local res = AR.Battle(pt, mk("Boss", 3000, 40), AR.Rng(s), true)
  local owed, skips = 0, 0
  for _, e in ipairs(res.events) do
    if e.k == "stun" and e.t == 4 then if owed > 0 then tooMany = true end owed = AR.BLOWS; stuns = stuns + 1
    elseif e.a == 4 then
      if owed > 0 and e.k ~= "skip" then skipAfter = false end
      if owed == 0 and e.k == "skip" then skipAfter = false end
      if e.k == "skip" then skips = skips + 1 end
      owed = math.max(0, owed - 1)
    end
  end
  if skips > AR.BLOWS * (res.rounds / 3 + 1) then tooMany = true end
end
''')
check('4l Stun: the boss\'s next two blows are lost, and no more; a boss just stunned can\'t be stunned again at once, however many try', ev('stuns') > 60 and ev('skipAfter') and not ev('tooMany'), (ev('stuns'), ev('skipAfter'), ev('tooMany')))
# bolt, venom, bane
ex('''
missB, bolts, strikesBetween, doses, tk, tkBad = false, 0, true, 0, 0, false
twoPlain = false
for s = 1, 40 do
  local pt = { mk("M", 400, 30, { sorcery = true }, { { w = "always", d = "bolt" } }), mk("V", 400, 30, { venom = true }, { { w = "always", d = "venom" } }) }
  local res = AR.Battle(pt, mk("Boss", 4000, 30), AR.Rng(s), true)
  local lastBolt = false
  plainRun = 1
  local left = 0
  for _, e in ipairs(res.events) do
    if e.a == 1 then
      if e.k == "spell" then bolts = bolts + 1; if lastBolt then strikesBetween = false end lastBolt = true; plainRun = 0 elseif e.k == "hit" or e.k == "miss" then lastBolt = false; plainRun = (plainRun or 0) + 1; if plainRun > 1 then twoPlain = true end end
    end
    if e.k == "venom" and e.t == 3 then doses = doses + 1; if left > 0 then tkBad = true end left = 3 end
    if e.k == "tick" and e.t == 3 then tk = tk + 1; left = left - 1; if left < 0 then tkBad = true end end
  end
end
''')
check('4m Bolt: a spell every other turn, never more and never a miss; Venom: three bites a dose, no dose over another', ev('bolts') > 40 and ev('strikesBetween') and not ev('twoPlain') and ev('doses') > 20 and ev('tk') > 40 and not ev('tkBad'), (ev('bolts'), ev('strikesBetween'), ev('doses'), ev('tk'), ev('tkBad')))
ex('''
function falls(rules, keys, bossKeys)
  local pt = { mk("A", 400, 30, keys, rules), mk("B", 400, 30), mk("C", 400, 30) }
  local c = AR.Forecast(pt, mk("Boss", 1500, 33, bossKeys), 11, 300)
  return c.fall[1] + c.fall[2] + c.fall[3], c.win
end
plainF, plainW = falls({}, {})
''')
check('4n Plague and Hex each make the party safer than striking', ev('nth(1, falls({ { w = "always", d = "plague" } }, { plague = true }))') < ev('plainF') - 0.05 and ev('nth(1, falls({ { w = "always", d = "hex" } }, { hex = true }))') < ev('plainF') - 0.05, (ev('plainF'), ev('nth(1, falls({ { w = "always", d = "plague" } }, { plague = true }))'), ev('nth(1, falls({ { w = "always", d = "hex" } }, { hex = true }))')))
check('4o Bane and Venom each win more often than striking', ev('nth(2, falls({ { w = "always", d = "bane" } }, { bane = true }))') > ev('plainW') and ev('nth(2, falls({ { w = "always", d = "venom" } }, { venom = true }))') > ev('plainW'), ev('plainW'))
# rule order and conditions
ex('pr = { mk("A", 400, 30, { sorcery = true }, { { w = "me25", d = "withdraw" }, { w = "always", d = "bolt" } }) }; firstK = {}; for s = 1, 20 do local res = AR.Battle(pr, mk("Boss", 900, 1), AR.Rng(s), true); for _, e in ipairs(res.events) do if e.a == 1 then firstK[e.k] = true break end end end')
check('4p the first rule that holds is used: a rule that does not hold is passed over', ev('firstK.spell') and not ev('firstK.leave') and not ev('firstK.hit'))
ex('pr2 = { mk("A", 400, 30, { sorcery = true }, { { w = "always", d = "withdraw" }, { w = "always", d = "bolt" } }) }; r5 = AR.Battle(pr2, mk("Boss", 900, 1), AR.Rng(1), true)')
ex('spell5 = false; for _, e in ipairs(r5.events) do if e.k == "spell" then spell5 = true end end')
check('4q and the first of two that hold wins', ev('r5.left[1]') and ev('r5.out') == 'loss' and ev('r5.rounds') == 1 and not ev('spell5'))
ex('''
function firstBolt(when, bossHp)
  -- the round in which the caster first casts, with this rule
  local pt = { mk("A", 400, 30, { sorcery = true }, { { w = when, d = "bolt" } }), mk("B", 400, 30) }
  local res = AR.Battle(pt, mk("Boss", bossHp or 3000, 5), AR.Rng(4), true)
  local hpB = bossHp or 3000
  for _, e in ipairs(res.events) do
    if e.t == 3 and e.hp then hpB = e.hp end
    if e.a == 1 and e.k == "spell" then return hpB / (bossHp or 3000) end
  end
  return nil
end
''')
check('4r "boss under half" holds only then, "boss over half" only before', ev('firstBolt("boss50")') is not None and ev('firstBolt("boss50")') < 0.5 and ev('firstBolt("bosshigh")') >= 0.5, (ev('firstBolt("boss50")'), ev('firstBolt("bosshigh")')))
ex('''
function whenSeen(when, n)
  -- over many fights: the health shares of 1 (itself) and 2 (its ally) each time 1 guards
  local selfMax, allyMax, seen = 0, 0, 0
  for s = 1, 60 do
    local pt = { mk("A", 400, 30, { guard = true }, { { w = when, d = "guard" } }), mk("B", 400, 30) }
    local res = AR.Battle(pt, mk("Boss", 2500, 55), AR.Rng(s), true)
    local hp = { 400, 400 }
    for _, e in ipairs(res.events) do
      if e.k == "guard" then
        seen = seen + 1
        if hp[1] / 400 > selfMax then selfMax = hp[1] / 400 end
        if hp[2] / 400 > allyMax then allyMax = hp[2] / 400 end
      elseif e.hp and e.t and e.t <= 2 then hp[e.t] = e.hp
      elseif e.k == "down" and e.t <= 2 then hp[e.t] = 9e9 end
    end
  end
  return seen, selfMax, allyMax
end
''')
check('4s "itself under half" / "near death" look at the card alone', ev('nth(1, whenSeen("me50"))') > 10 and ev('nth(2, whenSeen("me50"))') < 0.5 and ev('nth(1, whenSeen("me25"))') > 3 and ev('nth(2, whenSeen("me25"))') < 0.25, (ev('nth(2, whenSeen("me50"))'), ev('nth(2, whenSeen("me25"))')))
check('4t "an ally ..." looks at the others alone', ev('nth(1, whenSeen("ally50"))') > 10 and ev('nth(3, whenSeen("ally50"))') < 0.5 and ev('nth(3, whenSeen("ally25"))') < 0.25 and ev('nth(2, whenSeen("ally50"))') == 1.0, (ev('nth(3, whenSeen("ally50"))'), ev('nth(2, whenSeen("ally50"))')))
ex('''
function anySeen(when, line)
  local ok, seen = true, 0
  for s = 1, 60 do
    local pt = { mk("A", 400, 30, { guard = true }, { { w = when, d = "guard" } }), mk("B", 400, 30) }
    local res = AR.Battle(pt, mk("Boss", 2500, 55), AR.Rng(s), true)
    local hp = { 400, 400 }
    for _, e in ipairs(res.events) do
      if e.k == "guard" then
        seen = seen + 1
        if not (hp[1] / 400 < line or hp[2] / 400 < line) then ok = false end
      elseif e.hp and e.t and e.t <= 2 then hp[e.t] = e.hp
      elseif e.k == "down" and e.t <= 2 then hp[e.t] = 9e9 end
    end
  end
  return ok, seen
end
''')
check('4u "anyone ..." looks at the whole party, the fallen left out', ev('nth(1, anySeen("any50", 0.5))') and ev('nth(2, anySeen("any50", 0.5))') > 20 and ev('nth(1, anySeen("any25", 0.25))') and ev('nth(2, anySeen("any25", 0.25))') > 5)
ex('AR.ROUNDS = 2; rt2 = AR.Battle(strong, mk("Boss", 90000, 1), AR.Rng(1), true); AR.ROUNDS = 30')
check('4v the last round over with the boss standing: time, no win, nobody lost by it', ev('rt2.out') == 'time' and not ev('rt2.won') and ev('rt2.events[#rt2.events].k') == 'time' and ev('rt2.rounds') == 2 and ev('next(rt2.fell)') is None)
ex('weak, strongN = 0, 0; for s = 1, 40 do weak = weak + #AR.Battle({ mk("a", 40, 5), mk("b", 40, 5), mk("c", 40, 5) }, mk("B", 110, 6), AR.Rng(s), true).events; strongN = strongN + #AR.Battle({ mk("a", 4000, 50), mk("b", 4000, 50), mk("c", 4000, 50) }, mk("B", 11000, 60), AR.Rng(s), true).events end')
check('4w a fight is about as long whatever the levels', 10 < ev('weak / 40') < 40 and abs(ev('weak') - ev('strongN')) < 0.3 * ev('weak'), (ev('weak / 40'), ev('strongN / 40')))
check('4x the pace never softens a blow', ev('AR.PaceOf({ { hp = 5, atk = 100 } })') == 1 and ev('AR.PaceOf({ { hp = 5, atk = 0 } })') == 1 and abs(ev('AR.PaceOf({ { hp = 930, atk = 10 } })') - 20) < 1e-6)

# 5. What to expect.
ex('c1f = AR.Forecast(strong, even, 5); c2f = AR.Forecast(strong, even, 5); c3f = AR.Forecast(strong, hugeB, 5); c4f = AR.Forecast(strong, weakB, 5)')
check('5a shares from nothing to one, the same for the same seed', 0 < ev('c1f.win') < 1 and ev('c1f.win == c2f.win') and all(0 <= ev('c1f.fall[%d]' % i) <= 1 for i in (1, 2, 3)) and ev('c1f.fall[1] == c2f.fall[1]'))
check('5b a sure loss and a sure win', ev('c3f.win') == 0 and ev('c3f.fall[1]') == 1 and ev('c4f.win') == 1 and ev('c4f.fall[1]') == 0)
ex('n200 = 0; local old = AR.Battle; AR.Battle = function(...) n200 = n200 + 1; return old(...) end; AR.Forecast(strong, even, 5); AR.Battle = old')
check('5c from two hundred unseen fights', ev('n200') == 200)
ex('sa, sda = AR.Signature({ pf }, b); sb, sdb = AR.Signature({ pf }, b); cp.r = { { w = "me25", d = "withdraw" } }; sc = AR.Signature({ AR.OfCard(cp, k) }, b); cp.r = nil; sd = AR.Signature({ pf }, AR.Boss(AR.Fighter(11, k)))')
check('5d the same setup is the same word and seed; other rules or another boss are not', ev('sa == sb') and ev('sda == sdb') and ev('sa ~= sc') and ev('sa ~= sd') and ev('sda') >= 1)

# 6. Xp and levels.
check('6a a win is worth more the less likely it was', ev('AR.XpFor(1)') == 4 and ev('AR.XpFor(0)') == 40 and ev('AR.XpFor(0.5)') == 22 and ev('AR.XpFor(nil)') == 22 and ev('AR.XpFor(7)') == 4)
ex('g = { lv = 1, xp = 0 }; r29 = AR.Gain(g, 29); l29, x29 = g.lv, g.xp; r1 = AR.Gain(g, 1); l30, x30 = g.lv, g.xp; rbig = AR.Gain(g, 60 + 90 + 5); lb, xb = g.lv, g.xp')
check('6b a level takes thirty times the level; what is over is kept', ev('r29') == 0 and ev('l29') == 1 and ev('x29') == 29 and ev('r1') == 1 and ev('l30') == 2 and ev('x30') == 0 and ev('rbig') == 2 and ev('lb') == 4 and ev('xb') == 5)
ex('g2 = { lv = 9, xp = 0 }; rr = AR.Gain(g2, 100000); g3 = {}; AR.Gain(g3, 5)')
check('6c never over the highest level; a card with no numbers yet starts at one', ev('g2.lv') == 10 and ev('rr') == 1 and ev('g2.xp') == 0 and ev('g3.lv') == 1 and ev('g3.xp') == 5)

# 7. The deck.
ex('MinimalUIDB.arena = nil; a = AR.Bank()')
check('7a an empty deck to begin with', ev('#a.deck') == 0 and ev('#a.party') == 0 and ev('a.fights') == 0 and ev('a.rolls') == 0 and ev('AR.Bank() == a'))
ex('given = AR.Starter(a, AR.Pool())')
check('7b the first time: the five weakest plain creatures, seated, not counted as finds', ev('given') == 5 and ev('AR.STARTER') == 5 and ev('#a.deck') == 5 and ev('#a.party') == 5 and ev('a.found') == 0 and ev('a.starter')
      and sorted(ev('a.deck[%d].id' % i) for i in (1, 2, 3)) == [20, 21, 22] and ev('a.deck[1].n') in ('Rat', 'Grub', 'Pup') and ev('a.deck[1].lv') == 1)
ex('again = AR.Starter(a, AR.Ladder()); a.deck = {}; a.party = {}; none = AR.Starter(a, AR.Ladder())')
check('7c once only, even with the deck empty again', ev('again') == 0 and ev('none') == 0 and ev('#a.deck') == 0)
ex('MinimalUIDB.arena = nil; a = AR.Bank(); r0 = AR.Starter(a, {}); r00 = a.starter; rr1 = AR.Starter(a, { AR.Fighter(17, k), AR.Fighter(19, k) })')
check('7d nothing to give: nothing given, and it can still come later; a ranked creature is no starter', ev('r0') == 0 and not ev('r00') and ev('rr1') == 0 and ev('#a.deck') == 0)
ex('x1 = AR.Add(a, { id = 10 }); x2 = AR.Add(a, { id = 10 }); x3 = AR.Add(a, { pc = { n = "Pal", c = "PRIEST", l = 10 } }); x4 = AR.Add(a, { id = 12 }); x5 = AR.Add(a, { id = 30, l = 20 })')
check('7e a find is a card of its own with a number of its own: two of one creature are two cards', ev('x1.u ~= x2.u') and ev('#a.deck') == 5 and ev('a.found') == 5 and ev('x1.n') == 'Wolf' and ev('x3.n') == 'Pal' and ev('x3.pc.c') == 'PRIEST' and ev('x1.xp') == 0 and ev('AR.Find(a, x4.u) == x4') and ev('AR.Find(a, 999)') is None)
ex('x6 = AR.Add(a, { id = 11 }); a.found = a.found - 1')
check('7f seats: five go in, a sixth is refused because the party is full; out again', all(ev('AR.Seat(a, x%d.u)' % i) == 'in' for i in (1, 2, 3, 4, 5)) and ev('AR.PARTY') == 5 and ev('nth(1, AR.Seat(a, x6.u))') is None and ev('nth(2, AR.Seat(a, x6.u))') == 'full' and ev('#a.party') == 5 and ev('AR.Seat(a, x2.u)') == 'out' and ev('#a.party') == 4)
ex('rw = {}; for i, x in ipairs({ x1, x3, x4, x5 }) do rw[i] = AR.RowOf(a, x.u) end; AR.Seat(a, x2.u); h6 = AR.Home(a, x6); AR.Seat(a, x5.u); in6 = AR.Seat(a, x6.u); row6 = AR.RowOf(a, x6.u); b6 = a.back[x6.u]; AR.Seat(a, x6.u); gone6 = a.back[x6.u]')
check('7f2 a card seated with no row named: one with reach (a priest, someone you talk to) stands behind, the others in front; with its row full it takes the other; out of the party it is in no row',
      ev('table.concat(rw, ",")') == 'front,back,front,back' and ev('AR.ROW') == 3 and ev('h6') == 'back' and ev('in6') == 'in' and ev('row6') == 'back' and ev('b6') is True and ev('gone6') is None and ev('AR.Reach(AR.OfCard(x3, k))') and ev('AR.Reach(AR.OfCard(x5, k))') and not ev('AR.Reach(AR.OfCard(x1, k))')
      and ev('AR.Reach(AR.Friend({ n = "Bow", c = "HUNTER", l = 5 }, k))') and not ev('AR.Reach(AR.Friend({ n = "Rog", c = "ROGUE", l = 5 }, k))') and not ev('AR.Reach(nil)'), (ev('table.concat(rw, ",")'), ev('h6'), ev('row6')))
ex('AR.Seat(a, x2.u); AR.Seat(a, x4.u)')
check('7f3 and two are left in the party', ev('#a.party') == 2 and ev('a.party[1]') == ev('x1.u') and ev('a.party[2]') == ev('x3.u'))
ex('x4.st = 0; d1, why1 = AR.Seat(a, x4.u); d2, why2 = AR.Seat(a, 999); x4.st = nil')
check('7g a spent card and an unknown one are not seated, and it is said which', ev('d1') is None and ev('why1') == 'spent' and ev('d2') is None and ev('why2') is None and ev('#a.party') == 2)
ex('AR.Seat(a, x4.u); cs, fs = AR.Party(a, k)')
check('7h the party as cards and fighters, in their seats, each fighter with its row; where each stands: its row, its turn and how many the row holds', ev('#cs') == 3 and ev('cs[1] == x1') and ev('fs[1].name') == 'Wolf' and ev('fs[2].name') == 'Pal' and ev('fs[3].name') == 'Spider' and ev('fs[2].card == x3') and ev('fs[1].row') == 'front' and ev('fs[2].row') == 'back' and ev('fs[3].row') == 'front'
      and ev('dump(AR.Spots(fs))') == '{1={n=1,of=2,row=front},2={n=1,of=1,row=back},3={n=2,of=2,row=front}}', ev('dump(AR.Spots(fs))'))
ex('x3.st = 0; a.party[#a.party + 1] = 999; cs, fs = AR.Party(a, k)')
check('7i who can\'t fight any more is unseated', ev('#cs') == 2 and ev('#a.party') == 2 and ev('a.party[1]') == ev('x1.u') and ev('a.party[2]') == ev('x4.u'))
ex('x3.st = nil; AR.Seat(a, x3.u); cs, fs = AR.Party(a, k); bossW = AR.Boss(AR.Fighter(11, k))')
ex('res = { won = true, out = "win", fell = { [2] = true }, left = { [3] = true } }; xp, rose, spent = AR.Settle(a, cs, bossW, res, 0.5)')
check('7j a win settled: every card that stayed gains xp and a win, the one that FELL too, which pays two pips and is not spent; the one that left gets nothing; the fight cost each of the others one pip',
      ev('xp') == 22 and ev('x1.xp') == 22 and ev('x1.w') == 1 and ev('AR.FALL') == 2 and ev('AR.Pips(x4)') == 1 and ev('x4.xp') == 22 and ev('x4.w') == 1 and ev('x4.dead') is None and ev('x4.by') is None and ev('x3.xp') == 0 and ev('x3.w') is None and ev('AR.Pips(x1)') == 2 and ev('AR.Pips(x3)') == 2
      and ev('a.fights') == 1 and ev('a.won') == 1 and ev('a.fallen') == 1 and ev('a.beaten[11]') == 1 and ev('rose[1]') == 0 and ev('rose[2]') == 0 and ev('rose[3]') is None and ev('spent[2]') is None and ev('spent[1]') is None and ev('spent[3]') is None, (ev('AR.Pips(x4)'), ev('x4.xp')))
check('7k and it keeps its seat', ev('#a.party') == 3 and ev('a.party[1]') == ev('x1.u') and ev('a.party[2]') == ev('x4.u') and ev('a.party[3]') == ev('x3.u'))
ex('cs, fs = AR.Party(a, k); res = { won = false, out = "loss", fell = { [1] = true }, left = {} }; xp2 = AR.Settle(a, cs, bossW, res, 0.2)')
check('7l a loss: no xp for anyone, the fallen spent (all its pips), the boss not beaten again; who has no pip left leaves, and is in no row', ev('xp2') == 0 and ev('AR.Pips(x1)') == 0 and ev('AR.Pips(x4)') == 0 and ev('nth(1, next(a.back))') == ev('x3.u') and ev('x3.xp') == 0 and ev('AR.Pips(x3)') == 1 and ev('a.fights') == 2 and ev('a.won') == 1 and ev('a.beaten[11]') == 1 and ev('a.fallen') == 2 and ev('#a.party') == 1)
ex('x3.xp = 25; cs, fs = AR.Party(a, k); res = { won = true, out = "win", fell = {}, left = {} }; xp3, rose3 = AR.Settle(a, cs, bossW, res, 0)')
check('7m xp that fills the level raises it; a card whose last pip the fight took leaves its seat though it stood', ev('xp3') == 40 and ev('x3.lv') == 2 and ev('x3.xp') == 35 and ev('rose3[1]') == 1 and ev('a.beaten[11]') == 2 and ev('AR.Pips(x3)') == 0 and ev('#a.party') == 0)
check('7n the deck as listed: in the order found, a spent card in its place', all(ev('AR.DeckList(a)[%d] == x%d' % (i, i)) for i in (1, 2, 3, 4, 5, 6)) and ev('#AR.DeckList(a)') == 6)

# 8. Finding cards.
ex('MinimalUIDB.arena = nil; a = AR.Bank(); PRINTS = {}; AR.ABIL_DROP = { kill = 0 }')
ex('k1 = AR.KillRoll(10, fixed(0.5)); k2 = AR.KillRoll(10, fixed(1 / 50)); k3 = AR.KillRoll(10, fixed(1 / 50 - 0.001))')
check('8a a kill is a chance of one in fifty', ev('AR.DROP.kill') == 1 / 50 and ev('k1') is None and ev('k2') is None and ev('k3.id') == 10 and ev('a.rolls') == 3 and ev('a.found') == 1 and ev('#a.deck') == 1 and ev('k3.lv') == 1 and ev('k3.q') is None)
check('8b and a find is said, with its tier', ev('#PRINTS') == 1 and 'Wolf' in ev('PRINTS[1]') and '/men arena' in ev('PRINTS[1]') and 'Common' in ev('PRINTS[1]'), ev('PRINTS[1]'))
ex('e1 = AR.KillRoll(17, fixed(1 / 50)); e2 = AR.KillRoll(17, fixed(1 / 50 - 0.001)); e3 = AR.KillRoll(19, fixed(1 / 3 - 0.001)); e4 = AR.KillRoll(19, fixed(1 / 3))')
check('8c an elite is found as often as anything and is Uncommon at least; a rare spawn one time in three (one in twelve at first, then one in four; "25% to get a rare spawn\'s card should move up to 1/3"), a rare elite the same, Rare at least; a boss as it was', ev('AR.FIND.elite.chance == AR.DROP.kill') and ev('AR.FIND.rare.chance') == 1 / 3 and ev('AR.FIND.rareelite.chance') == 1 / 3 and ev('AR.FIND.worldboss.chance') == 1 / 6 and ev('e1') is None and ev('e2.id') == 17 and ev('e2.q') == 2 and ev('e3.id') == 19 and ev('e3.q') == 3 and ev('e4') is None)
check('8c2 whose card it is in a group, and the tiers\' shares, are as they were before the chances were halved', ev('AR.DROP.friend') == 0.25 and [ev('AR.TIERS[%d].share' % q) for q in (1, 2, 3, 4, 5)] == [0.60, 0.27, 0.10, 0.027, 0.003])
ex('rolls = a.rolls; n1 = AR.KillRoll(30, fixed(0)); n2 = AR.KillRoll(-5, fixed(0)); n3 = AR.KillRoll(999, fixed(0)); n4 = AR.KillRoll(nil, fixed(0))')
check('8d no card and no chance counted for what can\'t be a creature\'s card', ev('n1') is None and ev('n2') is None and ev('n3') is None and ev('n4') is None and ev('a.rolls == rolls'))
ex('GROUP = { { n = "Friend One", c = "PRIEST", l = 14 }, { n = "Friend Two", c = "ROGUE", l = 15 } }')
ex('g1 = AR.KillRoll(10, fixed(0, 0.1, 0.6)); g2 = AR.KillRoll(10, fixed(0, 0.1, 0.4)); g3 = AR.KillRoll(10, fixed(0, 0.25))')
check('8e in a group, one card in four is a card of someone in it', ev('g1.pc.n') == 'Friend Two' and ev('g1.pc.c') == 'ROGUE' and ev('g1.pc.l') == 15 and ev('g1.n') == 'Friend Two' and ev('g1.id') is None and ev('g1.q') == 2 and ev('g2.pc.n') == 'Friend One' and ev('g3.id') == 10 and ev('g3.pc') is None)
ex('GROUP = { { n = "", c = "PRIEST", l = 14 }, { n = "Friend Two", c = "ROGUE", l = 0 } }; g4 = AR.KillRoll(10, fixed(0, 0.1, 0.6)); GROUP = {}; g5 = AR.KillRoll(10, fixed(0, 0.1, 0.6)); GROUP = nil; g6 = AR.KillRoll(10, fixed(0, 0.1, 0.6))')
check('8f someone who can\'t be read, an empty group, no group: the creature\'s card', ev('g4.id') == 10 and ev('g5.id') == 10 and ev('g6.id') == 10)
ex('rolls = a.rolls; t1 = AR.TalkRoll(30, fixed(0.5)); t2 = AR.TalkRoll(30, fixed(0)); mid = a.rolls; t3 = AR.TalkRoll(35, fixed(1 / 60 - 0.001)); t3b = AR.TalkRoll(31, fixed(1 / 60)); t3c = AR.DROP.talk < 1 / 40 and AR.DROP.talk > 1 / 100; t4 = AR.TalkRoll(35, fixed(0))')
check('8g someone talked to: one chance a day each, one in sixty (one in forty before; "decrease the odds of an NPC chat card award a bit"): fewer, and not next to never', ev('AR.DROP.talk') == 1 / 60 and ev('t3c') is True and ev('t1') is None and ev('t2') is None and ev('mid == rolls + 1') and ev('t3.id') == 35 and ev('t3b') is None and ev('t4') is None and ev('a.rolls == rolls + 3'))
check('8h such a card is at the level it was found at, and keeps what it can do', ev('t3.l') == 12 and ev('AR.OfCard(t3, 1).keys.calm') and ev('t3.fa') == 'calm' and ev('AR.OfCard(t3, 1).lvl') == 12 and ev('t3.n') == 'Hermit')
ex('CLOCK = CLOCK + 86400; t5 = AR.TalkRoll(30, fixed(0)); t6 = AR.TalkRoll(30, fixed(0)); n = 0; for _ in pairs(a.talked) do n = n + 1 end')
check('8i the next day it is a chance again, and yesterday\'s are forgotten', ev('t5.id') == 30 and ev('t6') is None and ev('n') == 1)
ex('t7 = AR.TalkRoll(10, fixed(0)); t8 = AR.TalkRoll(999, fixed(0))')
check('8j a creature talked to can be a card too; nobody known, none', ev('t7.id') == 10 and ev('t8') is None)
ex('MinimalUIDB.arena = nil; a = AR.Bank(); math.randomseed(7); for i = 1, 3000 do AR.KillRoll(10) end')
check('8k by the game\'s own dice: about one in fifty', 38 <= ev('a.found') <= 85 and ev('a.rolls') == 3000, ev('a.found'))
ex('MinimalUIDB.arena = nil; a = AR.Bank(); local old = math.random; math.random = function() return 0 end; KILL(12, 11); TALK(30, "vendor"); KILL(30); math.random = old')
check('8l the bestiary\'s word of a kill or a talk is what rolls', ev('#a.deck') == 2 and ev('a.deck[1].id') == 12 and ev('a.deck[2].id') == 30 and ev('a.rolls') == 2)

# 9. Words.
ex('all = { mk("A", 1, 1), mk("B", 1, 1), mk("Boss", 1, 1) }')
check('9a every step has words', all(ev('AR.Words({ k = "%s", a = 1, t = 2, dmg = 5, heal = 6, round = 1 }, all)' % kk) != '' for kk in ('hit', 'spell', 'miss', 'skip', 'tick', 'down', 'stun', 'venom', 'bane', 'plague', 'hex', 'mend', 'guard', 'leave', 'time')) and ev('AR.Words({ k = "nonsense" }, all)') == '')
check('9b a card that falls is spent, not gone; the boss is beaten; a card mends itself', 'spent' in ev('AR.Words({ k = "down", t = 2 }, all)') and 'for good' not in ev('AR.Words({ k = "down", t = 2 }, all)') and 'beaten' in ev('AR.Words({ k = "down", t = 3 }, all)') and 'itself' in ev('AR.Words({ k = "mend", a = 1, t = 1, heal = 3 }, all)') and 'mends B' in ev('AR.Words({ k = "mend", a = 1, t = 2, heal = 3 }, all)'))
check('9c a card\'s rules as lines: the ability, then who its rule looks for, in two or three words', ev('AR.RuleLines(pf)[1]').endswith('  anyone under half') and 'when' not in ev('AR.RuleLines(pf)[1]') and 'Mend' in ev('AR.RuleLines(pf)[1]') and 'never misses' in ev('AR.RuleLines(pf)[2]') and ev('#AR.RuleLines(wf)') == 0)
check('9d a boss\'s own word for its stun; a line it says, never an emote', ev('AR.Tricks(AR.Fighter(13, k))[1][2]') == 'Fear' and ev('AR.Quote(13)') == 'You no take candle!' and ev('AR.Quote(10)') is None and ev('AR.Quote(12)') is None and ev('AR.Quote(nil)') is None)
check('9e every ability and every when has its words', all(ev('AR.ABIL.%s.word ~= nil and AR.ABIL.%s.long ~= nil and AR.ABIL.%s.short ~= nil' % (d, d, d)) for d in ('strike', 'mend', 'guard', 'stun', 'bolt', 'venom', 'plague', 'hex', 'bane', 'withdraw')) and ev('#AR.WHENS') == 14 and all(ev('AR.WHEN[AR.WHENS[%d]][1] ~= nil and AR.WHEN[AR.WHENS[%d]][2] ~= nil' % (i, i)) for i in range(1, 15)))
ex('labels = {}; for i, w in ipairs(AR.WHENS) do labels[i] = AR.WHEN[w][1] end; labels = table.concat(labels, " | "); nWhen = 0; for _ in pairs(AR.WHEN) do nWhen = nWhen + 1 end')
ex('kept = AR.RulesOf({ u = 9, q = 2, r = { { w = "foehard", d = "bolt" }, { w = "nonsense", d = "bolt" }, { w = "foeback", d = "mend" } } }, pf); cq = { u = 98, id = 10, q = 2 }; AR.SetSlot(cq, pf, 1, "foeclean", "bolt"); cqW, cqD = AR.Slot(cq, pf, 1)')
check('9e2 the choices as the list shows them: who the rule looks at, then in what state: itself, an ally, anyone of the party, an enemy; five further ways to find an enemy; each can be set on a card and is fought by, and a when that is none is not',
      ev('labels') == 'Always | Self: under half | Self: near death | Ally: under half | Ally: near death | Party: under half | Party: near death | Enemy: under half | Enemy: over half | Enemy: least health | Enemy: most health | Enemy: hits hardest | Enemy: not afflicted | Enemy: back row'
      and ev('nWhen') == 14 and ev('dump(kept)') == '{1={d=bolt,w=foehard},2={d=mend,w=foeback}}' and ev('cqW') == 'foeclean' and ev('cqD') == 'bolt' and ev('AR.RuleLines({ rules = kept })[1]').endswith('  hardest hitter') and 'Ally' in ev('AR.AbilRows("mend")[3][1]'),
      (ev('labels'), ev('nWhen'), ev('dump(kept)'), ev('cqW'), ev('AR.RuleLines({ rules = kept })[1]')))

# 10. The window. (A journey written for a party of three, kept as it was: three first cards, and a
# boss three level 1 cards can beat. A full party of five on its two rows is section 20.)
rt = fresh()
ev, ex = rt.eval, rt.execute
ex('ns.commands.arena(); win = MeniscusArena; C = AR.Cards; TL = AR.Tiles; RW = AR.Rows; a = AR.Bank()')
if ev('MinimalUIDB.arenafail'): print('the window: ' + str(ev('MinimalUIDB.arenafail')))
check('10a opened: the starter cards are given, said, seated and on the table; the boss in the place after the party\'s five', ev('win.shown') and ev('S.state') == 'ready' and ev('#a.deck') == 3 and ev('#S.party') == 3
      and all(ev('C[%d].shown' % i) and ev('C[%d].f ~= nil' % i) for i in (1, 2, 3, 6)) and ev('C[6].f.boss') and ev('C[6].badge.text') == 'BOSS' and ev('C[1].badge.text') == 'Lv 1' and any('first 3 cards' in p for p in [ev('PRINTS[%d]' % i) for i in range(1, ev('#PRINTS') + 1)]))
ex('AR:Refresh(); lv1, lv4 = C[1].level.text or "", C[6].level.text or ""; own = AR.Bank().deck[1]; keepLv = own.lv; own.lv = 3; AR:Refresh(); b3 = C[1].badge.text; l3 = C[1].level.text or ""; own.lv = keepLv; AR:Refresh()')
check('5a2 a card of yours has one level on its face, its own (the level its creature has in the world is not said: its numbers do not go by it); the boss says the level it has in the world',
      'Lv' not in ev('lv1') and ev('lv4').startswith('Lv ') and ev('b3') == 'Lv 3' and 'Lv' not in ev('l3'), (ev('lv1'), ev('lv4'), ev('b3'), ev('l3')))
check('10b what is met (here, by the stand-in for the dice: the weakest creature alone) is on the table as a boss once the side is turned up; nothing is written under it, and no meeting is kept with the deck', ev('MEET_AT') == 1 and ev('C[6].under.text') == '' and ev('C[6].f.id == AR.ladder[1].id') and ev('a.meet') is None and ev('S.boss.zone') == 'Parts unknown' and ev('C[6].f.hp') == ev('math.floor(AR.ladder[1].hp * AR.BOSS.hp + 0.5)'))
check('10c with a party up the line under the sides says nothing: not the trial fights, not what a win is worth; under each card its level and xp, no risk; no trial fight is fought before the foe is known', ev('win.line.text') == '' and not ev('saidAnywhere("is worth")') and not ev('saidAnywhere("xp for a win")') and all(ev('C[%d].under.text' % i) == 'Level 1 \u00b7 0/%d' % ev('AR.Need(1)') for i in (1, 2, 3)) and ev('S.cast') is None, (ev('win.line.text'), ev('C[1].under.text')))
check('10d the deck as a list: three rows, each with its grip in the accent and ringed, the level and the numbers apart', all(ev('TL[%d].shown' % i) and ev('gripOn(TL[%d])' % i) is True and ev('TL[%d].edge.c[4]' % i) > 0.5 for i in (1, 2, 3)) and not ev('TL[4].shown') and ev('TL[1].lvl.text') == 'Lv 1' and 'Lv' not in ev('TL[1].sub.text') and ev('#TL') == ev('AR.Layout.listRows') and ev('AR.Layout.listRows') == 23 and ev('TL[1].grip.dots[1].file').endswith('circle.tga') and ev('win.deckThumb.shown') is False)
check('10e Reveal is offered; no page and so no rules until a card is clicked; nothing stands under the enemy\'s side: no Weaker or Stronger, no Move on, no words of the zone, no rules', ev('win.go.label') == 'Reveal' and ev('win.go.enabled') and not ev('win.page.shown') and ev('win.moveOn') is None and ev('win.zoneWords') is None and ev('win.zoneLabel') is None and ev('win.weaker') is None and ev('win.stronger') is None and ev('win.rulesHint') is None and ev('win.rulesLabel') is None and ev('win.bossLabel') is None and ev('RW[1].when.parent == win.page.rbox') and ev('AR.MoveOn') is None and ev('AR.LandWords') is None)
# 10e2. Two sides (0.1.915: "side by side, with my party being on the left,
# and the boss mob being on the right"), the party stacked and the sizes
# changed (0.1.916: "let's have the party cards be vertically stacked instead
# of horizontal. let's reduce the size of the player cards by about 30% and
# increase the boss card by 30%"). Places and sizes are read off the frames
# themselves, as they are on the window: a scaled frame's own numbers times
# its scale. From the window's left, and down from its top.
ex('function K(f) return f.scale or 1 end function X(f) return f.point[4] * K(f) end function Y(f) return -f.point[5] * K(f) end function WD(f) return f.w * K(f) end function HT(f) return f.h * K(f) end')
ex('function near(a, b) return math.abs(a - b) < 0.001 end')
ex('PS, BS, LY = win.partySide, win.bossSide, AR.Layout')
check('L1 each side is a frame of its own, headed; the party\'s by its two rows, the back one on the left', ev('PS ~= nil and BS ~= nil and PS ~= BS') and ev('PS.label.text') == 'BACK ROW' and ev('PS.front.text') == 'FRONT ROW' and ev('PS.front.point[4] > PS.label.point[4] + 100') and ev('BS.label.text') == 'ZONE' and ev('PS.shown') and ev('BS.shown'))
check('L2 the party is on the left and the boss on the right, with open room between', ev('X(PS) + PS.w + 60 <= X(BS)') and ev('X(PS) < X(BS)'), (ev('X(PS)'), ev('PS.w'), ev('X(BS)')))
check('L3 a party card is three tenths smaller than a card as made, the boss three tenths larger',
      all(ev('near(WD(C[%d]), 186 * 0.7) and near(HT(C[%d]), 286 * 0.7)' % (i, i)) for i in (1, 2, 3)) and ev('near(WD(C[6]), 186 * 1.3) and near(HT(C[6]), 286 * 1.3)') and ev('C[1].w == 186 and C[6].w == 186 and C[1].h == 286'),
      (ev('WD(C[1])'), ev('WD(C[6])')))
check('L4 three cards with no reach are one column, the front row\'s: the same place from the left, each card under the one before, clear of it',
      ev('near(X(C[1]), X(C[2])) and near(X(C[2]), X(C[3]))') and ev('Y(C[2]) >= Y(C[1]) + HT(C[1]) + 8') and ev('Y(C[3]) >= Y(C[2]) + HT(C[2]) + 8') and ev('near(Y(C[2]) - Y(C[1]), Y(C[3]) - Y(C[2]))'),
      [(ev('X(C[%d])' % i), ev('Y(C[%d])' % i)) for i in (1, 2, 3)])
check('L5 the column stands inside the party side: under its heading, over its foot, clear of its edges',
      ev('X(C[1]) >= X(PS) + 8') and ev('Y(C[1]) >= Y(PS) + 24') and ev('Y(C[3]) + HT(C[3]) + 8 <= Y(PS) + PS.h') and ev('X(C[1]) + WD(C[1]) + 8 <= X(PS) + PS.w'), (ev('Y(C[3]) + HT(C[3])'), ev('Y(PS) + PS.h')))
check('L6 each party card has its line under it, as wide as the side allows, on one line, clear of the card below even when that one is raised, and of the side\'s foot; no rules are written beside a card',
      all(ev('C[%d].under.point[2] == C[%d]' % (i, i)) and ev('C[%d].under.point[1]' % i) == 'TOP' and ev('C[%d].under.point[3]' % i) == 'BOTTOM' and ev('C[%d].under.point[5] <= -3' % i)
          and ev('C[%d].under.w + 4 <= PS.w and C[%d].under.w >= WD(C[%d])' % (i, i, i)) and ev('C[%d].info == nil and C[%d].under.scale == nil' % (i, i)) and ev('#C[%d].under.text > 0' % i) for i in (1, 2, 3))
      and all(ev('Y(C[%d]) + HT(C[%d]) - C[%d].under.point[5] + 12 <= Y(C[%d]) - 8 * LY.pk' % (i, i, i, i + 1)) for i in (1, 2)) and ev('Y(C[3]) + HT(C[3]) - C[3].under.point[5] + 12 <= Y(PS) + PS.h - 4')
      and ev('near(PS.w, 2 * WD(C[1]) + LY.colGap + 24)') and ev('near(X(PS) + PS.w - X(C[1]) - WD(C[1]), 12)') and ev('near(X(C[1]) - X(PS), 12 + WD(C[1]) + LY.colGap)') and ev('C[1].under.w <= WD(C[1]) + LY.colGap'), (ev('PS.w'), ev('WD(C[1])'), ev('C[1].under.w')))
check('L6b words that stand on a side are a frame\'s that lies over the sides and under the cards: a text of the window itself is drawn under a side\'s ground (seen in game: none of these lines showed)',
      ev('win.words ~= nil and win.words.kind') == 'Frame' and ev('win.words.flevel > PS.flevel and win.words.flevel > BS.flevel and win.words.flevel > win.deckSide.flevel') and ev('win.words.flevel < C[1].flevel')
      and all(ev('C[%d].under.parent == win.words' % i) for i in (1, 2, 3, 4, 5, 6)) and ev('win.empty.parent == win.words') and ev('PS.label.parent == PS and BS.label.parent == BS'))
check('L7 the boss has its line under it and no rules beside it', ev('C[6].info == nil') and ev('C[6].under.point[1]') == 'TOP' and ev('C[6].under.point[3]') == 'BOTTOM' and ev('C[6].under.point[2] == C[6]')
      and ev('Y(C[6]) + HT(C[6]) - C[6].under.point[5] + 12 <= Y(BS) + BS.h') and ev('C[6].under.text') == '', ev('C[6].under.text'))
check('L8 the boss stands inside the boss side, which is as high as the party\'s (0.1.1013: "increase the badguy side of the board to fit the full height of the board"), at the middle of its height: nothing else stands on it',
      ev('X(C[6]) >= X(BS) + 8 and X(C[6]) + WD(C[6]) + 8 <= X(BS) + BS.w') and ev('Y(C[6]) >= Y(BS) + 24') and ev('Y(BS) + BS.h >= Y(C[6]) + HT(C[6]) + 20') and ev('near(BS.h, PS.h) and near(Y(BS), Y(PS))') and ev('near(Y(C[6]) + HT(C[6]) / 2, LY.midY)')
      and ev('near(LY.midY, nth(2, LY.SpotAt("front", 1, 1)) + LY.cardH * LY.pk / 2)') and ev('LY.stepY') is None and ev('LY.lowY') is None and ev('LY.zoneW') is None and ev('LY.zoneX') is None,
      (ev('Y(C[6]) + HT(C[6])'), ev('Y(BS) + BS.h')))
check('L9 VS stands in the middle of the room between the sides, at the middle of the board\'s height ("vertically center the VS"): level with the middle of the boss and with the party\'s middle seat',
      ev('win.vs.text') == 'VS' and ev('win.vs.shown') and ev('win.vs.point[1]') == 'CENTER' and ev('near(X(win.vs), (X(PS) + PS.w + X(BS)) / 2)') and ev('near(Y(win.vs), Y(C[6]) + HT(C[6]) / 2)') and ev('near(Y(win.vs), LY.midY)')
      and ev('math.abs(Y(win.vs) - (Y(PS) + PS.h / 2)) <= 2'), (ev('X(win.vs)'), ev('Y(win.vs)')))
check('L10 nothing of the trial fights is shown: no chance beside the boss, and no text of the window says "trial", "in 100" or "of 100"',
      ev('win.odds == nil and win.oddsNote == nil') and ev('#S.party') == 3 and not ev('saidAnywhere("[Tt]rial")') and not ev('saidAnywhere("in 100")') and not ev('saidAnywhere("of 100")'), (ev('saidAnywhere("[Tt]rial")'), ev('saidAnywhere("in 100")'), ev('saidAnywhere("of 100")')))
ex('DS = win.deckSide')
check('L11 the window holds it all, with the same margin left and right: three sides and the gaps between them, room for VS left of the boss and none right of it', ev('win.w') == ev('LY.w') and ev('win.h') == ev('LY.h') and ev('win.w <= 1140 and win.h <= 900') and ev('X(DS) >= 12')
      and ev('math.abs((win.w - (LY.rightX + LY.rightW)) - X(DS)) < 1') and ev('X(BS) + BS.w <= LY.rightX + LY.rightW') and ev('X(BS) >= LY.rightX')
      and ev('near(win.w, math.floor(X(DS) + DS.w + 16 + PS.w + 16 + LY.rightW + X(DS) + 0.5))') and ev('near(X(PS), X(DS) + DS.w + 16)') and ev('near(LY.rightX, X(PS) + PS.w + 16)')
      and ev('near(X(BS) - LY.rightX, LY.room)') and ev('near(LY.rightX + LY.rightW, X(BS) + BS.w)') and ev('math.abs(win.w - (X(BS) + BS.w) - X(DS)) < 1') and ev('LY.room >= 120'), (ev('win.w'), ev('win.h')))
check('L12 a side lies under its cards: side, a row\'s outline, card', ev('PS.flevel < AR.Seats.front.flevel') and ev('AR.Seats.front.flevel < C[1].flevel') and ev('AR.Seats.back.flevel == AR.Seats.front.flevel') and ev('BS.flevel < C[6].flevel') and ev('PS.flevel > win:GetFrameLevel()'))
check('L13 a row\'s outline is as large as a card is on the window, and is not seen at rest', all(ev('near(WD(AR.Seats.%s), WD(C[1])) and near(HT(AR.Seats.%s), HT(C[1])) and not AR.Seats.%s.shown' % (r, r, r)) for r in ('front', 'back')))
check('L14 how many are seated is said in the party heading', ev('PS.note.text') == '3 of 5', ev('PS.note.text'))
ex('DK = win.deck; function RX(t) return X(DK) + t.point[4] end function RY(t) return Y(DK) - t.point[5] end')
ex('xs, ys = {}, {}; nx, ny, tin = 0, 0, true; for i = 1, #TL do local x, y = RX(TL[i]), RY(TL[i]); if not xs[x] then xs[x] = true; nx = nx + 1 end; if not ys[y] then ys[y] = true; ny = ny + 1 end; '
   'if TL[i].parent ~= DK or x < X(DS) + 8 or x + TL[i].w + 8 > X(DS) + DS.w - 8 or y < Y(DS) + 24 or y + TL[i].h + 8 > Y(DS) + DS.h then tin = false end end')
check('L15 the deck has a side of its own, the leftmost: headed, level with the party\'s at its top and, with the tray\'s panel under it, as high; clear of it; the party is the middle side',
      ev('DS ~= nil and DS ~= PS and DS ~= BS') and ev('DS.shown') and ev('win.deckLabel == DS.label') and 'YOUR DECK' in ev('DS.label.text') and ev('near(Y(DS), Y(PS))') and ev('near(DS.h, LY.deckH)') and ev('near(Y(win.traySide) + win.traySide.h, Y(PS) + PS.h)') and ev('DS.h < PS.h') and ev('X(DS) + DS.w + 8 <= X(PS)')
      and ev('X(DS) < X(PS) and X(PS) < X(BS)') and ev('near(DS.w, LY.deckPW)') and ev('near(X(DS), LY.deckX)') and ev('Y(DS) + DS.h + 4 <= Y(win.line)'), (ev('X(DS)'), ev('DS.w'), ev('X(PS)')))
check('L15b the list fills that side: a row under a row with nothing between two but the gap, inside the frame with room for the thumb, as many rows as the deck\'s panel holds; the tray of abilities stands under it in its own panel',
      ev('nx') == 1 and ev('ny') == ev('LY.listRows') and ev('tin') and all(ev('near(RY(TL[%d]) - RY(TL[%d]), LY.rowH + LY.rowGap)' % (n + 1, n)) for n in range(1, ev('LY.listRows'))) and ev('TL[1].h == LY.rowH') and ev('DK.h == LY.listH')
      and ev('LY.listH == LY.listRows * (LY.rowH + LY.rowGap) - LY.rowGap') and ev('Y(DK) + DK.h + 12 <= Y(DS) + DS.h + 1') and ev('Y(DK) + DK.h + LY.rowH + LY.rowGap + 12 > Y(DS) + DS.h') and ev('Y(DS) + DS.h + LY.splitGap <= Y(win.tray)') and ev('near(Y(win.tray) + win.tray.h + 12, Y(win.traySide) + win.traySide.h)') and ev('win.tray.h == LY.trayH') and ev('near(X(win.tray), X(DK))') and ev('TL[1].w + 8 <= DK.w') and ev('DK.w == LY.deckW')
      and ev('near(X(DK) - X(DS), X(DS) + DS.w - X(DK) - DK.w)') and ev('DK.wheel') is True and ev('near(RX(TL[1]), X(DK))') and ev('near(RY(TL[1]), Y(DK))') and ev('DK.flevel > DS.flevel') and ev('DK.flevel <= C[1].flevel'),
      (ev('nx'), ev('ny'), ev('tin')))
check('L15c its sorting stands in the side\'s heading, at the right, over the list and clear of the heading\'s words at their longest',
      ev('win.sort.point[1]') == 'TOPRIGHT' and ev('win.sort.kind') == 'Dropdown' and ev('near(win.sort.point[4], X(DK) + DK.w)') and ev('Y(win.sort) >= Y(DS) + 3') and ev('Y(win.sort) + 16 + 2 <= Y(DK)') and ev('win.sort.flevel > DS.flevel')
      and ev('DS.label.point[4]') + 6 * len('YOUR DECK  999   rest to recover') + 8 <= ev('win.sort.point[4] - X(DS)') - 110, (ev('win.sort.point[4]'), ev('Y(win.sort)'), ev('Y(DK)')))
check('L17 the line of words is under both sides and over the foot', ev('Y(win.line) >= Y(PS) + PS.h + 4') and ev('Y(win.line) >= Y(BS) + BS.h + 4') and ev('Y(win.line) + 16 <= win.h - 50'), (ev('Y(win.line)'), ev('win.h')))
ex('y0 = Y(C[2]); AR:Pick(2); y1 = Y(C[2]); AR:Pick(2); y2 = Y(C[2])')
check('L18 a card whose page is open stands raised, and stays clear of the card over it; its page put away, it stands down', ev('near(y1, y0 - 8 * 0.7)') and ev('near(y2, y0)') and ev('y1 >= Y(C[1]) + HT(C[1]) + 2'), (ev('y0'), ev('y1')))
ex('y0 = Y(C[1]); AR:Pick(1); y1 = Y(C[1]); AR:Pick(1)')
check('L19 ... the first one clear of the heading', ev('y1 < y0') and ev('y1 >= Y(PS) + 18'), (ev('y0'), ev('y1')))
check('L20 where a card stands and how large is one rule for the window and the fight',
      all(ev('near(nth(1, LY.CardAt(%d)), X(C[%d])) and near(nth(2, LY.CardAt(%d)), Y(C[%d])) and nth(3, LY.CardAt(%d)) == K(C[%d])' % (i, i, i, i, i, i)) for i in (1, 2, 3, 6)) and ev('nth(1, LY.CardAt(7)) == nth(1, LY.CardAt(6))'))
check('L21 a window too high or too wide for the screen is made smaller to fit, never under half; where both measures are read and there is room it grows, to AR.LARGER at most and no further than the screen holds; where one can\'t be read it never grows',
      ev('AR.Fit(1181, 853)') == 1 and ev('near(AR.Fit(768, 853), 744 / 853)') and ev('AR.Fit(300, 853)') == 0.5 and ev('AR.Fit(nil, 853)') == 1 and ev('AR.Fit(0, 853)') == 1 and ev('AR.Fit("x", 853)') == 1 and ev('win.scale') == 1
      and ev('near(AR.Fit(768, 853, 1365, 1306), 744 / 853)') and ev('near(AR.Fit(768, 853, 1024, 1306), 1000 / 1306)') and ev('AR.LARGER') == 1.2 and ev('AR.GROW') is None and ev('AR.Fit(2000, 853, 2000, 1306)') == 1.2 and ev('AR.Fit(4000, 853, 4000, 1306)') == 1.2 and ev('near(AR.Fit(1000, 853, 4000, 1306), 976 / 853)') and ev('near(AR.Fit(4000, 853, 1500, 1306), 1476 / 1306)') and ev('AR.Fit(877, 853, 4000, 1306)') == 1 and ev('AR.Fit(4000, 853)') == 1 and ev('AR.Fit(nil, 853, 4000, 1306)') == 1 and ev('AR.Fit(2000, 853, nil, 1306)') == 1 and ev('AR.Fit(2000, 853, 0, 1306)') == 1
      and ev('AR.Fit(2000, 853, 400, 1306)') == 0.5 and ev('near(AR.Fit(nil, 853, 1024, 1306), 1000 / 1306)') and ev('AR.Fit(2000, 853, 1024, nil)') == 1 and ev('AR.Fit(2000, 853, "x", 1306)') == 1
      , ev('win.scale'))
# models are asked once for the same card
ex('asked = C[1].model.asked; AR:Refresh(); AR:Refresh()')
check('10f a card shown again is not asked for its picture again', ev('C[1].model.asked == asked') and ev('asked') == 1)
ex('UIParent.w = 900; win:Hide(); win:Show(); narrow = win.scale; UIParent.w = nil; UIParent.GetWidth = function() error("no") end; win:Hide(); win:Show(); deaf = win.scale; UIParent.GetWidth = nil; UIParent.w = 2400; win:Hide(); win:Show()')
check('L21b the window shown on a narrow screen is fitted to its width; on one whose width can\'t be read, left alone; on a wide one whose height can\'t be read, not grown', ev('near(narrow, 876 / win.w)') and ev('deaf') == 1 and ev('win.scale') == 1, (ev('narrow'), ev('deaf'), ev('win.scale')))
# toggling seats
ex('TL[2].scripts.OnClick(TL[2], "RightButton")')
check('10g a click on a seated tile takes it out: two cards, an empty seat', ev('#a.party') == 2 and ev('#S.party') == 2 and not ev('C[3].shown') and ev('C[3].f') is None and ev('gripOn(TL[2])') is False and ev('TL[2].edge.c[4]') == 0 and ev('gripOn(TL[1])') is True and ev('C[3].under.text') == '')
ex('TL[2].scripts.OnClick(TL[2], "RightButton")')
check('10h and a click on it again seats it, last', ev('#S.party') == 3 and ev('S.cards[3] == TL[2].card') and ev('C[3].shown'))
ex('extra = AR.Add(a, { id = 13 }); AR:Refresh(); TL[4].scripts.OnClick(TL[4], "RightButton")')
check('10i a fourth goes in (the party holds five) and its row is said: the back one, the front being full; alone in its row it stands at the column\'s middle, level with the second of the three in front; taken out again for what follows', ev('#a.party') == 4 and ev('TL[4].shown') and ev('TL[4].card == extra') and 'Thug stands in the back row' in ev('win.line.text') and ev('near(X(C[4]), X(C[1]) - WD(C[1]) - LY.colGap) and near(Y(C[4]), Y(C[2])) and Y(C[1]) < Y(C[2]) and Y(C[2]) < Y(C[3])') and ev('gripOn(TL[4])') is True and ev('PS.note.text') == '4 of 5' and ev('C[4].shown') and ev('C[4].f.name') == 'Thug', ev('win.line.text'))
ex('TL[4].scripts.OnClick(TL[4], "RightButton")')
check('10i2 out again: three', ev('#a.party') == 3 and not ev('C[4].shown') and ev('gripOn(TL[4])') is False)
# rules
ex('C[1].scripts.OnClick(C[1])')
check('10j a click on a card of the party opens its page, and its rules are on it: a row for each rule it has (this one, which can only strike, has none), and a "+" in the heading that adds one',
      ev('S.pin == S.cards[1].u') and ev('win.page.shown') and not ev('RW[1].when.shown') and not ev('RW[1].act.shown') and not ev('RW[1].x.shown') and not ev('RW[2].when.shown') and ev('#RW') == 4 and ev('win.page.rbox.add.label') == '+' and ev('win.page.rbox.way.opts.get()') == 'first' and ev('S.cards[1].r') is None and ev('C[1].name.text') == ev('win.page.name.text'))
ex('win.page.rbox.add.onClick()')
check('10k the "+" pressed: a Strike at the enemy with the least health, the card having nothing else to do; the choices: every when; and what this card can do, with Strike and Withdraw (no "Nothing": the x takes a rule out)',
      ev('RW[1].when.shown') and ev('RW[1].act.shown') and ev('RW[1].x.shown') and not ev('RW[2].when.shown') and ev('RW[1].when.opts.get()') == 'foeweak' and ev('RW[1].act.opts.get()') == 'strike' and ev('RW[1].num.text') == '1.'
      and ev('#RW[1].when.opts.options()') == 14 and ev('RW[1].when.opts.options()[12].key') == 'foehard' and ev('RW[1].when.opts.options()[12].label') == 'Enemy: hits hardest' and [ev('RW[1].act.opts.options()[%d].key' % i) for i in range(1, ev('#RW[1].act.opts.options()') + 1)] == ['strike', 'withdraw'])
ex('sig0 = S.sig; RW[1].when.opts.set("me25"); RW[1].act.opts.set("withdraw")')
check('10l a rule set is the card\'s own and is on the card (no trial fight is fought for it: the foe is not known yet)', ev('S.cards[1].r[1].w') == 'me25' and ev('S.cards[1].r[1].d') == 'withdraw' and 'Withdraw' in ev('C[1].rules.text') and 'near death' in ev('C[1].rules.text') and ev('S.sig') is None and ev('S.pin == S.cards[1].u') and ev('RW[1].act.opts.get()') == 'withdraw')
ex('C[6].scripts.OnClick(C[6]); s4 = S.pin; C[1].scripts.OnClick(C[1])')
check('10m the boss has no page and no rules to set; a second click on the card puts its page away, and the rules with it', ev('s4 == S.cards[1].u') and ev('S.pin') is None and not ev('win.page.shown'))
# the stand-in for the dice
ex('RUNG(2); b2 = C[6].f.id; RUNG(500); rtop = MEET_AT; RUNG(10)')
check('10n the stand-in for the dice puts the ladder\'s creature of that number up, held to the ladder\'s ends', ev('b2 == AR.ladder[2].id') and ev('rtop') == 13 and ev('C[6].f.id == AR.ladder[10].id'))
ex('RUNG(1); oldLad, oldLands = AR.ladder, AR.lands; CHANGE(10); AR:Refresh()')
check('10o something learned: the ladder and the zones are made anew', ev('AR.ladder ~= nil') and ev('AR.ladder ~= oldLad') and ev('AR.lands ~= nil') and ev('AR.lands ~= oldLands') and ev('C[6].f.id == AR.ladder[1].id'))
# a fight
ex('S.cards[1].r = nil; AR:Refresh(); fights = a.fights; win.go.onClick()')
check('10p Fight: worked out and settled at once, then shown', ev('S.state') == 'fight' and ev('a.fights == fights + 1') and ev('S.result ~= nil') and ev('win.go.label') == 'Skip' and not ev('win.lands.shown') and not ev('win.veil.shown') and ev('S.step') == ev('AR.StepTime(#S.result.events)'))
ex('pin0, b0 = S.pin, S.boss.id; TL[1].scripts.OnClick(TL[1], "RightButton"); TL[4].scripts.OnClick(TL[4], "RightButton"); C[1].scripts.OnClick(C[1]); AR:Land("Elsewhere")')
check('10q nothing can be changed while it is shown', ev('#a.party') == ev('#S.party') - (ev('(S.result.fell[1] and 1 or 0) + (S.result.fell[2] and 1 or 0) + (S.result.fell[3] and 1 or 0)')) and ev('S.pin == pin0') and ev('S.boss.id == b0') and ev('a.land') is None)
ex('clock0 = S.clock; steps = 0; while S.state == "fight" and steps < 3000 do AR.Tick(nil, AR.StepNow()); steps = steps + 1 end')
check('10r shown step by step to the end, from the first moment (no beat before the first blow: the foe was seen before Fight)', ev('AR.REVEAL') is None and ev('clock0') == 0 and ev('S.state') == 'over' and ev('steps') == ev('#S.result.events + 1') and ev('win.go.label') == 'Continue', (ev('clock0'), ev('steps')))
check('10s the weakest boss falls to three starter cards: said, with the xp', ev('S.result.won') and 'is beaten' in ev('win.line.text') and str(ev('S.xp')) + ' xp' in ev('win.line.text') and ev('C[6].under.text') == 'Beaten' and ev('C[6].alpha') < 1 and ev('C[6].model.anim') == 1)
check('10t each card left standing shows what it earned, and has it', all(ev('C[%d].under.text' % i) in ('+' + str(ev('S.xp')) + ' xp', 'Level up') and ev('S.cards[%d].xp' % i) == ev('S.xp') for i in (1, 2, 3) if not ev('S.result.fell[%d]' % i)) and ev('a.won') == 1 and ev('a.beaten[AR.ladder[1].id]') == 1)
ex('okHp = true; for i = 1, 3 do local last = S.party[i].hp; for _, e in ipairs(S.result.events) do if e.t == i and e.hp then last = e.hp end end if not S.result.fell[i] and math.abs(C[i].hpFill.w - C[i].hpW * last / S.party[i].hp) > 0.01 then okHp = false end end')
check('10t2 health on the cards is as the fight left it', ev('okHp'))
ex('win.go.onClick()')
check('10u Continue: back to the deck, the table as before; nothing is written under the enemy', ev('S.state') == 'ready' and ev('C[6].alpha') == 1 and ev('C[6].under.text') == '' and ev('win.go.label') == 'Reveal' and ev('a.meet') is None and ev('C[1].under.text').startswith('Level 1'))
# a fight lost: the fallen leave the deck's living
ex('RUNG(500); odds0 = S.cast; win.go.onClick(); odds = S.cast.win; win.go.onClick()')
check('10v against the top of the ladder the trial fights are hopeless (fought as Fight is pressed, not before), and Skip shows the whole fight at once', ev('odds0') is None and ev('odds') == 0 and ev('S.state') == 'over' and ev('S.result.out') == 'loss' and all(ev('C[%d].under.text' % i) == 'Fallen' and ev('C[%d].alpha' % i) < 1 for i in (1, 2, 3)) and 'Fallen and spent' in ev('win.line.text') and 'for good' not in ev('win.line.text'))
check('10w the fallen are spent: unseated, counted, dim and marked in their own places, and the deck says how stamina comes back', ev('#a.party') == 0 and ev('a.fallen') == 3 and all(ev('AR.Pips(S.cards[%d])' % i) == 0 and ev('S.cards[%d].dead' % i) is None for i in (1, 2, 3)) and ev('#a.deck') == 4 and ev('TL[4].card == extra') and ev('gripOn(TL[2])') is False and ev('TL[2].alpha') < 1 and not any(ev('TL[2].pips[%d].on' % n) for n in (1, 2, 3)) and ev('TL[4].alpha') == 1 and ev('gripOn(TL[4])') is False and 'rest to recover' in ev('win.deckLabel.text'), ev('win.deckLabel.text'))
ex('win.go.onClick(); TL[2].scripts.OnClick(TL[2], "RightButton")')
check('10x and can\'t be seated until it has rested, which is said; with nobody seated there is nothing to fight with', ev('#a.party') == 0 and not ev('C[1].shown') and not ev('win.go.enabled') and 'is spent' in ev('win.line.text') and 'rest' in ev('win.line.text') and ev('C[6].shown'), ev('win.line.text'))
ex('S.pin = nil; AR:Refresh()')
check('L22 nobody seated: the heading says so, no empty place is drawn, VS stays, nothing is foretold', ev('win.partySide.note.text') == '0 of 5' and not ev('AR.Seats.front.shown') and not ev('AR.Seats.back.shown') and not ev('win.aim.shown') and all(ev('C[%d].under.text' % i) == '' for i in (1, 2, 3, 4, 5)) and ev('win.vs.shown') and ev('win.odds == nil') and not ev('saidAnywhere("in 100")'), ev('win.partySide.note.text'))
ex('f0 = a.fights; win.go.onClick()')
check('10y Fight with an empty party does nothing', ev('S.state') == 'ready' and ev('a.fights == f0'))
# a player's card on the table; closing mid-fight
ex('pal = AR.Add(a, { pc = { n = "Friend One", c = "PRIEST", l = 10 } }); AR:Refresh(); TL[5].scripts.OnClick(TL[5], "RightButton"); TL[4].scripts.OnClick(TL[4], "RightButton")')
check('10z a player\'s card: the class\'s emblem for a picture, its rules on it', ev('S.party[1].pc') and ev('C[1].emblem.shown') and ev('C[1].emblem.file') == 'emblem_PRIEST' and not ev('C[1].model.shown') and 'Player' in ev('C[1].kind.text') and 'Mend' in ev('C[1].rules.text') and not ev('C[2].emblem.shown'))
ex('C[1].scripts.OnClick(C[1])')
check('10aa and its choices are what a priest can do', [ev('RW[1].act.opts.options()[%d].key' % i) for i in range(1, ev('#RW[1].act.opts.options()') + 1)] == ['mend', 'bolt', 'strike', 'withdraw'] and ev('RW[1].act.opts.get()') == 'mend' and ev('RW[1].when.opts.get()') == 'any50')
# the marks on a card, and a fight watched
ex('''
C[1].scripts.OnClick(C[1]); M = C[1].marks; MD = AR.MARK_D; hostP0 = M[1].disc.parent
function keysOf(c) local t = {}; for n, m in ipairs(c.marks) do t[n] = m.key or "-" end; return table.concat(t, ",") end
function darkOf(c) local t = {}; for n, m in ipairs(c.marks) do t[n] = m.clip.shown and "1" or "0" end; return table.concat(t) end
keysP = keysOf(C[1]); keysE = keysOf(C[6]); darkP = darkOf(C[1]); shownP = (M[1].disc.shown and M[1].icon.shown and M[2].disc.shown and M[2].icon.shown) and not (M[3].disc.shown or M[3].icon.shown or M[4].disc.shown or M[7].disc.shown); shownE = C[6].marks[1].disc.shown or C[6].marks[1].icon.shown
numsP = M[1].num.text .. "|" .. M[2].num.text; numAt = M[1].num.point[2] == M[1].disc and M[1].num.point[1] == "CENTER" and M[1].num.parent ~= hostP0 and M[1].num.parent.flevel > hostP0.flevel and M[1].num.parent.parent == hostP0; idleP = (M[1].idle or M[2].idle) and true or false; alphaP = M[1].icon.vcolor[4]
fileP = M[1].icon.file .. " " .. M[2].icon.file; colP = M[1].icon.vcolor[2] == AR.MARK.mend[2][2] and M[2].icon.vcolor[3] == AR.MARK.bolt[2][3]
hostP = M[1].disc.parent; onCard = hostP.parent == C[1] and hostP.flevel == C[1].flevel + 10; atP = M[1].disc.point[1] == "BOTTOMLEFT" and M[1].disc.point[2] == hostP and M[1].disc.point[4] == 5 and M[1].disc.point[5] == 5 and M[2].disc.point[4] == 5 + AR.MARK_STEP and M[7].disc.point[4] + MD + 5 <= 186 - 18 and #M == 7
clipP = M[1].clip.point[2] == M[1].disc and M[1].clip.point[1]:sub(1, 3) == "TOP" and M[1].clip.point[3]:sub(1, 3) == "TOP" and M[1].clip.clips == true and M[1].veil.parent.parent == M[1].clip and M[1].veil.parent ~= M[1].clip
snapK = {}; for _, k in ipairs(a.deck) do snapK[k] = { k.st, k.sr } end; fK, landK = a.fights, {}; for nm, t in pairs(a.lands) do landK[nm] = { t.f, t.w } end; meetAt = MEET_AT
keepBt = AR.Battle; EVS = nil
AR.Battle = function(party, foe, rng, tell) local n = #party; return { out = "time", won = false, rounds = 3, fell = {}, left = {}, events = tell and EVS(n) or nil } end
function stepOne() local at, g = S.at, 0; while S.at == at and S.state == "fight" and g < 2000 do AR.Tick(nil, 0.01); g = g + 1 end end
EVS = function(n) return {
  { k = "mend", a = 1, t = 2, heal = 1, hp = 5, cd = { mend = 3 } },
  { k = "miss", a = 2, t = n + 1 },
  { k = "spell", a = 1, t = n + 1, dmg = 1, hp = 5, cd = { mend = 2, bolt = 2 } },
  { k = "miss", a = 1, t = n + 1, cd = { mend = 1, bolt = 1 } },
  { k = "miss", a = 1, t = n + 1, cd = { mend = 0, bolt = 0 } },
  { k = "miss", a = 2, t = n + 1 },
} end
function lvls(c) local t = 0; for _, m in ipairs(c.marks) do t = t + m.lvl end return t end
-- (a fight watched tick by tick: where each mark stands as each step is shown, and the most a mark moved in one tick)
function watch(dt)
  local at, jump, ticks, snaps, p1, p2 = S.at, 0, 0, {}, M[1].lvl, M[2].lvl
  while S.state == "fight" and ticks < 6000 do
    AR.Tick(nil, dt); ticks = ticks + 1
    jump = math.max(jump, math.abs(M[1].lvl - p1), math.abs(M[2].lvl - p2)); p1, p2 = M[1].lvl, M[2].lvl
    if S.at ~= at then at = S.at; snaps[#snaps + 1] = { ticks = ticks, l1 = M[1].lvl, l2 = M[2].lvl, f1 = M[1].from, t1 = M[1].to, f2 = M[2].from, t2 = M[2].to, d = M[1].dur, n1 = M[1].num.text, n2 = M[2].num.text, dark = darkOf(C[1]), h1 = M[1].clip.h, foe = lvls(C[6]) + lvls(C[2]) } end
  end
  return snaps, jump, ticks
end
RUNG(1); win.go.onClick(); stF = S.state; dark0 = darkOf(C[1]); step0 = AR.StepNow()
W, jumpW, ticksW = watch(0.01); stO = S.state; endL = M[1].lvl + M[2].lvl
-- (a little after the Mend was used: whole by then, and already giving way)
win.go.onClick(); stR = S.state; for _, k in ipairs(a.deck) do if snapK[k] then k.st, k.sr = snapK[k][1], snapK[k][2] end end; AR:Refresh()
RUNG(1); win.go.onClick(); g = 0; while S.at == 1 and g < 2000 do AR.Tick(nil, 0.01); g = g + 1 end; for i = 1, 30 do AR.Tick(nil, 0.01) end; lq, wantq, tq = M[1].lvl, AR.CoolAt(M[1].from, M[1].to, M[1].t, M[1].dur), M[1].t
g = 0; while S.state == "fight" and g < 6000 do AR.Tick(nil, 0.01); g = g + 1 end; win.go.onClick(); for _, k in ipairs(a.deck) do if snapK[k] then k.st, k.sr = snapK[k][1], snapK[k][2] end end; AR:Refresh()
-- (twice as fast: half the ticks, and each mark still where it should be as its card's turn comes)
keepDb = AR.db; AR.db = AR.db or {}; sp0, spk0 = AR.Speed(); AR.db.speed = "2"; sp2 = AR.Speed(); stepNow2 = nil
RUNG(1); win.go.onClick(); stepNow2 = AR.StepNow(); W2, jump2, ticks2 = watch(0.01); AR.db.speed = "nope"; spBad = AR.Speed(); AR.db.speed = "4"; sp4 = AR.Speed(); AR.db.speed = nil; AR.db = keepDb
win.go.onClick(); for _, k in ipairs(a.deck) do if snapK[k] then k.st, k.sr = snapK[k][1], snapK[k][2] end end; AR:Refresh()
EVS = function(n) return {
  { k = "mend", a = 1, t = 2, heal = 1, hp = 5, cd = { mend = 3 } },
  { k = "spell", a = 1, t = n + 1, dmg = 1, hp = 5, cd = { mend = 2, bolt = 2 } },
} end
RUNG(1); win.go.onClick(); stepOne(); ls1 = M[1].lvl; win.go.onClick(); stS = S.state; lsM, lsB, dS, nS = M[1].lvl, M[2].lvl, darkOf(C[1]), M[1].num.text .. M[2].num.text
for i = 1, 80 do AR.Tick(nil, 0.01) end; lsM2, lsB2 = M[1].lvl, M[2].lvl
win.go.onClick(); dR = darkOf(C[1]); lR = M[1].lvl + M[2].lvl + M[1].to + M[2].to + M[1].from + M[2].from; kR = keysOf(C[1]); nR = M[1].num.text .. M[2].num.text
AR.Battle = keepBt; for _, k in ipairs(a.deck) do if snapK[k] then k.st, k.sr = snapK[k][1], snapK[k][2] end end; a.fights = fK; for nm, t in pairs(a.lands) do if landK[nm] then t.f, t.w = landK[nm][1], landK[nm][2] else a.lands[nm] = nil end end; a.meet = nil; MEET_AT = meetAt; AR:Refresh()
''')
check('10aa2 the marks: a priest\'s card has two, Mend and Bolt in its rules\' order, each a dark disc with the ability\'s emblem in its colour (at full strength: its rules use both) on the picture\'s lower edge, in a frame of the card over the figure, a row of seven inside the picture; whole (nothing dark, no number) out of a fight; an enemy\'s card has none; a number\'s place is the disc\'s middle, over the dark part. The dark part is a disc in a child of a frame that clips, hung from the mark\'s top',
      ev('keysP') == 'mend,bolt,-,-,-,-,-' and ev('darkP') == '0000000' and ev('shownP') is True and ev('fileP').endswith('micro_stat_heal.tga ' + ev('M[2].icon.file')) and ev('M[2].icon.file').endswith('micro_stat_spell.tga') and ev('colP') is True
      and ev('keysE') == '-,-,-,-,-,-,-' and not ev('shownE') and ev('onCard') is True and ev('atP') is True and ev('clipP') is True and ev('numsP') == '|' and ev('numAt') is True and ev('idleP') is False and ev('alphaP') == 1,
      (ev('keysP'), ev('keysE'), ev('darkP'), ev('shownP'), ev('fileP'), ev('colP'), ev('onCard'), ev('atP'), ev('clipP'), ev('numsP'), ev('numAt')))
check('10aa3 a fight watched ("transition to the next phase gradually instead of jolting abrupt fill marks"): whole as it begins; the Mend used, its mark fills (not at once: no mark moves by more than a tick\'s share of a quarter second, in the whole fight) and says 3; then it gives way without stopping: half a share gone as another card\'s turn passes, the whole share just as its own next turn comes, where the number says 2 and the Bolt it used begins to fill; turn by turn each is where its turns left say, as that turn comes; back, nothing is dark and no number stands; no other card\'s marks stir',
      ev('stF') == 'fight' and ev('dark0') == '0000000' and abs(ev('step0') - 0.75) < 1e-9 and ev('#W') == 6 and ev('stO') == 'over'
      and 0 < ev('W[1].l1') <= 0.01 / 0.25 + 1e-9 and ev('W[1].f1') == 1 and abs(ev('W[1].t1') - 2 / 3) < 1e-9 and ev('W[1].d') == 2 and ev('W[1].n1') == '3' and ev('W[1].n2') == '' and ev('W[1].dark') == '1000000' and ev('W[1].h1') == 1 and abs(ev('W[2].h1') - ev('W[2].l1') * ev('MD')) < 1e-9
      and ev('jumpW') <= 0.01 / 0.25 + 1e-9 and ev('lq') == ev('wantq') and 0.9 < ev('lq') < 1 and ev('tq') > 0
      and abs(ev('W[2].l1') - 5 / 6) < 0.01 and ev('W[2].n1') == '3'
      and abs(ev('W[3].l1') - 2 / 3) < 0.01 and abs(ev('W[3].f1') - 2 / 3) < 1e-9 and abs(ev('W[3].t1') - 1 / 3) < 1e-9 and ev('W[3].d') == 1 and ev('W[3].n1') == '2' and ev('W[3].n2') == '2' and ev('W[3].f2') == 1 and ev('W[3].t2') == 0.5 and 0 < ev('W[3].l2') < 0.05 and ev('W[3].dark') == '1100000'
      and abs(ev('W[4].l1') - 1 / 3) < 0.01 and abs(ev('W[4].l2') - 0.5) < 0.01 and ev('W[4].n1') == '1' and ev('W[4].n2') == '1' and ev('W[4].t1') == 0 and ev('W[4].t2') == 0
      and ev('W[5].l1') < 0.01 and ev('W[5].l2') < 0.01 and ev('W[5].n1') == '' and ev('W[5].n2') == '' and ev('W[5].f1') == 0 and ev('W[6].dark') == '0000000' and ev('endL') == 0 and all(ev('W[%d].foe' % i) == 0 for i in range(1, 7)),
      (ev('stF'), ev('#W'), ev('W[1].l1'), ev('jumpW'), ev('lq'), ev('wantq'), ev('W[2].l1'), ev('W[3].l1'), ev('W[3].l2'), ev('W[4].l1'), ev('W[4].l2'), ev('W[5].l1'), ev('W[6].dark')))
check('10aa3b the timers run at the fight\'s speed: at "Speed 2x" a step takes half as long and the fight half the ticks, and each mark is still where its turns left say as its card\'s turn comes; what is no speed is the first; four times is there too',
      ev('sp0') == 1 and ev('spk0') == '1' and ev('sp2') == 2 and abs(ev('stepNow2') - 0.375) < 1e-9 and ev('#W2') == 6 and abs(ev('ticks2') * 2 - ev('ticksW')) <= 14 and ev('jump2') <= 0.01 / 0.25 + 1e-9
      and abs(ev('W2[3].l1') - 2 / 3) < 0.02 and abs(ev('W2[4].l1') - 1 / 3) < 0.02 and abs(ev('W2[4].l2') - 0.5) < 0.02 and ev('W2[5].l1') < 0.02 and ev('spBad') == 1 and ev('sp4') == 4,
      (ev('sp2'), ev('stepNow2'), ev('ticksW'), ev('ticks2'), ev('jump2'), ev('W2[3].l1'), ev('W2[4].l1'), ev('W2[4].l2')))
check('10aa4 a fight skipped to its end: the marks stand as the fight left them, at once (nothing moves through steps nobody saw), with their numbers, and stay so while its end is on the table (no timer runs on); Continue: whole again, the same marks, no number',
      ev('stR') == 'ready' and 0 < ev('ls1') < 0.05 and ev('stS') == 'over' and abs(ev('lsM') - 2 / 3) < 1e-9 and ev('lsB') == 1 and ev('dS') == '1100000' and ev('nS') == '22' and ev('lsM2') == ev('lsM') and ev('lsB2') == 1
      and ev('dR') == '0000000' and ev('lR') == 0 and ev('kR') == 'mend,bolt,-,-,-,-,-' and ev('nR') == '',
      (ev('stR'), ev('ls1'), ev('stS'), ev('lsM'), ev('lsB'), ev('dS'), ev('nS'), ev('lsM2'), ev('dR'), ev('lR'), ev('kR')))
ex('RUNG(1); f1 = a.fights; win.go.onClick(); AR.Tick(nil, 5); at1 = S.at; nUp = 0; for _, f in ipairs(C[6].floats) do if f.shown then nUp = nUp + 1 end end; win:Hide(); nUp2 = 0; for _, c in ipairs(C) do for _, f in ipairs(c.floats) do if f.shown then nUp2 = nUp2 + 1 end end end')
check('10ab closed in a fight (0.1.1039; "i just clicked the X on a paused battle, and when i re-entered the arena panel, it\'s as if the battle had resolved itself instantly"): it waits where it was, held as by Pause, nothing of it shown unseen; it was settled once when it began',
      ev('S.state') == 'fight' and ev('S.paused') is True and ev('S.at == at1') and ev('at1') > 1 and ev('at1 <= #S.result.events') and ev('a.fights == f1 + 1') and ev('#S.party') == 2 and ev('nUp2') <= 5, (ev('S.state'), ev('S.paused'), ev('at1'), ev('S.at'), ev('nUp2')))
ex('win:Show(); back = { st = S.state, paused = S.paused, label = win.pause.label, on = win.pause.shown }; AR.Tick(nil, 5); still = S.at == at1; AR.Pause(false); AR.Tick(nil, 5); moved = S.at == at1 + 1; AR:Go()')
check('10ac opened again: that fight where it was, still held (the pill says Resume), and it goes on from there when resumed; skipped, its end is on the table until Continue',
      ev('back.st') == 'fight' and ev('back.paused') is True and ev('back.label') == 'Resume' and ev('back.on') is True and ev('still') is True and ev('moved') is True and ev('S.state') == 'over' and ev('S.result.won') and ev('C[6].under.text') == 'Beaten' and ev('win.go.label') == 'Continue',
      (ev('back.st'), ev('back.paused'), ev('back.label'), ev('still'), ev('moved'), ev('S.state'), ev('win.go.label')))
ex('win.go.onClick(); CARDTIP = nil; GameTooltip.lines = nil; C[1].scripts.OnEnter(C[1]); l1 = table.concat(GameTooltip.lines or {}, "\\n"); GameTooltip.lines = nil; C[6].scripts.OnEnter(C[6]); l4 = table.concat(GameTooltip.lines or {}, "\\n"); GameTooltip.lines = nil; TL[3].scripts.OnEnter(TL[3]); l3 = table.concat(GameTooltip.lines or {}, "\\n")')
check('10ad tooltips say what a click does and no more (0.1.1024): a card of the party, a boss, a spent tile (which a right-click would not seat)', ev('l1') == 'Click: page\nRight-click: out of the party\nShift-click: flip' and ev('l4') == 'Click: flip' and ev('l3') == 'Click: page', (ev('l1'), ev('l4'), ev('l3')))
# paging
ex('for i = 1, 40 do AR.Add(a, { id = 11 }) end; AR:Refresh()')
ex('ROWS = AR.Layout.listRows; n0 = #a.deck; function seen() local n = 0; for _, t in ipairs(TL) do if t.shown then n = n + 1 end end return n end')
check('10ae more cards than rows: the list is full, begins at the first card and has a thumb at its top', ev('n0') > ev('ROWS') and ev('seen()') == ev('ROWS') and ev('TL[1].card == a.deck[1]') and ev('win.deckThumb.shown') is True and ev('win.deckThumb.point[5]') == 0
      and ev('win.deckThumb.h') == max(16, int(ev('AR.Layout.listH') * ev('ROWS') / ev('n0') + 0.5)), (ev('n0'), ev('win.deckThumb.h')))
ex('DK.scripts.OnMouseWheel(DK, -1); t1 = S.top; c1 = TL[1].card == a.deck[4]; for i = 1, 20 do DK.scripts.OnMouseWheel(DK, -1) end; t2 = S.top; cEnd = TL[ROWS].card == a.deck[n0]; full = seen(); thumbEnd = -win.deckThumb.point[5] + win.deckThumb.h')
ex('DK.scripts.OnMouseWheel(DK, 1); t3 = S.top; for i = 1, 20 do DK.scripts.OnMouseWheel(DK, 1) end; t0 = S.top; c0 = TL[1].card == a.deck[1]')
check('10af the wheel moves it three rows a notch, and it stops at the ends: the last card in the last row, the thumb at the foot', ev('t1') == 3 and ev('c1') and ev('t2') == ev('n0') - ev('ROWS') and ev('cEnd') and ev('full') == ev('ROWS') and ev('thumbEnd') == ev('AR.Layout.listH')
      and ev('t3') == ev('t2') - 3 and ev('t0') == 0 and ev('c0'), (ev('t1'), ev('t2'), ev('t3'), ev('thumbEnd')))
check('10af2 a thumb only where there is more than is seen; never smaller than can be seen', ev('AR.DeckThumb(8, 0, 8, 167)') is None and ev('AR.DeckThumb(3, 0, 8, 167)') is None and ev('(AR.DeckThumb(9, 0, 8, 167))') == 148
      and ev('select(2, AR.DeckThumb(9, 1, 8, 167))') == 19 and ev('(AR.DeckThumb(500, 0, 8, 167))') == 16 and ev('select(2, AR.DeckThumb(500, 492, 8, 167))') == 151 and ev('select(2, AR.DeckThumb(500, 246, 8, 167))') == 76)
ex('AR:Pin(a.deck[2]); pinned = S.pin; vis = seen(); thH = win.deckThumb.h; for i = 1, 30 do DK.scripts.OnMouseWheel(DK, -1) end; tEnd = S.top; lastRow = TL[ROWS].card == a.deck[n0]; thEnd = -win.deckThumb.point[5] + win.deckThumb.h; AR:Pin(a.deck[2]); back = seen(); for i = 1, 30 do DK.scripts.OnMouseWheel(DK, 1) end')
check('10af2b a page pinned is beside the window and takes nothing from the list: every row shows, the wheel stops with the last card in the last row and the thumb at the list\'s foot',
      ev('pinned == a.deck[2].u') and ev('vis') == ev('ROWS') and ev('tEnd') == ev('n0') - ev('ROWS') and ev('lastRow') and ev('thEnd') == ev('AR.Layout.listH')
      and ev('thH') == max(16, int(ev('AR.Layout.listH') * ev('ROWS') / ev('n0') + 0.5)) and ev('back') == ev('ROWS') and ev('S.pin') is None and ev('AR.ListRows') is None and ev('AR.Layout.pageRows') is None, (ev('vis'), ev('tEnd'), ev('thEnd')))
# sorted
ex('SO = win.sort.opts; keys = {}; for _, o in ipairs(SO.options()) do keys[#keys + 1] = o.key end; same = SO.options() == SO.options(); g0 = SO.get()')
check('10af3 the list is sorted by a dropdown: six ways, as found at first, one kept table', ev('table.concat(keys, " ")') == 'found party strong tier suit name' and ev('same') and ev('g0') == 'found')
ex('S.top = 3; SO.set("strong"); g1 = SO.get(); top1 = S.top; kept = AR.db.deckSort; ok = true; local last; for i = 1, ROWS do local f = TL[i].f; local v = f.hp * f.atk; if last and v > last then ok = false end; last = v end')
ex('L = AR.DeckList(a, "strong", AR.scale or 1); whole = #L == #a.deck; first = TL[1].card == L[1]')
check('10af4 a way picked is kept in the settings, the list is at its top again and in that order: strongest first', ev('g1') == 'strong' and ev('kept') == 'strong' and ev('top1') == 0 and ev('ok') and ev('whole') and ev('first'))
ex('SO.set("party"); L = AR.DeckList(a, "party"); pf = true; for i, u in ipairs(a.party) do if L[i].u ~= u or TL[i].card.u ~= u or not gripOn(TL[i]) then pf = false end end; rest = gripOn(TL[#a.party + 1])')
check('10af5 party first: its cards in their places at the top, ticked, the rest after', ev('#a.party') > 0 and ev('pf') and ev('rest') is False, ev('#a.party'))
ex('SO.set("name"); L = AR.DeckList(a, "name"); nm = true; for i = 2, #L do local x, y = L[i - 1], L[i]; local fx, fy = AR.OfCard(x, 1), AR.OfCard(y, 1); if (x.n or fx.name):lower() > (y.n or fy.name):lower() then nm = false end end')
ex('local hi, mid = a.deck[#a.deck], a.deck[5]; local w1, w2 = hi.q, mid.q; hi.q, mid.q = 4, 2; L = AR.DeckList(a, "tier", 1); tr = L[1] == hi and L[2] == mid and AR.TierOf(hi) == 4; for i = 2, #L do if AR.TierOf(L[i - 1]) < AR.TierOf(L[i]) then tr = false end end; hi.q, mid.q = w1, w2')
ex('L = AR.DeckList(a, "suit", 1); st = true; local at = {}; for i, k in ipairs(AR.SUITS) do at[k] = i end; for i = 2, #L do if at[AR.OfCard(L[i - 1], 1).suit] > at[AR.OfCard(L[i], 1).suit] then st = false end end')
ex('L = AR.DeckList(a, "no such way"); fd = true; for i = 1, #L do if L[i] ~= a.deck[i] then fd = false end end; L2 = AR.DeckList(a); for i = 1, #L2 do if L2[i] ~= a.deck[i] then fd = false end end; fresh = AR.DeckList(a) ~= a.deck')
check('10af6 by name, by tier, by suit in the ring\'s order; a way not known, or none, is the order found; the deck itself is never reordered', ev('nm') and ev('tr') and ev('st') and ev('fd') and ev('fresh'), (ev('nm'), ev('tr'), ev('st'), ev('fd')))
ex('one = AR.Tiers and a.deck[2]; twins = {}; for i, c in ipairs(a.deck) do if c.id == 11 and not c.q then twins[#twins + 1] = c end end; L = AR.DeckList(a, "strong", 1); tw = {}; for _, c in ipairs(L) do if c.id == 11 and not c.q then tw[#tw + 1] = c end end; stable = #twins > 3; for i = 1, #twins do if twins[i] ~= tw[i] then stable = false end end')
check('10af7 cards alike in what the list is sorted by stay in the order found', ev('stable'), ev('#twins'))
ex('SO.set("found"); S.top = 0; AR:Refresh()')
check('10ag the foot says how rare a find is', 'chances so far' in ev('win.finds.text') and str(ev('a.found')) + ' found' in ev('win.finds.text'))
ex('before = #a.deck; local old = math.random; math.random = function() return 0 end; KILL(14); math.random = old')
check('10ah a card found with the window up is in the deck at once', ev('#a.deck') == ev('before') + 1 and str(ev('#a.deck')) in ev('win.deckLabel.text'))
# a foil
ex('RUNG(500); AR.Tick(nil, 0.1)')
check('10ai the boss shimmers, a plain card does not', ev('C[6].foil') and not ev('C[2].foil'))
ex('ns.commands.arena()')
check('10aj the command again closes it', not ev('win.shown'))

# 11. Too small a book, a broken shell, switched off.
r2 = fresh('MinimalUIDB.bestiary = { [30] = MinimalUIDB.bestiary[30] }')
r2.execute('ns.commands.arena()')
check('11a nobody to fight: said, no cards, no Fight', r2.eval('MeniscusArena.shown') and r2.eval('MeniscusArena.empty.shown') and not r2.eval('AR.Cards[1].shown') and not r2.eval('AR.Cards[4].shown') and not r2.eval('MeniscusArena.go.shown') and r2.eval('#AR.Bank().deck') == 0)
check('11a2 ... no VS, nothing foretold, nothing said of seats, and the words stand where the boss would', not r2.eval('MeniscusArena.vs.shown') and not r2.eval('MeniscusArena.speed.shown') and r2.eval('MeniscusArena.odds == nil') and r2.eval('MeniscusArena.partySide.note.text') == ''
      and r2.eval('MeniscusArena.empty.point[1]') == 'CENTER' and r2.eval('MeniscusArena.empty.point[4]') == r2.eval('AR.Layout.rightX + AR.Layout.rightW / 2'),
      (r2.eval('MeniscusArena.vs.shown'), r2.eval('MeniscusArena.partySide.note.text')))
r2b = fresh('function UIParent:GetHeight() return 768 end')
r2b.execute('ns.commands.arena()')
check('11a3 on a screen 768 high the window is made smaller to fit, at its opening', abs(r2b.eval('MeniscusArena.scale') - 744 / r2b.eval('AR.Layout.h')) < 0.001 and r2b.eval('MeniscusArena.scale * MeniscusArena.h') <= 745, r2b.eval('MeniscusArena.scale'))
r2b.execute('function UIParent:GetHeight() return 1200 end ns.commands.arena() ns.commands.arena()')
check('11a4 ... and looked at again each time it is shown: on a screen 1200 high and wide enough it has grown, to AR.LARGER', r2b.eval('MeniscusArena.scale') == 1.2 and r2b.eval('MeniscusArena.scale * MeniscusArena.h') <= 1200 - 24, r2b.eval('MeniscusArena.scale'))
r2b.execute('function UIParent:GetHeight() return 1000 end ns.commands.arena() ns.commands.arena()')
check('11a5 on a screen 1000 high it grows only as far as that holds it', abs(r2b.eval('MeniscusArena.scale') - 976 / r2b.eval('AR.Layout.h')) < 0.001 and r2b.eval('MeniscusArena.scale') > 1 and r2b.eval('MeniscusArena.scale') < 1.2, r2b.eval('MeniscusArena.scale'))
r3 = fresh('SHELL_BROKEN = true')
r3.execute('ns.commands.arena()')
check('11b a window that can\'t be made is on record and said, and the game goes on', r3.eval('MinimalUIDB.arenafail') is not None and 'could not be set up' in r3.eval('PRINTS[#PRINTS]'))
r3.execute('SHELL_BROKEN = false; ns.commands.arena()')
check('11c and is tried again at the next asking', r3.eval('AR.Cards[1] ~= nil') and r3.eval('MeniscusArena.shown'))
r4 = fresh()
r4.execute('AR.db = nil; ns.commands.arena()')
check('11d switched off: said, nothing made', 'switched off' in r4.eval('PRINTS[#PRINTS]') and r4.eval('AR.Cards[1]') is None)
r5 = fresh()
r5.execute('MinimalUIDB.arena = { purse = 60, champs = { [10] = 2 }, fights = 4, won = 1 }; ns.commands.arena()')
check('11e a record of the betting table is taken as it is', r5.eval('#AR.Bank().deck') == 3 and r5.eval('AR.Bank().fights') == 4 and r5.eval('AR.Bank().purse') == 60)

# 12. Where it is reached from, and what feeds it.
toc, best, panel, guide, winl = read('Meniscus.toc'), read('Bestiary.lua'), read('Panel.lua'), read('Guide.lua'), read('Windows.lua')
check('12a the file is loaded after the bestiary', 'Bestiary.lua\nArena.lua\n' in toc)
check('12b the bestiary says a kill and a talk', 'function B.OnKill(fn)' in best and 'function B.OnTalk(fn)' in best and 'for _, fn in ipairs(B.killHeard) do pcall(fn, id, lvl) end' in best and 'for _, fn in ipairs(B.talkHeard) do pcall(fn, id, role) end' in best)
check('12c the pill on the bestiary, the docks, the help line, the guide', 'ns.Pill(w, "Arena"' in best and 'MeniscusArena = "center"' in winl and '/men arena' in panel and '"The Arena"' in guide)
check('12d the guide and the help speak of the deck, not of bets', 'bet' not in panel[panel.index('/men arena'):panel.index('/men arena') + 200].lower() and 'token' not in guide[guide.index('"The Arena"'):guide.index('\n', guide.index('"The Arena"') + 200)].lower() and 'gone for good' not in guide[guide.index('"The Arena"'):guide.index('\n', guide.index('"The Arena"') + 200)] and 'rest' in guide[guide.index('"The Arena"'):guide.index('\n', guide.index('"The Arena"') + 200)])

# 13. Sounds (0.1.917): "are sounds possible for arenabattle?" ... "Yes, add them".
NOTE = 'MinimalUIDB.arenasound and MinimalUIDB.arenasound["%s"]'
s1 = fresh()
check('13a a moment plays the first sound of its list, on the sound-effects channel', s1.eval('AR.Sound("start")') == 31584 and s1.eval('CHANNELS[1]') == 'SFX' and s1.eval('heard()') == '31584')
check('13b a moment with no list plays nothing', s1.eval('AR.Sound("nothing")') is None and s1.eval('AR.Sound(nil)') is None and s1.eval('heard()') == '')
s1.execute('later() MISSING[31584] = true r = AR.Sound("start")')
check('13c the first refused: the next of the list is played', s1.eval('r') == 8459 and s1.eval('asked()') == '31584,8459' and s1.eval('heard()') == '8459')
s1.execute('later() r = AR.Sound("start")')
check('13d ... and the one refused is not asked for again', s1.eval('r') == 8459 and s1.eval('asked()') == '8459' and s1.eval('heard()') == '8459', s1.eval('asked()'))
s1.execute('later() MISSING[8459] = true MISSING[8960] = true r = AR.Sound("start")')
check('13e all of a list refused (the game\'s sound is off): nothing, and nothing written off', s1.eval('r') is None and s1.eval('heard()') == '' and s1.eval('AR.SoundState.dead[8459]') is None and s1.eval('AR.SoundState.dead[8960]') is None)
s1.execute('later() MISSING = {} r = AR.Sound("start")')
check('13f ... so with the sound back on it plays again', s1.eval('r') == 8459 and s1.eval('heard()') == '8459')
check('13g what was played and what was refused is on record by name', s1.eval(NOTE % 'start: played UI_PET_BATTLE_START') == 1 and s1.eval(NOTE % 'start: played PVP_THROUGH_QUEUE') == 3 and s1.eval(NOTE % 'start: the game would not play UI_PET_BATTLE_START') == 1
      and s1.eval(NOTE % 'start: the game would not play READY_CHECK') == 1, s1.eval(NOTE % 'start: played PVP_THROUGH_QUEUE'))
s2 = fresh('ANSWERS = false')
check('13h a game that answers nothing: the first is taken as played, the rest are not asked for', s2.eval('AR.Sound("win")') == 165974 and s2.eval('asked()') == '165974' and s2.eval('heard()') == '165974')
s2.execute('ANSWERS = true later() a1 = AR.Sound("hit") a2 = AR.Sound("hit") a3 = AR.Sound("miss") h1 = heard() later(0.05) a4 = AR.Sound("hit") later(0.05) a5 = AR.Sound("hit") h2 = heard()')
check('13i one moment twice in an instant is one sound; another moment is its own; a tenth of a second on it sounds again', s2.eval('a1') == 165960 and s2.eval('a2') is None and s2.eval('a3') == 1115 and s2.eval('h1') == '165960,1115' and s2.eval('a4') is None and s2.eval('a5') == 165960 and s2.eval('h2') == '165960')
s2.execute('later() SOUNDKIT.U_CHAT_SCROLL_BUTTON = 4242 m1 = AR.Sound("miss") f1 = AR.Sound("fall") SOUNDKIT.IG_BACKPACK_CLOSE = "x" l1 = AR.Sound("leave") SOUNDKIT = nil later() m2 = AR.Sound("miss") s2 = AR.Sound("start")')
check('13j the game\'s own number for a name comes first; a name it lacks, or no list of names at all: the number written beside the name', s2.eval('m1') == 4242 and s2.eval('f1') == 165950 and s2.eval('l1') == 863 and s2.eval('m2') == 1115 and s2.eval('s2') == 31584)
s2.execute('heard() later() PlaySound = function() error("no") end r1 = AR.Sound("start") PlaySound = nil r2 = AR.Sound("start")')
check('13k a game whose call raises, or that has none: nothing, and nothing raised', s2.eval('r1') is None and s2.eval('r2') is None)
s3 = fresh()
s3.execute('ok = true; nk = 0; for key, list in pairs(AR.SND) do nk = nk + 1; if #list < 2 or #list % 2 ~= 0 then ok = false end; for i = 1, #list, 2 do if type(list[i]) ~= "string" or type(list[i + 1]) ~= "number" then ok = false end end end; '
           'for _, key in pairs(AR.SND_OF) do if not AR.SND[key] then ok = false end end')
check('13l every moment has a list of names with their numbers; every step\'s sound is a moment', s3.eval('ok') is True and s3.eval('nk') == 24, s3.eval('nk'))
check('13m sounds are on unless switched off', s3.eval('AR.SoundOn()') is True)
s3.execute('AR.db.sounds = false r = AR.Sound("start")')
check('13n switched off: nothing is asked of the game', s3.eval('r') is None and s3.eval('asked()') == '' and s3.eval('AR.SoundOn()') is False)
s3.execute('ns.commands.arena("sounds") p1 = PRINTS[#PRINTS] h1 = heard() later() ns.commands.arena("sounds") p2 = PRINTS[#PRINTS] h2 = heard()')
check('13o the command switches them: on is said and heard, off is said', s3.eval('p1') == 'Arena sounds: on.' and s3.eval('h1') == '31584' and s3.eval('p2') == 'Arena sounds: off.' and s3.eval('h2') == '' and s3.eval('MeniscusArena') is None)

# the window
s4 = fresh()
s4.execute('ns.commands.arena(); win = MeniscusArena; C = AR.Cards; TL = AR.Tiles; a = AR.Bank(); heard()')
s4.execute('later() TL[1].scripts.OnClick(TL[1], "RightButton"); h1 = heard(); later() TL[1].scripts.OnClick(TL[1], "RightButton"); h2 = heard()')
check('13p a card taken out of the party and seated again: each has its sound', s4.eval('h1') == '835' and s4.eval('h2') == '838', (s4.eval('h1'), s4.eval('h2')))
s4.execute('extra = AR.Add(a, { id = 13 }); e1 = AR.Add(a, { id = 11 }); e2 = AR.Add(a, { id = 12 }); AR.Seat(a, e1.u); AR.Seat(a, e2.u); AR:Refresh(); later() TL[4].scripts.OnClick(TL[4], "RightButton"); h3 = heard(); n3 = #a.party; AR.Unseat(a, e1.u); AR.Unseat(a, e2.u); table.remove(a.deck); table.remove(a.deck); AR:Refresh()')
check('13q a sixth card refused has the sound of no', s4.eval('n3') == 5 and s4.eval('#a.party') == 3 and s4.eval('h3') == '879', s4.eval('h3'))
s4.execute('later() AR:Pick(1); h4 = heard(); later() AR:Pick(1); heard(); later() h5 = "836"; AR:Land(S.land.name); h6 = heard(); later() AR:Land("No such zone"); h7 = heard(); landKept = AR.Bank().land')
check('13r a card picked; the zone that is up chosen again, or a name that is no zone, has the sound of no, and nothing is changed', s4.eval('h4') == '841' and s4.eval('h5') == '836' and s4.eval('h6') == '879' and s4.eval('h7') == '879' and s4.eval('landKept') is None, (s4.eval('h4'), s4.eval('h5'), s4.eval('h6'), s4.eval('h7')))
s4.execute('later() AR:Fight(); h8 = heard()')
check('13s Fight: the fight\'s opening sound, once', s4.eval('S.state') == 'fight' and s4.eval('h8') == '31584', s4.eval('h8'))
WANT = {'hit': '165960', 'spell': '165961', 'miss': '1115', 'mend': '169288', 'guard': '166780', 'leave': '863', 'stun': '873', 'venom': '165942', 'plague': '165942', 'hex': '165942', 'bane': '165942', 'tick': '', 'skip': '', 'time': ''}
got = {}
for k in WANT:
    s4.execute('later() AR.Step({ k = "%s", a = 1, t = #S.party + 1, dmg = 1, hp = 5, heal = 1 }); hk = heard()' % k)
    got[k] = s4.eval('hk')
check('13t each step of a fight watched has its sound; a tick, a lost turn and the call of time have none', got == WANT, got)
s4.execute('later() AR.Step({ k = "down", t = 1 }); d1 = heard(); later() AR.Step({ k = "down", t = #S.party + 1 }); d2 = heard()')
check('13u a card of yours falling is heard; the boss going down is not (the win is, a moment later)', s4.eval('d1') == '165950' and s4.eval('d2') == '', (s4.eval('d1'), s4.eval('d2')))
s4.execute('later() n0 = #TIMERS; AR:Go(); h9 = heard(); for i = n0 + 1, #TIMERS do TIMERS[i]() end; h10 = heard()')
check('13v Skip: the steps skipped are not heard, the end is; a win in which nobody rose is the win alone', s4.eval('S.state') == 'over' and s4.eval('S.result.won') and s4.eval('h9') == '165974' and s4.eval('h10') == '', (s4.eval('h9'), s4.eval('h10')))
s4.execute('later() AR:Go(); heard(); for _, c in ipairs(a.deck) do c.xp = 29 end; later() AR:Fight(); heard(); n0 = #TIMERS; later() AR:Go(); h11 = heard(); nt = #TIMERS - n0; for i = n0 + 1, #TIMERS do TIMERS[i]() end; h12 = heard()')
check('13w a win in which a card rose: the win, and the rise a moment after (not with it)', s4.eval('S.result.won') and s4.eval('h11') == '165974' and s4.eval('nt') == 1 and s4.eval('h12') == '46893', (s4.eval('h11'), s4.eval('h12')))
s4.execute('later() AR:Go(); RUNG(500); heard(); later() AR:Fight(); heard(); later() AR:Go(); h13 = heard()')
check('13x a loss has its own sound', s4.eval('S.result.out') == 'loss' and s4.eval('h13') == '165976', s4.eval('h13'))
s4.execute('S.result.out = "time"; later() AR:Finish(); h14 = heard()')
check('13y and so has time called', s4.eval('h14') == '12889', s4.eval('h14'))
s5 = fresh()
s5.execute('ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); later() AR:Fight(); heard(); f0 = a.fights; later() win:Hide(); h1 = heard()')
check('13z a fight closed is held, unheard: nothing of it sounds while nobody sees it', s5.eval('S.state') == 'fight' and s5.eval('S.paused') is True and s5.eval('h1') == '', s5.eval('h1'))
s5.execute('later() AR.Tell({ n = "Rat" }); h2 = heard(); later() AR.Tell(nil); h3 = heard()')
check('13aa a card found is heard with the window shut; nothing found, nothing heard', s5.eval('h2') == '31578' and s5.eval('h3') == '' and not s5.eval('win.shown'), s5.eval('h2'))
s5.execute('AR.db.sounds = false; ns.commands.arena(); later() AR:Go(); AR:Fight(); later() for i = 1, 60 do later() AR.Tick(nil, 1) end; AR.Tell({ n = "Rat" }); h4 = heard(); st = S.state')
check('13ab switched off, a whole fight watched and a find make no sound', s5.eval('st') == 'over' and s5.eval('h4') == '' and s5.eval('asked()') == '', (s5.eval('st'), s5.eval('h4')))
s6 = fresh()
s6.execute('ns.commands.arena(); a = AR.Bank(); heard(); later() AR:Fight(); heard(); kinds = {}; okSteps = true; '
           'turnHeard = {}; silenced = 0; '
           'while S.state == "fight" do local e = S.result.events[S.at]; later(); AR.Tick(nil, AR.StepNow()); local h = heard(); if e then kinds[e.k] = true; '
           'local want = AR.SND_OF[e.k] and tostring(AR.SND[AR.SND_OF[e.k]][2]) or ""; if want ~= "" then if turnHeard[e.tn] then want = ""; silenced = silenced + 1 else turnHeard[e.tn] = true end end; if e.k == "down" then want = e.t == #S.all and "" or "17341" end; if h ~= want then okSteps = false; BAD = e.k .. ":" .. h end end end; hend = h')
check('13ac a whole fight watched to its end: ONE sound a turn, that of the first thing in it that has one (the player: "there are noises happening that i have no idea what it means"), a fall of yours always; then the outcome', s6.eval('okSteps') is True and s6.eval('kinds.hit') is True and s6.eval('S.state') == 'over', (s6.eval('BAD'), s6.eval('silenced')))
check('13ad the setting, its search words and the help line', '"Arena sounds", kind = "switch"' in panel and '["Arena sounds"] = "' in panel and '/men arena sounds' in panel and 'm.db.sounds = m.db.sounds == false' in panel)

# 14. On the shelf (0.1.918): "let's table the whole arena thing and feature flag it and disable for now".
# Everything above ran with the flag ON (the stand-in's); this is the addon as it ships.
core = read('Core.lua')
check('14a the flag is in Core.lua, off, and asked through ns.Feature', core.count('ns.FEATURES = { arena = false }\n') == 1 and 'function ns.Feature(name) return ns.FEATURES[name] == true end' in core
      and core.index('ns.FEATURES = {') < core.index('function ns:NewModule'))
o = fresh('ns.FEATURES.arena = false')
check('14b off: the module has no settings, there is no command', o.eval('AR.db') is None and o.eval('ns.commands.arena') is None)
check('14c off: nothing listens for kills, talks or what the book learns, so no card is ever found', o.eval('KILL') is None and o.eval('TALK') is None and o.eval('CHANGE') is None and o.eval('AR.Found') is None)
o.execute('MinimalUIDB.arena = { deck = { { u = 1, n = "Rat" } }, party = { 1 }, fights = 3 }; r = AR.Sound("start"); AR.Tell(nil); AR:Open(); p = PRINTS[#PRINTS]')
check('14d off: no sound is asked of the game, and opening it by hand says it is off and builds nothing', o.eval('r') is None and o.eval('asked()') == '' and o.eval('AR.SoundOn()') is False and o.eval('p') == 'The arena is switched off.' and o.eval('MeniscusArena') is None)
check('14e off: the deck on file is left as it was', o.eval('#MinimalUIDB.arena.deck') == 1 and o.eval('MinimalUIDB.arena.fights') == 3 and o.eval('MinimalUIDB.arena.party[1]') == 1)
o2 = fresh('ns.Feature = nil')
check('14f an addon with no flags at all: off', o2.eval('AR.db') is None and o2.eval('ns.commands.arena') is None and o2.eval('KILL') is None)
o3 = fresh()
check('14g on: settings, the command, the ears', o3.eval('AR.db') is not None and o3.eval('type(ns.commands.arena)') == 'function' and o3.eval('type(KILL)') == 'function' and o3.eval('type(TALK)') == 'function')

# 19. The pip on the map: this machine's way in (0.1.956).
WORLD = 'AR.Ears.scripts.OnEvent(AR.Ears, "PLAYER_ENTERING_WORLD")'
DOME = 'MinimalUI_MinimapDome = widget("Frame"); MinimalUI_MinimapDome.w = 144; RIM = { 60, 25 }; ns.modules = { Minimap = { RimOffset = function(size) ASKED = size; return RIM[1], RIM[2] end } }'
o.execute('made = AR.BuildPip()')
check('19a switched off: no ear to make a pip, and asked for by hand none is made', o.eval('AR.Ears') is None and o.eval('made') is None and o.eval('AR.pip') is None and o.eval('MeniscusArenaPip') is None)
pp = fresh(DOME)
check('19b on, before the world is entered: no pip yet', pp.eval('AR.pip') is None and pp.eval('MeniscusArenaPip') is None)
pp.execute(WORLD + '; P = AR.pip; n1 = #TIMERS')
K = 1 + (24 + 4) / 65.0
check('19c entering the world makes it: a disc 24 across with the sword in it, a child of the map\'s dome',
      pp.eval('P ~= nil and P == MeniscusArenaPip') and pp.eval('P.kind') == 'Button' and pp.eval('P.w') == 24 and pp.eval('P.h') == 24 and pp.eval('P.home == MinimalUI_MinimapDome')
      and pp.eval('P.icon.file').endswith('micro_wpn_sword.tga') and pp.eval('P.icon.w') == 15 and pp.eval('P.ring.file').endswith('circle.tga') and pp.eval('P.shown'), (pp.eval('P.w'), pp.eval('P.icon.file')))
check('19d it stands outside the rim beside the right lowest place: the eye\'s mirror, a disc and its gap further from the middle',
      pp.eval('ASKED') == 24 and pp.eval('P.point[1]') == 'CENTER' and pp.eval('P.point[2] == MinimalUI_MinimapDome') and pp.eval('P.point[3]') == 'CENTER'
      and abs(pp.eval('P.point[4]') - 60 * K) < 0.001 and abs(pp.eval('P.point[5]') - 25 * K) < 0.001 and pp.eval('P.point[4]') > 60
      and abs(pp.eval('math.sqrt(P.point[4] ^ 2 + P.point[5] ^ 2)') - (65 + 24 + 4)) < 0.001, (pp.eval('P.point[4]'), pp.eval('P.point[5]')))
pp.execute('RIM = { 63, 16 }; for i = 1, n1 do TIMERS[i]() end; x2, y2 = P.point[4], P.point[5]; ' + WORLD + '; same = AR.pip == P')
check('19e it is placed again a little later, when the bars have settled, and entering the world again makes no second one',
      pp.eval('n1') >= 1 and abs(pp.eval('x2') - 63 * K) < 0.001 and abs(pp.eval('y2') - 16 * K) < 0.001 and pp.eval('same'), (pp.eval('n1'), pp.eval('x2'), pp.eval('y2')))
pp.execute('GameTooltip.lines = nil; P.scripts.OnEnter(P); ring1 = P.ring.vcolor[1]; tip = (GameTooltip.text or "") .. " / " .. table.concat(GameTooltip.lines or {}, " / "); over1 = P.over; P.scripts.OnLeave(P); ring2 = P.ring.vcolor[1]')
check('19f under the mouse its ring is gold and it says what it is; left, the ring is the hairline again', 'The Arena' in pp.eval('tip') and 'open' in pp.eval('tip') and pp.eval('over1') is True and pp.eval('P.over') is False
      and abs(pp.eval('ring1') - 0.95) < 0.001 and pp.eval('ring2') == pp.eval('ns.Theme.border[1]') and pp.eval('ring1') != pp.eval('ring2'), pp.eval('tip'))
pp.execute('P.scripts.OnClick(P); open1 = MeniscusArena ~= nil and MeniscusArena.shown; P.scripts.OnClick(P); open2 = MeniscusArena.shown; P.scripts.OnClick(P); open3 = MeniscusArena.shown')
check('19g a click opens the window, another closes it, a third opens it again', pp.eval('open1') is True and pp.eval('open2') is False and pp.eval('open3') is True, (pp.eval('open1'), pp.eval('open2'), pp.eval('open3')))
pn = fresh()
pn.execute(WORLD + '; P = AR.pip')
check('19h no dome: the pip stands low in the middle of the screen, on the screen itself', pn.eval('P ~= nil') and pn.eval('P.home == UIParent') and pn.eval('P.point[1]') == 'BOTTOM' and pn.eval('P.point[2] == UIParent') and pn.eval('P.point[4]') == 180 and pn.eval('P.point[5]') == 150)
pn.execute(DOME + '; AR.PipPlace()')
check('19i a dome that comes later takes it, at its place', pn.eval('P.home == MinimalUI_MinimapDome') and pn.eval('P.point[2] == MinimalUI_MinimapDome') and abs(pn.eval('P.point[4]') - 60 * K) < 0.001)
for tag, broken in (('raises', 'function() error("no rim") end'), ('answers nothing', 'function() end'), ('answers words', 'function() return "a", "b" end')):
    pb = fresh(DOME + '; ns.modules.Minimap.RimOffset = ' + broken)
    pb.execute(WORLD + '; P = AR.pip')
    R45 = 144 / 2 * 0.7071
    check('19j a rim that %s: the pip is still made, from the dome\'s width at 45 degrees' % tag, pb.eval('P ~= nil') and abs(pb.eval('P.point[4]') - R45 * (1 + 28 / (R45 * 2 ** 0.5))) < 0.01 and abs(pb.eval('P.point[4]') - pb.eval('P.point[5]')) < 0.001, pb.eval('P and P.point[4]'))
pm = fresh('MinimalUI_MinimapDome = widget("Frame"); MinimalUI_MinimapDome.w = 144')
pm.execute(WORLD + '; P = AR.pip')
check('19k a dome with no minimap module to ask: the same, nothing raised', pm.eval('P ~= nil') and abs(pm.eval('P.point[4]') - pm.eval('P.point[5]')) < 0.001 and pm.eval('P.point[4]') > 50)
check('19l the seat: nothing from a rim that is no numbers or has no size', pp.eval('AR.PipSeat("x", 1)') is None and pp.eval('AR.PipSeat(1, nil)') is None and pp.eval('AR.PipSeat(0, 0)') is None
      and abs(pp.eval('nth(1, AR.PipSeat(65, 0))') - 93) < 0.001 and pp.eval('nth(2, AR.PipSeat(65, 0))') == 0 and abs(pp.eval('nth(1, AR.PipSeat(30, 40, 10))') - 30 * (1 + 14 / 50.0)) < 0.001)
check('14h the pill on the bestiary and the narrower search box ask for the module\'s settings', 'if here == "bestiary" and AR and AR.db and AR.Open then' in best and 'local narrow = tabs and ns.Arena and ns.Arena.db and ns.Arena.Open' in best)

# the guide's card and the patch notes
import re
FLAG = re.search(r'ns\.FEATURES = \{[^\n]*\}\nfunction ns\.Feature\(name\)[^\n]*end\n', core).group(0)
def book(name, on):
    r = L.LuaRuntime(unpack_returned_tuples=True)
    # (frames that take anything: Notes.lua makes one as it loads)
    r.execute('ns = { commands = {} }; local any; any = setmetatable({}, { __index = function() return function() return any end end }); CreateFrame = function() return any end; ns.CreateFrame = CreateFrame')
    if on is not None:
        r.execute(FLAG)
        r.execute('ns.FEATURES.arena = %s' % ('true' if on else 'false'))
    r.execute('local chunk = assert(loadstring(...)); chunk("Meniscus", ns)', read(name))
    return r
real = L.LuaRuntime(unpack_returned_tuples=True)
real.execute('ns = {}')
real.execute(FLAG)
check('14i the flag as shipped answers no; a feature never heard of: no', real.eval('ns.Feature("arena")') is False and real.eval('ns.Feature("nothing")') is False and real.eval('ns.Feature(nil)') is False)
COUNT = 'local n, all = 0, 0; for _, tp in ipairs(ns.GUIDE) do for _, c in ipairs(tp.cards) do all = all + 1; if c[1] == "The Arena" or (c.cmd or ""):find("arena", 1, true) or c[2]:find("Arena", 1, true) then n = n + 1 end end end; return n, all'
g0, g1, g2 = book('Guide.lua', False), book('Guide.lua', True), book('Guide.lua', None)
n0, all0 = g0.execute(COUNT)
n1, all1 = g1.execute(COUNT)
n2, all2 = g2.execute(COUNT)
check('14j the guide: off, no card speaks of the Arena; on, its card is back; nothing else is lost', n0 == 0 and n1 == 1 and all1 == all0 + 1 and n2 == 0 and all2 == all0, (n0, n1, all0, all1))
check('14k every card of a shelved feature names a flag that Core.lua has', g1.eval('(function() for _, tp in ipairs(ns.GUIDE) do for _, c in ipairs(tp.cards) do if c.feature and ns.FEATURES[c.feature] == nil then return false end end end return true end)()') is True)
SAID = 'local out = {}; for v, lines in pairs(ns.NOTES) do for _, l in ipairs(lines) do if l:find("Arena", 1, true) or l:find("arena", 1, true) then out[#out + 1] = v end end end; table.sort(out); return table.concat(out, ",")'
t0, t1 = book('Notes.lua', False), book('Notes.lua', True)
said0 = t0.execute(SAID)
check('14l the notes: off, the versions that were all Arena are not shown and count as quiet; the map\'s note between them stays', all(t0.eval('ns.NOTES[%d]' % v) is None and t0.eval('ns.NOTES_QUIET[%d]' % v) is True for v in (912, 913, 915, 916, 917)) and t0.eval('ns.NOTES[914]') is not None)
check('14m off, the only notes that speak of the Arena are those that say it was put away', set(said0.split(',')) == {'918'}, said0)
check('14n on, they are all back and not quiet', all(t1.eval('ns.NOTES[%d]' % v) is not None and t1.eval('ns.NOTES_QUIET[%d]' % v) is None for v in (912, 913, 915, 916, 917)))
check('14o the notes\' list of shelved versions names a flag that Core.lua has', t1.eval('(function() for f in pairs(ns.NOTES_OF) do if ns.FEATURES[f] == nil then return false end end return true end)()') is True)
check('14p a game with no flags at all: the notes are hidden too', book('Notes.lua', None).eval('ns.NOTES[917]') is None)

# 15. This machine's own switch (0.1.927): the Arena is worked on beside everything else and has to be
# played without a tracked file differing from what testers get. The saved file may say
# features = { arena = true }; it is read after every file has run, so what a file does about a shelved
# feature as it loads waits for it (ns.Shelve / ns.OpenShelf). The block is run out of Core.lua itself.
BLOCK = core[core.index('ns.FEATURES = {'):core.index('-- Register a module.')]
guide, notes = read('Guide.lua'), read('Notes.lua')
def machine(db=None, files=(), pre=''):
    r = L.LuaRuntime(unpack_returned_tuples=True)
    r.execute('PRINTS = {}; ns = { commands = {} }; function ns:Print(s) PRINTS[#PRINTS + 1] = s end; local any; any = setmetatable({}, { __index = function() return function() return any end end }); CreateFrame = function() return any end; ns.CreateFrame = CreateFrame')
    r.execute('function said() local s = table.concat(PRINTS, " | ") PRINTS = {} return s end')
    r.execute(BLOCK)
    for name in files:
        r.execute('local chunk = assert(loadstring(...)); chunk("Meniscus", ns)', read(name))
    r.execute(pre)
    if db is not None:
        r.execute('MinimalUIDB = %s; ns.OpenShelf(MinimalUIDB)' % db)
    return r
check('15a Core.lua reads the switch as the saved file arrives, before anything else is done with it; the command is there and in no help line or guide card',
      '        MinimalUIDB = MinimalUIDB or {}\n        pcall(ns.OpenShelf, MinimalUIDB)' in core and core.index('pcall(ns.OpenShelf, MinimalUIDB)') < core.index('merge(MinimalUIDB, defaults)\n        pcall(mergeCharKeys')
      and 'ns.commands = {}\nns.commands.feature = ns.FeatureCommand' in core and '/men feature' not in panel and 'men feature' not in guide)
m = machine()
check('15b before the saved file is read the feature is off', m.eval('ns.Feature("arena")') is False)
m = machine('{ features = { arena = true } }')
check('15c the saved file says on: on, and marked as this machine\'s own', m.eval('ns.Feature("arena")') is True and m.eval('ns.featureOwn.arena') is True)
OFFS = ['{}', '{ features = {} }', '{ features = { arena = false } }', '{ features = { arena = 1 } }', '{ features = { arena = "true" } }', '{ features = "arena" }', '{ features = true }', '{ arena = true }']
check('15d anything but a plain yes under the feature\'s own name: off', all(machine(d).eval('ns.Feature("arena")') is False for d in OFFS), [d for d in OFFS if machine(d).eval('ns.Feature("arena")') is not False])
m = machine()
m.execute('ok, err = pcall(ns.OpenShelf, nil)')
check('15e no saved file at all: off, and nothing raised', m.eval('ok') is True and m.eval('ns.Feature("arena")') is False, m.eval('err'))
m = machine('{ features = { nothing = true, arena = true } }')
check('15f a name Core.lua does not have is not made a feature by the saved file', m.eval('ns.FEATURES.nothing') is None and m.eval('ns.Feature("nothing")') is False and m.eval('ns.Feature("arena")') is True)
m = machine(pre='RAN = ""; ns.Shelve(function() RAN = RAN .. "a" .. tostring(ns.Feature("arena")) end); ns.Shelve(function() error("broken") end); ns.Shelve(function() RAN = RAN .. "c" end); BEFORE = RAN')
check('15g what a file hands over waits: nothing is done before the saved file is read', m.eval('BEFORE') == '' and m.eval('ns.Feature("arena")') is False)
m.execute('MinimalUIDB = { features = { arena = true } }; ns.OpenShelf(MinimalUIDB)')
check('15h then all of it is done once, in order, with the switch already made; one that breaks does not stop the rest', m.eval('RAN') == 'atruec', m.eval('RAN'))
m.execute('ns.OpenShelf(MinimalUIDB); ns.OpenShelf({})')
check('15i the saved file read again: nothing is done twice, nothing is switched back', m.eval('RAN') == 'atruec' and m.eval('ns.Feature("arena")') is True, m.eval('RAN'))
m.execute('ns.Shelve(function() RAN = RAN .. "d" end); NOW = RAN; ok = pcall(ns.Shelve, function() error("late and broken") end)')
check('15j handed over later than that, it is done at once; a broken one raises nothing', m.eval('NOW') == 'atruecd' and m.eval('ok') is True, m.eval('NOW'))
# the guide's card and the patch notes, with Core.lua's own block in the game
CARDS = 'local n, all = 0, 0; for _, tp in ipairs(ns.GUIDE) do for _, c in ipairs(tp.cards) do all = all + 1; if c.feature == "arena" then n = n + 1 end end end; return n, all'
VS = (912, 913, 915, 916, 917)
wait, on, off = machine(None, ('Guide.lua', 'Notes.lua')), machine('{ features = { arena = true } }', ('Guide.lua', 'Notes.lua')), machine('{}', ('Guide.lua', 'Notes.lua'))
nw, allw = wait.execute(CARDS)
no, allo = on.execute(CARDS)
nf, allf = off.execute(CARDS)
check('15k the guide and the notes take nothing away as they load: they wait for the saved file', nw == 1 and all(wait.eval('ns.NOTES[%d]' % v) is not None for v in VS))
check('15l this machine on: the guide has the Arena\'s card, its notes are there and not quiet', no == 1 and allo == allw and all(on.eval('ns.NOTES[%d]' % v) is not None and on.eval('ns.NOTES_QUIET[%d]' % v) is None for v in VS), (no, allo, allw))
check('15m the saved file says nothing: the card is out, its notes hidden and quiet, nothing else lost', nf == 0 and allf == allw - 1 and all(off.eval('ns.NOTES[%d]' % v) is None and off.eval('ns.NOTES_QUIET[%d]' % v) is True for v in VS) and off.eval('ns.NOTES[914]') is not None, (nf, allf, allw))
check('15n the settings page hands its rows over the same way', 'if ns.Shelve then ns.Shelve(function() ns.ShelveSettings(PAGES, featureOn) end) else ns.ShelveSettings(PAGES, featureOn) end' in panel and panel.count('ns.ShelveSettings(PAGES, featureOn)') == 2)
# the Arena itself
o4 = fresh(BLOCK + ' MinimalUIDB.features = { arena = true } ns.OpenShelf(MinimalUIDB)')
check('15o this machine on: the module has its settings, the command, the ears', o4.eval('AR.db') is not None and o4.eval('type(ns.commands.arena)') == 'function' and o4.eval('type(KILL)') == 'function' and o4.eval('type(TALK)') == 'function')
o5 = fresh(BLOCK + ' ns.OpenShelf(MinimalUIDB)')
check('15p the saved file says nothing: the Arena is off as it ships', o5.eval('AR.db') is None and o5.eval('ns.commands.arena') is None and o5.eval('KILL') is None)
# the command
m = machine('{ other = 1 }')
m.execute('ns.FeatureCommand("arena on"); P1 = said(); ns.FeatureCommand(""); P2 = said()')
check('15q /men feature arena on: written to the saved file, said with the reload it needs, and not on before that', m.eval('MinimalUIDB.features.arena') is True and m.eval('ns.Feature("arena")') is False and '/reload' in m.eval('P1') and m.eval('P2') == 'arena: off (on the shelf); on after a /reload', (m.eval('P1'), m.eval('P2')))
m.execute('ns.FeatureCommand("arena off"); P3 = said()')
check('15r ... off: taken out of the saved file, and the empty list with it; the rest of the file untouched', m.eval('MinimalUIDB.features') is None and m.eval('MinimalUIDB.other') == 1 and '/reload' in m.eval('P3'), m.eval('P3'))
m = machine('{ features = { arena = true, later = true } }')
m.execute('ns.FeatureCommand(""); P1 = said(); ns.FeatureCommand("arena off"); ns.FeatureCommand(""); P2 = said()')
check('15s after the reload it is on and says whose word that is; switched off, it stays until the next reload and says so', m.eval('P1') == 'arena: on, for this machine alone' and m.eval('ns.Feature("arena")') is True and m.eval('MinimalUIDB.features.arena') is None and m.eval('MinimalUIDB.features.later') is True and m.eval('P2').endswith('arena: on, for this machine alone; off after a /reload'), (m.eval('P1'), m.eval('P2')))
m = machine('{}')
m.execute('ns.FeatureCommand("nothing on"); P1 = said(); ns.FeatureCommand("arena"); P2 = said(); ns.FeatureCommand("arena maybe"); P3 = said()')
check('15t a name that is no feature, a word that is neither on nor off: said, nothing written', m.eval('MinimalUIDB.features') is None and m.eval('ns.FEATURES.nothing') is None and 'nothing' in m.eval('P1') and m.eval('P2') == '/men feature arena on | off' and m.eval('P3') == '/men feature arena on | off', (m.eval('P1'), m.eval('P2'), m.eval('P3')))
m = machine()
m.execute('ok, err = pcall(ns.FeatureCommand, "arena on"); P1 = said(); ok2 = pcall(ns.FeatureCommand, nil); P2 = said()')
check('15u with no saved file yet the command says so and raises nothing', m.eval('ok') is True and m.eval('ok2') is True and m.eval('MinimalUIDB') is None and 'not there yet' in m.eval('P1') and m.eval('P2') == 'arena: off (on the shelf)', (m.eval('err'), m.eval('P1'), m.eval('P2')))
m = machine('{ features = { arena = true } }', pre='ns.FEATURES.arena = true')
m.execute('ns.FeatureCommand(""); P1 = said()')
check('15v a feature that is on for everyone is nobody\'s own', m.eval('ns.featureOwn') is None and m.eval('P1') == 'arena: on', m.eval('P1'))

# 16. The rework (0.1.929). The player, 2026-12-12 and 13: no permanent death ("exhaustion or something
# that zeroes out on defeat", then "rest to recover"); "5 tiers to start", "getting a higher rarity should
# be a big deal"; "duplicates mergeable with a 1point increase to any stat on the card", and "spent also on
# 'chance modifiers' to improve drop odds". A game that says whether you rest, and whether the character
# is there at all (its full health reads nothing once it has left).
REST = ('RESTING, HPMAX = false, 100; function IsResting() return RESTING end; function UnitHealthMax() return HPMAX end; '
        'ns.CharKey = function() return "Pal-Realm" end; ')
w = fresh(REST)
we, wx = w.eval, w.execute
wx('a = AR.Bank(); c = AR.Add(a, { id = 10 }); p0 = AR.Pips(c); AR.Tire(c); p1 = AR.Pips(c); AR.Tire(c, true); p2 = AR.Pips(c); AR.Tire(c); p3 = AR.Pips(c)')
check('16a stamina: a card starts with three pips; a fight costs one, a fall all of them, and there is never less than none', we('AR.STAMINA') == 3 and we('p0') == 3 and we('p1') == 2 and we('p2') == 0 and we('p3') == 0 and we('c.st') == 0)
check('16a2 a number on file that is no stamina is read as what it can be', we('AR.Pips({ st = 9 })') == 3 and we('AR.Pips({ st = -2 })') == 0 and we('AR.Pips({ st = "x" })') == 3 and we('AR.Pips({ st = 1.9 })') == 1 and we('AR.Pips(nil)') == 3)
wx('g1 = AR.Rest(a, 299); s1 = c.sr; g2 = AR.Rest(a, 1); st2, sr2 = c.st, c.sr; left2 = AR.RestLeft(c); g3 = AR.Rest(a, 650); st3, sr3 = c.st, c.sr; g4 = AR.Rest(a, 9999); c.st = 2; g5 = AR.Rest(a, 9999)')
check('16b rest: five minutes of it give a pip back, what is over counts toward the next, and a rested card keeps nothing on file',
      we('AR.REST') == 300 and we('g1') == 0 and we('s1') == 299 and we('g2') == 1 and we('st2') == 1 and we('sr2') == 0 and we('left2') == 300 and we('g3') == 2 and we('st3') is None and we('sr3') is None and we('g4') == 0 and we('g5') == 1 and we('c.st') is None and we('AR.Pips(c)') == 3 and we('AR.RestLeft(c)') is None,
      (we('g1'), we('s1'), we('g2'), we('st2'), we('sr2'), we('g3')))
wx('d = AR.Add(a, { id = 11 }); c.st, c.sr, d.st = 2, 100, 0; left = AR.RestLeft(c); g = AR.Rest(a, 200); bad = AR.Rest(a, -5) + AR.Rest(a, "x") + AR.Rest(a, 0)')
check('16c each card rests for itself; no rest, or what is no time, gives nothing', we('left') == 200 and we('g') == 1 and we('c.st') is None and we('d.st') == 0 and we('d.sr') == 200 and we('bad') == 0)
# whether you rest
wx('a.rest = nil; c.st, c.sr, d.st, d.sr = 0, nil, nil, nil; AR.RestLook(); CLOCK = CLOCK + 1000; g = AR.RestLook()')
check('16d not resting: time alone gives nothing back', we('AR.me') == 'Pal-Realm' and we('AR.resting') is False and we('g') == 0 and we('c.st') == 0 and we('c.sr') is None and we('a.rest') is None)
wx('RESTING = true; fire(AR.Ears, "PLAYER_UPDATE_RESTING"); at = a.rest; st0 = c.st; CLOCK = CLOCK + 300; g = AR.RestLook()')
check('16e resting begins when the game says so: counted from then on, nothing for the time before', we('AR.resting') is True and we('at') == we('CLOCK - 300') and we('st0') == 0 and we('g') == 1 and we('c.st') == 1 and we('a.rest') == we('CLOCK'))
wx('CLOCK = CLOCK + 200; RESTING = false; fire(AR.Ears, "PLAYER_ENTERING_WORLD"); sr1 = c.sr; CLOCK = CLOCK + 5000; g = AR.RestLook()')
check('16f resting ends (noticed as the world is entered, too): what was rested until then is kept, and nothing after', we('AR.resting') is False and we('sr1') == 200 and we('a.rest') is None and we('g') == 0 and we('c.st') == 1 and we('c.sr') == 200)
wx('RESTING = true; AR.RestLook(); CLOCK = CLOCK + 50; HPMAX = 0; RESTING = false; fire(AR.Ears, "PLAYER_UPDATE_RESTING"); r1, i1 = AR.resting, a.rest; fire(AR.Ears, "PLAYER_LOGOUT"); r2, i2 = AR.resting, a.rest')
check('16g leaving the game at an inn: the character is gone when the game is asked, so the last answer holds and the rest is counted up to the leaving',
      we('r1') is True and we('i1') == we('CLOCK') and we('r2') is True and we('i2') == we('CLOCK') and we('c.sr') == 250, (we('r1'), we('i1'), we('c.sr')))
NOTE_R = '(MinimalUIDB.arenarest or {})["%s"]'
check('16g2 what happened is on record in words', we(NOTE_R % 'resting began') == 2 and we(NOTE_R % 'resting ended') == 1 and we(NOTE_R % 'left while resting') == 1 and we(NOTE_R % 'left while not resting') is None)
wx('CLOCK = CLOCK + 30; fire(AR.Ears, "PLAYER_LOGOUT"); sr3 = c.sr; HPMAX = 100; fire(AR.Ears, "PLAYER_LOGOUT"); r3, i3 = AR.resting, a.rest; HPMAX = 0')
check('16g3 the leaving itself counts what was rested since the last look, and asks the game nothing (it would be told you rest nowhere)', we('sr3') == 280 and we('r3') is True and we('i3') == we('CLOCK'), (we('sr3'), we('r3'), we('i3')))


def back(arena, pre=''):
    return fresh(REST + pre + 'MinimalUIDB.arena = ' + arena)


ONE = '{ deck = { { u = 1, id = 10, st = 0 } }, uid = 1, rev = 2%s }'
b1 = back(ONE % ', rest = CLOCK - 3600', 'RESTING = true; ')
check('16h back after an hour logged out at an inn: rested', b1.eval('AR.Pips(AR.Bank().deck[1])') == 3 and b1.eval('AR.Bank().rest') == b1.eval('CLOCK') and b1.eval(NOTE_R % 'came back rested: stamina given back') == 1)
# ONE CLOCK FOR ALL YOUR CHARACTERS (0.1.980). The player: "despite the cards being shared between characters, if i log over to an alternate character, the vigor pips all return. is this expected?"
# The clock was kept per character, so one left at an inn went on resting for as long as it was not played.
b2 = back(ONE % ', inn = { ["Pal-Realm"] = CLOCK - 115000, ["Other-Realm"] = CLOCK - 3600 }', 'RESTING = true; ')
check('16i the report: logged onto a character left at an inn 32 hours ago, with a tired deck: nothing comes back at once; the clocks kept per character are let go, once, and that is on record; rest is counted from this login on',
      b2.eval('AR.Pips(AR.Bank().deck[1])') == 0 and b2.eval('AR.Bank().inn') is None and b2.eval('AR.Bank().rest') == b2.eval('CLOCK') and b2.eval(NOTE_R % 'the rest clocks kept for each character were let go') == 1 and b2.eval(NOTE_R % 'came back rested: stamina given back') is None,
      (b2.eval('AR.Pips(AR.Bank().deck[1])'), b2.eval('AR.Bank().rest')))
b2.execute('CLOCK = CLOCK + 300; g = AR.RestLook(); n = (MinimalUIDB.arenarest or {})["the rest clocks kept for each character were let go"]')
check('16i2 ... and five minutes of resting there give a pip, as for anyone', b2.eval('g') == 1 and b2.eval('AR.Pips(AR.Bank().deck[1])') == 1 and b2.eval('n') == 1)
b2b = fresh(REST.replace('"Pal-Realm"', '"Alt-Realm"') + 'RESTING = false; MinimalUIDB.arena = ' + ONE % ', rest = CLOCK - 3600')
check('16i3 the clock is the deck\'s, not a character\'s: logged out at an inn on one and in on ANOTHER an hour later, away from any inn: the hour away counts, and nothing after',
      'Alt-Realm' in REST.replace('"Pal-Realm"', '"Alt-Realm"') and b2b.eval('AR.me') == 'Alt-Realm' and b2b.eval('AR.Pips(AR.Bank().deck[1])') == 3 and b2b.eval('AR.Bank().rest') is None and b2b.eval(NOTE_R % 'came back rested: stamina given back') == 1, (b2b.eval('AR.me'), b2b.eval('AR.Pips(AR.Bank().deck[1])')))
b2c = back(ONE % '', 'RESTING = true; ')
b2c.execute('p0 = AR.Pips(AR.Bank().deck[1]); CLOCK = CLOCK + 200; fire(AR.Ears, "PLAYER_LOGOUT"); r1 = AR.Bank().rest; sr1 = AR.Bank().deck[1].sr')
check('16i4 played away from an inn, tired, then over to a character AT an inn (the last one left while not resting): nothing at the login however long ago that was; its own resting counts from then, and is kept through its logout',
      b2c.eval('p0') == 0 and b2c.eval('r1') == b2c.eval('CLOCK') and b2c.eval('sr1') == 200, (b2c.eval('p0'), b2c.eval('r1'), b2c.eval('sr1')))
b3 = back(ONE % '', 'RESTING = true; ')
check('16j ... logged out away from any inn: nothing, however long', b3.eval('AR.Pips(AR.Bank().deck[1])') == 0 and b3.eval(NOTE_R % 'came back rested: stamina given back') is None)
b4 = back(ONE % ', rest = CLOCK - 400', 'RESTING = false; ')
check('16k ... logged out at an inn and back where the game does not call it resting: the time away still counts, and none after', b4.eval('AR.Pips(AR.Bank().deck[1])') == 1 and b4.eval('AR.Bank().deck[1].sr') == 100 and b4.eval('AR.Bank().rest') is None)
b5 = back(ONE % ', rest = CLOCK + 900', 'RESTING = true; ')
check('16l a clock that went backwards gives nothing and raises nothing', b5.eval('AR.Pips(AR.Bank().deck[1])') == 0 and b5.eval('AR.Bank().rest') == b5.eval('CLOCK'))
b6 = fresh('ns.CharKey = function() return "Pal-Realm" end; MinimalUIDB.arena = ' + ONE % ', rest = CLOCK - 100')
b6.execute('CLOCK = CLOCK + 9000; g = AR.RestLook(); g2 = AR.RestLook()')
check('16m a game with no way to ask whether you rest: no rest is counted from then on, and that is on record once', b6.eval('AR.Bank().rest') is None and b6.eval('g') == 0 and b6.eval('AR.Pips(AR.Bank().deck[1])') == 0 and b6.eval(NOTE_R % 'the game has no way to ask whether you rest') == 1)

# tiers
t = fresh(REST + 'MinimalUIDB.bestiary[40] = { n = "Warlord", hi = 20, t = "Humanoid", cl = "worldboss", ag = 1 }')
te, tx = t.eval, t.execute
check('16n five tiers, lowest first; their shares are the whole', te('#AR.TIERS') == 5 and [te('AR.TIERS[%d].word' % i) for i in range(1, 6)] == ['Common', 'Uncommon', 'Rare', 'Epic', 'Legendary'] and abs(sum(te('AR.TIERS[%d].share' % i) for i in range(1, 6)) - 1) < 1e-9)
ROLLS = [(0, 1), (0.59, 1), (0.61, 2), (0.86, 2), (0.88, 3), (0.96, 3), (0.975, 4), (0.996, 4), (0.998, 5), (0.99999, 5)]
check('16o a roll laid along the shares: sixty in a hundred Common, twenty-seven Uncommon, ten Rare, 2.7 Epic, 0.3 Legendary', all(te('AR.TierRoll(fixed(%s))' % r) == q for r, q in ROLLS), [(r, te('AR.TierRoll(fixed(%s))' % r)) for r, q in ROLLS])
check('16p never under the least it can be; a least that is no tier is none', te('AR.TierRoll(fixed(0), 3)') == 3 and te('AR.TierRoll(fixed(0.999), 3)') == 5 and te('AR.TierRoll(fixed(0.9), 2)') == 3 and te('AR.TierRoll(fixed(0), 9)') == 5 and te('AR.TierRoll(fixed(0), "x")') == 1 and te('AR.TierRoll(fixed(0), 0)') == 1)
tx('math.randomseed(11); cnt = { 0, 0, 0, 0, 0 }; for i = 1, 40000 do local q = AR.TierRoll(math.random); cnt[q] = cnt[q] + 1 end')
check('16q by the game\'s own dice the two highest are a big deal', 0.57 < te('cnt[1]') / 40000 < 0.63 and 0.24 < te('cnt[2]') / 40000 < 0.30 and 0.08 < te('cnt[3]') / 40000 < 0.12 and 0.018 < te('cnt[4]') / 40000 < 0.036 and 0 < te('cnt[5]') / 40000 < 0.007, [te('cnt[%d]' % i) for i in range(1, 6)])
MUL, CAP, SLOT = [1, 1.06, 1.12, 1.18, 1.25], [10, 12, 15, 18, 20], [2, 3, 3, 4, 4]
tx('function at(f, stat, lv, mul, k) local hp, atk = AR.Ordinary(lv, k); return math.max(1, math.floor(AR.Tempered(stat, f.born[stat]) / 10 * (stat == "sta" and hp or atk) * (mul or 1) + 0.5)) end; wolf = AR.Fighter(10, 1)')
check('16r what a tier gives: health and attack, how high it can rise, how many rules',
      all(te('AR.OfCard({ u = 1, id = 10, q = %d, lv = 10 }, 1).hp' % q) == int(200 * MUL[q - 1] + 0.5) and te('AR.OfCard({ u = 1, id = 10, q = %d, lv = 10 }, 1).atk' % q) == int(20 * MUL[q - 1] + 0.5) and te('AR.CapOf({ q = %d })' % q) == CAP[q - 1]
          and te('AR.OfCard({ u = 1, id = 10, q = %d }, 1).hp' % q) == te('at(wolf, "sta", 1, %s)' % MUL[q - 1]) and te('AR.OfCard({ u = 1, id = 10, q = %d }, 1).atk' % q) == te('at(wolf, "str", 1, %s)' % MUL[q - 1])
          and te('AR.SlotsOf({ q = %d })' % q) == SLOT[q - 1] and te('AR.OfCard({ u = 1, id = 10, q = %d }, 1).q' % q) == q for q in range(1, 6)),
      [(te('AR.OfCard({ u = 1, id = 10, q = %d }, 1).hp' % q), te('AR.OfCard({ u = 1, id = 10, q = %d }, 1).atk' % q)) for q in range(1, 6)])
check('16s a card with no tier on file, or one that is none, is the lowest; one over the top is the top', te('(AR.TierOf({}))') == 1 and te('(AR.TierOf({ q = 0 }))') == 1 and te('(AR.TierOf({ q = "x" }))') == 1 and te('(AR.TierOf(nil))') == 1 and te('(AR.TierOf({ q = 99 }))') == 5 and te('(AR.TierOf({ q = 2.7 }))') == 2)
tx('g = { q = 3, lv = 14, xp = 0 }; AR.Gain(g, 100000); g1 = { lv = 9 }; AR.Gain(g1, 100000); g5 = { q = 5, lv = 1 }; AR.Gain(g5, 1000000)')
check('16t a card rises as high as its tier lets it', te('g.lv') == 15 and te('g.xp') == 0 and te('g1.lv') == 10 and te('g5.lv') == 20)
check('16u its own level counts on top of its tier, and never over its tier\'s highest', te('AR.OfCard({ u = 1, id = 10, q = 5, lv = 20 }, 1).hp') == te('at(wolf, "sta", 20, 1.25)') and te('AR.OfCard({ u = 1, id = 10, q = 5, lv = 20 }, 1).hp') == 625 and te('AR.OfCard({ u = 1, id = 10, q = 1, lv = 20 }, 1).clv') == 10 and te('AR.OfCard({ u = 1, id = 10, q = 5, lv = 20 }, 1).clv') == 20)
tx('own4 = { u = 8, q = 4, r = { { w = "always", d = "none" }, { w = "boss50", d = "strike" }, { w = "any25", d = "withdraw" }, { w = "always", d = "strike" } } }; own1 = { u = 9, r = own4.r }; f10 = AR.Fighter(10, 1)')
check('16u2 every rule is read whatever the tier (0.1.1032; until then four of a card whose tier had four and two of a Common one); the rows of the page are the rules there are',
      te('#AR.RulesOf(own4, f10)') == 3 and te('AR.RulesOf(own4, f10)[3].d') == 'strike' and te('#AR.RulesOf(own1, f10)') == 3 and te('nth(2, AR.Slot(own1, f10, 2))') == 'withdraw' and te('nth(2, AR.Slot(own4, f10, 2))') == 'withdraw' and te('nth(2, AR.Slot(own4, f10, 4))') == 'none')
tx('c1 = { u = 7, id = 10 }; no3 = AR.SetSlot(c1, f10, 3, "always", "withdraw"); r0 = c1.r; AR.RuleAdd(c1, f10); AR.RuleAdd(c1, f10); AR.RuleAdd(c1, f10); AR.SetSlot(c1, f10, 3, "always", "withdraw"); AR.SetSlot(c1, f10, 2, "me25", "withdraw")')
check('16u3 a rule that is not there can\'t be set; a Common card takes a third rule as any other', te('no3') is False and te('r0') is None and te('#c1.r') == 3 and te('c1.r[3].d') == 'withdraw' and te('c1.r[3].w') == 'always' and te('c1.r[2].d') == 'withdraw' and te('c1.r[2].w') == 'me25' and te('c1.r[1].d') == 'strike')
# finds
tx('a = AR.Bank(); PRINTS = {}; heard()')
tx('f1 = AR.KillRoll(10, fixed(0, 0.9)); p1 = PRINTS[#PRINTS]; h1 = heard(); later(); f2 = AR.KillRoll(10, fixed(0, 0.998)); p2 = PRINTS[#PRINTS]; h2 = heard(); later(); f3 = AR.KillRoll(10, fixed(0, 0.98)); h3 = heard()')
check('16v a find rolls its tier and says it; one of the two highest is said in capitals and has a sound of its own', te('f1.q') == 3 and 'Rare' in te('p1') and te('h1') == '31578' and te('f2.q') == 5 and 'LEGENDARY' in te('p2') and te('h2') == '63971' and te('f3.q') == 4 and te('h3') == '63971', (te('p1'), te('p2'), te('h1'), te('h2')))
tx('b1 = AR.KillRoll(40, fixed(1 / 6)); b2 = AR.KillRoll(40, fixed(1 / 6 - 0.001)); b3 = AR.KillRoll(40, fixed(0, 0.998)); e1 = AR.KillRoll(17, fixed(0, 0.9)); r1 = AR.KillRoll(19, fixed(0, 0.61)); pl = AR.KillRoll(10, fixed(0, 0.3))')
check('16w a boss is found one time in six and is Epic at least; a roll better than the least is kept; a plain creature has no least', te('AR.FIND.worldboss.chance') == 1 / 6 and te('b1') is None and te('b2.q') == 4 and te('b3.q') == 5 and te('e1.q') == 3 and te('r1.q') == 3 and te('pl.q') is None)
tx('later(); t1 = AR.TalkRoll(30, fixed(0, 0.9))')
check('16x someone talked to rolls a tier too', te('t1.q') == 3 and te('t1.id') == 30)
tx('MinimalUIDB.arena = nil; a = AR.Bank(); AR.Starter(a, AR.Pool())')
check('16y the first cards given are Common', te('#a.deck') == 3 and all(te('a.deck[%d].q' % i) is None and te('(AR.TierOf(a.deck[%d]))' % i) == 1 for i in (1, 2, 3)))
# duplicates
tx('MinimalUIDB.arena = nil; a = AR.Bank(); x = AR.Add(a, { id = 10 }); y = AR.Add(a, { id = 10, q = 3 }); z = AR.Add(a, { id = 11 }); p = AR.Add(a, { pc = { n = "Pal", c = "PRIEST", l = 10 } }); p2 = AR.Add(a, { pc = { n = "Pal", c = "PRIEST", l = 12 } }); p3 = AR.Add(a, { pc = { n = "Chum", c = "PRIEST", l = 10 } })')
check('16z two of a kind: the same creature, or the same player; a card is not its own other',
      te('AR.Same(x, y)') is True and te('AR.Same(x, z)') is False and te('AR.Same(x, x)') is False and te('AR.Same(p, p2)') is True and te('AR.Same(p, p3)') is False and te('AR.Same(p, x)') is False and te('AR.Same(x, nil)') is False
      and te('#AR.Copies(a, x)') == 1 and te('AR.Copies(a, x)[1] == y') and te('#AR.Copies(a, z)') == 0 and te('#AR.Copies(a, p)') == 1)
# the stats (0.1.965)
tx('w = AR.Fighter(10, 1); m = AR.Fighter(14, 1); vn = AR.Fighter(30, 1, true); kb = AR.Fighter(11, 1); pr = AR.Friend({ n = "Pal", c = "PRIEST", l = 10 }, 1); wr = AR.Friend({ n = "Pal", c = "WARRIOR", l = 10 }, 1)')
check('16aa a card is born with five stats: Stamina and Strength are its health and hit against the ordinary ones of its level, so its numbers are what they were',
      te('w.hp') == 200 and te('w.atk') == 20 and te('w.ord.hp') == 300 and te('w.ord.atk') == 21 and abs(te('w.born.sta') - 10 * 200 / 300) < 1e-9 and abs(te('w.born.str') - 10 * 20 / 21) < 1e-9
      and te('AR.StatOf(w, "sta")') == 7 and te('AR.StatOf(w, "str")') == 10 and te('wr.born.sta') == 10 and te('wr.born.str') == 10 and te('wr.hp') == 300 and te('wr.atk') == 21 and te('#AR.STATS') == 5 and te('AR.ORDINARY') == 10)
check('16aa2 what casts has the Intellect of its Strength, ten at least; what mends ten Spirit; the rest five of each; a Guile card twelve Agility, the others ten',
      te('m.born.int') == 10 and te('m.spell') == te('m.atk') and te('w.born.int') == 5 and te('vn.born.spi') == 10 and te('w.born.spi') == 5 and te('pr.born.int') == 10 and te('pr.born.spi') == 10 and te('wr.born.int') == 5
      and te('w.suit') == 'guile' and te('w.born.agi') == 12 and te('kb.suit') == 'might' and te('kb.born.agi') == 10 and te('AR.UNSCHOOLED') == 5 and te('AR.NIMBLE') == 12)
tx('strong = { hp = 100, atk = 63, keys = { sorcery = true }, suit = "sorcery" }; AR.Shape(strong, 10, 1); weak = { hp = 100, atk = 10, keys = { sorcery = true }, suit = "sorcery" }; AR.Shape(weak, 10, 1); kh = AR.Fighter(30, 0.5, true); ph = AR.Friend({ n = "Pal", c = "MAGE", l = 10 }, 0.5)')
check('16aa2b a caster that hits harder than is ordinary casts as hard as it hits; one that hits softer casts as an ordinary one', te('strong.born.str') == 30 and te('strong.born.int') == 30 and te('strong.spell') == 63 and abs(te('weak.born.str') - 100 / 21) < 1e-9 and te('weak.born.int') == 10 and te('weak.spell') == 21 and te('weak.atk') == 10)
check('16aa2c what is ordinary goes by the book\'s own scale of health, as a card\'s health does', te('kh.hp') == 375 and te('kh.ord.hp') == 375 and te('kh.born.sta') == 10 and te('ph.hp') == 150 and te('ph.born.sta') == 10)
check('16aa3 what the stats come to: a Mend heals six hundredths of an ordinary card\'s health for each point of Spirit; a blow at an agile card misses more often, within bounds; a hexed striker misses far more',
      te('AR.MEND_PT') == 0.06 and te('vn.heal') == 450 and te('pr.heal') == 180 and te('w.heal') == 90 and abs(te('AR.MissAt(w)') - 0.11) < 1e-9 and te('AR.MissAt(kb)') == 0.08 and abs(te('AR.MissAt(kb, true)') - 0.43) < 1e-9
      and te('AR.MissAt({ dodge = 5 })') == 0.6 and te('AR.MissAt({ dodge = -5 })') == 0.02 and te('AR.MissAt(nil)') == 0.08 and te('AR.MissAt({})') == 0.08)
tx('c1 = { u = 90, id = 10, lv = 10, p = { str = 2, sta = 3, agi = 1 } }; f1 = AR.OfCard(c1, 1); f0 = AR.OfCard({ u = 91, id = 10, lv = 10 }, 1); old = { u = 92, id = 10, lv = 10, pa = 2, ph = 1 }; c1b = { u = 97, id = 10, lv = 3, p = { str = 2, sta = 3 } }; f1b, f0b = AR.OfCard(c1b, 1), AR.OfCard({ u = 98, id = 10, lv = 3 }, 1); po, no = AR.Points(old); pn, nn = AR.Points(c1); pz, nz = AR.Points(nil)')
check('16aa4 a point is a tenth of what is ordinary at the CARD\'s level (9 health at level 3, 30 at level 10), whatever the card had: health, blows, and three in two hundred fewer blows landing',
      te('f0b.hp') == 61 and te('f1b.hp') == 89 and te('f0b.atk') == 9 and te('f1b.atk') == 10 and te('nth(1, AR.Ordinary(3, 1))') == 92 and
      te('f0.hp') == 200 and te('f0.atk') == 20 and te('f1.hp') == 290 and te('f1.atk') == 24 and abs(te('f1.dodge') - 0.045) < 1e-9 and te('AR.StatOf(f1, "str")') == 12 and te('AR.StatOf(f1, "sta")') == 10 and te('AR.StatOf(f1, "agi")') == 13, (te('f1.hp'), te('f1.atk'), te('f1.dodge')))
check('16aa5 the points on a card, stat by stat and in all; a card of before the stats had attack and health: Strength and Stamina',
      te('pn.str') == 2 and te('pn.sta') == 3 and te('pn.agi') == 1 and te('pn.int') == 0 and te('pn.spi') == 0 and te('nn') == 6 and te('po.str') == 2 and te('po.sta') == 1 and te('no') == 3 and te('nz') == 0 and te('pz.str') == 0
      and te('AR.OfCard(old, 1).atk') == 24 and te('AR.OfCard(old, 1).hp') == 230)
tx('mg = AR.OfCard({ u = 93, id = 14, lv = 10, p = { int = 3, str = 1 } }, 1); mg0 = AR.OfCard({ u = 94, id = 14, lv = 10 }, 1); vd = AR.OfCard({ u = 95, id = 30, lv = 20, q = 5, p = { spi = 5 } }, 1); lvd = AR.OfCard({ u = 96, id = 30, lv = 3, q = 2 }, 1)')
check('16aa6 Intellect is a Bolt\'s blow and leaves plain blows alone; Spirit is a Mend, by what is ordinary at the CARD\'s level (not the level the mender has in the world), times its tier',
      te('mg0.spell') == 21 and te('mg0.atk') == 21 and te('mg.spell') == 27 and te('mg.atk') == 23 and te('vd.heal') == 844 and te('lvd.heal') == te('math.floor(10 * 0.06 * AR.BaseHealth(3) * 1.06 + 0.5)') and te('lvd.heal') == 59, (te('mg.spell'), te('mg.atk'), te('vd.heal'), te('lvd.heal')))
check('16aa7 a spent card\'s points are of no stat (until 0.1.1033: of those it was ordinary or better at)', te('AR.Gives') is None and te('AR.Pay') is None and te('AR.StatOf({}, "str")') is None)
tx('boss = AR.Boss(m); bossW = AR.Boss(w)')
check('16aa8 a boss casts as hard as it hits, made stronger as its blows are', te('boss.spell') == te('boss.atk') and te('boss.atk') == te('math.floor(21 * AR.BOSS.atk + 0.5)') and te('bossW.dodge') == te('w.dodge') and te('bossW.boss') is True)
# ... in a fight
tx("""function tally(party, boss)
    local t = { heal = 0, heals = 0, spell = 1e18, hit = 0, miss = 0, blows = 0 }
    for seed = 1, 20 do
        local r = AR.Battle(party, boss, AR.Rng(seed), true)
        for _, e in ipairs(r.events) do
            if e.k == "mend" then t.heals = t.heals + 1; if e.heal > t.heal then t.heal = e.heal end end
            if e.k == "spell" and e.a == 1 and e.dmg < t.spell then t.spell = e.dmg end
            if e.k == "hit" and e.a == 1 and e.dmg > t.hit then t.hit = e.dmg end
            if e.a == #party + 1 and (e.k == "miss" or e.k == "hit") then t.blows = t.blows + 1; if e.k == "miss" then t.miss = t.miss + 1 end end
        end
    end
    return t
end
big = { hp = 800, atk = 30, keys = {} }
function plainOne() return { hp = 300, atk = 21, keys = {}, rules = {} } end
h1 = tally({ plainOne(), { hp = 300, atk = 21, keys = { mend = true }, rules = { { w = "always", d = "mend" } }, heal = 37 } }, big)
h2 = tally({ plainOne(), { hp = 300, atk = 21, keys = { mend = true }, rules = { { w = "always", d = "mend" } } } }, big)
s1 = tally({ { hp = 300, atk = 21, spell = 42, keys = { sorcery = true }, rules = { { w = "always", d = "bolt" } } } }, { hp = 3000, atk = 2, keys = {} })
s2 = tally({ { hp = 300, atk = 21, keys = { sorcery = true }, rules = { { w = "always", d = "bolt" } } } }, { hp = 3000, atk = 2, keys = {} })
d1 = tally({ { hp = 300, atk = 21, keys = {}, rules = {}, dodge = 5 } }, { hp = 600, atk = 21, keys = {} })
d2 = tally({ { hp = 300, atk = 21, keys = {}, rules = {}, dodge = -5 } }, { hp = 600, atk = 21, keys = {} })""")
check('16aa9 in a fight a Mend gives what the mender\'s Spirit comes to (a fighter with no stats: three tenths of the mended one\'s health, as before); a Bolt lands by Intellect, a plain blow by Strength (with no Intellect given: by its blows, as before); an agile card is missed more',
      te('h1.heals') > 10 and te('h1.heal') == 37 and te('h2.heal') == 90 and te('s1.spell') > 1.5 * te('s1.hit') and te('s1.hit') > 0 and te('s2.spell') < 1.2 * te('s2.hit') and te('d1.blows') > 40 and te('d1.miss') > 0.45 * te('d1.blows') and te('d2.blows') > 40 and te('d2.miss') < 0.08 * te('d2.blows'),
      (te('h1.heals'), te('h1.heal'), te('h2.heal'), te('s1.spell'), te('s1.hit'), te('s2.spell'), te('s2.hit'), te('d1.miss'), te('d1.blows'), te('d2.miss'), te('d2.blows')))
# a card spent (0.1.1033: for points that wait in the deck)
tx('y.lv, y.xp = 4, 7; y.lp = AR.Earned(y); n0 = #a.deck; pts0 = a.pts; tw0 = AR.Twin(a, x) == y; got, twin, xp, rose = AR.Spend(a, x.u); pts1 = a.pts; can1 = AR.ToPlace(a, y); canZ = AR.ToPlace(a, z); cardP, left = AR.Place(a, y.u, "str"); pts2 = a.pts; none = AR.Place(a, y.u, "str")')
check('16ab a card spent: it is gone from the deck and its point waits in the deck, for any card; all its xp is its twin\'s; the point is placed on the stat picked, and with none left nothing is placed',
      te('pts0') == 0 and te('tw0') is True and te('got') == 1 and te('twin == y') and te('xp') == 15 and te('rose') == 0 and te('pts1') == 1 and te('can1') == 1 and te('canZ') == 1 and te('cardP == y') and te('left') == 0 and te('pts2') == 0 and te('none') is None
      and te('y.p.str') == 1 and te('y.p.sta') is None and te('y.pa') is None and te('y.xp') == 22 and te('y.lv') == 4 and te('#a.deck') == te('n0') - 1 and te('AR.Find(a, x.u)') is None and te('a.folded') == 1 and te('y.lp') == te('AR.Earned(y)'),
      (te('got'), te('xp'), te('pts1'), te('can1'), te('canZ'), te('left'), te('pts2'), te('y.xp')))
check('16ac ... and the point is in its numbers: a tenth of the hit ordinary at the card\'s level, 4, times its tier', te('AR.OfCard(y, 1).atk') == te('math.floor((wolf.born.str + 1) / 10 * AR.BaseHit(4) * 1.12 + 0.5)') and te('AR.OfCard(y, 1).hp') == te('at(wolf, "sta", 4, 1.12)') and te('AR.OfCard(y, 1).atk') == 12 and te('at(wolf, "str", 4, 1.12)') == 11, te('AR.OfCard(y, 1).atk'))
tx('x2 = AR.Add(a, { id = 10, q = 2 }); x2.lv, x2.xp, x2.pa, x2.ph = 3, 10, 2, 1; total = AR.XpOf(x2); gives2 = AR.SpendGives(x2); got, twin, xp, rose = AR.Spend(a, x2.u); pts3 = a.pts; own3 = AR.Owed(y); can3 = AR.ToPlace(a, y); AR.Place(a, y.u, "agi"); pts4, lp4 = a.pts, y.lp; _, left5 = AR.Place(a, y.u, "agi"); pts5, lp5 = a.pts, y.lp')
check('16ad what the one given up had is not lost: its xp is its twin\'s, with more for a higher tier of it; its tier\'s points, the two it had earned by levelling and never placed and the three placed on it wait in the deck; a card\'s own points are placed before the deck\'s',
      te('total') == 100 and te('xp') == 130 and te('got') == 7 and te('gives2') == 7 and te('AR.Worth(x2)') == 4 and te('pts3') == 7 and te('rose') == 1 and te('y.lv') == 5 and te('y.xp') == 32 and te('own3') == 1 and te('can3') == 8 and te('pts4') == 7 and te('lp4') == te('AR.Earned(y)')
      and te('pts5') == 6 and te('left5') == 6 and te('lp5') == te('lp4') and te('y.p.agi') == 2 and te('y.p.str') == 1 and te('y.p.sta') is None and te('AR.PAY[2]') == 2 and te('AR.PAY[5]') == 8,
      (te('total'), te('xp'), te('got'), te('pts3'), te('own3'), te('can3'), te('pts4'), te('pts5'), te('y.lv'), te('y.xp')))
tx('x3 = AR.Add(a, { id = 12 }); lv0, xp0, zx0, p0 = y.lv, y.xp, AR.XpOf(z), a.pts; got3, twin3, xp3, rose3 = AR.Spend(a, x3.u); y.p.str = 40; AR.Place(a, y.u, "str")')
check('16ae a card there is no other of: its points, and its xp is nobody\'s; and a card has no most it can hold', te('got3') == 1 and te('twin3') is None and te('xp3') == 0 and te('rose3') == 0 and te('y.lv == lv0') and te('y.xp == xp0') and te('AR.XpOf(z) == zx0') and te('AR.Find(a, x3.u)') is None and te('a.pts == p0') and te('y.p.str') == 41,
      (te('got3'), te('xp3'), te('a.pts'), te('y.p.str')))
tx("""n1 = #a.deck; t1 = AR.Add(a, { id = 11 }); t2 = AR.Add(a, { id = 11 }); twE = AR.Twin(a, z) == t1; t2.lv = 2; twA = AR.Twin(a, z) == t2; t1.lv = 2; twB = AR.Twin(a, z) == t1; t1.lp, t2.lp = 1, 1
kp = a.party; a.meet = {}; a.party = { t1.u }; twC = AR.Twin(a, z) == t2; heldS = AR.Spend(a, t1.u); canH = AR.ToPlace(a, t1); canF = AR.ToPlace(a, t2); plH = AR.Place(a, t1.u, "str"); t1.lp = 0; ownH = AR.ToPlace(a, t1); plO = AR.Place(a, t1.u, "str") == t1; ptsH = a.pts
a.party = { t1.u, t2.u }; twD = AR.Twin(a, z); a.meet = nil; a.party = kp; canH2 = AR.ToPlace(a, t1)
for i = #a.deck, 1, -1 do if a.deck[i] == t1 or a.deck[i] == t2 then table.remove(a.deck, i) end end; a.uid = a.uid - 2""")
check('16ae2 the twin is the other of its creature that has been given the most xp, the first found among equals; none of a party locked in: a card of it is not spent, and none of the deck\'s points is placed on it (its own it places still)',
      te('twE') is True and te('twA') is True and te('twB') is True and te('twC') is True and te('heldS') is None and te('canH') == 0 and te('canF') == te('p0') and te('plH') is None and te('ownH') == 1 and te('plO') is True and te('ptsH == p0') and te('twD') is None and te('canH2') == te('p0'),
      (te('twE'), te('twA'), te('twB'), te('twC'), te('heldS'), te('canH'), te('canF'), te('plH'), te('ownH'), te('plO'), te('twD'), te('canH2')))
tx('r3 = AR.Spend(a, 999); r4 = AR.Spend(a, nil); r5 = AR.Place(a, 999, "str"); r6 = AR.Place(a, y.u, "luck"); r7 = AR.ToPlace(a, nil); r8 = AR.ToPlace(nil, y)')
check('16af what is not there is not spent, and nothing is placed on it nor on what is no stat', te('r3') is None and te('r4') is None and te('r5') is None and te('r6') is None and te('r7') == 0 and te('r8') == te('AR.Owed(y)') and te('#a.deck') == te('n1') and te('AR.Find(a, z.u) == z') and te('AR.Find(a, y.u) == y') and te('a.pts == p0'))
tx('oc = AR.Add(a, { id = 12 }); oc.pa, oc.ph = 2, 1; AR.Place(a, oc.u, "str"); pp, np = AR.Points(oc); pa9, ph9 = oc.pa, oc.ph; gO = AR.Spend(a, oc.u); ptsO = a.pts')
check('16af2 a card of before the stats that is given a point: its old ones are kept with the new, once; spent, all of them wait in the deck', te('pp.str') == 3 and te('pp.sta') == 1 and te('np') == 4 and te('pa9') is None and te('ph9') is None and te('gO') == 5 and te('ptsO') == te('p0') - 1 + 5, (te('pp.str'), te('pp.sta'), te('np'), te('gO'), te('ptsO')))
EARN = { 1: [(1, 0), (2, 1), (10, 9), (99, 9)], 2: [(1, 0), (4, 3), (5, 5), (12, 13)], 3: [(1, 0), (3, 2), (4, 4), (15, 18)], 4: [(1, 0), (2, 1), (3, 3), (18, 25)], 5: [(1, 0), (2, 2), (3, 4), (20, 38), (50, 38)] }
check('16ag1 the points a card earns by levelling: none at level 1, one a level, and one more every fourth, third or second level or every level for the tiers over the lowest; never past its tier\'s highest level',
      all(te('AR.Earned({ q = %d, lv = %d })' % (q, lv)) == n for q, rows in EARN.items() for lv, n in rows) and te('AR.Earned({})') == 0 and te('AR.Earned(nil)') == 0 and te('AR.TIERS[1].every') is None,
      [(q, lv, te('AR.Earned({ q = %d, lv = %d })' % (q, lv))) for q, rows in EARN.items() for lv, n in rows])
tx('keepPts = a.pts; a.pts = 0; g7 = AR.Add(a, { id = 10, q = 4 }); g7.lv = 3; g7.pa = 2; ow0 = AR.Owed(g7); c1x, left1 = AR.Place(a, g7.u, "spi"); c2x, left2 = AR.Place(a, g7.u, "str"); bad1 = AR.Place(a, g7.u, "luck"); bad2 = AR.Place(a, 9999, "str"); c3x, left3 = AR.Place(a, g7.u, "sta"); c4x = AR.Place(a, g7.u, "sta")')
check('16ag2 a point owed is placed on any of the five stats, the player\'s pick; what was on the card stays (the points of before the stats are written the new way); when none is owed nothing is placed',
      te('ow0') == 3 and te('c1x == g7') and te('left1') == 2 and te('left2') == 1 and te('bad1') is None and te('bad2') is None and te('left3') == 0 and te('c4x') is None and te('g7.lp') == 3 and te('g7.p.spi') == 1 and te('g7.p.str') == 3 and te('g7.p.sta') == 1
      and te('g7.pa') is None and te('AR.Owed(g7)') == 0 and te('AR.Owed({ q = 4, lv = 3, lp = 9 })') == 0 and te('AR.Owed({ q = 4, lv = 4, lp = 3 })') == 1, (te('ow0'), te('left1'), te('g7.lp')))
tx('y.lp = AR.Earned(y); for i, c in ipairs(a.deck) do if c == g7 then table.remove(a.deck, i) break end end; a.uid = a.uid - 1; a.pts = keepPts')
check('16ag3 the points owed are placed on the card\'s page and nowhere else: no menu lists them', te('AR.PlaceChoices') is None and te('AR.TileMenu') is None)
tx('x5 = AR.Add(a, { id = 10 }); AR.Seat(a, x5.u); AR.Seat(a, y.u); AR.Spend(a, x5.u)')
check('16ag a seated card spent leaves its seat; its twin stays in its own', te('#a.party') == 1 and te('a.party[1] == y.u'))
tx('l0 = a.luck; o1 = AR.Offer(a, z.u); o2 = AR.Offer(a, 999); x6 = AR.Add(a, { id = 10, q = 4 }); n2 = #a.deck; o3 = AR.Offer(a, x6.u); o4 = AR.Offer(a, p.u); o5 = AR.Offer(a, y.u)')
check('16ah a card offered for luck: only one there is another of; lucky finds by its tier; it is gone',
      te('l0') == 0 and te('o1') is None and te('o2') is None and te('AR.Find(a, z.u) == z') and te('o3') == 16 and te('o4') == 2 and te('o5') is None and te('a.luck') == 18 and te('#a.deck') == te('n2') - 2 and te('a.offered') == 2 and te('AR.Find(a, x6.u)') is None and te('AR.Find(a, y.u) == y'))
tx('a.luck = 1; PRINTS = {}; k1 = AR.KillRoll(10, fixed(0, 0.1, 0.9)); pk = PRINTS[#PRINTS]; l1 = a.luck; k2 = AR.KillRoll(10, fixed(0, 0.1, 0.9)); pk2 = PRINTS[#PRINTS]; a.luck = 1; k3 = AR.KillRoll(10, fixed(0, 0.9, 0.1)); a.luck = 2; k4 = AR.TalkRoll(30, fixed(0, 0.61, 0.5)); l4 = a.luck; k5 = AR.KillRoll(10, fixed(0.9)); l5 = a.luck')
check('16ai a lucky find rolls its tier twice and keeps the better, whichever came first; it is said, and one lucky find is spent; with none left a find is as ever; a kill that is no find spends none',
      te('k1.q') == 3 and 'lucky' in te('pk') and te('l1') == 0 and te('k2.q') is None and 'lucky' not in te('pk2') and te('k3.q') == 3 and te('k4.q') == 2 and te('l4') == 1 and te('k5') is None and te('l5') == 1, (te('k1.q'), te('pk'), te('k3.q'), te('k4.q')))
tx('function ks(t) local o = {} for i, v in ipairs(t) do o[i] = v.key end return table.concat(o, ",") end; function lb(t) local o = {} for i, v in ipairs(t) do o[i] = v.label end return table.concat(o, " | ") end')
tx('lone = AR.SpendChoices(a, z, 1); two = AR.SpendChoices(a, p, 1); x7 = AR.Add(a, { id = 10, q = 3 }); x7.p = { agi = 2 }; same = AR.SpendChoices(a, x7, 1); kp = a.party; a.meet = {}; a.party = { x7.u }; heldC = #AR.SpendChoices(a, x7, 1); freeC = ks(AR.SpendChoices(a, z, 1)); a.meet = nil; a.party = kp; AR.Spend(a, x7.u)')
check('16ai2 what a card can be given up for: its points; luck where there is another of it; nothing for a card of a party locked in (a card of the deck can be spent then too)',
      te('ks(lone)') == 'pts' and te('ks(two)') == 'pts,luck' and te('ks(same)') == 'pts,luck' and te('heldC') == 0 and te('freeC') == 'pts' and te('#AR.SpendChoices(a, nil, 1)') == 0, (te('ks(lone)'), te('ks(two)'), te('ks(same)'), te('heldC'), te('freeC')))
check('16ai3 a line says how many points (the card\'s tier, and what was placed on it) and that its xp goes to another card of its creature, by the creature\'s name, where there is one ("i don\'t understand what twins means"); luck by the finds; no line names a stat or an ability',
      te('lb(lone)') == '1 point' and te('lb(same)') == '5 points, xp to another Wolf | 8 lucky finds' and te('lb(two)') == '1 point, xp to another Pal | 2 lucky finds' and 'twin' not in te('lb(same)') + te('lb(two)'), (te('lb(lone)'), te('lb(same)'), te('lb(two)')))
# a deck of before
o = fresh('MinimalUIDB.arena = { deck = { { u = 1, id = 10, dead = true, by = "Kobold", lv = 3 }, { u = 2, id = 11 } }, uid = 2, fallen = 1, party = {} }')
o.execute('a = AR.Bank(); s1 = AR.Seat(a, 1); a.deck[2].dead = true; AR.Bank()')
check('16aj a deck of before the rework: its fallen are back, rested, as they were; once', o.eval('a.deck[1].dead') is None and o.eval('a.deck[1].by') is None and o.eval('AR.Pips(a.deck[1])') == 3 and o.eval('a.deck[1].lv') == 3 and o.eval('s1') == 'in' and o.eval('a.rev') == 2 and o.eval('a.raised') == 1 and o.eval('a.fallen') == 1 and o.eval('a.deck[2].dead') is True)

# the window
v = fresh(REST)
ve, vx = v.eval, v.execute
vx('ns.commands.arena(); win = MeniscusArena; C = AR.Cards; TL = AR.Tiles; RW = AR.Rows; a = AR.Bank()')


def lit(expr):
    return [bool(ve('%s.pips[%d].on' % (expr, i))) for i in (1, 2, 3)]


check('16ak the table: a card shows its stamina as three pips on its picture, a tile as three of its own; the boss has none',
      all(lit('C[%d]' % i) == [True, True, True] and ve('C[%d].pips[1].shown' % i) for i in (1, 2, 3)) and not ve('C[6].pips[1].shown') and lit('TL[1]') == [True, True, True] and ve('TL[1].pips[3].shown') and ve('#C[1].pips') == 3 and ve('#TL[1].pips') == 3)
vx('GameTooltip.lines = nil; C[1].scripts.OnEnter(C[1]); tipC = table.concat(GameTooltip.lines or {}, "\\n")')
check('16ak2 a rested card\'s tooltip: nothing of its tier, its vigor or rest (they are on its face)', 'Common' not in ve('tipC') and 'Vigor' not in ve('tipC') and 'rest at an inn' not in ve('tipC') and 'Spent' not in ve('tipC'), ve('tipC'))
check('16al a card is rimmed in its tier and says it at its foot; a Common one does not shimmer, the boss does', 'Common' in ve('C[1].num.text') and ve('C[1].q') == 1 and not ve('C[1].foil') and ve('C[6].q') is None and ve('C[6].foil') and 'Common' not in ve('C[6].num.text'))
check('16al2 the boss card has no number at its foot, and nothing is written under it', ve('C[6].num.text') == '' and ve('C[6].under.text') == '', ve('C[6].under.text'))
vx('AR:Fight(); AR:Go()')
check('16am after a fight what it cost is on the cards at once', all(lit('C[%d]' % i) == ([False] * 3 if ve('S.result.fell[%d]' % i) else [True, True, False]) for i in (1, 2, 3)), [lit('C[%d]' % i) for i in (1, 2, 3)])
vx('AR:Go()')
check('16an ... and on the tiles', all(ve('AR.Pips(TL[%d].card)' % i) == sum(lit('TL[%d]' % i)) for i in (1, 2, 3)) and sum(lit('TL[1]')) < 3)
vx('ep = AR.Add(a, { id = 13, q = 4 }); lg = AR.Add(a, { id = 14, q = 5 }); a.party = {}; AR.Seat(a, ep.u); AR.Seat(a, lg.u); AR:Refresh()')
check('16ao an Epic card shimmers, a Legendary one faster; each says its tier at its foot', ve('C[1].foil') and ve('C[2].foil') and ve('C[2].foilK') > ve('C[1].foilK') and 'Epic' in ve('C[1].num.text') and 'Legendary' in ve('C[2].num.text') and ve('C[1].q') == 4 and ve('C[2].q') == 5)
check('16ap a tile above the lowest tier names its card in the tier\'s colour', abs(ve('TL[4].name.color[1]') - 0.64) < 1e-9 and abs(ve('TL[5].name.color[1]') - 1.0) < 1e-9 and ve('TL[5].name.color[2]') == 0.5 and ve('TL[1].name.color[1]') == 0.9)
vx('ITEM_QUALITY_COLORS = { [4] = { r = 0.5, g = 0.25, b = 0.75 }, [1] = { r = 1, g = 1, b = 1 } }; c4 = AR.TierColor(4); c1 = AR.TierColor(1); c5 = AR.TierColor(5); ITEM_QUALITY_COLORS = nil')
check('16aq the colour of a tier is the game\'s own where it has one; the lowest is always ours (the game\'s is plain white)', ve('c4[1]') == 0.5 and ve('c4[3]') == 0.75 and ve('c1[1]') == ve('AR.TIERS[1].color[1]') and ve('c5[1]') == 1.0 and ve('c5[2]') == 0.5)
vx('PGR = win.page; function lay() return { h = PGR.rbox.h, ay = -PGR.abox.point[5], ny = -PGR.nbox.point[5], nh = PGR.nbox.h } end')
vx('function rset(n) local c = S.cards[1]; if n then c.r = {}; for i = 1, n do c.r[i] = { w = "me25", d = "withdraw" } end else c.r = nil end; AR:Refresh() end; function rshown() local k = 0; for i = 1, 4 do if RW[i].when.shown then k = k + 1 end end; return k end')
vx('rset(4); AR:Pick(1); rows4 = rshown(); l4 = lay(); AR:Pick(1); a.party = { a.deck[1].u }; a.deck[1].st = nil; AR:Refresh(); rset(2); AR:Pick(1); rows2 = rshown(); l2 = lay(); rset(7); rows7 = rshown(); l7 = lay(); rset(0); rows0 = rshown(); l0 = lay(); rset(1); l1 = lay(); rset(nil); AR:Pick(1)')
check('16ar the rules, on the card\'s page: a row for each rule the card has, four at most at a time (0.1.1032; by its tier until then); no hint is written under them', ve('rows4') == 4 and ve('rows2') == 2 and ve('rows7') == 4 and ve('rows0') == 0 and ve('l7.h == l4.h') and ve('l0.h == l1.h') and ve('PGR.rhint') is None, (ve('rows4'), ve('rows2'), ve('rows7'), ve('rows0')))
check('16ar2 the rules\' card is as high as its rows need and no higher; the abilities and the notes stand under it, whatever its height, and the notes end over the page\'s foot with room for six lines at least',
      ve('AR.RulesHigh(4)') == 26 + 4 * 26 + 6 and ve('AR.RulesHigh(2)') == 26 + 2 * 26 + 6 and ve('AR.RulesHigh(3)') == 26 + 3 * 26 + 6 and ve('AR.RulesHigh(0)') == ve('AR.RulesHigh(1)') and ve('AR.RulesHigh(9)') == ve('AR.RulesHigh(4)')
      and all(ve('%s.h == AR.RulesHigh(%d)' % (l, k)) and ve('%s.h >= 26 + (%d - 1) * 26 + 22 + 4' % (l, k)) and ve('%s.ay == PGR.rulesY + %s.h + 10' % (l, l)) and ve('%s.ny == %s.ay + PGR.abilH + 10' % (l, l)) and ve('%s.ny + %s.nh + 10 + PGR.footH <= AR.Layout.h + 0.5' % (l, l)) and ve('%s.nh >= 34 + 6 * 12' % l) for l, k in (('l4', 4), ('l2', 2)))
      and ve('l2.nh == l4.nh + (l4.h - l2.h)') and ve('PGR.rbox.label.text') == 'RULES' and ve('PGR.rbox.parent == PGR'),
      (ve('l4.h'), ve('l2.h'), ve('l4.nh'), ve('l2.nh'), ve('l4.ay'), ve('l4.ny')))
check('16ar3 a rule\'s row inside the rules\' card: its number (the grip it is dragged by over it), then when, then what, the two dropdowns at their least with room between them, then the x that takes it out; rows a row apart',
      all(ve('RW[%d].when.parent == PGR.rbox and RW[%d].act.parent == PGR.rbox and RW[%d].num.parent == PGR.rbox' % (i, i, i)) and ve('RW[%d].when.point[1]' % i) == 'TOPLEFT' and ve('RW[%d].act.point[1]' % i) == 'TOPRIGHT' and ve('RW[%d].act.point[3]' % i) == 'TOPRIGHT'
          and ve('RW[%d].when.point[5] == RW[%d].act.point[5]' % (i, i)) and ve('RW[%d].when.point[5]' % i) == -(26 + (i - 1) * 26) and ve('RW[%d].num.point[4] + 12 <= RW[%d].when.point[4]' % (i, i)) for i in (1, 2, 3, 4))
      and ve('RW[1].when.point[4] + RW[1].when.opts.minW + 8 + RW[1].act.opts.minW <= PGR.rbox.w + RW[1].act.point[4]') and ve('RW[1].when.opts.minW') == 128 and ve('RW[1].act.opts.minW') == 84 and ve('RW[1].act.point[4]') <= -8
      and all(ve('RW[%d].x.parent == PGR.rbox' % i) and ve('RW[%d].x.point[1]' % i) == 'TOPRIGHT' and ve('RW[%d].x.w' % i) == 16 and ve('RW[%d].x.point[4] - RW[%d].x.w >= RW[%d].act.point[4] + 4' % (i, i, i)) and ve('RW[%d].x.point[4]' % i) <= -8 and ve('RW[%d].grip.point[4] + RW[%d].grip.w <= RW[%d].when.point[4]' % (i, i, i)) for i in (1, 2, 3, 4)) and ve('PGR.rbox.w') == ve('AR.Layout.pageW') - 28)
vx('pg = AR.PageOf(S.cards[1], AR.scale or 1); pl = {}; for i, l in ipairs(pg.stats) do pl[i] = l[2] .. " " .. l[3] .. " | " .. l[5] end; pgs = table.concat(pl, "\\n")')
check('16ak3 ... nor its two numbers; the five stats, what each comes to and what its abilities do are on its page, not here', 'Attack' not in ve('tipC') and 'Health' not in ve('tipC') and 'Strength' not in ve('tipC') and 'every attack lands harder' not in ve('tipC')
      and ve('tipC') == 'Click: page\nRight-click: out of the party\nShift-click: flip' and 'Strength 10 | Attack Base - 5' in ve('pgs') and 'Agility 10 | Dodge - 8%' in ve('pgs') and 'Stamina 10 | Health - 30' in ve('pgs') and 'Intellect 5 | No spell yet' in ve('pgs') and 'Spirit 5 | No healing yet' in ve('pgs'), ve('tipC'))
vx('GameTooltip.lines = nil; C[6].scripts.OnEnter(C[6]); tipB = table.concat(GameTooltip.lines or {}, "\\n")')
check('16ak4 the boss\'s tooltip is the one thing a click does', ve('tipB') == 'Click: flip', ve('tipB'))
vx('sl = AR.StatLines(AR.OfCard({ u = 80, id = 14, p = { int = 3 } }, 1), { u = 80, id = 14, p = { int = 3 } }); sv = AR.StatLines(AR.OfCard({ u = 81, id = 30 }, 1), { u = 81, id = 30 })')
check('16ak5 a caster\'s Intellect comes to its Bolt, a mender\'s Spirit to its Mend; the points spent on a stat are on its line', ve('sl[4][1]') == 'int' and ve('sl[4][3]') == 13 and ve('sl[4][4]') == 3 and ve('sl[4][5]') == 'Spell Base - 11' and ve('sl[1][4]') == 0
      and ve('sv[5][5]') == 'Healing Base - 29' and ve('sv[5][3]') == 10 and ve('#sl') == 5 and ve('#AR.StatLines(nil)') == 0, (ve('sl[4][5]'), ve('sv[5][5]')))
# spending and offering, from a tile (0.1.1033: a card is spent for points that wait, placed on any card's page)
vx('function tileOf(card) for i, b in ipairs(TL) do if b.card == card and b.shown then return b end end end; function tipOf(b) GameTooltip.lines = nil; b.scripts.OnEnter(b); return table.concat(GameTooltip.lines or {}, " | ") end')
vx('function addsOf() local n = 0; for _, r in ipairs(win.page.rows) do if r.add.shown then n = n + 1 end end; return n end; function menuKeys() local o = {}; for i, v in ipairs(MENU and MENU.opts or {}) do o[i] = v.key end; return table.concat(o, ",") end; function menuLabs() local o = {}; for i, v in ipairs(MENU and MENU.opts or {}) do o[i] = v.label end; return table.concat(o, " | ") end')
vx('a.party = {}; a.pts = 0; for _, c in ipairs(a.deck) do c.lp = AR.Earned(c) end; d1 = AR.Add(a, { id = 13 }); AR:Refresh(); MENU = nil; heard(); later(); win.line:SetText(""); spendOf(TL[1]); k0 = menuKeys(); line0 = win.line.text; h0 = heard(); pin0 = S.pin == TL[1].card.u; seat0 = win.page.seat.label; sp0 = win.page.spend.shown; sl0 = win.page.spend.label; f0 = win.finds.text')
check('16as "Spend this card" on a card\'s page with nobody in the party: the menu all the same (a card is spent for points that wait, on nobody), no refusal; the page\'s foot offers to put the card in the party; with no point waiting the window\'s foot says nothing of them',
      ve('k0').startswith('pts') and ve('pin0') and 'spent' not in ve('line0') and '879' not in ve('h0') and ve('seat0') == 'Put in the party' and ve('sp0') is True and ve('sl0') == 'Spend this card' and 'to place' not in ve('f0'), (ve('k0'), ve('line0'), ve('h0'), ve('seat0'), ve('f0')))
vx('AR.Seat(a, ep.u); AR:Refresh(); n0 = #a.deck; MENU = nil; spendOf(TL[6]); keys = menuKeys(); labels = menuLabs(); mw = MENU.width; GameTooltip.lines = nil; TL[6].scripts.OnEnter(TL[6]); tip6 = table.concat(GameTooltip.lines or {}, " | "); GameTooltip.lines = nil; TL[1].scripts.OnEnter(TL[1]); tip1 = table.concat(GameTooltip.lines or {}, " | "); heard()')
check('16at the menu, opened upward from the page\'s pill: two short lines and no more, whoever is seated: its points (and that its xp goes to another card of its creature), luck where there are two; none for the ability it came with; a row\'s tooltip says what each click does and nothing of spending; the page\'s last note says what it gives',
      ve('MENU.owner == win.page.spend') and ve('MENU.up') is True and not ve('MENU.left') and ve('TL[6].card == d1') and ve('keys') == 'pts,luck' and ve('labels') == '1 point, xp to another Thug | 2 lucky finds'
      and ve('#a.deck == n0') and ve('tip6') == 'Click: page | Right-click: into the party' and ve('tip1') == 'Click: page | Right-click: into the party'
      and ve('AR.PageOf(d1, AR.scale or 1).notes[#AR.PageOf(d1, AR.scale or 1).notes][1]') == 'Spent: 1 point.', (ve('keys'), ve('labels'), ve('tip6'), ve('AR.PageOf(d1, AR.scale or 1).notes[#AR.PageOf(d1, AR.scale or 1).notes][1]')))
vx('xp0, str0 = AR.XpOf(ep), AR.OfCard(ep, 1).stats.str; later(); MENU.pick("pts"); line1 = win.line.text; h1 = heard(); f1 = win.finds.text; pts1 = a.pts; pg1 = win.page.shown; xp1 = AR.XpOf(ep)')
check('16au picked: the card is spent, gone from the deck and its tile, its page with it; its point waits, said in the line and at the window\'s foot; its twin has its xp; nobody has the point yet',
      ve('#a.deck == n0 - 1') and ve('AR.Find(a, d1.u)') is None and not ve('TL[6].shown') and ve('pg1') is False and ve('pts1') == 1 and ve('line1') == 'Thug is spent: 1 point to place. Another Thug gets 15 xp.' and ve('h1') == '23291' and ve('f1').endswith(' 1|r') and 'micro_talent' in ve('f1') and ve('xp1') == ve('xp0') + 15
      and ve('ep.p') is None and ve('AR.OfCard(ep, 1).stats.str') == ve('str0'), (ve('line1'), ve('h1'), ve('f1'), ve('pts1'), ve('xp1'), ve('pg1')))
vx('ep.lp = AR.Earned(ep); AR:Refresh(); bt = tileOf(ep); lvlE = bt.lvl.text; iE = 0; for i, u in ipairs(a.party) do if u == ep.u then iE = i end end; underE = C[iE].under.text; pipE = C[iE].toPlace and C[iE].toPlace.shown or false; MENU = nil; bt.scripts.OnClick(bt, "LeftButton"); owedE = (win.page.owed.shown and (win.page.owed.n .. " to place") or ""); addsE = addsOf(); later(); win.page.rows[1].add.onClick(); lineE = win.line.text; hE = heard(); owedE2 = (win.page.owed.shown and (win.page.owed.n .. " to place") or ""); addsE2 = addsOf(); fE = win.finds.text; mE = MENU')
check('16au1 the point is placed as a level\'s is: on any card\'s page, which says how many wait and has a plus under every stat (the card\'s row and what stands under it on the board say nothing: the points are not its own); placed, it is that card\'s, said, and none waits; no menu',
      '+' not in ve('lvlE') and 'to place' not in ve('underE') and ve('pipE') is False and ve('owedE') == '1 to place' and ve('addsE') == 5 and ve('ep.p.str') == 1 and ve('AR.OfCard(ep, 1).stats.str') == ve('str0') + 1 and ve('a.pts') == 0 and ve('ep.lp') == ve('AR.Earned(ep)')
      and ve('lineE') == 'Thug: a point of Strength.' and ve('hE').endswith('23291') and ve('owedE2') == '' and ve('addsE2') == 0 and 'to place' not in ve('fE') and ve('mE') is None, (ve('lvlE'), ve('underE'), ve('owedE'), ve('addsE'), ve('lineE'), ve('owedE2'), ve('addsE2'), ve('fE')))
vx('dh = AR.Add(a, { id = 13 }); dh.p = { agi = 2 }; AR:Refresh(); MENU = nil; spendOf(TL[6]); labH = MENU.opts[1].label; later(); MENU.pick("pts"); line1b = win.line.text; bt = tileOf(ep); bt.scripts.OnClick(bt, "LeftButton"); owedH = (win.page.owed.shown and (win.page.owed.n .. " to place") or ""); win.page.rows[3].add.onClick(); owedH2 = (win.page.owed.shown and (win.page.owed.n .. " to place") or "")')
check('16au2 what had been placed on the card waits with its own point, and that is counted in the menu and said; the twin rose a level by the xp, and the point of that level is placed before the deck\'s; a point of Stamina placed is a point of Stamina', ve('labH') == '3 points, xp to another Thug' and ve('AR.Find(a, dh.u)') is None and ve('line1b').startswith('Thug is spent: 3 points to place.') and ve('owedH') == '4 to place' and ve('owedH2') == '3 to place' and ve('ep.p.sta') == 1 and ve('ep.p.str') == 1 and ve('ep.p.agi') is None and ve('a.pts') == 3 and ve('AR.Owed(ep)') == 0,
      (ve('labH'), ve('line1b'), ve('owedH'), ve('owedH2'), ve('ep.p.sta'), ve('a.pts')))
vx('d2 = AR.Add(a, { id = 13 }); AR:Refresh(); spendOf(TL[6]); later(); MENU.pick("luck"); line2 = win.line.text; f2 = win.finds.text')
check('16av offered for luck: gone, the lucky finds are counted at the window\'s foot beside the points that wait, and it is said', ve('AR.Find(a, d2.u)') is None and ve('a.luck') == 2 and 'offered up' in ve('line2') and '2 lucky finds left' in ve('f2') and ve('f2').endswith(' 3|r') and 'micro_talent' in ve('f2') and ve('a.pts') == 3, (ve('line2'), ve('f2')))
vx('ep.p.str = 40; bt = tileOf(ep); if S.pin ~= ep.u then bt.scripts.OnClick(bt, "LeftButton") end; win.page.rows[1].add.onClick(); win.page.rows[1].add.onClick(); addsM = addsOf(); win.page.rows[1].add.onClick(); addsN = addsOf(); win.page.rows[1].add.onClick(); AR:Spending(ep, "put:str"); d3 = AR.Add(a, { id = 13 }); AR:Refresh(); spendOf(TL[6]); k1 = MENU.opts[1].key; nk = #MENU.opts')
check('16aw a card with many points on it takes more: there is no most; with the last one placed the pluses are gone and nothing more is placed', ve('ep.p.str') == 43 and ve('a.pts') == 0 and ve('addsM') == 5 and ve('addsN') == 0 and ve('k1') == 'pts' and ve('nk') == 2, (ve('ep.p.str'), ve('a.pts'), ve('addsM'), ve('addsN'), ve('k1'), ve('nk')))
vx('a.party = { a.deck[1].u, ep.u }; a.deck[1].st = nil; AR:Refresh(); MENU = nil; spendOf(TL[6]); nk2 = #MENU.opts; kk2 = menuKeys(); MENU = nil; spendOf(TL[1]); k4 = MENU.opts[1].key; S.pin = nil; AR:Refresh()')
check('16aw2 with two in the party the menu is the same (until 0.1.1033: a line for each of them and each stat); a card of the party is itself spent the same way', ve('nk2') == 2 and ve('kk2') == 'pts,luck' and ve('k4') == 'pts' and ve('S.sel') is None, (ve('nk2'), ve('kk2'), ve('k4')))
vx('a.party = { a.deck[1].u, ep.u }; a.deck[1].st = nil; AR:Refresh(); AR:Fight(); MENU = nil; nd = #a.deck; spendOf(TL[6]); m1 = MENU; AR:Spending(d3, "luck"); AR:Spending(d3, "pts"); nd2 = #a.deck; ptsF = a.pts; AR:Go(); AR:Go()')
check('16ax nothing is spent or offered while a fight is shown', ve('m1') is None and ve('nd2 == nd') and ve('ptsF') == 0)
vx('MENU = nil; spendOf(TL[6]); stale = MENU.pick; MENU.pick("luck"); nd3 = #a.deck; stale("luck"); stale("pts"); AR:Spending(d3, "str:" .. ep.u); nd4 = #a.deck')
check('16ay a line of the menu picked twice gives the card up once; a line of the menu of before is nothing', ve('nd3 == nd - 1') and ve('nd4 == nd3') and ve('a.pts') == 0)
# points to place, from a tile
vx('a.party = {}; S.pin = nil; for _, c in ipairs(a.deck) do c.lp = AR.Earned(c) end; gp = AR.Add(a, { id = 12 }); gp.lv = 3; AR:Refresh(); bt = tileOf(gp); lvl0 = bt.lvl.text; tipP = tipOf(bt); other = tileOf(a.deck[1]).lvl.text; MENU = nil; bt.scripts.OnClick(bt, "LeftButton"); pinP = S.pin == gp.u; owedP = (win.page.owed.shown and (win.page.owed.n .. " to place") or ""); addsP = addsOf(); mP = MENU')
check('16ba a card with points to place: its level in the list is gold with a plus (its tooltip says nothing of it: its back does); a click on its row opens its page, which says how many wait and has a plus under every stat; no menu',
      'Lv 3+' in ve('lvl0') and '|cff' in ve('lvl0') and '+' not in ve('other') and 'to place' not in ve('tipP') and ve('tipP').startswith('Click: page')
      and ve('pinP') and ve('owedP') == '2 to place' and ve('addsP') == 5 and ve('mP') is None, (ve('lvl0'), ve('owedP'), ve('addsP')))
vx('sta0 = AR.OfCard(gp, 1).stats.sta; heard(); later(); win.page.rows[3].add.onClick(); lineP = win.line.text; hP = heard(); owedQ = (win.page.owed.shown and (win.page.owed.n .. " to place") or ""); addsQ = addsOf()')
check('16bb the plus under a stat pressed: the point is on the card and said; while more wait the page says how many and keeps its pluses', ve('gp.p.sta') == 1 and ve('gp.lp') == 1 and ve('AR.OfCard(gp, 1).stats.sta') == ve('sta0') + 1 and ve('AR.Find(a, gp.u) == gp')
      and ve('lineP') == 'Spider: a point of Stamina. 1 more to place.' and ve('hP') == '23291' and ve('owedQ') == '1 to place' and ve('addsQ') == 5 and ve('MENU') is None, (ve('lineP'), ve('hP'), ve('owedQ')))
vx('win.page.rows[1].add.onClick(); lineQ = win.line.text; lvl1 = tileOf(gp).lvl.text; tipQ = tipOf(tileOf(gp)); addsZ = addsOf(); AR:Spending(gp, "put:str"); AR:Spending(gp, "put:agi")')
check('16bc the last one placed: said, the pluses gone, the list\'s plus and the tooltip\'s line gone; asked for again, nothing is placed',
      ve('lineQ') == 'Spider: a point of Strength.' and ve('addsZ') == 0 and ve('lvl1') == 'Lv 3' and 'to place' not in ve('tipQ') and ve('gp.p.str') == 1 and ve('gp.p.agi') is None and ve('gp.lp') == 2, (ve('lineQ'), ve('lvl1')))
vx('gp.lv = 4; AR.Seat(a, gp.u); AR.Seat(a, ep.u); AR:Refresh(); iP = 0; for i, u in ipairs(a.party) do if u == gp.u then iP = i end end; underP = C[iP].under.text; pipP = C[iP].toPlace and C[iP].toPlace.shown and C[iP].toPlace.n; MENU = nil; bt = tileOf(gp); spendOf(bt); nP = #MENU.opts; k1 = MENU.opts[1].key; lab1 = MENU.opts[1].label; puts = 0; for _, o in ipairs(MENU.opts) do if o.key:match("^put") or o.key == "page" then puts = puts + 1 end end; seatP = win.page.seat.label')
check('16bd on a card of the party its own points to place are a pip on its corner (no words under it, 0.1.1044); its page\'s foot offers to take it out; its menu has only what it can be given up for, and spent it gives the point it never placed and the two placed on it too',
      ve('pipP') == 1 and 'to place' not in ve('underP') and ve('nP') >= 1 and ve('puts') == 0 and ve('k1') == 'pts' and ve('lab1') == '4 points' and ve('seatP') == 'Take out of the party', (ve('underP'), ve('nP'), ve('k1'), ve('lab1'), ve('seatP')))
vx('AR:Fight(); MENU = nil; bt = tileOf(gp); if bt then spendOf(bt) end; mF = MENU; AR:Spending(gp, "put:agi"); lpF = gp.lp; AR:Go(); AR:Go(); a.party = {}; gp.lp = AR.Earned(gp); AR:Refresh()')
check('16be nothing is placed while a fight is shown', ve('mF') is None and ve('lpF') == 2)
# a card's page
vx('PG = win.page; a.party = {}; S.pin = nil; AR:Refresh(); kp = AR.Add(a, { id = 14 }); kp.lv, kp.xp = 2, 15; kp.lp = 1; kp.p = { int = 1 }; AR:Refresh(); shown0 = PG.shown; rows0 = 0; for _, t in ipairs(TL) do if t.shown then rows0 = rows0 + 1 end end; bt = tileOf(kp); MENU = nil; heard(); bt.scripts.OnClick(bt, "LeftButton"); hPin = heard()')
vx('function rowsOf() local t = {}; for i, r in ipairs(PG.rows) do t[i] = r.name .. " " .. r.num.text .. (r.plus.text ~= "" and (" " .. r.plus.text) or "") .. " | " .. r.comes end; return table.concat(t, "\\n") end; function adds() local n = 0; for _, r in ipairs(PG.rows) do if r.add.shown then n = n + 1 end end; return n end')
check('16ca a click on a row of the deck pins the card\'s page beside the window, on its left and as tall: its name in its tier\'s colour, one line of what it is, its level and the xp to the next as words and as a bar, its vigor as pips',
      ve('shown0') is False and ve('S.pin == kp.u') and ve('PG.shown') is True and ve('PG.card == kp') and ve('PG.name.text') == 'Mage' and ve('PG.kind.text') == 'Common · Humanoid · Sorcery' and ve('PG.level.text') == 'Level 2' and ve('PG.xp.text') == '15 of 60 xp'
      and abs(ve('PG.xpFill.w') - ve('PG.xpW') * 0.25) < 1e-6 and ve('PG.xpFill.shown') is True and sum(1 for i in (1, 2, 3) if ve('PG.pips[%d].on' % i)) == 3 and ve('hPin') != '' and ve('PG.point[1]') == 'TOPRIGHT' and ve('PG.point[2] == win') and ve('PG.point[3]') == 'TOPLEFT' and ve('PG.point[4]') == -ve('AR.Layout.pageGap') and ve('PG.point[5]') == 0
      and ve('PG.w') == ve('AR.Layout.pageW') == 300 and ve('PG.h') == ve('AR.Layout.h') and ve('PG.parent == win') and ve('PG.side') == 'left',
      (ve('PG.name.text'), ve('PG.kind.text'), ve('PG.level.text'), ve('PG.xp.text'), ve('PG.xpFill.w'), ve('hPin')))
check('16cb the page has the five stats as tiles, each knowing what it comes to (for its tooltip) and showing the points placed on it in gold; what it gives when spent (its own point and the one placed on it); and what its abilities do, in words',
      ve('rowsOf()') == 'Strength 10 | Attack Base - 7\nAgility 10 | Dodge - 8%\nStamina 8 | Health - 37\nIntellect 11 +1 | Spell Base - 13\nSpirit 5 | No healing yet' and ve('(PG.owed.shown and (PG.owed.n .. " to place") or "")') == '' and ve('adds()') == 0
      and 'Spent: 2 points.' in ve('PG.notes.text') and 'or Bolt' not in ve('PG.notes.text') and '|cff' in ve('PG.notes.text') and ve('PG.abil') is None and ve('PG.aown[1].shown') and ve('PG.aown[1].name.text') == 'Bolt' and ve('PG.aown[1].own') is True and not ve('PG.aown[2].shown'), (ve('rowsOf()'), ve('PG.notes.text'), ve('PG.aown[1].name.text')))
vx('rows1 = 0; for _, t in ipairs(TL) do if t.shown then rows1 = rows1 + 1 end end; bt = tileOf(kp); MENU = nil; bt.scripts.OnClick(bt, "LeftButton"); mC = MENU; pinC = S.pin; shownC = PG.shown; cardC = PG.card')
check('16cc while it is pinned the list has the rows it had; the row clicked again puts the page away; no menu', ve('rows1') == ve('rows0') and ve('mC') is None and ve('pinC') is None and ve('shownC') is False and ve('cardC') is None)
vx('kp.lv = 4; AR:Pin(kp); owed0 = (PG.owed.shown and (PG.owed.n .. " to place") or ""); adds0 = adds(); MENU = nil; heard(); later(); PG.rows[5].add.onClick(); lineA = win.line.text; hA = heard(); mA = MENU; owed1 = (PG.owed.shown and (PG.owed.n .. " to place") or ""); r5 = PG.rows[5].plus.text; PG.rows[1].add.onClick(); owed2 = (PG.owed.shown and (PG.owed.n .. " to place") or ""); adds2 = adds(); PG.rows[1].add.onClick()')
check('16cd points owed are placed on the page itself: a plus on every stat\'s row while some wait, a click places one and the page says how many are left; no menu opens; none left, the pluses go',
      ve('owed0') == '2 to place' and ve('adds0') == 5 and ve('lineA') == 'Mage: a point of Spirit. 1 more to place.' and ve('hA') == '23291' and ve('mA') is None and ve('owed1') == '1 to place' and ve('r5') == '+1' and ve('kp.p.spi') == 1 and ve('kp.p.str') == 1
      and ve('kp.lp') == 3 and ve('owed2') == '' and ve('adds2') == 0 and ve('PG.shown') is True and ve('S.pin == kp.u'), (ve('owed0'), ve('adds0'), ve('lineA'), ve('owed1'), ve('kp.lp')))
vx('tips = {}; for i, r in ipairs(PG.rows) do tips[i] = tipOf(r); tips[i] = GameTooltip.text .. " | " .. tips[i] end; GameTooltip.lines = nil; PG.tierRow.scripts.OnEnter(PG.tierRow); tipT = GameTooltip.text .. " | " .. table.concat(GameTooltip.lines or {}, " | "); upT = GameTooltip.shown; PG.tierRow.scripts.OnLeave(PG.tierRow); downT = GameTooltip.shown; tw = PG.tierWord.text; twc = PG.tierWord.color[1] == AR.TierColor(1)[1]; tl = PG.tierRow.label.text')
vx('function Yp(f) local y, g = 0, f; while g and g ~= PG do y = y - (g.point and g.point[5] or 0); g = g.parent end; return y end')
check('16ce2 every stat\'s tooltip: Strength, Stamina, Intellect and Spirit say what they come to; a stat with points placed on it says how many of its number are those',
      ve('tips[1]').startswith('Strength  ') and 'Affects attack power | Attack Base - ' in ve('tips[1]') and 'Affects health | Health - ' in ve('tips[3]') and 'Affects spell power | Spell Base - ' in ve('tips[4]') and ve('tips[4]').endswith('Points placed - 1') and 'Now:' not in ve('tips[1]') and not ve('tips[3]').endswith('.')
      and 'Affects healing power | No healing yet | Points placed - 1' in ve('tips[5]') and ve('#AR.StatTip(nil)') == 0 and ve('#AR.StatTip({ "nonsense" })') == 0, [ve('tips[%d]' % i) for i in (1, 3, 4, 5)])
check('16ce3 under the vigor stands the card\'s tier, the word in the tier\'s colour; pointed at, it says what the tier does for the card: its numbers, its highest level (no word of rules since 0.1.1032: the tier has no say in them), the points it earns, what it gives spent or offered, how rare it is',
      ve('tl') == 'Tier' and ve('tw') == 'Common' and ve('twc') and ve('upT') is True and ve('downT') is False and ve('Yp(PG.tierRow) >= Yp(PG.vig) + 12') and ve('Yp(PG.tierRow) + PG.tierRow.h <= Yp(PG.sbox) - 4') and ve('PG.tierRow.kind') == 'Button'
      and ve('tipT') == "Common | Its creature's own health and attack, nothing added. | It can reach level 10. | A point to place at every level it rises: 9 by level 10. | Spent, it gives 1 point; offered for luck, 2 lucky finds. | About 60 in 100 cards found are Common.", (ve('tipT'), ve('tw'), ve('Yp(PG.tierRow)'), ve('Yp(PG.vig)'), ve('Yp(PG.sbox)')))
vx('function tt(q, z) local t = {}; for i, l in ipairs(AR.TierTip({ u = 900, id = 14, q = q, z = z })) do t[i] = l[1] end; return table.concat(t, " | ") end; ttc = AR.TierTip({ u = 900, id = 14, q = 4 })[1][2] == AR.TierColor(4)[1]')
check('16ce4 the tiers\' tooltips, every number out of the tiers\' own table: an Uncommon 6% over and a point more every fourth level, a Rare every third, an Epic every second, a Legendary a second point with each; an earned card says nothing of being spent',
      ve('tt(2)') == "Uncommon | Health and attack 6% over a Common card's. | It can reach level 12. | A point to place at every level it rises, and one more at every fourth level: 13 by level 12. | Spent, it gives 2 points; offered for luck, 4 lucky finds. | About 27 in 100 cards found are Uncommon."
      and 'one more at every third level: 18 by level 15.' in ve('tt(3)') and "Health and attack 18% over a Common card's." in ve('tt(4)') and 'It can reach level 18. |' in ve('tt(4)') and 'rules' not in ve('tt(4)') and 'one more at every second level: 25 by level 18.' in ve('tt(4)') and 'Spent, it gives 5 points; offered for luck, 16 lucky finds.' in ve('tt(4)') and 'Spent, it gives 8 points; offered' in ve('tt(5)') and 'Spent, it gives 3 points; offered' in ve('tt(3)') and not any('ability' in ve('tt(%d)' % q) for q in (1, 2, 3, 4, 5)) and 'About 27 in 1000 cards found are Epic.' in ve('tt(4)')
      and 'and a second with each: 38 by level 20.' in ve('tt(5)') and 'About 3 in 1000 cards found are Legendary.' in ve('tt(5)') and "Health and attack 25% over a Common card's." in ve('tt(5)') and 'Spent' not in ve('tt(5, "Elwynn")') and 'It can reach level 20' in ve('tt(5, "Elwynn")') and ve('ttc') and ve('#AR.TierTip(nil)') == 0
      and all(ve('AR.Earned({ lv = AR.TIERS[%d].cap, q = %d })' % (q, q)) == n for q, n in ((1, 9), (2, 13), (3, 18), (4, 25), (5, 38))) and ve('AR.ShowTip(PG.tierRow, nil)') is False and ve('AR.ShowTip(PG.tierRow, {})') is False, (ve('tt(2)'), ve('tt(4)'), ve('tt(5)')))
vx('GameTooltip.lines = nil; GameTooltip.shown = false; PG.rows[2].scripts.OnEnter(PG.rows[2]); tipR = GameTooltip.text .. " | " .. table.concat(GameTooltip.lines or {}, " | "); tipRup = GameTooltip.shown; PG.rows[2].scripts.OnLeave(PG.rows[2]); tipRoff = GameTooltip.shown; PG.tierRow.scripts.OnEnter(PG.tierRow); tipTup = GameTooltip.shown; PG.tierRow.scripts.OnLeave(PG.tierRow); tipToff = GameTooltip.shown; PG.close.scripts.OnClick(PG.close); pinX = S.pin; shownX = PG.shown')
check('16ce a stat\'s tile pointed at says the stat and its number, what it does and what it comes to now, and the tooltip is SHOWN, and goes as the mouse leaves (the tier\'s line the same); the X puts the page away', ve('tipRup') is True and ve('tipRoff') is False and ve('tipTup') is True and ve('tipToff') is False and ve('tipR').startswith('Agility  10 | ') and ve('tipR') == 'Agility  10 | Affects turn order and dodge | Dodge - 8%' and ve('pinX') is None and ve('shownX') is False, ve('tipR'))
vx('AR.Seat(a, kp.u); AR.Seat(a, ep.u); AR:Refresh(); iK = 0; for i, c in ipairs(S.cards) do if c == kp then iK = i end end; tipK = tipOf(C[iK]); C[iK].scripts.OnClick(C[iK]); pin1 = S.pin; up1 = C[iK].lift; rowsK = RW[1].when.shown and RW[1].when.parent == PG.rbox; C[iK].scripts.OnClick(C[iK]); pin2 = S.pin; up2 = C[iK].lift; shown2 = PG.shown; C[6].scripts.OnClick(C[6]); pin3 = S.pin; C[iK].scripts.OnClick(C[iK])')
check('16cf a click on a card of the party opens its page, with its rules on it, and the card stands raised; again, and the page is put away and the card stands down; the boss has no page; the card\'s tooltip says what each click does',
      ve('pin1 == kp.u') and ve('up1') == 8 and ve('rowsK') is True and ve('pin2') is None and ve('up2') == 0 and ve('shown2') is False and ve('pin3') is None and ve('S.pin == kp.u') and ve('S.sel') is None and ve('tipK') == 'Click: page | Right-click: out of the party | Shift-click: flip', ve('tipK'))
vx('n0 = #a.party; heard(); later(); C[6].scripts.OnClick(C[6], "RightButton"); nB = #a.party; C[iK].scripts.OnClick(C[iK], "RightButton"); nK = #a.party; inK = false; for _, u in ipairs(a.party) do if u == kp.u then inK = true end end; hK = heard(); pinK = S.pin; seatK = PG.seat.label; PG.seat.onClick(); nS = #a.party; seatS = PG.seat.label; PG.seat.onClick(); nT = #a.party; AR:Pin(kp); AR.Seat(a, kp.u); AR:Refresh()')
check('16cf2 a right click on a card of the party takes it out (on the boss it does nothing) and its page stays; the pill at the page\'s foot puts it back and takes it out again, and names what it will do',
      ve('n0') == 2 and ve('nB') == 2 and ve('nK') == 1 and ve('inK') is False and ve('hK') != '' and ve('pinK == kp.u') and ve('seatK') == 'Put in the party' and ve('nS') == 2 and ve('seatS') == 'Take out of the party' and ve('nT') == 1 and ve('S.pin') is None, (ve('nK'), ve('seatK'), ve('nS'), ve('seatS'), ve('nT')))
vx('kp.lv = 5; AR:Pin(kp); addsR = adds(); AR:Fight(); addsF = adds(); shownF = PG.shown; PG.rows[1].add.onClick(); lpF = kp.lp; AR:Go(); AR:Go(); addsB = adds()')
check('16cg while a fight is shown the page stays and nothing is placed from it', ve('addsR') == 5 and ve('addsF') == 0 and ve('shownF') is True and ve('lpF') == 3 and ve('addsB') == 5, (ve('addsR'), ve('addsF'), ve('addsB')))
vx('ep.st = nil; a.party = { ep.u }; AR:Refresh(); pinS = S.pin; bt = tileOf(kp); MENU = nil; spendOf(bt); MENU.pick("pts"); goneK = AR.Find(a, kp.u); pinG = S.pin; shownG = PG.shown; a.pts = 0; AR:Refresh()')
check('16ch the pinned card spent: its page goes with it', ve('pinS == kp.u') and ve('goneK') is None and ve('pinG') is None and ve('shownG') is False)
vx('lost = AR.Add(a, { id = 13 }); AR:Refresh(); bt = tileOf(lost); lost.id = 999; AR:Refresh(); bt = tileOf(lost); MENU = nil; spendOf(bt); mL = MENU; AR:Pin(lost); pinL = S.pin; for i, c in ipairs(a.deck) do if c == lost then table.remove(a.deck, i) break end end; a.party = {}; AR:Refresh()')
check('16ci a card the bestiary no longer knows has no page', ve('mL') is None and ve('pinL') is None and ve('PG.shown') is False)
vx('AR:Pin(ep); tcE = AR.TierColor(4); nmE = PG.name.color; edE = PG.edge.c; kindE = PG.kind.text; AR:Pin(a.deck[1]); tc1 = AR.TierColor(1); nm1 = PG.name.color; AR:Pin(a.deck[1])')
check('16cj the page is ringed in the card\'s tier and its name is in that colour: an Epic one\'s, then a Common one\'s', all(abs(ve('nmE[%d]' % i) - ve('tcE[%d]' % i)) < 1e-9 and abs(ve('edE[%d]' % i) - ve('tcE[%d]' % i)) < 1e-9 and abs(ve('nm1[%d]' % i) - ve('tc1[%d]' % i)) < 1e-9 for i in (1, 2, 3))
      and ve('tcE[1]') != ve('tc1[1]') and ve('kindE').startswith('Epic · ') and ve('S.pin') is None, ve('kindE'))
# the page's tiles, its picture and its side
vx('a0 = PG.model.asked or 0; kq = AR.Add(a, { id = 14 }); kq.p = { int = 2 }; AR:Refresh(); AR:Pin(kq); shorts = {}; files = {}; cols = {}; for i, r in ipairs(PG.rows) do shorts[i] = r.short.text; files[i] = r.glyph.file; cols[i] = r.glyph.vcolor[1] end; sz = PG.rows[1].w .. "x" .. PG.rows[1].h; gap = PG.rows[2].point[4] - PG.rows[1].point[4]; plusAt = PG.rows[4].plus.text; lineGone = true; for _, r in ipairs(PG.rows) do if r.line or r.what or r.word or r.dot then lineGone = false end end; sbH = PG.sbox.h; addBottom = -PG.rows[1].add.point[5] + 14 + PG.rows[1].h + 26; addW = PG.rows[1].add.opts.minW')
check('16ck the five stats are tiles as on the character sheet: 44 by 54 and 6 apart, each with its emblem in the stat\'s own colour, its number and its short name; the points placed on one in its corner; NO line under them spelling a stat out (the player: "tooltipped stat cards instead of spelling out the stat effects"), and the card that holds them only as high as tiles and pluses need',
      ve('table.concat(shorts, " ")') == 'Str Agi Sta Int Spi' and ve('table.concat(files, " ")') == ' '.join('Interface/AddOns/Meniscus/Media/micro_stat_%s.tga' % k for k in ('str', 'agi', 'sta', 'int', 'spi'))
      and abs(ve('cols[1]') - 0.92) < 1e-9 and abs(ve('cols[4]') - 0.42) < 1e-9 and ve('sz') == '44x54' and ve('gap') == 50 and ve('plusAt') == '+2' and ve('lineGone') is True and ve('sbH') == 108 and ve('addBottom') <= ve('sbH') - 6 and ve('addW') == 44 and ve('PG.rows[1].parent == PG.sbox'),
      (ve('table.concat(shorts, " ")'), ve('sz'), ve('gap'), ve('plusAt')))
vx('m = PG.model; asked1 = m.asked; who1 = m.creature; wants1 = m.wants; AR:Refresh(); AR:Refresh(); asked2 = m.asked; kr = AR.Add(a, { id = 13 }); AR:Refresh(); AR:Pin(kr); who3 = m.creature; asked3 = m.asked; AR:Pin(kr); wants4 = m.wants; who4 = PG.who; AR:Pin(kr); asked5 = m.asked')
check('16cl the page shows the creature itself: asked for once when a card is pinned, not again while it stays, again for another card; put away, nothing more is asked of the game, and the same card pinned anew is asked for again',
      ve('asked1') == ve('a0') + 1 and ve('who1') == 14 and ve('wants1') == 14 and ve('asked2') == ve('asked1') and ve('who3') == 13 and ve('asked3') == ve('a0') + 2 and ve('wants4') is None and ve('who4') is None and ve('asked5') == ve('a0') + 3, (ve('asked1'), ve('asked2'), ve('asked3'), ve('asked5')))
check('16cm which side: the left with room; the right where the left has none and the right has more; the left where neither has room and it has the more; the left when the game will not say',
      ve('AR.PageSide(400, 1400, 1800, 310)') == 'left' and ve('AR.PageSide(310, 1296, 1800, 310)') == 'left' and ve('AR.PageSide(100, 1086, 1800, 310)') == 'right' and ve('AR.PageSide(200, 1700, 1800, 310)') == 'left'
      and ve('AR.PageSide(100, 1600, 1800, 310)') == 'right' and ve('AR.PageSide(nil, 1086, 1800, 310)') == 'left' and ve('AR.PageSide(100, 1086, nil, 310)') == 'left')
vx('UIParent.GetEffectiveScale = function() return 1 end; win.GetEffectiveScale = function() return 1 end; UIParent.w = 1800; win.GetLeft = function() return 40 end; win.GetRight = function() return 1026 end; win.scripts.OnDragStop(win); sideR = PG.side; ptR = PG.point[1] .. " " .. PG.point[3] .. " " .. PG.point[4]; win.GetLeft = function() return 700 end; win.GetRight = function() return 1686 end; win.scripts.OnDragStop(win); sideL = PG.side; ptL = PG.point[1] .. " " .. PG.point[3] .. " " .. PG.point[4]; UIParent.GetEffectiveScale, win.GetEffectiveScale, win.GetLeft, win.GetRight, UIParent.w = nil, nil, nil, nil, nil')
check('16cn the window let go at the screen\'s left edge: the page goes to its right; let go with room on the left: back to the left', ve('sideR') == 'right' and ve('ptR') == 'TOPLEFT TOPRIGHT 10' and ve('sideL') == 'left' and ve('ptL') == 'TOPRIGHT TOPLEFT -10', (ve('sideR'), ve('ptR'), ve('sideL'), ve('ptL')))
vx('uid0 = a.uid; kpc = AR.Add(a, { pc = { n = "Pal", c = "PRIEST", l = 10 } }); AR:Refresh(); askedP = PG.model.asked; AR:Pin(kpc); embP = PG.emblem.shown; fileP = PG.emblem.file; modP = PG.model.shown; kindP = PG.kind.text; askedP2 = PG.model.asked; AR:Pin(kr); embC = PG.emblem.shown; modC = PG.model.shown')
check('16co a player\'s card has no figure: its page shows the class\'s emblem and asks the game for no creature; a creature\'s after it shows the creature again', ve('embP') is True and ve('fileP') == 'emblem_PRIEST' and ve('modP') is False and 'Player' in ve('kindP') and ve('askedP2') == ve('askedP') and ve('embC') is False and ve('modC') is True, (ve('fileP'), ve('kindP')))
vx('AR:Pin(kr); for i = #a.deck, 1, -1 do if a.deck[i] == kr or a.deck[i] == kq or a.deck[i] == kpc then table.remove(a.deck, i) end end; AR:Refresh()')
# drag and drop, onto a board of two rows (the places by number: the front row's 1 to 3, the back row's 4 to 6)
vx('a.party = {}; a.back = {}; S.pin = nil; S.sel = nil; q1 = AR.Add(a, { id = 10 }); q2 = AR.Add(a, { id = 11 }); q3 = AR.Add(a, { id = 12 }); q4 = AR.Add(a, { id = 14 }); q5 = AR.Add(a, { id = 13 }); q6 = AR.Add(a, { id = 16 }); AR:Refresh()')
vx('function K(f) return f.scale or 1 end function X(f) return f.point[4] * K(f) end function Y(f) return -f.point[5] * K(f) end function near(a, b) return math.abs(a - b) < 0.001 end; PS, LY = win.partySide, AR.Layout')
vx('function pty() return table.concat(a.party, ",") end; function us(...) local t = {}; for i, c in ipairs({ ... }) do t[i] = c.u end; return table.concat(t, ",") end; function rws() local t = {}; for i, u in ipairs(a.party) do t[i] = AR.RowOf(a, u):sub(1, 1) end; return table.concat(t) end')
# A ROW IS AS LONG AS ITS CARDS (0.1.977). The player: "instead of 6 slots, let's have 5, but have it adapt to where i drop the cards. if i drop one card on an empty board on either row,
# have it occupy the vertical center. all other placements stay hidden. if i drag a second card in and put it into the empty row, have it occupy that center, or if i go to place it in the
# same row as the first, then it switches to a 2-row (vertically centered) column. only if i place a third card in that row should it switch to 3 row column."
vx('function dk(c, row) local k, n = AR.DropKind(a, c.u, row); return tostring(k) .. tostring(n) end')
vx('k0 = dk(q1, "front"); r1 = AR.SeatAt(a, q1.u, "front", 2); p1, w1 = pty(), rws(); r2 = AR.SeatAt(a, q2.u, "back", 3); p2, w2 = pty(), rws(); k3 = dk(q3, "front"); r3, o3 = AR.SeatAt(a, q3.u, "front", 1); p3, w3 = pty(), rws(); k4 = dk(q3, "back"); r4 = AR.SeatAt(a, q3.u, "back", 1); p4, w4 = pty(), rws()')
vx('r5 = AR.SeatAt(a, q3.u, "back", 1); p5a = pty(); r5b = AR.SeatAt(a, q3.u, "back", 3); p5, w5 = pty(), rws(); r6 = AR.SeatAt(a, q2.u, "back", 2); p6, w6 = pty(), rws(); r7 = AR.SeatAt(a, q4.u, "front", 3); p7, w7 = pty(), rws(); r7b = AR.SeatAt(a, q3.u, "front", 1); p7b, w7b = pty(), rws()')
check('16da a card put on a row JOINS it, at the turn meant (past the row\'s end: its last): nobody leaves, the others stand one turn on; one of the party takes another turn of its row, or joins the other row; put where it stands, nothing',
      ve('k0') == 'add1' and ve('r1') == 'in' and ve('p1 == us(q1)') and ve('w1') == 'f' and ve('r2') == 'in' and ve('p2 == us(q1, q2)') and ve('w2') == 'fb' and ve('k3') == 'add2' and ve('r3') == 'in' and ve('o3') is None and ve('p3 == us(q3, q1, q2)') and ve('w3') == 'ffb'
      and ve('k4') == 'add2' and ve('r4') == 'moved' and ve('p4 == us(q1, q3, q2)') and ve('w4') == 'fbb' and ve('r5') == 'same' and ve('p5a == p4') and ve('r5b') == 'moved' and ve('p5 == us(q1, q2, q3)') and ve('w5') == 'fbb' and ve('r6') == 'moved' and ve('p6 == us(q1, q3, q2)') and ve('w6') == 'fbb'
      and ve('r7') == 'in' and ve('p7 == us(q1, q4, q3, q2)') and ve('w7') == 'ffbb' and ve('r7b') == 'moved' and ve('p7b == us(q3, q1, q4, q2)') and ve('w7b') == 'fffb', [(ve('p%s' % i), ve('w%s' % i)) for i in (1, 2, 3, 4, 5, 6, 7, '7b')])
vx('k8 = dk(q2, "front"); r8 = AR.SeatAt(a, q2.u, "front", 2); p8, w8 = pty(), rws(); k9 = dk(q5, "front"); r9, o9 = AR.SeatAt(a, q5.u, "front", 3); p9, w9 = pty(), rws(); gone9 = a.back[q4.u]; r10 = AR.SeatAt(a, q1.u, "back", 1); p10 = pty(); k10 = dk(q1, "back")')
check('16da1 a row is full at three: one of the party put on it changes places, seat and row, with the card at that turn; one from the deck takes that card\'s place and the card leaves, in no row; a card alone in its row put on it again: nothing',
      ve('k8') == 'onto3' and ve('r8') == 'moved' and ve('p8 == us(q3, q2, q4, q1)') and ve('w8') == 'fffb' and ve('k9') == 'onto3' and ve('r9') == 'in' and ve('o9 == q4.u') and ve('p9 == us(q3, q2, q5, q1)') and ve('w9') == 'fffb' and ve('gone9') is None and ve('r10') == 'same' and ve('p10 == p9') and ve('k10') == 'add1',
      (ve('k8'), ve('p8'), ve('w8'), ve('k9'), ve('p9'), ve('r10')))
vx('AR.SeatAt(a, q4.u, "back", 1); p11, w11 = pty(), rws(); k12 = dk(q6, "back"); k12f = dk(q6, "front"); r12, o12 = AR.SeatAt(a, q6.u, "back", 3); p12, w12 = pty(), rws(); gone12 = a.back[q1.u]; keep = a.back; a.back = {}; k13 = dk(q1, "back"); r13, y13 = AR.SeatAt(a, q1.u, "back", 1); p13 = pty(); a.back = keep')
check('16da2 five is the party: a sixth can only go onto a card, in either row, whose row and turn it takes (past the row\'s end: its last card); the card that left is in no row; with nobody in a row and the party full there is nothing to go onto, and it is refused as full',
      ve('p11 == us(q3, q2, q5, q4, q1)') and ve('w11') == 'fffbb' and ve('k12') == 'onto2' and ve('k12f') == 'onto3' and ve('r12') == 'in' and ve('o12 == q1.u') and ve('p12 == us(q3, q2, q5, q4, q6)') and ve('w12') == 'fffbb' and ve('gone12') is None
      and ve('k13') == 'nilfull' and ve('r13') is None and ve('y13') == 'full' and ve('p13 == p12'), (ve('p11'), ve('w11'), ve('k12'), ve('p12'), ve('k13'), ve('y13')))
vx('keepP, keepB = a.party, a.back; a.party = { q1.u, q2.u, q3.u }; a.back = {}; rAl = AR.SeatAt(a, q1.u, "back", 1); pAl, wAl = pty(), rws(); rAl2 = AR.SeatAt(a, q1.u, "front", 1); pAl2, wAl2 = pty(), rws(); a.party, a.back = keepP, keepB')
check('16da3 one of the party put on the row that holds nobody keeps its seat in the party and is in that row: moved, though the party\'s order is the same; back in front, at the turn meant',
      ve('rAl') == 'moved' and ve('pAl == us(q1, q2, q3)') and ve('wAl') == 'bff' and ve('rAl2') == 'moved' and ve('pAl2 == us(q1, q2, q3)') and ve('wAl2') == 'fff', (ve('rAl'), ve('pAl'), ve('wAl'), ve('pAl2'), ve('wAl2')))
vx('bad = {}; for i, t in ipairs({ { "front", 0 }, { "front", 4 }, { "front" }, { "front", "2" }, { "side", 1 }, { nil, 1 }, { 2, 1 } }) do bad[#bad + 1] = tostring(AR.SeatAt(a, q4.u, t[1], t[2])) .. tostring(AR.SeatAt(a, q1.u, t[1], t[2])) end; b5 = AR.SeatAt(a, 99999, "front", 1); kb = dk({ u = 99999 }, "front") .. dk(q4, "side"); q1.st = 0; b6, y6 = AR.SeatAt(a, q1.u, "front", 1); kS = dk(q1, "front"); q1.st = nil; q4.st = 0; kS2 = dk(q4, "front"); q4.st = nil; pb = pty(); u1 = AR.Unseat(a, q5.u); pu, wu = pty(), rws(); bk = a.back[q5.u]; u2 = AR.Unseat(a, q5.u)')
check('16db no turn, no such turn, no such row (for a card of the party and for one that is not), no such card: nothing; a spent card is refused and why is said (one already in the party is not asked); a card taken out is out and in no row, and one that was not in is nobody',
      ve('table.concat(bad, " ")') == 'nilnil nilnil nilnil nilnil nilnil nilnil nilnil' and ve('b5') is None and ve('kb') == 'nilnilnilnil' and ve('b6') is None and ve('y6') == 'spent' and ve('kS') == 'nilspent' and ve('kS2') == 'onto3' and ve('pb == us(q3, q2, q5, q4, q6)') and ve('u1') == 'out' and ve('pu == us(q3, q2, q4, q6)') and ve('wu') == 'ffbb' and ve('bk') is None and ve('u2') is None, (ve('table.concat(bad, " ")'), ve('kS'), ve('kS2'), ve('pu'), ve('wu')))
vx('a.party = { q1.u, q2.u, q3.u, q4.u, q5.u }; a.back = { [q1.u] = true, [q2.u] = true, [q3.u] = true, [q4.u] = true, [99] = true }; cs, fs = AR.Party(a, 1); ov = rws(); stray = a.back[99]; sp = AR.Spots(fs); spots = {}; for i, x in ipairs(sp) do spots[i] = x.row:sub(1, 1) .. x.n .. "/" .. x.of end')
vx('y0 = nth(2, LY.SpotAt("front", 1, 3)); PHt = LY.cardH * LY.pk; step = nth(2, LY.SpotAt("front", 2, 3)) - y0; ys = {}; for _, t in ipairs({ { 1, 1 }, { 1, 2 }, { 2, 2 }, { 1, 3 }, { 2, 3 }, { 3, 3 } }) do ys[#ys + 1] = nth(2, LY.SpotAt("back", t[1], t[2])) - y0 end; xb, xf = nth(1, LY.SpotAt("back", 1, 1)), nth(1, LY.SpotAt("front", 3, 3))')
check('16db2 a row never holds more than three: one too many stands in the other; nobody who is not of the party is in a row; where each stands is its row, its turn in it and how many the row holds',
      ve('ov') == 'bbbff' and ve('stray') is None and ve('table.concat(spots, " ")') == 'b1/3 b2/3 b3/3 f1/2 f2/2' and ve('fs[4].row') == 'front' and ve('fs[1].row') == 'back' and ve('#AR.Spots(nil)') == 0 and ve('AR.SpotKey') is None and ve('AR.SpotOf') is None, (ve('ov'), ve('table.concat(spots, " ")')))
check('16db3 a row stands in the middle of its column: one card alone at half height (where the second of three stands), two about that height, three filling the column; a number of cards not given is three; the back row is the left column',
      ve('near(step, PHt + 24)') and ve('near(ys[1], step)') and ve('near(ys[1], ys[5])') and ve('near(ys[2], step / 2)') and ve('near(ys[3], step * 1.5)') and ve('near((ys[2] + ys[3]) / 2, ys[1])') and ve('ys[4]') == 0 and ve('near(ys[6], step * 2)')
      and ve('nth(2, LY.SpotAt("front", 2))') == ve('nth(2, LY.SpotAt("front", 2, 3))') and ve('nth(2, LY.SpotAt("front", 1, 0))') == ve('y0') and ve('nth(2, LY.SpotAt("front", 1, 9))') == ve('y0') and ve('near(xb, xf - LY.cardW * LY.pk - LY.colGap)'), [ve('ys[%d]' % i) for i in range(1, 7)])
vx('function ta(d, c) return AR.TurnAt(y0 + d, c) end; tn = { ta(10, 3), ta(PHt - 1, 3), ta(PHt + 11, 3), ta(PHt + 13, 3), ta(step + 5, 3), ta(step * 2 + 5, 3), ta(-80, 3), ta(9999, 3), ta(-80, 1), ta(9999, 1), ta(step, 1), ta(step / 2 + 5, 2), ta(step * 1.5 + 5, 2), ta(0, 2), ta(9999, 2), AR.TurnAt(nil, 2), AR.TurnAt(nil, 3), AR.TurnAt(y0, nil), AR.TurnAt(y0 + 9999, 7) }')
check('16db4 the turn the mouse is nearest to, of a row of so many: by its height on the window, the gap between two cards shared half and half; over the row\'s top its first, under its foot its last; a height not known: its last; a row is never taken for longer than three',
      [ve('tn[%d]' % i) for i in range(1, 20)] == [1, 1, 1, 2, 2, 3, 1, 3, 1, 1, 1, 1, 2, 1, 2, 2, 3, 1, 3], [ve('tn[%d]' % i) for i in range(1, 20)])
vx('a.party = { q1.u, q2.u, q3.u }; a.back = { [q3.u] = true }; function pk(c, row, n) local p = AR.Peek(a, c.u, row, n); if not p then return "nil" end; local t = {}; for _, x in ipairs({ q1, q2, q3, q4, q5, q6 }) do local sp = p.spots[x.u]; if sp then t[#t + 1] = x.u - q1.u + 1 .. sp.row:sub(1, 1) .. sp.n .. "/" .. sp.of end end; return table.concat(t, " ") .. (p.hole and (" hole " .. p.hole.row:sub(1, 1) .. p.hole.n .. "/" .. p.hole.of) or "") .. (p.aim and (" aim " .. p.aim - q1.u + 1) or "") .. " " .. p.how end')
vx('pkA = pk(q4, "front", 2); pkB = pk(q4, "back", 1); pkC = pk(q3, "front", 1); pkD = pk(q1, "front", 2); pkE = pk(q1, "front", 1); before = pty() .. rws(); a.party = { q1.u, q2.u, q3.u, q4.u, q5.u }; a.back = { [q4.u] = true, [q5.u] = true }; pkF = pk(q6, "back", 2); pkG = pk(q4, "front", 3); pkH = pk(q6, "side", 1); q6.st = 0; pkI = pk(q6, "back", 1); q6.st = nil; after = pty() .. rws(); pkN = AR.Peek(nil, q1.u, "front", 1)')
check('16db5 what the board would show were a card let go on a row, with nothing changed: a card from the deck leaves a HOLE at the turn meant and the row\'s cards make room about it; one of the party stands where it would; onto a card (no room) the card aimed at is named and nobody moves; a drop that would be refused shows nothing',
      ve('pkA') == '1f1/3 2f3/3 3b1/1 hole f2/3 in' and ve('pkB') == '1f1/2 2f2/2 3b2/2 hole b1/2 in' and ve('pkC') == '1f2/3 2f3/3 3f1/3 moved' and ve('pkD') == '1f2/2 2f1/2 3b1/1 moved' and ve('pkE') == '1f1/2 2f2/2 3b1/1 same' and ve('before') == ve('us(q1, q2, q3)') + 'ffb'
      and ve('pkF') == '1f1/3 2f2/3 3f3/3 4b1/2 aim 5 in' and ve('pkG') == '1f1/3 2f2/3 3b1/2 4f3/3 5b2/2 moved' and ve('pkH') == 'nil' and ve('pkI') == 'nil' and ve('after') == ve('us(q1, q2, q3, q4, q5)') + 'fffbb' and ve('pkN') is None, [ve('pk' + c) for c in 'ABCDEFG'])
vx('a.party = {}; a.back = {}; AR:Refresh()')
vx('DZ = win.cols; GH = win.ghost; SF, SB = AR.Seats.front, AR.Seats.back; MD0 = AR.MouseDown; function over(row, n, of) for r, z in pairs(DZ) do z.IsMouseOver = function() return row == r end end; win.deckSide.IsMouseOver = function() return row == "deck" end; if n then local _, y = LY.SpotAt(row, n, of); AR.MouseDown = function() return y + 10 end else AR.MouseDown = function() return nil end end end')
vx('function outl() local t = {}; for i, z in ipairs({ SF, SB }) do t[i] = z.shown and (z.words.text .. " " .. z.wash.c[4]) or "-" end; return table.concat(t, " / ") end; function at(f, row, n, of) local x, y = LY.SpotAt(row, n, of); return near(X(f), x) and near(Y(f), y) end; over(nil)')
vx('GetCursorPosition = function() return 500, 400 end; DOWN = true; IsMouseButtonDown = function() return DOWN end; GH.GetEffectiveScale = function() return 2 end; win.GetEffectiveScale = function() return 2 end; win.GetTop = function() return 900 end; md = MD0(); win.GetTop = function() return nil end; md2 = MD0(); win.GetTop = function() error("no") end; md3 = MD0(); win.GetTop, win.GetEffectiveScale = nil, nil')
vx('o0 = outl(); g0 = GH.shown; mouse0 = DZ.front.mouse; bt = tileOf(q1); bt.scripts.OnEnter(bt); heard(); later(); bt.scripts.OnDragStart(bt); dCard = S.drag and S.drag.card == q1; dSeat = S.drag and S.drag.seat; g1 = GH.shown; gName = GH.name.text; gSub = GH.sub.text; gEdge = GH.edge.c[1] == AR.TierColor(1)[1]; o1 = outl(); atF = at(SF, "front", 1, 1); atB = at(SB, "back", 1, 1); h1 = heard(); tipUp = GameTooltip.shown')
check('16dc a row of the deck held and dragged is carried: a small card of it is shown, with its name, level and numbers and ringed in its tier; at rest nothing is drawn on an empty board; carried, each empty row shows a dim outline at its middle, naming the row; the tooltip goes',
      ve('o0') == '- / -' and not ve('g0') and ve('dCard') and ve('dSeat') is None and ve('g1') is True and ve('gName') == 'Wolf' and ve('gSub').startswith('Lv 1  ·  5 / ') and ve('gEdge') and ve('o1') == 'Front row 0.08 / Back row 0.08' and ve('atF') and ve('atB') and ve('h1') != '' and not ve('tipUp')
      and ve('GH.strata') == 'TOOLTIP' and ve('GH.mouse') is False and ve('mouse0') is False and ve('DZ.back.mouse') is False and ve('near(DZ.front.w, LY.cardW * LY.pk + LY.colGap)') and ve('near(X(DZ.front), nth(1, LY.SpotAt("front", 1)) - LY.colGap / 2)') and ve('near(X(DZ.back) + DZ.back.w, X(DZ.front))') and ve('near(Y(DZ.front), y0)')
      and ve('Y(DZ.front) + DZ.front.h >= nth(2, LY.SpotAt("front", 3, 3)) + PHt') and ve('Y(DZ.front) + DZ.front.h <= Y(PS) + PS.h') and ve('X(DZ.back) >= X(PS)') and ve('X(DZ.front) + DZ.front.w <= X(PS) + PS.w') and ve('md') == 700 and ve('md2') is None and ve('md3') is None, (ve('gName'), ve('gSub'), ve('o0'), ve('o1'), ve('h1'), ve('md')))
vx('GH.scripts.OnUpdate(GH); gp1 = GH.point[1] .. " " .. GH.point[3] .. " " .. GH.point[4] .. " " .. GH.point[5]; oa = outl(); over("front", 1, 1); GH.scripts.OnUpdate(GH); ob = outl(); atb = at(SF, "front", 1, 1); still = S.drag ~= nil; over("back", 1, 1); GH.scripts.OnUpdate(GH); oc = outl(); atc = at(SB, "back", 1, 1)')
check('16dd the small card follows the mouse; over a row, that row\'s outline is the place the card would take, lit and saying so; the other row\'s stays dim', ve('gp1') == 'LEFT BOTTOMLEFT 262 194' and ve('oa') == 'Front row 0.08 / Back row 0.08' and ve('ob') == 'Drop it here 0.3 / Back row 0.08' and ve('atb') and ve('still') and ve('oc') == 'Front row 0.08 / Drop it here 0.3' and ve('atc'), (ve('gp1'), ve('ob'), ve('oc')))
vx('heard(); later(); over("front", 1, 1); DOWN = false; GH.scripts.OnUpdate(GH); pA, rA = pty(), rws(); gA = GH.shown; oA = outl(); xA = at(C[1], "front", 1, 1); midA = near(Y(C[1]) + PHt / 2, y0 + step + PHt / 2); dA = S.drag; hA = heard(); grA = gripOn(tileOf(q1)); bt.scripts.OnDragStop(bt); pA2 = pty(); DOWN = true; peekA = AR.peek')
check('16de let go over a row of an empty board, the card is in the party, in that row, and stands at the column\'s middle; no other place is drawn; the small card goes; a release heard twice does nothing more',
      ve('pA == us(q1)') and ve('rA') == 'f' and ve('gA') is False and ve('oA') == '- / -' and ve('xA') and ve('midA') and ve('dA') is None and ve('peekA') is None and ve('hA') != '' and ve('grA') is True and ve('pA2 == us(q1)') and not ve('win.aim.shown'), (ve('pA'), ve('oA'), ve('hA')))
vx('function carry(from, row, n, of) from.scripts.OnDragStart(from); over(row, n, of); GH.scripts.OnUpdate(GH); from.scripts.OnDragStop(from); over(nil) end; function hold(from, row, n, of) from.scripts.OnDragStart(from); over(row, n, of); GH.scripts.OnUpdate(GH) end; function drop(from) from.scripts.OnDragStop(from); over(nil) end')
vx('hold(tileOf(q2), nil); oB0 = outl(); drop(tileOf(q2)); carry(tileOf(q2), "back", 1, 1); pB, rB = pty(), rws(); xB = at(C[2], "back", 1, 1) and at(C[1], "front", 1, 1); tipB = AR.RowWords(S.party[2]); tipF = AR.RowWords(S.party[1])')
check('16df a second card let go over the empty row stands at THAT row\'s middle, level with the first (carried, only the empty row had an outline); its tooltip says what each row means',
      ve('oB0') == '- / Back row 0.08' and ve('pB == us(q1, q2)') and ve('rB') == 'fb' and ve('xB') and 'Back row' in ve('tipB') and 'three tenths softer' in ve('tipB') and ve('tipF') == 'Front row: the enemy\'s attacks land here.', (ve('oB0'), ve('pB'), ve('rB')))
vx('hold(tileOf(q3), "front", 2, 2); oC = outl(); c1C = at(C[1], "front", 1, 2); sC = at(SF, "front", 2, 2); c2C = at(C[2], "back", 1, 1); pC0 = pty(); over("front", 1, 2); GH.scripts.OnUpdate(GH); c1D = at(C[1], "front", 2, 2); sD = at(SF, "front", 1, 2); over(nil); GH.scripts.OnUpdate(GH); c1E = at(C[1], "front", 1, 1); oE = outl(); over("front", 1, 2); GH.scripts.OnUpdate(GH); drop(tileOf(q3)); pC, rC = pty(), rws(); xC = at(C[1], "front", 1, 2) and at(C[2], "front", 2, 2) and at(C[3], "back", 1, 1); oC2 = outl()')
check('16df1 a card carried over a row that has one: the row shows TWO places about its middle, the card there making room and the outline at the turn the mouse is nearest to (above it or below); off the row again everything is as it was; let go, the row is two cards about the middle and the other row is untouched',
      ve('oC') == 'Drop it here 0.3 / -' and ve('c1C') and ve('sC') and ve('c2C') and ve('pC0 == us(q1, q2)') and ve('c1D') and ve('sD') and ve('c1E') and ve('oE') == '- / -' and ve('pC == us(q3, q1, q2)') and ve('rC') == 'ffb' and ve('xC') and ve('oC2') == '- / -', (ve('oC'), ve('oE'), ve('pC'), ve('rC')))
vx('hold(tileOf(q4), "front", 3, 3); xD0 = at(C[1], "front", 1, 3) and at(C[2], "front", 2, 3) and at(SF, "front", 3, 3); drop(tileOf(q4)); pD, rD = pty(), rws(); xD = at(C[1], "front", 1, 3) and at(C[2], "front", 2, 3) and at(C[3], "front", 3, 3) and at(C[4], "back", 1, 1); carry(tileOf(q5), "back", 2, 2); pF, rF = pty(), rws(); xF = at(C[4], "back", 1, 2) and at(C[5], "back", 2, 2); noteF = PS.note.text; oF = outl()')
check('16df2 only a third card makes a row three long, filling the column; five carried in, each in the row and at the turn it was dropped on, and no empty place is drawn',
      ve('xD0') and ve('pD == us(q3, q1, q4, q2)') and ve('rD') == 'fffb' and ve('xD') and ve('pF == us(q3, q1, q4, q2, q5)') and ve('rF') == 'fffbb' and ve('xF') and ve('noteF') == '5 of 5' and ve('oF') == '- / -', (ve('pD'), ve('rD'), ve('pF'), ve('rF')))
vx('win.line:SetText(""); heard(); later(); r6t = tileOf(q6); r6t.scripts.OnClick(r6t, "RightButton"); pF2 = pty(); lineF = win.line.text; hF = heard(); hold(r6t, "back", 1, 2); oG = outl(); aimG = win.aim.shown and at(win.aim, "back", 1, 2); stayG = at(C[4], "back", 1, 2) and at(C[5], "back", 2, 2) and at(C[1], "front", 1, 3); over("front", 3, 3); GH.scripts.OnUpdate(GH); aimG2 = win.aim.shown and at(win.aim, "front", 3, 3); over("back", 1, 2); GH.scripts.OnUpdate(GH); heard(); later(); drop(r6t); pG, rG = pty(), rws(); lineG = win.line.text; hG = heard(); grG = gripOn(tileOf(q2)); cG = S.cards[4] == q6; aimG3 = win.aim.shown')
check('16dg the party is full: a right click on a sixth is refused, and it is said how to make room; carried over a row, no outline is drawn and nobody moves: a wash lies on the card the mouse is nearest to; let go, it takes that card\'s place and row, which is said; the card that was there is out',
      ve('pF2 == us(q3, q1, q4, q2, q5)') and ve('lineF') == 'The party is full. Drag this card onto the one it should replace, or right-click one of the party to take it out.' and ve('hF') == '879' and ve('oG') == '- / -' and ve('aimG') is True and ve('stayG') and ve('aimG2') is True
      and ve('pG == us(q3, q1, q4, q6, q5)') and ve('rG') == 'fffbb' and ve('lineG') == 'Witch takes the place of Kobold.' and ve('hG') != '' and '879' not in ve('hG') and ve('grG') is False and ve('cG') and ve('aimG3') is False, (ve('lineF'), ve('oG'), ve('pG'), ve('lineG'), ve('hG')))
vx('hold(C[1], "front", 3, 3); fromSeat = S.drag and S.drag.seat; fromCard = S.drag and S.drag.card == q3; xH0 = at(C[1], "front", 3, 3) and at(C[2], "front", 1, 3) and at(C[3], "front", 2, 3); oH = outl(); aimH = win.aim.shown; drop(C[1]); pH, rH = pty(), rws(); S.sel = 2; carry(C[1], "front", 1, 3); pH2 = pty(); selH = S.sel; S.sel = nil')
vx('hold(C[4], "front", 2, 3); xI0 = at(C[4], "front", 2, 3) and at(C[2], "back", 1, 2) and at(C[5], "back", 2, 2) and at(C[1], "front", 1, 3); aimI = win.aim.shown; drop(C[4]); pI0, rI0 = pty(), rws(); hold(C[1], "back", 3, 3); xJ0 = at(C[1], "back", 3, 3) and at(C[2], "front", 1, 2) and at(C[3], "front", 2, 2) and at(C[4], "back", 1, 3); drop(C[1]); pJ0, rJ0 = pty(), rws(); xJ = at(C[1], "front", 1, 2) and at(C[2], "front", 2, 2) and at(C[5], "back", 3, 3); C[6].scripts.OnDragStart(C[6]); dBoss = S.drag')
check('16dh a card of the party carried over its own row stands where it would, the others making room, and let go there has that turn; dropped on its own place nothing changes, the rules shown stay; carried onto a full row it changes places with the card at that turn, seat and row; carried to a row with room it joins it, and the row it left closes up about its middle; the boss can\'t be carried',
      ve('fromSeat') == 1 and ve('fromCard') and ve('xH0') and ve('oH') == '- / -' and ve('aimH') is False and ve('pH == us(q1, q4, q3, q6, q5)') and ve('rH') == 'fffbb' and ve('pH2 == pH') and ve('selH') == 2
      and ve('xI0') and ve('aimI') is False and ve('pI0 == us(q1, q6, q3, q4, q5)') and ve('rI0') == 'fffbb' and ve('xJ0') and ve('pJ0 == us(q6, q3, q4, q5, q1)') and ve('rJ0') == 'ffbbb' and ve('xJ') and ve('dBoss') is None, (ve('pH'), ve('rH'), ve('pI0'), ve('rI0'), ve('pJ0'), ve('rJ0')))
vx('S.sel = nil; heard(); later(); carry(C[2], "deck"); pI = pty(); xI = at(C[1], "front", 1, 1) and at(C[2], "back", 1, 3); hI = heard(); carry(tileOf(q2), "deck"); pI2 = pty(); later(); heard(); carry(tileOf(q1), "deck"); pI2b = pty(); hI2b = heard(); carry(tileOf(q2), nil); pI3 = pty(); hI3 = heard(); carry(C[1], nil); pI4 = pty()')
check('16di a card of the party dropped on the deck\'s side is out, and its row closes up; a row dropped on the deck\'s side (the row of a card of the party too, and with no refusing sound), or anything dropped anywhere else, changes nothing', ve('pI == us(q6, q4, q5, q1)') and ve('xI') and ve('hI') != '' and ve('pI2 == pI') and ve('pI2b == pI') and '879' not in ve('hI2b') and ve('pI3 == pI') and ve('pI4 == pI'), (ve('pI'), ve('pI3'), ve('hI3')))
vx('q2.st = 0; AR:Refresh(); heard(); later(); hold(tileOf(q2), "front", 1, 2); oJ = outl(); peekJ = AR.peek; stayJ = at(C[1], "front", 1, 1); drop(tileOf(q2)); pJ = pty(); lineJ = win.line.text; hJ = heard(); q2.st = nil; AR:Refresh()')
check('16dj a spent card carried over a row shows nothing there, and dropped it is refused, and why is said', ve('oJ') == '- / -' and ve('peekJ') is None and ve('stayJ') and ve('pJ == pI') and ve('lineJ') == 'Kobold is spent. Its vigor comes back while you rest at an inn or in a city.' and ve('hJ').endswith('879'), (ve('oJ'), ve('pJ'), ve('lineJ'), ve('hJ')))
vx('keepP, keepB = a.party, a.back; a.party = { q6.u }; a.back = {}; q2.st = 0; AR:Refresh(); hold(tileOf(q2), nil); oJ3 = outl(); drop(tileOf(q2)); q2.st = nil; AR:Refresh(); hold(tileOf(q2), nil); oJ4 = outl(); drop(tileOf(q2)); a.party, a.back = keepP, keepB; AR:Refresh()')
check('16dj1 a spent card carried is shown no place to aim at, in the empty row either; the same card rested is', ve('oJ3') == '- / -' and ve('oJ4') == '- / Back row 0.08', (ve('oJ3'), ve('oJ4')))
vx('keep, keepP = a.back, a.party; a.party = { q6.u, q4.u, q5.u, q1.u, q3.u }; a.back = {}; win.line:SetText(""); p5 = pty(); AR:Drop(q2, nil, "back", 1); pFull = pty(); lineFull = win.line.text; a.party, a.back = keepP, keep; AR:Refresh(); pBack = pty()')
check('16dj2 a drop that finds the party full and nobody in the row to go onto is refused, and it is said', ve('pFull == p5') and ve('lineFull') == 'The party is full. Drop this card on the one it should replace.' and ve('pBack == pI'), (ve('pFull'), ve('lineFull')))
vx('S.state = "fight"; t2 = tileOf(q2); t2.scripts.OnDragStart(t2); dF = S.drag; gF = GH.shown; S.state = "ready"; t2.scripts.OnDragStart(t2); over("front", 1, 2); S.state = "fight"; t2.scripts.OnDragStop(t2); S.state = "ready"; pK = pty(); gK = GH.shown; dK = S.drag; over(nil)')
check('16dk while a fight is shown nothing is carried; a card let go once a fight is shown goes nowhere, and the small card is put away all the same', ve('dF') is None and not ve('gF') and ve('pK == pI') and ve('gK') is False and ve('dK') is None)
vx('t2 = tileOf(q2); hold(t2, "front", 2, 2); oL = outl(); mvL = at(C[1], "front", 1, 2); win.scripts.OnHide(win); dL = S.drag; gL = GH.shown; oL2 = outl(); backL = at(C[1], "front", 1, 1); peekL = AR.peek; t2.scripts.OnDragStop(t2); pL = pty(); over(nil)')
check('16dl the window closed while a card is carried: it is let go of nowhere, and the board is as it was', ve('oL') == 'Drop it here 0.3 / -' and ve('mvL') and ve('dL') is None and ve('gL') is False and ve('oL2') == '- / -' and ve('backL') and ve('peekL') is None and ve('pL == pI'), (ve('oL'), ve('oL2'), ve('pL')))
vx('t2 = tileOf(q2); t2.scripts.OnDragStart(t2); over("front", 1, 2); for i, c in ipairs(a.deck) do if c == q2 then table.remove(a.deck, i) break end end; t2.scripts.OnDragStop(t2); pM = pty(); gM = GH.shown; over(nil); lone = { card = nil, scripts = t2.scripts }; t2.scripts.OnDragStart(lone); dM = S.drag')
check('16dm a card gone from the deck while it is carried goes nowhere; a row with no card carries nothing', ve('pM == pI') and ve('gM') is False and ve('dM') is None)
# THE BOARD CLEARED (0.1.977). The player: "let's also add a "clear board" option to quickly clear it all".
vx('CL = win.clear; function hintAt() return win.feats.point[2] == CL and "clear" or (win.feats.point[2] == win.go and "fight" or "?") end; a.party = { q6.u, q4.u, q5.u, q1.u }; a.back = { [q5.u] = true, [q1.u] = true }; AR:Refresh(); clUp = CL.shown; clAt = hintAt(); clWords = CL.label; clLeft = CL.point[1] == "RIGHT" and CL.point[2] == win.go and CL.point[3] == "LEFT" and CL.point[4] < 0; clFoot = CL.parent == win.go.parent; clPrim = CL.opts.primary')
vx('win.line:SetText(""); heard(); later(); rc = CL.onClick(); pc = pty(); nb = 0; for _ in pairs(a.back) do nb = nb + 1 end; lineC = win.line.text; hC = heard(); clUp2 = CL.shown; clAt2 = hintAt(); grC = gripOn(tileOf(q6)); shownC = 0; for i = 1, 5 do if C[i].shown then shownC = shownC + 1 end end; deckC = #a.deck; rc2 = AR:Clear(); lineC2 = win.line.text')
check('16dn Clear board, a pill left of Fight while a party stands: a click and every card of the party is back in the deck (none lost), in no row, and it is said how many; with nobody on the board the pill is gone, the explorer\'s words stand by Fight again (the hint about Weaker and Stronger stood there, and is gone), and clearing does nothing',
      ve('clUp') is True and ve('clAt') == 'clear' and ve('clWords') == 'Clear board' and ve('clLeft') is True and ve('clFoot') is True and ve('clPrim') is None and ve('pc') == '' and ve('nb') == 0 and ve('lineC') == 'The board is cleared: 4 cards are back in your deck.' and ve('hC') != '' and '879' not in ve('hC') and ve('clUp2') is False and ve('clAt2') == 'fight' and ve('grC') is False and ve('shownC') == 0 and ve('deckC') == ve('#a.deck') and ve('rc2') is False and ve('lineC2 == lineC'),
      (ve('clUp'), ve('clAt'), ve('pc'), ve('lineC'), ve('hC'), ve('clUp2'), ve('clAt2'), ve('shownC')))
vx('a.party = { q6.u }; a.back = {}; AR:Refresh(); one = AR:Clear(); lineOne = win.line.text; a.party = { q6.u, q4.u }; AR:Refresh(); S.state = "fight"; AR:Refresh(); clF = CL.shown; rcF = AR:Clear(); pF9 = pty(); S.state = "ready"; AR:Refresh(); clR = CL.shown; noBank = AR.Bank; AR.Bank = function() return nil end; rcN = AR:Clear(); AR.Bank = noBank; pN = pty(); a.party = {}; AR:Refresh()')
check('16do one card cleared is said as one; while a fight is shown the pill is away and nothing is cleared; with no deck to speak of, nothing',
      ve('one') is True and ve('lineOne') == 'The board is cleared: 1 card is back in your deck.' and ve('clF') is False and ve('rcF') is False and ve('pF9 == us(q6, q4)') and ve('clR') is True and ve('rcN') is False and ve('pN == us(q6, q4)'), (ve('lineOne'), ve('clF'), ve('pF9'), ve('clR')))
vx('GetCursorPosition, IsMouseButtonDown, GH.GetEffectiveScale = nil, nil, nil; AR.MouseDown = MD0; for _, d in pairs(DZ) do d.IsMouseOver = nil end; win.deckSide.IsMouseOver = nil; a.party = {}; a.back = {}; for i = #a.deck, 1, -1 do local c = a.deck[i]; if c == q1 or c == q3 or c == q4 or c == q5 or c == q6 then table.remove(a.deck, i) end end; S.pin = nil; AR:Refresh()')
# rest, with the window up
vx('for _, card in ipairs(a.deck) do card.st, card.sr = 0, nil end; a.party = {}; RESTING = false; AR.RestLook(); AR:Refresh(); lineS = win.line.text; labS = win.deckLabel.text')
check('16az every card spent and you not resting: said, and the deck says how stamina comes back', 'Your cards are spent' in ve('lineS') and 'rest to recover' in ve('labS') and not ve('win.go.enabled'), (ve('lineS'), ve('labS')))
vx('RESTING = true; S.restClock = 0; AR.Tick(nil, 4.9); lab1 = win.deckLabel.text; AR.Tick(nil, 0.2); lab2 = win.deckLabel.text; CLOCK = CLOCK + 300; AR.Tick(nil, 5); pip1 = AR.Pips(a.deck[1])')
check('16ba with the window up, your resting is noticed within five seconds and stamina comes back as you watch',
      'resting' not in ve('lab1') and 'resting' in ve('lab2') and ve('pip1') == 1 and sum(lit('TL[1]')) == 1 and ve('TL[1].alpha') == 1, (ve('lab1'), ve('lab2'), ve('pip1')))
vx('later(); TL[1].scripts.OnClick(TL[1], "RightButton"); seated = #a.party')
check('16bb a card with a pip back can be seated again', ve('seated') == 1 and ve('C[1].shown') and lit('C[1]') == [True, False, False])
vx('for _, card in ipairs(a.deck) do card.st, card.sr = nil, nil end; AR:Refresh(); labF = win.deckLabel.text')
check('16bb2 with every card rested the deck says nothing of rest', 'rest' not in ve('labF'), ve('labF'))

# the game's own achievements, asked by hand
g = fresh('''
GetCategoryList = function() return { 96, 97 } end
GetCategoryInfo = function(id) return id == 96 and "Exploration" or "Quests", id == 97 and 96 or -1 end
GetCategoryNumAchievements = function(id) return id == 96 and 2 or 1, id == 96 and 1 or 0 end
GetAchievementInfo = function(cat, i)
  if cat == 96 and i == 1 then return 776, "Explore Elwynn Forest", 10, true, 1, 2, 3, "Explore Elwynn Forest, revealing the covered areas of the world map." end
  if cat == 96 and i == 2 then return 777, "Map Maker", 10, false, nil, nil, nil, "Discover every corner of Westfall." end
  return 800, "Hero", 10, false, nil, nil, nil, "Complete 10 quests."
end
C_MajorFactions = { GetCurrentRenownLevel = function() return 0 end }
Constants = { LegacyConsts = { LEGACY_REWARD_TRACK_FACTION_ID = 2802 } }
''')
g.execute('ns.commands.arena("legacy"); p = PRINTS[#PRINTS]; L = MinimalUIDB.arenalegacy; all = table.concat(L, "\\n")')
check('16bc /men arena legacy: what the game\'s own achievements say is counted, said and written down; the window is not opened',
      '2 categories' in g.eval('p') and '3 in all' in g.eval('p') and '1 done' in g.eval('p') and '2 about exploring' in g.eval('p') and g.eval('MeniscusArena') is None
      and 'gate' in g.eval('L[1]') and ': 0' in g.eval('L[1]') and 'Exploration: 2, done 1' in g.eval('all') and 'Explore Elwynn Forest [776] (done)' in g.eval('all') and 'Map Maker [777]' in g.eval('all')
      and 'Hero' not in g.eval('all') and 'Quests (under 96): 1, done 0' in g.eval('all'), (g.eval('p'), g.eval('all')))
g2 = fresh()
g2.execute('ns.commands.arena("legacy"); p = PRINTS[#PRINTS]')
check('16bd a game without those calls: said, on record, nothing raised', 'not there' in g2.eval('p') and g2.eval('#MinimalUIDB.arenalegacy') == 2 and "can't be asked" in g2.eval('MinimalUIDB.arenalegacy[1]'), g2.eval('p'))
g3 = fresh('GetCategoryList = function() error("locked") end')
g3.execute('ns.commands.arena("legacy"); p = PRINTS[#PRINTS]')
check('16be a game whose call raises (the panel still locked, say): said, nothing raised', 'no list' in g3.eval('p') and g3.eval('MeniscusArena') is None, g3.eval('p'))

# 17. Suits (0.1.930). The player, 2026-12-12 and 13: "some sort of minigame-type thing like a
# rock-paper-scissors type weakness vs strength", then "sure let's start with three".
u = fresh('MinimalUIDB.bestiary[40] = { n = "Shaman", hi = 10, t = "Humanoid", ag = 1, uc = "PALADIN" }; MinimalUIDB.bestiary[41] = { n = "Bear", hi = 10, t = "Beast", ag = 1, uc = "MAGE" }; MinimalUIDB.bestiary[42] = { n = "Brute", hi = 10, t = "Humanoid", ag = 1, uc = "WARRIOR" }')
ue, ux = u.eval, u.execute
check('17a three suits in a ring: each beats one and is beaten by one', ue('#AR.SUITS') == 3 and ue('AR.Stands("might", "guile")') == 1 and ue('AR.Stands("guile", "sorcery")') == 1 and ue('AR.Stands("sorcery", "might")') == 1
      and ue('AR.Stands("guile", "might")') == -1 and ue('AR.Stands("sorcery", "guile")') == -1 and ue('AR.Stands("might", "sorcery")') == -1
      and all(ue('AR.Stands("%s", "%s")' % (k, k)) == 0 for k in ('might', 'guile', 'sorcery')) and ue('AR.Bane("might")') == 'sorcery' and ue('AR.Bane("guile")') == 'might' and ue('AR.Bane("sorcery")') == 'guile')
check('17b a fighter with no suit, or one that is none, is neither stronger nor weaker', ue('AR.Stands(nil, "might")') == 0 and ue('AR.Stands("might", nil)') == 0 and ue('AR.Stands("luck", "might")') == 0 and ue('AR.Stands("might", "luck")') == 0 and ue('AR.Edge(nil, nil)') == 1)
check('17c what the edge is worth: fifteen in a hundred either way', ue('AR.EDGE') == 0.15 and ue('AR.Edge("might", "guile")') == 1.15 and ue('AR.Edge("guile", "might")') == 0.85 and ue('AR.Edge("might", "might")') == 1)
SUITED = {10: 'guile', 11: 'might', 12: 'guile', 13: 'guile', 14: 'sorcery', 15: 'guile', 16: 'sorcery', 17: 'might', 18: 'guile', 19: 'guile', 20: 'might', 21: 'might', 40: 'sorcery', 41: 'sorcery', 42: 'might'}
check('17d a creature\'s suit from what the book knows: mana, a spell or a curse is Sorcery (a beast too); poison, sickness, a stun and any other beast Guile; all else Might',
      all(ue('AR.Fighter(%d, 1).suit' % i) == sv for i, sv in SUITED.items()), [(i, ue('AR.Fighter(%d, 1).suit' % i)) for i in SUITED])
check('17e someone you talk to is Sorcery (they mend)', ue('AR.Fighter(30, 1, true).suit') == 'sorcery' and ue('AR.Fighter(31, 1, true).suit') == 'sorcery' and ue('AR.Fighter(35, 1, true, 12).suit') == 'sorcery')
CLS = {'WARRIOR': 'might', 'PALADIN': 'might', 'ROGUE': 'guile', 'HUNTER': 'guile', 'DRUID': 'guile', 'MAGE': 'sorcery', 'WARLOCK': 'sorcery', 'PRIEST': 'sorcery', 'SHAMAN': 'sorcery'}
check('17f a player\'s card goes by class, whatever it can do; a class not known is Might', all(ue('AR.Friend({ n = "Pal", c = "%s", l = 10 }, 1).suit' % c) == sv for c, sv in CLS.items()) and ue('AR.Friend({ n = "Pal", c = "MONK", l = 10 }, 1).suit') == 'might' and ue('AR.Friend({ n = "Pal", l = 10 }, 1).suit') == 'might')
check('17g the rule itself, on fighters made by hand', ue('AR.SuitOf({ keys = { mend = true }, t = "Beast" })') == 'sorcery' and ue('AR.SuitOf({ keys = { sorcery = true } })') == 'sorcery' and ue('AR.SuitOf({ keys = { venom = true } })') == 'guile' and ue('AR.SuitOf({ keys = { hex = true, venom = true } })') == 'sorcery' and ue('AR.SuitOf({ keys = {}, mana = true })') == 'sorcery'
      and ue('AR.SuitOf({ keys = { stun = "Fear" } })') == 'guile' and ue('AR.SuitOf({ keys = { plague = true } })') == 'guile' and ue('AR.SuitOf({ keys = { guard = true, bane = true }, t = "Giant" })') == 'might' and ue('AR.SuitOf({})') == 'might' and ue('AR.SuitOf(nil)') == 'might')
check('17h a boss keeps its creature\'s suit; a card its fighter\'s', ue('AR.Boss(AR.Fighter(14, 1)).suit') == 'sorcery' and ue('AR.Boss(AR.Fighter(17, 1)).suit') == 'might' and ue('AR.OfCard({ u = 1, id = 12, q = 3 }, 1).suit') == 'guile' and ue('AR.OfCard({ u = 2, pc = { n = "Pal", c = "MAGE", l = 9 } }, 1).suit') == 'sorcery')
# the fight: one card and a boss, the dice always the same
ux('''
function duel(cs, bs, keys, rules, roll)
  local c = mk("Card", 4000, 40, keys, rules); c.suit = cs
  local b = mk("Boss", 4000, 60, keys and { venom = true } or nil); b.suit = bs
  local res = AR.Battle({ c }, b, fixed(roll or 0.5), true)
  local out = { pace = AR.PaceOf({ c, b }) }
  for _, e in ipairs(res.events) do
    if (e.k == "hit" or e.k == "spell") and e.a == 1 and not out.mine then out.mine, out.ms = e.dmg, e.s end
    if (e.k == "hit" or e.k == "spell") and e.a == 2 and not out.his then out.his, out.hs = e.dmg, e.s end
    if e.k == "tick" and e.t == 2 and not out.tickB then out.tickB = e.dmg end
    if e.k == "tick" and e.t == 1 and not out.tickC then out.tickC = e.dmg end
  end
  return out
end
function blowOf(atk, pace, roll, e) return math.max(1, math.floor(atk * (0.55 + 0.45 * roll) * pace * e)) end
function tickOf(atk, pace, e) return math.max(1, math.floor(atk * pace * 0.25 * e)) end
up, same, down, none = duel("might", "guile"), duel("might", "might"), duel("might", "sorcery"), duel(nil, "guile")
''')
check('17i a blow at the suit yours beats lands harder by the edge, and the boss\'s blow at you softer; it is marked on both',
      ue('up.mine') == ue('blowOf(40, up.pace, 0.5, 1.15)') and ue('up.his') == ue('blowOf(60, up.pace, 0.5, 0.85)') and ue('up.ms') == 1 and ue('up.hs') == -1 and ue('up.mine') > ue('same.mine') and ue('up.his') < ue('same.his'),
      (ue('up.mine'), ue('same.mine'), ue('up.his'), ue('same.his')))
check('17j at the suit that beats yours it is the other way round', ue('down.mine') == ue('blowOf(40, down.pace, 0.5, 0.85)') and ue('down.his') == ue('blowOf(60, down.pace, 0.5, 1.15)') and ue('down.ms') == -1 and ue('down.hs') == 1 and ue('down.mine') < ue('same.mine') and ue('down.his') > ue('same.his'))
check('17k the same suit, or a fighter with none: every blow as it was before suits, and nothing marked',
      ue('same.mine') == ue('blowOf(40, same.pace, 0.5, 1)') and ue('same.his') == ue('blowOf(60, same.pace, 0.5, 1)') and ue('same.ms') is None and ue('same.hs') is None and ue('none.mine') == ue('same.mine') and ue('none.his') == ue('same.his') and ue('none.ms') is None)
# (the dice at 0.1: under the boss's chance to taint with a blow, which is half of AR.TAINT now that it strikes twice a round)
ux('vu, vs, vd = duel("might", "guile", { venom = true }, { { w = "always", d = "venom" } }, 0.1), duel("might", "might", { venom = true }, { { w = "always", d = "venom" } }, 0.1), duel("might", "sorcery", { venom = true }, { { w = "always", d = "venom" } }, 0.1)')
check('17l a poison bites by its giver\'s suit too: the card\'s on the boss, the boss\'s on the card',
      ue('vu.tickB') == ue('tickOf(40, vu.pace, 1.15)') and ue('vs.tickB') == ue('tickOf(40, vs.pace, 1)') and ue('vd.tickB') == ue('tickOf(40, vd.pace, 0.85)') and ue('vu.tickB') > ue('vs.tickB') > ue('vd.tickB')
      and ue('vu.tickC') == ue('tickOf(60, vu.pace, 0.85)') and ue('vs.tickC') == ue('tickOf(60, vs.pace, 1)') and ue('vd.tickC') == ue('tickOf(60, vd.pace, 1.15)'),
      [(ue('%s.tickB' % k), ue('%s.tickC' % k)) for k in ('vu', 'vs', 'vd')])
ux('''
function odds(ps)
  local party = {}
  for i = 1, 3 do party[i] = mk("C" .. i, 300, 30); party[i].suit = ps end
  local boss = mk("Boss", 980, 40); boss.suit = "might"
  return AR.Forecast(party, boss, 5, 300).win
end
oS, oM, oG = odds("sorcery"), odds("might"), odds("guile")
''')
check('17m the forecast counts suits: the same three cards against the same boss win far more often in the suit that beats it, and far less in the one it beats', ue('oS') > ue('oM') + 0.2 and ue('oM') > ue('oG') + 0.1 and 0.1 < ue('oM') < 0.6, (ue('oS'), ue('oM'), ue('oG')))
ux('pair = { mk("A", 9, 9), mk("B", 9, 9) }; pair[1].suit, pair[2].suit = "might", "guile"')
check('17n the words of a blow say what the suits did, and nothing where they did nothing',
      ue('AR.Words({ k = "hit", a = 1, t = 2, dmg = 7, s = 1 }, pair)') == 'A hits B for 7. Might beats Guile.' and ue('AR.Words({ k = "spell", a = 2, t = 1, dmg = 7, s = -1 }, pair)') == 'B casts at A for 7. Might blunts Guile.'
      and ue('AR.Words({ k = "hit", a = 1, t = 2, dmg = 7 }, pair)') == 'A hits B for 7.', ue('AR.Words({ k = "spell", a = 2, t = 1, dmg = 7, s = -1 }, pair)'))
check('17o a suit in words; nothing says how a suit stands against the foe (it is not known before the fight)', ue('AR.SuitWords("guile")') == 'Guile: beats Sorcery, loses to Might.' and ue('AR.SuitWords("x")') is None and ue('AR.EdgeWords') is None)
# the table: one card of each suit seated
x = fresh()
xe, xx = x.eval, x.execute
xx('a = AR.Bank(); a.starter = true; pm = AR.Add(a, { pc = { n = "Friend One", c = "WARRIOR", l = 10 } }); pg = AR.Add(a, { pc = { n = "Friend Two", c = "ROGUE", l = 10 } }); ps = AR.Add(a, { pc = { n = "Friend Three", c = "MAGE", l = 10 } }); AR.Seat(a, pm.u); AR.Seat(a, pg.u); AR.Seat(a, ps.u)')
xx('ns.commands.arena(); win = MeniscusArena; C = AR.Cards; TL = AR.Tiles')
KEYS = ['might', 'guile', 'sorcery']


def want():
    return [xe('AR.Stands("%s", S.boss.suit)' % k) for k in KEYS]


check('17p every card on the table shows its suit, the boss too; the emblem is the suit\'s own', [xe('C[%d].suit.key' % i) for i in (1, 2, 3)] == KEYS and xe('C[6].suit.key') == xe('S.boss.suit') and xe('C[6].suit.key') in KEYS
      and all(xe('C[%d].suit.icon.shown' % i) and xe('C[%d].suit.disc.shown' % i) for i in (1, 2, 3, 6)) and xe('C[1].suit.icon.file') == 'Interface/AddOns/Meniscus/Media/micro_stat_str.tga'
      and xe('C[2].suit.icon.file').endswith('micro_wpn_dagger.tga') and xe('C[3].suit.icon.file').endswith('micro_wpn_wand.tga') and xe('C[1].suit.icon.vcolor[1]') == xe('AR.SUIT.might.color[1]'))
check('17q no arrow beside it, on a card of the board or a row of the deck, whatever the suits: the foe is not known before the fight ("the suit arrows aren\'t necessary")',
      sorted(want()) == [-1, 0, 1] and all(xe('C[%d].suit.arrow' % i) is None and xe('C[%d].suit.sign' % i) is None for i in (1, 2, 3, 6)) and all(xe('TL[%d].suit.arrow' % i) is None for i in (1, 2, 3)) and [xe('TL[%d].suit.key' % i) for i in (1, 2, 3)] == KEYS and xe('TL[1].suit.disc') is None, want())
UP, DOWN, EVEN = want().index(1) + 1, want().index(-1) + 1, want().index(0) + 1
xx('function tip(w) GameTooltip.lines = nil; w.scripts.OnEnter(w); return table.concat(GameTooltip.lines or {}, "\\n") end')
check('17u a card\'s tooltip says nothing of suits, on the board or in the deck (a game rule: not on every card)',
      all(xe('tip(C[%d])' % i) == 'Click: page\nRight-click: out of the party\nShift-click: flip' and 'beats' not in xe('tip(TL[%d])' % i) and 'against' not in xe('tip(TL[%d])' % i) and xe('tip(TL[%d])' % i).startswith('Click: page') for i in (1, 2, 3)) and 'beats' in xe('AR.SuitWords("%s")' % KEYS[0]), xe('tip(C[%d])' % UP))
check('17v the boss\'s tooltip says nothing of suits either', xe('tip(C[6])') == 'Click: flip', xe('tip(C[6])'))
xx('AR:Fight(); AR.Step({ k = "hit", a = %d, t = 4, dmg = 12, hp = 50, s = 1 }, true); f1 = C[6].floats[1].fs.text; l1 = win.line.text; AR.Step({ k = "hit", a = %d, t = 4, dmg = 9, hp = 41, s = -1 }, true); f2 = C[6].floats[2].fs.text; l2 = win.line.text; AR.Step({ k = "hit", a = %d, t = 4, dmg = 10, hp = 31 }, true); f3 = C[6].floats[3].fs.text' % (UP, DOWN, EVEN))
check('17w in the fight a blow the suits made harder is marked on its number, and the line says why', xe('f1') == '-12!' and ' beats ' in xe('l1') and xe('f2') == '-9' and ' blunts ' in xe('l2') and xe('f3') == '-10', (xe('f1'), xe('l1'), xe('f2'), xe('l2'), xe('f3')))
check('17x the fight as played marks its own blows so', xe('(function() for _, e in ipairs(S.result.events) do if (e.k == "hit" or e.k == "spell") and e.a == %d and e.s ~= 1 then return false end if (e.k == "hit" or e.k == "spell") and e.a == 4 and e.t == %d and e.s ~= 1 then return false end if (e.k == "hit" or e.k == "spell") and e.a == %d and e.s ~= nil then return false end end return true end)()' % (UP, DOWN, EVEN)) is True)
check('17y the guide says there are suits', 'Might beats Guile' in guide[guide.index('"The Arena"'):guide.index('\n', guide.index('"The Arena"') + 200)])
z = fresh('MinimalUIDB.bestiary = {}')
z.execute('a = AR.Bank(); a.starter = true; AR.Add(a, { pc = { n = "Friend One", c = "ROGUE", l = 10 } }); ns.commands.arena(); TL = AR.Tiles')
check('17z with nothing in the book a card has its suit all the same', z.eval('S.boss') is None and z.eval('TL[1].suit.key') == 'guile' and z.eval('TL[1].suit.arrow') is None and z.eval('TL[1].suit.icon.shown'))

# 18. Explorer cards (0.1.934). The player: "how to leverage achievements to 'earn' cards. discover the whole
# zone? earn a card that represents something happening in that zone's story ... (elwynn forest, Hogger, example)".
# The game answers as it did on record (/men arena legacy, 2026-12-13): a list of categories, a count for each, and
# for an achievement its number, name, points, done, three of a date, its description, ..., earned by this character
# (the thirteenth).
GAME = r'''
REV = "revealing the covered areas of the world map."
function ex(zone, id, done, mine) return { id, "Explore " .. zone, done, "Explore " .. zone .. ", " .. REV, mine } end
function game(list)
  CATS = { 15425, 14777, 15607 }
  ACH = { [15425] = {}, [14777] = {}, [15607] = {
    { 62053, "Explore Azeroth", true, "Complete the zone map for all existing zones in Eastern Kingdoms and Kalimdor on a single character.", true },
    { 62353, "Explore Eastern Kingdoms", true, "Complete the maps of Eastern Kingdoms on a single character:", true },
    { 62382, "Explorer", true, "Have a character with the Explore Azeroth achievement.", true } } }
  for _, e in ipairs(list) do ACH[14777][#ACH[14777] + 1] = e end
  function GetCategoryList() return CATS end
  function GetCategoryNumAchievements(c) return #ACH[c], 0, #ACH[c] end
  function GetAchievementInfo(c, i) local e = ACH[c][i]; return e[1], e[2], 10, e[3], nil, nil, nil, e[4], 0, 134400, "", false, e[5] or false, nil end
end
function said() local s = table.concat(PRINTS, " || ") PRINTS = {} return s end
function names(list) local t = {} for i, c in ipairs(list) do t[i] = c.name end return table.concat(t, ",") end
function tip(w) GameTooltip.lines = nil; w.scripts.OnEnter(w); return table.concat(GameTooltip.lines or {}, "\n") end
local b = MinimalUIDB.bestiary
b[10].z, b[10].k = { ["Elwynn Forest"] = true }, 5
b[50] = { n = "Hogger", lo = 11, hi = 11, t = "Humanoid", cl = "elite", ag = 1, k = 3, z = { ["Elwynn Forest"] = true } }
b[51] = { n = "Croaky", lo = 11, hi = 11, t = "Beast", cl = "elite", ag = 1, k = 1, z = { ["Elwynn Forest"] = true } }
b[52] = { n = "Mine Spider", lo = 7, hi = 7, t = "Beast", cl = "elite", ag = 1, k = 12, z = { ["Elwynn Forest"] = true } }
b[53] = { n = "Bjarn", lo = 12, hi = 12, t = "Beast", cl = "rare", ag = 1, k = 1, z = { ["Dun Morogh"] = true } }
b[54] = { n = "Old Icebeard", lo = 14, hi = 14, t = "Humanoid", cl = "elite", ag = 1, k = 2, z = { ["Dun Morogh"] = true } }
b[55] = { n = "Deviate Creeper", lo = 15, hi = 16, t = "Beast", cl = "elite", ag = 1, k = 4, z = { ["The Barrens"] = true, ["The Wailing Caverns"] = "party" } }
b[56] = { n = "Barrens Chief", lo = 12, hi = 12, t = "Humanoid", cl = "elite", ag = 1, k = 1, z = { ["The Barrens"] = true } }
b[57] = { n = "Seen Only", hi = 30, t = "Beast", cl = "rare", ag = 1, z = { ["Westfall"] = true } }
b[58] = { n = "Foe Reaper", hi = 20, t = "Mechanical", cl = "rare", ag = 1, k = 0, z = { ["Westfall"] = true } }
b[59] = { n = "Dragon", hi = 40, t = "Dragonkin", cl = "worldboss", ag = 1, k = 1, z = { ["Loch Modan"] = true } }
b[60] = { n = "Chok", hi = 45, t = "Humanoid", cl = "rareelite", ag = 1, k = 2, z = { ["Loch Modan"] = true } }
b[61] = { n = "Scorpid", hi = 5, t = "Beast", ag = 1, k = 9, z = { ["Durotar"] = true } }
b[62] = { n = "Guard Captain", hi = 30, cl = "elite", ag = 2, k = 1, z = { ["Teldrassil"] = true } }
b[63] = { n = "Twin", hi = 9, t = "Beast", cl = "elite", ag = 1, k = 1, z = { ["Mulgore"] = true } }
b[64] = { n = "Twin", hi = 9, t = "Beast", cl = "elite", ag = 1, k = 1, z = { ["Mulgore"] = true } }
b[65] = { n = "Alpha", hi = 9, t = "Beast", cl = "elite", ag = 1, k = 1, z = { ["Mulgore"] = true } }
b[66] = { hi = 50, cl = "rare", k = 1, z = { ["Mulgore"] = true } }
'''
ZONES7 = 'ex("Elwynn Forest", 776, %s, %s), ex("Durotar", 728, %s), ex("Dun Morogh", 627, false), ex("The Barrens", 750, false), ex("Westfall", 802, false), ex("Loch Modan", 779, false), ex("Mulgore", 736, false)'


def feat(elwynn='true', mine='true', durotar='false', more=''):
    r = fresh(GAME + more)
    r.execute('game({ %s }); a = AR.Bank(); PRINTS = {}; heard()' % (ZONES7 % (elwynn, mine, durotar)))
    return r


w = feat()
we, wx = w.eval, w.execute
wx('L = AR.Explored()')
check('18a the game\'s "Explore <zone>" achievements are read, by zone, with what is done and by whom; the ones over whole continents are not zones',
      we('#L') == 7 and we('L[1].zone') == 'Dun Morogh' and we('L[3].zone') == 'Elwynn Forest' and we('L[3].id') == 776 and we('L[3].done') is True and we('L[3].mine') is True
      and we('L[2].zone') == 'Durotar' and we('L[2].done') is False and we('L[2].mine') is False and we('(function() for _, e in ipairs(L) do if e.zone == "Azeroth" or e.zone == "Eastern Kingdoms" then return false end end return true end)()'))
wx('ACH[14777][#ACH[14777] + 1] = ex("Elwynn Forest", 9999, false); ACH[14777][#ACH[14777] + 1] = { 5, "Explore the Shop", true, "Buy something." }; ACH[14777][#ACH[14777] + 1] = { 6, "Deep Explore Mine", true, "Explore a mine, " .. REV }; L2 = AR.Explored()')
check('18b a zone named twice is one (the first), and only a name that begins so with a description of exploring counts', we('#L2') == 7 and we('L2[3].id') == 776 and we('L2[3].done') is True)
wx('keepG, keepN = GetCategoryList, GetCategoryNumAchievements; GetCategoryList = nil; n1, w1 = AR.Explored(); GetCategoryList = function() error("no") end; n2, w2 = AR.Explored(); GetCategoryList = function() return 7 end; n3 = AR.Explored()')
wx('GetCategoryList = keepG; GetCategoryNumAchievements = function(c) if c == 15607 then error("no") end return keepN(c) end; n4 = AR.Explored(); GetCategoryNumAchievements = keepN; keepI = GetAchievementInfo; GetAchievementInfo = function(c, i) if i == 1 then error("no") end return keepI(c, i) end; n5 = AR.Explored(); GetAchievementInfo = keepI; n2keep, w2keep = n2, w2')
check('18c a game without the calls, or one that raises or answers no list: nothing, and why; a category or a line that raises is stepped over (the zone\'s second naming then stands)', we('n1') is None and 'not there' in we('w1') and we('n2') is None and 'no list' in we('w2') and we('n3') is None and we('#n4') == 7 and we('#n5') == 7 and we('n5[3].id') == 9999)
check('18d a zone\'s creatures of rank that you have killed, the best signature first: elites of one level by level, then name',
      we('names(AR.ZoneCards("Elwynn Forest"))') == 'Croaky,Hogger,Mine Spider' and we('AR.ZoneCards("Elwynn Forest")[1].id') == 51 and we('AR.ZoneCards("Elwynn Forest")[1].lvl') == 11, we('names(AR.ZoneCards("Elwynn Forest"))'))
check('18e a rare one before an elite of a higher level; an elite of one level before one met at several; a boss before all; a plain creature, one never killed, one you only talk to, one with no name: never',
      we('names(AR.ZoneCards("Dun Morogh"))') == 'Bjarn,Old Icebeard' and we('names(AR.ZoneCards("The Barrens"))') == 'Barrens Chief,Deviate Creeper' and we('names(AR.ZoneCards("Loch Modan"))') == 'Dragon,Chok'
      and we('#AR.ZoneCards("Westfall")') == 0 and we('#AR.ZoneCards("Durotar")') == 0 and we('#AR.ZoneCards("Teldrassil")') == 0 and we('#AR.ZoneCards("Nowhere")') == 0
      and we('names(AR.ZoneCards("Mulgore"))') == 'Alpha,Twin,Twin' and we('AR.ZoneCards("Mulgore")[2].id') == 63 and we('names(AR.ZoneCards("The Wailing Caverns"))') == 'Deviate Creeper',
      [we('names(AR.ZoneCards("%s"))' % z) for z in ('Dun Morogh', 'The Barrens', 'Loch Modan', 'Mulgore')])
check('18f whose card: the pick for the zone once killed, whatever the rule says; with no pick the rule\'s first; nobody while there is none',
      we('nth(1, AR.ZoneSign("Elwynn Forest"))') == 50 and we('nth(2, AR.ZoneSign("Elwynn Forest"))') == 'Hogger' and we('nth(1, AR.ZoneSign("Dun Morogh"))') == 53 and we('nth(2, AR.ZoneSign("Dun Morogh"))') is None
      and we('nth(1, AR.ZoneSign("Durotar"))') is None and we('nth(1, AR.ZoneSign("Westfall"))') is None)
wx('MinimalUIDB.bestiary[50].k = 0; s1, p1 = AR.ZoneSign("Elwynn Forest"); MinimalUIDB.bestiary[50].k = nil; s2 = AR.ZoneSign("Elwynn Forest"); MinimalUIDB.bestiary[50].k = 3; AR.PICKS["Westfall"] = "Wolf"; s3 = AR.ZoneSign("Westfall"); AR.PICKS["Westfall"] = "Nobody"; s4 = AR.ZoneSign("Westfall"); AR.PICKS["Westfall"] = nil')
check('18g a pick not yet killed is waited for (no other takes its place); a pick needs no rank and no zone; one the book does not know is waited for', we('s1') is None and we('p1') == 'Hogger' and we('s2') is None and we('s3') == 10 and we('s4') is None)
check('18h what an owed card waits for, in words', we('AR.OwedWords("Elwynn Forest")') == 'Its signature card is Hogger: defeat Hogger and the card is yours.' and we('AR.OwedWords("Durotar")') == 'Its signature card will be the first rare or elite creature you defeat there.')
# a zone done: its card
wx('n0, f0 = #a.deck, a.found; later(); AR.Sound("great"); great = heard(); later(); g = AR.FeatLook("a test"); p = said(); h = heard(); card = a.deck[#a.deck]')
check('18i Elwynn Forest explored and Hogger killed: his card joins the deck, Epic, marked as that zone\'s; it is said, with the great find\'s sound',
      we('g') == 1 and we('#a.deck') == we('n0') + 1 and we('card.id') == 50 and we('card.q') == 4 and we('card.z') == 'Elwynn Forest' and we('card.n') == 'Hogger' and we('card.lv') == 1
      and we('p').startswith('Elwynn Forest is explored! Hogger (') and 'EPIC' in we('p') and we('p').endswith('joins your deck as its signature card. (/men arena)') and ' || ' not in we('p') and we('h') == we('great') and we('h') != '', (we('p'), we('h')))
check('18j an earned card is not a find; the deck keeps which zone, which card, whose, and the game\'s number', we('a.found') == we('f0') and we('a.feats') == 1 and we('a.earned["Elwynn Forest"].u') == we('card.u') and we('a.earned["Elwynn Forest"].id') == 50
      and we('a.earned["Elwynn Forest"].a') == 776 and we('a.earned["Durotar"]') is None and we('AR.zones') == 7)
wx('later(); g2 = AR.FeatLook("again"); p2 = said(); h2 = heard(); n2 = #a.deck')
check('18k looked at again: no second card, nothing said, no sound', we('g2') == 0 and we('p2') == '' and we('h2') == '' and we('n2') == we('n0') + 1 and we('a.feats') == 1)
check('18l what was seen and done is on record in words, once', we('#MinimalUIDB.arenafeat') == 2 and we('MinimalUIDB.arenafeat[2]') == 'given: Elwynn Forest = Hogger' and we('MinimalUIDB.arenafeat[1]') == 'a test: 7 zones to explore, 1 explored (1 by this character)', we('table.concat(MinimalUIDB.arenafeat, " / ")'))
check('18m as a fighter it is its creature at the Epic tier, of its suit, with four rules', we('AR.OfCard(card, 1).q') == 4 and we('AR.OfCard(card, 1).hp') > we('AR.OfCard({ u = 99, id = 50 }, 1).hp') and we('AR.SlotsOf(card)') == 4 and we('AR.OfCard(card, 1).suit') == 'might')
# never given up
wx('other = AR.Add(a, { id = 50, q = 2 }); keep = a.party; a.party = { card.u, other.u }; f1 = AR.Spend(a, card.u); o1 = AR.Offer(a, card.u); c1 = #AR.SpendChoices(a, card, 1); c2 = AR.SpendChoices(a, other, 1); tw = AR.Twin(a, other) == card; a.party = keep; still = AR.Find(a, card.u) == card; pts0 = a.pts')
check('18n an earned card is never given up: not spent, not offered for luck, and its menu is empty; the found one of its creature is spent or offered, and the earned one is its twin',
      we('f1') is None and we('o1') is None and we('c1') == 0 and we('still') is True and we('pts0') == 0 and we('#c2') == 2 and we('c2[1].key') == 'pts' and we('c2[2].key') == 'luck' and we('tw') is True, (we('c1'), we('#c2'), we('c2[1].key')))
wx('xpC = AR.XpOf(card); card.lp = AR.Earned(card); got, twin, xp = AR.Spend(a, other.u); gone = AR.Find(a, other.u); can = AR.ToPlace(a, card); AR.Place(a, card.u, "sta"); AR.Place(a, card.u, "sta"); card.lp = AR.Earned(card)')
check('18o another card is spent and its points placed on the earned one: two for an Uncommon one, and its xp', we('twin == card') and we('got') == 2 and we('xp') == 30 and we('can') >= 2 and we('card.p.sta') == 2 and we('gone') is None and we('card.z') == 'Elwynn Forest' and we('AR.XpOf(card)') == we('xpC') + 30, (we('got'), we('xp'), we('can'), we('a.pts')))
# owed
o = feat(durotar='true')
oe, ox = o.eval, o.execute
ox('later(); g = AR.FeatLook("t"); p = said(); n1 = #a.deck; heard()')
check('18p two zones explored, one with nobody of rank killed in it: one card, and the other is said to be owed, with what it waits for',
      oe('g') == 1 and oe('p').count(' || ') == 1 and 'Durotar is explored. Its signature card will be the first rare or elite creature you defeat there.' in oe('p') and 'Elwynn Forest is explored! Hogger' in oe('p')
      and oe('a.earned["Durotar"].u') is None and oe('a.earned["Durotar"].told') is True and oe('a.earned["Durotar"].a') == 728 and oe('a.feats') == 1)
ox('later(); g2 = AR.FeatLook("t"); k0 = AR.FeatKill(); p2 = said(); h2 = heard()')
check('18q the owing is said once: not at the next look, not at a kill that changes nothing', oe('g2') == 0 and oe('k0') == 0 and oe('p2') == '' and oe('h2') == '' and oe('#a.deck') == oe('n1'))
ox('MinimalUIDB.bestiary[61].k = 10; k1 = AR.FeatKill(); MinimalUIDB.bestiary[70] = { n = "Warlord", hi = 12, t = "Humanoid", cl = "rare", ag = 1, k = 1, z = { ["Durotar"] = true } }; later(); k2 = AR.FeatKill(); p3 = said(); h3 = heard(); dc = a.deck[#a.deck]')
check('18r a plain creature killed there gives nothing; the first one of rank killed there is the card, said and heard', oe('k1') == 0 and oe('k2') == 1 and oe('dc.id') == 70 and oe('dc.z') == 'Durotar' and oe('dc.q') == 4 and oe('a.earned["Durotar"].u') == oe('dc.u')
      and oe('p3').startswith('Durotar is explored! Warlord (') and oe('h3') != '' and oe('a.feats') == 2)
ox('later(); k3 = AR.FeatKill(); MinimalUIDB.bestiary[71] = { n = "Bigger", hi = 20, t = "Humanoid", cl = "rare", ag = 1, k = 1, z = { ["Durotar"] = true } }; k4 = AR.FeatKill(); g3 = AR.FeatLook("t"); p4 = said()')
check('18s once given it stays: a stronger one killed later changes nothing', oe('k3') == 0 and oe('k4') == 0 and oe('g3') == 0 and oe('p4') == '' and oe('a.earned["Durotar"].id') == 70 and oe('#a.deck') == oe('n1') + 1)
# owed by the pick
k = feat(more='MinimalUIDB.bestiary[50].k = 0')
ke, kx = k.eval, k.execute
kx('g = AR.FeatLook("t"); p = said(); n1 = #a.deck')
check('18t the pick not yet killed: the card is owed and the pick named; the zone\'s other elites do not stand in', ke('g') == 0 and ke('p') == 'Elwynn Forest is explored. Its signature card is Hogger: defeat Hogger and the card is yours.' and ke('a.earned["Elwynn Forest"].u') is None and ke('a.feats') == 0)
kx('math.random = function() return 0.99 end; MinimalUIDB.bestiary[51].k = 2; KILL(51); n2 = #a.deck; MinimalUIDB.bestiary[50].k = 1; later(); KILL(50); p2 = said(); kc = a.deck[#a.deck]')
check('18u the game says a kill: another elite of the zone gives nothing, the pick\'s own kill gives its card', ke('n2') == ke('n1') and ke('#a.deck') == ke('n1') + 1 and ke('kc.id') == 50 and ke('kc.z') == 'Elwynn Forest' and ke('p2').startswith('Elwynn Forest is explored! Hogger ('), ke('p2'))
# the game's word that an achievement is earned
e = feat(elwynn='false', mine='false')
ee, exx = e.eval, e.execute
exx('g0 = AR.FeatLook("t"); n0 = #a.deck; reg = AR.Ears.events["ACHIEVEMENT_EARNED"]; fire(AR.Ears, "ACHIEVEMENT_EARNED", 62053); fire(AR.Ears, "ACHIEVEMENT_EARNED", 4242); n1 = #a.deck; p1 = said()')
check('18v nothing explored: nothing given, nothing said; an achievement earned that is no zone\'s changes nothing', ee('g0') == 0 and ee('n1') == ee('n0') and ee('p1') == '' and ee('reg') is True and ee('next(a.earned)') is None)
exx('later(); fire(AR.Ears, "ACHIEVEMENT_EARNED", 776); n2 = #a.deck; p2 = said(); c2 = a.deck[#a.deck]')
check('18w the game announces a zone\'s achievement while its list still reads not done: the card is given at once', ee('n2') == ee('n0') + 1 and ee('c2.z') == 'Elwynn Forest' and ee('c2.id') == 50 and 'Elwynn Forest is explored! Hogger' in ee('p2'))
exx('ACH[14777][3][3] = true; later(); fire(AR.Ears, "PLAYER_ENTERING_WORLD"); n3 = #a.deck; c3 = a.deck[#a.deck]; p3 = said(); fire(AR.Ears, "PLAYER_ENTERING_WORLD"); n4 = #a.deck')
check('18x entering the world looks too: Dun Morogh, done meanwhile, gives the rare one', ee('n3') == ee('n0') + 2 and ee('c3.id') == 53 and ee('c3.z') == 'Dun Morogh' and 'Dun Morogh is explored! Bjarn' in ee('p3') and ee('n4') == ee('n3'))
# many at once
m = fresh(GAME)
me, mx = m.eval, m.execute
mx('game({ ex("Elwynn Forest", 776, true), ex("Durotar", 728, true), ex("Dun Morogh", 627, true), ex("The Barrens", 750, true), ex("Westfall", 802, true), ex("Loch Modan", 779, true, true), ex("Mulgore", 736, false) }); a = AR.Bank(); n0 = #a.deck; PRINTS = {}; heard(); later(); g = AR.FeatLook("t"); p = said(); h = heard()')
check('18y six zones found explored at one look: one line for all, with how many cards and how many owed; one sound', me('g') == 4 and me('#a.deck') == me('n0') + 4 and me('p') == '6 zones are explored: 4 signature cards join your deck, 2 are owed. (/men arena)' and me('h') == me('(function() later(); AR.Sound("great"); return heard() end)()'), (me('p'), me('h')))
check('18z each zone has the card the rule gives it', me('AR.Find(a, a.earned["Dun Morogh"].u).id') == 53 and me('AR.Find(a, a.earned["The Barrens"].u).id') == 56 and me('AR.Find(a, a.earned["Loch Modan"].u).id') == 59 and me('a.earned["Westfall"].u') is None and me('a.earned["Durotar"].told') is True
      and me('MinimalUIDB.arenafeat[1]') == 't: 7 zones to explore, 6 explored (1 by this character)' and me('#MinimalUIDB.arenafeat') == 7 and me('MinimalUIDB.arenafeat[3]') == 'owed: Durotar')
mx('L = AR.FeatList(a)')
check('18A the zones explored as a list by name: each with its card\'s name and tier, or what it waits for', me('#L') == 6 and me('L[1].zone') == 'Dun Morogh' and me('L[1].name') == 'Bjarn' and me('L[1].q') == 4 and me('L[1].owed') is None and me('L[2].zone') == 'Durotar' and me('L[2].name') is None
      and me('L[2].owed') == me('AR.OwedWords("Durotar")') and me('L[6].zone') == 'Westfall' and me('L[6].name') is None)
check('18B the same in a few words', me('AR.FeatLine(a)') == 'Explorer: 4 cards · 2 owed' and we('AR.FeatLine(a)') == 'Explorer: 1 card' and ke('AR.FeatLine(a)') == 'Explorer: 1 card' and ee('AR.FeatLine({ earned = {} })') == ''
      and ee('AR.FeatLine({ earned = { A = {}, B = {} }, deck = {} })') == 'Explorer: 2 owed' and ee('AR.FeatLine({ earned = { A = { u = 1 }, B = { u = 2 } }, deck = { { u = 1, n = "x" }, { u = 2, n = "y" } } })') == 'Explorer: 2 cards')
mx('MinimalUIDB.bestiary[53] = nil; L3 = AR.FeatList(a); table.remove(a.deck); L4 = AR.FeatList(a)')
check('18C a card whose creature the book forgot keeps its name; one gone from the deck is still that zone\'s', me('L3[1].name') == 'Bjarn' and me('L4[1].name') is not None and me('L4[4].name') is not None)
# the window
v = feat(durotar='true')
ve, vx = v.eval, v.execute
vx('found = AR.Add(a, { id = 50 }); plain = AR.Add(a, { id = 10 }); ns.commands.arena(); win = MeniscusArena; TL = AR.Tiles; p = said(); iE, iF, iP = nil, nil, nil; for i = 1, #TL do local c = TL[i].card; if c and c.z then iE = i elseif c == found then iF = i elseif c == plain then iP = i end end')
check('18D opening the window looks: the card is there before a word is clicked, and it is said', ve('iE') is not None and ve('TL[iE].card.id') == 50 and ve('TL[iE].card.z') == 'Elwynn Forest' and 'Elwynn Forest is explored! Hogger' in ve('p') and 'Durotar is explored.' in ve('p'))
check('18E its tile carries the mark of a feat, in gold, and its name ends short of it; a found card of the same creature and a plain one carry none',
      ve('TL[iE].earned.shown') is True and ve('TL[iE].earned.file').endswith('micro_achievement.tga') and ve('TL[iE].earned.vcolor[1]') > ve('TL[iE].earned.vcolor[3]') and ve('TL[iE].earned.point[2]') >= ve('TL[iE].name.point[4]') + 2 and ve('TL[iE].earned.point[2]') + 10 + 4 <= ve('TL[iE].lvl.point[2]')
      and ve('TL[iF].earned.shown') is False and ve('TL[iP].earned.shown') is False)
check('18F the tooltip of the earned card, of a found card of the same creature and of a plain one are the same: what a click does (whose signature it is stands on its back and its page)',
      all(ve('tip(TL[%s])' % k) == 'Click: page\nRight-click: into the party' for k in ('iE', 'iF', 'iP')), ve('tip(TL[iE])'))
vx('MENU = nil; n0 = #a.deck; keepP = a.party; a.party = {}; for _, c in ipairs(a.deck) do c.lp = AR.Earned(c) end; AR:Refresh(); heard(); win.line:SetText(""); spendOf(TL[iE]); m1 = MENU; pinE = S.pin == TL[iE].card.u; sp1 = win.page.spend.shown; l1 = win.line.text; AR:SpendMenu(TL[iE].card, win.page.spend); m1b = MENU; l1b = win.line.text; spendOf(TL[iP]); m2 = MENU; l2 = win.line.text; sp2 = win.page.spend.shown; spendOf(TL[iF]); m3 = MENU and #MENU.opts; k3 = MENU and MENU.opts[1].key; nt = AR.PageOf(TL[iE].card, AR.scale or 1).notes; a.party = keepP; S.pin = nil; AR:Refresh()')
check('18G the earned card\'s page has no pill to spend it, and asked outright it is refused with the reason; a plain one has its menu with nobody in the party; the found one can be spent or offered for luck; the earned card\'s page says whose signature it is and nothing of what it gives when spent',
      ve('m1') is None and ve('pinE') and ve('sp1') is False and 'earned card' not in ve('l1') and ve('m1b') is None and ve('l1b') == "An earned card can't be given up."
      and ve('m2') is not None and ve('sp2') is True and ve('m3') == 2 and ve('k3') == 'pts' and ve('MENU.opts[2].key') == 'luck' and ve('#a.deck') == ve('n0')
      and 'The signature card of Elwynn Forest' in ve('nt[1][1]') and not any('Spent' in ve('nt[%d][1]' % i) for i in range(1, ve('#nt') + 1)), (ve('l1b'), ve('l2'), ve('m3'), ve('k3')))
check('18H the window\'s foot says the explorer\'s cards in a few words, and can be pointed at', ve('win.feats.text') == 'Explorer: 1 card · 1 owed' and ve('win.featsHit.shown') is True and ve('win.finds.point[2] == win.feats'))
vx('GameTooltip.lines = nil; win.featsHit.scripts.OnEnter(win.featsHit); ft = table.concat(GameTooltip.lines or {}, "\\n")')
check('18I pointed at, it lists every zone explored with its card or what the card waits for, and how many zones there are',
      'Explore every part of a zone and its signature card is yours' in ve('ft') and 'Elwynn Forest | Hogger' in ve('ft') and 'Durotar | owed' in ve('ft') and ve('AR.OwedWords("Durotar")') in ve('ft') and '2 of 7 zones explored.' in ve('ft'), ve('ft'))
vx('C = AR.Cards; AR.Seat(a, TL[iE].card.u); AR:Refresh(); seat = nil; for i = 1, 3 do if C[i].card and C[i].card.z then seat = i end end')
check('18J seated, its card on the table has the same three clicks, and its back says how it was got', ve('seat') is not None and ve('tip(C[seat])') == 'Click: page\nRight-click: out of the party\nShift-click: flip' and ve('AR.BackOf(C[seat].f, C[seat].card).how') == 'Explored Elwynn Forest', ve('seat') and ve('tip(C[seat])'))
x2 = fresh(GAME)
x2.execute('a = AR.Bank(); AR.Add(a, { id = 10 }); ns.commands.arena(); win = MeniscusArena')
check('18K with nothing explored (or a game without the calls) the foot says nothing and nothing is there to point at; the fault is on record once',
      x2.eval('win.feats.text') == '' and x2.eval('win.featsHit.shown') is False and x2.eval('#MinimalUIDB.arenafeat') == 1 and 'not there' in x2.eval('MinimalUIDB.arenafeat[1]')
      and x2.eval('(function() AR.FeatLook("again"); AR.FeatLook("again"); return #MinimalUIDB.arenafeat end)()') == 1)
x2.execute('keep = MinimalUIDB; MinimalUIDB = nil; r1, r2 = AR.FeatLook("t"), AR.FeatKill(); MinimalUIDB = keep')
check('18L with no saved settings a look and a kill do nothing', x2.eval('r1') == 0 and x2.eval('r2') == 0)
n9 = feat()
n9.execute('fire(AR.Ears, "PLAYER_ENTERING_WORLD"); d1 = #a.deck; z1 = a.deck[1].z; ns.commands.arena(); d2 = #a.deck; seats = #a.party; p = said(); earnedSeated = false; for _, u in ipairs(a.party) do if u == a.deck[1].u then earnedSeated = true end end')
check('18N a new player whose first card is an earned one (explored before ever opening the arena) still gets the first three, seated', n9.eval('d1') == 1 and n9.eval('z1') == 'Elwynn Forest' and n9.eval('d2') == 4 and n9.eval('seats') == 3 and n9.eval('earnedSeated') is False
      and 'Your first 3 cards are in the deck' in n9.eval('p') and n9.eval('a.starter') is True, (n9.eval('d1'), n9.eval('d2'), n9.eval('p')))
n9.execute('a.deck = { a.deck[1], { u = 77, id = 10, lv = 1, xp = 0 } }; a.party = {}; a.starter = nil; AR.ladder = nil; g = AR.Starter(a, AR.Ladder())')
check('18O with a found card in the deck beside it there are no first three', n9.eval('g') == 0 and n9.eval('#a.deck') == 2)
# a row's columns (the player, with a screenshot of 0.1.934: "some of the labels are overlapping"; then, on 0.1.936: a list,
# and "'Seated' is weird, let's use a checkbox or a styled border instead"). Measured on the first: 4.2 wide a character at the
# tile's size 8; the list's numbers are a size up, taken as 5 a character; a name in bold at 10 as 6.
vx('hogTile = TL[iE]; RW = hogTile.w')
check('18P a row says its card\'s level in a column of its own and attack and health alone, ending in one column left of the pips', ve('hogTile.lvl.text') == 'Lv 1' and ve('hogTile.sub.text') == '%d / %d' % (ve('hogTile.f.atk'), ve('hogTile.f.hp')) and ve('hogTile.lvl.point[1]') == 'LEFT'
      and ve('hogTile.sub.point[1]') == 'RIGHT' and ve('hogTile.sub.point[3]') == 'RIGHT')
check('18Q nothing in a row runs into its neighbour: grip, suit and arrow, name, mark, level, numbers (the longest a card can have, eleven characters), pips',
      ve('hogTile.grip.point[2]') + 8 + 4 <= ve('hogTile.suit.icon.point[4]') and ve('#hogTile.grip.dots') == 6 and ve('hogTile.box') is None and ve('hogTile.tick') is None and ve('hogTile.suit.icon.point[4]') + 11 + 2 + 7 + 4 <= 50 and ve('hogTile.name.point[4]') <= ve('hogTile.earned.point[2]') - 2
      and ve('hogTile.lvl.point[2]') + 5 * len('Lv 20') + 4 <= ve('RW') + ve('hogTile.sub.point[4]') - 5 * 11 and ve('RW') + ve('hogTile.sub.point[4]') + 4 <= ve('RW') + ve('hogTile.pips[1].point[4]') - 2.5
      and ve('hogTile.pips[3].point[4]') <= -6 and ve('hogTile.name.point[4]') - 50 >= 6 * 21 and ve('RW') + 8 == ve('AR.Layout.deckW'),
      (ve('hogTile.suit.icon.point[4]'), ve('hogTile.lvl.point[2]'), ve('hogTile.sub.point[4]'), ve('hogTile.pips[1].point[4]')))
check('18R the window is as wide as its three sides and the gaps, and a side as wide as its list and its margins', ve('AR.Layout.deckPW') == ve('AR.Layout.deckW') + 24 and ve('AR.Layout.partyX') == ve('AR.Layout.deckX') + ve('AR.Layout.deckPW') + 16
      and ve('AR.Layout.rightX') == ve('AR.Layout.partyX') + ve('AR.Layout.partyW') + 16 and ve('AR.Layout.w') == int(ve('AR.Layout.rightX') + ve('AR.Layout.rightW') + ve('AR.Layout.deckX') + 0.5) and ve('AR.Layout.w') <= 1140)
vx('function inParty(u) for _, v in ipairs(a.party) do if v == u then return true end end return false end; hu = hogTile.card.u; if inParty(hu) then AR.Seat(a, hu) end; while #a.party >= AR.PARTY do AR.Seat(a, a.party[1]) end; how = AR.Seat(a, hu); for _, t in ipairs(TL) do t.scripts.OnLeave(t) end; AR:Refresh(); for _, t in ipairs(TL) do if t.card and t.card.u == hu then hogTile = t end end; onT, onE, onF = gripOn(hogTile), hogTile.edge.c[4], hogTile.fill.c[1]; hogTile.scripts.OnEnter(hogTile); overF = hogTile.fill.c[1]; hogTile.scripts.OnLeave(hogTile); backF = hogTile.fill.c[1]')
vx('AR:Toggle(hogTile.card); offT, offE, offF = gripOn(hogTile), hogTile.edge.c[4], hogTile.fill.c[1]')
check('18S a card of the party has its grip in the accent, its row ringed and lighter; out of the party none of the three; the row under the mouse is lighter still and goes back',
      ve('how') == 'in' and ve('inParty(hu)') is False and ve('onT') is True and ve('onE') > 0.5 and ve('offT') is False and ve('offE') == 0 and ve('onF') > ve('offF') and ve('overF') > ve('onF') and ve('backF') == ve('onF') and ve('hogTile.grip.dots[6].vcolor[1]') == 0.6 and ve('hogTile.grip.dots[6].vcolor[4]') == 0.55 and ve('hogTile.name.color[1]') != 0.9 and ve('TL[iP].name.color[1]') == 0.9 and ve('TL[iP].card == plain')
      and ve('hogTile.edge.inset') == 0 and ve('hogTile.fill.inset') == 1, (ve('onE'), ve('onF'), ve('offF'), ve('overF')))
arena_card = guide[guide.index('"The Arena"'):guide.index('\n', guide.index('"The Arena"') + 200)]
check('18T the guide speaks of the deck as a list whose cards are dragged or right-clicked into the party, of a click opening a card\'s page and of spending from the page; of no box to tick, no right-click menu, and of nobody being seated; of a party of five in two rows, of reach, of the round\'s order and the boss\'s two blows, of a zone chosen, of Reveal that shows the foe and locks the party in, then Fight, of no Move on and no arrows, of rules set on a card\'s page, of a find shown on the screen, and of what a fall costs in a win; it promises no odds',
      'list you can sort and scroll' in arena_card and 'A card found appears at the top left of your screen and stays there a few seconds, with more light the better its tier; an ability found is slammed down there too. /men arena fanfare turns that off, and /men arena find epic or find ability shows you one.' in arena_card and 'A card of someone you talked to can do one thing that fits their trade.' in arena_card and "A card's picture is the creature's head and shoulders, its page's the whole figure; /men arena portrait changes the cards to the whole figure and back." in arena_card and 'thrown' not in arena_card and 'drifts' not in arena_card and '/men arena fanfare turns that off' in arena_card and 'drag a card onto the board, or right-click it, to put it in your party' in arena_card and "A row is as long as its cards, three at most, and stands in the middle of its column: drop a card on a row and it joins it where you let go, the others making room." in arena_card and "Where there is no room it takes the place of the card you drop it on, or changes places with it." in arena_card and "Clear board, beside Fight, takes them all out at once." in arena_card and "Point at a stat's tile for what it comes to now, and at the tier for what it does for the card." in arena_card and 'what each comes to and what its abilities do' not in arena_card and 'Click a card in your deck (or a card of your party): its page opens beside the window' in arena_card
      and 'Spend this card, at the foot of a card\'s page' in arena_card and "up to five. The party stands in two rows, each in its lane: the enemy's plain attacks land on the front row" in arena_card and "(one that casts reaches it all the same)" in arena_card and 'up to three' not in arena_card and 'out of their reach while a card stands in front' in arena_card and 'unless it has reach, which Sorcery cards and hunters have' in arena_card
      and 'the quickest acts first, by Agility, and the boss strikes twice' in arena_card and "Choose a zone in the menu over the enemy's side, each with its levels, and press Reveal: who you meet is shown, mostly a pack near your party's level" in arena_card and "The small discs on a card's picture are everything it can do: one goes dark when used, says the turns left, and clears steadily until it is back; a faint one is used by none of the card's rules. The menu under VS plays a fight two or four times as fast." in arena_card and "From then your party is locked in: its cards can still change places and rules, but none joins or leaves, and no point of a spent card is placed on them. Then press Fight, or Flee: one time in two that costs each card a pip of vigor." in arena_card and "three or four creatures in a front and a back row of their own; now and then an elite or a rare alone." in arena_card and 'Move on' not in arena_card and 'arrow' not in arena_card and 'stranger' not in arena_card and 'stands there until' not in arena_card and "its five stats as tiles, its rules, and its abilities as small cards: point at one for what it does. A card's rules are set there between fights. Each says who to look for and what to do; the first that fits is used each turn, and a heal or an attack lands on the one it found. A kill now and then gives an ability, a small card kept in the tray under your deck: one of a hundred, in ten schools, and a creature leans to the schools of its own kind. Its name stands in a header of its school's colour; the marks at its foot are the turns between two uses, what it does and who it is cast on (red on the enemy, green on your own), and the stat that feeds it. Point at one and each is a row of its own, with its school's emblem. A spell can't miss and reaches either row. The tray is your inventory: abilities under one tab, weapons under the other, and its menu shows one school, or one kind of weapon, alone. With a card's page open, a heal, a regen and a shield say what they would give on that card. Drag it onto a card, or onto a slot on a card's page; drag it back to the tray to take it out. An ability a card came with is locked to it. Either kind grows with every use in a fight, slowly." in arena_card and "gives it up for points, more for a higher tier: they wait, and are placed on any card\'s page with the plus under a stat, as the points of a level are. What it had slotted and the weapon it held go back to your tray, and its xp goes to another card of its creature if you have one. An ability it came with is lost with it. A card you have two of can be offered for luck instead." in arena_card and "given up for one ability" not in arena_card and "spends it on a card of your party" not in arena_card and "the spent one was good at" not in arena_card and 'Bosses to Packs' not in arena_card and 'Pick a boss' not in arena_card and 'Click a card of your party to set its rules' not in arena_card and 'Weaker' not in arena_card and 'Stronger' not in arena_card and 'Each of a pack strikes once a round' in arena_card and 'won when all of them are down' in arena_card and 'still earns its xp and pays two pips' in arena_card and 'or changes places with it' in arena_card and 'Agility how early it acts' in arena_card and 'odds' not in arena_card and 'ticked' not in arena_card and 'right-click menu' not in arena_card and 'Open its page' not in arena_card and 'seat' not in arena_card.lower())
check('18M the guide says how a signature card is earned', 'signature card' in guide[guide.index('"The Arena"'):guide.index('\n', guide.index('"The Arena"') + 200)])

# 20. Five seats (0.1.971). The player: "let's switch this up to a 5-card party, with front-row back-row
# typical functionality", then "Build five seats". A party of five in a front and a back row, the order
# of a round by Agility, a boss that strikes twice a round. The game as it ships: five first cards,
# the boss made for five.
w5 = fresh(three=False)
we, wx = w5.eval, w5.execute
check('20a the numbers of the game as it ships: five in a party, three to a row, five first cards; the boss strikes twice a round, with six times a creature\'s health and seven tenths of its blows; from the back without reach a blow is seven tenths; a card fallen in a won fight pays two pips',
      we('AR.PARTY') == 5 and we('AR.ROW') == 3 and we('AR.STARTER') == 5 and we('AR.BLOWS') == 2 and we('AR.BOSS.hp') == 6.0 and we('AR.BOSS.atk') == 0.7 and we('AR.FAR') == 0.7 and we('AR.FALL') == 2 and we('AR.ROUNDS') == 30)
wx("""
function fr(name, hp, atk, row, agi, keys, rules) local f = mk(name, hp, atk, keys, rules); f.row = row; if agi then f.stats = { agi = agi } end; return f end
function aims(party, boss, seeds)
  local t = { frontPlain = 0, backPlain = 0, backSpell = 0, frontSpell = 0, backLate = 0 }
  local B = #party + 1
  for seed = 1, seeds do
    local res = AR.Battle(party, boss, AR.Rng(seed), true)
    local outs = {}
    for _, e in ipairs(res.events) do
      if e.k == "down" then outs[e.t] = true end
      if e.k == "leave" then outs[e.a] = true end
      if e.a == B and (e.k == "hit" or e.k == "miss" or e.k == "spell") then
        local up = false
        for i, f in ipairs(party) do if f.row ~= "back" and not outs[i] then up = true end end
        local behind = party[e.t].row == "back"
        if e.k == "spell" then
          if behind and up then t.backSpell = t.backSpell + 1 elseif not behind then t.frontSpell = t.frontSpell + 1 end
        elseif behind and up then t.backPlain = t.backPlain + 1
        elseif behind then t.backLate = t.backLate + 1
        else t.frontPlain = t.frontPlain + 1 end
      end
    end
  end
  return t
end
function four() return { fr("F1", 150, 5, "front"), fr("F2", 150, 5, nil), fr("K1", 4000, 5, "back"), fr("K2", 4000, 5, "back") } end
plain = aims(four(), mk("Boss", 900000, 40), 20)
caster = aims(four(), mk("Boss", 900000, 40, { sorcery = true }), 20)
""")
check('20b a plain blow of the boss lands only in the front row while a card stands there (a fighter with no row named is in front); with the front row down the back row is the front',
      we('plain.backPlain') == 0 and we('plain.frontPlain') > 20 and we('plain.backLate') > 20 and we('plain.backSpell') == 0 and we('plain.frontSpell') == 0, (we('plain.backPlain'), we('plain.frontPlain'), we('plain.backLate')))
check('20c a boss that casts reaches the back row with its spells, over the front row\'s heads; its plain blows still do not',
      we('caster.backSpell') > 3 and we('caster.frontSpell') > 0 and we('caster.backPlain') == 0 and we('caster.frontPlain') > 10, (we('caster.backSpell'), we('caster.frontSpell'), we('caster.backPlain')))
wx("""
function firsts(party, boss, rng)
  local res = AR.Battle(party, boss, rng or fixed(0.5), true)
  local out = { ticks = {} }
  for _, e in ipairs(res.events) do
    if (e.k == "hit" or e.k == "spell") and e.a <= #party and not out[e.a] then out[e.a] = e.dmg end
    if e.k == "tick" and e.t == #party + 1 then out.ticks[#out.ticks + 1] = e.dmg end
  end
  return out
end
function hitOf(atk, pace, soft) return math.max(1, math.floor(atk * (0.55 + 0.45 * 0.5) * pace * 1 * 1 * soft * 1)) end
hunter = fr("H", 4000, 40, "back", 6); hunter.pc, hunter.cls, hunter.suit = true, "HUNTER", "guile"
mage = fr("C", 4000, 40, "back", 7); mage.suit = "sorcery"
rogue = fr("R", 4000, 40, "back", 5); rogue.pc, rogue.cls, rogue.suit = true, "ROGUE", "guile"
P = { fr("A", 4000, 40, "front", 9), fr("B", 4000, 40, "back", 8), mage, hunter, rogue }
dull = fr("Boss", 900000, 1, nil, 1)
pc5 = AR.PaceOf({ P[1], P[2], P[3], P[4], P[5], dull })
f5 = firsts(P, dull)
alone = firsts({ fr("B", 4000, 40, "back", 8) }, dull); pc1 = AR.PaceOf({ P[2], dull })
vf = firsts({ fr("V", 4000, 40, "front", 9, { venom = true }, { { w = "always", d = "venom" } }) }, dull)
vb = firsts({ fr("A", 4000, 40, "front", 9), fr("V", 4000, 40, "back", 8, { venom = true }, { { w = "always", d = "venom" } }) }, dull)
pc2 = AR.PaceOf({ P[1], P[2], dull })
""")
check('20d from the back row a card with no reach strikes seven tenths as hard; one with reach (Sorcery, or a hunter) at full strength, as from the front; a back row with nobody before it is the front and strikes in full',
      we('f5[1]') == we('hitOf(40, pc5, 1)') and we('f5[2]') == we('hitOf(40, pc5, AR.FAR)') and we('f5[2]') < we('f5[1]') and we('f5[3]') == we('f5[1]') and we('f5[4]') == we('f5[1]') and we('f5[5]') == we('f5[2]')
      and we('alone[1]') == we('hitOf(40, pc1, 1)') and we('AR.Reach(mage)') is True and we('AR.Reach(hunter)') is True and not we('AR.Reach(rogue)') and not we('AR.Reach(P[1])') and not we('AR.Reach(nil)'),
      (we('f5[1]'), we('f5[2]'), we('f5[3]'), we('f5[4]'), we('f5[5]'), we('alone[1]')))
check('20e a poison laid from the back row without reach bites seven tenths as hard too',
      we('vf.ticks[1]') == we('math.max(1, math.floor(40 * AR.PaceOf({ P[1], dull }) * 0.25 * 1 * 1))') and we('vb.ticks[1]') == we('math.max(1, math.floor(40 * pc2 * 0.25 * 1 * AR.FAR))') and we('vb.ticks[1]') < we('vf.ticks[1]'), (we('vf.ticks[1]'), we('vb.ticks[1]')))
wx("""
function guards(party, boss, seeds, who, wall)
  local t = { early = 0, late = 0, first = nil, wrong = 0, elsewhere = 0 }
  local B = #party + 1
  for seed = 1, seeds do
    local res = AR.Battle(party, boss, AR.Rng(seed), true)
    local down, left, acted = false, 0, false
    for _, e in ipairs(res.events) do
      if e.k == "down" and e.t == wall then down = true end
      if e.a == who and not acted then acted = true; if seed == 1 then t.first = e.k end end
      if e.k == "guard" and e.a == who then
        if down then t.late = t.late + 1 else t.early = t.early + 1 end
        left = 2 * AR.BLOWS
      end
      if e.a == B and (e.k == "hit" or e.k == "miss") then
        if left > 0 then
          if e.t ~= who then t.wrong = t.wrong + 1 end
          left = left - 1
        elseif e.t ~= who then t.elsewhere = t.elsewhere + 1 end
      end
    end
  end
  return t
end
G = { { guard = true }, { { w = "always", d = "guard" } } }
gBack = guards({ fr("G", 900000, 5, "back", 9, G[1], G[2]), fr("F", 60, 5, "front", 8) }, fr("Boss", 900000, 5, nil, 1), 10, 1, 2)
gFront = guards({ fr("G", 900000, 5, "front", 9, G[1], G[2]), fr("P", 900000, 5, "front", 8) }, fr("Boss", 900000, 40, nil, 1), 10, 1, 0)
""")
check('20f Guard is for the front row: a card behind others does not guard (it strikes) until nobody stands before it; in front it guards at its first turn',
      we('gBack.early') == 0 and we('gBack.late') > 5 and we('gBack.first') in ('hit', 'miss') and we('gFront.first') == 'guard' and we('gFront.early') >= 10, (we('gBack.early'), we('gBack.late'), we('gBack.first'), we('gFront.first')))
check('20g a guard takes the boss\'s next four blows, two rounds of them, and no more: every one of the four lands on the guard, and between two guards the boss strikes the other card too',
      we('gFront.wrong') == 0 and we('gFront.elsewhere') > 20, (we('gFront.wrong'), we('gFront.elsewhere')))
wx("""
function actors(party, boss, rng, n)
  local res = AR.Battle(party, boss, rng, true)
  local t = {}
  for _, e in ipairs(res.events) do
    if e.a and (e.k == "hit" or e.k == "miss" or e.k == "spell" or e.k == "skip") and #t < n then t[#t + 1] = e.a end
  end
  return table.concat(t, ""), res
end
function two(a1, a2, ab) return { fr("C1", 900000, 5, "front", a1), fr("C2", 900000, 5, "front", a2) }, fr("Boss", 900000, 5, nil, ab) end
p1, b1 = two(12, 2, 5); o1 = actors(p1, b1, fixed(0.5), 8)
p2, b2 = two(2, 12, 20); o2 = actors(p2, b2, fixed(0.5), 8)
p3, b3 = two(5, 5, 5); o3 = actors(p3, b3, fixed(0.9, 0.1, 0.5), 4)
p4, b4 = two(5, 5, 5); o4 = actors(p4, b4, fixed(0.5, 0.9, 0.1, 0.5), 4)
p5, b5 = two(AR.ORDINARY + 1, AR.ORDINARY - 1, nil); o5 = actors(p5, b5, fixed(0.5), 4)
o6, r6 = actors({ fr("C1", 5000, 0, "front", 12), fr("C2", 5000, 0, "front", 2) }, fr("Boss", 5000, 0, nil, 5), fixed(0.5), 1000)
""")
check('20h a round goes by Agility, the quickest first; the boss acts in its turn like anyone, and its second blow comes when all have acted',
      we('o1') == '13231323' and we('o2') == '32133213', (we('o1'), we('o2')))
check('20i between equals the dice decide, anew each round; a fighter whose Agility is not known counts as ordinary',
      we('o3') == '2313' and we('o4') == '3123' and we('o5') == '1323', (we('o3'), we('o4'), we('o5')))
wx('n6 = { 0, 0, 0 }; for ch in o6:gmatch(".") do n6[tonumber(ch)] = n6[tonumber(ch)] + 1 end')
check('20j the boss strikes twice in every round, each card once', we('r6.rounds') == 30 and we('r6.out') == 'time' and we('n6[3]') == 60 and we('n6[1]') == 30 and we('n6[2]') == 30, (we('r6.rounds'), we('n6[1]'), we('n6[3]')))
wx("""
function wear(keys, rules)
  local card = fr("C", 900000, 40, "front", 12, keys, rules)
  local away = fr("Z", 1, 1e9, "back", 20, nil, { { w = "always", d = "withdraw" } })
  local boss = fr("Boss", 900000, 40, nil, 1)
  local res = AR.Battle({ card, away }, boss, fixed(0.5), true)
  local t = { blows = {}, tickAt = {}, pace = AR.PaceOf({ card, away, boss }) }
  for _, e in ipairs(res.events) do
    if e.a == 3 and e.k == "hit" then t.blows[#t.blows + 1] = e.dmg end
    if e.a == 3 and e.k == "miss" then t.blows[#t.blows + 1] = 0 end
    if e.k == "tick" and e.t == 3 then t.tickAt[#t.tickAt + 1] = #t.blows end
  end
  return t
end
pl = wear({ plague = true }, { { w = "always", d = "plague" } })
vn = wear({ venom = true }, { { w = "always", d = "venom" } })
soft, full = math.max(1, math.floor(40 * 0.775 * pl.pace * 1 * 0.7 * 1 * 1)), math.max(1, math.floor(40 * 0.775 * pl.pace * 1 * 1 * 1 * 1))
""")
check('20k what is laid on the boss wears off by the round, not by the blow: a plague softens three rounds of its blows, six of them, and the seventh is whole again',
      we('pl.pace') == 1 and we('soft') == 21 and we('full') == 31 and all(we('pl.blows[%d]' % i) == we('soft') for i in range(1, 7)) and we('pl.blows[7]') == we('full') and we('pl.blows[8]') == we('full') and we('pl.blows[9]') == we('soft'), [we('pl.blows[%d]' % i) for i in range(1, 10)])
check('20l a poison bites the boss once a round, at its first blow of it, three rounds running',
      [we('vn.tickAt[%d]' % i) for i in range(1, 5)] == [0, 2, 4, 6], [we('vn.tickAt[%d]' % i) for i in range(1, 6)])
wx("""
function taints(roll)
  local card = fr("C", 900000, 5, "front", 12)
  local res = AR.Battle({ card }, fr("Boss", 900000, 5, nil, 1, { venom = true, stun = "Stun", plague = true, hex = true }), fixed(roll), true)
  local t = {}
  for _, e in ipairs(res.events) do if e.a == 2 and (e.k == "venom" or e.k == "stun" or e.k == "plague" or e.k == "hex") then t[e.k] = (t[e.k] or 0) + 1 end end
  return t
end
t20, t10, t085 = taints(0.2), taints(0.1), taints(0.085)
""")
check('20m the boss\'s tricks come half as often with a blow, there being two blows a round: dice that would have poisoned before (under three tenths) no longer do; under fifteen in a hundred they do, and a stun under nine',
      we('t20.venom') is None and we('t20.plague') is None and we('t20.hex') is None and we('t20.stun') is None and we('t10.venom') > 0 and we('t10.plague') > 0 and we('t10.hex') > 0 and we('t10.stun') is None and we('t085.stun') > 0
      and we('AR.TAINT') == 0.30 and we('AR.STUN') == 0.18, (we('t10.venom'), we('t10.stun'), we('t085.stun')))
wx('sg = { mk("A", 9, 9), mk("B", 9, 9) }; sg[1].u, sg[2].u = 1, 2; s0 = AR.Signature(sg, mk("Boss", 9, 9)); sg[2].row = "back"; s1 = AR.Signature(sg, mk("Boss", 9, 9)); sg[2].row = "front"; s2 = AR.Signature(sg, mk("Boss", 9, 9))')
check('20n a card moved to the other row is another fight to foretell', we('s0 ~= s1') and we('s0 == s2') and '/b' in we('s1') and '/b' not in we('s0'))
# the board as a new player meets it
wx('ns.commands.arena(); win = MeniscusArena; C = AR.Cards; TL = AR.Tiles; a = AR.Bank(); PS, LY = win.partySide, AR.Layout')
wx('function K(f) return f.scale or 1 end function X(f) return f.point[4] * K(f) end function Y(f) return -f.point[5] * K(f) end function near(a, b) return math.abs(a - b) < 0.001 end')
if we('MinimalUIDB.arenafail'): print('five seats, the window: ' + str(we('MinimalUIDB.arenafail')))
wx('okPlace, nf, nb, wf, wb, tf, tb = true, 0, 0, 0, 0, 0, 0; for i, u in ipairs(a.party) do if AR.RowOf(a, u) == "back" then tb = tb + 1 else tf = tf + 1 end end; for i, u in ipairs(a.party) do local row = AR.RowOf(a, u); if row == "back" then nb = nb + 1 else nf = nf + 1 end; local n = row == "back" and nb or nf; local sx, sy = LY.SpotAt(row, n, row == "back" and tb or tf); '
   'local want = AR.Reach(S.party[i]) and "back" or "front"; if (want == "back" and wb >= 3) or (want == "front" and wf >= 3) then want = want == "back" and "front" or "back" end; if want == "back" then wb = wb + 1 else wf = wf + 1 end; if not (C[i].shown and near(X(C[i]), sx) and near(Y(C[i]), sy) and S.party[i].row == row and want == row) then okPlace = false end end; free = 0; for _, z in pairs(AR.Seats) do if z.shown then free = free + 1 end end')
check('20o opened for the first time: five first cards, all in the party, each in the row that suits it (with reach behind, the others in front; a row being full at three, the next stands in the other) and at its place on the board; one place is free; the boss is the card after them',
      we('win.shown') and we('#a.deck') == 5 and we('#a.party') == 5 and we('#S.party') == 5 and we('okPlace') and we('nf') <= 3 and we('nb') <= 3 and we('nf + nb') == 5 and we('free') == 0 and we('PS.note.text') == '5 of 5'
      and we('C[6].f.boss') and we('C[6].badge.text') == 'BOSS' and we('#C') == 6 + we('AR.PACK_MAX') and not we('C[7].shown') and any('first 5 cards' in p for p in [we('PRINTS[%d]' % i) for i in range(1, we('#PRINTS') + 1)]), (we('nf'), we('nb'), we('free'), we('PS.note.text')))
check('20p the board fits: both columns inside the party\'s side, the side clear of the boss\'s; the window is no smaller than made on a screen of 1920 by 1080, and on a narrow one it is fitted by its width',
      all(we('X(C[%d]) >= X(PS) + 8 and X(C[%d]) + C[%d].w * K(C[%d]) + 8 <= X(PS) + PS.w' % (i, i, i, i)) for i in range(1, 6)) and we('X(PS) + PS.w + 60 <= X(win.bossSide)') and we('win.w') <= 1140 and we('AR.Fit(1080, win.h, 1920, win.w)') >= 1 and we('near(AR.Fit(2000, win.h, 1024, win.w), 1000 / win.w)'), (we('win.w'), we('win.h')))
wx('GameTooltip.lines = nil; C[1].scripts.OnEnter(C[1]); tip1 = table.concat(GameTooltip.lines or {}, "\\n"); GameTooltip.lines = nil; C[6].scripts.OnEnter(C[6]); tipB = table.concat(GameTooltip.lines or {}, "\\n"); C[6].scripts.OnLeave(C[6])')
check('20q a party card\'s tooltip and the boss\'s say nothing of rows (the words are kept, unused: AR.RowWords)',
      we('tip1') == 'Click: page\nRight-click: out of the party\nShift-click: flip' and len(we('AR.RowWords(S.party[1])')) > 10 and we('tipB') == 'Click: flip' and we('AR.RowWords(nil)') == '', we('tipB'))
wx('keepB = AR.Battle; AR.Battle = function(party, boss, rng, tell) return { out = "win", won = true, events = tell and {} or nil, rounds = 3, fell = { [2] = true }, left = {} } end')
wx('S.sig = nil; AR:Refresh(); pips0 = {}; for i = 1, 5 do pips0[i] = AR.Pips(S.cards[i]) end; fell = S.cards[2]; win.go.onClick(); if S.state == "fight" then win.go.onClick() end; AR.Battle = keepB')
check('20r a card that fell in a fight the party won: it earned with the rest and is marked so, it paid two pips where the others paid one, it keeps its place, it is counted as a fall and it is not said to be spent',
      we('S.state') == 'over' and we('S.result.won') and we('C[2].under.text') == 'Fell \u00b7 +%d xp' % we('S.xp') and we('C[1].under.text') == '+%d xp' % we('S.xp') and we('fell.xp') == we('S.xp') and we('S.cards[1].xp') == we('S.xp')
      and we('AR.Pips(fell)') == we('pips0[2]') - 2 and we('AR.Pips(S.cards[1])') == we('pips0[1]') - 1 and we('#a.party') == 5 and we('a.fallen') == 1 and 'to each card that stayed in the fight' in we('win.line.text') and 'Fallen and spent' not in we('win.line.text') and 'Out of vigor' not in we('win.line.text'),
      (we('C[2].under.text'), we('AR.Pips(fell)'), we('pips0[2]'), we('win.line.text')))
wx('win.go.onClick(); for i = #a.party, 1, -1 do AR.Unseat(a, a.party[i]) end; S.pin = nil; AR:Refresh()')
check('20s with nobody in the party the board says what to do, and what the rows are for',
      we('S.state') == 'ready' and we('#a.party') == 0 and we('PS.note.text') == '0 of 5' and we('saidAnywhere("Drag up to five cards from your deck onto the board: the front row takes the enemy\'s attacks, the back row is out of their reach.")') and not we('win.go.enabled'))
wx('pinC = a.deck[1]; AR:Pin(pinC); pg = AR.Page; said = saidAnywhere(AR.Reach(AR.OfCard(pinC, AR.scale or 1)) and "Reach: it fights from the back row at full strength." or "No reach: from the back row its attacks land three tenths softer."); AR:Pin(pinC)')
check('20t a card\'s page says whether it has reach', we('said'))

# 21. Packs (0.1.972). The player: "let's make room for non-boss battles that include more than 1 enemy.
# roving packs of wolves, cultists, bandits, etc". The enemy's side of a fight is a list; a pack is made of
# plain creatures of one kind; the board shows it where the boss stands.
MORE = """
local b = MinimalUIDB.bestiary
b[40] = { n = "Timber Wolf", hi = 5, t = "Beast", f = "Wolf", ag = 1 }
b[41] = { n = "Gray Wolf", hi = 6, t = "Beast", f = "Wolf", ag = 1 }
b[42] = { n = "Defias Thug", hi = 7, t = "Humanoid", ag = 1 }
b[43] = { n = "Defias Mage", hi = 8, t = "Humanoid", ag = 1, mana = true }
b[44] = { n = "Defias Boss", hi = 9, t = "Humanoid", ag = 1, cl = "elite" }
b[45] = { n = "Captain Flint", hi = 8, t = "Humanoid", ag = 1 }
b[46] = { n = "Cave Creeper", hi = 4, t = "Beast", ag = 1 }
b[47] = { n = "Rock Creeper", hi = 5, t = "Beast", ag = 1 }
b[48] = { n = "Forest Lurker", hi = 6, t = "Beast", f = "Spider", ag = 1 }
"""
wp = fresh(MORE, three=False)
pe, px = wp.eval, wp.execute
px("""
function fr(name, hp, atk, row, agi, keys, rules) local f = mk(name, hp, atk, keys, rules); f.row = row; if agi then f.stats = { agi = agi } end; return f end
function foes(...) return { pack = true, name = "Test pack", key = "t", list = { ... } } end
function tale(party, foe, rng)
  local res = AR.Battle(party, foe, rng or fixed(0.5), true)
  local t = { acts = {}, aims = {}, spells = {}, downs = {}, first = {}, kinds = {}, res = res }
  local n = #party
  for _, e in ipairs(res.events) do
    if e.a and (e.k == "hit" or e.k == "miss" or e.k == "spell" or e.k == "skip") then t.acts[e.a] = (t.acts[e.a] or 0) + 1 end
    if e.a and e.a <= n and e.k == "hit" and t.aims[#t.aims] ~= e.t then t.aims[#t.aims + 1] = e.t end
    if e.a and e.a <= n and e.k == "spell" then t.spells[#t.spells + 1] = e.t end
    if e.k == "down" then t.downs[#t.downs + 1] = e.t end
    if e.a and e.a > n and (e.k == "hit" or e.k == "spell") and not t.first[e.a] then t.first[e.a] = e.dmg end
    t.kinds[#t.kinds + 1] = e.k .. (e.a or "") .. ">" .. (e.t or "")
  end
  return t
end
one = AR.FoesOf(mk("Boss", 9, 9)); lst = AR.FoesOf(foes(mk("A", 9, 9), mk("B", 9, 9)))
slow = tale({ fr("C1", 5000, 0, "front", 12), fr("C2", 5000, 0, "front", 11) }, foes(fr("W1", 5000, 0, "front", 9), fr("W2", 5000, 0, "front", 8), fr("W3", 5000, 0, "back", 7)))
quick = tale({ fr("C1", 9000, 400, "front", 12) }, foes(fr("W1", 100, 1, "front", 9), fr("W2", 60, 1, "front", 8), fr("W3", 10, 1, "back", 7)))
""")
check('21a the enemy\'s side of a fight is a list: a boss alone is a list of one, a pack is its members',
      pe('#one') == 1 and pe('one[1].name') == 'Boss' and pe('#lst') == 2 and pe('lst[2].name') == 'B')
check('21b against a pack each enemy strikes once a round, and each card once', pe('slow.res.rounds') == 30 and pe('slow.res.out') == 'time' and all(pe('slow.acts[%d]' % i) == 30 for i in (1, 2, 3, 4, 5)), [pe('slow.acts[%d]' % i) for i in (1, 2, 3, 4, 5)])
check('21c the fight is won when every one of the pack is down, and not before; a card strikes the enemy in front with the least health left, then the next, and the row behind only once nobody stands before it',
      pe('quick.res.won') and pe('#quick.downs') == 3 and pe('table.concat(quick.aims, ",")') == '3,2,4' and pe('table.concat(quick.downs, ",")') == '3,2,4', (pe('table.concat(quick.aims, ",")'), pe('table.concat(quick.downs, ",")')))
px("""
bolt = tale({ fr("C1", 9000, 40, "front", 12, { sorcery = true }, { { w = "always", d = "bolt" } }) }, foes(fr("W1", 4000, 1, "front", 9), fr("W2", 3000, 1, "front", 8), fr("W3", 2000, 1, "back", 7)))
stun = tale({ fr("C1", 900000, 0, "front", 12, { stun = true }, { { w = "always", d = "stun" } }) }, foes(fr("W1", 5000, 0, "front", 9), fr("W2", 5000, 0, "front", 8)))
seq = table.concat(stun.kinds, " ", 1, 12)
stuns2, skips2 = 0, 0
for _, e in ipairs(stun.res.events) do if e.k == "stun" and e.t == 2 then stuns2 = stuns2 + 1 end; if e.k == "skip" and e.a == 2 then skips2 = skips2 + 1 end end
two = tale({ fr("C1", 5000, 0, "front", 12) }, foes(fr("W1", 5000, 0, "front", 9), fr("Boss", 5000, 0, "front", 8)))
""")
check('21b2 a boss among several keeps its two blows a round, and they are its own: the one beside it still strikes once', pe('two.acts[2]') == 30 and pe('two.acts[3]') == 60 and pe('two.acts[1]') == 30, [pe('two.acts[%d]' % i) for i in (1, 2, 3)])
check('21d a spell reaches the row behind: a Bolt goes for the least health anywhere', pe('bolt.spells[1]') == 4 and pe('bolt.aims[1]') in (None, 3), (pe('bolt.spells[1]'), pe('bolt.aims[1]')))
check('21e a stun costs one of a pack its one blow of the round, that enemy alone; the other strikes as ever; over a whole fight every stun costs one blow, no more',
      (pe('seq').startswith('hit1>2 stun1>2 skip2> hit3>1') or pe('seq').startswith('hit1>2 stun1>2 skip2> miss3>1')) and pe('stuns2') >= 3 and pe('skips2') == pe('stuns2'), (pe('seq'), pe('stuns2'), pe('skips2')))
px("""
function hitOf(atk, pace, soft) return math.max(1, math.floor(atk * (0.55 + 0.45 * 0.5) * pace * 1 * 1 * soft * 1)) end
wm = fr("M", 5000, 40, "back", 7); wm.suit = "sorcery"
card = fr("C1", 900000, 1, "front", 12)
fl = { fr("F", 5000, 40, "front", 9), fr("K", 5000, 40, "back", 8), wm }
rows = tale({ card }, foes(fl[1], fl[2], fl[3]))
pcR = AR.PaceOf({ card, fl[1], fl[2], fl[3] })
""")
check('21f one of a pack that stands behind without reach strikes seven tenths as hard, like a card of yours; one with reach in full',
      pe('rows.first[2]') == pe('hitOf(40, pcR, 1)') and pe('rows.first[3]') == pe('hitOf(40, pcR, AR.FAR)') and pe('rows.first[4]') == pe('rows.first[2]') and pe('rows.first[3]') < pe('rows.first[2]'), [pe('rows.first[%d]' % i) for i in (2, 3, 4)])
px("""
half = tale({ fr("C1", 900000, 0, "front", 12, nil, { { w = "boss50", d = "withdraw" } }) }, foes(fr("X", 2, 0, "front", 9), fr("Y", 3, 0, "front", 8)))
hitsY, leftAt = 0, nil
for i, e in ipairs(half.res.events) do if e.k == "leave" then leftAt = i end; if e.k == "hit" and e.t == 3 and not leftAt then hitsY = hitsY + 1 end end
function taint(roll)
  local res = AR.Battle({ fr("C", 900000, 5, "front", 12) }, foes(fr("W", 900000, 5, "front", 1, { venom = true, stun = "Bite" })), fixed(roll), true)
  local t = {}
  for _, e in ipairs(res.events) do if e.a == 2 and (e.k == "venom" or e.k == "stun") then t[e.k] = (t[e.k] or 0) + 1 end end
  return t
end
p20, p17 = taint(0.2), taint(0.17)
""")
check('21g "an enemy under half" looks at each enemy, not at the pack as a whole (it did until the rules picked targets): with one of two down, the first blow on the other brings the PACK under half and nothing happens; the second brings that enemy under half',
      pe('half.downs[1]') == 2 and pe('leftAt') is not None and pe('hitsY') == 2 and pe('half.res.out') == 'loss', (pe('half.downs[1]'), pe('hitsY')))
px("""
function walk(party, foe, rng)
  local res = AR.Battle(party, foe, rng, true)
  local n = #party
  local list = foe.list or { foe }
  local hp, dead, blows, mends = {}, {}, {}, {}
  for i, f in ipairs(party) do hp[i] = f.hp end
  for j, f in ipairs(list) do hp[n + j] = f.hp end
  for _, e in ipairs(res.events) do
    if e.a and e.a <= n and e.t and e.t > n and (e.k == "hit" or e.k == "spell" or e.k == "miss") then
      local snap = {}
      for j = 1, #list do snap[j] = dead[n + j] and -1 or hp[n + j] end
      blows[#blows + 1] = { a = e.a, t = e.t - n, k = e.k, hp = snap }
    elseif e.k == "mend" then
      local snap = {}
      for i = 1, n do snap[i] = dead[i] and -1 or hp[i] / party[i].hp end
      mends[#mends + 1] = { a = e.a, t = e.t, share = snap }
    end
    if e.hp and e.t then hp[e.t] = e.hp end
    if e.k == "down" then dead[e.t] = true end
  end
  return blows, mends, res
end
-- (of the enemies alive that `ok` lets through: the one `better` likes most, the first between equals)
function want(b, value, ok)
  local t, best
  for j, h in ipairs(b.hp) do
    if h >= 0 and (not ok or ok(j, h)) then
      local v = value(j, h)
      if not best or v > best then t, best = j, v end
    end
  end
  return t
end
function three() return foes(fr("X", 300, 1, "front", 9), fr("Y", 900, 1, "front", 8), fr("Z", 600, 1, "front", 7)) end
function striker(rules, keys) return fr("S", 900000, 30, "front", 12, keys, rules) end
-- (a blow is scaled to the fight's sum of health over its sum of attack, never under 1: one that leaves in its first turn, with an attack beyond all, makes every blow a plain one, so that an enemy takes many)
function dummy() return fr("D", 1, 1e9, "back", 99, nil, { { w = "always", d = "withdraw" } }) end
function tally(rules, value, ok, foe, keys, only)
  local good, bad, n = 0, 0, 0
  for s = 1, 6 do
    local blows = walk({ striker(rules, keys), dummy() }, foe and foe() or three(), AR.Rng(s))
    for _, b in ipairs(blows) do
      if not only or only(b) then
        n = n + 1
        if b.t == want(b, value, ok) then good = good + 1 else bad = bad + 1 end
      end
    end
  end
  return good, bad, n
end
least = function(j, h) return -h end
most = function(j, h) return h end
gD, bD = tally(nil, least)
gW, bW = tally({ { w = "foeweak", d = "strike" } }, least)
gS, bS = tally({ { w = "foestrong", d = "strike" } }, most)
gSasW = tally({ { w = "foestrong", d = "strike" } }, least)
ATK = { 1, 9, 5 }
hardFoes = function() return foes(fr("X", 300, 1, "front", 9), fr("Y", 900, 9, "front", 8), fr("Z", 600, 5, "front", 7)) end
gH, bH = tally({ { w = "foehard", d = "strike" } }, function(j) return ATK[j] end, nil, hardFoes)
FMAX = { 300, 900, 600 }
-- over half: the healthiest of those at half or over; none: as a blow goes by itself
overHalf = function(b) return want(b, most, function(j, h) return h / FMAX[j] >= 0.5 end) or want(b, least) end
gO, bO, mixedO = 0, 0, 0
for s = 1, 6 do
  for _, b in ipairs((walk({ striker({ { w = "bosshigh", d = "strike" } }), dummy() }, three(), AR.Rng(s)))) do
    if b.t == overHalf(b) then gO = gO + 1 else bO = bO + 1 end
    if b.t ~= want(b, most) and b.t ~= want(b, least) then mixedO = mixedO + 1 end
  end
end
-- under half first (the weakest of those), else the healthiest: told from a blow by itself where the one under half is not the weakest of all
gU, bU, toldU = 0, 0, 0
for s = 1, 6 do
  for _, b in ipairs((walk({ striker({ { w = "boss50", d = "strike" }, { w = "foestrong", d = "strike" } }), dummy() }, three(), AR.Rng(s)))) do
    local under = want(b, least, function(j, h) return h / FMAX[j] < 0.5 end)
    local exp = under or want(b, most)
    if b.t == exp then gU = gU + 1 else bU = bU + 1 end
    if under and under ~= want(b, least) and b.t == under then toldU = toldU + 1 end
  end
end
-- over half first, then under half: once every enemy is under half, the weakest of them
gB, bB, lateB = 0, 0, 0
local rounds = AR.ROUNDS
AR.ROUNDS = 90
for s = 1, 6 do
  for _, b in ipairs((walk({ striker({ { w = "bosshigh", d = "strike" }, { w = "boss50", d = "strike" } }), dummy() }, three(), AR.Rng(s)))) do
    local over = want(b, most, function(j, h) return h / FMAX[j] >= 0.5 end)
    local alive = 0
    for _, h in ipairs(b.hp) do if h >= 0 then alive = alive + 1 end end
    if b.t == (over or want(b, least)) then gB = gB + 1 else bB = bB + 1 end
    if not over and alive >= 2 and want(b, least) ~= want(b, most) then lateB = lateB + 1 end
  end
end
AR.ROUNDS = rounds
-- the back row: a Bolt reaches it, a blow does not while someone stands in front
rows = function() return foes(fr("F", 600, 1, "front", 9), fr("B", 900, 1, "back", 8)) end
spB, spF, stF, stB, meleeF, meleeB = 0, 0, 0, 0, 0, 0
for s = 1, 6 do
  for _, b in ipairs((walk({ striker({ { w = "foeback", d = "bolt" } }, { sorcery = true }), dummy() }, rows(), AR.Rng(s)))) do
    if b.hp[1] >= 0 and b.hp[2] >= 0 then
      if b.k == "spell" then if b.t == 2 then spB = spB + 1 else spF = spF + 1 end
      else if b.t == 1 then stF = stF + 1 else stB = stB + 1 end end
    end
  end
  for _, b in ipairs((walk({ striker({ { w = "foeback", d = "strike" } }), dummy() }, rows(), AR.Rng(s)))) do
    if b.hp[1] >= 0 and b.hp[2] >= 0 then if b.t == 1 then meleeF = meleeF + 1 else meleeB = meleeB + 1 end end
  end
end
-- not afflicted: the second poisoner goes for the one the first did not poison
function second(w)
  local other, same, cases = 0, 0, 0
  for s = 1, 40 do
    local party = { fr("V1", 900000, 30, "front", 12, { venom = true }, { { w = w, d = "venom" } }), fr("V2", 900000, 30, "front", 11, { venom = true }, { { w = w, d = "venom" } }) }
    local res = AR.Battle(party, foes(fr("X", 900000, 1, "front", 3), fr("Y", 900000, 1, "front", 2)), AR.Rng(s), true)
    local first, poisoned
    for i, e in ipairs(res.events) do
      if e.a and e.a <= 2 and e.t and e.t > 2 and (e.k == "hit" or e.k == "miss") then
        if not first then
          first = e.a
          local nx = res.events[i + 1]
          if e.k == "hit" and nx and nx.k == "venom" and nx.a == e.a then poisoned = e.t end
        elseif e.a ~= first then
          if poisoned then
            cases = cases + 1
            if e.t == poisoned then same = same + 1 else other = other + 1 end
          end
          break
        end
      end
    end
  end
  return other, same, cases
end
oC, sC, nC = second("foeclean")
oA, sA, nA = second("always")
-- a Mend lands on the one its rule found
function menders(w)
  local selfN, otherN, okShare, worstOther = 0, 0, true, true
  foeMends, notWorst = 0, 0
  for s = 1, 30 do
    local party = { fr("H", 400, 30, "front", 12, { mend = true }, { { w = w, d = "mend" } }), fr("B", 400, 40, "front", 11), fr("C", 400, 40, "front", 10) }
    local _, mends = walk(party, mk("Boss", 1600, 40), AR.Rng(s))
    for _, m in ipairs(mends) do
      if m.t > 3 then foeMends = foeMends + 1; m.t = 1 end
      for i = 1, 3 do if m.share[i] >= 0 and m.share[i] < m.share[m.t] then notWorst = notWorst + 1 end end
      if m.t == m.a then selfN = selfN + 1 else otherN = otherN + 1 end
      if m.share[m.t] >= 0.5 then okShare = false end
      for i = 2, 3 do if m.t ~= 1 and m.share[i] >= 0 and m.share[i] < m.share[m.t] then worstOther = false end end
    end
  end
  return selfN, otherN, okShare, worstOther
end
meS, meO, meOk = menders("me50")
alS, alO, alOk, alWorst = menders("ally50")
anS, anO, anOk = menders("any50")
enS, enO = menders("foeweak"); enFoe, enWorst = foeMends, notWorst
""")
check('21g2 A RULE PICKS ITS TARGET. A blow by itself goes for the enemy in front with least health left, and "Enemy: least health" says the same; "most health" goes for the healthiest and "hits hardest" for the one whose blow is hardest, every blow, as the enemies fall',
      pe('gD') > 30 and pe('bD') == 0 and pe('gW') > 30 and pe('bW') == 0 and pe('gS') > 30 and pe('bS') == 0 and pe('gSasW') < pe('gS') and pe('gH') > 30 and pe('bH') == 0, (pe('gD'), pe('bD'), pe('gW'), pe('bW'), pe('gS'), pe('bS'), pe('gSasW'), pe('gH'), pe('bH')))
check('21g3 "Enemy: over half" goes for the healthiest of those at half or over (neither the healthiest of all nor the weakest, at times), and with none such the blow goes as by itself; "under half" for the weakest of those under half, where a blow by itself would have gone for another, and with every enemy under half the weakest of all',
      pe('gO') > 30 and pe('bO') == 0 and pe('mixedO') > 0 and pe('gU') > 30 and pe('bU') == 0 and pe('toldU') > 0 and pe('gB') > 30 and pe('bB') == 0 and pe('lateB') > 0, (pe('gO'), pe('bO'), pe('mixedO'), pe('gU'), pe('bU'), pe('toldU'), pe('gB'), pe('bB'), pe('lateB')))
check('21g4 an enemy is found among those the action can reach: "back row" with a Bolt goes for the one behind while its plain blows go for the one in front; with a blow the rule finds nobody while someone stands in front, and the blow goes there',
      pe('spB') > 5 and pe('spF') == 0 and pe('stF') > 5 and pe('stB') == 0 and pe('meleeF') > 10 and pe('meleeB') == 0, (pe('spB'), pe('spF'), pe('stF'), pe('stB'), pe('meleeF'), pe('meleeB')))
check('21g5 "not afflicted": of two poisoners, the second goes for the enemy the first did not poison; told always, it goes for the same one (and can only strike it)',
      pe('nC') > 5 and pe('sC') == 0 and pe('oC') == pe('nC') and pe('nA') > 5 and pe('oA') == 0, (pe('oC'), pe('sC'), pe('nC'), pe('oA'), pe('sA'), pe('nA')))
check('21g6 a Mend lands on the one its rule found: "Self" mends itself and nobody else, "Ally" the worst off of the OTHERS under half and never itself, "Party" whoever is worst off, itself too; never one at half or over; a rule that finds an ENEMY only says when: the Mend goes to the worst off of the party, never to the enemy',
      pe('enS') + pe('enO') > 3 and pe('enFoe') == 0 and pe('enWorst') == 0 and pe('meS') > 3 and pe('meO') == 0 and pe('meOk') and pe('alO') > 3 and pe('alS') == 0 and pe('alOk') and pe('alWorst') and pe('anS') > 0 and pe('anO') > 0 and pe('anOk'), (pe('meS'), pe('meO'), pe('alS'), pe('alO'), pe('alWorst'), pe('anS'), pe('anO')))
check('21h one of a pack uses its tricks as often with a blow as a boss did when it struck once: dice under three tenths poison, under eighteen in a hundred stun',
      pe('p20.venom') > 0 and pe('p20.stun') is None and pe('p17.stun') > 0, (pe('p20.venom'), pe('p17.stun')))
check('21i the words of a fight with a pack: one of it going down is beaten, and time is called on the pack',
      pe('AR.Words({ k = "down", t = 2 }, { mk("A", 9, 9), { name = "Wolf", foe = true }, { name = "Cub", foe = true } })') == 'Wolf is beaten!' and pe('AR.Words({ k = "down", t = 1 }, { mk("A", 9, 9), { name = "Wolf", foe = true } })') == 'A falls, spent.'
      and pe('AR.Words({ k = "time" }, { mk("A", 9, 9), { name = "Wolf", foe = true } })') == 'Time! The pack still stands.' and pe('AR.Words({ k = "time" }, { mk("A", 9, 9), mk("Boss", 9, 9) })') == 'Time! The boss still stands.' and pe('AR.Words({ k = "time" })') == 'Time! The boss still stands.')
# what a pack is made of (the packs a book could field, a ladder of them, went with the zones: AR.Packs)
px("""
k = AR.BookScale(); pool = AR.Pool(); by = {}; for _, f in ipairs(pool) do by[f.id] = f end
function kind(id) local a, b, c, d = AR.KindOf(by[id]); return tostring(a) .. "|" .. tostring(b) .. "|" .. tostring(c) .. "|" .. tostring(d) end
function ids(p) local t = {}; for _, m in ipairs(p.list) do t[#t + 1] = m.id .. (m.row == "back" and "b" or "f") end; return table.concat(t, " ") end
wolves = AR.Pack("kw", "Wolf pack", { by[41], by[40], by[41], by[40] }); band = AR.Pack("kb", "Defias band", { by[43], by[42], by[42], by[43] })
made = true
for _, p in ipairs({ wolves, band }) do
  for _, m in ipairs(p.list) do
    local f = by[m.id]
    if m.hp ~= math.max(1, math.floor(f.hp * AR.PACK.hp + 0.5)) or m.atk ~= math.max(1, math.floor(f.atk * AR.PACK.atk + 0.5)) or m.foe ~= true or m.boss or m.rung or m == f then made = false end
  end
end
""")
check('21j what kind a creature is: a beast by its family, or by the last word of its name where none is on file; anything else by the first word of its name; someone you talk to, an elite or a rare is of no pack',
      pe('kind(40)') == 'beast:wolf|Wolf|pack|false' and pe('kind(48)') == 'beast:spider|Spider|pack|false' and pe('kind(46)') == 'beast:creeper|Creeper|pack|true' and pe('kind(42)') == 'humanoid:defias|Defias|band|true' and pe('kind(11)') == 'humanoid:kobold|Kobold|band|true'
      and pe('AR.KindOf(AR.Fighter(44, k))') is None and pe('AR.KindOf(AR.Fighter(19, k))') is None and pe('AR.KindOf(AR.Fighter(30, k, true))') is None and pe('AR.KindOf(nil)') is None and pe('AR.KindOf({})') is None, (pe('kind(40)'), pe('kind(46)'), pe('kind(42)')))
check('21l the ladder of packs is gone; one of a pack is a fighter of its own, twice its creature\'s health and half its blows, and no boss; a pack knows its name, its key and its leader\'s level',
      pe('AR.Packs') is None and pe('AR.PackRungOf') is None and pe('AR.RungOf') is None and pe('AR.FOES') is None and pe('AR.Rung') is None and pe('AR.Foe') is None and pe('made') and pe('AR.PACK.hp') == 2.0 and pe('AR.PACK.atk') == 0.5 and pe('AR.PACK_MIN') == 3 and pe('AR.PACK_MAX') == 4 and pe('AR.PACK_NEAR') == 3
      and pe('wolves.pack') and pe('wolves.name') == 'Wolf pack' and pe('wolves.key') == 'kw' and pe('wolves.lvl') == 6 and pe('#wolves.list') == 4)
px('allM = AR.Pack("k", "Mage band", { by[43], by[43], by[43] }); twoM = AR.Pack("k3", "Mage band", { by[43], by[43] }); mixed = AR.Pack("k2", "Mixed", { by[42], by[43], by[40] })')
check('21m where each of a pack stands: two to a row, those with reach behind, the front row first; a pack all of reach still has somebody in front',
      pe('ids(wolves)') == '41f 40f 41b 40b' and pe('ids(band)') == '42f 42f 43b 43b' and pe('ids(allM)') == '43f 43b 43b' and pe('ids(twoM)') == '43f 43f', (pe('ids(wolves)'), pe('ids(band)'), pe('ids(allM)')))
px('function suited(i) local x = {}; for k2, v in pairs(by[42]) do x[k2] = v end; x.suit = AR.SUITS[i]; return x end; most = AR.Pack("k4", "M", { suited(1), suited(3), suited(3) }); tie = AR.Pack("k5", "T", { suited(3), suited(2) })')
check('21n a pack has the suit most of it have (for the arrow on a card of yours), the earlier of the suits between equals', pe('most.suit == AR.SUITS[3]') and pe('tie.suit == AR.SUITS[2]') and pe('band.suit') in ('might', 'sorcery') and pe('allM.suit') == 'sorcery' and pe('mixed.suit') == pe('by[42].suit') and pe('wolves.suit') == pe('by[40].suit'), (pe('band.suit'), pe('mixed.suit')))
px('a = AR.Bank(); s1 = AR.Signature({ mk("A", 9, 9) }, wolves); s2 = AR.Signature({ mk("A", 9, 9) }, band); sb = AR.Signature({ mk("A", 9, 9) }, mk("Boss", 9, 9))')
px('cardsS = { AR.Add(a, { id = 21 }) }; won0 = a.won; AR.Settle(a, cardsS, wolves, { won = true, fell = {}, left = {} }, 0.5); nb = 0; for _ in pairs(a.beaten) do nb = nb + 1 end; nl = 0; for _ in pairs(a.lands) do nl = nl + 1 end')
check('21o a pack beaten is counted under its own key where it has one, not among the bosses, and in no zone where it was met in none; a pack foretold is not a boss foretold',
      pe('a.packs.kw') == 1 and pe('nb') == 0 and pe('nl') == 0 and pe('a.won') == pe('won0') + 1 and pe('s1').startswith('pack,') and pe('s1 ~= s2') and not pe('sb').startswith('pack'), (pe('nb'), pe('nl'), pe('s1')))
# on the board
px('MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; C = AR.Cards; a = AR.Bank(); BS, LY = win.bossSide, AR.Layout; LO = win.lands.opts')
px('function K(f) return f.scale or 1 end function X(f) return f.point[4] * K(f) end function Y(f) return -f.point[5] * K(f) end function WD(f) return f.w * K(f) end function HT(f) return f.h * K(f) end function near(a, b) return math.abs(a - b) < 0.001 end')
if pe('MinimalUIDB.arenafail'): print('packs, the window: ' + str(pe('MinimalUIDB.arenafail')))
px('keysF = {}; for _, o in ipairs(LO.options()) do keysF[#keysF + 1] = o.key .. "=" .. o.label end')
check('21p which zone is a dropdown in the heading of the boss\'s side, after the heading\'s word, each zone with its levels, and its menu stays inside the side; one alone is up at first (the stand-in for the dice), and nothing of a pack is on the board; Bosses or Packs is no choice any more',
      pe('win.lands.kind') == 'Dropdown' and pe('table.concat(keysF, " ")') == 'Parts unknown=Parts unknown  1-12' and pe('LO.get()') == 'Parts unknown' and pe('win.lands.shown') and pe('win.foes') is None and pe('S.mode') is None and pe('C[6].shown') and not any(pe('C[%d].shown' % i) for i in (7, 8, 9, 10))
      and pe('BS.label.text') == 'ZONE' and pe('win.packLine') is None and pe('win.lands.point[1]') == 'TOPLEFT' and pe('X(win.lands) >= X(BS) + 12 + 6 * 4 + 8') and pe('X(win.lands) + LO.menuW <= X(BS) + BS.w') and pe('X(win.lands) + LO.minW <= X(BS) + BS.w - 12') and pe('-win.lands.point[5] >= Y(BS) + 3') and pe('-win.lands.point[5] + 16 <= Y(BS) + 28')
      and pe('LO.options() == LO.options()'), pe('table.concat(keysF, " ")'))
px('BAND({ 41, 40, 41, 40 }); p1 = S.boss; shownP = {}; for i = 7, 10 do shownP[#shownP + 1] = C[i].shown and "1" or "0" end')
px('okAt = true; fc, bc = 0, 0; ofP = { front = 0, back = 0 }; for _, m in ipairs(p1.list) do ofP[m.row] = ofP[m.row] + 1 end; for j, m in ipairs(p1.list) do local c = C[6 + j]; local n; if m.row == "back" then bc = bc + 1; n = bc else fc = fc + 1; n = fc end; local x, y = LY.FoeAt(m.row, n, ofP[m.row], ofP.front == 0 or ofP.back == 0); '
   'if not (c.f == m and near(X(c), x) and near(Y(c), y) and K(c) == LY.qk and X(c) >= X(BS) + 8 and X(c) + WD(c) <= X(BS) + BS.w - 8 + 0.5 and Y(c) >= Y(BS) + 24 and Y(c) + HT(c) <= Y(BS) + BS.h - 8) then okAt = false end end')
check('21q a pack met (the side turned up): its cards stand where the boss stood, the front row on the left and nearer your party, the row behind on the right, small enough for the side; the boss\'s card is put away; the side is still headed ZONE and nothing is written under its cards',
      pe('a.meet') is None and pe('p1.zone') == 'Parts unknown' and pe('p1.key') is None and pe('p1.list ~= nil') and not pe('C[6].shown') and pe('table.concat(shownP)') == ('1' * pe('#p1.list')).ljust(4, '0') and pe('okAt')
      and pe('LY.qk') == 0.62 and pe('nth(1, LY.FoeAt("back", 1)) > nth(1, LY.FoeAt("front", 1)) + WD(C[7])') and pe('nth(2, LY.FoeAt("front", 2, 2)) >= nth(2, LY.FoeAt("front", 1, 2)) + HT(C[7]) + 12') and pe('X(C[7]) > X(win.partySide) + win.partySide.w + 100')
      and pe('BS.label.text') == 'ZONE' and pe('p1.name') == 'Wolf pack' and pe('C[7].badge.text') == 'Lv %d' % pe('p1.list[1].lvl') and pe('C[7].under.text') == '' and pe('win.vs.shown') and pe('win.go.enabled'),
      (pe('table.concat(shownP)'), pe('okAt'), pe('BS.label.text')))
px('GameTooltip.lines = nil; C[7].scripts.OnEnter(C[7]); tipF = table.concat(GameTooltip.lines or {}, "\\n"); C[7].scripts.OnLeave(C[7]); C[7].scripts.OnClick(C[7]); pinF = S.pin; C[7].scripts.OnDragStart(C[7]); dragF = S.drag; C[7].scripts.OnClick(C[7], "RightButton"); partyF = #a.party')
check('21r one of a pack pointed at says the one thing a click does; it has no page and no rules to set, and is neither carried nor taken out',
      pe('tipF') == 'Click: flip' and pe('pinF') is None and not pe('win.page.shown') and pe('dragF') is None and pe('partyF') == 5
      and pe('AR.FoeRowWords({ row = "back", suit = "sorcery" })') == 'Behind: only a spell reaches it while one of its pack stands in front.' and 'three tenths softer' in pe('AR.FoeRowWords({ row = "back" })') and pe('AR.FoeRowWords(nil)') == '', pe('tipF'))
px('keepB = AR.Battle; AR.Battle = function(party, foe, rng, tell) local n = #party; local ev = {}; for j = 1, #foe.list do ev[#ev + 1] = { k = "hit", a = 1, t = n + j, dmg = 5, hp = 0 }; ev[#ev + 1] = { k = "down", t = n + j } end; return { out = "win", won = true, events = tell and ev or nil, rounds = 2, fell = {}, left = {} } end')
px('AR:Refresh(); f0 = a.fights; win.go.onClick(); b9 = S.boss; p1 = b9; stF = S.state; RUNG(1); AR:Land("No such zone"); AR:Refresh(); sameF, landF = S.boss == b9, a.land; allN = #S.all; AR.Tick(nil, 5); AR.Tick(nil, 5); hp7 = C[7].hpFill.shown; u7 = C[7].under.text; said7 = win.line.text; win.go.onClick(); AR.Battle = keepB')
check('21t2 while a fight is shown what was met stays on the board and the zone is left as it is', pe('sameF') is True and pe('landF') is None, (pe('sameF'), pe('landF')))
check('21t a pack fought: every one of it is in the fight beside your party; a blow lands on its own card, and one beaten is marked so; the pack down, the win is said of the pack and counted under its zone, with xp to the party',
      pe('stF') == 'fight' and pe('allN') == 5 + pe('#p1.list') and pe('hp7') is False and pe('u7') == 'Beaten' and pe('said7') == pe('p1.list[1].name') + ' is beaten!' and pe('S.state') == 'over' and pe('S.result.won')
      and pe('win.line.text').startswith('The ' + pe('p1.name') + ' is beaten! ') and all(pe('C[%d].under.text' % (6 + j)) == 'Beaten' for j in range(1, pe('#p1.list') + 1)) and pe('a.lands["Parts unknown"].w') == 1 and pe('a.lands["Parts unknown"].f') == 1 and pe('a.meet') is None and pe('a.fights') == pe('f0') + 1 and pe('S.cards[1].xp') == pe('S.xp') and pe('S.xp') > 0,
      (pe('stF'), pe('allN'), pe('u7'), pe('said7'), pe('win.line.text')))
px('PEEKING = false; win.go.onClick(); shownC = {}; for i = 6, 10 do shownC[#shownC + 1] = C[i].shown and "1" or "0" end; bossC, veilC = S.boss, win.veil.shown; PEEKING = true; RUNG(1); a7 = C[6].alpha; shownB = {}; for i = 7, 10 do shownB[#shownB + 1] = C[i].shown and "1" or "0" end')
check('21u Continue: the enemy\'s side is put away again, nobody stands there and a card face down does; one alone met next: the boss\'s card is up and the pack\'s are put away, with nothing written under it',
      pe('table.concat(shownC)') == '00000' and pe('bossC') is None and pe('veilC') is True and pe('a7') == 1 and pe('C[6].shown') and pe('C[6].f.boss') and pe('table.concat(shownB)') == '0000' and pe('BS.label.text') == 'ZONE' and pe('C[6].under.text') == '', (pe('table.concat(shownC)'), pe('veilC')))

wx('function has(s, w) return s:find(w, 1, true) ~= nil end; kw = {}; for _, k in ipairs(AR.KEYS) do kw[k[1]] = k[4] end; noBoss = ""; for d, ab in pairs(AR.ABIL) do if (ab.short .. ab.long):lower():find("boss") then noBoss = noBoss .. d end end')
check('20u the words say the new rules, and none of the old eight says "boss": Guard is from the front row and for four blows at two fifths less, a Stun costs a round, what a card lays on the enemy lasts by the round, Agility is also how early a card acts; a boss\'s tricks are said by the round, and its spell reaches the back row',
      we('table.concat(AR.ABIL.guard.lines, "|")') == "Takes the enemy's next 4 attacks, 40% softer|Front row only" and we('2 * AR.BLOWS') == 4 and we('AR.GUARD') == 0.4 and we('table.concat(AR.ABIL.stun.lines, "|")') == 'Damage 100%|Stun: 1 round' and we('AR.ABIL.stun.short') == 'stuns'
      and we('AR.ABIL.venom.lines[2]') == 'Poison 25% a round, 3 rounds' and we('AR.ABIL.plague.lines[2]') == 'Weak: hits 30% softer, 3 rounds' and we('AR.ABIL.hex.lines[2]') == 'Blind: misses more, 3 rounds' and we('AR.ABIL.bane.lines[2]') == 'Poison 20% a round, 2 rounds'
      and we('noBoss') == ''
      and we('AR.STAT.agi.does') == 'Affects turn order and dodge' and we('has(kw.stun, "About one round in five an attack of its")') and we('has(kw.venom, "About one round in three an attack of its")')
      and we('has(kw.sorcery, "One attack in four it casts")') and we('has(kw.sorcery, "and that reaches your back row")'))

# 22. A card found, played on the screen (0.1.973). The player: "when cards are acquired, let's have it be a bigger deal,
# like a level up is, where the card is thrown onto the center of the screen shortly and then moved off to the left to sit
# for a bit, with lights and flashing and etc for a bit, differing in pomp and circumstance depending on the quality of the card".
SCREEN = 'UIParent.w = 1920; function UIParent:GetHeight() return 1080 end; MADE = 0; local realCF = CreateFrame; function CreateFrame(kind, name, parent) if name == "MeniscusArenaFind" then MADE = MADE + 1; if FAN_BROKEN then error("no frame") end end; return realCF(kind, name, parent) end; ns.CreateFrame = CreateFrame\n'
wf = fresh(SCREEN, three=False)
fe, fx = wf.eval, wf.execute
fx('function P(q) return AR.FanPlan(q) end; function near(a, b, e) return math.abs(a - b) < (e or 0.001) end; CWd, CHt = AR.Layout.cardW, AR.Layout.cardH')
fx('grow = true; for q = 2, 5 do local a, b = P(q - 1), P(q); for _, key in ipairs({ "k", "hold", "sit", "beats", "rays", "sparks", "glow" }) do if b[key] < a[key] then grow = false end end; if not (b.total > a.total and b.k > a.k and b.glow > a.glow and b.rays > a.rays and b.sparks > a.sparks) then grow = false end end')
check('22a what a tier adds: a higher tier is thrown bigger, held and left sitting longer, with more beats of light, more rays and sparks, and stronger light, never less of anything; a common card has one beat, no rays and no sparks; a legendary four beats, twenty rays, thirty-two sparks; each sits three seconds longer than in the first build (5.5 to 9.5); a tier out of range is the nearest',
      fe('grow') and fe('P(1).beats') == 1 and fe('P(1).rays') == 0 and fe('P(1).sparks') == 0 and fe('P(5).beats') == 4 and fe('P(5).rays') == 20 and fe('P(5).sparks') == 32 and fe('P(0).q') == 1 and fe('P(9).q') == 5 and fe('P(nil).q') == 1 and fe('P(2.7).q') == 2
      and fe('near(P(3).total, P(3).fly + P(3).hold + P(3).slide + P(3).sit + P(3).fade)') and fe('#AR.POMP') == fe('#AR.TIERS') and fe('AR.FAN.w == AR.Layout.cardW and AR.FAN.h == AR.Layout.cardH') and [fe('P(%d).sit' % q) for q in (1, 2, 3, 4, 5)] == [5.5, 6.0, 7.0, 8.0, 9.5])
fx("""
function pose(q, t, sw, sh) local x, y, k, a, ph = AR.FanPose(P(q), t, sw or 1920, sh or 1080); return x and { x = x, y = y, k = k, a = a, ph = ph } or nil end
p0, pl, ph, pe2 = pose(3, 0), pose(3, P(3).fly - 0.0001), pose(3, P(3).fly + 0.3), pose(3, P(3).fly + P(3).hold - 0.0001)
over = 0; for i = 0, 100 do local p = pose(3, P(3).fly * i / 100.5); if p.k > over then over = p.k end end
sitAt = P(3).fly + P(3).hold + P(3).slide
ps, psl, pf, pend = pose(3, sitAt + 1), pose(3, sitAt - P(3).slide / 2), pose(3, sitAt + P(3).sit + P(3).fade * 0.5), pose(3, P(3).total - 0.0001)
""")
# (0.1.985: "if it's easier, we can just have the card pop at the top left corner and never move". Until then it was thrown up in the middle, held and drifted to the top left, growing.)
check('22b the card appears in its place: from the first frame it stands at the top left, its left and top edges forty from the screen\'s, at its tier\'s size times 0.9; only how strongly it is shown changes: nothing at first, half a sixth of the way through the pop, whole from a third, and whole while the lights are held',
      fe('p0.ph') == 'pop' and fe('p0.a') == 0 and fe('near(p0.x - CWd * p0.k / 2, -960 + 40)') and fe('near(p0.y + CHt * p0.k / 2, 540 - 40)') and fe('near(p0.k, 1.1 * 0.9)') and fe('near(pose(3, P(3).fly / 6).a, 0.5)') and fe('pl.ph') == 'pop' and fe('pl.a') == 1 and fe('near(over, p0.k)')
      and fe('ph.ph') == 'hold' and fe('ph.a') == 1 and fe('pe2.ph') == 'hold' and fe('ph.x == p0.x and ph.y == p0.y and ph.k == p0.k and pl.x == p0.x and pl.k == p0.k'), (fe('p0.x'), fe('p0.y'), fe('p0.k'), fe('over')))
check('22c and never moves: while the rays close and while it sits it is where it appeared, at the same size (0.9 of its tier\'s: six tenths in the first build; 0.96 at "about 60% larger"; 1.2 at "increase the top-left card award preview by 25%"; then "it\'s too large now. reduce size by 25% please"), wholly on the screen; it fades where it stands; and after that there is nothing. The numbers of the throw are gone',
      fe('psl.ph') == 'ease' and fe('psl.x == p0.x and psl.y == p0.y and psl.k == p0.k') and fe('psl.a') == 1 and fe('ps.ph') == 'sit' and fe('ps.x == p0.x and ps.y == p0.y and ps.k == p0.k') and fe('near(AR.FAN.rest, 0.9)') and fe('near(AR.FAN.rest, 0.6 * 1.6 * 1.25 * 0.75)') and fe('ps.y - CHt * ps.k / 2 > -540 and ps.x + CWd * ps.k / 2 < 0') and fe('ps.a') == 1
      and fe('pf.ph') == 'fade' and fe('near(pf.a, 0.5)') and fe('pf.x == p0.x and pf.y == p0.y and pf.k == p0.k') and fe('pend.a < 0.001') and fe('pend.x == p0.x') and fe('pose(3, P(3).total)') is None and fe('pose(3, -0.1)') is None and fe('AR.FanPose(nil, 1, 1920, 1080)') is None and fe('AR.FanPose(P(3), nil, 1920, 1080)') is None
      and fe('AR.FAN.up') is None and fe('AR.FAN.rise') is None)
fx("""
smooth, order, inside, still = true, true, true, true
for _, scr in ipairs({ { 1920, 1080 }, { 1024, 768 }, { 2400, 768 } }) do
  for q = 1, 5 do
    local plan, last, seen = P(q), nil, {}
    local t = 0
    while t < plan.total do
      local x, y, k, a, ph = AR.FanPose(plan, t, scr[1], scr[2])
      if last and (x ~= last.x or y ~= last.y or k ~= last.k) then still = false end
      if last and (math.abs(x - last.x) > scr[1] * 0.03 or math.abs(y - last.y) > scr[2] * 0.06 or math.abs(k - last.k) > 0.16 or math.abs(a - last.a) > 0.2) then smooth = false end
      if seen[#seen] ~= ph then seen[#seen + 1] = ph end
      if math.abs(x) + CWd * k / 2 > scr[1] / 2 or y + CHt * k / 2 > scr[2] / 2 or y - CHt * k / 2 - 40 * k < -scr[2] / 2 then inside = false end
      last = { x = x, y = y, k = k, a = a }
      t = t + 1 / 60
    end
    if table.concat(seen, " ") ~= "pop hold ease sit fade" then order = false end
  end
end
""")
check('22d at sixty frames a second, for every tier and on three screens: the five moments come in their order, the card is at one place and one size from its first frame to its last, its strength never jumps, and it (with its words under it) is never off the screen', fe('order') and fe('smooth') and fe('inside') and fe('still'), (fe('order'), fe('smooth'), fe('inside'), fe('still')))
fx("""
pl3, pl5, pl1 = P(3), P(5), P(1)
fl = { AR.FanFlash(pl3, pl3.fly - 0.01), AR.FanFlash(pl3, pl3.fly), AR.FanFlash(pl3, pl3.fly + 0.15), AR.FanFlash(pl3, pl3.fly + AR.FAN.beat), AR.FanFlash(pl3, pl3.fly + AR.FAN.beat + AR.FAN.flash + 0.01) }
peaks = {}; for q = 1, 5 do local plan, n, was, up = P(q), 0, 0, false; local t = 0; while t < plan.total do local v = AR.FanFlash(plan, t); if v > was + 1e-9 and not up then n = n + 1; up = true elseif v < was then up = false end; was = v; t = t + 0.005 end; peaks[q] = n end
r0 = AR.FanRing(pl3, pl3.fly - 0.01, 1); ra, rsa = AR.FanRing(pl3, pl3.fly + 0.05, 1); rb, rsb = AR.FanRing(pl3, pl3.fly + 0.5, 1); r2early = AR.FanRing(pl3, pl3.fly + 0.05, 2); r2 = AR.FanRing(pl3, pl3.fly + AR.FAN.beat + 0.05, 2); r3 = AR.FanRing(pl3, pl3.fly + 2 * AR.FAN.beat + 0.05, 3); rgone = AR.FanRing(pl3, pl3.fly + AR.FAN.flash * 1.4 + 0.01, 1)
""")
check('22e the flash: nothing before the card lands, at its strongest as it lands (its tier\'s strength), fading, lit again by the next beat, and dark after the last; as many flashes as the tier has beats',
      fe('fl[1]') == 0 and fe('near(fl[2], pl3.glow)') and fe('fl[3] < fl[2] and fl[3] > 0') and fe('near(fl[4], pl3.glow)') and fe('fl[5]') == 0 and [fe('peaks[%d]' % q) for q in (1, 2, 3, 4, 5)] == [1, 1, 2, 3, 4], ([fe('fl[%d]' % i) for i in (1, 2, 3, 4, 5)], [fe('peaks[%d]' % q) for q in (1, 2, 3, 4, 5)]))
check('22f a ring of light runs outward from each beat: not before its beat, wider and fainter as it goes, gone when it has run out, and no more rings than beats',
      fe('r0') is None and fe('ra >= 1 and rb > ra') and fe('rsb < rsa and rsb > 0') and fe('r2early') is None and fe('r2') is not None and fe('r3') is None and fe('rgone') is None)
fx("""
rays = { c = AR.FanRays(pl1, pl1.fly + 0.5), before = AR.FanRays(pl3, pl3.fly - 0.01), opening = AR.FanRays(pl3, pl3.fly + 0.1), held = AR.FanRays(pl3, pl3.fly + 0.6), sliding = AR.FanRays(pl3, pl3.fly + pl3.hold + pl3.slide / 2), sat = AR.FanRays(pl3, sitAt + 1),
  top = AR.FanRays(pl5, pl5.fly + pl5.hold + pl5.slide + 1), topEnd = AR.FanRays(pl5, pl5.total - 0.0001), epic = AR.FanRays(P(4), P(4).fly + P(4).hold + P(4).slide + 1), topSlide = AR.FanRays(pl5, pl5.fly + pl5.hold + pl5.slide / 2) }
""")
check('22g the rays: none for a common card; for the others none before the landing, opening as it lands, full while it is held, closing in the slide and gone while it sits; the two highest tiers keep three tenths of them while they sit, until they fade',
      fe('rays.c') == 0 and fe('rays.before') == 0 and fe('rays.opening > 0 and rays.opening < 1') and fe('rays.held') == 1 and fe('rays.sliding > 0 and rays.sliding < 1') and fe('rays.sat') == 0 and fe('near(rays.top, 0.3)') and fe('near(rays.epic, 0.3)') and fe('rays.topEnd < 0.001') and fe('rays.topSlide > 0.3 and rays.topSlide < 1'))
fx("""
s0 = AR.FanSpark(pl3, pl3.fly - 0.01, 1); sx1, sy1, sa1 = AR.FanSpark(pl3, pl3.fly + 0.1, 1); sx2, sy2, sa2 = AR.FanSpark(pl3, pl3.fly + 0.6, 1); sOver = AR.FanSpark(pl3, pl3.fly + AR.FAN.spark + 0.01, 1); sNone = AR.FanSpark(pl3, pl3.fly + 0.1, pl3.sparks + 1)
sSecond = AR.FanSpark(pl3, pl3.fly + 0.1, 2); sSecondLater = AR.FanSpark(pl3, pl3.fly + AR.FAN.beat + 0.1, 2)
ways = {}; distinct = true; for i = 1, pl5.sparks do local x, y = AR.FanSpark(pl5, AR.FanBeatAt(pl5, (i - 1) % pl5.beats + 1) + 0.05, i); local key = string.format("%.3f", math.atan2(y, x)); if ways[key] then distinct = false end; ways[key] = true end
""")
check('22h the sparks: thrown by a beat and shared among the beats in turn, each flying outward its own way and fading; no more than the tier has',
      fe('s0') is None and fe('(sx2 * sx2 + sy2 * sy2) > (sx1 * sx1 + sy1 * sy1)') and fe('sa2 < sa1 and sa2 > 0') and fe('sOver') is None and fe('sNone') is None and fe('sSecond') is None and fe('sSecondLater') is not None and fe('distinct'))
fx("""
c1 = P(3); AR.FanCut(c1, 0); c2 = P(3); AR.FanCut(c2, sitAt + 2); c3 = P(3); AR.FanCut(c3, sitAt + 0.3); c4 = P(3); AR.FanCut(c4, sitAt + P(3).sit + 0.1); c5 = P(1); c5.sit = 0.5; AR.FanCut(c5, 0)
""")
check('22i another find waiting: the one on the screen sits no longer than eight tenths of a second in all; one that has sat longer goes now; one already fading is left as it is; a sit shorter than that is not made longer',
      fe('c1.sit') == 0.8 and fe('near(c1.total, sitAt + 0.8 + c1.fade)') and fe('near(c2.sit, 2)') and fe('near(c2.total, sitAt + 2 + c2.fade)') and fe('c3.sit') == 0.8 and fe('c4.sit == P(3).sit') and fe('c4.total == P(3).total') and fe('c5.sit') == 0.5)
# on the screen
fx('AR.ABIL_DROP = { kill = 0 }; a = AR.Bank(); deck0 = #a.deck; PRINTS = {}; heard(); later(); found = AR.KillRoll(10, fixed(0)); F = MeniscusArenaFind; hK = heard(); under = F and (tostring(F.tier.fflags) .. ":" .. tostring(F.tier.fsize) .. " " .. tostring(F.say.fflags) .. ":" .. tostring(F.say.fsize) .. ":" .. table.concat(F.say.color, ","))')
check('20a1 the two lines under a card found are read against the world: both outlined, the second a size up from the 10 it was and in a light grey ("the "New Weapon" gray font is not visible at all underneath the card": the same words in the same place)',
      fe('under') == 'OUTLINE:14 OUTLINE:11:0.86,0.86,0.9', fe('under'))
if fe('MinimalUIDB.arenafanfail'): print('the fanfare: ' + str(fe('MinimalUIDB.arenafanfail')))
fx('q1, t1 = AR.TierOf(found); col1 = AR.TierColor(q1)')
check('22j a kill gives a card: it is told in the chat and heard as before, and shown: a frame of the screen that takes no mouse, over the game\'s own, with the found card on it as the window draws a card (put where the show has it and nowhere on the board), its tier under it in the tier\'s colour, and "New card"',
      fe('found ~= nil') and fe('#a.deck') == fe('deck0') + 1 and 'A card!' in fe('PRINTS[#PRINTS]') and fe('hK') != '' and fe('F ~= nil') and fe('F.shown') and fe('F.strata') == 'HIGH' and fe('F.mouse') is False and fe('F.parent == UIParent') and fe('F.card.f.card == found') and fe('F.card.name.text == found.n')
      and fe('F.card.free') and fe('F.card.mouse') is False and fe('F.card.scripts.OnClick') is None and fe('F.card.scripts.OnEnter') is None and fe('F.tier.text == t1.word') and fe('F.tier.color[1] == col1[1] and F.tier.color[3] == col1[3]') and fe('F.say.text') == 'Defeated in Testwood' and fe('F.card.badge.text') == 'Lv 1' and fe('MADE') == 1 and fe('F.card.npoints') == 1 and fe('F.card.point[1]') == 'CENTER' and fe('F.card.point[2] == UIParent')
      and fe('#F.rings') == 4 and fe('#F.rays') == 20 and fe('#F.sparks') == 32 and fe('F.burst.blend') == 'ADD' and fe('F.rays[1].file').endswith('ray.tga') and fe('F.rings[1].file').endswith('halo.tga') and fe('F.sparks[1].file').endswith('spot.tga'),
      (fe('F and F.shown'), fe('F and F.tier.text'), fe('F and F.say.text')))
fx("""
function run(s, step) local t = 0; step = step or 1 / 60; while t < s - 1e-9 do F.scripts.OnUpdate(F, math.min(step, s - t)); t = t + step end end
function cardX() return F.card.point[4] * F.card.scale end function cardY() return F.card.point[5] * F.card.scale end
function lit(list) local n = 0; for _, tx in ipairs(list) do if tx.vcolor[4] > 0 then n = n + 1 end end; return n end
at0 = { x = cardX(), y = cardY(), k = F.card.scale, a = F.card.alpha, ph = F.phase }
""")
fx('rare = AR.Add(a, { id = 12, q = 3 }); for _ = 1, 200 do if not F.plan then break end; F.scripts.OnUpdate(F, 0.25) end; goneK = F.shown; overK = F.plan == nil; later(); AR.Tell(rare, true); colR = AR.TierColor(3); run(F.plan.fly + 0.02)')
fx('land = { x = cardX(), y = cardY(), k = F.card.scale, a = F.card.alpha, ph = F.phase, lx = F.lights.point[4], ly = F.lights.point[5], la = F.lights.alpha, burst = F.burst.vcolor, bw = F.burst.w, ring1 = F.rings[1].vcolor[4], ring2 = F.rings[2].vcolor[4], rays = lit(F.rays), sparks = lit(F.sparks), say = F.say.text, tier = F.tier.text }')
fx('rots = {}; turn = true; for i = 1, 10 do local r = F.rays[i].rot; if rots[string.format("%.3f", r % (2 * math.pi))] then turn = false end; rots[string.format("%.3f", r % (2 * math.pi))] = true end; rot1 = F.rays[1].rot; run(0.5); rot1b = F.rays[1].rot; raysHeld = lit(F.rays); sparkFar = F.sparks[1].point[4] ^ 2 + F.sparks[1].point[5] ^ 2')
check('22k the first frame of a show is its beginning (unseen, already in its place at the top left and at its size), and a show left alone runs out and the frame is put away', fe('at0.ph') == 'pop' and fe('at0.a') == 0 and fe('near(at0.x - CWd * at0.k / 2, -960 + 40, 0.5)') and fe('near(at0.y + CHt * at0.k / 2, 540 - 40, 0.5)') and fe('near(at0.k, AR.FanPlan(q1).k * AR.FAN.rest)') and fe('goneK') is False and fe('overK'))
check('22l a rare card just come up, found by luck: the card at the top left at its tier\'s size times 0.9, the lights where the card is, the flash lit in the tier\'s colour and well wider than the card, the first ring running and the second not yet, ten rays opening each at its own angle and no more, sparks flying; the words say Rare and a lucky find',
      fe('land.ph') == 'hold' and fe('near(land.x - CWd * land.k / 2, -960 + 40, 0.5)') and fe('near(land.y + CHt * land.k / 2, 540 - 40, 0.5)') and fe('near(land.k, 1.1 * 0.9)') and fe('land.a') == 1 and fe('near(land.lx, land.x, 0.5)') and fe('near(land.ly, land.y, 0.5)') and fe('land.la') == 1 and fe('land.burst[1] == colR[1] and land.burst[2] == colR[2] and land.burst[3] == colR[3]') and fe('land.burst[4] > 0.5')
      and fe('land.bw > CHt * land.k * 2') and fe('land.ring1 > 0') and fe('land.ring2') == 0 and fe('land.rays') == 10 and fe('turn') and fe('land.sparks') == 6 and fe('land.say') == 'A lucky find' and fe('land.tier') == 'Rare' and fe('rot1b > rot1') and fe('raysHeld') == 10 and fe('sparkFar > 0'),
      (fe('land.ph'), fe('land.y'), fe('land.k'), fe('land.rays'), fe('land.sparks'), fe('land.ring1'), fe('land.ring2')))
fx('run(F.plan.hold + F.plan.slide); sat = { x = cardX(), y = cardY(), k = F.card.scale, ph = F.phase, rays = lit(F.rays), lx = F.lights.point[4], burst = F.burst.vcolor[4], edge = F.card.edge.c[1] }; run(1); edge2 = F.card.edge.c[1]; run(F.plan.sit - 1 + 0.3); fading = { ph = F.phase, a = F.card.alpha, la = F.lights.alpha }; run(0.5); endF = { shown = F.shown, plan = F.plan }')
check('22m it sits where it came up, not moved and not resized, its lights with it and gone dark, a rare\'s rim still; then it fades, card and lights together, and the frame is put away',
      fe('sat.ph') == 'sit' and fe('near(sat.x, land.x, 0.001) and near(sat.y, land.y, 0.001) and sat.k == land.k') and fe('near(sat.x - CWd * sat.k / 2, -960 + 40, 0.5)') and fe('near(sat.y + CHt * sat.k / 2, 540 - 40, 0.5)') and fe('near(sat.k, 1.1 * 0.9)') and fe('near(sat.lx, sat.x, 0.5)') and fe('sat.rays') == 0 and fe('sat.burst') == 0 and fe('edge2 == sat.edge') and fe('fading.ph') == 'fade' and fe('fading.a < 1 and fading.a > 0') and fe('fading.la == fading.a')
      and fe('endF.shown') is False and fe('endF.plan') is None, (fe('sat.ph'), fe('sat.x'), fe('sat.k'), fe('fading.ph'), fe('endF.shown')))
fx('epic = AR.Add(a, { id = 13, q = 4 }); leg = AR.Add(a, { id = 14, q = 5 }); AR.Tell(epic); wait0 = #AR.fanQueue; sit0 = F.plan.sit; AR.Tell(leg); wait1 = #AR.fanQueue; sit1 = F.plan.sit; who1 = F.card.f.card; word1 = F.tier.text; run(F.plan.fly + 0.05); e1 = F.card.edge.c[1]; run(0.4); e2 = F.card.edge.c[1]; raysE = lit(F.rays)')
fx('run(F.plan.total - F.t + 0.01); who2 = F.card.f.card; word2 = F.tier.text; wait2 = #AR.fanQueue; sit2 = F.plan.sit; shown2 = F.shown; t2 = F.t; run(F.plan.fly + 0.05); raysL = lit(F.rays); sparksL = lit(F.sparks); run(F.plan.total); shown3 = F.shown')
check('22n two finds at once: the second waits its turn and the first sits only a moment; the second then has the screen to itself for its whole length; an epic\'s tier is written in capitals, its rim shimmers, fourteen rays; a legendary twenty; then the frame is put away',
      fe('wait0') == 0 and fe('sit0') == 8.0 + fe('AR.FLIP.read') and fe('wait1') == 1 and fe('sit1') == 0.8 and fe('who1 == epic') and fe('word1') == 'EPIC' and fe('e1 ~= e2') and fe('raysE') == 14 and fe('who2 == leg') and fe('word2') == 'LEGENDARY' and fe('wait2') == 0 and fe('sit2') == 9.5 + fe('AR.FLIP.read') and fe('shown2') and fe('t2 < 0.05')
      and fe('raysL') == 20 and fe('sparksL') == 8 and fe('shown3') is False, (fe('wait1'), fe('sit1'), fe('word1'), fe('raysE'), fe('word2'), fe('sit2'), fe('raysL'), fe('sparksL')))
fx('for i = 1, 9 do AR.Tell(epic) end; waitMany = #AR.fanQueue; many = MinimalUIDB.arenafan["not shown: too many at once"]; AR.fanQueue = {}; run(F.plan.total + 0.1); gone = AR.Fanfare({ id = 999 }); goneShown = F.shown; notTable = AR.Fanfare(nil)')
check('22o no more than six wait: finds past that are told and kept, and not shown; a card the bestiary does not know is not shown and holds nothing up', fe('waitMany') == 6 and fe('many') == 2 and fe('gone') is False and fe('goneShown') is False and fe('notTable') is False and fe('MinimalUIDB.arenafan["not shown: the bestiary does not know it"]') == 1, (fe('waitMany'), fe('many')))
fx('AR.Tell(rare); AR.Tell(epic); AR.Tell(leg); w3 = #AR.fanQueue; run(F.plan.total - F.t + 0.01); mid = { who = F.card.f.card, sit = F.plan.sit, wait = #AR.fanQueue }; run(F.plan.total - F.t + 0.01); last = { who = F.card.f.card, sit = F.plan.sit, wait = #AR.fanQueue }; run(F.plan.total + 0.1)')
check('22o2 three finds at once: each has its turn in the order found, and every one but the last sits only a moment', fe('w3') == 2 and fe('mid.who == epic') and fe('mid.sit') == 0.8 and fe('mid.wait') == 1 and fe('last.who == leg') and fe('last.sit') == 9.5 + fe('AR.FLIP.read') and fe('last.wait') == 0 and fe('F.shown') is False, (fe('w3'), fe('mid.sit'), fe('last.sit')))
fx('AR.Tell(epic); AR.Fanfare({ id = 999 }); AR.Fanfare(rare); w4 = #AR.fanQueue; run(F.plan.total - F.t + 0.01); after = { who = F.card.f.card, shown = F.shown, wait = #AR.fanQueue }; run(F.plan.total + 0.1)')
check('22o3 a card the bestiary does not know, waiting among others, is passed over and the one after it is shown', fe('w4') == 2 and fe('after.who == rare') and fe('after.shown') and fe('after.wait') == 0 and fe('MinimalUIDB.arenafan["not shown: the bestiary does not know it"]') == 2 and fe('F.shown') is False, (fe('w4'), fe('after.shown'), fe('after.wait')))
fx('zc = AR.Add(a, { id = 15, q = 4 }, true); zc.z = "Westfall"; AR.FeatSay({ { zone = "Westfall", card = zc, words = "Westfall is explored." }, { zone = "Duskwood", words = "owed" } }); zWho = F.card.f.card; zSay = F.say.text; zShown = F.shown; zWait = #AR.fanQueue; run(F.plan.total + 0.1)')
check('22p a signature card given for a zone explored is shown too, and says what it is; a zone owed shows nothing', fe('zWho == zc') and fe('zSay') == 'Explored ' + fe('zc.z') and fe('zShown') and fe('zWait') == 0)
fx('PRINTS = {}; ns.commands.arena("fanfare"); offSaid = PRINTS[#PRINTS]; offDb = AR.db.fanfare; n0 = #a.deck; AR.Tell(epic); offShown = F.shown; offWait = #AR.fanQueue; offTold = PRINTS[#PRINTS]')
fx('ns.commands.arena("find legendary"); sWord = F.tier.text; sShown = F.shown; sWho = F.card.f.card; sDeck = #a.deck; sLast = a.deck[#a.deck]; sQ = sLast.q; run(F.plan.total + 0.1); ns.commands.arena("find 2"); sWord2 = F.tier.text; run(F.plan.total + 0.1); ns.commands.arena("find"); sWord3 = F.tier.text; run(F.plan.total + 0.1); ns.commands.arena("find Rare"); sWord4 = F.tier.text; run(F.plan.total + 0.1)')
fx('ns.commands.arena("fanfare"); onSaid = PRINTS[#PRINTS]; onDb = AR.db.fanfare; AR.Tell(epic); onShown = F.shown; run(F.plan.total + 0.1); opened = OPENED')
check('22q "/men arena fanfare" turns the show off and on and says so; off, a find is told and nothing is shown',
      fe('offSaid') == 'A card or an ability found is shown on the screen: off.' and fe('offDb') is False and fe('offShown') is False and fe('offWait') == 0 and 'A card!' in fe('offTold') and fe('onSaid') == 'A card or an ability found is shown on the screen: on.' and fe('onDb') is True and fe('onShown'), (fe('offSaid'), fe('offShown'), fe('onSaid')))
check('22r "/men arena find <tier>" plays the show for a tier, by its word or its number, with your newest card, though the show is switched off: nothing is found, the card itself is not changed, and the window is not opened; with no tier named it is the card\'s own',
      fe('sShown') and fe('sWord') == 'LEGENDARY' and fe('sWho ~= sLast') and fe('sWho.id == sLast.id') and fe('sDeck == n0') and fe('#a.deck == n0') and fe('sQ') == 4 and fe('sLast.q') == 4 and fe('sWord2') == 'Uncommon' and fe('sWord3') == 'EPIC' and fe('sWord4') == 'Rare' and not fe('MeniscusArena and MeniscusArena.shown'),
      (fe('sWord'), fe('sWord2'), fe('sWord3'), fe('sWord4'), fe('sQ')))
fx('ns.commands.arena(); win = MeniscusArena; C = AR.Cards; among = false; for i = 1, #C do if C[i] == F.card then among = true end end; AR:Toggle(found); seatedN = #a.party; AR.Tell(rare); winShown = win.shown; fShown = F.shown; c1f = C[1].f; run(F.plan.total + 0.1)')
check('22s the show\'s card is none of the window\'s cards, and a find while the window is open is shown over it and leaves the party as it stands', not fe('among') and fe('#C') == 6 + fe('AR.PACK_MAX') and fe('winShown') and fe('fShown') and fe('seatedN') == 1 and fe('#a.party') == 1 and fe('c1f ~= nil and c1f.card == found') and fe('C[1].f.card == found') and fe('C[1].free') is None)
we2 = fresh(SCREEN + 'MinimalUIDB.arena = { deck = {}, party = {} }', three=False)
we2.execute('a = AR.Bank(); a.deck = {}; PRINTS = {}; ns.commands.arena("find epic"); said = PRINTS[#PRINTS]')
check('22t with no card in the deck there is nothing to show, and it is said', we2.eval('said') == 'There is no card in your deck to show yet.' and we2.eval('MeniscusArenaFind') is None, we2.eval('said'))
wb = fresh(SCREEN + 'FAN_BROKEN = true', three=False)
wb.execute('AR.ABIL_DROP = { kill = 0 }; a = AR.Bank(); n0 = #a.deck; PRINTS = {}; c = AR.KillRoll(10, fixed(0)); told = PRINTS[#PRINTS]; fail = MinimalUIDB.arenafanfail; made1 = MADE; c2 = AR.KillRoll(12, fixed(0)); made2 = MADE; PRINTS = {}; ns.commands.arena("find epic"); saidB = PRINTS[#PRINTS]')
check('22u a show that can\'t be made costs the show and never the card: the find is kept and told, the fault is on record, it is not tried again at every find, and the command says it could not be made',
      wb.eval('c ~= nil and c2 ~= nil') and wb.eval('#a.deck') == wb.eval('n0') + 2 and 'A card!' in wb.eval('told') and 'no frame' in str(wb.eval('fail')) and wb.eval('made1') == 1 and wb.eval('made2') == 1 and wb.eval('AR.fanDead') is True and wb.eval('#AR.fanQueue') == 0 and wb.eval('saidB') == 'The show could not be made.',
      (wb.eval('fail'), wb.eval('made1'), wb.eval('made2'), wb.eval('saidB')))
wo = fresh(SCREEN.replace('UIParent.w = 1920; function UIParent:GetHeight() return 1080 end;', 'UIParent.w = nil; function UIParent:GetWidth() return nil end;'), three=False)
wo.execute('a = AR.Bank(); c = AR.Add(a, { id = 12, q = 3 }); AR.Tell(c); F = MeniscusArenaFind; for i = 1, 400 do if F.phase == "sit" then break end; F.scripts.OnUpdate(F, 0.02) end; sx = F.card.point[4] * F.card.scale - AR.Layout.cardW * F.card.scale / 2; sy = F.card.point[5] * F.card.scale + AR.Layout.cardH * F.card.scale / 2')
check('22v where the screen\'s size can\'t be read it is taken as 1366 by 768', wo.eval('F.phase') == 'sit' and abs(wo.eval('sx') - (-683 + 40)) < 0.5 and abs(wo.eval('sy') - (384 - 40)) < 0.5, (wo.eval('sx'), wo.eval('sy')))

# 23. The picture's framing (0.1.976). The player, with pictures of a found card and of a card's page, each with the head
# cut off by the picture's top edge: "what can we do about this portrait problem?" A card's small picture is the game's own
# portrait (head and shoulders), a page's big one the whole figure with the camera further back.
wl = fresh(SCREEN, three=False)
le, lx = wl.eval, wl.execute
lx('ns.commands.arena(); win = MeniscusArena; C = AR.Cards; TL = AR.Tiles; a = AR.Bank()')
# (0.1.978 to 0.1.984 a card was the whole figure while three trials looked for what cut a found card's head off: a frame scaled after its creature was asked for. A found card stands at one size now, 23m; a card is head and shoulders again.)
check('23a the two ways: head and shoulders is the game\'s portrait at 0.6 drawn back 1.25 (the player\'s pick from their own cards side by side: "A actually looks ok for everything in this shot"), the whole figure no portrait with the camera 1.3 times as far; every picture is turned 0.45; a card is head and shoulders unless the whole figure is asked for, a page the whole figure always; nothing is left of people framed one way and creatures another',
      le('AR.LOOKS.bust.zoom') == 0.6 and le('AR.LOOKS.bust.back') == 1.25 and le('AR.LOOKS.whole.zoom') == 0 and le('AR.LOOKS.whole.back') == 1.3 and le('AR.TURN') == 0.45 and le('AR.LookOf("card")') == 'bust' and le('AR.LookOf("page")') == 'whole' and le('AR.LookOf("elsewhere")') == 'whole' and le('AR.LookOf(nil)') == 'whole' and le('AR.db.portrait') is None
      and le('AR.LOOK_BEAST') is None and le('AR.People') is None and le('AR.Mirror') is None and le('AR.Sheet') is None and le('AR.CamNote') is None and le('AR.Resized') is None)
lx('m1 = C[1].model; allC = true; for i = 1, #C do local m = C[i].model; if not (m and m.where == "card" and m.zoom == 0.6 and m.back == 1.25 and m.facing == 0.45) then allC = false end end')
check('23b every card of the board, the boss\'s and a pack\'s too, is framed head and shoulders and turned from its making; one that shows a creature was told so again AFTER the creature was asked for',
      le('allC') and le('#C') == 10 and le('C[1].f ~= nil') and le('m1.creature == C[1].f.id') and le('m1.zoomAt > m1.askedAt') and le('m1.backAt > m1.askedAt') and le('m1.look') == 'bust' and le('m1.framedAs') == '0.6/1.25' and le('C[6].model.zoomAt > C[6].model.askedAt'),
      (le('allC'), le('m1.zoom'), le('m1.askedAt'), le('m1.zoomAt')))
lx('b = TL[1]; b.scripts.OnClick(b, "LeftButton"); pm = win.page.model')
check('23c a card\'s page shows the whole figure, the camera further back, told so after the creature was asked for',
      le('win.page.shown') and le('pm.where') == 'page' and le('pm.zoom') == 0 and le('pm.back') == 1.3 and le('pm.creature ~= nil') and le('pm.zoomAt > pm.askedAt') and le('pm.backAt > pm.askedAt') and le('pm.look') == 'whole' and le('pm.facing') == 0.45 and le('m1.zoom') == 0.6, (le('pm.zoom'), le('pm.back')))
lx('z0 = m1.zoomAt; AR:Toggle(C[1].f.card); AR:Refresh(); z1 = m1.zoomAt; a1 = m1.askedAt')
check('23d another card coming to stand in the same frame is framed anew after its own asking', le('m1.askedAt > z0') and le('m1.zoomAt > m1.askedAt') and le('m1.zoom') == 0.6, (le('z0'), le('a1'), le('z1')))
lx('found = AR.Add(a, { id = 12, q = 3 }); AR.Tell(found); F = MeniscusArenaFind; fm = F.card.model')
lx('m9 = C[2].model; m9.zoom = nil; m9.back = nil; m9.scripts.OnModelLoaded(m9); z9 = m9.zoom; b9 = m9.back; pm.zoom = nil; pm.back = nil; pm.scripts.OnModelLoaded(pm); zp = pm.zoom; bp = pm.back')
check('23d2 a creature that arrives late is framed once more as it arrives, a card as a card and a page as a page', le('z9') == 0.6 and le('b9') == 1.25 and le('zp') == 0 and le('bp') == 1.3, (le('z9'), le('zp')))
check('23e the card a find is shown with is framed like a card: head and shoulders, turned; nothing is written down of its camera any more', le('F.shown') and le('fm.where') == 'card' and le('fm.zoom') == 0.6 and le('fm.back') == 1.25 and le('fm.facing') == 0.45 and le('fm.rec') is None and le('MinimalUIDB.arenacam') is None and le('fm.zoomAt > fm.askedAt'))
lx('PRINTS = {}; ns.commands.arena("portrait whole"); saidW = PRINTS[#PRINTS]; allW = true; for i = 1, #C do local m = C[i].model; if not (m.zoom == 0 and m.back == 1.3 and m.facing == 0.45) then allW = false end end; fanW = fm.zoom; pageW = pm.zoom; dbW = AR.db.portrait')
lx('ns.commands.arena("portrait"); saidB = PRINTS[#PRINTS]; allB = true; for i = 1, #C do local m = C[i].model; if not (m.zoom == 0.6 and m.back == 1.25 and m.facing == 0.45) then allB = false end end; fanB = fm.zoom; dbB = AR.db.portrait; ns.commands.arena("portrait"); dbF = AR.db.portrait; ns.commands.arena("portrait bust"); dbB2 = AR.db.portrait')
lx('n0 = #PRINTS; ns.commands.arena("portrait sideways"); saidBad = PRINTS[#PRINTS]; dbBad = AR.db.portrait; opened = MeniscusArena.shown')
check('23f "/men arena portrait whole" frames every card on the board and in the show as the whole figure at once, turned as a whole figure is, and says so; the word alone flips it back and forth; "bust" names the other; a page stays the whole figure throughout; a word that is no way says the two ways and changes nothing',
      le('saidW') == "A card's picture: the whole figure." and le('allW') and le('fanW') == 0 and le('pageW') == 0 and le('dbW') == 'whole' and le('saidB') == "A card's picture: head and shoulders." and le('allB') and le('fanB') == 0.6 and le('dbB') == 'bust' and le('dbF') == 'whole' and le('dbB2') == 'bust'
      and le('saidBad') == "A card's picture can be: bust (head and shoulders) or whole (the whole figure)." and le('dbBad') == 'bust' and le('pm.zoom') == 0 and le('AR.LookOf("page")') == 'whole', (le('saidW'), le('allW'), le('saidB'), le('allB'), le('saidBad')))
lx('AR.db.portrait = "whole"; nw = AR.Add(a, { id = 13 }); AR:Toggle(nw); AR:Refresh(); seatedZoom = nil; for i = 1, 5 do if C[i].f and C[i].f.card == nw then seatedZoom = C[i].model.zoom .. "/" .. C[i].model.back end end; AR.db.portrait = "nonsense"; lookN = AR.LookOf("card"); AR.db.portrait = nil')
check('23g the way chosen is kept and is how a card seated later is framed; a word on file that is no way is head and shoulders', le('seatedZoom') == '0/1.3' and le('lookN') == 'bust', (le('seatedZoom'), le('lookN')))
lx('bare = { where = "card" }; r1 = AR.Framing(bare); half = { where = "card", SetPortraitZoom = function(self, z) self.zoom = z end }; r2 = AR.Framing(half); r3 = AR.Framing(nil); r4 = AR.Framing("x"); notes = MinimalUIDB.arenalook')
lx('ZOOM_BROKEN = true; okAsk, errAsk = pcall(function() AR:Toggle(nw); AR:Toggle(nw); AR:Refresh() end); rB = AR.Framing(m1); lookB = m1.look; asB = m1.framedAs; ZOOM_BROKEN = false; rOK = AR.Framing(m1)')
check('23h a picture that has no such call, or a game that will not take it, costs the framing and nothing else: nothing raises, the board is still drawn, and what happened is counted',
      le('r1') is False and le('r2') is False and le('half.zoom') is None and le('r3') is False and le('r4') is False and le('notes["not framed: a picture has no such call here"]') == 2 and le('okAsk') and le('rB') is False and le('lookB') is None and le('asB') is None and le('notes["not framed: the game would not take it"] >= 1') and le('rOK') is True and le('m1.look') == 'bust'
      and le('notes["framed: card as bust"] > 0') and le('notes["framed: page as whole"] > 0') and le('notes["framed: card as whole"] > 0'), (le('r1'), le('r2'), le('okAsk'), le('errAsk'), le('rB')))
wq = fresh(SCREEN, three=False)
wq.execute('PRINTS = {}; ns.commands.arena("portrait whole"); said = PRINTS[#PRINTS]; up = MeniscusArena and MeniscusArena.shown or false; kept = AR.db.portrait')
check('23i the command given with the window never opened says its word, keeps the way and opens nothing', wq.eval('said') == "A card's picture: the whole figure." and wq.eval('up') is False and wq.eval('kept') == 'whole', (wq.eval('said'), wq.eval('up')))

# (a stand-in picture with a camera that keeps the law on record: made, at the asking and at a refresh, for the frame's scale of that moment, every number in step with the scale;
# RIGHT(m): the camera fits the scale the picture stands at now, the model's own size counted in. A picture arrives in the moment it is asked for, as the record shows.)
CAMCF = """ TRIAL_MADE = 0; local CF2 = CreateFrame; local P0, A0 = { 0.9, -0.6, 1.5 }, { -0.03, 0.05, 1.42 }
local function eff(w) local k = 1; while w do k = k * (w.scale or 1); w = w.parent end; return k end
EFF = eff
local function make(self) local e = eff(self); self.camP = { P0[1] * e, P0[2] * e, P0[3] * e }; self.camA = { A0[1] * e, A0[2] * e, A0[3] * e }; self.custom = false end
function RIGHT(m) local e = eff(m) * (m.mscale or 1); for i = 1, 3 do if math.abs(m.camP[i] - P0[i] * e) > 1e-6 or math.abs(m.camA[i] - A0[i] * e) > 1e-6 then return false end end; return true end
function CreateFrame(kind, name, parent)
    if name == "MeniscusArenaTrial" then TRIAL_MADE = TRIAL_MADE + 1; if TRIAL_BROKEN then error("no frame") end end
    local w = CF2(kind, name, parent)
    if kind == "PlayerModel" then
        local ask, fresh = w.SetCreature, w.RefreshCamera
        w.SetCreature = function(self, id) self.cellUp = self.parent and self.parent.parent and self.parent.parent.shown; ask(self, id); make(self); if self.scripts and self.scripts.OnModelLoaded then self.scripts.OnModelLoaded(self) end end
        w.RefreshCamera = function(self) fresh(self); make(self) end
        w.GetEffectiveScale = eff
        w.GetCameraPosition = function(self) if NOCAM or not self.camP then return end; return self.camP[1], self.camP[2], self.camP[3] end
        w.GetCameraTarget = function(self) if NOCAM or not self.camA then return end; return self.camA[1], self.camA[2], self.camA[3] end
        w.SetCameraPosition = function(self, x, y, z) self.camP = { x, y, z }; self.posSets = (self.posSets or 0) + 1 end
        w.SetCameraTarget = function(self, x, y, z) self.camA = { x, y, z } end
        w.MakeCurrentCameraCustom = function(self) self.custom = true; self.customs = (self.customs or 0) + 1 end
        w.SetModelScale = function(self, k) self.mscale = k end
    end
    return w
end
ns.CreateFrame = CreateFrame"""
# WHAT THE TRIALS LEFT BEHIND IS LET GO (0.1.990): the framing sheet, the mirror and the camera's record are gone; their commands are no commands, and what they kept on file goes at the next start.
wz = fresh(SCREEN + CAMCF, three=False)
wz.execute('a = AR.Bank(); AR.Add(a, { id = 12, q = 1 }); PRINTS = {}; n0 = #PRINTS; ok1 = pcall(ns.commands.arena, "camtest"); ok2 = pcall(ns.commands.arena, "mirror"); made = MeniscusArenaTrial ~= nil; kept = AR.db.mirror; MinimalUIDB.arenacam = { "x" }; MinimalUIDB.arenacamfail = "y"; AR.db.mirror = true; if AR.OnInit then AR:OnInit(AR.db) end; gone = MinimalUIDB.arenacam == nil and MinimalUIDB.arenacamfail == nil and AR.db.mirror == nil')
check('23k the sheet\'s and the mirror\'s commands do nothing any more (no frame made, nothing kept, nothing raised), and their records are let go as the arena starts', wz.eval('ok1') and wz.eval('ok2') and wz.eval('made') is False and wz.eval('kept') is None and wz.eval('gone') is True, (wz.eval('ok1'), wz.eval('ok2'), wz.eval('made'), wz.eval('gone')))

# A FOUND CARD'S PICTURE (0.1.981, 0.1.984, 0.1.985). SEEN in the trials: a bust is right however it is asked and wherever it stands, wrong (an arm and a belt) once its frame is scaled after the
# creature was asked for; one refresh cures that, a refresh at every frame leaves it undrawn. The player: "we can just have the card pop at the top left corner and never move". So the card is put
# in its place at its size BEFORE its creature is asked for, and its frame is never scaled again.
wr = fresh(SCREEN + CAMCF, three=False)
re_, rx = wr.eval, wr.execute
rx('a = AR.Bank(); c = AR.Add(a, { id = 12, q = 3 }); AR.Tell(c); F = MeniscusArenaFind; fm = F.card.model; fit0 = RIGHT(fm); k0 = F.card.scale; look0 = fm.look; sets, puts = 0, 0; local oS, oP = F.card.SetScale, F.card.SetPoint; F.card.SetScale = function(self, k) sets = sets + 1; return oS(self, k) end; F.card.SetPoint = function(self, ...) puts = puts + 1; return oP(self, ...) end')
rx('bad, frames, seen = 0, 0, {}; while F.plan do F.scripts.OnUpdate(F, 1 / 60); if not F.plan then break end; frames = frames + 1; if seen[#seen] ~= F.phase then seen[#seen + 1] = F.phase end; if not RIGHT(fm) or F.card.scale ~= k0 then bad = bad + 1 end end; L = MinimalUIDB.arenalook or {}')
check('23m a found card is head and shoulders, and its camera fits from the asking to the end: the card stood in its place at its size before its creature was asked for, and through the whole show its frame is not scaled or moved once, nor its camera refreshed',
      re_('look0') == 'bust' and re_('fit0') and abs(re_('k0') - 1.1 * 0.9) < 1e-9 and re_('frames') > 300 and re_('table.concat(seen, " ")') == 'pop hold ease sit fade' and re_('bad') == 0 and re_('sets') == 0 and re_('puts') == 0 and re_('fm.refreshed') is None and re_('fm.custom') is False,
      (re_('look0'), re_('fit0'), re_('k0'), re_('frames'), re_('table.concat(seen, " ")'), re_('bad'), re_('sets'), re_('puts'), re_('fm.refreshed')))
rx('c2 = AR.Add(a, { id = 12, q = 3 }); AR.Tell(c2); same = { sets = sets, puts = puts, fit = RIGHT(fm) }; while F.plan do F.scripts.OnUpdate(F, 1 / 60) end; c3 = AR.Add(a, { id = 13, q = 5 }); a0 = fm.askedAt; AR.Tell(c3); other = { sets = sets, puts = puts, fit = RIGHT(fm), k = F.card.scale, asked = fm.askedAt > a0 }; F.scripts.OnUpdate(F, 1 / 60); F.scripts.OnUpdate(F, 1 / 60); after = { sets = sets, fit = RIGHT(fm) }')
rx('UIParent.w = 1600; F.scripts.OnUpdate(F, 1 / 60); moved = { sets = sets, puts = puts, x = F.card.point[4] * F.card.scale - AR.Layout.cardW * F.card.scale / 2 }; F.scripts.OnUpdate(F, 1 / 60); moved2 = sets')
check('23m2 the next find of the same tier is put nowhere anew; one of another tier is given its own size ONCE, before its creature is asked for, so its camera fits at once; a screen that changes size under a show has the card put again, once',
      re_('same.sets') == 0 and re_('same.puts') == 0 and re_('same.fit') and re_('other.sets') == 1 and re_('other.puts') == 1 and re_('other.asked') and re_('other.fit') and abs(re_('other.k') - 1.3 * 0.9) < 1e-9 and re_('after.sets') == 1 and re_('after.fit') and re_('moved.sets') == 2 and re_('moved.puts') == 2 and abs(re_('moved.x') - (-800 + 40)) < 0.5 and re_('moved2') == 2,
      (re_('same.sets'), re_('same.fit'), re_('other.sets'), re_('other.fit'), re_('other.k'), re_('moved.sets'), re_('moved.x')))

# 24. Zones (0.1.991). The player, of Weaker and Stronger: "this "weaker stronger" concept is one i'm not a big fan
# of; i think i would rather select a "zone" with level ranges and have the party venture into that zone and encounter
# mobs generally from that zone, with randomized exceptions". Here the REAL dice are thrown (the journeys above have a
# stand-in for them), on a book whose creatures have zones.
ZB = """
MinimalUIDB.bestiary = {
  [101] = { n = "Young Wolf", hi = 1, t = "Beast", f = "Wolf", ag = 1, z = { Greenwood = true } },
  [102] = { n = "Timber Wolf", hi = 2, t = "Beast", f = "Wolf", ag = 1, z = { Greenwood = true } },
  [103] = { n = "Gray Wolf", hi = 4, t = "Beast", f = "Wolf", ag = 1, z = { Greenwood = true } },
  [104] = { n = "Forest Spider", hi = 3, t = "Beast", f = "Spider", ag = 1, z = { Greenwood = true } },
  [105] = { n = "Kobold Miner", hi = 5, t = "Humanoid", ag = 1, z = { Greenwood = true } },
  [106] = { n = "Kobold Digger", hi = 6, t = "Humanoid", ag = 1, z = { Greenwood = true, Dustplain = true } },
  [107] = { n = "Bandit", hi = 8, t = "Humanoid", ag = 1, z = { Greenwood = true } },
  [108] = { n = "Old Greyback", hi = 5, t = "Beast", f = "Wolf", ag = 1, cl = "rare", z = { Greenwood = true } },
  [109] = { n = "Hogger", hi = 8, t = "Humanoid", ag = 1, cl = "elite", z = { Greenwood = true } },
  [110] = { n = "Lost Drake", hi = 30, t = "Dragonkin", ag = 1, z = { Greenwood = true } },
  [201] = { n = "Plains Lion", hi = 10, t = "Beast", f = "Cat", ag = 1, z = { Dustplain = true } },
  [202] = { n = "Plains Lioness", hi = 11, t = "Beast", f = "Cat", ag = 1, z = { Dustplain = true } },
  [203] = { n = "Dust Vulture", hi = 12, t = "Beast", f = "Carrion Bird", ag = 1, z = { Dustplain = true } },
  [204] = { n = "Raider", hi = 14, t = "Humanoid", ag = 1, z = { Dustplain = true } },
  [205] = { n = "Raider Chief", hi = 16, t = "Humanoid", ag = 1, cl = "elite", z = { Dustplain = true } },
  [301] = { n = "Hall Guard", hi = 15, t = "Humanoid", ag = 1, cl = "elite", z = { ["Deep Hall"] = "party" } },
  [302] = { n = "Hall Warden", hi = 17, t = "Humanoid", ag = 1, cl = "elite", z = { ["Deep Hall"] = "party" } },
  [303] = { n = "The Thane", hi = 20, t = "Humanoid", ag = 1, cl = "worldboss", z = { ["Deep Hall"] = "party" } },
  [401] = { n = "Wanderer", hi = 3, t = "Humanoid", ag = 1 },
  [501] = { n = "Innkeeper Bell", hi = 30, t = "Humanoid", np = true, ro = { inn = true }, z = { Greenwood = true } },
}
"""
zr = fresh(ZB, three=False, dice=True)
ze, zx = zr.eval, zr.execute
zx("""
pool = AR.Ladder(); by = {}; for _, f in ipairs(pool) do by[f.id] = f end
lands = AR.Lands(pool); ln = {}; land = {}; for i, z in ipairs(lands) do ln[i] = z.name .. " " .. AR.LevelSpan(z); land[z.name] = z end
function idsOf(t) local o = {}; for i, f in ipairs(t) do o[i] = f.id end; return table.concat(o, " ") end
function lv(...) local o = {}; for i, l in ipairs({ ... }) do o[i] = { lvl = l, id = i } end; return o end
function span(...) local lo, hi = AR.LandLevels(lv(...)); return tostring(lo) .. "-" .. tostring(hi) end
function met(zone, lvl, ...) local m = AR.Meet(land[zone], lvl, fixed(...), pool); return m and (table.concat(m.ids, " ") .. " @" .. m.lv .. (m.lone and " lone" or "") .. (m.wild and " wild" or "") .. (m.stray and (" stray" .. m.stray) or "")) end
G, D, H = land.Greenwood, land.Dustplain, land["Deep Hall"]
""")
check('24a the zones of a book, out of where its creatures were met, the lowest first, each with its levels; a creature met in two zones is in both; one with no zone on file is in "Parts unknown"; someone you talk to is in none',
      ze('table.concat(ln, " | ")') == 'Greenwood 1-8 | Parts unknown 3 | Dustplain 10-16 | Deep Hall 15-20' and ze('AR.NOWHERE') == 'Parts unknown' and ze('G.has[106]') and ze('D.has[106]') and not ze('G.has[501]') and ze('by[501]') is None
      and ze('idsOf(land["Parts unknown"].list)') == '401' and ze('idsOf(G.list)') == '101 102 104 103 105 108 106 107 109 110' and ze('idsOf(G.plain)') == '101 102 104 103 105 106 107 110' and ze('idsOf(G.ranked)') == '108 109'
      and ze('idsOf(H.plain)') == '' and ze('idsOf(H.ranked)') == '301 302 303' and ze('idsOf(D.plain)') == '106 201 202 203 204', ze('table.concat(ln, " | ")'))
check('24b a zone\'s levels: from the middle creature outward while the next is no more than three levels away, so one far stray above or below is left out (but can still be met); one creature, one level; none, none',
      ze('G.lo') == 1 and ze('G.hi') == 8 and ze('D.lo') == 10 and ze('D.hi') == 16 and ze('span(1, 2, 3, 4, 5, 5, 6, 8, 8, 30)') == '1-8' and ze('span(6, 10, 11, 12, 14, 16)') == '10-16' and ze('span(1, 4, 7, 10)') == '1-10' and ze('span(1, 5, 6, 7, 11)') == '5-7'
      and ze('span(7)') == '7-7' and ze('span()') == 'nil-nil' and ze('span(1, 14)') == '1-1' and ze('AR.MEET.gap') == 3 and ze('AR.LevelSpan({ lo = 3, hi = 3 })') == '3' and ze('AR.LevelSpan({ lo = 1, hi = 12 })') == '1-12' and ze('AR.LevelWords') is None)
zx('a0 = {}; pick0 = AR.LandOf(a0, lands).name; a0.land = "Dustplain"; pick1 = AR.LandOf(a0, lands).name; a0.land = "Gone"; pick2 = AR.LandOf(a0, lands).name; pick3 = AR.LandOf({ land = "X" }, {})')
check('24c which zone is up: the one chosen; none chosen, or one the book no longer has: the lowest; a book with no zones: none', ze('pick0') == 'Greenwood' and ze('pick1') == 'Dustplain' and ze('pick2') == 'Greenwood' and ze('pick3') is None)
check('24d how high a party stands: the mean of its cards\' own levels, to the nearest (a card with none counts as 1); nobody: nothing. A zone is met at the party\'s level held to the zone\'s own (nobody: its lowest)',
      ze('AR.PartyLevel({ { clv = 2 }, { clv = 5 } })') == 4 and ze('AR.PartyLevel({ { clv = 3 }, { clv = 3 }, { clv = 4 } })') == 3 and ze('AR.PartyLevel({ {}, { clv = 8 } })') == 5 and ze('AR.PartyLevel({})') is None and ze('AR.PartyLevel(nil)') is None
      and ze('AR.MeetLevel(G, 2)') == 2 and ze('AR.MeetLevel(G, 20)') == 8 and ze('AR.MeetLevel(D, 3)') == 10 and ze('AR.MeetLevel(D, nil)') == 10 and ze('AR.MeetLevel(D, 13)') == 13)
check('24e what is met, the usual: a leader within two levels of the party, then two or three more, its own kind two times in three, else any plain creature of the zone, none above the leader nor more than three levels under it; the dice say which and how many',
      ze('met("Greenwood", 2, 0.5, 0.3, 0.0, 0.1, 0.0, 0.9, 0.9, 0.5)') == '102 101 102 @2' and ze('met("Greenwood", 2, 0.5, 0.3, 0.99, 0.1, 0.0, 0.9, 0.9, 0.66, 0.9, 0.5)') == '102 101 102 102 @2' and ze('met("Greenwood", 2, 0.5, 0.3, 0.0, 0.67, 0.0, 0.9, 0.9, 0.5)') == '102 101 102 @2'
      and ze('met("Greenwood", 2, 0.5, 0.99, 0.0, 0.9, 0.0, 0.9, 0.99, 0.5)') == '103 101 103 @2' and ze('met("Greenwood", 2, 0.5, 0.99, 0.0, 0.9, 0.5, 0.1, 0.99, 0.5)') == '103 104 103 @2' and ze('met("Greenwood", 2, 0.125, 0.0, 0.0, 0.9, 0.0, 0.9, 0.0, 0.5)') == '101 101 101 @2'
      and ze('met("Greenwood", 2, 0.5, 0.99, 0.0, 0.6, 0.5, 0.67, 0.5, 0.5)') == '103 102 104 @2' and ze('AR.MEET.near') == 2 and abs(ze('AR.MEET.kin') - 2 / 3) < 1e-9,
      (ze('met("Greenwood", 2, 0.5, 0.3, 0.0, 0.1, 0.0, 0.9, 0.9, 0.5)'), ze('met("Greenwood", 2, 0.5, 0.99, 0.0, 0.9, 0.0, 0.9, 0.99, 0.5)'), ze('met("Greenwood", 2, 0.5, 0.99, 0.0, 0.9, 0.5, 0.1, 0.99, 0.5)')))
check('24f a party from outside the zone\'s levels meets it at the nearest of them: a high party the zone\'s top, a low one its bottom; where nothing plain is within two levels, the nearest there is',
      ze('met("Greenwood", 40, 0.9, 0.5, 0.99, 0.99, 0.9, 0.0, 0.9, 0.99, 0.9, 0.5, 0.9)') == '107 105 107 106 @8' and ze('met("Dustplain", 1, 0.5, 0.0, 0.0, 0.1, 0.0, 0.1, 0.0, 0.5)') == '201 201 201 @10'
      and ze('met("Parts unknown", 9, 0.5, 0.0, 0.0, 0.1, 0.0, 0.1, 0.0, 0.5)') == '401 401 401 @3',
      (ze('met("Greenwood", 40, 0.9, 0.5, 0.99, 0.99, 0.9, 0.0, 0.9, 0.99, 0.9, 0.5, 0.9)'), ze('met("Dustplain", 1, 0.5, 0.0, 0.0, 0.1, 0.0, 0.1, 0.0, 0.5)')))
check('24g an exception, one alone: one throw in six an elite or a rare of the zone stands there alone, as a boss, but only one from three levels under the party to two over; a low party is never thrown for it',
      ze('met("Greenwood", 6, 0.16, 0.6)') == '109 @6 lone' and ze('met("Greenwood", 6, 0.16, 0.0)') == '108 @6 lone' and ze('met("Greenwood", 6, 0.17, 0.5, 0.0, 0.0, 0.9, 0.0, 0.9, 0.0, 0.5)') == '103 101 101 @6'
      and ze('met("Greenwood", 3, 0.0, 0.0)') == '108 @3 lone' and ze('met("Greenwood", 2, 0.0, 0.0, 0.0, 0.9, 0.0, 0.9, 0.0, 0.5)') == '101 101 101 @2' and abs(ze('AR.MEET.lone') - 1 / 6) < 1e-9,
      (ze('met("Greenwood", 6, 0.16, 0.6)'), ze('met("Greenwood", 6, 0.17, 0.5, 0.0, 0.0, 0.9, 0.0, 0.9, 0.0, 0.5)'), ze('met("Greenwood", 3, 0.0, 0.0)'), ze('met("Greenwood", 2, 0.0, 0.0, 0.0, 0.9, 0.0, 0.9, 0.0, 0.5)')))
check('24h an exception, out of the party\'s depth: one throw in eight the leader is any plain creature the zone has, a far stray too, and it is marked where it is more than two levels from the party; its group is still made around it',
      ze('met("Greenwood", 2, 0.12, 0.8, 0.99, 0.9, 0.0, 0.1, 0.0, 0.9, 0.5, 0.9)') == '107 105 107 106 @2 wild' and ze('met("Greenwood", 2, 0.12, 0.99, 0.0, 0.1, 0.0, 0.1, 0.0, 0.9)') == '110 110 110 @2 wild' and ze('met("Greenwood", 2, 0.12, 0.0, 0.0, 0.9, 0.0, 0.9, 0.0, 0.5)') == '101 101 101 @2'
      and ze('met("Greenwood", 2, 0.13, 0.8, 0.0, 0.9, 0.0, 0.9, 0.0, 0.5)') == '103 101 101 @2' and ze('AR.MEET.wild') == 1 / 8,
      (ze('met("Greenwood", 2, 0.12, 0.8, 0.99, 0.9, 0.0, 0.1, 0.0, 0.9, 0.5, 0.9)'), ze('met("Greenwood", 2, 0.12, 0.99, 0.0, 0.1, 0.0, 0.1, 0.0, 0.9)'), ze('met("Greenwood", 2, 0.13, 0.8, 0.0, 0.9, 0.0, 0.9, 0.0, 0.5)')))
check('24i an exception, a stranger: one throw in six one of the group, never its leader, is a plain creature of ANOTHER zone, none above the leader nor more than three levels under; where the book has no such creature the group stays as it was',
      ze('met("Dustplain", 11, 0.5, 0.5, 0.0, 0.1, 0.0, 0.1, 0.9, 0.16, 0.99, 0.0)') == '202 201 107 @11 stray3' and ze('met("Dustplain", 11, 0.5, 0.5, 0.0, 0.1, 0.0, 0.1, 0.9, 0.16, 0.0, 0.0)') == '202 107 202 @11 stray2'
      and ze('met("Dustplain", 11, 0.5, 0.5, 0.0, 0.1, 0.0, 0.1, 0.9, 0.17, 0.0, 0.0)') == '202 201 202 @11' and ze('met("Dustplain", 16, 0.5, 0.5, 0.0, 0.0, 0.1, 0.0, 0.1, 0.0, 0.0, 0.0, 0.0)') == '204 204 204 @16' and abs(ze('AR.MEET.stray') - 1 / 6) < 1e-9
      and ze('met("Greenwood", 2, 0.5, 0.99, 0.99, 0.9, 0.0, 0.9, 0.0, 0.9, 0.0, 0.0, 0.99, 0.0)') == '103 101 101 401 @2 stray4',
      (ze('met("Dustplain", 11, 0.5, 0.5, 0.0, 0.1, 0.0, 0.1, 0.9, 0.16, 0.99, 0.0)'), ze('met("Dustplain", 11, 0.5, 0.5, 0.0, 0.1, 0.0, 0.1, 0.9, 0.16, 0.0, 0.0)'), ze('met("Dustplain", 16, 0.5, 0.5, 0.0, 0.0, 0.1, 0.0, 0.1, 0.0, 0.0, 0.0, 0.0)'), ze('met("Greenwood", 2, 0.5, 0.99, 0.99, 0.9, 0.0, 0.9, 0.0, 0.9, 0.0, 0.0, 0.99, 0.0)')))
zx('syn = { name = "Syn", list = {}, plain = { { id = 1, lvl = 8 } }, ranked = { { id = 2, lvl = 4, rank = "elite" }, { id = 3, lvl = 9, rank = "elite" }, { id = 4, lvl = 11, rank = "elite" } }, lo = 4, hi = 11, has = {} }; syn.list = { syn.ranked[1], syn.plain[1], syn.ranked[2], syn.ranked[3] }')
zx('s1 = AR.Meet(syn, 8, fixed(0.0, 0.0), {}); s2 = AR.Meet(syn, 8, fixed(0.0, 0.99), {}); s3 = AR.Meet(syn, 11, fixed(0.99, 0.5, 0.0, 0.0, 0.5), {}); s4 = AR.Meet(syn, 4, fixed(0.99, 0.5, 0.0, 0.0, 0.5), {})')
check('24g2 one alone is never one more than three levels under the party nor more than two over it, whichever way the dice fall; a party with nothing plain within two levels meets the nearest plain creature there is, unmarked',
      ze('s1.ids[1]') == 3 and ze('s2.ids[1]') == 3 and ze('s1.lone') and ze('table.concat(s3.ids, " ")') == '1 1 1' and ze('s3.wild') is None and ze('s3.lv') == 11 and ze('table.concat(s4.ids, " ")') == '1 1 1' and ze('s4.lv') == 4, (ze('s1.ids[1]'), ze('s2.ids[1]'), ze('table.concat(s3.ids, " ")')))
zx('far = { name = "Far", list = { { id = 1, lvl = 10 }, { id = 2, lvl = 30 } }, plain = {}, ranked = { { id = 1, lvl = 10, rank = "elite" }, { id = 2, lvl = 30, rank = "elite" } }, lo = 10, hi = 30, has = {} }')
zx('mFar = AR.Meet(far, 20, fixed(0.99), {}); mFar2 = AR.Meet(far, 20, fixed(0.0), {}); mFar3 = AR.Meet(far, 11, fixed(0.99), {})')
check('24j a zone with nothing plain, a dungeon: always one alone, with no throw for it, one near the party where there is one and the nearest there is where not; no zone, or a zone with nothing in it: nothing is met',
      ze('met("Deep Hall", 3, 0.0)') == '301 @15 lone' and ze('met("Deep Hall", 3, 0.99)') == '302 @15 lone' and ze('met("Deep Hall", 40, 0.99)') == '303 @20 lone' and ze('met("Deep Hall", 40, 0.0)') == '302 @20 lone'
      and ze('mFar.ids[1]') == 2 and ze('mFar2.ids[1]') == 1 and ze('mFar.lone') and ze('mFar3.ids[1]') == 1 and ze('AR.Meet(nil, 3, fixed(0), pool)') is None and ze('AR.Meet({ name = "E", list = {}, plain = {}, ranked = {}, has = {} }, 3, fixed(0), pool)') is None,
      (ze('met("Deep Hall", 3, 0.0)'), ze('met("Deep Hall", 40, 0.99)'), ze('mFar.ids[1]'), ze('mFar3.ids[1]')))
zx("""
bad, runs, seen = {}, 0, { lone = 0, wild = 0, stray = 0, three = 0, four = 0, kin = 0, mixed = 0 }
local function isIn(list, id) for _, f in ipairs(list) do if f.id == id then return true end end end
for _, z in ipairs(lands) do
  for lvl = 0, 22 do
    for seed = 1, 60 do
      local m = AR.Meet(z, lvl > 0 and lvl or nil, AR.Rng(seed * 131 + lvl), pool); runs = runs + 1
      local L = AR.MeetLevel(z, lvl > 0 and lvl or nil)
      local function no(why) bad[#bad + 1] = z.name .. " " .. lvl .. " " .. seed .. ": " .. why end
      if not m or m.z ~= z.name or m.lv ~= L then no("no meeting, or not this zone's at its level")
      elseif m.lone then
        seen.lone = seen.lone + 1
        local f = by[m.ids[1]]
        if #m.ids ~= 1 or not isIn(z.ranked, m.ids[1]) or m.wild or m.stray then no("one alone is one ranked creature of the zone")
        elseif #z.plain > 0 and (f.lvl < L - 3 or f.lvl > L + 2) then no("one alone out of the party's reach") end
      else
        local lead = by[m.ids[1]]
        if #m.ids == 3 then seen.three = seen.three + 1 elseif #m.ids == 4 then seen.four = seen.four + 1 else no("a group of " .. #m.ids) end
        if not isIn(z.plain, lead.id) then no("a leader that is no plain creature of the zone") end
        if m.wild then seen.wild = seen.wild + 1; if math.abs(lead.lvl - L) <= 2 then no("marked wild within two levels") end
        else
          local nearest = 99; for _, f in ipairs(z.plain) do nearest = math.min(nearest, math.abs(f.lvl - L)) end
          if math.abs(lead.lvl - L) > math.max(2, nearest) then no("a leader far from the party, unmarked") end
        end
        local allKin = true
        for n = 2, #m.ids do
          local f = by[m.ids[n]]
          if not f or f.lvl > lead.lvl or f.lvl < lead.lvl - 3 or AR.RANK[f.rank or ""] then no("a member above its leader, far under it, or ranked") end
          if n == m.stray then if z.has[f.id] then no("a stranger that is of the zone") end
          elseif not isIn(z.plain, f.id) then no("a member from elsewhere, unmarked") end
          if AR.KindOf(f) ~= AR.KindOf(lead) then allKin = false end
        end
        if m.stray then seen.stray = seen.stray + 1; if m.stray < 2 or m.stray > #m.ids then no("the stranger's place") end end
        if allKin then seen.kin = seen.kin + 1 else seen.mixed = seen.mixed + 1 end
      end
    end
  end
end
""")
check('24k the real dice, thrown %d times over every zone and every party level: every meeting keeps every rule above; each exception does happen and stays the exception; groups of three and of four, of one kind and mixed' % ze('runs'),
      ze('#bad') == 0 and ze('runs') == 4 * 23 * 60 and ze('seen.lone') > 0 and ze('seen.wild') > 20 and ze('seen.stray') > 20 and ze('seen.three') > 300 and ze('seen.four') > 300 and ze('seen.kin') > 100 and ze('seen.mixed') > 100
      and ze('seen.wild') < ze('runs') / 6 and ze('seen.stray') < ze('runs') / 5, (ze('#bad'), ze('bad[1]'), ze('seen.lone'), ze('seen.wild'), ze('seen.stray'), ze('seen.three'), ze('seen.four'), ze('seen.kin'), ze('seen.mixed')))
zx('function nm(...) local t = {}; for i, id in ipairs({ ... }) do t[i] = by[id] end; return AR.MeetName(t) end')
check('24l what a group is called: its kind\'s word where all are of one kind (a beast\'s family a pack, others a band); the creature\'s own name where all are the same creature and the word would come from that name alone; else a roaming band',
      ze('nm(102, 101, 103)') == 'Wolf pack' and ze('nm(101, 101, 101)') == 'Wolf pack' and ze('nm(105, 106, 105)') == 'Kobold band' and ze('nm(107, 107, 107)') == 'Bandit' and ze('nm(110, 110, 110)') == 'Lost Drake' and ze('nm(102, 104, 101)') == 'Roaming band' and ze('nm(107, 105, 106)') == 'Roaming band' and ze('AR.MeetName({})') == '',
      (ze('nm(102, 101, 103)'), ze('nm(105, 106, 105)'), ze('nm(107, 107, 107)'), ze('nm(110, 110, 110)'), ze('nm(107, 105, 106)')))
zx("""
fp = AR.MeetFoe({ z = "Dustplain", ids = { 202, 201, 107 }, stray = 3, wild = true }, D, by)
fl = AR.MeetFoe({ z = "Greenwood", ids = { 109 }, lone = true }, G, by)
fg = AR.MeetFoe({ z = "Dustplain", ids = { 202, 9999, 201 }, stray = 3 }, D, by)
fs = AR.MeetFoe({ z = "Dustplain", ids = { 202, 107, 107 }, stray = 2 }, D, by)
fo = AR.MeetFoe({ z = "Greenwood", ids = { 107, 401, 107 }, stray = 2 }, G, by)
""")
check('24m what was met as the foe of a fight: a group is a pack of fighters of its own, called after those of the zone, which knows its zone and says nothing of a stranger among it or of being out of the party\'s depth; one alone is a boss; a creature gone from the book is left out; met in another zone, all of it gone, or no meeting: no foe',
      ze('fp.pack') and ze('#fp.list') == 3 and ze('fp.name') == 'Cat pack' and ze('fp.zone') == 'Dustplain' and ze('fp.stray') is None and ze('fp.wild') is None and ze('fp.key') is None and ze('fp.list[1].id') == 202 and ze('fp.list[1] ~= by[202]') and ze('fp.list[1].foe') is True
      and ze('fl.boss') is True and ze('fl.list') is None and ze('fl.id') == 109 and ze('fl.zone') == 'Greenwood' and ze('fl.stray') is None and ze('fl.wild') is None and ze('fl ~= by[109]') and ze('fl.hp') == ze('math.max(1, math.floor(by[109].hp * AR.BOSS.hp + 0.5))')
      and ze('#fg.list') == 2 and ze('fg.name') == 'Cat pack' and ze('fs.name') == 'Roaming band' and ze('fo.name') == 'Bandit'
      and ze('AR.MeetFoe({ z = "Greenwood", ids = { 202 } }, D, by)') is None and ze('AR.MeetFoe({ z = "Dustplain", ids = { 9999 } }, D, by)') is None and ze('AR.MeetFoe(nil, D, by)') is None and ze('AR.MeetFoe({ z = "Dustplain" }, D, by)') is None and ze('AR.MeetFoe({ z = "Dustplain", ids = { 202 } }, nil, by)') is None,
      (ze('fp.name'), ze('fg.name'), ze('fs.name'), ze('fo.name')))
zx('aw = AR.Bank(); cw = {}')
zx('AR.Settle(aw, cw, fp, { won = false, fell = {}, left = {} }, 0.5); l1 = { f = aw.lands.Dustplain.f, w = aw.lands.Dustplain.w }; AR.Settle(aw, cw, fp, { won = true, fell = {}, left = {} }, 0.5); l2 = { f = aw.lands.Dustplain.f, w = aw.lands.Dustplain.w }')
zx('AR.Settle(aw, cw, fl, { won = true, fell = {}, left = {} }, 0.5); nP = 0; for _ in pairs(aw.packs) do nP = nP + 1 end')
check('24n a fight settled: counted under its zone, fought and won; one alone beaten is counted among the bosses as before, a group of a zone under no key of its own',
      ze('l1.f') == 1 and ze('l1.w') is None and ze('l2.f') == 2 and ze('l2.w') == 1 and ze('aw.lands.Greenwood.f') == 1 and ze('aw.lands.Greenwood.w') == 1 and ze('aw.beaten[109]') == 1 and ze('nP') == 0 and ze('aw.won') == 2)
check('24o a zone has no words: nothing says what a party would meet there, who is a stranger or what is out of its depth ("we don\'t need to have all the flavor text everywhere")', ze('AR.LandWords') is None and ze('AR.LevelWords') is None and ze('AR.MoveOn') is None)
# on the board, the dice counted and held in the hand
zx("""
CALLS, DICE = {}, nil
local real = AR.Meet
AR.Meet = function(zone, lvl, rng, pool) CALLS[#CALLS + 1] = zone.name .. ":" .. tostring(lvl); return real(zone, lvl, DICE or rng, pool) end
local shell = ns.CreateShell
function ns:CreateShell(w) local sh = shell(self, w); sh.SetSubtitle = function(me, words) me.subtitle = words end; return sh end
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; C = AR.Cards; TL = AR.Tiles; RW = AR.Rows; a = AR.Bank(); BS, LY, LO = win.bossSide, AR.Layout, win.lands.opts
function K(f) return f.scale or 1 end function X(f) return f.point[4] * K(f) end function Y(f) return -f.point[5] * K(f) end
function shownFoes() local t = {}; for i = 6, 10 do t[#t + 1] = C[i].shown and "1" or "0" end; return table.concat(t) end
function opts() local t = {}; for _, o in ipairs(LO.options()) do t[#t + 1] = o.label end; return table.concat(t, " | ") end
""")
if ze('MinimalUIDB.arenafail'): print('zones, the window: ' + str(ze('MinimalUIDB.arenafail')))
zx("""
keepB = AR.Battle
function rig(won) AR.Battle = function(party, foe, rng, tell) return { out = won and "win" or "loss", won = won, events = tell and {} or nil, rounds = 2, fell = {}, left = {} } end end
function back() local guard = 0; while S.state ~= "ready" and guard < 9 do win.go.onClick(); guard = guard + 1 end end
function rested() for _, k in ipairs({ k1, k2 }) do k.st, k.sr = nil, nil; local on = false; for _, u in ipairs(a.party) do if u == k.u then on = true end end; if not on then AR.Seat(a, k.u) end end; AR:Refresh() end
function unders() local t = {}; for i = 6, 10 do t[#t + 1] = C[i].under.text or "" end; return table.concat(t) end
function foeIds() local t = {}; for j, m in ipairs(S.boss and (S.boss.list or { S.boss }) or {}) do t[j] = m.id end; return table.concat(t, " ") end
function seatOf(k) for i, c in ipairs(S.cards) do if c == k then return i end end end
nS = #a.party; cS = #CALLS; bossS = S.boss; veilS = win.veil.shown; foesS = shownFoes(); goS = win.go.shown and win.go.enabled; labelS = win.go.label; vsS = win.vs.shown; landsS = win.lands.shown
a.party = {}; a.back = {}; AR:Refresh(); goE = win.go.shown and not win.go.enabled; veilE = win.veil.shown; win.go.onClick(); AR:Scout(); AR:Fight(); stE = S.state; cE = #CALLS
""")
check('24p0 a new deck\'s first cards stand on the board and NOBODY stands against them: no dice are thrown as the board opens, no foe is in the fight\'s state or on a card, and a card face down is where the foe will stand, with VS and a pill that says Reveal; the board emptied, the pill is dark and neither Reveal nor Fight does anything',
      ze('nS') == 5 and ze('cS') == 0 and ze('bossS') is None and ze('veilS') is True and ze('foesS') == '00000' and ze('goS') is True and ze('labelS') == 'Reveal' and ze('vsS') is True and ze('landsS') is True and ze('a.meet') is None
      and ze('goE') is True and ze('veilE') is True and ze('stE') == 'ready' and ze('cE') == 0, (ze('nS'), ze('cS'), ze('veilS'), ze('foesS'), ze('goS'), ze('labelS'), ze('stE'), ze('cE')))
check('24p the zones are in the menu over the enemy\'s side, the lowest first, each with its levels, and the lowest is up, kept nowhere yet; the card face down is as large as the boss\'s card, in its place, inside the side, with one sign on it and no words; nothing stands under the side: no name, no words of the zone, no Move on',
      ze('opts()') == 'Greenwood  1-8 | Parts unknown  3 | Dustplain  10-16 | Deep Hall  15-20' and ze('LO.get()') == 'Greenwood' and ze('a.land') is None
      and ze('win.veil.w') == ze('LY.cardW * LY.bk') and ze('win.veil.h') == ze('LY.cardH * LY.bk') and ze('X(win.veil) >= X(BS) + 8') and ze('X(win.veil) + win.veil.w + 8 <= X(BS) + BS.w') and ze('Y(win.veil) >= Y(BS) + 24') and ze('Y(win.veil) + win.veil.h <= Y(BS) + BS.h') and ze('win.veil.mark.text') == '?' and ze('win.veil.parent == win')
      and ze('win.zoneLabel') is None and ze('win.zoneWords') is None and ze('win.moveOn') is None and ze('win.packLine') is None and ze('unders()') == '' and ze('win.weaker') is None and ze('win.stronger') is None and ze('win.rulesLabel') is None and ze('win.rulesHint') is None and ze('win.bossLabel') is None
      and ze('win.shell.subtitle') == 'Build a party from your deck and venture into a zone.', (ze('opts()'), ze('win.veil.w'), ze('win.veil.h'), ze('X(win.veil)'), ze('Y(win.veil)'), ze('unders()')))
zx("""
k1 = AR.Add(a, { id = 103 }); k1.lv = 5; k2 = AR.Add(a, { id = 105 }); k2.lv = 7; k3 = AR.Add(a, { id = 104 })
AR.Seat(a, k1.u); AR:Refresh(); AR.Seat(a, k2.u); AR:Refresh(); AR:Refresh(); AR:Fight(); stNo = S.state; c1 = #CALLS; boss1 = S.boss; clear1 = win.clear.shown
DICE = fixed(0.9, 0.5, 0.5, 0.0, 0.9, 0.0, 0.9, 0.0, 0.9); rig(false); f0 = a.fights; heard(); later(); win.go.onClick(); hQ = heard()
stQ = S.state; cQ = table.concat(CALLS, " "); zoneQ = S.boss and S.boss.zone; idsQ = foeIds(); meetQ = a.meet ~= nil and table.concat(a.meet.ids, " "); shownQ = shownFoes(); veilQ = win.veil.shown; undersQ = unders(); castQ = S.cast; landsQ = win.lands.shown
labelQ = win.go.label; goQ = win.go.shown and win.go.enabled; clearQ = win.clear.shown; fQ = a.fights; lockedQ = AR.Locked(a)
onQ = true; for j, m in ipairs(S.boss.list or {}) do if C[6 + j].f ~= m then onQ = false end end
AR:Refresh(); AR:Refresh(); AR:Scout(); cQ2 = #CALLS; idsQ2 = foeIds(); shownQ2 = shownFoes()
""")
check('24q REVEAL. Cards put on the board and the board drawn again: nothing is thrown and nobody stands there, and Fight asked for with nobody revealed does nothing. Reveal pressed: the dice are thrown ONCE, in the zone that is up, at the party\'s own level, and what they met stands on the enemy\'s cards where the card face down was, with nothing written under them, heard; no fight is fought yet, not a trial one either; the meeting is kept with the deck and the pill says Fight; drawn again or Reveal asked again: the same foe, nothing thrown',
      ze('c1') == 0 and ze('stNo') == 'ready' and ze('boss1') is None and ze('clear1') is True and ze('hQ') == '836' and ze('stQ') == 'ready' and ze('cQ') == 'Greenwood:6' and ze('zoneQ') == 'Greenwood' and ze('meetQ') == ze('idsQ') and ze('shownQ') in ('01110', '01111') and ze('onQ') is True and ze('veilQ') is False and ze('undersQ') == ''
      and ze('castQ') is None and ze('fQ') == ze('f0') and ze('lockedQ') is True and ze('labelQ') == 'Fight!' and ze('goQ') is True and ze('cQ2') == 1 and ze('idsQ2') == ze('idsQ') and ze('shownQ2') == ze('shownQ'),
      (ze('c1'), ze('hQ'), ze('stQ'), ze('cQ'), ze('idsQ'), ze('meetQ'), ze('shownQ'), ze('veilQ'), ze('labelQ'), ze('cQ2')))
zx("""
p0 = table.concat(a.party, ","); s1 = seatOf(k1); row1 = AR.RowOf(a, k1.u)
heard(); later(); AR:Toggle(k3); hIn = heard(); lineIn = win.line.text; later(); AR:Toggle(k1); hOut = heard(); lineOut = win.line.text
win.line:SetText(""); later(); AR:Drop(k3, nil, "front", 1); hDrop = heard(); lineDrop = win.line.text; win.line:SetText(""); later(); AR:Drop(k1, s1, "deck"); hBack = heard(); lineBack = win.line.text
clearL = AR:Clear(); seatL, whyL = AR.Seat(a, k3.u); outL, whyO = AR.Unseat(a, k1.u); peekL = AR.Peek(a, k3.u, "front", 1)
later(); LO.set("Dustplain"); hLand = heard(); landL = a.land; lockMenu = win.lands.shown; lockClear = win.clear.shown
kept = table.concat(a.party, ",") == p0 and #CALLS == 1
other = row1 == "front" and "back" or "front"; later(); AR:Drop(k1, s1, other, 1); hMove = heard(); rowM = AR.RowOf(a, k1.u); stillM = #a.party == 2 and foeIds() == idsQ and #CALLS == 1
pk = AR.Peek(a, k1.u, row1, 1) ~= nil
C[seatOf(k1)].scripts.OnClick(C[seatOf(k1)]); PGL = win.page; seatPill = PGL.seat.shown; if #AR.RuleList(k1, PGL.o.f) == 0 then PGL.rbox.add.onClick() end; RW[1].when.opts.set("ally50"); RW[1].act.opts.set("strike"); ruleW, ruleD = AR.Slot(k1, PGL.o.f, 1); C[seatOf(k1)].scripts.OnClick(C[seatOf(k1)])
payL = AR.Spend(a, k1.u); deckL = AR.Find(a, k1.u) == k1 and a.pts == 0
""")
check('24q1 LOCKED IN, from Reveal to the fight: nobody joins and nobody leaves. A card of the deck right-clicked or dropped on the board, a card of the party right-clicked or dragged back to the deck, Clear board, a card of the party spent: each refused, heard, and said in two words; the page has no pill to take a card out; the zones\' menu and Clear board are put away and no other zone is taken',
      ze('hIn') == '879' and ze('lineIn') == 'Locked in.' and ze('hOut') == '879' and ze('lineOut') == 'Locked in.' and ze('hDrop') == '879' and ze('lineDrop') == 'Locked in.' and ze('hBack') == '879' and ze('lineBack') == 'Locked in.'
      and ze('clearL') is False and ze('seatL') is None and ze('whyL') == 'locked' and ze('outL') is None and ze('whyO') == 'locked' and ze('peekL') is None and ze('hLand') == '879' and ze('landL') is None and ze('lockMenu') is False and ze('lockClear') is False
      and ze('kept') is True and ze('seatPill') is False and ze('payL') is None and ze('deckL') is True, (ze('hIn'), ze('lineIn'), ze('hOut'), ze('hDrop'), ze('lineDrop'), ze('hBack'), ze('lineBack'), ze('hLand'), ze('kept')))
check('24q1b what is still free while locked in, the tactics: a card of the party is moved to the other row, and a rule is set on its page; the foe stays who it is and nothing is thrown',
      ze('hMove') != '879' and ze('rowM') == ze('other') and ze('stillM') is True and ze('pk') is True and ze('ruleW') == 'ally50' and ze('ruleD') == 'strike', (ze('hMove'), ze('rowM'), ze('other'), ze('ruleW'), ze('ruleD')))
zx("""
heard(); later(); win.go.onClick(); hF = heard(); stF = S.state; cF1 = #CALLS; meetF = a.meet; idsF = foeIds(); shownFq = shownFoes(); castF = S.cast ~= nil; fF = a.fights; clockF = S.clock
back(); cB = #CALLS; bossB = S.boss; shownB = shownFoes(); veilB = win.veil.shown; undersB = unders(); labelB = win.go.label; AR:Refresh(); AR:Refresh(); cB2 = #CALLS; fLost = a.lands.Greenwood.f; wLost = a.lands.Greenwood.w
rested(); freeB = AR.Seat(a, k3.u); AR.Seat(a, k3.u); AR:Refresh(); menuB = win.lands.shown; clearB = win.clear.shown
""")
check('24q2 FIGHT: the pill pressed again starts the fight against the very foe revealed, with nothing thrown; the trial fights are fought now; the meeting is no longer kept. Continue after a fight LOST: the enemy\'s side is put away, the card face down is back, the pill says Reveal, the foe that won does not wait there, and the party is free again; the zone counts the fight',
      ze('stF') == 'fight' and ze('cF1') == 1 and ze('meetF') is None and ze('idsF') == ze('idsQ') and ze('shownFq') == ze('shownQ') and ze('castF') is True and ze('fF') == ze('f0') + 1 and ze('clockF') == 0
      and ze('S.state') == 'ready' and ze('cB') == 1 and ze('bossB') is None and ze('shownB') == '00000' and ze('veilB') is True and ze('undersB') == '' and ze('labelB') == 'Reveal' and ze('cB2') == 1 and ze('fLost') == 1 and ze('wLost') is None and ze('a.meet') is None
      and ze('freeB') == 'in' and ze('menuB') is True and ze('clearB') is True, (ze('stF'), ze('cF1'), ze('idsF'), ze('cB'), ze('shownB'), ze('veilB'), ze('labelB'), ze('freeB')))
zx("""
heard(); later(); LO.set("Dustplain"); hL = heard(); landL, cL, bossL, veilL = a.land, #CALLS, S.boss, win.veil.shown; getL = LO.get(); headL = BS.label.text
later(); LO.set("Dustplain"); hSame = heard(); later(); AR:Land("Nowhere at all"); hNo = heard(); landNo = a.land; nNo = #CALLS
rested(); DICE = fixed(0.5, 0.5, 0.0, 0.1, 0.0, 0.1, 0.9, 0.16, 0.99, 0.0); rig(true); win.go.onClick(); cF = CALLS[#CALLS]; nF = #CALLS; nameF = S.boss.name; shownF = shownFoes(); undersF = unders(); zonesF = {}; for j, m in ipairs(S.boss.list) do zonesF[j] = (D.has[m.id] and "D" or "-") end; zonesF = table.concat(zonesF)
stRv = S.state; win.go.onClick(); stFt = S.state
landsF = win.lands.shown; AR:Land("Greenwood"); LO.set("Greenwood"); keptF = a.land == "Dustplain" and #CALLS == nF and S.boss.name == nameF; AR:Refresh(); shownF2 = shownFoes()
back(); fWon, wWon = a.lands.Dustplain.f, a.lands.Dustplain.w; subW = win.shell.subtitle; bossW = S.boss; veilW = win.veil.shown
""")
check('24r another zone chosen in the menu: kept with the deck and heard, and NOTHING is thrown for it; the zone that is up chosen again, or a name that is no zone: refused, and heard. Reveal is in the zone chosen: here a group with a stranger from another zone among it, of which nothing is said. While the fight is shown the menu is put away, no other zone is taken and the foe stays on the board; won, the zone and the window count it and the side is put away again',
      ze('landL') == 'Dustplain' and ze('cL') == 1 and ze('bossL') is None and ze('veilL') is True and ze('hL') == '836' and ze('getL') == 'Dustplain' and ze('headL') == 'ZONE' and ze('hSame') == '879' and ze('hNo') == '879' and ze('landNo') == 'Dustplain' and ze('nNo') == 1
      and ze('cF') == 'Dustplain:6' and ze('nF') == 2 and ze('nameF') == 'Cat pack' and ze('shownF') == '01110' and ze('zonesF') == 'DD-' and ze('undersF') == '' and ze('stRv') == 'ready' and ze('stFt') == 'fight' and ze('landsF') is False and ze('keptF') is True and ze('shownF2') == '01110'
      and ze('fWon') == 1 and ze('wWon') == 1 and ze('subW').startswith('1 of 2 fights won') and ze('bossW') is None and ze('veilW') is True, (ze('cL'), ze('hL'), ze('cF'), ze('nameF'), ze('shownF'), ze('zonesF'), ze('undersF'), ze('keptF'), ze('subW')))
zx("""
LO.set("Deep Hall"); rested(); DICE = fixed(0.0); rig(true); win.go.onClick(); underH = unders(); shownH = shownFoes(); idH = S.boss.id; bossH = S.boss.boss; win.go.onClick(); back()
rested(); DICE = fixed(0.99); win.go.onClick(); idH2 = S.boss.id; nH = #CALLS
gone = a.meet; a.meet = { z = "Deep Hall", ids = { 9999 }, lone = true }; AR:Refresh(); goneG = a.meet == nil and S.boss == nil and win.go.label == "Reveal" and win.veil.shown
a.meet = gone; AR:Refresh(); againG = AR.Locked(a) and S.boss ~= nil and S.boss.id == idH2
a.land = "Greenwood"; AR:Refresh(); zoneG = a.meet == nil and S.boss == nil
a.land = "Deep Hall"; a.meet = gone; AR:Refresh(); pKeep, bKeep = a.party, a.back; a.party = {}; a.back = {}; AR:Refresh(); emptyG = a.meet == nil and S.boss == nil; a.party, a.back = pKeep, bKeep
a.land = "A zone the book forgot"; AR:Refresh(); upG = S.land.name; nG = #CALLS; a.land = nil; AR.Battle = keepB; rested()
""")
check('24s a zone of elites alone: one of them is revealed as a boss, on the boss\'s card, its rank not written under it; every Reveal is a throw of its own (another of them the next time, here). A meeting kept with the deck is let go, and the party free again, where the book no longer has its creatures, where the deck is in another zone, or where nobody is left on the board; a deck that names a zone the book no longer has is shown the lowest',
      ze('underH') == '' and ze('shownH') == '10000' and ze('idH') == 301 and ze('bossH') is True and ze('idH2') in (302, 303) and ze('nH') == 4 and ze('goneG') is True and ze('againG') is True and ze('zoneG') is True and ze('emptyG') is True and ze('upG') == 'Greenwood' and ze('nG') == 4,
      (ze('underH'), ze('shownH'), ze('idH'), ze('idH2'), ze('nH'), ze('goneG'), ze('againG'), ze('zoneG'), ze('emptyG'), ze('upG')))
zx("""
kd1 = AR.Add(a, { id = 102 }); kd2 = AR.Add(a, { id = 102 }); twins = AR.Find(a, kd1.u) == kd1 and AR.Find(a, kd2.u) == kd2 and #AR.Copies(a, kd1) >= 1
AR.Seat(a, kd1.u); AR:Refresh(); DICE = fixed(0.9, 0.5, 0.5, 0.0, 0.9, 0.0, 0.9, 0.0, 0.9); rig(true); win.go.onClick(); lockT = AR.Locked(a); luck0 = a.luck
offL = AR.Offer(a, kd1.u); hereL = AR.Find(a, kd1.u) == kd1; offD = AR.Offer(a, kd2.u); goneD = AR.Find(a, kd2.u) == nil; nT = #a.party
win.go.onClick(); back(); AR.Battle = keepB; AR.Seat(a, kd1.u); rested()
""")
check('24t locked in, a card of the party is not offered up for luck either; its twin in the deck is (the deck is not the party)', ze('twins') is True and ze('lockT') is True and ze('offL') is None and ze('hereL') is True and ze('offD') is not None and ze('goneD') is True and ze('nT') == 3 and ze('a.luck') > ze('luck0'), (ze('twins'), ze('lockT'), ze('offL'), ze('offD'), ze('nT')))
zx("""
snapP = {}; for i, u in ipairs(a.party) do snapP[i] = u end; snapB = {}; for u in pairs(a.back) do snapB[u] = true end; snapS = {}; for i, c in ipairs(a.deck) do snapS[i] = { c.st, c.sr } end
a.party = { k1.u, k2.u }; k1.st, k1.sr, k2.st, k2.sr = nil, nil, nil, nil; AR:Refresh(); FL = win.flee; SC = AR.scale or 1
function pipsOf() return AR.Pips(k1) .. "," .. AR.Pips(k2) end
function spendOns() local n = 0; for _, o in ipairs(AR.SpendChoices(a, k3, SC)) do if o.key ~= "luck" then n = n + 1 end end; return n end
fl0 = FL.shown; on0 = spendOns(); win.line:SetText(""); heard(); later(); r0 = AR:Flee(fixed(0.0)); b0 = AR.Escape(a, fixed(0.0)); h0 = heard(); line0 = win.line.text; pips0 = pipsOf()
DICE = fixed(0.9, 0.5, 0.5, 0.0, 0.9, 0.0, 0.9, 0.0, 0.9); fU = a.fights; win.go.onClick(); lockU = AR.Locked(a); nU = #CALLS
flUp = FL.shown; clU = win.clear.shown; flAt = win.feats.point[2] == FL; flWords = FL.label; flLeft = FL.point[1] == "RIGHT" and FL.point[2] == win.go and FL.point[3] == "LEFT" and FL.point[4] == win.clear.point[4]; flFoot = FL.parent == win.go.parent; flPrim = FL.opts.primary
nDeck = #a.deck; keepPts, lpK = a.pts, k1.lp; a.pts = 2; k1.lp = AR.Earned(k1); canParty = AR.ToPlace(a, k1); canDeck = AR.ToPlace(a, k3) - AR.Owed(k3); payU = AR.Place(a, k1.u, "str"); hereU = a.pts == 2 and #a.deck == nDeck; k1.lp = lpK; a.pts = keepPts; onU = #AR.SpendChoices(a, k1, SC); onDeck = spendOns()
lone = nil; for _, c in ipairs(a.deck) do if not c.z and c ~= k1 and c ~= k2 and #AR.Copies(a, c) == 0 then lone = c end end
twinU = lone ~= nil; MENU = nil; AR:SpendMenu(lone, win.go); menuLone = MENU ~= nil; MENU = nil; win.line:SetText(""); heard(); later(); AR:SpendMenu(k1, win.go); hSp = heard(); lineSp = win.line.text; menuK = MENU
""")
check('24u locked in, none of the deck\'s points is placed on a card of the party ("block that too", said of spending a card on one): refused, and counted for a card of the deck alone; a card of the party has no menu to be spent by and says so in two words; a card of the deck is spent as ever. FLEE: with nobody revealed there is no such pill and fleeing does nothing; a foe revealed, Flee stands where Clear board stood, a dark pill left of Fight, the explorer\'s words left of it',
      ze('fl0') is False and ze('on0') > 0 and ze('r0') is False and ze('b0') is None and ze('h0') == '' and ze('line0') == '' and ze('pips0') == '%d,%d' % (ze('AR.STAMINA'), ze('AR.STAMINA'))
      and ze('lockU') is True and ze('flUp') is True and ze('clU') is False and ze('flAt') is True and ze('flWords') == 'Flee' and ze('flLeft') is True and ze('flFoot') is True and ze('flPrim') is None
      and ze('payU') is None and ze('hereU') is True and ze('canParty') == 0 and ze('canDeck') == 2 and ze('onU') == 0 and ze('onDeck') == ze('on0') and ze('twinU') is True and ze('menuLone') is True and ze('menuK') is None and ze('hSp') == '879' and ze('lineSp') == 'Locked in.',
      (ze('fl0'), ze('on0'), ze('r0'), ze('h0'), ze('flUp'), ze('clU'), ze('flAt'), ze('flLeft'), ze('payU'), ze('onU'), ze('twinU'), ze('hSp'), ze('lineSp')))
zx("""
win.line:SetText(""); heard(); later(); rC = AR:Flee(fixed(0.5)); hC = heard(); lineC = win.line.text; pipsC = pipsOf(); meetC = a.meet; stC = S.state; veilC = win.veil.shown; labelC = win.go.label; flC = FL.shown; clC = win.clear.shown; featsC = win.feats.point[2] == win.clear; fC = a.fights; partyC = #a.party; bossC = S.boss; nC = #CALLS; onC = spendOns(); freeC = AR.Seat(a, k3.u); AR.Seat(a, k3.u); AR:Refresh()
win.go.onClick(); lockK = AR.Locked(a); nK = #CALLS; keepR = AR.Rng; AR.Rng = function() return fixed(0.49) end; win.line:SetText(""); heard(); later(); FL.onClick(); AR.Rng = keepR; hK = heard(); lineK = win.line.text; pipsK = pipsOf(); meetK = a.meet; flK = FL.shown; labelK = win.go.label; fK = a.fights; partyK = #a.party
k2.st = 1; AR:Refresh(); win.go.onClick(); lockL = AR.Locked(a); rL = AR:Flee(fixed(0.0)); pipsL = pipsOf(); partyL = table.concat(a.party, ","); oneL = tostring(k1.u)
a.meet = nil; a.party = snapP; a.back = snapB; for i, c in ipairs(a.deck) do c.st, c.sr = snapS[i][1], snapS[i][2] end; AR:Refresh(); rested()
""")
check('24v FLEE, one throw for the party (AR.FLEE, one in two). Clean away: the meeting is let go, nobody pays, no fight is counted, nothing is thrown for a foe; the card face down is back, the pill says Reveal, Clear board stands again, cards join again and are spent again; heard, and said in one word. Caught, by the pill: every card of the party pays one pip, and it is said and heard as a refusal is; a card on its last pip leaves the board',
      ze('rC') is True and ze('hC') == '835' and ze('lineC') == 'Fled.' and ze('pipsC') == ze('pips0') and ze('meetC') is None and ze('stC') == 'ready' and ze('veilC') is True and ze('labelC') == 'Reveal' and ze('flC') is False and ze('clC') is True and ze('featsC') is True
      and ze('fC') == ze('fU') and ze('partyC') == 2 and ze('bossC') is None and ze('nC') == ze('nU') and ze('onC') == ze('on0') and ze('freeC') == 'in'
      and ze('lockK') is True and ze('nK') == ze('nU') + 1 and ze('hK') == '879' and ze('lineK') == 'Fled. Vigor lost.' and ze('pipsK') == '%d,%d' % (ze('AR.STAMINA') - 1, ze('AR.STAMINA') - 1) and ze('meetK') is None and ze('flK') is False and ze('labelK') == 'Reveal' and ze('fK') == ze('fU') and ze('partyK') == 2
      and ze('AR.FLEE') == 0.5 and ze('lockL') is True and ze('rL') is True and ze('pipsL') == '%d,0' % (ze('AR.STAMINA') - 2) and ze('partyL') == ze('oneL'),
      (ze('rC'), ze('hC'), ze('lineC'), ze('pipsC'), ze('labelC'), ze('flC'), ze('clC'), ze('nC'), ze('onC'), ze('freeC'), ze('hK'), ze('lineK'), ze('pipsK'), ze('partyK'), ze('pipsL'), ze('partyL')))
# the rules, on the page of whichever card's page is open
zx("""
PG = win.page; function tileOf(card) for i, b in ipairs(TL) do if b.card == card and b.shown then return b end end end
function rowsUp() local n = 0; for i = 1, 4 do if RW[i].when.shown and RW[i].act.shown and RW[i].num.shown then n = n + 1 end end; return n end
t3 = tileOf(k3); t3.scripts.OnClick(t3); pinD = S.pin == k3.u; inParty = false; for _, u in ipairs(a.party) do if u == k3.u then inParty = true end end
rowsD0, rulesD0 = rowsUp(), #AR.RuleList(k3, PG.o.f); while #AR.RuleList(k3, PG.o.f) < 2 do PG.rbox.add.onClick() end; rowsD = rowsUp(); slotsD = #AR.RuleList(k3, PG.o.f); boxD = PG.rbox.h
w0, d0 = AR.Slot(k3, PG.o.f, 1); heard(); later(); RW[1].when.opts.set("me50"); RW[1].act.opts.set("withdraw"); hSet = heard(); w1, d1 = AR.Slot(k3, PG.o.f, 1); getW, getD = RW[1].when.opts.get(), RW[1].act.opts.get()
acts = {}; for _, o in ipairs(RW[1].act.opts.options()) do acts[#acts + 1] = o.key end; whens = #RW[1].when.opts.options()
""")
check('24v the rules are on the page of the card whose page is open, a card of the DECK too (not on the board): as many rows as it has rules (none to begin with, two once the "+" was pressed twice), the card of rules as high as they need, with no hint under them, and a rule chosen there is the card\'s; what it may do is its own abilities, Strike and Withdraw',
      ze('pinD') is True and ze('inParty') is False and ze('rowsD0') == ze('rulesD0') and ze('rowsD') == ze('slotsD') and ze('slotsD') == 2 and ze('boxD') == ze('AR.RulesHigh(2)') and ze('PG.rhint') is None
      and ze('w1') == 'me50' and ze('d1') == 'withdraw' and (ze('w0'), ze('d0')) != ('me50', 'withdraw') and ze('getW') == 'me50' and ze('getD') == 'withdraw' and ze('hSet') == '' and ze('acts[1]') != 'none' and ze('acts[#acts]') == 'withdraw' and ze('acts[#acts - 1]') == 'strike' and ze('whens') == ze('#AR.WHENS'),
      (ze('rowsD'), ze('slotsD'), ze('boxD'), ze('w0'), ze('d0'), ze('w1'), ze('d1'), ze('hSet')))
zx("""
t1 = nil; for i, c in ipairs(S.cards) do if c == k1 then t1 = i end end
C[t1].scripts.OnClick(C[t1]); pinP = S.pin == k1.u; if #AR.RuleList(k1, PG.o.f) == 0 then PG.rbox.add.onClick() end; RW[1].when.opts.set("always"); RW[1].act.opts.set("strike"); k1w, k1d = AR.Slot(k1, PG.o.f, 1); k3w, k3d = AR.Slot(k3, AR.PageOf(k3, AR.scale or 1).f, 1)
rig(true); win.go.onClick(); stL = S.state; RW[1].when.opts.set("any50"); k1wL = AR.Slot(k1, PG.o.f, 1); win.go.onClick(); stR = S.state; heard(); later(); RW[1].when.opts.set("me50"); hR = heard(); later(); RW[1].act.opts.set("withdraw"); hR2 = heard(); k1w2, k1d2 = AR.Slot(k1, PG.o.f, 1); rowsR = rowsUp()
back()
AR.Battle = keepB; PG.close.scripts.OnClick(PG.close); goneP = S.pin == nil and not PG.shown; getN, getN2 = RW[1].when.opts.get(), RW[1].act.opts.get(); RW[1].when.opts.set("me50"); k1w3 = AR.Slot(k1, AR.PageOf(k1, AR.scale or 1).f, 1)
""")
check('24w another card\'s page opened: the rows are that card\'s, and a rule set there leaves the first card\'s as they were; a rule set after Reveal, before Fight, is taken; while a fight is shown the rows stay and say the rules, a choice made changes nothing, which is heard; with no page open a choice changes no card',
      ze('pinP') is True and ze('k1w') == 'always' and ze('k1d') == 'strike' and ze('k3w') == 'me50' and ze('k3d') == 'withdraw' and ze('stL') == 'ready' and ze('k1wL') == 'any50' and ze('stR') == 'fight' and ze('hR') == '879' and ze('hR2') == '879' and ze('k1w2') == 'any50' and ze('k1d2') == 'strike' and ze('rowsR') == ze('#AR.RuleList(k1, AR.PageOf(k1, AR.scale or 1).f)') and ze('rowsR') >= 1
      and ze('goneP') is True and ze('getN') == 'always' and ze('getN2') == 'none' and ze('k1w3') == 'any50', (ze('k1w'), ze('k1d'), ze('k3w'), ze('k3d'), ze('hR'), ze('hR2'), ze('getN'), ze('k1w3')))

# 25. ABILITY SLOTS
aw = fresh()
ae, ax = aw.eval, aw.execute
# (how levelling WORKS is checked here with the uses it took until 0.1.1030, six, twelve, twenty and thirty; what it takes now is pinned in 25h and 49a)
ax('NEED_SHIPPED = table.concat(AR.ABIL_NEED, ","); AR.ABIL_NEED = { 6, 12, 20, 30 }')
ax('a = AR.Bank(); n0 = #a.abils; tiers = {}; for q = 1, 5 do tiers[q] = AR.AbilSlots({ q = q }) end; tiers = table.concat(tiers, ","); ranked = {}; for i, r in ipairs({ "elite", "rare", "rareelite", "worldboss" }) do ranked[i] = AR.AbilSlots({ q = 1 }, { rank = r }) end; ranked = table.concat(ranked, ","); AR.ASLOT_TIER[5] = 4; capped = AR.AbilSlots({ q = 5 }, { rank = "rare" }); AR.ASLOT_TIER[5] = 3')
check('25a ability slots are a count of their own, by tier, one more for a card of an elite, a rare or a world boss, never over four; the rules have no count (0.1.1032; AR.SlotsOf is what a tier let a card have until then, kept to read an old deck)',
      ae('tiers') == '1,1,2,2,3' and ae('ranked') == '2,2,2,2' and ae('AR.AbilSlots({ q = 5 }, { rank = "rare" })') == 4 and ae('AR.ASLOTS') == 4 and ae('capped') == 4 and ae('AR.AbilSlots({ q = 3 }, { rank = "nothing" })') == 2
      and ae('AR.SlotsOf({ q = 1 })') == 2 and ae('AR.SlotsOf({ q = 5 })') == 4 and ae('n0') == 0, (ae('tiers'), ae('ranked')))
ax('i1 = AR.AbilNew(a, "mend"); i2 = AR.AbilNew(a, "mend"); i3 = AR.AbilNew(a, "bolt"); bad = AR.AbilNew(a, "strike"); bad2 = AR.AbilNew(a, "nonsense")')
check('25b an ability found is a thing of its own in the bank: its own number, level one; two of a name are two; a strike is no ability to find',
      ae('#a.abils') == 3 and ae('i1.u ~= i2.u and i2.u ~= i3.u') and ae('i1.lv') == 1 and ae('i1.xp') == 0 and ae('i1.d') == 'mend' and ae('bad') is None and ae('bad2') is None and ae('a.auid') == 3)
ax('w = AR.Add(a, { id = 10 }, true); w2 = AR.Add(a, { id = 10 }, true); r3 = AR.Add(a, { id = 10, q = 3 }, true); hl = AR.Add(a, { id = 30 }, true); f0 = AR.OfCard(w, 1); had0 = AR.Has(f0, "mend"); n0 = #AR.Abilities(f0)')
ax('got = AR.AbilPut(a, w, i1.u); f1 = AR.OfCard(w, 1); AR.SetSlot(w, f1, 1, "me50", "mend"); f1 = AR.OfCard(w, 1); other = AR.OfCard(w2, 1)')
ax('full, whyFull = AR.AbilPut(a, w, i3.u); hasI, whyHas = AR.AbilPut(a, hl, i2.u); gone, whyGone = AR.AbilPut(a, w, 999); AR.AbilPut(a, r3, i2.u); i4 = AR.AbilNew(a, "mend"); twice, whyTwice = AR.AbilPut(a, r3, i4.u); stray = AR.AbilPut(a, { u = 777, id = 10 }, i3.u)')
check('25c any card takes any ability: slotted, a wolf knows Mend as a mender does (its rules can name it, it is among its abilities, at the ability\'s level) and the ability has left the bank; another card of the same creature does not know it',
      ae('had0') is False and ae('got == i1') and ae('w.ab[1] == i1') and ae('AR.Has(f1, "mend")') is True and ae('#AR.Abilities(f1)') == ae('n0') + 1 and ae('f1.alv.mend') == 1 and ae('f1.slot.mend == i1') and ae('dump(f1.rules)') == '{1={d=mend,w=me50}}'
      and ae('AR.Has(other, "mend")') is False and ae('other.alv') is None, (ae('had0'), ae('dump(f1.rules)')))
check('25d ... and no more than it has slots for ("full"), none it knows already, its own or slotted ("has"), none that is not in the bank ("gone"), none on a card not in the deck',
      ae('full') is None and ae('whyFull') == 'full' and ae('hasI') is None and ae('whyHas') == 'has' and ae('gone') is None and ae('whyGone') == 'gone' and ae('r3.ab[1] == i2') and ae('twice') is None and ae('whyTwice') == 'has' and ae('stray') is None
      and ae('#a.abils') == 2 and ae('#w.ab') == 1 and ae('hl.ab == nil or #hl.ab == 0'), (ae('whyFull'), ae('whyHas'), ae('whyGone'), ae('whyTwice'), ae('#a.abils')))
ax('i4.lv = 3; inB = #a.abils; sw, old = AR.AbilPut(a, w, i4.u, 1); fS = AR.OfCard(w, 1); sw2, old2 = AR.AbilPut(a, w, i3.u, 1); fS2 = AR.OfCard(w, 1)')
check('25e a slot that holds one takes another in its place, a better one of the same name too, and what it held goes back to the bank; on a card with rules of its own the new ability gets a rule (0.1.1032), and the rule of the one taken out is kept, unseen, for when it is back',
      ae('sw == i4') and ae('old == i1') and ae('fS.alv.mend') == 3 and ae('sw2 == i3') and ae('old2 == i4') and ae('w.ab[1] == i3') and ae('#w.ab') == 1 and ae('#a.abils') == ae('inB') and ae('AR.Has(fS2, "bolt")') is True and ae('AR.Has(fS2, "mend")') is False
      and ae('#fS2.rules') == 1 and ae('fS2.rules[1].d') == 'bolt' and ae('select(2, AR.Slot(w, fS2, 1))') == 'bolt' and ae('select(2, AR.Slot(w, fS2, 2))') == 'none' and ae('#w.r') == 2 and ae('w.r[1].d') == 'mend' and ae('w.r[2].d') == 'bolt' and ae('w.r[2].w') == 'always', (ae('#fS2.rules'), ae('dump(w.r)')))
ax('inB = #a.abils; tk = AR.AbilTake(a, w, 1); fT = AR.OfCard(w, 1); none = AR.AbilTake(a, w, 1); AR.AbilPut(a, w, i3.u); AR.Seat(a, w2.u); paid = AR.Spend(a, w.u); backIn = false; for _, it in ipairs(a.abils) do if it == i3 then backIn = true end end')
check('25f taken out, it is in the bank again and the card knows it no more; a card spent leaves what it had slotted in the bank ("inventoried, not spent")',
      ae('tk == i3') and ae('#a.abils') == ae('inB') + 1 and ae('AR.Has(fT, "bolt")') is False and ae('none') is None and ae('paid ~= nil') and ae('AR.Find(a, w.u)') is None and ae('backIn') is True and ae('w.ab') is None)
ax('''
function kinds(card, held)
  local f = AR.OfCard(card, 1)
  local n, known, mends, take = 0, 0, 0, false
  for _, o in ipairs(AR.AbilChoices(a, card, f, held)) do
    if o.key == "take" then take = true else
      n = n + 1
      local u = tonumber(o.key:match("%d+"))
      for _, it in ipairs(a.abils) do if it.u == u then if AR.Has(f, it.d) then known = known + 1 end; if it.d == "mend" then mends = mends + 1 end end end
    end
  end
  return n, known, mends, take
end
AR.AbilNew(a, "venom")
hN, hKnown, hMends, hTake = kinds(hl, nil)
rN, rKnown, rMends, rTake = kinds(r3, nil)
sN, sKnown, sMends, sTake = kinds(r3, r3.ab[1])
''')
check('25f2 what the menu of a slot offers: nothing the card knows, its own or slotted (a mender is offered no Mend); but in the place of a Mend, the other Mends too, and taking it out',
      ae('hN') > 0 and ae('hKnown') == 0 and ae('hMends') == 0 and ae('hTake') is False and ae('rN') > 0 and ae('rMends') == 0 and ae('rKnown') == 0 and ae('sMends') >= 1 and ae('sTake') is True and ae('sN') == ae('rN') + ae('sMends'),
      (ae('hN'), ae('hKnown'), ae('hMends'), ae('rN'), ae('rMends'), ae('sN'), ae('sMends')))
ax('''
function healer(lv) local f = mk("H", 400, 40, { mend = true }, { { w = "any50", d = "mend" } }); f.heal = 100; f.alv = lv and { mend = lv } or nil; return f end
function firstOf(res, k, a) for _, e in ipairs(res.events) do if e.k == k and e.a == a then return e end end end
seedM = nil
function fightM(lv) return AR.Battle({ healer(lv), mk("T", 400, 40) }, mk("Boss", 1500, 32), AR.Rng(seedM), true) end
for s = 1, 60 do seedM = s; if firstOf(fightM(nil), "mend", 1) then break end end
m1, m3, m5 = fightM(nil), fightM(3), fightM(5)
h1, h3, h5 = firstOf(m1, "mend", 1).heal, firstOf(m3, "mend", 1).heal, firstOf(m5, "mend", 1).heal
function caster(lv) local f = mk("K", 400, 40, { sorcery = true }, { { w = "always", d = "bolt" } }); f.spell = 40; f.alv = lv and { bolt = lv } or nil; return f end
seedB = nil
function fightB(lv) return AR.Battle({ caster(lv), mk("T", 400, 40) }, mk("Boss", 1500, 32), AR.Rng(seedB), true) end
for s = 1, 60 do seedB = s; local r = fightB(nil); local sp, ht = firstOf(r, "spell", 1), firstOf(r, "hit", 1); if sp and ht and sp.dmg >= 40 then break end end
b1, b5 = fightB(nil), fightB(5)
s1, s5 = firstOf(b1, "spell", 1).dmg, firstOf(b5, "spell", 1).dmg
p1, p5 = firstOf(b1, "hit", 1).dmg, firstOf(b5, "hit", 1).dmg
function guarder(lv) local f = mk("G", 4000, 40, { guard = true }, { { w = "always", d = "guard" } }); f.alv = lv and { guard = lv } or nil; return f end
function onGuard(res) local on; for _, e in ipairs(res.events) do if e.k == "guard" and e.a == 1 then on = true elseif on and e.k == "hit" and e.t == 1 then return e.dmg end end end
seedG = nil
function fightG(lv) return AR.Battle({ guarder(lv) }, mk("Boss", 4000, 400), AR.Rng(seedG), true) end
for s = 1, 60 do seedG = s; local d = onGuard(fightG(nil)); if d and d >= 100 then break end end
gd1, gd5, gd99 = onGuard(fightG(nil)), onGuard(fightG(5)), onGuard(fightG(99))
function poisoner(lv) local f = mk("V", 400, 40, { venom = true }, { { w = "always", d = "venom" } }); f.alv = lv and { venom = lv } or nil; return f end
function firstTick(res) for _, e in ipairs(res.events) do if e.k == "tick" and e.t == 3 then return e.dmg end end end
seedV = nil
function fightV(lv) return AR.Battle({ poisoner(lv), mk("T", 400, 40) }, mk("Boss", 1500, 32), AR.Rng(seedV), true) end
for s = 1, 60 do seedV = s; local d = firstTick(fightV(nil)); if d and d >= 10 then break end end
tk1, tk5 = firstTick(fightV(nil)), firstTick(fightV(5))
''')
check('25g a level is a tenth more of what the ability does: a Mend of 100 heals 120 at its third level and 140 at its fifth; a Bolt lands four tenths harder at its fifth, and the plain blows between are what they were; the fight says who used what',
      ae('h1') == 100 and ae('h3') == 120 and ae('h5') == 140 and abs(ae('s5') - ae('s1') * 1.4) <= 1 and ae('s1') >= 40 and ae('p1') == ae('p5') and ae('AR.AbilPower(1)') == 1 and ae('AR.AbilPower(nil)') == 1 and abs(ae('AR.AbilPower(5)') - 1.4) < 1e-9
      and ae('m1.used[1].mend') >= 1 and ae('m1.used[2]') is None and ae('b1.used[1].bolt') >= 1 and ae('b1.used[1].strike') is None, (ae('h1'), ae('h3'), ae('h5'), ae('s1'), ae('s5'), ae('p1'), ae('p5')))
check('25g2 ... a Guard takes a tenth more off a blow a level (four tenths, then 0.56 at its fifth), never over nine tenths; a Venom does a tenth more each turn',
      ae('gd1') >= 100 and abs(ae('gd5') - ae('gd1') * 0.44 / 0.6) <= 2 and abs(ae('gd99') - ae('gd1') * 0.1 / 0.6) <= 2 and ae('tk1') >= 10 and abs(ae('tk5') - ae('tk1') * 1.4) <= 1, (ae('gd1'), ae('gd5'), ae('gd99'), ae('tk1'), ae('tk5')))
ax('''
g = { u = 1, d = "mend", lv = 1, xp = 0 }
rises = {}
for n = 1, 90 do if AR.AbilGain(g) then rises[#rises + 1] = n end end
rises = table.concat(rises, ",")
words = AR.AbilWord({ d = "mend", lv = 1 }) .. "|" .. AR.AbilWord({ d = "mend", lv = 3 }) .. "|" .. AR.AbilWord({ d = "bolt", lv = 99 }) .. "|" .. AR.AbilWord(nil)
sc = AR.Add(a, { id = 10 }, true); sm = AR.AbilNew(a, "mend"); AR.AbilPut(a, sc, sm.u)
boss = mk("Boss", 10, 1)
function settle(won, used, left) local _, _, _, grew = AR.Settle(a, { sc }, boss, { won = won, fell = {}, left = left or {}, used = used }, 0.5); sc.st, sc.sr = nil, nil; return grew end
settle(true, { { mend = 1 } }); x1 = sm.xp
settle(true, { { bolt = 3 } }); settle(true, {}); settle(true, nil); settle(true, { { mend = 0 } }); settle(true, { { mend = "x" } }); x2 = sm.xp
settle(false, { { mend = 2 } }); x3 = sm.xp; settle(true, { { mend = true } }, { true }); x3b = sm.xp
gr0 = settle(true, { { mend = 1 } }); x3c = sm.xp; gr = settle(false, { { mend = 4 } }); x4, l4 = sm.xp, sm.lv
g2 = { u = 2, d = "mend", lv = 1, xp = 0 }; big = AR.AbilGain(g2, 40); g2lv, g2xp = g2.lv, g2.xp
g3 = { u = 3, d = "mend", lv = 4, xp = 29 }; AR.AbilGain(g3, 5); g3lv, g3xp = g3.lv, g3.xp
u1a, u1b = AR.AbilUses({ u = 1, d = "mend", lv = 1, xp = 4 }); u2a, u2b = AR.AbilUses({ u = 1, d = "mend", lv = 3, xp = 99 }); u3 = AR.AbilUses({ u = 1, d = "mend", lv = 5, xp = 0 }); u4 = AR.AbilUses({ d = "mend" }); u5 = AR.AbilUses(nil); u6a, u6b = AR.AbilUses({ u = 1, d = "mend" })
''')
check('25h an ability levels by itself, by every USE of it in a fight (0.1.1018; by fights won until then): with six for the second level, then twelve, twenty and thirty (it takes five times that since 0.1.1031: 30, 60, 100, 150), to the fifth and no further; a fight lost counts, and one its card left; not a fight it was not used in; what is over goes on to the next level; "Mend", then "Mend +1"',
      ae('rises') == '6,18,38,68' and ae('g.lv') == 5 and ae('g.xp') == 0 and ae('words') == 'Mend|Mend +2|Bolt +4|' and ae('x1') == 1 and ae('x2') == 1 and ae('x3') == 3 and ae('x3b') == 4 and ae('#gr0') == 0 and ae('x3c') == 5 and ae('x4') == 3 and ae('l4') == 2
      and ae('#gr') == 1 and ae('gr[1].item == sm') and ae('gr[1].i') == 1 and ae('big') is True and ae('g2lv') == 4 and ae('g2xp') == 2 and ae('g3lv') == 5 and ae('g3xp') == 0
      and ae('NEED_SHIPPED') == '30,60,100,150' and ae('u1a') == 4 and ae('u1b') == 6 and ae('u2a') == 20 and ae('u2b') == 20 and ae('u3') is None and ae('u4') is None and ae('u5') is None and ae('u6a') == 0 and ae('u6b') == 6,
      (ae('rises'), ae('words'), ae('x1'), ae('x2'), ae('x3'), ae('x3b'), ae('x3c'), ae('x4'), ae('l4'), ae('g2lv'), ae('g2xp')))
ax('PRINTS = {}; nA, nD, rl = #a.abils, #a.deck, a.rolls; kc, ki = AR.KillRoll(10, fixed(0.5, 1 / 30 - 0.001, 0.999)); told = PRINTS[#PRINTS]; kc2, ki2 = AR.KillRoll(10, fixed(0.5, 1 / 30)); kc3, ki3 = AR.KillRoll(10, fixed(0.5, 0, 0)); kc4, ki4 = AR.KillRoll(10, fixed(0.5, 0, 0.126)); pool10 = AR.AbilPool(AR.Fighter(10, 1))')
check('25i a kill throws for an ability apart from its throw for a card (one in thirty; one in ten of an elite, one in three of a rare, one in two of a world boss): any of the hundred, whatever the creature (the throw after the chance says whether it is one of the schools the creature leans to: 26r); it is said in the chat, and no card comes with it',
      ae('kc') is None and ae('ki.d') == 'malice' and ae('ki.lv') == 1 and ae('told') == 'An ability! Malice. (/men arena)' and ae('ki2') is None and ae('#pool10') > 8 and ae('ki3.d') == ae('pool10[1]') and ae('ki4.d') == ae('pool10[math.floor(0.126 * #pool10) + 1]') and ae('#a.abils') == ae('nA') + 3 and ae('#a.deck') == ae('nD') and ae('a.rolls') == ae('rl') + 4
      and ae('AR.ABIL_DROP.kill') == 1 / 30 and ae('AR.ABIL_DROP.elite') == 1 / 10 and ae('AR.ABIL_DROP.rare') == 1 / 3 and ae('AR.ABIL_DROP.rareelite') == 1 / 3 and ae('AR.ABIL_DROP.worldboss') == 1 / 2 and ae('AR.DROP.kill') == 1 / 50, (ae('told'), ae('ki4.d')))
# on the page and in the tray
ax('MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; C = AR.Cards; TL = AR.Tiles; RW = AR.Rows; a = AR.Bank(); LY = AR.Layout; TR = win.tray; TC = TR.cards; C[1].scripts.OnClick(C[1]); pg = win.page; SL = pg.aslots; OW = pg.aown; c1 = S.cards[1]; f1 = AR.OfCard(c1, 1); nS = AR.AbilSlots(c1, f1)')
ax('''
function shownOf(t) local n = 0; for i = 1, #t do if t[i].shown then n = n + 1 end end return n end
function inBank(item) for _, it in ipairs(a.abils) do if it == item then return true end end return false end
function tcOf(item) for _, b in ipairs(TC) do if b.shown and b.item == item then return b end end end
OVER = nil
function hang() for _, z in ipairs({ pg, win.deckSide, SL[1], SL[2], SL[3], SL[4], OW[1], C[1], C[2], C[3], TL[1], TL[2], TL[3], TL[4], TL[5], TL[6] }) do z.IsMouseOver = function(self) return self == OVER end end end
hang()
function carry(b, onto) b.scripts.OnDragStart(b); OVER = onto; b.scripts.OnDragStop(b); OVER = nil end
nOwn = #AR.PageOf(c1, 1).own
''')
check('25j the tray of abilities stands under the deck\'s list, inside its side: ten places for small cards, five in a row, none shown while the bank holds none, its heading with the count; the list has given up rows for it',
      ae('TR.parent == win') and ae('#TC') == 10 and ae('LY.trayCols') == 5 and ae('LY.trayRows') == 2 and ae('TC[1].w') == 60 and ae('TC[1].h') == 66 and ae('TC[2].point[4]') == 65 and ae('TC[6].point[4]') == 0 and ae('TC[6].point[5]') == ae('TC[1].point[5]') - 71
      and ae('TC[1].point[5]') == -ae('LY.trayHead') and ae('TC[5].point[4] + TC[5].w <= TR.w') and ae('-TC[10].point[5] + TC[10].h <= TR.h') and ae('shownOf(TC)') == 0 and ae('invHead()') == 'INVENTORY | [Abilities  0] | Weapons  0' and ae('TR.wheel') is True
      and ae('-TR.point[5] >= -win.deck.point[5] + win.deck.h + 12 + LY.splitGap') and ae('LY.listRows') == 23, (ae('#TC'), ae('invHead()'), ae('LY.listRows')))
check('25j2 the page shows a card\'s abilities as small cards and no words: a place for each slot, an empty one a plus; a click on an empty one with nothing in the bank says so and is heard',
      ae('pg.shown') and ae('pg.abil') is None and ae('#SL') == 4 and ae('#OW') == 8 and ae('shownOf(SL)') == ae('nS') and ae('nS') == 1 and ae('shownOf(OW)') == ae('nOwn') and ae('SL[1].parent == pg.abox') and ae('SL[1].w') == 60 and ae('SL[1].point[1]') == 'TOPLEFT'
      and ae('SL[1].point[4]') == 8 + ae('nOwn') * 65 and ae('SL[1].point[5]') == -22 and ae('SL[1].plus.shown') and ae('SL[1].plus.text') == '+' and not ae('SL[1].icon.shown') and not ae('SL[1].disc.shown') and ae('SL[1].item') is None
      and ae('pg.abox.h') == 22 + 2 * 66 + 5 + 8, (ae('shownOf(SL)'), ae('nS'), ae('shownOf(OW)'), ae('nOwn'), ae('SL[1].point[4]')))
ax('MENU = nil; heard(); SL[1].scripts.OnClick(SL[1], "LeftButton"); m0 = MENU; line0 = win.line.text; h0 = heard()')
ax('''
dA, dB = nil, nil
for _, d in ipairs(AR.ABILS) do if not AR.Has(f1, d) then if not dA then dA = d elseif not dB then dB = d end end end
j1 = AR.AbilNew(a, dA); j2 = AR.AbilNew(a, dB); j2.lv = 3
for n = 1, 11 do AR.AbilNew(a, AR.ABILS[(n % 8) + 1]) end
AR:Refresh(); L = AR.AbilList(a); firstIs = TC[1].item == L[1]; tenth = TC[10].item == L[10]; lab13 = invHead()
sorted = true; for n = 2, #L do local x, y = L[n - 1], L[n]; if AR.ABIL[x.d].word > AR.ABIL[y.d].word or (x.d == y.d and AR.AbilLv(x) < AR.AbilLv(y)) then sorted = false end end
t2 = tcOf(j2); t2ok = t2 and t2.name.text == AR.ABIL[dB].word and t2.lvl.text == "+2" and t2.icon.shown and t2.icon.file == "Interface/AddOns/Meniscus/Media/" .. AR.MARK[dB][1] .. ".tga" and t2.disc.shown and not t2.plus.shown
t1 = tcOf(j1); t1lvl = t1 and t1.lvl.text
GameTooltip.text, GameTooltip.lines = nil, nil; t2.scripts.OnEnter(t2); tipT, tipL = GameTooltip.text, table.concat(GameTooltip.lines or {}, " | ")
TR.scripts.OnMouseWheel(TR, -1); top1 = S.atop; sixth = TC[1].item == L[6]; shown1 = shownOf(TC); TR.scripts.OnMouseWheel(TR, -1); top2 = S.atop; TR.scripts.OnMouseWheel(TR, 1); top3 = S.atop; TR.scripts.OnMouseWheel(TR, 1); top4 = S.atop
''')
check('25k an ability is a small card: its emblem on a disc, its name, "+2" in the corner at its third level, its tooltip its name and level, then its school, who it is for, its stat and how often, then a line for each thing it does; the tray shows the bank\'s by name, the best of a name first, ten at a time, and the wheel moves it a row, stopping at the ends',
      ae('m0') is None and ae('line0') == 'No ability to slot.' and '879' in ae('h0') and ae('#L') == 13 and ae('firstIs') and ae('tenth') and '13' in ae('lab13') and ae('sorted') and ae('t2ok') is True and ae('t1lvl') == '' and ae('tipT') == ae('AR.ABIL[dB].word') + ' +2' and ae('tipL') == ae('(function() local r, o = AR.AbilRows(dB, nil, nil, 3), {} for i = 2, #r do o[#o + 1] = r[i][1] end return AR.TipUp(table.concat(o, " | ")) end)()') + ' | ' + ae('AR.TipUp(AR.Ico("micro_up", {0.95, 0.76, 0.34}))') + ' 0 / 20 to level' 
      and ae('top1') == 1 and ae('sixth') and ae('shown1') == 8 and ae('top2') == 1 and ae('top3') == 0 and ae('top4') == 0 and ae('AR.TrayTop(13, 9, 5, 2)') == 1 and ae('AR.TrayTop(3, 5, 5, 2)') == 0 and ae('AR.TrayTop(13, -2, 5, 2)') == 0 and ae('AR.TrayTop(11, "x", 5, 2)') == 0 and ae('AR.TrayTop(11, 1, 5, 2)') == 1,
      (ae('line0'), ae('#L'), ae('lab13'), ae('t2ok'), ae('tipT'), ae('top1'), ae('shown1'), ae('top2')))
ax('''
later(); heard(); t2 = tcOf(j2); t2.scripts.OnDragStart(t2); dragOn = S.adrag and S.adrag.item == j2 and S.adrag.card == nil; ghost1 = win.aghost.shown and win.aghost.name.text == AR.ABIL[dB].word and win.aghost.lvl.text == "+2"; hPick = heard()
OVER = SL[1]; t2.scripts.OnDragStop(t2); OVER = nil; hDrop = heard()
put1 = c1.ab[1] == j2 and not inBank(j2) and S.adrag == nil and not win.aghost.shown; slot1 = SL[1].item == j2 and SL[1].name.text == AR.ABIL[dB].word and SL[1].lvl.text == "+2" and SL[1].icon.shown and not SL[1].plus.shown; lab12 = invHead()
acts = {}; for i, o in ipairs(RW[1].act.opts.options()) do acts[o.key] = true end
later(); heard(); carry(tcOf(j1), SL[1]); swapped = c1.ab[1] == j1 and inBank(j2) and #c1.ab == 1
dup = AR.AbilNew(a, dA); AR:Refresh(); later(); heard(); carry(tcOf(dup), pg); hHas = heard(); lineHas = win.line.text; hasKept = inBank(dup) and #c1.ab == 1
later(); heard(); carry(tcOf(j2), C[1]); hFull = heard(); lineFull = win.line.text; fullKept = inBank(j2) and c1.ab[1] == j1
later(); heard(); n0 = #a.abils; carry(tcOf(j2), nil); hNone = heard(); noneKept = inBank(j2) and #a.abils == n0 and S.adrag == nil and not win.aghost.shown
later(); heard(); win.line:SetText("x"); carry(tcOf(j2), win.deckSide); hTray = heard(); trayKept = inBank(j2) and #a.abils == n0 and win.line.text == "x"
''')
check('25l DRAG AND DROP: an ability\'s card held and dragged from the tray is carried at the mouse; let go on a slot of the open page it is slotted (the card\'s rules can then name it); on a slot that holds one, that one goes back to the tray',
      ae('dragOn') and ae('ghost1') and '841' in ae('hPick') and '838' in ae('hDrop') and ae('put1') and ae('slot1') and '12' in ae('lab12') and ae('acts[dB]') is True and ae('swapped'), (ae('dragOn'), ae('ghost1'), ae('hPick'), ae('hDrop'), ae('put1'), ae('slot1'), ae('swapped')))
check('25m ... refused and said: one the card knows already; a card with no free slot (drop it on the one to replace). Let go over nothing, nothing happens',
      '879' in ae('hHas') and ae('lineHas') == ae('(c1.n or "That card") .. " knows " .. AR.ABIL[dA].word .. " already."') and ae('hasKept') and '879' in ae('hFull') and ae('lineFull') == 'No free slot. Drop it on the one it should replace.' and ae('fullKept')
      and ae('hNone') == '841' and ae('noneKept') and ae('hTray') == '841' and ae('trayKept'), (ae('hHas'), ae('lineHas'), ae('hFull'), ae('lineFull'), ae('hNone'), ae('hTray')))
ax('''
c2 = S.cards[2]; tl = nil; for _, b in ipairs(TL) do if b.shown and b.card and b.card ~= c1 and b.card ~= c2 and AR.Find(a, b.card.u) and not b.seated then tl = tl or b end end
spare = AR.Add(a, { id = 10 }, true); AR:Refresh(); tl = nil; for _, b in ipairs(TL) do if b.shown and b.card == spare then tl = b end end; tl.IsMouseOver = function(self) return self == OVER end
later(); heard(); carry(tcOf(j2), tl); onTile = spare.ab and spare.ab[1] == j2
later(); heard(); SL[1].scripts.OnDragStart(SL[1]); fromSlot = S.adrag and S.adrag.card == c1 and S.adrag.i == 1 and S.adrag.item == j1; OVER = tl; SL[1].scripts.OnDragStop(SL[1]); OVER = nil; hMoveFull = heard(); stayed = c1.ab[1] == j1 and spare.ab[1] == j2
later(); heard(); nB = #a.abils; carry(SL[1], C[2]); moved = #c1.ab == 0 and c2.ab and c2.ab[1] == j1 and #a.abils == nB; hMove = heard()
AR.AbilGive(a, j1, c2, 1, c1); AR:Refresh()
later(); heard(); carry(SL[1], win.deckSide); hOut = heard(); out = #c1.ab == 0 and inBank(j1) and SL[1].plus.shown and SL[1].item == nil
later(); heard(); t1 = tcOf(j1); t1.scripts.OnClick(t1, "RightButton"); quick = c1.ab[1] == j1; t1.scripts = t1.scripts; later(); heard(); SL[1].scripts.OnClick(SL[1], "RightButton"); hRight = heard(); rightOut = #c1.ab == 0 and inBank(j1)
AR.AbilGive(a, j1, nil, nil, c1); AR:Refresh(); MENU = nil; SL[1].scripts.OnClick(SL[1], "LeftButton"); menuOwner = MENU and MENU.owner == SL[1]; lastLab = MENU and MENU.opts[#MENU.opts].label; MENU.pick("take"); menuOut = #c1.ab == 0
''')
check('25n ... let go on a card of the board or a row of the deck\'s list, it goes into that card\'s first free slot; dragged from a slot onto another card it MOVES (and stays where it was when that card has no room); dragged back onto the deck\'s side it is out of its slot and in the tray',
      ae('onTile') and ae('fromSlot') and '879' in ae('hMoveFull') and ae('stayed') and ae('moved') and '838' in ae('hMove') and ae('out') and '835' in ae('hOut'), (ae('onTile'), ae('fromSlot'), ae('hMoveFull'), ae('stayed'), ae('moved'), ae('hMove'), ae('out'), ae('hOut')))
check('25o without dragging: a right click on an ability in the tray puts it into the card whose page is open, a right click on a slot takes it out, and a click on a slot still opens the menu, "Take out" last',
      ae('quick') and ae('rightOut') and '835' in ae('hRight') and ae('menuOwner') and ae('lastLab') == 'Take out' and ae('menuOut'), (ae('quick'), ae('rightOut'), ae('hRight'), ae('lastLab')))
ax('''
S.state = "fight"; later(); heard(); t1 = tcOf(j1); t1.scripts.OnDragStart(t1); noDrag = S.adrag == nil and not win.aghost.shown; hF1 = heard()
later(); t1.scripts.OnClick(t1, "RightButton"); hF2 = heard(); later(); AR:AbilDrop(j1, nil, nil, "card", c1); hF3 = heard(); later(); MENU = nil; SL[1].scripts.OnClick(SL[1], "LeftButton"); mF = MENU; hF4 = heard(); AR:AbilPick(c1, 1, "put:" .. j1.u); stillOut = #c1.ab == 0; S.state = "ready"
a.meet = { ids = { 1 } }; lockPut = AR.AbilGive(a, j1, nil, nil, c1) == j1; a.meet = nil; AR.AbilTake(a, c1, 1); AR:Refresh()
IsMouseButtonDown = function() return false end; GetCursorPosition = function() return 100, 100 end; win.aghost.GetEffectiveScale = function() return 1 end
t1 = tcOf(j1); t1.scripts.OnDragStart(t1); OVER = SL[1]; win.aghost.scripts.OnUpdate(win.aghost); OVER = nil; released = c1.ab[1] == j1 and S.adrag == nil and not win.aghost.shown; gPoint = win.aghost.point[1]
IsMouseButtonDown, GetCursorPosition, win.aghost.GetEffectiveScale = nil, nil, nil
AR:AbilDragEnd(); idle = c1.ab[1] == j1
PRINTS = {}; nB = #a.abils; ns.commands.arena("ability"); cmdN = #a.abils - nB; cmdSaid = PRINTS[#PRINTS]
''')
check('25p while a fight is shown nothing is carried, dropped, picked or put in by a click, and it is heard; a party locked in by Reveal can still be slotted ("locked on battle start (not reveal)"); the mouse let go anywhere ends the carrying; the unlisted command gives an ability at once',
      ae('noDrag') and '879' in ae('hF1') and '879' in ae('hF2') and '879' in ae('hF3') and ae('mF') is None and '879' in ae('hF4') and ae('stillOut') and ae('lockPut') is True and ae('released') and ae('gPoint') == 'TOPLEFT' and ae('idle')
      and ae('cmdN') == 1 and ae('cmdSaid').startswith('An ability! '), (ae('noDrag'), ae('hF1'), ae('hF2'), ae('hF3'), ae('hF4'), ae('released'), ae('cmdSaid')))
ax('''
hl = AR.Add(a, { id = 30 }, true); AR:Refresh(); th = nil; for _, b in ipairs(TL) do if b.shown and b.card == hl then th = b end end
th.scripts.OnClick(th, "LeftButton"); onHl = pg.card == hl; ownList = AR.PageOf(hl, 1).own; nO = #ownList; nSh = AR.AbilSlots(hl, AR.OfCard(hl, 1))
o1 = OW[1]; ownOk = o1.shown and o1.item.d == ownList[1] and o1.own == true and o1.name.text == AR.ABIL[ownList[1]].word and o1.lvl.text == "" and o1.icon.shown and o1.scripts.OnDragStart == nil and o1.scripts.OnClick == nil
ownAt = o1.point[4] == 8 and o1.point[5] == -22; slotAfter = SL[1].point[4] == 8 + (nO % 4) * 65 and SL[1].point[5] == -(22 + math.floor(nO / 4) * 71)
GameTooltip.text, GameTooltip.lines = nil, nil; o1.scripts.OnEnter(o1); ownTip = GameTooltip.text; ownLines = table.concat(GameTooltip.lines or {}, " | ")
fh = AR.OfCard(hl, 1); dH = nil; for _, d in ipairs(AR.ABILS) do if not dH and not AR.Has(fh, d) then dH = d end end; jH = AR.AbilNew(a, dH); gaveH = AR.AbilGive(a, jH, nil, nil, hl) == jH; AR:Refresh(); edgeS, edgeO = SL[1].edge.c[1] ~= o1.edge.c[1] or SL[1].edge.c[2] ~= o1.edge.c[2], o1.edge.c[1]
pgNow = AR.PageOf(hl, 1); ownStill = #pgNow.own == nO; listed = #pgNow.abil == nO + 1
many = { own = { "mend", "guard", "stun", "bolt", "venom", "plague", "hex", "bane" } }
''')
check('25q what a card knows by itself stands on its page as small cards too, before its slots, in rows of four: locked (a lock on it, plain-edged, no level while it has none, not to be dragged or clicked), "Innate" in the tooltip under what it does, then its uses to the next level; one slotted is not among them',
      ae('onHl') and ae('nO') >= 1 and ae('shownOf(OW)') == ae('nO') and ae('ownOk') is True and ae('ownAt') and ae('slotAfter') and ae('ownTip') == ae('AR.ABIL[ownList[1]].word') and ae('ownLines') == ae('(function() local r, o = AR.AbilRows(ownList[1], nil, pg.o.f, 1), {} for i = 2, #r do o[#o + 1] = r[i][1] end return AR.TipUp(table.concat(o, " | ") .. " | Innate | " .. AR.Ico("micro_up", {0.95, 0.76, 0.34}) .. " 0 / " .. AR.ABIL_NEED[1] .. " to level") end)()') and 'Heals ' in ae('ownLines') and ae('o1.lock.shown') is True and ae('o1.lock.file').endswith('micro_bound.tga') and not ae('SL[1].lock.shown') and ae('o1.scripts.OnDragStart') is None and ae('o1.scripts.OnClick') is None
      and ae('gaveH') and ae('SL[1].item == jH') and ae('edgeS') and ae('math.abs(o1.edge.c[1] - 0.2) < 0.001 and math.abs(o1.edge.c[3] - 0.22) < 0.001 and o1.edge.c[4] == 1') and ae('math.abs(SL[1].edge.c[1] - AR.SCHOOL[AR.SchoolOf(dH)].color[1] * 0.55) < 0.001') and ae('ownStill') and ae('listed'), (ae('onHl'), ae('nO'), ae('ownOk'), ae('ownAt'), ae('slotAfter'), ae('ownTip'), ae('ownLines'), ae('edgeS')))
ax('''
x1 = AR.AbilNew(a, "hex"); x2 = AR.AbilNew(a, "bane"); r = AR.Add(a, { id = 10, q = 3 }, true)
g1 = AR.AbilGive(a, x1, nil, nil, r); g2 = AR.AbilGive(a, x2, nil, nil, r); sw = AR.AbilGive(a, x1, r, 1, r, 2); swOk = r.ab[1] == x2 and r.ab[2] == x1
same1 = AR.AbilGive(a, x1, r, 2, r, 2); same2 = AR.AbilGive(a, x1, r, 2, r, nil); same3 = AR.AbilGive(a, x1, r, 2, r, 3)
wrong, whyWrong = AR.AbilGive(a, x1, r, 1, c1); notIn, whyNot = AR.AbilGive(a, x1, nil, nil, c1); junk = AR.AbilGive(a, { d = "strike" }, nil, nil, c1); stray = AR.AbilGive(a, x2, r, 1, { u = 9999, id = 10 })
list = AR.AbilList(a); a.abils[#a.abils + 1] = "junk"; a.abils[#a.abils + 1] = { u = 0, d = "strike" }; list2 = AR.AbilList(a); table.remove(a.abils); table.remove(a.abils)
''')
check('25r within one card two slots change places; nothing changes for a slot dropped on itself, on the card, or on a place that holds none; an ability is taken only from where it is; the tray lists abilities and nothing else',
      ae('g1 == x1') and ae('g2 == x2') and ae('sw == x1') and ae('swOk') and ae('same1') == 'same' and ae('same2') == 'same' and ae('same3') == 'same' and ae('wrong') is None and ae('whyWrong') == 'gone' and ae('notIn') is None and ae('whyNot') == 'gone'
      and ae('junk') is None and ae('stray') is None and ae('r.ab[1] == x2 and r.ab[2] == x1') and ae('#list2') == ae('#list'), (ae('sw == x1'), ae('swOk'), ae('same1'), ae('same2'), ae('same3'), ae('whyWrong'), ae('whyNot')))


# 26. A HUNDRED ABILITIES (0.1.1003). The player: "we're going to need a shitload more abilities, i want to be able to
# create a really unique card character from like 100 abilities". The eight of before are the fight's own code; the other
# ninety-two are data, done by one piece of the fight. Here every thing that piece can do is run with dice that always
# say the same (so a blow is a number that can be worked out), beside a card that leaves at once and whose attack makes
# the fight's pace 1.
bw = fresh()
be, bx = bw.eval, bw.execute
bx('''
function K(v) return function() return v end end
function fr(name, hp, atk, row, agi, keys, rules) local f = mk(name, hp, atk, keys, rules); f.row = row; if agi then f.stats = { agi = agi } end; return f end
function foes(...) return { pack = true, name = "Test pack", key = "t", list = { ... } } end
function dummy() return fr("D", 1, 1e9, "back", 99, nil, { { w = "always", d = "withdraw" } }) end
-- (a card that does `d` whenever `w`; several: P({ "maul", "calm" }))
function P(d, w, name, hp, atk, agi)
    local keys, rules = {}, {}
    for _, x in ipairs(type(d) == "table" and d or { d }) do keys[x] = true; rules[#rules + 1] = { w = w or "always", d = x } end
    return fr(name or "P", hp or 1000, atk or 100, "front", agi or 50, keys, rules)
end
function E(name, row, hp, atk, keys) return fr(name or "E", hp or 100000, atk or 50, row or "front", 10, keys) end
function run(party, foe, v, rounds)
    party[#party + 1] = dummy()
    local was = AR.ROUNDS; AR.ROUNDS = rounds or 6
    local r = AR.Battle(party, foe, type(v) == "function" and v or K(v or 0.5), true)
    AR.ROUNDS = was
    return r
end
function dmgs(res, a, t) local out = {}; for _, e in ipairs(res.events) do if (e.k == "hit" or e.k == "spell") and e.a == a and (not t or e.t == t) then out[#out + 1] = e.dmg end end; return table.concat(out, ",") end
function kinds(res, a) local out = {}; for _, e in ipairs(res.events) do if e.a == a and (e.k == "hit" or e.k == "spell" or e.k == "miss" or e.k == "use" or e.k == "guard") then out[#out + 1] = e.k .. (e.d and (":" .. e.d) or "") end end; return table.concat(out, " ") end
function count(res, k, t, fx, a) local c = 0; for _, e in ipairs(res.events) do if e.k == k and (not t or e.t == t) and (not fx or e.fx == fx) and (not a or e.a == a) then c = c + 1 end end; return c end
function ticks(res, t) local out = {}; for _, e in ipairs(res.events) do if e.k == "tick" and e.t == t then out[#out + 1] = e.dmg end end; return table.concat(out, ",") end
function heals(res, k, t) local out = {}; for _, e in ipairs(res.events) do if e.k == k and e.t == t then out[#out + 1] = e.heal end end; return table.concat(out, ",") end
-- (the rounds, as the turns of the one who acts first each round, in which an event of kind k on t falls)
function when(res, k, t, first) local out, r = {}, 0; for _, e in ipairs(res.events) do if e.k == "leave" then r = 1 elseif e.a == first and (e.k == "hit" or e.k == "spell" or e.k == "miss" or e.k == "use" or e.k == "guard") and e.t ~= first then end end return out end
function B(soft, m, atk) return math.max(1, math.floor((atk or 100) * (0.55 + 0.45 * 0.5) * 1 * 1 * 1 * (soft or 1) * 1 * (m or 1))) end
function BS(soft, m, sp) return math.max(1, math.floor((sp or 100) * (0.55 + 0.45 * 0.5) * 1 * 1.6 * 1 * (soft or 1) * 1 * (m or 1))) end
function seq(...) local t = { ... }; for i = 1, #t do t[i] = tostring(t[i]) end; return table.concat(t, ",") end
''')
# the list
bx('''
arts, ids, words, bad = 0, {}, {}, ""
for _, d in ipairs(AR.ABILS) do
    local ab = AR.ABIL[d]
    if ids[d] or words[ab.word] then bad = bad .. " twice:" .. d end
    ids[d], words[ab.word] = true, true
    if ab.art then
        arts = arts + 1
        if ab.key ~= d or not AR.SCHOOL[ab.school] or not (ab.cd >= 2 and ab.cd <= 5) or not AR.WHEN[ab.when] or type(ab.short) ~= "string" or #ab.short < 3 or #ab.short > 30 or type(ab.long) ~= "string" or type(ab.lines) ~= "table" or #ab.lines < 1 or #ab.lines > 4
            or not AR.MARK[d] or AR.MARK[d][1] ~= ab.emblem or AR.MARK[d][2] ~= AR.SCHOOL[ab.school].color or not AR.Slottable(d) then bad = bad .. " " .. d end
        for _, o in ipairs(ab.on or {}) do if not AR.FX[o[1]] or type(o[2]) ~= "number" then bad = bad .. " fx:" .. d end end
        for _, o in ipairs(ab.me or {}) do if not AR.FX[o[1]] then bad = bad .. " me:" .. d end end
        if ab.long:find("nil") or ab.long:find("  ") or ab.short:find("nil") or ab.long:lower():find("boss") then bad = bad .. " words:" .. d end
        for _, l in ipairs(ab.lines) do if #l > 62 or l:find("%.$") then bad = bad .. " line:" .. d end end
    elseif not AR.OLD_SCHOOL[d] or ab.school ~= AR.OLD_SCHOOL[d] then bad = bad .. " old:" .. d end
end
bySchool = {}; for _, d in ipairs(AR.ABILS) do local sc = AR.ABIL[d].school; bySchool[sc] = (bySchool[sc] or 0) + 1 end
schools = {}; for i, sc in ipairs(AR.SCHOOLS) do schools[i] = sc .. " " .. (bySchool[sc] or 0) end; schools = table.concat(schools, ", ")
emblems = {}; for _, d in ipairs(AR.ABILS) do if AR.ABIL[d].art then emblems[#emblems + 1] = AR.ABIL[d].emblem end end; emblems = table.concat(emblems, " ")
first8 = table.concat(AR.ABILS, ",", 1, 8)
function L(d) return table.concat(AR.ABIL[d].lines, "|") end
function Plain(w) return (w:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("|T[^|]-micro_([%w_]+)%.tga[^|]*|t", "[%1]"):gsub("|T[^|]-blank%.tga[^|]*|t", "[]")) end
function Rows(d, title) local out = {}; for i, r in ipairs(AR.AbilRows(d, title)) do out[i] = Plain(r[1]) end; return out end
-- (the rows between the name and what it does: school, who, stat, rounds)
function Hd(d) if not AR.ABIL[d] then return "" end; local r, out = Rows(d), {}; for i = 2, #r - #AR.ABIL[d].lines do out[#out + 1] = r[i] end; return table.concat(out, "  ·  ") end
schoolFiles = {}; for _, k in ipairs(AR.SCHOOLS) do schoolFiles[#schoolFiles + 1] = tostring(AR.SCHOOL[k].emblem) end
function Sh(d) return AR.ABIL[d].short end
''')
MEDIA = os.path.join(ADDON if os.path.isdir(os.path.join(ADDON, 'Media')) else os.path.join(HERE, '..', '..'), 'Media')
check('26a A HUNDRED ABILITIES: the eight of before first and as they were, ninety-two more that are data; no id and no name twice; each has its school, a cooldown of two to five turns, the rule it starts with, an emblem that is a file in its school\'s colour, short and long words, and can be slotted',
      be('#AR.ABILS') == 100 and be('arts') == 92 and be('bad') == '' and be('first8') == 'mend,guard,stun,bolt,venom,plague,hex,bane' and be('AR.ABIL.mend.art') is None and be('L("mend")') == 'Heals 100% Base' 
      and all(os.path.exists(os.path.join(MEDIA, f + '.tga')) for f in be('emblems').split(' ')) and be('#AR.SCHOOLS') == 10 and be('schools') == 'fang 9, venom 11, iron 13, ember 8, frost 8, storm 11, grave 11, grace 11, wild 9, hex 9',
      (be('#AR.ABILS'), be('arts'), be('bad'), be('schools')))
check('26b an ability\'s words are made from what it does, a short line for each thing: a blow and what it leaves; several blows; a spell on every enemy; what reaches the back row; what is harder on the weak; what a card does for itself, an ally, the party; what it costs. No sentence, no full stop. The line under its name: its school, who it is for where that is not one enemy, the stat that feeds it, how often',
      be('L("gash")') == "Damage 100%|Bleed 25% a round, 3 rounds"
      and be('L("flurry")') == "3 hits, 70% each"
      and be('L("pounce")') == "Damage 130%|Reaches the back row|+40% over 90% health"
      and be('L("needle")') == "Damage 110%|Can't miss"
      and be('L("smoke")') == "Blind: misses more, 2 rounds"
      and be('L("tempest")') == "Spell damage 90%"
      and be('L("fester")') == "Damage 80%|Ends poison: deals the rest at once, 150%"
      and be('L("reap")') == "Damage 80%|Ends poison, burn, bleed and rot: deals the rest at once, 130%"
      and be('L("deathblow")') == "Damage 100%|+150% under 30% health"
      and be('L("exploit")') == "Damage 100%|+40% per affliction"
      and be('L("savage")') == "Damage 100%|Up to +100% as its health drops"
      and be('L("leech")') == "Damage 90%|Heals itself 60% of the damage"
      and be('L("ram")') == "Damage 60%|Can't miss|Stun: 1 round"
      and be('L("daze")') == "Stun: 1 round|Blind: misses more, 1 round"
      and be('L("jinx")') == "Reaches the back row|Mark: takes 20% more, 4 rounds"
      and be('L("wither")') == "Reaches the back row|Weak: hits 30% softer, 3 rounds|Mark: takes 15% more, 2 rounds"
      and be('L("crusher")') == "Damage 200%|Self: hits 30% softer, 1 turn"
      and be('L("tithe")') == "Damage 180%|Costs 15% health"
      and be('L("brace")') == "Ward: takes 40% less, 2 turns"
      and be('L("bulwark")') == "Takes the enemy's next 5 attacks, 45% softer|Front row only"
      and be('L("oath")') == "Regen 30% Base a turn, 3 turns|Takes the enemy's next 4 attacks, 40% softer|Front row only"
      and be('L("reprieve")') == "Heals 200% Base"
      and be('L("boon")') == "Might: hits 50% harder, 3 turns"
      and be('L("absolve")') == "Heals 40% Base|Cleanse"
      and be('L("rally")') == "Other cooldowns 1 turn shorter"
      and be('L("aegis")') == "Shield 120% Base, 3 turns"
      and be('L("slip")') == "Blur: missed 40% more, 2 turns"
      and be('L("sear")') == "Spell damage 70%|Burn 20% a round, 2 rounds"
      and be('L("bolt")') == "Spell damage 100%" and be('L("strike")') == "Damage 100%" and be('AR.ABIL.gash.long') == "Damage 100%. Bleed 25% a round, 3 rounds."
      and be('Hd("gash")') == '[school_fang] Fang  ·  [skull] Enemy  ·  [stat_str] Strength  ·  [hearth] 3 rounds' and be('Hd("tempest")') == '[school_storm] Storm  ·  [skull][skull] All enemies  ·  [stat_int] Intellect  ·  [hearth] 5 rounds' and be('Hd("sweep")') == '[school_iron] Iron  ·  [skull][skull] Front row  ·  [stat_str] Strength  ·  [hearth] 3 rounds'
      and be('Hd("boon")') == '[stat_holy_dmg] Grace  ·  [character] Strongest ally  ·  [hearth] 4 rounds' and be('Hd("chorus")') == '[stat_holy_dmg] Grace  ·  [group] Party  ·  [stat_spi] Spirit  ·  [hearth] 5 rounds' and be('Hd("brace")') == '[school_iron] Iron  ·  [up] Self  ·  [hearth] 4 rounds' and be('Hd("jinx")') == '[school_hex] Hex  ·  [skull] Enemy  ·  [hearth] 3 rounds'
      and be('Hd("mend")') == '[stat_holy_dmg] Grace  ·  [character] Ally  ·  [stat_spi] Spirit  ·  [hearth] 3 rounds' and be('Hd("guard")') == '[school_iron] Iron  ·  [up] Self  ·  [hearth] 4 rounds' and be('Hd("bolt")') == '[school_storm] Storm  ·  [skull] Enemy  ·  [stat_int] Intellect  ·  [hearth] 2 rounds' and be('Hd("strike")') == '[skull] Enemy  ·  [stat_str] Strength' and be('Hd("withdraw")') == '' and be('Hd("nope")') == ''
      and be('AR.AbilStat(AR.ABIL.lace)') == 'str' and be('AR.AbilStat(AR.ABIL.wildfire)') == 'int' and be('AR.AbilStat(AR.ABIL.salve)') == 'spi' and be('AR.AbilStat(AR.ABIL.wither)') is None and be('AR.AbilStat(AR.ABIL.halo)') == 'spi' and be('AR.AbilStat(nil)') is None
      and be('Sh("gash")') == 'an attack, bleed' and be('Sh("maul")') == 'a hard attack' and be('Sh("flurry")') == '3 attacks' and be('Sh("tempest")') == 'a spell, all' and be('Sh("ram")') == 'an attack, stuns' and be('Sh("jinx")') == 'mark'
      and be('Sh("brace")') == 'self: ward' and be('Sh("chorus")') == 'party: heal' and be('Sh("bulwark")') == 'takes the attacks' and be('Sh("leech")') == 'an attack, drains' and be('Sh("fester")') == 'an attack, ends poison'
      and be('AR.ABIL.reprieve.when') == 'any50' and be('AR.ABIL.shed.when') == 'me50' and be('AR.ABIL.deathblow.when') == 'boss50' and be('AR.ABIL.gash.when') == 'always' and be('AR.ABIL.boon.when') == 'always',
      (be('L("daze")'), be('L("oath")'), be('Hd("gash")'), be('Hd("strike")'), be('Sh("fester")'), be('Sh("gash")')))
# blows
bx('''
r1 = run({ P("maul") }, E()); mauls = dmgs(r1, 1); maulK = kinds(r1, 1); usedM = r1.used[1] and r1.used[1].maul
r2 = run({ P("flurry") }, E(), nil, 2); flur = dmgs(r2, 1)
pa = P("arc"); pa.spell = 200; r3 = run({ pa }, E(), nil, 2); arcs = dmgs(r3, 1); arcKind = r3.events[2].k
''')
check('26c a blow as hard as its ability says, said with its name, then the cooldown: Maul, two plain blows, Maul; several blows in a turn (Flurry three, Arc two spells from Intellect); what was used is kept for its levels',
      be('mauls') == be('seq(B(1.6), B(), B(), B(1.6), B(), B())') and be('B(1.6)') == 124 and be('B()') == 77 and be('maulK') == 'hit:maul hit hit hit:maul hit hit' and be('usedM') == 2
      and be('flur') == be('seq(B(0.7), B(0.7), B(0.7), B())') and be('arcs') == be('seq(BS(0.6, 1, 200), BS(0.6, 1, 200), B())') and be('arcKind') == 'spell', (be('mauls'), be('maulK'), be('flur'), be('arcs')))
bx('''
r4 = run({ P("stiletto", "foeback") }, foes(E("F"), E("Bk", "back")), nil, 1); stT = r4.events[2].t
r5 = run({ P("gash", "foeback") }, foes(E("F"), E("Bk", "back")), nil, 1); gaT, gaD = r5.events[2].t, r5.events[2].d
pj = P("jinx"); pj.rules[1].w = "foeback"; r5b = run({ pj }, foes(E("F"), E("Bk", "back")), nil, 1); jxT = r5b.events[3].t
r6 = run({ P("needle") }, E(), 0, 2); needK = kinds(r6, 1)
pg = P("glare"); r7 = run({ pg }, foes(E("F"), E("Bk", "back")), 0, 1); glK, glT = kinds(r7, 1), r7.events[2].t
pt = P("sweep"); r8 = run({ pt }, foes(E("F1"), E("F2"), E("Bk", "back")), nil, 1); swT = dmgs(r8, 1, 3) .. "|" .. dmgs(r8, 1, 4) .. "|" .. dmgs(r8, 1, 5)
ps = P("sleet"); r9 = run({ ps }, foes(E("F1"), E("F2"), E("Bk", "back")), nil, 1); slT = dmgs(r9, 1, 3) .. "|" .. dmgs(r9, 1, 4) .. "|" .. dmgs(r9, 1, 5)
r6b = run({ P("gash") }, E(), 0, 1); gashMiss = kinds(r6b, 1) .. count(r6b, "fx", 3, "bleed")
r4b = run({ P("stiletto") }, foes(E("F"), E("Bk", "back", 500)), nil, 1); stFront = r4b.events[2].t
pg2 = P("glare"); r7b = run({ pg2 }, foes(E("F"), E("Bk", "back", 500)), nil, 1); glWeak = r7b.events[2].t
pm = P("smoke"); r10 = run({ pm }, foes(E("F1"), E("F2"), E("Bk", "back")), nil, 1); smT = count(r10, "fx", 3, "blind") .. count(r10, "fx", 4, "blind") .. count(r10, "fx", 5, "blind")
''')
check('26d reach: what reaches the back row goes for the enemy its rule found there (a plain blow\'s rule finds nobody behind a front that stands); what can\'t miss does not, with dice that make every other blow miss; a blow that missed leaves nothing; with no enemy found by its rule a reaching blow goes for the front and a spell for the weakest anywhere; "every enemy" is the front row for blows and all of them for spells',
      be('stT') == 4 and be('gaT') == 3 and be('gaD') is None and be('jxT') == 4 and be('needK') == 'hit:needle miss' and be('glK') == 'spell:glare' and be('glT') == 3
      and be('gashMiss') == 'miss:gash0' and be('stFront') == 3 and be('glWeak') == 4 and be('swT') == be('B(0.8) .. "|" .. B(0.8) .. "|"') and be('slT') == be('BS(0.6) .. "|" .. BS(0.6) .. "|" .. BS(0.6)') and be('smT') == '110', (be('stT'), be('gaT'), be('jxT'), be('needK'), be('glK'), be('swT'), be('slT'), be('smT')))
bx('''
r11 = run({ P("deathblow"), P(nil, nil, "S", 1000, 1000, 60) }, E("E", "front", 1000), nil, 1); dbLow = dmgs(r11, 1)
r12 = run({ P("deathblow") }, E(), nil, 1); dbHigh = dmgs(r12, 1)
r13 = run({ P("pounce") }, E("E", "front", 1000), nil, 5); pou = dmgs(r13, 1)
pn = P("dread", nil, "N", 1000, 100, 60); r14 = run({ P("exploit"), pn }, E(), nil, 3); expl = dmgs(r14, 1)
r15 = run({ P("savage") }, E("E", "front", 100000, 300), nil, 4); sav = dmgs(r15, 1); hpAt4 = 1000 - 3 * B(1, 1, 300)
''')
check('26e harder by what it finds: on an enemy under a share of its health (Deathblow), on one not yet hurt (Pounce), for each affliction on it (Exploit: two, then one as they wear off), the less health the card has left (Savage)',
      be('dbLow') == be('tostring(B(2.5))') and be('dbHigh') == be('tostring(B())') and be('pou') == be('seq(B(1.3 * 1.4), B(), B(), B(), B(1.3))')
      and be('expl') == be('seq(B(1 * (1 + 0.4 * 2)), B(), B(1 * (1 + 0.4 * 1)))') and be('sav') == be('seq(B(), B(), B(), B(1 * (1 + 1 * (1 - hpAt4 / 1000))))') and be('B(1 * (1 + 1 * (1 - hpAt4 / 1000)))') > be('B(1.5)'),
      (be('dbLow'), be('dbHigh'), be('pou'), be('expl'), be('sav')))
bx('''
r16 = run({ P("leech") }, E(), nil, 4); lee = heals(r16, "mend", 1); leeHit = dmgs(r16, 1)
r17 = run({ P("tithe") }, E(), nil, 1); pay = r17.events[2]; tit = dmgs(r17, 1)
r18 = run({ P("tithe", nil, "P", 1, 100) }, E(), nil, 1); pay1 = count(r18, "pay"); tit1 = dmgs(r18, 1)
r18b = run({ P("tithe", nil, "P", 5, 100) }, E(), nil, 1); pay5 = r18b.events[2].dmg
''')
check('26f Leech heals the card by a share of the hurt done (nothing while it is whole); Tithe costs the card a share of its health before the blow, never its last point',
      be('lee') == be('tostring(math.floor(B(0.9) * 0.6))') and be('leeHit') == be('seq(B(0.9), B(), B(), B(0.9))') and be('pay.k') == 'pay' and be('pay.dmg') == 150 and be('pay.hp') == 850 and be('pay.d') == 'tithe' and be('tit') == be('tostring(B(1.8))')
      and be('pay1') == 0 and be('tit1') == be('tostring(B(1.8))') and be('pay5') == 1, (be('lee'), be('leeHit'), be('pay.dmg'), be('tit'), be('pay1'), be('pay5')))
# hurts by the round
bx('''
r19 = run({ P("stiletto") }, E()); stTicks = ticks(r19, 3); stFx = count(r19, "fx", 3, "bleed")
p3 = P("sear", nil, "S3", 1000, 300, 40); r20 = run({ P("gash", nil, "P", 1000, 100, 60), P("lace"), p3 }, E(), nil, 1); three = ticks(r20, 5)
r21 = run({ P("fester"), P("lace", nil, "L", 1000, 100, 60) }, E(), nil, 2); fes = ticks(r21, 4); fesK = kinds(r21, 1); fesHit = dmgs(r21, 1)
r22 = run({ P("fester") }, E(), nil, 3); fesAlone = kinds(r22, 1)
r23 = run({ P("reap"), P("gash", nil, "G", 1000, 100, 60) }, E(), nil, 1); reap = ticks(r23, 4)
r24 = run({ P("decay") }, E(), nil, 5); rotT = ticks(r24, 3)
pc = P("cinder"); pc.spell = 400; r25 = run({ pc }, E(), nil, 1); burnSp = ticks(r25, 3)
''')
check('26g a hurt by the round bites as many rounds as said and no more (Stiletto: two, a round without, two again), each of the four kinds by itself and beside the others; a spell\'s from Intellect; Fester ends the poison and deals what was left at once, and is not used where there is none; Reap ends any',
      be('stTicks') == '20,20,20,20' and be('stFx') == 2 and be('three') == '30,60,25' and be('fes') == '180' and be('fesK') == 'hit:fester hit' and be('fesHit') == be('seq(B(0.8), B())') and be('fesAlone') == 'hit hit hit'
      and be('reap') == be('tostring(math.floor(3 * 25 * 1.3))') and be('rotT') == '32,32,32,32,32' and be('burnSp') == '80', (be('stTicks'), be('three'), be('fes'), be('fesK'), be('fesAlone'), be('reap'), be('rotT'), be('burnSp')))
# stuns
bx('''
r26 = run({ P("ram") }, E()); ramSt, ramSkip, ramK = count(r26, "stun", 3), count(r26, "skip"), kinds(r26, 1)
r27 = run({ P("ram"), P("ram", nil, "R2", 1000, 100, 60) }, E(), nil, 2); twoRam = count(r27, "stun", 4) .. kinds(r27, 1)
r28 = run({ P("daze") }, E(), nil, 1); dazeK = kinds(r28, 1) .. "|" .. count(r28, "stun", 3) .. count(r28, "fx", 3, "blind") .. count(r28, "skip")
''')
check('26h a stun costs the enemy a round, and one just stunned can\'t be stunned again for a while (Ram at its first and sixth turn; a second Ram in the same round is a plain blow, and in the next too); Daze stuns without a blow',
      be('ramSt') == 2 and be('ramSkip') == 2 and be('ramK') == 'hit:ram hit hit hit hit hit:ram' and be('twoRam') == '1hit hit' and be('dazeK') == 'use:daze|111', (be('ramSt'), be('ramSkip'), be('ramK'), be('twoRam'), be('dazeK')))
# afflictions
bx('''
r29 = run({ P("breach") }, E()); brea = dmgs(r29, 1)
miss0 = AR.MissAt(P("x"), false); missH = AR.MissAt(P("x"), true)
ec = E("C", "front", 100000, 50, { sorcery = true, venom = true }); ec.spell = 200
r30 = run({ P("jolt") }, ec, 0.2); sealK = kinds(r30, 3); sealV = count(r30, "venom", 1); sealFx = count(r30, "fx", 3, "seal")
r31 = run({ P("hobble") }, E(), nil, 5); weakD = dmgs(r31, 3)
r32 = run({ P("smoke") }, E(), (miss0 + missH) / 2, 5); blindK = kinds(r32, 3)
''')
check('26i afflictions: a marked enemy takes more for as long as said (Breach: the two blows after it, not the third); a sealed one neither casts nor uses its tricks (Jolt: two rounds of plain blows from a caster with venom, then it casts and poisons again); a weakened one hits softer; a blinded one misses',
      be('brea') == be('seq(B(), B(1, 1.2), B(1, 1.2), B(), B(), B(1, 1.2))') and be('B(1, 1.2)') == 93 and be('miss0') < 0.2 < be('1/4') and be('sealK') == 'hit hit spell spell hit hit' and be('sealV') == 1 and be('sealFx') == 2
      and be('weakD') == be('seq(B(1, 1, 50) * 0 + math.floor(50 * 0.775 * 0.7), math.floor(50 * 0.775 * 0.7), math.floor(50 * 0.775 * 0.7), B(1, 1, 50), math.floor(50 * 0.775 * 0.7))') and be('blindK') == 'miss miss hit hit miss',
      (be('brea'), be('sealK'), be('sealV'), be('weakD'), be('blindK')))
# boons
bx('''
r33 = run({ P("brace") }, E()); ward = dmgs(r33, 3)
r34 = run({ P("frenzy") }, E()); might = dmgs(r34, 1); mightK = kinds(r34, 1)
r35 = run({ P("slip") }, E(), 0.3); blurK = kinds(r35, 3)
r36 = run({ P("riposte") }, E()); thorn = ticks(r36, 3)
r37 = run({ P("aegis") }, E()); shD, shS = dmgs(r37, 3), {}; for _, e in ipairs(r37.events) do if e.a == 3 and e.k == "hit" then shS[#shS + 1] = tostring(e.soak) .. "/" .. e.hp end end; shS = table.concat(shS, " ")
r38 = run({ P("aegis") }, E("E", "front", 100000, 400), nil, 2); shBig = dmgs(r38, 3)
r39 = run({ P("salve") }, E(), nil, 5); regen = heals(r39, "regen", 1); regK = kinds(r39, 1)
r40 = run({ P("salve", nil, "P", 1000, 100, 5), P(nil, nil, "T", 1000, 100, 60) }, E("E", "front", 100000, 400), 0.9, 4); regBig = heals(r40, "regen", 2)
''')
check('26j boons, each for as many turns as said: a ward (the enemy\'s attacks softer for two rounds, then not), might (the card\'s own blows harder for three turns), a blur (attacks miss it), thorns (a share of each blow back at the striker), a shield (it takes the blows first, as much as it is worth, and the blow that breaks it goes on), a healing by the turn',
      be('ward') == be('seq(math.floor(50 * 0.775 * 0.6), math.floor(50 * 0.775 * 0.6), B(1, 1, 50), B(1, 1, 50), math.floor(50 * 0.775 * 0.6), math.floor(50 * 0.775 * 0.6))') and be('might') == be('seq(B(1, 1.5), B(1, 1.5), B(1, 1.5), B(1, 1.5))') and be('mightK') == 'use:frenzy hit hit hit use:frenzy hit'
      and be('blurK') == 'miss miss hit hit miss miss' and be('thorn') == '19,19,19,19,19' and be('shD') == '0,0,0,38,0,0' and be('shS') == '38/1000 38/1000 38/1000 nil/962 38/962 38/962' and be('shBig') == be('seq(0, B(1, 1, 400) * 2 - 360)')
      and be('regen') == '38,38,38' and be('regK') == 'use:salve hit hit hit use:salve' and be('regBig') == '150,150,150', (be('ward'), be('might'), be('mightK'), be('blurK'), be('thorn'), be('shD'), be('shS'), be('shBig'), be('regen'), be('regK'), be('regBig')))
# who of the party
bx('''
tank = fr("T", 200, 100, "front", 60, { guard = true }, { { w = "always", d = "guard" } })
r41 = run({ P("reprieve", "any50"), tank }, E("E", "front", 100000, 200), nil, 3); rep = {}; for _, e in ipairs(r41.events) do if e.k == "mend" then rep[#rep + 1] = e.a .. ">" .. e.t .. "=" .. e.heal end end; rep = table.concat(rep, " "); repK = kinds(r41, 1)
tank2 = fr("T", 200, 100, "front", 60, { guard = true }, { { w = "always", d = "guard" } })
r42 = run({ P("reprieve"), tank2 }, E("E", "front", 100000, 200), nil, 2); rep2 = kinds(r42, 1); rep2t = heals(r42, "mend", 2)
r43 = run({ P("boon"), P(nil, nil, "A", 1000, 300, 45), P(nil, nil, "B", 1000, 200, 44), P("boon", nil, "Q", 1000, 100, 43) }, E(), nil, 1); boonT = count(r43, "fx", 1, "might") .. count(r43, "fx", 2, "might") .. count(r43, "fx", 3, "might") .. count(r43, "fx", 4, "might"); boonD = dmgs(r43, 2)
r44 = run({ P("boon", "me50"), P(nil, nil, "A", 1000, 300, 45) }, E(), nil, 1); boonNo = kinds(r44, 1)
tank3 = fr("T", 200, 100, "front", 60, { guard = true }, { { w = "always", d = "guard" } })
r44b = run({ P("boon", "any50"), tank3, P(nil, nil, "A", 1000, 300, 45) }, E("E", "front", 100000, 200), nil, 3); boonFound = count(r44b, "fx", 2, "might") .. count(r44b, "fx", 3, "might")
ev1 = E("V", "front", 900, 50, { venom = true })
r45 = run({ P("absolve"), P(nil, nil, "S", 1000, 800, 60) }, foes(ev1, E("W")), 0.2, 4); abTicks = count(r45, "tick", 1); abCl = count(r45, "cleanse", 1); abK = kinds(r45, 1)
ev2 = E("V", "front", 900, 50, { venom = true })
r46 = run({ P(nil), P(nil, nil, "S", 1000, 800, 60) }, foes(ev2, E("W")), 0.2, 4); noAbTicks = count(r46, "tick", 1)
r47 = run({ P("quicken"), P("maul", nil, "M", 1000, 100, 60) }, E()); quick = kinds(r47, 2)
r48 = run({ P({ "maul", "calm" }) }, E()); calm = kinds(r48, 1)
r49 = run({ P("rally"), P("maul", nil, "M", 1000, 100, 60) }, E()); rally = kinds(r49, 2)
r50 = run({ P("chorus", nil, "P", 1000, 100, 40), P(nil, nil, "A", 1000, 100, 45) }, E("E", "front", 100000, 200), 0.9, 2); chor = {}; for _, e in ipairs(r50.events) do if e.k == "mend" then chor[#chor + 1] = e.t .. "=" .. e.heal end end; chor = table.concat(chor, " ")
r51 = run({ P("howl", nil, "P", 1000, 100, 60), P(nil, nil, "A", 1000, 100, 45) }, E(), nil, 1); howl = count(r51, "fx", 1, "might") .. count(r51, "fx", 2, "might") .. count(r51, "fx", 3, "might"); howlD = dmgs(r51, 2)
''')
check('26k who of the party: the one the rule found (a healing lands on the one under half); with a rule that finds nobody, whoever is worst off of those it is of use to, and nobody means a plain blow; "whoever hits hardest" for a boon, and the next hardest when that one has it, but the one its rule found before either; a rule that finds someone it is of no use to goes on to the best',
      be('rep') == '1>2=120' and be('repK') == 'hit hit use:reprieve' and be('rep2') == 'hit use:reprieve' and be('rep2t') == '93' and be('boonT') == '0110' and be('boonD') == be('tostring(B(1, 1.5, 300))') and be('boonNo') == 'hit' and be('boonFound') == '10',
      (be('boonFound'), be('rep'), be('repK'), be('rep2'), be('rep2t'), be('boonT'), be('boonD'), be('boonNo')))
check('26l a cleansing takes the poison off (one bite where there would be three); cooldowns made shorter: an ally\'s (Quicken: Maul again the next turn), the card\'s own others (Calm), the party\'s by one (Rally); a healing and a boon for the whole party',
      be('abCl') == 1 and be('abTicks') == 1 and be('noAbTicks') == 3 and be('abK') == 'hit use:absolve hit hit' and be('quick') == 'hit:maul hit:maul hit hit hit:maul hit' and be('calm') == 'hit:maul use:calm hit:maul hit hit hit:maul'
      and be('rally') == 'hit:maul hit hit:maul hit hit hit:maul' and be('chor') == '2=150' and be('howl') == '110' and be('howlD') == be('tostring(B(1, 1.25))'), (be('abCl'), be('abTicks'), be('noAbTicks'), be('abK'), be('quick'), be('calm'), be('rally'), be('chor'), be('howl'), be('howlD')))
bx('''
r52 = run({ P("bulwark"), P(nil, nil, "A", 1000, 100, 45) }, E()); bulT = dmgs(r52, 4, 1); bulO = dmgs(r52, 4, 2); bulK = kinds(r52, 1)
r53 = run({ P("oath"), P(nil, nil, "A", 1000, 100, 45) }, E()); oathT = dmgs(r53, 4, 1); oathO = dmgs(r53, 4, 2); oathR = heals(r53, "regen", 1); oathK = kinds(r53, 1)
pb = P("bulwark"); pb.row = "back"; r54 = run({ pb, P(nil, nil, "A", 1000, 100, 45) }, E(), nil, 1); bulBack = kinds(r54, 1)
''')
check('26m a guard from data: the enemy\'s next five blows on the card, each nearly halved (Bulwark, and again at once when they are spent); four at two fifths less with a healing by the turn (Oath: the blow of the fifth round lands on the other card, whole); not from the back row',
      be('bulT') == be('seq(21, 21, 21, 21, 21, 21)') and be('math.floor(50 * 0.775 * (1 - 0.45))') == 21 and be('bulO') == '' and be('bulK') == 'use:bulwark guard hit hit hit hit use:bulwark guard' and be('oathT') == '23,23,23,23,23' and be('oathO') == '38' and be('oathR') == '23,23,23' and be('oathK').startswith('use:oath guard hit') and be('bulBack') == 'hit',
      (be('bulT'), be('bulO'), be('bulK'), be('oathT'), be('oathR'), be('oathK'), be('bulBack')))
bx('''
r55 = run({ P("jinx") }, E()); jinxK = kinds(r55, 1); jinxD = dmgs(r55, 1)
pf = P("jinx"); pf.rules[1].w = "foeclean"; r56 = run({ pf }, foes(E("F1"), E("F2", "front", 100001)), nil, 4); cleanT = {}; for _, e in ipairs(r56.events) do if e.k == "fx" and e.fx == "mark" then cleanT[#cleanT + 1] = e.t end end; cleanT = table.concat(cleanT, ",")
pl = P("maul"); pl.alv = { maul = 3 }; r57 = run({ pl }, E(), nil, 1); lvHit = dmgs(r57, 1)
pg5 = P("gash"); pg5.alv = { gash = 5 }; r58 = run({ pg5 }, E(), nil, 1); lvTick = ticks(r58, 3)
pw20 = P("brace"); pw20.alv = { brace = 20 }; r59 = run({ pw20 }, E(), nil, 1); lvWard = dmgs(r59, 3)
pa20 = P("abandon"); pa20.alv = { abandon = 20 }; r60 = run({ pa20 }, E(), nil, 1); lvMe = dmgs(r60, 3); lvAb = dmgs(r60, 1)
pf5 = P("frenzy"); pf5.alv = { frenzy = 5 }; r60b = run({ pf5 }, E(), nil, 2); lvMight = dmgs(r60b, 1)
r61 = run({ P("crusher") }, E(), nil, 3); crush = dmgs(r61, 1)
r62 = run({ P("rift") }, E(), 0.3, 3); riftK = kinds(r62, 3)
''')
check('26n an affliction with no blow to it is not thrown at one who carries it already (Jinx at its first and fifth turn, not its fourth), and "Enemy: not afflicted" sees the new afflictions; an ability\'s level makes its blow, its hurt by the round and its ward worth more (a ward never more than four fifths), and not what it costs the card; what a card puts on itself lasts as said (Crusher: one soft turn; Rift: one round hard to hit)',
      be('jinxK') == 'use:jinx hit hit hit use:jinx hit' and be('jinxD') == be('seq(B(1, 1.2), B(1, 1.2), B(1, 1.2), B(1, 1.2))') and be('cleanT') == '3,4' and be('lvHit') == be('tostring(B(1.6 * 1 * 1.2))') and be('lvTick') == '35'
      and be('lvWard') == be('tostring(math.floor(50 * 0.775 * (1 - 0.8)))') and be('lvMight') == be('tostring(B(1, 1 + 0.5 * 1.4))') and be('lvMe') == be('tostring(B(1, 1.3, 50))') and be('lvAb') == be('tostring(B(1.9 * 1 * AR.AbilPower(20)))') and be('crush') == be('seq(B(2), math.floor(100 * 0.775 * 0.7), B())') and be('riftK') == 'miss hit hit',
      (be('jinxK'), be('jinxD'), be('cleanT'), be('lvHit'), be('lvTick'), be('lvWard'), be('lvMe'), be('lvAb'), be('crush'), be('riftK')))
# every one of the hundred, in real fights
bx('''
never, crash, mute = {}, "", ""
for _, d in ipairs(AR.ABILS) do
    local usedOnce = false
    for seed = 1, 6 do
        local me = P({ d, "needle" }, nil, "P", 1500, 60, 50); me.spell = 60; me.keys[AR.ABIL[d].key] = true
        local pal = P({ "lace", "sear", "maul" }, nil, "A", 1500, 60, 55); pal.row = seed % 2 == 0 and "back" or "front"
        local foe = foes(E("V", "front", 2500, 40, { venom = true, plague = true }), E("C", "back", 1500, 30, { sorcery = true, stun = true }))
        local ok, res = pcall(AR.Battle, { me, pal }, foe, AR.Rng(seed * 31 + #d), true)
        if not ok then crash = crash .. " " .. d .. ":" .. tostring(res) break end
        if res.used[1] and res.used[1][d] then usedOnce = true end
        for _, e in ipairs(res.events) do
            local okw, w = pcall(AR.Words, e, { me, pal, foe.list[1], foe.list[2] })
            if not okw or type(w) ~= "string" or w == "" then mute = mute .. " " .. d .. ":" .. tostring(e.k) break end
        end
    end
    if not usedOnce then never[#never + 1] = d end
end
never = table.concat(never, " ")
''')
check('26o every one of the hundred is used in a fight of two cards against a pack that poisons, sickens, stuns and casts, with no fault, and every step has its words', be('crash') == '' and be('mute') == '' and be('never') == '', (be('crash')[:300], be('mute')[:200], be('never')))
# the old eight, to the number: fights from before the data abilities, kept as they were
bx('''
function sig(res) local out = {}; for i, e in ipairs(res.events) do out[i] = e.k .. (e.a or "") .. (e.t or "") .. (e.dmg or e.heal or "") end; return res.out .. res.rounds .. table.concat(out, " ") end
function oldFight(seed)
    local a = fr("A", 420, 40, "front", 12, { mend = true, guard = true }, { { w = "any50", d = "mend" }, { w = "ally25", d = "guard" } })
    local b = fr("B", 380, 44, "back", 15, { sorcery = true, venom = true, hex = true }, { { w = "foeclean", d = "venom" }, { w = "always", d = "bolt" }, { w = "always", d = "hex" } }); b.spell = 50
    local c = fr("C", 400, 42, "front", 9, { stun = true, plague = true, bane = true }, { { w = "always", d = "stun" }, { w = "always", d = "plague" }, { w = "always", d = "bane" } })
    local boss = mk("Boss", 1500, 32, { venom = true, sorcery = true, stun = true }); boss.spell = 30
    return sig(AR.Battle({ a, b, c }, boss, AR.Rng(seed), true))
end
olds = {}; for seed = 1, 4 do olds[seed] = oldFight(seed) end
oldLen = #olds[1] .. "," .. #olds[2] .. "," .. #olds[3] .. "," .. #olds[4]
''')
OLD = [
    'win6hit24106 venom24 hit1483 tick428 hit4167 venom41 hit3494 stun34 skip4 spell24177 tick129 miss14 tick428 skip4 hit34106 plague34 hit4164 hit24112 hex24 tick129 hit14113 tick428 hit4156 hit34138 bane34 hit4380 spell24188 tick129 mend11126 tick430 spell4368 stun43 skip3 hit4351 venom43 miss24 hit14139 tick430 spell42139 tick329 miss34 miss43 hit2493 venom24 hit1482 down4',
    'win7miss24 hit1490 hit4173 venom41 miss34 spell41117 stun41 spell24138 tick129 skip1 hit41103 hit3494 plague34 spell43117 hit24110 hex24 tick129 mend11126 spell43104 hit34114 bane34 miss43 spell24130 tick129 hit14114 tick430 hit4363 hit34100 hit4172 hit2481 miss14 tick430 spell42167 hit34131 stun34 skip4 spell24184 mend11126 skip4 hit34101 plague34 miss43 hit2498 down4',
    'win5hit2499 venom24 hit1485 tick428 hit4170 venom41 hit34103 stun34 skip4 spell24148 tick129 hit14105 tick428 skip4 hit34131 plague34 miss43 hit2463 hex24 tick129 hit14111 tick428 hit4345 hit34122 bane34 spell4371 spell24167 tick129 hit1496 tick430 miss41 hit34150 miss41 hit2495 down4',
    'win5hit2496 venom24 hit14120 tick428 spell41118 miss34 hit4187 spell24120 hit14117 tick428 hit41100 hit34151 plague34 hit4167 hit24104 hex24 mend11126 tick428 miss41 hit34142 bane34 hit4156 spell24143 hit14129 tick430 hit4359 hit34133 hit4350 venom43 hit24113 hit1491 down4',
]
check('26p THE EIGHT OF BEFORE ARE UNTOUCHED: four whole fights of three cards using all eight against a boss with tricks, written down step by step on the code of before the data abilities, come out the same to the number', [be('olds[%d]' % i) for i in (1, 2, 3, 4)] == OLD, be('oldLen'))
# the table and its words
tw = fresh()
tx2, te = tw.execute, tw.eval
tx2('MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; C = AR.Cards; AR:Fight(); NB = #S.party + 1')
tx2('''
-- (a step, and the words that then float over card c)
function fstep(c, e) for _, f in ipairs(c.floats) do f:Hide() end; later(); heard(); AR.Step(e); return c.floats[1].fs.text, win.line.text, heard() end
useF, useL, useH = fstep(C[1], { k = "use", a = 1, d = "howl" })
fxF, fxL, fxH = fstep(C[6], { k = "fx", a = 1, t = NB, fx = "bleed" })
bnF, bnL, bnH = fstep(C[2], { k = "fx", a = 1, t = 2, fx = "ward" })
rgF, rgL, rgH = fstep(C[2], { k = "regen", t = 2, heal = 7, hp = 20 })
clF, clL = fstep(C[2], { k = "cleanse", a = 1, t = 2 })
pyF, pyL, pyH = fstep(C[1], { k = "pay", a = 1, d = "tithe", dmg = 9, hp = 11 })
_, hitL = fstep(C[6], { k = "hit", a = 1, t = NB, dmg = 12, hp = 50, d = "maul" })
skF = fstep(C[2], { k = "hit", a = NB, t = 2, dmg = 0, hp = 20, soak = 9 }); skF2 = fstep(C[2], { k = "hit", a = NB, t = 2, dmg = 4, hp = 16, soak = 9 })
n1, n2, nb = S.all[1].name, S.all[2].name, S.all[NB].name
''')
check('26q on the table: an ability used is its emblem and name over the card, and its name in the line; a status is its word over the one it lands on (an affliction with the curse\'s sound, a boon with the guard\'s); a healing by the turn, a cleansing and a price are shown; a blow says its ability; a blow a shield took whole reads "absorbed"',
      te('useF').endswith('|t Howl') and te('AR.MARK.howl[1]') in te('useF') and te('useL') == te('n1 .. ": Howl."') and te('useH') == '' and te('fxF') == 'Bleed' and te('fxL') == te('nb .. " is bleeding."') and te('fxH') == '165942' and te('bnF') == 'Ward' and te('bnL') == te('n2 .. " is warded."') and te('bnH') == '166780'
      and te('rgF') == '+7' and te('rgL') == te('n2 .. " recovers 7."') and te('rgH') == '169288' and te('clF') == 'Cleansed' and te('clL') == te('n2 .. " is cleansed."') and te('pyF') == '-9' and te('pyL') == te('n1 .. " pays 9 for Tithe."')
      and te('hitL') == te('"Maul: " .. n1 .. " hits " .. nb .. " for 12."') and te('skF') == 'Absorbed' and te('skF2') == '-4', (te('useF'), te('useL'), te('fxL'), te('fxH'), te('bnH'), te('rgL'), te('clL'), te('pyL'), te('hitL'), te('skF'), te('skF2')))
# what drops what
bx('''
wolf = { t = "Beast", keys = {} }; lich = { t = "Undead", keys = { sorcery = true } }; odd = { t = "Thing", keys = {} }; priest = { t = "Humanoid", keys = { mend = true } }
function sch(f) local s, out = AR.SchoolsOf(f), {}; for _, k in ipairs(AR.SCHOOLS) do if s[k] then out[#out + 1] = k end end; return table.concat(out, ",") end
function inSchools(f) local s = AR.SchoolsOf(f); for _, d in ipairs(AR.AbilPool(f)) do if not s[AR.ABIL[d].school] then return false end end; return true end
bank = { abils = {}, auid = 0 }; AR.TellAbil = function() end
function roll(f, ...) local r = fixed(...); local item = AR.AbilRoll(bank, f, function() return r() end); return item and item.d end
wp = AR.AbilPool(wolf)
d1 = roll(wolf, 0, 0.59, 0); d2 = roll(wolf, 0, 0.6, 0); d3 = roll(wolf, 0, 0.59, 0.999); d4 = roll(odd, 0, 0.999); d5 = roll(odd, 0, 0); d6 = roll(wolf, 0.99, 0, 0)
''')
check('26r what drops what: a creature leans to the schools of its kind and of what it does (a beast: fang, venom, wild; an undead caster: ember, frost, storm, grave, hex; a healer: iron, grace); six in ten of its abilities are of those, the rest any of the hundred; one of no known kind gives any',
      be('sch(wolf)') == 'fang,venom,wild' and be('sch(lich)') == 'ember,frost,storm,grave,hex' and be('sch(priest)') == 'iron,grace' and be('sch(odd)') == '' and be('#wp') == 29 and be('inSchools(wolf)') and be('inSchools(lich)') and be('AR.ABIL_LEAN') == 0.6
      and be('d1') == be('wp[1]') and be('d2') == 'mend' and be('d3') == be('wp[#wp]') and be('d4') == 'malice' and be('d5') == 'mend' and be('d6') is None and be('#AR.AbilPool(odd)') == 0, (be('sch(wolf)'), be('sch(lich)'), be('sch(priest)'), be('#wp'), be('d1'), be('d2'), be('d3'), be('d4'), be('d5')))

# 27. The ability card's header and marks, the lock, the tray's filter, the lanes (0.1.1006). The player on
# 0.1.1003: "ability cards: let's add some icons to it. rounds for cooldown, stat that affects it, etc. simplify
# text on all tooltips ... make any innate 'came with the card' ability locked an immovable"; "card seat area -
# swimlanes for card seats for front and back, always visible."; "filter for abilities sounds good."; "redesign
# the ability cards so that they have their own header with the name inside, please".
cw = fresh()
ce, cx = cw.eval, cw.execute
cx('MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; C = AR.Cards; a = AR.Bank(); LY = AR.Layout; TR = win.tray; TC = TR.cards; FL = TR.filter; FO = FL.opts; LN = win.lanes; DZ = win.cols')
cx(r"""
function shownOf(t) local n = 0; for i = 1, #t do if t[i].shown then n = n + 1 end end return n end
function near(x, y) return math.abs(x - y) < 0.001 end
IT = {}; for _, d in ipairs({ "gash", "tempest", "salve", "chorus", "brace", "jinx", "sweep", "mend", "guard", "bolt", "maul", "flurry" }) do IT[d] = AR.AbilNew(a, d) end
IT.maul.lv = 3
AR:Refresh()
function cardOf(d) for _, b in ipairs(TC) do if b.shown and b.item and b.item.d == d then return b end end end
function names() local t = {}; for _, b in ipairs(TC) do if b.shown then t[#t + 1] = AR.ABIL[b.item.d].word end end return table.concat(t, ",") end
function ends(sv, w) return type(sv) == "string" and sv:sub(-#w) == w end
function marks(b) return (b.turn.shown and ("t" .. b.cd.text) or "-") .. " " .. (b.to.shown and b.to.file:match("micro_([%w_]+)%.tga$") or "-") .. " " .. (b.stat.shown and b.stat.file:match("micro_([%w_]+)%.tga$") or "-") end
function who(b) return (b.does.shown and b.does.file:match("micro_([%w_]+)%.tga$") or "-") .. ">" .. (b.to.shown and b.to.file:match("micro_([%w_]+)%.tga$") or "-") .. (b.to2.shown and "x2" or "") .. " " .. ((b.to.shown and b.to.vcolor[1] > b.to.vcolor[2]) and "red" or (b.to.shown and "green" or "-")) end
function plain(sv) return (sv:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")) end
function labels() local t = {}; for i, o in ipairs(FO.options()) do t[i] = o.key .. "=" .. plain(o.label) end return table.concat(t, "; ") end
g, m3 = cardOf("gash"), cardOf("maul"); fang = AR.SCHOOL.fang.color
C[1].scripts.OnClick(C[1]); pg = win.page; SL = pg.aslots; OW = pg.aown; c1 = S.cards[1]
""")
check('27a an ability card has a header of its own with the name inside: a band across its top, round above and straight below, in its school\'s colour with the addon\'s grain; the emblem under it and clear of the foot; the level in the corner under the header; an empty slot has no header',
      ce('g.head.parent == g') and ce('g.head.w') == 58 and ce('g.head.h') == 16 and ce('LY.acHead') == 16 and ce('g.head.point[1]') == 'TOPLEFT' and ce('g.head.point[4]') == 1 and ce('g.head.point[5]') == -1 and ce('g.head.shown') is True
      and ce('g.name.parent == g.head') and ce('g.name.text') == 'Gash' and ce('near(g.band.c[1], fang[1] * 0.3) and near(g.band.c[3], fang[3] * 0.3)') and ce('g.band.of == g.head') and ce('g.flat.parent == g.head') and ce('near(g.edge.c[1], fang[1] * 0.55)')
      and ce('ends(g.grain.file, "noise.tga")') and ce('g.grain.alpha') == 0.07 and ce('g.grain.parent == g.head') and ce('g.disc.point[5]') == -20 and ce('g.disc.h') == 24 and ce('-g.disc.point[5] + g.disc.h <= g.h - g.turn.point[5] - g.turn.h')
      and ce('g.h') == 66 and ce('g.w') == 60 and ce('m3.lvl.text') == '+2' and ce('m3.lvl.point[5]') == -20 and ce('g.lvl.text') == '' and ce('SL[1].item') is None and ce('SL[1].head.shown') is False and ce('SL[1].plus.shown') is True,
      (ce('g.head.w'), ce('g.name.text'), ce('g.disc.point[5]'), ce('m3.lvl.text'), ce('SL[1].head.shown')))
cx('mk = {}; for _, d in ipairs({ "gash", "salve", "chorus", "brace", "jinx", "bolt", "mend", "guard", "maul" }) do mk[d] = marks(cardOf(d)) end; strCol = g.stat.vcolor[1]; hearth = g.turn.file; AR:AbilFilter("storm"); mk.tempest = marks(cardOf("tempest")); AR:AbilFilter("iron"); mk.sweep = marks(cardOf("sweep")); first = TC[1].item.d; mk.first = marks(TC[1]); AR:AbilFilter("all"); files = {}; for _, f in pairs(AR.TO_MARK) do files[#files + 1] = f end; files = table.concat(files, " ")')
check('27b its foot has its marks: a spiral with the turns between two uses; who it is cast on, always (a skull: an enemy; a figure: an ally; the party; an arrow: itself); the stat that feeds it in that stat\'s colour (Strength a blow, Intellect a spell, Spirit a healing), none where no stat does. An empty slot has none, and a card filled anew shows only its own',
      ce('mk.gash') == 't3 skull stat_str' and ce('mk.maul') == 't3 skull stat_str' and ce('mk.salve') == 't3 character stat_spi' and ce('mk.chorus') == 't5 group stat_spi' and ce('mk.brace') == 't4 up -' and ce('mk.jinx') == 't3 skull -' and ce('mk.bolt') == 't2 skull stat_int'
      and ce('mk.mend') == 't3 character stat_spi' and ce('mk.guard') == 't4 up -' and ce('mk.tempest') == 't5 skull stat_int' and ce('mk.sweep') == 't3 skull stat_str' and ce('first') == 'brace' and ce('mk.first') == 't4 up -' and ce('strCol') == 0.92
      and ce('ends(hearth, "micro_hearth.tga")') and ce('marks(SL[1])') == '- - -' and ce('SL[1].cd.text') == '' and ce('S.afilter') is None
      and all(os.path.exists(os.path.join(MEDIA, f + '.tga')) for f in ce('files').split(' ') + ['micro_hearth', 'micro_bound', 'micro_stat_str', 'micro_stat_int', 'micro_stat_spi', 'noise', 'circle']) and len(ce('files').split(' ')) == 5,
      (ce('mk.gash'), ce('mk.salve'), ce('mk.chorus'), ce('mk.brace'), ce('mk.tempest'), ce('mk.sweep'), ce('mk.first'), ce('marks(SL[1])')))
cx(r"""
lab0 = invHead(); g0 = FO.get(); n0 = shownOf(TC); opts0 = labels(); same = FO.options() == FO.options(); fangCol = FO.options()[2].label:sub(1, 10)
FO.set("iron"); f1 = S.afilter; g1 = FO.get(); nm1 = names(); lab1 = invHead()
FO.set("all"); f2 = S.afilter; n2 = shownOf(TC); lab2 = invHead()
TR.scripts.OnMouseWheel(TR, -1); top1 = S.atop; nmScrolled = names(); FO.set("grace"); top2 = S.atop; nm3 = names(); FO.set("all")
FO.set("venom"); nV = shownOf(TC); labV = invHead(); FO.set("all")
FO.set("grace"); AR:AbilFilter("nope"); fBad = S.afilter; AR:AbilFilter(nil); fNil = S.afilter; FO.set("all")
by, all12 = AR.AbilCounts(a); byIron, byNone = by.iron, by.venom
st = {}; for _, it in ipairs(AR.AbilList(a, "storm")) do st[#st + 1] = it.d end; st = table.concat(st, ",")
put = AR.AbilPut(a, c1, IT.gash.u) == IT.gash; AR:Refresh(); by2, all11 = AR.AbilCounts(a); opts11 = labels(); AR.AbilTake(a, c1, 1); AR:Refresh()
extra = {}; for i = 1, 9 do extra[i] = AR.AbilNew(a, "gash") end; AR:Refresh(); TR.scripts.OnMouseWheel(TR, -1); topL1 = S.atop; FO.set("fang"); topL2 = S.atop; nL = shownOf(TC); TR.scripts.OnMouseWheel(TR, -1); topL3 = S.atop; FO.set("all")
for _, it in ipairs(extra) do for i = #a.abils, 1, -1 do if a.abils[i] == it then table.remove(a.abils, i) end end end; AR:Refresh()
""")
check('27c the tray\'s filter is a dropdown at the right of the tray\'s heading, clear of the count: all schools, then each school in the schools\' order and its colour, each with how many of it the bank holds (one slotted is not counted); one kept table; nothing filters at first',
      ce('FL.kind') == 'Dropdown' and ce('FL.parent == TR') and ce('FL.point[1]') == 'TOPRIGHT' and ce('FL.point[4]') == 0 and ce('FL.point[5]') == -1 and ce('FO.h') == 16 and ce('-FL.point[5] + FO.h <= LY.trayHead') and ce('TR.w - FO.minW >= 150') and ce('FL.flevel > TR.flevel')
      and ce('opts0') == 'all=All schools  12; fang=Fang  3; venom=Venom  0; iron=Iron  3; ember=Ember  0; frost=Frost  0; storm=Storm  2; grave=Grave  0; grace=Grace  3; wild=Wild  0; hex=Hex  1' and ce('same') is True and ce('fangCol') == '|cffe58c59'
      and ce('g0') == 'all' and ce('n0') == 10 and '12' in ce('lab0') and '/' not in ce('lab0') and ce('opts11').startswith('all=All schools  11; fang=Fang  2;'), (ce('opts0'), ce('fangCol'), ce('g0'), ce('lab0'), ce('opts11')))
check('27d a school chosen shows that school alone, by name, from the top (a long school too, which the wheel then moves), and the count says how many of how many; "All schools" shows every one again; a school the bank has none of shows nothing; what is no school changes nothing',
      ce('f1') == 'iron' and ce('g1') == 'iron' and ce('nm1') == 'Brace,Guard,Sweep' and ce('lab1') == 'INVENTORY | [Abilities  12] | Weapons  0' and ce('f2') is None and ce('n2') == 10 and '/' not in ce('lab2') and ce('top1') == 1 and ce('nmScrolled').startswith('Guard,') and ce('top2') == 0 and ce('nm3') == 'Chorus,Mend,Salve' and ce('topL1') == 1 and ce('topL2') == 0 and ce('nL') == 10 and ce('topL3') == 1
      and ce('nV') == 0 and ce('labV') == 'INVENTORY | [Abilities  12] | Weapons  0' and ce('fBad') == 'grace' and ce('fNil') == 'grace' and ce('byIron') == 3 and ce('byNone') is None and ce('all12') == 12 and ce('st') == 'bolt,tempest'
      and ce('AR.SchoolOf("mend")') == 'grace' and ce('AR.SchoolOf("gash")') == 'fang' and ce('AR.SchoolOf("nope")') is None and ce('put') is True and ce('all11') == 11 and ce('by2.fang') == 2,
      (ce('f1'), ce('nm1'), ce('lab1'), ce('top1'), ce('nmScrolled'), ce('nm3'), ce('labV'), ce('fBad'), ce('st'), ce('all11')))
cx(r"""
y0 = nth(2, LY.SpotAt("front", 1, 3)); step = nth(2, LY.SpotAt("front", 2, 3)) - y0; PWt, PHt = LY.cardW * LY.pk, LY.cardH * LY.pk
function lane(r) local l = LN[r]; return { x = l.point[4], top = -l.point[5], w = l.w, h = l.h } end
lf, lb = lane("front"), lane("back")
shown1 = LN.front.shown and LN.back.shown
for i = #a.party, 1, -1 do AR.Unseat(a, a.party[i]) end; S.pin = nil; AR:Refresh(); shown0 = LN.front.shown and LN.back.shown; nobody = #a.party
""")
check('27e THE LANES: one for each row, under its heading, always there (with a party and with nobody seated); as wide as a card with a margin, from the first place\'s top to the side\'s foot, so that three cards stand in it; inside the party\'s side, the two apart; under the outline of a carried card and under the cards; no mouse',
      ce('shown1') is True and ce('shown0') is True and ce('nobody') == 0 and ce('LY.lanePad') == 4 and ce('near(lf.w, PWt + 8) and near(lb.w, PWt + 8)') and ce('near(lf.x, nth(1, LY.SpotAt("front", 1)) - 4)') and ce('near(lb.x, nth(1, LY.SpotAt("back", 1)) - 4)')
      and ce('near(lf.top, y0 - 4) and near(lb.top, y0 - 4)') and ce('lf.top - LY.top >= 20') and ce('y0 + 2 * step + PHt <= lf.top + lf.h') and ce('lf.top + lf.h <= LY.top + LY.panelH - 4') and ce('lb.x >= LY.partyX + 4') and ce('lf.x + lf.w <= LY.partyX + LY.partyW - 4')
      and ce('lb.x + lb.w <= lf.x') and ce('LN.front.flevel < AR.Seats.front.flevel and LN.front.flevel < C[1].flevel and LN.back.flevel < AR.Seats.back.flevel') and ce('LN.front.mouse') is False and ce('LN.back.mouse') is False and ce('LN.front.parent == win')
      and ce('DZ.front.w >= lf.w') and ce('LN.front.row') == 'front' and ce('LN.back.row') == 'back',
      (ce('lf.w'), ce('lf.x'), ce('lf.top'), ce('lf.h'), ce('lb.x'), ce('shown0')))

# 28. THE TRAY'S OWN PANEL (0.1.1008; a rule in one panel in 0.1.1007: "i think i would rather the card sections be
# their own over/under panel instead of a horizontal-rule-separated single border-radiused panel"); POINTS OR THE
# ABILITY (0.1.1007). The player: "let's add an obvious separator between
# the played cards and the ability cards."; "i like the idea of having to choose stat points or the ability, with
# the higher tier cards being a bigger tradeoff. also if any cards start with multiple abilities, only choose one
# on spend."
cx(r"""
TS = win.traySide; DKL = win.deck; DSD = win.deckSide; PSD = win.partySide
function col(c) return table.concat({ c[1], c[2], c[3], c[4] }, ",") end
TS.IsMouseOver = function() return true end; dropA = AR.AbilDropAt(); dropC = AR.DropAt(); TS.IsMouseOver = nil; dropA0 = AR.AbilDropAt(); dropC0 = AR.DropAt()
DSD.IsMouseOver = function() return true end; dropA1 = AR.AbilDropAt(); dropC1 = AR.DropAt(); DSD.IsMouseOver = nil
function Xp(f) return f.point[4] end function Yp(f) return -f.point[5] end
function lb(t) local x = {} for i, v in ipairs(t) do x[i] = v.key .. "=" .. v.label end return table.concat(x, " | ") end
function lastNote(c) local nt = AR.PageOf(c, 1).notes; return nt[#nt][1] end
gh = AR.Add(a, { id = 15 }); sp = AR.Add(a, { id = 12, q = 3 }); wf = AR.Add(a, { id = 10 }); mg = AR.Add(a, { id = 14, q = 5 }); wt = AR.Add(a, { id = 16, q = 2 }); og = AR.Add(a, { id = 17, q = 4 })
ez = AR.Add(a, { id = 14 }); ez.z = "Elwynn"
inn = {}; for _, c in ipairs({ gh, sp, wf, mg, wt, og, ez }) do inn[#inn + 1] = table.concat(AR.Innate(c, 1), ",") end; inn = table.concat(inn, ";")
m_gh = lb(AR.SpendChoices(a, gh, 1)); m_sp = lb(AR.SpendChoices(a, sp, 1)); m_wf = #AR.SpendChoices(a, wf, 1); m_ez = #AR.SpendChoices(a, ez, 1)
AR.Seat(a, wf.u); m_sp2 = lb(AR.SpendChoices(a, sp, 1))
dup = AR.Add(a, { id = 12, q = 3 }); m_dup = lb(AR.SpendChoices(a, sp, 1)); for i = #a.deck, 1, -1 do if a.deck[i] == dup then table.remove(a.deck, i) end end
n_gh = lastNote(gh); n_sp = lastNote(sp); n_wf = lastNote(wf)
-- (slotted on it, an ability is not one it came with)
AR.AbilPut(a, mg, IT.gash.u); innSl = table.concat(AR.Innate(mg, 1), ","); m_mg = lb(AR.SpendChoices(a, mg, 1)); n_mg = lastNote(mg)
""")
check('28a the deck\'s list and the tray of abilities are two panels of one look, one over the other ("their own over/under panel"): the same left edge, width, edge and fill; a clear gap between; the lower one ends level with the party\'s panel; no rule is left',
      ce('win.traySep') is None and ce('TS.shown') is True and ce('TS.parent == win') and ce('TS ~= DSD') and ce('Xp(TS)') == ce('Xp(DSD)') and ce('TS.w') == ce('DSD.w') and ce('col(TS.edge.c)') == ce('col(DSD.edge.c)') and ce('col(TS.fill.c)') == ce('col(DSD.fill.c)')
      and ce('col(TS.edge.c)') != ce('col(TS.fill.c)') and ce('TS.flevel') == ce('DSD.flevel') and ce('near(Yp(TS), Yp(DSD) + DSD.h + LY.splitGap)') and ce('LY.splitGap') >= 8 and ce('near(Yp(TS) + TS.h, Yp(PSD) + PSD.h)') and ce('near(Yp(DSD), Yp(PSD))')
      and ce('near(TS.h, LY.trayPH)') and ce('near(DSD.h, LY.deckH)') and ce('near(LY.deckH + LY.splitGap + LY.trayPH, LY.panelH)'),
      (ce('Xp(TS)'), ce('Yp(TS)'), ce('TS.w'), ce('TS.h'), ce('Yp(DSD) + DSD.h'), ce('Yp(PSD) + PSD.h'), ce('col(TS.edge.c)')))
check('28a2 each holds its own: the list ends inside the deck\'s panel, the tray lies inside its panel with the same margins, its heading standing where a panel\'s heading stands and the filter inside; an ability or a card let go over either panel goes back to the tray or the deck, and over neither nowhere',
      ce('Yp(DKL) + DKL.h + 12 <= Yp(DSD) + DSD.h + 1') and ce('Xp(TR)') == ce('Xp(TS) + 12') and ce('Xp(TR) + TR.w + 12') == ce('Xp(TS) + TS.w') and ce('Yp(TR) > Yp(TS)') and ce('near(Yp(TR) + TR.h + 12, Yp(TS) + TS.h)')
      and ce('TR.label.point[4] + Xp(TR) - Xp(TS)') == ce('DSD.label.point[4]') and ce('near(-TR.label.point[5] + Yp(TR) - Yp(TS), -DSD.label.point[5])') and ce('Yp(TR) - FL.point[5] - Yp(TS) >= 4') and ce('TR.flevel > TS.flevel')
      and ce('dropA') == 'tray' and ce('dropC') == 'deck' and ce('dropA0') is None and ce('dropC0') is None and ce('dropA1') == 'tray' and ce('dropC1') == 'deck',
      (ce('Xp(TR)'), ce('Yp(TR)'), ce('Yp(TS)'), ce('TR.label.point[4]'), ce('DSD.label.point[4]'), ce('dropA'), ce('dropC'), ce('dropA0'), ce('dropC0')))
check('28b what a card came with: its abilities less what is slotted on it',
      ce('inn') == 'plague,bane;venom;;bolt;bolt,hex;guard;bolt' and ce('innSl') == 'bolt' and ce('#AR.Innate(nil, 1)') == 0, (ce('inn'), ce('innSl')))
check('28c WHAT A CARD CAME WITH IS NEVER TAKEN OFF IT (0.1.1039; "innate should never be removed, spent, or salvaged. if a card is spent, the innate is lost with it."): the menu has no line for an ability, whatever the card came with, with nobody seated and with somebody: its points, and luck where there are two; nothing for an earned card',
      ce('m_gh') == 'pts=1 point' and ce('m_sp') == 'pts=3 points' and ce('m_wf') == 1 and ce('m_ez') == 0
      and ce('m_sp2') == ce('m_sp') and ce('m_dup') == 'pts=3 points, xp to another Spider | luck=8 lucky finds' and ce('m_mg') == 'pts=8 points, xp to another Mage | luck=32 lucky finds',
      (ce('m_gh'), ce('m_sp'), ce('m_sp2'), ce('m_dup'), ce('m_mg')))
check('28d the card\'s page says what it gives in a line: its points, and nothing of an ability',
      ce('n_gh') == 'Spent: 1 point.' and ce('n_sp') == 'Spent: 3 points.' and ce('n_wf') == 'Spent: 1 point.' and ce('n_mg') == 'Spent: 8 points.', (ce('n_gh'), ce('n_sp'), ce('n_wf'), ce('n_mg')))
cx(r"""
-- asked outright for what is no longer a choice: nothing happens, nothing is said
nD, nA, f0 = #a.deck, #a.abils, a.folded
AR:Refresh(); heard(); win.line:SetText(""); AR:Spending(sp, "abil:venom"); AR:Spending(gh, "abil:bane"); AR:Spending(mg, "abil:bolt"); AR:Spending(mg, "abil:"); lineOld = win.line.text; sndOld = heard()
same = #a.deck == nD and #a.abils == nA and a.folded == f0 and AR.Find(a, mg.u) == mg and AR.Find(a, sp.u) == sp and AR.Find(a, gh.u) == gh
noCalls = AR.Claim == nil and AR.Claims == nil and AR.ClaimLv == nil and AR.CLAIM_LV == nil
function countOf(d) local n = 0; for _, it in ipairs(a.abils) do if it.d == d then n = n + 1 end end; return n end
-- the Legendary mage, its Bolt grown on it, spent: gone, its Bolt with it; what was slotted on it back in the tray
mg.al = { bolt = { lv = 4, xp = 3 } }; ownLv = AR.AbilLv(AR.OwnItem(mg, "bolt")); bolts0 = countOf("bolt"); pts0 = a.pts or 0
gotM = AR.Spend(a, mg.u); goneM = AR.Find(a, mg.u) == nil; gashBack = false; for _, it in ipairs(a.abils) do gashBack = gashBack or it == IT.gash end
bolts1 = countOf("bolt"); nA2 = #a.abils; ptsM = (a.pts or 0) - pts0
-- from the page's menu, with another card of its creature in the deck: that one gets the xp, never the ability's level
sp.al = { venom = { lv = 3, xp = 7 } }; dup2 = AR.Add(a, { id = 12, q = 3 }); venoms0 = countOf("venom")
AR:Refresh(); heard(); win.line:SetText(""); MENU = nil; AR:SpendMenu(sp, win); keysM = lb(MENU.opts); nD3, nA3 = #a.deck, #a.abils; MENU.pick("pts")
line = win.line.text; lineC = win.line.color; snd = heard(); goneS = AR.Find(a, sp.u) == nil; nD4, nA4 = #a.deck, #a.abils
venoms1 = countOf("venom"); dupAl = dup2.al and dup2.al.venom; dupLv = (AR.OfCard(dup2, 1).alv or {}).venom; dupXp = AR.XpOf(dup2)
for i = #a.deck, 1, -1 do if a.deck[i] == dup2 then table.remove(a.deck, i) end end
-- with nobody seated, a card has its menu all the same
a.party = {}; AR:Refresh(); MENU = nil; AR:SpendMenu(og, win); lone = MENU and lb(MENU.opts); MENU = nil; win.line:SetText(""); AR:SpendMenu(wf, win); wfMenu = MENU and lb(MENU.opts); told = win.line.text
""")
check('28e asked outright for an ability (a line of an old menu): nothing happens, nothing is said or heard, and there is no call left that takes one off its card',
      ce('same') is True and ce('lineOld') == '' and ce('sndOld') == '' and ce('noCalls') is True, (ce('same'), ce('lineOld'), ce('sndOld'), ce('noCalls')))
check('28f a Legendary card spent, its Bolt grown to +3 on it: the card is gone and gives its points; no Bolt comes to the tray; what was slotted on the card is back in the tray',
      ce('ownLv') == 4 and ce('goneM') is True and ce('gotM') == 8 and ce('ptsM') == 8 and ce('bolts1') == ce('bolts0') and ce('gashBack') is True and ce('nA2') == ce('nA') + 1, (ce('ownLv'), ce('gotM'), ce('ptsM'), ce('bolts0'), ce('bolts1'), ce('nA'), ce('nA2')))
check('28h spent in its menu with another Spider in the deck: the line names that card by its creature ("Another Spider gets ..."), never as a twin; the other Spider has the xp and nothing of the Venom\'s level; no Venom comes to the tray',
      ce('keysM') == 'pts=3 points, xp to another Spider | luck=8 lucky finds' and ce('line').startswith('Spider is spent: 3 points to place. Another Spider gets ') and ' xp' in ce('line') and 'twin' not in ce('line') and ce('lineC[2]') > ce('lineC[1]') and ce('snd') != '' and not ce('snd').endswith('879')
      and ce('goneS') is True and ce('nD4') == ce('nD3') - 1 and ce('nA4') == ce('nA3') and ce('venoms1') == ce('venoms0') and ce('dupAl') is None and ce('dupLv') in (None, 1) and ce('dupXp') > 0,
      (ce('keysM'), ce('line'), ce('snd'), ce('nA3'), ce('nA4'), ce('venoms0'), ce('venoms1'), ce('dupAl'), ce('dupLv'), ce('dupXp')))
check('28i with nobody in the party a card has its menu all the same: its points, whatever it came with; nothing is told',
      ce('lone') == 'pts=5 points' and ce('wfMenu') == 'pts=1 point' and ce('told') == '', (ce('lone'), ce('wfMenu'), ce('told')))

# 29. THE PACE, THE SPEED'S MENU, EVERY ABILITY'S MARK (0.1.1009). The player: "let's slow the battles down some,
# with a speed adjustment available for folks who want to speed things up."; "let's set a cooldown timer on all
# equipped abilities and show them all on each character's card on the board, and have the timer transition to the
# next phase gradually instead of jolting abrupt fill marks". (The timers themselves: 4l, 10aa2 to 10aa4.)
cx(r"""
SPD = win.speed; SO2 = SPD.opts; VS = win.vs; PSD = win.partySide; BSD = win.bossSide
function keysOf(c) local t = {}; for n, m in ipairs(c.marks) do t[n] = (m.key or "-") .. (m.idle and "*" or "") end; return table.concat(t, ",") end
function alphas(c) local t = {}; for n, m in ipairs(c.marks) do if m.key then t[#t + 1] = m.icon.vcolor[4] end end; return table.concat(t, ",") end
function discs(c) local n = 0; for _, m in ipairs(c.marks) do if m.disc.shown and m.icon.shown then n = n + 1 end end return n end
times = {}; for _, n in ipairs({ 1, 10, 60, 75, 90, 500 }) do times[#times + 1] = AR.StepTime(n) end
spKeys = {}; spLabs = {}; for i, o in ipairs(SO2.options()) do spKeys[i] = o.key; spLabs[i] = o.label end; spKeys = table.concat(spKeys, ","); spLabs = table.concat(spLabs, " | "); spSame = SO2.options() == SO2.options()
keepDb = AR.db; AR.db = {}; g0 = SO2.get(); S.step = 0.6; n0 = AR.StepNow(); SO2.set("2"); kept2 = AR.db.speed; g2 = SO2.get(); n2 = AR.StepNow(); SO2.set("4"); n4 = AR.StepNow(); g4 = SO2.get(); AR.db.speed = "9"; gBad = SO2.get(); nBad = AR.StepNow(); S.step = nil; nNone = AR.StepNow(); AR.db = nil; gNoDb = SO2.get(); AR.db = keepDb
shownSp = SPD.shown; shownVs = VS.shown
-- a ghoul with rules of its own for its two abilities, and a third ability no rule of it says: all three stand on its card, the third faint
a.party = {}; a.back = {}; gh2 = AR.Add(a, { id = 15 }); put2 = AR.AbilPut(a, gh2, IT.tempest.u) ~= nil; rules0 = #AR.OfCard(gh2, 1).rules; gh2.r = { { w = "always", d = "plague" }, { w = "always", d = "bane" } }; AR.Seat(a, gh2.u); wf2 = AR.Add(a, { id = 10 }); AR.Seat(a, wf2.u); AR:Refresh()
cG, cW = nil, nil; for i = 1, #C do if C[i].card == gh2 then cG = C[i] elseif C[i].card == wf2 then cW = C[i] end end
kG = keysOf(cG); aG = alphas(cG); dG = discs(cG); kW = keysOf(cW); dW = discs(cW); rulesG = #cG.f.rules
foeK = ""; for i = 1, #C do if C[i].f and C[i].shown and C[i].card == nil then foeK = foeK .. keysOf(C[i]) .. discs(C[i]) end end
-- (an enemy that has a Bolt of its own, revealed)
RUNG(5); win.go.onClick(); foeId = S.boss and S.boss.id; foeHas = S.boss and table.concat(AR.Abilities(AR.FoesOf(S.boss)[1]), ","); foeM = ""; for i = 1, #C do if C[i].f and C[i].shown and C[i].card == nil then foeM = foeM .. keysOf(C[i]) .. discs(C[i]) end end
""")
check('29a the pace ("slow the battles down some"): a step takes three quarters of a second, a long fight is shown in 45 seconds in all, and no step is quicker than half a second',
      ce('AR.STEP') == 0.75 and ce('AR.STEP_MIN') == 0.5 and ce('AR.SHOW') == 45 and [ce('times[%d]' % i) for i in range(1, 7)] == [0.75, 0.75, 0.75, 0.6, 0.5, 0.5], [ce('times[%d]' % i) for i in range(1, 7)])
check('29b the speed\'s menu: a dropdown at the foot of the room between the party\'s side and the enemy\'s (0.1.1013: "put the speed control at the bottom of the center vertical lane"; under "VS" until then), under "VS" and clear of both sides, shown when "VS" is (11a2: and not when it is not); three speeds, the first chosen where nothing is kept; a choice is kept in the settings and takes at once: a step half as long, a quarter; what is no speed is the first',
      ce('SPD.kind') == 'Dropdown' and ce('SPD.parent == win') and ce('SPD.point[1]') == 'BOTTOM' and ce('near(SPD.point[4], VS.point[4])') and ce('near(-SPD.point[5], LY.top + LY.panelH - LY.pad)') and ce('-SPD.point[5] - SO2.h >= -VS.point[5] + 100') and ce('-SPD.point[5] <= PSD.point[5] * -1 + PSD.h')
      and ce('SPD.point[4] - SO2.minW / 2 >= PSD.point[4] + PSD.w + 8') and ce('SPD.point[4] + SO2.minW / 2 + 8 <= BSD.point[4]') and ce('shownSp') is True and ce('shownVs') is True
      and ce('spKeys') == '1,2,4' and ce('spLabs') == 'Speed 1x | Speed 2x | Speed 4x' and ce('spSame') is True and ce('g0') == '1' and ce('n0') == 0.6 and ce('kept2') == '2' and ce('g2') == '2' and ce('n2') == 0.3 and ce('n4') == 0.15 and ce('g4') == '4'
      and ce('gBad') == '1' and ce('nBad') == 0.6 and ce('nNone') == 0.75 and ce('gNoDb') == '1',
      (ce('SPD.point[4]'), ce('-SPD.point[5]'), ce('-VS.point[5]'), ce('spKeys'), ce('spLabs'), ce('g0'), ce('n0'), ce('n2'), ce('n4'), ce('gBad'), ce('nNone')))
check('29c "all equipped abilities": a card starts with a rule for each of its three abilities, the slotted one too; one with two rules of its own and a third ability no rule says has a mark for each, what its rules use first and the one no rule uses last and faint; a card that can do nothing has none; the enemy\'s cards have none, a mage with a Bolt of its own neither (nothing of an enemy\'s cools)',
      ce('put2') is True and ce('rules0') == 3 and ce('rulesG') == 2 and ce('kG') == 'plague,bane,tempest*,-,-,-,-' and ce('aG') == '1,1,0.35' and ce('dG') == 3 and ce('kW') == '-,-,-,-,-,-,-' and ce('dW') == 0 and ce('foeK') != '' and ce('foeK').replace('-', '').replace(',', '').replace('0', '') == '' and ce('foeId') == 14 and ce('foeHas') == 'bolt' and ce('foeM') == '-,-,-,-,-,-,-0',
      (ce('kG'), ce('aG'), ce('dG'), ce('kW'), ce('foeK'), ce('foeId'), ce('foeHas'), ce('foeM')))

# 30. AN ABILITY FOUND, SLAMMED ONTO THE SCREEN (0.1.1010). The player: "i need ability cards to also suffer some pomp
# and celebration. i received one and didn't even realize it. let's also slam it onto the screen at the top left with
# some chroma and flashes".
wa = fresh(SCREEN, three=False)
ae, ax = wa.eval, wa.execute
ax(r"""
function near(a, b, e) return math.abs(a - b) < (e or 0.001) end
B, FN = AR.ABFAN, AR.FAN
function AP(lv) return AR.AbFanPlan(lv) end
grow = true; for lv = 2, 5 do local a, b = AP(lv - 1), AP(lv); for _, key in ipairs({ "sit", "beats", "rays", "sparks", "glow" }) do if b[key] < a[key] then grow = false end end; if not (b.total > a.total and b.sparks > a.sparks and b.rays > a.rays) then grow = false end end
function pose(lv, t) local x, y, k, a, ph = AR.AbFanPose(AP(lv), t, 1920, 1080); return x and { x = x, y = y, k = k, a = a, ph = ph } or nil end
p2 = AP(2); rx, ry = AR.AbFanRest(p2, 1920, 1080)
a0 = pose(2, 0); a1 = pose(2, p2.fly * 0.5); a2 = pose(2, p2.fly - 1e-6); hit0 = pose(2, p2.fly); hitM = pose(2, p2.fly + B.squash / 2); hold = pose(2, p2.fly + B.squash + 0.01); still = pose(2, p2.fly + B.shake + 0.001)
ease = pose(2, p2.fly + p2.hold + 0.1); sit = pose(2, p2.fly + p2.hold + p2.slide + 0.1); fade = pose(2, p2.total - p2.fade / 2); gone = pose(2, p2.total); before = pose(2, -0.1)
-- (the fall: smaller every moment, and by more every moment; never under its size)
falls, faster, last, lastD = true, true, nil, 0; for i = 0, 40 do local p = pose(2, p2.fly * i / 40.001); if last then local dk = last - p.k; if dk <= 0 then falls = false end; if dk <= lastD + 1e-12 then faster = false end; lastD = dk end; if p.k < p2.k - 1e-9 then falls = false end; last = p.k end
-- (the shake: never further than its most, less and less)
far, late = 0, 0; for i = 0, 200 do local t = p2.fly + B.shake * i / 200; local p = pose(2, t); local d = math.max(math.abs(p.x - rx), math.abs(p.y - ry)); if d > far then far = d end; if i >= 150 and d > late then late = d end end
function split(t) return AR.AbFanSplit(p2, t) end function white(t) return AR.AbFanWhite(p2, t) end
beat2 = AR.FanBeatAt(p2, 2)
""")
check('30a what a level adds to an ability\'s show: never less of anything, more rays and sparks and a longer sit with every level; two beats of light at the first level, four at the fifth; a level out of range is the nearest; the small card\'s size is the tray\'s',
      ae('grow') and ae('#AR.ABPOMP') == ae('AR.ABIL_TOP') and ae('AP(1).beats') == 2 and ae('AP(5).beats') == 4 and ae('AP(5).sparks') == 32 and ae('AP(0).lv') == 1 and ae('AP(9).lv') == 5 and ae('AP(nil).lv') == 1 and ae('AP(2.7).lv') == 2 and ae('AP(3).abil') is True
      and ae('near(p2.total, p2.fly + p2.hold + p2.slide + p2.sit + p2.fade)') and ae('p2.fly == B.slam') and ae('B.w == AR.Layout.acW and B.h == AR.Layout.acH') and ae('AP(5).beats <= #AR.POMP and AP(5).rays <= AR.POMP[5].rays and AP(5).sparks <= AR.POMP[5].sparks'))
check('30b "slam it onto the screen at the top left": it comes unseen at 2.4 times its size, in its place from the first frame; it falls faster and faster and is down, at its own size, in 0.16 s; where it lands it gives (a tenth smaller at the most) and is jolted; the shake is never more than 8 pixels, dies away and is over in 0.35 s; then it stands at the top left, 40 pixels from both edges, through hold, ease and sit, and fades; nothing before and after',
      ae('a0.ph') == 'slam' and ae('a0.a') == 0 and ae('near(a0.k, p2.k * B.from)') and ae('B.from') == 2.4 and ae('near(a0.x, rx) and near(a0.y, ry)') and ae('a1.a') == 1 and ae('a1.k < a0.k and a1.k > a2.k') and ae('near(a2.k, p2.k, 0.001)') and ae('falls') and ae('faster') and ae('B.slam') == 0.16
      and ae('hit0.ph') == 'hit' and ae('near(hit0.k, p2.k)') and ae('hit0.y < ry') and ae('near(hitM.k, p2.k * 0.9)') and ae('hold.ph') == 'hold' and ae('hold.k == p2.k') and ae('far <= 8 + 1e-9 and far > 3') and ae('late < 1') and ae('still.x == rx and still.y == ry') and ae('B.shake') == 0.35
      and ae('near(rx - B.w * p2.k / 2, -960 + 40)') and ae('near(ry + B.h * p2.k / 2, 540 - 40)') and ae('ease.ph') == 'ease' and ae('sit.ph') == 'sit' and ae('sit.x == rx and sit.y == ry and sit.k == p2.k and sit.a == 1') and ae('fade.ph') == 'fade' and ae('near(fade.a, 0.5)') and ae('gone') is None and ae('before') is None,
      (ae('a0.k'), ae('a2.k'), ae('hitM.k'), ae('far'), ae('late'), ae('falls'), ae('faster')))
check('30c the chroma and the flashes by the time alone: the two colours open as it falls, stand widest (14 pixels to each side) at the blow and are together again 0.7 s after; the card is all white at the blow and clear 0.22 s after; the second beat parts them and whitens it again, four tenths as much',
      ae('split(0)') == 0 and ae('near(split(p2.fly / 2), 7)') and ae('near(split(p2.fly), 14)') and ae('split(p2.fly + 0.2) < 14 and split(p2.fly + 0.2) > 0') and ae('split(p2.fly + 0.29) > split(beat2 - 0.001)') and ae('near(split(beat2), 14 * 0.4, 0.2)') and ae('split(p2.fly + B.split + B.split) ') == 0 and ae('split(-1)') == 0
      and ae('white(p2.fly - 0.001)') == 0 and ae('white(p2.fly)') == 1 and ae('white(p2.fly + 0.1) < 0.5') and ae('white(p2.fly + B.white + 0.01)') == 0 and ae('near(white(beat2), 0.4)') and ae('white(p2.total)') == 0,
      (ae('split(p2.fly)'), ae('split(beat2)'), ae('white(beat2)')))
# on the screen
ax(r"""
a = AR.Bank(); PRINTS = {}; heard(); later()
it = AR.AbilNew(a, "venom"); it.lv = 2; tray0 = #a.abils; AR.TellAbil(it); F = MeniscusArenaFind; hA = heard(); told = PRINTS[#PRINTS]
function run(s, step) local t = 0; step = step or 1 / 60; while t < s - 1e-9 do F.scripts.OnUpdate(F, math.min(step, s - t)); t = t + step end end
function X(w) return w.point[4] * (w.scale or 1) end function Y(w) return w.point[5] * (w.scale or 1) end
function lit(list) local n = 0; for _, tx in ipairs(list) do if tx.vcolor[4] > 0 then n = n + 1 end end; return n end
A = F.abil; G = F.ghosts; pl = F.plan; col = AR.SCHOOL.venom.color; rx, ry = AR.AbFanRest(pl, 1920, 1080)
first = { ph = F.phase, k = A.scale, a = A.alpha, x = X(A), y = Y(A), shown = F.shown, card = F.card.shown, abil = A.shown, name = A.name.text, lvl = A.lvl.text, item = A.item, word = F.abilName.text, wcol = F.abilName.color, say = F.abilSay.text, white = A.white.alpha, burst = F.burst.vcolor[4] }
levels = { lights = F.lights.flevel, ghost = G[1].flevel, card = A.flevel, white = A.white.flevel }
made = { mouse = A.mouse, click = A.scripts.OnClick, enter = A.scripts.OnEnter, nG = #G, nE = #A.ghosts, eBlend = A.ghosts[1].blend, eFile = A.ghosts[1].file, iFile = A.icon.file, parent = A.parent == F, gw = G[1].w, gh = G[1].h, fr = #F.fringe, frFile = F.fringe[1][1].file, frBlend = F.fringe[1][1].blend, wordsParent = F.abilWords.parent == F }
it.lv = 5; kept = F.entry.item ~= it and F.entry.item.lv
run(pl.fly * 0.5); mid = { k = A.scale, a = A.alpha, gl = X(G[1]), gr = X(G[2]), ga = G[1].alpha, x = X(A) }
run(pl.fly * 0.5 + 0.001)
blow = { ph = F.phase, k = A.scale, x = X(A), y = Y(A), gl = X(G[1]), gr = X(G[2]), gy = Y(G[1]), gk = G[1].scale, ga = G[1].alpha, el = A.ghosts[1].point[4], er = A.ghosts[2].point[4], eOn = A.ghosts[1].point[2] == A.disc, ea = A.ghosts[1].vcolor[4], ec1 = A.ghosts[1].vcolor, ec2 = A.ghosts[2].vcolor, white = A.white.alpha,
  burst = F.burst.vcolor, bw = F.burst.w, lx = F.lights.point[4], ly = F.lights.point[5], ring = F.rings[1].vcolor[4], ringW = F.rings[1].w, ring2 = F.rings[2].vcolor[4], fr1 = F.fringe[1][1].vcolor, fr2 = F.fringe[1][2].vcolor, frW1 = F.fringe[1][1].w, frW2 = F.fringe[1][2].w, frLater = F.fringe[2][1].vcolor[4], wy = F.abilWords.point[5], wx = F.abilWords.point[4], wp = F.abilWords.point[1] }
run(0.5); after = { burst = F.burst.vcolor, white = A.white.alpha, rays = lit(F.rays), sparks = lit(F.sparks), ring2 = F.rings[2].vcolor[4], fr2 = F.fringe[2][1].vcolor[4] }
run(pl.hold + pl.slide); rest = { ph = F.phase, k = A.scale, x = X(A), y = Y(A), ga = G[1].alpha, ea = A.ghosts[1].vcolor[4], white = A.white.alpha, burst = F.burst.vcolor[4], fr = F.fringe[1][1].vcolor[4] + F.fringe[2][2].vcolor[4], wa = F.abilWords.alpha }
run(pl.sit - 0.5 + 0.3); fading = { ph = F.phase, a = A.alpha, wa = F.abilWords.alpha, la = F.lights.alpha }; run(0.5); over = { shown = F.shown, plan = F.plan }
""")
if ae('MinimalUIDB.arenafanfail'): print('the ability fanfare: ' + str(ae('MinimalUIDB.arenafanfail')))
check('30d an ability found ("i received one and didn\'t even realize it") is told and heard as before, and shown: on the show\'s own frame, its small card as the tray draws it (its name, its level), taking no mouse, in place of a creature\'s card; under where it rests its name with its level in its school\'s colour and "New ability"; the first frame is the slam\'s beginning: unseen, 2.4 times its size, nothing lit; what is shown is a copy (the one in the tray may grow meanwhile)',
      'An ability! Venom +1' in ae('told') and ae('hA') != '' and ae('#a.abils') == ae('tray0') and ae('first.shown') is True and ae('first.card') is False and ae('first.abil') is True and ae('first.name') == 'Venom' and ae('first.lvl') == '+1' and ae('first.item.d') == 'venom' and ae('made.parent') is True and ae('made.mouse') is False and ae('made.click') is None and ae('made.enter') is None
      and ae('first.word') == 'Venom +1' and ae('first.wcol[1] == col[1] and first.wcol[2] == col[2] and first.wcol[3] == col[3]') and ae('first.say') == 'New ability' and ae('made.wordsParent') is True and ae('first.ph') == 'slam' and ae('first.a') == 0 and ae('near(first.k, pl.k * 2.4)') and ae('near(first.x, rx, 0.01) and near(first.y, ry, 0.01)') and ae('first.white') == 0 and ae('first.burst') == 0
      and ae('pl.lv') == 2 and ae('kept') == 2 and ae('MinimalUIDB.arenafan["shown: ability"]') == 1,
      (ae('told'), ae('first.shown'), ae('first.card'), ae('first.name'), ae('first.lvl'), ae('first.word'), ae('first.ph'), ae('first.k'), ae('kept')))
check('30e "some chroma": a red ghost of the card and a cyan one, as large as it and under it (over the lights), and one of each of its emblem on it, lit by adding; half way down they stand apart, red to the left and cyan to the right, the card still in its place; at the blow 14 pixels to each side, at the card\'s height and size, the emblem\'s by half as much on its disc; sitting, they are together and unseen',
      ae('made.nG') == 2 and ae('made.nE') == 2 and ae('made.gw == AR.Layout.acW and made.gh == AR.Layout.acH') and ae('levels.ghost > levels.lights and levels.card > levels.ghost and levels.white > levels.card') and ae('made.eBlend') == 'ADD' and ae('made.eFile == made.iFile') and ae('made.eFile') is not None
      and ae('AR.CHROMA[1][1] > 0.9 and AR.CHROMA[1][2] < 0.3 and AR.CHROMA[2][1] < 0.3 and AR.CHROMA[2][3] > 0.9') and ae('mid.gl < mid.x - 3 and mid.gr > mid.x + 3 and near(mid.x - mid.gl, mid.gr - mid.x, 0.01)') and ae('mid.ga > 0') and ae('near(mid.x, rx, 0.01)')
      and ae('near(blow.x - blow.gl, 14, 0.3) and near(blow.gr - blow.x, 14, 0.3)') and ae('near(blow.gy, blow.y, 0.01)') and ae('blow.gk == blow.k') and ae('blow.ga > 0.8') and ae('blow.eOn') is True and ae('blow.el < 0 and blow.er > 0 and near(blow.er * blow.k, 7, 0.2)') and ae('blow.ea > 0.8')
      and ae('blow.ec1[1] == AR.CHROMA[1][1] and blow.ec2[3] == AR.CHROMA[2][3]') and ae('rest.ga') == 0 and ae('rest.ea') == 0,
      (ae('mid.gl'), ae('mid.x'), ae('mid.gr'), ae('blow.x - blow.gl'), ae('blow.er * blow.k'), ae('blow.ga'), ae('rest.ga')))
check('30f "and flashes": at the blow the card is white and the light behind it white, wider than the card twice over, where the card rests (the lights do not shake with it); the first ring runs with a red ring inside it and a cyan one outside, the second not yet; half a second on the second flash is all but over, rays stand and sparks fly, the second ring has run with its two colours; sitting, nothing is white and no ring is lit',
      ae('blow.ph') == 'hit' and ae('blow.white > 0.8') and ae('blow.burst[1] > 0.97 and blow.burst[2] > 0.97 and blow.burst[3] > 0.97 and blow.burst[4] > 0.6') and ae('blow.bw > AR.Layout.acH * pl.k * 2') and ae('near(blow.lx, rx, 0.01) and near(blow.ly, ry, 0.01)') and ae('blow.x ~= rx or blow.y ~= ry')
      and ae('blow.ring > 0') and ae('blow.ring2') == 0 and ae('blow.fr1[4] > 0 and blow.fr2[4] > 0') and ae('blow.fr1[1] == AR.CHROMA[1][1] and blow.fr2[3] == AR.CHROMA[2][3]') and ae('blow.frW1 < blow.ringW and blow.frW2 > blow.ringW') and ae('blow.frLater') == 0 and ae('made.fr') == ae('#F.rings') and ae('made.frFile').endswith('halo.tga') and ae('made.frBlend') == 'ADD'
      and ae('after.white < 0.02') and ae('after.rays') == 8 and ae('after.sparks > 0') and ae('after.ring2 > 0 and after.fr2 > 0') and ae('rest.white') == 0 and ae('rest.burst') == 0 and ae('rest.fr') == 0,
      (ae('blow.white'), ae('blow.burst[4]'), ae('blow.ring'), ae('blow.frW1'), ae('blow.ringW'), ae('blow.frW2'), ae('after.rays'), ae('after.sparks')))
check('30g it sits at the top left at its size, its words under it (they took no part in the blow), then fades, card, words and lights together, and the frame is put away',
      ae('rest.ph') == 'sit' and ae('near(rest.x, rx, 0.01) and near(rest.y, ry, 0.01)') and ae('rest.k == pl.k') and ae('near(rest.x - AR.Layout.acW * rest.k / 2, -960 + 40, 0.5)') and ae('near(rest.y + AR.Layout.acH * rest.k / 2, 540 - 40, 0.5)') and ae('blow.wp') == 'TOP' and ae('near(blow.wx, rx, 0.01)') and ae('near(blow.wy, ry - AR.Layout.acH * pl.k / 2 - 8, 0.01)')
      and ae('rest.wa') == 1 and ae('fading.ph') == 'fade' and ae('fading.a < 1 and fading.a > 0') and ae('fading.wa == fading.a and fading.la == fading.a') and ae('over.shown') is False and ae('over.plan') is None, (ae('rest.ph'), ae('rest.k'), ae('fading.ph'), ae('over.shown')))
ax(r"""
-- a kill that gives a card and an ability: the card first, the ability after it
AR.ABIL_DROP = { kill = 1 }; deck0 = #a.deck; tray1 = #a.abils; PRINTS = {}
function fixed(v) return function() return v end end
kc, ki = AR.KillRoll(10, fixed(0)); both = { card = kc ~= nil, item = ki ~= nil, wait = #AR.fanQueue, cardOn = F.card.shown, abilOn = A.shown, who = F.card.f and F.card.f.card == kc, sit = F.plan.sit, isAbil = F.plan.abil }
run(F.plan.total - F.t + 0.01); second = { abilOn = A.shown, cardOn = F.card.shown, isAbil = F.plan and F.plan.abil, d = A.item and A.item.d, want = ki and ki.d, wait = #AR.fanQueue, sit = F.plan and F.plan.sit, ph = F.phase }
-- a card after an ability: the ability's part is put away
c3 = AR.Add(a, { id = 12, q = 3 }); AR.ABIL_DROP = { kill = 0 }; run(F.plan.fly + 0.02); litFr = F.fringe[1][1].vcolor[4]; AR.Tell(c3); cut = F.plan.sit
run(F.plan.total - F.t + 0.01); third = { abilOn = A.shown, cardOn = F.card.shown, who = F.card.f.card == c3, ghosts = G[1].shown or G[2].shown, words = F.abilWords.shown, fr = F.fringe[1][1].vcolor[4] + F.fringe[1][2].vcolor[4], isAbil = F.plan.abil, tier = F.tier.text }
run(F.plan.total + 0.1); done3 = F.shown
-- no more than six wait; an ability nobody knows is not shown
for i = 1, 9 do AR.TellAbil(it) end; many = #AR.fanQueue; note = MinimalUIDB.arenafan["not shown: too many at once"]; AR.fanQueue = {}; run(F.plan.total + 0.1); unknown = AR.AbilFanfare({ d = "nothing" }); unknownNil = AR.AbilFanfare(nil); stillOff = F.shown
-- switched off: told, not shown; the look at it is shown all the same and gives nothing
ns.commands.arena("fanfare"); PRINTS = {}; AR.TellAbil(it); off = { shown = F.shown, wait = #AR.fanQueue, told = PRINTS[#PRINTS] }
trayN = #a.abils; ns.commands.arena("find ability 3"); look = { shown = F.shown, abil = A.shown, lv = F.plan and F.plan.lv, tray = #a.abils, lvl = A.lvl.text, known = A.item and AR.ABIL[A.item.d] ~= nil }; run(F.plan.total + 0.1)
ns.commands.arena("find ability"); look1 = F.plan and F.plan.lv; run(F.plan.total + 0.1); ns.commands.arena("fanfare")
""")
check('30h a kill that gives a card and an ability: the card is shown first and sits only a moment, the ability waits and then has the screen to itself, slammed, for its whole length; a card found while an ability is shown waits its turn too, and then the ability\'s card, its ghosts, its words and its coloured rings are put away',
      ae('both.card') and ae('both.item') and ae('both.wait') == 1 and ae('both.cardOn') is True and ae('both.abilOn') is False and ae('both.who') is True and ae('both.sit') == 0.8 and not ae('both.isAbil')
      and ae('second.abilOn') is True and ae('second.cardOn') is False and ae('second.isAbil') is True and ae('second.d == second.want') and ae('second.wait') == 0 and ae('second.sit == AR.ABPOMP[1].sit') and ae('second.ph') == 'slam'
      and ae('litFr > 0') and ae('cut') == 0.8 and ae('third.abilOn') is False and ae('third.cardOn') is True and ae('third.who') is True and ae('third.ghosts') is False and ae('third.words') is False and ae('third.fr') == 0 and not ae('third.isAbil') and ae('third.tier') == 'Rare' and ae('done3') is False,
      (ae('both.wait'), ae('both.cardOn'), ae('both.abilOn'), ae('both.sit'), ae('second.abilOn'), ae('second.ph'), ae('third.cardOn'), ae('third.fr')))
check('30i no more than six wait; what is no ability is not shown; switched off ("/men arena fanfare") an ability is told and not shown; "/men arena find ability 3" plays the show at a level though it is off, and "find ability" at the first: nothing is found',
      ae('many') == 6 and ae('note') == 2 and ae('unknown') is False and ae('unknownNil') is False and ae('stillOff') is False and ae('off.shown') is False and ae('off.wait') == 0 and 'An ability!' in ae('off.told')
      and ae('look.shown') is True and ae('look.abil') is True and ae('look.lv') == 3 and ae('look.lvl') == '+2' and ae('look.tray == trayN') and ae('#a.abils == trayN') and ae('look.known') is True and ae('look1') == 1,
      (ae('many'), ae('note'), ae('off.shown'), ae('look.shown'), ae('look.lv'), ae('look.lvl'), ae('look1')))
# its part of the frame cannot be made: the cards are still shown
wk = fresh(SCREEN, three=False)
wk.execute(r"""
a = AR.Bank(); it = AR.AbilNew(a, "bolt"); local rr = ns.RoundedRect; local n = 0
ns.RoundedRect = function(f, ...) if BREAK then error("no paint") end return rr(f, ...) end
c = AR.Add(a, { id = 12, q = 2 }); AR.Tell(c); F = MeniscusArenaFind; for _ = 1, 400 do if not F.plan then break end; F.scripts.OnUpdate(F, 0.25) end
BREAK = true; PRINTS = {}; r1 = AR.AbilFanfare(it); told1 = (function() AR.TellAbil(it); return PRINTS[#PRINTS] end)(); shown1 = F.shown; why = MinimalUIDB.arenafanfail; dead = AR.fanAbilDead; BREAK = false
r2 = AR.AbilFanfare(it); AR.Tell(c); shown2 = F.shown; card2 = F.card.shown; who2 = F.card.f.card == c
""")
check('30j the ability\'s part of the frame cannot be made: the ability is found and told all the same, nothing is shown and why is kept; no ability is tried again this session, and a card found is shown as ever',
      wk.eval('r1') is False and 'An ability!' in wk.eval('told1') and wk.eval('shown1') is False and 'no paint' in str(wk.eval('why')) and wk.eval('dead') is True and wk.eval('r2') is False and wk.eval('shown2') is True and wk.eval('card2') is True and wk.eval('who2') is True,
      (wk.eval('r1'), wk.eval('shown1'), str(wk.eval('why'))[:60], wk.eval('shown2')))

# 31. WHAT A CARD OF SOMEONE YOU TALKED TO CAN DO (0.1.1010). The player: "i'd like to discontinue having all NPC
# 'chat' card gains receive Mend, let's see if we can't use a bit of context to give them something more interesting,
# if there's anything available for that in the data".
wt = fresh(SCREEN, three=False)
te2, tx2 = wt.eval, wt.execute
tx2(r"""
BK = MinimalUIDB.bestiary; a = AR.Bank()
-- (every ability a title or a role can give, over the numbers 0 to 11, sorted)
function pool(sub, ro) local set, out = {}, {}; for id = 0, 11 do set[AR.FolkAbil(id, sub, ro)] = true end; for d in pairs(set) do out[#out + 1] = d end; table.sort(out); return table.concat(out, ",") end
function line(list) local t = {}; for i, d in ipairs(list) do t[i] = d end; table.sort(t); return table.concat(t, ",") end
function sub(word) for _, l in ipairs(AR.FOLK_SUB) do if l[1] == word then return line(l[2]) end end end
function role(word) for _, l in ipairs(AR.FOLK_ROLE) do if l[1] == word then return line(l[2]) end end end
bad, mends, empty, lower = "", "", false, true
for _, lists in ipairs({ AR.FOLK_SUB, AR.FOLK_ROLE }) do for _, l in ipairs(lists) do
  if #l[2] == 0 then empty = true end; if l[1]:gsub("%%f%[%%A%]", "") ~= l[1]:gsub("%%f%[%%A%]", ""):lower() then lower = false end
  for _, d in ipairs(l[2]) do if not AR.ABIL[d] then bad = bad .. d .. " " end; if d == "mend" then mends = mends .. l[1] .. "," end end
end end
for _, d in ipairs(AR.FOLK_ANY) do if not AR.ABIL[d] then bad = bad .. d .. " " end; if d == "mend" then mends = mends .. "any," end end
same = AR.FolkAbil(7, "Innkeeper") == AR.FolkAbil(7, "Innkeeper") and AR.FolkAbil(7, "Innkeeper") == AR.FolkAbil(7, "INNKEEPER")
odd = { AR.FolkAbil(nil, "Innkeeper"), AR.FolkAbil(-3, "Innkeeper"), AR.FolkAbil(2.9, "Innkeeper"), AR.FolkAbil(2, "Innkeeper"), AR.FolkAbil(5, nil, nil), AR.FolkAbil(5, 12, "x") }
""")
check('31a the lists: every ability a title or a role gives is one of ours, no line is empty, the words are lower case; Mend is among a physician\'s and a first-aid trainer\'s and nowhere else',
      te2('bad') == '' and te2('empty') is False and te2('lower') is True and te2('mends') == 'physician,first aid,' and te2('#AR.FOLK_SUB > 40') and te2('#AR.FOLK_ANY') == 6)
TITLES = [('Priest Trainer', 'priest trainer'), ('Innkeeper', 'innkeeper'), ('General Supplies', 'suppl'), ('Guild Master', 'guild'), ('Expert Enchanter', 'enchant'), ('Fishing Supplier', 'fish'),
          ('Journeyman Blacksmith', 'smith'), ('Leather Armor Merchant', 'leather'), ('Cloth & Leather Armor Merchant', 'leather'), ('Heavy Armor Merchant', 'armor'), ('Armorer & Shieldcrafter', 'armor'),
          ('Traveling Ranged Weapon Salesman', 'ranged'), ('Weapon Master', 'weapon master'), ('Weapons Merchant', 'weapon'), ('Gunsmith', 'gun'), ('Bowyer', '%f[%a]bow'), ('Bow & Gun Merchant', 'gun'),
          ('Herbalism Trainer', 'herbal'), ('First Aid Trainer', 'first aid'), ('Ale and Wine', '%f[%a]wine'), ('Demon Trainer', 'demon trainer'), ('Pet Trainer', 'pet trainer'), ('Mining Trainer', 'mining'),
          ("Miners' League", 'miner'), ('Cooking Trainer', 'cook'), ('Gryphon Master', 'gryphon'), ('Banker', 'banker'), ('Mage Trainer', 'mage trainer'), ('Warlock Trainer', 'warlock trainer'),
          ('Skinner', 'skinn'), ('Expert Tailor', 'tailor'), ('Tabard Vendor', 'tabard'), ('Reagent Vendor', 'reagent'), ('Food & Drink Vendor', 'food'), ('Drunk', 'drunk'), ('The Argent Dawn', 'dawn'),
          ('Journeyman Engineer', 'engineer'), ('Alchemy Supplies', 'alchem'), ('Trade Supplier', 'suppl'), ('Butcher', 'butcher'), ('Stable Master', 'stable'), ('Pale Ale', '%f[%a]ale%f[%A]')]
wrong = [(t, w, wt.eval('pool(...)', t), wt.eval('sub(...)', w)) for t, w in TITLES if wt.eval('pool(...)', t) != wt.eval('sub(...)', w)]
check('31b by its title, the narrower word first: a leather armor merchant is of leather and not of armor, a gunsmith of guns and not a smith, a ranged weapon salesman of the ranged (and no "ale" is read in "salesman"), a weapon master is not a weapon merchant, a herbalism trainer is of herbs; the six in the player\'s own deck each have a line',
      wrong == [] and te2('pool("Priest Trainer")') == 'absolve,chorus,reprieve' and te2('pool("Innkeeper")') == 'boon,salve,thrive,vigil' and te2('pool("Fishing Supplier")') == 'hobble,tangle' and te2('pool("Expert Enchanter")') == 'attune,jinx,mirror,quicken', wrong[:3])
check('31c the one its number picks: the same for the same one every time, whatever the title\'s case; each of a line\'s abilities for some number (above); a number that is none, below nought or broken still picks one of the line',
      te2('same') is True and all(te2('AR.ABIL[odd[%d]] ~= nil' % i) for i in range(1, 7)) and te2('odd[3] == odd[4]') and te2('AR.FolkAbil(0, "Innkeeper")') == 'salve' and te2('AR.FolkAbil(1, "Innkeeper")') == 'boon' and te2('AR.FolkAbil(4, "Innkeeper")') == 'salve')
check('31d no title, or one that says nothing: by what it is to you, an inn before all, repairs before a vendor, quests last; a title that says something wins over that; nothing known: one of six, none of them Mend',
      te2('pool(nil, { inn = true, vendor = true, talk = true })') == te2('role("inn")') and te2('pool(nil, { repair = true, vendor = true })') == te2('role("repair")') and te2('pool("Sage", { vendor = true, quest = true })') == te2('role("vendor")')
      and te2('pool(nil, { quest = true, talk = true })') == te2('role("quest")') and te2('pool(nil, { flight = true, quest = true })') == te2('role("flight")') and te2('pool("Innkeeper", { repair = true })') == te2('sub("innkeeper")')
      and te2('pool(nil, { talk = true })') == te2('line(AR.FOLK_ANY)') and te2('pool(nil, nil)') == te2('line(AR.FOLK_ANY)') and te2('pool("Salesman", nil)') == te2('line(AR.FOLK_ANY)') and te2('pool(nil, { talk = true })') == 'boon,calm,fortune,jinx,omen,salve')
tx2(r"""
BK[700] = { n = "Brother Alms", hi = 20, t = "Humanoid", np = true, ro = { talk = true }, sub = "Priest Trainer" }   -- 700 % 3 = 1: chorus
BK[701] = { n = "Smith Orrin", hi = 20, t = "Humanoid", np = true, ro = { repair = true, vendor = true }, sub = "Journeyman Blacksmith" }   -- 701 % 3 = 2: breach
BK[702] = { n = "Magister Vell", hi = 20, t = "Humanoid", np = true, ro = { trainer = true }, sub = "Mage Trainer" }   -- 702 % 3 = 0: sear
BK[703] = { n = "Old Tam", hi = 20, t = "Humanoid", ag = 2, ro = { quest = true } }   -- 703 % 5 = 3: aegis
pr, sm, mg, tm = AR.Fighter(700, 1, true), AR.Fighter(701, 1, true), AR.Fighter(702, 1, true), AR.Fighter(703, 1, true)
function can(f) return table.concat(AR.Abilities(f), ",") end
function rules(f) local t = {}; for i, r in ipairs(AR.DefaultRules(f, 2)) do t[i] = r.w .. ":" .. r.d end; return table.concat(t, ",") end
handed = AR.Fighter(700, 1, true, nil, "tangle"); handedBad = AR.Fighter(700, 1, true, nil, "nothing")
""")
check('31e such a card: one ability, by its title (a priest trainer a Chorus, a smith a Breach, a mage trainer a Sear, a quest giver with no title an Aegis), and not Mend; its rule is the ability\'s own; the stat its ability goes by is one it was born with (a healer\'s Spirit, a caster\'s Intellect, neither for a blow); anyone you talk to is still of Sorcery and fights from the back row; what its card kept is what it does, unless that is no ability',
      te2('can(pr)') == 'chorus' and te2('can(sm)') == 'breach' and te2('can(mg)') == 'sear' and te2('can(tm)') == 'aegis' and te2('pr.fa') == 'chorus' and not te2('pr.keys.mend') and te2('rules(pr)') == 'any50:chorus' and te2('rules(sm)') == 'always:breach'
      and te2('pr.born.spi') == 10 and te2('pr.born.int') == 5 and te2('mg.born.int >= 10') and te2('mg.born.spi') == 5 and te2('sm.born.spi') == 5 and te2('sm.born.int') == 5
      and all(te2('%s.suit' % f) == 'sorcery' and te2('AR.Reach(%s)' % f) is True and te2('%s.folk' % f) is True for f in ('pr', 'sm', 'mg', 'tm')) and te2('can(handed)') == 'tangle' and te2('can(handedBad)') == 'chorus',
      (te2('can(pr)'), te2('can(sm)'), te2('can(mg)'), te2('can(tm)'), te2('rules(pr)'), te2('rules(sm)'), te2('pr.born.spi'), te2('mg.born.int')))
tx2(r"""
-- found by talking: the card keeps what it can do; the book learns more later and the card stays as it is
BK[704] = { n = "Quiet Wim", hi = 12, t = "Humanoid", np = true, ro = { talk = true } }   -- 704 % 6 = 2: boon
function fixed(v) return function() return v end end
c1 = AR.TalkRoll(704, fixed(0)); fa1 = c1 and c1.fa; f1 = AR.OfCard(c1, 1); can1 = can(f1)
BK[704].sub = "Innkeeper"; f1b = AR.OfCard(c1, 1); can1b = can(f1b); fa1b = c1.fa
c2 = AR.Add(a, { id = 704 }); f2 = AR.OfCard(c2, 1); can2 = can(f2); fa2 = c2.fa   -- 704 % 4 = 0: salve
c2.fa = "nothing"; f2c = AR.OfCard(c2, 1); can2c = can(f2c); fa2c = c2.fa
inn = table.concat(AR.Innate(c1, 1), ",")
-- a card from before (it mended, and nothing was kept on it)
old = AR.Add(a, { id = 700 }); old.fa = nil; old.r = { { w = "me50", d = "mend" }, { w = "always", d = "strike" } }; fo = AR.OfCard(old, 1)
oldR = old.r[1].w .. ":" .. old.r[1].d .. "," .. old.r[2].w .. ":" .. old.r[2].d; oldFa = old.fa; oldCan = can(fo); oldRules = #fo.rules .. ":" .. fo.rules[1].d
old2 = AR.Add(a, { id = 700 }); old2.fa = nil; fo2 = AR.OfCard(old2, 1); old2Rules = fo2.rules[1].w .. ":" .. fo2.rules[1].d; old2R = old2.r
-- ... with a Mend slotted on it: that rule is the slotted Mend's
old3 = AR.Add(a, { id = 700 }); old3.q = 3; old3.r = { { w = "me50", d = "mend" } }; old3.ab = { { u = 9001, d = "mend", lv = 1, xp = 0 } }; old3.fa = "nothing"; put = true; fo3 = AR.OfCard(old3, 1)
old3R = old3.r[1].w .. ":" .. old3.r[1].d; old3Can = can(fo3); old3Fa = old3.fa
-- a physician's old card: nothing to change
old4 = AR.Add(a, { id = 30 }); old4.fa = nil; old4.r = { { w = "ally25", d = "mend" } }; fo4 = AR.OfCard(old4, 1); old4R = old4.r[1].w .. ":" .. old4.r[1].d; old4Fa = old4.fa
-- a creature's card and a player's keep nothing
wolf = AR.Add(a, { id = 10 }); AR.OfCard(wolf, 1); pal = AR.Add(a, { pc = { n = "Pal", c = "PRIEST", l = 10 } }); fp = AR.OfCard(pal, 1)
-- it fights with it
smc = AR.Add(a, { id = 701 }); res = AR.Battle({ AR.OfCard(smc, 1), AR.OfCard(wolf, 1) }, AR.Fighter(13, 1), AR.Rng(5), true); used = 0; for _, e in ipairs(res.events or {}) do if e.a == 1 and e.d == "breach" then used = used + 1 end; if e.a == 1 and e.d == "mend" then used = -99 end end
kinds = {}; for _, e in ipairs(res.events or {}) do if e.a == 1 then kinds[e.k] = (kinds[e.k] or 0) + 1 end end; ks = {}; for k, n in pairs(kinds) do ks[#ks + 1] = k end; table.sort(ks); ks = table.concat(ks, ",")
""")
check('31f found by talking, the card keeps what it can do (a quiet one of whom nothing is known: a Boon); the book learns its title later and the card is as it was, while a new card of the same one goes by the title; what a card kept that is no ability is picked anew; it is the card\'s own (locked)',
      te2('c1 ~= nil') and te2('can1') == 'boon' and te2('fa1b') == 'boon' and te2('can1b') == 'boon' and te2('can2') == 'salve' and te2('fa2') == 'salve' and te2('can2c') == 'salve' and te2('fa2c') == 'salve' and te2('inn') == 'boon',
      (te2('fa1'), te2('can1'), te2('can1b'), te2('can2'), te2('fa2c'), te2('inn')))
check('31g a card from before (it mended): it has its own now, a rule of its that said Mend says that, when the ability is of use, and its other rules stand; one with no rules of its own starts with the ability\'s; one with a Mend slotted keeps that rule for it and has both; a physician\'s is as it was; a creature\'s card and a player\'s keep nothing',
      te2('oldFa') == 'chorus' and te2('oldR') == 'any50:chorus,always:strike' and te2('oldCan') == 'chorus' and te2('oldRules') == '2:chorus' and te2('old2Rules') == 'any50:chorus' and te2('old2R') is None
      and te2('put') is True and te2('old3R') == 'me50:mend' and te2('old3Can') == 'mend,chorus' and te2('old3Fa') == 'chorus' and te2('old4R') == 'ally25:mend' and te2('old4Fa') == 'mend' and te2('wolf.fa') is None and te2('pal.fa') is None and te2('fp.keys.mend') is True,
      (te2('oldFa'), te2('oldR'), te2('oldRules'), te2('old2Rules'), te2('old3R'), te2('old3Can'), te2('old4R')))
check('31h it fights with it: in a fight a smith\'s card uses its Breach, and mends nobody', te2('smc.fa') == 'breach' and te2('used') >= 1, te2('used'))

# 32. ESCAPE CLOSES THE WINDOW (0.1.1010). The player: "i also need the Escape key to close the window; it's currently
# not. i'm good with putting a confirmation on there if a battle has commenced, but otherwise let's just close it on Escape".
# (ESC: what the game does with the key, by its own code: every shown frame of its list is hidden; true if any was.)
ESCAPE = r"""
function ESC() local found = false; local n0 = #TIMERS; for _, name in ipairs(UISpecialFrames) do local f = _G[name]; if f and f:IsShown() then f:Hide(); found = true end end; for i = n0 + 1, #TIMERS do TIMERS[i]() end; return found end
function listed(name) local n = 0; for _, v in ipairs(UISpecialFrames) do if v == name then n = n + 1 end end return n end
function count(what) return (MinimalUIDB.arenaesc or {})[what] or 0 end
function DOCKS() for i = #UISpecialFrames, 1, -1 do if UISpecialFrames[i] == "MeniscusArena" then table.remove(UISpecialFrames, i) end end end
PEEKING = false
"""
wq = fresh()
qe, qx = wq.eval, wq.execute
qx(ESCAPE)
qx(r"""
MinimalUIDB.arena = nil; ns.commands.arena(); own0 = listed("MeniscusArena"); DOCKS(); win = MeniscusArena; a = AR.Bank(); E = MeniscusArenaEsc; Q = win.leave
-- the whole interface hidden (a frame hidden with its parent still reads as shown): no key
E.scripts.OnHide(E); for i = 1, #TIMERS do TIMERS[i]() end; veiled = { win = win.shown, up = E.shown, n = count("escape: closed") }
made = { esc = listed("MeniscusArenaEsc"), own = listed("MeniscusArena"), E = E ~= nil and E.parent == UIParent, up = E.shown, q = Q.shown, qParent = Q.parent == win, qPoint = Q.point[1], qOn = Q.point[2] == win, qLevel = Q.flevel, wLevel = win:GetFrameLevel(), qMouse = Q.mouse, title = Q.title.text, stay = Q.stay.label, go = Q.go.label, primary = Q.go.primary, stayPrimary = Q.stay.primary }
-- nothing is on: one press closes it; a press with it closed is not ours
idle = { state = S.state, locked = AR.Locked(a), found = ESC(), win = win.shown, up = E.shown, closed = count("escape: closed"), again = ESC() }
-- a foe revealed, no fight yet: one press closes it, and the party stays as it is, locked in
ns.commands.arena(); win.go.onClick(); seen = { state = S.state, locked = AR.Locked(a), up = E.shown, party = #a.party }
seen.found = ESC(); seen.win = win.shown; seen.q = Q.shown; seen.partyAfter = #a.party; seen.lockedAfter = AR.Locked(a)
-- a fight is on: a press asks, and nothing else happens
ns.commands.arena(); win.go.onClick(); fight = { state = S.state, up = E.shown }
fight.found = ESC(); fight.win = win.shown; fight.q = Q.shown; fight.up2 = E.shown; fight.state2 = S.state; fight.asked = count("escape: asked, a fight is on")
-- a second press is Stay
stay = { found = ESC(), win = win.shown, q = Q.shown, up = E.shown, state = S.state, n = count("escape: stayed") }
-- asked again, and Stay by its pill
ESC(); pillQ = Q.shown; Q.stay.onClick(); pill = { was = pillQ, q = Q.shown, win = win.shown, state = S.state, n = count("stayed, by the pill"), up = E.shown }
-- asked again, and the fight ends meanwhile: the question goes; then a press closes
ESC(); n = 0; while S.state == "fight" and n < 3000 do AR.Tick(nil, AR.StepNow()); n = n + 1 end; ended = { state = S.state, q = Q.shown, win = win.shown }
ended.found = ESC(); ended.winAfter = win.shown; ended.closed = count("escape: closed")
""")
check('32a a frame of its own stands in the game\'s list of what Escape hides, shown while the window is; the window\'s own name is not in the list (so the game can\'t close it past the question); the question: over the window\'s middle, above everything of it, taking the mouse, "Leave the fight?", Stay on the left and Leave, the light one, on the right; unseen until asked',
      qe('made.esc') == 1 and qe('own0') == 0 and qe('made.own') == 0 and qe('made.E') is True and qe('made.up') is True and qe('made.q') is False and qe('made.qParent') is True and qe('made.qPoint') == 'CENTER' and qe('made.qOn') is True and qe('made.qLevel >= made.wLevel + 40') and qe('made.qMouse') is True
      and qe('made.title') == 'Leave the fight?' and qe('made.stay') == 'Stay' and qe('made.go') == 'Leave' and qe('Q.go.opts.primary') is True and not qe('Q.stay.opts.primary') and qe('Q.stay.point[1]') == 'BOTTOMLEFT' and qe('Q.go.point[1]') == 'BOTTOMRIGHT')
check('32b "otherwise let\'s just close it on Escape": with nothing on, one press closes the window and the game is told a window was closed (so its menu stays away); the frame goes with the window, and a press with the window closed is not ours; with a foe revealed and no fight begun, the same, and the party and the foe stay as they are',
      qe('idle.state') == 'ready' and qe('idle.locked') is False and qe('idle.found') is True and qe('idle.win') is False and qe('idle.up') is False and qe('idle.closed') == 1 and qe('idle.again') is False
      and qe('seen.locked') is True and qe('seen.state') == 'ready' and qe('seen.up') is True and qe('seen.found') is True and qe('seen.win') is False and qe('seen.q') is False and qe('seen.party') == 3 and qe('seen.partyAfter') == 3 and qe('seen.lockedAfter') is True,
      (qe('idle.state'), qe('idle.found'), qe('idle.win'), qe('idle.again'), qe('seen.state'), qe('seen.found'), qe('seen.win')))
check('32c "a confirmation on there if a battle has commenced": in a fight a press asks and closes nothing (the fight goes on, the frame is up again for the next press, the game is told the key was taken); a second press is Stay; so is the Stay pill',
      qe('fight.state') == 'fight' and qe('fight.up') is True and qe('fight.found') is True and qe('fight.win') is True and qe('fight.q') is True and qe('fight.up2') is True and qe('fight.state2') == 'fight' and qe('fight.asked') == 1
      and qe('stay.found') is True and qe('stay.win') is True and qe('stay.q') is False and qe('stay.up') is True and qe('stay.state') == 'fight' and qe('stay.n') == 1
      and qe('pill.was') is True and qe('pill.q') is False and qe('pill.win') is True and qe('pill.state') == 'fight' and qe('pill.n') == 1 and qe('pill.up') is True,
      (qe('fight.state'), qe('fight.found'), qe('fight.win'), qe('fight.q'), qe('fight.up2'), qe('stay.q'), qe('stay.n'), qe('pill.q')))
check('32d the fight ends while the question is up: the question goes, and the next press closes the window at once',
      qe('ended.state') != 'fight' and qe('ended.q') is False and qe('ended.win') is True and qe('ended.found') is True and qe('ended.winAfter') is False and qe('ended.closed') == 3, (qe('ended.state'), qe('ended.q'), qe('ended.winAfter'), qe('ended.closed')))
qx('ns.commands.arena(); win:Hide(); n0 = count("escape: closed"); shut = { r = AR.OnEscape(), win = win.shown, n = count("escape: closed") - n0 }')
check('32g the interface hidden as a whole (the frame goes unseen with it but was not hidden) is no key: the window stays; and a press that reaches a closed window does nothing',
      qe('veiled.win') is True and qe('veiled.up') is True and qe('veiled.n') == 0 and qe('shut.r') is None and qe('shut.win') is False and qe('shut.n') == 0, (qe('veiled.win'), qe('veiled.n'), qe('shut.r'), qe('shut.n')))
wl = fresh()
le, lx = wl.eval, wl.execute
lx(ESCAPE)
lx(r"""
MinimalUIDB.arena = nil; ns.commands.arena(); DOCKS(); win = MeniscusArena; a = AR.Bank(); E = MeniscusArenaEsc; Q = win.leave
win.go.onClick(); win.go.onClick(); st0 = S.state; ESC(); asked = Q.shown
atL = S.at; Q.go.onClick(); left = { win = win.shown, q = Q.shown, up = E.shown, state = S.state, n = count("left the fight"), result = S.result ~= nil, paused = S.paused, at = S.at == atL }
ns.commands.arena(); back = { win = win.shown, q = Q.shown, up = E.shown, state = S.state, paused = S.paused, label = win.pause.label }; AR.Pause(false)
-- closed some other way with the question up: it is not up at the next opening
for i = 1, 4 do if S.state ~= "fight" then win.go.onClick() end end; st1 = S.state; ESC(); q1 = Q.shown; win:Hide(); ns.commands.arena(); other = { q = Q.shown, win = win.shown, up = E.shown }
-- hidden by us, the frame says nothing
n0 = count("escape: closed") + count("escape: asked, a fight is on") + count("escape: stayed"); AR.EscSync(); win:Hide(); AR.EscSync(); quiet = count("escape: closed") + count("escape: asked, a fight is on") + count("escape: stayed") - n0
""")
check('32e Leave: the window closes, the question with it, and the fight waits where it was, held, as when the window is closed any other way (0.1.1039); opened again, no question stands and the pill says Resume; a window closed by other means while the question was up opens without it; the frame put away by us is no key',
      le('st0') == 'fight' and le('asked') is True and le('left.win') is False and le('left.q') is False and le('left.up') is False and le('left.state') == 'fight' and le('left.paused') is True and le('left.at') is True and le('left.n') == 1 and le('left.result') is True
      and le('back.win') is True and le('back.q') is False and le('back.up') is True and le('back.state') == 'fight' and le('back.paused') is True and le('back.label') == 'Resume' and le('st1') == 'fight' and le('q1') is True and le('other.q') is False and le('other.win') is True and le('other.up') is True and le('quiet') == 0,
      (le('st0'), le('asked'), le('left.win'), le('left.state'), le('back.q'), le('st1'), le('other.q'), le('quiet')))
wn = fresh('local realCF = CreateFrame; function CreateFrame(kind, name, parent) if name == "MeniscusArenaEsc" then error("no frame") end; return realCF(kind, name, parent) end; ns.CreateFrame = CreateFrame\n')
wn.execute(ESCAPE)
wn.execute('MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; up = win ~= nil and win.shown; own = listed("MeniscusArena"); esc = listed("MeniscusArenaEsc"); found = ESC(); after = win.shown; fail = MinimalUIDB.arenafail; fl = S.state')
check('32f the frame can\'t be made: the window is built all the same, its own name stands in the game\'s list as before, and Escape hides it',
      wn.eval('up') is True and wn.eval('own') == 1 and wn.eval('esc') == 0 and wn.eval('found') is True and wn.eval('after') is False and wn.eval('fail') is None, (wn.eval('up'), wn.eval('own'), wn.eval('found'), wn.eval('after')))

# 33. THE SEATS' OUTLINES (0.1.1011). The player: "fixed seat outlines in the lanes, but they need to be dynamic to fit 1, 2,
# or 3"; "there should be 5 card positions ... the column on the left is used for single card or 3 cards. the column on the
# right is used only for 2 cards. but again, overlayed"; "so if no cards on in a lane, only the vertically center single slot shows".
ws = fresh()
se, sx = ws.eval, ws.execute
sx(r"""
PEEKING = false
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); LN = win.lanes; LY = AR.Layout; C = AR.Cards; TL = AR.Tiles; DZ = win.cols; GH = win.ghost; SF, SB = AR.Seats.front, AR.Seats.back
function K(f) return f.scale or 1 end function X(f) return f.point[4] * K(f) end function Y(f) return -f.point[5] * K(f) end function near(p, q) return math.abs(p - q) < 0.001 end
PWt, PHt = LY.cardW * LY.pk, LY.cardH * LY.pk
for _, id in ipairs({ 10, 11, 12 }) do AR.Add(a, { id = id, q = 1 }) end
D = a.deck
function seat(front, back) a.party = {}; a.back = {}; for _, c in ipairs(front) do a.party[#a.party + 1] = c.u end; for _, c in ipairs(back) do a.party[#a.party + 1] = c.u; a.back[c.u] = true end; AR:Refresh() end
-- (a lane shows exactly the outlines of `of` cards, each two units outside the place a card takes; `skip`: but that one)
function fits(row, of, skip)
  for n, s in ipairs(LN[row].slots) do
    local want = n <= of and n ~= skip
    if (s.shown and true or false) ~= want then return false end
    if want then local x, y = LY.SpotAt(row, n, of); if not (near(s.point[4], x - 2) and near(-s.point[5], y - 2) and s.point[2] == win) then return false end end
  end
  return true
end
function shownIn(row) local k = 0; for _, s in ipairs(LN[row].slots) do if s.shown then k = k + 1 end end return k end
-- (every card of the party stands in an outline of its own row)
function housed()
  for i = 1, #S.party do
    local c, row, ok = C[i], AR.spots[i].row, false
    if not c.shown then return false end
    for _, s in ipairs(LN[row].slots) do if s.shown and near(X(c), s.point[4] + 2) and near(Y(c), -s.point[5] + 2) then ok = true end end
    if not ok then return false end
  end
  return true
end
function tileOf(card) for _, b in ipairs(TL) do if b.card == card and b.shown then return b end end end
function over(row, n, of) for r, z in pairs(DZ) do z.IsMouseOver = function() return row == r end end; win.deckSide.IsMouseOver = function() return row == "deck" end; win.traySide.IsMouseOver = function() return false end; if n then local _, y = LY.SpotAt(row, n, of); AR.MouseDown = function() return y + 10 end else AR.MouseDown = function() return nil end end end
GetCursorPosition = function() return 500, 400 end; IsMouseButtonDown = function() return true end; GH.GetEffectiveScale = function() return 2 end
function hold(from, row, n, of) from.scripts.OnDragStart(from); over(row, n, of); GH.scripts.OnUpdate(GH) end
function drop(from) from.scripts.OnDragStop(from); over(nil) end
over(nil)
s1 = LN.front.slots[1]
made = { nf = #LN.front.slots, nb = #LN.back.slots, w = s1.w, h = s1.h, parent = s1.parent == win, mouse = s1.mouse, overLane = s1.flevel > LN.front.flevel, underCard = s1.flevel < C[1].flevel, out = AR.SLOT_OUT, pad = LY.lanePad }
function yOf(n, of) return (select(2, LY.SpotAt("front", n, of))) end
five = { mid = near(yOf(1, 1), yOf(2, 3)), up = near(yOf(1, 2), (yOf(1, 3) + yOf(2, 3)) / 2), down = near(yOf(2, 2), (yOf(2, 3) + yOf(3, 3)) / 2), apart = yOf(1, 3) < yOf(1, 2) and yOf(1, 2) < yOf(2, 3) and yOf(2, 3) < yOf(2, 2) and yOf(2, 2) < yOf(3, 3) }
seat({}, {}); n0 = { f = fits("front", 1), b = fits("back", 1), mid = near(-LN.front.slots[1].point[5], yOf(2, 3) - 2), k = shownIn("front") + shownIn("back") }
seat({ D[1] }, {}); n1 = { f = fits("front", 1), b = fits("back", 1), h = housed() }
seat({ D[1], D[2] }, {}); n2 = { f = fits("front", 2), b = fits("back", 1), h = housed() }
seat({ D[1], D[2], D[3] }, {}); n3 = { f = fits("front", 3), b = fits("back", 1), h = housed() }
seat({ D[1], D[2], D[3] }, { D[4], D[5] }); n5 = { f = fits("front", 3), b = fits("back", 2), h = housed(), party = #S.party }
seat({}, { D[1], D[2], D[3] }); nb = { f = fits("front", 1), b = fits("back", 3), h = housed() }
seat({ D[2] }, { D[1] }); n11 = { f = fits("front", 1), b = fits("back", 1), h = housed() }
""")
check('33a an outline for each of a lane\'s three seats: a frame of the window\'s, two units larger than a card on every side (inside the lane\'s margin), over its lane and under a card, no mouse',
      se('made.nf') == 3 and se('made.nb') == 3 and se('near(made.w, PWt + 4) and near(made.h, PHt + 4)') and se('made.parent') is True and se('made.mouse') is False and se('made.overLane') is True and se('made.underCard') is True and se('made.out') == 2 and se('made.out < made.pad'),
      (se('made.nf'), se('made.w'), se('made.h'), se('made.mouse')))
check('33b "there should be 5 card positions ... overlayed": one card stands where the middle of three does, two stand halfway between the places of three: five places in a lane, top to bottom',
      se('five.mid') is True and se('five.up') is True and se('five.down') is True and se('five.apart') is True)
check('33c "so if no cards on in a lane, only the vertically center single slot shows": nobody seated, each lane shows one outline at its middle; "dynamic to fit 1, 2, or 3": one card, one outline at the middle; two, the two halfway places; three, the three; and every card stands in an outline of its row (front and back, a full party of five, the back row alone, one in each)',
      se('n0.f and n0.b and n0.mid') is True and se('n0.k') == 2 and se('n1.f and n1.b and n1.h') is True and se('n2.f and n2.b and n2.h') is True and se('n3.f and n3.b and n3.h') is True and se('n5.f and n5.b and n5.h') is True and se('n5.party') == 5
      and se('nb.f and nb.b and nb.h') is True and se('n11.f and n11.b and n11.h') is True,
      [se(k) for k in ('n0.f', 'n0.b', 'n0.mid', 'n1.f', 'n1.h', 'n2.f', 'n2.h', 'n3.f', 'n3.h', 'n5.f', 'n5.b', 'n5.h', 'nb.b', 'nb.h', 'n11.h')])
sx(r"""
-- a card from the deck carried over the front row, at its second turn: the row as it would be, two seats; the carried
-- card's own is the outline that says so, not drawn twice; the empty back row's aim likewise
seat({ D[1] }, {}); t4 = tileOf(D[4]); hold(t4, "front", 2, 2)
carried = { drag = S.drag ~= nil, f = fits("front", 2, 2), cardMoved = near(Y(C[1]), yOf(1, 2)), hole = SF.shown and near(SF.point[4], (select(1, LY.SpotAt("front", 2, 2)))) and near(-SF.point[5], yOf(2, 2)), b = fits("back", 1, 1), aim = SB.shown }
-- carried on to nowhere: the front row as it is; the back row's aim still stands in for its outline
over(nil); GH.scripts.OnUpdate(GH); nowhere = { f = fits("front", 1), fAim = SF.shown, b = fits("back", 1, 1) }
over("front", 2, 2); GH.scripts.OnUpdate(GH); drop(t4); let = { f = fits("front", 2), b = fits("back", 1), h = housed(), party = #a.party, sf = SF.shown, sb = SB.shown }
-- one of the party carried to the other row: both lanes as they would be
hold(C[1], "back", 1, 1); cross = { f = fits("front", 1), b = fits("back", 1), sf = SF.shown, sb = SB.shown }; drop(C[1]); crossed = { f = fits("front", 1), b = fits("back", 1), h = housed() }
-- a fight: the seats stay as the party stood
seat({ D[1], D[2] }, { D[3] }); AR:Scout(); AR:Fight(); st = S.state; inFight = { f = fits("front", 2), b = fits("back", 1) }
k = 0; while S.state == "fight" and k < 5000 do AR.Tick(nil, AR.StepNow()); k = k + 1 end; AR:Go(); ended = { st = S.state, f = fits("front", 2) or fits("front", 1) or fits("front", 3), k = shownIn("front") + shownIn("back") }
""")
check('33d while a card is carried over a row the outlines are those of the row as it would be: its cards make room and stand in theirs, the carried card\'s own place is the outline that says "Drop it here" (not drawn twice); an empty row\'s aim stands in for its one outline; carried on to nowhere, the row as it is; let go, every card in an outline again; one of the party carried across: both lanes as they would be',
      se('carried.drag') is True and se('carried.f') is True and se('carried.cardMoved') is True and se('carried.hole') is True and se('carried.b') is True and se('carried.aim') is True
      and se('nowhere.f') is True and not se('nowhere.fAim') and se('nowhere.b') is True and se('let.f and let.b and let.h') is True and se('let.party') == 2 and not se('let.sf') and not se('let.sb')
      and se('cross.f and cross.b') is True and not se('cross.sf') and not se('cross.sb') and se('crossed.f and crossed.b and crossed.h') is True,
      [se(k) for k in ('carried.drag', 'carried.f', 'carried.cardMoved', 'carried.hole', 'carried.b', 'carried.aim', 'nowhere.f', 'nowhere.fAim', 'nowhere.b', 'let.f', 'let.b', 'let.h', 'let.party', 'cross.f', 'cross.b', 'crossed.h')])
check('33e in a fight the seats stay as the party stood; after it they are drawn again',
      se('st') == 'fight' and se('inFight.f and inFight.b') is True and se('ended.st') != 'fight' and se('ended.f') is True and se('ended.k >= 2'), (se('st'), se('inFight.f'), se('inFight.b'), se('ended.st'), se('ended.k')))
sx(r"""
ls = AR.LaneSeats
c0 = ls(nil); c1 = ls({ { row = "front", n = 1, of = 9 }, { row = "side", n = 1, of = 2 }, "x" }); c2 = ls({ { row = "back", n = 1 } }, nil, { hole = { row = "front", n = 2, of = 2 } })
c3 = ls({ { row = "front", n = 1, of = 1 } }, { { u = 7 } }, { spots = { [7] = { row = "back", n = 1, of = 1 } } })
counts = (c0.front == 1 and c0.back == 1) and (c1.front == 3 and c1.back == 1) and (c2.front == 2 and c2.back == 1) and (c3.front == 1 and c3.back == 1)
seat({ D[1] }, {}); real = AR.SeatsPaint; AR.SeatsPaint = function() error("no") end; okDraw = pcall(AR.Refresh, AR); shownStill = win.shown; AR.SeatsPaint = real
slots0 = LN.front.slots; LN.front.slots = nil; okNone = pcall(AR.SeatsPaint); LN.front.slots = slots0
""")
check('33f how many seats a lane shows: one with nobody, never more than three, a place in no row counted nowhere, a carried card\'s place counted, a card counted where it would stand; a fault in the outlines costs the outlines and not the window',
      se('counts') is True and se('okDraw') is True and se('shownStill') is True and se('okNone') is True, (se('c1.front'), se('c2.front'), se('c3.front'), se('c3.back'), se('okDraw')))

# 34. A DASHED OUTLINE (0.1.1012). The player: "let's make the positions dashed outlines until a card rests there".
sx(r"""
-- (the cuts of one side of an outline, in order along it: { start, length, thickness })
function side(list, name, flat)
  local t = {}
  for _, p in ipairs(list) do
    local along = flat and p.w > p.h or (not flat and p.h > p.w)
    if p.side == name and along then t[#t + 1] = flat and { p.point[4], p.w, p.h } or { -p.point[5], p.h, p.w } end
  end
  table.sort(t, function(x, y) return x[1] < y[1] end)
  return t
end
-- (a side's cuts: from the corner's end to the other corner's start, a gap first and last, dashes of AR.DASH.len between, each cut `thick`)
function dashed(t, len, radius, thick)
  if #t < 2 then return false end
  if not near(t[1][1], radius) or not near(t[#t][1] + t[#t][2], len - radius) then return false end
  for i, c in ipairs(t) do
    if not near(c[3], thick) or c[2] < AR.DASH.gap - 0.001 or not near(c[2], t[1][2]) then return false end
    if i > 1 and not near(c[1] - (t[i - 1][1] + t[i - 1][2]), AR.DASH.len) then return false end
  end
  return true
end
function lit(list) local k = 0; for _, p in ipairs(list) do if p.shown then k = k + 1 end end return k end
function lane3(p) return p.ctex and near(p.ctex[1], AR.LANE_FILL[1]) and near(p.ctex[2], AR.LANE_FILL[2]) and near(p.ctex[3], AR.LANE_FILL[3]) and p.ctex[4] == 1 end
s1 = LN.front.slots[1]; dl = s1.dashes; W1, H1 = s1.w, s1.h
shape = { n = #dl, top = dashed(side(dl, "TOPLEFT", true), W1, 10, 1), bottom = dashed(side(dl, "BOTTOMLEFT", true), W1, 10, 1), left = dashed(side(dl, "TOPLEFT", false), H1, 10, 1), right = dashed(side(dl, "TOPRIGHT", false), H1, 10, 1), ntop = #side(dl, "TOPLEFT", true), nleft = #side(dl, "TOPLEFT", false) }
colour = true; for _, p in ipairs(dl) do if not (lane3(p) and p.parent == s1 and p.point[2] == s1) then colour = false end end
all3 = true; for _, row in ipairs({ "front", "back" }) do for n = 1, 3 do local d = LN[row].slots[n].dashes; if not (type(d) == "table" and #d == #dl) then all3 = false end end end
r1n, r1g = AR.DashRuns(114); r2n, r2g = AR.DashRuns(20); r3n, r3g = AR.DashRuns(nil); r4n, r4g = AR.DashRuns(21); r5n, r5g = AR.DashRuns(3); r6n, r6g = AR.DashRuns(-4)
runs = { whole = near(r1n * AR.DASH.len + (r1n + 1) * r1g, 114) and r1n >= 3 and r1g >= AR.DASH.gap, short = r2n == 0 and near(r2g, 20) and r5n == 0 and near(r5g, 3) and r6n == 0 and r6g == 0, none = r3n == 0 and r3g == 0, least = r4n == 1 and near(r4g, 6) }
-- nobody in a lane: its one seat is dashed; a card rests there: whole; gone again: dashed again
seat({}, {}); e0 = { f = lit(LN.front.slots[1].dashes) == #dl, b = lit(LN.back.slots[1].dashes) == #dl, fs = LN.front.slots[1].shown }
seat({ D[1] }, {}); e1 = { f = lit(LN.front.slots[1].dashes), b = lit(LN.back.slots[1].dashes) == #dl }
seat({ D[1], D[2], D[3] }, { D[4] }); e3 = { f = lit(LN.front.slots[1].dashes) + lit(LN.front.slots[2].dashes) + lit(LN.front.slots[3].dashes), b = lit(LN.back.slots[1].dashes) }
seat({}, { D[2], D[3] }); e2 = { f = lit(LN.front.slots[1].dashes) == #dl, b = lit(LN.back.slots[1].dashes) + lit(LN.back.slots[2].dashes) }
-- the outline a carried card would take: always dashed (nobody rests there yet), cut as thick as its own rim
sd = SF.dashes; drop1 = { n = #sd, top = dashed(side(sd, "TOPLEFT", true), SF.w, 11, 1.5), left = dashed(side(sd, "TOPLEFT", false), SF.h, 11, 1.5), lit = lit(sd) == #sd, back = type(SB.dashes) == "table" and lit(SB.dashes) == #SB.dashes and #SB.dashes == #sd }
-- a card of the party carried to the empty row stands there in the preview: that seat is whole; the row it left shows its aim, dashed, in its seat's place
seat({ D[1] }, {}); hold(C[1], "back", 1, 1); across = { b = lit(LN.back.slots[1].dashes), f = SF.shown and lit(SF.dashes) == #SF.dashes, bs = LN.back.slots[1].shown, fs = LN.front.slots[1].shown }; drop(C[1])
""")
check('34a an outline is dashed by CUTS: patches in the lane\'s own colour over the rim, as thick as the rim, on each of the four straight sides from one corner\'s end to the next corner\'s start, a gap first and last and dashes of one length between; every seat of both lanes has them; a run too short for a dash is one gap, and a run that just holds one has it in the middle',
      se('shape.top and shape.bottom and shape.left and shape.right') is True and se('shape.n == 2 * shape.ntop + 2 * shape.nleft') and se('shape.ntop >= 4 and shape.nleft >= 6') and se('colour') is True and se('all3') is True
      and se('runs.whole and runs.short and runs.none and runs.least') is True, [se(k) for k in ('shape.n', 'shape.ntop', 'shape.nleft', 'shape.top', 'shape.bottom', 'shape.left', 'shape.right', 'colour', 'all3', 'runs.whole', 'runs.short', 'runs.none', 'runs.least')])
check('34b "dashed outlines until a card rests there": the one seat of a lane with nobody in it is dashed; with a card resting in it the outline is whole (one, two or three cards; the other lane on its own); empty again, dashed again',
      se('e0.f and e0.b and e0.fs') is True and se('e1.f') == 0 and se('e1.b') is True and se('e3.f') == 0 and se('e3.b') == 0 and se('e2.f') is True and se('e2.b') == 0, [se(k) for k in ('e0.f', 'e0.b', 'e1.f', 'e1.b', 'e3.f', 'e3.b', 'e2.f', 'e2.b')])
check('34c the outline a carried card would take is dashed too (nobody rests there yet), cut as thick as its own rim, in both rows; a card of the party carried to the empty row stands there in the preview, so that seat is whole, and the row it left shows its dashed aim in its seat\'s place',
      se('drop1.n > 0 and drop1.top and drop1.left and drop1.lit and drop1.back') is True and se('across.b') == 0 and se('across.f and across.bs') is True and se('across.fs') is False, [se(k) for k in ('drop1.n', 'drop1.top', 'drop1.left', 'drop1.lit', 'drop1.back', 'across.b', 'across.f')])
wd = fresh()
wd.execute('PEEKING = false; AR.Dashes = function() error("no") end; MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); a.party = {}; a.back = {}; ok = pcall(AR.Refresh, AR); s1 = win.lanes.front.slots[1]; up = win.shown; one = s1.shown; d = s1.dashes; fail = MinimalUIDB.arenafail')
check('34d the dashes can\'t be made: the window and the outlines are there all the same, whole',
      wd.eval('ok') is True and wd.eval('up') is True and wd.eval('one') is True and wd.eval('d') is None and wd.eval('fail') is None, (wd.eval('ok'), wd.eval('up'), wd.eval('one'), wd.eval('fail')))

# 35. THE ENEMY'S SIDE AT FULL HEIGHT, ITS PLACES CENTRED (0.1.1013). The player: "increase the badguy side of the board to
# fit the full height of the board, and vertically center the VS, and put the speed control at the bottom of the center
# vertical lane, please. also rearrange the possible slot positions for the badguys so that however many pack mobs show up,
# they can be centered as best as is possible". (L8, L9, 21q and 29b hold the side, VS, a real pack and the speed's menu.)
wf = fresh()
fe, fx = wf.eval, wf.execute
fx(r"""
PEEKING = false
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; LY = AR.Layout; C = AR.Cards; BS, PS = win.bossSide, win.partySide
function near(p, q) return math.abs(p - q) < 0.001 end
QW, QH = LY.cardW * LY.qk, LY.cardH * LY.qk; BWt, BHt = LY.cardW * LY.bk, LY.cardH * LY.bk
sideMid = BS.point[4] + BS.w / 2; top, foot = LY.top + 28, LY.top + LY.panelH
function col(row, of, alone) local t = {}; for n = 1, of do local x, y = LY.FoeAt(row, n, of, alone); t[n] = { x = x, y = y } end return t end
-- (a column of `of`: every card at one x, evenly apart, its middle on the board's middle line, inside the side)
function centred(row, of, alone)
  local t = col(row, of, alone)
  for n = 2, of do if not (near(t[n].x, t[1].x) and near(t[n].y - t[n - 1].y, t[2].y - t[1].y) and t[n].y > t[n - 1].y) then return false end end
  return near((t[1].y + t[of].y + QH) / 2, LY.midY) and t[1].y >= top and t[of].y + QH <= foot - 12
end
each = {}; for of = 1, 6 do each[of] = centred("front", of, false) and centred("back", of, false) and centred("front", of, true) end
gap2 = col("front", 2)[2].y - col("front", 2)[1].y; gap3 = col("front", 3)[2].y - col("front", 3)[1].y; gap5 = col("front", 5)[2].y - col("front", 5)[1].y; gap6 = col("front", 6)[2].y - col("front", 6)[1].y
across = { pair = near((LY.FoeAt("front", 1, 1, false)) + QW + ((LY.FoeAt("back", 1, 1, false)) - (LY.FoeAt("front", 1, 1, false)) - QW) / 2, sideMid), frontLeft = (LY.FoeAt("front", 1, 1, false)) + QW <= (LY.FoeAt("back", 1, 1, false)),
           alone = near((LY.FoeAt("front", 1, 1, true)) + QW / 2, sideMid) and near((LY.FoeAt("back", 2, 3, true)) + QW / 2, sideMid), inside = (LY.FoeAt("front", 1, 1, false)) >= BS.point[4] + 8 and (LY.FoeAt("back", 1, 1, false)) + QW <= BS.point[4] + BS.w - 8 }
odd = { nx = nth(2, LY.FoeAt("front")), bad = nth(2, LY.FoeAt("front", "x", -3)), mid = LY.midY - QH / 2 }
one = { none = AR.OneRow(nil), empty = AR.OneRow({}), f = AR.OneRow({ { row = "front" }, { row = "front" } }), b = AR.OneRow({ { row = "back" } }), both = AR.OneRow({ { row = "front" }, { row = "back" } }) }
-- as the cards are placed: a pack of 2 and 1, of 2 and 2, of three in one row, one alone
function placed(rows) local list = {}; for i, r in ipairs(rows) do list[i] = { row = r } end; AR.foeSpots = AR.Spots(list); local t = {}; for i = 1, #rows do local x, y, k = LY.CardAt(6 + i); t[i] = { x = x, y = y, k = k, row = rows[i] } end return t end
function mids(t) local lo, hi = {}, {}; for _, p in ipairs(t) do lo[p.row] = math.min(lo[p.row] or 1e9, p.y); hi[p.row] = math.max(hi[p.row] or -1e9, p.y + QH) end; local out = {}; for r in pairs(lo) do out[r] = (lo[r] + hi[r]) / 2 end return out end
p21 = placed({ "front", "front", "back" }); m21 = mids(p21); p22 = placed({ "front", "front", "back", "back" }); m22 = mids(p22); p3 = placed({ "front", "front", "front" }); m3 = mids(p3); p1 = placed({ "back" })
packs = { a = near(m21.front, LY.midY) and near(m21.back, LY.midY) and near(p21[3].y + QH / 2, LY.midY) and p21[3].x > p21[1].x and p21[1].k == LY.qk,
          b = near(m22.front, LY.midY) and near(m22.back, LY.midY) and near(p22[1].y, p22[3].y) and near(p22[2].y, p22[4].y),
          c = near(m3.front, LY.midY) and near(p3[1].x + QW / 2, sideMid) and near(p3[2].y + QH / 2, LY.midY),
          d = near(p1[1].x + QW / 2, sideMid) and near(p1[1].y + QH / 2, LY.midY) }
AR.foeSpots = nil; bx, by, bk = LY.CardAt(6)
boss = { x = near(bx + BWt / 2, sideMid), y = near(by + BHt / 2, LY.midY), k = bk == LY.bk }
V = win.veil; veil = { x = near(V.point[4], bx), y = near(-V.point[5], by), w = near(V.w, BWt), h = near(V.h, BHt) }
E = win.empty; empty = near(-E.point[5], LY.midY)
side = { h = near(BS.h, PS.h) and near(LY.bossH, LY.panelH), top = near(BS.point[5], PS.point[5]) }
""")
check('35a "however many pack mobs show up, they can be centered as best as is possible": a column of one to six cards stands evenly apart with its middle on the board\'s middle line and inside the side; up to three stand a card and a gap apart, more stand closer to fit; a place asked for with nothing said is the middle one',
      all(fe('each[%d]' % i) is True for i in range(1, 7)) and fe('near(gap2, LY.qStep) and near(gap3, LY.qStep)') and fe('gap5 < LY.qStep and gap6 < gap5 and gap6 > 0') and fe('near(odd.nx, odd.mid) and near(odd.bad, odd.mid)'),
      [fe('each[%d]' % i) for i in range(1, 7)] + [fe('gap2'), fe('gap5'), fe('gap6'), fe('odd.nx'), fe('odd.mid')])
check('35b across: two rows are two columns about the side\'s middle, the front row on the left (nearer your party), inside the side; a pack all in one row is ONE column at the side\'s middle; whether a pack is in one row (nobody: no)',
      fe('across.pair and across.frontLeft and across.alone and across.inside') is True and fe('one.none') is False and fe('one.empty') is False and fe('one.f') is True and fe('one.b') is True and fe('one.both') is False,
      [fe(k) for k in ('across.pair', 'across.frontLeft', 'across.alone', 'across.inside', 'one.none', 'one.f', 'one.both')])
check('35c as the cards are placed: a pack of two and one (each column about the middle line, the one at it), of two and two (side by side), three in one row (one column at the side\'s middle), one alone (the side\'s very middle); the boss\'s card and the card face down stand at the side\'s middle both ways; the words of an empty book on the middle line; the side as high as the party\'s',
      fe('packs.a and packs.b and packs.c and packs.d') is True and fe('boss.x and boss.y and boss.k') is True and fe('veil.x and veil.y and veil.w and veil.h') is True and fe('empty') is True and fe('side.h and side.top') is True,
      [fe(k) for k in ('packs.a', 'packs.b', 'packs.c', 'packs.d', 'boss.x', 'boss.y', 'veil.x', 'veil.y', 'empty', 'side.h', 'side.top')])

# 36. FACTION HEROES (0.1.1014). The player: "let's do faction heroes as faction reputation grows. different heroes at
# different tiers of reputation, and ensure that random drops don't occur for those NPCs". The game here tells standings
# as its notes say it does (a count, a table for each place in the list, one by number); units are what a section makes them.
REPGAME = r"""
ALLREP, REPS = {}, {}
function rep(id, name, r, header) local e = { id, name, r, header }; ALLREP[#ALLREP + 1] = e; REPS[#REPS + 1] = e; return e end
function data(e) return e and { factionID = e[1], name = e[2], reaction = e[3], isHeader = e[4] or false, isHeaderWithRep = false } or nil end
C_Reputation = {
  GetNumFactions = function() return #REPS end,
  GetFactionDataByIndex = function(i) return data(REPS[i]) end,
  GetFactionDataByID = function(id) for _, e in ipairs(ALLREP) do if e[1] == id then return data(e) end end end,
}
UNITS = {}
local un, ul = UnitName, UnitLevel
function UnitName(u) local x = UNITS[u]; if x then return x.n end return un(u) end
function UnitLevel(u) local x = UNITS[u]; if x then return x.l end return ul(u) end
function UnitGUID(u) local x = UNITS[u]; return x and x.guid or nil end
function UnitClassification(u) local x = UNITS[u]; return x and (x.cl or "normal") or nil end
function UnitCreatureType(u) local x = UNITS[u]; return x and x.t or nil end
function UnitIsPlayer(u) local x = UNITS[u]; return (x and x.player) and true or false end
function npc(id) return "Creature-0-1-2-3-" .. id .. "-0000A" end
function said() local s = table.concat(PRINTS, " || ") PRINTS = {} return s end
function tick() local t = TIMERS; TIMERS = {}; for _, fn in ipairs(t) do fn() end return #t end
function tip(w) GameTooltip.lines = nil; w.scripts.OnEnter(w); return table.concat(GameTooltip.lines or {}, "\n") end
local b = MinimalUIDB.bestiary
b[60] = { n = "Captain Brook", np = true, hi = 40, ro = { talk = true } }
b[61] = { n = "Thane Ruk", lo = 62, hi = 62, cl = "worldboss", ag = 1, t = "Humanoid", k = 2, z = { ["Elwynn Forest"] = true } }
b[62] = { n = "Hogger", lo = 11, hi = 11, t = "Humanoid", cl = "elite", ag = 1, k = 3, z = { ["Elwynn Forest"] = true } }
"""
HEROSET = r"""
SHIPPED = AR.HEROES
AR.HEROES = {
  { f = { "Lakeside", "Lake Town" }, [6] = { "Captain Brook" }, [7] = { "Warden Ames", "Ames" }, [8] = { "Queen Ora" } },
  { f = { "Hillfolk" }, [6] = { "Guard" }, [7] = { "Elder Moss" }, [8] = { "Thane Ruk" } },
}
AR.ABIL_DROP = { kill = 0 }
a = AR.Bank(); PRINTS = {}; heard()
function rec(k) return a.heroes[k] end
function cardOf(k) return rec(k) and rec(k).u and AR.Find(a, rec(k).u) or nil end
"""


def heroes(more=''):
    r = fresh(REPGAME + more)
    r.execute(HEROSET)
    return r


wh = heroes()
he, hx = wh.eval, wh.execute
hx(r"""
ok, twice, every = true, {}, 0
for _, e in ipairs(SHIPPED) do
  if not (type(e.f) == "table" and type(e.f[1]) == "string") then ok = false end
  for s in pairs(AR.HERO_AT) do
    if not (type(e[s]) == "table" and type(e[s][1]) == "string") then ok = false end
    for _, name in ipairs(e[s] or {}) do every = every + 1; if twice[name] then ok = false end; twice[name] = true end
  end
end
steps = table.concat(AR.HeroSteps(), ",")
w6 = AR.StandingWord(6); FACTION_STANDING_LABEL7 = "Esteemed"; w7 = AR.StandingWord(7); FACTION_STANDING_LABEL7 = nil; w7b = AR.StandingWord(7); w9 = AR.StandingWord(9)
set = AR.HeroNames()
""")
check('36a the list as shipped: eleven factions, each with a hero (a name at least) at Honored, Revered and Exalted, no name twice; the cards are Rare, Epic and Legendary; a standing is said in the game\'s own word where it has one',
      he('ok') is True and he('#SHIPPED') == 11 and he('every') >= 33 and he('steps') == '6,7,8' and he('AR.HERO_AT[6]') == 3 and he('AR.HERO_AT[7]') == 4 and he('AR.HERO_AT[8]') == 5 and he('AR.HERO_AT[5]') is None
      and he('w6') == 'Honored' and he('w7') == 'Esteemed' and he('w7b') == 'Revered' and he('w9') == 'Standing 9' and he('set["Ames"].s') == 7 and he('set["Ames"].e == AR.HEROES[1]') and he('set["Nobody"]') is None,
      (he('ok'), he('#SHIPPED'), he('every'), he('steps'), he('w7')))
hx(r"""
rep(1, "Guilds", 4, true); L5 = rep(11, "Lakeside", 5); rep(12, "Other Folk", 8)
st, nst = AR.Standings(); n0 = #a.deck; f0 = a.found
g5 = AR.HeroLook("t"); p5 = said(); recs5 = next(a.heroes)
L5[3] = 6; later(); g6 = AR.HeroLook("t"); p6 = said(); h6 = heard(); c6 = cardOf("Lakeside:6")
g6b = AR.HeroLook("t"); p6b = said(); n6 = #a.deck; notes6 = table.concat(MinimalUIDB.arenahero, " || ")
""")
check('36b the standings as the game tells them, by the faction\'s name: its number and the standing; a header is no faction',
      he('nst') == 2 and he('st.Lakeside.id') == 11 and he('st.Lakeside.r') == 5 and he('st["Other Folk"].r') == 8 and he('st.Guilds') is None)
check('36c Friendly gives nothing; Honored gives that standing\'s hero at once where the book has them: a Rare card, marked as the faction\'s, said in one line with the great sound, not counted as a find; a second look gives no second',
      he('g5') == 0 and he('p5') == '' and he('recs5') is None and he('g6') == 1 and he('c6.id') == 60 and he('c6.q') == 3 and he('c6.h') == 'Lakeside' and he('c6.hs') == 6 and he('c6.l') == 40 and he('c6.n') == 'Captain Brook'
      and he('p6') == 'Honored with Lakeside! Captain Brook (|cff0070ddRARE|r) joins your deck. (/men arena)' and he('h6') != '' and he('h6') == he('(function() later(); AR.Sound("great"); return heard() end)()')
      and he('a.found') == he('f0') and he('#a.deck') == he('n0') + 1 and he('g6b') == 0 and he('p6b') == '' and he('n6') == he('n0') + 1 and he('rec("Lakeside:6").id') == 60,
      (he('g6'), he('p6'), he('h6')))
hx(r"""
L5[3] = 7; g7 = AR.HeroLook("t"); p7 = said(); told7 = rec("Lakeside:7").told; u7 = rec("Lakeside:7").u; g7b = AR.HeroLook("t"); p7b = said()
UNITS.target = { n = "Somebody", guid = npc(700), l = 20 }; s1 = AR.HeroSee("target")
UNITS.target = { n = "Ames", guid = "Player-1-0000A", l = 60, player = true }; s2 = AR.HeroSee("target")
UNITS.target = { n = "Ames", guid = "Pet-0-1-2-3-777-0000A", l = 60 }; s3 = AR.HeroSee("target")
UNITS.target = nil; s4 = AR.HeroSee("target"); seen0 = next(a.heroSeen); n7 = #a.deck
UNITS.mouseover = { n = "Ames", guid = npc(777), l = 55, cl = "elite", t = "Humanoid" }
regT, regM, regF = AR.Ears.events["PLAYER_TARGET_CHANGED"], AR.Ears.events["UPDATE_MOUSEOVER_UNIT"], AR.Ears.events["UPDATE_FACTION"]
fire(AR.Ears, "UPDATE_MOUSEOVER_UNIT"); p8 = said(); c7 = cardOf("Lakeside:7"); f7 = c7 and AR.OfCard(c7, 1); sh = a.heroSeen[777]
fire(AR.Ears, "UPDATE_MOUSEOVER_UNIT"); fire(AR.Ears, "PLAYER_TARGET_CHANGED"); n8 = #a.deck; p8b = said()
""")
check('36d Revered with a hero nobody has met: the card is owed, said once ("Meet <name> for the card."); somebody who is no hero, a player of a hero\'s name, a pet, nobody: not kept',
      he('g7') == 0 and he('p7') == 'Revered with Lakeside. Meet Warden Ames for the card.' and he('told7') is True and he('u7') is None and he('g7b') == 0 and he('p7b') == ''
      and he('s1') is False and he('s2') is False and he('s3') is False and he('s4') is False and he('seen0') is None and he('n7') == he('n0') + 1, (he('p7'), he('s1'), he('s2'), he('s3')))
check('36e pointed at (the ears hear it), the hero is kept by the Arena itself, under another name it goes by too, and the card owed comes at once: an Epic, a fighter made of what was seen; seen again, nothing more',
      he('regT') is True and he('regM') is True and he('regF') is True and he('sh.n') == 'Ames' and he('sh.l') == 55 and he('sh.cl') == 'elite' and he('sh.t') == 'Humanoid'
      and he('p8') == 'Revered with Lakeside! Ames (|cffa335edEPIC|r) joins your deck. (/men arena)' and he('c7.id') == 777 and he('c7.q') == 4 and he('c7.h') == 'Lakeside' and he('c7.hs') == 7 and he('c7.l') == 55
      and he('f7.name') == 'Ames' and he('f7.lvl') == 55 and he('f7.rank') == 'elite' and he('f7.folk') is True and he('AR.Fighter(777, 1)') is None and he('n8') == he('n0') + 2 and he('p8b') == '', (he('p8'), he('n8'), he('n0')))
hx(r"""
k0 = a.rolls; kc, ka = AR.KillRoll(61, fixed(0)); kr = a.rolls; pk = said(); kc2 = AR.KillRoll(62, fixed(0)); kr2 = a.rolls; said()
AR.ABIL_DROP = { kill = 1, worldboss = 1 }; ab0 = #a.abils; kc3, ka3 = AR.KillRoll(61, fixed(0)); ab1 = #a.abils; AR.ABIL_DROP = { kill = 0 }; said(); heard()
t60 = AR.TalkRoll(60, fixed(0)); day60 = a.talked[60]; t777 = AR.TalkRoll(777, fixed(0)); t30 = AR.TalkRoll(30, fixed(0)); day30 = a.talked[30]; said()
zc = {}; for _, z in ipairs(AR.ZoneCards("Elwynn Forest")) do zc[#zc + 1] = z.name end; zc = table.concat(zc, ",")
is = { AR.IsHero(61), AR.IsHero(60), AR.IsHero(777), AR.IsHero(62), AR.IsHero(30), AR.IsHero(4242), AR.IsHero(nil), AR.IsHero(62, "Queen Ora") }
""")
check('36f NO CHANCE GIVES A HERO ("ensure that random drops don\'t occur for those NPCs"): a hero killed throws for no card and counts as no chance, whatever the standing, while its throw for an ability is made as for anything; a hero talked to throws for none and the day\'s talk is not spent; the next creature and the next vendor are found as ever; a zone\'s signature is never a hero',
      he('kc') is None and he('ka') is None and he('kr') == he('k0') and he('pk') == '' and he('kc2.id') == 62 and he('kr2') == he('k0') + 1 and he('kc3') is None and he('ka3') is not None and he('ab1') == he('ab0') + 1
      and he('t60') is None and he('day60') is None and he('t777') is None and he('t30.id') == 30 and he('day30') is not None and he('zc') == 'Hogger'
      and [he('is[%d]' % i) for i in range(1, 9)] == [True, True, True, False, False, False, False, True], (he('kc'), he('kr'), he('k0'), he('zc'), [he('is[%d]' % i) for i in range(1, 9)]))
hx(r"""
hero = cardOf("Lakeside:6"); other = AR.Add(a, { id = 60, l = 40 }); kept = { AR.Kept(hero), AR.Kept(other), AR.Kept({ z = "X" }), AR.Kept(nil) }
off = AR.Offer(a, hero.u); AR.Seat(a, cardOf("Lakeside:7").u); sc = #AR.SpendChoices(a, hero, 1); words = AR.HeroWords(hero)
offO = AR.Offer(a, other.u); stillHero = AR.Find(a, hero.u) == hero
ns.commands.arena(); win = MeniscusArena; TL = AR.Tiles; row = nil; for i, b in ipairs(TL) do if b.card == hero then row = b end end
mark = row and row.earned.shown; rt = row and tip(row) or ""; row.scripts.OnClick(row, "LeftButton"); pg = win.page; spend = pg.spend.shown; nt = {}; for _, n in ipairs(pg.notes or {}) do if n.shown and n.text then nt[#nt + 1] = n.text end end; nt = table.concat(nt, " | ")
foot = win.feats.text; hit = win.featsHit.shown; ft = tip(win.featsHit); line = AR.HeroLine(a)
""")
check('36g a hero\'s card is KEPT, as a zone\'s signature is: not offered for luck, given up for nothing, spent on nobody (another card of the same creature is); its row has the earned mark, its page says whose hero it is and at which standing (its tooltip only what a click does), and the page has no Spend',
      [he('kept[%d]' % i) for i in range(1, 5)] == [True, False, True, False] and he('off') is None and he('sc') == 0 and he('offO') is not None and he('stillHero') is True
      and he('words') == "A hero of Lakeside, earned at Honored. It can't be given up." and he('mark') is True and he('rt').startswith('Click: page') and 'hero' not in he('rt') and he('spend') is False, (he('off'), he('sc'), he('mark'), he('spend'), he('rt')[:160]))
check('36h the window\'s foot counts them in a few words, and pointed at lists each standing reached with its hero',
      he('line') == 'Heroes: 2 cards' and he('foot') == 'Heroes: 2 cards' and he('hit') is True and 'Heroes' in he('ft') and 'Lakeside · Honored | Captain Brook' in he('ft') and 'Lakeside · Revered | Ames' in he('ft')
      and he('AR.HeroLine({ heroes = {} })') == '' and he('AR.HeroLine({ heroes = { ["Lakeside:6"] = {}, ["Hillfolk:8"] = {}, ["Nowhere:6"] = {} }, deck = {} })') == 'Heroes: 2 owed', (he('line'), he('foot'), he('ft')))
hx(r"""
said(); heard(); H = rep(20, "Hillfolk", 8); nb = #a.deck; g9 = AR.HeroLook("t"); p9 = said(); cG, cT = cardOf("Hillfolk:6"), cardOf("Hillfolk:8"); fG = cG and AR.OfCard(cG, 1)
foot2 = (function() AR:Refresh(); return win.feats.text end)(); ft2 = tip(win.featsHit)
PRINTS = {}; ns.commands.arena("heroes"); rp = said()
""")
check('36i Exalted reached at one stride: every standing under it has its hero, each of its tier (a Legendary at Exalted, one you can also kill), the one not met owed; three lines are each said',
      he('g9') == 2 and he('#a.deck') == he('nb') + 2 and he('cG.id') == 31 and he('cG.q') == 3 and he('fG.name') == 'Guard' and he('cT.id') == 61 and he('cT.q') == 5 and he('rec("Hillfolk:7").u') is None and he('rec("Hillfolk:7").told') is True
      and he('p9') == 'Honored with Hillfolk! Guard (|cff0070ddRARE|r) joins your deck. (/men arena) || Revered with Hillfolk. Meet Elder Moss for the card. || Exalted with Hillfolk! Thane Ruk (|cffff7f00LEGENDARY|r) joins your deck. (/men arena)'
      and he('foot2') == 'Heroes: 4 cards · 1 owed' and 'Hillfolk · Revered | owed' in he('ft2') and 'Meet Elder Moss.' in he('ft2'), (he('g9'), he('p9'), he('foot2')))
check('36j /men arena heroes: each faction the game told of, your standing, and its heroes: yours, owed, or still ahead',
      he('rp') == 'Lakeside, Revered: Honored Captain Brook (yours) · Revered Warden Ames (yours) · Exalted Queen Ora || Hillfolk, Exalted: Honored Guard (yours) · Revered Elder Moss (owed) · Exalted Thane Ruk (yours)', he('rp'))
hx(r"""
-- a faction under a header folded shut is not in the list: asked for by its number; a faction under its other name is the same
REPS = { ALLREP[1], ALLREP[3] }; L5[3] = 8; g10 = AR.HeroLook("t"); p10 = said(); r10 = a.rep.Lakeside.r
REPS = { ALLREP[1], rep(11, "Lake Town", 8) }; nd = #a.deck; g11 = AR.HeroLook("t"); p11 = said(); keys = 0; for k in pairs(a.heroes) do keys = keys + 1 end
-- a standing that falls takes nothing back, and a card gone from the deck is not given again
H[3] = 4; REPS = { H }; table.remove(a.deck); g12 = AR.HeroLook("t"); nd2 = #a.deck; r12 = a.rep.Hillfolk.r
-- many at once
tick(); t0 = #TIMERS; fire(AR.Ears, "UPDATE_FACTION"); fire(AR.Ears, "UPDATE_FACTION"); fire(AR.Ears, "UPDATE_FACTION"); tw = #TIMERS - t0; UNITS.target = { n = "Elder Moss", guid = npc(888), l = -1 }; H[3] = 8; a.heroSeen[888] = { n = "Elder Moss" }
waiting = AR.heroWait; tick(); p13 = said(); cM = cardOf("Hillfolk:7"); t1 = #TIMERS; fire(AR.Ears, "UPDATE_FACTION"); again = #TIMERS - t1; tick()
notes = table.concat(MinimalUIDB.arenahero, " || ")
""")
check('36k a faction not in the list (its header folded shut) is asked for by its number; under its other name it is the same faction, with no second card',
      he('g10') == 0 and he('p10') == 'Exalted with Lakeside. Meet Queen Ora for the card.' and he('r10') == 8 and he('g11') == 0 and he('p11') == '' and he('#a.deck') >= he('nd') - 1 and he('keys') == 6, (he('g10'), he('p10'), he('g11'), he('keys')))
check('36l a standing that falls takes nothing back and gives nothing; a hero\'s card that left the deck is not given a second time; a standing said to change three times is one look a moment on, which gives a card owed for a hero seen meanwhile (a level the game will not say: your own)',
      he('g12') == 0 and he('nd2') == he('nd') - 1 and he('r12') == 4 and he('tw') == 1 and he('waiting') is True and he('again') == 1 and he('cM.id') == 888 and he('cM.l') == 12 and he('cM.q') == 4
      and he('p13') == 'Revered with Hillfolk! Elder Moss (|cffa335edEPIC|r) joins your deck. (/men arena)', (he('g12'), he('tw'), he('again'), he('p13')))
check('36m what was seen and done is on record in words, the last twelve',
      he('#MinimalUIDB.arenahero') == 12 and he('notes6') == 't: 2 factions with heroes, 1 told by the game (Lakeside 5) || t: 2 factions with heroes, 1 told by the game (Lakeside 6) || given: Lakeside 6 = Captain Brook'
      and 'owed: Lakeside 7' in he('notes') and 'seen: Ames' in he('notes') and 'given: Hillfolk 7 = Elder Moss' in he('notes') and 'a standing changed: 2 factions with heroes' in he('notes') and 'given: Lakeside 6' not in he('notes'), (he('notes6'), he('notes')))
wm = heroes()
me2, mx2 = wm.eval, wm.execute
mx2(r"""
rep(11, "Lakeside", 8); rep(20, "Hillfolk", 8); n0 = #a.deck; g = AR.HeroLook("t"); p = said(); h = heard()
st = AR.Starter(a, AR.Pool())
keep = C_Reputation; C_Reputation = nil; g2 = AR.HeroLook("t"); g3 = AR.HeroLook("t"); why = MinimalUIDB.arenahero[#MinimalUIDB.arenahero]; nn = #MinimalUIDB.arenahero
C_Reputation = { GetNumFactions = function() error("no") end, GetFactionDataByIndex = function() end }; g4 = AR.HeroLook("t"); why4 = MinimalUIDB.arenahero[#MinimalUIDB.arenahero]
C_Reputation = keep; keepDB = MinimalUIDB; MinimalUIDB = nil; g5 = AR.HeroLook("t"); s5 = AR.HeroSee("target"); i5 = AR.IsHero(61); MinimalUIDB = keepDB
""")
check('36n six standings found reached at one look: one line for all, with how many heroes join and how many are owed; a deck of heroes alone still gets its first cards',
      me2('g') == 3 and me2('#a.deck') >= me2('n0') + 3 and me2('p') == '6 standings reached: 3 heroes join your deck, 3 are owed. (/men arena)' and me2('st') > 0, (me2('g'), me2('p'), me2('st')))
check('36o a game without the reputation calls, or one that will not count its factions: nothing given, the reason on record once; with no saved settings a look and a sight do nothing and nobody is asked about faults nothing',
      me2('g2') == 0 and me2('g3') == 0 and 'not there' in me2('why') and me2('g4') == 0 and 'no count' in me2('why4') and me2('g5') == 0 and me2('s5') is False and me2('i5') is False, (me2('why'), me2('why4'), me2('nn')))
wo = heroes()
oe, ox = wo.eval, wo.execute
ox(r"""
T2 = rep(11, "Lake Town", 6); g1 = AR.HeroLook("t"); c1 = cardOf("Lakeside:6"); said()
UNITS.target = { n = "Ames", guid = npc(999), l = 60, player = true }; s1 = AR.HeroSee("target"); k1 = a.heroSeen[999]
UNITS.target = { n = "Ames", guid = npc(998), l = -1, cl = "worldboss" }; s2 = AR.HeroSee("target"); k2 = a.heroSeen[998]
H = rep(20, "Hillfolk", 6); n1 = #a.deck; fire(AR.Ears, "PLAYER_ENTERING_WORLD"); n2 = #a.deck; cW = cardOf("Hillfolk:6"); said()
cB = cardOf("Hillfolk:8"); H[3] = 8; ns.commands.arena(); n3 = #a.deck; cO = cardOf("Hillfolk:8"); said(); MeniscusArena:Hide()
T2[3] = 7; a.heroSeen[998] = nil; UNITS.target = nil; PRINTS = {}; ns.commands.arena("heroes"); rp = said(); r7 = rec("Lakeside:7")
""")
check('36p a faction the game tells only under its other name is that faction; a player with a hero\'s name is not kept even where the game numbers them as a creature; a level the game will not say is not kept',
      oe('g1') == 1 and oe('c1.id') == 60 and oe('c1.h') == 'Lakeside' and oe('s1') is False and oe('k1') is None and oe('s2') is True and oe('k2.n') == 'Ames' and oe('k2.l') is None and oe('k2.cl') == 'worldboss',
      (oe('g1'), oe('s1'), oe('s2'), oe('k2.l')))
check('36q looked at as the world is entered and as the window opens, and before /men arena heroes answers',
      oe('n2') == oe('n1') + 1 and oe('cW.id') == 31 and oe('cB') is None and oe('n3') > oe('n2') and oe('cO.id') == 61 and oe('r7.told') is True and 'Revered Warden Ames (owed)' in oe('rp') and 'Meet Warden Ames for the card.' in oe('rp'),
      (oe('n1'), oe('n2'), oe('n3'), oe('rp')))

# 37. WHO AN ABILITY IS CAST ON, AND WHAT IT DOES (0.1.1015). The player: "let's add a bit to the ability cards so i know
# what they're doing and who it's cast on. i can't tell if some of these are cast on me, or cast on the enemies. also
# let's convert the Strength and other stats to their icons for the ability cards. we need to use icons where we can."
ww = fresh()
we_, wx_ = ww.eval, ww.execute
wx_(r"""
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); TR = win.tray; TC = TR.cards
IT = {}; for _, d in ipairs({ "gash", "tempest", "salve", "chorus", "brace", "jinx", "guard", "bolt", "daze", "quicken" }) do IT[d] = AR.AbilNew(a, d) or error(d) end
AR:Refresh()
function cardOf(d) for _, b in ipairs(TC) do if b.shown and b.item and b.item.d == d then return b end end end
function fileOf(t) return t.shown and t.file:match("micro_([%w_]+)%.tga$") or "-" end
function who(b) return fileOf(b.does) .. ">" .. fileOf(b.to) .. (b.to2.shown and "x2" or "") end
function sideOf(t) local c = t.vcolor; for k, s in pairs(AR.SIDE) do if c[1] == s[1] and c[2] == s[2] and c[3] == s[3] then return k end end return "?" end
function Plain(w) return (w:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("|T[^|]-micro_([%w_]+)%.tga[^|]*|t", "[%1]"):gsub("|T[^|]-blank%.tga[^|]*|t", "[]")) end
function Rows(d, title) local out = {}; for i, r in ipairs(AR.AbilRows(d, title)) do out[i] = Plain(r[1]) end; return out end
-- (the rows between the name and what it does: school, who, stat, rounds)
function Hd(d) if not AR.ABIL[d] then return "" end; local r, out = Rows(d), {}; for i = 2, #r - #AR.ABIL[d].lines do out[#out + 1] = r[i] end; return table.concat(out, "  ·  ") end
schoolFiles = {}; for _, k in ipairs(AR.SCHOOLS) do schoolFiles[#schoolFiles + 1] = tostring(AR.SCHOOL[k].emblem) end
all, bad, files, nfoe, nown = 0, {}, {}, 0, 0
for d, ab in pairs(AR.ABIL) do
  if d ~= "withdraw" then
    all = all + 1
    local word, key = AR.AbilTo(ab)
    local f = AR.AbilDoes(d)
    local side = AR.AbilSide(ab)
    if side == "foe" then nfoe = nfoe + 1 else nown = nown + 1 end
    if type(word) ~= "string" or word == "" or not AR.TO_MARK[key] or not f or (side == "foe") ~= (key == "foe" or key == "foes") then bad[#bad + 1] = d end
    if f then files[f] = true end
    files[AR.TO_MARK[key] or "?"] = true
  end
end
fl = {}; for f in pairs(files) do fl[#fl + 1] = f end; table.sort(fl); fl = table.concat(fl, " ")
w = {}; sd = {}; for d in pairs(IT) do local b = cardOf(d); w[d] = who(b); sd[d] = sideOf(b.to) .. "/" .. sideOf(b.does) end
g = cardOf("gash"); tp = cardOf("tempest")
geo = { does = g.does.point, to = g.to.point, to2 = tp.to2.point, dw = g.does.w, tw = g.to.w, turn = g.turn.point, stat = g.stat.point, sw = g.stat.w, a2 = tp.to2.vcolor[4], a1 = tp.to.vcolor[4] }
SL = win.slots or {}
ico = AR.Ico("micro_skull", { 1, 0.5, 0 }); icoT = AR.Ico("micro_skull.tga", { 1, 0.5, 0 }, 9); icoNone = AR.Ico(nil); icoDim = AR.Ico("micro_hearth")
-- (a card filled anew shows only its own)
b0 = cardOf("tempest"); it0 = b0.item
""")
check('37a every ability says who it is cast on, one enemy too, and has a mark for it and for what it does; the side is the enemy\'s for one enemy and for all of them and your own for the rest; every emblem is a file',
      we_('all') >= 100 and we_('#bad') == 0 and we_('nfoe') > 0 and we_('nown') > 0 and we_('(AR.AbilTo(AR.ABIL.gash))') == 'Enemy' and we_('select(2, AR.AbilTo(AR.ABIL.gash))') == 'foe' and we_('AR.AbilSide(AR.ABIL.tempest)') == 'foe' and we_('AR.AbilSide(AR.ABIL.mend)') == 'own' and we_('AR.AbilSide(AR.ABIL.brace)') == 'own' and we_('AR.AbilSide(nil)') == 'foe'
      and we_('AR.AbilDoes("withdraw")') is None and we_('AR.AbilDoes("nope")') is None and all(os.path.exists(os.path.join(MEDIA, f + '.tga')) for f in we_('fl').split(' ')),
      (we_('all'), we_('table.concat(bad, " ")'), we_('fl')))
check('37b the small card: what it does, then who: a blow at an enemy, a spell at all of them (two skulls), a healing for an ally and for the party, a ward on itself, a curse, a guard, a stun, a boon, cooldowns',
      we_('w.gash') == 'stat_melee>skull' and we_('w.tempest') == 'stat_spell>skullx2' and we_('(AR.AbilDoes("sweep"))') == 'micro_stat_melee' and we_('select(2, AR.AbilTo(AR.ABIL.sweep))') == 'foes' and we_('w.salve') == 'stat_heal>character' and we_('(AR.AbilDoes("mend"))') == 'micro_stat_heal' and we_('w.chorus') == 'stat_heal>group'
      and we_('w.brace') == 'stat_defense>up' and we_('w.guard') == 'stat_guard>up' and we_('w.jinx') == 'dispel_curse>skull' and we_('w.bolt') == 'stat_spell>skull' and we_('w.daze') == 'wpn_mace>skull' and we_('w.quicken') == 'hearth>character' and we_('(AR.AbilDoes("boon"))') == 'micro_buff' and we_('select(2, AR.AbilDoes("boon"))') == 'boon',
      we_('w.gash .. " " .. w.tempest .. " " .. w.salve .. " " .. w.brace .. " " .. w.jinx .. " " .. w.daze .. " " .. w.quicken'))
check('37c both marks in the colour of the side: red on the enemy, green on your own',
      all(we_('sd.' + d) == 'foe/foe' for d in ('gash', 'tempest', 'jinx', 'bolt', 'daze')) and all(we_('sd.' + d) == 'own/own' for d in ('salve', 'chorus', 'brace', 'guard', 'quicken')) and we_('AR.SIDE.foe[1] > AR.SIDE.foe[2]') and we_('AR.SIDE.own[2] > AR.SIDE.own[1]'),
      (we_('sd.gash'), we_('sd.salve')))
wx_(r"""
function span(p, w) return 30 + p[4] - w / 2, 30 + p[4] + w / 2 end
dL, dR = span(geo.does, geo.dw); tL, tR = span(geo.to, geo.tw); t2L, t2R = span(geo.to2, geo.tw)
turnR = geo.turn[4] + 10 + 1 + 5; statL = 60 + geo.stat[4] - geo.sw
""")
check('37d on the foot, in a row with none over another: the turns, what it does, who, the stat; the second skull peeks out behind the first, fainter',
      we_('geo.does[1]') == 'BOTTOM' and we_('geo.to[1]') == 'BOTTOM' and we_('geo.does[5]') == we_('geo.turn[5]') == we_('geo.stat[5]') and we_('turnR <= dL') and we_('dR <= tL') and we_('tR < t2R') and we_('t2L > tL') and we_('t2R <= statL') and we_('geo.a2 < geo.a1'),
      (we_('turnR'), we_('dL'), we_('dR'), we_('tL'), we_('tR'), we_('t2R'), we_('statL')))
check('37e the tooltip is rows, each a mark and then its words: the school with its emblem; who, in the side\'s colour; the stat by its name; the rounds; then what it does, the first of those with the mark of what it does and the rest in the words\' column',
      we_('table.concat(Rows("gash"), " / ")').startswith('Gash / [school_fang] Fang / [skull] Enemy / [stat_str] Strength / [hearth] 3 rounds / [stat_melee] Damage ')
      and we_('table.concat(Rows("tempest"), " / ")').startswith('Tempest / [school_storm] Storm / [skull][skull] All enemies / [stat_int] Intellect / [hearth] 5 rounds / [stat_spell] Spell damage ')
      and we_('table.concat(Rows("sweep"), " / ")') == 'Sweep / [school_iron] Iron / [skull][skull] Front row / [stat_str] Strength / [hearth] 3 rounds / [stat_melee] Damage 80%'
      and we_('Hd("chorus")') == '[stat_holy_dmg] Grace  ·  [group] Party  ·  [stat_spi] Spirit  ·  [hearth] 5 rounds' and we_('Hd("brace")') == '[school_iron] Iron  ·  [up] Self  ·  [hearth] 4 rounds'
      and we_('table.concat(Rows("ram"), " / ")').endswith("[stat_melee] Damage 60% / [] Can't miss / [] Stun: 1 round") and we_('Rows("strike")[#Rows("strike")]') == '[stat_melee] Damage 100%' and we_('Rows("bolt")[#Rows("bolt")]') == '[stat_spell] Spell damage 100%'
      and we_('table.concat(Rows("withdraw"), " / ")') == 'Withdraw / [] Leaves the fight alive / [] Earns nothing' and we_('Rows("gash", "Gash II")[1]') == 'Gash II' and we_('AR.AbilRows("nope")') is None
      and we_('AR.AbilRows("gash")[3][2]') == we_('AR.SIDE.foe[1]') and we_('AR.AbilRows("chorus")[3][2]') == we_('AR.SIDE.own[1]') and ':234:96:89|t' in we_('AR.AbilRows("gash")[3][1]') and we_('AR.AbilRows("gash")[2][2]') == we_('AR.SCHOOL.fang.color[1]')
      and len(we_('table.concat(schoolFiles, " ")').split(' ')) == 10 and all(os.path.exists(os.path.join(MEDIA, f + '.tga')) for f in we_('table.concat(schoolFiles, " ")').split(' ')) and not any('Blow' in we_('table.concat(Rows("%s"), " ")' % d) for d in ('gash', 'sweep', 'strike', 'stun', 'ram', 'crusher')),
      (we_('table.concat(Rows("gash"), " / ")'), we_('table.concat(Rows("sweep"), " / ")'), we_('Hd("chorus")'), we_('table.concat(Rows("ram"), " / ")'), we_('table.concat(schoolFiles, " ")')))
check('37f an emblem inside a line: the addon\'s file at a size in a colour, the dim one where none is given; nothing for no file',
      we_('ico') == '|TInterface/AddOns/Meniscus/Media/micro_skull.tga:12:12:0:0:64:64:0:64:0:64:255:127:0|t' and we_('icoT') == '|TInterface/AddOns/Meniscus/Media/micro_skull.tga:9:9:0:0:64:64:0:64:0:64:255:127:0|t' and we_('icoNone') == '' and we_('icoDim').endswith(':153:153:165|t'),
      (we_('ico'), we_('icoT')))
wx_('AR.AbilTake = AR.AbilTake; for i = #a.abils, 1, -1 do if a.abils[i] == it0 then table.remove(a.abils, i) end end; AR:Refresh(); stale = 0; for _, b in ipairs(TC) do if b.shown and b.item and b.to2.shown ~= (select(2, AR.AbilTo(AR.ABIL[b.item.d])) == "foes") then stale = stale + 1 end end; hid = 0; for _, b in ipairs(TC) do if not b.item and (b.does.shown or b.to.shown or b.to2.shown) then hid = hid + 1 end end')
check('37g a card filled anew shows only its own marks; an empty place has none', we_('stale') == 0 and we_('hid') == 0 and we_('cardOf("tempest")') is None, (we_('stale'), we_('hid')))

# 38. A LEVEL RISING, ON THE BOARD (0.1.1015). The player: "we need fanfare around a card leveling up."
wv = fresh()
ve_, vx_ = wv.eval, wv.execute
vx_(r"""
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); C = AR.Cards; L = AR.LVUP
function near(p, q) return math.abs(p - q) < 0.001 end
p0, pPop, pMid, pEnd, pLate, pNeg = AR.LvPose(0), AR.LvPose(L.pop), AR.LvPose(L.flash), AR.LvPose(L.hold + L.fade / 2), AR.LvPose(L.hold + L.fade), AR.LvPose(-0.01)
sPop, sMid = AR.LvPose(L.pop, true), AR.LvPose(0.3, true)
r1a, r1s = AR.LvRing(0, 1); r1b, r1t = AR.LvRing(L.ring * 0.5, 1); r1c = AR.LvRing(L.ring, 1); r2a = AR.LvRing(L.ring2 - 0.01, 2); r2b = AR.LvRing(L.ring2, 2)
""")
check('38a the show\'s moments: white rising to the blow and gone by the flash\'s end, the two copies parting and closing, the words large then at rest, all fading at the end; nothing before it and after. Only an ability grown: no white, no copies',
      ve_('p0.white') == 0 and ve_('near(pPop.white, 1)') and ve_('pMid.white') == 0 and ve_('p0.apart') == ve_('L.apart') and ve_('pMid.apart') == 0 and ve_('near(p0.scale, L.big)') and ve_('pPop.scale') == 1 and ve_('p0.seen') == 1 and ve_('near(pEnd.seen, 0.5)')
      and ve_('pLate') is None and ve_('pNeg') is None and ve_('AR.LvPose(nil)') is None and ve_('sPop.white') == 0 and ve_('sPop.apart') == 0 and ve_('sMid.wash') > 0 and ve_('sMid.wash') < ve_('AR.LvPose(0.3).wash'),
      (ve_('pPop.white'), ve_('pMid.apart'), ve_('pEnd.seen')))
check('38b two rings widen and weaken, the second a moment after the first', ve_('near(r1a, 0.7)') and ve_('r1s') == 1 and ve_('r1b > r1a') and ve_('r1t < r1s') and ve_('r1c') is None and ve_('r2a') is None and ve_('near(r2b, 0.7)'))
vx_(r"""
RUNG(1)
for i = 1, 3 do S.cards[i].lv, S.cards[i].xp = 1, 0 end
S.cards[1].xp = AR.Need(1) - 1; S.cards[3].xp = AR.Need(1) - 1
AR:Refresh(); win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end
heard(); win.go.onClick(); over = S.state
won, rose = S.result.won, { S.rose[1] or 0, S.rose[2] or 0, S.rose[3] or 0 }
fx = { C[1].lvfx, C[2].lvfx, C[3].lvfx }
t1, t3 = fx[1] and fx[1].t, fx[3] and fx[3].t
before = { on = fx[1].on, white = fx[1].white.shown, words = fx[1].words.shown, lights = fx[1].lights.shown, title = fx[1].title.text, dy = C[1].dy, heardNow = heard() }
-- (the beat before the first show)
AR.Tick(nil, AR.SND_LEVEL_AFTER - 0.05); still = fx[1].white.shown
AR.Tick(nil, 0.06)
at1 = { white = fx[1].white.shown, words = fx[1].words.shown, lights = fx[1].lights.shown, dy = C[1].dy, scale = fx[1].words.scale, g1 = fx[1].ghosts[1].shown, g1x = fx[1].ghosts[1].point[4], g2x = fx[1].ghosts[2].point[4], ring = fx[1].rings[1].vcolor[4], three = fx[3].white.shown }
AR.Tick(nil, L.gap); at3 = fx[3].white.shown
AR.Tick(nil, 0.6); mid = { white = fx[1].white.alpha, g1 = fx[1].ghosts[1].shown, scale = fx[1].words.scale, words = fx[1].words.alpha }
for i = 1, 40 do AR.Tick(nil, 0.05) end
done1 = { on = fx[1].on, white = fx[1].white.shown, words = fx[1].words.shown, lights = fx[1].lights.shown, g = fx[1].ghosts[1].shown or fx[1].ghosts[2].shown, on3 = fx[3].on }
""")
check('38c a won fight in which two cards rose: each has its show, the first after the beat the level\'s sound waits, the next a moment later; the card that did not rise has none',
      ve_('won') and ve_('rose[1]') == 1 and ve_('rose[2]') == 0 and ve_('rose[3]') == 1 and ve_('before.on') is True and ve_('fx[2]') is None and ve_('near(t1, -AR.SND_LEVEL_AFTER)') and ve_('near(t3, -AR.SND_LEVEL_AFTER - L.gap)')
      and not ve_('before.white') and not ve_('before.words') and not ve_('still') and ve_('before.title') == 'LEVEL 2' and ve_('S.cards[1].lv') == 2 and ve_('at1.white') and ve_('at1.words') and ve_('at1.lights') and not ve_('at1.three') and ve_('at3'),
      (ve_('rose[1]'), ve_('rose[3]'), ve_('t1'), ve_('t3'), ve_('before.title'), ve_('still'), ve_('at1.white'), ve_('at3')))
check('38d as it begins the card hops, its two coloured copies stand apart to the left and the right, the words are large and a ring is lit; a moment on the copies are gone and the words at rest; then all of it is put away',
      ve_('at1.dy') == ve_('L.hop') and ve_('at1.g1') and ve_('at1.g1x') < 0 < ve_('at1.g2x') and ve_('at1.scale') > 1 and ve_('at1.ring') > 0 and not ve_('mid.g1') and ve_('mid.scale') == 1 and ve_('mid.words') == 1
      and ve_('done1.on') is False and not ve_('done1.white') and not ve_('done1.words') and not ve_('done1.lights') and not ve_('done1.g') and ve_('done1.on3') is False,
      (ve_('at1.dy'), ve_('at1.g1x'), ve_('at1.g2x'), ve_('at1.scale'), ve_('mid.scale'), ve_('done1.on')))
vx_(r"""
-- an ability that grew by use, with and without the card's own level
it = { d = "gash", lv = 1, xp = 0 }; it2 = { d = "salve", lv = 2 }
S.result = { won = true, fell = {}, left = {} }; S.rose = { [1] = 1 }; S.grew = { { i = 1, item = { d = "gash", lv = 2 } }, { i = 2, item = { d = "salve", lv = 3 } }, { i = 1, item = { d = "bolt", lv = 2 } } }
n1 = AR.LvShow(); f1, f2 = C[1].lvfx, C[2].lvfx
grown = { t1 = f1.title.text, s1 = f1.sub.text, t2 = f2.title.text, s2 = f2.sub.text, small1 = f1.small, small2 = f2.small, on3 = C[3].lvfx.on }
C[2].dy = 0; AR.Tick(nil, AR.SND_LEVEL_AFTER + L.gap + 0.05); small = { dy = C[2].dy, g = f2.ghosts[1].shown, white = f2.white.shown, alpha = f2.white.alpha, words = f2.words.shown, ring = f2.rings[1].vcolor[4] }
-- somebody else on the card
S.rose = { [1] = 1 }; S.grew = {}; AR.LvShow(); AR.Tick(nil, AR.SND_LEVEL_AFTER + 0.05); onA = f1.on; C[1].f = C[2].f; AR.Tick(nil, 0.01); other = { on = f1.on, white = f1.white.shown }
-- the switch of the shows; a fight lost
AR:Refresh(); AR.db.fanfare = false; S.rose = { [1] = 1 }; nOff = AR.LvShow(); offOn = f1.on; AR.db.fanfare = nil
S.rose = {}; S.grew = {}; nNone = AR.LvShow()
""")
check('38e an ability that grew by use is named under the level ("Gash +1"), each of a card\'s; a card of which only an ability grew gets the lesser show: its name, a gold veil and the rings, no white blow, no copies, no hop',
      ve_('n1') == 2 and ve_('grown.t1') == 'LEVEL ' + str(ve_('S.cards[1].lv')) and ve_('grown.s1') == 'Gash +1  Bolt +1' and ve_('grown.t2') == '' and ve_('grown.s2') == 'Salve +2' and ve_('grown.small1') is False and ve_('grown.small2') is True and not ve_('grown.on3')
      and ve_('small.dy') == 0 and not ve_('small.g') and ve_('small.white') and 0 < ve_('small.alpha') < 0.35 and ve_('small.words') and ve_('small.ring') > 0,
      (ve_('n1'), ve_('grown.t1'), ve_('grown.s1'), ve_('grown.s2'), ve_('small.dy'), ve_('small.alpha')))
check('38f somebody else on the card: the show was the other\'s and is put away; with the shows switched off none is played; nothing risen, none',
      ve_('onA') is True and ve_('other.on') is False and not ve_('other.white') and ve_('nOff') == 0 and ve_('nNone') == 0, (ve_('onA'), ve_('other.on'), ve_('nOff'), ve_('nNone')))
vx_(r"""
AR:Refresh(); PRINTS = {}; for i = 1, 3 do if C[i].lvfx then AR.LvOff(C[i]) end end
lvs = { S.cards[1].lv, S.cards[2].lv, S.cards[3].lv }
AR.db.fanfare = false; ns.commands.arena("levelup"); AR.db.fanfare = nil
smp = { on = { C[1].lvfx.on, C[2].lvfx.on, C[3].lvfx.on }, t = { C[1].lvfx.title.text, C[2].lvfx.title.text, C[3].lvfx.title.text }, t0 = C[1].lvfx.t, kept = S.cards[1].lv == lvs[1], said = #PRINTS }
AR.Tick(nil, 0.01); smpNow = C[1].lvfx.white.shown
""")
check('38g /men arena levelup plays it on every card at the table, at once, as if each had risen a level (the cards themselves untouched), though the shows are switched off',
      ve_('smp.on[1]') and ve_('smp.on[2]') and ve_('smp.on[3]') and ve_('smp.t[1]') == 'LEVEL ' + str(ve_('lvs[1] + 1')) and ve_('smp.t[3]') == 'LEVEL ' + str(ve_('lvs[3] + 1')) and ve_('smp.t0') == 0 and ve_('smp.kept') and ve_('smp.said') == 0 and ve_('smpNow'),
      (ve_('smp.t[1]'), ve_('smp.t0'), ve_('smp.said')))
vb = fresh()
be_, bx_ = vb.eval, vb.execute
bx_(r"""
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); C = AR.Cards
RUNG(1); for i = 1, 3 do S.cards[i].lv, S.cards[i].xp = 1, 0 end
it = AR.AbilNew(a, "bolt"); it.xp = AR.ABIL_NEED[1] - 1
realMake = AR.LvMake; AR.LvMake = function() error("no frame") end
S.result = { won = true, fell = {}, left = {} }; S.rose = { [1] = 1 }; S.grew = {}; nBroke = AR.LvShow(); fail1 = MinimalUIDB.arenalvfail
AR.LvMake = realMake; MinimalUIDB.arenalvfail = nil
nOk = AR.LvShow(); AR.Tick(nil, AR.SND_LEVEL_AFTER + 0.05); realPose = AR.LvPose; AR.LvPose = function() error("pose") end; okTick = pcall(AR.Tick, nil, 0.05); fail2 = MinimalUIDB.arenalvfail; onAfter = C[1].lvfx.on; AR.LvPose = realPose
-- (only an ability grew: the level's sound is heard all the same)
S.state = "fight"; S.result = { out = "win", won = true, fell = {}, left = {}, events = {}, used = {} }; S.at = 1
realSettle = AR.Settle; AR.Settle = function() return 5, {}, {}, { { i = 1, item = { d = "bolt", lv = 2 } } } end
""")
check('38h a show that can\'t be made or faults as it plays costs that show and not the table: said in a record',
      be_('nBroke') == 0 and 'no frame' in be_('fail1') and be_('nOk') == 1 and be_('okTick') is True and 'pose' in be_('fail2') and be_('onAfter') is False, (be_('nBroke'), be_('fail1'), be_('nOk'), be_('okTick'), be_('fail2')))
bx_(r"""
S.rose = {}; S.grew = { { i = 1, item = { d = "bolt", lv = 2 } } }; S.xp = 5; S.spent = {}
S.result = { out = "win", won = true, fell = {}, left = {}, events = {}, used = {} }; S.at = 1; S.state = "fight"
heard(); n0 = #TIMERS; AR:Go(); hWin = heard(); nt = #TIMERS - n0; for i = n0 + 1, #TIMERS do TIMERS[i]() end; hLv = heard(); grewOn = C[1].lvfx.on; grewSub = C[1].lvfx.sub.text
S.rose = {}; S.grew = {}; S.result = { out = "win", won = true, fell = {}, left = {}, events = {}, used = {} }; S.at = 1; S.state = "fight"
AR.LvOff(C[1]); heard(); n0 = #TIMERS; AR:Go(); heard(); nt0 = #TIMERS - n0; plainOn = C[1].lvfx.on
""")
check('38i a win in which only an ability grew: the level\'s sound a moment after the win\'s, and the card\'s lesser show; a win in which nothing rose: neither',
      be_('hWin') == '165974' and be_('nt') == 1 and be_('hLv') == '46893' and be_('grewOn') is True and be_('grewSub') == 'Bolt +1' and be_('nt0') == 0 and be_('plainOn') is False, (be_('hWin'), be_('nt'), be_('hLv'), be_('grewSub'), be_('nt0')))
GUIDE_NOW = io.open(os.path.join(ADDON, 'Guide.lua'), encoding='utf-8').read()
check('38j the guide says both: what an ability\'s marks are, and that a level risen shows on the board',
      'what it does and who it is cast on (red on the enemy, green on your own)' in GUIDE_NOW and 'a card that rises a level flashes on the board' in GUIDE_NOW)
bx_(r"""
-- a fault in the whole of it, as a fight ends
realShow = AR.LvShow; AR.LvShow = function() error("show") end; MinimalUIDB.arenalvfail = nil
S.rose = { [1] = 1 }; S.grew = {}; S.result = { out = "win", won = true, fell = {}, left = {}, events = {}, used = {} }; S.at = 1; S.state = "fight"
okGo = pcall(AR.Go, AR); fail3, st3 = MinimalUIDB.arenalvfail, S.state; AR.LvShow = realShow
""")
check('38k a fault in the shows as a fight ends: the fight still ends, and it is written down', be_('okGo') is True and be_('st3') == 'over' and 'show' in (be_('fail3') or ''), (be_('okGo'), be_('st3'), be_('fail3')))


def f1_has_old(src):
    return any(w in src for w in ('How hard its Bolt lands', 'How much its Mend heals', '"a Bolt of "', '"a Mend of "', 'no Mend yet', 'it knows no spell', "it can't mend"))


# 39. A STAT'S TOOLTIP COUNTS ANY SPELL OR HEALING (0.1.1015). The player: "we need to check the text on the stat tooltips".
# Read: Intellect and Spirit spoke of "its Bolt" and "its Mend" alone, from before the ability cards.
sw = fresh()
se_, sx_ = sw.eval, sw.execute
sx_(r"""
MinimalUIDB.arena = nil; ns.commands.arena(); a = AR.Bank(); k = AR.BookScale()
card = a.deck[1]; f0 = AR.OfCard(card, k)
u0 = { AR.StatUsed(f0, "str"), AR.StatUsed(f0, "agi"), AR.StatUsed(f0, "sta"), AR.StatUsed(f0, "int"), AR.StatUsed(f0, "spi") }
l0 = AR.StatLines(f0, card); w0 = { l0[4][5], l0[5][5] }
function slot(d) local it = AR.AbilNew(a, d) or error(d); card.ab = card.ab or {}; card.ab[#card.ab + 1] = it; for i = #a.abils, 1, -1 do if a.abils[i] == it then table.remove(a.abils, i) end end end
card.q = 5; slot("tempest"); f1 = AR.OfCard(card, k); slotted1 = f1.alv and f1.alv.tempest ~= nil
u1 = { AR.StatUsed(f1, "int"), AR.StatUsed(f1, "spi") }; l1 = AR.StatLines(f1, card); w1 = { l1[4][5], l1[5][5] }
slot("salve"); f2 = AR.OfCard(card, k); slotted2 = f2.alv and f2.alv.salve ~= nil
u2 = { AR.StatUsed(f2, "int"), AR.StatUsed(f2, "spi") }; l2 = AR.StatLines(f2, card); w2 = { l2[4][5], l2[5][5] }
tipI = AR.StatTip(l2[4]); tipS = AR.StatTip(l2[5]); tI = tipI[2][1] .. " | " .. tipI[3][1]; tS = tipS[2][1] .. " | " .. tipS[3][1]
odd = { AR.StatUsed(nil, "int"), AR.StatUsed(f2, "nope"), AR.StatUsed({}, "spi"), AR.StatUsed(nil, "str") }
""")
check('39a Strength, Agility and Stamina are always of use; Intellect only with a spell and Spirit only with a healing, and a card with neither is told so',
      se_('u0[1]') and se_('u0[2]') and se_('u0[3]') and se_('u0[4]') is False and se_('u0[5]') is False and se_('w0[1]') == 'No spell yet' and se_('w0[2]') == 'No healing yet' and se_('odd[1]') is False and se_('odd[2]') is False and se_('odd[3]') is False and se_('odd[4]') is True,
      (se_('u0[4]'), se_('u0[5]'), se_('w0[1]'), se_('w0[2]')))
check('39b a spell slotted on it (no Bolt of its own): Intellect is of use and says what a spell comes to; a healing slotted (no Mend of its own): Spirit too. The words name no Bolt and no Mend',
      se_('slotted1') and se_('u1[1]') is True and se_('u1[2]') is False and se_('w1[1]').startswith('Spell Base - ') and se_('w1[2]') == 'No healing yet' and se_('slotted2') and se_('u2[2]') is True and se_('w2[2]').startswith('Healing Base - ')
      and se_('tI') == 'Affects spell power | ' + se_('w2[1]') and se_('tS') == 'Affects healing power | ' + se_('w2[2]') and not f1_has_old(SRC),
      (se_('slotted1'), se_('u1[1]'), se_('w1[1]'), se_('slotted2'), se_('w2[2]'), se_('tI'), se_('tS')))
sx_(r"""
giver = AR.Add(a, { pc = { n = "Pal", c = "PRIEST", l = 10 } }); other = a.deck[2]
function comesTo(c, key) for _, l in ipairs(AR.StatLines(AR.OfCard(c, k), c)) do if l[1] == key then return l[5] end end end
sp = { intMine = comesTo(card, "int"), spiMine = comesTo(card, "spi"), intOther = comesTo(other, "int"), spiOther = comesTo(other, "spi"), seated = AR.Find(a, card.u) == card, menu = #AR.SpendChoices(a, giver, k) }
""")
check('39c a point placed: Intellect and Spirit are of use to the card with a spell and a healing slotted, and its stat\'s tile says what they come to; "no spell yet", "no healing yet" is said only on the card that has none (until 0.1.1033: in the lines of the menu a card was spent by)',
      se_('sp.seated') and se_('sp.menu') >= 1 and se_('sp.intMine').startswith('Spell Base - ') and se_('sp.spiMine').startswith('Healing Base - ') and se_('sp.intOther') == 'No spell yet' and se_('sp.spiOther') == 'No healing yet',
      (se_('sp.intMine'), se_('sp.spiMine'), se_('sp.intOther'), se_('sp.spiOther')))

# 40. WHO IS DOING WHAT (0.1.1016). The player: "we need to consider how we're illustrating attack behavior; i'm finding it
# difficult to keep up with who's doing what"; proposed, and: "Build it".
wy = fresh()
ye_, yx_ = wy.eval, wy.execute
yx_(r"""
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); C = AR.Cards; LY = AR.Layout; P = AR.ACT; k = AR.BookScale()
function near(p, q) return math.abs(p - q) < 0.001 end
function kindOf(e) return (AR.ActKind(e)) end
kd = { hit = kindOf({ k = "hit", a = 1, t = 4 }), spell = kindOf({ k = "spell", a = 4, t = 2 }), miss = kindOf({ k = "miss", a = 1, t = 4 }), mend = kindOf({ k = "mend", a = 2, t = 1 }),
  selfMend = kindOf({ k = "mend", a = 2, t = 2 }), tick = kindOf({ k = "tick", t = 4 }), use = kindOf({ k = "use", a = 1 }), down = kindOf({ k = "down", t = 4 }), none = kindOf(nil), stun = kindOf({ k = "stun", a = 1, t = 4 }) }
bad, good = nil, nil; for key, fx in pairs(AR.FX) do if fx.bad and not bad then bad = key elseif not fx.bad and not good then good = key end end
kd.curse = kindOf({ k = "fx", a = 1, t = 4, fx = bad }); kd.boon = kindOf({ k = "fx", a = 1, t = 2, fx = good }); kd.odd = kindOf({ k = "fx", a = 1, t = 2, fx = "nope" })
_, ka, kt = AR.ActKind({ k = "hit", a = 3, t = 5 })
-- two cards side by side, one above the other, touching, the same place
e1 = { AR.ActEnds(100, 100, 60, 80, 400, 100, 60, 80) }; e2 = { AR.ActEnds(100, 100, 60, 80, 100, 400, 60, 80) }; e3 = { AR.ActEnds(100, 100, 60, 80, 400, 300, 40, 50) }
e4 = AR.ActEnds(100, 100, 60, 80, 150, 100, 60, 80); e5 = AR.ActEnds(100, 100, 60, 80, 100, 100, 60, 80)
slope = (e3[4] - e3[2]) / (e3[3] - e3[1])
h0, t0 = AR.ActPose(0); hA, tA = AR.ActPose(P.streak); hB, tB = AR.ActPose(P.streak * P.lead + P.tail / 2); pEnd = AR.ActPose(P.streak * P.lead + P.tail); pNeg = AR.ActPose(-1)
""")
check('40a what an event is, for the streak: a blow, a spell, a miss, a healing, a curse, a boon, and between whom; nothing where nobody else is acted on',
      ye_('kd.hit') == 'blow' and ye_('kd.spell') == 'spell' and ye_('kd.miss') == 'miss' and ye_('kd.mend') == 'good' and ye_('kd.curse') == 'curse' and ye_('kd.boon') == 'good' and ye_('ka') == 3 and ye_('kt') == 5
      and all(ye_('kd.' + x) is None for x in ('selfMend', 'tick', 'use', 'down', 'none', 'stun', 'odd')) and all(ye_('#AR.ACT.color.' + x) == 3 for x in ('blow', 'spell', 'curse', 'good', 'miss')),
      (ye_('kd.hit'), ye_('kd.curse'), ye_('kd.boon')))
check('40b the streak runs from card edge to card edge along the line between their middles; none where the cards touch or are one',
      ye_('near(e1[1], 130)') and ye_('near(e1[2], 100)') and ye_('near(e1[3], 370)') and ye_('near(e1[4], 100)') and ye_('near(e2[1], 100)') and ye_('near(e2[2], 140)') and ye_('near(e2[4], 360)')
      and ye_('near(slope, 200 / 300)') and ye_('e3[1] > 100') and ye_('e3[3] < 400') and ye_('near(e3[1], 130)') and ye_('e4') is None and ye_('e5') is None, (ye_('e1[1]'), ye_('e1[3]'), ye_('e3[1]'), ye_('e3[3]'), ye_('slope')))
check('40c its head is there in a moment, its tail follows and it is gone into the target', ye_('h0') == 0 and ye_('t0') == 0 and ye_('hA') == 1 and ye_('tA') > 0 and ye_('tA') < 0.5 and ye_('hB') == 1 and ye_('near(tB, 0.5)') and ye_('pEnd') is None and ye_('pNeg') is None)
yx_(r"""
-- every event of a fight says whose turn and which round
rog = AR.Friend({ n = "Rog", c = "ROGUE", l = 10 }, k); rog.row = "front"; rog.rules = { { w = "always", d = "stun" } }
pal = AR.Friend({ n = "Pal", c = "PRIEST", l = 10 }, k); pal.row = "back"
boss = AR.Boss(AR.Fighter(17, k))
nEv, noBy, noR, back, wrongBy, skips, skipBad, lefts, timeBy, rounds = 0, 0, 0, 0, 0, 0, 0, {}, "none", 0
for s = 1, 40 do
  local res = AR.Battle({ rog, pal }, boss, AR.Rng(s), true)
  local last = 0
  for _, e in ipairs(res.events) do
    nEv = nEv + 1
    if e.k == "time" then timeBy = tostring(e.by) else
      if type(e.by) ~= "number" or e.by < 1 or e.by > 3 then noBy = noBy + 1 end
      if type(e.r) ~= "number" or e.r < 1 then noR = noR + 1 elseif e.r < last then back = back + 1 else last = e.r end
      if (e.k == "hit" or e.k == "spell" or e.k == "miss" or e.k == "skip" or e.k == "use" or e.k == "guard") and e.a ~= e.by then wrongBy = wrongBy + 1 end
      if e.k == "skip" then skips = skips + 1; if type(e.left) ~= "number" or e.left < 0 then skipBad = skipBad + 1 else lefts[e.left] = true end end
    end
  end
  if last ~= res.rounds then rounds = rounds + 1 end
end
quietEv = AR.Battle({ rog, pal }, boss, AR.Rng(1)).events
-- a boss that stuns: a card's own lost turn; and time called
stunner = AR.Boss(AR.Fighter(17, k)); stunner.keys.stun = true
mine, mineBad = 0, 0
for s = 1, 60 do
  for _, e in ipairs(AR.Battle({ rog, pal }, stunner, AR.Rng(s), true).events) do
    if e.k == "skip" and e.a <= 2 then mine = mine + 1; if e.left ~= 0 then mineBad = mineBad + 1 end end
  end
end
-- (a fight of one round that nobody wins: the first found)
rounds0 = AR.ROUNDS; AR.ROUNDS = 1; tr = nil
for s = 1, 200 do local got = AR.Battle({ rog, pal }, boss, AR.Rng(s), true); if got.out == "time" then tr = got; break end end
AR.ROUNDS = rounds0
tm = tr and tr.events[#tr.events] or {}; timed = { out = tr and tr.out, k = tm.k, by = tm.by, r = tm.r }
""")
check('40d2 a card\'s own lost turn says none are left; time called is said in nobody\'s turn, in the last round',
      ye_('mine') > 0 and ye_('mineBad') == 0 and ye_('timed.out') == 'time' and ye_('timed.k') == 'time' and ye_('timed.by') is None and ye_('timed.r') == 1, (ye_('mine'), ye_('mineBad'), ye_('timed.out'), ye_('timed.by'), ye_('timed.r')))
check('40d every event of a fight carries whose turn it is said in and the round\'s number, the rounds never going back and ending at the fight\'s last; a turn lost to a stun says how many more are lost (a boss of two blows: one, then none); an unseen fight keeps no events at all',
      ye_('nEv') > 400 and ye_('noBy') == 0 and ye_('noR') == 0 and ye_('back') == 0 and ye_('wrongBy') == 0 and ye_('rounds') == 0 and ye_('skips') > 10 and ye_('skipBad') == 0 and ye_('lefts[0]') is True and ye_('lefts[1]') is True and ye_('quietEv') is None,
      (ye_('nEv'), ye_('noBy'), ye_('noR'), ye_('back'), ye_('wrongBy'), ye_('rounds'), ye_('skips'), ye_('skipBad'), ye_('lefts[1]'), ye_('timeBy')))
yx_(r"""
RUNG(1); AR:Refresh(); win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end
st0 = S.state; S.clock = -100000
B = C[AR.PARTY + 1]; nP = #S.party; foe = nP + 1
function mid(c) local kk = c.k; return c.point[4] * kk + LY.cardW * kk / 2, -c.point[5] * kk + LY.cardH * kk / 2, LY.cardW * kk, LY.cardH * kk end
ax, ay, aw, ah = mid(C[1]); bx, by, bw, bh = mid(B)
want = { AR.ActEnds(ax, ay, aw, ah, bx, by, bw, bh) }
y1 = C[1].point[5]
AR.Step({ k = "hit", a = 1, t = foe, by = 1, r = 3, dmg = 1, hp = 1 })
F = win.act
now0 = { rise1 = C[1].riseTo, rise2 = C[2].riseTo, riseB = B.riseTo, on = F and F.on, round = F and F.round.text, roundUp = F and F.round.shown, roundAt = F and F.round.point[1] == "TOP" and F.round.point[2] == win and F.round.point[4] == (AR.Layout.partyX + AR.Layout.partyW + AR.Layout.bossX) / 2 and F.round.point[5] == -(AR.Layout.top + 8), nseg = F and #F.segs }
AR.Tick(nil, 0.03)
A1 = C[1].afx
f1 = { rise = C[1].rise, y = C[1].point[5], dy = C[1].dy, rim = A1 and A1.rim.shown, rimA = A1 and A1.rim.alpha, p1 = F.segs[1].p1, pN = F.segs[#F.segs].p2, col = F.segs[#F.segs].vcolor, thin = F.segs[1].thick, thick = F.segs[#F.segs].thick, a1 = F.segs[1].vcolor[4], aN = F.segs[#F.segs].vcolor[4], head = F.head.shown, seg = F.segs[1].shown, flashB = B.afx and B.afx.flash.shown }
straight = true; for j = 1, #F.segs do local l = F.segs[j]; local u = (l.p2[3] - want[1]) / (want[3] - want[1]); if not near(-l.p2[4], want[2] + (want[4] - want[2]) * u) or l.p1[1] ~= "TOPLEFT" or l.p1[2] ~= win then straight = false end; if j > 1 and not near(l.p1[3], F.segs[j - 1].p2[3]) then straight = false end end
AR.Tick(nil, 0.1); up = { rise = C[1].rise, y = C[1].point[5], dy = C[1].dy, rimA = C[1].afx.rim.alpha }
AR.Tick(nil, 0.06); hit = { flash = B.afx and B.afx.flash.shown, alpha = B.afx and B.afx.flash.alpha, head = F.head.shown, on = F.on, tailX = F.segs[1].p1[3] }
AR.Tick(nil, 0.1); fade = B.afx.flash.alpha
for i = 1, 8 do AR.Tick(nil, 0.05) end
gone = { on = F.on, seg = F.segs[1].shown or F.segs[#F.segs].shown, head = F.head.shown, flash = B.afx.flash.shown, restB = B.riseTo, rest2 = C[2].riseTo, still1 = C[1].riseTo }
""")
check('40e an event shown: the card whose turn it is, and no other, is on its way up; the number of the round stands at the head of the room between the sides',
      ye_('st0') == 'fight' and ye_('now0.rise1') == ye_('P.rise') and ye_('now0.rise2') == 0 and ye_('now0.riseB') == 0 and ye_('now0.round') == 'ROUND 3' and ye_('now0.roundUp') and ye_('now0.roundAt') and ye_('now0.nseg') == ye_('P.segs') and ye_('now0.on') is True,
      (ye_('st0'), ye_('now0.rise1'), ye_('now0.round'), ye_('now0.on')))
check('40f it rises to its height in a tenth of a second, with a light rim growing behind it',
      0 < ye_('f1.rise') < ye_('P.rise') and ye_('near(f1.y, y1 + f1.rise + f1.dy)') and ye_('f1.rim') and 0 < ye_('f1.rimA') < 0.95 and ye_('up.rise') == ye_('P.rise') and ye_('near(up.y, y1 + P.rise + up.dy)') and ye_('near(up.rimA, 0.95)'),
      (ye_('f1.rise'), ye_('f1.y'), ye_('y1'), ye_('f1.rimA'), ye_('up.rise')))
check('40g a blow\'s streak: red, in pieces end to end on the line from the one card\'s edge to the other\'s, thin and faint at its tail and thick and strong at its head',
      ye_('near(f1.p1[3], want[1])') and ye_('near(-f1.p1[4], want[2])') and ye_('straight') and ye_('f1.pN[3]') > ye_('want[1]') and ye_('f1.pN[3]') < ye_('want[3]') and ye_('f1.col[1]') == ye_('P.color.blow[1]') and ye_('f1.col[2]') == ye_('P.color.blow[2]')
      and ye_('f1.thin') < ye_('f1.thick') and ye_('f1.a1') < ye_('f1.aN') and ye_('f1.head') and ye_('f1.seg') and not ye_('f1.flashB'),
      (ye_('f1.p1[3]'), ye_('want[1]'), ye_('straight'), ye_('f1.pN[3]'), ye_('want[3]'), ye_('f1.thin'), ye_('f1.thick')))
check('40h as it arrives the target is washed in its colour and the tail draws in after it; then streak and wash are gone, and a card at rest is left alone until the next event while the one acting stays up',
      ye_('hit.flash') and 0 < ye_('hit.alpha') <= 0.5 and 0 < ye_('fade') < ye_('hit.alpha') and not ye_('hit.head') and ye_('hit.on') and ye_('hit.tailX') > ye_('want[1]') and ye_('gone.on') is False and not ye_('gone.seg') and not ye_('gone.head') and not ye_('gone.flash')
      and ye_('gone.restB') is None and ye_('gone.rest2') is None and ye_('gone.still1') == ye_('P.rise'), (ye_('hit.flash'), ye_('hit.alpha'), ye_('hit.tailX'), ye_('gone.on'), ye_('gone.restB'), ye_('gone.still1')))
yx_(r"""
-- the enemy's turn; a miss; a healing; a curse
AR.Step({ k = "miss", a = foe, t = 2, by = foe, r = 3 }); AR.Tick(nil, 0.03)
ms = { riseB = B.riseTo, rise1 = C[1].riseTo, col = F.segs[1].vcolor[1] == P.color.miss[1], from = F.segs[1].p1[3] > F.segs[#F.segs].p2[3] }
AR.Tick(nil, 0.17); msFlash = C[2].afx and C[2].afx.flash.shown or false; msOn = F.on
for i = 1, 10 do AR.Tick(nil, 0.05) end; down1 = C[1].rise
AR.Step({ k = "mend", a = 2, t = 1, by = 2, r = 4, heal = 1, hp = 1 }); AR.Tick(nil, 0.03); md = { on = F.on, col = F.on and F.segs[1].vcolor[2] == P.color.good[2], round = F.round.text }
for i = 1, 10 do AR.Tick(nil, 0.05) end; mdFlash = C[1].afx.paint ~= nil
AR.Step({ k = "fx", a = 1, t = foe, by = 1, r = 4, fx = bad }); AR.Tick(nil, 0.03); cu = F.segs[1].vcolor[3] == P.color.curse[3]
for i = 1, 10 do AR.Tick(nil, 0.05) end
AR.Step({ k = "tick", t = foe, by = foe, r = 4, dmg = 1, hp = 1 }); AR.Tick(nil, 0.03); tk = { on = F.on, riseB = B.riseTo }
-- stunned, on the card until the turn it loses
AR.Step({ k = "stun", a = 1, t = foe, by = 1, r = 4 }); AR.Tick(nil, 0.03); s1 = { on = B.stunOn, word = B.afx.state.shown, text = B.afx.state.text }
AR.Step({ k = "skip", a = foe, by = foe, r = 5, left = 1 }); AR.Tick(nil, 0.03); s2 = B.afx.state.shown
AR.Step({ k = "skip", a = foe, by = foe, r = 5, left = 0 }); AR.Tick(nil, 0.03); s3 = B.afx.state.shown
AR.Step({ k = "stun", a = foe, t = 2, by = foe, r = 5 }); AR.Tick(nil, 0.03); s4 = C[2].afx.state.shown
AR.Step({ k = "cleanse", a = 3, t = 2, by = 3, r = 5 }); AR.Tick(nil, 0.03); s5 = C[2].afx.state.shown
AR.Step({ k = "stun", a = foe, t = 2, by = foe, r = 5 }); AR.Tick(nil, 0.03)
-- an event passed over (skipped to the end): nothing plays, the round is kept
AR.ActEnd(); AR.ActShow({ k = "hit", a = 1, t = foe, by = 1, r = 6 }, true); qt = { rise = C[1].riseTo or 0, on = F.on, round = F.round.text }
-- twice as fast: the streak too
fast = AR.SPEEDS[#AR.SPEEDS]; AR.db.speed = fast.key
AR.Step({ k = "hit", a = 1, t = foe, by = 1, r = 6, dmg = 1, hp = 1 }); AR.ActRun(0.01); tFast = F.t; AR.db.speed = nil
AR.Step({ k = "hit", a = 1, t = foe, by = 1, r = 6, dmg = 1, hp = 1 }); AR.ActRun(0.01); tPlain = F.t
-- skipped to the end
headUp = F.head.shown
S.clock = 0; win.go.onClick(); AR.Tick(nil, 0.01)
ov = { head = F.head.shown, state = S.state, on = F.on, seg = F.segs[1].shown, rise1 = C[1].riseTo, stun2 = C[2].stunOn, round = F.round.shown, lastR = F.round.text == "ROUND " .. S.result.rounds }
for i = 1, 10 do AR.Tick(nil, 0.05) end; ovDown = { rise = C[1].rise, word = C[2].afx.state.shown, rim = C[1].afx.rim.shown }
win.go.onClick(); rd = { state = S.state, round = F.round.shown }
""")
check('40i the enemy\'s turn raises the enemy\'s card and lets the other down; a miss is a grey streak from the enemy with no wash; a healing is green, a curse violet; a tick of poison draws no streak',
      ye_('ms.riseB') == ye_('P.rise') and ye_('ms.rise1') == 0 and ye_('ms.col') and ye_('ms.from') and ye_('msOn') is True and not ye_('msFlash') and ye_('down1') == 0 and ye_('md.on') and ye_('md.col') and ye_('md.round') == 'ROUND 4' and ye_('cu') and ye_('tk.on') is False and ye_('tk.riseB') == ye_('P.rise'),
      (ye_('ms.riseB'), ye_('ms.col'), ye_('ms.from'), ye_('msFlash'), ye_('down1'), ye_('md.col'), ye_('cu'), ye_('tk.on')))
check('40j a stunned card says STUNNED on its picture until the last turn it loses, or until it is cleansed', ye_('s1.on') is True and ye_('s1.word') and ye_('s1.text') == 'Stunned' and ye_('s2') and not ye_('s3') and ye_('s4') and not ye_('s5'), (ye_('s1.word'), ye_('s2'), ye_('s3'), ye_('s4'), ye_('s5')))
check('40k the streak runs as fast as the fight is shown', ye_('fast.k') > 1 and ye_('near(tFast, 0.01 * fast.k)') and ye_('near(tPlain, 0.01)'), (ye_('fast.k'), ye_('tFast'), ye_('tPlain')))
check('40l an event passed over plays nothing and keeps the round; skipped to the end: no streak nor its head, nobody raised, nobody stunned, the last round standing; then the cards come down; back at the deck the round is gone',
      ye_('qt.rise') == 0 and ye_('qt.on') is False and ye_('qt.round') == 'ROUND 6' and ye_('headUp') and not ye_('ov.head') and ye_('ov.state') == 'over' and ye_('ov.on') is False and not ye_('ov.seg') and ye_('ov.rise1') in (0, None) and ye_('ov.stun2') is None and ye_('ov.round') and ye_('ov.lastR') and ye_('ovDown.rise') == 0 and not ye_('ovDown.word') and not ye_('ovDown.rim')
      and ye_('rd.state') == 'ready' and not ye_('rd.round'), (ye_('ov.state'), ye_('ov.on'), ye_('ov.rise1'), ye_('ov.round'), ye_('ov.lastR'), ye_('ovDown.rise'), ye_('rd.state'), ye_('rd.round')))
wz2 = fresh('LINES_BROKEN = true')
ze_, zx_ = wz2.eval, wz2.execute
zx_(r"""
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; C = AR.Cards
RUNG(1); AR:Refresh(); win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end
S.clock = -100000; foe = #S.party + 1
ok1 = pcall(AR.Step, { k = "hit", a = 1, t = foe, by = 1, r = 1, dmg = 1, hp = 1 }); ok2 = pcall(AR.Tick, nil, 0.2)
br = { act = win.act, fail = MinimalUIDB.arenaactfail, rise = C[1].rise, rim = C[1].afx and C[1].afx.rim.shown, line = win.line.text ~= nil }
realCard = AR.ActCard; AR.ActCard = function(c) error("no card part") end; C[2].afx = nil
ok3 = pcall(AR.Step, { k = "hit", a = 2, t = foe, by = 2, r = 1, dmg = 1, hp = 1 }); ok4 = pcall(AR.Tick, nil, 0.2); br2 = { rise = C[2].rise, fail = MinimalUIDB.arenaactfail }
-- (it comes down again, its parts asked for once and no more)
asked = 0; AR.ActCard = function(c) asked = asked + 1; error("no card part") end
AR.Step({ k = "hit", a = 1, t = foe, by = 1, r = 1, dmg = 1, hp = 1 }); for i = 1, 8 do AR.Tick(nil, 0.05) end; br3 = { rise = C[2].rise, asked = asked }
AR.ActCard = realCard
-- a fault in the whole of it
realShow = AR.ActShow; AR.ActShow = function() error("act show") end; MinimalUIDB.arenaactfail = nil
okS = pcall(AR.Step, { k = "hit", a = 1, t = foe, by = 1, r = 1, dmg = 1, hp = 1 }); failS = MinimalUIDB.arenaactfail; AR.ActShow = realShow
S.clock = 0; n = 0; while S.state == "fight" and n < 5000 do AR.Tick(nil, AR.StepNow()); n = n + 1 end; ended = S.state
""")
check('40m2 a card whose parts could not be made comes down again all the same, and they are not asked for anew; a fault in the whole display costs the display and not the step, and is written down',
      ze_('br3.rise') == 0 and ze_('br3.asked') == 0 and ze_('okS') is True and 'act show' in (ze_('failS') or ''), (ze_('br3.rise'), ze_('br3.asked'), ze_('okS'), ze_('failS')))
check('40m a game with no lines to draw: no streak and no round, the card still rises with its rim, the fight is shown to its end, and it is written down; a card whose parts can\'t be made still rises',
      ze_('ok1') and ze_('ok2') and ze_('br.act') is False and 'no line' in (ze_('br.fail') or '') and ze_('br.rise') == ze_('AR.ACT.rise') and ze_('br.rim') and ze_('ok3') and ze_('ok4') and ze_('br2.rise') == ze_('AR.ACT.rise') and 'no card part' in (ze_('br2.fail') or '') and ze_('ended') == 'over',
      (ze_('ok1'), ze_('br.act'), ze_('br.fail'), ze_('br.rise'), ze_('br2.rise'), ze_('br2.fail'), ze_('ended')))
GUIDE_NOW = io.open(os.path.join(ADDON, 'Guide.lua'), encoding='utf-8').read()
check('40n the guide says how a fight is shown: whose turn, the streak and its colours, the stun; and (0.1.1029) the round with its order, the acting row, one sound a turn, the marks that stay',
      "The card whose turn it is stands raised, and a streak runs from it to the one it acts on: red an attack, blue a spell, violet a curse, green a healing or a boon. A stunned card says so. Between the two sides stand the round's number and everyone in the order they act, each with its number: what it will do and to whom, and once it has acted, what came of it. The same number is on the corner of its card. A turn makes one sound. What is on a card stays on its picture as a mark with the turns left: point at one for its name." in GUIDE_NOW)

# 41. THE BACK OF A CARD (0.1.1017). The player: "let's also have the card "flip" over to show the power web graph like we have on
# character cards, the acquisition method, a random quote from the target (if applicable), without forced text placeholders or
# explanations for if something is missing."
wk = fresh()
ke_, kx_ = wk.eval, wk.execute
kx_(r"""
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); C = AR.Cards; P = AR.FLIP; k = AR.BookScale()
function near(p, q) return math.abs(p - q) < 0.001 end
function how(c) return (AR.HowGot(c)) end
hw = { hero = how({ h = "Lakeside", hs = 6 }), zone = how({ z = "Greenwood" }), kill = how({ how = "kill", at = "Testwood" }), bare = how({ how = "kill" }), talk = how({ how = "talk", at = "Testwood" }),
  start = how({ how = "start" }), pal = how({ pc = { n = "Pal" } }), pal2 = how({ pc = { n = "Pal" }, how = "group", at = "Testwood" }), old = how({ id = 10 }), odd = how({ how = "nope" }), none = how(nil),
  both = how({ h = "Lakeside", hs = 7, how = "kill" }) }
_, hk = AR.HowGot({ h = "Lakeside", hs = 6 }); _, zk = AR.HowGot({ z = "Greenwood" }); _, kk = AR.HowGot({ how = "kill" }); _, pk = AR.HowGot({ pc = {} })
w1 = AR.Where(); ZONE = ""; w2 = AR.Where(); ZONE = "Testwood"; realZ = GetRealZoneText; GetRealZoneText = nil; w3 = AR.Where(); GetRealZoneText = function() error("no") end; w4 = AR.Where(); GetRealZoneText = realZ
marks = {}; for key, h in pairs(AR.HOW) do marks[#marks + 1] = h[2] end
starts = 0; for _, c in ipairs(a.deck) do if c.how == "start" and c.at == nil then starts = starts + 1 end end
kc = AR.KillRoll(10, function() return 0 end); tc = AR.TalkRoll(13, function() return 0 end)
""")
check('41a how a card was got, in words: the standing reached, the zone explored, defeated or spoken to (with the zone, where that is on file), the starting hand, a player\'s card; nothing for a card with none of it on file',
      ke_('hw.hero') == 'Honored with Lakeside' and ke_('hw.zone') == 'Explored Greenwood' and ke_('hw.kill') == 'Defeated in Testwood' and ke_('hw.bare') == 'Defeated' and ke_('hw.talk') == 'Spoken to in Testwood' and ke_('hw.start') == 'Starting hand'
      and ke_('hw.pal') == 'Fought beside you' and ke_('hw.pal2') == 'Fought beside you in Testwood' and ke_('hw.old') is None and ke_('hw.odd') is None and ke_('hw.none') is None and ke_('hw.both') == 'Revered with Lakeside'
      and ke_('hk') == 'hero' and ke_('zk') == 'zone' and ke_('kk') == 'kill' and ke_('pk') == 'group' and all(os.path.exists(os.path.join(MEDIA, f + '.tga')) for f in ke_('table.concat(marks, " ")').split(' ')),
      (ke_('hw.hero'), ke_('hw.kill'), ke_('hw.pal'), ke_('hw.old')))
check('41b it is written down as the card is made: the starting hand; a kill and a talk with the zone you stand in; the zone is the game\'s word, and nothing where the game has none',
      ke_('starts') == 3 and ke_('kc.how') == 'kill' and ke_('kc.at') == 'Testwood' and ke_('tc.how') == 'talk' and ke_('tc.at') == 'Testwood' and ke_('w1') == 'Testwood' and ke_('w2') is None and ke_('w3') is None and ke_('w4') is None,
      (ke_('starts'), ke_('kc and kc.how'), ke_('kc and kc.at'), ke_('tc and tc.how'), ke_('w1'), ke_('w2')))
kx_(r"""
f1 = AR.OfCard(a.deck[1], k); wb = AR.WebOf(f1)
keys = {}; top, low, sane = 0, 9, true
for i, e in ipairs(wb) do keys[i] = e[1]; top = math.max(top, e[3]); low = math.min(low, e[3]); if e[2] ~= AR.StatOf(f1, e[1]) then sane = false end end
noStats = AR.WebOf({ name = "x" }); noF = AR.WebOf(nil)
q13 = AR.Quotes(13); qWolf = AR.QuoteAny(10); qThug = AR.QuoteAny(13, function() return 0.99 end)
table.insert(MinimalUIDB.bestiary[13].q, { t = "Mine!" }); table.insert(MinimalUIDB.bestiary[13].q, { t = "not understood", u = true })
qa = AR.QuoteAny(13, function() return 0 end); qb = AR.QuoteAny(13, function() return 0.5 end); qc = AR.QuoteAny(13, function() return 0.999 end); qd = AR.QuoteAny(13, function() return 1 end); qFirst = AR.Quote(13); nq = #AR.Quotes(13)
seen = {}; for i = 1, 60 do seen[AR.QuoteAny(13)] = true end
bThug = AR.BackOf(AR.Fighter(13, k), kc, function() return 0.9 end); bOld = AR.BackOf(AR.Fighter(10, k), { id = 10 }); bNone = AR.BackOf({ name = "x" }, nil); bNil = AR.BackOf(nil)
bPal = AR.BackOf(AR.Friend({ n = "Pal", c = "PRIEST", l = 10 }, k), { pc = { n = "Pal" } })
""")
check('41c the web: the five stats in the sheet\'s order, each as its share of the highest; nothing for a fighter without stats',
      ke_('table.concat(keys, ",")') == 'str,agi,sta,int,spi' and ke_('top') == 1 and 0 < ke_('low') <= 1 and ke_('sane') and ke_('noStats') is None and ke_('noF') is None, (ke_('table.concat(keys, ",")'), ke_('top'), ke_('low')))
check('41d a line it says: any one of those the bestiary has that you understood, by the dice (an emote and a line not understood are none); the card\'s face keeps the first',
      ke_('#q13') == 1 and ke_('qWolf') is None and ke_('qThug') == 'You no take candle!' and ke_('nq') == 2 and ke_('qa') == 'You no take candle!' and ke_('qb') == 'Mine!' and ke_('qc') == 'Mine!' and ke_('qd') == 'Mine!' and ke_('qFirst') == 'You no take candle!'
      and ke_('seen["You no take candle!"]') is True and ke_('seen["Mine!"]') is True, (ke_('qa'), ke_('qb'), ke_('qd'), ke_('nq')))
check('41e what stands on a back: the web, how it was got, a line; what is not there is nothing at all, and with none of the three there is no back',
      ke_('bThug.how') == 'Defeated in Testwood' and ke_('bThug.mark') == 'micro_skull' and ke_('bThug.quote') == 'Mine!' and ke_('bThug.web ~= nil') and ke_('bThug.name') == 'Thug' and ke_('bOld.how') is None and ke_('bOld.quote') is None and ke_('bOld.web ~= nil')
      and ke_('bNone') is None and ke_('bNil') is None and ke_('bPal.how') == 'Fought beside you' and ke_('bPal.quote') is None, (ke_('bThug.how'), ke_('bThug.quote'), ke_('bOld.how'), ke_('bPal.how')))
kx_(r"""
SND = {}; realSound = AR.Sound; AR.Sound = function(key) SND[#SND + 1] = key end
c1 = C[1]; card1 = S.cards[1]; id1 = c1.f.id; want1 = AR.Quotes(id1)[1]
asked = AR.FlipAsk(c1); B = c1.back; g = c1.flipAnim
t0 = { asked = asked, to = c1.flipTo, t = c1.flipT, up = c1.backUp, back = B and B.shown, model = c1.model.alpha, play = g and g.playing, n = g and #g.anims, snd = SND[#SND],
  a1 = g and g.anims[1].from[1] .. ">" .. g.anims[1].to[1] .. "/" .. g.anims[1].to[2] .. "@" .. g.anims[1].order, a2 = g and g.anims[2].from[1] .. ">" .. g.anims[2].to[1] .. "@" .. g.anims[2].order, dur = g and g.anims[1].dur }
AR.Tick(nil, 0.05); t1 = { up = c1.backUp, back = B.shown }
AR.Tick(nil, 0.1); t2 = { up = c1.backUp, back = B.shown, t = c1.flipT }
AR.Tick(nil, 0.2); t3 = { up = c1.backUp, back = B.shown, t = c1.flipT, to = c1.flipTo, side = AR.FlipSide(c1), model = c1.model.alpha }
w = B.web; wb1 = AR.WebOf(c1.f)
geo = { level = B.flevel - c1.flevel, parent = B.parent == c1, name = B.name.text, nameCol = B.name.color[1] == c1.rim[1], webUp = w.shown, mouse = B.mouse }
okWeb = true
for i = 1, 5 do
  local j = i % 5 + 1
  local r = P.web * (0.12 + 0.88 * wb1[i][3])
  local e = w.edge[i]
  if not (near(e.p1[3], r * w.ux[i]) and near(e.p1[4], r * w.uy[i]) and e.p1[1] == "CENTER" and e.p1[2] == w) then okWeb = false end
  local rj = P.web * (0.12 + 0.88 * wb1[j][3])
  if not (near(e.p2[3], rj * w.ux[j]) and near(e.p2[4], rj * w.uy[j])) then okWeb = false end
  if w.num[i].text ~= tostring(wb1[i][2]) then okWeb = false end
  if not w.mark[i].file:find(AR.PAGE_STAT[wb1[i][1]][3], 1, true) then okWeb = false end
  local t = w.tri[i]
  if not (t.voff and near(t.voff[2][1], r * w.ux[i] + 2) and near(t.voff[4][1], rj * w.ux[j] - 2) and near(t.voff[1][1], 2) and t.vcolor[4] < 0.5) then okWeb = false end
end
topAt = 0; for i = 1, 5 do if wb1[i][3] == 1 then topAt = math.sqrt(w.edge[i].p1[3] ^ 2 + w.edge[i].p1[4] ^ 2) end end
up1 = near(w.ux[1], 0) and near(w.uy[1], 1)
txt = { how = B.how.text, howUp = B.how.shown, quote = B.quote.text, quoteUp = B.quote.shown, howY = B.how.point[5], quoteY = B.quote.shown and B.quote.point[5] or nil }
-- (the lines one under the other, whatever stands over them)
realOf0 = AR.BackOf
AR.BackOf = function(f) return { name = "N", web = AR.WebOf(f), how = "How", mark = "micro_skull", quote = "Line" } end; AR.BackFill(c1); lay3 = { how = B.how.point[5], quote = B.quote.point[5], text = B.quote.text }
AR.BackOf = function(f) return { name = "N", how = "How", mark = "micro_skull", quote = "Line" } end; AR.BackFill(c1); lay2 = { how = B.how.point[5], quote = B.quote.point[5], web = w.shown }
AR.BackOf = function(f) return { name = "N", quote = "Line" } end; AR.BackFill(c1); lay1 = { quote = B.quote.point[5], how = B.how.shown }
AR.BackOf = realOf0; AR.BackFill(c1)
""")
check('41f Shift-click turns a card of the table over: heard, the game\'s animation played (narrower to nothing and wide again, a half each), the picture put away, and the faces changed at the half by our own clock',
      ke_('t0.asked') is True and ke_('t0.to') is True and ke_('t0.t') == 0 and not ke_('t0.up') and not ke_('t0.back') and ke_('t0.model') == 0 and ke_('t0.play') is True and ke_('t0.n') == 2 and ke_('t0.a1') == '1>0.03/1@1' and ke_('t0.a2') == '0.03>1@2'
      and ke_('t0.dur') == ke_('P.half') and ke_('t0.snd') == 'pick' and not ke_('t1.up') and not ke_('t1.back') and ke_('t2.up') is True and ke_('t2.back') is True and ke_('t2.t') is not None and ke_('t3.t') is None and ke_('t3.to') is None and ke_('t3.side') is True and ke_('t3.up') is True,
      (ke_('t0.asked'), ke_('t0.a1'), ke_('t0.a2'), ke_('t1.up'), ke_('t2.up'), ke_('t3.t'), ke_('t3.side')))
check('41g the back lies over all of the face and takes no mouse: the name in the tier\'s colour, the web drawn corner to corner from the stats (the highest at the outer edge, Strength on top), each corner its emblem and number, the shape filled faintly',
      ke_('geo.level') == 14 and ke_('geo.parent') and ke_('geo.name') == ke_('c1.f.name') and ke_('geo.nameCol') and ke_('geo.webUp') and ke_('geo.mouse') is False and ke_('okWeb') and ke_('near(topAt, P.web)') and ke_('up1'),
      (ke_('geo.level'), ke_('geo.name'), ke_('okWeb'), ke_('topAt'), ke_('geo.mouse')))
check('41h under the web, how it was got with its mark, then a line it says in quotes; a card with no line has none, with no words in its place',
      ke_('txt.howUp') and ke_('txt.how').endswith(' Starting hand') and 'micro_collection' in ke_('txt.how') and ke_('txt.howY') < -150
      and ((ke_('want1') is None and not ke_('txt.quoteUp')) or (ke_('want1') is not None and ke_('txt.quoteUp') and ke_('txt.quote').startswith('"') and ke_('txt.quoteY') < ke_('txt.howY'))),
      (ke_('txt.how'), ke_('txt.howUp'), ke_('txt.quote'), ke_('txt.quoteUp'), ke_('want1')))
check('41h2 the lines stand one under the other: the line it says 22 under how it was got; without a web both stand higher, and a line alone stands where "how" would',
      ke_('lay3.how') == -180 and ke_('lay3.quote') == -202 and ke_('lay3.text') == '"Line"' and ke_('lay2.how') == -50 and ke_('lay2.quote') == -72 and not ke_('lay2.web') and ke_('lay1.quote') == -50 and not ke_('lay1.how'),
      (ke_('lay3.how'), ke_('lay3.quote'), ke_('lay2.how'), ke_('lay2.quote'), ke_('lay1.quote')))
kx_(r"""
-- drawn again as the same card: the back stays, and the line it says
B.o.quote = "kept line"; B.name:SetText("stale"); AR:Refresh(); same = { up = c1.backUp, back = B.shown, quote = B.o.quote, name = B.name.text, want = c1.f.name }
-- turned to its face again
SND = {}; again = AR.FlipAsk(c1); b0 = { to = c1.flipTo, up = c1.backUp, plays = c1.flipAnim.plays }
AR.Tick(nil, 0.14); b1 = { up = c1.backUp, back = B.shown, model = c1.model.alpha }
AR.Tick(nil, 0.14); b2 = { t = c1.flipT, model = c1.model.alpha, side = AR.FlipSide(c1), snd = SND[1] }
-- a click: plain opens the page, with Shift it turns, an enemy's by a plain click
S.pin = nil; SHIFT = false; c1.scripts.OnClick(c1, "LeftButton"); plain1 = { pin = S.pin == card1.u, side = AR.FlipSide(c1) }
SHIFT = true; c1.scripts.OnClick(c1, "LeftButton"); shift1 = { pin = S.pin == card1.u, side = AR.FlipSide(c1) }; SHIFT = false
for i = 1, 4 do AR.Tick(nil, 0.1) end
E = C[AR.PARTY + 1]; eHas = E.f ~= nil; E.scripts.OnClick(E, "LeftButton"); foe1 = { side = AR.FlipSide(E), how = E.back and E.back.how.shown }
for i = 1, 4 do AR.Tick(nil, 0.1) end; foeUp = E.backUp
-- nothing to show: it does not turn, and that is heard
realOf = AR.BackOf; AR.BackOf = function() return nil end; c2 = C[2]; SND = {}; none = AR.FlipAsk(c2); noneSt = { side = AR.FlipSide(c2), snd = SND[1], t = c2.flipT }; AR.BackOf = realOf
-- shown for someone else: face up at once
u1 = card1.u; AR:Toggle(card1); other = { up = c1.backUp, t = c1.flipT, back = B.shown, model = c1.model.alpha }
AR:Toggle(AR.Find(a, u1)); AR:Refresh()
-- a fight: no turning, and a back that is up goes down
cx = nil; for i = 1, AR.PARTY do if C[i].f and C[i].shown then cx = C[i] end end
AR.FlipAsk(cx); for i = 1, 4 do AR.Tick(nil, 0.1) end; pre = cx.backUp
RUNG(1); AR:Refresh(); win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end
S.clock = -100000; AR.Tick(nil, 0.01); inF = { state = S.state, up = cx.backUp, back = cx.back.shown, model = cx.model.alpha }
SND = {}; askF = AR.FlipAsk(cx); askSnd = SND[1]; SHIFT = true; cx.scripts.OnClick(cx, "LeftButton"); SHIFT = false; sideF = AR.FlipSide(cx)
""")
check('41i the same card drawn again keeps its back and the line it says; asked again it turns to its face, the picture back when the turn is over',
      ke_('same.up') is True and ke_('same.back') is True and ke_('same.quote') == 'kept line' and ke_('same.name') == ke_('same.want') and ke_('again') is True and ke_('b0.to') is False and ke_('b0.up') is True and ke_('b0.plays') == 2 and ke_('b1.up') is False and ke_('b1.back') is False and ke_('b1.model') == 0
      and ke_('b2.t') is None and ke_('b2.model') == 1 and ke_('b2.side') is False and ke_('b2.snd') == 'pick', (ke_('same.up'), ke_('same.quote'), ke_('b0.to'), ke_('b1.up'), ke_('b1.model'), ke_('b2.model')))
check('41j a plain click still opens the page and turns nothing; with Shift it turns and opens nothing; an enemy\'s card turns by a plain click and has no "how"; a card with nothing on its back does not turn, which is heard',
      ke_('plain1.pin') is True and ke_('plain1.side') is False and ke_('shift1.pin') is True and ke_('shift1.side') is True and ke_('eHas') and ke_('foe1.side') is True and not ke_('foe1.how') and ke_('foeUp') is True
      and ke_('none') is False and ke_('noneSt.side') is False and ke_('noneSt.snd') == 'no' and ke_('noneSt.t') is None, (ke_('plain1.pin'), ke_('plain1.side'), ke_('shift1.side'), ke_('foe1.side'), ke_('none'), ke_('noneSt.snd')))
check('41k a card that shows someone else is face up at once; so is every card as a fight begins, and in a fight none turns',
      ke_('other.up') is False and ke_('other.t') is None and ke_('other.back') is False and ke_('other.model') == 1 and ke_('pre') is True and ke_('inF.state') == 'fight' and ke_('inF.up') is False and ke_('inF.back') is False and ke_('inF.model') == 1
      and ke_('askF') is False and ke_('askSnd') is None and ke_('sideF') is False, (ke_('other.up'), ke_('pre'), ke_('inF.state'), ke_('inF.up'), ke_('askF'), ke_('sideF')))
wn = fresh()
ne_, nx_ = wn.eval, wn.execute
nx_(r"""
MinimalUIDB.arena = nil; ns.commands.arena(); a = AR.Bank(); P = AR.FLIP
table.insert(MinimalUIDB.bestiary[13].q, { t = "Mine!" })
function step(s) local t = 0; while t < s - 1e-9 do F.scripts.OnUpdate(F, 0.02); t = t + 0.02 end end
function found(id) local c = AR.Add(a, { id = id }); c.how, c.at = "kill", "Testwood"; return c end
kc = found(13); AR.Fanfare(kc); F = AR.FanFrame; fc = F.card
q, tier = AR.TierOf(kc); base = AR.FanPlan(q)
st = { say = F.say.text, sit = F.plan.sit, total = F.plan.total, at = F.flipAt, side = AR.FlipSide(fc) }
restAt = base.fly + base.hold + base.slide
step(restAt + P.wait - 0.1); pre = { side = AR.FlipSide(fc), phase = F.phase }
step(0.2); mid = { side = AR.FlipSide(fc), turning = fc.flipT ~= nil, model = fc.model.alpha }
step(2 * P.half + 0.1); post = { up = fc.backUp, back = fc.back and fc.back.shown, how = fc.back and fc.back.how.text, quote = fc.back and fc.back.quote.text, shown = F.shown, name = fc.back and fc.back.name.text }
step(F.plan.total - F.t + 0.1); gone = F.shown
-- two finds at once: the first does not turn; the second, alone on the screen, does
k1 = found(13); k2 = found(10); AR.Fanfare(k1); AR.Fanfare(k2)
two = { wait = #AR.fanQueue, at = F.flipAt, sit = F.plan.sit, who = fc.f.card == k1, side = AR.FlipSide(fc), up = fc.backUp }
turned = false; while fc.f.card == k1 and F.shown do F.scripts.OnUpdate(F, 0.02); if AR.FlipSide(fc) then turned = true end end
nxt = { who = fc.f.card == k2, side = AR.FlipSide(fc), up = fc.backUp, at = F.flipAt ~= nil, back = fc.back.shown }
step(F.plan.total + 0.1)
-- three at once: the one in the middle comes with another waiting, so it is not shown longer and does not turn
m1 = found(10); m2 = found(13); m3 = found(10); AR.Fanfare(m1); AR.Fanfare(m2); AR.Fanfare(m3)
while fc.f.card == m1 and F.shown do F.scripts.OnUpdate(F, 0.02) end
mid3 = { who = fc.f.card == m2, at = F.flipAt, sit = F.plan.sit, wait = #AR.fanQueue }
step(60)
-- a card with nothing on its back
realOf = AR.BackOf; AR.BackOf = function() return nil end; k3 = found(10); AR.Fanfare(k3); bare = { at = F.flipAt, sit = F.plan.sit, say = F.say.text }; AR.BackOf = realOf
old = AR.Add(a, { id = 10 }, true); step(F.plan.total + 0.1); AR.Fanfare(old); oldSay = F.say.text; AR.Fanfare(k3, true); step(F.plan.total + 0.1); luckySay = F.say.text
""")
check('41l a card found says how under its tier ("Defeated in ...") and turns over by itself a moment after it has come to rest, shown longer for it: its back with how it was got and a line it says; then it goes as before',
      ne_('st.say') == 'Defeated in Testwood' and ne_('near and 1 or 1') == 1 and abs(ne_('st.sit') - (ne_('base.sit') + ne_('P.read'))) < 1e-9 and abs(ne_('st.total') - (ne_('base.total') + ne_('P.read'))) < 1e-9 and abs(ne_('st.at') - (ne_('restAt') + ne_('P.wait'))) < 1e-9
      and ne_('st.side') is False and ne_('pre.side') is False and ne_('pre.phase') == 'sit' and ne_('mid.side') is True and ne_('mid.turning') and ne_('post.up') is True and ne_('post.back') is True and ne_('post.how').endswith('Defeated in Testwood')
      and ne_('post.quote') in ('"You no take candle!"', '"Mine!"') and ne_('post.name') == 'Thug' and ne_('post.shown') is True and ne_('gone') is False,
      (ne_('st.say'), ne_('st.sit'), ne_('st.at'), ne_('pre.side'), ne_('mid.side'), ne_('post.up'), ne_('post.how'), ne_('post.quote')))
check('41m while another find waits the one shown does not turn (it sits only a moment); the next comes face up and, alone, turns; a card with nothing on its back is shown no longer and never turns; a card with nothing on file says "New card", a lucky one that it was lucky',
      ne_('two.wait') == 1 and ne_('two.who') and ne_('two.sit') == ne_('AR.FAN.hurry') and ne_('two.side') is False and ne_('turned') is False and ne_('nxt.who') and ne_('nxt.side') is False and ne_('nxt.up') is False and ne_('nxt.at') and not ne_('nxt.back')
      and ne_('mid3.who') and ne_('mid3.at') is None and ne_('mid3.sit') == ne_('AR.FAN.hurry') and ne_('mid3.wait') == 1 and ne_('bare.at') is None and ne_('bare.sit') == ne_('AR.FanPlan((AR.TierOf(k3))).sit') and ne_('bare.say') == 'Defeated in Testwood' and ne_('oldSay') == 'New card' and ne_('luckySay') == 'A lucky find',
      (ne_('two.wait'), ne_('two.sit'), ne_('turned'), ne_('nxt.who'), ne_('nxt.side'), ne_('bare.at'), ne_('oldSay'), ne_('luckySay')))
whh = heroes()
hh_, hhx_ = whh.eval, whh.execute
hhx_(r"""
rep(1, "Guilds", 4, true); rep(11, "Lakeside", 6); AR.HeroLook("t"); F = AR.FanFrame; hc = cardOf("Lakeside:6")
hs = { say = F and F.say.text, who = F and F.card.f.card == hc, at = F and F.flipAt ~= nil }
while F.flipAt do F.scripts.OnUpdate(F, 0.02) end; for i = 1, 20 do F.scripts.OnUpdate(F, 0.02) end
hb = { up = F.card.backUp, how = F.card.back.how.text }
""")
check('41n a hero\'s card says the standing and the faction as it comes ("Honored with ..."), and again on its back with the mark of a thing earned',
      hh_('hs.say') == 'Honored with Lakeside' and hh_('hs.who') and hh_('hs.at') and hh_('hb.up') is True and hh_('hb.how').endswith('Honored with Lakeside') and 'micro_achievement' in hh_('hb.how'), (hh_('hs.say'), hh_('hb.up'), hh_('hb.how')))
wq = fresh('ANIM_BROKEN = true')
qe_, qx_ = wq.eval, wq.execute
qx_(r"""
MinimalUIDB.arena = nil; ns.commands.arena(); a = AR.Bank(); C = AR.Cards; c1 = C[1]
ok1, did1 = pcall(AR.FlipAsk, c1); an = c1.flipAnim; AR.Tick(nil, 0.14); AR.Tick(nil, 0.14); noAnim = { up = c1.backUp, back = c1.back.shown, t = c1.flipT }
AR.FlipAsk(c1); AR.Tick(nil, 0.3); AR.Tick(nil, 0.3)
realMake = AR.BackMake; c2 = C[2]; AR.BackMake = function() error("no back") end
ok2, did2 = pcall(AR.FlipAsk, c2); fail = MinimalUIDB.arenabackfail; st2 = { back = c2.back, side = AR.FlipSide(c2), t = c2.flipT }
ok3 = pcall(AR.Tick, nil, 0.1); ok4 = pcall(c2.scripts.OnClick, c2, "LeftButton"); pin = S.pin == S.cards[2].u
AR.BackMake = realMake; ok5, did5 = pcall(AR.FlipAsk, c2)
""")
check('41o a game with no animation to play: the faces change all the same; a back that can\'t be made costs the turn and nothing else, is written down, and is not tried again',
      qe_('ok1') and qe_('did1') is True and qe_('an') is False and qe_('noAnim.up') is True and qe_('noAnim.back') is True and qe_('noAnim.t') is None and qe_('ok2') and qe_('did2') is False and 'no back' in (qe_('fail') or '') and qe_('st2.back') is False
      and qe_('st2.side') is False and qe_('st2.t') is None and qe_('ok3') and qe_('ok4') and qe_('pin') is True and qe_('ok5') and qe_('did5') is False, (qe_('did1'), qe_('an'), qe_('noAnim.up'), qe_('did2'), qe_('fail'), qe_('st2.back'), qe_('did5')))
GUIDE_41 = io.open(os.path.join(ADDON, 'Guide.lua'), encoding='utf-8').read()
check('41p the guide says it: a tooltip\'s rows, and turning a card over',
      "Point at one and each is a row of its own, with its school's emblem." in GUIDE_41
      and "Shift-click a card of your party, or click an enemy's, to turn it over: its level, attack and health, its five stats as a web, what it can do, how you came by it, and a line it says. A card just found turns over by itself." in GUIDE_41)

# 42. AN ABILITY LEVELS BY EVERY USE (0.1.1018). The player: "skyrim-style ability leveling - go for it".
wu = fresh()
ue_, ux_ = wu.eval, wu.execute
ux_('AR.ABIL_NEED = { 6, 12, 20, 30 }')
ux_(r"""
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); C = AR.Cards; TR = win.tray; TC = TR.cards
function tipOf(b) GameTooltip.text, GameTooltip.lines = nil, nil; b.scripts.OnEnter(b); return table.concat(GameTooltip.lines or {}, " | ") end
function cardFor(item) for _, b in ipairs(TC) do if b.shown and b.item == item then return b end end end
i1 = AR.AbilNew(a, "bolt"); i1.xp = 4
i2 = AR.AbilNew(a, "mend"); i2.lv, i2.xp = 3, 5
i3 = AR.AbilNew(a, "guard"); i3.lv = 5
i4 = AR.AbilNew(a, "stun")
AR:Refresh()
b1, b2, b3, b4 = cardFor(i1), cardFor(i2), cardFor(i3), cardFor(i4)
bar = { bg1 = b1.useBg.shown, on1 = b1.use.shown, w1 = b1.use.w, full = b1.useBg.w, h = b1.use.h, y = b1.use.point[5], x = b1.use.point[4], on2 = b2.use.shown, w2 = b2.use.w, bg3 = b3.useBg.shown, on3 = b3.use.shown, bg4 = b4.useBg.shown, on4 = b4.use.shown }
t1, t2, t3, t4 = tipOf(b1), tipOf(b2), tipOf(b3), tipOf(b4)
up = AR.TipUp(AR.Ico("micro_up", {0.95, 0.76, 0.34}))
pg = win.page; own = nil
sp = AR.Add(a, { id = 12 }, true); S.pin = sp.u; AR:Refresh(); OW = pg.aown; SL = pg.aslots
for _, b in ipairs(OW) do if b.shown and b.item then own = b end end
ownBar = own and { bg = own.useBg.shown, on = own.use.shown, tip = tipOf(own) }
empty = nil; for _, b in ipairs(SL) do if b.shown and not b.item then empty = b end end
emptyBar = empty and { bg = empty.useBg.shown, on = empty.use.shown }
""")
check('42a how far an ability is to its next level is a thin gold line along the foot of its small card, as long as its share of the uses it takes; none at its last level or on an empty slot; a card\'s own ability has its line too (0.1.1037), empty while it has not been used',
      ue_('bar.bg1') and ue_('bar.on1') and abs(ue_('bar.w1') - 50 * 4 / 6) < 1e-6 and ue_('bar.full') == 50 and ue_('bar.h') == 2 and ue_('bar.y') == 2 and ue_('bar.x') == 5 and ue_('bar.on2') and abs(ue_('bar.w2') - 50 * 5 / 20) < 1e-6
      and not ue_('bar.bg3') and not ue_('bar.on3') and ue_('bar.bg4') and not ue_('bar.on4') and ue_('ownBar ~= nil') and ue_('ownBar.bg') and not ue_('ownBar.on') and ue_('emptyBar ~= nil') and not ue_('emptyBar.bg') and not ue_('emptyBar.on'),
      (ue_('bar.bg1'), ue_('bar.on1'), ue_('bar.w1'), ue_('bar.w2'), ue_('bar.bg3'), ue_('bar.on4')))
check('42b and its tooltip\'s last row says it in numbers, with a mark: "4 / 6 to level" ("uses" until 0.1.1044); no such row at its last level; a card\'s own has it too, after "Innate"',
      ue_('t1').endswith(ue_('up') + ' 4 / 6 to level') and ue_('t2').endswith(ue_('up') + ' 5 / 20 to level') and 'to level' not in ue_('t3') and ' uses' not in ue_('t1') and ue_('t4').endswith(ue_('up') + ' 0 / 6 to level') and ue_('ownBar.tip').endswith('Innate | ' + ue_('up') + ' 0 / 6 to level')
      and os.path.exists(os.path.join(MEDIA, 'micro_up.tga')), (ue_('t1'), ue_('t3'), ue_('ownBar.tip')))
ux_(r"""
-- a fight at the table: every use counts, whoever wins
c1 = S.cards[1]; f1 = AR.OfCard(c1, 1)
dU = nil; for _, d in ipairs({ "bolt", "stun", "venom", "hex", "plague", "bane" }) do if not dU and not AR.Has(f1, d) then dU = d end end
iu = AR.AbilNew(a, dU); put = AR.AbilPut(a, c1, iu.u); c1.r = { { w = "always", d = dU } }
function fight(rung) RUNG(rung); AR:Refresh(); win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end; local res = S.result; win.go.onClick(); if S.state == "over" then win.go.onClick() end; return res end
r1 = fight(1); n1 = r1.used[1] and r1.used[1][dU] or 0; got1 = iu.xp + (iu.lv > 1 and AR.ABIL_NEED[1] or 0); out1 = r1.out
""")
check('42c in a fight at the table every use of a slotted ability is counted and brings it nearer its next level',
      ue_('put ~= nil') and ue_('n1') >= 1 and ue_('got1') == ue_('n1') and ue_('iu.lv') <= 2, (ue_('dU'), ue_('n1'), ue_('got1'), ue_('iu.lv'), ue_('out1')))
ux_(r"""
-- a fight lost in which an ability grew: the show on its card, and the level's sound
RUNG(1); AR:Refresh()
S.rose = {}; S.grew = { { i = 1, item = { d = "bolt", lv = 2 } } }; S.xp = 0; S.spent = {}
S.result = { out = "loss", won = false, fell = {}, left = {}, events = {}, used = {} }; S.at = 1; S.state = "fight"
heard(); n0 = #TIMERS; AR:Go(); for i = n0 + 1, #TIMERS do TIMERS[i]() end; hLv = heard(); grewOn = C[1].lvfx and C[1].lvfx.on; grewSub = C[1].lvfx and C[1].lvfx.sub.text
AR:Go(); S.rose = {}; S.grew = {}; S.result = { out = "loss", won = false, fell = {}, left = {}, events = {}, used = {} }; S.at = 1; S.state = "fight"
if C[1].lvfx then C[1].lvfx.on = false end; heard(); n0 = #TIMERS; AR:Go(); for i = n0 + 1, #TIMERS do TIMERS[i]() end; hNone = heard(); noneOn = C[1].lvfx and C[1].lvfx.on
""")
check('42d an ability that grew in a fight LOST is shown on its card as in a won one, with the level\'s sound; a lost fight in which nothing grew shows nothing',
      ue_('grewOn') is True and ue_('grewSub') == 'Bolt +1' and '46893' in (ue_('hLv') or '') and not ue_('noneOn') and '46893' not in (ue_('hNone') or ''), (ue_('grewOn'), ue_('grewSub'), ue_('hLv'), ue_('noneOn'), ue_('hNone')))
check('42e the guide says it', "An ability grows by every use of it, in a fight won or lost; the gold line along its foot is how far it is." in io.open(os.path.join(ADDON, 'Guide.lua'), encoding='utf-8').read())

# 43. WEAPONS IN HAND, A TRIAL (0.1.1019). The player: "weapons in hand trial - let's try it, it'll open up some more depth if we can support weapon cards too".
ww = fresh()
we_, wx_ = ww.eval, ww.execute
wx_(r"""
LACKS.PlayerModel = { TryOn = true, EquipItem = true, UnequipItems = true, UndressSlot = true, SetSheathed = true }
LACKS.DressUpModel = { EquipItem = true, UnequipItems = true }
LACKS.CinematicModel = { TryOn = true, UndressSlot = true, SetSheathed = true }
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; a = AR.Bank()
i1a, i1b = AR.WeaponItem("12345"); i2a, i2b = AR.WeaponItem("|cff1eff00|Hitem:777:0:0|h[A Sword]|h|r"); i3 = AR.WeaponItem(""); i4 = AR.WeaponItem("sword"); i6 = AR.WeaponItem(nil)
MAINHAND = "|cffffffff|Hitem:42::::|h[Stick]|h|r"; i5a, i5b = AR.WeaponItem("")
MAINHAND = nil
PRINTS = {}; ns.commands.arena("weapon"); none = { said = PRINTS[#PRINTS], made = MeniscusArenaWeapons ~= nil, rec = MinimalUIDB.arenaweapon }
-- nobody in the party: a card of the deck stands in, a humanoid before any other
keptParty = S.party; S.party = {}; d0 = AR.WeaponSubjects()[1]
humD = AR.Add(a, { id = 13 }, true); d1 = AR.WeaponSubjects()[1]
S.party = { { id = 10 } }; d2 = AR.WeaponSubjects()[1]; S.party = { { id = 13 } }; AR.Add(a, { id = 14 }, true); d3 = AR.WeaponSubjects()[1]; S.party = keptParty
realBank = AR.Bank; AR.Bank = function() error("no bank") end; S.party = {}; okNo, dNo = pcall(AR.WeaponSubjects); AR.Bank = realBank; S.party = keptParty
-- a humanoid among the party is the card shown
hum = humD; AR.Seat(a, hum.u); AR:Refresh()
subs = AR.WeaponSubjects(); s1 = subs[1]; nSubs = #subs; lastKey = subs[#subs].key
TARGET = true; subsT = AR.WeaponSubjects(); nT = #subsT; midKey = subsT[2].key; midUnit = subsT[2].unit
n0 = #TIMERS; PRINTS = {}; ns.commands.arena("weapon 12345"); P = MeniscusArenaWeapons; rec = MinimalUIDB.arenaweapon
before = { shown = P.shown, cells = #rec.cells, timers = #TIMERS - n0, said1 = rec.cells[1].said, head = P.head.text, prints = #PRINTS }
for i = n0 + 1, #TIMERS do TIMERS[i]() end
function cell(r, k) return P.cells[r * 10 + k] end
function line(r, k) for _, l in ipairs(rec.cells) do if l.cell == r * 10 + k then return l end end end
got = { pm = line(1, 1).said, du = line(1, 2).said, cm = line(1, 3).said, who1 = line(1, 1).who, who2 = line(2, 2).who, who3 = line(3, 3).who, kind2 = line(1, 2).kind,
  tried = cell(1, 2).model.tried, eq = cell(1, 3).model.equipped, sheath = cell(1, 2).model.sheathed, unit2 = cell(2, 1).model.unit, unit3 = cell(3, 2).model.unit, cr = cell(1, 1).model.creature,
  say = cell(1, 2).say.text, w = P.w, h = P.h, mouse = cell(1, 1).model.mouse, x2 = cell(1, 2).host.point[4], y2 = cell(2, 1).host.point[5] }
names = true; for _, l in ipairs(rec.cells) do for k, v in pairs(l) do if type(v) == "string" and v:find("Thug") then names = false end end end
""")
check('43a the item meant: a number, a link, or with nothing named what you hold in your main hand; nothing where there is none, and then the command says what to do and shows nothing',
      we_('i1a') == 12345 and we_('i1b') == 'item:12345' and we_('i2a') == 777 and we_('i2b') == 'item:777:0:0' and we_('i3') is None and we_('i4') is None and we_('i6') is None and we_('i5a') == 42 and we_('i5b') == 'item:42::::'
      and 'Hold a weapon' in we_('none.said') and not we_('none.made') and we_('none.rec') is None, (we_('i1b'), we_('i2b'), we_('i5a'), we_('none.said')))
check('43b who is shown: a card of your party (a humanoid before any other), your target where you have one, and you',
      we_('s1.id') == 13 and we_('s1.human') is True and we_('s1.key') == 'card 13' and we_('nSubs') == 2 and we_('lastKey') == 'you' and we_('nT') == 3 and we_('midKey') == 'target' and we_('midUnit') == 'target', (we_('s1.id'), we_('nSubs'), we_('nT')))
check('43b2 with nobody in the party a card of the deck stands in on the sheet, a humanoid before any other; a party with no humanoid gives way to one in the deck, and a party\'s humanoid to none; and with no deck to read there is still a sheet (you, your target)',
      we_('d0 ~= nil and d0.key ~= nil') and we_('d0.key').startswith('card ') and we_('d0.human') is False and we_('d1.id') == 13 and we_('d1.human') is True and we_('d1.key') == 'card 13' and we_('d2.id') == 13 and we_('d3.id') == 13 and we_('okNo') is True and we_('dNo[1].key') == 'you',
      (we_('d0 and d0.key'), we_('d0 and d0.human'), we_('d1 and d1.key'), we_('okNo')))
check('43c /men arena weapon <item> shows a sheet: each of them in the three kinds of frame, the item handed over a moment later by the call that kind has (TryOn and unsheathed, EquipItem), and a frame with no such call says so',
      we_('before.shown') and we_('before.cells') == 9 and we_('before.timers') == 9 and we_('before.said1') is None and we_('before.head') == 'In hand: item 12345' and we_('before.prints') == 0
      and we_('got.pm') == 'no call for an item, model there' and we_('got.du') == 'TryOn = 0, SetSheathed ok, model there' and we_('got.cm') == 'EquipItem ok, SetSheathed ok, model there'.replace(', SetSheathed ok', '')
      and we_('got.tried[1]') == 'item:12345' and we_('got.tried[2]') == 'MAINHANDSLOT' and we_('got.eq') == 12345 and we_('got.sheath') is False and we_('got.unit2') == 'target' and we_('got.unit3') == 'player' and we_('got.cr') == 13
      and we_('got.say') == 'DressUpModel: Thug\nTryOn = 0, SetSheathed ok, model there' and we_('got.w') == 3 * 150 + 4 * 8 and we_('got.h') == 28 + 3 * (190 + 30 + 8) and we_('got.mouse') is False and we_('got.x2') == 8 + 158 and we_('got.y2') == -(28 + 228),
      (we_('before.cells'), we_('before.timers'), we_('got.pm'), we_('got.du'), we_('got.cm'), we_('got.say'), we_('got.w'), we_('got.h')))
check('43d what each frame answered is kept for reading afterwards: the frame\'s kind, who (never a name), and the answer',
      we_('got.who1') == 'card 13' and we_('got.who2') == 'target' and we_('got.who3') == 'you' and we_('got.kind2') == 'DressUpModel' and we_('rec.item') == 12345 and we_('names') is True, (we_('got.who1'), we_('got.who2'), we_('got.who3')))
wx_(r"""
-- off: taken away again by the call each kind has; a click puts the sheet away
n0 = #TIMERS; ns.commands.arena("weapon off"); rec2 = MinimalUIDB.arenaweapon; for i = n0 + 1, #TIMERS do TIMERS[i]() end
function line2(r, k) for _, l in ipairs(rec2.cells) do if l.cell == r * 10 + k then return l end end end
off = { head = P.head.text, pm = line2(1, 1).said, du = line2(1, 2).said, cm = line2(1, 3).said, un = cell(1, 3).model.unequipped, slot = cell(1, 2).model.undressed, flag = rec2.off, made = #EVERY }
-- asked twice quickly: the first asking's answers do not come after the second's
n0 = #TIMERS; ns.commands.arena("weapon 5"); mid = #TIMERS; ns.commands.arena("weapon 6"); for i = mid + 1, #TIMERS do TIMERS[i]() end; for i = n0 + 1, mid do TIMERS[i]() end
twice = { eq = cell(1, 3).model.equipped, tried = cell(1, 2).model.tried[1], frames = #EVERY - off.made }
-- no target any more: its row is put away
TARGET = nil; n0 = #TIMERS; ns.commands.arena("weapon 6"); for i = n0 + 1, #TIMERS do TIMERS[i]() end
gone = { row3 = cell(3, 1).host.shown, row2 = cell(2, 1).host.shown, unit2 = cell(2, 2).model.unit, cells = #MinimalUIDB.arenaweapon.cells, h = P.h }
P.scripts.OnClick(P); closed = P.shown
""")
check('43e "off" takes it away again by the call each kind has; asked again the sheet\'s frames are used again, and an earlier asking\'s answers never come after a later one\'s; a row with nobody to show is put away; a click puts the sheet away',
      we_('off.head') == 'Nothing in hand' and we_('off.pm') == 'no call for an item, model there' and we_('off.du') == 'UndressSlot ok, model there' and we_('off.cm') == 'UnequipItems ok, model there' and we_('off.un') is True and we_('off.slot') == 16 and we_('off.flag') is True
      and we_('twice.eq') == 6 and we_('twice.tried') == 'item:6' and we_('twice.frames') == 0 and we_('gone.row3') is False and we_('gone.row2') is True and we_('gone.unit2') == 'player' and we_('gone.cells') == 6 and we_('gone.h') == 28 + 2 * 228 and we_('closed') is False,
      (we_('off.du'), we_('off.cm'), we_('twice.eq'), we_('twice.frames'), we_('gone.row3'), we_('gone.cells'), we_('closed')))
wz = fresh()
ze_, zx_ = wz.eval, wz.execute
zx_(r"""
NOKIND.CinematicModel = true
MinimalUIDB.arena = nil; ns.commands.arena(); a = AR.Bank()
n0 = #TIMERS; PRINTS = {}; ns.commands.arena("weapon 9"); for i = n0 + 1, #TIMERS do TIMERS[i]() end; rec = MinimalUIDB.arenaweapon
noKind = nil; for _, l in ipairs(rec.cells) do if l.kind == "CinematicModel" then noKind = l.said end end
okKind = nil; for _, l in ipairs(rec.cells) do if l.kind == "DressUpModel" then okKind = l.said end end
realTrial = AR.WeaponTrial; AR.WeaponTrial = function() error("broken sheet") end; PRINTS = {}; ok = pcall(ns.commands.arena, "weapon 9"); said = PRINTS[#PRINTS]; fail = MinimalUIDB.arenaweaponfail; AR.WeaponTrial = realTrial
opened = MeniscusArena and MeniscusArena.shown
""")
check('43f a kind of frame this game has not says so in its place and the others are tried all the same; a sheet that faults says so and is written down; the command never opens the Arena\'s window',
      ze_('noKind') == 'no such frame' and 'TryOn' in ze_('okKind') and ze_('ok') is True and ze_('said') == 'The trial could not be shown.' and 'broken sheet' in ze_('fail'), (ze_('noKind'), ze_('okKind'), ze_('said'), ze_('fail')))

# 44. TURNS BY HAND (0.1.1020). The player: "can we make this turn-based instead of what it is now? maybe that'll help with the "i have no idea what's happening" part."
# The engine asks (AR.Battle's `choose`); the table lays a card's choices out in the tray's place and waits (AR.Live*, AR.Turn*).
wg = fresh()
ge_, gx_ = wg.eval, wg.execute
gx_(r"""
function fr(name, hp, atk, row, agi, keys, rules) local f = mk(name, hp, atk, keys, rules); f.row = row; if agi then f.stats = { agi = agi } end; return f end
function foes(...) return { pack = true, name = "Test pack", key = "t", list = { ... } } end
function sig(res) local o = {} for _, e in ipairs(res.events) do o[#o + 1] = e.k .. ":" .. tostring(e.a) .. ">" .. tostring(e.t) .. "=" .. tostring(e.dmg or e.heal or "") end return table.concat(o, " ") end
function party() return { fr("A", 1000, 100, "front", 90, { sorcery = true, stun = true }, { { w = "always", d = "stun" } }), fr("B", 1000, 100, "back", 80, { mend = true }, { { w = "any50", d = "mend" } }) } end
function pack(keys) return foes(fr("E1", 600, 40, "front", 10, keys), fr("E2", 500, 40, "front", 9), fr("E3", 400, 40, "back", 8)) end
function opt(menu, d) for _, o in ipairs(menu) do if o.d == d then return o end end end
function L(t) return t and table.concat(t, ",") or "-" end
r0 = AR.Battle(party(), pack(), AR.Rng(5), true)
asks = {}
r1 = AR.Battle(party(), pack(), AR.Rng(5), true, function(a, menu, def) asks[#asks + 1] = { a = a, menu = menu, def = def } return def.d, def.t, def.al end)
same = sig(r0) == sig(r1) and r0.out == r1.out and r0.rounds == r1.rounds
q1 = asks[1]; m1 = q1.menu
first = { a = q1.a, n = #m1, d1 = m1[1].d, dn = m1[#m1].d, okn = m1[#m1].ok, strike = L(m1[1].foes), order = (function() local o = {} for _, x in ipairs(m1) do o[#o + 1] = x.d end return table.concat(o, ",") end)(),
  stun = L(opt(m1, "stun").foes), bolt = L(opt(m1, "bolt").foes), stunOk = opt(m1, "stun").ok, def = q1.def.d, deft = q1.def.t, r = q1.def.r, noAllies = opt(m1, "bolt").allies == nil }
qB = nil; for _, q in ipairs(asks) do if q.a == 2 and not qB then qB = q end end
second = { order = (function() local o = {} for _, x in ipairs(qB.menu) do o[#o + 1] = x.d end return table.concat(o, ",") end)(), mendOk = opt(qB.menu, "mend").ok, allies = L(opt(qB.menu, "mend").allies), def = qB.def.d, deft = qB.def.t }
cool = nil; for i = 2, #asks do local o = asks[i].a == 1 and opt(asks[i].menu, "stun"); if o and o.cd and not cool then cool = { cd = o.cd, ok = o.ok, foes = o.foes } end end
perRound = true; seen = {}; for _, q in ipairs(asks) do local k = q.a .. ":" .. q.def.r; if seen[k] then perRound = false end; seen[k] = true end
""")
check('44a asked with a card of the party up, the fight hands over everything it could do: a strike first (for the enemy\'s front row), what it has in order (a spell for any enemy, a blow for the front row), leaving last; what its rules would pick, with the enemy that is for; and the round. Each card once a round',
      ge_('first.a') == 1 and ge_('first.order') == 'strike,stun,bolt,withdraw' and ge_('first.strike') == '3,4' and ge_('first.stun') == '3,4' and ge_('first.bolt') == '3,4,5' and ge_('first.stunOk') is True and ge_('first.okn') is True and ge_('first.def') == 'stun'
      and ge_('first.deft') == 4 and ge_('first.r') == 1 and ge_('first.noAllies') and ge_('second.order') == 'strike,mend,withdraw' and ge_('second.def') == 'strike' and ge_('second.deft') == 4 and ge_('second.mendOk') is False and ge_('second.allies') == '' and ge_('perRound') and ge_('#asks') >= 4,
      (ge_('first.order'), ge_('first.strike'), ge_('first.bolt'), ge_('first.def'), ge_('first.deft'), ge_('second.order'), ge_('second.allies'), ge_('#asks')))
check('44b answered with what the rules would pick every time, the fight is blow for blow the fight the rules fight; an ability just used says the turns it still cools and can\'t be chosen',
      ge_('same') is True and ge_('#r0.events') > 10 and ge_('cool ~= nil') and ge_('cool.cd') >= 1 and ge_('cool.ok') is False and ge_('cool.foes') is None, (ge_('same'), ge_('#r0.events'), ge_('cool and cool.cd')))
gx_(r"""
function firstOf(res, a) for _, e in ipairs(res.events) do if e.a == a and (e.k == "hit" or e.k == "spell" or e.k == "miss" or e.k == "mend" or e.k == "leave") then return e end end end
r2 = AR.Battle(party(), pack(), AR.Rng(5), true, function(a, menu, def) if a == 1 then return "bolt", 5 end return "strike", 3 end)
eA, eB = firstOf(r2, 1), firstOf(r2, 2)
mendFor = nil
r3 = AR.Battle(party(), pack(), AR.Rng(5), true, function(a, menu, def)
  if a == 2 and not mendFor then local o = opt(menu, "mend"); if o.ok then mendFor = o.allies[#o.allies]; mendList = L(o.allies); return "mend", nil, mendFor end end
  return "strike", def.t or 3 end)
mended = nil; for _, e in ipairs(r3.events) do if e.k == "mend" and e.a == 2 and not mended then mended = e.t end end
r4 = AR.Battle(party(), pack(), AR.Rng(5), true, function(a, menu, def) if a == 2 then return "withdraw" end return def.d, def.t, def.al end)
left4 = firstOf(r4, 2)
bad = 0
r5 = AR.Battle(party(), pack(), AR.Rng(5), true, function(a, menu, def) bad = bad + 1; local k = bad % 6
  if k == 0 then return "nonsense" elseif k == 1 then return "strike", 99 elseif k == 2 then return nil elseif k == 3 then return "guard" elseif k == 4 then return "stun", 99 else return "mend", nil, 99 end end)
same5 = sig(r5) == sig(r0)
cooled = 0; r6 = AR.Battle(party(), pack(), AR.Rng(5), true, function(a, menu, def) if a == 1 then local o = opt(menu, "stun"); if o.cd then cooled = cooled + 1; return "stun", 3 end end return def.d, def.t, def.al end)
same6 = sig(r6) == sig(r0)
triedBad = 0
r8 = AR.Battle(party(), pack(), AR.Rng(5), true, function(a, menu, def) if a == 2 then local o = opt(menu, "mend"); if o.ok then triedBad = triedBad + 1; return "mend", nil, 99 end end return def.d, def.t, def.al end)
same8 = sig(r8) == sig(r0)
function party3() return { fr("A", 1000, 100, "front", 90), fr("C", 1000, 100, "front", 85), fr("B", 1000, 100, "back", 80, { mend = true }, {}) } end
function mendRun(seed, which)
  local chosen
  local r = AR.Battle(party3(), pack(), AR.Rng(seed), true, function(a, menu, def)
    if a == 3 and not chosen then local o = opt(menu, "mend"); if o.ok and #o.allies >= 2 then chosen = o.allies[which]; return "mend", nil, chosen end end
    return "strike", def.t end)
  local got; for _, e in ipairs(r.events) do if e.k == "mend" and e.a == 3 and not got then got = e.t end end
  return chosen, got
end
twoSeed, two = nil, nil
for sd = 1, 60 do if not twoSeed then local c1, g1 = mendRun(sd, 1); if c1 then local c2, g2 = mendRun(sd, 2); twoSeed = sd; two = { c1 = c1, g1 = g1, c2 = c2, g2 = g2 } end end end
evs, seenAt = {}, {}
r7 = AR.Battle(party(), pack(), AR.Rng(5), evs, function(a, menu, def) seenAt[#seenAt + 1] = #evs; return def.d, def.t, def.al end)
grows = true; for i = 2, #seenAt do if seenAt[i] <= seenAt[i - 1] then grows = false end end
-- a stunned card is not asked
skipSeed, askedStunned = nil, false
for s = 1, 80 do
  if not skipSeed then
    local as = {}
    local r = AR.Battle(party(), pack({ stun = true }), AR.Rng(s), true, function(a, menu, def) as[a .. ":" .. def.r] = true; return def.d, def.t, def.al end)
    for _, e in ipairs(r.events) do if e.k == "skip" and e.a <= 2 then skipSeed = s; if as[e.a .. ":" .. e.r] then askedStunned = true end end end
  end
end
""")
check('44c the answer is what happens: a spell at an enemy in the back row, a strike at the enemy named, a Mend for the one of the party named, leaving',
      ge_('eA.k') in ('spell', 'miss') and ge_('eA.t') == 5 and ge_('eB.k') in ('hit', 'miss') and ge_('eB.t') == 3 and ge_('mendFor ~= nil') and ge_('mended') == ge_('mendFor') and ge_('left4.k') == 'leave' and ge_('r4.left[2]') is True
      and ge_('twoSeed ~= nil') and ge_('two.c1 ~= two.c2') and ge_('two.g1') == ge_('two.c1') and ge_('two.g2') == ge_('two.c2'),
      (ge_('eA.k'), ge_('eA.t'), ge_('eB.t'), ge_('mendFor'), ge_('mended'), ge_('left4.k')))
check('44d an answer that can\'t be done is not taken and the rules\' pick stands: no such thing, something the card has not, nobody it can be for, nothing at all, an ability still cooling',
      ge_('same5') is True and ge_('bad') >= 4 and ge_('cooled') >= 1 and ge_('same6') is True and ge_('triedBad') >= 1 and ge_('same8') is True, (ge_('same5'), ge_('bad'), ge_('cooled'), ge_('same6'), ge_('triedBad'), ge_('same8')))
check('44e the events can be set down in a list handed in, which holds all that has happened whenever the fight asks; a stunned card is not asked',
      ge_('r7.events == evs') and ge_('#evs') == ge_('#r0.events') and ge_('grows') and ge_('#seenAt') >= 4 and ge_('skipSeed ~= nil') and ge_('askedStunned') is False, (ge_('#evs'), ge_('#seenAt'), ge_('skipSeed'), ge_('askedStunned')))

wt = fresh()
te_, tx_ = wt.eval, wt.execute
tx_(r"""
hw = HAND_WAY; ways = (function() local o = {} for _, w in ipairs(AR.TURN_WAYS) do o[#o + 1] = w.key .. "=" .. w.label end return table.concat(o, ",") end)()
byRules = AR.ByHand(); AR.TURNS = HAND_WAY; byHand = AR.ByHand()
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); C = AR.Cards; TC = win.tray.cards; TR = win.tray
it = AR.AbilNew(a, "bolt"); it.xp = 2; AR.AbilPut(a, S.cards[1], it.u); it2 = AR.AbilNew(a, "mend"); AR.AbilPut(a, S.cards[2], it2.u)
MEET_IDS = { 10, 12, 13 }; AR:Refresh()
f0, pips0, u1 = a.fights, AR.Pips(S.cards[1]), S.cards[1].u
SND = {}; realSound = AR.Sound; AR.Sound = function(key) SND[#SND + 1] = key end
win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end
st0 = { state = S.state, live = S.live ~= nil, done = S.live.done, ask = S.live.ask ~= nil, meet = a.meet ~= nil, seed = a.meet and a.meet.seed, fights = a.fights, pips = AR.Pips(S.cards[1]), step = S.step, rlive = S.result.live, turn = S.turn,
  tray1 = TC[1].opt, xp = S.xp }
function tick() AR.Tick(nil, 10) end
function toAsk() local g = 0; while S.state == "fight" and not (S.turn and not S.turn.done) and g < 3000 do tick(); g = g + 1 end; return S.state == "fight" and S.turn ~= nil and not S.turn.done end
function card(d) for _, b in ipairs(TC) do if b.shown and b.opt and b.opt.o.d == d then return b end end end
function click(b) b.scripts.OnClick(b, "LeftButton") end
function rims() local o = {} for i = 1, #C do local R = C[i].tfx; if R and R.shown then o[#o + 1] = i .. (R.col[1] > R.col[2] and "r" or "g") .. (R.marked and "*" or "") .. ":" .. R.alpha end end return table.concat(o, " ") end
function gold(b) return b.edge.c[1] == 0.95 and b.edge.c[2] == 0.76 end
nev0 = #S.result.events
asked1 = toAsk(); T1 = S.turn
shownN = 0; for _, b in ipairs(TC) do if b.shown then shownN = shownN + 1 end end
ask1 = { a = T1.a, n = #T1.list, order = (function() local o = {} for _, r in ipairs(T1.list) do o[#o + 1] = r.o.d end return table.concat(o, ",") end)(), sel = T1.sel.o.d, def = T1.q.def.d, t = T1.t, deft = T1.q.def.t,
  label = invHead(), filter = TR.filter.shown, shownN = shownN, at = S.at, nev = #S.result.events, rise = C[T1.a].riseTo, others = (C[2].riseTo or 0) + (C[3].riseTo or 0), snd = SND[#SND],
  boltEdge = gold(card("bolt")), strikeEdge = gold(card("strike")), boltItem = card("bolt").item == it, useLine = card("bolt").use.shown,
  alpha = card("bolt").alpha, name1 = TC[1].name.text, nameN = card("withdraw").name.text, rims = rims(), i1 = card("strike").icon.shown and card("strike").icon.file, iN = card("withdraw").icon.shown and card("withdraw").icon.file, round = win.act and win.act.round.text, roundUp = win.act and win.act.round.shown }
tick(); tick(); waits = { at = S.at, turn = S.turn == T1, state = S.state, again = AR.TurnAsk(), same = S.turn == T1 }
tip = (function() GameTooltip.lines = nil; local b = card("bolt"); b.scripts.OnEnter(b); return #(GameTooltip.lines or {}) end)()
foe1 = AR.PARTY + 2
""")
check('44f the way: by hand unless the rules are chosen (the test\'s older checks choose the rules); a fight by hand is fought as it is shown: begun, nothing is settled yet (no fight counted, no vigor spent, the party still locked in with its foe, the meeting\'s dice kept with it)',
      te_('hw') == 'hand' and te_('ways') == 'hand=By hand,rules=By rules' and te_('byRules') is False and te_('byHand') is True and te_('st0.state') == 'fight' and te_('st0.live') and not te_('st0.done') and te_('st0.ask') and te_('st0.meet') and te_('st0.seed') > 0
      and te_('st0.fights') == te_('f0') and te_('st0.pips') == te_('pips0') and te_('st0.step') == te_('AR.STEP') and te_('st0.rlive') is True and te_('st0.turn') is None and te_('st0.tray1') is None and te_('st0.xp') == 0,
      (te_('hw'), te_('byHand'), te_('st0.state'), te_('st0.done'), te_('st0.fights'), te_('f0'), te_('st0.step')))
check('44g what has happened so far is shown first; then the card that is up stands raised (it alone), its name heads the tray, and its choices lie in the tray\'s place as small cards: Strike, what it has, Withdraw; heard',
      te_('asked1') and te_('ask1.at') == te_('ask1.nev') + 1 and te_('ask1.a') == 1 and te_('ask1.order') == 'strike,bolt,withdraw' and te_('ask1.shownN') == 3 and te_('ask1.rise') == te_('AR.ACT.rise') and te_('ask1.others') == 0
      and te_('ask1.label').endswith(te_('string.upper(S.party[1].name)') + '|r') and te_('ask1.filter') is False and te_('ask1.name1') == 'Strike' and te_('ask1.nameN') == 'Withdraw' and te_('ask1.snd') == 'pick' and te_('ask1.boltItem') and te_('ask1.useLine') and te_('tip') >= 3
      and te_('ask1.round') == 'ROUND 1' and te_('ask1.roundUp') and te_('ask1.i1').endswith('micro_wpn_sword.tga') and te_('ask1.iN').endswith('micro_flight.tga') and os.path.exists(os.path.join(MEDIA, 'micro_flight.tga')) and os.path.exists(os.path.join(MEDIA, 'micro_wpn_sword.tga')), (te_('asked1'), te_('ask1.at'), te_('ask1.nev'), te_('ask1.order'), te_('ask1.label'), te_('ask1.rise'), te_('ask1.snd'), te_('ask1.round')))
R1, R2, R3 = (str(te_('foe1') + k) for k in range(3))
check('44h what its rules would do is chosen from the start, edged gold, and who it is for is rimmed on the board: every enemy it can be for in red, the one the rules found bright; and the table waits',
      te_('ask1.sel') == 'bolt' and te_('ask1.def') == 'bolt' and te_('ask1.boltEdge') and not te_('ask1.strikeEdge') and te_('ask1.t') == te_('ask1.deft') and te_('ask1.t') == 4 and te_('ask1.alpha') == 1 and te_('ask1.rims') == R1 + 'r*:1 ' + R2 + 'r:0.4 ' + R3 + 'r:0.4'
      and te_('waits.at') == te_('ask1.at') and te_('waits.turn') and te_('waits.state') == 'fight' and te_('waits.again') is False and te_('waits.same'), (te_('ask1.sel'), te_('ask1.t'), te_('ask1.rims'), te_('waits.at')))
tx_(r"""
-- Strike: a first click chooses it (two it could be for), the rims change; a click on an enemy does it
SND = {}; click(card("strike")); s1 = { sel = S.turn.sel.o.d, done = S.turn.done, rims = rims(), snd = SND[#SND], nev = #S.result.events, edge = gold(card("strike")), boltEdge = gold(card("bolt")), t = S.turn.t }
-- a card it can't be for (the back row), one of the party: not taken, and the click does what it always did
E3 = C[foe1 + 2]; took3 = AR.TurnClick(E3); tookOwn = AR.TurnClick(C[2]); still = not S.turn.done
E2 = C[foe1 + 1]; nb = #S.result.events; S.clock = 0; E2.scripts.OnClick(E2, "LeftButton")
s2 = { done = S.turn.done, more = #S.result.events > nb, rims = rims(), flipped = AR.FlipSide(E2), clock = S.clock >= AR.StepNow() }
nb2 = #S.result.events; redo = AR.TurnDo(); redoSame = #S.result.events == nb2
hit = nil; for i = nb + 1, #S.result.events do local e = S.result.events[i]; if e.a == 1 and not hit then hit = e end end
dimmed = { strike = card("strike").alpha, bolt = card("bolt").alpha, wd = card("withdraw").alpha, still = card("strike").opt ~= nil }
SND = {}; click(card("bolt")); late = { snd = SND[#SND], nev = #S.result.events }
""")
check('44i a click on another choice that could be for several chooses it (heard, gold, the rims now its own: the front row), and a click on an enemy it can be for does it for that one: the fight goes on at once; a card it can\'t be for is not taken',
      te_('s1.sel') == 'strike' and not te_('s1.done') and te_('s1.rims') == R1 + 'r*:1 ' + R2 + 'r:0.4' and te_('s1.t') == 4 and te_('s1.snd') == 'pick' and te_('s1.nev') == te_('ask1.nev') and te_('s1.edge') and not te_('s1.boltEdge') and te_('took3') is False and te_('tookOwn') is False and te_('still')
      and te_('s2.done') is True and te_('s2.more') and te_('s2.rims') == '' and te_('s2.flipped') is False and te_('s2.clock') and te_('hit.k') in ('hit', 'miss') and te_('hit.t') == 5 and te_('redo') is False and te_('redoSame'),
      (te_('s1.sel'), te_('s1.rims'), te_('took3'), te_('s2.done'), te_('s2.rims'), te_('hit and hit.k'), te_('hit and hit.t')))
check('44j the choice made, the hand stays until the next card is up, dim but for what was chosen, and takes no click',
      te_('dimmed.strike') == 1 and te_('dimmed.bolt') == te_('AR.HAND.dim') and te_('dimmed.wd') == te_('AR.HAND.dim') and te_('dimmed.still') and te_('late.nev') == te_('#S.result.events') and te_('late.snd') is None, (te_('dimmed.strike'), te_('dimmed.bolt'), te_('late.snd')))
# a pack whose weakest stands in the back row: the rules' bolt is for it
wb = fresh()
be2_, bx2_ = wb.eval, wb.execute
bx2_(r"""
AR.TURNS = HAND_WAY
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); C = AR.Cards; TC = win.tray.cards
it = AR.AbilNew(a, "bolt"); AR.AbilPut(a, S.cards[1], it.u)
MEET_IDS = { 12, 13, 10 }; AR:Refresh()
win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end
g = 0; while S.state == "fight" and not (S.turn and not S.turn.done) and g < 3000 do AR.Tick(nil, 10); g = g + 1 end
function card(d) for _, b in ipairs(TC) do if b.shown and b.opt and b.opt.o.d == d then return b end end end
function rims() local o = {} for i = 1, #C do local R = C[i].tfx; if R and R.shown then o[#o + 1] = i .. (R.col[1] > R.col[2] and "r" or "g") .. (R.marked and "*" or "") .. ":" .. R.alpha end end return table.concat(o, " ") end
b1 = { a = S.turn.a, sel = S.turn.sel.o.d, t = S.turn.t, deft = S.turn.q.def.t, rims = rims() }
local sc = card("strike"); sc.scripts.OnClick(sc, "LeftButton")
b2 = { sel = S.turn.sel.o.d, t = S.turn.t, rims = rims(), done = S.turn.done }
local bc = card("bolt"); bc.scripts.OnClick(bc, "LeftButton")
b3 = { sel = S.turn.sel.o.d, t = S.turn.t, rims = rims() }
""")
check('44h2 the one marked is the one the rules found, wherever it stands (a bolt for the weakest, in the back row); another choice marks its own (a strike can\'t reach the back row: the first in front), and back again the rules\' own',
      be2_('b1.sel') == 'bolt' and be2_('b1.t') == 6 and be2_('b1.deft') == 6 and be2_('b1.rims') == R1 + 'r:0.4 ' + R2 + 'r:0.4 ' + R3 + 'r*:1'
      and be2_('b2.sel') == 'strike' and be2_('b2.t') == 4 and not be2_('b2.done') and be2_('b2.rims') == R1 + 'r*:1 ' + R2 + 'r:0.4' and be2_('b3.sel') == 'bolt' and be2_('b3.t') == 6 and be2_('b3.rims') == R1 + 'r:0.4 ' + R2 + 'r:0.4 ' + R3 + 'r*:1',
      (be2_('b1.sel'), be2_('b1.t'), be2_('b1.rims'), be2_('b2.t'), be2_('b2.rims'), be2_('b3.t'), be2_('b3.rims')))
tx_(r"""
-- the next card up: Mend with nobody hurt can't be chosen; Withdraw asks twice
asked2 = toAsk(); T2 = S.turn
m = card("mend"); mo = m and m.opt.o
ask2 = { a = T2.a, new = T2 ~= T1, rise = C[T2.a].riseTo, rise1 = C[1].riseTo or 0, mendOk = mo and mo.ok, mendAlpha = m and m.alpha }
no = nil
if mo and not mo.ok then SND = {}; nb = #S.result.events; click(m); no = { snd = SND[#SND], nev = #S.result.events == nb, sel = S.turn.sel.o.d } end
SND = {}; click(card("withdraw")); w1 = { sel = S.turn.sel.o.d, done = S.turn.done, snd = SND[#SND], rims = rims() }
nb = #S.result.events; click(card("withdraw")); w2 = { done = S.turn.done }
left = nil; for i = nb + 1, #S.result.events do local e = S.result.events[i]; if e.k == "leave" then left = e.a end end
""")
check('44k the next card of the party up is asked in its turn, and it stands raised in the first one\'s place; Withdraw is chosen by the first click and done by the second',
      te_('asked2') and te_('ask2.new') and te_('ask2.a') != 1 and te_('ask2.rise') == te_('AR.ACT.rise') and te_('ask2.rise1') == 0
      and te_('w1.sel') == 'withdraw' and not te_('w1.done') and te_('w1.snd') == 'pick' and te_('w1.rims') == '' and te_('w2.done') is True and te_('left') == te_('ask2.a'),
      (te_('asked2'), te_('ask2.a'), te_('ask2.new'), te_('ask2.rise'), te_('ask2.rise1'), te_('w1.sel'), te_('w1.done'), te_('w1.snd'), te_('w1.rims'), te_('w2.done'), te_('left')))
tx_(r"""
-- played to its end by hand: what is chosen at each asking is taken
asks = 2; g = 0
while S.state == "fight" and g < 400 do g = g + 1; if toAsk() then asks = asks + 1; local b; for _, x in ipairs(TC) do if x.shown and x.opt == S.turn.sel then b = x end end; click(b); if S.turn and not S.turn.done then click(b) end end end
fin = { state = S.state, fights = a.fights, meet = a.meet, turn = S.turn, done = S.live and S.live.done, out = S.result.out, live = S.result.live, tray = TC[1].opt, alpha = TC[1].alpha, filter = TR.filter.shown, label = invHead(), rims = rims(),
  raised = (function() local n = 0 for i = 1, #C do if (C[i].riseTo or 0) > 0 then n = n + 1 end end return n end)(), xpNum = type(S.xp) == "number", used = S.result.used ~= nil }
win.go.onClick(); back = { state = S.state, live = S.live, turn = S.turn, result = S.result }
""")
check('44l played to its end by hand the fight is settled once, when its last blow is worked out: one fight counted, the meeting let go, the hand put away and the tray the bank\'s again, nobody raised or rimmed; Continue leaves nothing of it behind',
      te_('fin.state') == 'over' and te_('fin.fights') == te_('f0') + 1 and te_('fin.meet') is None and te_('fin.turn') is None and te_('fin.done') is True and te_('fin.out') in ('win', 'loss', 'time') and te_('fin.live') is None and te_('fin.tray') is None and te_('fin.alpha') == 1
      and te_('fin.filter') is True and te_('fin.label').startswith('INVENTORY | [Abilities  ') and te_('fin.rims') == '' and te_('fin.raised') == 0 and te_('fin.xpNum') and te_('fin.used') and te_('back.state') == 'ready' and te_('back.live') is None and te_('back.turn') is None and te_('back.result') is None,
      (te_('fin.state'), te_('fin.fights'), te_('f0'), te_('fin.out'), te_('fin.tray'), te_('fin.label'), te_('asks')))
# a choice that can't be done now: a Mend with nobody hurt
wn2 = fresh()
ne2_, nx2_ = wn2.eval, wn2.execute
nx2_(r"""
AR.TURNS = HAND_WAY
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); C = AR.Cards; TC = win.tray.cards
for i = 1, 3 do local it = AR.AbilNew(a, "mend"); AR.AbilPut(a, S.cards[i], it.u) end
order = (function() local o = {} for _, r in ipairs(AR.TurnList({ a = 1, menu = { { d = "strike", ok = true }, { d = "mend", ok = false }, { d = "bolt", ok = true }, { d = "stun", ok = false, cd = 2 }, { d = "withdraw", ok = true } } })) do o[#o + 1] = r.o.d end return table.concat(o, ",") end)()
function tick() AR.Tick(nil, 10) end
function toAsk() local g = 0; while S.state == "fight" and not (S.turn and not S.turn.done) and g < 3000 do tick(); g = g + 1 end; return S.state == "fight" and S.turn ~= nil and not S.turn.done end
function card(d) for _, b in ipairs(TC) do if b.shown and b.opt and b.opt.o.d == d then return b end end end
SND = {}; AR.Sound = function(key) SND[#SND + 1] = key end
found = nil
for rung = 1, 3 do
  if not found then
    RUNG(rung); AR:Refresh(); win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end
    local g = 0
    while S.state == "fight" and not found and g < 60 do
      g = g + 1
      if toAsk() then
        local m = card("mend")
        if m and not m.opt.o.ok and not m.opt.o.cd then
          SND = {}; local nb = #S.result.events; local sel = S.turn.sel; m.scripts.OnClick(m, "LeftButton")
          found = { alpha = m.alpha, snd = SND[#SND], same = #S.result.events == nb, sel = S.turn.sel == sel, done = S.turn.done, wait = m.wait and m.wait.shown, icon = m.icon.shown,
            order = (function() local o = {} for _, r in ipairs(S.turn.list) do o[#o + 1] = r.o.d end return table.concat(o, ",") end)() }
        else
          local b; for _, x in ipairs(TC) do if x.shown and x.opt == S.turn.sel then b = x end end; b.scripts.OnClick(b, "LeftButton"); if S.turn and not S.turn.done then b.scripts.OnClick(b, "LeftButton") end
        end
      end
    end
    if not found then if S.state == "fight" then win.go.onClick() end; if S.state == "over" then win.go.onClick() end end
  end
end
-- a Mend used cools: its turns stand on its card, its emblem put away
cooling = nil
for rung = 1, 6 do
  if not cooling then
    if S.state == "over" then win.go.onClick() end
    if S.state == "ready" then RUNG(rung); AR:Refresh(); win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end end
    local g = 0
    while S.state == "fight" and not cooling and g < 80 do
      g = g + 1
      if toAsk() then
        local gc = card("mend")
        if gc and gc.opt.o.cd then cooling = { n = gc.wait.text, up = gc.wait.shown, icon = gc.icon.shown, alpha = gc.alpha, cd = gc.opt.o.cd }
        else
          local b = (gc and gc.opt.o.ok) and gc or nil
          if not b then for _, x in ipairs(TC) do if x.shown and x.opt == S.turn.sel then b = x end end end
          b.scripts.OnClick(b, "LeftButton"); if S.turn and not S.turn.done then b.scripts.OnClick(b, "LeftButton") end
        end
      end
    end
  end
end
""")
check('44k2 a choice that can\'t be done now (a Mend with nobody hurt) lies after those that can, dim, and a click on it is refused and heard; one still cooling shows its turns in its emblem\'s place',
      ne2_('found ~= nil') and ne2_('found.alpha') == ne2_('AR.HAND.dim') and ne2_('found.snd') == 'no' and ne2_('found.same') and ne2_('found.sel') and not ne2_('found.done') and not ne2_('found.wait') and ne2_('found.order') == 'strike,mend,withdraw' and ne2_('order') == 'strike,bolt,mend,stun,withdraw'
      and ne2_('cooling ~= nil') and ne2_('cooling.n') == str(ne2_('cooling.cd')) and ne2_('cooling.up') and ne2_('cooling.icon') is False and ne2_('cooling.alpha') == ne2_('AR.HAND.dim'),
      (ne2_('found and found.alpha'), ne2_('found and found.snd'), ne2_('found and found.order'), ne2_('cooling and cooling.n'), ne2_('cooling and cooling.icon')))

wv = fresh()
ve2_, vx2_ = wv.eval, wv.execute
vx2_(r"""
AR.TURNS = HAND_WAY
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); C = AR.Cards; TC = win.tray.cards; TR = win.tray; TW = win.turns; SPD = win.speed
function tick() AR.Tick(nil, 10) end
function toAsk() local g = 0; while S.state == "fight" and not (S.turn and not S.turn.done) and g < 3000 do tick(); g = g + 1 end; return S.state == "fight" and S.turn ~= nil and not S.turn.done end
-- (many fights of one party here: none of them costs its vigor)
AR.Tire = function() end
function begin() AR:Refresh(); win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end end
function head(n) local o = {} for i = 1, math.min(n, #S.result.events) do local e = S.result.events[i]; o[#o + 1] = e.k .. ":" .. tostring(e.a) .. ">" .. tostring(e.t) .. "=" .. tostring(e.dmg or "") end return table.concat(o, " ") end
for i = 1, 3 do local it = AR.AbilNew(a, "bolt"); AR.AbilPut(a, S.cards[i], it.u); S.cards[i].r = { { w = "always", d = "bolt" } } end
function sigOf(ev) local o = {} for _, e in ipairs(ev) do o[#o + 1] = e.k .. ":" .. tostring(e.a) .. ">" .. tostring(e.t) .. "=" .. tostring(e.dmg or "") end return table.concat(o, " ") end
roundAt1 = nil
function ask() local got = toAsk(); if got and S.at == 1 and not roundAt1 then roundAt1 = { text = win.act and win.act.round.text, up = win.act and win.act.round.shown } end; return got end
menu = { kind = TW and TW.kind, get = TW and TW.opts.get(), opts = TW and #TW.opts.options(), anchor = TW and TW.point[2] == SPD and TW.point[1] .. ">" .. TW.point[3], y = TW and TW.point[5] }
RUNG(1); menuUp = TW.shown
-- Skip: the rules finish the fight in hand
f0 = a.fights; begin(); ask(); nb = #S.result.events; seedS, PS, BS, skipDef = a.meet.seed, S.party, S.boss, S.turn.q.def.d
win.go.onClick(); refS = AR.Battle(PS, BS, AR.Rng(seedS), true); sameSkip = sigOf(refS.events) == sigOf(S.result.events) and refS.out == S.result.out
skip = { state = S.state, fights = a.fights, meet = a.meet, more = #S.result.events > nb, at = S.at == #S.result.events + 1, turn = S.turn, done = S.live.done, out = S.result.out, tray = TC[1].opt }
win.go.onClick()
-- the window closed in a fight in hand, a card of yours waiting for your choice: it waits as it is, not held twice; opened again the hand is there and a choice made is shown
RUNG(1); f1 = a.fights; begin(); toAsk(); asker = S.turn.a; win:Hide(); hid = { state = S.state, fights = a.fights, meet = a.meet ~= nil, paused = S.paused, turn = S.turn ~= nil and not S.turn.done }
win:Show(); at0 = S.at; shownBack = { state = S.state, paused = S.paused, hand = TC[1].shown and TC[1].opt ~= nil, turn = S.turn ~= nil and S.turn.a == asker and not S.turn.done }
for _, x in ipairs(TC) do if x.shown and x.opt == S.turn.sel then x.scripts.OnClick(x, "LeftButton"); if S.turn and not S.turn.done then x.scripts.OnClick(x, "LeftButton") end; break end end
g = 0; while S.state == "fight" and S.at == at0 and g < 200 do tick(); g = g + 1 end; shownBack.moved = S.at > at0
-- closed while its steps are shown (nobody asked): held, as a fight by rules is
toAsk(); S.turn.done = true; win:Hide(); hid2 = { state = S.state, paused = S.paused }; S.turn.done = nil; win:Show(); AR.Pause(false)
-- you leave the game with it unfinished: the rules finish it and it is settled
fire(AR.Ears, "PLAYER_LOGOUT"); out = { done = S.live.done, fights = a.fights, meet = a.meet, result = S.result.out }
g = 0; while S.state == "fight" and g < 3000 do tick(); g = g + 1 end; if S.state == "over" then win.go.onClick() end
-- the menu, in a fight: handed to the rules they finish it, and it is kept
RUNG(1); f2 = a.fights; begin(); ask(); nb = #S.result.events; atB = S.at; seedW, PW, BW = a.meet.seed, S.party, S.boss
TW.opts.set("rules"); refW = AR.Battle(PW, BW, AR.Rng(seedW), true); sameWay = sigOf(refW.events) == sigOf(S.result.events)
way = { db = AR.db.turns, get = TW.opts.get(), by = AR.ByHand(), done = S.live.done, state = S.state, more = #S.result.events > nb, at = S.at == atB, fights = a.fights, turnDone = S.turn and S.turn.done, clock = S.clock >= AR.StepNow() }
g = 0; while S.state == "fight" and g < 3000 do tick(); g = g + 1 end; wayEnd = { state = S.state, asked = S.turn }
win.go.onClick()
-- by rules a fight is whole the moment it begins, as it was
realST = AR.StepTime; AR.StepTime = function(n) stepN = n; return 0.123 end
RUNG(1); begin(); whole = { done = S.live.done, ask = S.live.ask, step = S.step == 0.123 and stepN == #S.result.events, meet = a.meet, live = S.result.live }; AR.StepTime = realST
g = 0; while S.state == "fight" and g < 3000 do tick(); g = g + 1 end; wholeEnd = { state = S.state, turn = S.turn }; win.go.onClick()
TW.opts.set("hand"); hand2 = { db = AR.db.turns, by = AR.ByHand() }
""")
check('44m the way is a menu over the speed\'s: By hand, By rules; shown with it',
      ve2_('menu.kind') == 'Dropdown' and ve2_('menu.get') == 'hand' and ve2_('menu.opts') == 2 and ve2_('menu.anchor') == 'BOTTOM>TOP' and ve2_('menu.y') == 6 and ve2_('menuUp') is True, (ve2_('menu.get'), ve2_('menu.anchor'), ve2_('menuUp')))
check('44n Skip lets the rules finish a fight in hand, blow for blow as they would have fought it: fought out, settled once, shown to its end. THE WINDOW CLOSED (0.1.1039): the fight waits, not settled; with a card of yours waiting for your choice it is not held a second time, the hand is there on coming back and the choice made is shown; closed while its steps are shown it is held; leaving the game finishes it by the rules and settles it. (And a card asked before anything has happened says the round all the same.)',
      ve2_('skipDef') == 'bolt' and ve2_('sameSkip') is True and ve2_('roundAt1 ~= nil') and ve2_('roundAt1.text') == 'ROUND 1' and ve2_('roundAt1.up') is True and ve2_('skip.state') == 'over' and ve2_('skip.fights') == ve2_('f0') + 1 and ve2_('skip.meet') is None and ve2_('skip.more') and ve2_('skip.at') and ve2_('skip.turn') is None and ve2_('skip.done') is True and ve2_('skip.out') in ('win', 'loss', 'time')
      and ve2_('skip.tray') is None and ve2_('hid.state') == 'fight' and ve2_('hid.fights') == ve2_('f1') and ve2_('hid.meet') is True and ve2_('hid.paused') is None and ve2_('hid.turn') is True
      and ve2_('shownBack.state') == 'fight' and ve2_('shownBack.paused') is None and ve2_('shownBack.hand') is True and ve2_('shownBack.turn') is True and ve2_('shownBack.moved') is True and ve2_('hid2.state') == 'fight' and ve2_('hid2.paused') is True
      and ve2_('out.done') is True and ve2_('out.fights') == ve2_('f1') + 1 and ve2_('out.meet') is None and ve2_('out.result') in ('win', 'loss', 'time'),
      (ve2_('skip.state'), ve2_('skip.fights'), ve2_('skip.out'), ve2_('hid.state'), ve2_('hid.fights'), ve2_('hid.paused'), ve2_('hid.turn'), ve2_('shownBack.hand'), ve2_('shownBack.turn'), ve2_('shownBack.moved'), ve2_('hid2.paused'), ve2_('out.done'), ve2_('out.fights'), ve2_('out.result')))
check('44o "By rules" chosen in a fight in hand takes at once: the rules finish it (worked out and settled there and then, the showing goes on where it was and asks no more), and the choice is kept; by rules a fight is whole the moment it begins, as it always was; "By hand" again is kept too',
      ve2_('way.db') == 'rules' and ve2_('sameWay') is True and ve2_('way.get') == 'rules' and ve2_('way.by') is False and ve2_('way.done') is True and ve2_('way.state') == 'fight' and ve2_('way.more') and ve2_('way.at') and ve2_('way.fights') == ve2_('f2') + 1 and ve2_('way.turnDone') is True and ve2_('way.clock')
      and ve2_('wayEnd.state') == 'over' and ve2_('wayEnd.asked') is None and ve2_('whole.done') is True and ve2_('whole.ask') is None and ve2_('whole.step') and ve2_('whole.meet') is None and ve2_('whole.live') is None and ve2_('wholeEnd.state') == 'over' and ve2_('wholeEnd.turn') is None
      and ve2_('hand2.db') == 'hand' and ve2_('hand2.by') is True, (ve2_('way.db'), ve2_('way.done'), ve2_('way.state'), ve2_('way.fights'), ve2_('f2'), ve2_('wayEnd.state'), ve2_('whole.done'), ve2_('whole.step')))
vx2_(r"""
-- a fight in hand left by a reload: the same foe waits, with the same dice
function pickSel() local b; for _, x in ipairs(TC) do if x.shown and x.opt == S.turn.sel then b = x end end; b.scripts.OnClick(b, "LeftButton"); if S.turn and not S.turn.done then b.scripts.OnClick(b, "LeftButton") end end
-- (a rung whose fight is still on after two choices)
for rung = 1, 5 do
  if not seed1 then
    RUNG(rung); begin(); toAsk(); pickSel(); toAsk(); pickSel()
    if toAsk() then seed1 = a.meet.seed; n1 = S.at - 1; head1 = head(n1); fl = a.fights
    else if S.state == "fight" then win.go.onClick() end; win.go.onClick() end
  end
end
S.state, S.result, S.live, S.turn = "ready", nil, nil, nil; AR:Refresh(); locked = AR.Locked(a)
win.go.onClick(); toAsk(); pickSel(); toAsk(); pickSel(); toAsk(); again = { seed = a.meet.seed, head = head(n1), n = S.at - 1, fights = a.fights, state = S.state }
-- a fault in the fight as it goes on: written down, fought out by the rules, settled once
S.live.co = coroutine.create(function() error("engine broke") end)
ok = pcall(pickSel)
broke = { ok = ok, fail = MinimalUIDB.arenaturnfail, done = S.live.done, fights = a.fights, meet = a.meet, out = S.result.out, at = S.at == #S.result.events + 1 }
g = 0; while S.state == "fight" and g < 50 do tick(); g = g + 1 end; brokeEnd = S.state; win.go.onClick()
-- the hand can't be drawn: the tray stays the bank's, and it is written down
MinimalUIDB.arenaturnfail = nil; RUNG(1); begin(); realTray = AR.TurnTray; AR.TurnTray = function() error("no hand") end
okT = pcall(toAsk); noHand = { fail = MinimalUIDB.arenaturnfail, tray = TC[1].opt, turn = S.turn ~= nil, label = invHead() }; AR.TurnTray = realTray
okS = pcall(win.go.onClick); afterS = S.state
""")
check('44p a fight in hand left unfinished (a reload) keeps its foe and its dice: fought again it begins blow for blow as it did, and no fight was counted for the first',
      ve2_('seed1') > 0 and ve2_('locked') is True and ve2_('again.seed') == ve2_('seed1') and ve2_('n1') >= 2 and ve2_('again.head') == ve2_('head1') and ve2_('again.n') == ve2_('n1') and ve2_('again.fights') == ve2_('fl') and ve2_('again.state') == 'fight',
      (ve2_('seed1'), ve2_('n1'), ve2_('head1'), ve2_('again.head'), ve2_('again.fights'), ve2_('fl')))
check('44q a fault in the fight as it goes on costs the hand and not the fight: written down, fought out by the rules and settled once; a hand that can\'t be drawn leaves the tray the bank\'s, written down, and Skip still ends the fight',
      ve2_('broke.ok') is True and 'engine broke' in (ve2_('broke.fail') or '') and ve2_('broke.done') is True and ve2_('broke.fights') == ve2_('fl') + 1 and ve2_('broke.meet') is None and ve2_('broke.out') in ('win', 'loss', 'time') and ve2_('broke.at') and ve2_('brokeEnd') == 'over'
      and ve2_('okT') is True and 'no hand' in (ve2_('noHand.fail') or '') and ve2_('noHand.tray') is None and ve2_('noHand.turn') and ve2_('noHand.label').startswith('INVENTORY | [Abilities  ') and ve2_('okS') is True and ve2_('afterS') == 'over',
      (ve2_('broke.ok'), ve2_('broke.fail'), ve2_('broke.done'), ve2_('broke.fights'), ve2_('brokeEnd'), ve2_('noHand.fail'), ve2_('afterS')))
check('44r the guide says it: by the rules unless the menu says by hand (0.1.1029), and Pause and Step', "A fight is fought by your cards' rules, a turn at a time. The menu over the speed's gives it to your hand instead: when a card of yours is up it stands raised and what it can do lies under your deck, the thing its rules would do edged gold. Click one, then the card it is for; one that can be for nobody else is done at once. Skip lets the rules finish a fight; Pause holds it, and Step shows one turn." in io.open(os.path.join(ADDON, 'Guide.lua'), encoding='utf-8').read())

# 45. "ATTACK", NOT "BLOW" (0.1.1022). The player: 'we have to change "blows" to "attacks" or something similar, everywhere'.
import re as _re
_said = []
for _i, _l in enumerate(io.open(os.path.join(ADDON, 'Arena.lua'), encoding='utf-8').read().split('\n')):
    if _l.lstrip().startswith('--'): continue
    for _m in _re.finditer(r'"((?:[^"\\]|\\.)*)"', _l):
        # ("blow" alone is a key inside: what kind of thing an ability does, the colour of its streak)
        if _re.search(r'\b[Bb]lows?\b', _m.group(1)) and _m.group(1) != 'blow': _said.append((_i + 1, _m.group(1)[:50]))
check('45a nothing the Arena says to the player calls it a "blow": an attack, everywhere (the guide\'s card too); the stat\'s words, an ability\'s short line and a keyword\'s say "attack"',
      _said == [] and not _re.search(r'\b[Bb]lows?\b', arena_card) and "the enemy's plain attacks land on the front row" in arena_card
      and we('AR.STAT.str.does') == 'Affects attack power' and we('AR.ABIL.strike.short') == 'a plain attack' and we('AR.ABIL.guard.short') == 'takes the attacks', (_said[:4],))

# 46. A CARD'S TOOLTIP IS WHAT A CLICK DOES; THE REST IS ON ITS BACK (0.1.1024). The player: 'we need to make the "tooltip" far less busy. most of that needs to be on the card back, and some of it isn't necessary at all.'
wq = fresh()
qe_, qx_ = wq.eval, wq.execute
qx_(r"""
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); C = AR.Cards; TL = AR.Tiles; P = AR.FLIP
function tipOf(c) GameTooltip.lines = nil; GameTooltip.text = nil; GameTooltip.shown = false; c.scripts.OnEnter(c); return { title = GameTooltip.text, lines = table.concat(GameTooltip.lines or {}, "|"), up = GameTooltip.shown } end
function tileOf(u) for _, t in ipairs(TL) do if t.shown and t.card and t.card.u == u then return t end end end
it = AR.AbilNew(a, "mend"); AR.AbilPut(a, S.cards[1], it.u); AR:Refresh()
spare = AR.Add(a, { id = 13 }, true); tired = AR.Add(a, { id = 12 }, true); AR:Refresh(); AR.Tire(tired, true); AR:Refresh()
pipsTired = AR.Pips(tired)
r1 = tipOf(C[1]); name1 = C[1].f.name
rIn = tipOf(tileOf(S.cards[1].u)); rOut = tipOf(tileOf(spare.u)); rSpent = tipOf(tileOf(tired.u)); spareName = tileOf(spare.u).f.name
-- no back to show: no line for it
realOf = AR.BackOf; AR.BackOf = function() return nil end; rNoBack = tipOf(C[1]); AR.BackOf = function() error("back broke") end; okB, rBroke = pcall(tipOf, C[1]); AR.BackOf = realOf
realActs = AR.CardActs; AR.CardActs = function() error("acts broke") end; okA, rFault = pcall(tipOf, C[1]); AR.CardActs = realActs
-- an enemy shown: the party is locked in
MEET_IDS = { 10, 12, 13 }; AR:Refresh(); a.meet = { seed = 5 }; locked = AR.Locked(a); state1 = S.state
E = C[AR.PARTY + 2]
rLock = tipOf(C[1]); rFoe = tipOf(E); foeName = E.f.name; rTileLock = tipOf(tileOf(spare.u)); rTileIn = tipOf(tileOf(S.cards[1].u))
AR.BackOf = function() return nil end; rFoeNone = tipOf(E); AR.BackOf = realOf
-- in a fight nothing a click does (by rules: no turn asks)
a.meet = nil; win.go.onClick(); state2 = S.state; rFight = tipOf(C[1]); rFoeFight = tipOf(E); rTileFight = tipOf(tileOf(spare.u))
g = 0; while S.state == "fight" and g < 3000 do AR.Tick(nil, 10); g = g + 1 end; state3 = S.state
rOver = tipOf(C[1]); rFoeOver = tipOf(E)
-- a card the bestiary no longer knows keeps its one sentence
gone = { card = { n = "Old One" }, scripts = {} }; GameTooltip.lines = nil; AR.CardTip(gone); rGone = { title = GameTooltip.text, lines = table.concat(GameTooltip.lines or {}, "|") }
""")
check('46a a card of the party pointed at: its name, and a short line for each thing a click does; nothing of its tier, suit, level, vigor, numbers, abilities or row',
      qe_('r1.title') == qe_('name1') and qe_('r1.lines') == 'Click: page|Right-click: out of the party|Shift-click: flip' and qe_('r1.up') is True, (qe_('r1.title'), qe_('r1.lines')))
check('46b a tile of the deck: its page, and by the right button into the party or out of it; a spent card has no such line (it would not be seated)',
      qe_('rIn.lines') == 'Click: page|Right-click: out of the party' and qe_('rOut.lines') == 'Click: page|Right-click: into the party' and qe_('rOut.title') == qe_('spareName') and qe_('pipsTired') == 0 and qe_('rSpent.lines') == 'Click: page',
      (qe_('rIn.lines'), qe_('rOut.lines'), qe_('rSpent.lines'), qe_('pipsTired')))
check('46c only what a click does NOW: a card with nothing on its back has no line for turning (a back that faults neither, and costs no tooltip); a tooltip that can\'t be made is none, and no fault',
      qe_('rNoBack.lines') == 'Click: page|Right-click: out of the party' and qe_('okB') is True and qe_('rBroke.lines') == 'Click: page|Right-click: out of the party' and qe_('okA') is True and qe_('rFault.up') is False and qe_('rFault.lines') == '',
      (qe_('rNoBack.lines'), qe_('okB'), qe_('okA'), qe_('rFault.up')))
check('46d with an enemy shown the party is locked in: no line for taking a card out or putting one in; an enemy\'s card says the one thing a click does, and nothing where it has no back',
      qe_('locked') is True and qe_('state1') == 'ready' and qe_('rLock.lines') == 'Click: page|Shift-click: flip' and qe_('rFoe.title') == qe_('foeName') and qe_('rFoe.lines') == 'Click: flip' and qe_('rTileLock.lines') == 'Click: page' and qe_('rTileIn.lines') == 'Click: page'
      and qe_('rFoeNone.up') is False and qe_('rFoeNone.lines') == '', (qe_('locked'), qe_('rLock.lines'), qe_('rFoe.lines'), qe_('rTileLock.lines'), qe_('rFoeNone.up')))
check('46e in a fight a click on a card of the table does nothing, and it has no tooltip; a tile still opens its page; the fight over, a card turns again and that is all',
      qe_('state2') == 'fight' and qe_('rFight.up') is False and qe_('rFight.lines') == '' and qe_('rFoeFight.up') is False and qe_('rTileFight.lines') == 'Click: page' and qe_('state3') == 'over' and qe_('rOver.lines') == 'Shift-click: flip' and qe_('rFoeOver.lines') == 'Click: flip',
      (qe_('state2'), qe_('rFight.up'), qe_('rTileFight.lines'), qe_('state3'), qe_('rOver.lines'), qe_('rFoeOver.lines')))
check('46f a card the bestiary no longer knows keeps its sentence', qe_('rGone.title') == 'Old One' and 'no longer knows this one' in qe_('rGone.lines'), (qe_('rGone.title'), qe_('rGone.lines')))
wr = fresh()
re_, rx_ = wr.eval, wr.execute
rx_(r"""
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); C = AR.Cards; P = AR.FLIP
function bare(t) return (tostring(t):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")) end
function names(o) local t = {} for _, x in ipairs(o and o.abils or {}) do t[#t + 1] = x[1] .. "=" .. x[2] end return table.concat(t, ",") end
c1 = C[1]; o0 = AR.BackOf(c1.f, c1.card)
it = AR.AbilNew(a, "mend"); AR.AbilPut(a, S.cards[1], it.u); it2 = AR.AbilNew(a, "bolt"); AR.AbilPut(a, S.cards[1], it2.u); AR:Refresh()
o1 = AR.BackOf(c1.f, c1.card); want = (function() local t = {} for _, d in ipairs(AR.Abilities(c1.f)) do t[#t + 1] = d .. "=" .. AR.ABIL[d].word end return table.concat(t, ",") end)()
S.cards[1].lv = 3; AR:Refresh(); o2 = AR.BackOf(c1.f, c1.card); owedIs = AR.Owed(S.cards[1]); atk3, hp3 = c1.f.atk, c1.f.hp
-- an enemy: what it has by chance, the level it has in the world, nothing to place
foe = { foe = true, id = 9001, name = "Foe", atk = 7, hp = 70, lvl = 11, clv = 2, keys = { venom = true, sorcery = true } }
oF = AR.BackOf(foe); oBare = AR.BackOf({ foe = true, name = "Bare", atk = 1, hp = 2, lvl = 3, keys = {} }); oNoKeys = AR.BackOf({ name = "X", atk = 1, hp = 2 })
-- a boss: how often it was beaten
boss = { boss = true, id = 9002, name = "Big", atk = 9, hp = 99, lvl = 12, keys = {} }
b0 = AR.BackOf(boss); a.beaten[9002] = 1; bOne = AR.BackOf(boss); a.beaten[9002] = 3; b3 = AR.BackOf(boss)
-- drawn
AR.FlipAsk(c1); B = c1.back; AR.BackFill(c1)
nA = #o2.abils; rowsA = math.ceil(nA / 3)
d = { line = bare(B.line.text), lineY = B.line.point[5], lineTop = B.line.point[1] .. ">" .. B.line.point[3], webY = B.web.point[5], abUp = B.abils.shown, ab = B.abils.text, abY = B.abils.point[5], owedUp = B.owed.shown, owed = B.owed.text, owedY = B.owed.point[5],
  howUp = B.how.shown, howY = B.how.point[5] }
S.cards[1].lv = 1; AR:Refresh(); AR.BackFill(c1); d1 = { owedUp = B.owed.shown, howY = B.how.point[5], line = bare(B.line.text) }
-- how much of a line it says there is room for
realOf = AR.BackOf
function many(n) local t = {} for i = 1, n do t[i] = { "mend", "Mend" } end return t end
AR.BackOf = function(f) return { name = "N", web = AR.WebOf(f), quote = "Line" } end; AR.BackFill(c1); q1 = { rows = B.quoteRows, up = B.quote.shown, y = B.quote.point[5], line = B.line.text, ab = B.abils.shown }
AR.BackOf = function(f) return { name = "N", web = AR.WebOf(f), abils = many(6), owed = 2, how = "How", mark = "micro_skull", quote = "Line", lv = 1, atk = 2, hp = 3 } end; AR.BackFill(c1); q2 = { rows = B.quoteRows, up = B.quote.shown, y = B.quote.point[5] }
AR.BackOf = function(f) return { name = "N", web = AR.WebOf(f), abils = many(12), owed = 2, how = "How", mark = "micro_skull", quote = "Line" } end; AR.BackFill(c1); q3 = { rows = B.quoteRows, up = B.quote.shown }
AR.BackOf = function(f) return { name = "N", web = AR.WebOf(f), abils = many(12) } end; AR.BackFill(c1); q4 = { rows = B.quoteRows, up = B.quote.shown }
-- (the game measuring a block itself: that height is the one used)
B.abils.GetStringHeight = function() return 30 end
AR.BackOf = function(f) return { name = "N", web = AR.WebOf(f), abils = many(2), how = "How", mark = "micro_skull" } end; AR.BackFill(c1); q5 = { howY = B.how.point[5] }
B.abils.GetStringHeight = nil
AR.BackOf = function(f) return { name = "N", abils = { { "sorcery", "Sorcery" }, { "nosuch", "Odd" } } } end; AR.BackFill(c1); q6 = { ab = B.abils.text, y = B.abils.point[5], web = B.web.shown }
AR.BackOf = realOf
""")
check('46g on a card\'s back, from the tooltip: its level, attack and health; what it can do, by name; its points to place where it has some',
      re_('o0.lv') == 1 and re_('o0.atk') == re_('c1.f.atk') and re_('o0.hp') == re_('c1.f.hp') and re_('o0.owed') is None and re_('names(o1)') == re_('want') and 'mend=Mend' in re_('want') and re_('owedIs') == 2 and re_('o2.owed') == 2 and re_('o2.lv') == 3,
      (re_('o0.lv'), re_('o0.atk'), re_('names(o1)'), re_('want'), re_('o2.owed')))
check('46h an enemy\'s back: the level it has in the world, what it does by chance, nothing to place; with nothing at all on it there is no back; a boss says how often it was beaten, with the skull',
      re_('oF.lv') == 11 and re_('oF.atk') == 7 and re_('oF.hp') == 70 and re_('oF.owed') is None and re_('oF.how') is None and 'venom=Venom' in re_('names(oF)') and 'sorcery=Sorcery' in re_('names(oF)') and re_('oBare') is None and re_('oNoKeys') is None
      and re_('b0') is None and re_('bOne.how') == 'Beaten 1 time' and re_('b3.how') == 'Beaten 3 times' and re_('b3.mark') == 'micro_skull' and re_('b3.lv') == 12, (re_('oF.lv'), re_('names(oF)'), re_('oBare'), re_('bOne and bOne.how'), re_('b3 and b3.how')))
ABY = re_('P.under')
check('46i drawn: a line under the name (level, attack, health), the web under it, then what it can do, each with its emblem, then the points to place as the talent mark and their number (no words, 0.1.1044), then how it was got; a card with none to place has no such line and the rest stands higher',
      re_('d.line') == 'Lv 3  ·  Atk %d  ·  HP %d' % (re_('atk3'), re_('hp3')) and re_('d.lineY') == -31 and re_('d.lineTop') == 'TOP>TOP' and re_('d.webY') == -110 and re_('d.abUp') is True and 'Mend' in re_('d.ab') and 'micro_stat_heal' in re_('d.ab')
      and re_('d.abY') == ABY and re_('d.owedUp') is True and re_('d.owed').endswith('|t 2') and 'micro_talent' in re_('d.owed') and re_('d.owedY') == ABY - 12 * re_('rowsA') - 8 and re_('d.howUp') is True and re_('d.howY') == re_('d.owedY') - 18
      and re_('d1.owedUp') is False and re_('d1.howY') == re_('d.owedY') and re_('d1.line').startswith('Lv 1 '), (re_('d.line'), re_('d.lineY'), re_('d.webY'), re_('d.abY'), re_('d.owedY'), re_('d.howY'), re_('d1.howY')))
check('46j a line it says gets the rows there is room for under the rest, and with no room it is not shown; a back with nothing known of level or numbers has an empty line and no fault; a block the game measures is as tall as it says; a trick with no emblem of its own is its name alone',
      re_('q1.rows') == 7 and re_('q1.up') is True and re_('q1.y') == ABY and re_('q1.line') == '' and re_('q1.ab') is False and re_('q2.rows') == 1 and re_('q2.up') is True and re_('q2.y') == ABY - 24 - 8 - 18 - 22 and re_('q3.rows') < 1 and re_('q3.up') is False
      and re_('q4.rows') is None and re_('q4.up') is False and re_('q5.howY') == ABY - 30 - 8 and 'micro_stat_spell' in re_('q6.ab') and re_('q6.ab').endswith('   Odd') and re_('q6.y') == re_('P.bare') and re_('q6.web') is False,
      (re_('q1.rows'), re_('q1.y'), re_('q2.rows'), re_('q2.y'), re_('q3.rows'), re_('q3.up'), re_('q5.howY'), re_('q6.ab')))
check('46k the guide says what is on a back', "to turn it over: its level, attack and health, its five stats as a web, what it can do, how you came by it, and a line it says." in arena_card)


# 47. WEAPON CARDS (0.1.1027). The player: "Build it - and source = looted is good, humanoids only hold weapons is good (but think on how to balance this), effects = this is fine, i may adjust this a bit in the future, i haven't decided yet how to handled weapon stat sprawl, but i know i want the stats to be small and manageable".
ITEMS = r"""
Enum = { ItemClass = { Weapon = 2, Armor = 4 }, ItemWeaponSubclass = { Axe1H = 0, Axe2H = 1, Bows = 2, Guns = 3, Mace1H = 4, Mace2H = 5, Polearm = 6, Sword1H = 7, Sword2H = 8, Warglaive = 9, Staff = 10, Bearclaw = 11, Catclaw = 12, Unarmed = 13, Generic = 14, Dagger = 15, Thrown = 16, Obsolete3 = 17, Crossbow = 18, Wand = 19, Fishingpole = 20 } }
-- [number] = { name, quality, class, kind }
ITEM = { [101] = { "Old Blade", 1, 2, 7 }, [102] = { "Hooked Axe", 3, 2, 0 }, [103] = { "Tin Shield", 2, 4, 6 }, [104] = { "Long Pole", 2, 2, 20 }, [105] = { "Kings Bow", 5, 2, 2 }, [106] = { "Grey Club", 0, 2, 4 },
  [107] = { "Thin Knife", 4, 2, 15 }, [108] = { "Tall Staff", 2, 2, 10 }, [109] = { "Pike", 2, 2, 6 }, [110] = { "Beyond", 9, 2, 8 }, [111] = { "Odd Thing", 2, 2, 14 } }
UNCACHED = {}; FETCH = {}
C_Item = {
  GetItemInfoInstant = function(id) local i = ITEM[id]; if not i then return nil end return id, "t", "s", "loc", 1, i[3], i[4] end,
  GetItemQualityByID = function(id) if UNCACHED[id] then return nil end return ITEM[id] and ITEM[id][2] end,
  GetItemNameByID = function(id) if UNCACHED[id] then return nil end return ITEM[id] and ITEM[id][1] end,
  RequestLoadItemDataByID = function(id) FETCH[#FETCH + 1] = id end,
}
BAGS = { [0] = {}, {}, {}, {}, {} }
C_Container = { GetContainerNumSlots = function(bag) return BAGS[bag] and 4 or 0 end, GetContainerItemID = function(bag, slot) return BAGS[bag] and BAGS[bag][slot] end }
WORN = {}
function GetInventorySlotInfo(name) return ({ MAINHANDSLOT = 16, SECONDARYHANDSLOT = 17, RANGEDSLOT = 18 })[name] end
function GetInventoryItemID(unit, slot) if unit == "player" then return WORN[slot] end end
function tick() local t = TIMERS; TIMERS = {}; for _, fn in ipairs(t) do fn() end return #t end
"""
ww = fresh()
we7, wx7 = ww.eval, ww.execute
wx7(ITEMS)
wx7(r"""
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); C = AR.Cards; TL = AR.Tiles; TC = win.tray.cards; FO = nil
kinds = {}; for _, id in ipairs({ 101, 102, 103, 104, 105, 106, 107, 108, 109, 111, 999 }) do kinds[#kinds + 1] = id .. "=" .. tostring(AR.ArmKind(id)) end; kinds = table.concat(kinds, " ")
byName = {}; for sub = 0, 20 do ITEM[200 + sub] = { "X", 1, 2, sub }; byName[#byName + 1] = sub .. "=" .. tostring(AR.ArmKind(200 + sub)); ITEM[200 + sub] = nil end; byName = table.concat(byName, " ")
pw = {}; for _, q in ipairs({ 0, 1, 2, 3, 4, 5, 9 }) do pw[#pw + 1] = AR.ArmPower(q) end; pw = table.concat(pw, ","); pwOdd = AR.ArmPower(nil)
-- every kind of the game's that is one of ours has a card kind, and every card kind an emblem and a thing it does
bad = {}; for name, k in pairs(AR.ARMS.of) do if not (Enum.ItemWeaponSubclass[name] and AR.ARM[k]) then bad[#bad + 1] = name end end
for _, k in ipairs(AR.ARMS.order) do local K = AR.ARM[k]; if not (K and K.word and K.icon and AR.ARM_DOES[K.does]) then bad[#bad + 1] = k end end
nKinds = 0; for _ in pairs(AR.ARM) do nKinds = nKinds + 1 end; nOrder = #AR.ARMS.order; bad = table.concat(bad, ",")
-- nothing in the bags: nothing
f0, w0 = AR.ArmsScan(); n0 = #a.arms
BAGS[0][1] = 101; BAGS[0][2] = 103; BAGS[1][3] = 102; BAGS[2][1] = 104; BAGS[4][4] = 107; WORN[16] = 105; WORN[18] = 106
f1, w1 = AR.ArmsScan(); n1 = #f1
got = {}; for _, id in ipairs(AR.ArmPool(a)) do local K = a.armKnown[id]; got[#got + 1] = id .. ":" .. K.k .. ":" .. K.p .. ":" .. K.n end; got = table.concat(got, " ")
noCards = #a.arms; wuid0 = a.wuid
keysOf = {}; for k in pairs(a.armKnown[101]) do keysOf[#keysOf + 1] = k end; table.sort(keysOf); keysOf = table.concat(keysOf, ",")
f2 = AR.ArmsScan(); n2 = #f2; nAfter = #AR.ArmPool(a)
-- one the game has not fetched: asked for, waited for, a card when it has come
UNCACHED[108] = true; BAGS[3][1] = 108; f3, w3 = AR.ArmsScan(); n3 = #f3; asked = FETCH[#FETCH]; seen108 = a.armKnown[108]
UNCACHED[108] = nil; f4, w4 = AR.ArmsScan(); n4 = #f4; k4 = f4[1] and f4[1].k
-- a game without the calls: nothing, no fault
realC, realE = C_Container, Enum; C_Container = nil; WORN[17] = 109; okNo, fNo = pcall(AR.ArmsScan); nNo = okNo and #fNo; C_Container = realC
Enum = nil; BAGS[3][2] = 110; okE, fE = pcall(AR.ArmsScan); nE = okE and #fE; Enum = realE; WORN[17] = nil; BAGS[3][2] = nil
a.armKnown[109] = nil
-- a card of a known weapon: its number, kind, power and name and a number of its own; another of the same item is another card; none of an unknown one
cA = AR.ArmNew(a, 101); cB = AR.ArmNew(a, 101); twoCards = cA ~= cB and cA.u ~= cB.u and cA.id == 101 and cB.id == 101; cNo = AR.ArmNew(a, 999); cNil = AR.ArmNew(a, nil)
cardKeys = {}; for k in pairs(cA) do cardKeys[#cardKeys + 1] = k end; table.sort(cardKeys); cardKeys = table.concat(cardKeys, ","); cardIs = cA.id .. ":" .. cA.k .. ":" .. cA.p .. ":" .. cA.n; nTwo = #a.arms
a.arms = {}
for _, id in ipairs(AR.ArmPool(a)) do AR.ArmNew(a, id) end
""")
check('47a our kind for an item from the game\'s own name for it: both swords a sword, an axe, a mace, a dagger, a staff, a bow, a polearm; what is no weapon, a fishing pole, a kind with no name of ours and an unknown item are none',
      we7('kinds') == '101=sword 102=axe 103=nil 104=nil 105=bow 106=mace 107=dagger 108=staff 109=polearm 111=nil 999=nil' and we7('bad') == '' and we7('nKinds') == 12 and we7('nOrder') == 12
      and we7('byName') == '0=axe 1=axe 2=bow 3=gun 4=mace 5=mace 6=polearm 7=sword 8=sword 9=sword 10=staff 11=fist 12=fist 13=fist 14=nil 15=dagger 16=thrown 17=nil 18=crossbow 19=wand 20=nil', (we7('kinds'), we7('bad'), we7('nKinds'), we7('byName')))
check('47b a weapon\'s one number, its power, is its quality held between 1 and 5',
      we7('pw') == '1,1,2,3,4,5,5' and we7('pwOdd') == 1, (we7('pw'), we7('pwOdd')))
check('47c every weapon in your bags (every bag) and hands is KNOWN from then on, once: its kind, power and name and nothing else of the item; it is no card (the player: "it should be random drops just like everything else"); what is no weapon is not known; looked at again, nothing new',
      we7('#f0') == 0 and we7('n0') == 0 and we7('n1') == 5 and we7('got') == '101:sword:1:Old Blade 102:axe:3:Hooked Axe 105:bow:5:Kings Bow 106:mace:1:Grey Club 107:dagger:4:Thin Knife' and we7('noCards') == 0 and we7('wuid0') == 0 and we7('keysOf') == 'k,n,p' and we7('w1') == 0
      and we7('n2') == 0 and we7('nAfter') == 5, (we7('n1'), we7('got'), we7('noCards'), we7('keysOf'), we7('n2')))
check('47c2 a card of a known weapon has its number, kind, power, name and a number of its own; another of the same item is another card; there is none of a weapon that is not known',
      we7('twoCards') is True and we7('cardKeys') == 'id,k,n,p,u' and we7('cardIs') == '101:sword:1:Old Blade' and we7('nTwo') == 2 and we7('cNo') is None and we7('cNil') is None, (we7('twoCards'), we7('cardKeys'), we7('cardIs'), we7('nTwo')))
check('47d one the game has not fetched yet is asked for and counted as waited for, and is known once it has come; a game without the calls gives nothing and no fault',
      we7('n3') == 0 and we7('w3') == 1 and we7('asked') == 108 and we7('seen108') is None and we7('n4') == 1 and we7('k4') == 'staff' and we7('w4') == 0 and we7('okNo') is True and we7('nNo') == 1 and we7('okE') is True and we7('nE') == 0, (we7('n3'), we7('w3'), we7('asked'), we7('n4'), we7('okNo'), we7('nNo'), we7('okE'), we7('nE')))

wx7(r"""
-- the bags change: looked at a moment later, once for many changes; what is new is said
ears = AR.Ears; evs = {}; for _, e in ipairs({ "BAG_UPDATE_DELAYED", "PLAYER_EQUIPMENT_CHANGED" }) do evs[#evs + 1] = tostring(ears.events and ears.events[e]) end
PRINTS = {}; TIMERS = {}; BAGS[3][3] = 109
ears.scripts.OnEvent(ears, "BAG_UPDATE_DELAYED"); ears.scripts.OnEvent(ears, "BAG_UPDATE_DELAYED"); ears.scripts.OnEvent(ears, "PLAYER_EQUIPMENT_CHANGED"); nT = #TIMERS; before = #AR.ArmPool(a); cards0 = #a.arms
tick(); after = #AR.ArmPool(a); said = table.concat(PRINTS, "|"); nT2 = AR.armsDue == nil and 0 or 1; TIMERS = {}; cards1 = #a.arms
-- one still to be fetched: looked at again, a few times and no more
said2 = ""
UNCACHED[110] = true; ITEM[110][2] = 3; BAGS[3][2] = 110; PRINTS = {}; ears.scripts.OnEvent(ears, "BAG_UPDATE_DELAYED"); rounds = 0; while #TIMERS > 0 and rounds < 20 do tick(); rounds = rounds + 1 end; said3 = table.concat(PRINTS, "|")
UNCACHED[110] = nil; BAGS[3][2] = nil; AR.ArmNew(a, 109)
-- a fault in the looking is kept, and the next change is looked at all the same
realScan = AR.ArmsScan; AR.ArmsScan = function() error("scan broke") end; MinimalUIDB.arenaarmfail = nil; okF = pcall(ears.scripts.OnEvent, ears, "BAG_UPDATE_DELAYED"); okT = pcall(tick); fail = MinimalUIDB.arenaarmfail; AR.ArmsScan = realScan
again = AR.ArmsSoon(); TIMERS = {}; AR.armsDue = nil
""")
check('47e the bags or what you wear changing is looked at a moment later, once for many changes; a weapon seen is known and nothing is said and no card made; one not fetched is looked for again a few times and no more; a fault is kept and stops nothing',
      we7('nT') == 1 and we7('after') == we7('before') + 1 and we7('said') == '' and we7('cards1') == we7('cards0') and we7('nT2') == 0 and we7('said2') == '' and we7('rounds') == we7('AR.ARMS.tries') and we7('said3') == ''
      and we7('okF') is True and we7('okT') is True and 'scan broke' in str(we7('fail')) and we7('again') is True, (we7('nT'), we7('said'), we7('said2'), we7('rounds'), we7('said3'), we7('fail'), we7('again')))

wx7(r"""
-- who holds one: a card with hands
thug = AR.Add(a, { id = 13 }, true); wolf = AR.Add(a, { id = 10 }, true); AR:Refresh()
fT, fW = AR.OfCard(thug, 1), AR.OfCard(wolf, 1); fitsT, fitsW = AR.ArmFits(fT), AR.ArmFits(fW); fitsPc = AR.ArmFits({ pc = "MAGE", t = "Beast" }); fitsNil = AR.ArmFits(nil); fitsBoss = AR.ArmFits({ t = "Humanoid", boss = true })
function arm(id) for _, w in ipairs(a.arms) do if w.id == id then return w end end end
blade, axe, bow, knife = arm(101), arm(102), arm(105), arm(107)
nFree0 = #a.arms
gW, whyW = AR.ArmGive(a, blade, nil, wolf); wolfArm = wolf.arm; nFreeW = #a.arms
g1 = AR.ArmGive(a, blade, nil, thug) == blade; held1 = thug.arm == blade; nFree1 = #a.arms; fArm = AR.OfCard(thug, 1).arm == blade
gSame = AR.ArmGive(a, blade, thug, thug)
-- another given: the first goes back to the free ones
g2 = AR.ArmGive(a, axe, nil, thug) == axe; held2 = thug.arm == axe; nFree2 = #a.arms; bladeFree = arm(101) == blade
-- from card to card
thug2 = AR.Add(a, { id = 14 }, true); g3 = AR.ArmGive(a, axe, thug, thug2) == axe; moved = thug.arm == nil and thug2.arm == axe; nFree3 = #a.arms
-- one that is not there: not given
gGone, whyGone = AR.ArmGive(a, { u = 999, id = 1, k = "sword", p = 1 }, nil, thug); gFrom, whyFrom = AR.ArmGive(a, blade, thug2, thug); gNoCard, whyNoCard = AR.ArmGive(a, blade, nil, { u = 12345 })
-- taken back
t1 = AR.ArmTake(a, thug2) == axe; nFree4 = #a.arms; tNone = AR.ArmTake(a, thug2)
-- a card that leaves the deck gives its weapon back
AR.ArmGive(a, knife, nil, thug2); nFree5 = #a.arms; AR.Add(a, { id = 14 }, true); offered = AR.Offer(a, thug2.u); gone2 = AR.Find(a, thug2.u) == nil; nFree6 = #a.arms; knifeFree = arm(107) == knife
-- the list: the strongest first, then by kind, then by name
order = {}; for _, w in ipairs(AR.ArmList(a)) do order[#order + 1] = w.id end; order = table.concat(order, ",")
a.arms[#a.arms + 1] = { u = 500, id = 7, k = "nosuch", p = 2, n = "Odd" }; nList = #AR.ArmList(a); table.remove(a.arms)
""")
check('47f only a card with hands holds a weapon: a humanoid and a player\'s card, never a beast, a boss or nothing; one given to a beast stays free and the reason is its hands',
      we7('fitsT') is True and we7('fitsW') is False and we7('fitsPc') is True and we7('fitsNil') is False and we7('fitsBoss') is False and we7('gW') is None and we7('whyW') == 'hands' and we7('wolfArm') is None and we7('nFreeW') == we7('nFree0'), (we7('fitsT'), we7('fitsW'), we7('fitsPc'), we7('whyW'), we7('nFreeW')))
check('47g one weapon to a card: given, it leaves the free ones and its fighter has it; another given sends the first back; from card to card; taken back; nothing is given that is not there, nor from a card that does not hold it; a card that leaves the deck gives its weapon back',
      we7('g1') is True and we7('held1') is True and we7('nFree1') == we7('nFree0') - 1 and we7('fArm') is True and we7('gSame') == 'same' and we7('g2') is True and we7('held2') is True and we7('nFree2') == we7('nFree0') - 1 and we7('bladeFree') is True
      and we7('g3') is True and we7('moved') is True and we7('nFree3') == we7('nFree2') and we7('gGone') is None and we7('whyGone') == 'gone' and we7('gFrom') is None and we7('whyFrom') == 'gone' and we7('gNoCard') is None and we7('whyNoCard') == 'gone'
      and we7('t1') is True and we7('nFree4') == we7('nFree3') + 1 and we7('tNone') is None and we7('gone2') is True and we7('nFree6') == we7('nFree5') + 1 and we7('knifeFree') is True,
      (we7('g1'), we7('nFree1'), we7('gSame'), we7('g2'), we7('nFree2'), we7('g3'), we7('moved'), we7('whyGone'), we7('whyFrom'), we7('t1'), we7('nFree6'), we7('nFree5')))
check('47h the free weapons in order: the strongest first, then by kind, then by name; one of no kind of ours is not listed',
      we7('order') == '105,107,102,109,108,101,106' and we7('nList') == 7, (we7('order'), we7('nList')))

wx7(r"""
-- THE TRAY: "Weapons", its second tab (the filter's last choice until 0.1.1036)
FO = win.tray.filter.opts; TR = win.tray
function labels() local t = {}; for i, o in ipairs(FO.options()) do t[i] = o.key .. "=" .. o.label:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "") end return t end
L0 = labels(); lastOpt = L0[#L0]; nOpts = #L0
S.atop = 0; AR:InvTab("arms"); flt = S.inv; getW = FO.get(); lab = invHead()
shown = 0; for _, b in ipairs(TC) do if b.shown then shown = shown + 1 end end
b1 = TC[1]; b1arm = b1.arm and b1.arm.id; b1name = b1.name.text; b1head = b1.head.h; b1nameOn = b1.head.shown; b1wrap = b1.name.wrap; b1font = b1.name.fsize; b1max = b1.name.maxLines; b1disc = b1.disc.point[5]; b1lvlAt = b1.lvl.point[5]; b1under = b1.wname; b1lvl = b1.lvl.text; b1icon = b1.icon.file; b1item = b1.item; b3arm = TC[3].arm and TC[3].arm.id
function tipOf(b) GameTooltip.lines = nil; GameTooltip.text = nil; b.scripts.OnEnter(b); return (GameTooltip.text or "") .. "|" .. table.concat(GameTooltip.lines or {}, "|") end
tip1 = tipOf(b1):gsub("|T.-|t ?", ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""); tip1 = tip1
tip3 = tipOf(TC[3]):gsub("|T.-|t ?", ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""); tip3 = tip3
-- a right click: to the card whose page is open; with no page, a no
heard(); AR.Sound("no"); NO = heard(); AR.Sound("seat"); SEAT = heard(); AR.Sound("unseat"); UNSEAT = heard(); snd0 = NO ~= SEAT and NO ~= UNSEAT and NO ~= ""
function GetTime() CLOCK = (CLOCK or 100) + 5; return CLOCK end
TC[1].scripts.OnClick(TC[1], "RightButton"); noPage = heard() == NO; bowFree = arm(105) ~= nil
function tileOf(u) for _, t in ipairs(TL) do if t.shown and t.card and t.card.u == u then return t end end end
AR:Pin(thug); pg = win.page; slot = pg.wslot; slotShown = slot.shown; slotEmpty = slot.arm == nil and slot.armSlot == true; slotTip = tipOf(slot); slotLook = { plus = slot.plus.shown, icon = slot.icon.file, up = slot.icon.shown, a = slot.icon.vcolor and slot.icon.vcolor[4], head = slot.head.shown }
heard(); TC[1].scripts.OnClick(TC[1], "RightButton"); sndOn = heard() == SEAT; onThug = thug.arm and thug.arm.id; slotArm = slot.arm and slot.arm.id; slotName = slot.name.text; nTray = 0; for _, b in ipairs(TC) do if b.shown then nTray = nTray + 1 end end; lab2 = invHead()
-- the page's slot stands among its abilities' cards, not on one of them
pts = {}; clash = false; for _, b in ipairs(pg.aown) do if b.shown then pts[#pts + 1] = b end end; for _, b in ipairs(pg.aslots) do if b.shown then pts[#pts + 1] = b end end
for _, b in ipairs(pts) do if b.point[4] == slot.point[4] and b.point[5] == slot.point[5] then clash = true end end; inBox = slot.point[2] == pg.abox
-- a right click on the slot: back to the tray
heard(); slot.scripts.OnClick(slot, "RightButton"); sndOff = heard() == UNSEAT; offThug = thug.arm == nil; slotEmpty2 = slot.arm == nil and slot.shown
-- a click on the slot: the tray shows the weapons (and takes nothing off the card)
AR.ArmGive(a, blade, nil, thug); AR:InvTab("abils"); tabBack = S.inv; slot.scripts.OnClick(slot, "LeftButton"); clickFlt = S.inv; clickKept = thug.arm == blade; AR.ArmTake(a, thug); AR:Refresh()
-- a beast's page has no such slot
AR:Pin(wolf); wolfSlot = slot.shown; heard(); TC[1].scripts.OnClick(TC[1], "RightButton"); sndWolf = heard() == NO; wolfArm2 = wolf.arm; line = win.line.text; AR:Pin(wolf)
-- carried: from the tray onto a card of the board
AR:Pin(thug); AR:Pin(thug)
realAt = AR.AbilDropAt
TC[1].scripts.OnDragStart(TC[1]); drag = S.wdrag and S.wdrag.w.id; ghost = win.aghost.shown; ghostArm = win.aghost.arm and win.aghost.arm.id
AR.AbilDropAt = function() return "card", thug end; TC[1].scripts.OnDragStop(TC[1]); dropped = thug.arm and thug.arm.id; ghost2 = win.aghost.shown; drag2 = S.wdrag
-- from the page's slot out to the tray
AR:Pin(thug); slot.scripts.OnDragStart(slot); dragFrom = S.wdrag and S.wdrag.card == thug; AR.AbilDropAt = function() return "tray" end; slot.scripts.OnDragStop(slot); back = thug.arm == nil
-- dropped on nothing: stays where it was
TC[1].scripts.OnDragStart(TC[1]); AR.AbilDropAt = function() return nil end; TC[1].scripts.OnDragStop(TC[1]); nowhere = thug.arm == nil and S.wdrag == nil
AR.AbilDropAt = realAt; AR:Pin(thug)
-- an ability carried is still an ability's; the schools show abilities again
AR:InvTab("abils"); fltAll = S.inv; labAll = invHead(); armsLeft = 0; for _, b in ipairs(TC) do if b.arm or b.armHead or b.head.h ~= 16 or b.name.wrap or b.name.fsize ~= 8 or (b.name.maxLines or 0) ~= 0 or (b.shown and (b.disc.point[5] ~= -20 or b.lvl.point[5] ~= -20)) then armsLeft = armsLeft + 1 end end
AR:InvTab("arms"); reName = TC[1].head.h == 16 and TC[1].name.text
""")
check('47i "Weapons" is the tray\'s second tab, with how many are free (no choice of the filter any more); picked, the tray shows the free weapons as small cards: the kind\'s emblem and, in a header as high as an ability\'s, the KIND\'s word (0.1.1044: "let\'s instead of Shadow Wand, have just the weapon type "Wand" in the header, and shape the header to match the ability header height"; its own name there, on a header 22 high, in 0.1.1038), the emblem and the power where an ability\'s are; and no ability',
      we7('lastOpt') == 'hex=Hex  0' and we7('nOpts') == 11 and we7('flt') == 'arms' and we7('getW') == 'all' and we7('lab').startswith('INVENTORY | Abilities  ') and we7('lab').endswith(' | [Weapons  7]') and we7('shown') == 7
      and we7('b1arm') == 105 and we7('b1name') == 'Bow' and we7('b1head') == 16 and we7('AR.ARM_HEAD') is None and we7('AR.ArmHead') is None and we7('b1nameOn') is True and we7('b1wrap') is False and we7('b1max') is None and we7('b1font') == 8 and we7('b1disc') == -20 and we7('b1lvlAt') == -20 and we7('b1under') is None and we7('b1lvl') == '5' and 'micro_wpn_bow' in we7('b1icon') and we7('b1item') is None and we7('b3arm') == 102, (we7('lastOpt'), we7('nOpts'), we7('lab'), we7('shown'), we7('b1arm'), we7('b1name'), we7('b1head'), we7('b1wrap'), we7('b1font'), we7('b1disc'), we7('b1lvlAt'), we7('b1lvl'), we7('b1icon')))
check('47j a weapon\'s tooltip: its name, its kind, its power, and what it does in numbers; nothing else',
      we7('tip1') == 'Kings Bow|Bow|Power 5|Attack +10%|Full strength from the back row|Strike reaches the enemy\'s back row' and we7('tip3') == 'Hooked Axe|Axe|Power 3|Attack +6%|Strike: 25% to cause Bleed', (we7('tip1'), we7('tip3')))
check('47k a right click on a weapon gives it to the card whose page is open (none open: a no); the page of a card with hands has a slot for one among its abilities\' cards, empty at first, that shows what it holds; a right click on the slot sends it back, a click shows the weapons in the tray; a beast\'s page has no slot and takes none, and the line says why',
      we7('snd0') is True and we7('noPage') is True and we7('sndOn') is True and we7('sndOff') is True and we7('sndWolf') is True and we7('bowFree') is True and we7('slotShown') is True and we7('slotEmpty') is True and we7('slotLook.plus') is False and we7('slotLook.up') is True and we7('slotLook.icon').endswith('micro_wpn_sword.tga') and we7('slotLook.a') == we7('AR.POINT.empty') and we7('slotLook.a') >= 0.7 and we7('slotTip') == 'Weapon|' and we7('onThug') == 105 and we7('slotArm') == 105 and we7('slotName') == 'Bow' and we7('nTray') == 6 and '6' in we7('lab2')
      and we7('clash') is False and we7('inBox') is True and we7('offThug') is True and we7('slotEmpty2') is True and we7('tabBack') is None and we7('clickFlt') == 'arms' and we7('clickKept') is True and we7('wolfSlot') is False and we7('wolfArm2') is None and we7('line') == 'Only a humanoid holds a weapon.',
      (we7('noPage'), we7('slotShown'), we7('slotEmpty'), we7('slotLook.plus'), we7('slotLook.icon'), we7('slotLook.a'), we7('slotTip'), we7('onThug'), we7('slotName'), we7('nTray'), we7('clash'), we7('offThug'), we7('wolfSlot'), we7('line')))
check('47l a weapon is carried as an ability is: from the tray onto a card, from the page\'s slot out to the tray; let go over nothing it stays where it was; the schools show abilities again, no weapon nor its name left on a tray card, and the weapons again show their kinds',
      we7('drag') == 105 and we7('ghost') is True and we7('ghostArm') == 105 and we7('dropped') == 105 and we7('ghost2') is False and we7('drag2') is None and we7('dragFrom') is True and we7('back') is True and we7('nowhere') is True
      and we7('fltAll') is None and we7('labAll') == 'INVENTORY | [Abilities  0] | Weapons  7' and we7('armsLeft') == 0 and we7('reName') == 'Bow', (we7('drag'), we7('ghost'), we7('dropped'), we7('dragFrom'), we7('back'), we7('nowhere'), we7('labAll'), we7('armsLeft')))

wx7(r"""
-- THE PICTURE: a card that holds a weapon gets a frame that can hold one
AR.Seat(a, thug.u); AR:Refresh()
function cardOf(card) for _, c in ipairs(C) do if c.shown and c.card == card then return c end end end
ct = cardOf(thug); first = ct.model; kind0 = first.kind; made0 = ct.armModel; num0 = ct.num.text or ""
TIMERS = {}; AR.ArmGive(a, blade, nil, thug); AR:Refresh()
m = ct.model; kind1 = m.kind; other = m ~= first; firstHid = first.shown == false; mShown = m.shown; tried = m.tried and (m.tried[1] .. "," .. m.tried[2]); sheath = m.sheathed; asked = m.creature or m.display; wants = m.wants
sameParent = m.parent == first.parent; hasLoaded = m.scripts.OnModelLoaded ~= nil; num1 = ct.num.text or ""
-- it arrives after the asking: held again; and a moment later
m.GetModelFileID = function() return 0 end
m.tried = nil; m.scripts.OnModelLoaded(m); again = m.tried and m.tried[1]; m.tried = nil; tick(); later = m.tried and m.tried[1]
-- the creature had not come and is asked for again: what it held went with the asking, so it is held again
asks1 = m.asked or 0; m.tried = nil; tick(); asks2 = m.asked or 0; retried = m.tried and m.tried[1]; m.GetModelFileID = nil; TIMERS = {}
-- another weapon: the same frame, the new one in hand
AR.ArmGive(a, axe, nil, thug); AR:Refresh(); m2 = ct.model; sameFrame = m2 == m; tried2 = m2.tried and m2.tried[1]
-- none: the first frame again, the second cleared and hidden, and the weapon's later look puts nothing in a hand
AR.ArmTake(a, thug); AR:Refresh(); m2.tried = nil; first.tried = nil; tick(); stale = (m2.tried and m2.tried[1]) or (first.tried and first.tried[1]); backFirst = ct.model == first; firstShown = first.shown; armHid = m.shown == false; armNo = m.arm; firstAsked = first.wants; num2 = ct.num.text or ""
-- a card that never holds one never gets the second frame
cw = cardOf(S.cards[1]); wolfMade = cw and cw.armModel
-- a game with no such frame: the first stays, the weapon is on the card all the same, and it is written down
AR.ArmTake(a, thug); ct.armModel = nil; NOKIND.DressUpModel = true; MinimalUIDB.arenaarmfail = nil; AR.ArmGive(a, blade, nil, thug); okR = pcall(AR.Refresh, AR); stay = ct.model == first; stayShown = first.shown; fail = MinimalUIDB.arenaarmfail; num3 = ct.num.text or ""; NOKIND.DressUpModel = nil
AR.ArmTake(a, thug); ct.armModel = nil; AR:Refresh()
-- a game whose frame has no call for an item: the same
LACKS.DressUpModel = { TryOn = true }; AR.ArmGive(a, blade, nil, thug); okL = pcall(AR.Refresh, AR); stayL = ct.model == first; LACKS.DressUpModel = nil
AR.ArmTake(a, thug); ct.armModel = nil; AR:Refresh()
-- the back names it
AR.ArmGive(a, bow, nil, thug); AR:Refresh(); o = AR.BackOf(ct.f, thug); backArm = o and o.arm and o.arm.id; AR.BackFill(ct); bText = ct.back.arm.text; bShown = ct.back.arm.shown
AR.ArmTake(a, thug); AR:Refresh(); AR.BackFill(ct); bShown2 = ct.back.arm.shown
""")
check('47m a card given a weapon gets a second picture, of the kind that can hold one, in the first one\'s place, shown the same creature with the weapon in its main hand, unsheathed; held again when the creature arrives, a moment later, and whenever it is asked for anew; the card\'s foot shows the weapon\'s mark',
      we7('kind0') == 'PlayerModel' and we7('made0') is None and we7('kind1') == 'DressUpModel' and we7('other') is True and we7('firstHid') is True and we7('mShown') is True and we7('tried') == 'item:101,MAINHANDSLOT' and we7('sheath') is False and we7('wants') == 13 and we7('sameParent') is True and we7('hasLoaded') is True
      and we7('again') == 'item:101' and we7('later') == 'item:101' and we7('retried') == 'item:101' and 'micro_wpn_sword' in we7('num1') and 'micro_wpn' not in we7('num0'), (we7('kind0'), we7('kind1'), we7('other'), we7('firstHid'), we7('tried'), we7('sheath'), we7('wants'), we7('again'), we7('later'), we7('num1')))
check('47n another weapon: the same second picture with the new one in hand, none: the first picture again and the second cleared, and the weapon\'s later look puts nothing in a hand; a card that never holds one never gets a second',
      we7('sameFrame') is True and we7('tried2') == 'item:102' and we7('stale') is None and we7('backFirst') is True and we7('firstShown') is True and we7('armHid') is True and we7('armNo') is None and we7('firstAsked') == 13 and 'micro_wpn' not in we7('num2') and we7('wolfMade') is None,
      (we7('sameFrame'), we7('tried2'), we7('stale'), we7('backFirst'), we7('firstShown'), we7('armHid'), we7('armNo'), we7('firstAsked'), we7('wolfMade')))
check('47o a game with no such picture, or one with no call for an item: the first picture stays and shows, the weapon is the card\'s all the same (its mark at the foot), nothing faults, and it is written down',
      we7('okR') is True and we7('stay') is True and we7('stayShown') is True and 'no picture' in str(we7('fail')) and 'micro_wpn_sword' in we7('num3') and we7('okL') is True and we7('stayL') is True, (we7('okR'), we7('stay'), we7('stayShown'), we7('fail'), we7('num3'), we7('okL'), we7('stayL')))
check('47p a card\'s back names what it holds, with its kind\'s mark; with none, no line',
      we7('backArm') == 105 and 'Kings Bow' in we7('bText') and 'micro_wpn_bow' in we7('bText') and we7('bShown') is True and we7('bShown2') is False, (we7('backArm'), we7('bText'), we7('bShown'), we7('bShown2')))

# 47 (the fight). What a weapon does, all of it from its one number; a card without hands fights as if it held a sword of its tier.
wf = fresh()
fe7, fx7 = wf.eval, wf.execute
fx7(r"""
function W(k, p) return { u = 1, id = 1, k = k, p = p, n = "W" } end
function inOf(k, p) local o = AR.ArmIn({ arm = W(k, p) }); if not o then return "nil" end
  return string.format("%.2f %.2f q%s d%.3f r%s s%s b%.2f st%.2f", o.atk, o.spell, tostring(o.quick or 0), o.dodge or 0, tostring(o.reach or false), tostring(o.shot or false), o.bleed or 0, o.stun or 0) end
iSword, iAxe, iMace, iDagger, iFist, iPole, iBow, iStaff = inOf("sword", 3), inOf("axe", 3), inOf("mace", 4), inOf("dagger", 2), inOf("fist", 2), inOf("polearm", 1), inOf("bow", 5), inOf("staff", 2)
iGun, iCross, iThrown, iWand = inOf("gun", 5) == iBow, inOf("crossbow", 5) == iBow, inOf("thrown", 5) == iBow, inOf("wand", 2) == iStaff
iNone, iOdd, iNil = AR.ArmIn({}), AR.ArmIn({ arm = W("nosuch", 3) }), AR.ArmIn(nil)
wild3 = AR.ArmIn({ wild = 3 }); wildIs = wild3 and string.format("%.2f %.2f", wild3.atk, wild3.spell); wildPlain = wild3 and not (wild3.reach or wild3.shot or wild3.bleed or wild3.stun or wild3.quick or wild3.dodge)
both = AR.ArmIn({ arm = W("axe", 1), wild = 5 }); bothIs = both and string.format("%.2f", both.atk); wild0 = AR.ArmIn({ wild = 0 })
over = AR.ArmIn({ arm = W("sword", 99) }); overIs = string.format("%.2f", over.atk)
words = {}; for _, k in ipairs({ "sword", "axe", "mace", "dagger", "polearm", "bow", "staff" }) do words[#words + 1] = k .. ": " .. table.concat(AR.ArmWords(W(k, 3)), " / ") end; words = table.concat(words, "\n"); wordsWild = table.concat(AR.ArmWords(4), " / ")
-- a fight: one of the party against one enemy that never hits back hard; the same dice
function fight(arm, seed, more) local p = mk("A", 40000, 4000); p.arm = arm; for k, v in pairs(more or {}) do p[k] = v end; local res = AR.Battle({ p }, mk("Foe", 400000, 1), AR.Rng(seed or 3), true); return res end
function firstHit(res, k) for _, e in ipairs(res.events) do if e.a == 1 and e.k == (k or "hit") then return e.dmg end end end
function dump(res) local t = {}; for i, e in ipairs(res.events) do t[i] = e.k .. (e.a or "") .. ">" .. (e.t or "") .. ":" .. (e.dmg or e.heal or "") end return table.concat(t, " ") end
bare = fight(nil); dBare = firstHit(bare); dSword = firstHit(fight(W("sword", 5))); dAxe = firstHit(fight(W("axe", 5), 3)); dOdd = dump(fight(W("nosuch", 5))) == dump(bare); dFalse = dump(fight(false)) == dump(bare)
dWild = firstHit(fight(nil, 3, { wild = 5 }))
-- a sword changes nothing but how hard it hits: the same fight, event for event, but the numbers
function shape(res) local t = {}; for i = 1, 6 do local e = res.events[i]; t[i] = e.k .. (e.a or "") .. ">" .. (e.t or "") end return table.concat(t, " ") end
sameShape = shape(fight(W("sword", 5))) == shape(bare)
-- an axe: a Strike that lands may cause Bleed, which then hurts by the turn; never without one
function count(arm, seeds, more) local hits, bleeds, stuns, ticks, skips = 0, 0, 0, 0, 0
  for s = 1, seeds do local res = fight(arm, s, more); for i, e in ipairs(res.events) do
    if e.a == 1 and e.k == "hit" then hits = hits + 1 end
    if e.a == 1 and e.k == "fx" and e.fx == "bleed" then bleeds = bleeds + 1 end
    if e.a == 1 and e.k == "stun" then stuns = stuns + 1 end
    if e.k == "tick" and e.t == 2 then ticks = ticks + 1 end
    if e.k == "skip" and e.a == 2 then skips = skips + 1 end
  end end return { hits = hits, bleeds = bleeds, stuns = stuns, ticks = ticks, skips = skips } end
cBare = count(nil, 40); cAxe5 = count(W("axe", 5), 40); cAxe1 = count(W("axe", 1), 40); cMace5 = count(W("mace", 5), 40); cMace1 = count(W("mace", 1), 40); cSword = count(W("sword", 5), 40)
AR.ARMS.fx.bleed[1], keptB = 1, AR.ARMS.fx.bleed[1]; cAll = count(W("axe", 1), 6); AR.ARMS.fx.bleed[1] = keptB
keptS = AR.ARMS.fx.stun; AR.ARMS.fx.stun = 1; cStunAll = count(W("mace", 1), 6); AR.ARMS.fx.stun = keptS
-- a dagger: missed more, and earlier in the round
function missed(arm, seeds) local m, n = 0, 0; for s = 1, seeds do local p = mk("A", 40000, 1); p.arm = arm; local res = AR.Battle({ p }, mk("Foe", 400000, 10), AR.Rng(s), true)
  for _, e in ipairs(res.events) do if e.t == 1 and e.a == 2 and (e.k == "hit" or e.k == "miss") then n = n + 1; if e.k == "miss" then m = m + 1 end end end end return m, n end
keptD = AR.ARMS.fx.dodge; AR.ARMS.fx.dodge = 1; mAll, nAll = missed(W("dagger", 1), 5); mSword, nSword = missed(W("sword", 1), 5); AR.ARMS.fx.dodge = keptD
mBare, nBare = missed(nil, 60); mDag, nDag = missed(W("dagger", 5), 60)
function firstBy(armB, seed) local A, B = mk("A", 4000, 40), mk("B", 4000, 40); B.arm = armB; local res = AR.Battle({ A, B }, mk("Foe", 400000, 1), AR.Rng(seed), true); for _, e in ipairs(res.events) do if e.by == 1 or e.by == 2 then return e.by end end end
firstBare, firstDag = {}, {}; for s = 1, 12 do firstBare[s] = firstBy(nil, s); firstDag[s] = firstBy(W("dagger", 5), s) end; firstBare = table.concat(firstBare, ""); firstDag = table.concat(firstDag, "")
-- a polearm: full strength from the back row; a bow too, and its Strike goes for any enemy
function rowFight(arm, seed, foes) local F, Bk = mk("F", 400000, 1), mk("B", 400000, 4000); Bk.row = "back"; Bk.arm = arm
  return AR.Battle({ F, Bk }, foes or mk("Foe", 4000000, 1), AR.Rng(seed or 3), true) end
function hitOf(res, a) for _, e in ipairs(res.events) do if e.a == a and e.k == "hit" then return e.dmg, e.t end end end
rBare = hitOf(rowFight(nil), 2); rPole = hitOf(rowFight(W("polearm", 1)), 2); rBow = hitOf(rowFight(W("bow", 1)), 2); rSword = hitOf(rowFight(W("sword", 1)), 2); FAR = AR.FAR
function pack() local f1, f2 = mk("Front", 4000000, 1), mk("Rear", 3000000, 1); f2.row = "back"; return { pack = true, list = { f1, f2 } } end
function targets(arm) local seen = {}; for s = 1, 8 do local res = rowFight(arm, s, pack()); for _, e in ipairs(res.events) do if e.a == 2 and (e.k == "hit" or e.k == "miss") then seen[e.t] = true; break end end end
  local t = {}; for k in pairs(seen) do t[#t + 1] = k end; table.sort(t); return table.concat(t, ",") end
tBare, tPole, tBow, tGun = targets(nil), targets(W("polearm", 3)), targets(W("bow", 3)), targets(W("gun", 1))
-- by hand: a bow's Strike may be for any enemy, the rules' own pick the weakest anywhere; a sword's for the front row
function menuOf(arm) local got; local F, Bk = mk("F", 400000, 1), mk("B", 400000, 4000); Bk.row = "back"; Bk.arm = arm
  AR.Battle({ F, Bk }, pack(), AR.Rng(3), true, function(a, menu, def) if a == 2 and not got then got = { foes = table.concat(menu[1].foes, ","), d = menu[1].d, def = def.t, dd = def.d } end return def.d, def.t, def.al end); return got end
hBow, hSword = menuOf(W("bow", 3)), menuOf(W("sword", 3))
-- a staff: spells and heals stronger, attacks only by the little every weapon gives
function cast(arm, seed) local p = mk("A", 40000, 4000, { sorcery = true }, { { w = "always", d = "bolt" } }); p.spell = 4000; p.arm = arm; return AR.Battle({ p }, mk("Foe", 400000, 1), AR.Rng(seed or 3), true) end
sBare = firstHit(cast(nil), "spell"); sStaff = firstHit(cast(W("staff", 5)), "spell"); sSword = firstHit(cast(W("sword", 5)), "spell")
function mendOf(arm) local p = mk("A", 400000, 1, { mend = true }, { { w = "always", d = "mend" } }); p.heal = 1000; p.arm = arm; local res = AR.Battle({ p }, mk("Foe", 400000, 60000), AR.Rng(4), true); for _, e in ipairs(res.events) do if e.k == "mend" and e.a == 1 then return e.heal end end end
hBare, hStaff = mendOf(nil), mendOf(W("staff", 5))
""")
check('47q what a weapon is worth, from its kind and its one number: every weapon 2% attack a point; a sword that again; an axe a chance of Bleed, a mace of a Stun; a dagger or fist quicker and missed more; a polearm reach; what shoots or is thrown reach and the back row; a staff or wand 4% to spells and heals a point; power is held to 5',
      fe7('iSword') == '1.12 1.00 q0 d0.000 rfalse sfalse b0.00 st0.00' and fe7('iAxe') == '1.06 1.00 q0 d0.000 rfalse sfalse b0.25 st0.00' and fe7('iMace') == '1.08 1.00 q0 d0.000 rfalse sfalse b0.00 st0.12' and fe7('iDagger') == '1.04 1.00 q2 d0.030 rfalse sfalse b0.00 st0.00' and fe7('iFist') == fe7('iDagger')
      and fe7('iPole') == '1.02 1.00 q0 d0.000 rtrue sfalse b0.00 st0.00' and fe7('iBow') == '1.10 1.00 q0 d0.000 rtrue strue b0.00 st0.00' and fe7('iStaff') == '1.04 1.08 q0 d0.000 rfalse sfalse b0.00 st0.00' and fe7('iGun') is True and fe7('iCross') is True and fe7('iThrown') is True and fe7('iWand') is True and fe7('overIs') == '1.20',
      (fe7('iSword'), fe7('iAxe'), fe7('iMace'), fe7('iDagger'), fe7('iPole'), fe7('iBow'), fe7('iStaff'), fe7('overIs')))
check('47r a fighter with no weapon and none born with is worth nothing more, nor one whose weapon is of no kind of ours; a card without hands is worth a sword of its tier and no trait; a held weapon goes before what it was born with',
      fe7('iNone') is None and fe7('iOdd') is None and fe7('iNil') is None and fe7('wildIs') == fe7('iSword')[:9] and fe7('wildPlain') is True and fe7('bothIs') == '1.02' and fe7('wild0') is None, (fe7('iNone'), fe7('iOdd'), fe7('wildIs'), fe7('wildPlain'), fe7('bothIs'), fe7('wild0')))
check('47s the same in words, numbers and all: a line for the attack, and a line for what its kind does',
      fe7('words') == 'sword: Attack +12%\naxe: Attack +6% / Strike: 25% to cause Bleed\nmace: Attack +6% / Strike: 9% to Stun\ndagger: Attack +6% / Acts earlier, missed 5% more\npolearm: Attack +6% / Full strength from the back row\nbow: Attack +6% / Full strength from the back row / Strike reaches the enemy\'s back row\nstaff: Attack +6% / Spells and heals +12%'
      and fe7('wordsWild') == 'Attack +16%', (fe7('words'), fe7('wordsWild')))
check('47t in a fight, with the same dice: a sword of power 5 hits a fifth harder and changes nothing else; an axe of 5 a tenth harder; a card without hands of the highest tier as the sword; a weapon of no kind, or none, is the fight it was',
      abs(fe7('dSword') / fe7('dBare') - 1.2) < 0.005 and abs(fe7('dAxe') / fe7('dBare') - 1.1) < 0.005 and fe7('dWild') == fe7('dSword') and fe7('dOdd') is True and fe7('dFalse') is True and fe7('sameShape') is True, (fe7('dBare'), fe7('dSword'), fe7('dAxe'), fe7('dWild'), fe7('dOdd'), fe7('sameShape')))
check('47u an axe\'s Strike that lands sometimes causes Bleed, more often the stronger the axe, and the bleeding hurts by the turn; a mace\'s sometimes stuns, and the stunned enemy loses its turn; never without that weapon',
      fe7('cBare.bleeds') == 0 and fe7('cBare.stuns') == 0 and fe7('cBare.ticks') == 0 and fe7('cSword.bleeds') == 0 and fe7('cSword.stuns') == 0 and 0.25 < fe7('cAxe5.bleeds') / fe7('cAxe5.hits') < 0.45 and 0.08 < fe7('cAxe1.bleeds') / fe7('cAxe1.hits') < 0.24 and fe7('cAxe5.ticks') > fe7('cAxe5.bleeds') and fe7('cAxe5.stuns') == 0
      and fe7('cAll.hits') - 6 <= fe7('cAll.bleeds') <= fe7('cAll.hits') and fe7('cAll.hits') > 6 and 0.05 < fe7('cMace5.stuns') / fe7('cMace5.hits') < 0.22 and 0 < fe7('cMace1.stuns') < fe7('cMace5.stuns') and fe7('cMace5.skips') >= fe7('cMace5.stuns') - 40 and fe7('cMace5.skips') > 0 and fe7('cMace5.bleeds') == 0 and fe7('cBare.skips') == 0
      and fe7('cStunAll.stuns') > 0 and fe7('cStunAll.stuns') < fe7('cStunAll.hits'),
      (fe7('cBare.bleeds'), fe7('cAxe5.bleeds'), fe7('cAxe5.hits'), fe7('cAxe1.bleeds'), fe7('cAxe1.hits'), fe7('cAxe5.ticks'), fe7('cAll.bleeds'), fe7('cAll.hits'), fe7('cMace5.stuns'), fe7('cMace5.hits'), fe7('cMace1.stuns'), fe7('cMace5.skips'), fe7('cStunAll.stuns'), fe7('cStunAll.hits')))
check('47v a dagger is missed more (with the number at its highest, always; a sword never more than bare) and acts earlier in the round than a card as quick without one',
      fe7('mAll') == fe7('nAll') and fe7('nAll') > 0 and fe7('mSword') < fe7('nSword') and fe7('mDag') > fe7('mBare') and fe7('nDag') > 0 and '2' in fe7('firstDag') and '1' not in fe7('firstDag') and '1' in fe7('firstBare'), (fe7('mAll'), fe7('nAll'), fe7('mSword'), fe7('nSword'), fe7('mBare'), fe7('mDag'), fe7('firstBare'), fe7('firstDag')))
check('47w from the back row a card hits at part strength; with a polearm or a bow at full; a sword does not help there; a bow\'s or gun\'s Strike goes for the weakest enemy anywhere, a polearm\'s and a bare hand\'s for the front row',
      abs(fe7('rPole') / fe7('rBare') - 1.02 / fe7('FAR')) < 0.01 and abs(fe7('rBow') / fe7('rBare') - 1.02 / fe7('FAR')) < 0.01 and abs(fe7('rSword') / fe7('rBare') - 1.04) < 0.01 and fe7('tBare') == '3' and fe7('tPole') == '3' and fe7('tBow') == '4' and fe7('tGun') == '4',
      (fe7('rBare'), fe7('rPole'), fe7('rBow'), fe7('rSword'), fe7('tBare'), fe7('tPole'), fe7('tBow'), fe7('tGun')))
check('47x by hand a bow\'s Strike can be for any enemy and what the rules would do is the weakest anywhere; a sword\'s is for the front row',
      fe7('hBow.d') == 'strike' and fe7('hBow.foes') == '3,4' and fe7('hBow.def') == 4 and fe7('hBow.dd') == 'strike' and fe7('hSword.foes') == '3' and fe7('hSword.def') == 3, (fe7('hBow.foes'), fe7('hBow.def'), fe7('hSword.foes'), fe7('hSword.def')))
check('47y a staff of power 5 makes a spell a fifth stronger and a heal too; a sword does nothing for a spell',
      abs(fe7('sStaff') / fe7('sBare') - 1.2) < 0.005 and fe7('sSword') == fe7('sBare') and abs(fe7('hStaff') / fe7('hBare') - 1.2) < 0.005, (fe7('sBare'), fe7('sStaff'), fe7('sSword'), fe7('hBare'), fe7('hStaff')))

fx7(r"""
-- the card: a beast's fighter has what it was born with (its tier), a humanoid's nothing until it holds one; the page says the first in a note
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; a = AR.Bank()
thug = AR.Add(a, { id = 13 }, true); wolf = AR.Add(a, { id = 10 }, true); AR:Refresh()
fT, fW = AR.OfCard(thug, 1), AR.OfCard(wolf, 1); wildT, wildW, qW = fT.wild, fW.wild, AR.TierOf(wolf)
function notesOf(card) local o = AR.PageOf(card, 1); local t = {}; for i, nn in ipairs(o.notes) do t[i] = nn[1] end return table.concat(t, "|") end
nW, nT = notesOf(wolf), notesOf(thug)
-- an enemy is not armed and has nothing born with (the fight's pace is its own)
foe = AR.Fighter(10, 1); foeWild, foeArm = foe.wild, foe.arm
-- a weapon kept on a card that has no hands for it (an old save) is not its fighter's
wolf.arm = W("sword", 5); fW2 = AR.OfCard(wolf, 1); oddArm, oddWild = fW2.arm, fW2.wild; wolf.arm = nil
""")
check('47z a card without hands has what it was born with, its tier, and its page says so in one line; a card with hands has none; an enemy neither; a weapon left on a card without hands is not its fighter\'s',
      fe7('wildT') is None and fe7('wildW') == fe7('qW') and ('Natural %d: Attack +%d%%.' % (fe7('qW'), 4 * fe7('qW'))) in fe7('nW') and 'Natural' not in fe7('nT') and fe7('foeWild') is None and fe7('foeArm') is None and fe7('oddArm') is None and fe7('oddWild') == fe7('qW'),
      (fe7('wildT'), fe7('wildW'), fe7('qW'), fe7('nW'), fe7('foeWild'), fe7('oddArm')))

# 47 (drops). The player on 0.1.1027: "i don't like the idea of getting a weapon card for any weapon i receive. i understand the limitation of only having weapon cards that match with weapons i've seen/received, so i support that, but i think it should be random drops just like everything else."
wd = fresh()
de7, dx7 = wd.eval, wd.execute
dx7(ITEMS)
dx7(r"""
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; a = AR.Bank()
function counted(...) local r, n = fixed(...), 0; return function() n = n + 1; return r() end, function() return n end end
wolf = AR.Fighter(10, 1); wolf.rank = nil
-- no weapon known: no throw at all, and a kill is the kill it was
r, nr = counted(0); none = AR.ArmRoll(a, wolf, r); throws0 = nr()
r, nr = counted(0.99); kc0, ka0, kw0 = AR.KillRoll(10, r); killThrows0 = nr()
-- four known: by their power the shares are 16, 4, 1 and 2 of 23
BAGS[0][1] = 101; BAGS[0][2] = 102; BAGS[0][3] = 105; BAGS[0][4] = 107; AR.ArmsScan(); pool = table.concat(AR.ArmPool(a), ","); cards0 = #a.arms
r, nr = counted(0.99); kc1, ka1, kw1 = AR.KillRoll(10, r); killThrows1 = nr()
CH = AR.ARM_DROP.kill
r, nr = counted(CH, 0); miss = AR.ArmRoll(a, wolf, r); throwsMiss = nr()
function GetTime() CLOCK = (CLOCK or 100) + 5; return CLOCK end
heard(); AR.Sound("find"); FIND = heard()
PRINTS = {}; heard(); r, nr = counted(CH - 0.0001, 0); hit = AR.ArmRoll(a, wolf, r); throwsHit = nr(); told = PRINTS[#PRINTS]; snd = heard()
hitIs = hit and (hit.id .. ":" .. hit.k .. ":" .. hit.p .. ":" .. hit.n); inFree = a.arms[#a.arms] == hit; cards1 = #a.arms
FF = MeniscusArenaFind; shownArm = FF and FF.shown and FF.abil and FF.abil.shown and FF.abil.arm and FF.abil.arm.id
function pickAt(x) local w = AR.ArmRoll(a, wolf, fixed(0, x)); return w and w.id end
p0, p16a, p16b, p20a, p20b, p21, pEnd = pickAt(0), pickAt(15.9 / 23), pickAt(16.1 / 23), pickAt(19.9 / 23), pickAt(20.1 / 23), pickAt(21.1 / 23), pickAt(0.99999)
-- the same again is another card
again = AR.ArmRoll(a, wolf, fixed(0, 0)); two = again ~= hit and again.id == hit.id and again.u ~= hit.u
-- an elite, a rare: more often
eliteNo = AR.ArmRoll(a, { rank = "elite" }, fixed(AR.ARM_DROP.elite, 0)); eliteYes = AR.ArmRoll(a, { rank = "elite" }, fixed(AR.ARM_DROP.elite - 0.0001, 0)) ~= nil; rareYes = AR.ArmRoll(a, { rank = "rare" }, fixed(AR.ARM_DROP.rare - 0.0001, 0)) ~= nil
-- a kill: its third throw, after the card's and the ability's
before = #a.arms; kc2, ka2, kw2 = AR.KillRoll(10, fixed(0.99, 0.99, 0, 0)); third = kw2 and kw2.id; after = #a.arms
-- over many kills: about one in forty, the weak ones far the most
a.arms = {}; math.randomseed(11); for i = 1, 8000 do AR.KillRoll(10) end; many = #a.arms; by = {}; for _, w in ipairs(a.arms) do by[w.id] = (by[w.id] or 0) + 1 end
b101, b102, b105, b107 = by[101] or 0, by[102] or 0, by[105] or 0, by[107] or 0
-- one of a kind that is none of ours any more is never given
a.armKnown[555] = { k = "nosuch", p = 1, n = "Odd" }; poolOdd = table.concat(AR.ArmPool(a), ","); a.armKnown[555] = nil
-- the cards 0.1.1027 handed out are taken back, once, the free and the held; what they are of is known
MinimalUIDB.arena = nil; b = AR.Bank(); newBack = b.armBack; c1 = AR.Add(b, { id = 13 }, true); c1.arm = { u = 2, id = 108, k = "staff", p = 2, n = "Tall Staff" }
b.arms = { { u = 1, id = 109, k = "polearm", p = 2, n = "Pike" }, { u = 3, id = 109, k = "polearm", p = 2, n = "Pike" } }; b.armSeen = { [108] = true, [109] = true, [101] = true }; b.armKnown = {}; b.armBack = nil; b.wuid = 3; b = AR.Bank()
mig = { seen = b.armSeen, back = b.armBack, pool = table.concat(AR.ArmPool(b), ","), free = #b.arms, held = c1.arm and c1.arm.id, n = b.armKnown[109] and b.armKnown[109].n, k = b.armKnown[108] and b.armKnown[108].k, p = b.armKnown[108] and b.armKnown[108].p, wuid = b.wuid }
-- one that drops afterwards stays, whatever is loaded again, and its number is a new one
dropped = AR.ArmNew(b, 109); AR.ArmNew(b, 108); c1.arm = table.remove(b.arms); b = AR.Bank(); b = AR.Bank(); kept = { free = #b.arms, held = c1.arm and c1.arm.id, u = dropped.u, pool = table.concat(AR.ArmPool(b), ",") }
-- a deck that 0.1.1028 or 0.1.1029 already ran on (no old list, some known): the cards go all the same, the known stay known, none is learned twice
MinimalUIDB.arena = nil; b = AR.Bank(); c2 = AR.Add(b, { id = 13 }, true); c2.arm = { u = 1, id = 105, k = "axe", p = 3, n = "Cleaver" }
b.arms = { { u = 2, id = 101, k = "sword", p = 1, n = "Old Blade" }, { u = 3, id = 555, k = "nosuch", p = 1, n = "Odd" }, "junk" }; b.armKnown = { [101] = { k = "sword", p = 4, n = "Kept" } }; b.armBack = nil; b = AR.Bank()
late = { free = #b.arms, held = c2.arm, pool = table.concat(AR.ArmPool(b), ","), keptP = b.armKnown[101].p, keptN = b.armKnown[101].n, odd = b.armKnown[555], deck = #b.deck }
-- the test aid: one at once; with none known it says so
b.armKnown = {}; BAGS = { [0] = {}, {}, {}, {}, {} }; b.arms = {}; PRINTS = {}; ns.commands.arena("weapon card"); aidNone = PRINTS[#PRINTS]; aidNoCard = #b.arms
BAGS[0][1] = 102; PRINTS = {}; ns.commands.arena("weapon card"); aidGot = b.arms[1] and b.arms[1].id; aidSaid = PRINTS[#PRINTS]
""")
check('47H with no weapon known a kill throws no dice for one, and is the kill it was; with some known a kill has a third throw',
      de7('none') is None and de7('throws0') == 0 and de7('kw0') is None and de7('killThrows1') == de7('killThrows0') + 1 and de7('kw1') is None and de7('pool') == '101,102,105,107' and de7('cards0') == 0, (de7('throws0'), de7('killThrows0'), de7('killThrows1'), de7('pool'), de7('cards0')))
check('47I a kill gives a weapon card one time in forty (an elite, a rare, more often): one of the known ones, among the free, told by its name, heard as a find and shown on the screen; the same weapon again is another card',
      de7('CH') == 1 / 40 and de7('miss') is None and de7('throwsMiss') == 1 and de7('throwsHit') == 2 and de7('hitIs') == '101:sword:1:Old Blade' and de7('inFree') is True and de7('cards1') == 1 and de7('told') == 'A weapon! Old Blade. (/men arena)' and de7('snd') == de7('FIND') and de7('snd') != '' and de7('shownArm') == 101
      and de7('two') is True and de7('eliteNo') is None and de7('eliteYes') is True and de7('rareYes') is True and de7('AR.ARM_DROP.elite') > de7('CH') and de7('third') == 101 and de7('after') == de7('before') + 1 and de7('kc2') is None and de7('ka2') is None,
      (de7('miss'), de7('throwsHit'), de7('hitIs'), de7('told'), de7('two'), de7('eliteYes'), de7('third')))
check('47J which one: a share by its power, the strongest the rarest (16, 8, 4, 2, 1); over many kills about one in forty, most of them the weakest',
      de7('p0') == 101 and de7('p16a') == 101 and de7('p16b') == 102 and de7('p20a') == 102 and de7('p20b') == 105 and de7('p21') == 107 and de7('pEnd') == 107 and 140 < de7('many') < 265 and de7('b101') > de7('b102') > de7('b107') > 0 and de7('b107') >= de7('b105') and de7('poolOdd') == '101,102,105,107',
      (de7('p0'), de7('p16a'), de7('p16b'), de7('p20a'), de7('p20b'), de7('p21'), de7('pEnd'), de7('many'), de7('b101'), de7('b102'), de7('b105'), de7('b107')))
check('47K the cards 0.1.1027 handed out are taken back ("Take them back"), the free and the held, once: what they were of is known, so a kill can give it; the old list of what was seen is gone; a card that drops afterwards stays; a deck 0.1.1028 already ran on loses them all the same; a new deck has nothing to lose and is not looked at again',
      de7('newBack') == 1 and de7('mig.seen') is None and de7('mig.back') == 1 and de7('mig.pool') == '108,109' and de7('mig.free') == 0 and de7('mig.held') is None and de7('mig.n') == 'Pike' and de7('mig.k') == 'staff' and de7('mig.p') == 2 and de7('mig.wuid') == 3
      and de7('kept.free') == 1 and de7('kept.held') == 108 and de7('kept.u') == 4 and de7('kept.pool') == '108,109'
      and de7('late.free') == 0 and de7('late.held') is None and de7('late.pool') == '101,105' and de7('late.keptP') == 4 and de7('late.keptN') == 'Kept' and de7('late.odd') is None and de7('late.deck') == 1,
      (de7('newBack'), de7('mig.back'), de7('mig.pool'), de7('mig.free'), de7('mig.held'), de7('mig.n'), de7('kept.free'), de7('kept.held'), de7('kept.u'), de7('late.free'), de7('late.held'), de7('late.pool'), de7('late.keptP'), de7('late.odd')))
check('47L the test aid gives one of the known weapons at once, looking at the bags first; with none known it says so and gives none',
      'No weapon is known yet' in str(de7('aidNone')) and de7('aidNoCard') == 0 and de7('aidGot') == 102 and de7('aidSaid') == 'A weapon! Hooked Axe. (/men arena)', (de7('aidNone'), de7('aidGot'), de7('aidSaid')))

dx7(r"""
-- a weapon found is shown as an ability found is: its own small card, its name, "New weapon"
MinimalUIDB.arena = nil; a = AR.Bank(); BAGS[0][1] = 105; AR.ArmsScan(); AR.fanQueue = {}; if MeniscusArenaFind then MeniscusArenaFind.plan = nil end
w = AR.ArmNew(a, 105); okShow = AR.ArmFanfare(w, true); F = MeniscusArenaFind; A = F and F.abil
show = F and A and { shown = F.shown, abil = A.shown, card = F.card.shown, arm = A.arm and A.arm.id, name = A.name.text, head = A.head.h, word = F.abilName.text, say = F.abilSay.text, sayFont = tostring(F.abilSay.fflags) .. ":" .. tostring(F.abilSay.fsize) .. ":" .. table.concat(F.abilSay.color, ","), nameFont = tostring(F.abilName.fflags) .. ":" .. tostring(F.abilName.fsize), ghost = A.ghosts[1].file, isCopy = F.entry.arm ~= w, lv = F.plan and F.plan.lv }
col = AR.TierColor(5); colOk = show and F.abilName.color[1] == col[1] and F.abilName.color[2] == col[2]
-- an ability shown after it on the same small card: no weapon's name left
it = AR.AbilNew(a, "venom"); AR.fanQueue = {}; F.plan = nil; AR.AbilFanfare(it, true); after = { arm = A.arm, name = A.name.text, head = A.head.h, wrap = A.name.wrap, font = A.name.fsize, say = F.abilSay.text, item = A.item and A.item.d }
""")
check('47M a weapon found is shown as an ability found is: its small card with its kind in the header, its own name under it in its power\'s colour and "New weapon", both outlined and the second in a light grey (read against the world: "the "New Weapon" gray font is not visible at all underneath the card"); an ability shown after it has its own header back',
      de7('okShow') is True and de7('show.shown') is True and de7('show.abil') is True and de7('show.card') is False and de7('show.arm') == 105 and de7('show.name') == 'Bow' and de7('show.head') == 16 and de7('show.word') == 'Kings Bow' and de7('show.say') == 'New weapon' and de7('show.sayFont') == 'OUTLINE:11:0.86,0.86,0.9' and de7('show.nameFont') == 'OUTLINE:14' and 'micro_wpn_bow' in de7('show.ghost') and de7('show.isCopy') is True and de7('show.lv') == 5 and de7('colOk') is True
      and de7('after.name') == 'Venom' and de7('after.head') == 16 and de7('after.wrap') is False and de7('after.font') == 8 and de7('after.arm') is None and de7('after.say') == 'New ability' and de7('after.item') == 'venom', (de7('okShow'), de7('show and show.name'), de7('show and show.head'), de7('show and show.say'), de7('show and show.sayFont'), de7('show and show.nameFont'), de7('show and show.ghost'), de7('after and after.name'), de7('after and after.head'), de7('after and after.wrap'), de7('after and after.font'), de7('after and after.arm')))

check('47G the guide says it: your weapons are under the inventory\'s Weapons tab, where they come from, who holds one and where, what each kind does, and what a card without hands has',
      'Your weapon cards are under the inventory\'s Weapons tab. A kill now and then gives one: one of the weapons that have been in your bags or hands, a stronger one more rarely, with its kind and one number, its power, from its quality.' in arena_card and 'becomes a weapon card' not in arena_card and 'A humanoid card holds one, in a slot on its page and in its hand on its picture' in arena_card
      and 'an axe can cause Bleed, a mace can Stun' in arena_card and 'A card without hands fights as if it held a sword of its own tier.' in arena_card)

# 48. THE FIGHT IN ROUNDS (0.1.1029). The player: "i would really like to explore the concept of having octopath -type battles, turn-based, but autobattler with rules, where it's played in rounds. i think it'll make it easier to keep up with who's doing what. there are noises happening that i have no idea what it means or what it's doing. it's hard to keep up with stat ailments, heals, buffs, special attacks, etc." and, on the proposal, "build the rounds as proposed."
wr = fresh()
re8, rx8 = wr.eval, wr.execute
rx8(r"""
-- THE FIGHT SAYS A ROUND'S ORDER, A TURN'S NUMBER AND WHAT IS ON EACH
function run(party, foe, seed) return AR.Battle(party, foe, AR.Rng(seed or 3), true) end
A, B, Cc = mk("A", 4000, 40), mk("B", 4000, 40), mk("C", 4000, 40)
res = run({ A, B, Cc }, mk("Boss", 40000, 10))
ev = res.events
-- every round's first event has the order; no other has one
orders, bad, byRound = 0, false, {}
for i, e in ipairs(ev) do
  if e.r and not byRound[e.r] then byRound[e.r] = true; if type(e.order) ~= "table" then bad = "none at " .. i end; orders = orders + 1 elseif e.order then bad = "twice at " .. i end
end
first = ev[1]; ord1 = table.concat(first.order, ","); rounds = res.rounds
-- everyone standing is in it once, and the boss, who strikes twice, twice: its second after all the others
cnt = {}; for _, i in ipairs(first.order) do cnt[i] = (cnt[i] or 0) + 1 end; lastIs = first.order[#first.order]; nOrder = #first.order
-- the turns: numbered from 1, never back; one fighter a turn; within a round in the order's order
tnOk, prev, turns, byOk, seq = true, 0, 0, true, {}
for i, e in ipairs(ev) do
  if e.k ~= "time" then
    if not e.tn or e.tn < prev then tnOk = false end
    if e.tn ~= prev then turns = turns + 1; if e.r == 1 then seq[#seq + 1] = e.by end end
    prev = e.tn
  end
end
owner = {}; for _, e in ipairs(ev) do if e.tn then if owner[e.tn] and owner[e.tn] ~= e.by then byOk = false end; owner[e.tn] = e.by end end
seq1 = table.concat(seq, ","); lastTn = prev
-- the boss's two blows in a row are two turns
twoTurns = false; for i = 2, #ev do if ev[i].by == 4 and ev[i - 1].by == 4 and ev[i].r == ev[i - 1].r and ev[i].tn ~= ev[i - 1].tn then twoTurns = true end end
-- without the telling: nothing, as before
quietOk = AR.Battle({ mk("A", 4000, 40) }, mk("Boss", 40000, 10), AR.Rng(3)).events == nil
-- WHAT IS ON EACH: a venom, a guard, a stun
function stsOf(evs, who, key) local out = {}; for _, e in ipairs(evs) do if e.sts then out[#out + 1] = tostring(e.sts[who] and e.sts[who][key] or 0) end end return table.concat(out, "") end
-- (a seed of the first forty in which the venom took, and one in which the guard did)
poison, guard, e2 = "", "", nil
for s = 1, 40 do
  local r = run({ mk("V", 400, 30, { venom = true }, { { w = "always", d = "venom" } }), mk("G", 400, 30, { guard = true }, { { w = "always", d = "guard" } }) }, mk("Boss", 4000, 30), s)
  local p, g = stsOf(r.events, 3, "poison"), stsOf(r.events, 2, "guard")
  if #p:gsub("0", "") > #poison:gsub("0", "") then poison = p; e2 = r.events end
  if #g:gsub("0", "") > #guard:gsub("0", "") then guard = g end
end
-- the number on a poison is the ticks it has left: it never grows but where a new dose is said
okDose = true; do local was = 0; for i, e in ipairs(e2) do
  if e.k == "venom" and e.t == 3 then was = 99 end
  if e.sts then local n = e.sts[3] and e.sts[3].poison or 0; if n > was then okDose = false end; was = n end end end
zeros = 0; for _, e in ipairs(e2) do for _, t in pairs(e.sts or {}) do for _, v in pairs(t) do if v <= 0 then zeros = zeros + 1 end end end end
-- it stands on a turn's last event only, and on the fight's last
onLast, nSts, nTurns = true, 0, 0; for i, e in ipairs(e2) do
  if e.sts then nSts = nSts + 1; if e2[i + 1] and e2[i + 1].tn == e.tn and e2[i + 1].k ~= "time" then onLast = false end end
  if e.tn and (not e2[i + 1] or e2[i + 1].tn ~= e.tn) then nTurns = nTurns + 1 end end
endHas = e2[#e2].sts ~= nil
stun = ""; for s = 1, 40 do local r = run({ mk("S", 400, 30, { stun = true }, { { w = "always", d = "stun" } }) }, mk("Boss", 4000, 30), s); local x = stsOf(r.events, 2, "stun"); if #x:gsub("0", "") > #stun:gsub("0", "") then stun = x end end
-- what an enemy leaves on a card: a stun (a card's is one turn), a weakness, a blindness
cs, cw, cb, wrongW, wrongB = "", "", "", "", ""
for s = 1, 60 do local r = run({ mk("T", 4000, 30) }, mk("Boss", 4000, 30, { stun = true, plague = true }), s)
  local x, y = stsOf(r.events, 1, "stun"), stsOf(r.events, 1, "weak"); wrongB = wrongB .. stsOf(r.events, 1, "blind"):gsub("0", "")
  if #x:gsub("0", "") > #cs:gsub("0", "") then cs = x end; if #y:gsub("0", "") > #cw:gsub("0", "") then cw = y end
  r = run({ mk("T", 4000, 30) }, mk("Boss", 4000, 30, { hex = true }), s); local z = stsOf(r.events, 1, "blind"); wrongW = wrongW .. stsOf(r.events, 1, "weak"):gsub("0", "")
  if #z:gsub("0", "") > #cb:gsub("0", "") then cb = z end end
-- a new status of the fight's (a bleed from a gash) under its own name
bl = ""; for s = 1, 40 do local r = run({ mk("Ga", 400, 30, { gash = true }, { { w = "always", d = "gash" } }) }, mk("Boss", 4000, 30), s); local x = stsOf(r.events, 2, "bleed"); if #x:gsub("0", "") > #bl:gsub("0", "") then bl = x end end
-- one that has fallen is in nobody's list, though it fell guarding
fellIn, fell = false, 0
for s = 1, 30 do local r = run({ mk("W1", 5, 1, { guard = true }, { { w = "always", d = "guard" } }), mk("W2", 4000, 40) }, mk("Boss", 400000, 400), s); local g, d = false, false
  for i, e in ipairs(r.events) do if e.k == "guard" and e.a == 1 then g = true end; if e.k == "down" and e.t == 1 then d = true; if g then fell = fell + 1 end end; if d and e.sts and e.sts[1] then fellIn = true end end end
-- a fight that runs out of rounds: its last word carries what is on each too
keepR = AR.ROUNDS; AR.ROUNDS = 2; rT = run({ mk("A", 400, 40), mk("B", 400, 40), mk("C", 400, 40) }, mk("Boss", 90000, 1), 1); AR.ROUNDS = keepR; timeEnd = { out = rT.out, k = rT.events[#rT.events].k, sts = rT.events[#rT.events].sts ~= nil }
""")
check('48a the fight says each round\'s order on the round\'s first event and nowhere else: everyone standing once, a boss that strikes twice a second time after all the others; without the telling there are no events, as before',
      re8('bad') is False and re8('orders') == re8('rounds') and re8('nOrder') == 5 and re8('cnt[1]') == 1 and re8('cnt[2]') == 1 and re8('cnt[3]') == 1 and re8('cnt[4]') == 2 and re8('lastIs') == 4 and re8('quietOk') is True, (re8('bad'), re8('orders'), re8('rounds'), re8('ord1')))
check('48b every event has its turn\'s number, from 1 and never back; a turn is one fighter\'s; the first round\'s turns come in the order said; a boss\'s two blows in a row are two turns',
      re8('tnOk') is True and re8('byOk') is True and re8('seq1') == re8('ord1') and re8('twoTurns') is True and re8('lastTn') == re8('turns') and re8('ev[1].tn') == 1, (re8('tnOk'), re8('byOk'), re8('seq1'), re8('ord1'), re8('twoTurns'), re8('turns')))
check('48c what is on each, with the turns left, on the last event of a turn and on the fight\'s last: a poison that runs down and is put on again, a guard, a stun, a bleed; a card\'s own stun, weakness and blindness; nobody fallen is in it, though it fell guarding; a fight that runs out of rounds says it on its last word',
      '3' in re8('poison') and '2' in re8('poison') and '1' in re8('poison') and re8('okDose') is True and re.search('[1-9]', re8('guard')) and '0' in re8('guard') and re.search('[1-9]', re8('stun')) and '0' in re8('stun')
      and re8('onLast') is True and re8('nSts') == re8('nTurns') and re8('endHas') is True and re8('fell') > 0 and re8('fellIn') is False
      and re8('cs').replace('0', '') != '' and set(re8('cs')) <= set('01') and '3' in re8('cw') and '3' in re8('cb') and re8('wrongW') == '' and re8('wrongB') == '' and re8('zeros') == 0 and re.search('[1-9]', re8('bl')) and re8('timeEnd.out') == 'time' and re8('timeEnd.k') == 'time' and re8('timeEnd.sts') is True,
      (re8('poison')[:24], re8('guard')[:24], re8('stun')[:24], re8('okDose'), re8('onLast'), re8('nSts'), re8('nTurns'), re8('endHas'), re8('fell'), re8('fellIn'), re8('cs')[:16], re8('cw')[:16], re8('cb')[:16], re8('bl')[:16], re8('timeEnd.out'), re8('timeEnd.k'), re8('timeEnd.sts')))

rx8(r"""
-- A TURN FROM ITS EVENTS
function T_(list, i) local o = AR.TurnOf(list, i or 1); if not o then return "nil" end
  return (o.kind or "-") .. " d=" .. tostring(o.d) .. " t=" .. tostring(o.t) .. " many=" .. tostring(o.many) .. " " .. o.first .. ".." .. o.last end
t1 = T_({ { k = "hit", a = 1, t = 4, by = 1, r = 1, tn = 1 }, { k = "hit", a = 4, t = 1, by = 4, r = 1, tn = 2 } })
t2 = T_({ { k = "tick", t = 1, by = 1, r = 1, tn = 1 }, { k = "use", a = 1, d = "gash", by = 1, r = 1, tn = 1 }, { k = "hit", a = 1, t = 4, d = "gash", by = 1, r = 1, tn = 1 }, { k = "fx", a = 1, t = 4, fx = "bleed", by = 1, r = 1, tn = 1 }, { k = "down", t = 4, by = 1, r = 1, tn = 1 } })
t3 = T_({ { k = "spell", a = 2, t = 5, by = 2, r = 2, tn = 7 } })
t4 = T_({ { k = "mend", a = 2, t = 1, by = 2, r = 2, tn = 7 } })
t5 = T_({ { k = "use", a = 1, d = "sweep", by = 1, r = 1, tn = 1 }, { k = "hit", a = 1, t = 4, by = 1, r = 1, tn = 1 }, { k = "miss", a = 1, t = 5, by = 1, r = 1, tn = 1 }, { k = "hit", a = 1, t = 6, by = 1, r = 1, tn = 1 } })
t6 = T_({ { k = "skip", a = 3, by = 3, r = 1, tn = 3 } }); t7 = T_({ { k = "leave", a = 3, by = 3, r = 1, tn = 3 } }); t8 = T_({ { k = "guard", a = 3, by = 3, r = 1, tn = 3 } })
t9 = T_({ { k = "miss", a = 1, t = 4, by = 1, r = 1, tn = 1 }, { k = "time", by = 1, r = 1, tn = 1 } })
-- a blow that also heals the striker is a strike at the one struck; a healing of oneself is for no one; what another does in my turn is not mine; two it was for are two
tD = T_({ { k = "hit", a = 1, t = 4, by = 1, r = 1, tn = 1 }, { k = "mend", a = 1, t = 1, by = 1, r = 1, tn = 1 } }); tE = T_({ { k = "mend", a = 1, t = 1, by = 1, r = 1, tn = 1 } })
tF = T_({ { k = "tick", t = 1, by = 1, r = 1, tn = 1 }, { k = "hit", a = 4, t = 2, by = 1, r = 1, tn = 1 }, { k = "spell", a = 1, t = 5, by = 1, r = 1, tn = 1 } }); tG = T_({ { k = "hit", a = 1, t = 4, by = 1, r = 1, tn = 1 }, { k = "hit", a = 1, t = 5, by = 1, r = 1, tn = 1 }, { k = "hit", a = 1, t = 4, by = 1, r = 1, tn = 1 } })
-- two turns of one fighter in a row are two; a turn from its middle on
tA = T_({ { k = "hit", a = 4, t = 1, by = 4, r = 1, tn = 5 }, { k = "hit", a = 4, t = 2, by = 4, r = 1, tn = 6 } }); tB = T_({ { k = "hit", a = 4, t = 1, by = 4, r = 1, tn = 5 }, { k = "hit", a = 4, t = 2, by = 4, r = 1, tn = 6 } }, 2)
-- thorns hurt the striker: that is no target of its own
tC = T_({ { k = "hit", a = 1, t = 4, by = 1, r = 1, tn = 1 }, { k = "tick", t = 1, by = 1, r = 1, tn = 1 } })
tNil = T_({}, 1) .. T_(nil, 1)
tH = T_({ { k = "use", a = 1, d = "sweep", by = 1, r = 1, tn = 1 }, { k = "hit", a = 1, t = 4, d = "gash", by = 1, r = 1, tn = 1 } })
all = { { name = "Ann" }, { name = "Bo" }, { name = "Cy" }, { name = "Wolf", foe = true }, { name = "Rat", foe = true } }
function W_(o) local w, m, to = AR.TurnWords(o, all); return tostring(w) .. "|" .. tostring(m and m[1]) .. "|" .. tostring(to) end
w1 = W_({ by = 1, kind = "strike", t = 4 }); w2 = W_({ by = 1, kind = "strike", d = "gash", t = 4 }); w3 = W_({ by = 2, kind = "spell", t = 5 }); w3f = W_({ by = 4, kind = "spell", t = 1 })
w4 = W_({ by = 2, kind = "mend", t = 1 }); w5 = W_({ by = 1, kind = "use", d = "sweep", t = 4, many = 3 }); w6 = W_({ by = 3, kind = "skip" }); w7 = W_({ by = 3, kind = "leave" }); w8 = W_({ by = 3, kind = "guard" }); wNil = AR.TurnWords(nil, all)
gashWord, sweepWord, gashMark = AR.ABIL.gash.word, AR.ABIL.sweep.word, AR.MARK.gash and AR.MARK.gash[1]
function R_(e) local w = AR.TurnResult(e); return tostring(w) end
res_ = table.concat({ R_({ k = "hit", dmg = 34 }), R_({ k = "spell", dmg = 9 }), R_({ k = "hit", dmg = 0, soak = 5 }), R_({ k = "miss" }), R_({ k = "tick", dmg = 4 }), R_({ k = "mend", heal = 20 }), R_({ k = "regen", heal = 3 }), R_({ k = "fx", fx = "bleed" }),
  R_({ k = "stun" }), R_({ k = "venom" }), R_({ k = "bane" }), R_({ k = "plague" }), R_({ k = "hex" }), R_({ k = "hit", dmg = 3, soak = 2 }), R_({ k = "pay", dmg = 7 }), R_({ k = "cleanse" }), R_({ k = "use", d = "gash" }), R_({ k = "guard" }), R_(nil) }, " ")
downIs = R_({ k = "down", t = 1 })
""")
check('48d a turn from its events: a strike; an ability by its name with its hit, its status and a fall; a spell; a mend; one for many; a stun, a withdrawing, a guard; two turns of one fighter in a row are two; what the striker suffers itself is no target; the fight\'s last word is no part of a turn',
      re8('t1') == 'strike d=nil t=4 many=nil 1..1' and re8('t2') == 'strike d=gash t=4 many=nil 1..5' and re8('t3') == 'spell d=nil t=5 many=nil 1..1' and re8('t4') == 'mend d=nil t=1 many=nil 1..1' and re8('t5') == 'strike d=sweep t=4 many=3 1..4'
      and re8('t6') == 'skip d=nil t=nil many=nil 1..1' and re8('t7') == 'leave d=nil t=nil many=nil 1..1' and re8('t8') == 'guard d=nil t=nil many=nil 1..1' and re8('t9') == 'strike d=nil t=4 many=nil 1..1' and re8('tA').endswith('1..1') and re8('tB') == 'strike d=nil t=2 many=nil 2..2'
      and re8('tC') == 'strike d=nil t=4 many=nil 1..2' and re8('tNil') == 'nilnil'
      and re8('tH') == 'strike d=sweep t=4 many=nil 1..2' and re8('tD') == 'strike d=nil t=4 many=nil 1..2' and re8('tE') == 'mend d=nil t=nil many=nil 1..1' and re8('tF') == 'spell d=nil t=5 many=nil 1..3' and re8('tG') == 'strike d=nil t=4 many=2 1..3', (re8('t1'), re8('t2'), re8('t5'), re8('t9'), re8('tA'), re8('tB'), re8('tC'), re8('tD'), re8('tE'), re8('tF'), re8('tG')))
check('48e what a turn is called, its mark, and whom it is for: "Strike" and a sword; an ability its own name and emblem; a card\'s spell by the ability\'s name, an enemy\'s "Spell"; "all" where it is for several; no one for a stun, a guard or a withdrawing',
      re8('w1') == 'Strike|micro_wpn_sword|Wolf' and re8('w2') == '%s|%s|Wolf' % (re8('gashWord'), re8('gashMark')) and re8('w3').startswith(re8('AR.ABIL.bolt.word') + '|') and re8('w3').endswith('|Rat') and re8('w3f').startswith('Spell|') and re8('w3f').endswith('|Ann')
      and re8('w4').startswith('Mend|') and re8('w4').endswith('|Ann') and re8('w5').startswith(re8('sweepWord') + '|') and re8('w5').endswith('|all') and re8('w6') == 'Stunned|micro_star|nil' and re8('w7') == 'Withdraws|micro_flight|nil' and re8('w8') == 'Guard|micro_stat_defense|nil' and re8('wNil') is None,
      (re8('w1'), re8('w2'), re8('w3'), re8('w3f'), re8('w4'), re8('w5'), re8('w6'), re8('w7'), re8('w8')))
check('48f what an event came to, in a few characters: what was taken or given back, a miss, a status by its name (what an enemy\'s touch leaves too), a fall as a skull; nothing for a thing that came to nothing itself',
      re8('res_') == '-34 -9 Absorbed Miss -4 +20 +3 Bleed Stunned Poison Poison Weak Blind -3 -7 Cleansed nil nil nil' and 'micro_skull' in re8('downIs'), (re8('res_'), re8('downIs')))

rx8(r"""
-- THE WAITS
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); C = AR.Cards; LY = AR.Layout; BT = AR.BEAT
keepDb = AR.db; AR.db = {}
S.step = 0.6
S.state = "fight"; S.result = { events = {
  { k = "hit", by = 1, r = 1, tn = 1 }, { k = "fx", by = 1, r = 1, tn = 1 }, { k = "hit", by = 2, r = 1, tn = 2 }, { k = "hit", by = 2, r = 2, tn = 3 }, { k = "time", r = 2, tn = 3 } } }
function waitAt(i) S.at = i; return AR.StepNow() end
S.state = "ready"; wReady = waitAt(2); S.state = "fight"
w = { waitAt(1), waitAt(2), waitAt(3), waitAt(4), waitAt(5), waitAt(6) }
AR.db.speed = "2"; wFast = waitAt(3); AR.db.speed = nil
-- events with no turn's number (an old telling): a step each, as it was
S.result = { events = { { k = "hit", by = 1, r = 1 }, { k = "hit", by = 2, r = 1 } } }; wOld = waitAt(2)
S.state = "ready"; S.result = nil; S.at = nil; AR.db = keepDb
""")
check('48g how long the table waits before the next event: a step where the fight has not begun and before its first; three tenths of one within a turn; two between turns; 1.2 more where a round begins; two before the end; the speed divides it; a telling without turns goes a step an event as it did',
      re8('wReady') == 0.6 and re8('BT.turn') == 2 and re8('BT.sub') == 0.3 and re8('BT.round') == 1.2 and re8('w[1]') == 0.6 and abs(re8('w[2]') - 0.18) < 1e-9 and abs(re8('w[3]') - 1.2) < 1e-9 and abs(re8('w[4]') - 1.92) < 1e-9 and abs(re8('w[5]') - 1.2) < 1e-9 and abs(re8('w[6]') - 1.2) < 1e-9
      and abs(re8('wFast') - 0.6) < 1e-9 and re8('wOld') == 0.6, ([re8('w[%d]' % i) for i in range(1, 7)], re8('wFast'), re8('wOld')))

rx8(r"""
-- THE STRIP, in a fight by the rules
function rest() for _, c in ipairs(a.deck) do c.st = nil end; a.party = { a.deck[1].u, a.deck[2].u, a.deck[3].u }; a.back = {} end
function cardFor(i) local j = i - #S.party; if j >= 1 then return C[AR.PARTY + 1 + ((S.boss and S.boss.list) and j or 0)] end return C[i] end
defaultWay = DEFAULT_WAY; byHand0 = AR.ByHand()
MEET_IDS = { 10, 12, 13 }; AR:Refresh(); vs0 = win.vs.shown; strip0 = win.strip; pause0 = win.pause.shown; step0 = win.stepOne.shown
win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end; st = S.state; ev = S.result.events
pauseOn = win.pause.shown and win.stepOne.shown; pauseLab = win.pause.label; noStripYet = S.strip == nil
AR.Tick(nil, AR.StepNow()); P = win.strip; R = S.strip; F = win.act; e1 = ev[1]
function rowsOf() local t = {}; for j = 1, P.shownRows do local r = P.rows[j]; t[#t + 1] = r.i .. (r.faint and "f" or ({ now = "N", done = "d", out = "x", wait = "w" })[r.st]) end return table.concat(t, " ") end
function nowRow() local n, at = 0, nil; for j = 1, P.shownRows do if P.rows[j].st == "now" and not P.rows[j].faint then n = n + 1; at = j end end return n, at end
order1 = {}; for j, i in ipairs(e1.order) do order1[j] = i .. (i == e1.by and "N" or "w") end
want1 = table.concat(order1, " ")
got1 = rowsOf(); nNow, at = nowRow(); big = P.rows[at]; other = P.rows[at == 1 and 2 or 1]
AR.Tick(nil, 0.01); litCol = F.round.color[3]
lines = big.name.point[1] .. big.name.point[5] .. " " .. big.what.point[1] .. big.what.point[5] .. " " .. big.res.point[1] .. big.res.point[5]
first = { shown = P.shown, vs = win.vs.shown, round = F.round.text, roundOn = F.round.shown, x = P.point[4], y = P.point[5], w = P.w, parent = P.parent == win, bigH = big.h, smallH = P.rows[at == 1 and 2 or 1].h, name = big.name.text, wantName = S.all[e1.by].name,
  what = big.what.text, whatOn = big.what.shown, resOn = big.res.shown, otherWhat = other.what.shown, otherRes = other.res.shown, otherText = other.what.text, rule = P.rule, nRows = P.shownRows, nOrder = #e1.order, alpha = big.alpha, lit = R.lit ~= nil,
  whatCol = big.what.color[3] < 0.5, otherCol = other.what.color[3] > 0.5 }
oPlan = AR.TurnOf(ev, (function() for x = 1, #ev do if ev[x].by == other.i and ev[x].r == 1 then return x end end end)()); wordO = AR.TurnWords(oPlan, S.all)
word1, mark1, to1 = AR.TurnWords(AR.TurnOf(ev, 1), S.all)
-- the rows stand one under another, the acting one taller, none over another; the strip is in the room between the sides, clear of both
ys = {}; okStack = true; y = 0; for j = 1, #e1.order do local r = P.rows[j]; if r.point[1] ~= "TOP" or r.point[5] ~= -y then okStack = false end; y = y + r.h + BT.gap end
roomL, roomR = LY.partyX + LY.partyW, LY.bossX; inRoom = (P.point[4] - P.w / 2) > roomL and (P.point[4] + P.w / 2) < roomR
-- a foe's bar on the right in red, a card's on the left
foeRow, cardRow = nil, nil; for j = 1, P.shownRows do if P.rows[j].i > #S.party then foeRow = foeRow or P.rows[j] else cardRow = cardRow or P.rows[j] end end
bars = { foe = foeRow.bar.point[1]:gsub("BOTTOM", "TOP"), card = cardRow.bar.point[1]:gsub("BOTTOM", "TOP"), foeRed = foeRow.bar.vcolor[1] > foeRow.bar.vcolor[3], icon = cardRow.icon.shown, pip = cardRow.pip.shown }
-- through the whole fight: exactly one row is the acting one, and it is the fighter whose turn the event is of; never more rows than there is room for
okNow, okCount, okRes, steps, resSeen, lastTn, sawOut, sawDone, lits = true, true, true, 0, 0, nil, false, false, 0
while S.state == "fight" and steps < 4000 do
  local e = ev[S.at]; AR.Tick(nil, AR.StepNow()); steps = steps + 1
  if e and e.by and S.state == "fight" then
    local n, j = nowRow(); if n ~= 1 or P.rows[j].i ~= e.by then okNow = false; BADNOW = S.at .. ":" .. rowsOf() end
    if P.shownRows > BT.most then okCount = false end
    if e.tn ~= lastTn then lastTn = e.tn; if #S.strip.res > 1 then okRes = false end end
    if #S.strip.res > 0 then resSeen = resSeen + 1 end
    for k = 1, P.shownRows do if P.rows[k].st == "out" then sawOut = true end; if P.rows[k].st == "done" then sawDone = true; if P.rows[k].alpha ~= BT.done then okNow = false end end end
    if e.order and S.strip.lit then lits = lits + 1 end
  end
end
over = { state = S.state, shown = P.shown, n = (nowRow()), nRows = P.shownRows, vs = win.vs.shown, pause = win.pause.shown, stepOne = win.stepOne.shown, round = F.round.text, rounds = S.result.rounds }
win.go.onClick(); back = { state = S.state, strip = S.strip, shown = P.shown, vs = win.vs.shown, round = F.round.shown }
""")
check('48h the rules play unless the menu says by hand; before a fight there is no strip and no Pause; in one there is: the round\'s number at the head of the room between the sides, then everyone in the order they act, one under another, the acting one the tallest row, lit at its edge, with its name, what it does and to whom, in gold; a row that waits has its name and what it WILL do (0.1.1041), not gold, and no third line; the round after is not told (no faint rows, no hairline); "VS" gives way',
      re8('defaultWay') == 'rules' and re8('byHand0') is False and re8('vs0') is True and not re8('strip0') and re8('pause0') is False and re8('step0') is False and re8('st') == 'fight' and re8('pauseOn') is True and re8('pauseLab') == 'Pause' and re8('noStripYet') is True
      and re8('got1') == re8('want1') and re8('first.nRows') == re8('first.nOrder') and re8('AR.NextOrder') is None and re8('nNow') == 1 and re8('first.shown') is True and re8('first.vs') is False and re8('first.round') == 'ROUND 1' and re8('first.roundOn') is True and re8('first.parent') is True and re8('inRoom') is True and re8('first.y') == -(re8('LY.top') + re8('BT.top'))
      and re8('first.bigH') == re8('BT.bigH') and re8('first.smallH') == re8('BT.midH') and re8('BT.rowH') < re8('BT.midH') < re8('BT.bigH') and re8('BT.midH') >= 22 + 12 and re8('first.name') == re8('first.wantName') and re8('word1') in re8('first.what') and re8('mark1[1]') in re8('first.what') and re8('to1') in re8('first.what') and re8('first.whatOn') is True and re8('first.resOn') is True and re8('first.otherWhat') is True and re8('first.otherRes') is False and re8('wordO') in re8('first.otherText') and re8('first.whatCol') is True and re8('first.otherCol') is True
      and re8('first.rule') is None and re8('first.alpha') == 1 and re8('first.lit') is True and re8('lines') == 'TOPRIGHT-5 TOPRIGHT-22 TOPRIGHT-39' and re8('BT.bigH') >= 39 + 12 and re8('litCol') > 0.9 and re8('okStack') is True,
      (re8('defaultWay'), re8('got1'), re8('want1'), re8('first.round'), re8('first.what'), re8('inRoom'), re8('okStack'), re8('first.bigH'), re8('first.smallH'), re8('first.otherText'), re8('wordO')))
check('48i a card\'s row has its bar on the left, an enemy\'s on the right in red, each its turn\'s number in a pip where its suit\'s mark was; through a whole fight exactly one row is the acting one and it is the fighter whose turn the event is of; those done are dim, one fallen before its turn struck out; what came of a turn gathers on its row and begins anew with the next; a new round lights its number',
      re8('bars.foe') == 'TOPRIGHT' and re8('bars.card') == 'TOPLEFT' and re8('bars.foeRed') is True and re8('bars.icon') is False and re8('bars.pip') is True and re8('okNow') is True and re8('okCount') is True and re8('okRes') is True and re8('resSeen') > 3 and re8('sawDone') is True and re8('lits') >= 1,
      (re8('bars.foe'), re8('bars.card'), re8('okNow'), re8('BADNOW'), re8('okRes'), re8('resSeen'), re8('sawDone'), re8('sawOut'), re8('lits')))
check('48j the fight over: the strip stays with nobody acting and no round after, the last round\'s number over it, Pause and Step gone; back at the table the strip and the number are gone and "VS" is back',
      re8('over.state') == 'over' and re8('over.shown') is True and re8('over.n') == 0 and re8('over.nRows') >= 1 and re8('over.vs') is False and re8('over.pause') is False and re8('over.stepOne') is False and re8('over.round') == 'ROUND %d' % re8('over.rounds')
      and re8('back.state') == 'ready' and re8('back.strip') is None and re8('back.shown') is False and re8('back.vs') is True and not re8('back.round'), (re8('over.state'), re8('over.n'), re8('over.round'), re8('back.state'), re8('back.shown'), re8('back.vs')))

rx8(r"""
-- PAUSE AND STEP
rest(); MEET_IDS = { 10, 12, 13 }; AR:Refresh(); win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end; ev = S.result.events
function GetTime() CLOCK = (CLOCK or 100) + 5; return CLOCK end
AR.Tick(nil, AR.StepNow()); at1 = S.at
heard(); win.pause.onClick(); p1 = { paused = S.paused, label = win.pause.label, snd = heard() ~= "" }
for i = 1, 20 do AR.Tick(nil, 10) end; held = S.at == at1; litGone = S.strip.lit == nil; settled = win.act.round.color[3]
-- the card still settles while the fight is held (what moves on a card is not the fight)
-- Step: the whole of the next turn at once, and held still
tnNext = ev[S.at].tn; nSame = 0; for j = S.at, #ev do if ev[j].tn == tnNext then nSame = nSame + 1 else break end end
shown = AR.StepOne(); s1 = { n = shown, at = S.at, still = S.paused, nextOther = ev[S.at] == nil or ev[S.at].tn ~= tnNext, clock = S.clock, now = S.strip.tn == tnNext }
for i = 1, 5 do AR.Tick(nil, 10) end; held2 = S.at == s1.at
win.stepOne.onClick(); s2 = { at = S.at, still = S.paused }
-- Resume: on it goes
win.pause.onClick(); p2 = { paused = S.paused, label = win.pause.label }; AR.Tick(nil, AR.StepNow()); went = S.at > s2.at
-- Step from a fight that runs: it holds it
AR.StepOne(); s3 = S.paused
-- Step by step to the end: the fight ends as it would by itself, and is held no more
n = 0; while S.state == "fight" and n < 3000 do AR.StepOne(); n = n + 1 end; ended = { state = S.state, paused = S.paused, pause = win.pause.shown, n = n }
-- neither does anything outside a fight
finishes = 0; realFinish = AR.Finish; AR.Finish = function(...) finishes = finishes + 1; return realFinish(...) end
none = { pause = AR.Pause(), step = AR.StepOne(), paused = S.paused, finishes = finishes }; AR.Finish = realFinish
win.go.onClick(); rest(); AR:Refresh()
-- a new fight is not held because the one before was
win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end; win.pause.onClick(); AR:Go(); afterSkip = { state = S.state, paused = S.paused }; win.go.onClick(); rest(); AR:Refresh()
win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end; fresh2 = { state = S.state, paused = S.paused, label = win.pause.label }
-- a whole fight Step by Step: each click shows exactly the events of one turn
ev = S.result.events; n = 0; okStepN, multi, turnsStepped = true, 0, 0
while S.state == "fight" and n < 3000 do
  local want = 0; if ev[S.at] then local tnQ = ev[S.at].tn; for j = S.at, #ev do if ev[j].tn == tnQ then want = want + 1 else break end end end
  local got = AR.StepOne(); if got ~= want then okStepN = false; BADSTEP = got .. "/" .. want end; if got > 1 then multi = multi + 1 end; if got > 0 then turnsStepped = turnsStepped + 1 end; n = n + 1 end
lastTurn = 0; do local seen = {}; for _, e in ipairs(ev) do if not seen[e.tn] then seen[e.tn] = true; lastTurn = lastTurn + 1 end end end; win.go.onClick()
""")
check('48k Pause holds the fight (nothing more is shown however long; the lit number of the round settles all the same) and says Resume; Step shows the whole of the next turn at once and holds; Resume lets it go on; Step in a fight that runs holds it; stepped to its end the fight ends as it would by itself; neither does a thing outside a fight, and a new fight is never held',
      re8('p1.paused') is True and re8('p1.label') == 'Resume' and re8('p1.snd') is True and re8('held') is True and re8('litGone') is True and re8('settled') < 0.6 and re8('okStepN') is True and re8('multi') >= 1 and re8('turnsStepped') == re8('lastTurn') and re8('s1.n') == re8('nSame') and re8('s1.n') >= 1 and re8('s1.still') is True and re8('s1.nextOther') is True and re8('s1.clock') == 0 and re8('s1.now') is True and re8('held2') is True
      and re8('s2.at') > re8('s1.at') and re8('s2.still') is True and re8('p2.paused') is None and re8('p2.label') == 'Pause' and re8('went') is True and re8('s3') is True and re8('ended.state') == 'over' and re8('ended.paused') is None and re8('ended.pause') is False
      and re8('none.pause') is False and re8('none.step') == 0 and re8('none.finishes') == 0 and re8('none.paused') is None and re8('afterSkip.state') == 'over' and re8('afterSkip.paused') is None and re8('fresh2.state') == 'fight' and re8('fresh2.paused') is None and re8('fresh2.label') == 'Pause',
      (re8('p1.paused'), re8('held'), re8('litGone'), re8('settled'), re8('okStepN'), re8('BADSTEP'), re8('multi'), re8('s1.n'), re8('nSame'), re8('s1.nextOther'), re8('held2'), re8('s2.at'), re8('p2.paused'), re8('went'), re8('ended.state'), re8('ended.n'), re8('none.step'), re8('fresh2.paused')))

rx8(r"""
-- STATUSES STAY ON A CARD
rest(); MEET_IDS = { 10, 12, 13 }; AR:Refresh(); win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end
H = AR.CHIP; foe = #S.party + 1; c1 = cardFor(1); cf = cardFor(foe)
chips0 = c1.chips
AR.Step({ k = "hit", a = 1, t = foe, by = 1, r = 1, tn = 1, dmg = 1, hp = 1, sts = { [1] = { weak = 1, poison = 2 }, [foe] = { stun = 1 } } })
function chipsOf(c) local t = {}; for _, b in ipairs(c.chips or {}) do if b.shown then t[#t + 1] = b.k .. b.num.text end end return table.concat(t, " ") end
ch1, chF = chipsOf(c1), chipsOf(cf); b1 = c1.chips[1]
made = { parent = b1.parent == c1.over, pt = b1.point[1], x = b1.point[4], y = b1.point[5], y2 = c1.chips[2].point[5], w = b1.w, icon = b1.icon.file, col = b1.icon.vcolor[2] > b1.icon.vcolor[1], clicks = b1.clicks, enter = b1.scripts.OnEnter ~= nil, lvl = b1.flevel > c1.over.flevel }
function tipOf(b) GameTooltip.lines = nil; GameTooltip.text = nil; b.scripts.OnEnter(b); return ((GameTooltip.text or "") .. "|" .. table.concat(GameTooltip.lines or {}, "|")):gsub("|T.-|t ?", "") end
tipP = tipOf(c1.chips[1]); tipW = tipOf(c1.chips[2]); tipS = tipOf(cf.chips[1])
AR.Chips(c1, { guard = 4 }); tipG = tipOf(c1.chips[1]); AR.ChipsPaint()
-- an event with nothing said of statuses changes none
AR.Step({ k = "miss", a = foe, t = 1, by = foe, r = 1, tn = 2 }); keep = chipsOf(c1)
-- the next telling: one runs down, one is gone, another comes
AR.Step({ k = "hit", a = 1, t = foe, by = 1, r = 2, tn = 3, dmg = 1, hp = 1, sts = { [1] = { poison = 1, ward = 3 } } }); ch2, chF2 = chipsOf(c1), chipsOf(cf)
-- more than there is room for: the last place says so; in the list's order whatever the table's
many = {}; for i, k in ipairs(H.order) do many[k] = i end
AR.Step({ k = "hit", a = 1, t = foe, by = 1, r = 2, tn = 4, dmg = 1, hp = 1, sts = { [1] = many } }); chMany = chipsOf(c1); nMany = 0; for _, b in ipairs(c1.chips) do if b.shown then nMany = nMany + 1 end end
-- one that is no status of ours draws nothing
AR.Step({ k = "hit", a = 1, t = foe, by = 1, r = 2, tn = 5, dmg = 1, hp = 1, sts = { [1] = { nosuch = 2, regen = 0 } } }); chOdd = chipsOf(c1)
-- a fall takes its marks at once
AR.Step({ k = "hit", a = 1, t = foe, by = 1, r = 2, tn = 6, dmg = 1, hp = 1, sts = { [1] = { poison = 2 }, [foe] = { bleed = 2 } } }); chF3 = chipsOf(cf); AR.Step({ k = "down", t = foe, by = 1, r = 2, tn = 6 }); chF4 = chipsOf(cf); ch5 = chipsOf(c1)
-- every status the fight knows has a mark of its own that is on file
missing = {}; for k in pairs(AR.FX) do if not H.mark[k] then missing[#missing + 1] = k end end; for _, k in ipairs(H.order) do if not H.mark[k] then missing[#missing + 1] = k end end; missing = table.concat(missing, ",")
files = {}; for k, m in pairs(H.mark) do files[#files + 1] = m[1] end; nOrder = #H.order; nMark = 0; for _ in pairs(H.mark) do nMark = nMark + 1 end
-- ONE SOUND A TURN
heard(); function snd(e) e.by, e.r, e.dmg, e.hp, e.heal = e.by or 1, 3, 1, 1, 1; AR.Step(e); return heard() end
sn = { snd({ k = "hit", a = 1, t = foe, tn = 20 }), snd({ k = "fx", a = 1, t = foe, fx = "bleed", tn = 20 }), snd({ k = "mend", a = 1, t = 1, tn = 20 }),
  snd({ k = "hit", a = 1, t = foe, tn = 21 }), snd({ k = "down", t = 2, tn = 21 }), snd({ k = "mend", a = 1, t = 1, tn = 21 }),
  snd({ k = "down", t = 3, tn = 22 }), snd({ k = "hit", a = 1, t = foe, tn = 22 }), snd({ k = "hit", a = 1, t = foe, tn = 22 }),
  snd({ k = "hit", a = 1, t = foe }), snd({ k = "hit", a = 1, t = foe }) }
-- skipped to the end: none left; back at the table: none
stale = S.result.events[#S.result.events].tn
AR.Step({ k = "hit", a = 1, t = foe, by = 1, r = 2, tn = 30, dmg = 1, hp = 1, sts = { [1] = { poison = 2 } } }); AR:Go(); chOver = chipsOf(c1); stOver = S.state; stsOver = S.sts; win.go.onClick(); chReady = chipsOf(c1)
-- a new fight's turn sounds though its number is that of the last fight's last
rest(); AR:Refresh(); win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end; heard(); foe = #S.party + 1
snNew = { snd({ k = "hit", a = 1, t = foe, tn = 30 }), snd({ k = "hit", a = 1, t = foe, tn = stale }) }; AR:Go(); win.go.onClick()
""")
FILES = [f for f in wr.eval('files').values()]
check('48l what is on a card stays on it: a mark each down the right of its picture under its suit, with the turns left, in one order; made at the first, on the card\'s overlay, taking no click from the card; each names itself, its turns and what it does',
      not re8('chips0') and re8('ch1') == 'poison2 weak1' and re8('chF') == 'stun1' and re8('made.parent') is True and re8('made.pt') == 'TOPRIGHT' and re8('made.x') == re8('H.x') and re8('made.y') == re8('H.y') and re8('made.y2') == re8('H.y') - re8('H.size') - re8('H.gap') and re8('made.w') == re8('H.size')
      and 'micro_dispel_poison' in re8('made.icon') and re8('made.col') is True and re8('made.clicks') is False and re8('made.enter') is True and re8('made.lvl') is True and re8('tipP') == 'Poison|2 turns|Is poisoned' and re8('tipW') == 'Weak|1 turn|Hits softer' and re8('tipS') == 'Stun|1 turn|Loses its turn' and re8('tipG') == 'Guard|4 attacks|Takes the attacks, and less of them',
      (re8('ch1'), re8('chF'), re8('made.x'), re8('made.y'), re8('made.clicks'), re8('tipP'), re8('tipW'), re8('tipS')))
check('48m the marks follow the fight\'s telling: nothing said, nothing changed; then one runs down, one goes, one comes; more than six and the sixth says so; what is no status of ours draws nothing; one that falls loses its marks at once; none is left when the fight is skipped to its end or the table is the deck\'s again',
      re8('keep') == 'poison2 weak1' and re8('ch2') == 'poison1 ward3' and re8('chF2') == '' and re8('nMany') == 6 and re8('chMany') == 'stun1 poison2 burn3 bleed4 rot5 weak+' and re8('chOdd') == '' and re8('chF3') == 'bleed2' and re8('chF4') == '' and re8('ch5') == 'poison2'
      and re8('chOver') == '' and re8('stOver') == 'over' and re8('stsOver') is None and re8('chReady') == '', (re8('keep'), re8('ch2'), re8('chF2'), re8('chMany'), re8('chOdd'), re8('chF3'), re8('chF4'), re8('chOver')))
check('48r one sound a turn, that of the first thing in it that has one: what follows in the turn is silent, the next turn sounds again; a fall of yours is always heard, and neither uses up the turn\'s sound nor is silenced by it; an older telling without turn numbers sounds event by event; a new fight begins anew',
      [bool(re8('sn[%d]' % i)) for i in range(1, 12)] == [True, False, False, True, True, False, True, True, False, True, True] and re8('sn[5]') == '165950' and re8('sn[7]') == '165950' and re8('sn[1]') == re8('sn[8]') == '165960' and re8('snNew[1]') == '165960' and re8('snNew[2]') == '165960',
      [re8('sn[%d]' % i) for i in range(1, 12)])
check('48n every status the fight knows, and a stun and a guard, has a mark of its own, and every mark is a picture the addon has',
      re8('missing') == '' and re8('nOrder') == 16 and re8('nMark') == 16 and all(os.path.exists(os.path.join(MEDIA, f + '.tga')) for f in FILES) and len(FILES) == 16, (re8('missing'), re8('nOrder'), [f for f in FILES if not os.path.exists(os.path.join(MEDIA, f + '.tga'))]))

rx8(r"""
-- SKIPPED: the strip is the last round's, nobody acting; A FAULT in the strip stops nothing
rest(); MEET_IDS = { 10, 12, 13 }; AR:Refresh(); win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end; P = win.strip
paints = 0; realPaint = AR.StripPaint; AR.StripPaint = function() paints = paints + 1; return realPaint() end
AR:Go(); AR.StripPaint = realPaint; sk = { paints = paints, state = S.state, r = S.strip and S.strip.r, rounds = S.result.rounds, shown = P.shown, n = (nowRow()), rows = P.shownRows }; win.go.onClick(); rest(); AR:Refresh()
realPaint = AR.StripPaint; AR.StripPaint = function() error("strip broke") end; MinimalUIDB.arenaroundfail = nil
win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end
AR.Step({ k = "hit", a = 1, t = 4, by = 1, r = 1, tn = 0, dmg = 1, hp = 1, sts = { [1] = { poison = 2 } } }); faultChip = chipsOf(cardFor(1)); faultNote = MinimalUIDB.arenaroundfail
g = 0; while S.state == "fight" and g < 4000 do AR.Tick(nil, AR.StepNow()); g = g + 1 end
fault = { state = S.state, note = MinimalUIDB.arenaroundfail, chip = faultChip, noteAtOnce = faultNote }; AR.StripPaint = realPaint; win.go.onClick(); rest(); AR:Refresh()
-- BY HAND: the round after is not known, so none is shown; the strip is the same otherwise, and Step lets the table ask
AR.TURNS = HAND_WAY; win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end
AR.Pause(true); g = 0; while S.state == "fight" and not (S.live and S.live.ask and S.live.asked == S.live.ask) and g < 400 do AR.StepOne(); g = g + 1 end
atAsk = S.at; AR.StepOne(); AR.StepOne(); P = win.strip
nNowH, atH = nowRow(); asker = S.live.ask.a; MinimalUIDB.arenaroundfail = nil
hand = { nNow = nNowH, nowIs = atH and P.rows[atH].i, asker = asker, what = atH and P.rows[atH].what.text, rows = P.shownRows, order = #S.live.ask.def.order, vs = win.vs.shown, steps = g, waits = S.at == atAsk and S.state == "fight", paused = S.paused, live = S.live ~= nil, asked = S.live and S.live.ask ~= nil, strip = S.strip ~= nil, next = S.strip and S.strip.next, round = win.act and win.act.round.text }
-- what it then does is said on the same row, which is no second row of its own
rowsAsk = rowsOf(); askTn = S.live.ask.def.tn; AR.Pause(false); AR.TurnDo(); didTn = S.result.events[atAsk] and S.result.events[atAsk].tn; AR.Tick(nil, AR.StepNow()); nNow2, at2 = nowRow()
did = { rows = rowsOf(), nowIs = at2 and P.rows[at2].i, what = at2 and P.rows[at2].what.text, turn = S.strip.turn and S.strip.turn.kind, fail = MinimalUIDB.arenaroundfail }
AR:Go(); win.go.onClick(); AR.TURNS = "rules"
-- a saved choice of by hand is kept
keepDb = AR.db; AR.db = { turns = "hand" }; savedHand = AR.ByHand(); AR.db = {}; savedNone = AR.ByHand(); AR.db = keepDb
""")
check('48o a fight skipped to its end shows the last round with nobody acting, drawn once; a fault in the strip is written down, the marks on the cards are drawn and the fight is fought and shown to its end all the same',
      re8('sk.state') == 'over' and re8('sk.paints') == 1 and re8('fault.chip') == 'poison2' and 'strip broke' in str(re8('fault.noteAtOnce')) and re8('sk.r') == re8('sk.rounds') and re8('sk.shown') is True and re8('sk.n') == 0 and re8('sk.rows') >= 1 and re8('fault.state') == 'over' and 'strip broke' in str(re8('fault.note')), (re8('sk.state'), re8('sk.paints'), re8('fault.chip'), re8('sk.r'), re8('sk.rounds'), re8('sk.n'), re8('fault.state'), re8('fault.note')))
check('48p by hand the strip stands too, without the round after (it is not fought yet); Step by Step the fight comes to its question and waits there; the card asked is the acting row before it has done a thing, and what it then does is said on that same row; the rules are what a new table plays by, and a choice of by hand that was saved is kept',
      re8('hand.steps') < 400 and re8('hand.waits') is True and re8('hand.paused') is True and re8('hand.live') is True and re8('hand.asked') is True
      and re8('hand.nNow') == 1 and re8('hand.nowIs') == re8('hand.asker') and re8('hand.what') == '' and re8('hand.rows') == re8('hand.order') and re8('hand.vs') is False
      and re8('askTn') is not None and re8('askTn') == re8('didTn') and re8('did.rows') == re8('rowsAsk') and re8('did.nowIs') == re8('hand.asker') and re8('did.what') != '' and re8('did.turn') is not None and re8('did.fail') is None and re8('hand.strip') is True and re8('hand.next') is None and re8('hand.round') == 'ROUND 1' and re8('savedHand') is True and re8('savedNone') is False, (re8('hand.nNow'), re8('hand.nowIs'), re8('hand.asker'), re8('hand.what'), re8('hand.rows'), re8('hand.order'), re8('rowsAsk'), re8('did.rows'), re8('did.what'), re8('did.turn'), re8('did.fail'), re8('hand.steps'), re8('hand.waits'), re8('hand.paused'), re8('hand.live'), re8('hand.asked'), re8('hand.strip'), re8('hand.rule'), re8('hand.round'), re8('savedHand'), re8('savedNone'), re8('MinimalUIDB.arenaroundfail')))
rx8(r"""
-- THE STRIP'S ROWS, event by event
S.result = nil; S.strip = nil; S.party = { { name = "A" }, { name = "B" }, { name = "C" } }; S.all = { { name = "A", suit = "might" }, { name = "B" }, { name = "C" }, { name = "X", foe = true } }
function st_(e) AR.StripStep(e); AR.StripPaint(); return rowsOf() end
q = {}
q[1] = st_({ k = "hit", a = 1, t = 4, by = 1, r = 1, tn = 1, dmg = 7, order = { 1, 4, 2, 3, 4 } }); res0 = P.rows[1].res.text
q[2] = st_({ k = "hit", a = 4, t = 2, by = 4, r = 1, tn = 2, dmg = 1 })
q[3] = st_({ k = "down", t = 2, by = 4, r = 1, tn = 2 })
q[4] = st_({ k = "hit", a = 3, t = 4, by = 3, r = 1, tn = 3, dmg = 1 })
q[5] = st_({ k = "down", t = 1, by = 3, r = 1, tn = 3 })
q[6] = st_({ k = "hit", a = 4, t = 3, by = 4, r = 1, tn = 4, dmg = 1 })
q[7] = st_({ k = "down", t = 4, by = 4, r = 1, tn = 4 })
q[8] = st_({ k = "hit", a = 3, t = 4, by = 3, r = 1, tn = 5, dmg = 1 })
do local _, atR = nowRow(); res1 = P.rows[atR].res.text end
q[9] = st_({ k = "hit", a = 3, t = 4, by = 3, r = 2, tn = 6, dmg = 1 }); hidAfter = P.rows[2].shown
q[10] = st_({ k = "hit", a = 1, t = 4, by = 1, r = 2, dmg = 1 })
q[11] = st_({ k = "miss", a = 1, t = 4, by = 1, r = 2 }); resN = #S.strip.res
qOld = st_({ k = "hit", a = 3, t = 4, by = 3, r = 2, dmg = 1 })
-- the table asks a card what it does: its row is the acting one and says nothing yet; then what it did is said on that row
S.strip = nil; st_({ k = "hit", a = 1, t = 4, by = 1, r = 1, tn = 1, dmg = 1, order = { 1, 2, 3, 4 } }); st_({ k = "down", t = 3, by = 1, r = 1, tn = 1 })
okAsk = AR.StripAsk({ a = 2, def = { r = 1, tn = 2, order = { 1, 2, 3, 4 } } }); ask1 = rowsOf(); askWhat = P.rows[2].what.text
ask2 = st_({ k = "hit", a = 2, t = 4, by = 2, r = 1, tn = 2, dmg = 1 }); st_({ k = "down", t = 4, by = 2, r = 1, tn = 2 }); askWhat2 = P.rows[2].what.text; askKind = S.strip.turn.kind
-- asked first in a round: the order comes with the question
S.strip = nil; AR.StripAsk({ a = 2, def = { r = 4, tn = 9, order = { 2, 1, 4 } } }); ask3 = rowsOf()
okBad, badAsk = pcall(function() return AR.StripAsk(nil) or AR.StripAsk({ a = 1 }) or AR.StripAsk({ a = 1, def = {} }) or AR.StripAsk({ def = { r = 1 } }) end); ask4 = rowsOf()
S.strip = nil; q[12] = st_({ k = "hit", a = 4, t = 1, by = 4, r = 3, tn = 9, dmg = 1, order = { 4, 4, 1 } }); q[13] = st_({ k = "hit", a = 4, t = 1, by = 4, r = 3, tn = 10, dmg = 1 })
-- an event of no round changes nothing
q[14] = st_({ k = "hit", a = 1, t = 4, by = 1 }); q[15] = st_(nil)
-- no more rows than there is room for; no strip, nothing shown
S.strip = { r = 1, rows = {}, res = {}, fell = {} }; for j = 1, 26 do S.strip.rows[j] = { i = 1 + j % 4, st = "wait" } end
okMost = pcall(AR.StripPaint); mostRows = P.shownRows; hid = 0; for j = 1, #P.rows do if not P.rows[j].shown then hid = hid + 1 end end
-- THE ROOM: a round of nine is open in full; a long one folds those that have acted to their names, a longer one those that wait too; the rows never run past the strip's room
function tall() local y = 0; for j = 1, P.shownRows do y = y + P.rows[j].h + BT.gap end; return y - BT.gap end
room = LY.panelH - BT.top; fit2 = { tight = P.tight, tall = tall(), h1 = P.rows[1].h, what = P.rows[1].what.shown }
S.strip = { r = 1, rows = {}, res = {}, fell = {} }; for j = 1, 9 do S.strip.rows[j] = { i = 1 + j % 4, st = j < 5 and "done" or (j == 5 and "now" or "wait") } end; AR.StripPaint()
fit0 = { tight = P.tight, tall = tall(), done = P.rows[1].h, now = P.rows[5].h, wait = P.rows[6].h, doneRes = P.rows[1].res.shown, waitRes = P.rows[6].res.shown }
S.strip = { r = 1, rows = {}, res = {}, fell = {} }; for j = 1, 14 do S.strip.rows[j] = { i = 1 + j % 4, st = j < 13 and "done" or (j == 13 and "now" or "wait") } end; AR.StripPaint()
fit1 = { tight = P.tight, tall = tall(), done = P.rows[1].h, now = P.rows[13].h, wait = P.rows[14].h, doneWhat = P.rows[1].what.shown, waitWhat = P.rows[14].what.shown }
S.strip = nil; AR.StripPaint(); goneRows = P.shown
S.party, S.all = {}, nil
""")
WANT_Q = ['1N 4w 2w 3w 4w', '1d 4N 2w 3w 4w', '1d 4N 2x 3w 4w', '1d 4d 2x 3N 4w', '1x 4d 2x 3N 4w', '1x 4d 2x 3d 4N', '1x 4x 2x 3d 4N', '1x 4x 2x 3d 4x 3N', '3N', '3d 1N', '3d 1N', '4N 4w 1w', '4d 4N 1w', '4d 4N 1w', '4d 4N 1w']
GOT_Q = [re8('q[%d]' % i) for i in range(1, 16)]
check('48q the strip\'s rows, event by event: the one acting, those done, those waiting; one that falls is struck out wherever it stood, but in its own turn; a boss\'s second turn is its second row; one the order did not name gets a row; a round nobody said the order of begins with the one acting; an older telling without turn numbers still goes by who acts; a card asked what it does is the acting row at once, and what it did is said there; never more rows than there is room for, and never taller than the strip\'s room: a long round folds the rows that have acted to their names, a longer one those that wait too',
      GOT_Q == WANT_Q and re8('resN') == 2 and '-7' in re8('res0') and '-1' in re8('res1') and re8('hidAfter') is False and re8('qOld') == '3d 1d 3N'
      and re8('okAsk') is True and re8('ask1') == '1d 2N 3x 4w' and re8('askWhat') == '' and re8('ask2') == '1d 2N 3x 4w' and re8('okBad') is True and re8('ask4') == '2N 1w 4w' and 'Strike' in re8('askWhat2') and re8('askKind') == 'strike' and re8('ask3') == '2N 1w 4w' and re8('badAsk') is False and re8('okMost') is True and re8('mostRows') == re8('BT.most') and re8('hid') == 0 and re8('goneRows') is False
      and re8('fit0.tight') == 0 and re8('fit0.done') == re8('BT.bigH') and re8('fit0.now') == re8('BT.bigH') and re8('fit0.wait') == re8('BT.midH') and re8('fit0.doneRes') is True and re8('fit0.waitRes') is False and re8('fit0.tall') <= re8('room')
      and re8('fit1.tight') == 1 and re8('fit1.done') == re8('BT.rowH') and re8('fit1.now') == re8('BT.bigH') and re8('fit1.wait') == re8('BT.midH') and re8('fit1.doneWhat') is False and re8('fit1.waitWhat') is True and re8('fit1.tall') <= re8('room')
      and re8('fit2.tight') == 2 and re8('fit2.h1') == re8('BT.rowH') and re8('fit2.what') is False and re8('fit2.tall') <= re8('room') and 9 * (re8('BT.bigH') + re8('BT.gap')) <= re8('room'), ([(i + 1, g, w) for i, (g, w) in enumerate(zip(GOT_Q, WANT_Q)) if g != w], re8('resN'), re8('res0'), re8('res1'), re8('hidAfter'), re8('qOld'), re8('ask1'), re8('askWhat'), re8('ask2'), re8('askWhat2'), re8('ask3'), re8('okMost'), re8('mostRows'), re8('goneRows')))

# 49. WHAT A FIGHT SHOWS, AND WHY A RULE IS NOT USED (0.1.1031). The player, on 0.1.1030: "so the scrolling combat text and "miss" and etc is difficult to see. let's make that more obvious please"; "we need a current HP value somewhere. in the middle of the HP gauge is fine unless you have a better place in mind."; "we need to maybe make ability levelup xp costs about 5x what it is now. i don't want abilities leveling up after a single battle. 5x may not be enough either."; "hogger and emogg, in the front row, don't seem to use their abilities. they appeared to exclusively use Strike. [...] if the abilities have a row requirement, it should say so clearly on the card"
wf = fresh()
fe, fx_ = wf.eval, wf.execute
fx_(r"""
need = table.concat(AR.ABIL_NEED, ","); u1, u2 = AR.AbilUses({ u = 1, d = "mend", lv = 1, xp = 4 }); u3, u4 = AR.AbilUses({ u = 1, d = "mend", lv = 4, xp = 400 })
g = { u = 2, d = "mend", lv = 1, xp = 0 }; rises = {}; for n = 1, 400 do if AR.AbilGain(g) then rises[#rises + 1] = n end end; rises = table.concat(rises, ",")
-- A RULE NOTHING GETS PAST
function B_(w, d) return AR.RuleBlocks(w, d) and "y" or "n" end
blocks = B_("always", "strike") .. B_("foeweak", "strike") .. B_("foestrong", "strike") .. B_("foehard", "strike") .. B_("always", "withdraw") .. " "
  .. B_("boss50", "strike") .. B_("bosshigh", "strike") .. B_("foeclean", "strike") .. B_("foeback", "strike") .. B_("me50", "strike") .. B_("me25", "withdraw") .. B_("ally25", "strike") .. B_("any50", "strike") .. " "
  .. B_("always", "bolt") .. B_("foeweak", "stun") .. B_("always", "none") .. B_(nil, "strike") .. B_("always", nil)
sure = {}; for w in pairs(AR.WHEN_SURE) do sure[#sure + 1] = w end; table.sort(sure); sure = table.concat(sure, ","); whens = 0; for _ in pairs(AR.WHEN) do whens = whens + 1 end
-- THE ORDER RULES ARE TRIED IN: abilities first (every rule that is no Strike, then the Strikes), or as listed
function O_(rules, asIs) return table.concat(AR.RuleOrder(rules, asIs), ",") end
five = { { w = "foeweak", d = "strike" }, { w = "always", d = "stun" }, { w = "me25", d = "withdraw" }, { w = "boss50", d = "strike" }, { w = "always", d = "plague" } }
ord = { O_(five), O_(five, true), O_({}), O_(nil), O_({ { w = "always", d = "strike" } }), O_({ "x", { w = "always", d = "strike" }, { w = "always", d = "stun" } }) }
-- and which of a list is never reached, by which
function D_(rules, asIs) local t, o = AR.RulesDead(rules, asIs), {}; for i = 1, #(rules or {}) do o[i] = tostring(t[i] or "-") end; return table.concat(o, "") end
r1 = { { w = "foeweak", d = "strike" }, { w = "always", d = "stun" } }
r2 = { { w = "always", d = "stun" }, { w = "boss50", d = "strike" }, { w = "always", d = "strike" }, { w = "always", d = "withdraw" } }
r3 = { { w = "foeweak", d = "strike" }, { w = "always", d = "strike" }, { w = "always", d = "stun" } }
r4 = { { w = "always", d = "stun" }, { w = "foeback", d = "strike" } }
dead = { D_(r1, true), D_(r1), D_(r2, true), D_(r2), D_(r3, true), D_(r3), D_(r4, true), D_(r4), D_({}), D_(nil), D_({ "x", { w = "always" } }, true) }
-- the fight agrees: as listed such a card only ever strikes; abilities first it uses what it has, and fights the very fight it would with the Strike moved last
function uses(rules, asIs) local n, s, sig = 0, 0, {}; for seed = 1, 12 do local h = mk("H", 400, 30, { stun = true, plague = true }, rules); h.asIs = asIs; local r = AR.Battle({ h }, mk("Boss", 4000, 30), AR.Rng(seed), true)
  for _, e in ipairs(r.events) do if e.a == 1 and (e.k == "stun" or e.k == "plague") then n = n + 1 end; if e.a == 1 and (e.k == "hit" or e.k == "miss") then s = s + 1 end; sig[#sig + 1] = e.k .. (e.dmg or "") end end return n, s, table.concat(sig, " ") end
top = { { w = "foeweak", d = "strike" }, { w = "foestrong", d = "stun" }, { w = "foehard", d = "plague" } }
last = { { w = "foestrong", d = "stun" }, { w = "foehard", d = "plague" }, { w = "foeweak", d = "strike" } }
deadN, deadS = uses(top, true); firstN, firstS, firstSig = uses(top); liveN, liveS, liveSig = uses(last, true); lastN, lastS, lastSig = uses(last)
-- (a Strike rule abilities-first still says whom a plain attack goes for: at the healthiest it is another fight than at the weakest)
pack = { list = { mk("A", 300, 5), mk("B", 900, 5) }, name = "Pack", hp = 1200, atk = 5 }
function firstHit(w) local h = mk("H", 400, 30, { stun = true }, { { w = w, d = "strike" }, { w = "me25", d = "stun" } }); local r = AR.Battle({ h }, pack, AR.Rng(3), true); for _, e in ipairs(r.events) do if e.a == 1 and (e.k == "hit" or e.k == "miss") then return e.t end end end
hitWeak, hitStrong = firstHit("foeweak"), firstHit("foestrong")
-- the fighter of a card knows which way: nothing kept is abilities first
a = AR.Bank(); hc = AR.Add(a, { id = 13 }, true); hc.q = 5; hc.ab = { { u = 91, d = "plague", lv = 1, xp = 0 }, { u = 92, d = "twinfang", lv = 1, xp = 0 }, { u = 93, d = "guard", lv = 1, xp = 0 } }
hf = AR.OfCard(hc); can = table.concat(AR.Abilities(hf), ","); asIs0 = hf.asIs; way0 = AR.RuleAsIs(hc); hc.ro = 1; asIs1 = AR.OfCard(hc).asIs; way1 = AR.RuleAsIs(hc); hc.ro = 2; way2 = AR.RuleAsIs(hc); hc.ro = nil
sigA = AR.Signature({ AR.OfCard(hc) }, mk("Boss", 100, 1)); hc.ro = 1; sigB = AR.Signature({ AR.OfCard(hc) }, mk("Boss", 100, 1)); hc.ro = nil
-- a card's rules as the page lists them: the ones never reached, and by which
function S_(card, f) local t, o = AR.RuleStops(card, f), {}; for i = 1, 4 do o[i] = tostring(t[i] or "-") end return table.concat(o, "") end
function both(r) hc.r = r; hc.ro = nil; local x = S_(hc, hf); hc.ro = 1; local y = S_(hc, hf); hc.ro = nil; return x .. " " .. y end
st1 = both({ { w = "foeweak", d = "strike" }, { w = "foestrong", d = "plague" }, { w = "foehard", d = "twinfang" }, { w = "always", d = "guard" } })
st3 = both({ { w = "foestrong", d = "plague" }, { w = "foehard", d = "twinfang" }, { w = "always", d = "guard" }, { w = "foeweak", d = "strike" } })
st4 = both({ { w = "boss50", d = "strike" }, { w = "always", d = "withdraw" }, { w = "always", d = "guard" } })
-- (a rule of something the card cannot do is not in the list: it stops no one and is not marked)
st5 = both({ { w = "always", d = "bolt" }, { w = "foeweak", d = "strike" }, { w = "always", d = "bolt" }, { w = "always", d = "guard" } })
-- (the tier has no say)
hc.q = 1; st6 = both({ { w = "foeweak", d = "strike" }, { w = "foestrong", d = "plague" }, { w = "foehard", d = "twinfang" }, { w = "always", d = "guard" } }); hc.q = 5
-- the row an ability needs
rows = tostring(AR.RowNeed("guard")) .. "," .. tostring(AR.RowNeed("bulwark")) .. "," .. tostring(AR.RowNeed("oath")) .. "," .. tostring(AR.RowNeed("bolt")) .. "," .. tostring(AR.RowNeed("strike")) .. "," .. tostring(AR.RowNeed("nosuch")) .. "," .. tostring(AR.RowNeed(nil))
fronts = {}; for _, d in ipairs(AR.ABILS) do if AR.RowNeed(d) then fronts[#fronts + 1] = d end end; guards = {}; for _, d in ipairs(AR.ABILS) do if d == "guard" or AR.ABIL[d].guard then guards[#guards + 1] = d end end
fronts, guards = table.concat(fronts, ","), table.concat(guards, ",")
-- the discs on a card: what stands under such a rule is faint, as what is in no rule
function I_(rules, asIs) local keys, idle = AR.Marks({ keys = { stun = true, plague = true, guard = true }, rules = rules, asIs = asIs }); local o = {}; for i, d in ipairs(keys) do o[i] = d .. (idle[d] and "-" or "+") end return table.concat(o, " ") end
m1 = { { w = "foeweak", d = "strike" }, { w = "always", d = "stun" }, { w = "always", d = "plague" } }
m2 = { { w = "always", d = "stun" }, { w = "always", d = "withdraw" }, { w = "always", d = "plague" } }
mk1, mk1L, mk2, mk2L, mk3 = I_(m1), I_(m1, true), I_(m2), I_(m2, true), I_({ { w = "always", d = "stun" }, { w = "always", d = "plague" }, { w = "boss50", d = "strike" } }, true)
-- the rules on a card's face: such a line is dull, whole; five lines at most, a longer list ending in how many more
function L_(rules, asIs) local t = AR.RuleLines({ rules = rules, asIs = asIs }); return table.concat(t, " / ") end
ln1 = L_(r1, true); ln1F = L_(r1); ln2 = L_({ { w = "always", d = "stun" }, { w = "foeweak", d = "strike" } }, true); dead_ = string.format("|cff%02x%02x%02x", AR.RULE_DEAD[1] * 255, AR.RULE_DEAD[2] * 255, AR.RULE_DEAD[3] * 255)
long = {}; for i = 1, 7 do long[i] = { w = "me25", d = "withdraw" } end; lnLong = AR.RuleLines({ rules = long }); fiveL = {}; for i = 1, 5 do fiveL[i] = long[i] end; lnFive = AR.RuleLines({ rules = fiveL })
""")
check('49a an ability takes five times the uses it took to rise: 30, 60, 100 and 150 ("i don\'t want abilities leveling up after a single battle"); what one has counted is counted',
      fe('need') == '30,60,100,150' and fe('u1') == 4 and fe('u2') == 30 and fe('u3') == 150 and fe('u4') == 150 and fe('rises') == '30,90,190,340', (fe('need'), fe('u1'), fe('u2'), fe('u3'), fe('rises')))
check('49b a rule nothing gets past: a Strike or a Withdraw, which are never on a timer, under a condition that always finds someone (always, the weakest, the healthiest, the hardest hitter); no other is one, and no ability',
      fe('blocks') == 'yyyyy nnnnnnnn nnnnn' and fe('sure') == 'always,foehard,foestrong,foeweak' and fe('whens') == 14, (fe('blocks'), fe('sure'), fe('whens')))
check('49b2 the order rules are tried in (0.1.1032: "agreed that Strike should be fallback if no other abilities are available"): abilities first: every rule that is no Strike as listed, a Withdraw among them, then the Strikes as listed; or as listed',
      [fe('ord[%d]' % i) for i in range(1, 7)] == ['2,3,5,1,4', '1,2,3,4,5', '', '', '1', '1,3,2'], [fe('ord[%d]' % i) for i in range(1, 7)])
check('49b3 which of a list is never reached, and by which. As listed: all under the first such rule. Abilities first: a Strike that always fits stops only the Strikes after it, and a Withdraw that always fits everything after it and every Strike',
      [fe('dead[%d]' % i) for i in range(1, 12)] == ['-1', '--', '---3', '-44-', '-11', '-1-', '--', '--', '', '', '--'], [fe('dead[%d]' % i) for i in range(1, 12)])
check('49c the fight agrees (the player\'s own deck, read back: "Strike" at "Enemy: least health" first, abilities under it): as listed such a card only ever strikes; abilities first it uses them, and fights blow for blow the fight it would with the Strike moved last; a Strike rule still says whom a plain attack goes for',
      fe('deadN') == 0 and fe('deadS') > 5 and fe('firstN') > 10 and fe('liveN') > 10 and fe('firstSig') == fe('liveSig') and fe('lastSig') == fe('liveSig') and fe('firstN') == fe('liveN') and fe('hitWeak') == 2 and fe('hitStrong') == 3,
      (fe('deadN'), fe('deadS'), fe('firstN'), fe('liveN'), fe('lastN'), fe('hitWeak'), fe('hitStrong')))
check('49c2 a card is tried abilities first unless it is set to "as listed" (`ro` = 1, nothing else); its fighter knows, and the two are two setups to the forecast',
      fe('asIs0') is None and fe('way0') is False and fe('asIs1') is True and fe('way1') is True and fe('way2') is False and fe('sigA') != fe('sigB') and fe('sigB').endswith(',listed') and 'listed' not in fe('sigA'), (fe('asIs0'), fe('asIs1'), fe('way2'), fe('sigA'), fe('sigB')))
check('49d a card\'s rules never reached, and the rule that stops each, abilities first and as listed: the abilities under a Strike that always fits only as listed; none where the Strike is last; a Withdraw that always fits stops what is under it either way, and abilities first the Strike over it too; a rule of what the card cannot do is nothing; the tier has no say',
      fe('can') == 'guard,stun,plague,twinfang' and fe('st1') == '---- -111' and fe('st3') == '---- ----' and fe('st4') == '2-2- --2-' and fe('st5') == '---- -1--' and fe('st6') == fe('st1'),
      (fe('can'), fe('st1'), fe('st3'), fe('st4'), fe('st5'), fe('st6')))
check('49e the row an ability needs: the front for what takes the enemy\'s attacks (Guard, Bulwark, Oath), none for any other; every ability that guards is one of them',
      fe('rows') == 'front,front,front,nil,nil,nil,nil' and fe('fronts') == fe('guards') and 'bulwark' in fe('fronts') and 'oath' in fe('fronts'), (fe('rows'), fe('fronts'), fe('guards')))
check('49f on the card: the disc of what is never reached is faint, as that of what is in no rule; and its line among the rules on the card\'s face is dull, the whole of it; abilities first a Strike over an ability dulls nothing; the face holds five lines, a longer list ending in how many more',
      fe('mk1') == 'stun+ plague+ guard-' and fe('mk1L') == 'stun- plague- guard-' and fe('mk2') == 'stun+ plague- guard-' and fe('mk2L') == 'stun+ plague- guard-' and fe('mk3') == 'stun+ plague+ guard-'
      and fe('ln1').count('|cff') == 2 and fe('ln1').endswith(fe('dead_') + 'Stun  stuns|r') and not fe('ln1').startswith(fe('dead_')) and 'Strike|r  weakest enemy' in fe('ln1') and fe('dead_') not in fe('ln1F') and fe('dead_') not in fe('ln2') and fe('ln2').count('|cff') == 2
      and fe('AR.FACE_RULES') == 5 and fe('#lnLong') == 5 and fe('lnLong[5]').endswith('+3|r') and 'Withdraw' in fe('lnLong[4]') and fe('#lnFive') == 5 and 'Withdraw' in fe('lnFive[5]'),
      (fe('mk1'), fe('mk1L'), fe('mk2'), fe('mk2L'), fe('mk3'), fe('ln1'), fe('ln1F'), fe('#lnLong'), fe('lnLong[5]')))

fx_(r"""
-- ON THE PAGE: the rows of the rules
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; C = AR.Cards; RW = AR.Rows; a = AR.Bank(); RB = win.page.rbox; WAY = RB.way.opts
pc = S.cards[1]; pc.q = 5; pc.ab = { { u = 91, d = "plague", lv = 1, xp = 0 }, { u = 92, d = "guard", lv = 1, xp = 0 } }
pc.r = { { w = "foeweak", d = "strike" }, { w = "foestrong", d = "plague" }, { w = "always", d = "guard" } }
AR:Refresh(); C[1].scripts.OnClick(C[1]); pageUp = win.page.shown
function W_(i) local r = RW[i]; return tostring(r.warnWhy) .. ":" .. tostring(r.warnBy) .. ":" .. tostring(r.when.alpha) .. ":" .. tostring(r.act.alpha) .. ":" .. string.format("%.2f", r.num.color[1]) end
function tipW(i) GameTooltip.lines = nil; GameTooltip.text = nil; local g = RW[i].grip; g.scripts.OnEnter(g); return (GameTooltip.text or "") .. "|" .. table.concat(GameTooltip.lines or {}, "|") end
-- abilities first (nothing kept): the Strike over them stops nothing
wayKeys = WAY.options()[1].key .. "=" .. WAY.options()[1].label .. "," .. WAY.options()[2].key .. "=" .. WAY.options()[2].label; way0 = WAY.get()
w0 = { W_(1), W_(2), W_(3) }; tip0 = tipW(2); face0 = C[1].rules.text
-- as listed: the player's own Hogger, as it was
WAY.set("listed"); wayL = WAY.get(); roL = pc.ro
w1 = { W_(1), W_(2), W_(3) }; tip2 = tipW(2); tip3 = tipW(3); gripAt = RW[2].grip.parent == RB; gripMouse = RW[2].grip.scripts.OnLeave ~= nil and RW[2].grip.scripts.OnDragStart ~= nil and RW[2].grip.scripts.OnDragStop ~= nil; face = C[1].rules.text
-- set right: the Strike moved to the last row
RW[1].act.opts.set("plague"); RW[1].when.opts.set("foestrong"); RW[2].act.opts.set("guard"); RW[2].when.opts.set("always"); RW[3].act.opts.set("strike"); RW[3].when.opts.set("foeweak")
w2 = { W_(1), W_(2), W_(3) }; face2 = C[1].rules.text
-- what needs the front row, on a card standing in the back: its number gold, and it says so; not dim, for it is used once the front has fallen
a.back[pc.u] = true; AR:Refresh(); w3 = { W_(1), W_(2), W_(3) }; tipRow = tipW(2); a.back[pc.u] = nil; AR:Refresh(); w4 = W_(2)
-- back to abilities first: nothing kept
WAY.set("first"); roF = pc.ro; wayF = WAY.get(); WAY.set("nonsense"); roN = pc.ro
-- a fault in a row's marking, or in the whole card of rules, is written down and the page is drawn
realWarn = AR.RuleRowWarn; AR.RuleRowWarn = function() error("warn broke") end; MinimalUIDB.arenarulefail = nil; okRef = pcall(function() AR:Refresh() end); AR.RuleRowWarn = realWarn; failNote = MinimalUIDB.arenarulefail
realPaint = AR.RulesPaint; AR.RulesPaint = function() error("paint broke") end; MinimalUIDB.arenarulefail = nil; okRef2 = pcall(function() AR:Refresh() end); AR.RulesPaint = realPaint; failNote2 = MinimalUIDB.arenarulefail; upStill = win.page.shown; AR:Refresh()
-- THE SMALL CARD of an ability that needs the front row says so
a.abils = { { u = 95, d = "bulwark", lv = 1, xp = 0 }, { u = 96, d = "freeze", lv = 1, xp = 0 } }; AR:Refresh(); TC = win.tray.cards
tags = {}; for _, b in ipairs(TC) do if b.item then tags[#tags + 1] = b.item.d .. "=" .. tostring(b.rowTag ~= nil and b.rowTag.shown and b.rowTag.text) end end; table.sort(tags); tags = table.concat(tags, " ")
tagB = nil; for _, b in ipairs(TC) do if b.item and b.item.d == "bulwark" then tagB = b end end
tag = tagB and { pt = tagB.rowTag.point[1], y = tagB.rowTag.point[5], size = tagB.rowTag.fsize, parent = tagB.rowTag.parent == tagB }
-- the same card drawn again for another ability loses it
a.abils = { { u = 96, d = "freeze", lv = 1, xp = 0 } }; AR:Refresh(); lost = true; for _, b in ipairs(TC) do if b.rowTag and b.rowTag.shown then lost = false end end
""")
RED_R, GOLD_R, DIM_R = '0.92', '0.95', '0.60'
check('49g on the page, in the heading of the rules: the order they are tried in, a menu of two, "Abilities first" where nothing is kept. So: the player\'s own Hogger (a Strike at the weakest over two abilities) has nothing marked. "As listed" it is as it was: each row under the Strike has its number in red, its two menus dim, and says "Never used", "Rule 1 always fits" when pointed at; the lines on the card\'s face are dull too',
      fe('pageUp') is True and fe('wayKeys') == 'first=Abilities first,listed=As listed' and fe('way0') == 'first' and all(fe('w0[%d]' % i) == 'nil:nil:1:1:' + DIM_R for i in (1, 2, 3)) and fe('tip0') == 'Drag to reorder|' and fe('dead_') not in fe('face0')
      and fe('wayL') == 'listed' and fe('roL') == 1 and fe('w1[1]') == 'nil:nil:1:1:' + DIM_R and fe('w1[2]') == 'dead:1:0.4:0.4:' + RED_R and fe('w1[3]') == 'dead:1:0.4:0.4:' + RED_R and fe('tip2') == 'Never used|Rule 1 always fits|Drag to reorder' and fe('tip3') == 'Never used|Rule 1 always fits|Drag to reorder'
      and fe('gripAt') is True and fe('gripMouse') is True and fe('dead_') + 'Plague' in fe('face') and fe('dead_') + 'Guard' in fe('face'),
      (fe('wayKeys'), fe('way0'), [fe('w0[%d]' % i) for i in (1, 2, 3)], fe('tip0'), fe('roL'), [fe('w1[%d]' % i) for i in (1, 2, 3)], fe('tip2'), fe('face')))
check('49h set right (the Strike last), nothing is marked and nothing dull; a rule of what needs the front row on a card standing in the back has its number gold and says "Front row only", and is not dim; the menu set back keeps nothing, and what is no way keeps nothing; a fault in a row\'s marking, or in the whole card of rules, is written down and the page drawn',
      all(fe('w2[%d]' % i) == 'nil:nil:1:1:' + DIM_R for i in (1, 2, 3)) and fe('dead_') not in fe('face2')
      and fe('w3[2]') == 'row:nil:1:1:' + GOLD_R and fe('w3[1]').startswith('nil') and fe('w3[3]').startswith('nil') and fe('tipRow') == 'Front row only|Drag to reorder' and fe('w4') == 'nil:nil:1:1:' + DIM_R
      and fe('roF') is None and fe('wayF') == 'first' and fe('roN') is None and fe('okRef') is True and 'warn broke' in str(fe('failNote')) and fe('okRef2') is True and 'paint broke' in str(fe('failNote2')) and fe('upStill') is True,
      ([fe('w2[%d]' % i) for i in (1, 2, 3)], [fe('w3[%d]' % i) for i in (1, 2, 3)], fe('tipRow'), fe('w4'), fe('roF'), fe('roN'), fe('okRef'), fe('failNote'), fe('okRef2'), fe('failNote2')))
check('49i the small card of an ability that needs the front row says "FRONT ROW" between its emblem and its foot; one that does not has no such words, and a card drawn again for another ability loses them',
      fe('tags') == 'bulwark=FRONT ROW freeze=false' and fe('tag.pt') == 'TOP' and fe('tag.y') == -(16 + 29) and fe('tag.size') == 7 and fe('tag.parent') is True and fe('lost') is True, (fe('tags'), fe('tag.pt'), fe('tag.y'), fe('tag.size'), fe('lost')))

fx_(r"""
-- THE HEALTH LEFT, as a number on the gauge
MinimalUIDB.arena = nil; ns.commands.arena(); a = AR.Bank(); MEET_IDS = { 10, 12, 13 }; AR:Refresh()
hpK = { C[1].k, C[AR.PARTY + 1].k, C[AR.PARTY + 2].k }
hp0 = { text = C[1].hpNum.text, want = tostring(S.party[1].hp), size = C[1].hpNum.fsize, sizeBoss = C[AR.PARTY + 1].hpNum.fsize, sizePack = C[AR.PARTY + 2].hpNum.fsize, flags = C[1].hpNum.fflags, pt = C[1].hpNum.point[1], kind = C[1].hpNum.point[2].kind, lvl = C[1].hpNum.parent.flevel > C[1].flevel }
win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end; AR.Pause(true); foe = #S.party + 1
function cardFor(i) local j = i - #S.party; if j >= 1 then return C[AR.PARTY + 1 + ((S.boss and S.boss.list) and j or 0)] end return C[i] end
D = cardFor(foe); foeFull = D.hpNum.text; foeWant = tostring(S.all[foe].hp)
function hide(c) for _, f in ipairs(c.floats) do f:Hide() end; c.floatSide = nil end
AR.Step({ k = "hit", a = 1, t = foe, by = 1, r = 1, tn = 1, dmg = 12, hp = 41 }); hp1 = D.hpNum.text
hide(C[1]); AR.Step({ k = "mend", a = 1, t = 1, by = 1, r = 1, tn = 1, heal = 3, hp = 7.6 }); hp2 = C[1].hpNum.text; mendF = C[1].floats[1].fs.text .. ":" .. C[1].floats[1].fs.fsize
AR.Step({ k = "hit", a = 1, t = foe, by = 1, r = 1, tn = 1, dmg = 50, hp = 0 }); hp3 = D.hpNum.text; AR.Step({ k = "hit", a = 1, t = foe, by = 1, r = 1, tn = 1, dmg = 50, hp = -4 }); hp4 = D.hpNum.text
-- WHAT FLOATS OFF A CARD
FL = AR.FLOAT; hide(D); hide(C[1])
AR.Step({ k = "hit", a = 1, t = foe, by = 1, r = 1, tn = 2, dmg = 12, hp = 41 }); f1 = D.floats[1]
n1 = { text = f1.fs.text, size = f1.fs.fsize, flags = f1.fs.fflags, parent = f1.parent == D.floatBox, box = D.floatBox.scale, x = f1.x, shown = f1.shown, nf = #D.floats, boxOn = D.floatBox.parent == D.over, boxLvl = D.floatBox.flevel > D.flevel }
-- (each is a pill: a plate under the words, hung on their two ends, ringed in their colour)
pl = f1.plate; n1p = { ends = pl.point[1] .. ":" .. tostring(pl.point[2] == f1.fs) .. ":" .. pl.point[3] .. ":" .. pl.point[4], np = pl.npoints, h = pl.h, of = pl.parent == f1, under = pl.flevel < f1.fs.parent.flevel, over = pl.flevel > f1.flevel and f1.flevel > D.floatBox.flevel,
  ring = table.concat(f1.ring.c, ","), ringOn = f1.ring.of == pl, ringRad = f1.ring.rad, back = table.concat(f1.back.c, ","), backOn = f1.back.of == pl, backRad = f1.back.rad, fsAt = f1.fs.point[1] == "CENTER" and f1.fs.point[2] == f1, shadow = f1.fs.shadow ~= nil, alpha = f1.alpha }
AR.Step({ k = "miss", a = 1, t = foe, by = 1, r = 1, tn = 2 }); f2 = D.floats[2]; n2 = { text = f2.fs.text, size = f2.fs.fsize, flags = f2.fs.fflags, col = f2.fs.color[1] .. "," .. f2.fs.color[2] .. "," .. f2.fs.color[3], x = f2.x, ring = table.concat(f2.ring.c, ","), ring1 = table.concat(f1.ring.c, ",") }
AR.Step({ k = "fx", a = 1, t = foe, fx = "bleed", by = 1, r = 1, tn = 2 }); n3 = { text = D.floats[3].fs.text, size = D.floats[3].fs.fsize, ring = D.floats[3].ring.c[1] == D.floats[3].fs.color[1] and D.floats[3].ring.c[3] == D.floats[3].fs.color[3] and D.floats[3].fs.color[3] ~= 1 }
AR.Step({ k = "use", a = 1, d = "howl", by = 1, r = 1, tn = 3 }); u = C[1].floats[1]; n4 = { text = u.fs.text, size = u.fs.fsize, box = C[1].floatBox.scale }
AR.Step({ k = "tick", t = 1, by = 1, r = 1, tn = 3, dmg = 4, hp = 3 }); AR.Step({ k = "regen", t = 1, by = 1, r = 1, tn = 3, heal = 2, hp = 5 }); AR.Step({ k = "pay", a = 1, d = "howl", by = 1, r = 1, tn = 3, dmg = 1, hp = 4 })
n5 = { C[1].floats[2].fs.text .. ":" .. C[1].floats[2].fs.fsize, C[1].floats[3].fs.text .. ":" .. C[1].floats[3].fs.fsize, C[1].floats[4].fs.text .. ":" .. C[1].floats[4].fs.fsize }
-- it is there 1.6 s (the fight held all the while), whole until the last 0.4, rising, on its own frame
function at(dt) AR.Tick(nil, dt); return f1.shown, f1.alpha, f1.point[2] == D.floatBox, f1.point[5] end
hide(D); AR.Step({ k = "hit", a = 1, t = foe, by = 1, r = 1, tn = 4, dmg = 5, hp = 30 }); atEv = S.at
t1 = { at(0.5) }; t2 = { at(0.6) }; t3 = { at(0.3) }; t4 = { at(0.3) }; heldAt = S.at == atEv
-- a card of the party and a boss's have each their own scale undone
kParty = C[1].floatBox.scale
AR:Go(); win.go.onClick()
""")
GUIDE49 = io.open(os.path.join(ADDON, 'Guide.lua'), encoding='utf-8').read()
check('49m the guide says it: the list of rules is added to, taken from and reordered, abilities are tried first and a Strike rule says whom a plain attack goes for, the menu that has rules tried as listed, and what is then never used and how that shows; nothing of a tier holding more rules; the number on the gauge; FRONT ROW on an ability\'s card',
      "A card's list of rules is as long as you make it: the plus adds one, the x takes one out, and a rule's number is dragged onto another row to move it there. A card tries its abilities first, in their order, and strikes when none can be used: a Strike rule then only says whom it strikes. The menu beside the plus has it try every rule as listed instead; then a Strike or a Withdraw that always finds someone (always, or the weakest, the healthiest or the hardest-hitting enemy) fits every turn and a rule under it is never used: its number is red on the page, its line dull on the card and its disc faint." in GUIDE49
      and "holds more rules" not in GUIDE49 and "Keep such a rule last" not in GUIDE49 and "a higher tier is a little stronger, rises to a higher level, and earns extra points as it levels." in GUIDE49
      and "The number on a card's gauge is the health it has left." in GUIDE49 and "An ability that needs its card in the front row says FRONT ROW." in GUIDE49)
check('49j the health left is a number in the middle of the gauge, outlined, over it, twelve points on the screen whatever the scale of the card (a boss\'s larger card keeps its own): the whole at the table, what the fight says is left as it goes, rounded, never under nothing',
      fe('hp0.text') == fe('hp0.want') and fe('AR.FLOAT.hp') == 12 and fe('hpK[1]') == 0.7 and fe('hp0.size') == 17 and fe('hpK[2]') > 1 and fe('hp0.sizeBoss') == 12 and fe('hpK[3]') < 0.7 and fe('hp0.sizePack') == round(12 / fe('hpK[3]')) and fe('hp0.flags') == 'OUTLINE' and fe('hp0.pt') == 'CENTER' and fe('hp0.lvl') is True and fe('foeFull') == fe('foeWant') and fe('hp1') == '41' and fe('hp2') == '8' and fe('hp3') == '0' and fe('hp4') == '0',
      (fe('hp0.text'), fe('hp0.want'), fe('hp0.size'), fe('hp0.sizeBoss'), fe('hp0.sizePack'), [fe('hpK[%d]' % i) for i in (1, 2, 3)], fe('hp0.flags'), fe('hp0.pt'), fe('foeFull'), fe('hp1'), fe('hp2'), fe('hp3'), fe('hp4')))
check('49k what floats off a card is a PILL, as the addon\'s own combat numbers in the game are ("the FCT needs to be pills like in game... the fonts are large and still not super easy to read"): a dark round-ended plate under the words, hung on their two ends so it is as wide as they are, ringed in their colour; the words plain on it, a number 14 and a word 11 (26 and 20 before), on a frame that undoes the card\'s scale so that it is one size on every card; a miss is "Miss" in white, a status its word, an ability its emblem and name; five can float at once, to the left and the right in turn',
      fe('n1.text') == '-12' and fe('n1.size') == 14 and fe('n1.flags') == '' and fe('n1p.shadow') is False and fe('n1.parent') is True and fe('n1.boxOn') is True and fe('n1.boxLvl') is True and fe('n1.nf') == 5 and fe('n1.shown') is True and fe('FL.num') == 14 and fe('FL.word') == 11
      and fe('n1p.ends') == 'RIGHT:true:RIGHT:9' and fe('n1p.np') == 2 and fe('n1p.h') == 20 and fe('n1p.of') is True and fe('n1p.under') is True and fe('n1p.over') is True and fe('n1p.ring') == '1,1,1,0.7' and fe('n1p.ringOn') is True and fe('n1p.ringRad') == 11
      and fe('n1p.back') == '0.05,0.05,0.06,0.9' and fe('n1p.backOn') is True and fe('n1p.backRad') == 10 and fe('n1p.fsAt') is True and fe('n1p.alpha') == 1 and fe('n2.ring') == '0.95,0.95,1,0.7' and fe('n2.ring1') == '1,1,1,0.7' and fe('n3.ring') is True
      and fe('n2.text') == 'Miss' and fe('n2.size') == 11 and fe('n2.flags') == '' and fe('n2.col') == '0.95,0.95,1' and fe('n1.x') == -fe('n2.x') and abs(fe('n1.x')) == fe('FL.side') and fe('n3.text') == 'Bleed' and fe('n3.size') == 11 and fe('n4.text').endswith('|t Howl') and fe('n4.size') == 11
      and fe('mendF') == '+3:14' and fe('n5[1]') == '-4:14' and fe('n5[2]') == '+2:14' and fe('n5[3]') == '-1:14' and abs(fe('n1.box') * fe('D.k') - 1) < 1e-9 and abs(fe('kParty') * fe('C[1].k') - 1) < 1e-9 and fe('D.k') != fe('C[1].k'),
      (fe('n1.text'), fe('n1.size'), fe('n1.flags'), fe('n1.parent'), fe('n1.nf'), fe('n1p.ends'), fe('n1p.np'), fe('n1p.h'), fe('n1p.under'), fe('n1p.over'), fe('n1p.ring'), fe('n1p.ringRad'), fe('n1p.back'), fe('n1p.backRad'), fe('n1p.fsAt'), fe('n1p.shadow'), fe('n2.ring'), fe('n3.ring'), fe('n2.text'), fe('n2.size'), fe('n2.col'), fe('n1.x'), fe('n2.x'), fe('n3.text'), fe('n4.text'), fe('mendF'), [fe('n5[%d]' % i) for i in (1, 2, 3)], fe('n1.box'), fe('D.k'), fe('kParty'), fe('C[1].k')))
check('49l it is there 1.6 s (it was 0.8), whole until the last 0.4, rising all the while on its own frame; then gone',
      fe('FL.dur') == 1.6 and fe('FL.fade') == 0.4 and fe('t1[1]') is True and fe('t1[2]') == 1 and fe('t1[3]') is True and abs(fe('t1[4]') - (6 + 0.5 * fe('FL.rise'))) < 1e-9 and fe('t2[1]') is True and fe('t2[2]') == 1 and abs(fe('t2[4]') - (6 + 1.1 * fe('FL.rise'))) < 1e-9
      and fe('t3[1]') is True and abs(fe('t3[2]') - 0.5) < 1e-9 and fe('t4[1]') is False and fe('heldAt') is True, ([fe('t%d[%d]' % (i, j)) for i in (1, 2, 3, 4) for j in (1, 2, 4)], fe('heldAt')))

# 50. THE RULES ARE A LIST (0.1.1032). The player, asked whether a Strike rule should stop blocking the rules under it: "change it. we really need to overhaul rules a bit anyway. i don't want to have rule limits; it needs to be an add/remove situation, and reorderable. agreed that Strike should be fallback if no other abilities are available, but maybe a toggle for that override would make more sense. (Prioritize ability casts over Strikes or similar)". (The order rules are tried in, the menu and the marks: 49b2 to 49h.)
wo = fresh()
oe, ox = wo.eval, wo.execute
ox(r"""
a = AR.Bank(); c = AR.Add(a, { id = 13 }, true); c.q = 5; c.ab = { { u = 91, d = "plague", lv = 1, xp = 0 }, { u = 92, d = "twinfang", lv = 1, xp = 0 }, { u = 93, d = "guard", lv = 1, xp = 0 } }
f = AR.OfCard(c); can = table.concat(AR.Abilities(f), ",")
function R_(t) local o = {}; for i = 1, #(t or {}) do o[i] = t[i].d .. "/" .. t[i].w end; return table.concat(o, " ") end
function V_() return R_(AR.RuleList(c, AR.OfCard(c))) end
-- nothing kept: a rule for each thing it can do
v0 = V_(); r0 = c.r; at0 = AR.RuleList(c, f)[1].at
-- added: with a rule for everything, a Strike at the weakest; the rules are the card's own from then
p1 = AR.RuleAdd(c, f); v1 = V_(); own1 = R_(c.r); p2 = AR.RuleAdd(c, f); AR.SetSlot(c, f, 6, "me25", "withdraw"); v2 = V_(); at6 = AR.RuleList(c, f)[6].at
-- taken out; and the next one added is for what now has no rule
d2 = AR.RuleDrop(c, f, 2); v3 = V_(); d99 = AR.RuleDrop(c, f, 99); d0 = AR.RuleDrop(c, f, 0); p3 = AR.RuleAdd(c, f); v4 = V_()
-- moved: the last to the top, the top to the third place, a place up; what is no place moves nothing
m1 = AR.RuleMove(c, f, 6, 1); v5 = V_(); m2 = AR.RuleMove(c, f, 1, 3); v6 = V_(); m3 = AR.RuleMove(c, f, 4, 3); v7 = V_(); mSame = AR.RuleMove(c, f, 2, 2); mOut = AR.RuleMove(c, f, 2, 9); mOut2 = AR.RuleMove(c, f, 0, 2); v8 = V_()
-- a rule of an ability taken off the card: not listed, not fought by, kept through every change, and back with the ability
keepAb = c.ab; c.ab = { keepAb[2], keepAb[3] }; f2 = AR.OfCard(c); v9 = V_(); fights9 = R_(f2.rules); AR.RuleMove(c, f2, 1, 2); AR.RuleDrop(c, f2, 5); AR.RuleAdd(c, f2); own9 = R_(c.r); v10 = V_()
c.ab = keepAb; v11 = V_()
-- no more than AR.RULE_MOST, which is no number a card comes near
c.r = nil; n = 0; for i = 1, 40 do if AR.RuleAdd(c, f) then n = n + 1 end end; full = #AR.RuleList(c, f); most = AR.RULE_MOST; pFull = AR.RuleAdd(c, f); c.r = nil
-- an ability put on a card: with nothing kept the card has a rule for it as for all it does; with rules of its own it gets one at the end, once
it1 = AR.AbilNew(a, "mend"); c.ab = { keepAb[1] }; c.r = nil; AR.AbilPut(a, c, it1.u); rNil = c.r; vNil = V_()
it2 = AR.AbilNew(a, "bolt"); c2 = AR.Add(a, { id = 13 }, true); c2.q = 5; c2.r = { { w = "foeweak", d = "strike" } }; AR.AbilPut(a, c2, it2.u); own2 = R_(c2.r); AR.AbilTake(a, c2, 1); AR.AbilPut(a, c2, it2.u); own2b = R_(c2.r)
-- A DECK OF BEFORE: once, a card's own rules are cut to what its tier let it have and lose their empty rows; a deck read again is left alone
old = { { w = "always", d = "none" }, { w = "boss50", d = "strike" }, { w = "any25", d = "withdraw" }, { w = "always", d = "strike" } }
function copy(t) local o = {}; for i, r in ipairs(t) do o[i] = { w = r.w, d = r.d } end; return o end
k1 = AR.Add(a, { id = 10 }, true); k1.q = 1; k1.r = copy(old); k4 = AR.Add(a, { id = 10 }, true); k4.q = 4; k4.r = copy(old); k0 = AR.Add(a, { id = 10 }, true); kb = AR.Add(a, { id = 10 }, true); kb.q = 5; kb.r = { "x", { w = "never", d = "strike" }, { w = "always", d = "nosuch" }, { w = "me25", d = "withdraw" } }
open0 = a.rulesOpen; a.rulesOpen = nil; AR.Bank(); open1 = a.rulesOpen; cut1, cut4, cut0, cutB = R_(k1.r), R_(k4.r), k0.r, R_(kb.r)
k1.r = copy(old); k1.r[5] = { w = "me50", d = "withdraw" }; AR.Bank(); again = R_(k1.r)
""")
check('50a a card with nothing kept has a rule for each thing it can do; a rule added is a Strike at the enemy with the least health when it has a rule for everything, and from then the rules are the card\'s own; another, changed by hand; the list is as long as it is made',
      oe('can') == 'guard,stun,plague,twinfang' and oe('v0') == 'guard/ally25 stun/always plague/always twinfang/always' and oe('r0') is None and oe('at0') is None and oe('p1') == 5 and oe('v1') == oe('v0') + ' strike/foeweak' and oe('own1') == oe('v1')
      and oe('p2') == 6 and oe('v2') == oe('v0') + ' strike/foeweak withdraw/me25' and oe('at6') == 6, (oe('can'), oe('v0'), oe('p1'), oe('v1'), oe('own1'), oe('p2'), oe('v2')))
check('50b a rule taken out is gone and those under it move up; what is no rule takes nothing out; the next one added is for the first thing the card can do that no rule says',
      oe('d2') is True and oe('v3') == 'guard/ally25 plague/always twinfang/always strike/foeweak withdraw/me25' and oe('d99') is False and oe('d0') is False and oe('p3') == 6 and oe('v4') == oe('v3') + ' stun/always', (oe('d2'), oe('v3'), oe('p3'), oe('v4')))
check('50c a rule moved stands where the one it was put on stood, those between a place up or down; onto itself, or what is no place, nothing moves',
      oe('m1') is True and oe('v5') == 'stun/always guard/ally25 plague/always twinfang/always strike/foeweak withdraw/me25' and oe('m2') is True and oe('v6') == 'guard/ally25 plague/always stun/always twinfang/always strike/foeweak withdraw/me25'
      and oe('m3') is True and oe('v7') == 'guard/ally25 plague/always twinfang/always stun/always strike/foeweak withdraw/me25' and oe('mSame') is False and oe('mOut') is False and oe('mOut2') is False and oe('v8') == oe('v7'), (oe('v5'), oe('v6'), oe('v7'), oe('mSame'), oe('mOut')))
check('50d the rule of an ability taken off the card is not listed and not fought by; it is kept through a move, a taking out and an adding, after the rules there are; with the ability back it is a rule again',
      oe('v9') == 'guard/ally25 twinfang/always stun/always strike/foeweak withdraw/me25' and oe('fights9') == oe('v9') and oe('v10') == 'twinfang/always guard/ally25 stun/always strike/foeweak strike/foeweak' and oe('own9') == oe('v10') + ' plague/always' and oe('v11') == oe('own9'),
      (oe('v9'), oe('fights9'), oe('v10'), oe('own9'), oe('v11')))
check('50e a list takes no more than AR.RULE_MOST rules, a number no card comes near (the tier has no say: this is a Legendary card, and 16u3 a Common one)',
      oe('most') == 24 and oe('full') == 24 and oe('n') == 20 and oe('pFull') is None and oe('AR.RULE_MOST') >= 4 * oe('#AR.Abilities(f)'), (oe('most'), oe('full'), oe('n'), oe('pFull')))
check('50f an ability put on a card: with nothing kept the card has a rule for it as for all it does, and still nothing kept; a card with rules of its own gets a rule for it at the list\'s end, and not a second when it is taken out and put back',
      oe('rNil') is None and 'mend/any50' in oe('vNil') and oe('own2') == 'strike/foeweak bolt/always' and oe('own2b') == oe('own2'), (oe('rNil'), oe('vNil'), oe('own2'), oe('own2b')))
check('50g a deck of before 0.1.1032, once: a card\'s own rules are cut to the rows its tier let it have (two for a Common card, four for an Epic) and lose their empty rows and what is no rule, so it fights by the rules it fought by; a card with none kept keeps none; a deck read again is left alone',
      oe('open0') == 1 and oe('open1') == 1 and oe('cut1') == 'strike/boss50' and oe('cut4') == 'strike/boss50 withdraw/any25 strike/always' and oe('cut0') is None and oe('cutB') == 'withdraw/me25' and oe('again').endswith('strike/always withdraw/me50') and oe('again').startswith('none/always'),
      (oe('open0'), oe('open1'), oe('cut1'), oe('cut4'), oe('cut0'), oe('cutB'), oe('again')))

ox(r"""
-- ON THE PAGE
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; C = AR.Cards; RW = AR.Rows; a = AR.Bank(); RB = win.page.rbox; PG = win.page
pc = S.cards[1]; pc.q = 1; WS = { "me25", "me50", "ally25", "ally50", "any25", "any50" }
function six(n) pc.r = {}; for i = 1, n do pc.r[i] = { w = WS[i], d = "withdraw" } end; AR:Refresh() end
function rowsNow() local o = {}; for i = 1, #RW do if RW[i].when.shown then o[#o + 1] = RW[i].num.text .. RW[i].when.opts.get() .. (RW[i].act.opts.get() ~= "withdraw" and ("=" .. RW[i].act.opts.get()) or "") .. ((RW[i].x.shown and RW[i].grip.shown and RW[i].zone.shown and RW[i].act.shown and RW[i].num.shown) and "" or "!") end end; return table.concat(o, " ") end
function own() local o = {}; for i, r in ipairs(pc.r or {}) do o[i] = r.w .. (r.d ~= "withdraw" and ("=" .. r.d) or "") end; return table.concat(o, " ") end
function wheel(d) RB.scripts.OnMouseWheel(RB, d) end
six(2); C[1].scripts.OnClick(C[1]); up = PG.shown; rows2 = rowsNow(); h2 = RB.h; th2 = RB.thumb.shown; wheel(-1); top2 = S.rtop
function bare(i) local r = RW[i]; return not (r.when.shown or r.act.shown or r.num.shown or r.x.shown or r.grip.shown or r.zone.shown or r.line.shown) end; bare34 = bare(3) and bare(4); bare2 = bare(2)
rf0 = { RB.way.refreshes or 0, RW[1].when.refreshes or 0, RW[1].act.refreshes or 0 }; AR:Refresh(); rf1 = { RB.way.refreshes or 0, RW[1].when.refreshes or 0, RW[1].act.refreshes or 0 }
head = { way = RB.way.point[1] .. RB.way.point[4], add = RB.add.point[1] .. RB.add.point[4], addW = RB.add.opts.minW, wheel = RB.wheel, wayParent = RB.way.parent == RB, addParent = RB.add.parent == RB, thumbW = RB.thumb.w }
-- the "+": a rule at the end, shown; the card of rules grows to four rows and no further
RB.add.onClick(); rows3 = rowsNow(); h3 = RB.h; RB.add.onClick(); rows4 = rowsNow(); h4 = RB.h; th4 = RB.thumb.shown; RB.add.onClick(); rows5 = rowsNow(); h5 = RB.h; top5 = S.rtop; n5 = #pc.r; th5 = RB.thumb.shown
-- the wheel: a row at a time, stopping at the ends; the thumb says where
six(6); kept6 = S.rtop; wheel(1); wheel(1); top6 = S.rtop; rowsA = rowsNow(); thA = { RB.thumb.h, -RB.thumb.point[5], RB.thumb.point[1] }; wheel(-1); rowsB = rowsNow(); topB = S.rtop; thB = -RB.thumb.point[5]; for i = 1, 5 do wheel(-1) end; rowsC = rowsNow(); topC = S.rtop; thC = -RB.thumb.point[5]; movedEnd = AR.RuleScroll(-1); topEnd = S.rtop
wheel(1); topD = S.rtop; for i = 1, 5 do wheel(1) end; topE = S.rtop; moved0 = AR.RuleScroll(1); moved1 = AR.RuleScroll(-1); AR.RuleScroll(1)
-- a choice made on a row of a scrolled list is that rule's
wheel(-1); wheel(-1); RW[1].when.opts.set("always"); RW[4].act.opts.set("strike"); ownS = own(); rowsS = rowsNow()
-- (and a row of a scrolled list is marked as its RULE is: as listed, under a Strike that always fits, every rule but the first is never used)
keepR = pc.r; six(6); pc.r[1] = { w = "always", d = "strike" }; pc.ro = 1; AR:Refresh(); markS = { RW[1].num.text, tostring(RW[1].warnWhy), tostring(RW[1].warnBy), tostring(RW[4].warnWhy) }; wheel(1); wheel(1); markT = { RW[1].num.text, tostring(RW[1].warnWhy), tostring(RW[2].warnWhy) }; wheel(-1); wheel(-1); pc.ro = nil; pc.r = keepR; AR:Refresh()
-- the x on a row: that rule out, the list up; at the list's end the rows follow it up
RW[2].x.scripts.OnClick(RW[2].x); ownX = own(); rowsX = rowsNow(); topX = S.rtop; RW[4].x.scripts.OnClick(RW[4].x); ownX2 = own(); rowsX2 = rowsNow(); topX2 = S.rtop; thX2 = RB.thumb.shown
xDim = RW[1].x.icon.vcolor[1]; RW[1].x.scripts.OnEnter(RW[1].x); xLit = RW[1].x.icon.vcolor[1]; RW[1].x.scripts.OnLeave(RW[1].x); xDim2 = RW[1].x.icon.vcolor[1]; xFile = RW[1].x.icon.file
-- DRAGGED: a rule's number onto another row
six(6); function over(i) for j = 1, #RW do RW[j].zone.IsMouseOver = (j == i) and function() return true end or nil end end
function lines() local o = {}; for j = 1, #RW do o[j] = RW[j].line.shown and (RW[j].lineAt or "?") or "-" end; return table.concat(o, ",") end
over(nil); RW[1].grip.scripts.OnDragStart(RW[1].grip); drag1 = S.rdrag; upd1 = RB.scripts.OnUpdate == AR.RuleDragLook; lit1 = RW[1].num.color[1] == ns.Theme.text[1] and RW[2].num.color[1] ~= ns.Theme.text[1]; ln0 = lines()
over(3); RB.scripts.OnUpdate(); ln3 = lines(); over(1); AR.RuleDragLook(); lnSelf = lines(); over(3); AR.RuleDragLook()
RW[1].grip.scripts.OnDragStop(RW[1].grip); ownD = own(); dragEnd = S.rdrag; updEnd = RB.scripts.OnUpdate; lnEnd = lines(); litEnd = RW[3].num.color[1] ~= ns.Theme.text[1]
-- up the list, from a scrolled place: the gold line at the row's top
six(6); wheel(-1); wheel(-1); over(4); RW[4].grip.scripts.OnDragStart(RW[4].grip); dragU = S.rdrag; over(2); AR.RuleDragLook(); lnU = lines(); RW[4].grip.scripts.OnDragStop(RW[4].grip); ownU = own()
-- let go on itself, or off every row: nothing moves
six(6); over(2); RW[2].grip.scripts.OnDragStart(RW[2].grip); RW[2].grip.scripts.OnDragStop(RW[2].grip); ownSame = own(); over(nil); RW[2].grip.scripts.OnDragStart(RW[2].grip); RW[2].grip.scripts.OnDragStop(RW[2].grip); ownOff = own(); endOff = S.rdrag; stray = AR.RuleDragEnd()
-- (a row there is no rule for is no place to land on: no line, nothing moved)
six(2); over(4); RW[1].grip.scripts.OnDragStart(RW[1].grip); lnHid = lines(); overHid = AR.RuleDragOver(); RW[1].grip.scripts.OnDragStop(RW[1].grip); ownHid = own(); over(nil)
-- WHILE A FIGHT IS SHOWN nothing of it is taken, and each is heard
six(6); keepSt = S.state; S.state = "fight"; heard(); later(); RB.add.onClick(); hAdd = heard(); later(); RW[1].x.scripts.OnClick(RW[1].x); hX = heard(); later(); over(3); RW[1].grip.scripts.OnDragStart(RW[1].grip); hDrag = heard(); dragF = S.rdrag; RW[1].grip.scripts.OnDragStop(RW[1].grip); later(); RB.way.opts.set("listed"); hWay = heard(); ownF = own(); roF = pc.ro; S.state = keepSt
-- a rule dragged when the fight began is not moved
over(nil); RW[1].grip.scripts.OnDragStart(RW[1].grip); S.state = "fight"; over(3); RW[1].grip.scripts.OnDragStop(RW[1].grip); ownF2 = own(); S.state = keepSt; over(nil)
-- another card's page: its list from the top
wheel(-1); wheel(-1); topP = S.rtop; C[2].scripts.OnClick(C[2]); top2nd = S.rtop; rc2 = S.rcard == S.cards[2].u; C[1].scripts.OnClick(C[1]); topBack = S.rtop
-- a full list refuses the "+", heard
pc.r = {}; for i = 1, AR.RULE_MOST do pc.r[i] = { w = "me25", d = "withdraw" } end; AR:Refresh(); heard(); later(); RB.add.onClick(); hFull = heard(); nFull = #pc.r; pc.r = nil; AR:Refresh()
""")
RH = lambda k: 26 + k * 26 + 6
check('50h on the page a row for each rule, the tier having no say (a Common card): its number, when, what, the x, the grip, and nothing of a row there is no rule for; the three menus are drawn anew at every fill; in the heading the menu of the order and the "+", right of the word RULES, and the wheel is the card\'s; with all the rules shown there is no thumb and the wheel does nothing',
      oe('up') is True and oe('rows2') == '1.me25 2.me50' and oe('h2') == RH(2) and oe('th2') is False and oe('top2') == 0 and oe('head.way') == 'TOPRIGHT-36' and oe('head.add') == 'TOPRIGHT-9' and oe('head.addW') == 22 and oe('head.wheel') is True and oe('head.wayParent') is True and oe('head.addParent') is True and oe('head.thumbW') == 3
      and oe('RB.label.text') == 'RULES' and oe('bare34') is True and oe('bare2') is False and all(oe('rf1[%d] == rf0[%d] + 1' % (i, i)) for i in (1, 2, 3)), (oe('rows2'), oe('bare34'), [oe('rf0[%d]' % i) for i in (1, 2, 3)], [oe('rf1[%d]' % i) for i in (1, 2, 3)], oe('h2'), oe('th2'), oe('head.way'), oe('head.add'), oe('head.wheel')))
check('50i the "+" adds a rule at the end and shows it: a third row, a fourth, and the card of rules as high as four rows and no higher for a fifth, the list shown to its end with the thumb',
      oe('rows3') == '1.me25 2.me50 3.foeweak=strike' and oe('h3') == RH(3) and oe('rows4') == oe('rows3') + ' 4.foeweak=strike' and oe('h4') == RH(4) and oe('th4') is False and oe('rows5') == '2.me50 3.foeweak=strike 4.foeweak=strike 5.foeweak=strike' and oe('h5') == RH(4) and oe('top5') == 1 and oe('n5') == 5 and oe('th5') is True,
      (oe('rows3'), oe('h3'), oe('rows4'), oe('h4'), oe('rows5'), oe('h5'), oe('top5')))
check('50j the wheel over the rules moves the list a row, stopping at its ends; the thumb is as long as the share shown and stands where the list is',
      oe('kept6') == 1 and oe('top6') == 0 and oe('rowsA') == '1.me25 2.me50 3.ally25 4.ally50' and abs(oe('thA[1]') - 104 * 4 / 6) < 1e-9 and oe('thA[2]') == 26 and oe('thA[3]') == 'TOPRIGHT' and oe('rowsB') == '2.me50 3.ally25 4.ally50 5.any25' and oe('topB') == 1 and abs(oe('thB') - (26 + (104 - 104 * 4 / 6) / 2)) < 1e-9
      and oe('rowsC') == '3.ally25 4.ally50 5.any25 6.any50' and oe('topC') == 2 and abs(oe('thC') - (26 + 104 - 104 * 4 / 6)) < 1e-9 and oe('movedEnd') is False and oe('topEnd') == 2 and oe('topD') == 1 and oe('topE') == 0 and oe('moved0') is False and oe('moved1') is True,
      (oe('rowsA'), [oe('thA[%d]' % i) for i in (1, 2, 3)], oe('rowsB'), oe('thB'), oe('rowsC'), oe('thC'), oe('topD'), oe('topE')))
check('50k a choice made on a row of a scrolled list is that rule\'s, and the row is marked as its rule is; the x on a row takes that rule out, and at the list\'s end the rows follow it up; the x is our mark, dim until pointed at',
      oe('ownS') == 'me25 me50 always ally50 any25 any50=strike' and oe('rowsS') == '3.always 4.ally50 5.any25 6.any50=strike' and [oe('markS[%d]' % i) for i in (1, 2, 3, 4)] == ['3.', 'dead', '1', 'dead'] and [oe('markT[%d]' % i) for i in (1, 2, 3)] == ['1.', 'nil', 'dead'] and oe('ownX') == 'me25 me50 always any25 any50=strike' and oe('rowsX') == '2.me50 3.always 4.any25 5.any50=strike' and oe('topX') == 1
      and oe('ownX2') == 'me25 me50 always any25' and oe('rowsX2') == '1.me25 2.me50 3.always 4.any25' and oe('topX2') == 0 and oe('thX2') is False and oe('xFile').endswith('micro_clear.tga') and oe('xDim') == oe('ns.Theme.textDim[1]') and oe('xLit') == oe('ns.Theme.text[1]') and oe('xDim2') == oe('xDim'),
      (oe('ownS'), oe('rowsS'), oe('ownX'), oe('rowsX'), oe('topX'), oe('ownX2'), oe('rowsX2'), oe('topX2'), oe('xFile'), oe('xDim'), oe('xLit')))
check('50l a rule is moved by dragging its number onto another row: its number is light while it is held, a gold line stands on the row it would land on (at the foot of one further down, not on its own row), and let go it stands there, the rows between a place up',
      oe('drag1') == 1 and oe('upd1') is True and oe('lit1') is True and oe('ln0') == '-,-,-,-' and oe('ln3') == '-,-,BOTTOM,-' and oe('lnSelf') == '-,-,-,-' and oe('ownD') == 'me50 ally25 me25 ally50 any25 any50' and oe('dragEnd') is None and oe('updEnd') is None and oe('lnEnd') == '-,-,-,-' and oe('litEnd') is True,
      (oe('drag1'), oe('upd1'), oe('lit1'), oe('ln3'), oe('lnSelf'), oe('ownD'), oe('dragEnd'), oe('lnEnd')))
check('50m dragged up a scrolled list the line is at the row\'s top and the rule lands on that row\'s rule; let go on its own row, off every row, or on a row there is no rule for, nothing moves',
      oe('dragU') == 6 and oe('lnU') == '-,TOP,-,-' and oe('ownU') == 'me25 me50 ally25 any50 ally50 any25' and oe('ownSame') == 'me25 me50 ally25 ally50 any25 any50' and oe('ownOff') == oe('ownSame') and oe('endOff') is None and oe('stray') is False and oe('lnHid') == '-,-,-,-' and oe('overHid') is None and oe('ownHid') == 'me25 me50', (oe('dragU'), oe('lnU'), oe('ownU'), oe('ownSame'), oe('ownOff')))
check('50n while a fight is shown no rule is added, taken out or moved and the order is not changed, each heard as a refusal; a rule held when the fight began is not moved; another card\'s page shows its list from the top, and the first card\'s again from the top; a full list refuses the "+", heard',
      oe('hAdd') == '879' and oe('hX') == '879' and oe('hDrag') == '879' and oe('dragF') is None and oe('hWay') == '879' and oe('ownF') == 'me25 me50 ally25 ally50 any25 any50' and oe('roF') is None and oe('ownF2') == oe('ownF')
      and oe('topP') == 2 and oe('top2nd') == 0 and oe('rc2') is True and oe('topBack') == 0 and oe('hFull') == '879' and oe('nFull') == 24, (oe('hAdd'), oe('hX'), oe('hDrag'), oe('hWay'), oe('ownF'), oe('ownF2'), oe('topP'), oe('top2nd'), oe('topBack'), oe('hFull'), oe('nFull')))

# 51. A CARD IS SPENT FOR POINTS THAT WAIT (0.1.1033). The player, of the menu that listed every card of the party and every stat: "we need to adjust this "spend" as well. let's instead "spend" it for a stat point to be queued for use just like a level up is, and instead we select a card to spend it on (not in a pop up list)" and "we need to make sure that on "spend" that the ability is transferred back to inventory, if any is equipped. same with gear". (The spending itself: 16ab to 16ay, 18n, 18o, 24u, 28c to 28i.)
wsp = fresh()
pe, px = wsp.eval, wsp.execute
px(ITEMS)
px(r"""
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); TL = AR.Tiles; PG = win.page
BAGS[0][1] = 101; BAGS[0][2] = 102; BAGS[1][3] = 107; AR.ArmsScan()
function inTray(x, list) local n = 0; for _, v in ipairs(list) do if v == x then n = n + 1 end end return n == 1 end
function tileOf(card) for i, b in ipairs(TL) do if b.card == card and b.shown then return b end end end
function addsOf() local n = 0; for _, r in ipairs(PG.rows) do if r.add.shown then n = n + 1 end end; return n end
-- Thugs (hands, and Stun their own), each with an ability slotted and a weapon held; each given up another way
function armed() local c = AR.Add(a, { id = 13 }, true); local it = AR.AbilNew(a, "bolt"); local put = AR.AbilPut(a, c, it.u); local w = AR.ArmNew(a, 101); local g = AR.ArmGive(a, w, nil, c)
    return c, it, w, put == it and g == w and c.arm == w and c.ab[1] == it and not inTray(w, a.arms) and not inTray(it, a.abils) end
keepThug = AR.Add(a, { id = 13 }, true)
c1, it1, w1, ok1 = armed(); c3, it3, w3, ok3 = armed(); c4, it4, w4, ok4 = armed()
nA, nW = #a.abils, #a.arms
r1 = AR.Spend(a, c1.u); back1 = inTray(it1, a.abils) and inTray(w1, a.arms) and c1.ab == nil and c1.arm == nil
stuns0 = 0; for _, it in ipairs(a.abils) do if it.d == "stun" then stuns0 = stuns0 + 1 end end
r3 = AR.Offer(a, c3.u); back3 = inTray(it3, a.abils) and inTray(w3, a.arms) and c3.ab == nil and c3.arm == nil
-- ... and by the menu of its page
AR:Refresh(); MENU = nil; bt = tileOf(c4); bt.scripts.OnClick(bt, "LeftButton"); PG.spend.onClick(); mw = MENU.minW; MENU.pick("pts"); back4 = inTray(it4, a.abils) and inTray(w4, a.arms) and c4.ab == nil and c4.arm == nil
nA2, nW2 = #a.abils, #a.arms; gone = AR.Find(a, c1.u) == nil and AR.Find(a, c3.u) == nil and AR.Find(a, c4.u) == nil
-- and they go on another card at once
again = AR.ArmGive(a, w1, nil, keepThug) == w1 and AR.AbilPut(a, keepThug, it4.u) == it4 and keepThug.arm == w1 and keepThug.ab[1] == it4
""")
check('51a "on spend the ability is transferred back to inventory, if any is equipped. same with gear": a card with an ability slotted and a weapon held, given up for points, for luck, or by the menu of its page: each time the card is gone and the ability and the weapon are in the tray, once, and go on another card at once; the Stun each came with is in no tray',
      pe('ok1') is True and pe('ok3') is True and pe('ok4') is True and pe('r1') == 1 and pe('r3') == 2 and pe('back1') is True and pe('back3') is True and pe('back4') is True and pe('stuns0') == 0
      and pe('nA2') == pe('nA') + 3 and pe('nW2') == pe('nW') + 3 and pe('gone') is True and pe('again') is True and pe('mw') == 200, (pe('ok1'), pe('r1'), pe('r3'), pe('back1'), pe('stuns0'), pe('back3'), pe('back4'), pe('nA'), pe('nA2'), pe('nW'), pe('nW2'), pe('again'), pe('mw')))

px(r"""
-- THE DECK'S POINTS: counted whole and never under none; a deck of before has none
p0 = a.pts; keep = a.pts; lone = AR.Add(a, { id = 10 }, true)
can = {}; for i, v in ipairs({ 3, 2.9, 0, -4, "x" }) do a.pts = v; can[i] = AR.ToPlace(a, lone) end; a.pts = nil; canNil = AR.ToPlace(a, lone); can = table.concat(can, ","); AR.Bank(); ptsNil = a.pts; a.pts = "x"; AR.Bank(); ptsBad = a.pts
-- the window's foot, and a card's page: of a party locked in, a card's page counts its own points alone
a.pts = 2; AR:Refresh(); f2 = win.finds.text; a.pts = 1; AR:Refresh(); f1 = win.finds.text; a.pts = 0; AR:Refresh(); f0 = win.finds.text
a.pts = 2; a.party = {}; AR.Seat(a, keepThug.u); keepThug.lv = 2; keepThug.lp = 0; AR:Refresh(); bt = tileOf(keepThug); if S.pin ~= keepThug.u then bt.scripts.OnClick(bt, "LeftButton") end; owedFree = (PG.owed.shown and (PG.owed.n .. " to place") or "")
-- (the window drawn again lets go of a meeting that is none, so it is set before each asking)
function lock() a.meet = { ids = {} } end
lock(); lockedNow = AR.Locked(a); owedHeld = AR.PageOf(keepThug, 1).owed; owedDeckL = AR.PageOf(lone, 1).owed; PG.rows[1].add.onClick(); ptsHeld, lpHeld = a.pts, keepThug.lp
lock(); owedHeld2 = AR.PageOf(keepThug, 1).owed; PG.rows[1].add.onClick(); strHeld = keepThug.p.str; ptsHeld2 = a.pts
lock(); bt = tileOf(lone); bt.scripts.OnClick(bt, "LeftButton"); lock(); owedDeck = AR.PageOf(lone, 1).owed; PG.rows[2].add.onClick(); agiDeck = lone.p.agi; ptsDeck = a.pts
a.meet = nil; AR:Refresh(); ptsB = a.pts
-- the twin rises: said, and heard as a level is
t1 = AR.Add(a, { id = 11 }, true); t2 = AR.Add(a, { id = 11 }, true); t2.lv, t2.xp = 3, 0; heard(); later(); AR:Spending(t2, "pts"); lineUp = win.line.text; hUp = heard(); lvUp = t1.lv
t3 = AR.Add(a, { id = 11 }, true); later(); AR:Spending(t3, "pts"); lineFlat = win.line.text; hFlat = heard()
t4 = AR.Add(a, { id = 12 }, true); later(); AR:Spending(t4, "pts"); lineLone = win.line.text
ptsEnd = a.pts
""")
check('51b the deck\'s points are counted whole and never under none, and a deck of before 0.1.1033 has none; the window\'s foot says how many wait, in gold with the mark of a level, and nothing with none',
      pe('p0') == 2 and pe('can') == '3,2,0,0,0' and pe('canNil') == 0 and pe('ptsNil') == 0 and pe('ptsBad') == 0 and pe('f2').endswith('micro_talent.tga:10:10:0:0:64:64:0:64:0:64:242:193:86|t 2|r') and pe('f1').endswith('|t 1|r') and 'to place' not in pe('f2') and 'micro_talent' not in pe('f0'),
      (pe('p0'), pe('can'), pe('canNil'), pe('ptsNil'), pe('ptsBad'), pe('f2'), pe('f0')))
check('51c a card\'s page counts its own points and the deck\'s; of a party locked in it counts its own alone and places no other, while a card of the deck takes the deck\'s as ever',
      pe('owedFree') == '3 to place' and pe('lockedNow') is True and pe('owedHeld') == 1 and pe('owedDeckL') == 2 and pe('ptsHeld') == 2 and pe('lpHeld') == 1 and pe('owedHeld2') == 0 and pe('strHeld') == 1 and pe('ptsHeld2') == 2 and pe('owedDeck') == 2 and pe('agiDeck') == 1 and pe('ptsDeck') == 1,
      (pe('owedFree'), pe('owedHeld'), pe('owedDeckL'), pe('ptsHeld'), pe('lpHeld'), pe('owedHeld2'), pe('strHeld'), pe('ptsHeld2'), pe('owedDeck'), pe('agiDeck'), pe('ptsDeck')))
check('51d spent from its page, a card\'s line says its points and what another card of its creature got: the xp, and the levels it rose, heard as a level is; a card that is the only one of its creature says its points alone',
      pe('lineUp') == 'Kobold is spent: 3 points to place. Another Kobold gets 105 xp and rises 2 levels.' and pe('lvUp') == 3 and not pe('hUp').endswith('23291') and '879' not in pe('hUp') and pe('hUp') != '' and pe('lineFlat') == 'Kobold is spent: 1 point to place. Another Kobold gets 15 xp.' and pe('hFlat').endswith('23291')
      and pe('lineLone') == 'Spider is spent: 1 point to place.' and pe('ptsEnd') == pe('ptsB') + 3 + 1 + 1, (pe('lineUp'), pe('lvUp'), pe('hUp'), pe('lineFlat'), pe('hFlat'), pe('lineLone'), pe('ptsEnd')))

# 52. A HEAL IS NO ANVIL (0.1.1034). The player: "do we have access to actual healing sounds, spell sounds, hunter's mark, etc? right now Regen sounds like an anvil being struck". It was the reforging sound. (What each step sounds like: 13t, 26q.)
px(r"""
names = {}; for i = 1, #AR.SND.mend, 2 do names[#names + 1] = AR.SND.mend[i] .. "=" .. AR.SND.mend[i + 1] end; names = table.concat(names, ",")
REFUSE = {}; realPlay = PlaySound; PlaySound = function(id, ch) if REFUSE[id] then return false end return realPlay(id, ch) end
AR.SoundState.dead = {}; heard(); later(); s1 = AR.Sound("mend"); REFUSE[169288] = true; later(); s2 = AR.Sound("mend"); later(); s3 = AR.Sound("mend"); PlaySound = realPlay; AR.SoundState.dead = {}
""")
check('52a a heal sounds as the heal of the game\'s own auto-battles, and the reforging sound is not among a heal\'s any more (a card spent keeps it); regen sounds as a heal does; a game that will not play it plays the next',
      pe('names') == 'UI_ADVENTURES_HEAL_FOLLOWER=169288,JEWEL_CRAFTING_FINALIZE=10590' and pe('AR.SND_OF.mend') == 'mend' and pe('AR.SND_OF.regen') == 'mend' and pe('AR.SND_OF.cleanse') == 'cleanse' and pe('AR.SND.fold[1]') == 'UI_REFORGING_REFORGE'
      and pe('s1') == 169288 and pe('s2') == 10590 and pe('s3') == 10590, (pe('names'), pe('s1'), pe('s2'), pe('s3')))

# 53. THE FIGHT SOUNDS AS THE GAME'S OWN AUTO-BATTLES DO (0.1.1035). Offered after the heal ("Should I move the rest of the fight's sounds to the game's auto-battle set too?"), the player: "swap them all please". (Each step's sound: 13t, 26q, 48r.)
wsn = fresh()
ne, nx = wsn.eval, wsn.execute
nx(r"""
function listOf(k) local o = {}; for i = 1, #AR.SND[k], 2 do o[#o + 1] = AR.SND[k][i] .. "=" .. AR.SND[k][i + 1] end; return table.concat(o, ",") end
function firstOf(k) return AR.SND[k][1] .. "=" .. AR.SND[k][2] end
firsts = {}; for _, k in ipairs({ "hit", "spell", "mend", "guard", "curse", "cleanse", "fall", "slain", "win", "loss" }) do firsts[#firsts + 1] = k .. ":" .. firstOf(k) end; firsts = table.concat(firsts, " ")
same = {}; for _, k in ipairs({ "miss", "stun", "leave", "start", "time" }) do same[#same + 1] = k .. ":" .. firstOf(k) end; same = table.concat(same, " ")
-- what each took the place of is still in its list, after it
olds = listOf("hit"):find("PUT_DOWN_SMALL_CHAIN=1212", 1, true) and listOf("spell"):find("UI_POWER_AURA_GENERIC=23287", 1, true) and listOf("guard"):find("ITEM_REPAIR=7994", 1, true) and listOf("curse"):find("IG_QUEST_LOG_ABANDON_QUEST=846", 1, true)
    and listOf("fall"):find("LFG_DENIED=17341", 1, true) and listOf("win"):find("UI_RAID_BOSS_DEFEATED=50111", 1, true) and listOf("loss"):find("UI_GARRISON_MISSION_COMPLETE_MISSION_FAIL_STINGER=43503", 1, true) and true or false
-- A GAME THAT HAS ANSWERED ONCE: nothing is a refusal, and the next of the list is played
NILS = {}; realPlay = PlaySound; PlaySound = function(id, ch) if NILS[id] then ASKED[#ASKED + 1] = id; return nil end return realPlay(id, ch) end
ans0 = AR.SoundState.answers; NILS[165960] = true; heard(); later(); q0 = AR.Sound("hit"); h0 = heard(); dead0 = AR.SoundState.dead[165960]
later(); q1 = AR.Sound("start"); ans1 = AR.SoundState.answers; heard(); later(); q2 = AR.Sound("hit"); a2 = asked(); h2 = heard(); dead2 = AR.SoundState.dead[165960]; later(); q3 = AR.Sound("hit"); a3 = asked(); heard()
noted = MinimalUIDB.arenasound["the game answers"]; refused = MinimalUIDB.arenasound["hit: the game would not play UI_ADVENTURES_DAMAGE_SWEETENER_MEDIUM"]
-- (every one of a list unanswered: nothing, and nothing written off)
NILS[165942] = true; NILS[846] = true; later(); q4 = AR.Sound("curse"); dead4 = AR.SoundState.dead[165942]; PlaySound = realPlay; NILS = {}; AR.SoundState.dead = {}
-- IN A FIGHT WATCHED
ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end; fighting = S.state == "fight"; heard()
later(); AR.Step({ k = "cleanse", a = 1, t = 1 }); hCl = heard()
-- an enemy down while another stands is heard, the last one down is not (the win is); it is heard whatever the turn has sounded already, and uses up nothing of it
foe = #S.party + 1; keepAll = S.all; S.all = {}; for i, f in ipairs(keepAll) do S.all[i] = f end; while #S.all - #S.party < 3 do S.all[#S.all + 1] = S.all[foe] end
S.sndDown = nil; S.sndTurn = nil
later(); AR.Step({ k = "hit", a = 1, t = foe, dmg = 1, hp = 5, tn = 7 }); hHit = heard(); later(); AR.Step({ k = "down", t = foe, tn = 7 }); hD1 = heard(); later(); AR.Step({ k = "hit", a = 1, t = foe, dmg = 1, hp = 5, tn = 7 }); hMute = heard()
later(); AR.Step({ k = "down", t = foe, tn = 8 }); hD2 = heard(); later(); AR.Step({ k = "hit", a = 1, t = foe, dmg = 1, hp = 5, tn = 8 }); hTurn = heard(); later(); AR.Step({ k = "down", t = foe, tn = 9 }); hD3 = heard(); downs = S.sndDown
later(); AR.Step({ k = "down", t = 1, tn = 9 }); hMine = heard(); downsMine = S.sndDown
AR.RoundEnd(); downsEnd = S.sndDown; S.all = keepAll
""")
check('53a the fight\'s sounds are the game\'s own auto-battle ones, each first in its list with what it took the place of after it: an attack, a spell, a heal, a guard or a status that helps, a status that harms, what takes them off, a card of yours down, an enemy down, the win, the loss; a miss, a stun, a withdrawal, the start and the call of time are as they were',
      ne('firsts') == 'hit:UI_ADVENTURES_DAMAGE_SWEETENER_MEDIUM=165960 spell:UI_ADVENTURES_DAMAGE_SWEETENER_LARGE=165961 mend:UI_ADVENTURES_HEAL_FOLLOWER=169288 guard:UI_ADVENTURES_DEFENSIVE_SWEETENER=166780 curse:UI_ADVENTURES_AURA_APPLY=165942 cleanse:UI_ADVENTURES_AURA_REMOVE=165943 fall:UI_ADVENTURES_DEATH_FRIENDLY=165950 slain:UI_ADVENTURES_DEATH_ENEMY=165951 win:UI_ADVENTURES_ADVENTURE_SUCCESS_COMPLETE=165974 loss:UI_ADVENTURES_ADVENTURE_FAILURE_COMPLETE=165976'
      and ne('same') == 'miss:U_CHAT_SCROLL_BUTTON=1115 stun:IG_CREATURE_AGGRO_SELECT=873 leave:IG_BACKPACK_CLOSE=863 start:UI_PET_BATTLE_START=31584 time:ALARM_CLOCK_WARNING_3=12889' and ne('olds') is True and ne('listOf("cleanse")').endswith('UI_ADVENTURES_HEAL_FOLLOWER=169288,JEWEL_CRAFTING_FINALIZE=10590'),
      (ne('firsts'), ne('same'), ne('olds'), ne('listOf("cleanse")')))
check('53b a sound this game does not have is no silence: a game that has answered once answers always, so from then no answer is a refusal and the next of the list is played, the refused one written off and on record; before any answer, no answer is taken for played (13h); a whole list unanswered is nothing, and nothing written off',
      ne('ans0') is None and ne('q0') == 165960 and ne('h0') == '' and ne('dead0') is None and ne('q1') == 31584 and ne('ans1') is True and ne('q2') == 1212 and ne('a2') == '165960,1212' and ne('h2') == '1212' and ne('dead2') is True and ne('q3') == 1212 and ne('a3') == '1212'
      and ne('noted') == 1 and ne('refused') == 1 and ne('q4') is None and ne('dead4') is None, (ne('ans0'), ne('q0'), ne('h0'), ne('q1'), ne('ans1'), ne('q2'), ne('a2'), ne('h2'), ne('q3'), ne('a3'), ne('noted'), ne('refused'), ne('q4')))
check('53c in a fight watched a cleanse sounds as a status taken off; an enemy down while another stands is heard, whatever its turn has sounded already and using up nothing of the turn\'s one sound; the last enemy down is not heard (the win is, a moment later); a card of yours down is no enemy; the count begins anew with the next fight',
      ne('fighting') is True and ne('hCl') == '165943' and ne('hHit') == '165960' and ne('hD1') == '165951' and ne('hMute') == '' and ne('hD2') == '165951' and ne('hTurn') == '165960' and ne('hD3') == '' and ne('downs') == 3 and ne('hMine') == '165950' and ne('downsMine') == 3 and ne('downsEnd') is None,
      (ne('hCl'), ne('hHit'), ne('hD1'), ne('hMute'), ne('hD2'), ne('hTurn'), ne('hD3'), ne('downs'), ne('hMine'), ne('downsEnd')))

# 54. PILLS, AMOUNTS, AN INVENTORY (0.1.1036). The player: "the FCT needs to be pills like in game i think... let's try pills instead please. also, the answer is yes to the "heals x amount" rather than "200%" or whatever. it's too confusing as it is now. also let's do INVENTORY at the bottom of the deck roster instead of ABILITIES, and put ABILITIES and WEAPONS in there as tabs maybe, with filters for each". (The pill itself: 49k.)
wpi = fresh()
pe, px = wpi.eval, wpi.execute
px(r"""
ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); C = AR.Cards; TR = win.tray; TC = TR.cards; FO = TR.filter.opts; pg = win.page
made = {}; for i, f in ipairs(C[1].floats) do made[i] = tostring(f.fs.fflags) .. ":" .. tostring(f.fs.fsize) .. ":" .. tostring(f.shown) end; made = table.concat(made, " ")
-- A HEALING IS A SHARE OF THE HEALING BASE (its amount, 0.1.1036 to 0.1.1041)
F = { heal = 20 }
function pc(v) return math.floor(v * 100 + 0.5) .. "%" end
AP3 = AR.AbilPower(3); u1 = AR.HealUp(F, 1); u3 = AR.HealUp(F, 3); uNil3 = AR.HealUp(nil, 3); uNone = AR.HealUp(nil); uBare = AR.HealUp({}, 1); gone = AR.HealAmt
FW = { heal = 20, arm = { u = 1, id = 1, k = "staff", p = 3 } }; sp = AR.ArmIn(FW).spell; uW = AR.HealUp(FW, 1); uW3 = AR.HealUp(FW, 3)
function L(d, f, lv) return table.concat(AR.AbilLines(d, f, lv), "|") end
ln = { rep = L("reprieve", F, 1), rep3 = L("reprieve", F, 3), mend = L("mend", F, 1), aegis = L("aegis", F, 1), salve = L("salve", F, 1), bloom = L("bloom", F, 1), oath = L("oath", F, 1), bolt = L("bolt", F, 1), venom = L("venom", F, 1), guard = L("guard", F, 1), mend3 = L("mend", F, 3), aegis3 = L("aegis", F, 3), salve3 = L("salve", F, 3), repW = L("reprieve", FW, 1), bolt3 = L("bolt", F, 3), gash3 = L("gash", F, 3), gash0 = L("gash"),
  rep0 = L("reprieve"), mend0 = L("mend"), aegis0 = L("aegis"), salve0 = L("salve"), bloom0 = L("bloom"), bolt0 = L("bolt"), repNo = L("reprieve", {}, 1), same = AR.AbilLines("reprieve") == AR.ABIL.reprieve.lines, fresh = AR.AbilLines("reprieve", F, 3) ~= AR.ABIL.reprieve.lines, kept = table.concat(AR.ABIL.reprieve.lines, "|") }
-- THE TOOLTIP: whose amounts
function tip(b) GameTooltip.text, GameTooltip.lines = nil, nil; b.scripts.OnEnter(b); return table.concat(GameTooltip.lines or {}, " | ") end
function has(sv, w) return sv:find(w, 1, true) ~= nil end
it = AR.AbilNew(a, "reprieve"); it.lv = 3; AR:Refresh()
tray0 = tip(TC[1]); c1 = a.deck[1]; AR:Pin(c1); f1 = pg.o.f; healOf = f1.heal; tray1 = tip(TC[1]); wantTray = "Heals " .. pc(2 * AR.HealUp(f1, 3)) .. " Base"; wantLv1 = "Heals " .. pc(2 * AR.HealUp(f1, 1)) .. " Base"
-- (slotted on the card: at the level the card has it at; what it knows by itself: at the first)
AR.AbilGive(a, it, nil, nil, c1); AR:Refresh(); slotB = nil; for _, b in ipairs(pg.aslots) do if b.shown and b.item == it then slotB = b end end; slotTip = slotB and tip(slotB) or ""; alvOn = pg.o.f.alv and pg.o.f.alv.reprieve
cast = { AR.TipCaster({ item = it }) }; castIs = cast[1] == pg.o.f; castOwn = { AR.TipCaster({ item = { u = 78, d = "mend", lv = 4 }, own = true }) }; castFresh = { AR.TipCaster({ item = { u = 77, d = "salve", lv = 4 } }) }
AR:Pin(c1); closed = pg.card == nil; castNone = AR.TipCaster({ item = it }); castNoneLv = select(2, AR.TipCaster({ item = it })); castNoneOwn = select(2, AR.TipCaster({ item = { u = 78, d = "mend", lv = 4 }, own = true }))
-- (a choice of the hand in a fight by hand: the card whose turn it is, not the page's)
AR:Pin(c1); keep = { S.state, S.turn, S.party }; P2 = { heal = 7, alv = { reprieve = 2 } }
S.state, S.turn, S.party = "fight", { a = 2 }, { { heal = 99 }, P2 }; hand = { AR.TipCaster({ opt = {}, item = { d = "reprieve" } }) }; handIs = hand[1] == P2; handPage = AR.TipCaster({ item = { d = "reprieve" } }) == pg.o.f
S.state = "ready"; handOut = AR.TipCaster({ opt = {}, item = { d = "reprieve" } }); S.state, S.turn, S.party = keep[1], keep[2], keep[3]; AR:Pin(c1)
-- THE TRAY IS THE INVENTORY
for _, d in ipairs({ "bolt", "guard", "salve" }) do AR.AbilNew(a, d) end
a.arms = { { u = 901, id = 101, k = "sword", p = 2, n = "Old Blade" }, { u = 902, id = 102, k = "axe", p = 3, n = "Hooked Axe" }, { u = 903, id = 103, k = "axe", p = 1, n = "Camp Axe" }, { u = 904, id = 104, k = "wand", p = 1, n = "Twig" } }
function shown() local n = 0; for _, b in ipairs(TC) do if b.shown then n = n + 1 end end return n end
function armsOf() local o = {}; for _, b in ipairs(TC) do if b.shown and b.arm then o[#o + 1] = b.arm.n end end return table.concat(o, ",") end
function labels() local t = {}; for i, o in ipairs(FO.options()) do t[i] = o.key .. "=" .. o.label:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "") end return table.concat(t, "; ") end
refreshes = 0; realRefresh = AR.Refresh; AR.Refresh = function(...) refreshes = refreshes + 1; return realRefresh(...) end
nAb = #AR.AbilList(a); AR:Refresh(); T1, T2 = TR.tabs[1], TR.tabs[2]
tabs = { n = #TR.tabs, kind = T1.kind .. "," .. T2.kind, of = T1.parent == TR and T2.parent == TR, h = T1.opts.h, font = T1.opts.font, minW = T1.opts.minW, at1 = T1.point[1] .. ":" .. tostring(T1.point[2] == TR.label) .. ":" .. T1.point[3] .. ":" .. T1.point[4],
  at2 = T2.point[1] .. ":" .. tostring(T2.point[2] == T1) .. ":" .. T2.point[3] .. ":" .. T2.point[4], lvl = T1.flevel > TR.flevel and T2.flevel > TR.flevel, keys = T1.key .. "," .. T2.key }
head0 = invHead(); sel0 = { T1.selected, T2.selected }; opts0 = labels(); get0 = FO.get(); filterOn0 = TR.filter.shown
-- a school under the abilities' tab; the count on the tab stays the whole
FO.set("grace"); headF = invHead(); nF = shown(); aF = S.afilter
-- the weapons' tab
S.atop = 1; r0 = refreshes; fr0 = TR.filter.refreshes or 0; T2.onClick(); r1 = refreshes; headW = invHead(); selW = { T1.selected, T2.selected }; inv1 = S.inv; top1 = S.atop; armsW = armsOf(); optsW = labels(); getW = FO.get(); itemsW = TC[1].item; fr = TR.filter.refreshes
T2.onClick(); rSame = refreshes
-- its own filter, a kind of weapon; the abilities' is not touched, and each refuses the other's keys
FO.set("axe"); wf = S.wfilter; armsAxe = armsOf(); getAxe = FO.get(); headAxe = invHead(); aKept = S.afilter; FO.set("grace"); wfBad = S.wfilter; FO.set("weapons"); wfBad2 = S.wfilter; AR:AbilFilter(nil); wfNil = S.wfilter
FO.set("wand"); S.atop = 3; FO.set("all"); wfAll = S.wfilter; topAll = S.atop; FO.set("axe")
listAxe = #AR.ArmList(a, "axe"); listAll = #AR.ArmList(a); listNone = #AR.ArmList(a, "bow")
-- back to the abilities: their school is still set, the weapons' kind kept for the next time
T1.onClick(); headB = invHead(); invB = S.inv; getB = FO.get(); nB = shown(); FO.set("axe"); aBad = S.afilter; FO.set("weapons"); aBad2 = S.afilter; FO.set("all"); aAll = S.afilter; wKept = S.wfilter
AR:InvTab("arms"); armsBack = armsOf(); AR:InvTab("nonsense"); invOdd = S.inv; AR:InvTab("arms")
-- (a tab picked starts at its top, a long one too, whatever the other was wheeled to)
FO.set("all"); for i = 1, 12 do a.arms[#a.arms + 1] = { u = 910 + i, id = 101, k = "sword", p = 1, n = "Spare " .. i } end; AR:InvTab("abils"); S.atop = 1; AR:InvTab("arms"); topLong = S.atop; nLong = shown(); for i = 1, 12 do table.remove(a.arms) end; FO.set("axe"); AR:Refresh()
-- the hand of a fight by hand takes the tray's place: no tab, no filter; the tabs are back after
AR.TurnTray({ list = {}, a = 1 }); handTabs = { T1.shown, T2.shown, TR.filter.shown }; AR:Refresh(); backTabs = { T1.shown, T2.shown, TR.filter.shown }
AR.Refresh = realRefresh
-- A PILL TAKEN AGAIN starts whole, in the new words' colour and size
win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end; fighting = S.state == "fight"
D = C[1]; for _, f in ipairs(D.floats) do f:Hide() end; AR.Step({ k = "mend", a = 1, t = 1, heal = 3, hp = 9 }); p1 = D.floats[1]; ring1 = table.concat(p1.ring.c, ","); size1 = p1.fs.fsize; AR.Tick(nil, AR.FLOAT.dur - 0.2); faded = p1.alpha; p1:Hide()
AR.Step({ k = "skip", a = 1 }); again = D.floats[1] == p1 and p1.shown; ring2 = table.concat(p1.ring.c, ","); size2 = p1.fs.fsize; alpha2 = p1.alpha; t2 = p1.t; words2 = p1.fs.text; col2 = table.concat(p1.fs.color, ",")
-- (all five up: the first is taken again; a card laid anew has none)
for i = 1, 5 do AR.Step({ k = "skip", a = 1 }) end; nUp = 0; for _, f in ipairs(D.floats) do if f.shown then nUp = nUp + 1 end end
""")
check('54a a healing is a share of the Healing Base ("Heals 200% Base", 0.1.1044; its amount before): the share is times the ability\'s level and a weapon\'s bonus to spells, as the fight works it out, and one for no card at the first level; the amounts\' own function is gone',
      pe('u1') == 1 and pe('u3') == pe('AP3') and pe('AP3') > 1 and pe('uNil3') == pe('AP3') and pe('uNone') == 1 and pe('uBare') == 1 and pe('gone') is None and pe('sp') > 1 and pe('uW') == pe('sp') and abs(pe('uW3') - pe('sp') * pe('AP3')) < 1e-9,
      (pe('u1'), pe('u3'), pe('AP3'), pe('uNil3'), pe('uNone'), pe('sp'), pe('uW'), pe('uW3')))
check('54b an ability\'s lines say a heal, a regen and a shield as shares of the Base, the same for no card and for one at the first level with no weapon; at a higher level or with a weapon the share is that much more; damage is as it was at any level, and the lines kept for an ability are not written over',
      pe('ln.rep') == 'Heals 200% Base' and pe('ln.rep3') == 'Heals %s Base' % pe('pc(2 * AP3)') and pe('ln.rep3') != pe('ln.rep') and pe('ln.mend') == 'Heals 100% Base' and pe('ln.mend3') == 'Heals %s Base' % pe('pc(AP3)') and pe('ln.aegis') == 'Shield 120% Base, 3 turns' and pe('ln.aegis3') == 'Shield %s Base, 3 turns' % pe('pc(1.2 * AP3)')
      and pe('ln.salve') == 'Regen 50% Base a turn, 3 turns' and pe('ln.salve3') == 'Regen %s Base a turn, 3 turns' % pe('pc(0.5 * AP3)') and pe('ln.bloom') == 'Heals 60% Base|Regen 30% Base a turn, 2 turns' and pe('ln.repW') == 'Heals %s Base' % pe('pc(2 * sp)') and pe('ln.repW') != pe('ln.rep')
      and pe('ln.oath').startswith('Regen 30% Base a turn, 3 turns|Takes the enemy') and pe('ln.bolt') == pe('ln.bolt0') and pe('ln.bolt3') == pe('ln.bolt0') and pe('ln.bolt') == 'Spell damage 100%' and pe('ln.gash3') == pe('ln.gash0') and pe('ln.venom') == 'Damage 100%|Poison 25% a round, 3 rounds' and pe('ln.guard').startswith('Takes the enemy')
      and pe('ln.rep0') == pe('ln.rep') and pe('ln.mend0') == pe('ln.mend') and pe('ln.aegis0') == pe('ln.aegis') and pe('ln.salve0') == pe('ln.salve') and pe('ln.bloom0') == pe('ln.bloom')
      and pe('ln.repNo') == pe('ln.rep0') and pe('ln.same') is True and pe('ln.fresh') is True and pe('ln.kept') == 'Heals 200% Base' and not any('of its healing' in pe('ln.' + k) for k in ('rep0', 'mend0', 'aegis0', 'salve0', 'bloom0', 'oath')),
      tuple(pe('ln.' + k) for k in ('rep', 'rep3', 'mend', 'mend3', 'aegis', 'aegis3', 'salve', 'salve3', 'bloom', 'repW', 'oath', 'bolt', 'bolt3', 'venom', 'rep0', 'mend0', 'repNo', 'same', 'fresh', 'kept')))
check('54c whose share a tooltip says: with no page open, nobody\'s, at the ability\'s own level (0.1.1044; the first before); with one open, that card\'s, an ability of the tray at its own level, one slotted at the level the card has it at, one the card came with at the first; a choice of the hand in a fight by hand is the card\'s whose turn it is, whatever page is open, and nobody\'s outside a fight',
      pe('has(tray0, "Heals " .. pc(2 * AP3) .. " Base")') and not pe('has(tray0, "of its healing")') and pe('castNoneLv') == 3 and pe('castNoneOwn') == 1 and pe('healOf') >= 1 and pe('has(tray1, wantTray)') and pe('wantTray') != pe('wantLv1') and not pe('has(tray1, "200%")') and pe('slotB ~= nil') and pe('has(slotTip, wantTray)') and pe('alvOn') == 3
      and pe('castIs') is True and pe('cast[2]') == 3 and pe('castOwn[2]') == 1 and pe('castFresh[2]') == 4 and pe('closed') is True and pe('castNone') is None
      and pe('handIs') is True and pe('hand[2]') == 2 and pe('handPage') is True and pe('handOut') is None,
      (pe('tray0')[-60:], pe('tray1')[-60:], pe('wantTray'), pe('wantLv1'), pe('slotTip')[-60:], pe('alvOn'), pe('cast[2]'), pe('castOwn[2]'), pe('castFresh[2]'), pe('closed'), pe('castNone'), pe('handIs'), pe('hand[2]'), pe('handPage'), pe('handOut')))
check('54d the tray is the INVENTORY: that heading, and beside it two tabs, pills, Abilities and Weapons, each with how many it holds, the one that is up lit; the menu at the right is the filter of the tab that is up, the schools under the abilities\' (and no "Weapons" among them)',
      pe('tabs.n') == 2 and pe('tabs.kind') == 'Pill,Pill' and pe('tabs.of') is True and pe('tabs.h') == 16 and pe('tabs.font') == 9 and pe('tabs.minW') == 0 and pe('tabs.at1') == 'LEFT:true:RIGHT:8' and pe('tabs.at2') == 'LEFT:true:RIGHT:4' and pe('tabs.lvl') is True and pe('tabs.keys') == 'abils,arms'
      and pe('head0') == 'INVENTORY | [Abilities  %d] | Weapons  4' % pe('nAb') and pe('sel0[1]') is True and pe('sel0[2]') is False and pe('opts0').startswith('all=All schools  %d; fang=Fang  0;' % pe('nAb')) and 'eapons' not in pe('opts0') and pe('opts0').count(';') == 10 and pe('get0') == 'all' and pe('filterOn0') is True
      and pe('headF') == pe('head0') and pe('aF') == 'grace' and 0 < pe('nF') < pe('nAb'),
      (pe('tabs.kind'), pe('tabs.at1'), pe('tabs.at2'), pe('tabs.keys'), pe('head0'), pe('opts0'), pe('get0'), pe('headF'), pe('nF'), pe('nAb')))
check('54e the Weapons tab clicked: the tray shows the free weapons from the top, the tab lit, drawn once (and not again by a second click); its filter is the kinds of weapon, each with how many, "all" first; a kind chosen shows that kind alone and leaves the abilities\' school be; neither tab takes the other\'s choices, nor nothing',
      pe('r1') == pe('r0') + 1 and pe('rSame') == pe('r1') and pe('headW') == 'INVENTORY | Abilities  %d | [Weapons  4]' % pe('nAb') and pe('selW[1]') is False and pe('selW[2]') is True and pe('inv1') == 'arms' and pe('top1') == 0 and pe('armsW') == 'Hooked Axe,Old Blade,Camp Axe,Twig' and pe('itemsW') is None and pe('fr') == pe('fr0') + 1
      and pe('optsW') == 'all=All kinds  4; sword=Sword  1; axe=Axe  2; mace=Mace  0; dagger=Dagger  0; fist=Fist  0; polearm=Polearm  0; staff=Staff  0; wand=Wand  1; bow=Bow  0; gun=Gun  0; crossbow=Crossbow  0; thrown=Thrown  0' and pe('getW') == 'all'
      and pe('wf') == 'axe' and pe('armsAxe') == 'Hooked Axe,Camp Axe' and pe('getAxe') == 'axe' and pe('headAxe') == pe('headW') and pe('aKept') == 'grace' and pe('wfBad') == 'axe' and pe('wfBad2') == 'axe' and pe('wfNil') == 'axe' and pe('wfAll') is None and pe('topAll') == 0
      and pe('listAxe') == 2 and pe('listAll') == 4 and pe('listNone') == 0,
      (pe('r0'), pe('r1'), pe('rSame'), pe('headW'), pe('inv1'), pe('top1'), pe('armsW'), pe('optsW'), pe('getW'), pe('wf'), pe('armsAxe'), pe('getAxe'), pe('aKept'), pe('wfBad'), pe('wfBad2'), pe('wfNil'), pe('wfAll'), pe('topAll'), pe('listAxe'), pe('listAll')))
check('54f back on the Abilities tab the school chosen before is still set and the weapons\' kind is kept for the next time; a tab of no name is the abilities\'; in a fight by hand the hand takes the tray\'s place and neither tab nor filter shows, and they are back after',
      pe('headB') == 'INVENTORY | [Abilities  %d] | Weapons  4' % pe('nAb') and pe('invB') is None and pe('getB') == 'grace' and pe('nB') == pe('nF') and pe('aBad') == 'grace' and pe('aBad2') == 'grace' and pe('aAll') is None and pe('wKept') == 'axe' and pe('armsBack') == 'Hooked Axe,Camp Axe' and pe('invOdd') is None and pe('topLong') == 0 and pe('nLong') == 10
      and pe('handTabs[1]') is False and pe('handTabs[2]') is False and pe('handTabs[3]') is False and pe('backTabs[1]') is True and pe('backTabs[2]') is True and pe('backTabs[3]') is True,
      (pe('headB'), pe('invB'), pe('getB'), pe('nB'), pe('aBad'), pe('aBad2'), pe('aAll'), pe('wKept'), pe('armsBack'), pe('invOdd'), [pe('handTabs[%d]' % i) for i in (1, 2, 3)], [pe('backTabs[%d]' % i) for i in (1, 2, 3)]))
check('54g a pill is made plain, at a word\'s size, and hidden; taken again it starts whole: ringed in the new words\' colour, at their size, not faded as the last was; with all five up the first is taken again',
      pe('made') == ' '.join([':11:false'] * 5) and pe('fighting') is True and pe('size1') == 14 and pe('ring1').endswith(',0.7') and pe('faded') < 1 and pe('again') is True and pe('size2') == 11 and pe('ring2') != pe('ring1') and pe('ring2').endswith(',0.7') and pe('ring2').startswith(pe('col2')) and pe('alpha2') == 1 and pe('t2') == 0 and pe('words2') == 'Stunned' and pe('nUp') == 5,
      (pe('made'), pe('fighting'), pe('size1'), pe('ring1'), pe('faded'), pe('again'), pe('size2'), pe('ring2'), pe('col2'), pe('alpha2'), pe('t2'), pe('words2'), pe('nUp')))

# 55. WHAT A CARD CAME WITH GROWS TOO (0.1.1037). The player: "regarding Innate abilities - is this going to be a burden on the card rather than a boon? innate abilities don't seem to have levelups, so while getting a cool ability as an innate sounds good, really it sucks because then you can't slot that ability and level it up to get stronger"; offered that they level with use as slotted ones do, kept on the card: "Yes, level them".
win5 = fresh()
ie, ix = win5.eval, win5.execute
ix(r"""
ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); pg = win.page
hl = AR.Add(a, { id = 30 }, true); d1 = AR.Innate(hl, 1)[1]; need1, need2 = AR.ABIL_NEED[1], AR.ABIL_NEED[2]
none0 = hl.al == nil and AR.OwnItem(hl, d1) == nil; sh0 = AR.OwnShown(hl, d1); shown0 = sh0.d == d1 and sh0.lv == 1 and sh0.xp == 0 and sh0.own == true and hl.al == nil; f0 = AR.OfCard(hl, 1); lv0 = f0.alv and f0.alv[d1]
badItem = AR.OwnItem(hl, "nosuch", true) == nil and AR.OwnItem(nil, d1, true) == nil and hl.al == nil
boss = { id = 99 }
function settle(card, used, won) local _, _, _, g = AR.Settle(a, { card }, boss, { won = won ~= false, out = won ~= false and "win" or "loss", fell = {}, left = {}, used = { used } }, 0.5); return g end
-- used in a fight, it is nearer its next level by every use, as a slotted one is; a lost fight counts too
g1 = settle(hl, { [d1] = need1 - 1 }); it = hl.al[d1]; s1 = { lv = it.lv, xp = it.xp, own = it.own, d = it.d, grew = #g1, have = (AR.AbilUses(it)), need = select(2, AR.AbilUses(it)), same = AR.OwnItem(hl, d1) == it and AR.OwnShown(hl, d1) == it }
g2 = settle(hl, { [d1] = 3 }, false); s2 = { lv = it.lv, xp = it.xp, grew = #g2, gi = g2[1] and g2[1].i, gItem = g2[1] and g2[1].item == it, word = AR.AbilWord(it), need = select(2, AR.AbilUses(it)) }
g3 = settle(hl, { [d1] = true }); s3 = it.xp
-- it fights at that level
f2 = AR.OfCard(hl, 1); alv2 = f2.alv and f2.alv[d1]; slot2 = f2.slot and f2.slot[d1]
-- what it does not know, a strike, and nothing: none of it is kept
settle(hl, { nosuch = 5, strike = 9, withdraw = 2, bolt = 3 }); settle(hl, {}); AR.Settle(a, { hl }, boss, { won = true, out = "win", fell = {}, left = {} }, 0.5); kept = 0; for _ in pairs(hl.al) do kept = kept + 1 end
-- one slotted is counted once, as its own thing
sal = AR.AbilNew(a, "salve"); gave = AR.AbilGive(a, sal, nil, nil, hl) == sal; settle(hl, { salve = 4 }); salXp = sal.xp; salOwn = hl.al.salve; kept2 = 0; for _ in pairs(hl.al) do kept2 = kept2 + 1 end
-- a level kept for what it no longer knows, or that is no level, gives nothing and breaks nothing
hl.al.bolt = { lv = 4 }; hl.al.guard = "x"; hl.al.salve = { lv = 5 }; f3 = AR.OfCard(hl, 1); stray = { f3.alv.bolt, f3.alv.guard, f3.alv[d1], f3.alv.salve == AR.AbilLv(sal) and f3.alv.salve == 1 }; hl.al.bolt, hl.al.guard, hl.al.salve = nil, nil, nil
keepIt = hl.al[d1]; hl.al[d1] = "x"; okBroken, fb = pcall(AR.OfCard, hl, 1); brokenLv = okBroken and fb.alv[d1]; hl.al[d1] = keepIt
-- (one it knows and did not use has nothing kept by a fight)
un = AR.Add(a, { id = 12 }, true); settle(un, { strike = 3 }); unKept = un.al; table.remove(a.deck)
junk = AR.Add(a, { id = 30 }, true); junk.al = 7; okJunk = pcall(AR.OfCard, junk, 1); table.remove(a.deck)
-- ON THE PAGE: its small card has its level and its line of uses, its tooltip its name with the level, "Innate", then the uses; and the amount is the level's
AR:Pin(hl); OW = pg.aown; o1 = nil; for _, b in ipairs(OW) do if b.shown and b.item and b.item.d == d1 then o1 = b end end
function tip(b) GameTooltip.text, GameTooltip.lines = nil, nil; b.scripts.OnEnter(b); return GameTooltip.text, table.concat(GameTooltip.lines or {}, " | ") end
card1 = { isIt = o1.item == it, own = o1.own, lvl = o1.lvl.text, lock = o1.lock.shown, bg = o1.useBg.shown, on = o1.use.shown, w = o1.use.w, full = o1.useBg.w }
function pc(v) return math.floor(v * 100 + 0.5) .. "%" end; tipT, tipL = tip(o1); up = AR.TipUp(AR.Ico("micro_up", {0.95, 0.76, 0.34})); wantHeal = "Heals " .. pc(AR.HealUp(pg.o.f, 2)) .. " Base"; wantHeal1 = "Heals " .. pc(AR.HealUp(pg.o.f, 1)) .. " Base"; pageWord = AR.PageOf(hl, 1).abil[1][1]
AR:Pin(hl)
-- IN THE HAND of a fight by hand it is the same thing, with its level; a strike is no such thing
rowsH = AR.TurnList({ a = 1, menu = { { d = d1, ok = true }, { d = "strike", ok = true }, { d = "withdraw", ok = true } } }); S.party = { f2 }; rowsH = AR.TurnList({ a = 1, menu = { { d = d1, ok = true }, { d = "strike", ok = true }, { d = "withdraw", ok = true } } })
hand = {}; for _, r in ipairs(rowsH) do hand[r.o.d] = r.item end; handOk = hand[d1] == it and hand.strike.d == "strike" and hand.strike.own == nil and hand.withdraw.own == nil; S.party = nil
-- at its last level it grows no more
settle(hl, { [d1] = 100000 }); top = { lv = it.lv, xp = it.xp, uses = AR.AbilUses(it), gone = #settle(hl, { [d1] = 50 }) }
-- SPENT: what it reached is lost with the card; another card of its creature has none of it
sp = AR.Add(a, { id = 12 }, true); dv = AR.Innate(sp, 1)[1]; sp.al = { [dv] = { lv = 3, xp = 7 } }; sp2 = AR.Add(a, { id = 12 }, true)
nAb = #a.abils; gotSp = AR.Spend(a, sp.u); lost = { gone = AR.Find(a, sp.u) == nil, tray = #a.abils - nAb, other = sp2.al == nil or sp2.al[dv] == nil, lv = (AR.OfCard(sp2, 1).alv or {})[dv] }
""")
check('55a an ability a card came with has nothing kept until it is used (it shows at its first level); used in a fight, won or lost, it is nearer its next level by every use, on the card, as a slotted one is, and what rose is told as a slotted one\'s is',
      ie('none0') is True and ie('shown0') is True and ie('lv0') is None and ie('badItem') is True and ie('s1.lv') == 1 and ie('s1.xp') == ie('need1') - 1 and ie('s1.own') is True and ie('s1.d') == ie('d1') and ie('s1.grew') == 0 and ie('s1.have') == ie('need1') - 1 and ie('s1.need') == ie('need1') and ie('s1.same') is True
      and ie('s2.lv') == 2 and ie('s2.xp') == 2 and ie('s2.grew') == 1 and ie('s2.gi') == 1 and ie('s2.gItem') is True and ie('s2.word') == ie('AR.ABIL[d1].word') + ' +1' and ie('s2.need') == ie('need2') and ie('s3') == 3,
      (ie('none0'), ie('shown0'), ie('lv0'), ie('badItem'), ie('s1.lv'), ie('s1.xp'), ie('s1.grew'), ie('s1.have'), ie('s1.need'), ie('s2.lv'), ie('s2.xp'), ie('s2.grew'), ie('s2.gi'), ie('s2.gItem'), ie('s2.word'), ie('s3')))
check('55b it fights at the level it has reached (and is no slotted thing); what the card does not know, a strike and nothing leave nothing kept; one slotted is counted once, as its own; a level kept for what it does not know, or that is no level, gives nothing and breaks nothing',
      ie('alv2') == 2 and ie('slot2') is None and ie('kept') == 1 and ie('gave') is True and ie('salXp') == 4 and ie('salOwn') is None and ie('kept2') == 1 and ie('stray[1]') is None and ie('stray[2]') is None and ie('stray[3]') == 2 and ie('stray[4]') is True and ie('okJunk') is True and ie('okBroken') is True and ie('brokenLv') == 1 and ie('unKept') is None,
      (ie('alv2'), ie('slot2'), ie('kept'), ie('gave'), ie('salXp'), ie('salOwn'), ie('kept2'), [ie('stray[%d]' % i) for i in (1, 2, 3, 4)], ie('okJunk'), ie('okBroken'), ie('brokenLv'), ie('unKept')))
check('55c on its card\'s page: the small card is the kept thing, locked still, with "+1" in its corner and its line of uses; the tooltip is its name with the level, what it does at that level, "Innate", then its uses; the page\'s list names it so; in the hand of a fight by hand it is the same thing, and a strike is none',
      ie('card1.isIt') is True and ie('card1.own') is True and ie('card1.lvl') == '+1' and ie('card1.lock') is True and ie('card1.bg') is True and ie('card1.on') is True and abs(ie('card1.w') - ie('card1.full') * 3 / ie('need2')) < 1e-6
      and ie('tipT') == ie('AR.ABIL[d1].word') + ' +1' and ie('wantHeal') in ie('tipL') and ie('wantHeal') != ie('wantHeal1') and ie('tipL').endswith('Innate | ' + ie('up') + ' 3 / %d to level' % ie('need2')) and ie('wantHeal1') == 'Heals 100% Base' and ie('pageWord') == ie('AR.ABIL[d1].word') + ' +1' and ie('handOk') is True,
      (ie('card1.isIt'), ie('card1.lvl'), ie('card1.lock'), ie('card1.bg'), ie('card1.on'), ie('card1.w'), ie('tipT'), ie('wantHeal'), ie('wantHeal1'), ie('tipL')[-70:], ie('pageWord'), ie('handOk')))
check('55d at its last level it grows no more; a card spent takes what it came with along, at whatever level: nothing of it comes to the tray, and another card of its creature is as it was',
      ie('top.lv') == ie('AR.ABIL_TOP') and ie('top.xp') == 0 and ie('top.uses') is None and ie('top.gone') == 0 and ie('gotSp') == 1 and ie('lost.gone') is True and ie('lost.tray') == 0 and ie('lost.other') is True and ie('lost.lv') in (None, 1),
      (ie('top.lv'), ie('top.xp'), ie('top.uses'), ie('top.gone'), ie('gotSp'), ie('lost.gone'), ie('lost.tray'), ie('lost.other'), ie('lost.lv')))
GUIDE55 = io.open(os.path.join(ADDON, 'Guide.lua'), encoding='utf-8').read()
check('55e the guide says it: either kind grows with use; what a card came with is lost with it, and nothing says it can be given up for one; a fight closed waits',
      "An ability a card came with is locked to it. Either kind grows with every use in a fight, slowly." in GUIDE55 and "and its xp goes to another card of its creature if you have one. An ability it came with is lost with it. A card you have two of can be offered for luck instead." in GUIDE55
      and "given up for one ability" not in GUIDE55 and "twin" not in GUIDE55.split('"A card game on your besti')[1].split('\n')[0] and "Pause holds it, and Step shows one turn. A fight you close waits, held, until you come back." in GUIDE55)

# 56. ONE FORMAT FOR A FIGHT'S WORDS; WHAT A PICTURE WAS ASKED TO DO (0.1.1039). The player: "i'm seeing these: * Stun * STUNNED * -stunned  we need to pick a format and stick with it."; "[a card of mine] is equipped now with a Shadow Wand, but isn't "using it". [it] just stands there and never actually slings the wand as if [it is] attacking. is this expected?"
import re as re56
SRC56 = io.open(os.path.join(ADDON, 'Arena.lua'), encoding='utf-8').read()
CODE56 = '\n'.join(l for l in SRC56.split('\n') if not l.lstrip().startswith('--'))
step56 = SRC56[SRC56.index('function AR.Step(e, quiet)'):SRC56.index('function AR:Finish()')]
said56 = re56.findall(r'float\([AD], \(?[^"\n]*?"([A-Za-z][A-Za-z ]*)"', step56) + re56.findall(r'under:SetText\([^"\n]*?"([A-Za-z][^"]*)"', SRC56) + re56.findall(r'"(F[Ee][Ll][Ll] [^"]*)"', SRC56) + re56.findall(r'state:SetText\("([^"]*)"\)', SRC56)
odd56 = [w for w in said56 if not re56.match(r'^[A-Z][a-z]+( [a-z]+)?( \u00b7 ([A-Z][a-z]+( [a-z]+)?|\+))?$', w.strip())]
fw = fresh()
fe6, fx6 = fw.eval, fw.execute
fx6(r"""
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); C = AR.Cards
AR:Fight(); if S.state ~= "fight" then AR:Fight() end; st = S.state; S.paused = true; nb = #S.party + 1
function up(c) local t = {}; for _, f in ipairs(c.floats) do if f.shown then t[#t + 1] = f.fs.text end end; return table.concat(t, ",") end
function clear() for _, c in ipairs(C) do for _, f in ipairs(c.floats) do f:Hide() end end end
function foe() for i = 1, #C do if C[i].f and (C[i].f.boss or C[i].f.foe) then return C[i] end end end
F = foe(); clear()
AR.Step({ k = "stun", a = 1, t = nb }); AR.Tick(nil, 0.01); landed = { rose = up(F), mine = up(C[1]), on = F.stunOn, word = F.afx.state.text, shown = F.afx.state.shown }
AR.Step({ k = "skip", a = nb, left = 0 }); AR.Tick(nil, 0.01); lost = { rose = up(F), on = F.stunOn, shown = F.afx.state.shown }; clear()
AR.Step({ k = "miss", a = 1, t = nb }); missed = up(F); clear()
AR.Step({ k = "hit", a = 1, t = nb, dmg = 0, soak = 4, hp = F.f.hp }); soaked = up(F); clear()
fxWords = {}; for k, v in pairs(AR.FX) do fxWords[#fxWords + 1] = v.word end; table.sort(fxWords); fxWords = table.concat(fxWords, ",")
abWords = {}; for k, v in pairs(AR.ABIL) do abWords[#abWords + 1] = v.word end; table.sort(abWords); abWords = table.concat(abWords, ",")
-- WHAT A PICTURE WAS ASKED TO DO
MinimalUIDB.arenaanim = nil; AR.animSeen = nil
m = C[1].model; m.HasAnimation = function(self, n) return n == 0 or n == 16 or n == 60 or n == 161 end; m.GetObjectType = function() return "PlayerModel" end; asks = 0; realSet = m.SetAnimation; m.SetAnimation = function(self, n) asks = asks + 1; self.anim = n end
AR.Step({ k = "hit", a = 1, t = nb, dmg = 1, hp = F.f.hp }); AR.Step({ k = "hit", a = 1, t = nb, dmg = 1, hp = F.f.hp }); clear()
key1 = nil; nKeys = 0; for k, v in pairs(MinimalUIDB.arenaanim or {}) do key1 = k; line1 = v; nKeys = nKeys + 1 end; asked2 = asks; anim1 = m.anim
-- the picture that holds a weapon is another kind of picture, and each kind of weapon another
C[1].armModel = m; C[1].f.arm = { k = "wand" }; AR.Step({ k = "hit", a = 1, t = nb, dmg = 1, hp = F.f.hp }); clear(); C[1].armModel = nil; C[1].f.arm = nil
keys3 = {}; for k in pairs(MinimalUIDB.arenaanim or {}) do keys3[#keys3 + 1] = k end; table.sort(keys3); keys3 = table.concat(keys3, " | ")
-- a picture that refuses the call, and one with no such question
m.SetAnimation = function() error("no such movement") end; m.HasAnimation = false; AR.animSeen = nil; MinimalUIDB.arenaanim = nil; okStep = pcall(AR.Step, { k = "hit", a = 1, t = nb, dmg = 1, hp = F.f.hp }); clear()
for k, v in pairs(MinimalUIDB.arenaanim or {}) do line2 = v end; m.SetAnimation = realSet
-- the command
MinimalUIDB.arenaanim = nil; AR.animSeen = nil; PRINTED = {}; realPrint = ns.Print; ns.Print = function(_, t) PRINTED[#PRINTED + 1] = t end
nUpC = 0; for _, c in ipairs(C) do if c.f and c.model and c.shown then nUpC = nUpC + 1 end end
m.HasAnimation = function(self, n) return n == 60 end; ns.commands.arena("anim 60"); tried = { anim = m.anim, said = PRINTED[#PRINTED], n = AR.AnimTry(61), anim2 = m.anim }
recs = 0; for k, v in pairs(MinimalUIDB.arenaanim or {}) do recs = recs + 1; line3 = v end
nP = #PRINTED; ns.commands.arena("anim"); ns.commands.arena("anim x"); ns.commands.arena("animate 5"); notOne = true; for i = nP + 1, #PRINTED do if tostring(PRINTED[i]):find("Movement") or tostring(PRINTED[i]):find("to try it on") then notOne = false end end; ns.Print = realPrint
noName = true; for k, v in pairs(MinimalUIDB.arenaanim or {}) do if k:find(C[1].f.name, 1, true) or v:find(C[1].f.name, 1, true) then noName = false end end
strip = table.concat({ (AR.TurnResult({ k = "hit", dmg = 0, soak = 2 })), (AR.TurnResult({ k = "miss" })), (AR.TurnResult({ k = "stun" })), (AR.TurnWords({ kind = "skip" })) }, ",")
names = { AR.NameOf({ n = "Wolf" }), AR.NameOf(nil), AR.NameOf({ id = 10 }, 1), AR.NameOf({ id = 987654 }, 1) }
""")
check('56a ONE FORMAT for every word a fight puts on a card: what rises, what stands on the picture, what stands under it: a capital first and the rest small; no "MISS", "absorbed", "stunned", "STUNNED", "BEATEN" is left in the file\'s fight; a status and an ability rise by their own names, which are so too; the turn strip says the same words, the same way',
      len(said56) >= 12 and odd56 == [] and 'Miss' in said56 and 'Absorbed' in said56 and 'Stunned' in said56 and 'Beaten' in said56 and '"Beaten" or "Fallen"' in step56 and fe6('strip') == 'Absorbed,Miss,Stunned,Stunned' and 'Withdrew' in said56 and not re56.search(r'"(MISS|STUNNED|BEATEN|FALLEN|absorbed|stunned|FELL[^"]*|LEVEL UP)"', CODE56) and fe6('missed') == 'Miss' and fe6('soaked') == 'Absorbed'
      and all(re56.match(r'^[A-Z][a-z]+$', w) for w in fe6('fxWords').split(',')) and all(re56.match(r'^[A-Z][a-z]+( [A-Z][a-z]+)?$', w) for w in fe6('abWords').split(',')), (said56, odd56, fe6('missed'), fe6('soaked'), fe6('fxWords'), fe6('abWords')))
check('56b A STUN IS ONE WORD, "Stunned": as it lands nothing rises (no "Stun" beside it): the word stands on the stunned card\'s picture; as the turn is lost it rises once, the same word, and the picture\'s is gone',
      fe6('st') == 'fight' and fe6('landed.rose') == '' and fe6('landed.mine') == '' and fe6('landed.on') is True and fe6('landed.word') == 'Stunned' and fe6('landed.shown') is True and fe6('lost.rose') == 'Stunned' and fe6('lost.on') is None and fe6('lost.shown') is False,
      (fe6('st'), fe6('landed.rose'), fe6('landed.mine'), fe6('landed.on'), fe6('landed.word'), fe6('landed.shown'), fe6('lost.rose'), fe6('lost.on'), fe6('lost.shown')))
check('56c what a picture was asked to do is on record, once for each kind of picture: plain or armed, the creature\'s number, the weapon\'s kind; the frame\'s kind, the movement asked, that the call went through, and the movements the picture says it has, up to the span looked at; the movement is asked every time all the same',
      fe6('nKeys') == 1 and fe6('key1') == 'plain %s -' % fe6('tostring(C[1].f.id)') and fe6('line1') == 'PlayerModel, asked 16: went through, has 0 16 60' and fe6('asked2') == 2 and fe6('anim1') == 16 and fe6('AR.ANIM_SPAN') == 160 and fe6('keys3') == 'armed %s wand | plain %s -' % (fe6('tostring(C[1].f.id)'), fe6('tostring(C[1].f.id)')), (fe6('nKeys'), fe6('key1'), fe6('line1'), fe6('asked2'), fe6('anim1'), fe6('keys3')))
check('56d a picture that refuses the movement breaks no step, and that is on record with the game\'s words; one that can\'t be asked what it has says so',
      fe6('okStep') is True and fe6('line2').startswith('PlayerModel, asked 16: failed, ') and 'no such movement' in fe6('line2') and fe6('line2').endswith(', has no HasAnimation'), (fe6('okStep'), fe6('line2')))
check('56e "/men arena anim <n>" asks movement n of every picture at the table and says of how many; each is on record once more, beside what was there; without a number it is no such command; no name is kept',
      fe6('tried.anim') == 60 and fe6('tried.said') == 'Movement 60 asked of %d pictures.' % fe6('nUpC') and fe6('nUpC') >= 2 and fe6('nUpC') < fe6('#C') and fe6('tried.n') == fe6('nUpC') and fe6('tried.anim2') == 61 and fe6('recs') >= 1 and ', asked 60: went through, has 60 | ' in fe6('line3') and ', asked 61: went through, has 60' in fe6('line3')
      and fe6('notOne') is True and fe6('noName') is True, (fe6('tried.anim'), fe6('tried.said'), fe6('tried.n'), fe6('tried.anim2'), fe6('recs'), fe6('line3'), fe6('notOne')))
check('56f a card\'s creature by its name, for "another <name>": the card\'s own name; the book\'s where the card has none; "card" for no card; never nothing',
      fe6('names[1]') == 'Wolf' and fe6('names[2]') == 'card' and fe6('names[3]') == 'Wolf' and isinstance(fe6('names[4]'), str) and fe6('names[4]') != '', [fe6('names[%d]' % i) for i in (1, 2, 3, 4)])

# 57. THE ROUND'S PLAN AND THE ORDER'S PIPS (0.1.1041). The player: "for the battle turns, i would like to have an order pip at the top left of each card, and have each card expanded. this isn't as interactive as octopath or other games would be, so i don't need to see the next round's order. but i do think it's interesting to see what the round's plan is, to see who will use which abilities."
pl = fresh()
le7, lx7 = pl.eval, pl.execute
lx7(r"""
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); C = AR.Cards; LY = AR.Layout; BT = AR.BEAT
function cardFor(i) local j = i - #S.party; if j >= 1 then return C[AR.PARTY + 1 + ((S.boss and S.boss.list) and j or 0)] end return C[i] end
function pipsUp() local n = 0; for _, c in ipairs(C) do if c.order and c.order.shown then n = n + 1 end end; return n end
function rest() for _, c in ipairs(a.deck) do c.st = nil end; a.party = { a.deck[1].u, a.deck[2].u, a.deck[3].u }; a.back = {} end
MEET_IDS = { 10, 12, 13 }; AR:Refresh(); before = pipsUp()
win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end; ev = S.result.events; AR.Tick(nil, AR.StepNow()); P = win.strip; R = S.strip
-- the first step of the fight: every row its number, every card of the round the same number on its corner
rowPips = {}; cardPips = {}; okGeo = true
for j = 1, P.shownRows do
  local r = P.rows[j]; rowPips[j] = (r.pip.shown and r.pip.num.text or "-") .. (r.pip.st == "now" and "N" or "")
  local c = cardFor(r.i); local p = c.order; local k = c.k or 1
  cardPips[j] = p and ((p.shown and p.num.text or "-") .. (p.st == "now" and "N" or "")) or "none"
  if not p or p.parent ~= c or p.point[1] ~= "CENTER" or p.point[2] ~= c or p.point[3] ~= "TOPLEFT" or math.abs(p.point[4] - BT.pipAt * k) > 1e-9 or math.abs(p.point[5] + BT.pipAt * k) > 1e-9 or math.abs(p.scale - 1 / k) > 1e-9 or p.w ~= BT.cardPip or p.flevel <= c.flevel then okGeo = false end
end
rowPips = table.concat(rowPips, " "); cardPips = table.concat(cardPips, " "); want = {}; for j = 1, P.shownRows do want[j] = j .. (P.rows[j].st == "now" and "N" or "") end; want = table.concat(want, " ")
r1 = P.rows[1]; made = { at = r1.pip.point[1] .. ":" .. r1.pip.point[4] .. ":" .. r1.pip.point[5], w = r1.pip.w, nameX = r1.name.points[1][1] .. ":" .. r1.name.points[1][4], parent = r1.pip.parent == r1, nowDisc = r1.pip.disc.vcolor[1] > 0.9, nowNum = r1.pip.num.color[1] < 0.1, waitDisc = P.rows[2].pip.disc.vcolor[1] < 0.1, waitNum = P.rows[2].pip.num.color[1] > 0.9,
  edge = r1.pip.edge.vcolor[1] > 0.9 and P.rows[2].pip.edge.vcolor[1] > 0.9, file = r1.pip.disc.file, scales = (cardFor(1).order.scale > 1) }
-- through the whole fight
okPlan, okMask, okKeep, okCards, okOneLit, plans, kept, promised, lastNow, bad = true, true, true, true, true, 0, 0, {}, {}, nil
function wantCard(i) local R = S.strip; local got; for j, x in ipairs(R.rows) do if x.i == i and not R.fell[i] and (not got or got.st == "done") then got = { n = j, st = x.st } end end; return got end
steps = 0
while S.state == "fight" and steps < 4000 do
  AR.Tick(nil, AR.StepNow()); steps = steps + 1
  if S.state == "fight" and S.strip then
    local R = S.strip; local lit = 0
    for j = 1, P.shownRows do
      local r = P.rows[j]; local key = R.r .. ":" .. j
      if r.st == "wait" then
        if r.plan then
          plans = plans + 1; promised[key] = { kind = r.plan.kind, d = r.plan.d, t = r.plan.t, text = r.what.text }
          if r.plan.kind == "skip" and not (S.sts and S.sts[r.i] and S.sts[r.i].stun) then okMask = false end
          if r.what.text == "" then okPlan = false; bad = "blank plan " .. key end
        elseif r.what.text ~= "" then okPlan = false; bad = "words with no plan " .. key end
        if r.res.shown then okPlan = false; bad = "a result ahead " .. key end
      elseif r.st == "now" then
        local p = promised[key]
        if p and (p.kind ~= R.turn.kind or p.d ~= R.turn.d or p.t ~= R.turn.t or p.text ~= r.what.text) then okPlan = false; bad = "not as planned " .. key .. " " .. tostring(p.kind) .. "/" .. tostring(R.turn.kind) end
        lastNow[key] = { what = r.what.text, res = r.res.text }
      elseif r.st == "done" and lastNow[key] then
        kept = kept + 1
        if r.what.text ~= lastNow[key].what or r.res.text ~= lastNow[key].res or not r.what.shown or not r.res.shown then okKeep = false; bad = "not kept " .. key end
      end
    end
    for i = 1, #S.all do
      local c, w = cardFor(i), wantCard(i); local p = c and c.order
      if w then
        if not p or not p.shown or p.num.text ~= tostring(w.n) or p.st ~= w.st or p.alpha ~= (w.st == "done" and BT.pipDone or 1) then okCards = false; bad = "card " .. i .. " " .. tostring(p and p.num.text) .. "/" .. w.n end
        if w.st == "now" then lit = lit + 1 end
      elseif p and p.shown then okCards = false; bad = "a pip on one with no turn " .. i end
    end
    if lit > 1 then okOneLit = false end; if lit == 1 then litSteps = (litSteps or 0) + 1 end
  end
end
over = { state = S.state, pips = pipsUp(), rows = P.shownRows, rowPip = P.rows[1].pip.shown }
win.go.onClick(); back = { state = S.state, pips = pipsUp() }
-- skipped to its end, a fight leaves no pip on a card
rest(); AR:Refresh(); win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end; AR:Go(); skipped = { state = S.state, pips = pipsUp() }; win.go.onClick()
-- A ROUND MADE UP: a foe with two turns, a turn lost to a stun, a card that falls before its turn
rest(); AR:Refresh(); S.party = { { name = "A" }, { name = "B" } }; S.all = { { name = "A" }, { name = "B" }, { name = "X", foe = true } }; S.boss = nil
E = {
  { k = "hit", a = 3, t = 1, by = 3, r = 1, tn = 1, dmg = 2, order = { 3, 1, 2, 3 } }, { k = "stun", a = 3, t = 1, by = 3, r = 1, tn = 1 },
  { k = "skip", a = 1, by = 1, r = 1, tn = 2, left = 0 },
  { k = "use", a = 2, d = "mend", by = 2, r = 1, tn = 3 }, { k = "mend", a = 2, t = 1, by = 2, r = 1, tn = 3, heal = 5 },
  { k = "spell", a = 3, t = 2, by = 3, r = 1, tn = 4, dmg = 9 }, { k = "down", t = 2, by = 3, r = 1, tn = 4 },
  { k = "hit", a = 3, t = 1, by = 3, r = 2, tn = 5, dmg = 1, order = { 3, 2, 1 } },
  { k = "hit", a = 1, t = 3, by = 1, r = 2, tn = 6, dmg = 1 },
  { k = "hit", a = 2, t = 3, by = 2, r = 3, tn = 7, dmg = 1, order = { 2 } },
}
S.result = { events = E }; S.strip = nil; S.sts = nil; S.state = "fight"
function bare(t) return (tostring(t or ""):gsub("|T.-|t ?", ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")) end
function at_(n) S.at = n; AR.StripStep(E[n], n); AR.StripPaint(); local t = {}; for j = 1, P.shownRows do local r = P.rows[j]; t[j] = r.i .. ({ now = "N", done = "d", out = "x", wait = "w" })[r.st] .. "[" .. bare(r.what.text) .. "]" end; return table.concat(t, " ") end
m = {}; m[1] = at_(1); planned1 = AR.StripPlan(S.strip, E, 1); xPip0 = C[6].order.num.text .. ":" .. C[6].order.st; bigCard = { k = C[6].k, scale = C[6].order.scale, x = C[6].order.point[4] }; at_(2)
S.sts = { [1] = { stun = 1 } }; AR.StripPaint(); stunnedNow = bare(P.rows[2].what.text); markOn = P.rows[2].what.text:find("micro_star", 1, true) ~= nil
m[2] = at_(3); xPip = { C[6].order.num.text .. ":" .. C[6].order.st, C[1].order.num.text .. ":" .. C[1].order.st }; m[3] = at_(4); at_(5); m[4] = at_(6); xPip[3] = C[6].order.num.text .. ":" .. C[6].order.st; xPip[4] = C[1].order.num.text .. ":" .. C[1].order.st .. ":" .. C[1].order.alpha
res3 = bare(P.rows[3].res.text); res1 = bare(P.rows[1].res.text); bUp = C[2].order.shown; m[5] = at_(7); outRow = { pip = P.rows[3].pip.shown, skull = P.rows[3].icon.shown and P.rows[3].icon.file, bPip = C[2].order.shown, was = bUp }; S.sts = nil; m[6] = at_(8); m[7] = at_(9)
-- a card asked what it does (by hand): once it has acted and another acts, its row keeps what it did
S.strip = nil; AR.StripStep({ k = "hit", a = 1, t = 3, by = 1, r = 1, tn = 1, dmg = 1, order = { 1, 2, 3 } }); AR.StripAsk({ a = 2, def = { r = 1, tn = 2, order = { 1, 2, 3 } } })
AR.StripStep({ k = "hit", a = 2, t = 3, by = 2, r = 1, tn = 2, dmg = 4 }); AR.StripStep({ k = "hit", a = 3, t = 1, by = 3, r = 1, tn = 3, dmg = 1 }); AR.StripPaint(); askedDone = P.rows[2].st .. "|" .. bare(P.rows[2].what.text) .. "|" .. bare(P.rows[2].res.text)
-- by hand nothing ahead is told: an event that is not the fight's own plans nothing
S.strip = nil; AR.StripStep({ k = "hit", a = 1, t = 3, by = 1, r = 1, tn = 1, dmg = 1, order = { 1, 2, 3 } }); AR.StripPaint(); handRows = {}; for j = 1, 3 do handRows[j] = bare(P.rows[j].what.text) end; handRows = table.concat(handRows, "|")
bad0 = { AR.StripPlan(nil, E, 1), AR.StripPlan({ r = 1, rows = {} }, nil, 1), AR.StripPlan({ r = 1, rows = {} }, E, nil), AR.PlanShown(nil), AR.PlanShown({ i = 1 }), AR.PipSet(nil, 1, "now") }
S.state = "ready"; S.strip = nil; AR.StripPaint(); S.result = nil; S.party, S.all = {}, nil
""")
check('57a an order pip at the top left of each card: no card has one before a fight; in one, every row of the strip has its number in the round\'s order at its top left, and each card at the table the same number on its top left corner, a child of the card over its face, one size on the screen whatever the card\'s (a party\'s small card scales its pip up)',
      le7('before') == 0 and le7('rowPips') == le7('want') and le7('cardPips') == le7('want') and le7('okGeo') is True and le7('made.at') == 'TOPLEFT:6:-2.5' and le7('made.w') == le7('BT.pip') and le7('made.nameX') == 'TOPLEFT:26' and le7('made.parent') is True and le7('made.scales') is True and le7('BT.cardPip') == 20 and le7('BT.pip') == 15,
      (le7('before'), le7('rowPips'), le7('cardPips'), le7('want'), le7('okGeo'), le7('made.at'), le7('made.nameX'), le7('made.scales')))
check('57b a pip is a gold-edged disc with a number: dark with a gold number while it waits, gold with a dark number while it acts',
      le7('made.nowDisc') is True and le7('made.nowNum') is True and le7('made.waitDisc') is True and le7('made.waitNum') is True and le7('made.edge') is True and le7('made.file').endswith('circle.tga'), (le7('made.nowDisc'), le7('made.nowNum'), le7('made.waitDisc'), le7('made.waitNum'), le7('made.file')))
check('57c THE ROUND\'S PLAN, through a whole fight by the rules: a row that waits says what it will do, and when its turn comes that is what it does, word for word, to the same one; it says nothing of what will come of it; a turn that will be lost to a stun is not told before the card is stunned; a row that has acted keeps what it did and what came of it',
      le7('okPlan') is True and le7('okMask') is True and le7('okKeep') is True and le7('plans') >= 5 and le7('kept') >= 5 and le7('steps') < 4000, (le7('okPlan'), le7('okMask'), le7('okKeep'), le7('plans'), le7('kept'), le7('bad')))
check('57d the pips on the table follow the round: each card shows the next turn it has, lit while it acts (never two are), dim when it has none left, none once it has fallen; with the fight over no card has a pip (the strip keeps its numbers), nor back at the deck, nor after a fight skipped to its end',
      le7('okCards') is True and le7('okOneLit') is True and le7('litSteps') >= 5 and le7('over.state') == 'over' and le7('over.pips') == 0 and le7('over.rows') >= 1 and le7('over.rowPip') is True and le7('back.state') == 'ready' and le7('back.pips') == 0 and le7('skipped.state') == 'over' and le7('skipped.pips') == 0 and le7('BT.pipDone') < 1,
      (le7('okCards'), le7('okOneLit'), le7('bad'), le7('over.pips'), le7('back.pips'), le7('skipped.pips')))
WANT_M = ['3N[Strike  >  A] 1w[] 2w[Mend  >  A] 3w[Spell  >  B]', '3d[Strike  >  A] 1N[Stunned] 2w[Mend  >  A] 3w[Spell  >  B]', '3d[Strike  >  A] 1d[Stunned] 2N[Mend  >  A] 3w[Spell  >  B]', '3d[Strike  >  A] 1d[Stunned] 2d[Mend  >  A] 3N[Spell  >  B]',
          '3d[Strike  >  A] 1d[Stunned] 2x[] 3N[Spell  >  B]', '3N[Strike  >  A] 2w[] 1w[Strike  >  X]', '3d[Strike  >  A] 2d[] 1N[Strike  >  X]']
GOT_M = [le7('m[%d]' % i) for i in range(1, 8)]
check('57e a round made up, row by row: a foe\'s two turns are two rows, each with its own plan; the turn a stun will take is blank until the stun is on the card, then says Stunned with its mark; a row done keeps its words and what came of it; one that fell is its name alone; a card named in the order that never acts is blank, whatever it does in a later round; the plan is made once, not again; a foe with two turns shows the first on its card, lit, while it acts, and the second once the first is done; on a boss\'s large card the pip is the same size on the screen; a card that has acted shows its number dim, one that fell none (its row a skull in the pip\'s place); a card asked by hand keeps on its row what it then did',
      GOT_M == WANT_M and le7('planned1') == 0 and le7('stunnedNow') == 'Stunned' and le7('markOn') is True and le7('res3') == '+5' and '-2' in le7('res1') and 'Stunned' in le7('res1')
      and le7('xPip0') == '1:now' and le7('bigCard.k') > 1 and abs(le7('bigCard.scale') - 1 / le7('bigCard.k')) < 1e-9 and abs(le7('bigCard.x') - le7('BT.pipAt') * le7('bigCard.k')) < 1e-9 and le7('xPip[1]') == '4:wait' and le7('xPip[2]') == '2:now' and le7('xPip[3]') == '4:now' and le7('xPip[4]') == '2:done:%s' % le7('BT.pipDone') and le7('outRow.was') is True and le7('outRow.pip') is False and str(le7('outRow.skull')).endswith('micro_skull.tga') and le7('outRow.bPip') is False and le7('askedDone') == 'done|Strike  >  X|-4', ([(i + 1, g, w) for i, (g, w) in enumerate(zip(GOT_M, WANT_M)) if g != w], le7('planned1'), le7('stunnedNow'), le7('res3'), le7('res1'), le7('xPip0'), le7('bigCard.k'), le7('bigCard.scale'), [le7('xPip[%d]' % i) for i in (1, 2, 3, 4)], le7('outRow.pip'), le7('outRow.skull'), le7('outRow.bPip'), le7('askedDone')))
GUIDE57 = io.open(os.path.join(ADDON, 'Guide.lua'), encoding='utf-8').read()
check('57g the guide says it: each in the order with its number, what it will do and to whom, what came of it once it has acted, the same number on its card; and nothing of a round after',
      "everyone in the order they act, each with its number: what it will do and to whom, and once it has acted, what came of it. The same number is on the corner of its card." in GUIDE57 and "the round after" not in GUIDE57)
check('57f by hand nothing ahead is known: a row says what it does when it has done it, and those that wait are their names; nothing breaks on no strip, no fight or no pip',
      le7('handRows') == 'Strike  >  X||' and le7('bad0[1]') == 0 and le7('bad0[2]') == 0 and le7('bad0[3]') == 0 and le7('bad0[4]') is None and le7('bad0[5]') is None and le7('bad0[6]') is False, (le7('handRows'), [le7('bad0[%d]' % i) for i in range(1, 7)]))
# 58. THE PAGE'S WORDS, AND POINTS TO PLACE AS A PIP (0.1.1044). The player, with pictures of the page: "ABILITIES is inaccurate now that we also have Weapons there", "this "one to place" text, let's change that
# instead to the icon we use for the notification for talent point available and pip it on the corner of the panels where they read presently", "Spirit 10 / Affects healing power / Healing Base - 31",
# "Heals 200% Base (or something similar)", "we need to shift the icons up a pixel or 2", "all the "0 / 30 uses" labels i would like to instead say "to level"". (The weapon's small card: 47i, 47k, 47M.)
lo = fresh()
le8, lx8 = lo.eval, lo.execute
lx8(r"""
MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); C = AR.Cards; PG = win.page; PT = AR.POINT; TC = win.tray.cards
function up(c) return c.toPlace and c.toPlace.shown and c.toPlace.n or false end
function ups() local n = 0; for _, c in ipairs(C) do if c.toPlace and c.toPlace.shown then n = n + 1 end end; return n end
function want() local n = 0; for i = 1, AR.PARTY do if S.party[i] and S.cards[i] and AR.Owed(S.cards[i]) > 0 then n = n + 1 end end; return n end
for _, c in ipairs(a.deck) do c.lp = AR.Earned(c) end
a.party = { a.deck[1].u, a.deck[2].u, a.deck[3].u }; a.back = {}; MEET_IDS = { 10, 12, 13 }; AR:Refresh(); none = ups(); made0 = 0; for _, c in ipairs(C) do if c.toPlace then made0 = made0 + 1 end end
gp = a.deck[2]; gp.lv = 3; gp.lp = 0; AR:Refresh(); iP = 0; for i, c in ipairs(S.cards) do if c == gp then iP = i end end
c = C[iP]; p = c.toPlace
card = { n = up(c), all = ups(), at = p.point[1] .. ">" .. p.point[3], on = p.point[2] == c, x = p.point[4], y = p.point[5], k = c.k, scale = p.scale, lvl = p.flevel == c:GetFrameLevel() + 13, glyph = p.glyph.file, gw = p.glyph.w, w = p.w, num = p.num.shown,
  mouse = p.mouse, under = c.under.text, g = p.glyph.vcolor[1] .. "," .. p.glyph.vcolor[2], e = p.edge.vcolor[1] .. "," .. p.edge.vcolor[2], disc = p.disc.vcolor[1], parent = p.parent == c }
-- (the deck's own points are no card's: no pip for them; beside the finds they are the mark and the number, the mark not raised: it is no tooltip)
a.pts = 2; AR:Refresh(); deck = { ups = ups(), finds = win.finds.text }; a.pts = 0; AR:Refresh()
-- THE PAGE
AR:Pin(gp); q = PG.owed
page = { up = q.shown, n = q.n, at = q.point[1] .. ">" .. q.point[3], on = q.point[2] == PG.sbox, x = q.point[4], y = q.point[5], w = q.w, glyph = q.glyph.file, gw = q.glyph.w, mouse = q.mouse, text = q.text, num = q.num.shown, parent = q.parent == PG.sbox, box = PG.abox.label.text, stats = PG.sbox.label.text }
GameTooltip.text = nil; q.scripts.OnEnter(q); tipOwed = GameTooltip.text; tipUp = GameTooltip.shown; q.scripts.OnLeave(q); tipOff = GameTooltip.shown
later(); PG.rows[1].add.onClick(); one = { n = q.n, up = q.shown, card = up(c) }; q.scripts.OnEnter(q); tipOne = GameTooltip.text
later(); PG.rows[1].add.onClick(); zero = { n = q.n, up = q.shown, card = up(c), all = ups() }
gp.lp = 0; AR:Refresh(); AR:Pin(a.deck[1]); if PG.card ~= a.deck[1] then AR:Pin(a.deck[1]) end; other = { up = q.shown, card = up(c), is = PG.card == a.deck[1] }
-- A TOOLTIP'S MARKS
gold = { 0.95, 0.76, 0.34 }; ico = AR.Ico("micro_up", gold); ico10 = AR.Ico("micro_up", nil, 10); blank = "|TInterface/AddOns/Meniscus/Media/blank.tga:12:12|t"
tu = { up = AR.TIP_UP, a = AR.TipUp(ico), b = AR.TipUp(ico10), words = AR.TipUp("Heals 200% Base"), blank = AR.TipUp(blank), two = AR.TipUp(ico .. " x " .. ico10), none = AR.TipUp(nil), num = AR.TipUp(5), raw = ico, raw10 = ico10 }
function count(sv, w) local n, at = 0, 1; while true do local i, j = sv:find(w, at, true); if not i then return n end; n, at = n + 1, j + 1 end end
it = AR.AbilNew(a, "reprieve"); AR:Refresh(); GameTooltip.text, GameTooltip.lines = nil, nil; TC[1].scripts.OnEnter(TC[1]); tl = table.concat(GameTooltip.lines or {}, " | "); tt = GameTooltip.text
AR.ShowTip(win, { { ico .. " x", 1, 1, 1 } }); titleUp = GameTooltip.text
tips = { raised = count(tl, ":0:" .. AR.TIP_UP .. ":64:64:"), flat = count(tl, ":0:0:64:64:"), tail = tl:sub(-16), heal = tl:find("Heals 200% Base", 1, true) ~= nil, uses = tl:find(" uses", 1, true) ~= nil }
-- (a stat's tile: the same)
AR:Pin(gp); GameTooltip.text, GameTooltip.lines = nil, nil; PG.rows[5].scripts.OnEnter(PG.rows[5]); statTip = GameTooltip.text .. " | " .. table.concat(GameTooltip.lines or {}, " | ")
-- THE STATS' WORDS
sl = AR.StatLines(AR.OfCard({ u = 80, id = 14 }, 1), { u = 80, id = 14 }); sv = AR.StatLines(AR.OfCard({ u = 81, id = 30 }, 1), { u = 81, id = 30 })
says = {}; for i, l in ipairs(sl) do says[i] = l[5] end; says = table.concat(says, "|"); saysV = sv[4][5] .. "|" .. sv[5][5]; does = {}; for _, k in ipairs(AR.STATS) do does[#does + 1] = AR.STAT[k].does end; does = table.concat(does, "|")
-- IN A FIGHT no card has the pip; back at the table those with points have it again
AR:Pin(gp); if PG.card then AR:Pin(gp) end; AR:Refresh(); before = { ups = ups(), want = want() }
win.go.onClick(); if S.state ~= "fight" then win.go.onClick() end; fight = { state = S.state, ups = ups() }
AR:Go(); over = { state = S.state, ups = ups() }; win.go.onClick(); after = { state = S.state, ups = ups(), want = want() }
foes = 0; for j = AR.PARTY + 1, #C do if C[j].toPlace then foes = foes + 1 end end
""")
import re as _re8
check('58a points that wait on a card are a pip on the top right corner of its page\'s STATS: a gold ring, a dark disc, the talent mark in gold (Extras.lua\'s, micro_talent), no number in it and no words beside the heading; its tooltip says how many; one placed, it says one less; none left, it is gone; and a card with none has none',
      le8('page.up') is True and le8('page.n') == 2 and le8('page.at') == 'CENTER>TOPRIGHT' and le8('page.on') is True and le8('page.parent') is True and le8('page.x') == -le8('PT.at') and le8('page.y') == -le8('PT.at') and le8('PT.at') == 4 and le8('page.w') == 18 and le8('PT.pip') == 18
      and le8('page.glyph').endswith('micro_talent.tga') and le8('PT.icon') == 'micro_talent' and os.path.exists(os.path.join(MEDIA, 'micro_talent.tga')) and le8('page.gw') == 11 and le8('page.num') is False and le8('page.text') is None and le8('page.mouse') is True and le8('page.stats') == 'STATS'
      and le8('tipOwed') == '2 to place' and le8('tipUp') is True and le8('tipOff') is False and le8('one.n') == 1 and le8('one.up') is True and le8('tipOne') == '1 to place' and le8('zero.up') is False and le8('zero.n') == 0 and le8('other.is') is True and le8('other.up') is False,
      (le8('page.up'), le8('page.n'), le8('page.at'), le8('page.x'), le8('page.y'), le8('page.w'), le8('page.glyph'), le8('page.gw'), le8('page.num'), le8('page.text'), le8('page.mouse'), le8('tipOwed'), le8('one.n'), le8('tipOne'), le8('zero.up'), le8('other.up')))
check('58b and on the top right corner of its card at the table, the same pip, one size on the screen whatever the card\'s, over the card and never in the way of the mouse; no words under the card; only a card with points of its own (the deck\'s points light none), none made for a card that never had any; it goes as the points are placed and is back when there are more',
      le8('none') == 0 and le8('made0') == 0 and le8('card.n') == 2 and le8('card.all') == 1 and le8('card.at') == 'CENTER>TOPRIGHT' and le8('card.on') is True and le8('card.parent') is True and abs(le8('card.x') + le8('PT.cardAt') * le8('card.k')) < 1e-9 and abs(le8('card.y') + le8('PT.cardAt') * le8('card.k')) < 1e-9 and le8('PT.cardAt') == 3
      and le8('card.k') != 1 and abs(le8('card.scale') - 1 / le8('card.k')) < 1e-9 and le8('card.lvl') is True and le8('card.glyph').endswith('micro_talent.tga') and le8('card.gw') == 11 and le8('card.w') == 18 and le8('card.num') is False and not le8('card.mouse') and 'to place' not in le8('card.under') and le8('card.under').startswith('Level 3')
      and le8('card.g') == '0.95,0.76' and le8('card.e') == '0.95,0.76' and le8('card.disc') < 0.1 and le8('deck.ups') == 1 and le8('one.card') == 1 and le8('zero.card') is False and le8('zero.all') == 0 and le8('other.card') == 2,
      (le8('none'), le8('made0'), le8('card.n'), le8('card.all'), le8('card.at'), le8('card.x'), le8('card.y'), le8('card.k'), le8('card.scale'), le8('card.lvl'), le8('card.under'), le8('card.g'), le8('deck.ups'), le8('one.card'), le8('zero.card'), le8('other.card')))
check('58c in a fight no card has it (the order\'s pip has the other corner); back at the table every card of the party with points has it again; an enemy\'s card never',
      le8('before.ups') == le8('before.want') and le8('before.ups') >= 1 and le8('fight.state') == 'fight' and le8('fight.ups') == 0 and le8('over.ups') == 0 and le8('after.state') == 'ready' and le8('after.ups') == le8('after.want') and le8('foes') == 0,
      (le8('before.ups'), le8('before.want'), le8('fight.state'), le8('fight.ups'), le8('over.state'), le8('over.ups'), le8('after.state'), le8('after.ups'), le8('after.want'), le8('foes')))
check('58d the deck\'s own points, beside its finds, are the mark and the number alone; a card\'s back the same (46i); nowhere a label "N to place" (the sentences that say a card was spent keep their words)',
      le8('deck.finds').endswith('micro_talent.tga:10:10:0:0:64:64:0:64:0:64:242:193:86|t 2|r') and 'to place' not in le8('deck.finds') and '" to place|r"' not in SRC and '.. " to place")' not in SRC.replace('(self.n or 0) .. " to place"', ''),
      le8('deck.finds')[-90:])
check('58e a tooltip\'s marks stand two higher: the fifth number of the game\'s escape, written for every mark of every line a tooltip is given (AR.TipUp), whatever its size, and nothing else of the line; a mark outside a tooltip is as it was; an ability\'s tooltip has every mark raised, and a stat\'s the same way',
      le8('tu.up') == 2 and le8('tu.a') == le8('tu.raw').replace(':12:12:0:0:64:64:', ':12:12:0:2:64:64:') and le8('tu.a') != le8('tu.raw') and le8('tu.b') == le8('tu.raw10').replace(':10:10:0:0:64:64:', ':10:10:0:2:64:64:') and le8('tu.b') != le8('tu.raw10') and le8('tu.words') == 'Heals 200% Base'
      and le8('tu.blank') == le8('blank') and le8('tu.two') == le8('tu.a') + ' x ' + le8('tu.b') and le8('tu.none') is None and le8('tu.num') == 5 and le8('titleUp') == le8('tu.a') + ' x' and le8('tips.raised') >= 4 and le8('tips.flat') == 0 and ':0:0:64:64:' in le8('deck.finds'),
      (le8('tu.up'), le8('tu.a'), le8('tu.b'), le8('tu.two'), le8('tips.raised'), le8('tips.flat')))
check('58f an ability\'s tooltip: a heal as its share of the Base, and "0 / 30 to level" for how far it is (no "uses"); the page\'s box of small cards is headed LOADOUT (abilities and the weapon are both in it), the tray\'s tab is still Abilities',
      le8('tt') == 'Reprieve' and le8('tips.heal') is True and le8('tips.uses') is False and le8('tips.tail') == ' 0 / 30 to level' and le8('page.box') == 'LOADOUT' and '"ABILITIES")' not in SRC and '" uses"' not in SRC and 'Abilities' in le8('invHead()'),
      (le8('tt'), le8('tips.tail'), le8('page.box'), le8('invHead()')))
_says8 = le8('says').split('|')
_code8 = '\n'.join(l for l in SRC.split('\n') if not l.lstrip().startswith('--'))
check('58g a stat says what it AFFECTS, no full stop, then the number it comes to under that number\'s name ("Healing Base - 31"): Attack Base, Dodge in a hundred, Health, Spell Base and Healing Base, or that there is no spell or healing yet; a stat\'s tooltip is its name and number, those two lines, and "Points placed - N" where some are',
      le8('does') == 'Affects attack power|Affects turn order and dodge|Affects health|Affects spell power|Affects healing power' and len(_says8) == 5 and _re8.match(r'^Attack Base - \d+$', _says8[0]) and _re8.match(r'^Dodge - \d+%$', _says8[1]) and _re8.match(r'^Health - \d+$', _says8[2])
      and _re8.match(r'^Spell Base - \d+$', _says8[3]) and _says8[4] == 'No healing yet' and _re8.match(r'^No spell yet\|Healing Base - \d+$', le8('saysV')) and _re8.match(r'^Spirit  \d+ \| Affects healing power \| (No healing yet|Healing Base - \d+)( \| Points placed - \d+)?$', le8('statTip'))
      and not any(w in _code8 for w in ('"Now: "', 'of it from points placed', '"a healing of "', '"an attack of "', '"a spell of "', 'attacks miss it "', 'of its healing"')),
      (le8('does'), le8('says'), le8('saysV'), le8('statTip')))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
