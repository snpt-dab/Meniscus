"""Whose a debuff found on you at a fight's end is (Bestiary.lua, `DB` = `B.Debuffs`; 0.1.888).

Reported 2026-12-07 with a picture of a cat's page saying "Can apply Decayed
Strength (disease)": "this isn't true ... the leper gnomes in the area do,
and sometimes the animals join the fight, but they're not the ones casting
or inflicting it". In the saved book of that day one debuff stood on nine
unrelated creatures: a debuff outlasts its fight, and the next thing killed
alone was given it.

The two blocks are read out of Bestiary.lua as they are (the rules, and the
reading of your debuffs at a fight's end) and run against a stand-in with a
clock, debuffs with a beginning and an end, and units that are there or gone.

usage: python bestiary_debuffs.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Bestiary.lua'), encoding='utf-8').read()

fails, checks = [], 0
def check(what, ok, got=None):
    global checks
    checks += 1
    if not ok:
        fails.append(what)
        print('  FAIL', what, '' if got is None else '-> ' + repr(got))

a = SRC.index('local DB = { SLACK')
b = SRC.index('local function fightEnd(kills, try)')
c = SRC.index('    pcall(function()\n        local U = C_UnitAuras', b)
d = SRC.index('    end)\nend\n', c) + len('    end)\n')

WORLD = r'''
HID = setmetatable({}, { __mode = "k" })
function hide(v) local h = {} HID[h] = v return h end
function secret(v) return HID[v] ~= nil end
NOW, BOOK, CHANGED, ON, UNITS = 100, {}, {}, {}, {}
function GetTime() return NOW end
MinimalUIDB = {}
-- (0.1.893) who is there and no creature: you always, your pet and other
-- players where a case says so ("thing": there, and neither)
PEOPLE, ONPET = { player = "you" }, {}
function UnitExists(u) if RAISES then error("no") end return UNITS[u] ~= nil or PEOPLE[u] ~= nil end
function UnitIsUnit(a, b) local x, y = PEOPLE[a] or UNITS[a], PEOPLE[b] or UNITS[b] return x ~= nil and x == y end
function UnitIsPlayer(u) local w = PEOPLE[u] return w ~= nil and w ~= "yourpet" and w ~= "thing" end
C_UnitAuras = { GetAuraDataByIndex = function(unit, i, filter)
  if filter ~= "HARMFUL" then return nil end
  if unit == "player" then return ON[i] end
  if unit == "pet" then return ONPET[i] end
  return nil
end }
function petdebuff(name, secs, src, kind, id)
  ONPET[#ONPET + 1] = { name = name, duration = secs, expirationTime = secs > 0 and NOW + secs or 0, sourceUnit = src, dispelName = kind, spellId = id }
  return ONPET[#ONPET]
end
function lines() return table.concat(MinimalUIDB.dbseen or {}, " | ") end
-- a debuff put on you now, lasting `secs` (0: no end), cast by the unit named (nil: no one left)
function debuff(name, secs, src, kind, id)
  ON[#ON + 1] = { name = name, duration = secs, expirationTime = secs > 0 and NOW + secs or 0, sourceUnit = src, dispelName = kind, spellId = id }
  return ON[#ON]
end
function off(name) for i = #ON, 1, -1 do if ON[i].name == name then table.remove(ON, i) end end end
function has(id) local t = {} for n in pairs(BOOK[id].db or {}) do t[#t + 1] = n end table.sort(t) return table.concat(t, ",") end
function waits(id) local t = {} for n, k in pairs(BOOK[id].dbw or {}) do t[#t + 1] = n .. "=" .. k end table.sort(t) return table.concat(t, ",") end
function guessed(id) local t = {} for n in pairs(BOOK[id].dbg or {}) do t[#t + 1] = n end table.sort(t) return table.concat(t, ",") end
function notes() local t = {} for k, v in pairs(MinimalUIDB.dbdiag or {}) do t[#t + 1] = k .. " x" .. v end table.sort(t) return table.concat(t, "; ") end
function said(what) return MinimalUIDB.dbdiag and MinimalUIDB.dbdiag[what] or 0 end
'''
HEAD = r'''
local B = {}
local function str(v) return type(v) == "string" and not secret(v) and v ~= "" end
local function plain(v) return type(v) == "number" and not secret(v) end
local function count(t) local n = 0 for _ in pairs(t) do n = n + 1 end return n end
local function record(id) return BOOK[id] end
local function changed(id) CHANGED[#CHANGED + 1] = id end
local function npcID(unit) return UNITS[unit] end
'''
TAIL = r'''
_G.DBX = DB
-- a fight that began at `began` ends now, with these creatures killed
function _G.fightEnds(began, ...)
  local fightKills = { began = began }
  for i, id in ipairs({ ... }) do fightKills[i] = { id = id } end
''' + SRC[c:d] + r'''
end
'''


def world():
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(WORLD)
    rt.eval('function(src) local f, e = loadstring(src, "debuffs"); if not f then error(e) end; return f end')(HEAD + SRC[a:b] + TAIL)()
    rt.execute('BOOK = { [1] = { n = "Leper Gnome" }, [2] = { n = "Snow Leopard", lk = 63 }, [3] = { n = "Elder Crag Boar" } }')
    return rt


print('1. the report')
rt = world(); ev, ex = rt.eval, rt.execute
# a fight with a gnome begins at 100; it casts at 105 and is still about as the fight ends at 120
ex('NOW = 105; UNITS.nameplate4 = 1; debuff("Decayed Strength", 300, "nameplate4", "Disease", 6951); NOW = 120; fightEnds(100, 1)')
check('1a its caster still about: the caster\x27s, at once', ev('has(1)') == 'Decayed Strength' and ev('BOOK[1].db["Decayed Strength"]') == 6951
      and ev('BOOK[1].dbt["Decayed Strength"]') == 'Disease' and ev('guessed(1)') == '' and ev('said("kept: by its caster")') == 1, ev('notes()'))
check('1b ... and the page is told', ev('#CHANGED') == 1 and ev('CHANGED[1]') == 1)
# the gnome's body goes; a cat is fought alone from 130 to 150 with the disease still on you
ex('UNITS.nameplate4 = nil; ON[1].sourceUnit = nil; NOW = 150; fightEnds(130, 2)')
check('1c the next thing killed alone, the debuff still on you: NOT the cat\x27s (the report)', ev('has(2)') == '' and ev('waits(2)') == ''
      and ev('said("not kept: it was on you before the fight")') == 1, (ev('has(2)'), ev('waits(2)'), ev('notes()')))
ex('NOW = 200; fightEnds(180, 3); NOW = 260; fightEnds(240, 2); NOW = 300; fightEnds(280, 2)')
check('1d ... nor the boar\x27s, nor the cat\x27s however often', ev('has(2)') == '' and ev('has(3)') == '' and ev('waits(2)') == '' and ev('waits(3)') == ''
      and ev('said("not kept: it was on you before the fight")') == 4, ev('notes()'))
check('1e nothing more written', ev('#CHANGED') == 1)
# animals join the gnome's fight: two killed, no caster left
rt = world(); ev, ex = rt.eval, rt.execute
ex('NOW = 105; debuff("Decayed Strength", 300, nil, "Disease", 6951); NOW = 120; fightEnds(100, 1, 2)')
check('1f a gnome and a cat killed in one fight, no caster left: nobody\x27s', ev('has(1)') == '' and ev('has(2)') == '' and ev('waits(2)') == ''
      and ev('said("not kept: several were killed")') == 1, ev('notes()'))
# the cat killed alone while a gnome still stands and has cast in this fight
rt = world(); ev, ex = rt.eval, rt.execute
ex('NOW = 105; UNITS.nameplate4 = 1; debuff("Decayed Strength", 300, "nameplate4", "Disease", 6951); NOW = 120; fightEnds(100, 2)')
check('1g the cat killed alone, the gnome that cast still standing: the gnome\x27s', ev('has(1)') == 'Decayed Strength' and ev('has(2)') == '' and ev('waits(2)') == '')

print('2. no caster left, one kill')
rt = world(); ev, ex = rt.eval, rt.execute
ex('BOOK[4] = { n = "Ice Claw Bear" }; NOW = 105; debuff("Ice Claw", 30, nil, nil, 3130); NOW = 110; fightEnds(100, 4)')
check('2a put on you in this fight: once is not enough, it waits', ev('has(4)') == '' and ev('waits(4)') == 'Ice Claw=1' and ev('#CHANGED') == 0
      and ev('said("seen once after a lone kill: waits for a second time")') == 1, ev('notes()'))
ex('NOW = 115; fightEnds(112, 4)')
check('2b the same one still on you at the next fight\x27s end: not a second time', ev('waits(4)') == 'Ice Claw=1' and ev('has(4)') == '')
ex('off("Ice Claw"); NOW = 205; debuff("Ice Claw", 30, nil, nil, 3130); NOW = 210; fightEnds(200, 4)')
check('2c a second fight that ends so: kept, and marked as reasoned', ev('has(4)') == 'Ice Claw' and ev('guessed(4)') == 'Ice Claw' and ev('waits(4)') == ''
      and ev('BOOK[4].db["Ice Claw"]') == 3130 and ev('said("kept: twice after a lone kill")') == 1 and ev('#CHANGED') == 1, ev('notes()'))
check('2d ... with no kind where the game names none', ev('BOOK[4].dbt') is None and ev('BOOK[4].dbw') is None)
ex('off("Ice Claw"); NOW = 305; debuff("Ice Claw", 30, nil, "Magic", 3130); NOW = 310; fightEnds(300, 4)')
check('2e a third time: known, the kind learned, nothing told', ev('said("known already")') == 1 and ev('BOOK[4].dbt["Ice Claw"]') == 'Magic' and ev('#CHANGED') == 1 and ev('guessed(4)') == 'Ice Claw')
ex('off("Ice Claw"); NOW = 405; UNITS.target = 4; debuff("Ice Claw", 30, "target", "Magic", 3130); NOW = 410; fightEnds(400, 4)')
check('2f later seen from its caster: no longer only reasoned', ev('guessed(4)') == '' and ev('BOOK[4].dbg') is None and ev('has(4)') == 'Ice Claw'
      and ev('said("known by reasoning, now by its caster")') == 1 and ev('#CHANGED') == 2, ev('notes()'))
rt = world(); ev, ex = rt.eval, rt.execute
ex('NOW = 99.7; debuff("Rend", 15, nil); NOW = 110; fightEnds(100, 2)')
check('2g put on you a moment before the fight is said to begin (the blow that began it): counts', ev('waits(2)') == 'Rend=1')
ex('ON = {}; NOW = 199.4; debuff("Rend", 15, nil); NOW = 210; fightEnds(200, 2)')
check('2h ... more than half a second before: does not', ev('waits(2)') == 'Rend=1' and ev('has(2)') == '')

print('3. what can\x27t be told')
rt = world(); ev, ex = rt.eval, rt.execute
ex('NOW = 105; debuff("Mark", 0, nil); NOW = 110; fightEnds(100, 2)')
check('3a no end: nobody\x27s', ev('waits(2)') == '' and ev('said("not kept: it has no end to go by")') == 1, ev('notes()'))
ex('ON = {}; NOW = 205; local a = debuff("Veil", 30, nil); a.duration, a.expirationTime = hide(30), hide(235); NOW = 210; fightEnds(200, 2)')
check('3b a hidden length: nobody\x27s, and not compared', ev('waits(2)') == '' and ev('said("not kept: it has no end to go by")') == 2)
ex('ON = {}; NOW = 305; debuff("Bite", 30, nil); NOW = 310; fightEnds(nil, 2)')
check('3c the fight\x27s start not known: nobody\x27s', ev('waits(2)') == '' and ev('said("not kept: the fight\x27s start is not known")') == 1)
ex('NOW = 315; fightEnds(300)')
check('3d nothing killed: nobody\x27s', ev('said("not kept: nothing was killed")') == 1)
ex('ON = {}; NOW = 405; PEOPLE.raid3 = "a mage"; debuff("Hex", 30, "raid3"); NOW = 410; fightEnds(400, 2)')
check('3e cast by another player: nobody\x27s, the lone kill least of all', ev('waits(2)') == '' and ev('said("not kept: its caster is another player")') == 1, ev('notes()'))
ex('ON = {}; NOW = 505; debuff("Hush", 30, hide("nameplate2")); NOW = 510; fightEnds(500, 2)')
check('3f a caster the game hides: the same', ev('waits(2)') == '' and ev('said("not kept: its caster is hidden")') == 1, ev('notes()'))
ex('ON = {}; NOW = 605; UNITS.nameplate9 = 77; debuff("Sting", 30, "nameplate9"); NOW = 610; fightEnds(600, 2)')
check('3g a caster that is not in the book: said so, the lone kill not given it', ev('waits(2)') == '' and ev('said("not kept: the creature is not in the book")') == 1)
ex('ON = {}; NOW = 705; local a = debuff("x", 30, nil); a.name = hide("x"); debuff("", 30, nil); NOW = 710; fightEnds(700, 2)')
check('3h a debuff with no name to read: passed over', ev('waits(2)') == '' and ev('has(2)') == '')
ex('C_UnitAuras.GetAuraDataByIndex = nil; fightEnds(700, 2)')
check('3i a game that will not list your debuffs: no fault', True)

print('4. the lists')
rt = world(); ev, ex = rt.eval, rt.execute
ex('UNITS.target = 2; BOOK[2].db = {}; for i = 1, 12 do BOOK[2].db["d" .. i] = true end; NOW = 105; debuff("One More", 30, "target"); NOW = 110; fightEnds(100, 2)')
check('4a a creature with twelve: no thirteenth', ev('BOOK[2].db["One More"]') is None and ev('said("not kept: the creature\x27s list is full")') == 1 and ev('#CHANGED') == 0)
ex('ON = {}; NOW = 205; debuff("d3", 30, "target", "Poison", 55); NOW = 210; fightEnds(200, 2)')
check('4b ... one it has by name alone gets its kind, and keeps what stood', ev('BOOK[2].dbt.d3') == 'Poison' and ev('BOOK[2].db.d3') is True)
ex('ON = {}; BOOK[3].dbw = {}; for i = 1, 12 do BOOK[3].dbw["w" .. i] = 1 end; NOW = 305; debuff("w13", 30, nil); debuff("w5", 30, nil); NOW = 310; fightEnds(300, 3)')
check('4c twelve waiting: no thirteenth, and one of the twelve seen again is kept', ev('BOOK[3].dbw.w13') is None and ev('has(3)') == 'w5' and ev('BOOK[3].dbw.w5') is None)

print('5. pure')
check('5a', ev('DBX.Whose({}, 100, 1, 9, true)') == 'caster' and ev('(DBX.Whose({ duration = 10, expirationTime = 115 }, 100, 1))') == 'kill'
      and ev('(DBX.Whose({ duration = 10, expirationTime = 109 }, 100, 1))') is None and ev('(DBX.Whose({ duration = 10, expirationTime = 115 }, 100, 2))') is None
      and ev('(DBX.Whose({ duration = 10, expirationTime = 115 }, 100, 1, nil, true))') is None)
check('5b the numbers', ev('DBX.SLACK') == 0.5 and ev('DBX.TWICE') == 2 and ev('DBX.MAX') == 12)

print('6. what is shared, and the book of before')
ex('''C = { n = "Bear", lk = 4, db = { Claw = 5, Maul = true, Bite = 9 }, dbt = { Claw = "Magic", Maul = "Poison" }, dbg = { Maul = true, Bite = true }, dbw = { Roar = 1 } }
OUT = DBX.Share(C)''')
check('6a a copy to share: what was learned from a caster only', ev('OUT == C') and ev('OUT.db.Claw') == 5 and ev('OUT.db.Maul') is None and ev('OUT.db.Bite') is None
      and ev('OUT.dbt.Claw') == 'Magic' and ev('OUT.dbt.Maul') is None and ev('OUT.dbg') is None and ev('OUT.dbw') is None and ev('OUT.lk') == 4)
ex('C2 = DBX.Share({ n = "Cat", db = { Rake = true }, dbg = { Rake = true } })')
check('6b ... a creature left with none has no list at all', ev('C2.db') is None and ev('C2.dbt') is None and ev('C2.n') == 'Cat')
ex('''OLD = { [1] = { n = "Leper Gnome", lk = 9, db = { ["Decayed Strength"] = 6951 }, dbt = { ["Decayed Strength"] = "Disease" }, c = { Bolt = 3 }, cc = { Net = "ROOT" } },
        [2] = { n = "Snow Leopard", lk = 63, l = { [7] = 20 }, db = { ["Decayed Strength"] = 6951 }, dbt = { ["Decayed Strength"] = "Disease" } },
        [3] = { n = "Wolf", lk = 2 }, [4] = { n = "Odd", dbt = { X = "Curse" } } }
N = DBX.Forget(OLD)''')
check('6c the book of before: every creature\x27s debuffs let go, counted', ev('N') == 3 and ev('OLD[1].db') is None and ev('OLD[2].dbt') is None and ev('OLD[4].dbt') is None)
check('6d ... and nothing else: kills, loot, casts, what took control', ev('OLD[1].lk') == 9 and ev('OLD[1].c.Bolt') == 3 and ev('OLD[1].cc.Net') == 'ROOT' and ev('OLD[2].lk') == 63
      and ev('OLD[2].l[7]') == 20 and ev('OLD[3].lk') == 2 and ev('OLD[1].n') == 'Leper Gnome')
check('6e nothing to forget: no fault', ev('DBX.Forget(nil)') == 0 and ev('DBX.Forget({})') == 0)

print('7. where it is used')
check('7a the book of before is let go once, at the step from 9 to 10', 'if MinimalUIDB and MinimalUIDB.bestiaryRev == 9 then' in SRC
      and 'local n = DB.Forget(MinimalUIDB.bestiary)' in SRC and SRC.count('MinimalUIDB.bestiaryRev = 10') == 1
      and SRC.index('MinimalUIDB.bestiaryRev = 9\n') < SRC.index('DB.Forget(MinimalUIDB.bestiary)') < SRC.index('MinimalUIDB.bestiaryRev = 10'))
check('7b a fight\x27s start is kept as it begins, and handed to its end as it stood when the fight ended',
      '    wipe(fightKills)\n    fightBegan = GetTime()\nend' in SRC and 'local began = fightBegan' in SRC and 'local kills = { began = began }' in SRC
      and SRC.index('local began = fightBegan') < SRC.index('local kills = { began = began }'))
check('7c the reading goes by the rule', 'DB.Whose(a, fightKills.began, #fightKills, casterID, named)' in SRC and 'local named = (not casterID) and DB.Named(src) or nil' in SRC and 'elseif src == nil and #fightKills == 1 then' not in SRC)
check('7d what is shared goes through the rule', 'out[id] = B.Debuffs and B.Debuffs.Share(c) or c' in SRC)
check('7e a record folded into another keeps the mark', '{ "c", "db", "dbt", "dbg", "cc", "qs", "rep", "hp", "hit", "dsp" }' in SRC)

print('8. (0.1.893) the caster that is no creature, your pet\x27s debuffs, and the record in words')
rt = world(); ev, ex = rt.eval, rt.execute
# the two on the record of 2026-12-08, most likely: a bandage\x27s mark, cast by yourself
ex('NOW = 105; debuff("Recently Bandaged", 60, "player"); NOW = 110; fightEnds(100, 2)')
check('8a your own doing (a bandage\x27s mark): nobody\x27s, and said so', ev('waits(2)') == '' and ev('has(2)') == '' and ev('said("not kept: its caster is you or your pet")') == 1, ev('notes()'))
check('8b ... the record names the debuff and the caster\x27s word', ev('lines()') == 'Recently Bandaged, cast by player: not kept: its caster is you or your pet', ev('lines()'))
ex('ON = {}; PEOPLE.pet = "yourpet"; NOW = 205; debuff("Growl Echo", 30, "pet"); NOW = 210; fightEnds(200, 2)')
check('8c your pet\x27s doing: the same', ev('waits(2)') == '' and ev('said("not kept: its caster is you or your pet")') == 2)
ex('ON = {}; PEOPLE.pet = nil; NOW = 305; debuff("Decayed Strength", 300, "nameplate7", "Disease", 6951); NOW = 310; fightEnds(300, 1)')
check('8d a caster\x27s word no unit stands behind any more: gone, so the lone kill\x27s, once', ev('waits(1)') == 'Decayed Strength=1' and ev('has(1)') == ''
      and ev('said("seen once after a lone kill: waits for a second time")') == 1, ev('notes()'))
ex('ON = {}; NOW = 405; debuff("Decayed Strength", 300, "nameplate7", "Disease", 6951); NOW = 410; fightEnds(400, 1)')
check('8e ... and kept the second time, as reasoned', ev('has(1)') == 'Decayed Strength' and ev('guessed(1)') == 'Decayed Strength')
check('8f ... the record says which creature', 'Decayed Strength, cast by nameplate7: kept: twice after a lone kill [Leper Gnome]' in ev('lines()'), ev('lines()'))
ex('ON = {}; NOW = 505; debuff("Old One", 300, "nameplate7"); NOW = 700; fightEnds(690, 2)')
check('8g a caster gone, the debuff from before the fight: still nobody\x27s', ev('waits(2)') == '' and ev('said("not kept: it was on you before the fight")') == 1)
ex('ON = {}; NOW = 805; debuff("Odd", 30, "nameplate7"); NOW = 810; fightEnds(800, 2, 3)')
check('8h a caster gone, several killed: nobody\x27s', ev('waits(2)') == '' and ev('waits(3)') == '' and ev('said("not kept: several were killed")') == 1)
ex('ON = {}; PEOPLE.totem = "thing"; NOW = 905; debuff("Zap", 30, "totem"); NOW = 910; fightEnds(900, 2)')
check('8i a caster that is there and neither creature nor player: nobody\x27s, in the words of before', ev('waits(2)') == ''
      and ev('said("not kept: its caster is no creature to be found")') == 1, ev('notes()'))
ex('ON = {}; RAISES = true; NOW = 1005; debuff("Zip", 30, "nameplate7"); NOW = 1010; fightEnds(1000, 2); RAISES = nil')
check('8j a game that will not say whether a unit is there: not taken for gone', ev('waits(2)') == '' and ev('said("not kept: its caster is no creature to be found")') == 2, ev('notes()'))
check('8k the pure rule', ev('(DBX.Whose({ duration = 10, expirationTime = 115 }, 100, 1, nil, "gone"))') == 'kill' and ev('(DBX.Whose({ duration = 10, expirationTime = 115 }, 100, 1, nil, "self"))') is None
      and ev('(DBX.Whose({ duration = 10, expirationTime = 115 }, 100, 1, nil, "hidden"))') is None and ev('(DBX.Whose({ duration = 10, expirationTime = 115 }, 100, 2, nil, "gone"))') is None
      and ev('DBX.Named(nil)') is None and ev('DBX.Named("player")') == 'self' and ev('DBX.Named("nowhere")') == 'gone' and ev('DBX.Named(hide("x"))') == 'hidden')
# your pet takes the blows: what the gnome leaves is on the pet
rt = world(); ev, ex = rt.eval, rt.execute
ex('PEOPLE.pet = "yourpet"; NOW = 105; UNITS.nameplate4 = 1; petdebuff("Decayed Strength", 300, "nameplate4", "Disease", 6951); NOW = 120; fightEnds(100, 1)')
check('8l on your pet, its caster still about: the caster\x27s, at once', ev('has(1)') == 'Decayed Strength' and ev('BOOK[1].dbt["Decayed Strength"]') == 'Disease' and ev('said("kept: by its caster")') == 1, ev('notes()'))
check('8m ... the record says it was on the pet', ev('lines()') == 'Decayed Strength (on your pet), cast by nameplate4: kept: by its caster [Leper Gnome]', ev('lines()'))
rt = world(); ev, ex = rt.eval, rt.execute
ex('PEOPLE.pet = "yourpet"; NOW = 105; debuff("Rot", 30, nil); petdebuff("Rot", 30, nil); NOW = 110; fightEnds(100, 2)')
check('8n the same debuff on you and on your pet: ONE sighting, not the two that make it kept', ev('waits(2)') == 'Rot=1' and ev('has(2)') == ''
      and ev('said("seen once after a lone kill: waits for a second time")') == 1 and ev('#MinimalUIDB.dbseen') == 1, (ev('waits(2)'), ev('has(2)'), ev('notes()')))
ex('ON = {}; ONPET = {}; NOW = 205; petdebuff("Rot", 30, nil); NOW = 210; fightEnds(200, 2)')
check('8o ... a second fight, on the pet alone: kept', ev('has(2)') == 'Rot' and ev('guessed(2)') == 'Rot')
rt = world(); ev, ex = rt.eval, rt.execute
ex('NOW = 105; petdebuff("Ghost", 30, nil); NOW = 110; fightEnds(100, 2)')
check('8p no pet out: nothing of a pet\x27s is read', ev('waits(2)') == '' and ev('MinimalUIDB.dbseen') is None and ev('notes()') == '', ev('notes()'))
ex('PEOPLE.pet = "yourpet"; ONPET = {}; for i = 1, 20 do NOW = 100 + i * 100; ON = {}; debuff("d" .. i, 0, nil); fightEnds(NOW - 5, 2) end')
check('8q the record keeps the last sixteen', ev('#MinimalUIDB.dbseen') == 16 and ev('MinimalUIDB.dbseen[16]').startswith('d20,') and ev('MinimalUIDB.dbseen[1]').startswith('d5,'), ev('lines()'))
ex('MinimalUIDB = nil; ON = {}; NOW = 5000; debuff("x", 30, nil); fightEnds(4990, 2)')
check('8r no saved table yet: no fault', True)

print('%d checks, %d failed' % (checks, len(fails)))
sys.exit(1 if fails else 0)
