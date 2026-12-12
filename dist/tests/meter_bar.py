"""The damage meter's bars (0.1.923).

Reported with a picture of the priest's meter: "dmg meter is back to weird
again for at least the priest". Measured on it: a pure white bar under white
text. The game tints a row's bar with the class's colour; our dress showed
that tint at full strength.

Works out what is DRAWN: the bar's texture file read point by point, tinted
with a class's colour, laid on the panel, and white text held against it.

    python dist/tests/meter_bar.py [addon folder]
"""
import io
import os
import struct
import sys

from lupa import lua51 as L

ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
SRC = io.open(os.path.join(ADDON, 'Skins.lua'), encoding='utf-8').read()
A, B = "-- ── The meter's bars", "-- ── end of the meter's bars"
BLOCK = SRC[SRC.index(A):SRC.index(B)]
CODE = '\n'.join(l for l in BLOCK.split('\n') if not l.lstrip().startswith('--'))   # the block less its notes
STYLE = SRC[SRC.index('local function dmStyle(f, depth)'):SRC.index('-- New rows appear as fights happen')]

fails, n = [], [0]


def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    print(('ok   ' if ok else 'FAIL ') + what + ((' (' + str(extra) + ')') if extra != '' and not ok else ''))


STAND_IN = r'''
S = {}
MEDIA = "Interface/AddOns/Meniscus/Media/"
HIDDEN = {}                          -- a height the game will not let us read
function issecretvalue(v) return v == HIDDEN end
function dmSize(o)                   -- as in Skins.lua: nothing where a size is hidden or can't be had
  if o.broken then return end
  if o.w == HIDDEN or o.h == HIDDEN then return end
  return o.w, o.h
end
function bar(h)
  local tex = { layer = "BORDER", sets = 0 }
  function tex:GetDrawLayer() return self.layer, 0 end
  function tex:SetDrawLayer(l) self.layer = l self.sets = self.sets + 1 end
  local f = { w = 200, h = h, tex = tex, file = "the game's own", changes = 0 }
  function f:GetStatusBarTexture() return self.tex end
  function f:SetStatusBarTexture(file) self.file = file self.changes = self.changes + 1 self.tex.layer = "ARTWORK" end
  return f
end
'''


def world():
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(STAND_IN)
    lua.execute(BLOCK)
    return lua


lua = world()
SOFT, FLAT = lua.eval('S.METER.soft'), lua.eval('S.METER.flat')
THIN = lua.eval('S.METER.thin')

# 1. Which fill a bar gets.
K = lambda h, was='nil': lua.eval('S.MeterBarKind(%s, %s)' % (h, was))
check('1a a bar as high as its row (the styles with the text ON the bar): the soft fill', K(18) == 'soft' and K(24) == 'soft' and K(THIN) == 'soft')
check('1b a thin bar (a line under the name): the flat one, at full strength', K(3) == 'flat' and K(THIN - 0.5) == 'flat')
check('1c the line between them is under the lowest row the game offers and over any line', 5 <= THIN <= 12)
check('1d a height that is hidden: the bar keeps what it has', K('HIDDEN', '"flat"') == 'flat' and K('HIDDEN', '"soft"') == 'soft')
check('1e ... and one never dressed gets the soft fill (text reads on it either way)', K('HIDDEN') == 'soft' and K('nil') == 'soft')
check('1f the mark of the version before (true) is not a fill', K('HIDDEN', 'true') == 'soft' and K('nil', 'true') == 'soft')
check('1g a height that is no number: as hidden', K('"x"', '"flat"') == 'flat')
check('1h the files', SOFT == 'Interface/AddOns/Meniscus/Media/meter_bar.tga' and FLAT == 'Interface/Buttons/WHITE8x8')
plain = L.LuaRuntime()
plain.execute(STAND_IN)
plain.execute('issecretvalue = nil')
plain.execute(BLOCK)
check('1i a game with no hidden values: no fault', plain.eval('S.MeterBarKind(18, nil)') == 'soft' and plain.eval('S.MeterBarKind(3, nil)') == 'flat')

