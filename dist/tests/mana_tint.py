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

0.1.850 ("let's make the mana orb swirl class color less subtle. right now i
can't even see it"): there are levels now. Sections 1 to 5 are run at
"subtle"; section 7 is the levels.

0.1.852 ("the colored 'mist' may not be the right way to go ... revert that
back to how it was, and instead use the little bright light motes and make
those a bright and saturated color ... and then there's the periodic swirl
that happens, let's color that as well"): the slow patterns are blue again,
the threads are gone, and the class's colour, made bright, is carried by the
motes (the middle dot drawn OVER the liquid) and the eddy.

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
PRISM_SRC = part('local PRISM = {', 'local MANA_PRISM = PRISM').replace('local PRISM', 'MANA_PRISM')
UPDATE = part('    M:SetScript("OnUpdate", function(self, dt)', '    M:SetScript("OnHide", function(self)')

fails, n = [], [0]


def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' (' + str(extra) + ')') if extra != '' and not ok else ''))


def game(cls, switch=None, level='subtle', way='spots'):
    # (way: what carries the colour. Sections 1 to 9 are the bright spots' way, in use until the clouds came back;
    # section 10 is the clouds' way, the one in use when nothing is set: way=None)
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute('Orbs = { db = {} } CLASS = %s function UnitClass() return "x", CLASS end' % ('"%s"' % cls if cls else 'nil'))
    if way is not None:
        lua.execute('Orbs.db.manaWay = "%s"' % way)
    lua.execute('PRINTS = {} ns = { commands = {} } function ns:Print(m) PRINTS[#PRINTS + 1] = m end')
    if switch is not None:
        lua.execute('Orbs.db.classMana = %s' % ('true' if switch else 'false'))
    elif level is not None:
        lua.execute('Orbs.db.classMana = "%s"' % level)
    lua.execute(HUE)
    lua.execute(PRISM_SRC)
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
    # (it was "darker than the plain prism", the deep violet first asked for; then: "a lighter lavender and no harsh purples")
    check('WARLOCK, %s: a LIGHT lavender: no part of it under two thirds of its blue' % kind, min(mean(w, 3), mean(w, 4)) > mean(w, 5) * 0.66, (mean(w, 3), mean(w, 4), mean(w, 5)))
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

# 6. What each kind of swirl goes through, in the orb's own loop.
check("the orb looks up the class's colour and the level once a frame", UPDATE.count('local tint, lv = Orbs.ManaTint()') == 1 and UPDATE.count('Orbs.ManaTint()') == 1)
check('nothing is brightened or enlarged when there is no colour', 'local gain = tint and lv.gain or 1' in UPDATE and 'local big = tint and lv.big or 1' in UPDATE)
check('the bright colour is worked out once a frame', UPDATE.count('Orbs.ManaBright(tint)') == 1)
check('the eddies: pulled to the bright colour, shown stronger', 'Orbs.TintMix(cr, cg, cb, bright, lv.eddy)' in UPDATE and '(l.disc == 1 and 1 or 0.8) * gain)' in UPDATE)
check('the wisps a cast sends up: as far as in 0.1.839, no brighter', 'Orbs.TintMix(sp.r, sp.g, sp.b, tint, lv.wisp)' in UPDATE and 'sp.a = (0.08 + 0.06 * self.burnS) * dim\n' in UPDATE)
check('the colour left in the flash', 'Orbs.TintMix(r, g, b, tint, lv.flash)' in UPDATE)
# (until the clouds came back these two said: "the slow light patterns are the mana's own blue, whatever the class"
# and "the threads are gone". In the bright spots' way they still are: section 10, check 10m.)
check("the slow light patterns start from the mana's own blue, with the strengths they have always had",
      'Orbs.ManaSwirl(0.55, 0.78, 1.00, (0.10 + 0.08 * k) * breathe + 0.12 * surge, tint, lv)' in UPDATE
      and 'Orbs.ManaSwirl(0.62, 0.88, 1.00, (0.08 + 0.08 * k) * (1.85 - breathe) + 0.10 * surge, tint, lv)' in UPDATE)
check('the motes are dressed when the colour or the level changes, not every frame',
      'if tint ~= self.moteTint or lv ~= self.moteLv then' in UPDATE and UPDATE.count('Orbs.ManaMote(c, tint, lv)') == 1
      and 'self.moteTint, self.moteLv = tint, lv' in UPDATE)
check('every mote there is gets dressed, waiting ones too', 'for mi = 1, #self.allMotes do' in UPDATE and 'M.allMotes[#M.allMotes + 1] = m' in SRC)
check('the dot drawn over the liquid lies under the added light', 'dots[c]:SetDrawLayer("ARTWORK", blend == "BLEND" and 4 or 5)' in UPDATE)
check("a mote's dots take their strength and size from the level", 'dot:SetAlpha(Orbs.ManaMoteAlpha(c, a * strength, tint, lv))' in BLOCK and 'local size = m.s * (1 + 0.25 * spark) * big' in UPDATE
      and UPDATE.count('Orbs.MoteDraw(m, f.bar, size, a, ox, oy, melt, wide, flat, strength, tint, lv)') == 1 and 'dot:SetSize' not in UPDATE and 'dot:SetAlpha' not in UPDATE)
check('no table or function is made per frame for it', 'function(' not in UPDATE.split('local tint, lv = Orbs.ManaTint()')[1].split('local now = GetTime()')[0]
      and '{' not in UPDATE.split('local tint, lv = Orbs.ManaTint()')[1].split('local now = GetTime()')[0])

# 7. The levels.
def key(v):
    lua = game('PRIEST', level=None)
    lua.execute('Orbs.db.classMana = ' + v)
    return lua.eval('Orbs.ManaLevelKey()')
