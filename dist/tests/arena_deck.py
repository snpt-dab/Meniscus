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
function later(s) NOW = NOW + (s or 1) end
RAID_CLASS_COLORS = { PRIEST = { r = 1, g = 1, b = 1 }, ROGUE = { r = 1, g = 0.96, b = 0.41 } }
GROUP = nil -- { { n, c, l }, ... } while grouped
function IsInGroup() return GROUP ~= nil end
local function member(unit) local i = tonumber(unit:match("^party(%d)$")); return GROUP and i and GROUP[i] or nil end
function UnitExists(unit) return member(unit) ~= nil end
function UnitName(unit) local m = member(unit); if m then return m.n, "Realm" end end
function UnitClass(unit) local m = member(unit); if m then return "Class", m.c end end
function UnitLevel(unit) if unit == "player" then return 12 end local m = member(unit); return m and m.l or 0 end
local NOOP = function() end
local M = {}
local WM = { __index = function(t, k)
  local m = M[k]
  if m then return m end
  if type(k) == "string" and k:match("^%u") then return NOOP end
end }
function widget(kind, name, parent)
  local w = setmetatable({ kind = kind, shown = true, scripts = {}, alpha = 1, enabled = true, parent = parent }, WM)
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
function M:GetScript(n) return self.scripts[n] end
function M:CreateFontString() return widget("FontString", nil, self) end
function M:CreateTexture() return widget("Texture", nil, self) end
function M:SetAlpha(a) self.alpha = a end
function M:GetAlpha() return self.alpha end
function M:SetWidth(w) self.w = w end
function M:GetWidth() return self.w or 100 end
function M:SetPoint(...) self.point = { ... } end
function M:SetSize(w, h) self.w, self.h = w, h end
function M:SetScale(s) self.scale = s end
function M:SetFrameLevel(l) self.flevel = l end
function M:GetFrameLevel() return self.flevel or 1 end
function M:GetStringWidth() return 50 end
function M:SetEnabled(on) self.enabled = on and true or false end
function M:IsEnabled() return self.enabled end
function M:SetLabel(l) self.label = l end
function M:GetModelFileID() return 1 end
function M:SetTextColor(r, g, b) self.color = { r, g, b } end
function M:SetAnimation(a) self.anim = a end
function M:SetTexture(f) self.file = f end
function M:SetCreature(id) self.asked = (self.asked or 0) + 1; self.creature = id end
function CreateFrame(kind, name, parent) return widget(kind, name, parent) end
UIParent = widget("Frame")
GameTooltip = widget("GameTooltip")
function M:AddLine(s) self.lines = self.lines or {}; self.lines[#self.lines + 1] = tostring(s) end
function M:AddDoubleLine(a, b) self.lines = self.lines or {}; self.lines[#self.lines + 1] = tostring(a) .. " | " .. tostring(b) end

ns = { commands = {}, SHELL_H = 92, CreateFrame = CreateFrame, FEATURES = { arena = true },
  Theme = { text = { 0.9, 0.9, 0.9 }, textDim = { 0.6, 0.6, 0.6 }, border = { 0.2, 0.2, 0.2 }, accent = { 0.4, 0.7, 1 } } }
function ns:NewModule(name) return { name = name } end
function ns.Feature(name) return ns.FEATURES[name] == true end
function ns:Print(s) PRINTS[#PRINTS + 1] = s end
function ns:SetFont() end
function ns.RoundedRect() return function() end end
function ns.TipAnchor() end
function ns.ClassEmblem(token) return "emblem_" .. tostring(token), 1, 1, 1 end
function ns:CreateShell(win) if SHELL_BROKEN then error("no shell") end return widget("Shell") end
function ns:CreateFooter(win) return widget("Footer") end
function ns.Pill(parent, label, onClick, opts) local b = widget("Pill", nil, parent); b.label, b.onClick, b.opts = label, onClick, opts or {}; return b end
function ns.Dropdown(parent, o) local b = widget("Dropdown", nil, parent); b.opts = o; return b end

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
  [30] = { n = "Vendor", hi = 20, np = true, ro = { vendor = true } },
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
function mk(name, hp, atk, keys, rules) return { name = name, hp = hp, atk = atk, keys = keys or {}, rules = rules or {}, id = 900 } end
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


def fresh(before=''):
    r = L.LuaRuntime(unpack_returned_tuples=True)
    r.execute(HEAD)
    r.execute(before)
    r.execute('local chunk = assert(loadstring(...)); chunk("Meniscus", ns)', SRC)
    r.execute('AR = ns.Arena; S = AR.State; AR:OnInit({})')
    return r


fails = []
n = [0]


def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' | got ' + str(extra)) if extra != '' and not ok else ''))


rt = fresh()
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
check('2c but can be a card: it mends, at its level, or the one handed in, or five', ev('v.lvl') == 20 and ev('v.keys.mend') and ev('v.folk') and ev('h.lvl') == 7 and ev('h2.lvl') == 5 and ev('h2.keys.mend'))
check('2d a creature does not mend; an elite guards, a rare does not', not ev('AR.Fighter(10, k).keys.mend') and ev('AR.Fighter(17, k).keys.guard') and not ev('AR.Fighter(19, k).keys.guard') and not ev('AR.Fighter(10, k).keys.guard'))
check('2e no name, no level, a skull: no fighter', ev('AR.Fighter(32, k)') is None and ev('AR.Fighter(33, k)') is None and ev('AR.Fighter(34, k)') is None and ev('AR.Fighter(999, k)') is None)
ex('p = AR.Friend({ n = "Pal", c = "PRIEST", l = 10 }, k); q = AR.Friend({ n = "Odd", c = "TINKER", l = 10 }, k); r = AR.Friend({ n = "Rog", c = "ROGUE", l = 4 }, 1)')
check('2f a player by class: a priest mends and casts, a rogue stuns and poisons, an unknown class strikes',
      ev('p.keys.mend') and ev('p.keys.sorcery') and not ev('p.keys.guard') and ev('p.pc') and ev('r.keys.stun') and ev('r.keys.venom') and ev('next(q.keys)') is None)
check('2g a player\'s numbers are from the level', ev('p.hp') == ev('math.floor(k * AR.BaseHealth(10) + 0.5)') and ev('p.atk') == ev('AR.BaseHit(10)') and ev('r.hp') == ev('AR.BaseHealth(4)'))
check('2h a player with no name or no level is nobody', ev('AR.Friend({ c = "PRIEST", l = 10 }, k)') is None and ev('AR.Friend({ n = "X", c = "PRIEST", l = 0 }, k)') is None and ev('AR.Friend(nil, k)') is None)
ex('c1 = { u = 1, id = 10, lv = 1 }; c5 = { u = 2, id = 10, lv = 5 }; c99 = { u = 3, id = 10, lv = 99 }; cx = { u = 4, id = 999 }; cp = { u = 5, pc = { n = "Pal", c = "PRIEST", l = 10 }, lv = 2 }')
check('2i a card is its creature at the card\'s own level', ev('AR.OfCard(c1, k).hp') == 200 and ev('AR.OfCard(c5, k).hp') == 296 and ev('AR.OfCard(c5, k).atk') == 30 and ev('AR.OfCard(c5, k).clv') == 5)
check('2j never over the highest level; a creature the book forgot is no fighter', ev('AR.OfCard(c99, k).hp') == ev('math.floor(200 * (1 + AR.GROW * 9) + 0.5)') and ev('AR.OfCard(cx, k)') is None and ev('AR.OfCard(nil, k)') is None)
check('2k a player\'s card too, and a card knows itself', ev('AR.OfCard(cp, k).hp') == ev('math.floor(p.hp * (1 + AR.GROW) + 0.5)') and ev('AR.OfCard(cp, k).card == cp') and ev('AR.OfCard(cp, k).u') == 5)
ex('lad = AR.Ladder(); okL, folkL = true, false; for i = 2, #lad do if lad[i - 1].hp * lad[i - 1].atk > lad[i].hp * lad[i].atk then okL = false end end; for i, f in ipairs(lad) do if f.rung ~= i then okL = false end if f.folk or f.id < 0 then folkL = true end end')
check('2l the ladder: every creature that can fight, the weakest first, nobody you only talk to', ev('okL') and not ev('folkL') and ev('#lad') == 13, ev('#lad'))
ex('w = AR.Fighter(10, k); b = AR.Boss(w)')
check('2m a boss is its creature made stronger, the creature untouched', ev('b.hp') == ev('math.floor(200 * AR.BOSS.hp + 0.5)') and ev('b.atk') == ev('math.floor(20 * AR.BOSS.atk + 0.5)') and ev('b.boss') and ev('w.hp') == 200 and not ev('w.boss') and ev('b.name') == 'Wolf')

