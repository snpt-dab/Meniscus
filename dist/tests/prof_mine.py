"""A recipe whose result is an upgrade for YOU is marked (Professions.lua `P.Mine`, Alts.lua `A.ForSelf`).

Asked 2026-12-07: "it doesn't seem obvious when a craftable equipment is an
upgrade for the crafting character. it's great for alts, but i'm not seeing
"upgrade for YOU" anywhere. am i missing something?" Nothing was missed: the
professions window marked a recipe for the OTHER characters only.

  1. Professions.lua WHOLE on the stand-in read out of bound_recipes.py:
     the row's badge and where it stands, the row's tooltip, the band on
     the card, the list of upgrades in the header, another crafter's list.
  2. Alts.lua WHOLE on the stand-in read out of roster_view.py: the real
     `A.ForSelf`, with the game's item calls and the two judges of
     Theme.lua stood in for (what is better, what can't be used).

    PYTHONPATH=<pylib> python dist/tests/prof_mine.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..')
def src(name):
    p = os.path.join(ADDON, name)
    if not os.path.exists(p): p = os.path.join(HERE, '..', '..', name)
    return io.open(p, encoding='utf-8').read()
PROF, ALTS = src('Professions.lua'), src('Alts.lua')
STAND = io.open(os.path.join(HERE, 'bound_recipes.py'), encoding='utf-8').read()
env = {}
exec(STAND[STAND.index("HEAD = r'''"):STAND.index('def world(')], env)

n, fails = [0], []
def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' ' + str(got)))

# ── 1. the window ───────────────────────────────────────────────────────────
# Robe of Binding: for you, and it binds. Plain Belt: for you and for an alt.
# Fine Gloves: for you alone, from level 17. Odd Charm: for an alt alone.
MORE = r'''
ITEMS[108] = { name = "Fine Gloves", bind = 2, lines = { "Binds when equipped", "Hands    Cloth", "9 Armor" } }
RECIPES[#RECIPES + 1] = { id = 9, name = "Fine Gloves", item = 108 }
MINE = { [101] = { slot = 5, link = "L101" }, [102] = { slot = 6, link = "L102" }, [108] = { slot = 10, link = "L108", soon = 17 } }
SELF_ASKED, OTHERS = 0, 1
ns.Alts.ForSelf = function(item) SELF_ASKED = SELF_ASKED + 1 return MINE[item] end
ns.Alts.SlotName = function(s) return "slot" .. tostring(s) end
ns.Alts.ClassHex = function(c) return "<" .. tostring(c) .. ">" end
ALTS[102] = { { who = "Alt", c = "MAGE", l = 20, slot = 6, link = "A102", worn = "AW6" } }
ALTS[103] = { { who = "Alt", c = "MAGE", l = 20, slot = 13, soon = 30 } }
ns.Alts.Listen = function(fn) LISTEN = fn end
ns.Alts.Others = function() return OTHERS end
WORN = { [5] = "W5", [6] = "W6" }
function GetInventoryItemLink(unit, slot) return unit == "player" and WORN[slot] or nil end
function ns.CompareWith(link, worn) return "cmp(" .. link .. "," .. tostring(worn) .. ")" end
-- the addon's dropdown, as far as this window uses it
function ns.Dropdown(parent, o)
  local d = widget(parent)
  d.opts = o
  function d:Refresh()
    local cur = o.get()
    self.face = nil
    for _, x in ipairs(o.options()) do if x.key == cur then self.face = x.face or x.label end end
  end
  d:Refresh()
  return d
end
'''
AFTER = r'''
UP = P.Mine
function shown()
  local t = {}
  for _, f in ipairs(FRAMES) do
    if f.lock and f.shown and f.entry and not f.entry.header then t[#t + 1] = f.entry.name end
  end
  table.sort(t)
  return table.concat(t, ", ")
end
function badge(name) local r = row(name) return r and r.mine.shown or false end
function badges()
  local t = {}
  for _, f in ipairs(FRAMES) do
    if f.lock and f.shown and f.entry and not f.entry.header and f.mine.shown then t[#t + 1] = f.entry.name end
  end
  table.sort(t)
  return table.concat(t, ", ")
end
-- where the badge stands: at the arrow's own place, or to its left
function stands(name)
  local r = row(name)
  local p = r.mine.pt
  if p[2] ~= r.alt or p[1] ~= "RIGHT" then return "elsewhere" end
  return p[3] == "RIGHT" and p[4] == 0 and "in the arrow's place" or (p[3] == "LEFT" and p[4] < 0 and "left of it" or "elsewhere")
end
function nameEnds(name)
  local r = row(name)
  local p = r.name.pt
  return p[1] == "RIGHT" and p[3] == "LEFT" and (p[2] == r.mine and "at the badge" or (p[2] == r.alt and "at the arrow" or "elsewhere")) or "elsewhere"
end
function heads()
  local c = 0
  for _, f in ipairs(FRAMES) do
    if f.lock and f.shown and f.entry and f.entry.header and f.mine.shown then c = c + 1 end
  end
  return c
end
function choices() local t = {} for i, o in ipairs(WIN.upFor.opts.options()) do t[i] = o.key end return table.concat(t, ",") end
function choose(k) WIN.upFor.opts.set(k) flush() end
'''
def world(pre=''):
    w = L.LuaRuntime(unpack_returned_tuples=True)
    w.execute(env['HEAD'])
    w.execute(MORE)
    w.execute(pre)
    w.execute('local f, err = loadstring(...) if not f then error(err) end f("Meniscus", ns)', PROF)
    w.execute(env['TAIL'])
    w.execute(AFTER)
    return w

ALL = 'Bolt of Cloth, Enchant Cloak, Figure Says, Fine Gloves, Late Hat, Odd Charm, Plain Belt, Quest Thing, Robe of Binding'
YOURS = 'Fine Gloves, Plain Belt, Robe of Binding'

# 1a. the rows
lua = world()
check('1a every recipe is listed', lua.eval('shown()') == ALL, lua.eval('shown()'))
check('1a the badge is on the three that are upgrades for you, and on no other', lua.eval('badges()') == YOURS, lua.eval('badges()'))
check('1a no heading wears one', lua.eval('heads()') == 0, lua.eval('heads()'))
check('1a it is the green of the bags\' badge with their dark arrow',
      lua.eval('row("Fine Gloves").mine.disc.g') > 0.85 and lua.eval('row("Fine Gloves").mine.disc.r') < 0.5
      and lua.eval('row("Fine Gloves").mine.arrow.tex').endswith('micro_up.tga') and lua.eval('row("Fine Gloves").mine.arrow.g') < 0.3)
check('1a alone it stands in the arrow\'s place', lua.eval('stands("Fine Gloves")') == "in the arrow's place", lua.eval('stands("Fine Gloves")'))
check('1a ... and the name ends where it always did', lua.eval('nameEnds("Fine Gloves")') == 'at the arrow', lua.eval('nameEnds("Fine Gloves")'))
check('1a beside the alts\' arrow it stands to the left, both showing',
      lua.eval('stands("Plain Belt")') == 'left of it' and lua.eval('arrow("Plain Belt")') is True, lua.eval('stands("Plain Belt")'))
check('1a ... and the name ends short of it', lua.eval('nameEnds("Plain Belt")') == 'at the badge', lua.eval('nameEnds("Plain Belt")'))
check('1a beside the padlock it stands to the left, both showing, no arrow',
      lua.eval('stands("Robe of Binding")') == 'left of it' and lua.eval('locked("Robe of Binding")') is True
      and lua.eval('arrow("Robe of Binding")') is False, lua.eval('stands("Robe of Binding")'))
check('1a ... and the name ends short of it', lua.eval('nameEnds("Robe of Binding")') == 'at the badge')
check('1a an alt\'s upgrade alone keeps its arrow and gets no badge',
      lua.eval('arrow("Odd Charm")') is True and lua.eval('badge("Odd Charm")') is False and lua.eval('nameEnds("Odd Charm")') == 'at the arrow')
check('1a what only binds keeps its padlock and gets no badge', lua.eval('locked("Figure Says")') is True and lua.eval('badge("Figure Says")') is False)
check('1a a recipe that makes no thing is not asked about',
      lua.eval('badge("Enchant Cloak")') is False and lua.eval('UP.Of({ id = 8, out = false })') is None)

# 1b. the row's tooltip
WHY = "It can't be traded, mailed or auctioned: you can't make it for anyone else."
tip = lua.eval('hover("Fine Gloves")')
check('1b yours alone: the title says from which level, then the slot and what changes against nothing worn',
      tip == 'An upgrade for you, from level 17 | slot10    cmp(L108,nil)', tip)
tip = lua.eval('hover("Plain Belt")')
check('1b yours and an alt\'s: yours first, against what is worn in that slot, then who else',
      tip == 'An upgrade for you | slot6    cmp(L102,W6) |   | Also an upgrade for | cards', tip)
tip = lua.eval('hover("Robe of Binding")')
check('1b yours and it binds: yours first, then that it binds',
      tip == 'An upgrade for you | slot5    cmp(L101,W5) |   | Binds to you when made | ' + WHY, tip)
check('1b an alt\'s alone: as before', lua.eval('hover("Odd Charm")') == 'An upgrade for | cards', lua.eval('hover("Odd Charm")'))
check('1b what only binds: as before', lua.eval('hover("Figure Says")') == 'Binds to you when made | ' + WHY, lua.eval('hover("Figure Says")'))
check('1b nothing to say: no tooltip', lua.eval('hover("Bolt of Cloth")') == '', lua.eval('hover("Bolt of Cloth")'))

# 1c. the card
lua.execute('pick("Fine Gloves")')
check('1c the card of a piece for you has the band', lua.eval('D.mine.shown') is True)
check('1c ... first under the name', lua.eval('y(D.mine)') == -78, lua.eval('y(D.mine)'))
check('1c ... saying whose and from when', lua.eval('D.mine.title.text') == 'An upgrade for you, from level 17', lua.eval('D.mine.title.text'))
check('1c ... and the slot with what changes', lua.eval('D.mine.why.text') == 'slot10    cmp(L108,nil)', lua.eval('D.mine.why.text'))
check('1c what follows moves down by the band', lua.eval('y(D.info)') == -78 - 46, lua.eval('y(D.info)'))
check('1c the band is green', lua.eval('D.mine.title.tg') > 0.85 and lua.eval('D.mine.icon.tex').endswith('micro_up.tga'))
lua.execute('pick("Robe of Binding")')
check('1c yours and it binds: both bands, yours on top',
      lua.eval('D.mine.shown') is True and lua.eval('D.bound.shown') is True and lua.eval('y(D.mine)') == -78 and lua.eval('y(D.bound)') == -124,
      (lua.eval('y(D.mine)'), lua.eval('y(D.bound)')))
check('1c ... and the rest under both', lua.eval('y(D.item)') == -78 - 92, lua.eval('y(D.item)'))
check('1c ... the title plain where the level is reached', lua.eval('D.mine.title.text') == 'An upgrade for you', lua.eval('D.mine.title.text'))
lua.execute('pick("Figure Says")')
check('1c what only binds: its band where it was, none of yours',
      lua.eval('D.mine.shown') is False and lua.eval('D.bound.shown') is True and lua.eval('y(D.bound)') == -78, lua.eval('y(D.bound)'))
lua.execute('pick("Plain Belt")')
# (0.1.881) the other characters have a band of their own, under yours
check('1c yours and an alt\'s: both bands, yours on top',
      lua.eval('D.mine.shown') is True and lua.eval('D.alts.shown') is True and lua.eval('y(D.mine)') == -78 and lua.eval('y(D.alts)') == -124,
      (lua.eval('y(D.mine)'), lua.eval('y(D.alts)')))
check('1c ... the grey line of names is gone, and the rest is under both', 'Upgrade for' not in (lua.eval('D.info.text') or '') and lua.eval('y(D.info)') == -124 - 46,
      (lua.eval('D.info.text'), lua.eval('y(D.info)')))
check('1c ... the alts\' band says whose', lua.eval('D.alts.rows[1].title.text') == 'An upgrade for <MAGE>Alt|r', lua.eval('D.alts.rows[1].title.text'))
check('1c ... and the slot with what changes against what THEY wear', lua.eval('D.alts.rows[1].why.text') == 'slot6    cmp(A102,AW6)', lua.eval('D.alts.rows[1].why.text'))
check('1c ... one row, the green band\'s height, no line for more',
      lua.eval('D.alts.h') == 38 and lua.eval('D.alts.rows[2].title.shown') is False and lua.eval('D.alts.more.shown') is False, lua.eval('D.alts.h'))
check('1c ... blue, with the arrow', lua.eval('D.alts.rows[1].title.tb') > 0.9 and lua.eval('D.alts.rows[1].title.tg') < 0.8 and lua.eval('D.alts.icon.tex').endswith('micro_up.tga'))
lua.execute('pick("Odd Charm")')
check('1c an alt\'s alone: its band first under the name, none of yours; the binding band under it, then the rest',
      lua.eval('D.mine.shown') is False and lua.eval('D.alts.shown') is True and lua.eval('y(D.alts)') == -78
      and lua.eval('D.bound.shown') is True and lua.eval('y(D.bound)') == -124 and lua.eval('y(D.info)') == -170,
      (lua.eval('y(D.alts)'), lua.eval('D.bound.shown'), lua.eval('y(D.bound)'), lua.eval('y(D.info)')))
check('1c ... a piece not for its level yet says from when', lua.eval('D.alts.rows[1].title.text') == 'An upgrade for <MAGE>Alt|r, from level 30', lua.eval('D.alts.rows[1].title.text'))
check('1c ... a piece with nothing to compare says the slot alone', lua.eval('D.alts.rows[1].why.text') == 'slot13', lua.eval('D.alts.rows[1].why.text'))
lua.execute('ALTS[102] = { ALTS[102][1], { who = "Bee", c = "ROGUE", l = 9, slot = 6, link = "B102" }, { who = "Cee", c = "DRUID", l = 8, slot = 6, link = "C102" } } pick("Fine Gloves") pick("Plain Belt")')
check('1c three other characters: three rows, the band as much taller',
      lua.eval('D.alts.h') == 8 + 3 * 30 and lua.eval('D.alts.rows[3].title.text') == 'An upgrade for <DRUID>Cee|r' and lua.eval('D.alts.more.shown') is False, lua.eval('D.alts.h'))
check('1c ... each row the slot and gain of its own character', lua.eval('D.alts.rows[2].why.text') == 'slot6    cmp(B102,nil)' and lua.eval('D.alts.rows[3].why.text') == 'slot6    cmp(C102,nil)',
      lua.eval('D.alts.rows[2].why.text'))
check('1c ... each row under the one before', lua.eval('y(D.alts.rows[2].title) - y(D.alts.rows[1].title)') == -30 and lua.eval('y(D.alts.rows[3].title) - y(D.alts.rows[2].title)') == -30)
check('1c ... and what follows moves down by the taller band', lua.eval('y(D.info)') == -124 - (8 + 90) - 8, lua.eval('y(D.info)'))
lua.execute('ALTS[102][4] = { who = "Dee", c = "PRIEST", l = 7, slot = 6, link = "D102" } ALTS[102][5] = { who = "Eff", c = "MAGE", l = 6, slot = 6, link = "E102" } pick("Fine Gloves") pick("Plain Belt")')
check('1c five: three rows and a line for the two more',
      lua.eval('D.alts.h') == 8 + 90 + 14 and lua.eval('D.alts.more.shown') is True and lua.eval('D.alts.more.text').startswith('and 2 more') and lua.eval('D.alts.rows[3].title.shown') is True,
      (lua.eval('D.alts.h'), lua.eval('D.alts.more.text')))
lua.execute('ALTS[102] = { ALTS[102][1] } pick("Fine Gloves")')
check('1c a piece for you alone: no band of theirs', lua.eval('D.alts.shown') is False and lua.eval('D.mine.shown') is True)
lua.execute('pick("Plain Belt")')
check('1c back to one: one row again, the others put away', lua.eval('D.alts.h') == 38 and lua.eval('D.alts.rows[2].title.shown') is False and lua.eval('D.alts.rows[2].why.shown') is False)
lua.execute('ALTS[102] = {} pick("Fine Gloves") pick("Plain Belt")')
check('1c an empty answer is no band', lua.eval('D.alts.shown') is False)
lua.execute('ALTS[102] = { { who = "Alt", c = "MAGE", l = 20, slot = 6, link = "A102", worn = "AW6" } }')
lua.execute('pick("Bolt of Cloth")')
check('1c no upgrade: no band, nothing moved', lua.eval('D.mine.shown') is False and lua.eval('y(D.info)') == -78, lua.eval('y(D.info)'))
lua.execute('pick("Plain Belt") P.search = "zzz" P:Refresh() flush()')
check('1c no recipe left to look at: the card is empty, the band with the rest',
      lua.eval('shown()') == '' and lua.eval('D.empty.shown') is True and lua.eval('D.mine.shown') is False and lua.eval('D.alts.shown') is False, lua.eval('D.mine.shown'))

# 1c2. the card scrolls (0.1.885). Reported with a picture: a band, eight lines
# of the made thing and five reagents ran out of the card's foot, over the
# buttons: "no scroll and bottoming out".
lua = world(r'''
local make = widget
function widget(parent)
  local w = make(parent)
  function w:EnableMouse(on) self.mouse = on and true or false end
  function w:EnableMouseWheel(on) self.wheel = on and true or false end
  function w:SetClipsChildren(on) self.clips = on and true or false end
  return w
end
CreateColor = function(r, g, b, a) return { r, g, b, a } end
REAGENTS = { [2] = 5, [3] = 12, [9] = 2 }
ITEMS[102].lines = { "Binds when equipped", "Waist    Cloth", "12 Armor", "+2 Stamina", "+2 Spirit", "Durability 20 / 20", "Requires Level 10", "Sell Price: 2 10" }
C_TradeSkillUI.GetRecipeSchematic = function(id)
  local t = {}
  for i = 1, REAGENTS[id] or 0 do t[i] = { required = true, quantityRequired = 2, reagents = { { itemID = 106 } } } end
  return { quantityMin = 1, quantityMax = 1, reagentSlotSchematics = t }
end
''')
lua.execute('''
DS = P.DetailScroll
CARD = D.card
function tiles() local n = 0 for _, t in ipairs(D.tiles) do if t.shown then n = n + 1 end end return n end
function bottom() local low for _, t in ipairs(D.tiles) do if t.shown then local b = t.top - 38 if not low or b < low then low = b end end end return low end
function wheel(d) CARD.scripts.OnMouseWheel(CARD, d) end
function mouse(i) return D.tiles[i].mouse end
''')
ev = lua.eval
check('1c2 what the fill places is a frame of its own inside a frame that cuts it, on the card',
      ev('D.parent == CARD.clip and CARD.clip.parent == CARD and CARD.clip.clips == true and CARD.wheel == true and WIN.detail == D'))
check('1c2 pure: what fits does not move, what runs over moves by what is over and a margin', ev('DS.Max(-(DS.HIGH - DS.PAD))') == 0 and ev('DS.Max(-DS.HIGH)') == 14
      and ev('DS.Max(-500)') == 500 + 14 - 386 and ev('DS.Max(0)') == 0 and ev('DS.Max(nil)') == 0, ev('DS.Max(-500)'))
check('1c2 pure: in sight by its middle', ev('DS.Seen(-16, 46, 0)') is True and ev('DS.Seen(-16, 46, 44)') is False and ev('DS.Seen(-380, 38, 0)') is False
      and ev('DS.Seen(-380, 38, 44)') is True and ev('DS.Seen(-362, 38, 0)') is False and ev('DS.Seen(-361, 38, 0)') is True)
check('1c2 pure: the thumb: none when nothing moves, inside the card at both ends, smaller the more there is',
      ev('DS.Thumb(0, 0)') is None and ev('select(2, DS.Thumb(0, 100))') == -5 and abs(ev('select(2, DS.Thumb(100, 100))') - ev('(DS.Thumb(0, 100))') + 386 - 5) < 1e-9
      and ev('(DS.Thumb(0, 100))') > ev('(DS.Thumb(0, 400))') and ev('(DS.Thumb(0, 100000))') == 24)
lua.execute('pick("Fine Gloves")')
check('1c2 a short card: nothing moves, no thumb, no fades, the content at the card\x27s top',
      ev('DS.max') == 0 and ev('DS.at') == 0 and ev('CARD.thumb.shown') is False and ev('CARD.fadeTop.shown') is False and ev('CARD.fadeBottom.shown') is False
      and ev('D.pt[2] == CARD and D.pt[1] == "TOPLEFT" and D.pt[5] == 0') and ev('tiles()') == 2 and ev('mouse(1)') is True and ev('D.box.mouse') is True, ev('DS.max'))
lua.execute('wheel(-1)')
check('1c2 ... the wheel does nothing there', ev('DS.at') == 0 and ev('D.pt[5]') == 0)
lua.execute('pick("Plain Belt")')
want = max(0, -int(ev('bottom()')) + 14 - 386)
check('1c2 the report: two bands and five reagents run over; it can be moved by exactly what is over', want > 0 and ev('DS.max') == want and ev('tiles()') == 5, (ev('bottom()'), ev('DS.max')))
check('1c2 ... starts at the top: a thumb at the top, a fade at the foot only', ev('DS.at') == 0 and ev('CARD.thumb.shown') is True and ev('CARD.thumb.pt[5]') == -5
      and ev('CARD.fadeBottom.shown') is True and ev('CARD.fadeTop.shown') is False)
check('1c2 ... the reagent out of sight under the foot takes no mouse (it lay over the buttons), those in sight do',
      ev('mouse(5)') is False and ev('mouse(1)') is True, [ev('mouse(%d)' % i) for i in range(1, 6)])
lua.execute('wheel(-1)')
step = min(44, want)
check('1c2 the wheel down moves it a row, and no further than the end', ev('DS.at') == step and ev('D.pt[5]') == step and ev('D.pt[2] == CARD'), ev('DS.at'))
lua.execute('for i = 1, 30 do wheel(-1) end')
check('1c2 ... at the end: the last reagent in sight and taking the mouse, a fade at the top only, the thumb at its foot',
      ev('DS.at') == want and ev('D.pt[5]') == want and ev('mouse(5)') is True and ev('CARD.fadeTop.shown') is True and ev('CARD.fadeBottom.shown') is False
      and abs(ev('CARD.thumb.pt[5]') - ev('CARD.thumb.h') + 386 - 5) < 1e-6, (ev('DS.at'), ev('CARD.thumb.pt[5]'), ev('CARD.thumb.h')))
check('1c2 ... its last edge a margin over the card\x27s foot', ev('bottom()') + ev('DS.at') == -(386 - 14), ev('bottom()') + ev('DS.at'))
lua.execute('P:QueueDetail() flush()')
check('1c2 the same recipe filled again (a bag changed) stays where it was', ev('DS.at') == want and ev('D.pt[5]') == want)
lua.execute('for i = 1, 30 do wheel(1) end')
check('1c2 the wheel up: back to the top, no further', ev('DS.at') == 0 and ev('D.pt[5]') == 0 and ev('CARD.fadeTop.shown') is False)
lua.execute('pick("Odd Charm")')
want3 = max(0, -int(ev('bottom()')) + 14 - 386)
check('1c2 twelve reagents: ten tiles, five rows, far over', ev('tiles()') == 10 and ev('DS.max') == want3 and want3 > 44, (ev('tiles()'), ev('DS.max')))
lua.execute('wheel(-1) wheel(-1)')
check('1c2 ... two rows down: the picture at the top is out of sight and takes no mouse', ev('DS.at') == min(88, want3) and ev('D.box.mouse') is False and ev('mouse(9)') is True, (ev('DS.at'), ev('D.box.mouse'), ev('mouse(9)')))
lua.execute('pick("Plain Belt")')
check('1c2 another recipe starts at the top', ev('DS.at') == 0 and ev('D.pt[5]') == 0 and ev('D.box.mouse') is True)
lua.execute('wheel(-1) pick("Fine Gloves")')
check('1c2 ... and a short one after a long one is at the top with nothing to move', ev('DS.at') == 0 and ev('DS.max') == 0 and ev('CARD.thumb.shown') is False and ev('CARD.fadeBottom.shown') is False)
lua.execute('pick("Plain Belt") wheel(-1) P.search = "zzz" P:Refresh() flush()')
check('1c2 the empty card: at the top, nothing to move', ev('D.empty.shown') is True and ev('DS.at') == 0 and ev('DS.max') == 0 and ev('D.pt[5]') == 0 and ev('CARD.thumb.shown') is False)
lua2 = world('REAGENTS = nil CreateColor = nil')
check('1c2 a game without colour objects: no fades, the rest works', lua2.eval('D.card.fadeTop == nil and D.card.fadeBottom == nil and P.DetailScroll.max == 0 and D.card.thumb ~= nil') is True)

# 1d. the list of upgrades in the header
lua = world()
check('1d the list is there, where the pill stood: left of Have materials', lua.eval('WIN.upFor ~= nil and WIN.upFor.pt[2] == WIN.haveMats and WIN.upFor.pt[1] == "RIGHT" and WIN.upFor.pt[3] == "LEFT"') is True)
check('1d the search box makes way for it', lua.eval('WIN.search.pt[2] == WIN.upFor') is True)
check('1d the old pill is gone', lua.eval('WIN.forAlts == nil') is True)
check('1d with another character on file: four choices', lua.eval('choices()') == 'all,me,alts,any', lua.eval('choices()'))
check('1d it opens on every recipe, and says "Upgrades"', lua.eval('UP.Show()') == 'all' and lua.eval('WIN.upFor.face') == 'Upgrades', lua.eval('WIN.upFor.face'))
check('1d the same table is handed back each time', lua.eval('WIN.upFor.opts.options() == WIN.upFor.opts.options()') is True)
lua.execute('choose("me")')
check('1d "for me": only yours', lua.eval('shown()') == YOURS, lua.eval('shown()'))
check('1d ... and the button says so', lua.eval('WIN.upFor.face') == 'For me', lua.eval('WIN.upFor.face'))
check('1d ... every row showing wears the badge', lua.eval('badges()') == YOURS, lua.eval('badges()'))
lua.execute('choose("alts")')
check('1d "for alts": only theirs', lua.eval('shown()') == 'Odd Charm, Plain Belt', lua.eval('shown()'))
lua.execute('choose("any")')
check('1d "for anyone": yours and theirs, each once', lua.eval('shown()') == 'Fine Gloves, Odd Charm, Plain Belt, Robe of Binding', lua.eval('shown()'))
lua.execute('choose("all")')
check('1d "all recipes": everything again', lua.eval('shown()') == ALL and lua.eval('P.upFor') is None, lua.eval('shown()'))
lua.execute('choose("me")')
check('1d the choice is the session\'s: nothing of it in the saved settings',
      lua.eval('P.db.upFor') is None and lua.eval('P.db.forAlts') is None and lua.eval('P.upFor') == 'me')
lua.execute('press(WIN.haveMats)')
check('1d it works with the other filters, not in their place', lua.eval('shown()') == YOURS and lua.eval('P.haveMats') is True, lua.eval('shown()'))
lua.execute('CAN = 0 press(WIN.haveMats) press(WIN.haveMats)')
check('1d ... nothing to make them from: none shown', lua.eval('shown()') == '', lua.eval('shown()'))
# nobody else on file
lua = world('OTHERS = 0')
check('1d alone on file: two choices', lua.eval('choices()') == 'all,me', lua.eval('choices()'))
lua.execute('choose("me") P:Refresh() flush()')
check('1d ... and "for me" works all the same, and stays', lua.eval('shown()') == YOURS and lua.eval('P.upFor') == 'me', lua.eval('shown()'))
lua = world()
lua.execute('choose("alts") OTHERS = 0 P:Refresh() flush() P:Refresh() flush()')
check('1d the others gone from the file: a choice about them is let go', lua.eval('P.upFor') is None and lua.eval('shown()') == ALL, lua.eval('shown()'))
check('1d ... and no longer offered', lua.eval('choices()') == 'all,me', lua.eval('choices()'))
# a game where the list can't be made
lua = world('ns.Dropdown = nil')
check('1d no list to be had: the window is there all the same', lua.eval('WIN ~= nil and shown()') == ALL)
check('1d ... the search box beside Have materials', lua.eval('WIN.search.pt[2] == WIN.haveMats') is True)
check('1d ... the badges still shown', lua.eval('badges()') == YOURS, lua.eval('badges()'))
check('1d ... and it is on record', lua.eval('type(MinimalUIDB.profup)') == 'string')
lua = world()
check('1d made without a fault: nothing on record', lua.eval('MinimalUIDB.profup') is None, lua.eval('MinimalUIDB.profup'))

# 1e. another crafter's list, an answer that comes late, and the feature off
lua = world('LINKED = true')
check('1e another\'s list: what binds to its maker is no upgrade for you', lua.eval('badge("Robe of Binding")') is False and lua.eval('locked("Robe of Binding")') is True)
check('1e ... what can be handed over still is', lua.eval('badges()') == 'Fine Gloves, Plain Belt', lua.eval('badges()'))
lua.execute('pick("Robe of Binding")')
check('1e ... no band of yours on its card', lua.eval('D.mine.shown') is False and lua.eval('D.bound.shown') is True)
check('1e ... nor in its tooltip', lua.eval('hover("Robe of Binding")').startswith('Binds to its maker'), lua.eval('hover("Robe of Binding")'))
lua.execute('choose("me")')
check('1e ... nor under "for me"', lua.eval('shown()') == 'Fine Gloves, Plain Belt', lua.eval('shown()'))
lua = world('MINE[108] = nil')
check('1e not known yet: no badge', lua.eval('badge("Fine Gloves")') is False)
lua.execute('MINE[108] = { slot = 10, link = "L108" } LISTEN() NOW = NOW + 5 flush()')
check('1e the answer comes: the badge with it', lua.eval('badge("Fine Gloves")') is True)
lua = world('ns.Alts.on = false')
check('1e crafted upgrades switched off: no badge, no asking', lua.eval('badges()') == '' and lua.eval('SELF_ASKED') == 0, lua.eval('badges()'))
lua = world('ns.Alts.ForSelf = nil')
check('1e an older Alts.lua: no badge, no fault, the arrows as before',
      lua.eval('badges()') == '' and lua.eval('arrow("Odd Charm")') is True and lua.eval('locked("Robe of Binding")') is True)
lua = world('ns.CompareWith = nil')
check('1e no comparison to be had: the slot alone', lua.eval('hover("Fine Gloves")') == 'An upgrade for you, from level 17 | slot10', lua.eval('hover("Fine Gloves")'))
lua = world('GetInventoryItemLink = function() error("no") end')
check('1e what is worn can\'t be read: compared against nothing, no fault',
      lua.eval('hover("Plain Belt")').startswith('An upgrade for you | slot6    cmp(L102,nil)'), lua.eval('hover("Plain Belt")'))

# 1f. rows used again, and a padlock that comes after the badge
TWO = '''
local info = C_TradeSkillUI.GetRecipeInfo
C_TradeSkillUI.GetRecipeInfo = function(id) local r = info(id) r.categoryID = id == 1 and 1 or 2 return r end
C_TradeSkillUI.GetCategoryInfo = function(id) return { name = "Sort " .. tostring(id) } end
function fold()
  for _, f in ipairs(FRAMES) do
    if f.lock and f.shown and f.entry and f.entry.header then f.scripts.OnClick(f) flush() return f.entry.name end
  end
end
'''
lua = world(TWO)
check('1f two headings: the robe under the first, wearing its badge', lua.eval('badge("Robe of Binding")') is True and lua.eval('heads()') == 0)
lua.execute('fold()')
check('1f the first folded: the row that held the robe is now a heading, and wears nothing',
      lua.eval('row("Robe of Binding")') is None and lua.eval('heads()') == 0 and lua.eval('badges()') == 'Fine Gloves, Plain Belt', (lua.eval('heads()'), lua.eval('badges()')))
# Odd Charm: the game's figure says it does not bind, its tooltip says it does (learned when its card is read)
lua = world('ALTS[103] = nil MINE[103] = { slot = 13, link = "L103" }')
check('1f before its card is read: the badge alone, where the arrow would be',
      lua.eval('stands("Odd Charm")') == "in the arrow's place" and lua.eval('locked("Odd Charm")') is False, lua.eval('stands("Odd Charm")'))
lua.execute('pick("Odd Charm")')
check('1f its card read, the padlock comes: the badge makes way to its left',
      lua.eval('locked("Odd Charm")') is True and lua.eval('badge("Odd Charm")') is True and lua.eval('stands("Odd Charm")') == 'left of it'
      and lua.eval('nameEnds("Odd Charm")') == 'at the badge', (lua.eval('stands("Odd Charm")'), lua.eval('nameEnds("Odd Charm")')))

# ── 2. A.ForSelf, the real one ──────────────────────────────────────────────
RV = io.open(os.path.join(HERE, 'roster_view.py'), encoding='utf-8').read()
env2 = {}
exec(RV[RV.index('WORLD = r"""'):RV.index('lua = L.LuaRuntime')], env2)
GAME = r'''
function issecretvalue(v) return v == HIDDEN end
function wipe(t) for k in pairs(t) do t[k] = nil end return t end
HANDLER, EVENTS = nil, {}
function CreateFrame()
  local f = {}
  function f:RegisterEvent(e) EVENTS[e] = true end
  function f:SetScript(what, fn) if what == "OnEvent" then HANDLER = fn end end
  return f
end
ns.commands = {}
function ns:NewModule() return {} end
function ns:RealmName() return "Realm" end
C_SkillInfo.GetSkillLineInfo = function() return nil end
function send(e) assert(EVENTS[e], e .. " is not listened for") HANDLER(nil, e) end
function runDelay(d)
  local t = TIMERS
  TIMERS = {}
  local keep = {}
  for _, x in ipairs(t) do if x[1] == d then x[2]() else keep[#keep + 1] = x end end
  for _, x in ipairs(TIMERS) do keep[#keep + 1] = x end
  TIMERS = keep
end
-- The things: loc = where it goes, min = the level it needs, bind as the game numbers it.
THINGS = {
  [201] = { name = "Better Vest", loc = "INVTYPE_CHEST", min = 10, bind = 2 },
  [202] = { name = "Worse Vest", loc = "INVTYPE_CHEST", min = 10, bind = 2 },
  [203] = { name = "Soon Hat", loc = "INVTYPE_HEAD", min = 18, bind = 2 },
  [204] = { name = "Far Hat", loc = "INVTYPE_HEAD", min = 25, bind = 2 },
  [205] = { name = "Plate Hat", loc = "INVTYPE_HEAD", min = 10, bind = 2 },
  [206] = { name = "Late Belt", loc = "INVTYPE_WAIST", min = 10, bind = 2, late = true },
  [207] = { name = "Bolt", loc = "", min = 0, bind = 0 },
  [208] = { name = "Bound Robe", loc = "INVTYPE_CHEST", min = 10, bind = 1 },
  [209] = { name = "Unjudged Boots", loc = "INVTYPE_FEET", min = 10, bind = 2 },
  [210] = { name = "Edge Hat", loc = "INVTYPE_HEAD", min = 19, bind = 2 },
  [211] = { name = "Past Hat", loc = "INVTYPE_HEAD", min = 20, bind = 2 },
}
SLOT = { INVTYPE_CHEST = 5, INVTYPE_HEAD = 1, INVTYPE_WAIST = 6, INVTYPE_FEET = 8 }
JUDGE = { [201] = 12, [202] = false, [203] = 4, [204] = 9, [205] = 7, [206] = 3, [208] = 5, [210] = 2, [211] = 2 } -- the gain, false, or nothing yet
CANT = { [205] = "Plate" }
LOADED, ASKED, JUDGED, INSTANT = {}, {}, 0, 0
local function link(id) return "|Hitem:" .. id .. "|h[" .. THINGS[id].name .. "]|h" end
C_Item = {
  GetItemInfoInstant = function(id) INSTANT = INSTANT + 1 local t = THINGS[id] if not t then return nil end return id, "Armor", "Cloth", t.loc, 1, 4, 1 end,
  GetItemInfo = function(id)
    local t = THINGS[id]
    if not t or (t.late and not LOADED[id]) then return nil end
    return t.name, link(id), 2, 20, t.min, "Armor", "Cloth", 1, t.loc, 1, 100, 4, 1, t.bind
  end,
  RequestLoadItemDataByID = function(id) ASKED[id] = (ASKED[id] or 0) + 1 end,
}
ITEM_MIN_LEVEL = "Requires Level %d"
ns.EquipSlots = { INVTYPE_CHEST = { 5 }, INVTYPE_HEAD = { 1 }, INVTYPE_WAIST = { 6 }, INVTYPE_FEET = { 8 } }
function ns.JudgeUpgrade(l, who)
  JUDGED = JUDGED + 1
  assert(who == nil, "judged against another character")
  local id = tonumber(l:match("item:(%d+)"))
  local g = JUDGE[id]
  if g == nil then return nil end
  if not g then return false end
  return true, SLOT[THINGS[id].loc], g
end
function ns.ItemUnusable(l)
  local id = tonumber(l:match("item:(%d+)"))
  if CANT[id] then return CANT[id] end
  if THINGS[id].min > W.level then return "Requires Level " .. THINGS[id].min end
end
HEARD = 0
'''
def game(pre=''):
    w = L.LuaRuntime(unpack_returned_tuples=True)
    w.execute(env2['WORLD'])
    w.execute(GAME)
    w.execute(pre)
    w.globals().SRC = ALTS
    w.execute('assert(loadstring(SRC, "Alts.lua"))("Meniscus", ns) A = ns.Alts A:OnInit({}) A.Listen(function() HEARD = HEARD + 1 end)')
    w.execute('function me(id) local m = A.ForSelf(id) if not m then return nil end return m.slot .. "/" .. m.gain .. "/" .. tostring(m.soon) .. "/" .. tostring(m.link ~= nil) end')
    return w