check('7a nothing chosen: clear', game('PRIEST', level=None).eval('Orbs.ManaLevelKey()') == 'clear')
check('7b the old switch, on: clear', key('true') == 'clear')
check('7c the old switch, off: off', key('false') == 'off' and key('"off"') == 'off')
check('7d each level by its name', all(key('"%s"' % k) == k for k in ('subtle', 'clear', 'strong')))
check('7e a word that is no level, or a number: clear', key('"loud"') == 'clear' and key('3') == 'clear' and key('"eddy"') == 'clear')
lua = game('PRIEST', level=None)
lua.execute('Orbs.db = nil')
check('7f before the settings are there: clear, no error', lua.eval('Orbs.ManaLevelKey()') == 'clear')
for c, lv_ in (('PRIEST', '"clear"'), ('PRIEST', 'false'), ('WARRIOR', '"strong"'), ('PRIEST', '"loud"')):
    lua = game(c, level=None)
    lua.execute('Orbs.db.classMana = ' + lv_)
    check('7g %s, %s: the level is always there to read' % (c, lv_), lua.eval('type((select(2, Orbs.ManaTint()))) == "table"'))
lua = game('PRIEST', False)
check('7h off: no colour, nothing brightened or enlarged', lua.eval('Orbs.ManaTint() == nil') and lua.eval('(select(2, Orbs.ManaTint())).gain') == 1
      and lua.eval('(select(2, Orbs.ManaTint())).big') == 1)
lua = game('PRIEST')
LV = lambda k, f: lua.eval('Orbs.MANA_LEVEL.%s.%s' % (k, f))
FIELDS = ('eddy', 'gain', 'wisp', 'flash', 'mote', 'core', 'glow', 'big', 'melt')
check('7i the numbers of "subtle"', [LV('subtle', f) for f in FIELDS] == [0.55, 1, 0.60, 0.35, 0.6, 0, 1, 1, 0], [LV('subtle', f) for f in FIELDS])
check('7j at "subtle" the level read each frame is that one', lua.eval('(select(2, Orbs.ManaTint())) == Orbs.MANA_LEVEL.subtle'))
for f in ('eddy', 'gain', 'mote', 'core', 'glow', 'big'):
    check('7k %s: clear is over subtle, strong over clear or the same' % f, LV('subtle', f) < LV('clear', f) <= LV('strong', f), (LV('subtle', f), LV('clear', f), LV('strong', f)))
for f in ('eddy', 'gain', 'core', 'glow', 'big'):
    check('7l %s: strong is over clear' % f, LV('clear', f) < LV('strong', f))
for k in ('subtle', 'clear', 'strong'):
    check('7m %s: no pull past the colour' % k, all(0 <= LV(k, f) <= 1 for f in ('eddy', 'wisp', 'flash', 'mote')))
    check("7n %s: a cast's wisps and flash are pulled as far as in 0.1.839, whatever the level" % k, (LV(k, 'wisp'), LV(k, 'flash')) == (0.60, 0.35))
    check('7o %s: in the bright spots\' way the clouds are given nothing' % k, [lua.eval('Orbs.MANA_LEVEL.%s.%s' % (k, f)) for f in ('swirl', 'lift', 'thread')] == [0, 1, 0])

# The class's colour made bright.
def bright(c, level='clear'):
    v = game(c, level=level).eval('Orbs.ManaBright((Orbs.ManaTint()))')
    return None if v is None else list(v.values())
BLUE = (0.15, 0.35, 0.95)        # a stand-in for the liquid: any strong blue
order = lambda v: sorted(range(3), key=lambda i: v[i])
for c in MANA:
    lua = game(c, level='clear')
    tint = list(lua.eval('Orbs.MANA_TINT.%s' % c).values())[:4]
    s = bright(c)
    check('7p %s: the bright colour is a real colour, three parts and no dimming' % c, len(s) == 3 and all(0 <= x <= 1 for x in s), s)
    check('7q %s: its strongest part is full' % c, abs(max(s) - 1) < 1e-9, s)
    # (two parts may both be full since the colours were made richer: none may be the other way round)
    check("7r %s: it leans the way the class's colour does" % c, all(s[i] <= s[j] for i in range(3) for j in range(3) if tint[i] < tint[j]), (s, tint))
    if c == 'WARLOCK':
        check('7s WARLOCK: given by hand, and NOT more saturated than the class\'s colour (a worked-out one would be a strong violet)', max(s) - min(s) <= max(tint[:3]) - min(tint[:3]), (s, tint))
    else:
        check('7s %s: and is more saturated (its parts farther apart)' % c, max(s) - min(s) > max(tint[:3]) - min(tint[:3]) + 0.1, (s, tint))
    check('7t %s: worked out once and kept' % c, lua.eval('Orbs.ManaBright(Orbs.MANA_TINT.%s) == Orbs.ManaBright(Orbs.MANA_TINT.%s)' % (c, c)))
check('7u no colour: no bright colour, no error', bright('WARRIOR') is None and bright('PRIEST', level=None) is not None
      and game('PRIEST', False).eval('Orbs.ManaBright((Orbs.ManaTint())) == nil') and game('PRIEST').eval('Orbs.ManaBright(nil) == nil')
      and game('PRIEST').eval('Orbs.ManaBright(0.55) == nil'))
s = bright('WARLOCK')
check('7v WARLOCK: a light lavender (blue full, red and green both over seven tenths), not the dimmed one', s[2] == 1 and s[1] > 0.7 and s[0] > s[1], s)
tw = list(game('WARLOCK').eval('Orbs.MANA_TINT.WARLOCK').values())[:4]
check('7v2 and the class\'s own colour is a lavender too: no part under two thirds of its blue, still shown dimmer', min(tw[0], tw[1]) > tw[2] * 0.6 and tw[2] > tw[0] > tw[1] and tw[3] == 0.8, tw)
mg = bright('MAGE')
check('7v3 and it is not the mage\'s violet: plainly paler', s[1] - mg[1] > 0.2, (s, mg))

# The motes.
def mote(c, level, dot, sw=None):
    lua = game(c, sw, level=level)
    return list(lua.eval('(function() local t, lv = Orbs.ManaTint() return { Orbs.ManaMote(%d, t, lv) } end)()' % dot).values())
