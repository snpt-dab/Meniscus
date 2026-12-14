"""The class's colour in the mana orb (Orbs.lua, "The class in the mana").

Asked for on 0.1.838: "add some color to the mana swirls in the mana orb, to
jive with the class that's casting the spell ... Priests and Paladins get a
kind of holy-yellow swirl, warlocks get a kind of deep purple-blackish
swirl, but subtle".

Run here: the block itself and the orb's own colour wheel (`hueRGB`), against
a stand-in that says which class the player is. What can be checked without
eyes: which classes get a colour and which way it leans, that the prism
survives (the colours still differ from one another, only less), that it is
a pull part of the way and never past, that switching it off or a class
without one changes nothing, and what goes through it in the orb's loop
(that loop is not run here: it is checked by its source lines).

What carries the colour was tried four ways (the block's own notes have the
player's words on each). Since 0.1.948's answer ("looks good, i like the
wisps and flash as-is", then "Yes, remove it" of the other way) it is the
CLOUDS (the slow light patterns, and threads drawn over the liquid) and a
cast's wisps and flash; the bright spots and the eddies are the prism's own,
whatever the class, and the code that coloured and melted them is gone.
Sections 1 to 5 are run at "subtle"; 7 is the levels, 8 the clouds, 9 how
rich the colours are and the command.

    PYTHONPATH=<folder with lupa> python dist/tests/mana_tint.py [-v] [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Orbs.lua'), encoding='utf-8').read()
PANEL = io.open(os.path.join(ADDON, 'Panel.lua'), encoding='utf-8').read()


def part(a, b):
    i = SRC.index(a)
    return SRC[i:SRC.index(b, i)]


HUE = part('local function hueRGB(h)', 'local function buildMana(f)').split('-- ── The class in the mana')[0].replace('local function hueRGB', 'function hueRGB')
BLOCK = part('-- ── The class in the mana', '-- ── end of the class in the mana')
BUILD = part('local function buildMana(f)', '    M:SetScript("OnUpdate", function(self, dt)')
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
    lua.execute('PRINTS = {} ns = { commands = {} } function ns:Print(m) PRINTS[#PRINTS + 1] = m end')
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


KINDS = ('wisp', 'flash')   # what a cast sends up, and the colour left in its flash

# 1. Who gets a colour.
MANA = ('PRIEST', 'PALADIN', 'WARLOCK', 'MAGE', 'DRUID', 'SHAMAN', 'HUNTER')
for c in MANA:
    check(c + ': has a colour', game(c).eval('Orbs.ManaTint() ~= nil'))
for c in ('WARRIOR', 'ROGUE', 'SOMETHINGNEW', None):
    check(str(c) + ': none, the plain prism', game(c).eval('Orbs.ManaTint() == nil'))
check('switched off: none', game('PRIEST', False).eval('Orbs.ManaTint() == nil'))
check('switched on by hand: as by default', game('PRIEST', True).eval('Orbs.ManaTint() ~= nil'))
check('a setting\'s name is not taken for a class', game('wisp').eval('Orbs.ManaTint() == nil'))

# 2. Which way each leans (the three asked for by name, then the rest).
for kind in KINDS:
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
tw = list(game('WARLOCK').eval('Orbs.MANA_TINT.WARLOCK').values())[:4]
check('WARLOCK: the class\'s own colour is a lavender: no part under six tenths of its blue, shown dimmer', min(tw[0], tw[1]) > tw[2] * 0.6 and tw[2] > tw[0] > tw[1] and tw[3] == 0.8, tw)

# 3. Subtle: a pull part of the way, the prism still there.
for c in MANA:
    lua = game(c)
    for kind in KINDS:
        w = wheel(lua, kind)
        k = lua.eval('Orbs.MANA_TINT.%s' % kind)
        check('%s, %s: every colour is a real colour (0 to 1)' % (c, kind), all(0 <= v <= 1 for col in w for v in col[3:6]))
        check('%s, %s: the colours still differ from one another, less than before' % (c, kind), 0.15 < spread(w, 3) < spread(w, 0), (spread(w, 3), spread(w, 0)))
        check('%s, %s: pulled between a fifth and seven tenths of the way' % (c, kind), 0.2 <= k <= 0.7, k)
lua = game('PRIEST')
check('the flash is touched less than the wisps', lua.eval('Orbs.MANA_TINT.flash < Orbs.MANA_TINT.wisp'))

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

# 6. What goes through the class's colour in the orb's own loop, and what does not.
check("6a the orb looks up the class's colour and the level once a frame", UPDATE.count('local tint, lv = Orbs.ManaTint()') == 1 and UPDATE.count('Orbs.ManaTint()') == 1)
check('6b the wisps a cast sends up: as far as in 0.1.839, no brighter', 'Orbs.TintMix(sp.r, sp.g, sp.b, tint, lv.wisp)' in UPDATE and 'sp.a = (0.08 + 0.06 * self.burnS) * dim\n' in UPDATE)
check('6c the colour left in the flash', 'Orbs.TintMix(r, g, b, tint, lv.flash)' in UPDATE)
check("6d the two slow light patterns start from the mana's own blue, with the strengths they have always had",
      'self.c1:SetVertexColor(Orbs.ManaSwirl(0.55, 0.78, 1.00, (0.10 + 0.08 * k) * breathe + 0.12 * surge, tint, lv))' in UPDATE
      and 'self.c2:SetVertexColor(Orbs.ManaSwirl(0.62, 0.88, 1.00, (0.08 + 0.08 * k) * (1.85 - breathe) + 0.10 * surge, tint, lv))' in UPDATE)
check('6e the third slow pattern is made, drawn over the liquid, unseen until coloured', 'M.c3 = caustic(3, 1, 1, 1)\n    M.c3:SetBlendMode("BLEND")\n    M.c3:SetVertexColor(1, 1, 1, 0)' in SRC)
check('6f every frame the threads are coloured and moved', 'self.c3:SetVertexColor(Orbs.ManaThread(tint, lv, breathe, k))' in UPDATE and 'Orbs.StirLay(self.c3, stir, 3, u3, v3)' in UPDATE)
# The bright spots and the eddies: the prism's own, whatever the class ("restore the bright motes to white, and the
# periodic eddies to white/chroma"; then, of the way that coloured them: "Yes, remove it").
check("6g a bright spot's three dots are made in the prism's own three colours, as added light",
      't:SetBlendMode("ADD")\n            t:SetVertexColor(PRISM[c][1], PRISM[c][2], PRISM[c][3])' in BUILD
      and 'local PRISM = { { 1.00, 0.35, 0.45 }, { 0.40, 1.00, 0.55 }, { 0.45, 0.60, 1.00 } }' in SRC)
MOTES = UPDATE[UPDATE.index('m.dir = m.dir + dt * 0.25'):]
check('6h and drawn round, at their own strength and size, every frame',
      'spark = spark * spark\n' in MOTES and 'local size = m.s * (1 + 0.25 * spark)\n' in MOTES and 'dot:SetSize(size, size)\n' in MOTES and 'dot:SetAlpha(a)\n' in MOTES
      and 'dot:SetPoint("CENTER", f.bar, "CENTER", m.x + ox * o, m.y + oy * o)\n' in MOTES)
check('6i nothing in their drawing asks about the class, recolours a dot or lays it on another way',
      'tint' not in MOTES and 'lv' not in MOTES.replace('elv', '') and 'SetVertexColor' not in MOTES and 'SetBlendMode' not in MOTES and 'SetDrawLayer' not in MOTES)
check("6j an eddy is the prism's own colour at its own strength", 't:SetVertexColor(cr, cg, cb, e.a * env * (l.disc == 1 and 1 or 0.8))\n' in UPDATE)
check('6k only the wisps and the flash are pulled to the colour in the loop itself', UPDATE.count('Orbs.TintMix(') == 2)
GONE = ('ManaBright', 'ManaMote', 'ManaMoteAlpha', 'MoteMelt', 'MoteStep', 'MoteColor', 'MoteDraw', 'Orbs.MELT', 'MANA_BLUE', 'MANA_CLOUD', 'MANA_WAYS',
        'ManaWay', 'manaWay', 'MANA_PRISM', 'moteTint', 'moteLv', 'allMotes', 'lv.eddy', 'lv.gain', 'lv.big', 'lv.mote', 'lv.core', 'lv.glow', 'lv.melt')
left = [g for g in GONE if g in SRC or g in PANEL]
check('6l nothing of the way that coloured the bright spots is left in the orb or the settings', left == [], left)
check('6m no table or function is made per frame for it', 'function(' not in UPDATE.split('local tint, lv = Orbs.ManaTint()')[1].split('local now = GetTime()')[0]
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
check('7e a word that is no level, or a number: clear', key('"loud"') == 'clear' and key('3') == 'clear' and key('"swirl"') == 'clear')
lua = game('PRIEST', level=None)
lua.execute('Orbs.db = nil')
check('7f before the settings are there: clear, no error', lua.eval('Orbs.ManaLevelKey()') == 'clear')
for c, lv_ in (('PRIEST', '"clear"'), ('PRIEST', 'false'), ('WARRIOR', '"strong"'), ('PRIEST', '"loud"')):
    lua = game(c, level=None)
    lua.execute('Orbs.db.classMana = ' + lv_)
    check('7g %s, %s: the level is always there to read' % (c, lv_), lua.eval('type((select(2, Orbs.ManaTint()))) == "table"'))
lua = game('PRIEST', False)
check('7h off: no colour; the level handed back is the faintest', lua.eval('Orbs.ManaTint() == nil') and lua.eval('(select(2, Orbs.ManaTint())) == Orbs.MANA_LEVEL.subtle'))
lua = game('PRIEST')
LV = lambda k, f: lua.eval('Orbs.MANA_LEVEL.%s.%s' % (k, f))
FIELDS = ('swirl', 'lift', 'thread', 'wisp', 'flash')
check('7i the numbers of "subtle": half of "clear" in the clouds', [LV('subtle', f) for f in FIELDS] == [0.18, 1.07, 0.11, 0.60, 0.35], [LV('subtle', f) for f in FIELDS])
check('7j at "subtle" the level read each frame is that one', lua.eval('(select(2, Orbs.ManaTint())) == Orbs.MANA_LEVEL.subtle'))
vals = [[LV(l, f) for l in ('subtle', 'clear', 'strong')] for f in ('swirl', 'lift', 'thread')]
check('7k subtle under clear under strong, in each of the clouds\' three numbers', all(a < b < c for a, b, c in vals), vals)
check('7l clear and strong are those of the version the clouds were first settled in (0.1.851), to the number', [v[1:] for v in vals] == [[0.35, 0.70], [1.15, 1.3], [0.22, 0.45]], vals)
for k in ('subtle', 'clear', 'strong'):
    check('7m %s: no pull past the colour, the threads never solid' % k, all(0 <= LV(k, f) <= 1 for f in ('swirl', 'wisp', 'flash')) and 0 < LV(k, 'thread') < 0.5 and LV(k, 'lift') > 1)
    check("7n %s: a cast's wisps and flash are pulled as far as in 0.1.839, whatever the level" % k, (LV(k, 'wisp'), LV(k, 'flash')) == (0.60, 0.35))
    names = sorted(lua.eval('(function() local o = {} for f in pairs(Orbs.MANA_LEVEL.%s) do o[#o + 1] = f end return o end)()' % k).values())
    check('7o %s: a level is those five numbers and no more (none left over for the bright spots or the eddies)' % k, names == sorted(FIELDS), names)
check('7p three levels', sorted(lua.eval('(function() local o = {} for f in pairs(Orbs.MANA_LEVEL) do o[#o + 1] = f end return o end)()').values()) == ['clear', 'strong', 'subtle'])

# The setting: a dropdown (a choice among ways), read and written by the level's name.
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
WORDS = PANEL.split('["Class colour in the mana orb"] = ')[1].split('\n')[0]
check('7S the search finds it by the levels\' names and by "clouds", and no longer by the bright spots', 'subtle clear strong' in WORDS and 'clouds' in WORDS and 'motes' not in WORDS and 'sparkles' not in WORDS, WORDS)
check('7T the setting\'s note fits and does not speak of motes', 'note = "How strongly the mana takes your class\'s colour"' in PANEL and len("How strongly the mana takes your class's colour") <= 60)

# 8. The clouds. The player: "i think i want to try going back to the "cloudy" moving mixture in the mana orbs being
# the coloration for class, and restore the bright motes to white, and the periodic eddies to white/chroma"; seen:
# "looks good, i like the wisps and flash as-is".
lua = game('PRIEST', level=None)
lua.execute('TINT, LV = Orbs.ManaTint()')
check('8a nothing set: the clouds carry the colour, at "clear"', lua.eval('LV == Orbs.MANA_LEVEL.clear') and lua.eval('TINT ~= nil') and lua.eval('LV.swirl') > 0 and lua.eval('LV.thread') > 0)
for level in ('subtle', 'clear', 'strong'):
    for c in ('PRIEST', 'WARLOCK', 'SHAMAN'):
        lua = game(c, level=level)
        lua.execute('TINT, LV = Orbs.ManaTint()')
        check('8b %s, %s: a cast\'s wisps and flash keep the colour ("i like the wisps and flash as-is")' % (c, level), lua.eval('LV.wisp') == 0.6 and lua.eval('LV.flash') == 0.35)
        # the two slow patterns
        own = (0.55, 0.78, 1.00, 0.2)
        got = list(lua.eval('{ Orbs.ManaSwirl(%r, %r, %r, %r, TINT, LV) }' % own).values())
        tint = list(lua.eval('TINT').values())[:4]
        sw, lift, dim = lua.eval('LV.swirl'), lua.eval('LV.lift'), lua.eval('TINT[4] or 1')
        want = [own[i] + (tint[i] - own[i]) * sw for i in range(3)] + [own[3] * lift * dim]
        check('8c %s, %s: a slow pattern is pulled part of the way to the class\'s colour and lifted (dimmer for a class shown dimmer)' % (c, level),
              all(abs(a - b) < 1e-9 for a, b in zip(got, want)) and 0 < sw < 1 and lift > 1, (got, want))
        # the threads
        th = list(lua.eval('{ Orbs.ManaThread(TINT, LV, 0.85, 1) }').values())
        m = sum(tint[:3]) / 3
        deep = [min(1, max(0, m + (x - m) * 1.8)) * dim for x in tint[:3]]
        check('8d %s, %s: the threads are the class\'s colour made deeper, as solid as the level says in a full orb at their swell' % (c, level),
              all(abs(a - b) < 1e-9 for a, b in zip(th[:3], deep)) and abs(th[3] - lua.eval('LV.thread')) < 1e-9 and 0 < th[3] < 0.5, (th, deep))
        lo = lua.eval('select(4, Orbs.ManaThread(TINT, LV, 1.0, 0))')
        check('8e %s, %s: thinner in an emptier orb and as the first pattern swells, never gone' % (c, level), 0 < lo < th[3] and abs(lo - lua.eval('LV.thread') * 0.6 * 0.85) < 1e-9, lo)
p = list(game('PRIEST', level='clear').eval('(function() local t, lv = Orbs.ManaTint() return { Orbs.ManaThread(t, lv, 0.85, 1) } end)()').values())
check('8f a priest\'s threads are a gold (red and green over blue): drawn over the blue, gold stays gold', p[0] >= p[1] > p[2] + 0.4, p)
w = list(game('WARLOCK', level='clear').eval('(function() local t, lv = Orbs.ManaTint() return { Orbs.ManaThread(t, lv, 0.85, 1) } end)()').values())
check('8g a warlock\'s are a lavender shown darker (no part full)', w[2] > w[0] > w[1] and max(w[:3]) <= 0.8 + 1e-9, w)
# no colour: untouched
for why, lua in (('a class with no colour', game('WARRIOR', level='clear')), ('switched off', game('PRIEST', False))):
    lua.execute('TINT, LV = Orbs.ManaTint()')
    check('8h %s: the slow patterns are their own to the number, and no thread' % why,
          list(lua.eval('{ Orbs.ManaSwirl(0.55, 0.78, 1.00, 0.2, TINT, LV) }').values()) == [0.55, 0.78, 1.00, 0.2] and lua.eval('select(4, Orbs.ManaThread(TINT, LV, 0.85, 1))') == 0)
lua = game('PRIEST', level='clear')
lua.execute('TINT, LV = Orbs.ManaTint()')
check('8i a level without the clouds\' numbers at all, or no level: plain, no fault', list(lua.eval('{ Orbs.ManaSwirl(0.5, 0.5, 0.5, 0.2, TINT, {}) }').values()) == [0.5, 0.5, 0.5, 0.2]
      and lua.eval('select(4, Orbs.ManaThread(TINT, {}, 0.85, 1))') == 0 and list(lua.eval('{ Orbs.ManaSwirl(0.5, 0.5, 0.5, 0.2, TINT, nil) }').values()) == [0.5, 0.5, 0.5, 0.2]
      and lua.eval('select(4, Orbs.ManaThread(TINT, nil, 0.85, 1))') == 0)
for left in ('"spots"', '"clouds"', '7'):
    lua = game('PRIEST', level='clear')
    lua.execute('Orbs.db.manaWay = %s; TINT, LV = Orbs.ManaTint()' % left)
    check('8j a choice of way still on file from the try (%s): nothing reads it, the clouds as ever' % left, lua.eval('LV == Orbs.MANA_LEVEL.clear') and lua.eval('TINT ~= nil'))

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
    check('9f %s: a colour is three parts (and a dimming where it has one), nothing else kept on it' % c, lua.eval('(function() local n = 0 for _ in pairs(T1) do n = n + 1 end return n end)()') == len(base))
lua = game('SHAMAN', level='clear')
lua.execute('A = Orbs.ManaTint(); A2 = Orbs.ManaTint(); Orbs.db.manaRich = 1.6; B = Orbs.ManaTint(); B2 = Orbs.ManaTint()')
check('9h the same amount: the same table at every look (nothing is made per frame)', lua.eval('A == A2') and lua.eval('B == B2'))
check('9i another amount: a new table, richer still', lua.eval('A ~= B') and sat(list(lua.eval('B').values())) > sat(list(lua.eval('A').values())))
lua.execute('SW = { Orbs.ManaSwirl(0.55, 0.78, 1.00, 0.2, B, Orbs.MANA_LEVEL.clear) }; SW0 = { Orbs.ManaSwirl(0.55, 0.78, 1.00, 0.2, A, Orbs.MANA_LEVEL.clear) }')
check('9j and a slow pattern is pulled to the one in use (a shaman\'s teal: less red in it at the richer amount)', list(lua.eval('SW').values())[0] < list(lua.eval('SW0').values())[0] - 0.01,
      (list(lua.eval('SW').values()), list(lua.eval('SW0').values())))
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
lua = game('wisp', level='clear')
check('9n a setting\'s name ("rich", "wisp", "flash") is still no class', lua.eval('Orbs.ManaTint() == nil') and game('rich', level='clear').eval('Orbs.ManaTint() == nil')
      and game('flash', level='clear').eval('Orbs.ManaTint() == nil'))
# the command
lua = game('PRIEST', level='clear')
lua.execute('ns.commands.manacolor("")')
check('9o /men manacolor alone: says the amount and how to change it, changes nothing, offers no ways', '25% more colour' in lua.eval('PRINTS[1]') and '-50 to 150' in lua.eval('PRINTS[1]')
      and lua.eval('Orbs.db.manaRich') is None and 'spots' not in lua.eval('PRINTS[1]') and 'clouds' not in lua.eval('PRINTS[1]'), lua.eval('PRINTS[1]'))
lua.execute('ns.commands.manacolor("60")')
check('9p /men manacolor 60: kept, in use at the next look, said', abs(lua.eval('Orbs.db.manaRich') - 1.6) < 1e-9 and abs(lua.eval('Orbs.ManaRich()') - 1.6) < 1e-9 and '60% more colour' in lua.eval('PRINTS[2]'), lua.eval('PRINTS[2]'))
lua.execute('ns.commands.manacolor("0")')
check('9q 0: plain', lua.eval('Orbs.db.manaRich') == 1 and tint_of(lua, 'PRIEST')[:3] != [] and lua.eval('(function() Orbs.ManaTint() return Orbs.MANA_TINT.PRIEST[3] == Orbs.MANA_BASE.PRIEST[3] end)()'))
lua.execute('ns.commands.manacolor("-20")')
check('9r under nothing: paler than first written', lua.eval('(function() Orbs.ManaTint() return Orbs.MANA_TINT.PRIEST[3] > Orbs.MANA_BASE.PRIEST[3] end)()'))
lua.execute('N = #PRINTS; ns.commands.manacolor("400"); ns.commands.manacolor("lots"); ns.commands.manacolor("-80")')
check('9s out of range or no number: nothing changed, and told the range', abs(lua.eval('Orbs.db.manaRich') - 0.8) < 1e-9 and lua.eval('#PRINTS - N') == 3 and 'from -50 to 150' in lua.eval('PRINTS[#PRINTS]'), lua.eval('PRINTS[#PRINTS]'))
lua.execute('N = #PRINTS; ns.commands.manacolor("spots"); ns.commands.manacolor("clouds")')
check('9s2 the try\'s two words are words like any other now: nothing kept, told what it takes', lua.eval('Orbs.db.manaWay') is None and abs(lua.eval('Orbs.db.manaRich') - 0.8) < 1e-9
      and lua.eval('#PRINTS - N') == 2 and 'takes a number from -50 to 150' in lua.eval('PRINTS[#PRINTS]'), lua.eval('PRINTS[#PRINTS]'))
lua.execute('ns.commands.manacolor("reset")')
check('9t reset: nothing kept, as shipped again', lua.eval('Orbs.db.manaRich') is None and lua.eval('Orbs.ManaRich()') == 1.25 and '25% more colour' in lua.eval('PRINTS[#PRINTS]'))
lua = game('PRIEST', False)
lua.execute('ns.commands.manacolor("40")')
check('9u with the class colour switched off: kept, and told that it is off', abs(lua.eval('Orbs.db.manaRich') - 1.4) < 1e-9 and 'switched off' in lua.eval('PRINTS[1]'), lua.eval('PRINTS[1]'))
check('9v a help line for it, without the two ways', '"/men manacolor [percent | reset]  how much colour the class colour in the mana orb has",' in PANEL and 'clouds | spots' not in PANEL)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
