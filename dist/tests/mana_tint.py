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
"subtle", which must be 0.1.839 to the number; section 7 is the levels, the
slow patterns' lean and the threads drawn over the liquid.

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


def game(cls, switch=None, level='subtle'):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute('Orbs = { db = {} } CLASS = %s function UnitClass() return "x", CLASS end' % ('"%s"' % cls if cls else 'nil'))
    if switch is not None:
        lua.execute('Orbs.db.classMana = %s' % ('true' if switch else 'false'))
    elif level is not None:
        lua.execute('Orbs.db.classMana = "%s"' % level)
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

# 6. Every kind of swirl goes through it, each with the level's own pull.
check('the orb looks up the class\'s colour and the level once a frame', UPDATE.count('local tint, lv = Orbs.ManaTint()') == 1 and UPDATE.count('Orbs.ManaTint()') == 1)
check('nothing is brightened when there is no colour', 'local gain = tint and lv.gain or 1' in UPDATE)
check('the eddies', 'Orbs.TintMix(cr, cg, cb, tint, lv.eddy)' in UPDATE and '(l.disc == 1 and 1 or 0.8) * dim * gain)' in UPDATE)
check('the wisps a cast sends up', 'Orbs.TintMix(sp.r, sp.g, sp.b, tint, lv.wisp)' in UPDATE and 'sp.a = (0.08 + 0.06 * self.burnS) * dim * gain' in UPDATE)
check('the colour left in the flash', 'Orbs.TintMix(r, g, b, tint, lv.flash)' in UPDATE)
check('the slow light patterns, from the mana\'s own blue',
      'self.c1:SetVertexColor(Orbs.ManaSwirl(0.55, 0.78, 1.00, (0.10 + 0.08 * k) * breathe + 0.12 * surge, tint, lv))' in UPDATE
      and 'self.c2:SetVertexColor(Orbs.ManaSwirl(0.62, 0.88, 1.00, (0.08 + 0.08 * k) * (1.85 - breathe) + 0.10 * surge, tint, lv))' in UPDATE)
check('the threads are coloured every frame', UPDATE.count('self.c3:SetVertexColor(Orbs.ManaThread(tint, lv, breathe, k))') == 1)
check('and drift like the other patterns', 'self.c3:SetTexCoord(u3, u3 + 0.6, v3, v3 + 0.6)' in UPDATE)
check('the threads are drawn OVER the liquid, and start unseen',
      'M.c3 = caustic(3, 1, 1, 1)\n    M.c3:SetBlendMode("BLEND")\n    M.c3:SetVertexColor(1, 1, 1, 0)\n' in SRC)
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
check('7h off: no colour, nothing brightened', lua.eval('Orbs.ManaTint() == nil') and lua.eval('(select(2, Orbs.ManaTint())).gain') == 1)
lua = game('PRIEST')
LV = lambda k, f: lua.eval('Orbs.MANA_LEVEL.%s.%s' % (k, f))
check('7i "subtle" is 0.1.839 to the number', [LV('subtle', f) for f in ('eddy', 'wisp', 'flash', 'swirl', 'lift', 'gain', 'thread')] == [0.55, 0.60, 0.35, 0, 1, 1, 0])
check('7j at "subtle" the level read each frame is that one', lua.eval('(select(2, Orbs.ManaTint())) == Orbs.MANA_LEVEL.subtle'))
for f in ('eddy', 'wisp', 'flash', 'swirl', 'lift', 'gain', 'thread'):
    check('7k %s: clear is over subtle, strong over clear or the same' % f, LV('subtle', f) < LV('clear', f) <= LV('strong', f), (LV('subtle', f), LV('clear', f), LV('strong', f)))
for f in ('swirl', 'lift', 'gain', 'thread'):
    check('7l %s: strong is over clear' % f, LV('clear', f) < LV('strong', f))