def motea(c, level, dot, a, sw=None):
    lua = game(c, sw, level=level)
    return lua.eval('(function() local t, lv = Orbs.ManaTint() return Orbs.ManaMoteAlpha(%d, %r, t, lv) end)()' % (dot, a))
PRISM = [[1.00, 0.35, 0.45], [0.40, 1.00, 0.55], [0.45, 0.60, 1.00]]
for dot in (1, 2, 3):
    for c, level, sw, why in (('WARRIOR', 'strong', None, 'a class with no colour'), ('PRIEST', 'clear', False, 'switched off')):
        check("7w %s: dot %d is the prism's own, added, at the mote's own strength" % (why, dot),
              mote(c, level, dot, sw) == ['ADD'] + PRISM[dot - 1] and motea(c, level, dot, 0.3, sw) == 0.3, mote(c, level, dot, sw))
check('7x asked with no level at all: plain, no error', list(game('PRIEST').eval('{ Orbs.ManaMote(2, Orbs.MANA_TINT.PRIEST, nil) }').values()) == ['ADD'] + PRISM[1]
      and game('PRIEST').eval('Orbs.ManaMoteAlpha(2, 0.3, Orbs.MANA_TINT.PRIEST, nil)') == 0.3)
for c in MANA:
    s = bright(c)
    # subtle: added light only, pulled part of the way
    for dot in (1, 2, 3):
        m = mote(c, 'subtle', dot)
        want = [p + (t - p) * 0.6 for p, t in zip(PRISM[dot - 1], s)]
        check('7y %s at subtle, dot %d: added light, pulled six tenths of the way to the bright colour' % (c, dot),
              m[0] == 'ADD' and all(abs(a - b) < 1e-9 for a, b in zip(m[1:], want)), (m, want))
    # clear and strong: the middle dot drawn over the liquid in the bright colour itself
    for level in ('clear', 'strong'):
        m = mote(c, level, 2)
        check('7z %s at %s: the middle dot is drawn OVER the liquid, in the bright colour' % (c, level), m[0] == 'BLEND' and all(abs(a - b) < 1e-9 for a, b in zip(m[1:], s)), (m, s))
        for dot in (1, 3):
            m = mote(c, level, dot)
            check('7A %s at %s: outer dot %d is added light of the same colour' % (c, level, dot), m[0] == 'ADD' and all(abs(a - b) < 1e-9 for a, b in zip(m[1:], s)), (m, s))
    for level in ('subtle', 'clear', 'strong'):
        for dot in (1, 2, 3):
            for a in (0.0, 0.05, 0.22, 0.47, 0.64, 1.0):
                v = motea(c, level, dot, a)
                if not (0 <= v <= 1 and v >= a - 1e-9 and (a > 0) == (v > 0)):
                    check('7B %s at %s, dot %d, strength %s: seen when the mote is, never weaker than it, never more than solid' % (c, level, dot, a), False, v)
    check('7B %s: bounds held over the levels and strengths' % c, True)
check('7C clear: the middle dot at a mote\'s usual strength is most of the way solid', 0.6 < motea('PRIEST', 'clear', 2, 0.3) < 0.75, motea('PRIEST', 'clear', 2, 0.3))
check('7D strong: more solid, more glow', motea('PRIEST', 'strong', 2, 0.3) > motea('PRIEST', 'clear', 2, 0.3) and motea('PRIEST', 'strong', 1, 0.3) > motea('PRIEST', 'clear', 1, 0.3) > 0.3)
check('7E subtle: no dot is drawn over the liquid, and the glow is the mote\'s own', all(mote('PRIEST', 'subtle', d)[0] == 'ADD' for d in (1, 2, 3)) and motea('PRIEST', 'subtle', 2, 0.3) == 0.3)
# Why the middle dot is drawn over the liquid: added to blue, gold comes out white.
for c in ('PRIEST', 'PALADIN', 'HUNTER'):
    s = bright(c)
    a = motea(c, 'clear', 2, 0.3)
    over = [t * a + l * (1 - a) for t, l in zip(s, BLUE)]
    added = [min(1, l + t * a) for t, l in zip(s, BLUE)]
    check('7F %s: drawn over a blue liquid the dot is warm (red and green over blue by a tenth at least)' % c, over[0] > over[2] + 0.1 and over[1] > over[2] + 0.1, over)
    check('7G %s: the same light ADDED would have left blue on top' % c, added[2] >= added[0], added)

# The setting: a dropdown (a choice among ways), read and written by the level's name.
PANEL = io.open(os.path.join(ADDON, 'Panel.lua'), encoding='utf-8').read()
check('7L it is in the settings, and the search finds it', PANEL.count('"Class colour in the mana orb"') == 2)
i = PANEL.index('{ "Class colour in the mana orb", kind')
ROW = PANEL[i:PANEL.index('end },', PANEL.index('set = function', i)) + len('end }')]
lua = game('PRIEST', level=None)
lua.execute('ns = { modules = { Orbs = Orbs } } ROW = ' + ROW)
check('7M a dropdown', lua.eval('ROW.kind') == 'dropdown')
opts = [(o.key, o.label) for o in lua.eval('ROW.options()').values()]
check('7N four choices, in order', opts == [('off', 'Off'), ('subtle', 'Subtle'), ('clear', 'Clear'), ('strong', 'Strong')], opts)
check('7O it opens on Clear when nothing was chosen', lua.eval('ROW.get()') == 'clear')
for k, _ in opts:
    lua.execute('ROW.set("%s")' % k)
    check('7P chosen %s: shown as chosen, and the orb goes by it' % k, lua.eval('ROW.get()') == k and lua.eval('Orbs.ManaLevelKey()') == k, lua.eval('ROW.get()'))
lua.execute('ROW.set("off")')
check('7Q off: no colour', lua.eval('Orbs.ManaTint() == nil'))
lua.execute('Orbs.db.classMana = false')
check('7R switched off in an older version: shown as Off', lua.eval('ROW.get()') == 'off')
check('7S the search finds it by the levels\' names', 'subtle clear strong' in PANEL.split('["Class colour in the mana orb"] = ')[1].split('\n')[0])

