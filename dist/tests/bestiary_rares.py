"""The bestiary's star for rares and its filter by rank (Bestiary.lua, `B.RankMark`, `B.Passes`, `B.SetShow`).

Asked for 2026-12-05: "add a star for rares in the list and a rares filter".

Bestiary.lua is loaded whole against the stand-in of bestiary_meter.py (its
set-up block is read out of that file, so there is one stand-in to keep),
over a small made-up book: a plain creature, a rare, an elite, a rare elite,
a boss by the game's rank, a boss by a fight begun, a rare that shares a
boss's name, and two creatures of one name of which one is rare.

    PYTHONPATH=<folder with lupa> python dist/tests/bestiary_rares.py [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L
ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..')
REAL = os.path.join(HERE, '..', '..')
MOCK = io.open(os.path.join(REAL, 'dist', 'tests', 'mock.lua'), encoding='utf-8').read()
METER = io.open(os.path.join(REAL, 'dist', 'tests', 'bestiary_meter.py'), encoding='utf-8').read()
i = METER.index("rt.execute(r'''") + len("rt.execute(r'''")
SETUP = METER[i:METER.index("''')\nload = rt.eval")]
SRC = io.open(os.path.join(ADDON, 'Bestiary.lua'), encoding='utf-8').read()

rt = L.LuaRuntime(unpack_returned_tuples=True)
rt.execute(MOCK)
rt.execute(SETUP)
rt.execute(r'''
local A, Bz = { ["Zone A"] = true }, { ["Zone B"] = true }
MinimalUIDB = { bestiaryRev = 10, bossNames = { ["Lady Bone"] = true, ["Lord Fake"] = true }, bestiary = {
    [1] = { n = "Wolf", z = A, lo = 5, hi = 6 },
    [2] = { n = "Old Greypaw", cl = "rare", z = A, lo = 9, hi = 9 },
    [3] = { n = "Captain", cl = "elite", z = A, lo = 12, hi = 12 },
    [4] = { n = "Dread Thing", cl = "rareelite", z = Bz, lo = 20, hi = 20 },
    [5] = { n = "Lord Rot", cl = "worldboss", z = Bz, lo = 22, hi = 22 },
    [6] = { n = "Lady Bone", z = Bz, lo = 22, hi = 22 },
    [7] = { n = "Lord Fake", cl = "rare", z = Bz, lo = 21, hi = 21 },
    [8] = { n = "Brigand", z = A, lo = 7, hi = 8 },
    [9] = { n = "Brigand", cl = "rare", z = A, lo = 10, hi = 10 },
} }
''')
load = rt.eval('function(src, name) local f, e = loadstring(src, name); if not f then error(e) end; return f end')
rt.globals()['__chunk'] = load(SRC, 'Bestiary.lua')
rt.execute('__chunk("Meniscus", ns)')
rt.execute('B = ns.modules.Bestiary; B:OnInit({ enabled = true, collapsed = { ["Zone A"] = false, ["Zone B"] = false } })')
rt.execute(r'''
function rows()        -- the list's creature rows as "name[*][!]", * a star, ! a skull
  local d, total, kills, found = B.ListData()
  local out, heads = {}, {}
  for _, row in ipairs(d) do
    if row.kind == "header" then
      heads[#heads + 1] = (row.text:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("%s+", " "))
    else
      local l = row.label
      local name = l:match("^(.-)%s%s") or l
      out[#out + 1] = name .. (l:find("micro_star", 1, true) and "*" or "") .. (l:find("micro_skull", 1, true) and "!" or "")
    end
  end
  table.sort(out)
  return table.concat(out, ","), table.concat(heads, ","), found, total
end
function traits(id)
  local out = {}
  for _, t in ipairs(B.Traits(id)) do out[#out + 1] = t.title .. "=" .. (t.tex:match("micro_([%w_]+)%.tga") or "?") end
  return table.concat(out, ",")
end
function label(name)
  for _, row in ipairs((B.ListData())) do if row.kind ~= "header" and row.label:find(name, 1, true) == 1 then return row.label end end
end
''')

n, fails = [0], []
def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' | got ' + repr(got)))
ev = rt.eval
has = lambda name: hasattr(rt.eval('B'), name) and rt.eval('B.%s ~= nil' % name)

# ── 1. The mark ────────────────────────────────────────────────────────────
if not ev('B.RankMark ~= nil'):
    check('1 there is a mark for a rank', False)
    rt.execute('B.RankMark = function(r) return B.BossMark(r) end')
mark = lambda cl, name='X': ev('B.RankMark({ n = "%s", cl = %s })' % (name, ('"%s"' % cl) if cl else 'nil'))
check('1a a rare carries the star', 'micro_star.tga' in mark('rare'), mark('rare'))
check('1b in the pale blue of a rare\'s name', ':158:199:245|t' in mark('rare'), mark('rare'))
check('1c and no skull', 'skull' not in mark('rare'))
check('1d a rare elite carries the star too', 'micro_star.tga' in mark('rareelite'))
check('1e an elite carries nothing', mark('elite') == '', mark('elite'))
check('1f a plain creature carries nothing', mark(None) == '', mark(None))
check('1g a boss carries the skull, not the star', 'micro_skull' in mark('worldboss') and 'star' not in mark('worldboss'))
check('1h a boss by a fight begun carries the skull', 'micro_skull' in mark(None, 'Lady Bone'))
check('1i a rare of a boss\'s name is a rare: the star', 'micro_star' in mark('rare', 'Lord Fake') and 'skull' not in mark('rare', 'Lord Fake'))
check('1j the star is a picture in the addon', os.path.exists(os.path.join(REAL, 'Media', 'micro_star.tga')))
check('1k the boss\'s own mark is as it was', ev('B.BossMark({ n = "X", cl = "worldboss" })') != '' and ev('B.BossMark({ n = "X", cl = "rare" })') == '')

# ── 2. In the list ─────────────────────────────────────────────────────────
r = ev('rows()')
check('2a every creature is listed, rares starred, bosses with their skull',
      r[0] == 'Brigand*,Captain,Dread Thing*,Lady Bone!,Lord Fake*,Lord Rot!,Old Greypaw*,Wolf', r[0])
check('2b with no filter the list says nothing of matches', r[2] is None, r[2])
lab = ev('label("Old Greypaw")') or ''
check('2c the star comes after the name', lab.startswith('Old Greypaw  |T') and 'micro_star' in lab, lab)
lab = ev('label("Brigand")') or ''
check('2d a name with several forms keeps its count beside the mark', 'forms' in lab, lab)

# ── 3. On the page ─────────────────────────────────────────────────────────
check('3a a rare: the star, called Rare', ev('traits(2)') == 'Rare=star', ev('traits(2)'))
check('3b a rare elite: the star and the elite\'s mark', ev('traits(4)') == 'Rare=star,Elite=achievement', ev('traits(4)'))
check('3c an elite: its mark alone', ev('traits(3)') == 'Elite=achievement', ev('traits(3)'))
check('3d a boss: the skull', ev('traits(5)') == 'Boss=skull', ev('traits(5)'))
check('3e a plain creature: none of them', ev('traits(1)') == '', ev('traits(1)'))

# ── 4. The filter ──────────────────────────────────────────────────────────
if not ev('B.SetShow ~= nil'):
    check('4 there is a filter', False)
    print('%d checks, %d failed' % (n[0], len(fails)))
    sys.exit(1)
check('4a the rank choices, each with its words (a fifth, "Non-hostile", since 0.1.875)', ev('#B.SHOWS') == 5 and ev('B.SHOWS[1].key') == 'all' and ev('B.SHOWS[2].label') == 'Rares')
check('4b it starts on everything', ev('B.Show()') == 'all')
rt.execute('B.SetShow("rare")')
r = ev('rows()')
check('4c Rares: the rares and rare elites, nothing else', r[0] == 'Brigand*,Dread Thing*,Lord Fake*,Old Greypaw*', r[0])
check('4d and how many of how many', r[2] == 4 and r[3] == 9, (r[2], r[3]))
check('4e a name with two forms shows the rare one alone', 'forms' not in (ev('label("Brigand")') or ''), ev('label("Brigand")'))
check('4f each heading counts what is shown under it', r[1] == 'Zone A 2,Zone B 2', r[1])
rt.execute('B.db.collapsed["Zone B"] = true')
r = ev('rows()')
check('4g a zone folded shut is opened by the filter', 'Dread Thing*' in r[0], r[0])
rt.execute('B.SetShow("elite")')
r = ev('rows()')
check('4h Elites: elites and rare elites', r[0] == 'Captain,Dread Thing*', r[0])
check('4i a zone with none of them has no heading', r[1] == 'Zone A 1,Zone B 1', r[1])
rt.execute('B.SetShow("boss")')
r = ev('rows()')
check('4j Bosses: by the game\'s rank or a fight begun, not a rare of a boss\'s name', r[0] == 'Lady Bone!,Lord Rot!', r[0])
check('4k only their zone is headed', r[1] == 'Zone B 2', r[1])
rt.execute('B.SetShow("all")')
r = ev('rows()')
check('4l back to everything: the folded zone is folded again', r[0] == 'Brigand*,Captain,Old Greypaw*,Wolf' and r[2] is None, r[0])
rt.execute('B.SetShow("dragons")')
check('4m a choice that is none is everything', ev('B.Show()') == 'all')
rt.execute('B.SetShow("rare"); MinimalUIDB.bestiary[2].cl = nil')
check('4n nothing kept from an earlier look: a rare no longer rare is gone', 'Old Greypaw' not in ev('rows()')[0], ev('rows()')[0])
rt.execute('MinimalUIDB.bestiary[2].cl = "rare"; B.SetShow("all")')
check('4o Passes, asked by name', ev('B.Passes({ n = "X", cl = "rareelite" }, "rare")') and ev('B.Passes({ n = "X", cl = "rareelite" }, "elite")')
      and not ev('B.Passes({ n = "X", cl = "elite" }, "rare")') and not ev('B.Passes({ n = "X" }, "boss")') and ev('B.Passes({ n = "X" }, "all")'))

# ── 5. The window and the words about it ───────────────────────────────────
check('5a the window has the dropdown, lifted over the band, built under a guard',
      'ns.Dropdown(win, { options = function() return B.SHOWS end, get = B.Show, set = B.SetShow' in SRC
      and 'win.shell:Lift(dd)' in SRC and 'local okS, errS = pcall(function()' in SRC)
check('5b beside the search box', 'dd:SetPoint("RIGHT", box, "LEFT", -8, 0)' in SRC)
check('5c the line under the title says "shown" for a filter and "match" for a search',
      'query ~= "" and "%d of %d kinds of creature match" or "%d of %d kinds of creature shown"' in SRC)
GUIDE = io.open(os.path.join(REAL, 'Guide.lua'), encoding='utf-8').read()
check('5d the guide speaks of the star and the filter', 'A star marks a rare' in GUIDE and 'rares' in GUIDE.lower())

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