lua = game()
check('2 the call is there', lua.eval('type(A.ForSelf)') == 'function')
check('2 better than what is worn, usable now: yes, with its slot and gain', lua.eval('me(201)') == '5/12/nil/true', lua.eval('me(201)'))
check('2 no better: no', lua.eval('me(202)') is None)
check('2 ... said as nothing, the way the answer for alts is, asked once or twice', lua.eval('A.ForSelf(202) == nil and A.ForSelf(202) == nil') is True)
check('2 usable in two levels: yes, from that level', lua.eval('me(203)') == '1/4/18/true', lua.eval('me(203)'))
check('2 usable in exactly three: still yes', lua.eval('me(210)') == '1/2/19/true', lua.eval('me(210)'))
check('2 four levels away: not yet', lua.eval('me(211)') is None, lua.eval('me(211)'))
check('2 nine levels away: not yet', lua.eval('me(204)') is None, lua.eval('me(204)'))
check('2 better but not for your class: no', lua.eval('me(205)') is None)
check('2 what binds to its maker is yours to make: yes', lua.eval('me(208)') == '5/5/nil/true', lua.eval('me(208)'))
j = lua.eval('JUDGED')
check('2 not gear: no, and nothing is judged', lua.eval('me(207)') is None and lua.eval('JUDGED') == j)
check('2 not a thing at all, not a number: no', lua.eval('me(999)') is None and lua.eval('A.ForSelf("201")') is None and lua.eval('A.ForSelf(nil)') is None)
# an answer is kept until gear or level changes
j = lua.eval('JUDGED')
lua.execute('me(201) me(201) me(202) me(202)')
check('2 a settled answer is not worked out again', lua.eval('JUDGED') == j, lua.eval('JUDGED') - j)
lua.execute('JUDGE[202] = 6 JUDGE[201] = false')
check('2 ... so it holds while nothing changed', lua.eval('me(202)') is None and lua.eval('me(201)') == '5/12/nil/true')
lua.execute('send("PLAYER_EQUIPMENT_CHANGED") runDelay(1)')
check('2 gear changed: judged afresh', lua.eval('me(202)') == '5/6/nil/true' and lua.eval('me(201)') is None, (lua.eval('me(202)'), lua.eval('me(201)')))
lua.execute('W.level = 22 send("PLAYER_LEVEL_UP") runDelay(1)')
check('2 a level gained: what was too far is now near', lua.eval('me(204)') == '1/9/25/true', lua.eval('me(204)'))
check('2 ... and what was near is plainly usable', lua.eval('me(203)') == '1/4/nil/true', lua.eval('me(203)'))
# answers that have not come
lua = game()
check('2 the game has not fetched the thing: no answer yet, and it is asked for', lua.eval('me(206)') is None and lua.eval('ASKED[206]') == 1, lua.eval('ASKED[206]'))
lua.execute('me(206) me(206)')
check('2 ... asked for once', lua.eval('ASKED[206]') == 1, lua.eval('ASKED[206]'))
lua.execute('LOADED[206] = true send("GET_ITEM_INFO_RECEIVED") runDelay(0.4)')
check('2 ... the window is told when it comes', lua.eval('HEARD') >= 1, lua.eval('HEARD'))
check('2 ... and the answer is then given: it was not kept as a no', lua.eval('me(206)') == '6/3/nil/true', lua.eval('me(206)'))
check('2 its figures have not come: no answer yet', lua.eval('me(209)') is None)
lua.execute('JUDGE[209] = 2')
check('2 ... and not kept as a no', lua.eval('me(209)') == '8/2/nil/true', lua.eval('me(209)'))
lua = game()
lua.execute('A.on = false')
check('2 crafted upgrades switched off: no, and nothing is asked of the game', lua.eval('me(201)') is None and lua.eval('INSTANT') == 0 and lua.eval('JUDGED') == 0)
lua = game('ns.JudgeUpgrade = function() error("broken") end')
check('2 a judge that faults: no, and no fault of ours', lua.eval('me(201)') is None)
lua = game()
check('2 a no is nothing at the first asking too, not a false', lua.eval('A.ForSelf(202) == nil') is True)
check('2 the alts\' answer is untouched by any of it: a piece that binds is still nobody else\'s', lua.eval('A.ForAlts(208)') is None)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
