"""A character's skills kept for the Roster tab, tried outside the game.

Asked (0.1.808): "is there a way to include Skills in the roster for
alts?" Alts.lua reads the game's skill list as a character plays
(A.ReadSkills) and the Roster tab lists it by heading (A.SkillGroups). The
two are run here against a stand-in for C_SkillInfo shaped as this client's
answers were measured (a table per line: name, isHeader, rank, maxRank,
modifier).

    PYTHONPATH=<folder with lupa> python dist/tests/roster_skills.py [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Alts.lua'), encoding='utf-8').read()
A0 = SRC.index('-- ── Skills, for the roster')
B0 = SRC.index('-- (0.1.652: after a client restart')
CHUNK = SRC[A0:B0]

HEAD = r'''
HIDDEN = {}
function secret(v) return v == HIDDEN end
function plainStr(v) return type(v) == "string" and not secret(v) and v ~= "" end
function plainNum(v) return type(v) == "number" and not secret(v) end
A = {}
LIST = {}
C_SkillInfo = {
  GetNumSkillLines = function() return #LIST end,
  GetSkillLineInfo = function(i) return LIST[i] end,
}
local function H(name) return { name = name, isHeader = true, rank = 0, maxRank = 0, modifier = 0 } end
local function S(name, rank, max, mod) return { name = name, isHeader = false, rank = rank, maxRank = max, modifier = mod or 0 } end
function full()
  LIST = { H("Class Skills"), S("Balance", 1, 1), S("Restoration", 1, 1),
           H("Professions"), S("Herbalism", 40, 75), S("Skinning", 12, 75),
           H("Secondary Skills"), S("First Aid", 30, 75), S("Cooking", 1, 75), S("First Aid", 30, 75),
           H("Weapon Skills"), S("Staves", 55, 60, 5), S("Unarmed", 3, 60), S("Defense", 58, 60),
           H("Languages"), S("Common", 300, 300) }
end
function flat(t) local o = {} for i = 1, #t do o[i] = tostring(t[i]) end return table.concat(o, ",") end
'''
lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute(HEAD)
lua.execute(CHUNK)
fails, n = [], [0]
def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL', what, extra)

# 1. a whole reading
lua.execute('full() SK = A.ReadSkills(nil)')
got = lua.eval('flat(SK)')
check('a reading: every line once, in order, with rank, most and bonus',
      got == 'Class Skills,-1,0,0,Balance,1,1,0,Restoration,1,1,0,Professions,-1,0,0,Herbalism,40,75,0,Skinning,12,75,0,'
             'Secondary Skills,-1,0,0,First Aid,30,75,0,Cooking,1,75,0,Weapon Skills,-1,0,0,Staves,55,60,5,Unarmed,3,60,0,'
             'Defense,58,60,0,Languages,-1,0,0,Common,300,300,0', got)
check('a line the game lists twice is kept once', got.count('First Aid') == 1)

# 2. a heading folded shut: the game leaves its lines out, the ones on file stay
lua.execute('''full()
local out = {}
for _, t in ipairs(LIST) do if t.isHeader or not (t.name == "Staves" or t.name == "Unarmed" or t.name == "Defense") then out[#out + 1] = t end end
LIST = out
for _, t in ipairs(LIST) do if t.name == "First Aid" then t.rank = 31 end end   -- it went up meanwhile
SK2 = A.ReadSkills(SK)''')
got2 = lua.eval('flat(SK2)')
check('a folded heading keeps the lines it had on file', 'Weapon Skills,-1,0,0,Staves,55,60,5,Unarmed,3,60,0,Defense,58,60,0,Languages' in got2, got2)
check('and the rest is of this reading', 'First Aid,31,75,0' in got2, got2)
lua.execute('SK3 = A.ReadSkills(nil)')
check('a folded heading with nothing on file: the heading alone', 'Weapon Skills,-1,0,0,Languages' in lua.eval('flat(SK3)'), lua.eval('flat(SK3)'))
lua.execute('''full() table.remove(LIST, #LIST) SK4 = A.ReadSkills(SK)''')
check('the LAST heading folded: its line on file stays', lua.eval('flat(SK4)').endswith('Languages,-1,0,0,Common,300,300,0'), lua.eval('flat(SK4)'))

# 3. anything unreadable: nothing is returned (the caller keeps the last reading)
lua.execute('full() LIST[5].rank = HIDDEN R1 = A.ReadSkills(SK)')
check('a hidden rank: no reading', lua.eval('R1') is None)
lua.execute('full() LIST[2].name = HIDDEN R2 = A.ReadSkills(SK)')
check('a hidden name: no reading', lua.eval('R2') is None)
lua.execute('full() LIST[3] = nil R3 = A.ReadSkills(SK)')
check('a line the game does not give: no reading', lua.eval('R3') is None)
lua.execute('LIST = {} R4 = A.ReadSkills(SK)')
check('an empty list (the game not ready): no reading', lua.eval('R4') is None)
lua.execute('local keep = C_SkillInfo C_SkillInfo = nil R5 = A.ReadSkills(SK) C_SkillInfo = keep')
check('no skill calls on the client: no reading', lua.eval('R5') is None)

# 4. the groups the Roster tab lists
lua.execute('CH = { sk = SK, pr = { "Herbalism", 40, 75, "Skinning", 12, 75, "First Aid", 30, 75, "Cooking", 1, 75 } } G, N = A.SkillGroups(CH)')
names = [g for g in lua.eval('(function() local o = {} for _, g in ipairs(G) do o[#o + 1] = g.name .. ":" .. #g.lines end return table.concat(o, "|") end)()').split('|')]
check('groups: professions already shown as bars are left out, and the headings left empty with them',
      names == ['Class Skills:2', 'Weapon Skills:3', 'Languages:1'], names)
check('groups: the count is of the lines listed', lua.eval('N') == 6, lua.eval('N'))
check('groups: a line carries rank, most and bonus',
      lua.eval('G[2].lines[1].name') == 'Staves' and lua.eval('G[2].lines[1].rank') == 55 and lua.eval('G[2].lines[1].max') == 60
      and lua.eval('G[2].lines[1].mod') == 5)
lua.execute('G2, N2 = A.SkillGroups({ sk = SK })')
check('groups: with no professions on file, all of them are listed', lua.eval('#G2') == 5 and lua.eval('N2') == 10, (lua.eval('#G2'), lua.eval('N2')))
check('groups: nothing on file says so', lua.eval('A.SkillGroups({})') is None and lua.eval('A.SkillGroups({ sk = {} })') is None)
lua.execute('G3, N3 = A.SkillGroups({ sk = { "Staves", 5, 60, 0, "Weapon Skills", -1, 0, 0 } })')
check('groups: a line before any heading is still listed; an empty heading is not',
      lua.eval('#G3') == 1 and lua.eval('G3[1].name') == '' and lua.eval('N3') == 1)
lua.execute('G4, N4 = A.SkillGroups({ sk = { "Odd", "x", 1, 1, "Weapon Skills", -1, 0, 0, "Staves", 5, 60 } })')
check('groups: a damaged list does not raise', lua.eval('N4') == 0)

# 5. the same on an alt's full sheet (Inspect.lua, 0.1.810)
ISRC = io.open(os.path.join(ADDON, 'Inspect.lua'), encoding='utf-8').read()
I0 = ISRC.index('-- ── Skills on a saved sheet')
I1 = ISRC.index('local function refreshSnap()')
lua.execute('''
I, T, ns = {}, { textDim = "dim" }, { Alts = A }
function head(rows, title, glyph) rows[#rows + 1] = "# " .. title .. " <" .. tostring(glyph) .. ">" end
function stat(rows, label, value, color) rows[#rows + 1] = label .. " = " .. tostring(value) .. (color and " (dim)" or "") end
function note(rows, str) rows[#rows + 1] = "note: " .. str end
''')
lua.execute(ISRC[I0:I1])
lua.execute('ROWS = {} I.SkillRows(ROWS, CH) OUT = table.concat(ROWS, "|")')
out = lua.eval('OUT')
check('full sheet: a heading with its emblem per group, a line per skill, professions not repeated',
      out == '# Class Skills <micro_spell.tga>|Balance = Known (dim)|Restoration = Known (dim)|'
             '# Weapon Skills <micro_stat_melee.tga>|Staves = 55 / 60  (+5)|Unarmed = 3 / 60|Defense = 58 / 60|'
             '# Languages <micro_chat.tga>|Common = 300 / 300', out)
lua.execute('ROWS = {} I.SkillRows(ROWS, { s = { 1, 2, 3, 4, 5 } }) OUT = table.concat(ROWS, "|")')
check('full sheet: none on file says the character needs playing once', lua.eval('OUT').startswith('note: Skills'), lua.eval('OUT'))
lua.execute('ROWS = {} I.SkillRows(ROWS, {}) OUT = #ROWS')
check('full sheet: a record with no sheet at all gets no second note', lua.eval('OUT') == 0)
lua.execute('ROWS = {} I.SkillRows(ROWS, { sk = { "Odd Group", -1, 0, 0, "Thing", 2, 5, 0 } }) OUT = table.concat(ROWS, "|")')
check('full sheet: a group of an unknown name gets the plain emblem', lua.eval('OUT') == '# Odd Group <micro_talent.tga>|Thing = 2 / 5', lua.eval('OUT'))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
