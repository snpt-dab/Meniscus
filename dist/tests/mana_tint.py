"""The class's colour in the mana orb's swirls (Orbs.lua, "The class in the mana").

Asked for on 0.1.838: "add some color to the mana swirls in the mana orb, to
jive with the class that's casting the spell ... Priests and Paladins get a
kind of holy-yellow swirl, warlocks get a kind of deep purple-blackish
swirl, but subtle".

Run here: the block itself and the orb's own colour wheel (`hueRGB`), against
a stand-in that says which class the player is. What can be checked without
eyes: which classes get a colour and which way it leans, that the prism
survives (the colours still differ from one another, only less), that it is
a pull part of the way and never past, that switching it off or a class
without one changes nothing, and that the three kinds of swirl go through it.

    PYTHONPATH=<folder with lupa> python dist/tests/mana_tint.py [-v] [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Orbs.lua'), encoding='utf-8').read()


def part(a, b):
    i = SRC.index(a)
    return SRC[i:SRC.index(b, i)]


HUE = part('local function hueRGB(h)', 'local function buildMana(f)').split('-- ── The class in the mana')[0].replace('local function hueRGB', 'function hueRGB')
BLOCK = part('-- ── The class in the mana', '-- ── end of the class in the mana')
UPDATE = part('    M:SetScript("OnUpdate", function(self, dt)', '    M:SetScript("OnHide", function(self)')

fails, n = [], [0]


def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' (' + str(extra) + ')') if extra != '' and not ok else ''))


def game(cls, switch=None):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute('Orbs = { db = {} } CLASS = %s function UnitClass() return "x", CLASS end' % ('"%s"' % cls if cls else 'nil'))
    if switch is not None:
        lua.execute('Orbs.db.classMana = %s' % ('true' if switch else 'false'))
    lua.execute(HUE)
    lua.execute(BLOCK)
    lua.execute('''
function wheel(kind)   -- the prism's colours round the wheel, each pulled to the class's light
  local out, tint = {}, Orbs.ManaTint()
  for i = 0, 23 do
    local r, g, b = hueRGB(i / 24)
    local R, G, B, dim = Orbs.TintMix(r, g, b, tint, Orbs.MANA_TINT[kind])
    out[#out + 1] = { r, g, b, R, G, B, dim }
  end
  return out
end''')
    return lua


def wheel(lua, kind):
    return [tuple(v.values()) for v in lua.eval('wheel("%s")' % kind).values()]


def mean(cols, i):
    return sum(c[i] for c in cols) / len(cols)


def spread(cols, off):
    return max(max(c[off + j] for c in cols) - min(c[off + j] for c in cols) for j in range(3))


# 1. Who gets a colour.
MANA = ('PRIEST', 'PALADIN', 'WARLOCK', 'MAGE', 'DRUID', 'SHAMAN', 'HUNTER')
for c in MANA:
    check(c + ': has a colour', game(c).eval('Orbs.ManaTint() ~= nil'))
for c in ('WARRIOR', 'ROGUE', 'SOMETHINGNEW', None):
    check(str(c) + ': none, the plain prism', game(c).eval('Orbs.ManaTint() == nil'))
check('switched off: none', game('PRIEST', False).eval('Orbs.ManaTint() == nil'))
check('switched on by hand: as by default', game('PRIEST', True).eval('Orbs.ManaTint() ~= nil'))
check('a setting\'s name is not taken for a class', game('eddy').eval('Orbs.ManaTint() == nil'))

# 2. Which way each leans (the three asked for by name, then the rest).
for kind in ('eddy', 'wisp', 'flash'):
    for c in ('PRIEST', 'PALADIN'):
        w = wheel(game(c), kind)
        check('%s, %s: taken together the swirls are a warm yellow (red over green over blue)' % (c, kind), mean(w, 3) > mean(w, 4) > mean(w, 5), (mean(w, 3), mean(w, 4), mean(w, 5)))
    w = wheel(game('WARLOCK'), kind)
    check('WARLOCK, %s: taken together a violet (blue over red over green)' % kind, mean(w, 5) > mean(w, 3) > mean(w, 4), (mean(w, 3), mean(w, 4), mean(w, 5)))
    check('WARLOCK, %s: and darker than the plain prism' % kind, sum(mean(w, i) for i in (3, 4, 5)) < sum(mean(w, i) for i in (0, 1, 2)) - 0.1)
check('PALADIN is the warmer of the two golds', mean(wheel(game('PALADIN'), 'wisp'), 5) < mean(wheel(game('PRIEST'), 'wisp'), 5))
check('WARLOCK is shown dimmer; nobody else is', all(c[6] == 0.8 for c in wheel(game('WARLOCK'), 'wisp')) and all(c[6] == 1 for cl in MANA if cl != 'WARLOCK' for c in wheel(game(cl), 'wisp')))
w = wheel(game('DRUID'), 'wisp')
check('DRUID: green leads', mean(w, 4) > mean(w, 3) and mean(w, 4) > mean(w, 5))
w = wheel(game('SHAMAN'), 'wisp')
check('SHAMAN: a teal (red the least)', mean(w, 3) < mean(w, 4) and mean(w, 3) < mean(w, 5))
w = wheel(game('MAGE'), 'wisp')
check('MAGE: a pale violet (blue leads, green the least)', mean(w, 5) > mean(w, 3) > mean(w, 4))

# 3. Subtle: a pull part of the way, the prism still there.
for c in MANA:
    lua = game(c)
    for kind in ('eddy', 'wisp', 'flash'):
        w = wheel(lua, kind)
        k = lua.eval('Orbs.MANA_TINT.%s' % kind)
        check('%s, %s: every colour is a real colour (0 to 1)' % (c, kind), all(0 <= v <= 1 for col in w for v in col[3:6]))
        check('%s, %s: the colours still differ from one another, less than before' % (c, kind), 0.15 < spread(w, 3) < spread(w, 0), (spread(w, 3), spread(w, 0)))
        check('%s, %s: pulled between a fifth and seven tenths of the way' % (c, kind), 0.2 <= k <= 0.7, k)
lua = game('PRIEST')
check('the flash is touched least, the wisps most', lua.eval('Orbs.MANA_TINT.flash < Orbs.MANA_TINT.eddy and Orbs.MANA_TINT.eddy <= Orbs.MANA_TINT.wisp'))

# 4. No colour: nothing changes at all.
for c, sw in (('WARRIOR', None), ('PRIEST', False)):
    w = wheel(game(c, sw), 'wisp')
    check('%s%s: every colour comes back as it went in, at full brightness' % (c, '' if sw is None else ', switched off'), all(col[0:3] == col[3:6] and col[6] == 1 for col in w))

# 5. The class is asked for once, and the switch is looked at every time.
lua = game('PRIEST')
lua.execute('ASKS = 0 local u = UnitClass function UnitClass(...) ASKS = ASKS + 1 return u(...) end for i = 1, 50 do Orbs.ManaTint() end')
check('the class is asked for once', lua.eval('ASKS') == 1, lua.eval('ASKS'))
lua.execute('Orbs.db.classMana = false')
check('switched off while it runs: off at the next look', lua.eval('Orbs.ManaTint() == nil'))
lua.execute('Orbs.db.classMana = true')
check('and on again', lua.eval('Orbs.ManaTint() ~= nil'))

# 6. The three kinds of swirl go through it, each with its own pull; the rest are left.
check('the orb looks up the class\'s colour once a frame', UPDATE.count('local tint = Orbs.ManaTint()') == 1)
check('the eddies', 'Orbs.TintMix(cr, cg, cb, tint, MANA_TINT.eddy)' in UPDATE and '(l.disc == 1 and 1 or 0.8) * dim)' in UPDATE)
check('the wisps a cast sends up', 'Orbs.TintMix(sp.r, sp.g, sp.b, tint, MANA_TINT.wisp)' in UPDATE and 'sp.a = (0.08 + 0.06 * self.burnS) * dim' in UPDATE)
check('the colour left in the flash', 'Orbs.TintMix(r, g, b, tint, MANA_TINT.flash)' in UPDATE)
check('the slow light patterns keep the mana\'s own blue', 'self.c1:SetVertexColor(0.55, 0.78, 1.00,' in UPDATE and 'self.c2:SetVertexColor(0.62, 0.88, 1.00,' in UPDATE)
PANEL = io.open(os.path.join(ADDON, 'Panel.lua'), encoding='utf-8').read()
check('it has a switch in the settings, and the search finds it', PANEL.count('"Class colour in the mana orb"') == 2 and 'd.classMana = d.classMana == false' in PANEL)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
