"""Mana spent stirs the liquid (Orbs.lua, 'The stir': Orbs.STIR, StirNew, StirKick, StirStep, StirRest, StirTurn,
StirCoords, StirLay).

The player, of the mana orb's clouds: "can the clouds be also affected by mana expenditure? like the motes move
around and then settle, same with the clouds and eddies and currents?" The block is run as it stands; a slow
pattern is a window on a repeating texture, so what is SEEN is worked out here from the window the block asks for.

    PYTHONPATH=<folder with lupa> python dist/tests/mana_stir.py [addon folder]
"""
import io, math, os, sys
from lupa import lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Orbs.lua'), encoding='utf-8').read()
A, B = '-- ── The stir: mana spent moves the liquid', '-- ── end of the stir'
BLOCK = SRC[SRC.index(A):SRC.index(B)] if A in SRC and B in SRC else ''

RES = []


def check(name, ok, got=None):
    RES.append(bool(ok))
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok or got is None else '   got: %r' % (got,)))


def game(rnd):
    """rnd: the numbers the game's dice give, in order (the last one for ever after)."""
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute('Orbs = {} DICE = { %s } DI = 0 function rnd() DI = math.min(DI + 1, #DICE) return DICE[DI] end' % ', '.join(repr(x) for x in rnd))
    lua.execute('CALLS = {} TEX = {} function TEX:SetTexCoord(...) CALLS[#CALLS + 1] = { ... } end')
    lua.execute(BLOCK)
    lua.execute('S = Orbs.StirNew()')
    return lua


def run(lua, secs, dt=0.02):
    lua.execute('TURNED = 0 for i = 1, %d do TURNED = TURNED + Orbs.StirStep(S, %r) end' % (round(secs / dt), dt))
    return lua.eval('TURNED')


def lay(lua, i):
    return [lua.eval('S.lay[%d].%s' % (i, f)) for f in ('ox', 'oy', 'vx', 'vy')]


def wrap(x):
    """An offset on a repeating texture, as the nearest way round."""
    return (x + 0.5) % 1 - 0.5


def seen(dox, doy, z, ang):
    """How far what is seen moved on the screen (x right, y down, in orb widths) when the window moved (dox, doy)."""
    c, s = math.cos(-ang), math.sin(-ang)
    return -(c * dox - s * doy) / z, -(s * dox + c * doy) / z


MID = [0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.9]   # straight down, the middle strength, three times; then the turn's side
lua = game(MID)
SIZE = list(lua.eval('Orbs.STIR.SIZE').values())
G = lambda k: lua.eval('Orbs.STIR.' + k)

# 1. At rest.
check('1a the block is there, and three patterns with the windows they have always had', BLOCK != '' and SIZE == [0.75, 0.45, 0.6], SIZE)
check('1b new: nothing shoved, nothing turned, at rest', all(lay(lua, i) == [0, 0, 0, 0] for i in (1, 2, 3)) and lua.eval('S.ang') == 0 and lua.eval('S.w') == 0 and lua.eval('S.live') is False)
check('1c a frame at rest turns nothing and changes nothing', lua.eval('Orbs.StirStep(S, 0.02)') == 0 and lay(lua, 1) == [0, 0, 0, 0])
lua.execute('Orbs.StirLay(TEX, S, 1, 0.1, 0.2) Orbs.StirLay(TEX, S, 2, 0.3, 0.4) Orbs.StirLay(TEX, S, 3, 0.5, 0.6)')
calls = [list(c.values()) for c in lua.eval('CALLS').values()]
check('1d never stirred: each window is set with four numbers, to the number what it was before',
      all(len(c) == 4 for c in calls) and all(abs(a - b) < 1e-12 for c, w in zip(calls, ([0.1, 0.85, 0.2, 0.95], [0.3, 0.75, 0.4, 0.85], [0.5, 1.1, 0.6, 1.2])) for a, b in zip(c, w)), calls)