# 3. Rules.
ex('pf = AR.OfCard(cp, k); og = AR.OfCard({ u = 9, id = 17 }, k); wf = AR.OfCard(c1, k)')
check('3a a card starts with a rule for each thing it can do', ev('dump(pf.rules)') == '{1={d=mend,w=any50},2={d=bolt,w=always}}' and ev('dump(og.rules)') == '{1={d=guard,w=ally25}}' and ev('#wf.rules') == 0, ev('dump(pf.rules)'))
ex('many = mk("Many", 100, 10, { mend = true, guard = true, stun = true, sorcery = true, venom = true })')
check('3b three at most, in the order of the list', ev('dump(AR.DefaultRules(many))') == '{1={d=mend,w=any50},2={d=guard,w=ally25},3={d=stun,w=always}}')
check('3c what it has', ev('table.concat(AR.Abilities(many), ",")') == 'mend,guard,stun,bolt,venom' and ev('AR.Has(many, "strike")') and ev('AR.Has(many, "withdraw")') and not ev('AR.Has(many, "hex")') and not ev('AR.Has(many, "none")') and not ev('AR.Has(many, "nonsense")'))
ex('own = { u = 7, id = 10, r = { { w = "me25", d = "withdraw" }, { w = "always", d = "mend" }, { w = "sometimes", d = "strike" } } }')
check('3d its own rules: only what it can do and a when that is known, in order', ev('dump(AR.RulesOf(own, wf))') == '{1={d=withdraw,w=me25}}')
ex('own2 = { u = 8, r = { { w = "always", d = "none" }, { w = "boss50", d = "bolt" }, { w = "any25", d = "mend" }, { w = "always", d = "strike" } } }')
check('3e an empty slot is skipped, a fourth is not read', ev('dump(AR.RulesOf(own2, pf))') == '{1={d=bolt,w=boss50},2={d=mend,w=any25}}')
check('3f the editor sees the starting rules of an untouched card', ev('nth(1, AR.Slot(cp, pf, 1))') == 'any50' and ev('nth(2, AR.Slot(cp, pf, 1))') == 'mend' and ev('nth(2, AR.Slot(cp, pf, 3))') == 'none' and ev('cp.r') is None)
ex('AR.SetSlot(cp, pf, 3, "me25", "withdraw")')
check('3g a slot changed by hand makes the rules the card\'s own, the others as they were', ev('dump(cp.r)') == '{1={d=mend,w=any50},2={d=bolt,w=always},3={d=withdraw,w=me25}}', ev('dump(cp.r)'))
ex('AR.SetSlot(cp, pf, 1, nil, "guard"); AR.SetSlot(cp, pf, 2, "never", nil); AR.SetSlot(cp, pf, 7, "always", "strike"); AR.SetSlot(cp, pf, 2, nil, "none")')
check('3h what it can\'t do, a when unknown and a slot it has not are refused; a slot can be emptied', ev('dump(cp.r)') == '{1={d=mend,w=any50},2={d=none,w=always},3={d=withdraw,w=me25}}', ev('dump(cp.r)'))
check('3i and the card fights by them', ev('dump(AR.OfCard(cp, k).rules)') == '{1={d=mend,w=any50},2={d=withdraw,w=me25}}')
ex('cp.r = nil')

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
ex('even = mk("Boss", 1500, 60, { stun = "Stun", venom = true, plague = true, hex = true, sorcery = true })')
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
    if e.k == "guard" then up = 2; guards = guards + 1; seen = true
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
check('4k Guard: the boss\'s next two blows land on the guard, two fifths softer; after them the others are hit again, as hard as ever', ev('guards') > 30 and ev('okAim') and ev('soft') and ev('hardSeen') and ev('othersHit') > 20, (ev('guards'), ev('okAim'), ev('soft'), ev('hardSeen')))
# stun
ex('''
skipAfter, tooMany, stuns = true, false, 0
for s = 1, 60 do
  local st3 = { { w = "always", d = "stun" } }
  local pt = { mk("A", 400, 20, { stun = true }, st3), mk("B", 400, 20, { stun = true }, st3), mk("C", 400, 20, { stun = true }, st3) }
  local res = AR.Battle(pt, mk("Boss", 3000, 40), AR.Rng(s), true)
  local owed, skips = false, 0
  for _, e in ipairs(res.events) do
    if e.k == "stun" and e.t == 4 then if owed then tooMany = true end owed = true; stuns = stuns + 1
    elseif e.a == 4 then
      if owed and e.k ~= "skip" then skipAfter = false end
      if e.k == "skip" then skips = skips + 1 end
      owed = false
    end
  end
  if skips > res.rounds / 3 + 1 then tooMany = true end
end
''')
check('4l Stun: the boss\'s next turn is lost; a boss just stunned can\'t be stunned again at once, however many try', ev('stuns') > 60 and ev('skipAfter') and not ev('tooMany'), (ev('stuns'), ev('skipAfter'), ev('tooMany')))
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
  local c = AR.Forecast(pt, mk("Boss", 1500, 62, bossKeys), 11, 300)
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
check('7b the first time: the three weakest plain creatures, seated, not counted as finds', ev('given') == 3 and ev('#a.deck') == 3 and ev('#a.party') == 3 and ev('a.found') == 0 and ev('a.starter')
      and sorted(ev('a.deck[%d].id' % i) for i in (1, 2, 3)) == [20, 21, 22] and ev('a.deck[1].n') in ('Rat', 'Grub', 'Pup') and ev('a.deck[1].lv') == 1)
ex('again = AR.Starter(a, AR.Ladder()); a.deck = {}; a.party = {}; none = AR.Starter(a, AR.Ladder())')
check('7c once only, even with the deck empty again', ev('again') == 0 and ev('none') == 0 and ev('#a.deck') == 0)
ex('MinimalUIDB.arena = nil; a = AR.Bank(); r0 = AR.Starter(a, {}); r00 = a.starter; rr1 = AR.Starter(a, { AR.Fighter(17, k), AR.Fighter(19, k) })')
check('7d nothing to give: nothing given, and it can still come later; a ranked creature is no starter', ev('r0') == 0 and not ev('r00') and ev('rr1') == 0 and ev('#a.deck') == 0)
ex('x1 = AR.Add(a, { id = 10 }); x2 = AR.Add(a, { id = 10 }); x3 = AR.Add(a, { pc = { n = "Pal", c = "PRIEST", l = 10 } }); x4 = AR.Add(a, { id = 12 }); x5 = AR.Add(a, { id = 30, l = 20 })')
check('7e a find is a card of its own with a number of its own: two of one creature are two cards', ev('x1.u ~= x2.u') and ev('#a.deck') == 5 and ev('a.found') == 5 and ev('x1.n') == 'Wolf' and ev('x3.n') == 'Pal' and ev('x3.pc.c') == 'PRIEST' and ev('x1.xp') == 0 and ev('AR.Find(a, x4.u) == x4') and ev('AR.Find(a, 999)') is None)
check('7f seats: in, in, in, a fourth is refused; out again', ev('AR.Seat(a, x1.u)') == 'in' and ev('AR.Seat(a, x2.u)') == 'in' and ev('AR.Seat(a, x3.u)') == 'in' and ev('AR.Seat(a, x4.u)') is None and ev('#a.party') == 3 and ev('AR.Seat(a, x2.u)') == 'out' and ev('#a.party') == 2)
ex('x4.dead = true; d1 = AR.Seat(a, x4.u); d2 = AR.Seat(a, 999); x4.dead = nil')
check('7g the fallen and the unknown are not seated', ev('d1') is None and ev('d2') is None and ev('#a.party') == 2)
ex('AR.Seat(a, x4.u); cs, fs = AR.Party(a, k)')
check('7h the party as cards and fighters, in their seats', ev('#cs') == 3 and ev('cs[1] == x1') and ev('fs[1].name') == 'Wolf' and ev('fs[2].name') == 'Pal' and ev('fs[3].name') == 'Spider' and ev('fs[2].card == x3'))
ex('x3.dead = true; a.party[#a.party + 1] = 999; cs, fs = AR.Party(a, k)')
check('7i who can\'t fight any more is unseated', ev('#cs') == 2 and ev('#a.party') == 2 and ev('a.party[1]') == ev('x1.u') and ev('a.party[2]') == ev('x4.u'))
ex('x3.dead = nil; AR.Seat(a, x3.u); cs, fs = AR.Party(a, k); bossW = AR.Boss(AR.Fighter(11, k))')
ex('res = { won = true, out = "win", fell = { [2] = true }, left = { [3] = true } }; xp, rose = AR.Settle(a, cs, bossW, res, 0.5)')
check('7j a win settled: the standing gain xp and a win, the fallen is gone for good, the one that left gets nothing',
      ev('xp') == 22 and ev('x1.xp') == 22 and ev('x1.w') == 1 and ev('x4.dead') and ev('x4.by') == 'Kobold' and ev('x3.xp') == 0 and not ev('x3.dead') and ev('x3.w') is None
      and ev('a.fights') == 1 and ev('a.won') == 1 and ev('a.fallen') == 1 and ev('a.beaten[11]') == 1 and ev('rose[1]') == 0 and ev('rose[2]') is None)