# 2. A bar dressed, look after look.
lua.execute('B = bar(18) K1 = S.MeterBar(B)')
check('2a a row-high bar gets our file', lua.eval('K1') == 'soft' and lua.eval('B.file') == SOFT and lua.eval('B.__muiDMBar') == 'soft')
check('2b its layer is put back as it was (the game draws the text over it)', lua.eval('B.tex.layer') == 'BORDER' and lua.eval('B.tex.sets') == 1)
lua.execute('for i = 1, 50 do S.MeterBar(B) end')
check('2c looked at fifty times more: set once', lua.eval('B.changes') == 1)
lua.execute('B.h = 3 K2 = S.MeterBar(B)')
check('2d the player picks the Thin style: the same bar is flat at the next look', lua.eval('K2') == 'flat' and lua.eval('B.file') == FLAT and lua.eval('B.changes') == 2)
lua.execute('B.h = 20 S.MeterBar(B)')
check('2e ... and soft again when they pick a full one', lua.eval('B.file') == SOFT and lua.eval('B.changes') == 3)
lua.execute('B.h = HIDDEN S.MeterBar(B) S.MeterBar(B)')
check('2f its height hidden (a dungeon): left as it is', lua.eval('B.file') == SOFT and lua.eval('B.changes') == 3)
lua.execute('T = bar(3) S.MeterBar(T)')
check('2g a thin bar from the start: flat', lua.eval('T.file') == FLAT and lua.eval('T.changes') == 1)
lua.execute('U = bar(HIDDEN) S.MeterBar(U)')
check('2h a bar first met with its height hidden: the soft fill', lua.eval('U.file') == SOFT)
lua.execute('X = bar(18) X.broken = true OK = pcall(S.MeterBar, X)')
check('2i a bar whose size can\'t be had: no fault, the soft fill', lua.eval('OK') is True and lua.eval('X.file') == SOFT)
lua.execute('N = bar(18) N.tex = nil function N:GetStatusBarTexture() return nil end OK = pcall(S.MeterBar, N)')
check('2j a bar with no texture yet: no fault', lua.eval('OK') is True and lua.eval('N.file') == SOFT)
lua.execute('R = bar(18) function R:SetStatusBarTexture() error("no") end OK = pcall(S.MeterBar, R)')
check('2k a bar that refuses the file: no fault, and not asked again every look', lua.eval('OK') is True and lua.eval('R.__muiDMBar') == 'soft')

# 3. The file, point by point.
path = os.path.join(ADDON, 'Media', 'meter_bar.tga')
check('3a the file is there (a missing one is drawn as a bright green block)', os.path.isfile(path))
d = open(path, 'rb').read()
w, h, bits, desc = struct.unpack('<HHBB', d[12:18])
check('3b a plain picture with its top row first, as our others are', d[:3] == bytes([0, 0, 2]) and bits == 32 and desc == 40 and len(d) == 18 + w * h * 4, (w, h, bits, desc, len(d)))
rows = [[tuple(d[18 + (y * w + x) * 4:18 + (y * w + x) * 4 + 4]) for x in range(w)] for y in range(h)]
check('3c white all over: the shape is in the strength, the colour is the game\'s tint', all(p[:3] == (255, 255, 255) for r in rows for p in r))
check('3d every row is one strength from end to end (the game cuts the bar off at its value)', all(len(set(r)) == 1 for r in rows))
al = [r[0][3] / 255.0 for r in rows]
check('3e never stronger toward the top', all(a <= b + 1e-9 for a, b in zip(al, al[1:])))
line = [i for i, a in enumerate(al) if a > 0.95]
check('3f a full-strength line along the bottom, an eighth of the height at most', line and line[-1] == h - 1 and line == list(range(line[0], h)) and 2 <= len(line) <= h / 8.0, line)
wash = al[:line[0] - 1]
check('3g over it one row between the two (no hard step)', al[line[0] - 1] < 0.95 and al[line[0] - 1] > max(wash) + 0.1)
check('3h the rest one soft wash', len(set(wash)) == 1 and 0.2 <= wash[0] <= 0.4, wash[:2])
gen = io.open(os.path.join(ADDON, 'dist', 'meterbar.py'), encoding='utf-8').read()
check('3i made by its script, to these numbers', "'meter_bar.tga'" in gen and 'WASH = %.2f' % wash[0] in gen and 'LINE = %d' % len(line) in gen)