# 2. A spend shoves each pattern away from the surface, and it comes to rest.
lua.execute('Orbs.StirKick(S, 1, rnd)')
check('2a a spend: alive, every pattern moving, the liquid turning', lua.eval('S.live') is True and all(abs(lay(lua, i)[3]) > 0.01 for i in (1, 2, 3)) and abs(lua.eval('S.w')) > 0.3)
w0 = lua.eval('S.w')
check('2b the first speed of the turn is the least plus the spend\'s', abs(abs(w0) - (G('TURN0') + G('TURN1'))) < 1e-12, w0)
first = lua.eval('Orbs.StirStep(S, 0.02)')
check('2c a frame turns the liquid by its speed, less what the speed lost in the frame', w0 * 0.02 * 0.97 < first < w0 * 0.02, first)
early = [seen(wrap(lay(lua, i)[0]), wrap(lay(lua, i)[1]), SIZE[i - 1], 0) for i in (1, 2, 3)]
check('2d what is seen goes DOWN (away from the burn at the surface), each pattern as far in orb widths', all(abs(x) < 1e-9 and y > 0 for x, y in early) and max(y for _, y in early) - min(y for _, y in early) < 1e-9, early)
total = first + run(lua, 8)
far = [seen(wrap(lay(lua, i)[0]), wrap(lay(lua, i)[1]), SIZE[i - 1], 0) for i in (1, 2, 3)]
want = G('PUSH0') + G('PUSH1')
check('2e come to rest, each has gone the shove\'s whole way: least plus the spend\'s, in orb widths', all(abs(y - want) < 1e-4 and abs(x) < 1e-9 for x, y in far), (far, want))
check('2f and it IS at rest: no speed left, no turning, the frames after change nothing', lua.eval('S.live') is False and lua.eval('S.w') == 0 and all(lay(lua, i)[2:] == [0, 0] for i in (1, 2, 3))
      and lua.eval('Orbs.StirStep(S, 0.02)') == 0)
check('2g the liquid turned as far as its first speed over its winding down, and stays there (nothing swings back)',
      abs(abs(total) - abs(w0) / G('WIND')) < 0.003 and abs(wrap(lua.eval('S.ang') / (2 * math.pi)) * 2 * math.pi - total) < 1e-6, (total, lua.eval('S.ang')))
lua2 = game(MID)
lua2.execute('Orbs.StirKick(S, 1, rnd)')
run(lua2, 2)
part = seen(wrap(lay(lua2, 1)[0]), wrap(lay(lua2, 1)[1]), SIZE[0], 0)[1]
check('2i most of the way after two seconds, fast first (more in the first half second than in the next)', part > 0.95 * want, part)
lua2 = game(MID)
lua2.execute('Orbs.StirKick(S, 1, rnd)')
run(lua2, 0.5)
a = seen(wrap(lay(lua2, 1)[0]), wrap(lay(lua2, 1)[1]), SIZE[0], 0)[1]
run(lua2, 0.5)
b = seen(wrap(lay(lua2, 1)[0]), wrap(lay(lua2, 1)[1]), SIZE[0], 0)[1] - a
check('2j fast at first, slowing', a > 1.5 * b > 0, (a, b))
check('2k an offset stays within one turn of the texture', all(0 <= v < 1 for i in (1, 2, 3) for v in lay(lua, i)[:2]))

# 3. A small spend, a large one.
def gone(strength, dice=MID):
    l = game(dice)
    l.execute('Orbs.StirKick(S, %r, rnd)' % strength)
    w = l.eval('S.w')
    run(l, 8)
    return seen(wrap(lay(l, 1)[0]), wrap(lay(l, 1)[1]), SIZE[0], 0), abs(w)
(sx, sy), sw = gone(0.2)
(bx, by), bw = gone(1)
check('3a a small spend shoves and turns less than a large one, but is seen', 0.1 < sy < by and 0.3 < sw < bw, (sy, by, sw, bw))
check('3b a spend past the top counts as the top, one under nothing as nothing', gone(7) == gone(1) and gone(-3) == gone(0))

# 4. Each to its own side, and no two spends alike.
(lx, ly), _ = gone(1, [0.0, 0.5] * 3 + [0.9])
(rx, ry), _ = gone(1, [1.0, 0.5] * 3 + [0.9])
fan = G('FAN')
check('4a the dice lean a shove to either side of straight down, by the fan at most', abs(math.atan2(lx, ly) + fan) < 0.02 and abs(math.atan2(rx, ry) - fan) < 0.02 and ly > 0 and ry > 0, (lx, ly, rx, ry))
(_, weak), _ = gone(1, [0.5, 0.0] * 3 + [0.9])
(_, hard), _ = gone(1, [0.5, 1.0] * 3 + [0.9])
check('4b and make it three quarters to five quarters as far', abs(weak - 0.75 * want) < 1e-4 and abs(hard - 1.25 * want) < 1e-4, (weak, hard))
l = game([0.0, 0.5, 1.0, 0.5, 0.5, 0.5, 0.9])
l.execute('Orbs.StirKick(S, 1, rnd)')
run(l, 8)
xs = [seen(wrap(lay(l, i)[0]), wrap(lay(l, i)[1]), SIZE[i - 1], 0)[0] for i in (1, 2, 3)]
check('4c each pattern has its own throw of the dice: the three shear apart', xs[0] < -0.1 and xs[1] > 0.1 and abs(xs[2]) < 1e-9, xs)
check('4d the turn\'s side is the dice\'s', game(MID[:6] + [0.1]).eval('(function() Orbs.StirKick(S, 1, rnd) return S.w end)()') < 0 < w0)