# 8. The melt (0.1.921): "i would like to have those bright spots have a kind of transition as if they are
# flattening as they move and mixing in with the blue mana around them. the warlock purple dots look odd right now".
def melt(lua, p, level='clear'):
    return list(lua.eval('{ Orbs.MoteMelt(%s, Orbs.MANA_LEVEL.%s) }' % (p, level)).values())
wl = game('WARLOCK', level='clear')
ME = {k: wl.eval('Orbs.MELT.' + k) for k in ('from', 'wide', 'flat', 'mix', 'fade', 'steps')}
BLUE = [wl.eval('Orbs.MANA_BLUE[%d]' % i) for i in (1, 2, 3)]
check("8a the mana's blue is the one the liquid is drawn in", BLUE == [0.25, 0.50, 0.98] and '[0] = { 0.25, 0.50, 0.98 }, -- mana' in SRC)
check('8b a young mote is a round point: nothing changed', all(melt(wl, p) == [0, 1, 1, 1] for p in (0, 0.1, ME['from'])))
qs = [melt(wl, p / 100.0) for p in range(0, 101)]
check('8c from then on it melts, never back, with no jump', all(b[0] >= a[0] for a, b in zip(qs, qs[1:])) and max(b[0] - a[0] for a, b in zip(qs, qs[1:])) < 0.03 and qs[100][0] == 1 and qs[30][0] > 0)
check('8d melted it is flat: several times as wide as high, wider than it was and lower', abs(qs[100][1] - ME['wide']) < 1e-9 and abs(qs[100][2] - ME['flat']) < 1e-9 and ME['wide'] >= 2 and ME['flat'] <= 0.7 and 3 <= ME['wide'] / ME['flat'] <= 5
      and all(b[1] >= a[1] and b[2] <= a[2] for a, b in zip(qs, qs[1:])))
check('8e ... and weaker, but not gone before its time', abs(qs[100][3] - (1 - ME['fade'])) < 1e-9 and 0.3 <= qs[100][3] < 1 and all(b[3] <= a[3] for a, b in zip(qs, qs[1:])))
check('8f halfway through the melt it is halfway (eased at both ends)', abs(melt(wl, (1 + ME['from']) / 2)[0] - 0.5) < 1e-9 and 0 < melt(wl, ME['from'] + 0.1 * (1 - ME['from']))[0] < 0.05 and 0.95 < melt(wl, 1 - 0.1 * (1 - ME['from']))[0] < 1)
check('8g at "subtle" a mote does not melt; at "strong" as at "clear"', melt(wl, 0.9, 'subtle') == [0, 1, 1, 1] and melt(wl, 0.9, 'strong') == melt(wl, 0.9, 'clear'))
check('8h no level, no life told, a life past its end: no error', list(wl.eval('{ Orbs.MoteMelt(0.9, nil) }').values()) == [0, 1, 1, 1] and list(wl.eval('{ Orbs.MoteMelt(nil, Orbs.MANA_LEVEL.clear) }').values()) == [0, 1, 1, 1]
      and melt(wl, 1.5) == melt(wl, 1))
check('8i the melt goes in steps: none for a point, all of them at the end', wl.eval('Orbs.MoteStep(0)') == 0 and wl.eval('Orbs.MoteStep(nil)') == 0 and wl.eval('Orbs.MoteStep(1)') == ME['steps'] and wl.eval('Orbs.MoteStep(0.5)') == ME['steps'] / 2)
def col(lua, c, step):
    return list(lua.eval('(function() local t, lv = Orbs.ManaTint() return { Orbs.MoteColor(%d, t, lv, %s) } end)()' % (c, step)).values())
def far(c): return sum((x - y) ** 2 for x, y in zip(c, BLUE)) ** 0.5
for cls in ('WARLOCK', 'PRIEST', 'DRUID', 'SHAMAN'):
    g = game(cls, level='clear')
    for c in (1, 2, 3):
        own = mote(cls, 'clear', c)[1:]
        steps = [col(g, c, s) for s in range(0, ME['steps'] + 1)]
        check('8j %s dot %d: unmelted it is its own colour to the number' % (cls, c), steps[0] == own and col(g, c, 'nil') == own, steps[0])
        check('8k %s dot %d: each step is nearer the mana\'s blue, the last %d parts in 100 of the way' % (cls, c, round(ME['mix'] * 100)),
              all(far(b) <= far(a) + 1e-12 for a, b in zip(steps, steps[1:])) and all(abs(e - (o + (bl - o) * ME['mix'])) < 1e-9 for e, o, bl in zip(steps[-1], own, BLUE)), steps[-1])
core = mote('WARLOCK', 'clear', 2)[1:]
check('8l the warlock\'s middle dot: lavender as a point, blue with a trace of it when melted', core[0] > 0.8 and core[1] > 0.7 and core[2] == 1 and col(wl, 2, ME['steps'])[2] > 0.9 and BLUE[0] < col(wl, 2, ME['steps'])[0] < 0.36 and BLUE[1] < col(wl, 2, ME['steps'])[1] < 0.56, (core, col(wl, 2, ME['steps'])))
plain = game('WARRIOR')
check('8m no class colour: the prism\'s own at any step, and no melt asked for in the loop', all(col(plain, c, 12) == PRISM[c - 1] for c in (1, 2, 3))
      and 'local melt, wide, flat, strength = Orbs.MoteMelt(p, tint and lv or nil)' in UPDATE and UPDATE.count('Orbs.MoteMelt(') == 1)
check('8n a melting mote sparkles less and less', 'spark = spark * spark * (1 - melt)\n' in UPDATE and UPDATE.index('Orbs.MoteMelt(p,') < UPDATE.index('local size = m.s * (1 + 0.25 * spark) * big'))

