"""The damage meter's bars: the thin line on every character (0.1.926).

0.1.923: a priest's row was a pure white bar under white text (the game tints
a row's bar with the class's colour; ours showed it at full strength).
0.1.926, the player, with the paladin's meter (a thin line under the name):
"draw the thin line on every character". The paladin's Edit Mode layout has
the meter's style at Thin; the others have a full bar with the text on it.

A stand-in row is laid out the way the game's own code lays it out for each
style (`Blizzard_DamageMeter/DamageMeterEntry.lua`, `SetupDefaultStyle` and
`SetupThinStyle`, written down below), the block out of Skins.lua dresses it,
and what is then DRAWN is worked out: where the line lies, where the text
stands, and how that compares with the paladin's row as measured.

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
MinimalUIDB = {}
MEDIA = "Interface/AddOns/Meniscus/Media/"
HIDDEN = setmetatable({}, {          -- a value the game will not let us read: sums and comparisons with it raise
  __add = function() error("a hidden value in a sum") end, __sub = function() error("a hidden value in a sum") end,
  __unm = function() error("a hidden value in a sum") end, __lt = function() error("a hidden value compared") end,
  __le = function() error("a hidden value compared") end,
})
function issecretvalue(v) return v == HIDDEN end
local rawtype = type
function type(v) if v == HIDDEN then return "number" end return rawtype(v) end   -- a hidden number is still a number to `type`
function dmSize(o)                   -- as in Skins.lua: nothing where a size is hidden or can't be had
  if o.broken then return end
  if o.w == HIDDEN or o.h == HIDDEN then return end
  return o.w, o.h
end
-- one of a row's strings: it keeps its points as the game does (a point given again replaces the one of that name)
function str(parent)
  local s = { pts = {}, sets = 0, parent = parent }
  function s:GetNumPoints() return #self.pts end
  function s:GetPoint(i)
    if self.unreadable then error("no") end
    local p = self.pts[i]
    if not p then return nil end
    return p[1], p[2], p[3], p[4], p[5]
  end
  function s:SetPoint(pt, rel, rp, x, y)
    if self.refuses then error("no") end
    if type(rel) == "number" or rel == nil then x, y, rel, rp = rel or 0, rp or 0, self.parent, pt end   -- the short form
    self.sets = self.sets + 1
    for i, p in ipairs(self.pts) do
      if p[1] == pt then self.pts[i] = { pt, rel, rp, x, y } return end
    end
    self.pts[#self.pts + 1] = { pt, rel, rp, x, y }
  end
  function s:ClearAllPoints() self.pts = {} end
  function s:Y(pt) for _, p in ipairs(self.pts) do if p[1] == pt then return p[5] end end end
  function s:Has(pt) return self:Y(pt) ~= nil end
  return s
end
ROW_INSET = 1
-- the game's layouts, from DamageMeterEntry.lua
function layFull(f)                  -- SetupDefaultStyle (Bordered and Full Background call it too)
  f.Name:ClearAllPoints() f.Value:ClearAllPoints()
  f.Name:SetPoint("LEFT", 2, 0)
  f.Name:SetPoint("RIGHT", f.Value, "LEFT", -25, 0)
  f.Value:SetPoint("RIGHT", -3, 0)
  f.Name.sets, f.Value.sets = 0, 0   -- (from here on only ours are counted)
  f.h = f.rowH - 2 * ROW_INSET       -- the bar: the row less a unit top and bottom
end
function layThin(f, line)            -- SetupThinStyle: the bar runs from under the name to the row's bottom
  f.Name:ClearAllPoints() f.Value:ClearAllPoints()
  f.Name:SetPoint("TOP", f.row, "TOP", 0, 0)
  f.Name:SetPoint("LEFT", f.icon, "RIGHT", 5, 0)
  f.Name:SetPoint("RIGHT", f.Value, "LEFT", -25, 0)
  f.Value:SetPoint("TOP", f.row, "TOP", 0, 0)
  f.Value:SetPoint("RIGHT", f.row, "RIGHT", -3, 0)
  f.Name.sets, f.Value.sets = 0, 0
  f.h = line
end
function bar(rowH, style, line)
  local tex = { layer = "BORDER", sets = 0 }
  function tex:GetDrawLayer() return self.layer, 0 end
  function tex:SetDrawLayer(l) self.layer = l self.sets = self.sets + 1 end
  local f = { w = 200, rowH = rowH, tex = tex, file = "the game's own", changes = 0, row = { "the row" }, icon = { "the icon" } }
  function f:GetStatusBarTexture() return self.tex end
  function f:SetStatusBarTexture(file) self.file = file self.changes = self.changes + 1 self.tex.layer = "ARTWORK" end
  f.Name, f.Value = str(f), str(f)
  if style == "thin" then layThin(f, line or 3.6) else layFull(f) end
  return f
end
function count(what) return MinimalUIDB.meterline and MinimalUIDB.meterline[what] or 0 end
'''


def world():
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(STAND_IN)
    lua.execute(BLOCK)
    return lua


lua = world()
LINE, FLAT = lua.eval('S.METER.line'), lua.eval('S.METER.flat')
THIN, SHARE, INSET = lua.eval('S.METER.thin'), lua.eval('S.METER.share'), lua.eval('S.METER.inset')
near = lambda a, b, tol=1e-6: a is not None and abs(a - b) <= tol

# 1. Which fill a bar gets.
K = lambda h, was='nil', geo='nil': lua.eval('S.MeterBarKind(%s, %s, %s)' % (h, was, geo))
check('1a a row the game laid out with the text on the bar: the line', K(23, 'nil', '"full"') == 'line' and K(3, 'nil', '"full"') == 'line')
check('1b a row the game laid out as Thin: the flat fill, whatever the bar\'s height (a tall row has a thick line of the game\'s own)',
      K(3.6, 'nil', '"thin"') == 'flat' and K(20, 'nil', '"thin"') == 'flat')
check('1c the layout unknown: by the bar\'s height, as before', K(18) == 'line' and K(THIN) == 'line' and K(3) == 'flat' and K(THIN - 0.5) == 'flat')
check('1d ... the height between them is over any thin line and under the lowest row', 5 <= THIN <= 12)
check('1e neither known: the bar keeps what it has', K('HIDDEN', '"flat"') == 'flat' and K('HIDDEN', '"line"') == 'line')
check('1f ... and one never dressed gets the line (text reads beside it; a flat fill is what hid it)', K('HIDDEN') == 'line' and K('nil') == 'line')
check('1g the marks of the versions before (true, "soft") are not a fill', K('HIDDEN', 'true') == 'line' and K('nil', '"soft"') == 'line')
check('1h the layout wins over a hidden height', K('HIDDEN', 'nil', '"thin"') == 'flat' and K('HIDDEN', '"flat"', '"full"') == 'line')
check('1i the files', LINE == 'Interface/AddOns/Meniscus/Media/meter_line.tga' and FLAT == 'Interface/Buttons/WHITE8x8')
plain = L.LuaRuntime()
plain.execute(STAND_IN)
plain.execute('issecretvalue = nil')
plain.execute(BLOCK)
plain.execute('P = bar(25) OK = pcall(S.MeterBar, P)')
check('1j a game with no hidden values: no fault, and the same', plain.eval('OK') is True and plain.eval('P.file') == LINE and plain.eval('P.Name:Y("LEFT")') > 0
      and plain.eval('S.MeterBarKind(3, nil, nil)') == 'flat')

# 2. Which layout a row has, read off its name.
lua.execute('F = bar(25) T = bar(25, "thin")')
check('2a a full bar\'s row', lua.eval('S.MeterGeo(F)') == 'full')
check('2b a Thin row', lua.eval('S.MeterGeo(T)') == 'thin')
lua.execute('N = bar(25) N.Name = nil')
check('2c a bar that is no row\'s (no name): not known', lua.eval('S.MeterGeo(N)') is None)
lua.execute('U = bar(25) U.Name.unreadable = true')
check('2d a name whose points can\'t be read: not known, no fault', lua.eval('(pcall(S.MeterGeo, U))') is True and lua.eval('S.MeterGeo(U)') is None)
lua.execute('E = bar(25) E.Name:ClearAllPoints()')
check('2e a name with no points yet: not known', lua.eval('S.MeterGeo(E)') is None)
lua.execute('H = bar(25) H.Name.pts[1][1] = HIDDEN')
check('2f a point the game hides: not known, and never compared', lua.eval('(pcall(S.MeterGeo, H))') is True and lua.eval('S.MeterGeo(H)') is None)
lua.execute('O = bar(25) O.Name:ClearAllPoints() O.Name:SetPoint("CENTER", 0, 0)')
check('2g a layout that is neither: not known', lua.eval('S.MeterGeo(O)') is None)
lua.execute('Q = bar(25) Q.Name = 5')
check('2h something under the name\'s key that is no string: not known, no fault', lua.eval('(pcall(S.MeterGeo, Q))') is True and lua.eval('S.MeterGeo(Q)') is None)

# 3. A full bar dressed, look after look.
lua.execute('B = bar(25) K1 = S.MeterBar(B)')
H0 = lua.eval('B.h')
LIFT = (H0 * SHARE + INSET) / 2.0
check('3a it gets the line\'s file', lua.eval('K1') == 'line' and lua.eval('B.file') == LINE and lua.eval('B.__muiDMBar') == 'line')
check('3b its layer is put back as it was', lua.eval('B.tex.layer') == 'BORDER' and lua.eval('B.tex.sets') == 1)
check('3c the name is raised by its LEFT point', near(lua.eval('B.Name:Y("LEFT")'), LIFT), lua.eval('B.Name:Y("LEFT")'))
check('3d the total is raised by its RIGHT point, as far', near(lua.eval('B.Value:Y("RIGHT")'), LIFT), lua.eval('B.Value:Y("RIGHT")'))
check('3e the rest of each point is as the game gave it', lua.eval('B.Name.pts[1][2] == B and B.Name.pts[1][3] == "LEFT" and B.Name.pts[1][4] == 2')
      and lua.eval('B.Value.pts[1][2] == B and B.Value.pts[1][3] == "RIGHT" and B.Value.pts[1][4] == -3'))
check('3f the name still ends on the total (that point is not touched)', lua.eval('B.Name.pts[2][1] == "RIGHT" and B.Name.pts[2][2] == B.Value and B.Name.pts[2][4] == -25 and B.Name.pts[2][5] == 0'))
check('3g no point more, none less', lua.eval('#B.Name.pts') == 2 and lua.eval('#B.Value.pts') == 1)
lua.execute('for i = 1, 50 do S.MeterBar(B) end')
check('3h looked at fifty times more: the file set once, each string moved once', lua.eval('B.changes') == 1 and lua.eval('B.Name.sets') == 1 and lua.eval('B.Value.sets') == 1)
check('3i the record: one bar drawn as a line, its text raised, each said once and not at every look', lua.eval('count("a full bar drawn as a line")') == 1
      and lua.eval('count("text over the line: raised")') == 1 and len(list(lua.eval('MinimalUIDB.meterline').keys())) == 2)
lua.execute('layFull(B) S.MeterBar(B)')
check('3j the game lays the row out anew (a setting changed): raised again at the next look', near(lua.eval('B.Name:Y("LEFT")'), LIFT) and near(lua.eval('B.Value:Y("RIGHT")'), LIFT)
      and lua.eval('B.changes') == 1)
lua.execute('B.rowH = 40 layFull(B) S.MeterBar(B)')
LIFT40 = (38 * SHARE + INSET) / 2.0
check('3k a higher row: raised as far as its own line asks', near(lua.eval('B.Name:Y("LEFT")'), LIFT40) and LIFT40 > LIFT + 0.5)
lua.execute('B.rowH = 25 layFull(B) S.MeterBar(B)')

# 4. The player changes the style in Edit Mode.
lua.execute('layThin(B, 3.6) K2 = S.MeterBar(B)')
check('4a Thin picked: the same bar is flat at the next look', lua.eval('K2') == 'flat' and lua.eval('B.file') == FLAT and lua.eval('B.changes') == 2)
check('4b ... and its strings are left where the game put them', lua.eval('B.Name.sets') == 0 and lua.eval('B.Value.sets') == 0 and lua.eval('B.Name:Y("TOP")') == 0
      and lua.eval('B.Value:Y("RIGHT")') == 0 and lua.eval('B.Name:Y("LEFT")') == 0)
lua.execute('layThin(B, 21) K3 = S.MeterBar(B) for i = 1, 5 do S.MeterBar(B) end')
check('4c Thin with a high row (the game\'s line is then thick): still left as the game has it', lua.eval('K3') == 'flat' and lua.eval('B.file') == FLAT
      and lua.eval('B.Name.sets') == 0 and lua.eval('B.Value.sets') == 0 and lua.eval('B.Value:Y("RIGHT")') == 0)
lua.execute('layFull(B) K4 = S.MeterBar(B)')
check('4d a full bar picked again: the line, and raised', lua.eval('K4') == 'line' and lua.eval('B.file') == LINE and lua.eval('B.changes') == 3 and near(lua.eval('B.Name:Y("LEFT")'), LIFT))
lua.execute('T2 = bar(25, "thin") S.MeterBar(T2) S.MeterBar(T2)')
check('4e a Thin row from the start (the paladin): flat, untouched, as it has always been', lua.eval('T2.file') == FLAT and lua.eval('T2.changes') == 1 and lua.eval('T2.Name.sets') == 0
      and lua.eval('T2.Value.sets') == 0)

# 5. What can't be read or done.
lua.execute('B.h = HIDDEN OK = pcall(S.MeterBar, B) S.MeterBar(B)')
check('5a a full bar whose height is hidden: no fault, still the line, its strings left where they were raised to', lua.eval('OK') is True and lua.eval('B.file') == LINE
      and lua.eval('B.changes') == 3 and near(lua.eval('B.Name:Y("LEFT")'), LIFT))
lua.execute('G = bar(25) G.h = HIDDEN OK = pcall(S.MeterBar, G)')
check('5b ... one first met so: the line, its strings not moved (how far is not known)', lua.eval('OK') is True and lua.eval('G.file') == LINE and lua.eval('G.Name.sets') == 0
      and lua.eval('G.Value.sets') == 0)
lua.execute('N2 = bar(25) N2.Name, N2.Value = nil, nil OK = pcall(S.MeterBar, N2)')
check('5c a bar that is no row\'s: by its height, no fault', lua.eval('OK') is True and lua.eval('N2.file') == LINE)
lua.execute('N3 = bar(25) N3.Name, N3.Value = nil, nil N3.h = 3 S.MeterBar(N3)')
check('5d ... a thin one: flat', lua.eval('N3.file') == FLAT)
lua.execute('V = bar(25) V.Value.pts[1][5] = HIDDEN OK, WHY = pcall(S.MeterBar, V)')
check('5e a point whose height the game hides: no fault, not moved, never summed or compared', lua.eval('OK') is True and lua.eval('V.Value.sets') == 0, lua.eval('tostring(WHY)'))
check('5f ... and the record says so, once', lua.eval('count("text over the line: the name: raised; the total: its points can\'t be read")') == 1)
lua.execute('for i = 1, 20 do S.MeterBar(V) end')
check('5g ... not once a look', sum(v for k, v in lua.eval('MinimalUIDB.meterline').items() if 'points can\'t be read' in str(k)) <= 2)
lua.execute('R = bar(25) R.Name.refuses, R.Value.refuses = true, true OK = pcall(S.MeterBar, R) for i = 1, 20 do S.MeterBar(R) end')
check('5h strings the game will not let us move: no fault, the line all the same, said once', lua.eval('OK') is True and lua.eval('R.file') == LINE
      and lua.eval('count("text over the line: the game would not take it")') == 1)
lua.execute('W = bar(25) W.Value.pts[1][2] = nil OK = pcall(S.MeterBar, W)')
check('5i a point that hangs on nothing we can name: left alone', lua.eval('OK') is True and lua.eval('W.Value.sets') == 0)
lua.execute('X = bar(25) X.broken = true OK = pcall(S.MeterBar, X)')
check('5j a bar whose size can\'t be had: no fault, the line', lua.eval('OK') is True and lua.eval('X.file') == LINE and lua.eval('X.Name.sets') == 0)
lua.execute('Z = bar(25) Z.tex = nil function Z:GetStatusBarTexture() return nil end OK = pcall(S.MeterBar, Z)')
check('5k a bar with no texture yet: no fault', lua.eval('OK') is True and lua.eval('Z.file') == LINE)
lua.execute('Y = bar(25) function Y:SetStatusBarTexture() error("no") end OK = pcall(S.MeterBar, Y)')
check('5l a bar that refuses the file: no fault, and not asked again every look', lua.eval('OK') is True and lua.eval('Y.__muiDMBar') == 'line')
lua.execute('MinimalUIDB = nil M = bar(25) OK = pcall(S.MeterBar, M) MinimalUIDB = {}')
check('5m nothing saved yet: no fault', lua.eval('OK') is True and lua.eval('M.file') == LINE)
check('5n how far to raise: nothing for a hidden height, a thin bar or no number', lua.eval('S.MeterLift(HIDDEN)') is None and lua.eval('S.MeterLift(3)') is None
      and lua.eval('S.MeterLift("x")') is None and lua.eval('S.MeterLift(nil)') is None)
R1 = lambda s: lua.eval(s)
lua.execute('D = bar(25)')
check('5o a point of that name not there: said, nothing moved', R1('S.MeterRaise(D.Value, "LEFT", 2)') == 'no such point' and R1('D.Value.sets') == 0)
check('5p no string: said', R1('S.MeterRaise(nil, "LEFT", 2)') == 'no string' and R1('S.MeterRaise(5, "LEFT", 2)') == 'no string')
check('5q already there: said, not moved', R1('S.MeterRaise(D.Value, "RIGHT", 0)') == 'there' and R1('D.Value.sets') == 0)
check('5r raised: said', R1('S.MeterRaise(D.Value, "RIGHT", 2)') == 'raised' and R1('D.Value:Y("RIGHT")') == 2)

lua.execute('J = bar(25) J.Name.pts[2][1] = HIDDEN OK = pcall(S.MeterBar, J)')
check('5s a row whose layout can\'t be told (one of its name\'s points is hidden): by height, and its strings not moved', lua.eval('OK') is True and lua.eval('J.file') == LINE
      and lua.eval('J.Name.sets') == 0 and lua.eval('J.Value.sets') == 0)

# 6. The file, point by point.
path = os.path.join(ADDON, 'Media', 'meter_line.tga')
check('6a the file is there (a missing one is drawn as a bright green block)', os.path.isfile(path))
check('6b the picture of the version before is gone', not os.path.isfile(os.path.join(ADDON, 'Media', 'meter_bar.tga')))
d = open(path, 'rb').read()
w, h, bits, desc = struct.unpack('<HHBB', d[12:18])
check('6c a plain picture with its top row first, as our others are', d[:3] == bytes([0, 0, 2]) and bits == 32 and desc == 40 and len(d) == 18 + w * h * 4, (w, h, bits, desc, len(d)))
rows = [[tuple(d[18 + (y * w + x) * 4:18 + (y * w + x) * 4 + 4]) for x in range(w)] for y in range(h)]
check('6d white all over: the shape is in the strength, the colour is the game\'s tint', all(p[:3] == (255, 255, 255) for r in rows for p in r))
check('6e every row is one strength from end to end (the game cuts the bar off at its value)', all(len(set(r)) == 1 for r in rows))
al = [r[0][3] / 255.0 for r in rows]
line = [i for i, a in enumerate(al) if a > 0.95]
check('6f a full-strength line along the bottom', line and line[-1] == h - 1 and line == list(range(line[0], h)), line)
check('6g nothing at all above it (no wash: the text stands on the panel)', all(a == 0 for a in al[:line[0]]), al[:line[0]])
check('6h the line\'s share of the height is the one the dress reckons with', near(len(line) / float(h), SHARE), (len(line), h, SHARE))
gen = io.open(os.path.join(ADDON, 'dist', 'meterbar.py'), encoding='utf-8').read()
check('6i made by its script, to these numbers', "'meter_line.tga'" in gen and 'LINE = %d ' % len(line) in gen and 'W, H = %d, %d' % (w, h) in gen)

# 7. What is drawn, against the paladin's row as measured (picture of 2026-12-12: a row 33 high, its line 5, the name over it).
PAL_ROW, PAL_LINE = 33.0, 5.0
GAME_INSET = 1.0                                   # the game: the bar's TOP at (0, -1), its BOTTOMRIGHT at (-4, 1)
check('7 the dress reckons with the game\'s inset of the bar in its row', INSET == GAME_INSET, INSET)
for row_h in (25.0, 20.0, 30.0, 40.0):
    bar_h = row_h - 2 * GAME_INSET                # the game: the bar is the row less a unit top and bottom
    thick = bar_h * SHARE                         # our line, from the bar's bottom up
    thin_line = row_h * PAL_LINE / PAL_ROW        # the Thin style's line in a row this high, by the picture
    text_h = row_h - GAME_INSET - thin_line            # ... and the height of the string over it (Thin: name on the row's top, bar under it)
    lift = lua.eval('S.MeterLift(%r)' % bar_h)
    # heights from the row's top, downward
    line_top = row_h - GAME_INSET - thick
    centre = row_h / 2.0 - lift                   # the bar's middle is the row's; the string is raised from it
    top, bottom = centre - text_h / 2.0, centre + text_h / 2.0
    check('7a row %d: the line is as thick as the Thin style\'s, to half a unit' % row_h, abs(thick - thin_line) <= 0.5, (round(thick, 2), round(thin_line, 2)))
    check('7b row %d: the text stands in the middle of the room over the line' % row_h, near(centre, line_top / 2.0, 1e-6), (centre, line_top / 2.0))
    check('7c row %d: ... where the Thin style has it (on the row\'s top), to half a unit' % row_h, abs(top - 0) <= 0.5, round(top, 2))
    check('7d row %d: the text does not run into the line (half a unit at most, where its own blank edge is)' % row_h, bottom - line_top <= 0.5, round(bottom - line_top, 2))
    check('7e row %d: not raised, the text would stand in the line' % row_h, (row_h / 2.0 + text_h / 2.0) - line_top > 1.0)
check('7f the line is the class\'s colour at full strength, as the paladin\'s is', al[-1] == 1.0)
check('7g white text now stands on the panel, not on the class\'s colour (a priest\'s white bar hid it)', all(a == 0 for i, a in enumerate(al) if (i + 0.5) / h <= 0.8))

# 8. The dress itself.
check('8a every bar of the meter goes through it at every look', 'if isBar then S.MeterBar(f) end' in STYLE and 'if isBar and not f.__muiDMBar then' not in SRC)
check('8b nothing of ours sets a colour on a bar (the game reads its own back)', 'SetStatusBarColor' not in STYLE and 'SetStatusBarColor' not in CODE and 'SetVertexColor' not in CODE)
check('8c the style is never asked for and never set', 'GetStyle' not in CODE and 'SetStyle' not in CODE and 'SetStyle' not in STYLE and 'EditMode' not in CODE
      and '.style' not in CODE)
check('8d a row\'s points are never cleared, and given only under a guard', 'ClearAllPoints' not in CODE and CODE.count('SetPoint') == 2 and 'pcall(fs.SetPoint, fs, which, rel, rp, x, want)' in CODE)
check('8e the block stands after what it uses', SRC.index('local function dmSize(o)') < SRC.index(A) < SRC.index('local function dmStyle(f, depth)') and SRC.index('local MEDIA = ') < SRC.index(A))
check('8f the old picture is named nowhere', 'meter_bar.tga' not in SRC)
check('8g a point\'s name is asked whether it is hidden before it is compared, in both readers (a comparison with a hidden value is a fault in the game, not here)',
      CODE.count('if not okP or dmHid(pt)') == 2 and CODE.count('pcall(name.GetPoint, name, i)') == 1 and CODE.count('pcall(fs.GetPoint, fs, i)') == 1)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