check('7k and the fallen is out of the party', ev('#a.party') == 2 and ev('a.party[1]') == ev('x1.u') and ev('a.party[2]') == ev('x3.u'))
ex('cs, fs = AR.Party(a, k); res = { won = false, out = "loss", fell = { [1] = true }, left = {} }; xp2 = AR.Settle(a, cs, bossW, res, 0.2)')
check('7l a loss: no xp for anyone, the fallen gone, the boss not beaten again', ev('xp2') == 0 and ev('x1.dead') and ev('x3.xp') == 0 and ev('a.fights') == 2 and ev('a.won') == 1 and ev('a.beaten[11]') == 1 and ev('a.fallen') == 2)
ex('x3.xp = 25; cs, fs = AR.Party(a, k); res = { won = true, out = "win", fell = {}, left = {} }; xp3, rose3 = AR.Settle(a, cs, bossW, res, 0)')
check('7m xp that fills the level raises it', ev('xp3') == 40 and ev('x3.lv') == 2 and ev('x3.xp') == 35 and ev('rose3[1]') == 1 and ev('a.beaten[11]') == 2)
check('7n the deck as listed: the living first, then the fallen', ev('AR.DeckList(a)[1] == x2') and ev('AR.DeckList(a)[2] == x3') and ev('AR.DeckList(a)[3] == x5') and ev('AR.DeckList(a)[4] == x1') and ev('AR.DeckList(a)[5] == x4'))
ex('lad = AR.Ladder(); a.boss = nil; a.beaten = {}; r1 = AR.RungOf(a, lad); a.beaten[lad[1].id] = 1; a.beaten[lad[2].id] = 1; r3 = AR.RungOf(a, lad); a.boss = lad[7].id; r7 = AR.RungOf(a, lad); a.boss = 424242; rback = AR.RungOf(a, lad); for _, f in ipairs(lad) do a.beaten[f.id] = 1 end; rall = AR.RungOf(a, lad)')
check('7o the boss on the table: the one chosen, else the first not beaten, else the first', ev('r1') == 1 and ev('r3') == 3 and ev('r7') == 7 and ev('rback') == 3 and ev('rall') == 1 and ev('AR.RungOf(a, {})') is None)

# 8. Finding cards.
ex('MinimalUIDB.arena = nil; a = AR.Bank(); PRINTS = {}')
ex('k1 = AR.KillRoll(10, fixed(0.5)); k2 = AR.KillRoll(10, fixed(1 / 60)); k3 = AR.KillRoll(10, fixed(1 / 60 - 0.001))')
check('8a a kill is a chance of one in sixty', ev('k1') is None and ev('k2') is None and ev('k3.id') == 10 and ev('a.rolls') == 3 and ev('a.found') == 1 and ev('#a.deck') == 1 and ev('k3.lv') == 1)
check('8b and a find is said', ev('#PRINTS') == 1 and 'Wolf' in ev('PRINTS[1]') and '/men arena' in ev('PRINTS[1]'))
ex('e1 = AR.KillRoll(17, fixed(1 / 12)); e2 = AR.KillRoll(17, fixed(1 / 12 - 0.001)); e3 = AR.KillRoll(19, fixed(0.05))')
check('8c of something ranked, one in twelve', ev('e1') is None and ev('e2.id') == 17 and ev('e3.id') == 19)
ex('rolls = a.rolls; n1 = AR.KillRoll(30, fixed(0)); n2 = AR.KillRoll(-5, fixed(0)); n3 = AR.KillRoll(999, fixed(0)); n4 = AR.KillRoll(nil, fixed(0))')
check('8d no card and no chance counted for what can\'t be a creature\'s card', ev('n1') is None and ev('n2') is None and ev('n3') is None and ev('n4') is None and ev('a.rolls == rolls'))
ex('GROUP = { { n = "Friend One", c = "PRIEST", l = 14 }, { n = "Friend Two", c = "ROGUE", l = 15 } }')
ex('g1 = AR.KillRoll(10, fixed(0, 0.1, 0.6)); g2 = AR.KillRoll(10, fixed(0, 0.1, 0.4)); g3 = AR.KillRoll(10, fixed(0, 0.25))')
check('8e in a group, one card in four is a card of someone in it', ev('g1.pc.n') == 'Friend Two' and ev('g1.pc.c') == 'ROGUE' and ev('g1.pc.l') == 15 and ev('g1.n') == 'Friend Two' and ev('g1.id') is None and ev('g2.pc.n') == 'Friend One' and ev('g3.id') == 10 and ev('g3.pc') is None)
ex('GROUP = { { n = "", c = "PRIEST", l = 14 }, { n = "Friend Two", c = "ROGUE", l = 0 } }; g4 = AR.KillRoll(10, fixed(0, 0.1, 0.6)); GROUP = {}; g5 = AR.KillRoll(10, fixed(0, 0.1, 0.6)); GROUP = nil; g6 = AR.KillRoll(10, fixed(0, 0.1, 0.6))')
check('8f someone who can\'t be read, an empty group, no group: the creature\'s card', ev('g4.id') == 10 and ev('g5.id') == 10 and ev('g6.id') == 10)
ex('rolls = a.rolls; t1 = AR.TalkRoll(30, fixed(0.5)); t2 = AR.TalkRoll(30, fixed(0)); mid = a.rolls; t3 = AR.TalkRoll(35, fixed(1 / 40 - 0.001)); t4 = AR.TalkRoll(35, fixed(0))')
check('8g someone talked to: one chance a day each, one in forty', ev('t1') is None and ev('t2') is None and ev('mid == rolls + 1') and ev('t3.id') == 35 and ev('t4') is None and ev('a.rolls == rolls + 2'))
check('8h such a card mends, at the level it was found at', ev('t3.l') == 12 and ev('AR.OfCard(t3, 1).keys.mend') and ev('AR.OfCard(t3, 1).lvl') == 12 and ev('t3.n') == 'Hermit')
ex('CLOCK = CLOCK + 86400; t5 = AR.TalkRoll(30, fixed(0)); t6 = AR.TalkRoll(30, fixed(0)); n = 0; for _ in pairs(a.talked) do n = n + 1 end')
check('8i the next day it is a chance again, and yesterday\'s are forgotten', ev('t5.id') == 30 and ev('t6') is None and ev('n') == 1)
ex('t7 = AR.TalkRoll(10, fixed(0)); t8 = AR.TalkRoll(999, fixed(0))')
check('8j a creature talked to can be a card too; nobody known, none', ev('t7.id') == 10 and ev('t8') is None)
ex('MinimalUIDB.arena = nil; a = AR.Bank(); math.randomseed(7); for i = 1, 3000 do AR.KillRoll(10) end')
check('8k by the game\'s own dice: about one in sixty', 25 <= ev('a.found') <= 85 and ev('a.rolls') == 3000, ev('a.found'))
ex('MinimalUIDB.arena = nil; a = AR.Bank(); local old = math.random; math.random = function() return 0 end; KILL(12, 11); TALK(30, "vendor"); KILL(30); math.random = old')
check('8l the bestiary\'s word of a kill or a talk is what rolls', ev('#a.deck') == 2 and ev('a.deck[1].id') == 12 and ev('a.deck[2].id') == 30 and ev('a.rolls') == 2)