# the drawing itself, on dots that keep what they are told
DOTS = """
function dots()
  local m = { dots = {}, x = 10, y = -4 }
  for c = 1, 3 do
    local d = { colours = 0 }
    function d:SetSize(w, h) self.w, self.h = w, h end
    function d:SetAlpha(a) self.a = a end
    function d:SetVertexColor(r, g, b) self.r, self.g, self.b = r, g, b self.colours = self.colours + 1 end
    function d:SetPoint(p, to, rp, x, y) self.x, self.y, self.to = x, y, to end
    m.dots[c] = d
  end
  return m
end
function life(m, frames, lvname)   -- a whole life drawn, frame by frame; the widest, lowest and what a frame changed most
  local t, lv = Orbs.ManaTint()
  local jump = 0
  for i = 0, frames do
    local p = i / frames
    local q, w, h, s = Orbs.MoteMelt(p, t and lv or nil)
    local was = m.dots[2].w
    Orbs.MoteDraw(m, "BAR", 3, 0.4, 1, 0.5, q, w, h, s, t, lv)
    if was and math.abs(m.dots[2].w - was) > jump then jump = math.abs(m.dots[2].w - was) end
  end
  return jump
end
"""
wl.execute(DOTS)
wl.execute('M1 = dots() local t, lv = Orbs.ManaTint() Orbs.MoteDraw(M1, "BAR", 3, 0.4, 1, 0.5, 0, 1, 1, 1, t, lv)')
D = lambda lua, name, c, k: lua.eval('%s.dots[%d].%s' % (name, c, k))
check('8o a point: round, at its place, the outer dots a step to either side, each in its own colour', [D(wl, 'M1', c, 'w') for c in (1, 2, 3)] == [3, 3, 3] and [D(wl, 'M1', c, 'h') for c in (1, 2, 3)] == [3, 3, 3]
      and [D(wl, 'M1', c, 'x') for c in (1, 2, 3)] == [9, 10, 11] and [D(wl, 'M1', c, 'y') for c in (1, 2, 3)] == [-4.5, -4, -3.5] and D(wl, 'M1', 2, 'to') == 'BAR'
      and [[D(wl, 'M1', c, k) for k in 'rgb'] for c in (1, 2, 3)] == [mote('WARLOCK', 'clear', c)[1:] for c in (1, 2, 3)])
check('8p ... as strong as before the melt was made', [D(wl, 'M1', c, 'a') for c in (1, 2, 3)] == [motea('WARLOCK', 'clear', c, 0.4) for c in (1, 2, 3)])
wl.execute('local t, lv = Orbs.ManaTint() local q, w, h, s = Orbs.MoteMelt(1, lv) Orbs.MoteDraw(M1, "BAR", 3, 0.4, 1, 0.5, q, w, h, s, t, lv)')
check('8q melted: every dot flat, the colours spread along it, weaker, in the melted colour', all(abs(D(wl, 'M1', c, 'w') - 3 * ME['wide']) < 1e-9 and abs(D(wl, 'M1', c, 'h') - 3 * ME['flat']) < 1e-9 for c in (1, 2, 3))
      and abs(D(wl, 'M1', 3, 'x') - (10 + ME['wide'])) < 1e-9 and abs(D(wl, 'M1', 3, 'y') - (-4 + 0.5 * ME['flat'])) < 1e-9 and D(wl, 'M1', 2, 'x') == 10
      and [D(wl, 'M1', c, 'a') for c in (1, 2, 3)] == [motea('WARLOCK', 'clear', c, 0.4 * (1 - ME['fade'])) for c in (1, 2, 3)]
      and [[D(wl, 'M1', c, k) for k in 'rgb'] for c in (1, 2, 3)] == [col(wl, c, ME['steps']) for c in (1, 2, 3)])
wl.execute('M2 = dots() JUMP = life(M2, 300)')
check('8r a whole life of 300 frames: the colour is set once a step, not once a frame', [D(wl, 'M2', c, 'colours') for c in (1, 2, 3)] == [ME['steps'] + 1] * 3, [D(wl, 'M2', c, 'colours') for c in (1, 2, 3)])
check('8s ... and no frame changes its width by more than a twentieth of a dot', wl.eval('JUMP') < 3 * 0.05, wl.eval('JUMP'))
wl.execute('M2.step = nil N0 = M2.dots[1].colours local t, lv = Orbs.ManaTint() Orbs.MoteDraw(M2, "BAR", 3, 0.4, 1, 0.5, 0, 1, 1, 1, t, lv)')
check('8t a mote born again (or dressed anew) is put back in its own colour at its first drawing', wl.eval('M2.dots[1].colours') == wl.eval('N0') + 1 and [D(wl, 'M2', 2, k) for k in 'rgb'] == core and wl.eval('M2.step') == 0)
wl.execute('N0 = M2.dots[1].colours local t, lv = Orbs.ManaTint() for i = 1, 20 do Orbs.MoteDraw(M2, "BAR", 3, 0.4, 1, 0.5, 0, 1, 1, 1, t, lv) end')
check('8u ... and not coloured again while it stays a point', wl.eval('M2.dots[1].colours') == wl.eval('N0'))
check('8v a new life forgets the old one\'s step; so does a dressing', "m.step = nil -- (its dots may still wear the last life's melted colour)\n" in SRC and 'self.allMotes[mi].step = nil' in UPDATE
      and UPDATE.index('self.allMotes[mi].step = nil') < UPDATE.index('Orbs.ManaMote(c, tint, lv)'))
plain.execute(DOTS)
plain.execute('M3 = dots() JUMP = life(M3, 100)')
check('8w no class colour: a whole life round, the size it was, as strong as it was, the prism\'s colours', [D(plain, 'M3', c, 'w') for c in (1, 2, 3)] == [3, 3, 3] and [D(plain, 'M3', c, 'h') for c in (1, 2, 3)] == [3, 3, 3]
      and plain.eval('JUMP') == 0 and [D(plain, 'M3', c, 'a') for c in (1, 2, 3)] == [0.4] * 3 and [[D(plain, 'M3', c, k) for k in 'rgb'] for c in (1, 2, 3)] == PRISM
      and [D(plain, 'M3', c, 'colours') for c in (1, 2, 3)] == [1, 1, 1] and [D(plain, 'M3', c, 'x') for c in (1, 2, 3)] == [9, 10, 11])