# 4. What is drawn, and whether white text reads on it.
PANEL = (10 / 255.0, 10 / 255.0, 12 / 255.0)     # measured on the picture, beside the row
CLASSES = {                                       # the tints a row can have; the priest's measured, the rest the classes' usual ones
    'priest': (1.00, 1.00, 1.00), 'rogue': (1.00, 0.96, 0.41), 'mage': (0.25, 0.78, 0.92), 'hunter': (0.67, 0.83, 0.45),
    'paladin': (0.96, 0.55, 0.73), 'druid': (1.00, 0.49, 0.04), 'shaman': (0.00, 0.44, 0.87), 'warlock': (0.53, 0.53, 0.93),
    'warrior': (0.78, 0.61, 0.43),
}


def lum(c):
    f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2])


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def drawn(tint, a):
    return tuple(t * a + p * (1 - a) for t, p in zip(tint, PANEL))


WHITE = (1.0, 1.0, 1.0)
# the text stands in the row's middle: between a fifth and four fifths of the bar's height
text_rows = [a for i, a in enumerate(al) if 0.2 <= (i + 0.5) / h <= 0.8]
check('4a the line lies under the text, not through it', all(a == wash[0] for a in text_rows))
check('4b as it was (the tint at full strength): white text on a priest\'s bar can\'t be told from the bar', contrast(WHITE, drawn(CLASSES['priest'], 1.0)) < 1.01)
check('4c ... and was poor on a rogue\'s and a hunter\'s', contrast(WHITE, drawn(CLASSES['rogue'], 1.0)) < 1.5 and contrast(WHITE, drawn(CLASSES['hunter'], 1.0)) < 2)
for name, tint in sorted(CLASSES.items()):
    worst = min(contrast(WHITE, drawn(tint, a)) for a in text_rows)
    check('4d %s: white text reads on the bar (4.5 to 1 or better)' % name, worst >= 4.5, round(worst, 2))
    check('4e %s: the bar is still seen against the panel, and its line is the class\'s colour at full strength' % name,
          contrast(drawn(tint, wash[0]), PANEL) >= 1.15 and drawn(tint, al[-1]) == tint, round(contrast(drawn(tint, wash[0]), PANEL), 2))
check('4f a thin bar keeps the tint at full strength (it is only a line, with no text on it)', FLAT == 'Interface/Buttons/WHITE8x8')

# 5. The dress itself.
check('5a every bar of the meter goes through it at every look', 'if isBar then S.MeterBar(f) end' in STYLE and 'if isBar and not f.__muiDMBar then' not in SRC)
check('5b nothing of ours sets a colour on a bar (the game reads its own back)', 'SetStatusBarColor' not in STYLE and 'SetStatusBarColor' not in CODE and 'SetVertexColor' not in CODE)
check('5c the style is never asked for and never set', 'GetStyle' not in CODE and 'SetStyle' not in CODE and 'SetStyle' not in STYLE and 'EditMode' not in CODE)
check('5d the block stands after what it uses', SRC.index('local function dmSize(o)') < SRC.index(A) < SRC.index('local function dmStyle(f, depth)') and SRC.index('local MEDIA = ') < SRC.index(A))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