def far_at(dt):
    l = game(MID)
    l.execute('Orbs.StirKick(S, 1, rnd)')
    t = run(l, 8, dt)
    return seen(wrap(lay(l, 1)[0]), wrap(lay(l, 1)[1]), SIZE[0], 0)[1], t
(f1, t1), (f2, t2) = far_at(0.005), far_at(0.05)
check('4e as far, and turned as far, at 200 frames a second as at 20', abs(f1 - f2) < 1e-4 and abs(t1 - t2) < 1e-3, (f1, f2, t1, t2))

# 5. Spends in a row.
l = game(MID[:6] + [0.9, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.1])
l.execute('Orbs.StirKick(S, 0.5, rnd)')
run(l, 0.4)
w1 = l.eval('S.w')
l.execute('Orbs.StirKick(S, 0.5, rnd)')
w2 = l.eval('S.w')
check('5a a spend while it still turns pushes the SAME way round (the dice are not asked)', w1 > 0 and abs(w2 - (w1 + G('TURN0') + G('TURN1') * 0.5)) < 1e-12, (w1, w2))
l = game(MID[:6] + [0.1])
for _ in range(12):
    l.execute('Orbs.StirKick(S, 1, rnd)')
check('5b however many, the current never runs faster than its top speed', abs(l.eval('S.w') + G('MAX')) < 1e-12 and G('MAX') < 2.6, l.eval('S.w'))
run(l, 10)
check('5c and that too comes to rest', l.eval('S.live') is False)

# 6. A liquid already turned: the shove still goes down on the screen.
for ang in (0.6, 1.9, 4.0):
    l = game(MID)
    l.execute('S.ang = %r Orbs.StirKick(S, 1, rnd)' % ang)
    l.execute('Orbs.StirStep(S, 0.0001)')
    x, y = seen(wrap(lay(l, 1)[0]), wrap(lay(l, 1)[1]), SIZE[0], ang)
    check('6a turned %.1f already: the first of the shove is seen going straight down' % ang, y > 0 and abs(x) < 1e-6 * max(1, y / 1e-6) and abs(math.atan2(x, y)) < 1e-3, (x, y))

# 7. The turned window.
got = lua.eval('{ Orbs.StirCoords(0.1, 0.2, 0.6, 0) }')
check('7a not turned: the plain window, corners in the order the game takes them (upper left, lower left, upper right, lower right)',
      all(abs(a - b) < 1e-12 for a, b in zip(got.values(), [0.1, 0.2, 0.1, 0.8, 0.7, 0.2, 0.7, 0.8])), list(got.values()))
for ang in (0.3, 1.2, 2.5, 5.0):
    c = list(lua.eval('{ Orbs.StirCoords(0.1, 0.2, 0.6, %r) }' % ang).values())
    P = [(c[0], c[1]), (c[2], c[3]), (c[4], c[5]), (c[6], c[7])]   # UL LL UR LR
    d = lambda p, q: math.hypot(p[0] - q[0], p[1] - q[1])
    mid = (sum(p[0] for p in P) / 4, sum(p[1] for p in P) / 4)
    check('7b turned %.1f: still a square of the same size about the same middle (nothing stretched or sheared)' % ang,
          all(abs(d(P[i], P[j]) - 0.6) < 1e-9 for i, j in ((0, 1), (0, 2), (3, 1), (3, 2))) and abs(d(P[0], P[3]) - 0.6 * math.sqrt(2)) < 1e-9
          and abs(mid[0] - 0.4) < 1e-9 and abs(mid[1] - 0.5) < 1e-9, P)