sub = game('WARLOCK', level='subtle')
sub.execute(DOTS)
sub.execute('M4 = dots() JUMP = life(M4, 100)')
check('8x at "subtle": a whole life round and of one colour, as before', sub.eval('JUMP') == 0 and [D(sub, 'M4', c, 'h') for c in (1, 2, 3)] == [3, 3, 3] and [D(sub, 'M4', c, 'colours') for c in (1, 2, 3)] == [1, 1, 1])

# 9. How rich the colours are. The player: "let's increase the color hue in all the classes by about 25% and see how
# that looks. i'll move through them all and check".
def tint_of(lua, c, which='MANA_TINT'):
    return list(lua.eval('Orbs.%s.%s' % (which, c)).values())[:4]
def sat(v):
    return max(v[:3]) - min(v[:3])
lua = game('PRIEST', level='clear')
check('9a as shipped: a quarter richer', lua.eval('Orbs.ManaRich()') == 1.25 and lua.eval('Orbs.MANA_TINT.rich') == 1.25)
for c in MANA:
    lua = game(c, level='clear')
    lua.execute('TINT = Orbs.ManaTint()')
    base, now = tint_of(lua, c, 'MANA_BASE'), tint_of(lua, c)
    m = sum(base[:3]) / 3
    want = [min(1, max(0, m + (x - m) * 1.25)) for x in base[:3]]
    check('9b %s: each part a quarter farther from the colour\'s own grey, held between nothing and full' % c, all(abs(a - b) < 1e-9 for a, b in zip(now[:3], want)), (now, want))
    check('9c %s: so more colour in it than as first written, leaning the same way' % c, sat(now) > sat(base) + 0.02 and all(now[i] <= now[j] for i in range(3) for j in range(3) if base[i] < base[j]), (now, base))
    check('9d %s: the colour in use is the richer one, and its dimming is untouched' % c, lua.eval('TINT == Orbs.MANA_TINT.%s' % c) and (now[3] if len(now) > 3 else None) == (base[3] if len(base) > 3 else None))
    lua.execute('Orbs.db.manaRich = 1; T1 = Orbs.ManaTint()')
    check('9e %s: set to plain, it is the colour as first written, to the number' % c, tint_of(lua, c)[:3] == base[:3] and lua.eval('T1 ~= TINT'), tint_of(lua, c))
lua = game('WARLOCK', level='clear')
lua.execute('TINT = Orbs.ManaTint(); B = Orbs.ManaBright(TINT)')
b0, b1 = list(lua.eval('Orbs.MANA_BASE.WARLOCK.bright').values()), list(lua.eval('B').values())
check('9f the warlock\'s bright colour, given by hand: richer too, its strongest part full, still a lavender', sat(b1) > sat(b0) and max(b1) == 1 and min(b1) > 0.6 and b1[2] > b1[0] > b1[1], (b0, b1))
check('9g and the one first written is not written over', b0 == [0.84, 0.76, 1.0], b0)
lua = game('SHAMAN', level='clear')
lua.execute('A = Orbs.ManaTint(); A2 = Orbs.ManaTint(); Orbs.db.manaRich = 1.6; B = Orbs.ManaTint(); B2 = Orbs.ManaTint()')
check('9h the same amount: the same table at every look (nothing is made per frame)', lua.eval('A == A2') and lua.eval('B == B2'))
check('9i another amount: a NEW table (which is what has the motes dressed again), richer still', lua.eval('A ~= B') and sat(list(lua.eval('B').values())) > sat(list(lua.eval('A').values())))
check('9j its bright colour is worked out anew from it', lua.eval('Orbs.ManaBright(A) ~= Orbs.ManaBright(B)'))
for bad in ('0.2', '9', '"much"', 'true', '0/0'):
    lua = game('SHAMAN', level='clear')
    lua.execute('Orbs.db.manaRich = %s' % bad)
    check('9k an amount on file that is no sound number (%s): as shipped' % bad, lua.eval('Orbs.ManaRich()') == 1.25 and lua.eval('Orbs.ManaTint() ~= nil'))
lua = game('SHAMAN', level='clear')
lua.execute('Orbs.db.manaRich = 2.5; T = Orbs.ManaTint()')
t = list(lua.eval('T').values())
check('9l at the most: every part still a colour\'s part', all(0 <= x <= 1 for x in t[:3]), t)
for col in ((0.9, 0.1, 0.9), (0.1, 0.9, 0.1), (0.1, 0.1, 0.9), (0.9, 0.9, 0.1)):
    got = list(lua.eval('{ Orbs.Richer(%r, %r, %r, 2.5) }' % col).values())
    check('9l2 any colour pushed to the most: each of its three parts between nothing and full %r' % (col,), len(got) == 3 and all(0 <= x <= 1 for x in got) and min(got) == 0, got)
