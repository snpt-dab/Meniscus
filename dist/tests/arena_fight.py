"""The Arena: fights, odds, the purse and the card table, tried outside the game.

Asked for 2026-12-11: a betting game on fights between creatures of the
bestiary, "with a MTG or trading card kind of vibe". Arena.lua is loaded
WHOLE against a stand-in: a book of creatures, and frames that keep what
they are told (words, shown or not, scripts) and let everything else pass.

    PYTHONPATH=<folder with lupa> python dist/tests/arena_fight.py [addon folder] [-v]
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
NOW, TIMERS, PRINTS, CHANGE, OPENED = 100, {}, {}, nil, false
function GetTime() return NOW end
function time() return 5000 end
C_Timer = { After = function(t, fn) TIMERS[#TIMERS + 1] = fn end }
UISpecialFrames = {}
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
function M:GetFrameLevel() return 1 end
function M:GetStringWidth() return 50 end
function M:SetEnabled(on) self.enabled = on and true or false end
function M:IsEnabled() return self.enabled end
function M:SetLabel(l) self.label = l end
function M:GetModelFileID() return 1 end
function M:SetTextColor(r, g, b) self.color = { r, g, b } end
function M:SetAnimation(a) self.anim = a end
function CreateFrame(kind, name, parent) return widget(kind, name, parent) end
UIParent = widget("Frame")
GameTooltip = widget("GameTooltip")
function M:AddLine(s) self.lines = self.lines or {}; self.lines[#self.lines + 1] = tostring(s) end
function M:AddDoubleLine(a, b) self.lines = self.lines or {}; self.lines[#self.lines + 1] = tostring(a) .. " | " .. tostring(b) end

ns = { commands = {}, SHELL_H = 92, CreateFrame = CreateFrame,
  Theme = { text = { 0.9, 0.9, 0.9 }, textDim = { 0.6, 0.6, 0.6 }, border = { 0.2, 0.2, 0.2 }, accent = { 0.4, 0.7, 1 } } }
function ns:NewModule(name) return { name = name } end
function ns:Print(s) PRINTS[#PRINTS + 1] = s end
function ns:SetFont() end
function ns.RoundedRect() return function() end end
function ns.TipAnchor() end
function ns:CreateShell(win) if SHELL_BROKEN then error("no shell") end return widget("Shell") end
function ns:CreateFooter(win) return widget("Footer") end
function ns.Pill(parent, label, onClick, opts) local b = widget("Pill", nil, parent); b.label, b.onClick = label, onClick; return b end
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
  [30] = { n = "Vendor", hi = 20, np = true, ro = { vendor = true } },
  [31] = { n = "Guard", hi = 30, ag = 2 },
  [32] = { n = "Skull", hi = -1, ag = 1 },
  [33] = { hi = 10 },
  [34] = { n = "No Level", ag = 1 },
  [-5] = { n = "Dungeon Thing", hi = 15, ag = 1 },
} }
ns.Bestiary = {
  view = function(id) return MinimalUIDB.bestiary[id] end,
  RankOf = function(r) return r.cl end,
  ControlWord = function(k) return ({ STUN = "Stun", FEAR = "Fear" })[k] or k end,
  Quotes = { Show = function(t) return t end },
  OnChange = function(fn) CHANGE = fn end,
  Open = function() OPENED = true end,
}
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
check('1b another seed gives others', ev('AR.Rng(1)()') != ev('AR.Rng(2)()'))
ex('lo, hi = 0, 0; local r = AR.Rng(7); for i = 1, 2000 do local x = r(); if x < 0.5 then lo = lo + 1 else hi = hi + 1 end end')
check('1c and they are spread', 800 < ev('lo') < 1200)
ex('low, near = 0, 0; for s = 1, 400 do local x, y = AR.Rng(s)(), AR.Rng(s + 1)(); if x < 0.5 then low = low + 1 end if math.abs(x - y) < 0.05 then near = near + 1 end end')
check('1d seeds next to one another give first numbers far apart', 150 < ev('low') < 250 and ev('near') < 80, (ev('low'), ev('near')))

# 2. A creature's card, from the book.
ex('k = AR.BookScale(); f = {}; for _, id in ipairs({ 10, 11, 12, 13, 14, 15, 16, 17, 18, 19 }) do f[id] = AR.Fighter(id, k) end')
check('2a health as the book has it', ev('f[10].hp') == 200 and ev('f[10].realHp') is True)
check('2b from another level on file, scaled to its own', ev('f[11].hp') == round(150 * ev('AR.BaseHealth(9)') / ev('AR.BaseHealth(8)')) and ev('f[11].realHp') is True)
check('2c none on file: from its level and how the book compares', ev('f[16].hp') == round(ev('k') * ev('AR.BaseHealth(11)')) and ev('f[16].realHp') is False)
check('2d an elite is tougher and hits harder than its level', ev('f[17].hp') == round(ev('k') * ev('AR.BaseHealth(12)') * 2.4) and ev('f[17].atk') == round(ev('AR.BaseHit(12)') * 1.5))
check('2e the hardest hit on record is its attack', ev('f[10].atk') == 20 and ev('f[10].realAtk') is True)
check('2f held near what its level gives (a freak blow)', ev('f[18].atk') == round(1.8 * ev('AR.BaseHit(9)')))
check('2g no hit on record: from its level', ev('f[11].atk') == ev('AR.BaseHit(9)') and ev('f[11].realAtk') is False)
check('2h tricks: a stun by the game\'s word, poison, disease and another debuff, a curse, mana',
      ev('f[13].keys.stun') == 'Fear' and ev('f[12].keys.venom') is True and ev('f[12].keys.bane') is None and ev('f[15].keys.plague') is True
      and ev('f[15].keys.bane') is True and ev('f[16].keys.hex') is True and ev('f[16].keys.sorcery') is True and ev('f[14].keys.sorcery') is True)
check('2i a plain one has none', ev('next(f[10].keys)') is None)
check('2j the book\'s scale is the middle of its plain creatures with health on file', abs(ev('k') - 200 / ev('AR.BaseHealth(10)')) < 1e-9, ev('k'))
ex('MinimalUIDB.bestiary[40] = { n = "Big", hi = 10, cl = "elite", ag = 1, hp = { [10] = 30000 } }; MinimalUIDB.bestiary[41] = { n = "Big2", hi = 10, cl = "elite", ag = 1, hp = { [10] = 30000 } }; k2 = AR.BookScale(); MinimalUIDB.bestiary[40], MinimalUIDB.bestiary[41] = nil, nil')
check('2j2 an elite\'s health is no part of that', ev('k2') == ev('k'))
check('2k one you only talk to, a friend, no level, a skull, no name: no card',
      all(ev('AR.Fighter(%d, 1)' % i) is None for i in (30, 31, 32, 33, 34)))
ex('pool = AR.Pool()')
check('2l the pool: ten, in the order of their numbers, each numbered', ev('#pool') == 10 and ev('pool[1].id') == 10 and ev('pool[10].id') == 19 and ev('pool[4].num') == 4)
check('2m a made-up creature of a dungeon is not drawn', all(ev('pool[%d].id' % i) > 0 for i in range(1, 11)))

# 3. A fight.
ex('set = { f[10], f[13], f[12] }; res = AR.Sim(set, AR.Rng(5), true)')
check('3a one winner, and the fighters are as they were', ev('res.winner') in (1, 2, 3) and ev('f[10].hp') == 200 and ev('f[10].dead') is None)
ex('''
ok3, downs, hp, lastDown = true, 0, { 200, 210, 230 }, nil
for _, e in ipairs(res.events) do
  if e.hp then if e.hp < 0 or e.hp > hp[e.t] then ok3 = false end hp[e.t] = e.hp end
  if e.k == "down" then downs = downs + 1; if hp[e.t] ~= 0 then ok3 = false end hp[e.t] = -1 end
  if e.a and hp[e.a] == -1 then ok3 = false end
end
alive = 0; for i = 1, 3 do if hp[i] > 0 then alive = alive + 1; who = i end end''')
check('3b health only falls, the fallen do nothing more, two fall', ev('ok3') and ev('downs') == 2)
check('3c the one left standing is the winner', ev('alive') == 1 and ev('who') == ev('res.winner'))
ex('okH = true; for s = 1, 80 do for _, e in ipairs(AR.Sim(set, AR.Rng(s), true).events) do if e.hp and e.hp < 0 then okH = false end end end')
check('3c2 health told is never under nothing, in eighty fights', ev('okH'))
ex('res2 = AR.Sim(set, AR.Rng(5), true)')
check('3d the same seed is the same fight', ev('res2.winner') == ev('res.winner') and ev('#res2.events') == ev('#res.events'))
check('3e without telling: no events, the same winner', ev('AR.Sim(set, AR.Rng(5)).winner') == ev('res.winner') and ev('AR.Sim(set, AR.Rng(5)).events') is None)
ex('''
skips, stuns, okS = 0, 0, true
for s = 1, 60 do
  local r = AR.Sim({ f[13], f[10] }, AR.Rng(s), true)
  local st = false
  for _, e in ipairs(r.events) do
    if e.k == "stun" then stuns = stuns + 1; if e.a ~= 1 then okS = false end st = true end
    if e.k == "skip" then skips = skips + 1; if e.a ~= 2 or not st then okS = false end st = false end
  end
end''')
check('3f a stun makes its target lose a turn, and only the stunner stuns', ev('okS') and ev('stuns') > 5 and ev('skips') > 5, (ev('stuns'), ev('skips')))
ex('''
ticks, venoms, okV = 0, 0, true
for s = 1, 60 do
  local r = AR.Sim({ f[12], f[11] }, AR.Rng(s), true)
  for _, e in ipairs(r.events) do
    if e.k == "venom" then venoms = venoms + 1 end
    if e.k == "tick" then ticks = ticks + 1; if e.t ~= 2 or e.dmg < 1 then okV = false end end
    if e.k == "bane" or e.k == "stun" or e.k == "spell" then okV = false end
  end
end''')
check('3g venom ticks on the one poisoned, at most three a dose', ev('okV') and ev('venoms') > 5 and ev('venoms') < ev('ticks') <= 3 * ev('venoms'), (ev('venoms'), ev('ticks')))
ex('AR.HITS = 1e9; rv = AR.Sim({ { name = "v", hp = 100000, atk = 1, keys = { venom = true } }, { name = "d", hp = 100000, atk = 1, keys = {} } }, AR.Rng(4), true); AR.HITS = 5; vt, vv = 0, 0; for _, e in ipairs(rv.events) do if e.k == "tick" then vt = vt + 1 elseif e.k == "venom" then vv = vv + 1 end end')
check('3g2 in a long fight a dose still ticks three times, no more', ev('vv') >= 2 and ev('vt') <= 3 * ev('vv') and ev('vt') >= 3 * (ev('vv') - 1), (ev('vv'), ev('vt')))
ex('spells, hexes, plagues = 0, 0, 0; for s = 1, 60 do for _, e in ipairs(AR.Sim({ f[16], f[15] }, AR.Rng(s), true).events) do if e.k == "spell" then spells = spells + 1 elseif e.k == "hex" then hexes = hexes + 1 elseif e.k == "plague" then plagues = plagues + 1 end end end')
check('3h sorcery casts, a hex and a plague land', ev('spells') > 10 and ev('hexes') > 5 and ev('plagues') > 5)
ex('AR.ROUNDS = 1; r1 = AR.Sim({ f[10], f[17] }, AR.Rng(3), true); AR.ROUNDS = 40')
ex('function r_hp(i) return ({ f[10].hp, f[17].hp, f[11].hp })[i] end')
ex('h = { f[10].hp, f[17].hp }; for _, e in ipairs(r1.events) do if e.hp then h[e.t] = e.hp end end; fitter = (h[1] / f[10].hp > h[2] / f[17].hp) and 1 or 2')
check('3i out of rounds: called on time, the healthiest takes it', ev('r1.events[#r1.events].k') == 'time' and ev('r1.winner') == ev('fitter') and ev('r1.rounds') == 1)
ex('AR.ROUNDS = 1; okT = true; for s = 1, 40 do local r = AR.Sim({ f[10], f[17], f[11] }, AR.Rng(s), true); local h = { f[10].hp, f[17].hp, f[11].hp }; for _, e in ipairs(r.events) do if e.hp then h[e.t] = e.hp end end; local best = 1; for i = 2, 3 do if h[i] / r_hp(i) > h[best] / r_hp(best) then best = i end end; if r.winner ~= best then okT = false end end; AR.ROUNDS = 40')
check('3j so over forty fights of one round', ev('okT'))
ex('weak, strong = 0, 0; for s = 1, 40 do weak = weak + #AR.Sim({ f[10], f[11], f[13] }, AR.Rng(s), true).events; strong = strong + #AR.Sim({ f[17], f[17], f[17] }, AR.Rng(s), true).events end')
check('3k a fight is about as long whatever the levels, and short', 12 < ev('weak / 40') < 34 and 12 < ev('strong / 40') < 34 and abs(ev('weak') - ev('strong')) < 0.35 * ev('weak'), (ev('weak / 40'), ev('strong / 40')))
check('3l the pace: about five blows to bring one down, never under the card', abs(ev('AR.PaceOf({ { hp = 775, atk = 10 } })') - 20) < 1e-6 and ev('AR.PaceOf({ { hp = 5, atk = 100 } })') == 1 and ev('AR.PaceOf({ { hp = 5, atk = 0 } })') == 1)
check('3m a long fight is shown faster, within limits', ev('AR.StepTime(10)') == 0.42 and abs(ev('AR.StepTime(50)') - 0.28) < 1e-9 and ev('AR.StepTime(500)') == 0.2)

# 4. The odds.
ex('p = AR.Odds(set, 99); p2 = AR.Odds(set, 99)')
check('4a the chances add up to one', abs(ev('p[1] + p[2] + p[3]') - 1) < 1e-9)
check('4b and are the same for the same seed', ev('p[1]') == ev('p2[1]') and ev('p[3]') == ev('p2[3]'))
ex('q = AR.Odds({ f[11], f[17] }, 5)')
check('4c an elite beats a kobold nearly always', ev('q[2]') > 0.9, ev('q[2]'))
check('4d a payout is the edge over the chance, to a tenth', ev('AR.Pay(0.5)') == 1.9 and ev('AR.Pay(0.25)') == 3.8)
check('4e never under 1.1 nor over 30, and 30 for no chance at all', ev('AR.Pay(0.99)') == 1.1 and ev('AR.Pay(0.001)') == 30 and ev('AR.Pay(0)') == 30)
check('4f a bet is close to fair: chance times payout a little under one', all(0.85 < ev('p[%d] * AR.Pay(p[%d])' % (i, i)) < 1.0 for i in (1, 2, 3) if ev('p[%d]' % i) > 0.05))

# 5. A card.
ex('card = AR.Draw(AR.Rng(11), pool)')
check('5a three or four different creatures', ev('#card.fighters') in (3, 4) and len({ev('card.fighters[%d].id' % i) for i in range(1, ev('#card.fighters') + 1)}) == ev('#card.fighters'))
check('5b each with a chance and a payout', ev('#card.p') == ev('#card.fighters') and ev('#card.pay') == ev('#card.fighters') and ev('card.pay[1]') == ev('AR.Pay(card.p[1])'))
ex('lops, sizes, twice = 0, {}, 0; for s = 1, 40 do local c = AR.Draw(AR.Rng(s), pool); local has = {}; for _, x in ipairs(c.fighters) do if has[x.id] then twice = twice + 1 end has[x.id] = true end sizes[#c.fighters] = true; if c.top > AR.LOPSIDED then lops = lops + 1 end end')
check('5c cards are seldom lopsided, and come in both sizes', ev('lops') <= 6 and ev('sizes[3]') and ev('sizes[4]'), ev('lops'))
check('5c2 never the same creature twice on a card', ev('twice') == 0)
ex('big = {}; for i = 1, 40 do big[i] = { id = i, name = "c" .. i, hp = 60 * i, atk = 6 + i, keys = {} } end; worst = 1; for s = 1, 40 do local c = AR.Draw(AR.Rng(s), big); local lo, hi = 1e18, 0; for _, x in ipairs(c.fighters) do local v = x.hp * x.atk; if v < lo then lo = v end if v > hi then hi = v end end if hi / lo > worst then worst = hi / lo end end')
check('5c3 a card is of creatures near one another in strength', ev('worst') < 12, ev('worst'))
check('5d too few in the book: no card', ev('AR.Draw(AR.Rng(1), { pool[1], pool[2] })') is None and ev('AR.Draw(AR.Rng(1), nil)') is None)
check('5e exactly three: those three', ev('#AR.Draw(AR.Rng(1), { pool[1], pool[2], pool[3] }).fighters') == 3)

# 6. The purse.
ex('MinimalUIDB.arena = nil; a = AR.Bank()')
check('6a a hundred tokens to begin with', ev('a.purse') == 100 and ev('a.fights') == 0)
ex('c2 = { fighters = { f[10], f[13] }, p = { 0.5, 0.5 }, pay = { 1.9, 1.9 } }; back, bet = AR.Settle(a, c2, 1, 10, { winner = 1 })')
check('6b a win: the stake comes back multiplied', ev('back') == 19 and ev('bet') == 10 and ev('a.purse') == 109 and ev('a.won') == 1 and ev('a.best') == 9)
ex('back, bet = AR.Settle(a, c2, 1, 25, { winner = 2 })')
check('6c a loss: the stake is gone', ev('back') == 0 and ev('a.purse') == 84 and ev('a.fights') == 2 and ev('a.won') == 1)
check('6d the winner\'s wins are kept, whoever you backed', ev('a.champs[10]') == 1 and ev('a.champs[13]') == 1)
ex('a.purse = 30; back, bet = AR.Settle(a, c2, 1, 100, { winner = 2 })')
check('6e a bet is never more than the purse covers', ev('bet') == 25 and ev('a.purse') == 5)
check('6f the bets offered: the largest on the list the purse covers', ev('AR.BetFor(a, 100)') == 5 and ev('AR.BetFor({ purse = 60 }, 100)') == 50 and ev('AR.BetFor({ purse = 60 }, 10)') == 10)
ex('s1 = AR.Stake(a); a.purse = 4; s2 = AR.Stake(a)')
check('6g a purse that can\'t cover the smallest bet is made up to 25, no other', ev('s1') is False and ev('s2') is True and ev('a.purse') == 25)

# 7. Words.
kinds = ['hit', 'spell', 'miss', 'skip', 'tick', 'down', 'stun', 'venom', 'bane', 'plague', 'hex', 'time']
check('7a every step has its line', all(ev('AR.Words({ k = "%s", a = 1, t = 2, dmg = 5, hp = 3 }, set)' % k) != '' for k in kinds))
check('7b with the names and the number', ev('AR.Words({ k = "hit", a = 1, t = 2, dmg = 14 }, set)') == 'Wolf hits Thug for 14.')
check('7c a card\'s tricks in their order, the stun by its own word', ev('AR.Tricks(f[16])[1][2]') == 'Hex' and ev('AR.Tricks(f[16])[2][2]') == 'Sorcery' and ev('AR.Tricks(f[13])[1][2]') == 'Fear' and ev('AR.Tricks({ keys = { stun = true } })[1][2]') == 'Stun')
check('7d a line it says: one you understood, not an emote', ev('AR.Quote(13)') == 'You no take candle!' and ev('AR.Quote(10)') is None and ev('AR.Quote(12)') is None)

# 8. The table.
rt = fresh()
ev, ex = rt.eval, rt.execute
ex('MinimalUIDB.arena = nil; ns.commands.arena(); win = MeniscusArena')
check('8a /men arena opens it with a card dealt', ev('win.shown') and ev('S.state') == 'bet' and ev('#S.card.fighters') in (3, 4))
# the four cards are reachable through the pick: use the state and the module's own calls
check('8b nothing is backed yet: Fight is not to be pressed', ev('S.pick') is None)
ex('AR:Go()')
check('8c pressing it all the same does nothing', ev('S.state') == 'bet' and ev('MinimalUIDB.arena.purse') == 100)
ex('AR:Pick(2)')
check('8d a click on a card backs it', ev('S.pick') == 2)
ex('AR:Pick(9)')
check('8e a card that is not there can\'t be backed', ev('S.pick') == 2)
ex('before = MinimalUIDB.arena.purse; S.bet = 25; AR:Go()')
check('8f Fight: worked out and settled at once', ev('S.state') == 'fight' and ev('MinimalUIDB.arena.fights') == 1
      and ev('MinimalUIDB.arena.purse') == ev('before - 25 + S.back') and ev('S.staked') == 25)
check('8g what came back is the payout, or nothing', ev('S.back') == (round(25 * ev('S.card.pay[2]')) if ev('S.result.winner') == 2 else 0))
ex('AR:Pick(1)')
check('8h no backing another once it has begun', ev('S.pick') == 2)
ex('steps = 0; while S.state == "fight" and steps < 2000 do AR.Tick(nil, 0.42); steps = steps + 1 end')
check('8i shown step by step to its end', ev('S.state') == 'over' and ev('steps') == ev('#S.result.events + 1'), (ev('steps'), ev('#S.result.events')))
ex('purse = MinimalUIDB.arena.purse; AR:Go()')
check('8j Next card: a new card, nothing backed, the purse as it was', ev('S.state') == 'bet' and ev('S.pick') is None and ev('MinimalUIDB.arena.purse') == ev('purse'))
ex('AR:Pick(1); AR:Go(); AR:Go()')
check('8k Skip: straight to the end', ev('S.state') == 'over' and ev('MinimalUIDB.arena.fights') == 2)
ex('AR:Go(); AR:Pick(1); AR:Go(); win:Hide()')
check('8l closed in the middle of a fight: it is over, and settled once', ev('S.state') == 'over' and ev('MinimalUIDB.arena.fights') == 3)
ex('win:Show()')
check('8m opened again: the finished table is still there', ev('S.state') == 'over')
ex('AR:Go(); S.bet = 100; MinimalUIDB.arena.purse = 3; AR:Deal()')
check('8n a purse run dry is made up, and said', ev('MinimalUIDB.arena.purse') == 25 and 'stakes you 25' in ev('PRINTS[#PRINTS]') and ev('S.bet') == 25)
ex('AR.pool = { 1 }; CHANGE()')
check('8o something learned in the bestiary: who can be drawn is worked out anew', ev('AR.pool') is None)

# 11. What the table shows.
rt = fresh()
ev, ex = rt.eval, rt.execute
ex('MinimalUIDB.arena = nil; AR:Open(); win = MeniscusArena; C = AR.Cards; nf = #S.card.fighters')
check('11a a card for each fighter and no more', all(ev('C[%d].shown' % i) == (i <= ev('nf')) for i in range(1, 5)))
check('11b its name, its payout, its number in your set, attack over health',
      all(ev('C[%d].name.text' % i) == ev('S.card.fighters[%d].name' % i) and ev('C[%d].pay.text' % i) == 'x%.1f' % ev('S.card.pay[%d]' % i)
          and ev('C[%d].num.text' % i) == '#%03d' % ev('S.card.fighters[%d].num' % i)
          and ev('C[%d].stats.text' % i) == '%d / %d' % (ev('S.card.fighters[%d].atk' % i), ev('S.card.fighters[%d].hp' % i)) for i in range(1, ev('nf') + 1)))
check('11c full health on every card', all(abs(ev('C[%d].hpFill.w' % i) - ev('C[%d].hpW' % i)) < 0.01 for i in range(1, ev('nf') + 1)))
check('11d before a pick: Fight is dimmed, the line says to click a card', ev('win.go.label') == 'Fight!' and ev('win.go.enabled') is False and ev('win.line.text') == 'Click a card to back it.')
check('11e the purse and the bets on offer', ev('win.purse.text') == '100' and ev('#win.bet.opts.options()') == 5 and ev('win.bet.opts.get()') == 10)
ex('AR:Pick(1)')
check('11f a pick: the card is raised and named yours, Fight can be pressed', ev('C[1].lift') == 8 and ev('C[1].under.text') == 'YOUR PICK' and ev('C[2].under.text') == '' and ev('win.go.enabled') is True)
check('11g and the line says who and for how much', ev('win.line.text') == 'You back ' + ev('S.card.fighters[1].name') + ' for 10.')
ex('AR:Pick(2)')
check('11h another pick takes its place', ev('C[1].lift') == 0 and ev('C[1].under.text') == '' and ev('C[2].under.text') == 'YOUR PICK')
ex('win.bet.opts.set(50)')
check('11i the bet chosen in the list is the bet', ev('S.bet') == 50 and '50' in ev('win.line.text'))
ex('AR:Go()')
check('11j in a fight: the button skips, the bet and the other card are put away', ev('win.go.label') == 'Skip' and ev('win.bet.shown') is False and ev('win.redraw.shown') is False and ev('C[2].lift') == 0)
check('11k the purse on the table is the settled one', ev('win.purse.text') == str(ev('MinimalUIDB.arena.purse')))
check('11k2 the fight\'s own step time is used', ev('S.step') == ev('AR.StepTime(#S.result.events)'))
ex('seen = {}; n = 0; while S.state == "fight" and n < 2000 do local e = S.result.events[S.at]; AR.Tick(nil, 0.42); if e then seen[#seen + 1] = win.line.text end n = n + 1 end')
check('11l every step is said under the cards', ev('#seen') == ev('#S.result.events') and ev('seen[1]') == ev('AR.Words(S.result.events[1], S.card.fighters)'))
w = ev('S.result.winner')
check('11m the winner is raised and called so; the fallen are dimmed and say when', ev('C[%d].under.text' % w) == 'WINNER' and ev('C[%d].alpha' % w) == 1 and ev('C[%d].lift' % w) == 8
      and all(ev('C[%d].alpha' % i) == 0.38 and ev('C[%d].under.text' % i).startswith('Down, round ') for i in range(1, ev('nf') + 1) if i != w))
ex('lastHp = S.card.fighters[S.result.winner].hp; for _, e in ipairs(S.result.events) do if e.hp and e.t == S.result.winner then lastHp = e.hp end end')
check('11n health on the cards is as the fight left it', all(ev('C[%d].hpFill.shown' % i) is False for i in range(1, ev('nf') + 1) if i != w)
      and abs(ev('C[%d].hpFill.w' % w) - ev('C[%d].hpW * lastHp / S.card.fighters[%d].hp' % (w, w))) < 0.01)
won = w == 2
check('11o the last line says what became of the bet', (('comes back as ' + str(ev('S.back'))) in ev('win.line.text')) if won else ('is gone' in ev('win.line.text')))
check('11p then: Next card, and the record in the header', ev('win.go.label') == 'Next card' and ev('win.go.enabled') is True)
ex('MinimalUIDB.arena.purse = 12; AR:Go()')
check('11q a thin purse: only the bets it covers are offered', ev('#win.bet.opts.options()') == 2 and ev('win.bet.opts.get()') == 10)
ex('GameTooltip.lines = nil; C[1].scripts.OnEnter(C[1])')
check('11r a card\'s tooltip: its chance, attack and health and where they come from', 'trial fights' in ev('GameTooltip.lines[1]') and 'Attack | ' in ev('table.concat(GameTooltip.lines, "@")') and 'Health | ' in ev('table.concat(GameTooltip.lines, "@")'))
ex('C[2].scripts.OnClick(C[2])')
check('11s a click on the card itself backs it', ev('S.pick') == 2)
ex('win.redraw.onClick()')
check('11t Another card: a new deal, nothing backed, nothing spent', ev('S.pick') is None and ev('S.state') == 'bet' and ev('MinimalUIDB.arena.purse') == 12)
ex('foils = 0; for s = 1, 30 do AR:Deal(); for i = 1, #S.card.fighters do local f = S.card.fighters[i]; if (C[i].foil == true) ~= (f.rank == "elite" or f.rank == "rare") then foils = -100 end if C[i].foil then foils = foils + 1 end end AR.Tick(nil, 0.1) end')
check('11u a rare or an elite is a foil, nothing else is', ev('foils') > 0, ev('foils'))
ex('s1 = AR.Seed(); s2 = AR.Seed()')
check('11v two seeds asked for in one instant differ', ev('s1') != ev('s2'))
ex('MinimalUIDB.arena.purse = 100; AR:Deal(); AR:Pick(1); AR:Go(); AR:Go(); wn = S.result.winner; nf = #S.card.fighters; lastHp = S.card.fighters[wn].hp; for _, e in ipairs(S.result.events) do if e.hp and e.t == wn then lastHp = e.hp end end')
check('11w skipped: the table is as the whole fight left it', ev('C[wn].under.text') == 'WINNER' and abs(ev('C[wn].hpFill.w') - ev('C[wn].hpW * lastHp / S.card.fighters[wn].hp')) < 0.01
      and all(ev('C[%d].under.text' % i).startswith('Down, round ') for i in range(1, ev('nf') + 1) if i != ev('wn')))
ex('wins, losses, okL = 0, 0, true; for s = 1, 80 do MinimalUIDB.arena.purse = 100; AR:Deal(); AR:Pick(1); AR:Go(); AR:Go(); local t = win.line.text; if S.result.winner == 1 then wins = wins + 1; if not (t:find("wins! Your 10 comes back as " .. S.back, 1, true) and S.back > 10) then okL = false end else losses = losses + 1; if not (t:find("is gone", 1, true) and S.back == 0) then okL = false end end end')
check('11x over eighty fights: a win says what came back, a loss that the stake is gone', ev('okL') and ev('wins') > 5 and ev('losses') > 5, (ev('wins'), ev('losses')))

# 9. A book too small, a window that can't be made, the module off.
rt = fresh('MinimalUIDB.bestiary = { [10] = MinimalUIDB.bestiary[10], [11] = MinimalUIDB.bestiary[11] }')
ev, ex = rt.eval, rt.execute
ex('AR:Open()')
check('9a two creatures: no card, no error', ev('MeniscusArena.shown') and ev('S.state') == 'empty' and ev('S.card') is None)
ex('AR:Go()')
check('9b and the button deals nothing', ev('S.state') == 'empty')
rt = fresh('SHELL_BROKEN = true')
ev, ex = rt.eval, rt.execute
ex('AR:Open(); AR:Open()')
check('9c a window that can\'t be made: said, on record, no error', 'no shell' in ev('MinimalUIDB.arenafail') and 'could not be set up' in ev('PRINTS[#PRINTS]'))
rt = fresh()
ev, ex = rt.eval, rt.execute
ex('AR.db = nil; AR:Open()')
check('9d switched off: it says so', ev('MeniscusArena') is None and 'switched off' in ev('PRINTS[#PRINTS]'))

# 10. Where it is reached from.
check('10a the file is loaded, after the bestiary', 'Bestiary.lua\nArena.lua\n' in read('Meniscus.toc'))
check('10b the docks know the window', 'MeniscusArena = "center"' in read('Windows.lua'))
check('10c a help line for the command', '"/men arena  ' in read('Panel.lua'))
b = read('Bestiary.lua')
check('10d a pill on the bestiary, where the arena is on', 'ns.Pill(w, "Arena", function() w:Hide(); pcall(AR.Open, AR) end, opts)' in b and 'if here == "bestiary" and AR and AR.db and AR.Open then' in b)
check('10e nothing between THE FIGHT and THE WINDOW makes a frame', 'CreateFrame' not in SRC[SRC.index('-- ── THE FIGHT'):SRC.index('-- ── THE WINDOW')])

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