for k in ('subtle', 'clear', 'strong'):
    check('7m %s: no pull past the colour, no thread more than solid' % k, all(0 <= LV(k, f) <= 1 for f in ('eddy', 'wisp', 'flash', 'swirl', 'thread')))

# The slow patterns.
def swirl(c, level, r=0.55, g=0.78, b=1.00, a=0.30):
    return game(c, level=level).eval('{ Orbs.ManaSwirl(%r, %r, %r, %r, Orbs.ManaTint()) }' % (r, g, b, a)).values()
for c in ('PRIEST', 'WARLOCK'):
    check('7n %s at subtle: the slow patterns are untouched' % c, list(swirl(c, 'subtle')) == [0.55, 0.78, 1.00, 0.30], list(swirl(c, 'subtle')))
check('7o a class with no colour, at strong: untouched', list(swirl('WARRIOR', 'strong')) == [0.55, 0.78, 1.00, 0.30])
check('7p switched off: untouched', list(game('PRIEST', False).eval('{ Orbs.ManaSwirl(0.55, 0.78, 1.00, 0.30, Orbs.ManaTint()) }').values()) == [0.55, 0.78, 1.00, 0.30])
for c in ('PRIEST', 'PALADIN'):
    r, g, b, a = swirl(c, 'clear')
    check('7q %s at clear: the blue pattern is warmer (red up, blue down, blue\'s lead more than halved)' % c, r > 0.55 + 0.1 and b < 1.00 - 0.1 and (b - r) < 0.45 / 2, (r, g, b))
    check('7r %s at clear: and is brighter by the level\'s lift' % c, abs(a - 0.30 * LV('clear', 'lift')) < 1e-9 and a > 0.30, a)
    r, g, b, a = swirl(c, 'strong')
    check('7q2 %s at strong: it has turned warm (red over blue)' % c, r > b, (r, g, b))
r, g, b, a = swirl('WARLOCK', 'clear')
check('7s WARLOCK at clear: toward violet (green falls the most), and shown dimmer', (0.78 - g) > 0.15 and (0.78 - g) > (0.55 - r) and (0.78 - g) > (1.00 - b) and b > r and b > g and abs(a - 0.30 * LV('clear', 'lift') * 0.8) < 1e-9, (r, g, b, a))
r, g, b, a = swirl('PRIEST', 'strong')
k = LV('strong', 'swirl')
check('7t at strong the pattern is pulled the level\'s share of the way to the class\'s colour',
      all(abs(v - (o + (t - o) * k)) < 1e-9 for v, o, t in zip((r, g, b), (0.55, 0.78, 1.00), (1.00, 0.92, 0.60))) and abs(a - 0.30 * LV('strong', 'lift')) < 1e-9, (r, g, b, a))
# (0.1.851: "somewhere between where we are now with the orb, and where we were")
WAS = dict(eddy=0.85, wisp=0.85, flash=0.60, swirl=0.70, lift=1.3, gain=1.5, thread=0.45)   # 0.1.850's "clear"
for f in WAS:
    mid = (LV('subtle', f) + WAS[f]) / 2
    check('7t2 %s: clear is midway between subtle and what clear was' % f, abs(LV('clear', f) - mid) <= 0.011, (LV('clear', f), mid))
    check('7t3 %s: what clear was is now strong' % f, LV('strong', f) == WAS[f], LV('strong', f))
for c in MANA:
    for level in ('clear', 'strong'):
        v = list(swirl(c, level))
        check('7u %s at %s: a real colour, never more than solid' % (c, level), all(0 <= x <= 1 for x in v), v)

# The threads.
def thread(c, level, breathe=0.85, k=1, sw=None):
    lua = game(c, sw, level=level)
    return list(lua.eval('(function() local t, lv = Orbs.ManaTint() return { Orbs.ManaThread(t, lv, %r, %r) } end)()' % (breathe, k)).values())
