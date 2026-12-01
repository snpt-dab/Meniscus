"""The character sheet's stat rows in a fight, tried outside the game.

Reported (0.1.801, with a screenshot): in a fight the sheet read
"Speed 1.9130001068115", "Crit chance 5.4306998252869", and each long
figure pushed its label down to dots; Damage, Bonus damage and Mana regen
were gone. In a fight the player's own figures are hidden values: nothing
of ours may add, compare or format them, and SetText writes one out in
full. The game's SetFormattedText takes them and rounds.

The stand-in keeps those rules: a hidden number is a thing that errors on
any sum or comparison, `string.format` refuses it, SetText writes it with
thirteen places, SetFormattedText writes it through the pattern.

    PYTHONPATH=<folder with lupa> python dist/tests/sheet_fight.py [-v] [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Character.lua'), encoding='utf-8').read()

def cut(a, b):
    i = SRC.index(a)
    return SRC[i:SRC.index(b, i)]
CHUNK = (cut('local function secret(v)', '-- ── ')            # the small helpers
         + cut('local DIM, BODY =', 'local RESISTS = {')     # tooltips and statsData
         + '\nSTATS = statsData\nSETVALUE = setValue\n')

HEAD = r'''
HID = setmetatable({}, { __mode = "k" })
local rawtype, rawformat = type, string.format
function hide(v) local h = {} HID[h] = v return h end
function issecretvalue(v) return HID[v] ~= nil end
function type(v) if HID[v] ~= nil then return "number" end return rawtype(v) end
string.format = function(p, ...)
  for i = 1, select("#", ...) do
    if HID[(select(i, ...))] ~= nil then error("a hidden value given to string.format", 2) end
  end
  return rawformat(p, ...)
end
FIGHT = false
NUM = { ap = { 80, 18, 0 }, dmg = { 31.4, 47.9, 0, 0 }, speed = { 1.9130001068115 },
        crit = 5.4306998252869, hit = 2, rspeed = { 0, 0, 0 }, rap = { 0, 0, 0 }, rcrit = 0,
        sd = { 0, 12, 40, 12, 12, 12, 12 }, heal = 1, sc = { 0, 3.5, 4.25, 3.5, 3.5, 3.5, 3.5 }, shit = 0,
        regen = { 2.6, 1.1 }, armor = { 700, 882, 0, 182, 0 }, def = { 75, 0 },
        dodge = 5.390700340271, parry = 0, block = 4.8000001907349, mana = 300 }
-- What the game hands out: plain out of a fight, hidden in one.
local function out(...)
  if not FIGHT then return ... end
  local t = { ... }
  for i = 1, select("#", ...) do t[i] = hide(t[i]) end
  return unpack(t, 1, select("#", ...))
end
function UnitAttackPower() return out(unpack(NUM.ap)) end
function UnitDamage() return out(unpack(NUM.dmg)) end
function UnitAttackSpeed() return out(unpack(NUM.speed)) end
function GetCritChance() return out(NUM.crit) end
function GetHitModifier() return out(NUM.hit) end
function UnitRangedDamage() return out(unpack(NUM.rspeed)) end
function UnitRangedAttackPower() return out(unpack(NUM.rap)) end
function GetRangedCritChance() return out(NUM.rcrit) end
function UnitPowerMax() return NUM.mana end
function GetSpellBonusDamage(s) return out(NUM.sd[s]) end
function GetSpellBonusHealing() return out(NUM.heal) end
function GetSpellCritChance(s) return out(NUM.sc[s]) end
function GetSpellHitModifier() return out(NUM.shit) end
function GetManaRegen() return out(unpack(NUM.regen)) end
function UnitArmor() return out(unpack(NUM.armor)) end
function UnitDefense() return unpack(NUM.def) end
function GetDodgeChance() return out(NUM.dodge) end
function GetParryChance() return out(NUM.parry) end
function GetBlockChance() return out(NUM.block) end
function UnitLevel() return 15 end
MinimalUIDB = {}
ns = { Call = function(f, ...) if not f then return end local r = { pcall(f, ...) } if r[1] then return unpack(r, 2, 8) end end }
T = { textDim = { 0.5, 0.5, 0.5 }, text = { 1, 1, 1 } }
RED, GREEN = { 1, 0, 0 }, { 0, 1, 0 }
C = { db = { collapsed = {} }, Refresh = function() end }
REFUSE = false   -- the game refusing the formatted write (it should not)
local function fontString()
  local fs = {}
  function fs:SetText(v)
    if HID[v] ~= nil then self.text = rawformat("%.13g", HID[v]) else self.text = tostring(v) end
  end
  function fs:SetFormattedText(p, ...)
    if REFUSE then error("refused") end
    local t = { ... }
    for i = 1, select("#", ...) do if HID[t[i]] ~= nil then t[i] = HID[t[i]] end end
    self.text = rawformat(p, unpack(t, 1, select("#", ...)))
  end
  return fs
end
-- The sheet as drawn: "Section/Label" -> text, and which values are dim.
function sheet()
  local ok, d = pcall(STATS, "player")
  if not ok then return nil, tostring(d) end
  local drawn, dim, order, sec = {}, {}, {}, "?"
  local function draw(s)
    local fs = fontString()
    if SETVALUE then SETVALUE(fs, s) else fs:SetText(s.value) end
    local k = sec .. "/" .. s.label
    drawn[k], dim[k], order[#order + 1] = fs.text, s.color == T.textDim, k
  end
  for _, row in ipairs(d) do
    if row.kind == "header" then sec = row.text
    elseif row.kind == "pair" then draw(row.a) if row.b then draw(row.b) end end
  end
  return drawn, dim, order
end
'''

lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute(HEAD)
lua.execute('local T, C, call = T, C, ns.Call\n' + CHUNK)
fails, n = [], [0]

def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' (' + str(extra) + ')') if extra and not ok else ''))

def sheet():
    r = lua.eval('sheet()')
    if r[0] is None:
        return None, r[1], []
    return dict(r[0]), dict(r[1]), [r[2][i] for i in range(1, len(r[2]) + 1)]

def long_ones(drawn):
    import re
    return {k: v for k, v in drawn.items() if re.search(r'\.\d{3,}', v)}

# 1. Out of a fight: the sheet as it always was.
before, dimB, orderB = sheet()
check('out of a fight: it draws', before is not None, dimB)
check('out of a fight: attack power is the sum', before.get('Melee/Attack power') == '98', before)
check('out of a fight: damage, speed, crit, hit',
      (before.get('Melee/Damage'), before.get('Melee/Speed'), before.get('Melee/Crit chance'), before.get('Melee/Hit'))
      == ('31 - 47', '1.91', '5.43%', '+2%'), before)
check('out of a fight: the highest school', before.get('Spell/Bonus damage') == '40' and before.get('Spell/Crit chance') == '4.25%', before)
check('out of a fight: mana regen', before.get('Spell/Mana regen') == '13 / 5s', before)
check('out of a fight: no parry row at nothing, no ranged rows', 'Defense/Parry' not in before and not any(k.startswith('Ranged/') for k in before), orderB)
check('out of a fight: nothing dim', not any(dimB.values()))

# 2. THE REPORT: the same numbers, in a fight.
lua.execute('FIGHT = true')
fight, dimF, orderF = sheet()
check('in a fight: it draws', fight is not None, dimF)
check('in a fight: no figure runs past two places', fight is not None and long_ones(fight) == {}, fight and long_ones(fight))
check('in a fight: the same rows, in the same order', orderF == orderB, (orderB, orderF))
check('in a fight: every row reads as before it', fight == before, {k: (before.get(k), (fight or {}).get(k)) for k in before if (fight or {}).get(k) != before.get(k)})
check('in a fight: only the two kept figures are dim', sorted(k for k, v in dimF.items() if v) == ['Melee/Attack power', 'Spell/Mana regen'], dimF)

# 3. Numbers move during the fight: what the game can write is live.
lua.execute('NUM.crit = 9.126 NUM.speed = { 1.4449 } NUM.dodge = 11.005 NUM.armor[2] = 1200 NUM.sd[3] = 55 NUM.dmg = { 40.2, 61.8, 0, 0 } NUM.ap = { 80, 60, 0 }')
moved, dimM, _ = sheet()
check('moved: crit, speed, dodge, armor, damage are the new ones',
      (moved.get('Melee/Crit chance'), moved.get('Melee/Speed'), moved.get('Defense/Dodge'), moved.get('Defense/Armor'), moved.get('Melee/Damage'))
      == ('9.13%', '1.44', '11.01%', '1200', '40 - 61'), moved)
check('moved: spell damage follows the school that was highest', moved.get('Spell/Bonus damage') == '55', moved)
check('moved: attack power is the kept one, and dim', moved.get('Melee/Attack power') == '98' and dimM.get('Melee/Attack power'), moved)

# 4. The fight ends: the sum again, nothing dim.
lua.execute('FIGHT = false')
after, dimA, _ = sheet()
check('after: attack power is the new sum, lit', after.get('Melee/Attack power') == '140' and not any(dimA.values()), (after, dimA))

# 5. A sheet first opened in a fight (nothing kept): still short figures, no error.
lua.execute('FIGHT = true')
lua.execute('local T, C, call = T, C, ns.Call\n' + CHUNK)   # a fresh load: nothing kept
cold, dimC, orderC = sheet()
check('cold: it draws', cold is not None, dimC)
check('cold: no figure runs past two places', cold is not None and long_ones(cold) == {}, cold and long_ones(cold))
check('cold: the rows the game can write are there',
      cold is not None and all(k in cold for k in ('Melee/Attack power', 'Melee/Damage', 'Melee/Speed', 'Melee/Crit chance', 'Defense/Armor', 'Defense/Dodge', 'Defense/Block')), orderC)
check('cold: no kept figure is made up', cold is not None and 'Spell/Mana regen' not in cold and 'Spell/Bonus damage' not in cold, orderC)

# 6. Should the game refuse the formatted write: no error, the old look.
lua.execute('REFUSE = true')
ref, e, _ = sheet()
check('refused: it still draws', ref is not None, e)
lua.execute('REFUSE = false FIGHT = false')

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
