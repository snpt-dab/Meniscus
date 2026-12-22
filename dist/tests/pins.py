"""Pinned recipes (Pins.lua; the Pins tab in the console's wing).

Pins.lua is loaded WHOLE into a stand-in game: a saved file with recipes on
file as Extras.lua writes them, bags the game counts, a bank and another
character's bags as last written down. Then the tab's switch is run as it
stands in Tracker.lua (TR:ApplyConsole).

    PYTHONPATH=<folder with lupa> python dist/tests/pins.py [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..')
def src(name): return io.open(os.path.join(ADDON, name), encoding='utf-8').read()
PINS, TRACKER, TOC, PANEL, PROF, EXTRAS = (src(n) for n in
    ('Pins.lua', 'Tracker.lua', 'Meniscus.toc', 'Panel.lua', 'Professions.lua', 'Extras.lua'))

fails, checks = [], 0


def check(name, ok, got=None):
    global checks
    checks += 1
    if not ok:
        fails.append(name)
        print('FAIL', name, '' if got is None else '| got: ' + str(got)[:300])


WORLD = r"""
HIDDEN = {}
function issecretvalue(v) return v == HIDDEN end
function wipe(t) for k in pairs(t) do t[k] = nil end return t end
unpack = unpack or table.unpack
CLOCK = 100
function GetTime() return CLOCK end
TIMERS = {}
C_Timer = { After = function(d, fn) TIMERS[#TIMERS + 1] = fn end }
function runTimers() local t = TIMERS; TIMERS = {}; for _, fn in ipairs(t) do fn() end end
SHIFT = false
function IsShiftKeyDown() return SHIFT end
FIGHT = false
function InCombatLockdown() return FIGHT end
function UnitAffectingCombat() return FIGHT end
CURSOR_Y = 0
function GetCursorPosition() return 0, CURSOR_Y end
-- The game's call that opens a recipe, and our professions window as Pins.lua sees it.
OPENED, WANTED, HAS, OPEN_RAISES = {}, {}, {}, false
C_TradeSkillUI = { OpenRecipe = function(id) if OPEN_RAISES then error("blocked") end OPENED[#OPENED + 1] = id end }

-- A widget keeps what it is told. A name it does not know reads as a
-- do-nothing call only when it begins with a capital (a field of ours, such
-- as b.item, must read as nothing).
local W = {}
W.__index = function(t, k)
  if W[k] then return W[k] end
  if type(k) == "string" and k:match("^%u") then return function() end end
end
function W:Show() self.shown = true; if self.scripts.OnShow then self.scripts.OnShow(self) end end
function W:Hide() self.shown = false end
function W:SetShown(on) if on then if not self.shown then self:Show() end else self:Hide() end end
function W:IsShown() return self.shown end
function W:SetText(s) self.text = s end
function W:GetText() return self.text end
function W:SetWidth(w) self.w = w end
function W:SetHeight(h) self.h = h end
function W:SetSize(w, h) self.w, self.h = w, h end
function W:GetWidth() return self.w or 0 end
function W:GetHeight() return self.h or 0 end
function W:GetStringHeight() return 12 end
function W:GetFrameLevel() return 1 end
function W:GetTop() return 500 end
function W:GetEffectiveScale() return 1 end
function W:SetVertexColor(r, g, b) self.vertex = { r, g, b } end
function W:SetTexture(t) self.tex = t end
function W:GetStringWidth() return #(self.text or "") * 6 end
function W:SetPoint(...) self.points[#self.points + 1] = { ... } end
function W:ClearAllPoints() self.points = {} end
function W:SetScript(what, fn) self.scripts[what] = fn end
function W:GetScript(what) return self.scripts[what] end
function W:SetAlpha(a) self.alpha = a end
function W:SetTextColor(r, g, b) self.color = { r, g, b } end
function W:RegisterEvent(e) self.events[e] = true end
function W:RegisterUnitEvent(e, u) self.events[e] = u end
function W:SetLabel(s) self.label = s end
function W:AddDoubleLine(a, b) self.lines[#self.lines + 1] = tostring(a) .. " | " .. tostring(b) end
function W:AddLine(a) self.lines[#self.lines + 1] = tostring(a) end
local function widget(kind, parent)
  return setmetatable({ kind = kind, parent = parent, shown = true, scripts = {}, points = {}, events = {}, lines = {} }, W)
end
function W:CreateFontString() return widget("FontString", self) end
function W:CreateTexture() return widget("Texture", self) end
FRAMES = {}
function CreateFrame(kind, name, parent)
  local f = widget(kind, parent)
  FRAMES[#FRAMES + 1] = f
  return f
end
GameTooltip = widget("GameTooltip")
function fire(e, ...)
  for _, f in ipairs(FRAMES) do
    if f.events[e] and f.scripts.OnEvent then f.scripts.OnEvent(f, e, ...) end
  end
end

-- The game's items: what the bags hold, by the game's own count.
BAGS, NAMES = {}, { [10] = "Copper Ore", [11] = "Rough Stone", [12] = "Linen Cloth", [13] = "Coarse Thread" }
ASKED = 0
C_Item = {
  GetItemCount = function(id) ASKED = ASKED + 1; return BAGS[id] or 0 end,
  GetItemInfo = function(id) return NAMES[id] end,
  GetItemIconByID = function(id) return 1000 + id end,
  RequestLoadItemDataByID = function() end,
}

ns = { modules = {}, commands = {}, Theme = { text = { 0.9, 0.9, 0.9 }, textDim = { 0.5, 0.5, 0.5 }, accent = { 0.3, 0.7, 1 }, border = { 0.2, 0.2, 0.2 } } }
ns.modules.Professions = { Has = function(id) return HAS[id] == true end, Want = function(id) WANTED[#WANTED + 1] = id end }
ME = "Me-Twin Peaks"
function ns:CharKey() return ME end
function ns:NewModule(name, defaults) local m = {}; ns.modules[name] = m; return m end
SAID = {}
function ns:Print(...) SAID[#SAID + 1] = table.concat({ ... }, " ") end
function ns:SetFont() end
function ns.Timed(label, fn, ...) return fn(...) end

-- The saved file. Recipes as Extras.lua writes them: n, r = { item = how
-- many }, o = what it makes.
MinimalUIDB = {
  recipes = {
    ["Me-Twin Peaks"] = {
      [501] = { n = "Copper Bar Stack", r = { [10] = 4 }, o = 90, p = "Mining" },
      [502] = { n = "Rough Weightstone", r = { [10] = 2, [11] = 1 }, o = 91, p = "Blacksmithing" },
      [503] = { n = "Linen Bandage", r = { [12] = 1 }, o = 92, p = "First Aid" },
      [504] = { n = "Minor Enchant", r = { [13] = 2 }, o = false, p = "Enchanting" },
    },
    ["Ann-Twin Peaks"] = { [601] = { n = "Ann's own", r = { [10] = 1 }, o = 95 } },
  },
  inv = {
    ["Me-Twin Peaks"] = { bags = { [10] = 3 }, bank = { [10] = 40, [11] = 5 } },
    ["Ann-Twin Peaks"] = { bags = { [10] = 7 }, bank = { [10] = 2, [12] = 9 } },
    ["Bea-Other Realm"] = { bags = { [10] = 100 }, bank = {} },
  },
}
"""

lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute(WORLD)
lua.execute('function LOADPINS(s) local f = assert(loadstring(s, "Pins.lua")); f("Meniscus", ns) end')
lua.globals().LOADPINS(PINS)
lua.execute('PN = ns.Pins; PN:OnInit({ enabled = true })')
ev = lua.eval
def book(): return [(e.id, e.n) for e in ev('MinimalUIDB.pins and MinimalUIDB.pins[ME] or {}').values()]
def plan():
    lua.execute('PN.Dirty()')
    out = []
    for pin in ev('PN.Plan()').values():
        out.append({'id': pin.id, 'n': pin.n, 'name': pin.name, 'known': pin.known, 'ready': pin.ready,
                    'mats': [(m.item, m.have, m.need, m.short, m.bank or 0, m.others or 0) for m in pin.mats.values()]})
    return out

# ── 1. What is pinned ────────────────────────────────────────────────────
check('1a nothing pinned at first', book() == [] and ev('PN.Count(501)') == 0)
check('1b a pin: once', ev('PN.Pin(501)') == 1 and book() == [(501, 1)], book())
check('1c once more', ev('PN.Step(501)') == 2 and book() == [(501, 2)], book())
check('1d a second recipe goes after the first', ev('PN.Pin(502, 3)') == 3 and book() == [(501, 2), (502, 3)], book())
check('1e a count is changed in place: the order stays', ev('PN.Pin(501, 5)') == 5 and book() == [(501, 5), (502, 3)], book())
check('1f never more than the most', ev('PN.Pin(501, 500)') == ev('PN.MAX') and book()[0] == (501, ev('PN.MAX')), book())
check('1g a step down', ev('PN.Pin(501, 2)') == 2 and ev('PN.Step(501, -1)') == 1, book())
check('1h down to nothing: no longer pinned', ev('PN.Step(501, -1)') == 0 and book() == [(502, 3)], book())
check('1i below nothing is nothing, and nothing is added', ev('PN.Step(503, -5)') == 0 and book() == [(502, 3)], book())
check('1j not a number: nothing', ev('PN.Pin("x")') == 0 and ev('PN.Pin(HIDDEN)') == 0 and book() == [(502, 3)], book())
lua.execute('ME = "Ann-Twin Peaks"')
check('1k another character has its own pins', book() == [] and ev('PN.Pin(601)') == 1 and book() == [(601, 1)], book())
lua.execute('ME = "Me-Twin Peaks"')
check('1l and yours are as they were', book() == [(502, 3)], book())
lua.execute('PN.Clear()')
check('1m cleared', book() == [] and ev('#MinimalUIDB.pins["Ann-Twin Peaks"]') == 1, book())
heard = []
lua.globals().HEAR = lambda: heard.append(1)
lua.execute('PN.Listen(HEAR); PN.Pin(503)')
check('1n a change is told to who listens', len(heard) == 1, heard)
lua.execute('PN.Clear()')

# ── 2. What each pin needs and has ───────────────────────────────────────
lua.execute('BAGS = { [10] = 20, [11] = 1 }; PN.Pin(501, 3); PN.Pin(502, 5)')
p = plan()
check('2a both pins, in the order pinned, by the names on file',
      [(x['id'], x['n'], x['name']) for x in p] == [(501, 3, 'Copper Bar Stack'), (502, 5, 'Rough Weightstone')], p)
check('2b the first takes what it needs of the ore: 12 of 20', p[0]['mats'] == [(10, 12, 12, 0, 0, 0)], p[0])
check('2c the second gets what is left, 8 of 10, never the 20 again',
      (10, 8, 10, 2, 40, 9) in p[1]['mats'], p[1])
check('2d its other material: 1 of 5, the bank\'s said', (11, 1, 5, 4, 5, 0) in p[1]['mats'], p[1])
tot = [(t.item, t.have, t.need, t.short, t.bank or 0, t.others or 0) for t in ev('PN.Totals()').values()]
check('2d2 the total: the ore of both added up, 20 of 22, and the stone', tot == [(10, 20, 22, 2, 40, 9), (11, 1, 5, 4, 5, 0)], tot)
check('2e ready only with everything in hand', p[0]['ready'] is True and p[1]['ready'] is False, p)
check('2f the bank and the others are said only for what is short', p[0]['mats'][0][4:] == (0, 0), p[0])
check('2g others: this realm\'s, bags and bank, never your own nor another realm\'s', ev('PN.Others(10)') == 9, ev('PN.Others(10)'))
check('2h what is short comes first', [m[3] > 0 for m in p[1]['mats']] == [True, True], p[1])
lua.execute('BAGS = { [10] = 20, [11] = 9 }')
p = plan()
check('2i with the stone in hand, the short one leads', [m[0] for m in p[1]['mats']] == [10, 11] and p[1]['mats'][1][3] == 0, p[1])
check('2j how many more of the ore: 2, for one recipe', ev('PN.Short(10)') == (2, 1), ev('PN.Short(10)'))
check('2k nothing more of the stone', ev('PN.Short(11)') == (0, 0), ev('PN.Short(11)'))
lua.execute('BAGS = { [10] = 22, [11] = 9 }')
p = plan()
check('2l everything in hand: both ready', [x['ready'] for x in p] == [True, True], p)
tot = [(t.item, t.have, t.need, t.short, t.bank or 0, t.others or 0) for t in ev('PN.Totals()').values()]
check('2l2 the total then: all of it held, no word of bank or others', tot == [(10, 22, 22, 0, 0, 0), (11, 5, 5, 0, 0, 0)], tot)
lua.execute('BAGS = { [10] = 22, [11] = 2 }')
plan()
tot = [(t.item, t.short) for t in ev('PN.Totals()').values()]
check('2l3 what is short leads the total', tot == [(11, 3), (10, 0)], tot)
lua.execute('PN.Clear(); PN.Pin(777, 2)')
p = plan()
check('2m a recipe not on file: shown, not known, not ready, no materials',
      len(p) == 1 and p[0]['known'] is False and p[0]['ready'] is False and p[0]['mats'] == [] and p[0]['name'] is None, p)
lua.execute('PN.Clear(); PN.Pin(601)')
check('2n another character\'s recipe is not yours', plan()[0]['known'] is False, plan())
lua.execute('PN.Clear(); PN.Pin(501, 2)')
# the game will not say: what was last written down of the bags
lua.execute('KEEPCOUNT = C_Item.GetItemCount; C_Item.GetItemCount = nil')
check('2o no count from the game: the bags as last written down (3)', plan()[0]['mats'] == [(10, 3, 8, 5, 40, 9)], plan())
lua.execute('C_Item.GetItemCount = function() return HIDDEN end')
check('2p a hidden count: the same', plan()[0]['mats'] == [(10, 3, 8, 5, 40, 9)], plan())
lua.execute('C_Item.GetItemCount = function() error("no") end')
check('2q a call that raises: the same', plan()[0]['mats'] == [(10, 3, 8, 5, 40, 9)], plan())
lua.execute('C_Item.GetItemCount = KEEPCOUNT')
check('2r a count of a test\'s own', [(m.have, m.need) for m in ev('PN.Plan(function() return 5 end)')[1].mats.values()] == [(5, 8)])
# the answer is kept a moment, and not past a change
lua.execute('BAGS = { [10] = 1 }; PN.Dirty(); ASKED = 0; PN.Plan(); PN.Plan(); PN.Plan()')
check('2s asked three times in a moment: the game is asked once', ev('ASKED') == 1, ev('ASKED'))
lua.execute('CLOCK = CLOCK + 2; PN.Plan()')
check('2t after its time: asked again', ev('ASKED') == 2, ev('ASKED'))
lua.execute('PN.Step(501); PN.Plan()')
check('2u after a change: asked again', ev('ASKED') == 3 and ev('PN.Plan()')[1].n == 3, ev('ASKED'))
lua.execute('PN.Clear()')

# ── 3. A material's tooltip ──────────────────────────────────────────────
def tip(item):
    lua.execute('TIP = { lines = {} }; function TIP:AddDoubleLine(a, b) self.lines[#self.lines + 1] = a .. " | " .. b end')
    lua.globals().ITEM = item
    r = ev('PN.TipLine(TIP, ITEM)')
    return r, list(ev('TIP.lines').values())
check('3a nothing pinned: no line', tip(10) == (False, []), tip(10))
lua.execute('BAGS = { [10] = 5 }; PN.Pin(501, 2); PN.Pin(502, 1)')
check('3b the ore is short by 5 (8 and 2 needed, 5 held)', tip(10) == (True, ['Pinned | 5 more']), tip(10))
check('3c the stone by 1', tip(11) == (True, ['Pinned | 1 more']), tip(11))
check('3d a thing no pin needs: no line', tip(12) == (False, []), tip(12))
lua.execute('BAGS = { [10] = 50, [11] = 4 }; PN.Dirty()')
check('3e all in hand: no line', tip(10) == (False, []) and tip(11) == (False, []), tip(10))
check('3f not a number: no line', tip('x') == (False, []), tip('x'))
lua.execute('PN.db.enabled = false; BAGS = {}; PN.Dirty()')
check('3g switched off: no line', tip(10) == (False, []), tip(10))
lua.execute('PN.db.enabled = true; PN.Clear()')

# ── 4. A craft counts its pin down ───────────────────────────────────────
lua.execute('MinimalUIDB.pinlog = nil; PN.Pin(501, 3); PN.Pin(504, 2)')
lua.execute('fire("UNIT_SPELLCAST_SUCCEEDED", "player", "cast-1", 501)')
check('4a your cast of the recipe: one fewer', book() == [(501, 2), (504, 2)], book())
lua.execute('fire("TRADE_SKILL_ITEM_CRAFTED_RESULT", { itemID = 90 })')
check('4b the item of that same craft a moment later: not counted again', book() == [(501, 2), (504, 2)], book())
lua.execute('CLOCK = CLOCK + 3; fire("TRADE_SKILL_ITEM_CRAFTED_RESULT", { itemID = 90 })')
check('4c the item alone, a craft later: one fewer', book() == [(501, 1), (504, 2)], book())
lua.execute('fire("UNIT_SPELLCAST_SUCCEEDED", "player", "cast-2", 501)')
check('4d and its cast in the same moment: not again', book() == [(501, 1), (504, 2)], book())
lua.execute('CLOCK = CLOCK + 3; fire("UNIT_SPELLCAST_SUCCEEDED", "player", "cast-3", 999)')
check('4e a cast of something else: nothing', book() == [(501, 1), (504, 2)], book())
lua.execute('fire("TRADE_SKILL_ITEM_CRAFTED_RESULT", { itemID = 12345 }); fire("TRADE_SKILL_ITEM_CRAFTED_RESULT", { itemID = 0 }); fire("TRADE_SKILL_ITEM_CRAFTED_RESULT", nil)')
check('4f an item no pin makes, none, no word at all: nothing', book() == [(501, 1), (504, 2)], book())
lua.execute('fire("UNIT_SPELLCAST_SUCCEEDED", "player", "cast-4", HIDDEN)')
check('4g a hidden spell: nothing', book() == [(501, 1), (504, 2)], book())
lua.execute('fire("UNIT_SPELLCAST_SUCCEEDED", "player", "cast-5", 504); CLOCK = CLOCK + 3; fire("UNIT_SPELLCAST_SUCCEEDED", "player", "cast-6", 504)')
check('4h a recipe that makes no item: by its casts, to nothing, and unpinned', book() == [(501, 1)], book())
lua.execute('CLOCK = CLOCK + 3; fire("UNIT_SPELLCAST_SUCCEEDED", "player", "cast-7", 501)')
check('4i the last one made: unpinned', book() == [], book())
lua.execute('CLOCK = CLOCK + 3; fire("UNIT_SPELLCAST_SUCCEEDED", "player", "cast-8", 501)')
check('4j made again, no longer pinned: nothing, and not pinned anew', book() == [], book())
log = dict(ev('MinimalUIDB.pinlog').items())
check('4k the record says which sign it was',
      log.get('a pinned recipe was made, by the cast: counted down') == 4
      and log.get('a pinned recipe was made, by the item: counted down') == 1
      and log.get('a craft said twice (cast and item): counted once') == 2, log)
check('4l the casts heard are your own only', any(f.events['UNIT_SPELLCAST_SUCCEEDED'] == 'player' for f in ev('FRAMES').values() if f.events['UNIT_SPELLCAST_SUCCEEDED']))

# ── 5. The pill on a recipe's card, and the chevrons ────────────────────
lua.execute('PILL = CreateFrame("Button"); PILL:Hide(); ST = PN.Stepper(CreateFrame("Frame"), 22, 12, 12); ST:Hide()')
def face(): lua.execute('PN.Face(PILL, 502, false, ST)')
def click(what): lua.execute('ST.%s.scripts.OnClick(ST.%s); PN.Face(PILL, 502, false, ST)' % (what, what))
face()
check('5a not pinned: the pill says "Pin", no chevrons', ev('PILL.shown') is True and ev('PILL.label') == 'Pin' and ev('ST.shown') is False, ev('PILL.label'))
lua.execute('PN.Toggle(502)'); face()
check('5b the pill pressed: pinned once; it says "Unpin", the chevrons show with the count',
      book() == [(502, 1)] and ev('PILL.label') == 'Unpin' and ev('ST.shown') is True and ev('ST.num.text') == 1 and ev('ST.pinID') == 502,
      (book(), ev('PILL.label'), ev('ST.num.text')))
click('up')
check('5c the chevron up: one more', book() == [(502, 2)] and ev('ST.num.text') == 2, book())
lua.execute('SHIFT = true'); click('up')
check('5d with Shift: five more', book() == [(502, 7)] and ev('ST.num.text') == 7, book())
click('down')
check('5e the chevron down with Shift: five less', book() == [(502, 2)], book())
lua.execute('SHIFT = false'); click('down')
check('5f the chevron down: one less', book() == [(502, 1)] and ev('ST.num.text') == 1, book())
click('down')
check('5g down from one: unpinned, "Pin" again and no chevrons', book() == [] and ev('PILL.label') == 'Pin' and ev('ST.shown') is False, (book(), ev('PILL.label')))
lua.execute('PN.Toggle(502); PN.Step(502, 3); PN.Toggle(502)'); face()
check('5h the pill pressed while pinned: unpinned whatever the count', book() == [] and ev('PILL.label') == 'Pin', book())
lua.execute('PN.Toggle(502); PN.Face(PILL, 502, true, ST)')
check('5i another crafter\'s list: no pill and no chevrons', ev('PILL.shown') is False and ev('ST.shown') is False)
lua.execute('PN.Face(PILL, 502, false, ST); PN.Face(PILL, nil, false, ST)')
check('5j no recipe: neither', ev('PILL.shown') is False and ev('ST.shown') is False)
lua.execute('PN.Face(nil, 502, false, ST); PN.Face(PILL, 502, false, nil); PN.Clear()')
check('5k no pill, or no chevrons, to face: no fault', True)
check('5l the chevrons are our two pictures, down at the left and up at the right',
      ev('ST.down.tex.tex').endswith('micro_chev_down.tga') and ev('ST.up.tex.tex').endswith('micro_chev_up.tga')
      and ev('ST.down.points[1][1]') == 'LEFT' and ev('ST.up.points[1][1]') == 'RIGHT'
      and all(os.path.exists(os.path.join(HERE, '..', '..', 'Media', 'micro_chev_%s.tga' % n)) for n in ('up', 'down')))
lua.execute('ST.up.scripts.OnEnter(ST.up)')
lit = list(ev('ST.up.tex.vertex').values())
lua.execute('ST.up.scripts.OnLeave(ST.up)')
check('5m a chevron lights when pointed at', lit == [0.9, 0.9, 0.9] and list(ev('ST.up.tex.vertex').values()) == [0.5, 0.5, 0.5], lit)
check('5n the stepper is as wide as two chevrons and the number', ev('ST.w') == 22 * 2 + ev('PN.STEP_NUM') and ev('ST.h') == 22)

# ── 6. The list in the wing ──────────────────────────────────────────────
lua.execute('P = CreateFrame("Frame"); P:SetSize(240, 180); HOLD = PN.Build(P, 22); HOLD:SetSize(240, 158); V = PN.view')
check('6a the list is made hidden, once', ev('HOLD.shown') is False and ev('PN.Build(P, 22) == HOLD'))
def rows():
    return [(r.fs.text, r.pinID, r.item, r.dot.shown) for r in ev('V.rows').values() if r.shown and not r.total]
def steps():
    return [(r.pinID, r.step.num.text) for r in ev('V.rows').values() if r.shown and r.pinID and r.step and r.step.shown]
def chevron(pin, what):
    lua.globals().WHICH, lua.globals().WHAT = pin, what
    lua.execute('for _, r in ipairs(V.rows) do if r.shown and r.pinID == WHICH then local c = r.step[WHAT]; c.scripts.OnClick(c) break end end; runTimers()')
def name_click(pin, button='LeftButton'):
    lua.globals().WHICH, lua.globals().WHAT = pin, button
    lua.execute('for _, r in ipairs(V.rows) do if r.shown and r.pinID == WHICH then r.scripts.OnClick(r, WHAT) break end end')
def totals():
    return [(r.fs.text, r.pinID, r.item, r.dot.shown) for r in ev('V.rows').values() if r.shown and r.total]
lua.execute('BAGS = { [10] = 9, [11] = 0 }; PN.Clear(); runTimers(); HOLD:Show()')
r = rows()
check('6b shown with nothing pinned: one line saying so', len(r) == 1 and r[0][0] == 'No recipes pinned.' and r[0][1] is None, r)
lua.execute('PN.Pin(501, 2); PN.Pin(502, 2); runTimers()')
r = rows()
check('6c two recipes: a line each and a line a material', len(r) == 5, r)
check('6d the recipe\'s line: its name; how many times stands between its chevrons',
      r[0][0] == 'Copper Bar Stack' and r[0][1] == 501 and steps() == [(501, 2), (502, 2)], (r[0], steps()))
check('6d2 a material\'s line and the total\'s have no chevrons', all(not (x.step and x.step.shown) for x in ev('V.rows').values() if x.shown and not x.pinID))
row = ev('V.rows[4]')
check('6d3 the name ends short of the chevrons, and they end where the lines do',
      row.pinID == 501 and row.fs.w + row.step.w <= 221 - 13 and row.step.points[1][1] == 'TOPRIGHT' and row.step.points[1][4] == 5 + 221,
      (row.fs.w, row.step.w, row.step.points[1][4]))
check('6d4 the divider stands between the total and the recipes', ev('V.rule.shown') is True and ev('V.rule.w') == 221
      and -ev('V.rows[3].points[1][5]') < -ev('V.rule.points[1][5]') < -ev('V.rows[4].points[1][5]'), ev('V.rule.points[1][5]'))
check('6e a ready recipe has the mark, one that is short has none', r[0][3] is True and r[2][3] is False, r)
check('6f a material in hand: dim, have and need, its name', '8/8' in r[1][0] and 'Copper Ore' in r[1][0] and r[1][2] == 10 and r[1][1] is None, r[1])
GREEN, AMBER = '6beb80', 'ffc759'
def colour(i): return [round(x, 2) for x in ev('V.rows[%d].fs.color' % i).values()]
check('6f2 in hand is green: the count', '|cff%s8/8|r' % GREEN in r[1][0], r[1][0])
check('6f3 still short is amber', '|cff%s1/4|r' % AMBER in r[3][0] and GREEN not in r[3][0], r[3][0])
check('6f4 a ready recipe\'s name is green, a short one\'s is not', colour(4) == [0.42, 0.92, 0.5] and colour(6) == [0.9, 0.9, 0.9], (colour(4), colour(6)))
check('6f5 the mark is the check, in green', ev('V.rows[4].dot.kind') == 'Texture' and 'micro_check.tga' in PINS
      and os.path.exists(os.path.join(HERE, '..', '..', 'Media', 'micro_check.tga')))
check('6g a short one: have and need, and where more lies', '1/4' in r[3][0] and 'bank 40' in r[3][0] and 'alts 9' in r[3][0], r[3])
check('6h the other short one', '0/2' in r[4][0] and 'Rough Stone' in r[4][0] and 'bank 5' in r[4][0] and 'alts' not in r[4][0], r[4])
check('6i a material\'s picture is written into its line', '|T1010:' in r[1][0], r[1])
t = totals()
check('6i2 two pins: a total on top, a heading and a line a material', len(t) == 3 and t[0][0] == 'TOTAL' and t[0][2] is None, t)
check('6i3 the ore of both recipes together, 9 of 12, and where more lies', '9/12' in t[1][0] and 'Copper Ore' in t[1][0] and 'bank 40' in t[1][0] and 'alts 9' in t[1][0] and t[1][2] == 10, t[1])
check('6i4 the stone, 0 of 2', '0/2' in t[2][0] and 'Rough Stone' in t[2][0], t[2])
check('6i5 a total line is no pin; with something short the heading has no mark and is dim',
      all(x[1] is None and x[3] is False for x in t) and colour(1) == [0.5, 0.5, 0.5], (t, colour(1)))
check('6i6 the total stands over the recipes', [bool(r.total) for r in ev('V.rows').values() if r.shown][:4] == [True, True, True, False])
check('6i7 the lines end short of the scroll bar\'s room', ev('V.content.w') == 240 - ev('PN.BAR_ROOM'), ev('V.content.w'))
check('6j the list is as tall as its lines', ev('V.total') > 5 * 12 and ev('V.content.h') == ev('V.total'), ev('V.total'))
# a line clicked
chevron(502, 'down')
check('6k a line\'s chevron down: one less', book() == [(501, 2), (502, 1)], book())
r = rows()
check('6l and the list says so', steps() == [(501, 2), (502, 1)] and '1/2' in r[3][0], (steps(), r))
chevron(502, 'up')
check('6m its chevron up: one more', book() == [(501, 2), (502, 2)] and steps() == [(501, 2), (502, 2)], book())
lua.execute('SHIFT = true'); chevron(501, 'up'); lua.execute('SHIFT = false')
check('6m2 with Shift: five', book() == [(501, 7), (502, 2)], book())
lua.execute('PN.Pin(501, 2); runTimers()')
# a recipe's name clicked: the recipe itself
name_click(501, 'RightButton')
check('6m3 a right click on a name: nothing', list(ev('OPENED').values()) == [] and list(ev('WANTED').values()) == [] and book() == [(501, 2), (502, 2)])
name_click(501)
check('6m4 a click on a name: the window is told which recipe, then the game is asked to open it; no count changes',
      list(ev('WANTED').values()) == [501] and list(ev('OPENED').values()) == [501] and book() == [(501, 2), (502, 2)], list(ev('OPENED').values()))
lua.execute('SAID = {}; ns.profTradeOpen = true; runTimers()')
check('6m5 a profession\'s window up a second later: nothing said', list(ev('SAID').values()) == [], list(ev('SAID').values()))
name_click(502)
lua.execute('SAID = {}; ns.profTradeOpen = false; runTimers()')
check('6m6 none up a second later: said, with what to do', len(ev('SAID')) == 1 and 'did not open' in ev('SAID[1]'), list(ev('SAID').values()))
lua.execute('OPENED, WANTED, SAID = {}, {}, {}; HAS[501] = true')
name_click(501)
check('6m7 its profession already open: the recipe is picked, the game is not asked',
      list(ev('WANTED').values()) == [501] and list(ev('OPENED').values()) == [] and list(ev('SAID').values()) == [])
lua.execute('OPENED, WANTED, SAID, HAS = {}, {}, {}, {}; FIGHT = true')
name_click(501)
check('6m8 in a fight: nothing asked, and said so', list(ev('WANTED').values()) == [] and list(ev('OPENED').values()) == [] and 'fight' in ev('SAID[1]'), list(ev('SAID').values()))
lua.execute('FIGHT = false; SAID = {}; OPEN_RAISES = true; MinimalUIDB.pinfail = nil')
name_click(501)
check('6m9 the game\'s call raises: said and written down; the window still knows what is wanted',
      'would not open' in ev('SAID[1]') and 'blocked' in ev('MinimalUIDB.pinfail') and list(ev('WANTED').values()) == [501], list(ev('SAID').values()))
lua.execute('OPEN_RAISES = false; SAID, WANTED = {}, {}; KEEPOPEN = C_TradeSkillUI.OpenRecipe; C_TradeSkillUI.OpenRecipe = nil; MinimalUIDB.pinfail = nil')
name_click(501)
check('6m10 no such call on this game: said, nothing else', "can't open" in ev('SAID[1]') and list(ev('WANTED').values()) == [], list(ev('SAID').values()))
lua.execute('C_TradeSkillUI.OpenRecipe = KEEPOPEN; SAID, WANTED, OPENED = {}, {}, {}; runTimers()')
lua.execute('for _, r in ipairs(V.rows) do if r.shown and r.item then r.scripts.OnClick(r, "RightButton") end end; runTimers()')
check('6n a click on a material\'s line changes nothing', book() == [(501, 2), (502, 2)], book())
# the bags change
lua.execute('BAGS = { [10] = 12, [11] = 2 }; fire("BAG_UPDATE_DELAYED"); runTimers()')
r = rows()
check('6o the bags changed: the list is made again, both ready', r[0][3] is True and r[2][3] is True and '4/4' in r[3][0], r)
check('6o2 and the total: all of it', '12/12' in totals()[1][0] and '2/2' in totals()[2][0], totals())
check('6o3 everything for every pin in hand: the TOTAL heading is green and has the check',
      totals()[0][3] is True and colour(1) == [0.42, 0.92, 0.5] and all(x[3] is False for x in totals()[1:]), (totals(), colour(1)))
lua.execute('BAGS = { [10] = 12, [11] = 1 }; fire("BAG_UPDATE_DELAYED"); runTimers()')
check('6o4 one thing short again: the heading\'s check goes, the ready recipe keeps its own',
      totals()[0][3] is False and colour(1) == [0.5, 0.5, 0.5] and rows()[0][3] is True and rows()[2][3] is False, (totals(), rows()))
lua.execute('BAGS = { [10] = 12, [11] = 2 }; fire("BAG_UPDATE_DELAYED"); runTimers()')
check('6o5 nothing to get is not "all in hand"', ev('PN.AllIn({})') is False and ev('PN.AllIn(nil)') is False)
# hidden: nothing drawn until it is seen
lua.execute('HOLD:Hide(); BAGS = { [10] = 0 }; fire("BAG_UPDATE_DELAYED"); runTimers()')
check('6p hidden: not drawn, owed', ev('PN.stale') is True and '12/12' in ev('V.rows[2].fs.text'), ev('V.rows[2].fs.text'))
lua.execute('HOLD:Show()')
r = rows()
check('6q seen again: drawn', ev('PN.stale') is False and '0/8' in r[1][0] and r[0][3] is False, r)
# a name the game has not fetched yet
lua.execute('NAMES[10] = nil; PN.Changed(); runTimers()')
r = rows()
check('6r a name not fetched yet: dots, and it is asked for again when it comes', '...' in r[1][0] and ev('PN.waiting') is True, r[1])
lua.execute('NAMES[10] = "Copper Ore"; fire("GET_ITEM_INFO_RECEIVED"); runTimers()')
check('6s it came: named', 'Copper Ore' in rows()[1][0] and ev('PN.waiting') is False, rows()[1])
# a fault in the drawing costs the list, not the game
lua.execute('KEEPFILL = V.fill; V.fill = function() error("boom") end; MinimalUIDB.pinfail = nil; PN.Fill()')
check('6t a fault while drawing is written down, not raised', 'boom' in (ev('MinimalUIDB.pinfail') or ''), ev('MinimalUIDB.pinfail'))
def all_steps(): return sum(1 for r in ev('V.rows').values() if r.step and r.step.shown)
# the list grown shorter (seen in game: pins made one after another)
lua.execute('V.fill = KEEPFILL; PN.Clear(); PN.Pin(501, 1); PN.Pin(502, 1); PN.Pin(503, 1); PN.Pin(504, 1); runTimers()')
check('6t0 four pins: four sets of chevrons', all_steps() == 4 and len(steps()) == 4, all_steps())
lua.execute('fire("UNIT_SPELLCAST_SUCCEEDED", "player", "c", 501); CLOCK = CLOCK + 3; fire("UNIT_SPELLCAST_SUCCEEDED", "player", "c", 502); CLOCK = CLOCK + 3; fire("UNIT_SPELLCAST_SUCCEEDED", "player", "c", 504); CLOCK = CLOCK + 3; runTimers()')
check('6t0b three of them made: one recipe left, and ONE set of chevrons anywhere in the list',
      book() == [(503, 1)] and all_steps() == 1 and steps() == [(503, 1)], (book(), all_steps()))
check('6t0c a line\'s chevrons are the line\'s own', ev('(function() for _, r in ipairs(V.rows) do if r.step and r.step.parent ~= r then return false end end return true end)()') is True)
lua.execute('PN.Clear(); runTimers()')
check('6t0d nothing pinned: no chevrons at all', all_steps() == 0, all_steps())
lua.execute('PN.Pin(502, 3); runTimers()')
check('6t2 one pin alone: no total (it would say the same twice)', totals() == [] and len(rows()) == 3, (totals(), rows()))
check('6t3 and no divider; a short list has no scroll bar', ev('V.rule.shown') is False and ev('V.bar.shown') is False)
lua.execute('PN.Pin(501, 1); runTimers()')
check('6t4 a second pin: the line that held the recipe is the total\'s heading now, and has no chevrons left on it',
      ev('V.rows[1].total') is True and ev('V.rows[1].step.shown') is False
      and all(not (r.step and r.step.shown) for r in ev('V.rows').values() if r.shown and not r.pinID) and len(steps()) == 2, steps())
lua.execute('PN.Clear(); runTimers()')
# the wheel
lua.execute('for i = 1, 30 do PN.Pin(500 + i, 1) end; runTimers(); HOLD.scripts.OnMouseWheel(HOLD, -1)')
room = 158 - 2 * ev('PN.BAR_IN')
th = ev('V.bar.thumbH')
check('6u0 a list longer than its room: the scroll bar, its thumb as much of the track as is in sight',
      ev('V.bar.shown') is True and abs(th - room * 158.0 / ev('V.total')) < 0.01 and ev('V.bar.thumb.h') == th and th >= ev('PN.BAR_MIN'), (th, room, ev('V.total')))
check('6u a long list moves with the wheel, and not past its end', 0 < ev('V.offset') <= ev('V.total') - 158, ev('V.offset'))
check('6u2 the thumb moved down with it', abs(-ev('V.bar.thumb.points[1][5]') - (room - th) * ev('V.offset') / (ev('V.total') - 158)) < 0.01, ev('V.bar.thumb.points[1][5]'))
lua.execute('for i = 1, 50 do HOLD.scripts.OnMouseWheel(HOLD, -1) end')
check('6v held at the end', ev('V.offset') == ev('V.total') - ev('HOLD:GetHeight()'), (ev('V.offset'), ev('V.total')))
check('6v2 the thumb at the track\'s foot', abs(-ev('V.bar.thumb.points[1][5]') - (room - th)) < 0.01, ev('V.bar.thumb.points[1][5]'))
lua.execute('for i = 1, 80 do HOLD.scripts.OnMouseWheel(HOLD, 1) end')
check('6w and at the top', ev('V.offset') == 0, ev('V.offset'))
lua.execute('V.ThumbTo(%r)' % (room / 2.0))
check('6w2 the thumb put at the track\'s middle: the list at its middle', abs(ev('V.offset') - (ev('V.total') - 158) / 2.0) < 0.01, ev('V.offset'))
lua.execute('V.ThumbTo(-50)'); top = ev('V.offset'); lua.execute('V.ThumbTo(9999)')
check('6w3 never past either end', top == 0 and ev('V.offset') == ev('V.total') - 158, (top, ev('V.offset')))
lua.execute('CURSOR_Y = 500 - %r; V.bar.scripts.OnMouseDown(V.bar)' % (th / 2.0 + (room - th) / 4.0))
dragging = ev('V.bar.scripts.OnUpdate') is not None
check('6w4 a press on the track brings the thumb there, and it follows the mouse while held',
      dragging and abs(ev('V.offset') - (ev('V.total') - 158) / 4.0) < 0.5, ev('V.offset'))
lua.execute('V.bar.scripts.OnMouseUp(V.bar)')
check('6w5 let go: it follows no more', ev('V.bar.scripts.OnUpdate') is None)
lua.execute('for i = 1, 80 do HOLD.scripts.OnMouseWheel(HOLD, 1) end')
lua.execute('PN.Clear(); runTimers()')

# ── 7. /men pins ─────────────────────────────────────────────────────────
lua.execute('SAID = {}; ns.commands.pins("")')
check('7a nothing pinned: says so', len(ev('SAID')) == 1 and 'no recipes pinned' in ev('SAID[1]'), ev('SAID[1]'))
lua.execute('BAGS = { [10] = 8 }; PN.Pin(501, 2); PN.Pin(502, 1); PN.Dirty(); SAID = {}; ns.commands.pins("")')
said = list(ev('SAID').values())
check('7b2 and the total after them', len(said) == 3 and said[2].endswith('total: 8/10 Copper Ore, 0/1 Rough Stone'), said)
lua.execute('PN.Unpin(502); PN.Dirty(); SAID = {}; ns.commands.pins(""); PN.Pin(502, 1)')
check('7b3 one pin: no total line', len(ev('SAID')) == 1, list(ev('SAID').values()))
check('7b a line a recipe, with what it has and needs', len(said) >= 2 and '8/8 Copper Ore' in said[0] and '(ready)' in said[0]
      and '0/2 Copper Ore' in said[1] and '0/1 Rough Stone' in said[1] and '(ready)' not in said[1], said)
lua.execute('SAID = {}; ns.commands.pins("clear")')
check('7c clear: unpinned', book() == [] and 'cleared' in ev('SAID[1]'), book())

# ── 8. The tab's switch, as it stands in Tracker.lua ─────────────────────
a = TRACKER.index('function TR:ApplyConsole(combatStarting)')
b = TRACKER.index('\nend\n', a) + 5
lua.globals().APPLY_SRC = ('local T, ns = ns.Theme, ns\nlocal function secretv(v) return issecretvalue(v) end\nTR = { db = {} }\n'
                           + TRACKER[a:b])
lua.execute(r"""
FIGHT = false
DamageMeter = CreateFrame("Frame")
assert(loadstring(APPLY_SRC, "Tracker.lua (ApplyConsole)"))()
local function tab() local b = CreateFrame("Button"); b.line = b:CreateTexture(); b.fs = b:CreateFontString(); return b end
FILLS = 0
PANEL = { holder = CreateFrame("Frame"), pinHolder = HOLD, total = 1, fill = function() FILLS = FILLS + 1 end,
          tabDamage = tab(), tabQuests = tab(), tabPins = tab(), tabAuto = tab() }
TR.panel = PANEL
function state(mode, fight)
  TR.db.wingTab = mode; FIGHT = fight or false
  TR:ApplyConsole()
  return (PANEL.holder.shown and "quests " or "") .. (PANEL.pinHolder and PANEL.pinHolder.shown and "pins " or "")
      .. "meter " .. tostring(DamageMeter.alpha) .. " lit "
      .. (PANEL.tabDamage.line.shown and "D" or "") .. (PANEL.tabQuests.line.shown and "Q" or "") .. (PANEL.tabPins.line.shown and "P" or "")
end
""")
st = lua.globals().state
check('8a Pins: the pins and nothing else, the meter unseen, its tab lit', st('pins') == 'pins meter 0 lit P', st('pins'))
check('8b in a fight too: a tab picked stays', st('pins', True) == 'pins meter 0 lit P', st('pins', True))
check('8c Objectives: the pins put away', st('quests') == 'quests meter 0 lit Q', st('quests'))
check('8d Damage', st('damage') == 'meter 1 lit D', st('damage'))
check('8e auto out of a fight, nothing pinned: objectives', st('auto') == 'quests meter 0 lit Q', st('auto'))
check('8f auto in a fight: the meter', st('auto', True) == 'meter 1 lit D', st('auto', True))
lua.execute('PN.Pin(501, 1); runTimers()')
check('8f2 auto out of a fight with something pinned: the pins', st('auto') == 'pins meter 0 lit P', st('auto'))
check('8f3 and in a fight still the meter', st('auto', True) == 'meter 1 lit D', st('auto', True))
check('8f4 the fight over: the pins again', st('auto') == 'pins meter 0 lit P', st('auto'))
check('8f5 Objectives picked by hand stays the objectives', st('quests') == 'quests meter 0 lit Q', st('quests'))
lua.execute('PN.Step(501, -1); runTimers()')
check('8f6 the last pin gone: auto is the objectives again', st('auto') == 'quests meter 0 lit Q' and ev('PN.Any()') is False, st('auto'))
# the wing listens: a pin made while "auto" shows switches at once
lua.execute('TR.db.wingTab = "auto"; FIGHT = false; PN.Listen(function() TR:ApplyConsole() end); PN.Pin(502, 1)')
check('8f7 a first pin while auto shows the objectives: the pins at once', ev('HOLD.shown') is True and ev('PANEL.holder.shown') is False)
lua.execute('PN.Clear()')
check('8f8 unpinned: the objectives at once', ev('HOLD.shown') is False and ev('PANEL.holder.shown') is True)
lua.execute('runTimers()')
lua.execute('PN.Pin(503, 1); HOLD:Hide(); runTimers(); PN.stale = true')
st('pins')
check('8g shown by the tab with a list owed: drawn', ev('PN.stale') is False and any('Linen Bandage' in (r[0] or '') for r in rows()), rows())
lua.execute('PANEL.pinHolder = nil; PANEL.tabPins.line:Hide()')
check('8h "pins" kept in the settings with no such list (the file not loaded): the objectives', st('pins') == 'quests meter 0 lit Q', st('pins'))
check('8i auto with a pin and no such list: the objectives', ev('PN.Any()') is True and st('auto') == 'quests meter 0 lit Q', st('auto'))
lua.execute('PN.Clear()')

# ── 9. Source ────────────────────────────────────────────────────────────
files = [l.strip() for l in TOC.splitlines()]
check('9a the file is in the toc, after what it reads from and before the settings',
      'Pins.lua' in files and files.index('Extras.lua') < files.index('Pins.lua') < files.index('Panel.lua')
      and files.index('Tracker.lua') < files.index('Pins.lua'), None)
check('9b the wing makes the tab and its list', 'tab("Pins", "pins")' in TRACKER and 'pcall(ns.Pins.Build, P, TAB_H)' in TRACKER)
check('9b2 and hears of every pin changed', 'ns.Pins.Listen(function() pcall(TR.ApplyConsole, TR) end)' in TRACKER)
check('9c the setting offers it', '{ key = "pins", label = "Pinned recipes" }' in PANEL)
check('9d the command has its help line', '"/men pins  ' in PANEL)
check('9e the recipe window has the pill, faced at every drawing and hidden with no recipe',
      'if win.pin then win.pin:Hide() end' in PROF
      and 'ns.Pins.Face(win.pin, e.id, linked, win.pinStep)' in PROF and 'pcall(ns.Pins.Stepper, f, 22, 12, 12)' in PROF
      and 'if win.pinStep then win.pinStep:Hide() end' in PROF)
t = EXTRAS.index('local ok1, e1 = pcall(ownedLines, tip, id)')
check('9f the tooltip\'s note is asked for with what you own, whatever the other switches say',
      'ns.Pins.TipLine' in EXTRAS[t:t + 200] and EXTRAS.count('ns.Pins.TipLine') == 1)

# ── 10. A recipe asked for: the professions window's side ───────────────
a = PROF.index('-- ── A recipe asked for from outside')
b = PROF.index('-- ── end of a recipe asked for', a)
lua.globals().WT_SRC = 'P = { db = { collapsed = { Bars = true, Stones = true } }, search = "ore", haveMats = true, skillUps = true, upFor = "alts" }\n' + PROF[a:b]
lua.execute('assert(loadstring(WT_SRC, "Professions.lua (a recipe asked for)"))(); WT = P.Wanted')
lua.execute(r"""
BASE = { { id = 1, cat = "Bars" }, { id = 2, cat = "Bars" }, { id = 3, cat = "Stones" } }
function list(...) local t = { { header = true, name = "Bars" } }; for _, id in ipairs({ ... }) do t[#t + 1] = { id = id } end return t end
LONG = { { header = true, id = 9 } }; for i = 1, 40 do LONG[#LONG + 1] = { id = 100 + i } end
""")
lua.execute('P.wanted, P.wantedAt = 3, CLOCK')
check('10a a wish stands for a while', ev('WT.Live(CLOCK + 29)') == 3 and ev('P.wanted') == 3)
check('10b in the list already: nothing is let go', ev('WT.Unhide(3, BASE, list(1, 3))') is False and ev('P.search') == 'ore' and ev('P.haveMats') is True)
check('10c a heading is never taken for the recipe', ev('WT.At(LONG, 9)') is None and ev('WT.At(LONG, 101)') == 2)
check('10d not of this profession (or its list not come): nothing is let go', ev('WT.Unhide(77, BASE, list(1))') is False and ev('P.search') == 'ore' and ev('P.db.collapsed.Stones') is True)
check('10e hidden by the search, the filters or its heading\'s fold: all of those let go, its heading alone unfolded',
      ev('WT.Unhide(3, BASE, list(1))') is True and ev('P.search') == '' and ev('P.haveMats') is False and ev('P.skillUps') is False
      and ev('P.upFor') is None and ev('P.db.collapsed.Stones') is None and ev('P.db.collapsed.Bars') is True and ev('WT.clearBox') is True)
check('10f another recipe picked: the wish stands', ev('WT.Done(LONG, LONG[5], 12)') is None and ev('P.wanted') == 3)
lua.execute('P.wanted = 130')
check('10g the wanted one picked: the list starts a few lines above it, and the wish is done', ev('WT.Done(LONG, LONG[31], 12)') == 31 - ev('WT.LEAD') and ev('P.wanted') is None)
lua.execute('P.wanted = 140')
check('10h near the end: never past the last page', ev('WT.Done(LONG, LONG[41], 12)') == 41 - 12, None)
lua.execute('P.wanted = 101')
check('10i at the top: from the top', ev('WT.Done(LONG, LONG[2], 12)') == 0)
lua.execute('P.wanted, P.wantedAt = 3, CLOCK')
check('10j a wish not met in its time is dropped', ev('WT.Live(CLOCK + 31)') is None and ev('P.wanted') is None)
check('10k no wish: nothing', ev('WT.Live()') is None and ev('WT.Done(LONG, LONG[2], 12)') is None)
r0 = PROF.index('local function refresh()')
r1 = PROF.index('\nend\n', r0)
body = PROF[r0:r1]
check('10l the list\'s drawing asks: what hides it let go, then picked, then brought into sight',
      body.index('WT.Unhide(want, base, data)') < body.index('P.selected = want') < body.index('current = nil') < body.index('WT.Done(data, current, ROWS)'))

print('%d checks, %d failed' % (checks, len(fails)))
sys.exit(1 if fails else 0)