check('7v at subtle there are no threads', thread('PRIEST', 'subtle')[3] == 0)
check('7w a class with no colour has none', thread('WARRIOR', 'strong')[3] == 0)
check('7x switched off: none', thread('PRIEST', 'clear', sw=False)[3] == 0)
check('7y asked with nothing at all: none, no error', list(game('PRIEST').eval('{ Orbs.ManaThread(nil, nil) }').values())[3] == 0
      and list(game('PRIEST', level='clear').eval('{ Orbs.ManaThread(Orbs.MANA_TINT.PRIEST, nil) }').values())[3] == 0)
BLUE = (0.15, 0.35, 0.95)        # a stand-in for the liquid: any strong blue
for c in MANA:
    lua = game(c, level='clear')
    tint = list(lua.eval('Orbs.MANA_TINT.%s' % c).values())
    d = tint[3] if len(tint) > 3 else 1
    r, g, b, a = thread(c, 'clear')
    check('7z %s: the thread is a real colour' % c, all(0 <= x <= 1 for x in (r, g, b)), (r, g, b))
    order = lambda v: sorted(range(3), key=lambda i: v[i])
    check('7A %s: it leans the way the class\'s colour does' % c, order((r, g, b)) == order(tint[:3]), ((r, g, b), tint))
    check('7B %s: and is deeper than it (its parts farther apart)' % c, max(r, g, b) - min(r, g, b) > (max(tint[:3]) - min(tint[:3])) * d + 0.05, ((r, g, b), tint))
    check('7C %s: at its thickest, in a full orb, as solid as the level says' % c, abs(a - lua.eval('Orbs.MANA_LEVEL.clear.thread')) < 1e-9, a)
    for br in (0.70, 0.78, 0.85, 0.93, 1.00):
        for k in (0, 0.3, 1):
            aa = thread(c, 'strong', br, k)[3]
            if not (0 < aa <= LV('strong', 'thread') + 1e-9):
                check('7D %s: never unseen while on, never more solid than the level (breath %s, fill %s)' % (c, br, k), False, aa)
    check('7D %s: bounds held over the breath and the fill' % c, True)
    check('7E %s: strong is more solid than clear' % c, thread(c, 'strong')[3] > a)
check('7F a fuller orb shows them more', thread('PRIEST', 'clear', 0.85, 1)[3] > thread('PRIEST', 'clear', 0.85, 0)[3] > 0)
check('7G they swell as the first slow pattern fades', thread('PRIEST', 'clear', 0.70, 1)[3] > thread('PRIEST', 'clear', 1.00, 1)[3])
r, g, b, a = thread('WARLOCK', 'clear')
check('7H WARLOCK: the thread is darker than the class\'s colour (which added light could not be)', r + g + b < 0.50 + 0.24 + 0.78 - 0.2, (r, g, b))
r2, g2, b2, _ = thread('PRIEST', 'clear')
check('7I nobody else is darkened: a priest\'s thread is brighter than a warlock\'s', r2 + g2 + b2 > r + g + b + 0.5)
# What drawing over does that adding cannot: take blue AWAY.
for c in ('PRIEST', 'PALADIN', 'DRUID', 'HUNTER'):
    r, g, b, a = thread(c, 'clear')
    seen = [t * a + l * (1 - a) for t, l in zip((r, g, b), BLUE)]
    check('7J %s: over a blue liquid the thread takes blue away and puts warmth in' % c, seen[2] < BLUE[2] - 0.08 and seen[0] + seen[1] > BLUE[0] + BLUE[1] + 0.15, seen)
for level, most in (('clear', 0.45), ('strong', 0.2)):
    r, g, b, a = thread('PRIEST', level)
    seen = [t * a + l * (1 - a) for t, l in zip((r, g, b), BLUE)]
    check('7K PRIEST at %s: at its thickest the blue\'s lead (0.6) is cut to under %s' % (level, most), seen[2] - seen[1] < most, seen)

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

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