c = list(lua.eval('{ Orbs.StirCoords(0, 0, 1, math.pi / 2) }').values())
check('7c a quarter turn: the screen\'s upper left shows what was at the upper right, so what is seen went round against the clock',
      abs(c[0] - 1) < 1e-9 and abs(c[1] - 0) < 1e-9 and abs(c[2] - 0) < 1e-9 and abs(c[3] - 0) < 1e-9, c)
t = list(lua.eval('{ Orbs.StirTurn(1, 0, math.pi / 2) }').values())
check('7d and a point of the liquid (y up) turned the same amount goes the same way round: from the right to the top', abs(t[0]) < 1e-9 and abs(t[1] - 1) < 1e-9, t)
t = list(lua.eval('{ Orbs.StirTurn(3, 4, 0.7) }').values())
check('7e a turned point keeps its distance from the middle', abs(math.hypot(*t) - 5) < 1e-9, t)
lua.execute('CALLS = {} S.lay[2].ox, S.lay[2].oy = 0.25, 0.5 Orbs.StirLay(TEX, S, 2, 0.3, 0.4)')
c = list(lua.eval('CALLS[1]').values())
w = list(lua.eval('{ Orbs.StirCoords(0.55, 0.9, 0.45, S.ang) }').values())
check('7f stirred: the window is set with eight numbers, moved by the shove and turned by the liquid\'s turn', len(c) == 8 and all(abs(a - b) < 1e-12 for a, b in zip(c, w)) and lua.eval('S.ang') != 0, c)

# 8. Put to rest (the orb hidden).
l = game(MID)
l.execute('Orbs.StirKick(S, 1, rnd)')
run(l, 0.3)
keep = [lay(l, i)[:2] for i in (1, 2, 3)], l.eval('S.ang')
l.execute('Orbs.StirRest(S)')
check('8a put to rest: where it is, no speed, no turning', ([lay(l, i)[:2] for i in (1, 2, 3)], l.eval('S.ang')) == keep and l.eval('S.live') is False and l.eval('S.w') == 0
      and all(lay(l, i)[2:] == [0, 0] for i in (1, 2, 3)) and l.eval('Orbs.StirStep(S, 0.02)') == 0)

# 9. In the orb itself.
def part(a, b):
    i = SRC.index(a)
    return SRC[i:SRC.index(b, i)]
BURST = part('    function M:Burst(strength, share)', '    M.disturb, M.ct = 0, 0')
UPDATE = part('    M:SetScript("OnUpdate", function(self, dt)', '    M:SetScript("OnHide", function(self)')
HIDE = part('    M:SetScript("OnHide", function(self)', '    end)')
check('9a a spend stirs, by its strength and the game\'s dice', 'Orbs.StirKick(self.stir, strength, math.random)' in BURST)
check('9b the orb has its stir from its making', '    M.stir = Orbs.StirNew()\n' in SRC)
check('9c every frame: one step, then each of the three patterns laid by it', UPDATE.count('Orbs.StirStep(') == 1 and 'local turn = Orbs.StirStep(stir, dt)' in UPDATE
      and all('Orbs.StirLay(self.c%d, stir, %d, u%d, v%d)' % (i, i, i, i) in UPDATE for i in (1, 2, 3))
      and UPDATE.index('Orbs.StirStep(') < UPDATE.index('Orbs.StirLay(') and 'self.c1:SetTexCoord' not in UPDATE)
check('9d an eddy rides its own slow current AND the turn', 'e.x, e.y = Orbs.StirTurn(e.x, e.y, e.flow * dt + turn)' in UPDATE)
check('9e a mote rides the turn, kept under the surface', 'm.x, m.y = Orbs.StirTurn(m.x, m.y, turn)\n                    if not self.secret and m.y > self.surf - 3 then m.y = self.surf - 3 end' in UPDATE
      and 'if turn ~= 0 then' in UPDATE)
check('9f the shove a spend already gave motes and eddies is still there', 'm.ix, m.iy = math.cos(a) * v, math.sin(a) * v' in BURST and 'e.ix = (e.ix or 0)' in BURST)
check('9g hidden: put to rest', 'Orbs.StirRest(self.stir)' in HIDE)
check('9h the window sizes in the block are the ones the patterns were made for (their drift is written for them)', 'u1 + 0.75' not in UPDATE and 'u3 + 0.6' not in UPDATE)

print('\n%d checks, %d failed' % (len(RES), len(RES) - sum(RES)))
sys.exit(0 if all(RES) else 1)
