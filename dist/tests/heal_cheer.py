"""A critical heal, celebrated; and far more when the healed one was near death
(Nameplates.lua, "A heal's critical, celebrated": `CH`, `cheer`, `friendHeal`).

Asked for 2026-12-04: "can we really celebrate a heal crit? and also, is there
any way to REALLY celebrate a heal crit when the target is low HP? like can we
really lean into pizazz when someone is saved from the clutches of death?"

Nameplates.lua is loaded whole into mock.lua (the stand-in fct_scenarios.py
uses), with a friend's health given as the game gives it: through a curve,
and as a hidden value in a fight (a table: any sum or comparison on it
raises). Events are played at it and the show's own frames are looked at.

    PYTHONPATH=<folder with lupa> python dist/tests/heal_cheer.py [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..')
MOCK = io.open(os.path.join(HERE, 'mock.lua'), encoding='utf-8').read()
SRC = io.open(os.path.join(ADDON, 'Nameplates.lua'), encoding='utf-8').read()

n, fails = [0], []
def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' ' + str(got)))

SETUP = r'''
-- Curves and health as the game gives them: a hidden value in a fight.
local function evalCurve(c, v)
    local p = c.pts
    if v <= p[1][1] then return p[1][2] end
    for i = 2, #p do
        if v <= p[i][1] then
            local a, b = p[i - 1], p[i]
            if b[1] == a[1] then return b[2] end
            return a[2] + (b[2] - a[2]) * (v - a[1]) / (b[1] - a[1])
        end
    end
    return p[#p][2]
end
C_CurveUtil = { CreateCurve = function()
    local c = { pts = {} }
    function c:AddPoint(x, y) self.pts[#self.pts + 1] = { x, y } end
    function c:SetType() end
    return c
end }
WORLD.health, WORLD.units.player, READS = { me = 1 }, "me", 0
function UnitHealthPercent(unit, predicted, curve)
    local id = WORLD.units[unit]
    if WORLD.noPercent or not id then error("refused") end
    READS = READS + 1
    local v = WORLD.health[id] or 1
    if curve then v = evalCurve(curve, v) end
    if WORLD.combat then return SECRET(v) end
    return v
end
function IsInRaid() return WORLD.raid == true end
C_Spell.IsSpellHelpful = function(id) return id >= 100 end        -- (spells numbered 100 and up help)
function cast(id) fire("UNIT_SPELLCAST_SUCCEEDED", "player", "guid", id) end
function friend(unit, id, health) WORLD.units[unit] = id; WORLD.health[id] = health or 1 end
function health(unit, v) WORLD.health[WORLD.units[unit]] = v; fire("UNIT_HEALTH", unit) end
function val(a) if issecretvalue(a) then return a.v end return a end
NP = ns.modules.Nameplates
CH = NP.Cheer
NP:OnInit({ enabled = true, numbersMode = "ours", numbersHealCrit = MODE })
fire("PLAYER_ENTERING_WORLD")
run(12)
START_DRAWS = #LOG
function playing()
    local k = 0
    for _, c in ipairs(CH.list) do if c.live then k = k + 1 end end
    return k
end
function newest()        -- the show most lately begun
    local best
    for _, c in ipairs(CH.list) do if c.live and (not best or c.age < best.age) then best = c end end
    return best
end
function strength() local c = newest() return c and val(c.save.__alpha) end
function hidden() local c = newest() return c and issecretvalue(c.save.__alpha) end
function diag(key) return MinimalUIDB.healdiag and MinimalUIDB.healdiag[key] or 0 end
-- how many of a show's parts are lit, by kind
function lit(c, list)
    local k = 0
    for _, q in ipairs(list) do if ((q.tx or q).__va or 0) > 0 then k = k + 1 end end
    return k
end
function fight() WORLD.combat = true; fire("PLAYER_REGEN_DISABLED") end
function mob(unit, id)
    WORLD.units[unit] = id
    WORLD.plates[unit] = WORLD.plates[unit] or CreateFrame("Frame")
    WORLD.threat[id] = true
end
'''

def world(mode=None, pre=''):
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(MOCK)
    load = rt.eval('function(src, name) local f, e = loadstring(src, name); if not f then error(e) end; return f end')
    rt.globals()['__chunk'] = load(SRC, 'Nameplates.lua')
    rt.execute('__chunk("Meniscus", ns)')
    rt.execute('MODE = %s' % ('nil' if mode is None else '"%s"' % mode))
    rt.execute(pre)
    rt.execute(SETUP)
    return rt

def texts(rt, part):
    """How many times something holding `part` was written as a number since the start."""
    k = 0
    for d in rt.eval('draws(START_DRAWS)').values():
        p = d.split(' ', 3)
        if p[1] in ('text', 'ftext') and part in p[3]:
            k += 1
    return k

def lines(rt):
    k = 0
    for d in rt.eval('draws(START_DRAWS)').values():
        p = d.split(' ', 3)
        if p[1] == 'text' and 'digits' in p[2] and '|Ky' in p[3]:
            k += 1
    return k

# 1. which units, and the reading itself
w = world()
g = w.eval
check('health is kept for you, your target and the group',
      all(g('CH.Watched("%s")' % u) for u in ('player', 'target', 'party3', 'raid17'))
      and not any(g('CH.Watched("%s")' % u) for u in ('nameplate2', 'partypet1', 'raid1target', 'pet', 'focus')))
check('a group heal is taken from the party unit', g('CH.Friend("party2")') and not g('CH.Friend("raid5")') and not g('CH.Friend("nameplate1")'))
w.execute('WORLD.raid = true')
check('... in a raid from the raid unit alone (the same heal comes under both)', g('CH.Friend("raid5")') and not g('CH.Friend("party2")'))
w.execute('WORLD.raid = false friend("party1", "ann", 0.2) WORLD.combat = false')
check('near death: all of it at a fifth of the health', g('CH.Read("party1")') == 1, g('CH.Read("party1")'))
w.execute('WORLD.health.ann = 0.36')
check('... half of it between the two marks', abs(g('CH.Read("party1")') - 0.5) < 1e-6, g('CH.Read("party1")'))
w.execute('WORLD.health.ann = 0.5')
check('... none of it at half health', g('CH.Read("party1")') == 0, g('CH.Read("party1")'))
w.execute('WORLD.combat = true WORLD.health.ann = 0.1')
check('... a hidden value in a fight, handed on as it is', g('issecretvalue(CH.Read("party1"))') and g('val(CH.Read("party1"))') == 1)
w.execute('WORLD.noPercent = true A1 = CH.Read("party1") A2 = CH.Read("party1") WORLD.noPercent = nil')
check('... refused by the game: nothing, and noted once',
      g('A1 == nil and A2 == nil') and sum(v for k, v in dict(g('MinimalUIDB.healdiag')).items() if 'could not be read' in k) == 1)

# 2. the health BEFORE the heal, whichever of the two the game sends first
w = world()
g = w.eval
w.execute('friend("party1", "ann", 0.2) fight() health("party1", 0.2) run(3)')
w.execute('health("party1", 0.8) A, HOW = CH.Before("party1", GetTime())')
check('health moved first, then the report: the reading before that move', g('val(A)') == 1 and g('issecretvalue(A)'), (g('val(A)'), g('HOW')))
check('... on record', g('diag("order: health had moved in the instant before the heal\'s report")') == 1, dict(g('MinimalUIDB.healdiag')))
w.execute('run(3) health("party1", 0.2) run(3) B = CH.Before("party1", GetTime()) health("party1", 0.8)')
check('the report first, then the health: the last reading', g('val(B)') == 1, g('val(B)'))
check('... on record, both halves', g('diag("order: health had not moved in the 0.1 s before the heal\'s report")') == 1
      and g('diag("order: health moved in the instant after the heal\'s report")') == 1, dict(g('MinimalUIDB.healdiag')))
w.execute('run(3) C = CH.Before("party1", GetTime())')
check('healed and well: none of it', g('val(C)') == 0, g('val(C)'))
w.execute('health("party1", 0.7) run(0.02) health("party1", 0.6) run(0.02) health("party1", 0.5) run(0.02) health("party1", 0.2) D, HOW = CH.Before("party1", GetTime())')
check('every reading only just made: the oldest of them', g('val(D)') == 0 and 'oldest' in g('HOW'), (g('val(D)'), g('HOW')))
w.execute('for i = 1, 9 do run(0.2) health("party1", 0.5) end')
check('four readings kept for a unit, no more', g('#CH.samples.party1') == 4, g('#CH.samples.party1'))
w.execute('friend("party2", "bob", 0.1) E, HOW = CH.Before("party2", GetTime())')
check('no reading kept: read as the heal is reported', g('val(E)') == 1 and 'none kept' in g('HOW'), g('HOW'))
w.execute('friend("nameplate3", "ann") WORLD.health.ann = 0.2 health("party1", 0.2) run(1) F = CH.Before("nameplate3", GetTime())')
check('a nameplate that is a group member: that member\'s readings', g('CH.TokenOf("nameplate3")') == 'party1' and g('val(F)') == 1)
w.execute('friend("target", "cat", 0.2) health("target", 0.2) run(1)')
check('the target is read too', g('#CH.samples.target') == 1)
w.execute('fire("PLAYER_TARGET_CHANGED")')
check('a new target: the old one\'s readings are gone', g('CH.samples.target == nil') and g('CH.samples.party1 ~= nil'))
w.execute('fire("GROUP_ROSTER_UPDATE")')
check('the group changed: all readings gone', g('next(CH.samples) == nil'))
w.execute('READS = 0 health("nameplate3", 0.5) fire("UNIT_HEALTH", "pet")')
check('an enemy\'s or a pet\'s health is not read', g('READS') == 0, g('READS'))
for mode in ('cheer', 'plain'):
    w2 = world(mode)
    w2.execute('friend("party1", "ann", 0.2) READS = 0 health("party1", 0.2)')
    check('set to "%s": no health is read at all' % mode, w2.eval('READS') == 0 and w2.eval('next(CH.samples) == nil'))

# 3. the show itself
w = world()
g = w.eval
w.execute('HOST = CreateFrame("Frame") C = CH.Play(HOST, nil, 500, 300, nil)')
check('a cheer: shown, at the number\'s place', g('C.__shown') and g('C.__point[4]') == 500 and g('C.__point[5]') == 300, (g('C.__point[4]'), g('C.__point[5]')))
check('... with no rescue', g('C.rescue') is False and g('C.save.__alpha') == 0)
w.execute('run(0.1) Y1 = 0 for _, q in ipairs(C.motes) do Y1 = Y1 + q.tx.__point[5] end')
check('... a ring of light and a streak across', g('C.ring.__va') > 0.3 and g('C.streak.__va') > 0.3 and g('C.ring.__tex').endswith('halo.tga'))
check('... and a fountain of motes', g('lit(C, C.motes)') >= 10 and g('#C.motes') == 14, g('lit(C, C.motes)'))
check('... nothing of the rescue lit', g('lit(C, C.rays)') == 0 and g('lit(C, C.gold)') == 0 and (g('C.glow.__va') or 0) == 0)
w.execute('R1 = C.ring.__w run(0.4) Y2 = 0 for _, q in ipairs(C.motes) do Y2 = Y2 + q.tx.__point[5] end')
check('... the ring runs outward', g('C.ring.__w') > g('R1') + 40, (g('R1'), g('C.ring.__w')))
check('... the motes go UP', g('Y2') > g('Y1') + 14 * 15, (g('Y1'), g('Y2')))
w.execute('run(2.3)')
check('... over in under three seconds: put away, all dark', g('C.live') is False and not g('C.__shown') and g('lit(C, C.motes)') == 0
      and g('C.ring.__va') == 0 and g('C.streak.__va') == 0 and not g('CH.driver.__shown'))

w.execute('C = CH.Play(HOST, nil, 500, 300, 1) run(0.01) G0 = C.glow.__va')
check('a rescue: the holder at full strength', g('C.rescue') is True and g('C.save.__alpha') == 1)
check('... the same frame used again', g('#CH.list') == 1)
w.execute('run(0.26) G1 = C.glow.__va T1 = C.rays[1].tx.__rot run(0.07) GM = C.glow.__va run(0.06) G2 = C.glow.__va run(0.6) G3 = C.glow.__va T2 = C.rays[1].tx.__rot')
check('... a glow that beats twice (down, up again through a rise, not a jump), then goes out slowly',
      g('G0') > g('G1') + 0.2 and g('GM') > g('G1') + 0.1 and g('G2') > g('GM') + 0.1 and g('G3') < g('G2'), (g('G0'), g('G1'), g('GM'), g('G2'), g('G3')))
check('... ten rays, lit, and turning', g('#C.rays') == 10 and g('lit(C, C.rays)') == 10 and g('T1') != g('T2') and g('C.rays[1].tx.__tex').endswith('ray.tga'),
      (g('lit(C, C.rays)'), g('T1'), g('T2')))
check('... two more rings and the golden motes', g('C.rings[1].__va') > 0 and g('C.rings[2].__va') > 0 and g('lit(C, C.gold)') >= 12, g('lit(C, C.gold)'))
check('... every part of it in the one holder', all(g('C.%s.__parent == C.save' % p) for p in ('glow', 'rings[1]', 'rings[2]', 'rays[1].tx', 'rays[10].tx', 'gold[1].tx', 'gold[20].tx', 'gold[1].h'))
      and all(g('C.%s.__parent == C' % p) for p in ('ring', 'streak', 'motes[1].tx')))
w.execute('run(2)')
check('... all dark at its end', g('C.live') is False and g('lit(C, C.rays)') == 0 and g('lit(C, C.gold)') == 0 and g('C.glow.__va') == 0 and g('C.save.__alpha') == 0)

w.execute('H = SECRET(0.6) C = CH.Play(HOST, nil, 500, 300, H) run(1)')
check('a hidden reading: the holder is drawn at that very value, never looked at', g('C.save.__alpha == H') and g('C.rescue') is True)
w.execute('run(3) WORLD.noHiddenAlpha = true C = CH.Play(HOST, nil, 500, 300, SECRET(1)) run(0.1)')
check('a game that will not draw at a hidden strength: the cheer alone, and noted',
      g('C.rescue') is False and g('C.save.__alpha') == 0 and g('C.ring.__va') > 0 and g('diag("a frame would not be drawn at the reading\'s strength")') == 1)
w.execute('WORLD.noHiddenAlpha = nil run(3) PLATE = CreateFrame("Frame") C = CH.Play(HOST, PLATE, 12, 4, nil)')
check('over a nameplate: hung from its top', g('C.__point[2] == PLATE') and g('C.__point[3]') == 'TOP' and g('C.__point[4]') == 12)
w.execute('run(3) for i = 1, 3 do CH.Play(HOST, nil, 100 * i, 300, nil) run(0.2) end FIRST = CH.list[1] N3 = playing() X = CH.Play(HOST, nil, 900, 300, nil)')
check('three at once, and a fourth takes the place of the one furthest along', g('N3') == 3 and g('#CH.list') == 3 and g('X == FIRST') and g('X.age') == 0 and g('X.__point[4]') == 900,
      (g('N3'), g('#CH.list')))

# 4. in the game's own order of things: a heal of yours on a group member
def party(code, mode=None):
    w = world(mode)
    w.execute('friend("party1", "ann", 0.2) fight() health("party1", 0.2) run(2)')
    w.execute(code)
    return w

w = party('cast(100) health("party1", 0.8) hit("party1", 400, 2, "CRITICAL", "HEAL") P, S, HID = playing(), strength(), hidden() run(0.1) line("heal") run(1.5)')
g = w.eval
check('a critical heal of yours on a party member near death: its number, from the report', texts(w, 'amount(400)') == 3, texts(w, 'amount(400)'))
check('... cheered', g('P') == 1 and g('diag("cheered: a critical heal of yours, on a group member")') == 1, dict(g('MinimalUIDB.healdiag')))
check('... as a rescue: the holder at the full, hidden, reading', g('S') == 1 and g('HID') is True, g('S'))
check('... its line, when it comes, is not drawn as a second number', lines(w) == 0, lines(w))
check('... on record: heals do come under party units', g('diag("heal reported on partyN")') == 1 and g('diag("critical heal reported on partyN")') == 1)

w = party('cast(100) hit("party1", 400, 2, "CRITICAL", "HEAL") S = strength() health("party1", 0.8) run(1)')
check('the same with the report before the health: a rescue all the same', w.eval('S') == 1, w.eval('S'))

w = party('health("party1", 0.9) run(2) cast(100) hit("party1", 400, 2, "CRITICAL", "HEAL") P, S = playing(), strength()')
check('a critical heal on someone well: cheered, and none of the rescue seen', w.eval('P') == 1 and w.eval('S') == 0, (w.eval('P'), w.eval('S')))

w = party('cast(100) hit("party1", 400, 2, "", "HEAL") P = playing() run(1)')
check('a heal that is no critical: its number, no show', texts(w, 'amount(400)') == 1 and w.eval('P') == 0, (texts(w, 'amount(400)'), w.eval('P')))

w = party('hit("party1", 400, 2, "CRITICAL", "HEAL") P0 = playing() health("party1", 0.8) run(0.2) line("heal") run(0.6) P, S = playing(), strength() run(1)')
g = w.eval
check('no cast of yours behind it: nothing at the report', g('P0') == 0)
check('... a heal line of yours claims it: drawn from the report, in the line\'s place', texts(w, 'amount(400)') == 3 and lines(w) == 0, (texts(w, 'amount(400)'), lines(w)))
check('... cheered, and a rescue by the reading taken AT the report', g('P') == 1 and g('S') == 1, (g('P'), g('S')))

w = party('hit("party1", 400, 2, "CRITICAL", "HEAL") run(3)')
check('no cast and no line (another healer\'s): nothing drawn, no show', texts(w, 'amount(400)') == 0 and w.eval('playing()') == 0 and w.eval('#CH.list') == 0)

w = party('line("heal") run(1.5)')
check('a heal line with no report at all: drawn from the line, as before', lines(w) == 1, lines(w))

w = party('WORLD.units.target = "ann" cast(100) hit("party1", 400, 2, "CRITICAL", "HEAL") hit("target", 400, 2, "CRITICAL", "HEAL") run(1)')
check('the healed one is your target: shown once (from the target\'s report), cheered once',
      texts(w, 'amount(400)') == 3 and w.eval('#CH.list') == 1 and w.eval('diag("cheered: a critical heal of yours")') == 1,
      (texts(w, 'amount(400)'), dict(w.eval('MinimalUIDB.healdiag'))))

w = party('WORLD.raid = true friend("raid3", "ann") cast(100) hit("party1", 400, 2, "CRITICAL", "HEAL") hit("raid3", 400, 2, "CRITICAL", "HEAL") run(1)')
check('in a raid, reported under a party and a raid unit: shown once', texts(w, 'amount(400)') == 3 and w.eval('#CH.list') == 1, texts(w, 'amount(400)'))

w = party('friend("raid3", "me") WORLD.raid = true cast(100) hit("raid3", 400, 2, "CRITICAL", "HEAL") run(1)')
check('your own raid unit: left to the report on you', texts(w, 'amount(400)') == 0, texts(w, 'amount(400)'))

w = party('NP.db.numbersHealsOut = false cast(100) hit("party1", 400, 2, "CRITICAL", "HEAL") run(1)')
check('"Your heals on others" off: nothing', texts(w, 'amount(400)') == 0 and w.eval('#CH.list') == 0)

# 5. a heal on you
w = world()
g = w.eval
w.execute('fight() health("player", 0.15) run(2) health("player", 0.7) hit("player", 250, 2, "CRITICAL", "HEAL") P, S = playing(), strength() run(1)')
check('a critical heal on you, near death: cheered as a rescue, whoever cast it', g('P') == 1 and g('S') == 1 and g('diag("cheered: a critical heal on you")') == 1, (g('P'), g('S')))
w.execute('run(3) hit("player", 250, 2, "", "HEAL") run(0.1)')
check('a plain heal on you: no show', g('playing()') == 0)

# 6. the setting
w = party('cast(100) hit("party1", 400, 2, "CRITICAL", "HEAL") P, S, R = playing(), strength(), newest().rescue', 'cheer')
check('set to "Celebrated": the cheer, and no rescue whatever the health', w.eval('P') == 1 and w.eval('S') == 0 and w.eval('R') is False, (w.eval('P'), w.eval('S')))
w = party('cast(100) hit("party1", 400, 2, "CRITICAL", "HEAL") run(0.5)', 'plain')
check('set to "As any critical": its number as a critical, no show made', texts(w, 'amount(400)') == 3 and w.eval('#CH.list') == 0)

# a critical heal's number is larger and stays longer than a hit's critical
SCALE = r'''
local best
for _, e in ipairs(LOG) do if issecretvalue(e.text) and e.text.v == 400 then best = e.o end end
ITEM = best and best.__parent and best.__parent.__parent and best.__parent.__parent.__parent
'''
def number_scale(mode):
    w = party('cast(100) hit("party1", 400, 2, "CRITICAL", "HEAL") run(0.6)', mode)
    w.execute(r'''
    SC, LIFE = nil, nil
    for _, e in ipairs(LOG) do
        if issecretvalue(e.text) and e.text.v == 400 then
            local o = e.o
            while o and not o.scale do o = o.__parent end
            if o then SC, LIFE = o.scale, o.life end
        end
    end''')
    return w.eval('SC'), w.eval('LIFE')
plain, cheered = number_scale('plain'), number_scale('save')
check('a celebrated heal\'s number: a fifth larger than a hit\'s critical, and up half a second longer',
      plain[0] and cheered[0] and abs(cheered[0] / plain[0] - 1.2) < 1e-6 and abs(cheered[1] - plain[1] - 0.5) < 1e-6, (plain, cheered))

# 7. not for a hit
w = world()
w.execute('mob("nameplate1", "wolf") WORLD.units.target = "wolf" fight() line("swing") run(0.26) hit("nameplate1", 90, 1, "CRITICAL") hit("target", 90, 1, "CRITICAL") run(1)')
check('a critical HIT on an enemy: its number, and no show', texts(w, 'amount(90)') == 3 and w.eval('#CH.list') == 0 and w.eval('diag("heal reported on nameplateN")') == 0,
      texts(w, 'amount(90)'))

# 8. /men cheer
w = world()
g = w.eval
w.execute('ns.commands.cheer("") P1, S1 = playing(), strength() run(3) ns.commands.cheer("save") P2, S2 = playing(), strength()')
check('/men cheer: the cheer, to look at', g('P1') == 1 and g('S1') == 0, (g('P1'), g('S1')))
check('/men cheer save: the rescue at full strength', g('P2') == 1 and g('S2') == 1, (g('P2'), g('S2')))
w.execute('NP.CheerTry = nil OKC = pcall(ns.commands.cheer, "")')
check('... with our numbers not built: says so, no error', g('OKC') is True)

# 9. an error in a group heal's handling costs no other number
w = party('local old = UIParent.GetWidth cast(100) UIParent.GetWidth = function() error("boom") end OKH = pcall(hit, "party1", 400, 2, "CRITICAL", "HEAL") '
          'UIParent.GetWidth = old mob("nameplate1", "wolf") WORLD.units.target = "wolf" line("swing") run(0.26) hit("nameplate1", 90, 1) hit("target", 90, 1) run(1)')
check('something raising inside a group heal: caught and noted, not thrown out of the handler',
      w.eval('OKH') is True and any('a group heal' in k for k in dict(w.eval('MinimalUIDB.healdiag')).keys()), dict(w.eval('MinimalUIDB.healdiag')))
check('... and the next hit is drawn as ever', texts(w, 'amount(90)') + lines(w) >= 1, (texts(w, 'amount(90)'), lines(w), list(w.eval('draws(START_DRAWS)').values())[-4:]))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