# 9. Words.
ex('all = { mk("A", 1, 1), mk("B", 1, 1), mk("Boss", 1, 1) }')
check('9a every step has words', all(ev('AR.Words({ k = "%s", a = 1, t = 2, dmg = 5, heal = 6, round = 1 }, all)' % kk) != '' for kk in ('hit', 'spell', 'miss', 'skip', 'tick', 'down', 'stun', 'venom', 'bane', 'plague', 'hex', 'mend', 'guard', 'leave', 'time')) and ev('AR.Words({ k = "nonsense" }, all)') == '')
check('9b a card falls for good, the boss is beaten; a card mends itself', 'gone for good' in ev('AR.Words({ k = "down", t = 2 }, all)') and 'beaten' in ev('AR.Words({ k = "down", t = 3 }, all)') and 'itself' in ev('AR.Words({ k = "mend", a = 1, t = 1, heal = 3 }, all)') and 'mends B' in ev('AR.Words({ k = "mend", a = 1, t = 2, heal = 3 }, all)'))
check('9c a card\'s rules as lines', 'when anyone is under half' in ev('AR.RuleLines(pf)[1]') and 'Mend' in ev('AR.RuleLines(pf)[1]') and 'never misses' in ev('AR.RuleLines(pf)[2]') and ev('#AR.RuleLines(wf)') == 0)
check('9d a boss\'s own word for its stun; a line it says, never an emote', ev('AR.Tricks(AR.Fighter(13, k))[1][2]') == 'Fear' and ev('AR.Quote(13)') == 'You no take candle!' and ev('AR.Quote(10)') is None and ev('AR.Quote(12)') is None and ev('AR.Quote(nil)') is None)
check('9e every ability and every when has its words', all(ev('AR.ABIL.%s.word ~= nil and AR.ABIL.%s.long ~= nil and AR.ABIL.%s.short ~= nil' % (d, d, d)) for d in ('strike', 'mend', 'guard', 'stun', 'bolt', 'venom', 'plague', 'hex', 'bane', 'withdraw')) and ev('#AR.WHENS') == 9 and all(ev('AR.WHEN[AR.WHENS[%d]][1] ~= nil and AR.WHEN[AR.WHENS[%d]][2] ~= nil' % (i, i)) for i in range(1, 10)))

# 10. The window.
rt = fresh()
ev, ex = rt.eval, rt.execute
ex('ns.commands.arena(); win = MeniscusArena; C = AR.Cards; TL = AR.Tiles; RW = AR.Rows; a = AR.Bank()')
if ev('MinimalUIDB.arenafail'): print('the window: ' + str(ev('MinimalUIDB.arenafail')))
check('10a opened: the starter cards are given, said, seated and on the table; the boss in the fourth place', ev('win.shown') and ev('S.state') == 'ready' and ev('#a.deck') == 3 and ev('#S.party') == 3
      and all(ev('C[%d].shown' % i) and ev('C[%d].f ~= nil' % i) for i in (1, 2, 3, 4)) and ev('C[4].f.boss') and ev('C[4].badge.text') == 'BOSS' and ev('C[1].badge.text') == 'Lv 1' and any('first 3 cards' in p for p in [ev('PRINTS[%d]' % i) for i in range(1, ev('#PRINTS') + 1)]))
check('10b the first boss is the bottom of the ladder; its place is said', ev('S.rung') == 1 and ev('C[4].under.text') == 'Boss 1 of 13' and ev('C[4].f.id == AR.ladder[1].id') and ev('C[4].f.hp') == ev('math.floor(AR.ladder[1].hp * AR.BOSS.hp + 0.5)'))
check('10c what to expect is said, and each card\'s risk under it', '100 trial fights' in ev('win.line.text') and 'xp' in ev('win.line.text') and all('falls ' in ev('C[%d].under.text' % i) and 'Level 1' in ev('C[%d].under.text' % i) for i in (1, 2, 3)) and ev('S.cast.win') == ev('AR.Forecast(S.party, S.boss, nth(2, AR.Signature(S.party, S.boss))).win'))
check('10d the deck as tiles: three, seated', all(ev('TL[%d].shown' % i) and ev('TL[%d].mark.text' % i) == 'Seated' for i in (1, 2, 3)) and not ev('TL[4].shown') and 'Lv 1' in ev('TL[1].sub.text') and ev('#TL') == 12)
check('10e Fight is offered; no rules shown until a card is picked', ev('win.go.label') == 'Fight!' and ev('win.go.enabled') and not ev('RW[1].when.shown') and ev('win.weaker.shown') and ev('win.stronger.shown') and 'Click a card' in ev('win.rulesHint.text'))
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
check('L1 each side is a frame of its own, headed', ev('PS ~= nil and BS ~= nil and PS ~= BS') and ev('PS.label.text') == 'YOUR PARTY' and ev('BS.label.text') == 'THE BOSS' and ev('PS.shown') and ev('BS.shown'))
check('L2 the party is on the left and the boss on the right, with open room between', ev('X(PS) + PS.w + 60 <= X(BS)') and ev('X(PS) < X(BS)'), (ev('X(PS)'), ev('PS.w'), ev('X(BS)')))
check('L3 a party card is three tenths smaller than a card as made, the boss three tenths larger',
      all(ev('near(WD(C[%d]), 186 * 0.7) and near(HT(C[%d]), 286 * 0.7)' % (i, i)) for i in (1, 2, 3)) and ev('near(WD(C[4]), 186 * 1.3) and near(HT(C[4]), 286 * 1.3)') and ev('C[1].w == 186 and C[4].w == 186 and C[1].h == 286'),
      (ev('WD(C[1])'), ev('WD(C[4])')))
check('L4 the party is one column: the same place from the left, each card under the one before, clear of it',
      ev('near(X(C[1]), X(C[2])) and near(X(C[2]), X(C[3]))') and ev('Y(C[2]) >= Y(C[1]) + HT(C[1]) + 8') and ev('Y(C[3]) >= Y(C[2]) + HT(C[2]) + 8') and ev('near(Y(C[2]) - Y(C[1]), Y(C[3]) - Y(C[2]))'),
      [(ev('X(C[%d])' % i), ev('Y(C[%d])' % i)) for i in (1, 2, 3)])
check('L5 the column stands inside the party side: under its heading, over its foot, clear of its edges',
      ev('X(C[1]) >= X(PS) + 8') and ev('Y(C[1]) >= Y(PS) + 24') and ev('Y(C[3]) + HT(C[3]) + 8 <= Y(PS) + PS.h') and ev('X(C[1]) + WD(C[1]) + 8 <= X(PS) + PS.w'), (ev('Y(C[3]) + HT(C[3])'), ev('Y(PS) + PS.h')))
