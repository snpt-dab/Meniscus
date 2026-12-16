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
         + cut('-- What an attribute is worth', 'local function updateResists')   # the five attributes (0.1.901)
         + '\nSTATS = statsData\nSETVALUE = setValue\nKEPTTIP = keptTip\nSTATTIP = statTip\nUPATTRS = updateAttrs\n')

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
  function fs:SetTextColor(r, g, b) self.col = { r, g, b } end
  return fs
end
-- (0.1.901) The five attributes, and a tooltip that writes down its lines.
-- UnitStat: stat, effective, bonus, penalty. The FIRST value is not the
-- base (0.1.1042; this stand-in gave the base there, as our code read it):
-- the game's own tooltip writes the base as stat - bonus - penalty, and in
-- the player's picture stat and effective were both 50 with a bonus of 10.
STAT = { { 25, 25, 5, 0 }, { 28, 28, 0, -2 }, { 52, 52, 12, 0 }, { 15, 15, 0, 0 }, { 21, 21, 3, 0 } }
UNITS = { player = true }
function UnitStat(unit, i)
  if unit == "player" then return out(unpack(STAT[i])) end
  if unit == "target" then return hide(60), hide(66), hide(6), hide(0) end
end
function GetAttackPowerForStat(i, eff) return eff * 2 end          -- (a hidden figure handed in would raise)
function GetCritChanceFromStat(i, eff) return eff / 2000 end
function GetDodgeChanceFromAttribute() return 0.031 end
function GetSpellCritChanceFromStat(i, eff) return eff / 3000 end
function GetHealthRegenFromSpirit() return 1.2 end
function GetManaRegenFromSpirit() return 2.0 end
HEALTH_PER_STAMINA, MANA_PER_INTELLECT = 10, 15
function GetInventoryItemLink() return nil end
TIP = { lines = {} }
local function word(v) if HID[v] ~= nil then return "<hidden>" end return tostring(v) end
-- As the game's: SetText begins the tooltip anew; a double line asked for
-- on an empty tooltip IS its first row (name left, `right` on the right,
-- both in the heading type). NOROW: a game that will not take a hidden
-- figure as a row's right half (not known of the real one).
NOROW = false
function TIP:ClearLines() self.lines, self.title, self.right, self.headCol, self.rightCol = {}, nil, nil, nil, nil end
function TIP:SetText(t, r, g, b) self:ClearLines() self.title = word(t) self.headCol = { r, g, b } end
function TIP:AddLine(t, r, g, b) self.lines[#self.lines + 1] = word(t) .. ((r == 0.6 and g == 0.6) and " (dim)" or "") end
function TIP:AddDoubleLine(l, r, lr, lg, lb, rr, rg, rb)
  if NOROW and HID[r] ~= nil then error("a hidden value is not taken here") end
  if self.title == nil and #self.lines == 0 then
    self.title, self.right, self.headCol, self.rightCol = word(l), word(r), { lr, lg, lb }, { rr, rg, rb }
  else
    self.lines[#self.lines + 1] = word(l) .. "=" .. word(r)
  end
end
function tipTitle() return tostring(TIP.title) .. (TIP.right and (" | " .. TIP.right) or "") end
function tipOf(section, label)
  TIP:ClearLines()
  local ok, d = pcall(STATS, "player")
  if not ok then return "ERROR " .. tostring(d) end
  local sec, hit = "?", nil
  local function look(s) if s and sec == section and s.label == label then hit = s end end
  for _, row in ipairs(d) do
    if row.kind == "header" then sec = row.text elseif row.kind == "pair" then look(row.a) look(row.b) end
  end
  if not hit then return "NO ROW" end
  local ok2, e = pcall(hit.tooltip, TIP)
  if not ok2 then return "ERROR " .. tostring(e) end
  return tipTitle() .. " / " .. table.concat(TIP.lines, " ~ ")
end
function newCard()
  local c = { attrs = {}, corners = {}, radarScale = fontString(), set = {},
              radar = { gear = {}, raw = {}, e = {}, b = {}, g = {}, f = {}, v = { {}, {}, {} }, layers = { 1, 2, 3 }, drawn = 0, shapes = {} } }
  c.radar.draw = function() c.radar.drawn = c.radar.drawn + 1 end
  function c.radar.shapes:Hide() self.shown = false end
  function c.radar.shapes:Show() self.shown = true end
  function c.setAttrs(on) c.set[#c.set + 1] = on end
  for i = 1, 5 do
    local t = { value = fontString() }
    function t:SetShown(v) self.shown = v end
    c.attrs[i], c.corners[i] = t, { value = fontString() }
  end
  return c
end
-- A tile's tooltip from the facts down, as both tiles write it.
function attrTip(unit, i, tile)
  TIP:ClearLines()
  TIP.title = "(a tile)"
  local ok, e = pcall(function()
    local base, pos, neg, fx, kept = C.AttrFacts(unit, i, tile.base, tile.eff, tile.pos, tile.neg)
    C.AttrLines(TIP, base, pos, neg)
    C.AttrTail(TIP, fx, kept, 1, 1, 1)
  end)
  if not ok then return "ERROR " .. tostring(e) end
  return table.concat(TIP.lines, " ~ ")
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

# 7. (0.1.901) THE REPORT: "on mouseover, the stat cards no longer read the
# effects of the stat. after combat the effects return".
NOTE = ' ~   ~ As it stood when the fight began: the game hides these figures in a fight. (dim)'
ev = lua.eval
lua.execute('local T, C, call = T, C, ns.Call\n' + CHUNK)   # a fresh load: nothing kept
lua.execute('NUM.crit = 5.4306998252869 NUM.speed = { 1.9130001068115 } NUM.dodge = 5.390700340271 NUM.armor[2] = 882 NUM.sd[3] = 40 NUM.dmg = { 31.4, 47.9, 0, 0 } NUM.ap = { 80, 18, 0 }')
ROWS = [('Melee', 'Attack power'), ('Melee', 'Damage'), ('Melee', 'Speed'), ('Melee', 'Crit chance'), ('Melee', 'Hit'), ('Spell', 'Bonus damage'),
        ('Spell', 'Bonus healing'), ('Spell', 'Crit chance'), ('Spell', 'Mana regen'), ('Defense', 'Armor'), ('Defense', 'Defense'), ('Defense', 'Dodge'), ('Defense', 'Block')]
def tips():
    return {k: ev('tipOf("%s", "%s")' % k) for k in ROWS}
out0 = tips()
check('tips, out of a fight: every row has one, none raises', not [k for k, v in out0.items() if v.startswith(('ERROR', 'NO ROW'))], out0)
check('tips, out of a fight: attack power says what it gives and where it comes from',
      out0[('Melee', 'Attack power')] == 'Melee attack power / Adds 7.0 damage per second to your melee attacks. ~   ~ Base=80 ~ From gear and buffs=+18', out0[('Melee', 'Attack power')])
check('tips, out of a fight: damage per second, armor\'s share, the schools',
      'Damage per second=20.7' in out0[('Melee', 'Damage')] and out0[('Defense', 'Armor')].startswith('Armor | 882 / Takes ')
      and 'Against level 18=' in out0[('Defense', 'Armor')] and 'Base=700' in out0[('Defense', 'Armor')] and 'Fire=40' in out0[('Spell', 'Bonus damage')]
      and 'While casting=5 / 5s' in out0[('Spell', 'Mana regen')], out0)
check('tips, out of a fight: no note about a fight anywhere', not [k for k, v in out0.items() if 'fight' in v], out0)
lua.execute('FIGHT = true')
in1 = tips()
check('tips, in a fight: none raises, every row still there', not [k for k, v in in1.items() if v.startswith(('ERROR', 'NO ROW'))], in1)
RICH = [('Melee', 'Attack power'), ('Melee', 'Damage'), ('Spell', 'Bonus damage'), ('Spell', 'Crit chance'), ('Spell', 'Mana regen'), ('Defense', 'Armor')]
check('tips, in a fight: a row whose lines are sums reads as before the fight, with the note',
      not [k for k in RICH if in1[k] != out0[k] + NOTE], {k: in1[k] for k in RICH if in1[k] != out0[k] + NOTE})
check('tips, in a fight: a row that loses nothing has no note', not [k for k in ROWS if k not in RICH and in1[k] != out0[k]],
      {k: in1[k] for k in ROWS if k not in RICH and in1[k] != out0[k]})
check('tips, in a fight: mana regen has the one note, not two', in1[('Spell', 'Mana regen')].count('fight') == 2 and "can't be worked out" not in in1[('Spell', 'Mana regen')], in1[('Spell', 'Mana regen')])
lua.execute('NUM.ap = { 80, 60, 0 } NUM.dmg = { 40.2, 61.8, 0, 0 } NUM.armor[2] = 1200')
in2 = tips()
check('tips, figures move in the fight: the tooltip is still the one from before it, and says so', in2 == in1, {k: in2[k] for k in ROWS if in2[k] != in1[k]})
in3 = tips()
check('tips, looked at again and again: the note is there once', all(v.count('As it stood') <= 1 for v in in3.values()) and in3 == in1)
lua.execute('FIGHT = false')
out1 = tips()
check('tips, after the fight: worked out anew from the new figures, no note',
      out1[('Melee', 'Attack power')] == 'Melee attack power / Adds 10.0 damage per second to your melee attacks. ~   ~ Base=80 ~ From gear and buffs=+60'
      and out1[('Defense', 'Armor')].startswith('Armor | 1200 / ') and 'Damage per second=26.7' in out1[('Melee', 'Damage')] and not [k for k, v in out1.items() if 'fight' in v], out1)
lua.execute('FIGHT = true')
in4 = tips()
check('tips, the next fight: by the reading before THAT fight', in4[('Melee', 'Attack power')] == out1[('Melee', 'Attack power')] + NOTE
      and in4[('Defense', 'Armor')] == out1[('Defense', 'Armor')] + NOTE, in4)
lua.execute('FIGHT = false')
check('tips: what a fight shows is never kept as the reading before one', tips() == out1)
# first opened in a fight: nothing kept, nothing made up
lua.execute('FIGHT = true')
lua.execute('local T, C, call = T, C, ns.Call\n' + CHUNK)
cold = {k: ev('tipOf("%s", "%s")' % k) for k in ROWS if k != ('Spell', 'Mana regen') and k != ('Spell', 'Bonus damage')}
check('tips, first opened in a fight: none raises, no note, no figure made up',
      not [k for k, v in cold.items() if v.startswith('ERROR') or 'As it stood' in v or 'Base=' in v], cold)
check('tips, first opened in a fight: attack power is its title alone, as it was', cold[('Melee', 'Attack power')] == 'Melee attack power / ', cold[('Melee', 'Attack power')])
lua.execute('FIGHT = false')
# a pet's rows are not kept; a title's figure is not part of its name
lua.execute('''
A1 = STATTIP("Armor  882", { "one", "two", "three" })
A2 = STATTIP("Armor", { "one" })
P1 = STATTIP("Petrow", { "one", "two" })
P2 = STATTIP("Petrow", { "one" })
''')
check('kept by its title less the figure at its end', ev('KEPTTIP("player", A1, false) == A1') and ev('KEPTTIP("player", A2, true) ~= A2 and KEPTTIP("player", A2, true) ~= A1'))
ev('KEPTTIP("player", A2, true)(TIP)')
check('... and the kept one keeps its own title, name left and figure right', ev('tipTitle()') == 'Armor | 882', ev('tipTitle()'))
check('... made once, not at every look', ev('KEPTTIP("player", A2, true) == KEPTTIP("player", A2, true)'))
ev('A1(TIP)')
lua.execute('A1(TIP)')
check('... and the tooltip it was kept from is left as it was made', ev('#TIP.lines') == 3 and 'As it stood' not in ' '.join(ev('TIP.lines').values()))
check('a pet\'s row is never kept: another pet could be out', ev('KEPTTIP("pet", P1, false) == P1') and ev('KEPTTIP("pet", P2, true) == P2'))
check('a tooltip not made by the sheet\'s own maker is handed back', ev('(function() local f = function() end return KEPTTIP("player", f, true) == f end)()') and ev('KEPTTIP("player", nil, true)') is None)
check('a kept one with no more to say is not shown', ev('(function() KEPTTIP("player", A2, false) return KEPTTIP("player", A2, true) == A2 end)()'))
check('... while the same row of your own is', ev('(function() KEPTTIP("player", P1, false) return KEPTTIP("player", P2, true) ~= P2 end)()'))
# mana regen with nothing more kept than a fight shows: its own note stays
lua.execute('local T, C, call = T, C, ns.Call\n' + CHUNK)
lua.execute('NUM.regen = { 2.6 }')
r0 = ev('tipOf("Spell", "Mana regen")')
lua.execute('FIGHT = true')
r1 = ev('tipOf("Spell", "Mana regen")')
lua.execute('FIGHT = false NUM.regen = { 2.6, 1.1 }')
check('mana regen with no line to lose: the figure\'s own note in a fight, as before',
      'fight' not in r0 and r1 == r0 + " ~ The figure from before the fight: it can't be worked out in one.", (r0, r1))

# 8. (0.1.901) The five attributes.
lua.execute('local T, C, call = T, C, ns.Call\n' + CHUNK)
lua.execute('CARD = newCard() UPATTRS(CARD, "player")')
def tile(i): return ev('attrTip("player", %d, CARD.attrs[%d])' % (i, i))
def vals(): return [ev('CARD.attrs[%d].value.text' % i) for i in range(1, 6)]
STR0, AGI0, STA0 = tile(1), tile(2), tile(3)
check('attributes, out of a fight: the tile and what it gives', vals() == ['25', '28', '52', '15', '21'] and STR0 == 'Base=20 ~ Bonus=+5 ~   ~ Attack power=+50', (vals(), STR0))
check('... agility: its penalty, and every line of what it gives',
      AGI0 == 'Base=30 ~ Penalty=-2 ~   ~ Attack power=+56 ~ Crit chance=+1.40% ~ Dodge chance=+3.10%', AGI0)
check('... no note about a fight', 'fight' not in STR0 + AGI0 + STA0)
check('... the graph is drawn, and each corner knows base, gear and buffs', ev('CARD.radar.shapes.shown') is True and ev('CARD.corners[1].bare') == 20 and ev('CARD.corners[1].buff') == 5)
col0 = [list(ev('CARD.attrs[%d].value.col' % i).values()) for i in (1, 2, 4)]
lua.execute('FIGHT = true STAT[1] = { 45, 45, 25, 0 } UPATTRS(CARD, "player")')
check('attributes, in a fight: the tile\'s own figure is the live one, written by the game', vals() == ['45', '28', '52', '15', '21'], vals())
check('attributes, in a fight: the live figures are hidden from us', ev('issecretvalue(CARD.attrs[1].eff)') is True)
check('attributes, in a fight: the tooltip reads as before the fight, with the note',
      tile(1) == STR0 + NOTE and tile(2) == AGI0 + NOTE and tile(3) == STA0 + NOTE, (tile(1), tile(2)))
check('attributes, in a fight: raised green, lowered red, as before it', [list(ev('CARD.attrs[%d].value.col' % i).values()) for i in (1, 2, 4)] == col0 and col0[0] != col0[1] != col0[2])
check('attributes, in a fight: the graph stays, by the figures of before', ev('CARD.radar.shapes.shown') is True and ev('CARD.corners[1].bare') == 20 and ev('CARD.corners[1].buff') == 5
      and ev('CARD.corners[1].value.text') == '45' and ev('issecretvalue(CARD.radar.raw[1])') is True)
check('attributes, in a fight: the card is not taken for one with no attributes', list(ev('CARD.set').values())[-1] is True and ev('CARD.attrs[1].shown') is True)
check('attributes, in a fight: someone else\'s hidden figures get nothing of yours',
      ev('attrTip("target", 1, { base = hide(60), eff = hide(66), pos = hide(6), neg = hide(0) })') == '', ev('attrTip("target", 1, { base = hide(60), eff = hide(66), pos = hide(6), neg = hide(0) })'))
check('attributes: a tile with no figure at all has no kept one either', ev('C.AttrKept("player", 1, nil)') is None and ev('C.AttrKept("player", 1, 25)') is None)
lua.execute('C.KeepAttrs()')
check('attributes: a reading taken in the fight keeps nothing and loses nothing', tile(1) == STR0 + NOTE)
lua.execute('''
local real = UnitStat
function UnitStat(unit, i) local b, e, p, n = unpack(STAT[i]) return b, e, hide(p), hide(n) end
C.KeepAttrs()
UnitStat = real
''')
check('attributes: a reading with only some of the four plain is not kept over a whole one', tile(1) == STR0 + NOTE, tile(1))
lua.execute('FIGHT = false UPATTRS(CARD, "player")')
check('attributes, after the fight: worked out anew, no note', tile(1) == 'Base=20 ~ Bonus=+25 ~   ~ Attack power=+90' and ev('CARD.corners[1].buff') == 25, tile(1))
lua.execute('FIGHT = true UPATTRS(CARD, "player")')
check('attributes, the next fight: by the reading before THAT fight', tile(1) == 'Base=20 ~ Bonus=+25 ~   ~ Attack power=+90' + NOTE, tile(1))
# the reading taken as a fight begins, the sheet never opened
lua.execute('FIGHT = false')
lua.execute('local T, C, call = T, C, ns.Call\n' + CHUNK)
lua.execute('C.KeepAttrs() FIGHT = true CARD = newCard() UPATTRS(CARD, "player")')
check('attributes: the sheet first opened in a fight goes by the reading taken as the fight began', tile(1) == 'Base=20 ~ Bonus=+25 ~   ~ Attack power=+90' + NOTE
      and ev('CARD.radar.shapes.shown') is True, tile(1))
# nothing ever read
lua.execute('local T, C, call = T, C, ns.Call\n' + CHUNK)
lua.execute('CARD = newCard() UPATTRS(CARD, "player")')
check('attributes, nothing ever read: no error, no note, nothing made up, no shapes', tile(1) == '' and ev('CARD.radar.shapes.shown') is False and vals()[0] == '45', (tile(1), vals()))
lua.execute('FIGHT = false')
check('the tiles and the graph\'s corners both go by the kept facts', SRC.count('C.AttrFacts(self.unit or "player", self.index or i,') == 2
      and SRC.count('C.AttrTail(GameTooltip, fx, kept, a[3][1], a[3][2], a[3][3])') == 2 and 'pcall(attrEffects, self.index' not in SRC)
check('a reading of the five is taken as a fight begins and ends', '        pcall(statsData, "player")\n        pcall(C.KeepAttrs)\n' in SRC)

# 9. (0.1.1040) The top row: the name on the left, the figure on the right.
lua.execute('local T, C, call = T, C, ns.Call\n' + CHUNK)
lua.execute('MinimalUIDB = {} FIGHT = false NOROW = false')
def head(args):
    lua.execute('TIP:ClearLines() TIP:AddLine("left over") HOW = C.TipHead(TIP, %s)' % args)
    return (ev('HOW'), ev('tipTitle()'), ev('#TIP.lines'))
check('top row: name left, figure right, no row under it', head('"Spirit", "50", 0.7, 0.5, 1') == ('row', 'Spirit | 50', 0), head('"Spirit", "50", 0.7, 0.5, 1'))
check('... the name in the colour given, the figure white', list(ev('TIP.headCol').values()) == [0.7, 0.5, 1] and list(ev('TIP.rightCol').values()) == [1, 1, 1])
check('... no colour given: white', head('"Armor", "882"')[1] == 'Armor | 882' and list(ev('TIP.headCol').values()) == [1, 1, 1])
check('... what was on the tooltip before is gone', ev('#TIP.lines') == 0)
check('top row: no figure, the name alone', head('"Spirit", nil, 0.7, 0.5, 1') == ('name', 'Spirit', 0) and list(ev('TIP.headCol').values()) == [0.7, 0.5, 1], head('"Spirit", nil, 0.7, 0.5, 1'))
check('... a plain figure taken leaves no record', ev('MinimalUIDB.tiphead') is None)
check('top row: a hidden figure goes to the game as it is, on the name\'s row', head('"Spirit", hide(50), 1, 1, 1') == ('row', 'Spirit | <hidden>', 0), head('"Spirit", hide(50), 1, 1, 1'))
check('... and is counted', ev('MinimalUIDB.tiphead["a hidden figure: on the name\'s row"]') == 2, ev('MinimalUIDB.tiphead'))
lua.execute('NOROW = true')
check('top row, a game that will not take a hidden figure there: two rows, as it was', head('"Spirit", hide(50), 0.7, 0.5, 1') == ('two', 'Spirit', 1)
      and ev('TIP.lines[1]') == '<hidden>' and list(ev('TIP.headCol').values()) == [0.7, 0.5, 1], (head('"Spirit", hide(50), 0.7, 0.5, 1'), ev('TIP.lines[1]')))
check('... counted under its own words', ev('MinimalUIDB.tiphead["a hidden figure: not taken on the name\'s row, two rows as before"]') == 2, ev('MinimalUIDB.tiphead'))
check('... a plain figure is still one row there', head('"Spirit", "50"') == ('row', 'Spirit | 50', 0))
lua.execute('NOROW = false MinimalUIDB = nil')
check('top row: no saved table yet, no error', head('"Spirit", hide(50)') == ('row', 'Spirit | <hidden>', 0))
lua.execute('MinimalUIDB = {}')
lua.execute('TIP:ClearLines() STATTIP("Armor  882", { "one" })(TIP)')
check('a row\'s tooltip whose title ends in its figure: name left, figure right', ev('tipTitle()') == 'Armor | 882' and ev('#TIP.lines') == 1, ev('tipTitle()'))
lua.execute('TIP:ClearLines() STATTIP("Melee attack power", { "one" })(TIP)')
check('... a title with no figure is the title', ev('tipTitle()') == 'Melee attack power' and ev('#TIP.lines') == 1, ev('tipTitle()'))
lua.execute('TIP:ClearLines() STATTIP("Against level 18", { "one" })(TIP)')
check('... a number that is part of the name stays in it', ev('tipTitle()') == 'Against level 18', ev('tipTitle()'))
lua.execute('TIP:ClearLines() STATTIP("Speed  1.91", {})(TIP)')
check('... a figure with a point', ev('tipTitle()') == 'Speed | 1.91', ev('tipTitle()'))
check('the tiles, the graph\'s corners and the resistances all write their top row so',
      SRC.count('C.TipHead(GameTooltip, a[2], fmt(self.eff, "%d"), a[3][1], a[3][2], a[3][3])') == 2
      and SRC.count('_NAME"] or (r[2] .. " Resistance")), fmt(self.value, "%d"), r[3][1], r[3][2], r[3][3])') == 1
      and 'AddLine(fmt(self.eff' not in SRC and 'AddLine(fmt(self.value' not in SRC)
check('... and each note of a tile comes after its top row', SRC.count('a[3][1], a[3][2], a[3][3])   -- (0.1.1040) name and figure on one row\n            if self.unknown then') == 2)

# 10. (0.1.1042) The base: what it is, and when it is worth a line.
lua.execute('local T, C, call = T, C, ns.Call\n' + CHUNK)
lua.execute('FIGHT = false STAT[5] = { 50, 50, 10, 0 } CARD = newCard() UPATTRS(CARD, "player")')
check('the picture: Spirit 50 with a bonus of 10 has a base of 40, not 50', tile(5).startswith('Base=40 ~ Bonus=+10') and ev('CARD.attrs[5].base') == 40, tile(5))
check('... and the graph\'s corner agrees', ev('CARD.corners[5].bare') == 40)
check('an attribute with nothing added or taken: no Base line (it is the top row\'s figure again)', tile(4) == '' or not tile(4).startswith('Base'), tile(4))
check('... its figure is still on the tile, and its base still known', vals()[3] == '15' and ev('CARD.attrs[4].base') == 15)
check('a penalty alone: the base and the penalty', tile(2).startswith('Base=30 ~ Penalty=-2'), tile(2))
check('the base by the game\'s own sum', ev('C.AttrBase(50, 10, 0)') == 40 and ev('C.AttrBase(28, 0, -2)') == 30 and ev('C.AttrBase(15, 0, 0)') == 15)
check('... never under nothing, and nothing where a part can\'t be read', ev('C.AttrBase(5, 10, 0)') == 0 and ev('C.AttrBase(hide(50), 10, 0)') is None
      and ev('C.AttrBase(50, hide(10), 0)') is None and ev('C.AttrBase(50, 10, nil)') is None and ev('C.AttrBase(nil, 0, 0)') is None)
lua.execute('FIGHT = true UPATTRS(CARD, "player")')
check('in a fight: the kept base is the true one too', tile(5).startswith('Base=40 ~ Bonus=+10') and NOTE in tile(5), tile(5))
lua.execute('FIGHT = false UPATTRS(CARD, "player")')
def lines(args):
    lua.execute('TIP:ClearLines() TIP.title = "x" C.AttrLines(TIP, %s)' % args)
    return ' ~ '.join(ev('TIP.lines').values())
check('a tile\'s lines: bonus and penalty together', lines('40, 12, -3') == 'Base=40 ~ Bonus=+12 ~ Penalty=-3', lines('40, 12, -3'))
check('... nothing added or taken: no line at all', lines('40, 0, 0') == '' and lines('40, nil, nil') == '')
check('... someone else\'s tile with only what the gear adds: the bonus, no base', lines('nil, 3, 0') == 'Bonus=+3', lines('nil, 3, 0'))
check('... hidden figures: no line, no error', lines('hide(40), hide(5), hide(0)') == '')
check('a corner\'s base: only beside gear, buffs or a penalty', ev('C.CornerBase(40, 6, 0, 0)') is True and ev('C.CornerBase(40, 0, 4, 0)') is True and ev('C.CornerBase(40, 0, 0, -2)') is True
      and ev('C.CornerBase(40, 0, 0, 0)') is False and ev('C.CornerBase(40, nil, nil, nil)') is False and ev('C.CornerBase(nil, 6, 0, 0)') is False and ev('C.CornerBase(40, 0, 0, hide(-2))') is False)
lua.execute('NUM.ap = { 80, 0, 0 } NUM.armor = { 882, 882, 0, 0, 0 }')
AP0, AR0 = ev('tipOf("Melee", "Attack power")'), ev('tipOf("Defense", "Armor")')
check('a row with nothing added: no Base line, and no gap left hanging', AP0 == 'Melee attack power / Adds 5.7 damage per second to your melee attacks.', AP0)
check('... Armor too', AR0.startswith('Armor | 882 / Takes ') and 'Base=' not in AR0 and not AR0.rstrip().endswith('~'), AR0)
lua.execute('NUM.ap = { 80, 0, -6 } NUM.armor = { 700, 882, 0, 182, 0 }')
AP1 = ev('tipOf("Melee", "Attack power")')
check('... a debuff alone brings the base back', AP1.endswith('  ~ Base=80 ~ From debuffs=-6'), AP1)
check('... and gear and buffs as before', 'Base=700 ~ From gear and buffs=+182' in ev('tipOf("Defense", "Armor")'), ev('tipOf("Defense", "Armor")'))
lua.execute('NUM.ap = { 80, 18, 0 }')
check('a tile goes by the shared lines, a corner by its own rule', SRC.count('            C.AttrLines(GameTooltip, base, pos, neg)\n') == 1
      and SRC.count('            if C.CornerBase(self.bare, self.gear, self.buff, kneg) then\n') == 1 and 'if plain(self.bare) then\n                GameTooltip:AddDoubleLine("Base"' not in SRC)
check('someone looked at: the base by the same sum', '            b0 = C.AttrBase(b0, pos, neg)' in SRC)
check('nowhere is the game\'s first value kept as the base', 'tile.base, tile.eff, tile.pos, tile.neg = base, eff' not in SRC and 'k.base, k.eff, k.pos, k.neg, k.fx = base, eff, pos, neg, ok and fx or {}' in SRC
      and '            base = C.AttrBase(base, pos, neg)\n            local ok, fx = pcall(attrEffects' in SRC)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
