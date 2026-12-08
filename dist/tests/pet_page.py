"""The pet page, tried outside the game (0.1.874).

Seen in game (0.1.871, a picture of the page): "the model is not bottomed out,
i'm not sure if the graph is applicable since it's empty, and there's a lot of
unused space above the graph"; and of the food button: "the tooltip might
benefit from some styling and sections".

  1. A model stood on its floor (Character.lua, STAND). The stand-in model is
     a camera with a lens: a point of the model's space is worked out to a
     height in the frame, for creatures of several shapes, lenses and frames.
     As the game frames them their feet come at different heights (the
     report); stood, they are on the floor's line, every one.
  2. The card without the tiles (plan, place, setAttrs, the list made taller,
     updateAttrs' say in it).
  3. What is known of a pet (PET), and the pet's Details.
  4. The food button's tooltip in cards (Extras.lua EX.FeedTip, and a card
     that takes a thing's own picture in Tooltip.lua).

    PYTHONPATH=<folder with lupa> python dist/tests/pet_page.py [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if not a.startswith('-')]
VERBOSE = '-v' in sys.argv
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
def read(n): return io.open(os.path.join(ADDON, n), encoding='utf-8').read()
SRC, EXT, TIP = read('Character.lua'), read('Extras.lua'), read('Tooltip.lua')
def cut(src, a, b, last=False):
    i = src.index(a)
    return src[i:(src.index(b, i) + (len(b) if last else 0))]

fails, checks = [], 0
def check(what, ok, got=None):
    global checks
    checks += 1
    if not ok: fails.append(what)
    if VERBOSE or not ok:
        print(('  ok   ' if ok else '  FAIL ') + what + ((' (got ' + str(got) + ')') if (got is not None and not ok) else ''))

HELP = r'''
HID = setmetatable({}, { __mode = "k" })
function hide(v) local h = {} HID[h] = v return h end
function secret(v) return HID[v] ~= nil end
function plain(...)
  for i = 1, select("#", ...) do
    local v = select(i, ...)
    if v == nil or secret(v) or type(v) ~= "number" then return false end
  end
  return true
end
function call(f, ...) if type(f) ~= "function" then return nil end local r = { pcall(f, ...) } if r[1] then return unpack(r, 2, 8) end end
MinimalUIDB = {}
TIMERS = {}
C_Timer = { After = function(t, fn) TIMERS[#TIMERS + 1] = { t, fn } end }
function runTimers() local q = TIMERS; TIMERS = {}; for _, e in ipairs(q) do e[2]() end end
C = { db = { collapsed = {} }, Refresh = function() end }
'''

# ── 1. a model stood on its floor ───────────────────────────────────────
print('1. a model stood on its floor')
lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute(HELP)
STAND = cut(SRC, '-- ── A model stood on its floor', 'local DROP = 24')
lua.execute(r'''
-- A model with a camera and a lens. `o`: mid (the height the game looks at:
-- the creature's middle), far (how far the camera stands), rise (how much
-- higher than what it looks at), lens (half the angle it sees, up and down,
-- as a tangent), high (the frame's height).
function Model(o)
  local m = { o = o, custom = false, vx = 0, vy = 0, shown = true, file = 123, calls = {} }
  local function game() return { 0.1, -0.05, o.mid }, { 0.1 + o.far, -0.05, o.mid + (o.rise or 0) } end
  m.T, m.P = game()
  function m:SetUnit() self.T, self.P = game(); self.custom = false; self.calls[#self.calls + 1] = "unit" end
  function m:RefreshCamera() self.T, self.P = game(); self.custom = false; self.calls[#self.calls + 1] = "refresh" end
  function m:MakeCurrentCameraCustom() self.custom = true end
  function m:GetCameraTarget() if o.blind then return nil end return self.T[1], self.T[2], self.T[3] end
  function m:GetCameraPosition() return self.P[1], self.P[2], self.P[3] end
  function m:SetCameraTarget(x, y, z) assert(self.custom, "not a custom camera") self.T = { x, y, z } end
  function m:SetCameraPosition(x, y, z) assert(self.custom, "not a custom camera") self.P = { x, y, z } end
  function m:SetViewTranslation(x, y) self.vx, self.vy = x, y end
  function m:GetModelFileID() return self.file end
  function m:IsVisible() return self.shown end
  -- How far over the frame's middle a point at this height stands (under it: below nothing).
  function m:At(z)
    local T, P = self.T, self.P
    local fx, fy, fz = T[1] - P[1], T[2] - P[2], T[3] - P[3]
    local fl = math.sqrt(fx * fx + fy * fy + fz * fz)
    fx, fy, fz = fx / fl, fy / fl, fz / fl
    -- (the camera's "up": straight up, less what of it lies along the view)
    local ux, uy, uz = -fz * fx, -fz * fy, 1 - fz * fz
    local ul = math.sqrt(ux * ux + uy * uy + uz * uz)
    ux, uy, uz = ux / ul, uy / ul, uz / ul
    local qx, qy, qz = T[1] - P[1], T[2] - P[2], z - P[3]
    local depth = qx * fx + qy * fy + qz * fz
    local up = qx * ux + qy * uy + qz * uz
    return (up / depth) / o.lens * (o.high / 2) + self.vy
  end
  return m
end
''')
lua.execute('local C, plain, call = C, plain, call\n' + STAND + '\n_G.STAND = C.Stand\n')
ev = lua.eval
SHAPES = [('a cat', 0.55, 4.2, 0.0), ('a tall one', 1.6, 6.0, 0.0), ('a low one', 0.2, 2.2, 0.0), ('seen from a little above', 0.9, 5.0, 0.6)]
worst_before, worst_after, spread = 0.0, 0.0, []
for name, mid, far, rise in SHAPES:
    for lens in (0.25, 0.41, 0.6):
        for high in (292, 400):
            lua.execute('M = Model({ mid = %s, far = %s, rise = %s, lens = %s, high = %s }); M.floorDrop = 106' % (mid, far, rise, lens, high))
            before = ev('M:At(0)')
            lua.execute('STAND.Begin(M, false); M:SetUnit(); STAND.Settle(M); STAND.Loaded(M)')
            after = ev('M:At(0)')
            spread.append(round(before))
            worst_before = max(worst_before, abs(before + 106))
            worst_after = max(worst_after, abs(after + 106))
check('1a the report: as the game frames them the feet come at different heights', len(set(spread)) > 8 and worst_before > 30, (sorted(set(spread)), worst_before))
check('1b stood, every one has its feet on the floor (shape, lens and frame make no difference)', worst_after < 0.01, worst_after)
lua.execute('M = Model({ mid = 0.55, far = 4.2, lens = 0.41, high = 292 }); M.floorDrop = 106; STAND.Begin(M, false); M:SetUnit(); STAND.Settle(M)')
check('1c nothing is touched before the model is there', ev('M.custom') is False and ev('M.stand') is None and ev('M.vy') == 0)
lua.execute('STAND.Loaded(M)')
check('1d ... and it is stood as it arrives', ev('M.custom') is True and abs(ev('M:At(0)') + 106) < 0.01, ev('M:At(0)'))
head0 = ev('M:At(1.1)')
check('1e the camera stands where the game put it, turned down to the ground', abs(ev('M.P[1] - M.T[1]') - 4.2) < 1e-9 and ev('M.P[2]') == ev('M.T[2]') and ev('M.T[1]') == 0.1
      and ev('M.P[3]') == 0.55 and ev('M.T[3]') == 0, (ev('M.P[3]'), ev('M.T[3]')))
lua.execute('M2 = Model({ mid = 0.55, far = 4.2, lens = 0.41, high = 292 }); M2.floorDrop = 106; STAND.Begin(M2, false); M2:SetUnit(); STAND.Loaded(M2)')
check('1f a model that was there at once waits for the page to finish with it', ev('M2.custom') is False)
lua.execute('STAND.Settle(M2)')
check('1g ... and is stood then', abs(ev('M2:At(0)') + 106) < 0.01 and ev('M2.calls[#M2.calls]') == 'refresh', ev('M2:At(0)'))
lua.execute('M3 = Model({ mid = 0.55, far = 4.2, lens = 0.41, high = 292 }); M3.floorDrop = 106; STAND.Begin(M3, false); M3:SetUnit(); STAND.Settle(M3); runTimers()')
check('1h a model that never says it has loaded is looked at again, and stood', abs(ev('M3:At(0)') + 106) < 0.01, ev('M3:At(0)'))
lua.execute('M4 = Model({ mid = 0.55, far = 4.2, lens = 0.41, high = 292 }); M4.floorDrop = 106; M4.file = nil; STAND.Begin(M4, false); M4:SetUnit(); STAND.Settle(M4); runTimers()')
check('1i ... but not one with no model yet', ev('M4.custom') is False and ev('M4.vy') == 0)
# the wheel
lua.execute('for i = 1, 3 do STAND.Wheel(M, 1) end')
check('1j the wheel brings it nearer with the feet where they were', abs(ev('M:At(0)') + 106) < 0.01 and ev('M:At(1.1)') > head0 + 5, (ev('M:At(0)'), ev('M:At(1.1)'), head0))
lua.execute('for i = 1, 40 do STAND.Wheel(M, 1) end')
check('1k ... no nearer than the limit', abs(ev('M.back') - ev('STAND.NEAR')) < 1e-9 and ev('M.P[1] - M.T[1]') > 2)
lua.execute('for i = 1, 60 do STAND.Wheel(M, -1) end')
check('1l ... and back no farther than it began', ev('M.back') == 1 and abs(ev('M:At(1.1)') - head0) < 0.01)
check('1m a model not stood leaves the wheel to the page', ev('STAND.Wheel(M4, 1)') is False)
# opened again, and another creature
lua.execute('STAND.Wheel(M, 1); KEPT = M.stand; STAND.Begin(M, true); M:SetUnit(); STAND.Settle(M)')
check('1n the page opened again: the camera as it was read, at once', ev('M.stand == KEPT') and ev('M.custom') is True and abs(ev('M:At(0)') + 106) < 0.01, ev('M:At(0)'))
lua.execute('M.o.mid = 1.6; STAND.Begin(M, false)')
check('1o another creature: read anew, and nothing moved meanwhile', ev('M.stand') is None and ev('M.vy') == 0 and ev('M.back') == 1)
lua.execute('M:SetUnit(); STAND.Settle(M); STAND.Loaded(M)')
check('1p ... and stood by its own middle', abs(ev('M:At(0)') + 106) < 0.01 and ev('M.stand.tz') == 1.6, ev('M:At(0)'))
# what can't be done
lua.execute('B1 = Model({ mid = 0.55, far = 4.2, lens = 0.41, high = 292, blind = true }); B1.floorDrop = 106; STAND.Begin(B1, false); B1:SetUnit(); STAND.Settle(B1); STAND.Loaded(B1)')
check('1q a camera that can\'t be read: left as the game frames it', ev('B1.stand') is None and ev('B1.vy') == 0 and 'not stood' in ev('MinimalUIDB.petstand[#MinimalUIDB.petstand]'), ev('MinimalUIDB.petstand[#MinimalUIDB.petstand]'))
lua.execute('B2 = Model({ mid = 0, far = 4.2, lens = 0.41, high = 292 }); B2.floorDrop = 106; STAND.Begin(B2, false); B2:SetUnit(); STAND.Settle(B2); STAND.Loaded(B2)')
check('1r a camera that already looks at the ground: not moved down as well', ev('B2.stand') is None and ev('B2.vy') == 0)
lua.execute('B3 = Model({ mid = 0.5, far = 4.2, lens = 0.41, high = 292 }); B3.floorDrop = 106; B3.SetViewTranslation = nil; STAND.Begin(B3, false); B3:SetUnit(); STAND.Settle(B3); STAND.Loaded(B3)')
check('1s a game without one of the calls: nothing tried, and said', ev('B3.custom') is False and 'SetViewTranslation' in ev('MinimalUIDB.petstand[#MinimalUIDB.petstand]'))
lua.execute('B4 = Model({ mid = 0.5, far = 4.2, lens = 0.41, high = 292 }); STAND.Begin(B4, false); B4:SetUnit(); STAND.Settle(B4); STAND.Loaded(B4)')
check('1t a model with no floor (the character\'s own): never touched', ev('B4.custom') is False)
lua.execute('for i = 1, 30 do STAND.Note("line " .. i) end; STAND.Note("line 30")')
check('1u the record keeps the last eight, none twice running', ev('#MinimalUIDB.petstand') == 8 and ev('MinimalUIDB.petstand[8]') == 'line 30' and ev('MinimalUIDB.petstand[7]') == 'line 29')
lua.execute('MinimalUIDB.petstand = nil; M5 = Model({ mid = 0.55, far = 4.2, lens = 0.41, high = 292 }); M5.floorDrop = 106; STAND.Begin(M5, false); M5:SetUnit(); STAND.Settle(M5); STAND.Loaded(M5)')
check('1v ... and says what was read', ev('MinimalUIDB.petstand[1]').startswith('stood: the game looked at height 0.55 from 4.20 away'), ev('MinimalUIDB.petstand[1]'))
# the floor's line on the page
lua.execute('top, DROP = -4, 24; page = { model = { SetScript = function() end } }\n'
            + cut(SRC, '    page.model.floorDrop = (-296 + 12)', '    pcall(page.model.SetScript'))
check('1w the floor: the shadow\'s middle, less a little, under the frame\'s middle', ev('page.model.floorDrop') == 106, ev('page.model.floorDrop'))
check('1x the page stands the pet, and the wheel asks first', 'C.Stand.Begin(page.model, same)' in SRC and 'C.Stand.Settle(page.model)' in SRC
      and 'if STAND.Wheel(self, delta) then return end' in SRC and '"OnModelLoaded", function(self) C.Stand.Loaded(self) end' in SRC)

# ── 2. the card without the tiles ───────────────────────────────────────
print('2. the card without the tiles')
lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute(HELP)
lua.execute(r'''
function W(name)
  local w = { name = name, shown = true, points = {} }
  function w:SetShown(on) self.shown = on and true or false end
  function w:Show() self.shown = true end
  function w:Hide() self.shown = false end
  function w:ClearAllPoints() self.points = {} end
  function w:SetPoint(p, rel, rp, x, y) self.points[p] = { x = x, y = y } end
  function w:SetHeight(h) self.high = h end
  function w:SetSize(a, b) self.wide, self.high = a, b end
  function w:SetWidth() end
  function w:SetText() end
  function w:SetTextColor() end
  function w:SetColorTexture() end
  function w:EnableMouseWheel() end
  function w:SetScript() end
  function w:CreateTexture() return W("tex") end
  return w
end
function CreateFrame() return W("frame") end
function text() return W("text") end
T = { border = { 0, 0, 0 }, text = { 1, 1, 1 }, textDim = { 0.5, 0.5, 0.5 } }
FILLED = {}
function makeRow(list, i) local r = W("row" .. i) r.i = i return r end
function fillRow(row, d) row.d = d; FILLED[#FILLED + 1] = row.i end
''')
lua.execute('local T, C = T, C\n' + cut(SRC, 'local function makeList(parent, w, h, rowH, barW)', 'C.MakeList = makeList') + '\nmakeList_ = makeList\n')
lua.execute(r'''
ATTRS = { 1, 2, 3, 4, 5 }
TW, TH, TG, CH, ax0 = 44, 54, 6, 20, 10
tilesW = #ATTRS * TW + (#ATTRS - 1) * TG
cardH = 356
listTop = 8 + TH + 12 + 12 + CH + 8 + 20
listH = cardH - listTop - 6
card = W("card"); card.attrs = {}; card.resists = {}; card.resistHead = {}
for i = 1, 5 do card.attrs[i] = W("tile") card.resists[i] = W("chip") end
dg, dl, dr = W("dg"), W("dl"), W("dr")
card.resistHead = { dg, dl, dr }
card.list = makeList_(card, tilesW + 8, listH, 20)
graph, bars = W("graph"), W("bars")
tabs = { details = W("t1"), graph = W("t2") }
for _, t in pairs(tabs) do t.fs, t.bar, t.x = W("fs"), W("bar"), 10 end
C.db.statsView = "graph"
''')
BODY = (cut(SRC, '    local function plan(attrs, res)', '    card.plan = plan\n', last=True)
        + cut(SRC, '    local function setView(v)', '    local tx = ax0')
        + cut(SRC, '    local function place()', '    return card\nend'))
lua.execute('local T, C = T, C\ndo\n' + BODY + '\nsetView_ = setView\nend\n')
ev = lua.eval
def P(a, r): return dict(ev('card.plan(%s, %s)' % (a, r)))
p = P('true', 'true')
check('2a with tiles and resistances: the card as it always was', (p['div'], p['chips'], p['tabs'], p['list'], p['high']) == (74, 86, 114, 134, 216), p)
p = P('true', 'false')
check('2b without resistances: as it always was', (p['tabs'], p['list']) == (70, 90), p)
p = P('false', 'true')
check('2c without tiles: the resistances start the card, no switch, the list has the rest',
      (p['div'], p['chips'], p.get('tabs'), p['list'], p['high']) == (16, 28, None, 58, 292), p)
p = P('false', 'false')
check('2d without either: the list alone', (p.get('tabs'), p['list'], p['high']) == (None, 8, 342), p)
lua.execute('setView_("graph")')
check('2e a card with tiles shows the graph when that is the view', ev('graph.shown') is True and ev('card.list.shown') is False)
rows0 = ev('#card.list.rows')
lua.execute('card.setAttrs(false)')
check('2f the report: no tiles, no graph and no switch for a unit without attributes',
      ev('graph.shown') is False and ev('bars.shown') is False and ev('card.list.shown') is True
      and ev('tabs.details.shown') is False and ev('tabs.graph.shown') is False and ev('card.attrs[3].shown') is False)
check('2g ... no room left over the resistances', ev('dg.points.LEFT.y') == -16 and ev('card.resists[1].points.TOPLEFT.y') == -28 and ev('card.resists[5].points.TOPLEFT.x') == 10 + 4 * 50,
      (ev('dg.points.LEFT.y'), ev('card.resists[1].points.TOPLEFT.y')))
check('2h ... the hairline still ends at the row\'s end', ev('dr.points.RIGHT.x') == 10 + ev('tilesW') and ev('dr.points.RIGHT.y') == -16 and ev('dr.points.LEFT') is not None)
check('2i ... and the list starts under them, taller', ev('card.list.points.TOPLEFT.y') == -58 and ev('card.list.high') == 292 and ev('card.list.visible') == 14 and ev('#card.list.rows') == 14 and rows0 == 10,
      (ev('card.list.points.TOPLEFT.y'), ev('card.list.high'), ev('card.list.visible'), rows0))
check('2j the view kept for the other cards is not changed by it', ev('C.db.statsView') == 'graph' and ev('card.view') == 'graph')
lua.execute('DATA = {} for i = 1, 30 do DATA[i] = { i = i } end FILLED = {} card.list:SetData(DATA)')
check('2k the taller list fills every row it shows', ev('#FILLED') == 14 and ev('card.list.rows[14].d.i') == 14)
lua.execute('card.list:SetOffset(99)')
check('2l ... and scrolls to the end by its new height', ev('card.list.offset') == 16 and ev('card.list.rows[14].d.i') == 30 and abs(ev('card.list.thumb.high') - 292 * 14 / 30) < 0.01,
      (ev('card.list.offset'), ev('card.list.thumb.high')))
lua.execute('card.setAttrs(true)')
check('2m with tiles again: everything back', ev('graph.shown') is True and ev('tabs.graph.shown') is True and ev('card.attrs[3].shown') is True
      and ev('dg.points.LEFT.y') == -74 and ev('card.resists[1].points.TOPLEFT.y') == -86 and ev('card.list.points.TOPLEFT.y') == -134
      and ev('tabs.details.points.TOPLEFT.y') == -114 and ev('card.list.visible') == 10 and ev('card.list.rows[11].shown') is False)
lua.execute('FILLED = {} card.list:SetData(DATA)')
check('2n ... and the shorter list fills only its ten', ev('#FILLED') == 10)
lua.execute('card.setResists(false)')
check('2o resistances off, as before', ev('card.list.points.TOPLEFT.y') == -90 and ev('tabs.details.points.TOPLEFT.y') == -70 and ev('card.resists[1].shown') is False)
lua.execute('card.setAttrs(false)')
check('2p ... and with the tiles off too', ev('card.list.points.TOPLEFT.y') == -8 and ev('card.list.high') == 342)
# updateAttrs decides
lua.execute(r'''
STATS = { player = { 20, 20, 20, 20, 20 }, pet = { 0, 0, 0, 0, 0 } }
FIGHT = false
function UnitStat(unit, i) local v = STATS[unit][i] if FIGHT then return hide(v), hide(v), hide(0), hide(0) end return v, v, 0, 0 end
function fmt(v, p) if plain(v) then return string.format(p, v) end end
function buffColor() return nil end
function updateRadar() end
SAID = {}
function newCard(state)
  local c = { attrs = {}, attrsOn = state }
  for i = 1, 5 do c.attrs[i] = W("tile") c.attrs[i].value = W("v") end
  c.setAttrs = function(on) SAID[#SAID + 1] = on; c.attrsOn = on end
  return c
end
''')
lua.execute('local T = T\n' + cut(SRC, 'local function updateAttrs(card, unit)', 'local function updateResists') + '\nupdateAttrs_ = updateAttrs\n')
lua.execute('SAID = {} updateAttrs_(newCard(nil), "pet")')
check('2q a pet whose five read nothing: the card without tiles', ev('#SAID') == 1 and ev('SAID[1]') is False)
lua.execute('SAID = {} updateAttrs_(newCard(nil), "player")')
check('2r you: with tiles', ev('#SAID') == 1 and ev('SAID[1]') is True)
lua.execute('STATS.pet = { 30, 40, 50, 20, 20 } SAID = {} updateAttrs_(newCard(false), "pet")')
check('2s a pet that does have attributes: with tiles', ev('SAID[1]') is True)
lua.execute('STATS.pet = { 0, 0, 0, 0, 0 } FIGHT = true SAID = {} updateAttrs_(newCard(false), "pet")')
check('2t in a fight the five are hidden: the card stays as it is', ev('#SAID') == 0)

# ── 3. what is known of a pet ───────────────────────────────────────────
print('3. what is known of a pet')
lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute(HELP)
lua.execute(r'''
C_PetInfo = {
  GetPetLoyalty = function() return "Loyalty Level 2 Unruly" end,
  GetPetTrainingPoints = function() return 40, 28 end,
  GetPetFoodTypes = function() return { "Meat", "Fish" } end,
}
''')
lua.execute('local C, call, plain, secret = C, call, plain, secret\n' + cut(SRC, '-- ── What is known of a pet beyond its figures', '-- ── Stats') + '\n_G.PET = C.Pet\n')
ev = lua.eval
check('3a the report\'s cause: the two globals the page asked are not on this game', ev('GetPetLoyalty') is None and ev('GetPetTrainingPoints') is None)
check('3b loyalty, in the game\'s words', ev('PET.Loyalty()') == 'Loyalty Level 2 Unruly')
check('3c training points: not yet spent, and all', ev('PET.Points()') == (12, 40), ev('PET.Points()'))
check('3d what it eats', ev('PET.Eats()') == 'Meat, Fish')
lua.execute('C_PetInfo.GetPetTrainingPoints = function() return 10, 14 end')
check('3e more spent than there are: none, not less than none', ev('PET.Points()') == (0, 10), ev('PET.Points()'))
lua.execute('C_PetInfo.GetPetTrainingPoints = function() return 0, 0 end; C_PetInfo.GetPetLoyalty = function() return "" end; C_PetInfo.GetPetFoodTypes = function() return {} end')
check('3f a pet with none of them (a demon): nothing', ev('PET.Points()') is None and ev('PET.Loyalty()') is None and ev('PET.Eats()') is None)
lua.execute('C_PetInfo.GetPetTrainingPoints = function() return hide(40), hide(2) end; C_PetInfo.GetPetLoyalty = function() return hide(1) end; C_PetInfo.GetPetFoodTypes = function() error("no") end')
check('3g hidden or refused: nothing, and no error', ev('PET.Points()') is None and ev('PET.Loyalty()') is None and ev('PET.Eats()') is None)
lua.execute('C_PetInfo = nil')
check('3h a game without the calls: nothing', ev('PET.Points()') is None and ev('PET.Loyalty()') is None and ev('PET.Eats()') is None)
# (0.1.882) seen: a pet that eats many kinds squeezed the label "Eats" out of its row
lua.execute('''
function six(s) return #s * 6 end
function lines(kinds, room) return table.concat(PET.EatLines(kinds, room, six), " / ") end
MANY = { "Meat", "Fish", "Cheese", "Bread", "Fungus", "Fruit", "Raw Meat", "Raw Fish" }
''')
check('3h2 two kinds: one line, as before', ev('lines({ "Meat", "Fish" }, 180)') == 'Meat, Fish', ev('lines({ "Meat", "Fish" }, 180)'))
check('3h3 many kinds: as many lines as it takes, a comma where a line goes on',
      ev('lines(MANY, 180)') == 'Meat, Fish, Cheese, Bread, / Fungus, Fruit, Raw Meat, / Raw Fish'
      and ev('lines(MANY, 204)') == 'Meat, Fish, Cheese, Bread, Fungus, / Fruit, Raw Meat, Raw Fish' and ev('lines(MANY, 203)').startswith('Meat, Fish, Cheese, Bread, /'),
      ev('lines(MANY, 180)'))
check('3h4 ... no line wider than the room, at any room', all(
      all(len(l) * 6 <= room or ', ' not in l.rstrip(',') for l in ev('lines(MANY, %d)' % room).split(' / ')) for room in range(30, 400, 7)))
check('3h5 ... every kind there once, in the game\x27s order, at any room', all(
      ev('lines(MANY, %d)' % room).replace(' / ', ' ') == 'Meat, Fish, Cheese, Bread, Fungus, Fruit, Raw Meat, Raw Fish' for room in range(10, 400, 7)))
check('3h6 a kind of two words is never split over two lines', all('Raw / ' not in ev('lines(MANY, %d)' % room) for room in range(10, 400, 3)))
check('3h7 a kind too long for a line has the line to itself', ev('lines({ "Meat", "Something Very Long Indeed", "Fish" }, 60)') == 'Meat, / Something Very Long Indeed, / Fish')
check('3h8 one kind: one line, no comma', ev('lines({ "Meat" }, 5)') == 'Meat')
check('3h9 nothing to measure with: by the letters', abs(ev('PET.Wide("Eats")') - 4 * ev('PET.LETTER')) < 1e-9 and ev('PET.meter') is False)
check('3h10 the room of a line: the list less the label, its start and the gaps', abs(ev('PET.Room("Eats")') - (252 - 36 - 4 * ev('PET.LETTER'))) < 1e-9, ev('PET.Room("Eats")'))
lua.execute('PET.listW = 300')
check('3h11 ... of the list as it was made', abs(ev('PET.Room("Eats")') - (300 - 36 - 4 * ev('PET.LETTER'))) < 1e-9)
lua.execute('''
PET.listW = nil
PET.meter = nil
UIParent = { CreateFontString = function() local m = {} function m:Hide() end function m:SetText(s) self.s = s end function m:GetStringWidth() return WIDE(self.s) end return m end }
ns = ns or {}
function ns:SetFont(m, size) FONT = size end
WIDE = function(s) return #s * 5 end
''')
check('3h12 a line of the list\x27s own type to measure with: its width', ev('PET.Wide("Eats")') == 20 and ev('FONT') == 11)
lua.execute('WIDE = function(s) return 0 end')
check('3h13 ... that reads as nothing wide: by the letters', abs(ev('PET.Wide("Eats")') - 4 * ev('PET.LETTER')) < 1e-9)
lua.execute('WIDE = function(s) return hide(20) end')
check('3h14 ... or as a hidden number: by the letters', abs(ev('PET.Wide("Eats")') - 4 * ev('PET.LETTER')) < 1e-9)
lua.execute('WIDE = function(s) error("no") end')
check('3h15 ... or raises: by the letters', abs(ev('PET.Wide("Eats")') - 4 * ev('PET.LETTER')) < 1e-9)
# which of a row's two texts gives way
lua.execute('local C, plain = C, plain\n' + cut(SRC, '-- Which of a row', 'local function fillRow') + '\nfunction rowcut(...) local a, b = C.RowCut(...) return tostring(a) .. ":" .. tostring(b) end')
check('3h16 a short label and a value too long for the row: the value is cut, the label keeps its width', ev('rowcut(24, 400, 252, 0)') == 'true:24')
check('3h17 both fit: as before', ev('rowcut(24, 100, 252, 0)') == 'false:nil' and ev('rowcut(24, 252 - 36 - 24, 252, 0)') == 'false:nil')
check('3h18 a long label is still the one cut (0.1.582)', ev('rowcut(200, 60, 252, 0)') == 'false:nil' and ev('rowcut(109, 200, 252, 0)') == 'false:nil' and ev('rowcut(108, 200, 252, 0)') == 'true:108')
check('3h19 an indented row has that much less room', ev('rowcut(24, 190, 252, 0)') == 'false:nil' and ev('rowcut(24, 190, 252, 12)') == 'true:24')
check('3h20 a width hidden, missing or nothing: as before', ev('rowcut(hide(24), 400, 252, 0)') == 'false:nil' and ev('rowcut(24, nil, 252, 0)') == 'false:nil'
      and ev('rowcut(0, 400, 252, 0)') == 'false:nil' and ev('rowcut(24, 400, 0, 0)') == 'false:nil')
# the pet's Details, whole
lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute(HELP)
lua.execute(r'''
C_PetInfo = {
  GetPetLoyalty = function() return "Loyalty Level 2 Unruly" end,
  GetPetTrainingPoints = function() return 40, 28 end,
  GetPetFoodTypes = function() return { "Meat", "Fish" } end,
}
ns = { Call = call, PetMoodNow = function() return 3, 125 end }
T = { textDim = { 0.5, 0.5, 0.5 }, text = { 1, 1, 1 } }
RED, GREEN = { 1, 0, 0 }, { 0, 1, 0 }
C.PET_MOOD = { { "Unhappy", RED }, { "Content", { 1, 1, 0 } }, { "Happy", GREEN } }
function UnitAttackPower() return 60, 8, 0 end
function UnitDamage() return 21.2, 30.9, 0, 0 end
function UnitAttackSpeed() return 2.0 end
function UnitArmor() return 500, 610, 0, 110, 0 end
function UnitLevel() return 13 end
function UnitHealthMax() return 480 end
function UnitPowerMax() return 100 end
function UnitPowerType() return 2, "FOCUS" end
FOCUS = "Focus"
function GetPetCritChance() return 5.25, 0 end
function GetPetDodgeChance() return 3.5 end
function rows()
  local out, sec = {}, "?"
  local function one(s) out[#out + 1] = sec .. "/" .. s.label .. "=" .. tostring(s.value) end
  for _, r in ipairs(STATS("pet")) do
    if r.kind == "header" then sec = r.text
    elseif r.kind == "pair" then one(r.a) if r.b then one(r.b) end
    elseif r.kind == "stat" then one(r) end
  end
  return table.concat(out, " | ")
end
''')
CHUNK = (cut(SRC, 'local function fmt(v, pattern)', '-- ── ') if 'local function fmt(v, pattern)' in SRC else '')
lua.execute('local T, C, call, plain, secret = T, C, call, plain, secret\nlocal HELD = {}\n'
            + cut(SRC, 'local function secret(v)', '-- ── ') + cut(SRC, 'local DIM, BODY =', 'local RESISTS = {') + '\nSTATS = statsData\n')
ev = lua.eval
got = ev('rows()')
check('3i the pet itself comes first: mood, what that does, training points', got.startswith('Pet/Mood=Happy | Pet/Damage dealt=125% | Pet/Training points=12'), got)
check('3j loyalty and what it eats have a line each, under them', 'Pet/Training points=12 | Pet/Loyalty=Loyalty Level 2 Unruly | Pet/Eats=Meat, Fish | General/' in got, got)
check('3k then its health and its own power, by the game\'s name for it', 'General/Health=480 | General/Focus=100 | Melee/' in got, got)
check('3l its crit with its blows, its dodge with its armor', 'Melee/Crit chance=5.25%' in got and got.endswith('Defense/Armor=610 | Defense/Dodge=3.50%'), got)
lua.execute('C_PetInfo.GetPetFoodTypes = function() return { "Meat", "Fish", "Cheese", "Bread", "Fungus", "Fruit", "Raw Meat", "Raw Fish" } end')
got = ev('rows()')
check('3l2 a pet that eats many kinds: "Eats" on the first line, the rest on lines without a label (0.1.882)',
      'Pet/Eats=Meat, Fish, Cheese, Bread, | Pet/=Fungus, Fruit, Raw Meat, | Pet/=Raw Fish | General/' in got, got)
lua.execute('TIPS = {} for _, r in ipairs(STATS("pet")) do if r.kind == "stat" and (r.label == "Eats" or r.label == "") then TIPS[#TIPS + 1] = r.tooltip end end')
check('3l3 ... each line with the one tooltip, which has them all', ev('#TIPS') == 3 and ev('TIPS[1] == TIPS[2] and TIPS[2] == TIPS[3] and TIPS[1] ~= nil'))
lua.execute('C.db.collapsed.pet_care = true')
check('3l4 ... the section shut: every line of it goes', 'Raw Fish' not in ev('rows()') and 'Fungus' not in ev('rows()'), ev('rows()'))
lua.execute('C.db.collapsed.pet_care = nil; ns.PetMoodNow = function() return nil end; C_PetInfo.GetPetTrainingPoints = function() return 0, 0 end; C_PetInfo.GetPetLoyalty = function() return "" end')
got = ev('rows()')
check('3l5 ... nothing else known of it: "Eats" heads the section, its other lines follow', got.startswith('Pet/Eats=Meat, Fish, Cheese, Bread, | Pet/=Fungus, Fruit, Raw Meat, | Pet/=Raw Fish | General/'), got)
lua.execute('ns.PetMoodNow = function() return 3, 125 end; C_PetInfo.GetPetTrainingPoints = function() return 40, 28 end; C_PetInfo.GetPetLoyalty = function() return "Loyalty Level 2 Unruly" end; C_PetInfo.GetPetFoodTypes = function() return { "Meat", "Fish" } end')
lua.execute('C.db.collapsed.pet_care = true')
check('3m the section shut: its lines go with it', 'Loyalty' not in ev('rows()') and 'Eats' not in ev('rows()') and 'General/Health=480' in ev('rows()'), ev('rows()'))
lua.execute('C.db.collapsed.pet_care = nil; ns.PetMoodNow = function() return nil end; C_PetInfo.GetPetTrainingPoints = function() return 0, 0 end; GetPetCritChance = function() return 0, 0 end; GetPetDodgeChance = function() return 0 end')
got = ev('rows()')
check('3n mood not told and no points: loyalty heads the section, nothing empty', got.startswith('Pet/Loyalty=Loyalty Level 2 Unruly | Pet/Eats=Meat, Fish | General/') and 'Crit' not in got and 'Dodge' not in got, got)
lua.execute('C_PetInfo = nil')
got = ev('rows()')
check('3o a pet nothing is known of: no such section', got.startswith('General/Health=480'), got)
check('3p the line under the bar no longer asks the two globals', 'call(GetPetLoyalty)' not in SRC and 'call(GetPetTrainingPoints)' not in SRC)

# ── 4. the food button's tooltip ────────────────────────────────────────
print('4. the food button\'s tooltip in cards')
lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute(HELP)
lua.execute('EX = {}; MEDIA = "M/"; T = { accent = { 0.2, 0.6, 1 } }')
lua.execute('local EX, MEDIA, T, secret = EX, MEDIA, T, secret\n' + cut(EXT, 'local FEED_MOOD = {', '-- true: the pet eats it. false: it doesn\'t.'))
lua.execute(r'''
function tip(o)
  local t = EX.FeedTip(o)
  local c, l = {}, {}
  for _, d in ipairs(t.cards) do
    c[#c + 1] = tostring(d.title) .. "[" .. tostring(d.corner or "") .. "] " .. tostring(d.label or "") .. " <" .. tostring(d.icon) .. ">"
  end
  for _, d in ipairs(t.lines) do l[#l + 1] = d[1] end
  return t.title .. "/" .. tostring(t.right), table.concat(c, " | "), table.concat(l, " | ")
end
''')
ev = lua.eval
head, cards, lines = ev('tip({ food = "Tough Jerky", picture = 133972, feedings = 25, kept = 3, eats = "Meat, Fish", untested = 0, mood = 3 })')
check('4a the report\'s tooltip: the mood beside the title', head == 'Feed pet/Happy', head)
check('4b a card for what a click feeds, with the food\'s own picture and how many are left', cards.startswith('Tough Jerky[25 left] Click to feed <133972>'), cards)
check('4c a card for what is kept back, one for what it eats', 'Kept for you[] 3 buff foods, never fed to it <M/micro_bound.tga> | Eats[Meat, Fish]  <M/micro_class_druid.tga>' in cards, cards)
check('4d the same in lines, for a tooltip that takes no cards', lines == 'Click to feed: Tough Jerky | 25 feedings left | Buff food kept for you: 3 | Eats: Meat, Fish', lines)
head, cards, lines = ev('tip({ feedings = 0, kept = 0, untested = 2 })')
check('4e nothing to feed: said on the first card, no mood where none is told', head == 'Feed pet/nil' and cards.startswith('Nothing to feed it[] Nothing in your bags it eats <M/micro_food.tga>') and 'Kept' not in cards
      and lines.startswith('Nothing in your bags it eats'), (head, cards, lines))
check('4f untested food is said where the diet is', 'Eats[] 2 untested foods: try feeding them by hand' in cards and lines.endswith('2 untested foods: try feeding them by hand'), cards)
head, cards, lines = ev('tip({ food = "Bread", feedings = 1, kept = 1, mood = hide(3) })')
check('4g one of each, no picture, a hidden mood', head == 'Feed pet/nil' and cards == 'Bread[1 left] Click to feed <M/micro_food.tga> | Kept for you[] 1 buff food, never fed to it <M/micro_bound.tga>' and '1 feeding left' in lines, (head, cards, lines))
check('4h every emblem named is a file', all(os.path.exists(os.path.join(ADDON, 'Media', f)) for f in ('micro_food.tga', 'micro_bound.tga', 'micro_class_druid.tga')))
check('4i the button draws the cards, and the lines where it can\'t', 'if not (ns.TipCards and ns.TipCards(GameTooltip, tip.cards)) then' in EXT and 'EX.FeedTip({ food = best and itemName(best) or nil' in EXT)
check('4j a card takes a thing\'s own picture, in its own colours', 'local picture = type(d.icon) == "number"' in TIP and '(picture and WHITE) or T.text' in TIP)

print('%d checks, %d failed' % (checks, len(fails)))
sys.exit(1 if fails else 0)