check('L6 each party card has its line beside it and its rules under that, at full size, inside the side',
      all(ev('C[%d].under.point[2] == C[%d]' % (i, i)) and ev('C[%d].under.point[1]' % i) == 'TOPLEFT' and ev('C[%d].under.point[3]' % i) == 'TOPRIGHT' and ev('C[%d].under.point[4] >= 6' % i)
          and ev('X(C[%d]) + WD(C[%d]) + C[%d].under.point[4] + C[%d].under.w + 8 <= X(PS) + PS.w' % (i, i, i, i))
          and ev('C[%d].info.point[2] == C[%d].under' % (i, i)) and ev('C[%d].info.w == C[%d].under.w' % (i, i)) and ev('C[%d].info.scale == nil and C[%d].under.scale == nil' % (i, i))
          and ev('C[%d].info.text == C[%d].rules.text' % (i, i)) and ev('#C[%d].info.text > 0' % i) for i in (1, 2, 3)))
check('L7 the boss has its line under it and no rules beside it', ev('C[4].info == nil') and ev('C[4].under.point[1]') == 'TOP' and ev('C[4].under.point[3]') == 'BOTTOM' and ev('C[4].under.point[2] == C[4]'))
check('L8 the boss stands inside the boss side, with Weaker and Stronger under it, side by side, inside the side too',
      ev('X(C[4]) >= X(BS) + 8 and X(C[4]) + WD(C[4]) + 8 <= X(BS) + BS.w') and ev('Y(C[4]) >= Y(BS) + 24') and ev('Y(win.weaker) >= Y(C[4]) + HT(C[4]) + 20') and ev('Y(win.weaker) + 22 + 8 <= Y(BS) + BS.h')
      and ev('Y(win.weaker) == Y(win.stronger)') and ev('win.weaker.point[1]') == 'TOPLEFT' and ev('win.stronger.point[1]') == 'TOPRIGHT' and ev('X(win.weaker) >= X(BS) + 8') and ev('X(win.stronger) + 8 <= X(BS) + BS.w')
      and ev('X(win.weaker) + win.weaker.opts.minW + 4 <= X(win.stronger) - win.stronger.opts.minW') and ev('win.weaker.parent == win and win.stronger.parent == win'),
      (ev('Y(win.weaker)'), ev('Y(BS) + BS.h'), ev('X(win.weaker)'), ev('X(win.stronger)')))
check('L9 VS stands in the middle of the room between the sides, level with the middle of the boss',
      ev('win.vs.text') == 'VS' and ev('win.vs.shown') and ev('win.vs.point[1]') == 'CENTER' and ev('near(X(win.vs), (X(PS) + PS.w + X(BS)) / 2)') and ev('near(Y(win.vs), Y(C[4]) + HT(C[4]) / 2)'), (ev('X(win.vs)'), ev('Y(win.vs)')))
check('L10 what to expect stands in the room right of the boss: the chance in a hundred, and what a win is worth',
      ev('win.odds.shown and win.oddsNote.shown') and ev('win.odds.text') == '%d in 100' % ev('math.floor(S.cast.win * 100 + 0.5)') and ('%d xp' % ev('AR.XpFor(S.cast.win)')) in ev('win.oddsNote.text')
      and ev('near(X(win.odds), (X(BS) + BS.w + win.w - X(PS)) / 2)') and ev('X(win.odds) >= X(BS) + BS.w + 40') and ev('win.oddsNote.point[2] == win.odds'), (ev('win.odds.text'), ev('X(win.odds)')))
check('L11 the window holds it all, with the same margin left and right', ev('win.w') == ev('LY.w') and ev('win.h') == ev('LY.h') and ev('win.w <= 1060 and win.h <= 880') and ev('X(PS) >= 12')
      and ev('math.abs((win.w - (LY.rightX + LY.rightW)) - X(PS)) < 1') and ev('X(BS) + BS.w <= LY.rightX + LY.rightW') and ev('X(BS) >= LY.rightX'), (ev('win.w'), ev('win.h')))
check('L12 a side lies under its cards: side, empty seat, card', ev('PS.flevel < AR.Seats[1].flevel') and ev('AR.Seats[1].flevel < C[1].flevel') and ev('BS.flevel < C[4].flevel') and ev('PS.flevel > win:GetFrameLevel()'))
check('L13 an empty seat stands where its card does and is as large as the card is on the window',
      all(ev('near(X(AR.Seats[%d]), X(C[%d])) and near(Y(AR.Seats[%d]), Y(C[%d])) and near(WD(AR.Seats[%d]), WD(C[%d])) and near(HT(AR.Seats[%d]), HT(C[%d]))' % (i, i, i, i, i, i, i, i)) for i in (1, 2, 3)))
check('L14 how many are seated is said in the party heading', ev('PS.note.text') == '3 of 3 seated', ev('PS.note.text'))
ex('xs, ys = {}, {}; nx, ny, tin = 0, 0, true; for i = 1, #TL do local x, y = X(TL[i]), Y(TL[i]); if not xs[x] then xs[x] = true; nx = nx + 1 end; if not ys[y] then ys[y] = true; ny = ny + 1 end; '
   'if x < X(PS) + PS.w + 8 or x + TL[i].w + 8 > X(win.rulesLabel) or y < Y(BS) + BS.h + 8 + 12 or y + TL[i].h + 4 > Y(win.line) then tin = false end end')
check('L15 the deck is under the boss and right of the party: four tiles a row, three rows, clear of the rules and over the line of words',
      ev('nx') == 4 and ev('ny') == 3 and ev('tin') and ev('Y(win.deckLabel) >= Y(BS) + BS.h + 8') and ev('X(win.deckLabel) >= X(PS) + PS.w + 8') and ev('near(X(win.deckLabel), X(TL[1]))') and ev('LY.lowY == Y(win.deckLabel)')
      and ev('win.next.point[1]') == 'TOPRIGHT' and ev('X(win.next) + 8 <= X(win.rulesLabel)') and ev('X(win.next) >= X(TL[4])'),
      (ev('nx'), ev('ny'), ev('tin')))
check('L16 the rules stand beside the deck, under the boss, inside the window, over the line of words',
      ev('Y(win.rulesLabel) == Y(win.deckLabel)') and all(ev('X(RW[%d].when) > X(win.rulesLabel)' % i) and ev('Y(RW[%d].when) >= Y(win.rulesLabel) + 14' % i) and ev('Y(RW[%d].when) == Y(RW[%d].act)' % (i, i)) for i in (1, 2, 3))
      and ev('Y(RW[2].when) >= Y(RW[1].when) + 24 and Y(RW[3].when) >= Y(RW[2].when) + 24') and ev('Y(win.rulesHint) >= Y(RW[3].when) + 22') and ev('Y(win.rulesHint) + 26 <= Y(win.line)')
      and ev('X(win.rulesLabel) + win.rulesHint.w <= win.w - X(PS) + 0.5') and ev('RW[1].act.point[1]') == 'TOPRIGHT', (ev('Y(win.rulesHint)'), ev('Y(win.line)')))
check('L17 the line of words is under both sides and over the foot', ev('Y(win.line) >= Y(PS) + PS.h + 4') and ev('Y(win.line) >= Y(BS) + BS.h + 4') and ev('Y(win.line) + 16 <= win.h - 50'), (ev('Y(win.line)'), ev('win.h')))
ex('y0 = Y(C[2]); AR:Pick(2); y1 = Y(C[2]); AR:Pick(2); y2 = Y(C[2])')
check('L18 a card picked for its rules rises, and stays clear of the card over it', ev('near(y1, y0 - 8 * 0.7)') and ev('near(y2, y0)') and ev('y1 >= Y(C[1]) + HT(C[1]) + 2'), (ev('y0'), ev('y1')))
ex('y0 = Y(C[1]); AR:Pick(1); y1 = Y(C[1]); AR:Pick(1)')
check('L19 ... the first one clear of the heading', ev('y1 < y0') and ev('y1 >= Y(PS) + 18'), (ev('y0'), ev('y1')))
check('L20 where a card stands and how large is one rule for the window and the fight',
      all(ev('near(nth(1, LY.CardAt(%d)), X(C[%d])) and near(nth(2, LY.CardAt(%d)), Y(C[%d])) and nth(3, LY.CardAt(%d)) == K(C[%d])' % (i, i, i, i, i, i)) for i in (1, 2, 3, 4)) and ev('nth(1, LY.CardAt(5)) == nth(1, LY.CardAt(4))'))
