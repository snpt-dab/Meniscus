"""The picked row of the Beast Training window (Trainer.lua, "SEL"), tried outside the game.

Seen 2026-12-08 with a picture: "there's a fill issue on this, both the background for the card and the left
border fill". Measured on it: the wash was a square-cornered rectangle two units inside the row (its corners over
the card's rounded border, a dark line above and below), the bar a square strip over the card's rounded left edge.

The block is run with the REAL ns.RoundedRect out of Theme.lua against frames that keep every texture's place,
so what is checked is where the parts LIE: the wash tiles the card's fill exactly (the skin's card: a border of
radius min(8, h / 2), a fill one unit inside it and one less round), and the spine is the card's outline seen
through a window at the row's left.

    PYTHONPATH=<folder with lupa> python dist/tests/pet_row_sel.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..')
TH = io.open(os.path.join(HERE, '..', '..', 'Theme.lua'), encoding='utf-8').read()
Q = [l for l in TH.splitlines() if l.startswith('local CORNER_Q = ')][0]
RR = TH[TH.index('function ns.RoundedRect('):TH.index('-- ── A light seen only inside a pill')]
SRC = io.open(os.path.join(ADDON, 'Trainer.lua'), encoding='utf-8').read()
BLOCK = SRC[SRC.index('local SEL = { SPINE'):SRC.index('local function petDress(f)')]

WORLD = r'''
MADE, FRAMES, NOFRAMES = 0, 0, false
local W = {}
W.__index = W        -- (a field nobody set is nothing, as in the game)
local function new(kind, parent)
    return setmetatable({ kind = kind, parent = parent, shown = true, points = {}, regions = {}, kids = {} }, W)
end
function W.CreateTexture(self, name, layer, inherits, sub)
    MADE = MADE + 1
    local t = new("Texture", self)
    t.layer, t.sub = layer, sub
    self.regions[#self.regions + 1] = t
    return t
end
function W.GetRegions(self) return unpack(self.regions) end
function W.SetTexture(self, p) self.file = p end
function W.SetTexCoord(self, ...) self.coord = { ... } end
function W.SetVertexColor(self, r, g, b, a) self.color = { r, g, b, a } end
function W.SetColorTexture(self, r, g, b, a) self.color, self.flat = { r, g, b, a }, true end
function W.SetSize(self, w, h) self.w, self.h = w, h end
function W.SetWidth(self, w) self.w = w end
function W.GetWidth(self) return rawget(self, "w") end
function W.GetHeight(self) return rawget(self, "h") end
function W.SetPoint(self, a, rel, b, x, y) self.points[#self.points + 1] = { a, rel, b, x or 0, y or 0 } end
function W.SetShown(self, on) self.shown = on and true or false end
function W.IsShown(self) return rawget(self, "shown") and true or false end
function W.SetClipsChildren(self, on) self.clips = on end
function W.GetTextColor(self) return 1, 1, 1 end
function CreateFrame(kind, name, parent)
    if NOFRAMES then error("no frame") end
    FRAMES = FRAMES + 1
    local f = new(kind, parent)
    if parent then parent.kids[#parent.kids + 1] = f end
    return f
end
-- Where a thing lies, in the row's units from the row's top left (x to the right, y DOWN): left, top, right, bottom.
local function corner(rect, name)
    local x = name:find("LEFT") and rect[1] or rect[3]
    local y = name:find("TOP") and rect[2] or rect[4]
    return x, y
end
function place(o)
    if rawget(o, "row") then return { 0, 0, o.w, o.h } end
    local l, t, r, b
    for _, p in ipairs(o.points) do
        local x, y = corner(place(p[2]), p[3])
        x, y = x + p[4], y - p[5]
        if p[1]:find("LEFT") then l = x else r = x end
        if p[1]:find("TOP") then t = y else b = y end
    end
    local w, h = rawget(o, "w"), rawget(o, "h")
    if l and not r and w then r = l + w end
    if r and not l and w then l = r - w end
    if t and not b and h then b = t + h end
    if b and not t and h then t = b - h end
    return { l, t, r, b }
end
ns = {}
T = { accent = { 0.31, 0.76, 0.97 }, text = { 0.9, 0.9, 0.92 }, textDim = { 0.6, 0.6, 0.65 } }
function row(w, h)
    local b = new("Button")
    b.row, b.w, b.h = true, w, h
    b.selectedTex = new("Texture", b)
    b.selectedTex.shown = false
    b.plate = b:CreateTexture(nil, "BACKGROUND")      -- (something of the game's on the row before us)
    return b
end
'''

n, fails = [0], []
def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL', what, '' if got is None else '-> %r' % (got,))

def world(extra=''):
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(WORLD)
    rt.execute(Q + '\n' + RR)
    rt.execute(extra)
    rt.execute('local num = function(v) return type(v) == "number" end\nlocal TR = {}\nlocal petRowWidths\n' + BLOCK + '\nSEL_, widths = TR.PetSel, petRowWidths\n')
    return rt

def rects(rt, expr):
    out = []
    for t in rt.eval(expr).values():
        p = rt.globals().place(t)
        out.append((tuple(round(p[i], 6) for i in (1, 2, 3, 4)), t))
    return out

def inside(x, y, w, h, inset, rad):
    """Is a point within a rounded rectangle `inset` inside a w by h row?"""
    e = 1e-6
    if x < inset - e or x > w - inset + e or y < inset - e or y > h - inset + e: return False
    cx = min(max(x, inset + rad), w - inset - rad)
    cy = min(max(y, inset + rad), h - inset - rad)
    return (x - cx) ** 2 + (y - cy) ** 2 <= rad ** 2 + 1e-6

def overlap(a, b):
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))

W_, H_ = 280, 44
rt = world(); ev = rt.eval; ex = rt.execute
ex('B = row(%d, %d) widths(B)' % (W_, H_))
check('1a a row not picked: nothing is made', ev('B.__muiSel') is None and ev('#B.regions') == 1 and ev('FRAMES') == 0)
ex('B.selectedTex.shown = true widths(B)')
wash = rects(rt, 'B.__muiSel')
check('1b picked: the wash is seven parts on the row itself', len(wash) == 7 and ev('(function() for _, t in ipairs(B.__muiSel) do if t.parent ~= B then return false end end return true end)()'), len(wash))
check('1c under the picture and words, over the card', all(t.layer == 'ARTWORK' and t.sub == -8 for _, t in wash), [(t.layer, t.sub) for _, t in wash])
check("1d every part is listed as ours, so the skin's pass leaves it", all(ev('B.__muiOwn')[t] is True for _, t in wash) and ev('B.__muiOwn')[ev('B.plate')] is None)
check('1e ... which matters: one part is as wide as the row', any(r[2] - r[0] >= 0.8 * W_ and r[3] - r[1] >= 0.6 * H_ for r, _ in wash))
check('1f the accent colour at one strength throughout', all(abs(t.color[4] - 0.20) < 1e-9 and abs(t.color[1] - 0.31) < 1e-9 and abs(t.color[3] - 0.97) < 1e-9 for _, t in wash),
      [t.color[4] for _, t in wash])
check('1g all shown', all(t.shown for _, t in wash))
corners = [(r, t) for r, t in wash if not t.flat]
bands = [(r, t) for r, t in wash if t.flat]
check("1h four rounded corners of the fill's roundness (one less than the border's eight)", len(corners) == 4 and all(abs(r[2] - r[0] - 7) < 1e-6 and abs(r[3] - r[1] - 7) < 1e-6
      and t.file.endswith('rounded.tga') for r, t in corners), [r for r, _ in corners])
check("1i at the fill's four corners, one unit inside the row", sorted(r for r, _ in corners) == sorted([(1, 1, 8, 8), (W_ - 8, 1, W_ - 1, 8), (1, H_ - 8, 8, H_ - 1), (W_ - 8, H_ - 8, W_ - 1, H_ - 1)]),
      sorted(r for r, _ in corners))
check('1j no part reaches outside the fill', all(r[0] >= 1 - 1e-6 and r[1] >= 1 - 1e-6 and r[2] <= W_ - 1 + 1e-6 and r[3] <= H_ - 1 + 1e-6 for r, _ in wash), [r for r, _ in wash])
check('1k no two parts overlap (one even strength)', all(overlap(a[0], b[0]) < 1e-9 for i, a in enumerate(wash) for b in wash[i + 1:]))
area = sum((r[2] - r[0]) * (r[3] - r[1]) for r, _ in wash)
check('1l together they tile the fill from edge to edge: no line of the card left above or below', abs(area - (W_ - 2) * (H_ - 2)) < 1e-6, area)
check("1m no square part pokes over the card's rounded border", all(inside(x, y, W_, H_, 1, 7) for r, _ in bands for x in (r[0], r[2]) for y in (r[1], r[3])), [r for r, _ in bands])
# (the wash of before, as measured: a rectangle two units inside the row; its corners lie outside the fill's shape)
check('1n (the way of before fails that very check)', not inside(2, 2, W_, H_, 1, 7) and not inside(W_ - 2, H_ - 2, W_, H_, 1, 7))

# the spine
sp = 'B.__muiSelBar'
check("2a the spine is a window at the row's left: a frame of the row's, ours, that cuts what is in it", ev(sp + '.kind') == 'Frame' and ev(sp + '.parent == B') and ev(sp + '.__muiOurs') is True
      and ev(sp + '.clips') is True)
check('2b four wide, from the top of the row to its foot', tuple(rt.globals().place(ev(sp))[i] for i in (1, 2, 3, 4)) == (0, 0, 4, H_), list(rt.globals().place(ev(sp)).values()))
check("2c what it shows lies on a child of the window (a clip cuts its children, not its own textures)", ev(sp + '.inner.parent == ' + sp) and ev('#' + sp + '.regions') == 0 and ev('#' + sp + '.inner.regions') == 7)
check('2d ... of the size of the whole row', tuple(rt.globals().place(ev(sp + '.inner'))[i] for i in (1, 2, 3, 4)) == (0, 0, W_, H_))
spine = rects(rt, sp + '.inner.regions')
sc = [(r, t) for r, t in spine if not t.flat]
check("2e the card's own outline: corners of the border's roundness at the row's corners", sorted(r for r, _ in sc)[:2] == [(0, 0, 8, 8), (0, H_ - 8, 8, H_)], sorted(r for r, _ in sc))
check('2f in the full accent colour', all(abs(t.color[4] - 1) < 1e-9 and abs(t.color[2] - 0.76) < 1e-9 for _, t in spine))
seen = [r for r, _ in spine if r[0] < 4]
check('2g through the window: the two left corners and the strip between them, nothing square at the ends', sorted(seen) == [(0, 0, 8, 8), (0, 8, 8, H_ - 8), (0, H_ - 8, 8, H_)], sorted(seen))
check('2h shown', ev(sp + '.shown') is True)

# picked and not
made, frames = ev('MADE'), ev('FRAMES')
ex('B.selectedTex.shown = false widths(B)')
check('3a no longer picked: wash and spine are put away', all(not t.shown for _, t in wash) and ev(sp + '.shown') is False)
ex('B.selectedTex.shown = true widths(B) widths(B)')
check('3b picked again: back, with nothing made anew', all(t.shown for _, t in wash) and ev(sp + '.shown') is True and ev('MADE') == made and ev('FRAMES') == frames, (ev('MADE'), made))
ex('B.__muiSel[1].shown = false widths(B)')
check('3c a look that changes nothing touches nothing', ev('B.__muiSel[1].shown') is False)
ex('SEL_.Show(B, false) SEL_.Show(B, 1)')
check('3d asked directly', ev('B.__muiSel[1].shown') is True and ev('B.__muiSelOn') is True)

# other rows
for h, rad in ((20, 8), (12, 6), (15, 7.5)):
    ex('C = row(200, %d) C.selectedTex.shown = true widths(C)' % h)
    cw = rects(rt, 'C.__muiSel')
    cc = [r for r, t in cw if not t.flat]
    check('4 a row %d high: the wash is one less round than its card' % h, len(cc) == 4 and all(abs(r[2] - r[0] - (rad - 1)) < 1e-6 for r in cc)
          and abs(sum((r[2] - r[0]) * (r[3] - r[1]) for r, _ in cw) - 198 * (h - 2)) < 1e-6
          and all(inside(x, y, 200, h, 1, rad - 1) for r, t in cw if t.flat for x in (r[0], r[2]) for y in (r[1], r[3])), cc)
check('4b the roundness, asked directly', ev('SEL_.Radius({ GetHeight = function() return 44 end })') == 8 and ev('SEL_.Radius({ GetHeight = function() return 10 end })') == 5
      and ev('SEL_.Radius({ GetHeight = function() return nil end })') == 8 and ev('SEL_.Radius({})') == 8 and ev('SEL_.Radius({ GetHeight = function() return 0 end })') == 8)

# what can't be had
rt = world('NOFRAMES = true'); ev = rt.eval; ex = rt.execute
ex('B = row(280, 44) B.selectedTex.shown = true widths(B) widths(B) widths(B)')
check('5a no frame to be had: no error, not tried again at every look', ev('B.__muiSel') is None and ev('B.__muiSelFail') is True and ev('MADE') == 1 + 7, ev('MADE'))
rt = world(); ev = rt.eval; ex = rt.execute
ex('B = row(280, 44) B.selectedTex = nil widths(B)')
check('5b a row with no mark of the game\'s: nothing made, no error', ev('B.__muiSel') is None and ev('FRAMES') == 0)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
