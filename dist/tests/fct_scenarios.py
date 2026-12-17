"""The combat numbers, tried outside the game.

mock.lua stands in for the game (frames that accept anything, a clock,
timers, events); Nameplates.lua is loaded into it as it is, and each case
below plays a few events at it (a log line, a hit reported, a kill) and looks
at what was put on the screen and what the record says.

    PYTHONPATH=<folder with lupa> python dist/tests/fct_scenarios.py

(lupa is the Lua 5.1 used for the syntax check: see CLAUDE.md. Run from the
addon's folder, or give the addon's folder as the first argument.)
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..')
MOCK = io.open(os.path.join(HERE, 'mock.lua'), encoding='utf-8').read()
SRC = io.open(os.path.join(ADDON, 'Nameplates.lua'), encoding='utf-8').read()

SETUP = r'''
-- (0.1.893) Which units the game gives a nameplate for. Its docs type the
-- argument "UnitTokenNamePlate", its own code asks by a nameplate's token and
-- by "player", and the record of 2026-12-08 shows "target" answered and the
-- pet's enemy never found by "pettarget". So: a nameplate's own token,
-- "target" and "player" are answered, nothing else, unless a case says the
-- game answers for any unit (WORLD.plateAny: the stand-in of before, which is
-- how the fault went unseen).
C_NamePlate.GetNamePlateForUnit = function(u)
    local id = WORLD.units[u]
    if not id then return nil end
    if not (WORLD.plateAny or u == "target" or u == "player" or u:find("^nameplate")) then return nil end
    for name, other in pairs(WORLD.units) do
        if other == id and name:find("^nameplate") then return WORLD.plates[name] end
    end
    return nil
end
C_NamePlate.GetNamePlates = function()
    local out = {}
    for name in pairs(WORLD.units) do
        if name:find("^nameplate") and WORLD.plates[name] then out[#out + 1] = WORLD.plates[name] end
    end
    table.sort(out, function(a, b) return a.namePlateUnitToken < b.namePlateUnitToken end)
    return out
end
function mob(unit, id)
    WORLD.units[unit] = id
    WORLD.plates[unit] = WORLD.plates[unit] or CreateFrame("Frame")
    WORLD.plates[unit].namePlateUnitToken = unit
    WORLD.threat[id] = true
end
function gone(unit)          -- its nameplate goes
    fire("NAME_PLATE_UNIT_REMOVED", unit)
    WORLD.units[unit] = nil
end
function die(id)             -- dead: no longer your target, no longer fighting you
    WORLD.dead[id] = true
    if WORLD.units.target == id then WORLD.units.target = nil end
end
local NP = ns.modules.Nameplates
NP:OnInit({ enabled = true, numbersMode = "ours" })
fire("PLAYER_ENTERING_WORLD")
run(12)
START_NOTES, START_DRAWS = #(MinimalUIDB.ctlog or {}), #LOG
'''

def scenario(name, code, broken=False, expect=None, kblank=False):
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(MOCK)
    if broken:
        rt.execute('BROKEN_FONT = true')
    if kblank:
        rt.execute('KBLANK = true')
    load = rt.eval('function(src, name) local f, e = loadstring(src, name); if not f then error(e) end; return f end')
    chunk = load(SRC, 'Nameplates.lua')
    rt.globals()['__chunk'] = chunk
    rt.execute('__chunk("Meniscus", ns)')
    rt.execute(SETUP)
    print('=' * 100)
    print(name)
    print('  typeface check:', rt.eval('MinimalUIDB.digitface'))
    rt.execute(code)
    notes = list(rt.eval('notes(START_NOTES)').values())
    draws = list(rt.eval('draws(START_DRAWS)').values())
    for n in notes:
        print('   note |', n)
    for d in draws:
        print('   DRAW |', d)
    lw = rt.eval('MinimalUIDB.linewide')
    if lw:
        print('  line widths:', lw)
    if expect:
        ok, why = expect(notes, draws)
        print('  RESULT:', 'PASS' if ok else 'FAIL', why or '')
        return ok
    return True

def count(draws, font_part, text_part=None):
    n = 0
    for d in draws:
        parts = d.split(' ', 3)
        if parts[1] == 'text' and font_part in parts[2] and (text_part is None or text_part in parts[3]):
            n += 1
    return n

results = []

# (0.1.718) Heals from their own lines.
results.append(scenario('H1. a heal on a party member out of view: no report, drawn from its line', r'''
WORLD.combat = true; fire("PLAYER_REGEN_DISABLED")
line("heal")
run(1.5)
''', expect=lambda n, d: (count(d, 'digits', '|Ky') == 1, "one number, from the heal's line")))
results.append(scenario('H2. a heal on yourself: reported, its line not drawn again', r'''
WORLD.combat = true; fire("PLAYER_REGEN_DISABLED")
line("heal")
run(0.1)
hit("player", 40, 2, "", "HEAL")
run(1.5)
''', expect=lambda n, d: (count(d, 'digits', '|Ky') == 0, 'nothing from the line')))
results.append(scenario('H3. idle (no fight, no helping spell): a heal line is not drawn', r'''
WORLD.combat = false
line("heal")
run(1.5)
''', expect=lambda n, d: (count(d, 'digits', '|Ky') == 0, 'nothing drawn')))

# A. alone, a plain swing kills, and the game never reports the hit
results.append(scenario('A. alone: a swing kills, no hit is ever reported', r'''
mob("nameplate1", "wolf"); WORLD.units.target = "wolf"
A_MSG = line("swing")
line("kill")
die("wolf"); gone("nameplate1")
run(2.5)
''', expect=lambda n, d: (count(d, 'digits', '|Ky') == 1 and count(d, 'manrope-700') == 0, 'one number, from the line')))

# B. alone, a swing kills, and its hit IS reported 0.3 s later on the dead enemy's nameplate
results.append(scenario('B. alone: a swing kills, its hit reported 0.30 s later on the nameplate', r'''
mob("nameplate1", "wolf"); WORLD.units.target = "wolf"
line("swing")
line("kill")
die("wolf")
run(0.30)
hit("nameplate1", 31, 1)
run(0.2)
gone("nameplate1")
run(2.5)
''', expect=lambda n, d: (count(d, 'digits', '|Ky') == 1 and count(d, 'manrope-700', 'amount') == 0, 'one number (the line), the late report not drawn again')))

# C. alone, an ordinary swing: reported 0.26 s later, drawn from the report as before
results.append(scenario('C. alone: an ordinary swing, reported 0.26 s later', r'''
mob("nameplate1", "wolf"); WORLD.units.target = "wolf"
line("swing")
run(0.26)
hit("nameplate1", 22, 1, "CRITICAL")
hit("target", 22, 1, "CRITICAL")
run(2.5)
''', expect=lambda n, d: (count(d, 'digits') == 0 and count(d, 'manrope-700', 'amount(22)') >= 1, 'drawn from its report (a critical: three strings), nothing from the line')))

# D. in a group: a swing, somebody else's blow lands on the same enemy first, then your own report
results.append(scenario('D. in a group: your swing; a stranger\'s blow at 0.26 s, your own report at 0.58 s', r'''
WORLD.grouped = true
MinimalUIDB.swingd = { { d = 0.26, n = 20 }, { d = 0.58, n = 20 }, { d = 1.30, n = 20 } }
mob("nameplate1", "ogre"); WORLD.units.target = "ogre"
line("swing")
run(0.26)
hit("nameplate1", 99, 1)       -- somebody else's
run(0.32)
hit("nameplate1", 22, 1)       -- yours
run(2.5)
''', expect=lambda n, d: (count(d, 'digits', '|Ky') == 1 and count(d, 'manrope-700', 'amount') == 0, 'exactly one number, the line\'s own amount, no stranger\'s amount')))

# E. Heroic Strike kills: empty swing, kill notice, spell line, the strike (all in one moment)
results.append(scenario('E. a Heroic Strike kills (the order recorded at 459.19)', r'''
mob("nameplate1", "wolf"); WORLD.units.target = "wolf"
hit("nameplate1", 0, 1)
hit("target", 0, 1)
line("kill")
line("spell")
hit("nameplate1", 40, 1)
hit("target", 40, 1)
die("wolf")
run(0.3)
gone("nameplate1")
run(2.5)
''', expect=lambda n, d: (count(d, 'manrope-700', 'amount(40)') == 1 and count(d, 'digits', '|Ky') == 1 and any('stands behind it' in x for x in n),
                          'the strike from its report, its line standing behind it (one hidden copy)')))

# F. a spell line with no hit reported (an enemy with no nameplate, not your target)
results.append(scenario('F. a spell\'s line, no hit reported for it', r'''
mob("nameplate1", "wolf"); WORLD.units.target = "wolf"
line("spell")
run(1.0)
''', expect=lambda n, d: (count(d, 'digits', '|Ky') == 1, 'drawn from the line when its moment has passed')))

# G. out of a fight (the log refilling): nothing is drawn
results.append(scenario('G. lines out of a fight (the log printing old lines)', r'''
WORLD.combat = false
line("spell"); line("swing"); line("kill"); line("tick")
run(3)
''', expect=lambda n, d: (count(d, 'digits') == 0 and count(d, 'manrope-700') == 0, 'nothing drawn')))

# H. a swing, and the enemy's nameplate goes (killed by someone else) before it is reported
results.append(scenario('H. in a group: your swing, the enemy dies to someone else before the report', r'''
WORLD.grouped = true
mob("nameplate1", "ogre"); WORLD.units.target = "ogre"
line("swing")
run(0.15)
die("ogre"); gone("nameplate1")
run(0.2)
mob("nameplate1", "bat")       -- the nameplate is handed to another enemy
hit("nameplate1", 55, 1)       -- somebody's blow on that one
run(2.5)
''', expect=lambda n, d: (count(d, 'digits', '|Ky') == 1 and count(d, 'manrope-700', 'amount') == 0, 'one number as the nameplate goes; the next enemy\'s hit is not taken for it')))

# I. a tick kills: hit first, then its line, then the kill notice
results.append(scenario('I. a tick kills (hit, its line, the kill notice)', r'''
mob("nameplate1", "wolf"); WORLD.units.target = "wolf"
hit("nameplate1", 9, 1)
line("tick")
line("kill")
die("wolf")
run(2.5)
''', expect=lambda n, d: (count(d, 'manrope-700', 'amount(9)') == 1 and any('stands behind it' in x for x in n), 'the tick from its report, its line behind it')))

# J. the typeface does not measure up in the game: everything as before (a swing kill has no number)
results.append(scenario('J. typeface NOT as it should be: nothing changes', r'''
mob("nameplate1", "wolf"); WORLD.units.target = "wolf"
line("swing")
line("kill")
die("wolf"); gone("nameplate1")
run(2.5)
mob("nameplate2", "boar"); WORLD.units.target = "boar"
line("swing")
run(0.26)
hit("nameplate2", 22, 1)
run(2.5)
''', broken=True, expect=lambda n, d: (count(d, 'digits', '|Ky') == 0 and count(d, 'manrope-700', 'amount(22)') == 1, 'no line numbers; the ordinary swing still drawn from its report')))

# K. alone, with a stranger on your enemy a moment before: a swing's report draws the line's own amount
results.append(scenario('K. alone, a stranger hitting your enemy: your swing reported 0.58 s later', r'''
mob("nameplate1", "wolf"); WORLD.units.target = "wolf"
hit("nameplate1", 70, 4)       -- a stranger's fire
run(0.5)
line("swing")
run(0.58)
hit("nameplate1", 22, 1, "CRITICAL")
run(2.5)
''', expect=lambda n, d: (count(d, 'digits', '|Ky') == 3 and count(d, 'manrope-700', 'amount') == 0, 'the swing drawn from its line, as a critical (three strings), nothing of the stranger\'s')))

# L. two fights in a row alone: kill by swing, then a new enemy's first swing is not swallowed
results.append(scenario('L. a kill by a swing, then at once a swing on the next enemy', r'''
mob("nameplate1", "wolf"); mob("nameplate2", "boar"); WORLD.units.target = "wolf"
line("swing")
line("kill")
die("wolf"); gone("nameplate1")
WORLD.units.target = "boar"
run(0.4)
line("swing")
run(0.26)
hit("nameplate2", 18, 1)
hit("target", 18, 1)
run(2.5)
''', expect=lambda n, d: (count(d, 'digits', '|Ky') == 1 and count(d, 'manrope-700', 'amount(18)') == 1, 'the kill from its line, the next swing from its report')))

# M. the game does not put a log line's text into a string of ours: after three that drew as nothing, back to the old way
results.append(scenario('M. log lines draw as nothing: switched off after three', r'''
for i = 1, 3 do
    mob("nameplate1", "wolf" .. i); WORLD.units.target = "wolf" .. i
    line("swing")
    line("kill")
    die("wolf" .. i); gone("nameplate1")
    run(2.5)
end
BEFORE = #LOG
mob("nameplate1", "boar"); WORLD.units.target = "boar"
line("swing")
line("kill")
die("boar")
run(0.3)
hit("nameplate1", 31, 1)
run(2.5)
LATER = {}
for i = BEFORE + 1, #LOG do LATER[#LATER + 1] = LOG[i] end
LOG = LATER
START_DRAWS = 0
''', kblank=True, expect=lambda n, d: (count(d, 'digits', '|Ky') == 0 and count(d, 'manrope-700', 'amount(31)') == 1 and any('switched off' in x for x in n),
                                       'the fourth kill is drawn from its late report, as before')))

# N. (0.1.807) a hunter and the pet on one enemy, the hunter's attack counted as on: the shot is
#    yours, the swing printed between shots is the pet's
PETSET = 'mob("nameplate1", "boar"); WORLD.units.target = "boar"; WORLD.units.pet = "cat"; WORLD.units.pettarget = "boar"\n'
def whose(notes):
    return [('pet' if "pet's" in n else 'you') + ':' + n.split('yours: ')[1].split(' line')[0] for n in notes if 'yours: ' in n]
results.append(scenario('N. hunter and pet on one enemy, attack on: a shot, then a swing while shooting', PETSET + r'''
WORLD.auto = true
line("shot"); run(0.26); hit("nameplate1", 30, 1); hit("target", 30, 1)
run(0.5)
line("swing"); run(0.26); hit("nameplate1", 12, 1); hit("target", 12, 1)
run(2.5)
''', expect=lambda n, d: (whose(n) == ['you:shot', 'pet:swing'], 'the shot yours, the swing the pet\'s: ' + str(whose(n)))))

# O. the same with the hunter's attack NOT counted as on: the shot is still yours
results.append(scenario('O. hunter and pet on one enemy, attack off: the shot is not given to the pet', PETSET + r'''
WORLD.auto = false
line("shot"); run(0.26); hit("nameplate1", 30, 1); hit("target", 30, 1)
run(0.5)
line("swing"); run(0.26); hit("nameplate1", 12, 1); hit("target", 12, 1)
run(2.5)
''', expect=lambda n, d: (whose(n) == ['you:shot', 'pet:swing'], 'the shot yours, the swing the pet\'s: ' + str(whose(n)))))

# P. in melee beside the pet, no shots: your swing on your own enemy stays yours, as before
results.append(scenario('P. in melee beside the pet, no shots: the swing stays yours', PETSET + r'''
WORLD.auto = true
line("swing"); run(0.26); hit("nameplate1", 22, 1); hit("target", 22, 1)
run(2.5)
''', expect=lambda n, d: (whose(n) == ['you:swing'], 'yours: ' + str(whose(n)))))

# Q. long after the last shot, in melee: yours again
results.append(scenario('Q. a shot, then eight seconds on a swing in melee: yours', PETSET + r'''
WORLD.auto = true
line("shot"); run(0.26); hit("nameplate1", 30, 1); hit("target", 30, 1)
run(8)
line("swing"); run(0.26); hit("nameplate1", 22, 1); hit("target", 22, 1)
run(2.5)
''', expect=lambda n, d: (whose(n) == ['you:shot', 'you:swing'], 'both yours: ' + str(whose(n)))))

# R. (0.1.878) the fight recorded on 2026-12-07 (the saved record's lines 375.52 to 382.90): a hunter
#    in melee beside the pet, attack on, the pet's swing 2.0 s and yours 1.7 s, the pet's Claw in the
#    very instant of each "spell" line. The code of 0.1.877 drew every one of these as yours.
MELEE0 = PETSET + '''
WORLD.auto = true
WORLD.speeds = { pet = 2.0, player = 1.7 }
function begin() WORLD.speedsHidden = false; WORLD.combat = true; fire("PLAYER_REGEN_DISABLED"); WORLD.speedsHidden = true end
function over() WORLD.speedsHidden = false; WORLD.combat = false; fire("PLAYER_REGEN_ENABLED") end
function petcast(id) fire("UNIT_SPELLCAST_SUCCEEDED", "pet", "c", id or 16827) end
function owncast(id) fire("UNIT_SPELLCAST_SUCCEEDED", "player", "c", id or 2973) end
function both(n, ind, act) hit("nameplate1", n, 1, ind, act); hit("target", n, 1, ind, act) end
function claw() petcast(); line("spell"); both(9) end
T0 = nil
function at(t) T0 = T0 or GetTime(); local d = T0 + t - GetTime(); if d > 0.004 then run(d) end end
'''
# (0.1.894) a fight begins as the game begins one: announced while the speeds can still be read,
# hidden from then on
MELEE = MELEE0 + 'begin()\n'
REPLAY = '''
at(0.00) line("swing")
at(0.32) both(20)
at(0.65) line("swingmiss")
at(0.96) petcast(2649)
at(1.64) both(0, "", "PARRY")
at(1.67) claw()
at(1.78) line("swing")
at(2.11) both(21)
at(2.67) line("swing")
at(3.40) claw() line("swing")
at(3.66) both(14)
at(3.74) both(22)
at(4.59) line("swing")
at(4.95) claw()
at(5.10) line("swing")
at(5.44) both(15)
at(5.59) both(23)
at(6.61) claw() line("swing")
at(6.86) line("swing")
at(7.19) both(16)
at(7.38) both(24)
run(2.5)
'''
WANT_R = ['you:swing', 'pet:swingmiss', 'pet:spell', 'you:swing', 'pet:spell', 'pet:swing', 'you:swing', 'pet:swing', 'pet:spell',
          'you:swing', 'pet:spell', 'pet:swing', 'you:swing']
results.append(scenario('R. the recorded fight: in melee beside the pet, attack on', MELEE + REPLAY,
                        expect=lambda n, d: (sorted(whose(n)) == sorted(WANT_R),
                                             'four claws, four of the pet\'s swings, five of yours: ' + str(whose(n)))))

# S. the same fight where the game will not say how fast anyone strikes: the claws are still the
#    pet's (that needs no speed), the swings stay yours as before
results.append(scenario('S. the recorded fight, speeds hidden: claws the pet\'s, swings as before', MELEE0 + 'WORLD.speeds = nil\nbegin()\n' + REPLAY,
                        expect=lambda n, d: (whose(n).count('pet:spell') == 4 and not any(w.startswith('pet:swing') for w in whose(n)),
                                             str(whose(n)))))

# T. a strike of your own in the instant of the pet's cast is not given to the pet, and neither is
#    a tick of yours that lands in that instant
results.append(scenario('T. your own strike, and your tick, in the instant of the pet\'s cast: yours', MELEE + '''
at(0.00) petcast() owncast() line("spell") both(30)
at(2.00) petcast() both(5) line("tick")
run(2.5)
''', expect=lambda n, d: (whose(n) == ['you:spell', 'you:tick'], str(whose(n)))))

# U. one cast of the pet's is one line's: a second spell line in that instant is not the pet's by it
results.append(scenario('U. two spell lines in the instant of one cast of the pet\'s: one is the pet\'s by it', MELEE + '''
at(0.00) petcast() line("spell") both(9)
at(0.02) line("spell") both(31)
run(2.5)
''', expect=lambda n, d: (whose(n) == ['pet:spell', 'you:spell'] and sum(1 for x in n if 'engine #' in x and 'in the instant of its cast' in x) == 1,
                          str(whose(n)))))

# U2. a spell of yours in the air as the pet claws: the claw is the pet's, and your spell, landing a
#     moment later, is still yours (the claw's hit used to spend your cast's allowance, and your
#     spell was then drawn as the pet's)
results.append(scenario('U2. your spell in the air, the pet claws, your spell lands: one each', MELEE + '''
at(0.00) owncast()
at(0.30) petcast() line("spell") both(9)
at(0.60) line("spell") both(31)
run(2.5)
''', expect=lambda n, d: (whose(n) == ['pet:spell', 'you:spell'], str(whose(n)))))

# T2. (the record's line 586.93) you are not swinging, the pet casts, and a tick of yours lands in
#     that instant: the tick is not the cast's
results.append(scenario('T2. attack off: a tick of yours in the instant of the pet\'s cast is yours', MELEE + '''
WORLD.auto = false
at(0.00) petcast() both(5) line("tick")
run(2.5)
''', expect=lambda n, d: (whose(n) == ['you:tick'], str(whose(n)))))

# V3. the pet misses a beat (held for a swing's time): its next blow, two swings on, is still the pet's
results.append(scenario('V3. the pet skips one swing: the blow two swings on is still the pet\'s', MELEE + '''
at(0.0) line("swing")
at(0.3) both(20)
at(0.9) line("swing")
at(1.4) both(10)
at(1.7) line("swing")
at(2.0) both(21)
at(2.9) line("swing")
at(3.4) line("swing") both(11)
at(3.7) both(22)
at(5.1) line("swing")
at(5.4) both(23)
at(6.8) line("swing")
at(6.9) line("swing")
at(7.1) both(24)
at(7.4) both(12)
run(2.5)
''', expect=lambda n, d: (whose(n) == ['you:swing', 'pet:swing', 'you:swing', 'pet:swing', 'you:swing', 'you:swing', 'you:swing', 'pet:swing'], str(whose(n)))))

# V. only the pet is striking (your attack on, you not yet in reach): from its second blow on, the pet's
results.append(scenario('V. attack on but only the pet strikes: its second blow on is the pet\'s', MELEE + '''
at(0.0) line("swing")
at(0.5) both(10)
at(2.0) line("swing")
at(2.5) both(11)
at(4.0) line("swing")
at(4.5) both(12)
at(6.0) line("swing")
at(6.5) both(13)
run(2.5)
''', expect=lambda n, d: (whose(n) == ['you:swing', 'pet:swing', 'pet:swing', 'pet:swing'], str(whose(n)))))

# W. (0.1.893) The pet's enemy. Seen on 0.1.892: "the 10 and 11 dmg attacks are pet paw, the
#    20something ones are still white sword attack". The stand-in game above now gives a nameplate
#    only for a nameplate's own token, "target" and "player", as the game does; with the one of
#    before (any unit) the code of 0.1.892 passed every case and failed in the game.
COUNTS = '''
function counts()
    local t = MinimalUIDB.ctlog
    for k, v in pairs(MinimalUIDB.petwhose or {}) do t[#t + 1] = "COUNT " .. k .. " = " .. v end
end
'''
def counted(notes, what):
    for n in notes:
        if n.startswith('COUNT ' + what + ' = '):
            return int(n.rsplit(' = ', 1)[1])
    return 0

# W1. the fight on that record (its lines 98.24 to 108.58): your attack on, one swing of yours, then
#     only the pet strikes, every 2.0 s, its Claw between; each swing's report a second behind it
results.append(scenario("W1. the fight of 2026-12-08: the pet's bites every 2.0 s, Claw between", MELEE + COUNTS + '''
at(0.00) line("swing")
at(0.32) line("swing") claw()
at(1.32) both(20)
at(1.89) claw()
at(2.33) line("swing")
at(3.33) both(21)
at(3.50) claw()
at(4.30) line("swing")
at(5.12) claw()
at(5.30) both(22)
at(6.29) line("swing")
at(6.71) claw()
at(7.29) both(23)
run(2.5)
counts()
''', expect=lambda n, d: (whose(n).count('pet:spell') == 5 and whose(n).count('pet:swing') >= 3 and whose(n).count('you:swing') <= 1
                          and counted(n, "the pet's enemy: your own enemy") == 5 and counted(n, "swing: the pet's, by its beat") == 4,
                          str(whose(n)) + ' ' + str([x for x in n if x.startswith('COUNT')]))))

# W2. the pet on another enemy than yours, which has a nameplate; you are shooting nothing and not
#     swinging: its bite is the pet's, found by that nameplate
results.append(scenario("W2. the pet on another enemy with a nameplate: found by it", MELEE + COUNTS + '''
mob("nameplate2", "wolf"); WORLD.units.pettarget = "wolf"; WORLD.auto = false
at(0.0) line("swing")
at(0.3) hit("nameplate2", 20, 1)
at(2.0) line("swing")
at(2.3) hit("nameplate2", 21, 1)
run(2.5)
counts()
''', expect=lambda n, d: (whose(n) == ['pet:swing', 'pet:swing'] and counted(n, "the pet's enemy: another enemy, by its nameplate") == 2
                          and counted(n, "swing: the pet's, your attack being off") == 2,
                          str(whose(n)) + ' ' + str([x for x in n if x.startswith('COUNT')]))))

# W3. a game that does give a nameplate for the pet's enemy when asked outright: as before
results.append(scenario("W3. a game that answers for the pet's enemy outright: the recorded fight as before",
                        MELEE + COUNTS + 'WORLD.plateAny = true\n' + REPLAY + 'counts()\n',
                        expect=lambda n, d: (sorted(whose(n)) == sorted(WANT_R) and counted(n, "the pet's enemy: found when asked for outright") > 0
                                             and counted(n, "the pet's enemy: your own enemy") == 0,
                                             str(whose(n)) + ' ' + str([x for x in n if x.startswith('COUNT')]))))

# W4. the pet out with no enemy of its own (held back): every swing is yours, also one off your beat
results.append(scenario("W4. the pet has no enemy: your swings stay yours, off the beat too", MELEE + COUNTS + '''
WORLD.units.pettarget = nil
at(0.0) line("swing")
at(0.3) both(20)
at(1.7) line("swing")
at(2.0) both(21)
at(4.3) line("swing")
at(4.6) both(22)
run(2.5)
counts()
''', expect=lambda n, d: (whose(n) == ['you:swing', 'you:swing', 'you:swing'] and counted(n, "the pet's enemy: the pet has none") == 3
                          and counted(n, "swing: the pet's, by its beat") == 0,
                          str(whose(n)) + ' ' + str([x for x in n if x.startswith('COUNT')]))))

# W5. no pet at all: nothing is asked or counted about one
results.append(scenario("W5. no pet: nothing counted about a pet's enemy", MELEE + COUNTS + '''
WORLD.units.pet = nil; WORLD.units.pettarget = nil
at(0.0) line("swing")
at(0.3) both(20)
run(2.5)
counts()
''', expect=lambda n, d: (whose(n) == ['you:swing'] and not any(x.startswith("COUNT the pet's enemy") for x in n),
                          str(whose(n)) + ' ' + str([x for x in n if x.startswith('COUNT')]))))

# W6. the pet on another enemy that has no nameplate, your attack off: nothing to hang its blow on,
#     and the hit reported on YOUR enemy is not the pet's
results.append(scenario("W6. the pet's enemy is another, with no nameplate: as before", MELEE + COUNTS + '''
WORLD.units.pettarget = "bear"; WORLD.auto = false
at(0.0) line("swing")
at(0.3) both(20)
run(2.5)
counts()
''', expect=lambda n, d: (whose(n) == ['you:swing'] and counted(n, "the pet's enemy: another enemy, with no nameplate") == 1,
                          str(whose(n)) + ' ' + str([x for x in n if x.startswith('COUNT')]))))

# W7. your own enemy too far off for a nameplate, the pet on it: the rail's key is the pet's too
results.append(scenario("W7. your enemy has no nameplate and the pet is on it: the pet's bite on the rail", MELEE + COUNTS + '''
WORLD.units.nameplate1 = nil; WORLD.auto = false
at(0.0) line("swing")
at(0.3) hit("target", 20, 1)
run(2.5)
counts()
''', expect=lambda n, d: (whose(n) == ['pet:swing'] and counted(n, "the pet's enemy: your own enemy") == 1
                          and any("pet's (its beat)" in x for x in n),
                          str(whose(n)) + ' ' + str([x for x in n if x.startswith('COUNT')]))))

# X. (0.1.894) Your own speed is hidden in a fight. The record of 0.1.893: seven swings of seven
#    "your speed can't be read (yours, as before)" in melee beside the pet, the note taken as that
#    fight began reading 1.70. Every case above now begins its fight as the game does (begin()).
CANT = "swing: your speed can't be read (yours, as before)"
# (0.1.925) "i just had a few shadow word pain ticks register as white damage with no icon". The record
# of that fight: a tick's hit, its line 0.09 s behind it (a hit waits 0.07 s), the hit let go and the
# line drawn from its own text, which knows no school. A priest with a wand: shadow ticks (school 32)
# among arcane shots (64).
WAND = r"""
function begin() WORLD.combat = true; fire("PLAYER_REGEN_DISABLED") end
function both(n, school, ind) hit("nameplate1", n, school, ind); hit("target", n, school, ind) end
function say(what) MinimalUIDB.ctlog[#MinimalUIDB.ctlog + 1] = what end
-- the last number drawn whose text has this part: its colour, and the emblem it was given in that moment
function dress(part)
    for i = #LOG, 1, -1 do
        local e = LOG[i]
        local t = e.text
        if issecretvalue(t) then t = "amount(" .. tostring(t.v) .. ")" end
        if e.what == "text" and tostring(t):find(part, 1, true) then
            local icon
            for j = #ICONS, 1, -1 do
                if math.abs(ICONS[j].t - e.t) < 1e-6 then icon = ICONS[j] break end
            end
            return string.format("%.2f %.2f %.2f %s", e.o.__tr or -1, e.o.__tg or -1, e.o.__tb or -1,
                icon and icon.o.__shown and icon.tex:match("([^/]+)$") or "none")
        end
    end
    return "nothing"
end
T0 = nil
function at(t) T0 = T0 or GetTime(); local d = T0 + t - GetTime(); if d > 0.004 then run(d) end end
mob("nameplate1", "boar"); WORLD.units.target = "boar"
begin()
"""
SHADOW, ARCANE, PLAIN = '0.74 0.60 1.00 micro_stat_shadow.tga', '1.00 0.62 0.90 micro_stat_arcane.tga', '0.94 0.94 0.96 none'


def said(notes, start):
    return [x[len(start):] for x in notes if x.startswith(start)]


results.append(scenario('Y1. (the record, 729.01) a tick reported, its line 0.09 s behind: the tick is drawn from its report, in its school', WAND + r"""
at(0.00) both(7, 32)
at(0.09) line("tick")
run(0.6)
say("DRESS " .. dress("amount(7)")) say("LINE " .. dress("|Ky"))
""", expect=lambda n, d: (count(d, 'manrope-700', 'amount(7)') == 1 and count(d, 'digits', '|Ky') == 0 and said(n, 'DRESS ') == [SHADOW]
                           and any('tick line, its line came late' in x for x in n), '%s %s' % (said(n, 'DRESS '), said(n, 'LINE ')))))
results.append(scenario('Y2. a tick as it nearly always comes (its line in the same instant): unchanged', WAND + r"""
at(0.00) both(7, 32) line("tick")
run(0.6)
say("DRESS " .. dress("amount(7)"))
""", expect=lambda n, d: (count(d, 'manrope-700', 'amount(7)') == 1 and count(d, 'digits', '|Ky') == 0 and said(n, 'DRESS ') == [SHADOW]
                           and any('tick line, came with its hit' in x for x in n), str(said(n, 'DRESS ')))))
results.append(scenario('Y3. a tick whose hit is never reported, after one that was: from its line, dressed as the last tick', WAND + r"""
at(0.00) both(7, 32) line("tick")
at(3.00) line("tick")
run(0.6)
say("DRESS " .. dress("|Ky"))
""", expect=lambda n, d: (count(d, 'digits', '|Ky') == 1 and said(n, 'DRESS ') == [SHADOW]
                           and any('a tick line drawn as its own number (no hit was reported for it), dressed as your last tick' in x for x in n), str(said(n, 'DRESS ')))))
results.append(scenario('Y4. ... with no tick seen before it: nothing to go by, plain as before, and no fault', WAND + r"""
at(0.00) line("tick")
run(0.6)
say("DRESS " .. dress("|Ky"))
""", expect=lambda n, d: (count(d, 'digits', '|Ky') == 1 and said(n, 'DRESS ') == [PLAIN]
                           and any(x.endswith('a tick line drawn as its own number (no hit was reported for it)') for x in n), str(said(n, 'DRESS ')))))
results.append(scenario('Y5. ... and long after the last tick: no longer guessed', WAND + r"""
at(0.00) both(7, 32) line("tick")
at(31.00) line("tick")
run(0.6)
say("DRESS " .. dress("|Ky"))
""", expect=lambda n, d: (count(d, 'digits', '|Ky') == 1 and said(n, 'DRESS ') == [PLAIN], str(said(n, 'DRESS ')))))
results.append(scenario('Y6. the wand\'s shot that kills (no hit reported): arcane like the shots before it, not white', WAND + r"""
at(0.00) line("shot")
at(0.02) both(11, 64)
at(1.50) line("kill") line("shot")
die("boar")
run(0.6)
say("DRESS " .. dress("|Ky"))
""", expect=lambda n, d: (said(n, 'DRESS ') == [ARCANE] and any('a shot line drawn as its own number (the blow that killed), dressed as your last shot' in x for x in n), str(said(n, 'DRESS ')))))
results.append(scenario('Y7. a tick is not dressed as a shot, nor a shot as a tick', WAND + r"""
at(0.00) line("shot")
at(0.02) both(11, 64)
at(1.00) line("tick")
run(0.6)
say("DRESS " .. dress("|Ky"))
""", expect=lambda n, d: (said(n, 'DRESS ') == [PLAIN], str(said(n, 'DRESS ')))))
results.append(scenario('Y8. a hit let go half a second before a tick\'s line is not that tick\'s', WAND + r"""
at(0.00) both(7, 32)
at(0.50) line("tick")
run(0.6)
say("LINE " .. dress("|Ky"))
""", expect=lambda n, d: (count(d, 'manrope-700', 'amount(7)') == 0 and count(d, 'digits', '|Ky') == 1 and not any('its line came late' in x for x in n), str(said(n, 'LINE ')))))
results.append(scenario('Y9. the tick\'s line taken back by its hit: the next wand shot still pairs with its own hit', WAND + r"""
at(0.00) both(7, 32)
at(0.09) line("tick")
at(0.25) line("shot")
at(0.27) both(11, 64)
run(0.6)
say("TICK " .. dress("amount(7)"))
""", expect=lambda n, d: (count(d, 'manrope-700', 'amount(7)') == 1 and said(n, 'TICK ') == [SHADOW] and any('shot line, came with its hit' in x or 'shot line, its report came later' in x for x in n)
                           and (count(d, 'digits', '|Ky') + count(d, 'manrope-700', 'amount(11)')) == 1, str(said(n, 'TICK ')))))
results.append(scenario('Y10. a spell\'s late line still takes back its hit, up to six tenths of a second', WAND + r"""
at(0.00) both(30, 2)
at(0.45) line("spell")
run(0.6)
""", expect=lambda n, d: (count(d, 'manrope-700', 'amount(30)') == 1 and any('spell line, its line came late' in x for x in n), 'the spell from its report')))

# Z. (0.1.931) THE PET'S CAST IS NO STRIKE OF YOURS. The fight recorded on 2026-12-13 (the saved record's
#    lines 919.81 to 928.97; the player: "towards the end there seemed to be too many white numbers"): a
#    hunter in melee beside the pet. A bite of the pet's was reported at 926.55 and its Claw MISSED at
#    926.56: the bite was let go as "the empty half of a strike" (the rule for Heroic Strike and its
#    like: an empty swing reported just ahead of a strike of YOURS), the next hit of yours then took the
#    bite's line and was drawn with the paw, and your own swing's line, left with no hit, was drawn as a
#    number of its own 1.6 s late, among the last blows of the fight.
REC13 = MELEE0 + r'''
WORLD.auto = false
function tick() hit("nameplate1", 5, 8); hit("target", 5, 8); line("tick") end
function clawmiss() petcast(); line("miss"); both(0, "", "MISS") end
begin()
at(1.80) WORLD.auto = true
at(1.90) line("swingmiss")
at(2.22) both(0, "", "PARRY")
at(2.31) line("swing") petcast(2649)
at(3.31) both(11)
at(3.56) claw() line("swing")
at(3.67) tick()
at(3.89) both(21)
at(4.37) line("swing")
at(4.81) both(12)
at(5.19) claw()
at(5.32) line("swing")
at(5.65) both(22)
at(6.46) line("swing")
at(6.62) tick()
at(6.74) both(13)
at(6.75) clawmiss()
at(6.96) line("swing")
at(7.29) both(23)
at(7.61) petcast(2649)
at(8.35) line("swing") clawmiss()
at(8.73) line("swing") line("kill")
at(9.02) gone("nameplate1")
at(9.16) over()
run(2.5)
'''
WANT_Z = ['you:swingmiss', 'pet:swing', 'pet:spell', 'you:tick', 'you:swing', 'pet:swing', 'pet:spell', 'you:swing', 'you:tick',
          'pet:swing', 'pet:miss', 'you:swing', 'pet:miss']
def z1(n, d):
    w = whose(n)
    bad = [x for x in n if 'empty half' in x or 'no hit was reported for it' in x]
    return (sorted(w) == sorted(WANT_Z) and not bad, 'four bites of the pet\'s, three blows of yours, none let go, no number late: ' + str(w) + ' ' + str(bad))
results.append(scenario('Z1. the recorded fight of 2026-12-13: the pet\'s Claw misses a hundredth after its bite', REC13, expect=z1))

# Z2. the rule the bite fell under still holds for a strike of your own: an empty swing reported just
#     ahead of your strike is let go, and takes no swing's line
results.append(scenario('Z2. a strike of your own with its empty half: the empty half is still let go', MELEE + r'''
at(0.00) both(0)
at(0.02) owncast() line("spell") both(40)
run(2.5)
''', expect=lambda n, d: (whose(n) == ['you:spell'] and any('the empty half of a strike' in x for x in n), str(whose(n)))))

# Z3. the other side of the same rule: a swing of yours has just been paired, and the pet's Claw lands
#     within the strike's window. The swing's line used to go back ("that hit was the empty half of a
#     strike") and was then drawn a second time as a number of its own.
results.append(scenario('Z3. the pet\'s Claw lands right after your swing is reported: the swing keeps its line', MELEE + r'''
at(0.00) line("swing")
at(0.33) both(22)
at(0.45) claw()
run(2.5)
''', expect=lambda n, d: (whose(n) == ['you:swing', 'pet:spell'] and not any('goes back' in x or 'no hit was reported' in x for x in n), str(whose(n)))))

# Z4. and it still goes back for a strike of your own landing right after a swing's report
results.append(scenario('Z4. your own strike lands right after a swing is reported: that swing\'s line goes back', MELEE + r'''
at(0.00) line("swing")
at(0.33) both(0)
at(0.45) owncast() line("spell") both(40)
run(2.5)
''', expect=lambda n, d: (any('goes back' in x for x in n), str(whose(n)))))

# Z5. the same with a spell of your own in the air: the Claw is known as the pet's by its cast's mark
#     on the line, whatever the hit's own signs say
results.append(scenario('Z5. your spell in the air, your swing reported, the pet\'s Claw lands: the swing keeps its line', MELEE + r'''
at(0.00) line("swing")
at(0.30) owncast()
at(0.33) both(22)
at(0.45) claw()
at(0.90) line("spell") both(31)
run(2.5)
''', expect=lambda n, d: (whose(n) == ['you:swing', 'pet:spell', 'you:spell'] and not any('goes back' in x or 'no hit was reported' in x for x in n), str(whose(n)))))

def tail(n):
    return ' ' + str([x for x in n if x.startswith('COUNT')])
# X1. a fight whose beginning is never announced plainly (a reload in a fight): no speed, as before
results.append(scenario("X1. no plain reading at all (a reload in a fight): swings yours, and counted so",
                        MELEE0 + COUNTS + 'WORLD.speedsHidden = true\n' + REPLAY + 'counts()\n',
                        expect=lambda n, d: (whose(n).count('pet:spell') == 4 and not any(w.startswith('pet:swing') for w in whose(n))
                                             and counted(n, CANT) > 0 and counted(n, "swing: the pet's, by its beat") == 0, str(whose(n)) + tail(n))))
# X2. the speeds read as an earlier fight began are still good in one begun with everything hidden
results.append(scenario("X2. speeds kept from an earlier fight serve a later one", MELEE + COUNTS + '''
run(1); over(); run(20)
WORLD.speedsHidden = true; WORLD.combat = true; fire("PLAYER_REGEN_DISABLED")
''' + REPLAY + 'counts()\n',
                        expect=lambda n, d: (sorted(whose(n)) == sorted(WANT_R) and counted(n, CANT) == 0, str(whose(n)) + tail(n))))
# X3. read as a fight ENDS too (a reload in a fight, then the next fight begins hidden)
results.append(scenario("X3. read as a fight ends: the next fight has them", MELEE0 + COUNTS + '''
WORLD.speedsHidden = true; run(1); over(); run(20)
WORLD.speedsHidden = true; WORLD.combat = true; fire("PLAYER_REGEN_DISABLED")
''' + REPLAY + 'counts()\n',
                        expect=lambda n, d: (sorted(whose(n)) == sorted(WANT_R) and counted(n, CANT) == 0, str(whose(n)) + tail(n))))
# X4. a slower weapon taken up between fights: the new speed is the one gone by
results.append(scenario("X4. a new speed between fights replaces the kept one", MELEE + COUNTS + '''
run(1); over(); run(20)
WORLD.speeds.player = 3.0
begin()
at(0.0) line("swing")
at(0.3) both(20)
at(3.0) line("swing")
at(3.3) both(21)
at(6.0) line("swing")
at(6.3) both(22)
run(2.5)
counts()
''', expect=lambda n, d: (whose(n) == ['you:swing', 'you:swing', 'you:swing'] and counted(n, "swing: yours, by your beat") == 2, str(whose(n)) + tail(n))))

# AA. (0.1.1061) A SHOT, THEN INTO MELEE. The player: "i attack with my gun, pet rushes in and attacks,
#     then i close the distance and engage in melee. both mine and my pets melee attacks show as pet paw
#     brown attacks"; melee begun before the pet arrives was right. The record of 2026-12-16 (the saved
#     record's lines 90.92 to 102.98): one gun shot at 95.25, the game's "auto-repeat ends" at 96.41,
#     the hunter's first swing at 97.00, and every swing's line until 101.25 "pet's (you were shooting)":
#     the rule gave the pet every swing for six seconds after a shot. The two swings after that were
#     crossed, since no beat had been kept meanwhile. Whose each blow was is told by the beats (the
#     hunter's lines 1.7 s apart, reported 0.33 s on; the pet's 2.0 s apart, reported 0.43 to 1.00 s on).
#     When the attack reads as on is NOT on the record: it is taken as on from the auto-repeat's end.
SHOOT = MELEE0 + COUNTS + r'''
WORLD.auto = false
function tick() hit("nameplate1", 5, 8); hit("target", 5, 8); line("tick") end
function arcane() owncast(3044); line("spell"); hit("nameplate1", 30, 64); hit("target", 30, 64) end
function shoots() fire("START_AUTOREPEAT_SPELL") end
function stops() fire("STOP_AUTOREPEAT_SPELL") end
'''
REC16 = SHOOT + r'''
at(0.00) shoots()
at(0.51) begin()
at(1.54) owncast(1978)
at(3.01) owncast(3044)
at(3.69) line("spell") hit("nameplate1", 30, 64) hit("target", 30, 64)
at(3.82) owncast(75)
at(4.33) line("shot") both(31)
at(4.54) line("swingmiss")
at(4.80) claw()
at(5.49) stops() WORLD.auto = true
at(5.51) tick()
at(5.53) both(0, "", "PARRY")
at(5.62) petcast(2649)
at(6.08) line("swing")
at(6.38) claw()
at(6.40) both(21)
at(6.52) line("swing")
at(6.95) both(12)
at(7.79) line("swing")
at(8.03) claw()
at(8.11) both(22)
at(8.49) tick() line("swing")
at(8.92) both(13)
at(9.50) line("swing")
at(9.63) claw()
at(9.83) both(23)
at(10.54) line("swing")
at(11.18) line("swing")
at(11.30) both(14)
at(11.31) claw()
at(11.51) hit("nameplate1", 24, 1)
at(12.06) over()
run(2.5)
counts()
'''
WANT_AA1 = ['you:spell', 'you:shot', 'pet:spell', 'you:tick', 'pet:swingmiss', 'pet:spell', 'you:swing', 'pet:swing', 'pet:spell',
            'you:swing', 'you:tick', 'pet:swing', 'pet:spell', 'you:swing', 'pet:spell', 'pet:swing', 'you:swing']
STOPPED = "swing: a shot of yours just before, the shooting over (by the beats)"
FIRING = "swing: the pet's, you were shooting"
def aa1(n, d):
    w = whose(n)
    return (w == WANT_AA1 and counted(n, FIRING) == 1 and counted(n, STOPPED) == 5,
            'four swings yours, three and a parried one the pet\'s, in the record\'s order: ' + str(w) + tail(n))
results.append(scenario('AA1. the recorded fight of 2026-12-16: one gun shot, then into melee beside the pet', REC16, expect=aa1))

# AA2. the same day's last fight (lines 128.06 to 136.23): the pet's bite first, then the shot, and the
#      auto-repeat's end four hundredths after the shot's line. The bite's line was still waiting for
#      its report (a second on) as the shot landed, line and hit in one instant: the shot's hit was
#      given to the bite's line and the bite's report to the shot's ("swing line, its report came
#      later (+0.42 s), pet's", then "shot line, its report came later (+0.58 s)"). A shot's hit in the
#      instant of its line is the shot's.
REC16B = SHOOT + r'''
at(0.00) begin()
at(0.54) owncast(1978) shoots()
at(2.06) arcane()
at(3.02) line("swing")
at(3.16) owncast(75)
at(3.32) petcast(2649)
at(3.44) line("shot") both(31)
at(3.48) stops() WORLD.auto = true
at(4.02) both(12)
at(4.14) line("swing")
at(4.27) tick()
at(4.46) both(21)
at(4.57) claw()
at(4.96) line("swing")
at(5.40) both(13)
at(5.82) line("swing")
at(6.15) claw()
at(6.16) both(22)
at(7.00) line("swing")
at(8.17) over()
run(2.5)
'''
WANT_AA2 = ['you:spell', 'you:shot', 'pet:swing', 'you:tick', 'you:swing', 'pet:spell', 'pet:swing', 'pet:spell', 'you:swing']
def aa2(n, d):
    shot = [x for x in n if 'engine #2: yours: shot line, came with its hit' in x]
    bite = [x for x in n if 'engine #3: yours: swing line, its report came later (+1.00 s), pet\'s' in x]
    return (whose(n) == WANT_AA2 and len(shot) == 1 and len(bite) == 1, str(whose(n)) + ' ' + str(shot) + str(bite))
results.append(scenario('AA2. the recorded fight: the pet bites first, a shot, its auto-repeat ends at once, melee', REC16B, expect=aa2))

# AA8. a swing of YOUR OWN waiting as a wand's or a gun's shot lands with its line: each keeps its own
results.append(scenario('AA8. a swing waits, a shot lands with its line, the swing is reported later: each its own', SHOOT + r'''
WORLD.auto = true
begin()
at(10.00) line("swing")
at(10.20) line("shot") both(31)
at(10.33) both(21)
run(2.5)
''', expect=lambda n, d: (any('engine #1: yours: shot line, came with its hit' in x for x in n)
                          and any('engine #2: yours: swing line, its report came later (+0.33 s)' in x for x in n), str(whose(n)))))

# AA3. while you were shooting the pet's beat is kept: its next bite, landing before your first swing,
#      is the pet's (it was "no beat to go by yet", so yours)
results.append(scenario('AA3. the pet\'s beat is kept while you shoot: its bite before your first swing is the pet\'s', SHOOT + r'''
shoots() begin()
at(1.00) line("shot") both(31)
at(1.50) line("swing")
at(1.93) both(12)
at(2.00) stops() WORLD.auto = true
at(3.50) line("swing")
at(3.93) both(13)
at(4.10) line("swing")
at(4.43) both(21)
run(2.5)
''', expect=lambda n, d: (whose(n) == ['you:shot', 'pet:swing', 'pet:swing', 'you:swing'], str(whose(n)))))

# AA4. you go on shooting: every swing between your shots is the pet's, as before, attack counted as
#      on or not
for auto in ('true', 'false'):
    results.append(scenario('AA4. the shooting goes on (attack read as %s): the swings are the pet\'s' % auto, SHOOT + r'''
WORLD.auto = ''' + auto + r'''
shoots() begin()
at(1.00) line("shot") both(31)
at(1.50) line("swing")
at(1.93) both(12)
at(2.70) line("shot") both(32)
at(3.50) line("swing")
at(3.93) both(13)
at(4.40) line("shot") both(33)
at(5.50) line("swing")
at(5.93) both(14)
run(2.5)
counts()
''', expect=lambda n, d: (whose(n) == ['you:shot', 'pet:swing', 'you:shot', 'pet:swing', 'you:shot', 'pet:swing']
                          and counted(n, FIRING) == 3 and counted(n, STOPPED) == 0, str(whose(n)) + tail(n))))

# AA5. the shooting stops and you do not swing (attack off): the bites are the pet's
results.append(scenario('AA5. the shooting stops, your attack off: the swings are the pet\'s', SHOOT + r'''
shoots() begin()
at(1.00) line("shot") both(31)
at(1.20) stops()
at(1.50) line("swing")
at(1.93) both(12)
at(3.50) line("swing")
at(3.93) both(13)
run(2.5)
''', expect=lambda n, d: (whose(n) == ['you:shot', 'pet:swing', 'pet:swing'], str(whose(n)))))

# AA6. shooting again after melee: the swings between the new shots are the pet's again (here one that
#      falls on your own old beat, your attack still read as on)
results.append(scenario('AA6. melee, then shooting again: the swings are the pet\'s again', SHOOT + r'''
shoots() begin()
at(1.00) line("shot") both(31)
at(1.20) stops() WORLD.auto = true
at(1.50) line("swing")
at(1.83) both(21)
at(2.00) shoots()
at(2.50) line("shot") both(32)
at(3.20) line("swing")
at(3.63) both(12)
run(2.5)
''', expect=lambda n, d: (whose(n) == ['you:shot', 'you:swing', 'you:shot', 'pet:swing'], str(whose(n)))))

# AA7. a game that never says when shooting begins or ends: the six seconds after a shot, as before
#      (cases N, O and Q above are the same game)
results.append(scenario('AA7. no word of the auto-repeat at all: a swing in the six seconds after a shot is the pet\'s', SHOOT + r'''
WORLD.auto = true
begin()
at(1.00) line("shot") both(31)
at(3.00) line("swing")
at(3.33) both(21)
run(2.5)
''', expect=lambda n, d: (whose(n) == ['you:shot', 'pet:swing'], str(whose(n)))))

# AA9. two hits in the instant of one shot's line: the line is one hit's
results.append(scenario('AA9. two hits in the instant of a shot\'s line: one of them is the shot\'s', SHOOT + r'''
WORLD.auto = true
begin()
at(10.00) line("shot") both(31) hit("nameplate1", 7, 1)
run(2.5)
''', expect=lambda n, d: (sum(1 for x in n if 'yours: shot line' in x) == 1, str(whose(n)))))

# AA10. outside that instant nothing is changed: a hit a quarter of a second after a shot's line goes
#       to the oldest waiting line, the swing's
results.append(scenario('AA10. a hit well after a shot\'s line, a swing waiting longer: the swing\'s, as before', SHOOT + r'''
WORLD.auto = true
begin()
at(10.00) line("swing")
at(10.10) line("shot")
at(10.33) both(21)
at(10.65) both(31)
run(2.5)
''', expect=lambda n, d: (any('engine #1: yours: swing line, its report came later (+0.33 s)' in x for x in n)
                          and any('engine #2: yours: shot line, its report came later (+0.55 s)' in x for x in n), str(whose(n)))))

# AB. (0.1.1066) Three leftovers read in the record of 2026-12-17 (0.1.1063, the first session on the
#     rule above).
# AB1. (838.74) the pet's bite and your shot struck in one instant, the shot's hit six hundredths
#      behind its line: it went to the bite's line, and the bite's report to the shot's
results.append(scenario('AB1. a shot\'s hit six hundredths behind its line, a bite\'s line waiting: each its own', SHOOT + r'''
shoots() begin()
at(5.00) line("shot") both(30)
at(10.00) line("swing") line("shot")
at(10.06) both(31)
at(10.43) both(12)
run(2.5)
''', expect=lambda n, d: (any('engine #2: yours: shot line, its report came later (+0.06 s)' in x for x in n)
                          and any('engine #3: yours: swing line, its report came later (+0.43 s), pet\'s' in x for x in n), str(whose(n)))))

# AB2. (732.21) your Arcane Shot and your gun's own shot land in one instant: the shot's hit was let
#      go as "the empty half of a strike" and its line drawn alone 1.6 s late
results.append(scenario('AB2. a shot landing in the instant of your Arcane Shot: no half of a strike, nothing late', SHOOT + r'''
shoots() begin()
at(10.00) owncast(3044)
at(10.39) line("spell") hit("nameplate1", 30, 64) hit("target", 30, 64) line("shot") both(31)
run(2.5)
''', expect=lambda n, d: (whose(n) == ['you:spell', 'you:shot'] and not any('empty half' in x or 'no hit was reported' in x for x in n), str(whose(n)))))

# AB3. (733.56) the pet's Claw in the instant of your Auto Shot's cast was drawn as yours. A shot's
#      cast says nothing about a spell's line; told by the game's own word for such a spell, or by name
for how in ('C_Spell.IsAutoRepeatSpell = function(id) return id == 75 end',
            'C_Spell.IsAutoRepeatSpell = nil; C_Spell.GetSpellName = function(id) return id == 75 and "Auto Shot" or ("Spell" .. id) end'):
    results.append(scenario('AB3. the pet\'s Claw in the instant of your Auto Shot\'s cast: the pet\'s', SHOOT + how + r'''
shoots() begin()
at(10.00) owncast(75) claw()
run(2.5)
''', expect=lambda n, d: (whose(n) == ['pet:spell'], str(whose(n)))))

# AB4. and a spell of your own cast in that instant is still yours (case T above, with the shot's cast too)
results.append(scenario('AB4. your own spell cast in the instant of the pet\'s: still yours', SHOOT + 'C_Spell.IsAutoRepeatSpell = function(id) return id == 75 end' + r'''
shoots() begin()
at(10.00) owncast(75) owncast(3044) petcast() line("spell") hit("nameplate1", 30, 64) hit("target", 30, 64)
run(2.5)
''', expect=lambda n, d: (whose(n) == ['you:spell'], str(whose(n)))))

# AC. (0.1.1086) A SHOT'S LINE THAT COMES LATE. A priest: "i cast shadow word pain and then immediately
#     toggled my wand, and it looked like arcane FCT was happening for both for a bit". The record of
#     that session, twice in four fights: a wand shot's hit reported and its line 0.20 and 0.14 s behind
#     it. The hit was let go and no number went up; the line was drawn alone 1.6 s late, right behind the
#     next shot's number. Every tick of that record was drawn in its own school.
def numbers(d, *amounts):
    return [count(d, 'manrope-700', 'amount(%d)' % a) for a in amounts]


results.append(scenario('AC1. (the record, 665.51 to 667.31) a shot reported, its line 0.20 s behind, a tick, the next shot: three numbers, none late', WAND + r"""
at(0.00) both(11, 64)
at(0.20) line("shot")
at(0.92) both(7, 32) line("tick")
at(1.34) line("shot") both(13, 64)
run(2.5)
say("FIRST " .. dress("amount(11)")) say("TICK " .. dress("amount(7)")) say("NEXT " .. dress("amount(13)"))
""", expect=lambda n, d: (numbers(d, 11, 7, 13) == [1, 1, 1] and count(d, 'digits', '|Ky') == 0 and said(n, 'FIRST ') == [ARCANE]
                           and said(n, 'TICK ') == [SHADOW] and said(n, 'NEXT ') == [ARCANE] and any('shot line, its line came late' in x for x in n)
                           and not any('no hit was reported for it' in x for x in n), '%s lines %d %s' % (numbers(d, 11, 7, 13), count(d, 'digits', '|Ky'), said(n, 'FIRST ')))))
results.append(scenario('AC2. (the record, 639.42) the line 0.14 s behind, shots paired before it: the same', WAND + r"""
at(0.00) line("shot")
at(0.02) both(10, 64)
at(1.50) both(11, 64)
at(1.64) line("shot")
at(3.00) line("shot")
at(3.02) both(12, 64)
run(2.5)
""", expect=lambda n, d: (numbers(d, 10, 11, 12) == [1, 1, 1] and count(d, 'digits', '|Ky') == 0 and any('shot line, its line came late' in x for x in n),
                           '%s lines %d' % (numbers(d, 10, 11, 12), count(d, 'digits', '|Ky')))))
results.append(scenario('AC3. a hit let go half a second before a shot\'s line is not that shot\'s', WAND + r"""
at(0.00) both(11, 64)
at(0.50) line("shot")
run(2.5)
""", expect=lambda n, d: (numbers(d, 11) == [0] and count(d, 'digits', '|Ky') == 1 and not any('its line came late' in x for x in n), '%s lines %d' % (numbers(d, 11), count(d, 'digits', '|Ky')))))
results.append(scenario('AC4. a hit of another school let go just before a shot\'s line: not the shot\'s, whose own hit follows', WAND + r"""
at(0.00) line("shot")
at(0.02) both(10, 64)
at(1.50) both(7, 32)
at(1.70) line("shot")
at(1.78) both(12, 64)
run(2.5)
say("SHOT " .. dress("|Ky"))
""", expect=lambda n, d: (numbers(d, 10, 7) == [1, 0] and numbers(d, 12)[0] + count(d, 'digits', '|Ky') == 1 and said(n, 'SHOT ') == [ARCANE]
                           and any('#3: yours: shot line, its report came later' in x for x in n) and not any('its line came late' in x for x in n),
                           '%s %s' % (numbers(d, 10, 7, 12), said(n, 'SHOT ')))))
results.append(scenario('AC5. a let-go hit, then a shot\'s line whose own hit is a little behind it: the line keeps its own hit', WAND + r"""
at(0.00) both(11, 64)
at(0.20) line("shot")
at(0.28) both(12, 64)
run(2.5)
""", expect=lambda n, d: (numbers(d, 11) == [0] and numbers(d, 12)[0] + count(d, 'digits', '|Ky') == 1
                           and any('#2: yours: shot line, its report came later' in x for x in n) and not any('its line came late' in x for x in n),
                           str(numbers(d, 11, 12)))))
results.append(scenario('AC6. a swing\'s line does not take back a hit let go before it', WAND + r"""
at(0.00) both(11, 1)
at(0.20) line("swing")
run(2.5)
""", expect=lambda n, d: (numbers(d, 11) == [0] and not any('its line came late' in x for x in n), str(numbers(d, 11)))))
results.append(scenario('AC7. the shot taken back was yours: the shots after it are drawn from their reports, as before it', WAND + r"""
at(0.00) both(11, 64)
at(0.20) line("shot")
at(1.50) line("shot")
at(1.52) both(12, 64)
run(2.5)
""", expect=lambda n, d: (numbers(d, 11, 12) == [1, 1] and count(d, 'digits', '|Ky') == 0 and not any('this hit is taken for its report' in x for x in n),
                           '%s lines %d' % (numbers(d, 11, 12), count(d, 'digits', '|Ky')))))
results.append(scenario('AC8. a hit let go that stays let go is still the sign of a stranger', WAND + r"""
at(0.00) both(11, 64)
at(1.50) line("shot")
at(1.52) both(12, 64)
run(2.5)
""", expect=lambda n, d: (numbers(d, 11) == [0] and any('this hit is taken for its report' in x for x in n), '%s lines %d' % (numbers(d, 11, 12), count(d, 'digits', '|Ky')))))
results.append(scenario('AC9. no shot paired yet (the fight\'s first): the late line takes the hit whatever its school', WAND + r"""
at(0.00) both(11, 4)
at(0.14) line("shot")
run(2.5)
""", expect=lambda n, d: (numbers(d, 11) == [1] and count(d, 'digits', '|Ky') == 0, '%s lines %d' % (numbers(d, 11), count(d, 'digits', '|Ky')))))
results.append(scenario('AC10. a tick let go, then a shot\'s line with no hit of its own (the blow that kills): the line is not given the tick', WAND + r"""
at(0.00) line("shot")
at(0.02) both(10, 64)
at(1.50) both(7, 32)
at(1.70) line("shot")
run(2.5)
say("SHOT " .. dress("|Ky"))
""", expect=lambda n, d: (numbers(d, 10, 7) == [1, 0] and count(d, 'digits', '|Ky') == 1 and said(n, 'SHOT ') == [ARCANE]
                           and not any('its line came late' in x for x in n), '%s lines %d %s' % (numbers(d, 10, 7), count(d, 'digits', '|Ky'), said(n, 'SHOT ')))))
results.append(scenario('AC11. one hit, two late lines: the hit is taken back once, the second line stands alone', WAND + r"""
at(0.00) both(11, 64)
at(0.14) line("shot")
at(0.30) line("shot")
run(2.5)
""", expect=lambda n, d: (numbers(d, 11) == [1] and count(d, 'digits', '|Ky') == 1 and sum(1 for x in n if 'its line came late' in x) == 1,
                           '%s lines %d' % (numbers(d, 11), count(d, 'digits', '|Ky')))))
results.append(scenario('AC12. a tick taken back by its late line was yours too: the shot after it is drawn from its report', WAND + r"""
at(0.00) both(7, 32)
at(0.09) line("tick")
at(1.50) line("shot")
at(1.52) both(12, 64)
run(2.5)
""", expect=lambda n, d: (numbers(d, 7, 12) == [1, 1] and count(d, 'digits', '|Ky') == 0 and not any('this hit is taken for its report' in x for x in n),
                           '%s lines %d' % (numbers(d, 7, 12), count(d, 'digits', '|Ky')))))

# (the same record, 545.03 to 546.90) a tick's line 0.26 s behind its hit and in the instant of a shot's
# line: the shot's hit was given to the tick's line, the tick never drawn, the shot's line drawn late.
KNOWN = r"""
at(0.00) line("shot")
at(0.02) both(10, 64)
at(0.50) both(7, 32) line("tick")
"""
results.append(scenario('AC13. (the record, 545.03) a tick\'s late line in the instant of a shot\'s line: the tick shadow, the shot arcane, nothing late', WAND + KNOWN + r"""
at(3.50) both(8, 32)
at(3.76) line("tick") line("shot")
at(3.79) both(12, 64)
run(2.5)
say("TICK " .. dress("amount(8)")) say("SHOT " .. dress("amount(12)"))
""", expect=lambda n, d: (numbers(d, 10, 7, 8, 12) == [1, 1, 1, 1] and count(d, 'digits', '|Ky') == 0 and said(n, 'TICK ') == [SHADOW] and said(n, 'SHOT ') == [ARCANE]
                           and any('tick line, its line came late' in x for x in n) and not any('no hit was reported for it' in x for x in n),
                           '%s lines %d %s %s' % (numbers(d, 10, 7, 8, 12), count(d, 'digits', '|Ky'), said(n, 'TICK '), said(n, 'SHOT ')))))
results.append(scenario('AC14. a tick\'s own hit just behind its line, a shot\'s line waiting too: the tick\'s line takes it', WAND + KNOWN + r"""
at(3.76) line("tick") line("shot")
at(3.79) both(8, 32)
at(3.80) both(12, 64)
run(2.5)
say("TICK " .. dress("amount(8)")) say("SHOT " .. dress("amount(12)"))
""", expect=lambda n, d: (numbers(d, 8, 12) == [1, 1] and said(n, 'TICK ') == [SHADOW] and said(n, 'SHOT ') == [ARCANE]
                           and any('tick line, came with its line' in x for x in n), '%s %s %s' % (numbers(d, 8, 12), said(n, 'TICK '), said(n, 'SHOT ')))))
results.append(scenario('AC15. no shot\'s line waiting: a hit behind a tick\'s line is that line\'s, as before', WAND + KNOWN + r"""
at(3.76) line("tick")
at(3.79) both(12, 64)
run(2.5)
""", expect=lambda n, d: (numbers(d, 12) == [1] and any('tick line, came with its line' in x for x in n), str(numbers(d, 12)))))
results.append(scenario('AC16. no tick paired yet, so its school is not known: as before', WAND + r"""
at(0.00) line("shot")
at(0.02) both(10, 64)
at(3.76) line("tick") line("shot")
at(3.79) both(12, 64)
run(2.5)
""", expect=lambda n, d: (any('tick line, came with its line' in x for x in n), 'the tick line takes it')))
results.append(scenario('AC17. ticks and shots of one school: as before', WAND + r"""
at(0.00) line("shot")
at(0.02) both(10, 32)
at(0.50) both(7, 32) line("tick")
at(3.76) line("tick") line("shot")
at(3.79) both(12, 32)
run(2.5)
""", expect=lambda n, d: (any('#3: yours: tick line, came with its line' in x for x in n), 'the tick line takes it')))
results.append(scenario('AC18. the shot\'s line of a second and a half ago does not hold a hit back from a tick\'s line', WAND + KNOWN + r"""
at(2.20) line("shot")
at(3.76) line("tick")
at(3.79) both(12, 64)
run(2.5)
""", expect=lambda n, d: (any('tick line, came with its line' in x for x in n), 'the tick line takes it')))
results.append(scenario('AC19. long after the last shot and tick were paired: their schools are no longer gone by', WAND + KNOWN + r"""
at(40.00) line("tick") line("shot")
at(40.03) both(12, 64)
run(2.5)
""", expect=lambda n, d: (any('tick line, came with its line' in x for x in n), 'the tick line takes it')))
results.append(scenario('AC20. a spell\'s line and a shot\'s line in one instant: the hit is the spell\'s, as before', WAND + KNOWN + r"""
at(3.76) line("spell") line("shot")
at(3.79) both(12, 64)
run(2.5)
""", expect=lambda n, d: (any('spell line, came with its line' in x for x in n), 'the spell line takes it')))
results.append(scenario('AC21. a hit of a third school behind a tick\'s line, a shot\'s line waiting: the tick\'s line takes it, as before', WAND + KNOWN + r"""
at(3.76) line("tick") line("shot")
at(3.79) both(12, 2)
run(2.5)
""", expect=lambda n, d: (any('tick line, came with its line' in x for x in n), 'the tick line takes it')))
results.append(scenario('AC22. the shots\' school long out of date, the ticks\' fresh: not gone by', WAND + r"""
at(0.00) line("shot")
at(0.02) both(10, 64)
at(35.00) both(7, 32) line("tick")
at(38.00) line("tick") line("shot")
at(38.03) both(12, 64)
run(2.5)
""", expect=lambda n, d: (any('#3: yours: tick line, came with its line' in x for x in n), 'the tick line takes it')))
results.append(scenario('AC23. the ticks\' school long out of date, the shots\' fresh: not gone by', WAND + r"""
at(0.00) both(7, 32) line("tick")
at(35.00) line("shot")
at(35.02) both(10, 64)
at(38.00) line("tick") line("shot")
at(38.03) both(12, 64)
run(2.5)
""", expect=lambda n, d: (any('#3: yours: tick line, came with its line' in x for x in n), 'the tick line takes it')))
results.append(scenario('AC24. a swing\'s line waiting, not a shot\'s: the hit behind a tick\'s line is the tick\'s, as before', WAND + KNOWN + r"""
at(3.76) line("swing") line("tick")
at(3.79) both(12, 64)
run(2.5)
""", expect=lambda n, d: (any('tick line, came with its line' in x for x in n), 'the tick line takes it')))

print('=' * 100)
print('passed %d of %d' % (sum(1 for r in results if r), len(results)))