check('L21 a window too high for the screen is made smaller to fit, never under half, and left alone where the screen can\'t be read',
      ev('AR.Fit(1181, 853)') == 1 and ev('near(AR.Fit(768, 853), 744 / 853)') and ev('AR.Fit(300, 853)') == 0.5 and ev('AR.Fit(nil, 853)') == 1 and ev('AR.Fit(0, 853)') == 1 and ev('AR.Fit("x", 853)') == 1 and ev('win.scale') == 1)
# models are asked once for the same card
ex('asked = C[1].model.asked; AR:Refresh(); AR:Refresh()')
check('10f a card shown again is not asked for its picture again', ev('C[1].model.asked == asked') and ev('asked') == 1)
# toggling seats
ex('TL[2].scripts.OnClick(TL[2])')
check('10g a click on a seated tile takes it out: two cards, an empty seat', ev('#a.party') == 2 and ev('#S.party') == 2 and not ev('C[3].shown') and ev('C[3].f') is None and ev('TL[2].mark.text') == '' and ev('C[3].under.text') == '')
ex('TL[2].scripts.OnClick(TL[2])')
check('10h and a click on it again seats it, last', ev('#S.party') == 3 and ev('S.cards[3] == TL[2].card') and ev('C[3].shown'))
ex('extra = AR.Add(a, { id = 13 }); AR:Refresh(); TL[4].scripts.OnClick(TL[4])')
check('10i a full party takes no fourth, and says so', ev('#a.party') == 3 and ev('TL[4].shown') and ev('TL[4].card == extra') and 'full' in ev('win.line.text') and ev('TL[4].mark.text') == '')
# rules
ex('C[1].scripts.OnClick(C[1])')
check('10j a click on a card of the party shows its rules', ev('S.sel') == 1 and ev('RW[1].when.shown') and ev('RW[3].act.shown') and ev('RW[1].when.opts.get()') == 'always' and ev('RW[1].act.opts.get()') == 'none' and ev('C[1].name.text') in ev('win.rulesLabel.text'))
check('10k the choices: every when; and what this card can do, with Strike, Withdraw and Nothing', ev('#RW[1].when.opts.options()') == 9 and [ev('RW[1].act.opts.options()[%d].key' % i) for i in range(1, ev('#RW[1].act.opts.options()') + 1)] == ['none', 'strike', 'withdraw'])
ex('sig0 = S.sig; RW[1].when.opts.set("me25"); RW[1].act.opts.set("withdraw")')
check('10l a rule set is the card\'s own, is on the card, and the forecast is worked out anew', ev('S.cards[1].r[1].w') == 'me25' and ev('S.cards[1].r[1].d') == 'withdraw' and 'Withdraw' in ev('C[1].rules.text') and 'near death' in ev('C[1].rules.text') and ev('S.sig ~= sig0') and ev('S.sel') == 1 and ev('RW[1].act.opts.get()') == 'withdraw')
ex('C[4].scripts.OnClick(C[4]); s4 = S.sel; C[1].scripts.OnClick(C[1])')
check('10m the boss has no rules to set; a second click puts the rules away', ev('s4') == 1 and ev('S.sel') is None and not ev('RW[1].when.shown'))
# the ladder
ex('win.stronger.onClick(); r2 = S.rung; b2 = C[4].f.id; win.weaker.onClick(); win.weaker.onClick(); r1 = S.rung; AR:Rung(500); rtop = S.rung; AR:Rung(-3); rm = S.rung')
check('10n Stronger and Weaker step along the ladder and stop at its ends', ev('r2') == 2 and ev('b2 == AR.ladder[2].id') and ev('r1') == 1 and ev('rtop') == 13 and ev('rm') == 10 and ev('a.boss == AR.ladder[10].id') and ev('C[4].under.text') == 'Boss 10 of 13')
ex('AR:Rung(-9); oldLad = AR.ladder; CHANGE(10); AR:Refresh()')
check('10o something learned: the ladder is made anew, the boss stays the one chosen', ev('S.rung') == 1 and ev('AR.ladder ~= nil') and ev('AR.ladder ~= oldLad') and ev('C[4].f.id == a.boss'))
# a fight
ex('S.cards[1].r = nil; AR:Refresh(); fights = a.fights; win.go.onClick()')
check('10p Fight: worked out and settled at once, then shown', ev('S.state') == 'fight' and ev('a.fights == fights + 1') and ev('S.result ~= nil') and ev('win.go.label') == 'Skip' and not ev('win.weaker.shown') and ev('S.step') == ev('AR.StepTime(#S.result.events)'))
ex('TL[1].scripts.OnClick(TL[1]); TL[4].scripts.OnClick(TL[4]); C[1].scripts.OnClick(C[1]); AR:Rung(1)')
check('10q nothing can be changed while it is shown', ev('#a.party') == ev('#S.party') - (ev('(S.result.fell[1] and 1 or 0) + (S.result.fell[2] and 1 or 0) + (S.result.fell[3] and 1 or 0)')) and ev('S.sel') is None and ev('S.rung') == 1)
ex('steps = 0; while S.state == "fight" and steps < 3000 do AR.Tick(nil, 0.42); steps = steps + 1 end')
check('10r shown step by step to the end', ev('S.state') == 'over' and ev('steps') == ev('#S.result.events + 1') and ev('win.go.label') == 'Continue')
check('10s the weakest boss falls to three starter cards: said, with the xp', ev('S.result.won') and 'is beaten' in ev('win.line.text') and str(ev('S.xp')) + ' xp' in ev('win.line.text') and ev('C[4].under.text') == 'BEATEN' and ev('C[4].alpha') < 1 and ev('C[4].model.anim') == 1)
check('10t each card left standing shows what it earned, and has it', all(ev('C[%d].under.text' % i) in ('+' + str(ev('S.xp')) + ' xp', 'LEVEL UP') and ev('S.cards[%d].xp' % i) == ev('S.xp') for i in (1, 2, 3) if not ev('S.result.fell[%d]' % i)) and ev('a.won') == 1 and ev('a.beaten[AR.ladder[1].id]') == 1)
ex('okHp = true; for i = 1, 3 do local last = S.party[i].hp; for _, e in ipairs(S.result.events) do if e.t == i and e.hp then last = e.hp end end if not S.result.fell[i] and math.abs(C[i].hpFill.w - C[i].hpW * last / S.party[i].hp) > 0.01 then okHp = false end end')
check('10t2 health on the cards is as the fight left it', ev('okHp'))
ex('win.go.onClick()')
check('10u Continue: back to the deck, the table as before, the boss marked beaten', ev('S.state') == 'ready' and ev('C[4].alpha') == 1 and 'beaten 1' in ev('C[4].under.text') and ev('win.go.label') == 'Fight!' and ev('C[1].under.text').startswith('Level 1'))
# a fight lost: the fallen leave the deck's living
ex('AR:Rung(500); odds = S.cast.win; win.go.onClick(); win.go.onClick()')
check('10v against the top of the ladder the forecast is hopeless, and Skip shows the whole fight at once', ev('odds') == 0 and ev('S.state') == 'over' and ev('S.result.out') == 'loss' and all(ev('C[%d].under.text' % i) == 'FALLEN' and ev('C[%d].alpha' % i) < 1 for i in (1, 2, 3)) and 'Lost for good' in ev('win.line.text'))
check('10w the fallen are gone for good: dead, unseated, counted, listed last and dim', ev('#a.party') == 0 and ev('a.fallen') == 3 and all(ev('S.cards[%d].dead' % i) for i in (1, 2, 3)) and ev('TL[1].card == extra') and ev('TL[2].mark.text') == 'Fallen' and ev('TL[2].alpha') < 1 and '3 fallen' in ev('win.deckLabel.text'))
ex('win.go.onClick(); TL[2].scripts.OnClick(TL[2])')
check('10x and can\'t be seated again; with nobody seated there is nothing to fight with', ev('#a.party') == 0 and not ev('C[1].shown') and not ev('win.go.enabled') and 'Seat up to three' in ev('win.line.text') and ev('C[4].shown'))
check('L22 nobody seated: the heading says so, the empty seats stand in the party side with nothing written beside them, VS stays, nothing is foretold', ev('win.partySide.note.text') == '0 of 3 seated' and all(ev('AR.Seats[%d].shown' % i) and ev('C[%d].info.text' % i) == '' and ev('C[%d].under.text' % i) == '' for i in (1, 2, 3)) and ev('win.vs.shown') and not ev('win.odds.shown') and not ev('win.oddsNote.shown'), ev('win.partySide.note.text'))
ex('f0 = a.fights; win.go.onClick()')
check('10y Fight with an empty party does nothing', ev('S.state') == 'ready' and ev('a.fights == f0'))
# a player's card on the table; closing mid-fight
ex('pal = AR.Add(a, { pc = { n = "Friend One", c = "PRIEST", l = 10 } }); AR:Refresh(); TL[2].scripts.OnClick(TL[2]); TL[1].scripts.OnClick(TL[1])')
check('10z a player\'s card: the class\'s emblem for a picture, its rules on it', ev('S.party[1].pc') and ev('C[1].emblem.shown') and ev('C[1].emblem.file') == 'emblem_PRIEST' and not ev('C[1].model.shown') and 'Player' in ev('C[1].kind.text') and 'Mend' in ev('C[1].rules.text') and not ev('C[2].emblem.shown'))
ex('C[1].scripts.OnClick(C[1])')
check('10aa and its choices are what a priest can do', [ev('RW[1].act.opts.options()[%d].key' % i) for i in range(1, ev('#RW[1].act.opts.options()') + 1)] == ['none', 'mend', 'bolt', 'strike', 'withdraw'] and ev('RW[1].act.opts.get()') == 'mend' and ev('RW[1].when.opts.get()') == 'any50')
ex('AR:Rung(-500); f1 = a.fights; win.go.onClick(); win:Hide()')
check('10ab closed in a fight: it is over, settled once, and shown to its end on a table of two', ev('S.state') == 'over' and ev('a.fights == f1 + 1') and ev('#S.party') == 2 and ev('S.result.won') and ev('C[4].under.text') == 'BEATEN')
ex('win:Show()')
check('10ac opened again: the end of that fight still on the table until Continue', ev('S.state') == 'over' and ev('win.go.label') == 'Continue')
ex('win.go.onClick(); CARDTIP = nil; GameTooltip.lines = nil; C[1].scripts.OnEnter(C[1]); l1 = table.concat(GameTooltip.lines or {}, "\\n"); GameTooltip.lines = nil; C[4].scripts.OnEnter(C[4]); l4 = table.concat(GameTooltip.lines or {}, "\\n"); GameTooltip.lines = nil; TL[3].scripts.OnEnter(TL[3]); l3 = table.concat(GameTooltip.lines or {}, "\\n")')
check('10ad tooltips: a card\'s level and what it can do; a boss; a fallen tile', 'Card level' in ev('l1') and 'Mend' in ev('l1') and 'Click to set its rules' in ev('l1') and 'A boss' in ev('l4') and 'Beaten' in ev('l4') and 'Gone for good' in ev('l3') and 'Click to seat' not in ev('l3'))
# paging
ex('for i = 1, 14 do AR.Add(a, { id = 11 }) end; AR:Refresh()')
check('10ae more cards than tiles: pages', ev('win.next.shown') and ev('win.prev.shown') and ev('win.pageText.text') == '1 / 2' and ev('TL[12].shown'))
ex('win.next.onClick(); p2 = win.pageText.text; shown2 = 0; for _, t in ipairs(TL) do if t.shown then shown2 = shown2 + 1 end end; win.next.onClick(); p3 = win.pageText.text; win.prev.onClick(); win.prev.onClick(); p0 = win.pageText.text')
check('10af and they stop at the ends', ev('p2') == '2 / 2' and ev('shown2') == ev('#a.deck') - 12 and ev('p3') == '2 / 2' and ev('p0') == '1 / 2')
check('10ag the foot says how rare a find is', 'chances so far' in ev('win.finds.text') and str(ev('a.found')) + ' found' in ev('win.finds.text'))
ex('before = #a.deck; local old = math.random; math.random = function() return 0 end; KILL(14); math.random = old')
check('10ah a card found with the window up is in the deck at once', ev('#a.deck') == ev('before') + 1 and str(ev('#a.deck') - 3) in ev('win.deckLabel.text'))
# a foil
ex('AR:Rung(500); AR.Tick(nil, 0.1)')
check('10ai the boss shimmers, a plain card does not', ev('C[4].foil') and not ev('C[2].foil'))
ex('ns.commands.arena()')
check('10aj the command again closes it', not ev('win.shown'))