lua = game('WARRIOR', level='clear')
check('9m a class with no colour has none at any amount', lua.eval('Orbs.ManaTint() == nil') and lua.eval('(function() Orbs.db.manaRich = 2 return Orbs.ManaTint() == nil end)()'))
lua = game('eddy', level='clear')
check('9n a setting\'s name ("rich", "eddy") is still no class', lua.eval('Orbs.ManaTint() == nil') and game('rich', level='clear').eval('Orbs.ManaTint() == nil'))
# the command
lua = game('PRIEST', level='clear')
lua.execute('ns.commands.manacolor("")')
check('9o /men manacolor alone: says the amount and how to change it, changes nothing', '25% more colour' in lua.eval('PRINTS[1]') and '-50 to 150' in lua.eval('PRINTS[1]') and lua.eval('Orbs.db.manaRich') is None, lua.eval('PRINTS[1]'))
lua.execute('ns.commands.manacolor("60")')
check('9p /men manacolor 60: kept, in use at the next look, said', abs(lua.eval('Orbs.db.manaRich') - 1.6) < 1e-9 and abs(lua.eval('Orbs.ManaRich()') - 1.6) < 1e-9 and '60% more colour' in lua.eval('PRINTS[2]'), lua.eval('PRINTS[2]'))
lua.execute('ns.commands.manacolor("0")')
check('9q 0: plain', lua.eval('Orbs.db.manaRich') == 1 and tint_of(lua, 'PRIEST')[:3] != [] and lua.eval('(function() Orbs.ManaTint() return Orbs.MANA_TINT.PRIEST[3] == Orbs.MANA_BASE.PRIEST[3] end)()'))
lua.execute('ns.commands.manacolor("-20")')
check('9r under nothing: paler than first written', lua.eval('(function() Orbs.ManaTint() return Orbs.MANA_TINT.PRIEST[3] > Orbs.MANA_BASE.PRIEST[3] end)()'))
lua.execute('N = #PRINTS; ns.commands.manacolor("400"); ns.commands.manacolor("lots"); ns.commands.manacolor("-80")')
check('9s out of range or no number: nothing changed, and told the range', abs(lua.eval('Orbs.db.manaRich') - 0.8) < 1e-9 and lua.eval('#PRINTS - N') == 3 and 'from -50 to 150' in lua.eval('PRINTS[#PRINTS]'), lua.eval('PRINTS[#PRINTS]'))
lua.execute('ns.commands.manacolor("reset")')
check('9t reset: nothing kept, as shipped again', lua.eval('Orbs.db.manaRich') is None and lua.eval('Orbs.ManaRich()') == 1.25 and '25% more colour' in lua.eval('PRINTS[#PRINTS]'))
lua = game('PRIEST', False)
lua.execute('ns.commands.manacolor("40")')
check('9u with the class colour switched off: kept, and told that it is off', abs(lua.eval('Orbs.db.manaRich') - 1.4) < 1e-9 and 'switched off' in lua.eval('PRINTS[1]'), lua.eval('PRINTS[1]'))
check('9v a help line for it', '"/men manacolor [clouds | spots | percent | reset]' in io.open(os.path.join(ADDON, 'Panel.lua'), encoding='utf-8').read())
check('9w the motes are dressed again when the table in use is another', 'if tint ~= self.moteTint or lv ~= self.moteLv then' in SRC)

# 10. The clouds again. The player: "i think i want to try going back to the "cloudy" moving mixture in the mana orbs
# being the coloration for class, and restore the bright motes to white, and the periodic eddies to white/chroma".
def cloud(c, level='clear', sw=None):
    return game(c, sw, level=level, way=None)
lua = cloud('PRIEST')
lua.execute('TINT, LV = Orbs.ManaTint()')
check('10a nothing set: the clouds carry the colour', lua.eval('Orbs.ManaWay()') == 'clouds' and lua.eval('LV == Orbs.MANA_CLOUD.clear') and lua.eval('TINT ~= nil'))
for level in ('subtle', 'clear', 'strong'):
    for c in ('PRIEST', 'WARLOCK', 'SHAMAN'):
        lua = cloud(c, level)
        lua.execute('TINT, LV = Orbs.ManaTint()')
        for dot in (1, 2, 3):
            got = list(lua.eval('{ Orbs.ManaMote(%d, TINT, LV) }' % dot).values())
            check('10b %s, %s, dot %d: a mote is the prism\'s own again, added light, at its own strength' % (c, level, dot),
                  got == ['ADD'] + PRISM[dot - 1] and lua.eval('Orbs.ManaMoteAlpha(%d, 0.3, TINT, LV)' % dot) == 0.3, got)
        check('10c %s, %s: no melting, no larger, no stronger; an eddy is not pulled or lifted' % (c, level),
              lua.eval('LV.melt') == 0 and lua.eval('LV.big') == 1 and lua.eval('LV.glow') == 1 and lua.eval('LV.eddy') == 0 and lua.eval('LV.gain') == 1
              and list(lua.eval('{ Orbs.MoteColor(2, TINT, LV, 12) }').values()) == PRISM[1])
        check('10d %s, %s: a cast\'s wisps and flash keep the colour, as in both ways since the first' % (c, level), lua.eval('LV.wisp') == 0.6 and lua.eval('LV.flash') == 0.35)
        # the two slow patterns
        own = (0.55, 0.78, 1.00, 0.2)
        got = list(lua.eval('{ Orbs.ManaSwirl(%r, %r, %r, %r, TINT, LV) }' % own).values())
        tint = list(lua.eval('TINT').values())[:4]
        sw, lift, dim = lua.eval('LV.swirl'), lua.eval('LV.lift'), lua.eval('TINT[4] or 1')
        want = [own[i] + (tint[i] - own[i]) * sw for i in range(3)] + [own[3] * lift * dim]
        check('10e %s, %s: a slow pattern is pulled part of the way to the class\'s colour and lifted (dimmer for a class shown dimmer)' % (c, level),
              all(abs(a - b) < 1e-9 for a, b in zip(got, want)) and 0 < sw < 1 and lift > 1, (got, want))
        # the threads
        th = list(lua.eval('{ Orbs.ManaThread(TINT, LV, 0.85, 1) }').values())
        m = sum(tint[:3]) / 3
        deep = [min(1, max(0, m + (x - m) * 1.8)) * dim for x in tint[:3]]
        check('10f %s, %s: the threads are the class\'s colour made deeper, as solid as the level says in a full orb at their swell' % (c, level),
              all(abs(a - b) < 1e-9 for a, b in zip(th[:3], deep)) and abs(th[3] - lua.eval('LV.thread')) < 1e-9 and 0 < th[3] < 0.5, (th, deep))
        lo = lua.eval('select(4, Orbs.ManaThread(TINT, LV, 1.0, 0))')
        check('10g %s, %s: thinner in an emptier orb and as the first pattern swells, never gone' % (c, level), 0 < lo < th[3] and abs(lo - lua.eval('LV.thread') * 0.6 * 0.85) < 1e-9, lo)