# 11. Too small a book, a broken shell, switched off.
r2 = fresh('MinimalUIDB.bestiary = { [30] = MinimalUIDB.bestiary[30] }')
r2.execute('ns.commands.arena()')
check('11a nobody to fight: said, no cards, no Fight', r2.eval('MeniscusArena.shown') and r2.eval('MeniscusArena.empty.shown') and not r2.eval('AR.Cards[1].shown') and not r2.eval('AR.Cards[4].shown') and not r2.eval('MeniscusArena.go.shown') and r2.eval('#AR.Bank().deck') == 0)
check('11a2 ... no VS, nothing foretold, nothing said of seats, and the words stand where the boss would', not r2.eval('MeniscusArena.vs.shown') and not r2.eval('MeniscusArena.odds.shown') and r2.eval('MeniscusArena.partySide.note.text') == ''
      and r2.eval('MeniscusArena.empty.point[1]') == 'CENTER' and r2.eval('MeniscusArena.empty.point[4]') == r2.eval('AR.Layout.rightX + AR.Layout.rightW / 2'),
      (r2.eval('MeniscusArena.vs.shown'), r2.eval('MeniscusArena.partySide.note.text')))
r2b = fresh('function UIParent:GetHeight() return 768 end')
r2b.execute('ns.commands.arena()')
check('11a3 on a screen 768 high the window is made smaller to fit, at its opening', abs(r2b.eval('MeniscusArena.scale') - 744 / r2b.eval('AR.Layout.h')) < 0.001 and r2b.eval('MeniscusArena.scale * MeniscusArena.h') <= 745, r2b.eval('MeniscusArena.scale'))
r2b.execute('function UIParent:GetHeight() return 1200 end ns.commands.arena() ns.commands.arena()')
check('11a4 ... and looked at again each time it is shown', r2b.eval('MeniscusArena.scale') == 1, r2b.eval('MeniscusArena.scale'))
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
check('12d the guide and the help speak of the deck, not of bets', 'bet' not in panel[panel.index('/men arena'):panel.index('/men arena') + 200].lower() and 'token' not in guide[guide.index('"The Arena"'):guide.index('"The Arena"') + 500].lower() and 'gone for good' in guide[guide.index('"The Arena"'):guide.index('"The Arena"') + 500])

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
check('13h a game that answers nothing: the first is taken as played, the rest are not asked for', s2.eval('AR.Sound("win")') == 50111 and s2.eval('asked()') == '50111' and s2.eval('heard()') == '50111')
s2.execute('ANSWERS = true later() a1 = AR.Sound("hit") a2 = AR.Sound("hit") a3 = AR.Sound("miss") h1 = heard() later(0.05) a4 = AR.Sound("hit") later(0.05) a5 = AR.Sound("hit") h2 = heard()')
check('13i one moment twice in an instant is one sound; another moment is its own; a tenth of a second on it sounds again', s2.eval('a1') == 1212 and s2.eval('a2') is None and s2.eval('a3') == 1115 and s2.eval('h1') == '1212,1115' and s2.eval('a4') is None and s2.eval('a5') == 1212 and s2.eval('h2') == '1212')
s2.execute('later() SOUNDKIT.U_CHAT_SCROLL_BUTTON = 4242 m1 = AR.Sound("miss") f1 = AR.Sound("fall") SOUNDKIT.IG_BACKPACK_CLOSE = "x" l1 = AR.Sound("leave") SOUNDKIT = nil later() m2 = AR.Sound("miss") s2 = AR.Sound("start")')
check('13j the game\'s own number for a name comes first; a name it lacks, or no list of names at all: the number written beside the name', s2.eval('m1') == 4242 and s2.eval('f1') == 17341 and s2.eval('l1') == 863 and s2.eval('m2') == 1115 and s2.eval('s2') == 31584)
s2.execute('heard() later() PlaySound = function() error("no") end r1 = AR.Sound("start") PlaySound = nil r2 = AR.Sound("start")')
check('13k a game whose call raises, or that has none: nothing, and nothing raised', s2.eval('r1') is None and s2.eval('r2') is None)
s3 = fresh()
s3.execute('ok = true; nk = 0; for key, list in pairs(AR.SND) do nk = nk + 1; if #list < 2 or #list % 2 ~= 0 then ok = false end; for i = 1, #list, 2 do if type(list[i]) ~= "string" or type(list[i + 1]) ~= "number" then ok = false end end end; '
           'for _, key in pairs(AR.SND_OF) do if not AR.SND[key] then ok = false end end')