p = list(cloud('PRIEST').eval('(function() local t, lv = Orbs.ManaTint() return { Orbs.ManaThread(t, lv, 0.85, 1) } end)()').values())
check('10h a priest\'s threads are a gold (red and green over blue): drawn over the blue, gold stays gold', p[0] >= p[1] > p[2] + 0.4, p)
w = list(cloud('WARLOCK').eval('(function() local t, lv = Orbs.ManaTint() return { Orbs.ManaThread(t, lv, 0.85, 1) } end)()').values())
check('10i a warlock\'s are a lavender shown darker (no part full)', w[2] > w[0] > w[1] and max(w[:3]) <= 0.8 + 1e-9, w)
lv = cloud('PRIEST')
vals = [[lv.eval('Orbs.MANA_CLOUD.%s.%s' % (l, f)) for l in ('subtle', 'clear', 'strong')] for f in ('swirl', 'lift', 'thread')]
check('10j subtle under clear under strong, in each of the three', all(a < b < c for a, b, c in vals), vals)
check('10k clear and strong are those of the version it was last seen in, to the number', [v[1:] for v in vals] == [[0.35, 0.70], [1.15, 1.3], [0.22, 0.45]], vals)
# no colour: untouched
for why, lua in (('a class with no colour', cloud('WARRIOR')), ('switched off', cloud('PRIEST', sw=False))):
    lua.execute('TINT, LV = Orbs.ManaTint()')
    check('10l %s: the slow patterns are their own to the number, and no thread' % why,
          list(lua.eval('{ Orbs.ManaSwirl(0.55, 0.78, 1.00, 0.2, TINT, LV) }').values()) == [0.55, 0.78, 1.00, 0.2] and lua.eval('select(4, Orbs.ManaThread(TINT, LV, 0.85, 1))') == 0)
# the other way is as it was
lua = game('PRIEST', level='clear', way='spots')
lua.execute('TINT, LV = Orbs.ManaTint()')
check('10m the bright spots\' way: its levels are the ones of before, the slow patterns plain and no thread', lua.eval('LV == Orbs.MANA_LEVEL.clear')
      and list(lua.eval('{ Orbs.ManaSwirl(0.55, 0.78, 1.00, 0.2, TINT, LV) }').values()) == [0.55, 0.78, 1.00, 0.2] and lua.eval('select(4, Orbs.ManaThread(TINT, LV, 0.85, 1))') == 0
      and lua.eval('(Orbs.ManaMote(2, TINT, LV))') == 'BLEND')
check('10n a level without the clouds\' numbers at all (an older table): plain, no fault', list(lua.eval('{ Orbs.ManaSwirl(0.5, 0.5, 0.5, 0.2, TINT, {}) }').values()) == [0.5, 0.5, 0.5, 0.2]
      and lua.eval('select(4, Orbs.ManaThread(TINT, {}, 0.85, 1))') == 0)
for bad in ('"mist"', '7', 'true'):
    lua = game('PRIEST', level='clear', way=None)
    lua.execute('Orbs.db.manaWay = %s' % bad)
    check('10o a way on file that is neither (%s): the clouds' % bad, lua.eval('Orbs.ManaWay()') == 'clouds' and lua.eval('select(2, Orbs.ManaTint()) == Orbs.MANA_CLOUD.clear'))
# the command flips between the two
lua = cloud('PRIEST')
lua.execute('A = select(2, Orbs.ManaTint()); ns.commands.manacolor("spots"); B = select(2, Orbs.ManaTint())')
check('10p /men manacolor spots: the bright spots carry it from the next look (another level table, so the motes are dressed again)', lua.eval('Orbs.db.manaWay') == 'spots' and lua.eval('A ~= B and B == Orbs.MANA_LEVEL.clear') and 'bright spots' in lua.eval('PRINTS[1]'), lua.eval('PRINTS[1]'))
lua.execute('ns.commands.manacolor("clouds"); C = select(2, Orbs.ManaTint())')
check('10q /men manacolor clouds: back', lua.eval('Orbs.db.manaWay') == 'clouds' and lua.eval('C == A') and 'in the clouds' in lua.eval('PRINTS[2]'), lua.eval('PRINTS[2]'))
lua.execute('ns.commands.manacolor("")')
check('10r asked how it stands: says the way and the amount', 'in the clouds' in lua.eval('PRINTS[3]') and '25% more colour' in lua.eval('PRINTS[3]') and 'clouds | spots' in lua.eval('PRINTS[3]'), lua.eval('PRINTS[3]'))
check('10s the amount of colour is untouched by the way', lua.eval('Orbs.db.manaRich') is None)
# in the orb itself
check('10t the third slow pattern is made, drawn over the liquid, unseen until coloured', 'M.c3 = caustic(3, 1, 1, 1)\n    M.c3:SetBlendMode("BLEND")\n    M.c3:SetVertexColor(1, 1, 1, 0)' in SRC)
check('10u every frame: the two patterns through the class\'s colour, the threads set and moved', 'self.c1:SetVertexColor(Orbs.ManaSwirl(0.55, 0.78, 1.00,' in SRC and 'self.c2:SetVertexColor(Orbs.ManaSwirl(0.62, 0.88, 1.00,' in SRC
      and 'self.c3:SetVertexColor(Orbs.ManaThread(tint, lv, breathe, k))' in SRC and 'self.c3:SetTexCoord(u3, u3 + 0.6, v3, v3 + 0.6)' in SRC)
check('10v an eddy is pulled only where the level says so', 'if lv.eddy > 0 then cr, cg, cb = Orbs.TintMix(cr, cg, cb, bright, lv.eddy) end' in SRC)
PANEL = io.open(os.path.join(ADDON, 'Panel.lua'), encoding='utf-8').read()
check('10w the setting\'s note no longer speaks of motes', 'note = "How strongly the mana takes your class\'s colour"' in PANEL and len("How strongly the mana takes your class's colour") <= 60)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