check('13l every moment has a list of names with their numbers; every step\'s sound is a moment', s3.eval('ok') is True and s3.eval('nk') == 20, s3.eval('nk'))
check('13m sounds are on unless switched off', s3.eval('AR.SoundOn()') is True)
s3.execute('AR.db.sounds = false r = AR.Sound("start")')
check('13n switched off: nothing is asked of the game', s3.eval('r') is None and s3.eval('asked()') == '' and s3.eval('AR.SoundOn()') is False)
s3.execute('ns.commands.arena("sounds") p1 = PRINTS[#PRINTS] h1 = heard() later() ns.commands.arena("sounds") p2 = PRINTS[#PRINTS] h2 = heard()')
check('13o the command switches them: on is said and heard, off is said', s3.eval('p1') == 'Arena sounds: on.' and s3.eval('h1') == '31584' and s3.eval('p2') == 'Arena sounds: off.' and s3.eval('h2') == '' and s3.eval('MeniscusArena') is None)

# the window
s4 = fresh()
s4.execute('ns.commands.arena(); win = MeniscusArena; C = AR.Cards; TL = AR.Tiles; a = AR.Bank(); heard()')
s4.execute('later() TL[1].scripts.OnClick(TL[1]); h1 = heard(); later() TL[1].scripts.OnClick(TL[1]); h2 = heard()')
check('13p a card taken out of the party and seated again: each has its sound', s4.eval('h1') == '835' and s4.eval('h2') == '838', (s4.eval('h1'), s4.eval('h2')))
s4.execute('extra = AR.Add(a, { id = 13 }); AR:Refresh(); later() TL[4].scripts.OnClick(TL[4]); h3 = heard()')
check('13q a fourth card refused has the sound of no', s4.eval('#a.party') == 3 and s4.eval('h3') == '879', s4.eval('h3'))
s4.execute('later() AR:Pick(1); h4 = heard(); later() AR:Pick(1); heard(); later() AR:Rung(1); h5 = heard(); later() AR:Rung(-1); h6 = heard(); later() AR:Rung(-1); h7 = heard()')
check('13r a card picked, another boss, and the ladder\'s end', s4.eval('h4') == '841' and s4.eval('h5') == '836' and s4.eval('h6') == '836' and s4.eval('h7') == '879', (s4.eval('h4'), s4.eval('h5'), s4.eval('h7')))
s4.execute('later() AR:Fight(); h8 = heard()')
check('13s Fight: the fight\'s opening sound, once', s4.eval('S.state') == 'fight' and s4.eval('h8') == '31584', s4.eval('h8'))
WANT = {'hit': '1212', 'spell': '23287', 'miss': '1115', 'mend': '23291', 'guard': '7994', 'leave': '863', 'stun': '873', 'venom': '846', 'plague': '846', 'hex': '846', 'bane': '846', 'tick': '', 'skip': '', 'time': ''}
got = {}
for k in WANT:
    s4.execute('later() AR.Step({ k = "%s", a = 1, t = #S.party + 1, dmg = 1, hp = 5, heal = 1 }); hk = heard()' % k)
    got[k] = s4.eval('hk')
check('13t each step of a fight watched has its sound; a tick, a lost turn and the call of time have none', got == WANT, got)
s4.execute('later() AR.Step({ k = "down", t = 1 }); d1 = heard(); later() AR.Step({ k = "down", t = #S.party + 1 }); d2 = heard()')
check('13u a card of yours falling is heard; the boss going down is not (the win is, a moment later)', s4.eval('d1') == '17341' and s4.eval('d2') == '', (s4.eval('d1'), s4.eval('d2')))
s4.execute('later() n0 = #TIMERS; AR:Go(); h9 = heard(); for i = n0 + 1, #TIMERS do TIMERS[i]() end; h10 = heard()')
check('13v Skip: the steps skipped are not heard, the end is; a win in which nobody rose is the win alone', s4.eval('S.state') == 'over' and s4.eval('S.result.won') and s4.eval('h9') == '50111' and s4.eval('h10') == '', (s4.eval('h9'), s4.eval('h10')))
s4.execute('later() AR:Go(); heard(); for _, c in ipairs(a.deck) do c.xp = 29 end; later() AR:Fight(); heard(); n0 = #TIMERS; later() AR:Go(); h11 = heard(); nt = #TIMERS - n0; for i = n0 + 1, #TIMERS do TIMERS[i]() end; h12 = heard()')
check('13w a win in which a card rose: the win, and the rise a moment after (not with it)', s4.eval('S.result.won') and s4.eval('h11') == '50111' and s4.eval('nt') == 1 and s4.eval('h12') == '46893', (s4.eval('h11'), s4.eval('h12')))
s4.execute('later() AR:Go(); AR:Rung(500); heard(); later() AR:Fight(); heard(); later() AR:Go(); h13 = heard()')
check('13x a loss has its own sound', s4.eval('S.result.out') == 'loss' and s4.eval('h13') == '43503', s4.eval('h13'))
s4.execute('S.result.out = "time"; later() AR:Finish(); h14 = heard()')
check('13y and so has time called', s4.eval('h14') == '12889', s4.eval('h14'))
s5 = fresh()
s5.execute('ns.commands.arena(); win = MeniscusArena; a = AR.Bank(); later() AR:Fight(); heard(); f0 = a.fights; later() win:Hide(); h1 = heard()')
check('13z a fight ended by closing the window ends unheard', s5.eval('S.state') == 'over' and s5.eval('h1') == '', s5.eval('h1'))
s5.execute('later() AR.Tell({ n = "Rat" }); h2 = heard(); later() AR.Tell(nil); h3 = heard()')
check('13aa a card found is heard with the window shut; nothing found, nothing heard', s5.eval('h2') == '31578' and s5.eval('h3') == '' and not s5.eval('win.shown'), s5.eval('h2'))
s5.execute('AR.db.sounds = false; ns.commands.arena(); later() AR:Go(); AR:Fight(); later() for i = 1, 60 do later() AR.Tick(nil, 1) end; AR.Tell({ n = "Rat" }); h4 = heard(); st = S.state')
check('13ab switched off, a whole fight watched and a find make no sound', s5.eval('st') == 'over' and s5.eval('h4') == '' and s5.eval('asked()') == '', (s5.eval('st'), s5.eval('h4')))
s6 = fresh()
s6.execute('ns.commands.arena(); a = AR.Bank(); heard(); later() AR:Fight(); heard(); kinds = {}; okSteps = true; '
           'while S.state == "fight" do local e = S.result.events[S.at]; later(); AR.Tick(nil, 1); local h = heard(); if e then kinds[e.k] = true; '
           'local want = AR.SND_OF[e.k] and tostring(AR.SND[AR.SND_OF[e.k]][2]) or ""; if e.k == "down" then want = e.t == #S.all and "" or "17341" end; if h ~= want then okSteps = false; BAD = e.k .. ":" .. h end end end; hend = h')
check('13ac a whole fight watched to its end: every step as it comes, then the outcome', s6.eval('okSteps') is True and s6.eval('kinds.hit') is True and s6.eval('S.state') == 'over', s6.eval('BAD'))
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

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
