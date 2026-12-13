"""A creature's page in the bestiary: one line said to many, abilities as rows, the loot's cut.

The player (0.1.871, with a picture of an elite's page): "i thought we were
only showing loot over a certain drop rate, and collapsing the rest? also, the
'My target' pill i've never used, let's remove it. can we do spells/abilities
as a second row underneath the behavior row, or add those as another section
with rows at the bottom? the spell icon doesn't look natural alongside our
custom behavior icons. lastly, we need to combine the [race] quotes for when
they say the character's race, name, gender, etc, so we don't have repeat
entries."

Part 1 runs the block "ONE LINE SAID TO MANY" and the hearing of a line out
of Bestiary.lua by themselves. Parts 2 to 4 load Bestiary.lua whole against
the stand-in of bestiary_meter.py over a small made-up book and read the rows
of a page.

    PYTHONPATH=<folder with lupa> python dist/tests/bestiary_page.py [addon folder]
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

fails = []
checks = 0
def check(what, ok, got=None):
    global checks
    checks += 1
    if not ok:
        fails.append(what)
        print('  FAIL', what, '' if got is None else '-> ' + repr(got))

GAME = r'''
RACE, CLASS, SEX, ME = "Gnome", "Mage", 2, "Tester"
function UnitRace() return RACE end
function UnitClass() return CLASS end
function UnitSex() return SEX end
function UnitName() return ME end
RACES = { "Human", "Orc", "Dwarf", "Night Elf", "Undead", "Tauren", "Gnome", "Troll", "High Elf", "Dark Iron Dwarf" }
C_CreatureInfo = { GetRaceInfo = function(i) return RACES[i] and { raceName = RACES[i] } or nil end }
-- (0.1.883. THIS game type does not load the file that makes
-- LOCALIZED_CLASS_NAMES_MALE: Blizzard_FrameXMLBase.toc, "Constants.lua
-- [AllowLoadGameType mainline]". The stand-in had the table, so the test
-- passed while in game no class but your own was known. What the game has:
-- the maker of that table, and the classes by number.)
CLASSLIST = { WARRIOR = "Warrior", HUNTER = "Hunter", PALADIN = "Paladin", MAGE = "Mage", PRIEST = "Priest" }
function LocalizedClassList(female) return CLASSLIST end
MinimalUIDB = {}
'''

# ── 1. one line said to many ────────────────────────────────────────────
print('1. one line said to many')
have = '-- ONE LINE SAID TO MANY' in SRC
check('1.0 the block is there', have)
if have:
    a = SRC.index('-- What it says (0.1.568)')
    b = SRC.index('-- The death recap')
    BLOCK = SRC[a:b]
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(GAME)
    rt.execute(r'''
    CHANGED, BOOK, THEME = 0, { [7] = { n = "Ogre" } }, {}
    function secret() return false end
    ''')
    HEAD = r'''
    local B = {}
    local T = THEME
    local function str(v) return type(v) == "string" and v ~= "" end
    local function plain(v) return type(v) == "number" end
    local function call(f, ...) if type(f) ~= "function" then return nil end local ok, x, y = pcall(f, ...) if ok then return x, y end end
    local function idByName(who) for id, r in pairs(BOOK) do if r.n == who then return id end end end
    local function record(id) return BOOK[id] end
    local function changed() CHANGED = CHANGED + 1 end
    '''
    load = rt.eval('function(src) local f, e = loadstring(src, "quotes"); if not f then error(e) end; return f end')
    load(HEAD + BLOCK + '\n_G.QT, _G.HEAR = B.Quotes, B.NoteSpeech\n')()
    ev = rt.eval
    def merge(x, y):
        return ev('QT.Merge(%s, %s)' % (repr(x), repr(y)))
    check('1a the report: a race', merge('Raaar!!! Me smash High Elf!', 'Raaar!!! Me smash Dwarf!') == 'Raaar!!! Me smash $R!',
          merge('Raaar!!! Me smash High Elf!', 'Raaar!!! Me smash Dwarf!'))
    check('1b a class', merge('Die, Hunter!', 'Die, Paladin!') == 'Die, $C!', merge('Die, Hunter!', 'Die, Paladin!'))
    check('1c only what differs gets a mark', merge('A Dwarf Hunter? Here?', 'A Dwarf Paladin? Here?') == 'A Dwarf $C? Here?',
          merge('A Dwarf Hunter? Here?', 'A Dwarf Paladin? Here?'))
    check('1d race and class both', merge('A Dwarf Hunter!', 'A Troll Priest!') == 'A $R $C!', merge('A Dwarf Hunter!', 'A Troll Priest!'))
    check('1e a paired word, small', merge('Not so fast, lad!', 'Not so fast, lass!') == 'Not so fast, $g1!', merge('Not so fast, lad!', 'Not so fast, lass!'))
    check('1f a paired word, capital', merge('Boy! Come here.', 'Girl! Come here.') == '$G3! Come here.', merge('Boy! Come here.', 'Girl! Come here.'))
    check('1g two lines that differ in an ordinary word are two lines', merge("I'll crush you!", "I'll smash you!") is None)
    check('1h a race against no race is two lines', merge('Me smash Dwarf!', 'Me smash you!') is None)
    check('1i a race against a class is two lines', merge('Me smash Dwarf!', 'Me smash Hunter!') is None)
    check('1j words of two pairs are two lines', merge('Well, lad.', 'Well, girl.') is None)
    check('1k a small word against a capital one is two lines', merge('Well, lad.', 'Well, Lass.') is None)
    check('1l the same line is no pair', merge('Me smash Dwarf!', 'Me smash Dwarf!') is None)
    check('1m a race inside a longer word is not a race', merge('The Dwarfs come!', 'The Trolls come!') is None)
    check('1n "man" inside "woman" and "Human" is not found',
          merge('A woman of Human kind.', 'A man of Human kind.') == 'A $g4 of Human kind.', merge('A woman of Human kind.', 'A man of Human kind.'))
    check('1o a line with its mark takes a third race', merge('Me smash $R!', 'Me smash Troll!') == 'Me smash $R!', merge('Me smash $R!', 'Me smash Troll!'))
    check('1p ... and so does the other way round', merge('Me smash Troll!', 'Me smash $R!') == 'Me smash $R!')
    check('1q a longer race name is taken whole', merge('Go home, Night Elf.', 'Go home, High Elf.') == 'Go home, $R.', merge('Go home, Night Elf.', 'Go home, High Elf.'))
    check('1q2 a race whose name ends in another race is one race', merge('Die, Dark Iron Dwarf!', 'Die, Troll!') == 'Die, $R!', merge('Die, Dark Iron Dwarf!', 'Die, Troll!'))
    check('1q3 a paired mark on file takes the other word', merge('Not so fast, $g1!', 'Not so fast, lass!') == 'Not so fast, $g1!', merge('Not so fast, $g1!', 'Not so fast, lass!'))
    check('1r your name stays as it is kept', merge('$N the Dwarf dies!', '$N the Orc dies!') == '$N the $R dies!', merge('$N the Dwarf dies!', '$N the Orc dies!'))
    check('1s a dollar and a letter of the line itself are left', merge('Pay $Gold, Dwarf!', 'Pay $Gold, Orc!') == 'Pay $Gold, $R!', merge('Pay $Gold, Dwarf!', 'Pay $Gold, Orc!'))
    check('1t nothing to compare', merge('', 'x') is None and ev('QT.Merge(nil, "x")') is None)
    # shown
    check('1u shown with your race', ev('QT.Show("Me smash $R!", ME)') == 'Me smash Gnome!', ev('QT.Show("Me smash $R!", ME)'))
    check('1v ... your class and name', ev('QT.Show("$N the $C!", ME)') == 'Tester the Mage!', ev('QT.Show("$N the $C!", ME)'))
    check('1w ... a man\'s word', ev('QT.Show("So, $g1. $G3!", ME)') == 'So, lad. Boy!', ev('QT.Show("So, $g1. $G3!", ME)'))
    rt.execute('SEX = 3')
    check('1x ... a woman\'s word', ev('QT.Show("So, $g1. $G3!", ME)') == 'So, lass. Girl!', ev('QT.Show("So, $g1. $G3!", ME)'))
    rt.execute('RACE = "Blood%1Elf"; ME = "A%0b"')
    check('1y a percent sign in a name or race is only a letter', ev('QT.Show("$N, $R", ME)') == 'A%0b, Blood%1Elf', ev('QT.Show("$N, $R", ME)'))
    rt.execute('RACE, ME, SEX = "Gnome", "Tester", 2')
    check('1z a pair that is not there is left', ev('QT.Show("So, $g99.", ME)') == 'So, $g99.')
    # (0.1.899) as the book shows it: the place named, not filled in
    check('1z2 the book names the place: race, class, name', ev('QT.Vars("$N the $C, a $R!")') == '[name] the [class], a [race]!', ev('QT.Vars("$N the $C, a $R!")'))
    check('1z3 ... a pair as both its words, a capital kept', ev('QT.Vars("So, $g1. $G3!")') == 'So, [lad/lass]. [Boy/Girl]!', ev('QT.Vars("So, $g1. $G3!")'))
    check('1z4 ... in a colour where one is given, ended after the bracket', ev('QT.Vars("Die, $R!", "|cff112233")') == 'Die, |cff112233[race]|r!', ev('QT.Vars("Die, $R!", "|cff112233")'))
    check('1z5 ... a pair that is not there, a dollar of the line\'s own and a line with no place are left',
          ev('QT.Vars("So, $g99.")') == 'So, $g99.' and ev('QT.Vars("Pay $Gold now")') == 'Pay $Gold now' and ev('QT.Vars("I will crush you!")') == 'I will crush you!' and ev('QT.Vars(nil)') is None)
    check('1z6 ... a percent sign in the line is only a letter', ev('QT.Vars("100% $R, %s")') == '100% [race], %s', ev('QT.Vars("100% $R, %s")'))
    check('1z7 ... and your own race, class and name are nowhere in it', all(w not in ev('QT.Vars("$N the $C, a $R, $g1!")') for w in ('Gnome', 'Mage', 'Tester', 'lad!')))
    rt.execute('THEME.accent = { 0.31, 0.76, 0.97, 1 }')
    check('1z8 the colour is the accent', ev('QT.Tint()') == '|cff4fc2f7', ev('QT.Tint()'))
    rt.execute('THEME.accent = { 0.31, "x", 0.97 }')
    check('1z8b an accent that is no three numbers: no colour, nothing raised', ev('QT.Tint()') is None)
    rt.execute('THEME.accent = nil')
    check('1z9 with no accent to read: no colour, the brackets all the same', ev('QT.Tint()') is None and ev('QT.Vars("Die, $R!", QT.Tint())') == 'Die, [race]!')
    # (0.1.931) "can we use the current logged-in character to dynamically fill in the blank here, while still blue and in brackets?"
    rt.execute('RACE, CLASS, SEX, ME = "Gnome", "Mage", 2, "Tester"')
    OWN = 'QT.Own(ME)'
    check('1zA with your own words: your name, class and race in the brackets', ev('QT.Vars("$N the $C, a $R!", nil, ' + OWN + ')') == '[Tester] the [Mage], a [Gnome]!', ev('QT.Vars("$N the $C, a $R!", nil, ' + OWN + ')'))
    check('1zB ... a man\'s word of a pair, a capital kept', ev('QT.Vars("So, $g1. $G3!", nil, ' + OWN + ')') == 'So, [lad]. [Boy]!', ev('QT.Vars("So, $g1. $G3!", nil, ' + OWN + ')'))
    rt.execute('SEX = 3')
    check('1zC ... a woman\'s', ev('QT.Vars("So, $g1. $G3!", nil, ' + OWN + ')') == 'So, [lass]. [Girl]!', ev('QT.Vars("So, $g1. $G3!", nil, ' + OWN + ')'))
    for word in ('1', 'nil', '"x"'):
        rt.execute('SEX = ' + word)
        check('1zD ... a sex the game does not say as man or woman (' + word + '): both words, as before', ev('QT.Vars("So, $g1.", nil, ' + OWN + ')') == 'So, [lad/lass].', ev('QT.Vars("So, $g1.", nil, ' + OWN + ')'))
    rt.execute('SEX = 2')
    check('1zE ... still in the colour, ended after the bracket', ev('QT.Vars("Die, $R! $g1!", "|cff112233", ' + OWN + ')') == 'Die, |cff112233[Gnome]|r! |cff112233[lad]|r!', ev('QT.Vars("Die, $R! $g1!", "|cff112233", ' + OWN + ')'))
    rt.execute('RACE = nil')
    check('1zF a word the game will not say keeps the place\'s name; the others are filled', ev('QT.Vars("$N the $C, a $R!", nil, ' + OWN + ')') == '[Tester] the [Mage], a [race]!', ev('QT.Vars("$N the $C, a $R!", nil, ' + OWN + ')'))
    rt.execute('RACE, CLASS, ME = 7, "", nil')
    check('1zG ... so does one that is no word, an empty one, a name not known', ev('QT.Vars("$N the $C, a $R!", nil, ' + OWN + ')') == '[name] the [class], a [race]!', ev('QT.Vars("$N the $C, a $R!", nil, ' + OWN + ')'))
    rt.execute('RACE, CLASS, ME = "Blood%1Elf", "Mage", "A%0b"')
    check('1zH a percent sign in your name or race is only a letter', ev('QT.Vars("$N, $R", nil, ' + OWN + ')') == '[A%0b], [Blood%1Elf]', ev('QT.Vars("$N, $R", nil, ' + OWN + ')'))
    rt.execute('RACE, CLASS, SEX, ME = "Gnome", "Mage", 2, "Tester"')
    check('1zI own words that are no table, or a table of odd things: the places\' names', ev('QT.Vars("$R $g1", nil, true)') == '[race] [lad/lass]' and ev('QT.Vars("$R $g1", nil, "x")') == '[race] [lad/lass]'
          and ev('QT.Vars("$R $C $N $g1", nil, { R = 5, C = {}, N = false, sex = "3" })') == '[race] [class] [name] [lad/lass]', ev('QT.Vars("$R $C $N $g1", nil, { R = 5, C = {}, N = false, sex = "3" })'))
    check('1zJ a pair that is not there and a dollar of the line\'s own are left, with own words too', ev('QT.Vars("So, $g99. Pay $Gold", nil, ' + OWN + ')') == 'So, $g99. Pay $Gold')
    check('1zK what is read of you: race, class, name, sex; nothing more', ev('QT.Own(ME).R') == 'Gnome' and ev('QT.Own(ME).C') == 'Mage' and ev('QT.Own(ME).N') == 'Tester' and ev('QT.Own(ME).sex') == 2
          and ev('(function() local n = 0 for _ in pairs(QT.Own(ME)) do n = n + 1 end return n end)()') == 4)
    check('1zL the line as said to you is the same words, less the brackets', ev('QT.Show("$N the $C, a $R, $g1!", ME)') == ev('QT.Vars("$N the $C, a $R, $g1!", nil, ' + OWN + ')').replace('[', '').replace(']', ''))
    check('1A marked or not', ev('QT.Marked("Me smash $R!")') is True and ev('QT.Marked("Me smash $N!")') is False and ev('QT.Marked("So, $g1.")') is True)
    # folded
    rt.execute(r'''
    function fold(list)
      local out = {}
      for _, l in ipairs(QT.Fold(list)) do out[#out + 1] = l.k .. ":" .. l.t .. (l.u and "(u)" or "") end
      return table.concat(out, " | ")
    end
    L3 = { { t = "Me smash High Elf!", k = "yell" }, { t = "Me smash Dwarf!", k = "yell" }, { t = "I'll crush you!", k = "say" },
           { t = "Me smash Troll!", k = "yell" } }
    ''')
    check('1B three of one line and another: two rows', ev('fold(L3)') == "yell:Me smash $R! | say:I'll crush you!", ev('fold(L3)'))
    check('1C the lines on file are not touched', ev('L3[1].t') == 'Me smash High Elf!' and ev('#L3') == 4)
    check('1D a said line and a yelled one are two rows',
          ev('fold({ { t = "Die, Orc!", k = "say" }, { t = "Die, Dwarf!", k = "yell" } })') == 'say:Die, Orc! | yell:Die, Dwarf!')
    check('1E a line not understood is never folded',
          ev('fold({ { t = "Die, Orc!", k = "say", u = true }, { t = "Die, Dwarf!", k = "say" } })') == 'say:Die, Orc!(u) | say:Die, Dwarf!')
    check('1E2 ... whichever comes first',
          ev('fold({ { t = "Die, Dwarf!", k = "say" }, { t = "Die, Orc!", k = "say", u = true } })') == 'say:Die, Dwarf! | say:Die, Orc!(u)')
    check('1F the same line twice is one row', ev('fold({ { t = "x", k = "say" }, { t = "x", k = "say" } })') == 'say:x')
    # heard
    rt.execute('HEAR("yell", "Me smash Dwarf!", "Ogre"); HEAR("say", "I\'ll crush you!", "Ogre")')
    check('1G heard once: kept as heard', ev('#BOOK[7].q') == 2 and ev('BOOK[7].q[1].t') == 'Me smash Dwarf!')
    rt.execute('C0 = CHANGED; HEAR("yell", "Me smash High Elf!", "Ogre")')
    check('1H heard said to another race: the line on file takes the mark, no second line',
          ev('#BOOK[7].q') == 2 and ev('BOOK[7].q[1].t') == 'Me smash $R!' and ev('CHANGED - C0') == 1, ev('BOOK[7].q[1].t'))
    rt.execute('C0 = CHANGED; HEAR("yell", "Me smash Troll!", "Ogre")')
    check('1I a third race: nothing new, nothing written', ev('#BOOK[7].q') == 2 and ev('CHANGED - C0') == 0)
    rt.execute('HEAR("say", "Me smash Orc!", "Ogre")')
    check('1J the same words SAID, not yelled, are a line of their own', ev('#BOOK[7].q') == 3)
    rt.execute('HEAR("yell", "Tester will die, Dwarf!", "Ogre")')
    check('1K your own name is kept as $N, as before', ev('BOOK[7].q[4].t') == '$N will die, Dwarf!', ev('BOOK[7].q[4].t'))
    rt.execute('HEAR("say", "Hmm.", "Nobody")')
    check('1L a speaker not in the book: nothing', ev('#BOOK[7].q') == 4)
    check('1M races and classes are asked of the game', 'C_CreatureInfo.GetRaceInfo' in BLOCK and 'LocalizedClassList' in BLOCK and 'GetClassInfo' in BLOCK)
    check('1N what is known is on record', ev('MinimalUIDB.quotemerge.known') == '10 races and 5 classes known by name', ev('MinimalUIDB.quotemerge.known'))
    # (0.1.883) the lines found on file, not merged in game
    check('1N1 the report: a class, on a game without the tables of class names', merge('Time to die, Paladin.', 'Time to die, Hunter.') == 'Time to die, $C.'
          and merge('Me no run from Paladin like you!', 'Me no run from Warrior like you!') == 'Me no run from $C like you!', merge('Time to die, Paladin.', 'Time to die, Hunter.'))
    HOS, DW = 'Raaar!!! Me smash High Order Skyborne!', 'Raaar!!! Me smash Dwarf!'
    check('1N2 the report: the game\x27s own word for a listener, no race it names, beside a race', merge(HOS, DW) == 'Raaar!!! Me smash $R!', merge(HOS, DW))
    check('1N3 ... the other way round, and against the mark', merge(DW, HOS) == 'Raaar!!! Me smash $R!' and merge('Raaar!!! Me smash $R!', HOS) == 'Raaar!!! Me smash $R!'
          and merge(HOS, 'Raaar!!! Me smash $R!') == 'Raaar!!! Me smash $R!')
    check('1N4 ... beside a class', merge('Die, Sky Knight!', 'Die, Hunter!') == 'Die, $C!' and merge('Die, $C!', 'Die, Sky Knight!') == 'Die, $C!')
    check('1N5 two such words and no known one: two lines (no evidence)', merge(HOS, 'Raaar!!! Me smash Moon Folk!') is None)
    check('1N6 not a name: small letters, five words, a figure, too long, nothing', merge('Me smash Dwarf!', 'Me smash you all!') is None
          and merge('Me smash Dwarf!', 'Me smash One Two Three Four Five!') is None and merge('Me smash Dwarf!', 'Me smash R2 Unit!') is None
          and merge('Me smash Dwarf!', 'Me smash ' + 'A' * 41 + '!') is None and merge('Me smash Dwarf!', 'Me smash !') is None)
    check('1N7 ... four words, an apostrophe, a hyphen: names', merge('Me smash Dwarf!', 'Me smash One Two Three Four!') == 'Me smash $R!'
          and merge('Me smash Dwarf!', "Me smash Zan'dal Half-Elf!") == 'Me smash $R!')
    check('1N8 the line before and after must be the same to the letter', merge('Me smash Dwarf!', 'Me crush High Order!') is None
          and merge('Me smash Dwarf!', 'Me smash High Order?') is None and merge('Me smash Dwarf now!', 'Me smash High Order!') is None)
    check('1N9 a race where the other has a class is still two lines', merge('Me smash Dwarf!', 'Me smash Hunter!') is None and merge('Me smash $R!', 'Me smash Hunter!') is None
          and merge('Me smash $C!', 'Me smash Dwarf!') is None)
    check('1N10 a paired word is not a place for a name', merge('Well, lad.', 'Well, Stranger.') is None)
    check('1N11 a line with a race AND a class, the race unknown in one', merge('A Dwarf Hunter!', 'A Sky Elf Hunter!') == 'A $R Hunter!', merge('A Dwarf Hunter!', 'A Sky Elf Hunter!'))
    check('1N11b ... the class unknown in one: the second place, the race left as it is', merge('A Dwarf Hunter!', 'A Dwarf Sky Knight!') == 'A Dwarf $C!'
          and merge('A Dwarf Sky Knight!', 'A Dwarf Hunter!') == 'A Dwarf $C!' and merge('Go, Dwarf, you Mage of a Troll.', 'Go, Dwarf, you Mage of a Sky Elf.') == 'Go, Dwarf, you Mage of a $R.',
          merge('A Dwarf Hunter!', 'A Dwarf Sky Knight!'))
    check('1N12 name-like, by itself', ev('QT.NameLike("High Order Skyborne")') is True and ev('QT.NameLike("you")') is False and ev('QT.NameLike("")') is False
          and ev('QT.NameLike(" Dwarf")') is False and ev('QT.NameLike("Dwarf ")') is False and ev('QT.NameLike("Sky  Elf")') is False and ev('QT.NameLike(nil)') is False)
    rec = ev('table.concat(MinimalUIDB.quotemerge.loose, " || ")')
    check('1N13 each such taking is on record, once', rec.count('"High Order Skyborne" taken for the listener in: Raaar!!! Me smash $R!') == 1 and '"Sky Knight"' in rec
          and '$R" taken' not in rec, rec)
    rt.execute('for i = 1, 30 do QT.Merge("Go, Dwarf.", "Go, Name" .. string.rep("x", i) .. ".") end')
    check('1N14 ... the last twelve', ev('#MinimalUIDB.quotemerge.loose') == 12 and 'Name' + 'x' * 30 in ev('MinimalUIDB.quotemerge.loose[12]'))
    rt.execute('''L4 = { { t = "Me smash High Order Skyborne!", k = "yell" }, { t = "Me smash Moon Folk!", k = "yell" }, { t = "Hm.", k = "say" }, { t = "Me smash Dwarf!", k = "yell" } }''')
    check('1N15 folded: the known race comes last, and both unknown words still fold into it', ev('fold(L4)') == 'yell:Me smash $R! | say:Hm.', ev('fold(L4)'))
    check('1N16 ... the lines on file not touched', ev('L4[1].t') == 'Me smash High Order Skyborne!' and ev('#L4') == 4)
    rt.execute('BOOK[7].q = nil; HEAR("yell", "Me smash Dwarf!", "Ogre"); C0 = CHANGED; HEAR("yell", "Me smash High Order Skyborne!", "Ogre")')
    check('1N17 heard: the line on file takes the mark, no second line', ev('#BOOK[7].q') == 1 and ev('BOOK[7].q[1].t') == 'Me smash $R!' and ev('CHANGED - C0') == 1, ev('BOOK[7].q[1].t'))
    for what, setup, n in (('only the classes by number', 'LocalizedClassList = nil; C_CreatureInfo.GetClassInfo = function(i) local t = { "Paladin", "Shaman" } return t[i] and { className = t[i] } or nil end', 3),
                           ('the tables of the other game types', 'LocalizedClassList = nil; LOCALIZED_CLASS_NAMES_FEMALE = { PALADIN = "Paladin", SHAMAN = "Shaman" }', 3),
                           ('a maker that raises, the classes by number', 'LocalizedClassList = function() error("no") end; C_CreatureInfo.GetClassInfo = function(i) local t = { "Paladin", "Shaman" } return t[i] and { className = t[i] } or nil end', 3)):
        r3 = L.LuaRuntime(unpack_returned_tuples=True)
        r3.execute(GAME)
        r3.execute(setup + '; BOOK = {}; CHANGED = 0; function secret() return false end')
        r3.eval('function(src) local f, e = loadstring(src, "quotes"); if not f then error(e) end; return f end')(HEAD + BLOCK + '\n_G.QT = B.Quotes\n')()
        check('1N18 classes from ' + what, r3.eval('QT.Merge("Time to die, Paladin.", "Time to die, Shaman.")') == 'Time to die, $C.'
              and r3.eval('MinimalUIDB.quotemerge.known') == '10 races and %d classes known by name' % n, r3.eval('MinimalUIDB.quotemerge.known'))
    rt2 = L.LuaRuntime(unpack_returned_tuples=True)
    rt2.execute(GAME)
    rt2.execute('C_CreatureInfo = nil; LocalizedClassList = nil; RACE = "Worgen"; BOOK = {}; CHANGED = 0; function secret() return false end')
    load2 = rt2.eval('function(src) local f, e = loadstring(src, "quotes"); if not f then error(e) end; return f end')
    load2(HEAD + BLOCK + '\n_G.QT = B.Quotes\n')()
    check('1O a game that lists no races: yours alone is a race', rt2.eval('QT.Merge("Die, Worgen!", "Die, $R!")') == 'Die, $R!'
          and rt2.eval('QT.Merge("Die, Dwarf!", "Die, Orc!")') is None)
    check('1O2 ... and no classes: yours alone is a class (the game as it was read before 0.1.883)', rt2.eval('QT.Merge("Die, Paladin!", "Die, Shaman!")') is None
          and rt2.eval('QT.Merge("Die, Mage!", "Die, Shaman!")') == 'Die, $C!' and rt2.eval('MinimalUIDB.quotemerge.known') == '1 races and 1 classes known by name')

# ── 2 to 4. a page's rows ───────────────────────────────────────────────
rt = L.LuaRuntime(unpack_returned_tuples=True)
rt.execute(MOCK)
rt.execute(SETUP)
rt.execute(GAME)
rt.execute(r'''
local A = { ["Zone A"] = true }
local function loot() return { [101] = 1, [102] = 1, [103] = 5, [104] = 2 } end
MinimalUIDB = { bestiaryRev = 10, bestiary = {
    [1] = { n = "Mystic", cl = "elite", z = A, lo = 19, hi = 20, k = 9, ln = 9, l = loot(), ag = 1, mana = true,
            c = { ["Lightning Bolt"] = 9532, ["War Stomp"] = true }, hit = { ["Lightning Bolt"] = 45, Melee = 30 },
            db = { Slow = 246 }, dbt = { Venom = "Poison" }, cc = { ["War Stomp"] = "STUN" },
            q = { { t = "Raaar!!! Me smash High Elf!", k = "yell" }, { t = "Raaar!!! Me smash Dwarf!", k = "yell" },
                  { t = "I'll crush you!", k = "say" } } },
    [2] = { n = "Lord Rot", cl = "worldboss", z = A, lo = 22, hi = 22, k = 9, ln = 9, l = loot() },
    [3] = { n = "Old Greypaw", cl = "rare", z = A, lo = 9, hi = 9, k = 9, ln = 9, l = loot() },
    [4] = { n = "Wolf", z = A, lo = 5, hi = 6, k = 9, ln = 9, l = loot() },
    [5] = { n = "Dread Thing", cl = "rareelite", z = A, lo = 20, hi = 20, k = 9, ln = 9, l = loot() },
    [6] = { n = "Rat", z = A, lo = 1, hi = 1, k = 2, hit = { Melee = 3 } },
    [7] = { n = "Mute", z = A, lo = 1, hi = 1, k = 2, c = { Melee = true } },
    [8] = { n = "Hexer", z = A, lo = 1, hi = 1, k = 2, cc = { Hex = "UNKNOWN", ["?"] = "STUN" } },
    [9] = { n = "Biter", z = A, lo = 1, hi = 1, k = 2, hit = { Melee = 5 }, c = { Melee = 6603 } },
} }
C_Spell = C_Spell or {}
C_Spell.GetSpellTexture = function(id) return "icon-" .. id end
''')
load = rt.eval('function(src, name) local f, e = loadstring(src, name); if not f then error(e) end; return f end')
rt.globals()['__chunk'] = load(SRC, 'Bestiary.lua')
rt.execute('__chunk("Meniscus", ns)')
rt.execute('B = ns.modules.Bestiary; B:OnInit({ enabled = true, collapsed = {} })')
rt.execute(r'''
function page(id)          -- the rows of a page, by section: "Loot=a,b|Abilities=..."
  local rows = B.Rows({}, id, true)
  local out, cur = {}, nil
  for _, r in ipairs(rows) do
    if r.kind == "header" then
      cur = { (r.text:match("^(%a+)")) }
      out[#out + 1] = cur
    elseif cur then
      cur[#cur + 1] = tostring(r.label) .. (r.value and r.value ~= "" and ("=" .. tostring(r.value)) or "") .. (r.icon and (" <" .. tostring(r.icon) .. ">") or "")
    end
  end
  local bits = {}
  for _, s in ipairs(out) do bits[#bits + 1] = s[1] .. ": " .. table.concat(s, "; ", 2) end
  return table.concat(bits, " || ")
end
function section(id, name)
  local p = page(id)
  for part in (p .. " || "):gmatch("(.-) || ") do
    if part:sub(1, #name + 1) == name .. ":" then return part:sub(#name + 3) end
  end
  return nil
end
function strip(id)
  local out = {}
  for _, t in ipairs(B.Traits(id)) do out[#out + 1] = t.title .. (t.raw and "(raw)" or "") end
  return table.concat(out, ",")
end
''')
ev = rt.eval

print('2. the loot is cut for an elite as for any other')
def loot(i):
    return ev('section(%d, "Loot")' % i) or ''
check('2a the report: an elite shows what drops one time in five, the rest under one row',
      loot(1).count('=') == 2 and '56%' in loot(1) and '22%' in loot(1) and '2 rarer drops (under 20%)' in loot(1), loot(1))
check('2b a plain creature, as before', loot(4).count('=') == 2 and '2 rarer drops' in loot(4), loot(4))
check('2c a boss shows everything', loot(2).count('%') == 4 and 'rarer' not in loot(2), loot(2))
check('2d a rare shows everything', loot(3).count('%') == 4 and 'rarer' not in loot(3), loot(3))
check('2e a rare elite shows everything', loot(5).count('%') == 4 and 'rarer' not in loot(5), loot(5))
rt.execute('local rows = B.Rows({}, 1, true); for _, r in ipairs(rows) do if r.onClick and tostring(r.label):find("rarer") then r.onClick() end end')
check('2f the row opens the rest, and offers the short list again', loot(1).count('%') == 4 and 'Show only the common drops' in loot(1), loot(1))
check('2g a boss has no such row, opened or not', 'Show only' not in loot(2))

print('3. abilities are rows, not pictures among the emblems')
ab = ev('section(1, "Abilities")') or ''
check('3a the section is there', ab != '', ev('page(1)'))
check('3b under the loot and over what it says',
      ev('page(1)').index('Loot:') < ev('page(1)').index('Abilities:') < ev('page(1)').index('Says:'), ev('page(1)'))
names = [x.split('=')[0].split(' <')[0] for x in ab.split('; ')]
check('3c Melee first, the rest by name', names == ['Melee', 'Lightning Bolt', 'Slow', 'Venom', 'War Stomp'], names)
check('3d a hit says how hard', 'Melee=hits up to 30' in ab and 'Lightning Bolt=hits up to 45' in ab, ab)
check('3e what it puts on you says its kind', 'Venom=poison' in ab and 'Slow=debuff' in ab, ab)
check('3f what takes control of you says how', 'War Stomp=stuns' in ab, ab)
check('3g each row has the spell\'s picture, or the stand-in one', '<icon-9532>' in ab and '<icon-246>' in ab and 'Venom=poison <Interface/Icons/INV_Misc_QuestionMark>' in ab, ab)
check('3h the emblems hold no spell pictures', '(raw)' not in ev('strip(1)') and 'Lightning Bolt' not in ev('strip(1)'), ev('strip(1)'))
check('3i the emblems are still there', all(w in ev('strip(1)') for w in ('Hostile', 'Elite', 'Caster', 'Stuns', 'Poison')), ev('strip(1)'))
check('3j a creature with only a hit of its own has the one row', ev('section(6, "Abilities")') == 'Melee=hits up to 3 <Interface/Icons/Ability_MeleeDamage>', ev('section(6, "Abilities")'))
check('3k Melee with no hit on record is no row, and no empty section', ev('section(7, "Abilities")') is None, ev('page(7)'))
check('3l a creature with nothing has no section', ev('section(4, "Abilities")') is None)
rt.execute(r'''
TIP = { lines = {} }
function TIP:SetSpellByID(id) self.spell = id end
function TIP:SetText(t) self.title = t end
function TIP:AddLine(t) self.lines[#self.lines + 1] = t end
function TIP:Show() self.shown = true end
function tipOf(id, name)
  TIP.lines, TIP.spell, TIP.title, TIP.shown = {}, nil, nil, nil
  for _, r in ipairs(B.Rows({}, id, true)) do if r.label == name and r.tooltip then r.tooltip(TIP) end end
  return tostring(TIP.spell) .. "/" .. tostring(TIP.title) .. "/" .. table.concat(TIP.lines, "~") .. "/" .. tostring(TIP.shown)
end
''')
check('3l2 what took control with nothing else known of it is a row; an unnamed one is not',
      ev('section(8, "Abilities")') == 'Hex=disables <Interface/Icons/INV_Misc_QuestionMark>', ev('section(8, "Abilities")'))
check('3m a row\'s tooltip is the spell\'s, with what is known under it',
      ev('tipOf(1, "Lightning Bolt")') == '9532/nil/ ~Seen using it. Hardest hit on you: 45./true', ev('tipOf(1, "Lightning Bolt")'))
check('3n with no spell number: its name and what is known', ev('tipOf(1, "Venom")') == 'nil/Venom/Can apply Venom (poison)./true', ev('tipOf(1, "Venom")'))
check('3n2 a plain blow has no spell to show', ev('tipOf(9, "Melee")') == 'nil/Melee/Hardest hit on you: 5./true', ev('tipOf(9, "Melee")'))
check('3o the search still finds a creature by an ability', 'for name in pairs(r.c or {}) do piece(h, "does", name) end' in SRC)

print('4. what it says, and the pill')
says = ev('section(1, "Says")') or ''
check('4a the two race lines are one, and (0.1.931) the bracket holds the race of whoever is logged in',
      says == '"Raaar!!! Me smash [Gnome]!"; "I\'ll crush you!"', says)
rt.execute('ns.Theme.accent = { 0.31, 0.76, 0.97, 1 }')
check('4a2 ... the place in the accent colour, the quotes outside it',
      ev('section(1, "Says")') == '"Raaar!!! Me smash |cff4fc2f7[Gnome]|r!"; "I\'ll crush you!"', ev('section(1, "Says")'))
rt.execute('RACE = nil')
check('4a2b ... a race the game will not say: the place\'s name in the bracket', ev('section(1, "Says")') == '"Raaar!!! Me smash |cff4fc2f7[race]|r!"; "I\'ll crush you!"', ev('section(1, "Says")'))
rt.execute('RACE = "Troll"')
check('4a2c ... another character logged in: its race, nothing kept from the one before', ev('section(1, "Says")') == '"Raaar!!! Me smash |cff4fc2f7[Troll]|r!"; "I\'ll crush you!"', ev('section(1, "Says")'))
rt.execute('RACE = "Gnome"')
rt.execute('local q = MinimalUIDB.bestiary[1].q; q[#q + 1] = { t = "I know you, $N the $C!" }')
check('4a2d ... your name and class too, each in its own bracket', '"I know you, |cff4fc2f7[Tester]|r the |cff4fc2f7[Mage]|r!"' in (ev('section(1, "Says")') or ''), ev('section(1, "Says")'))
rt.execute('local q = MinimalUIDB.bestiary[1].q; q[#q] = nil')
rt.execute('ns.Theme.accent = nil')
rt.execute(r'''
function sayTip(id, part)
  TIP.lines, TIP.spell, TIP.title, TIP.shown = {}, nil, nil, nil
  for _, r in ipairs(B.Rows({}, id, true)) do
    if type(r.label) == "string" and r.label:find(part, 1, true) and r.tooltip then r.tooltip(TIP) end
  end
  return tostring(TIP.title) .. "/" .. table.concat(TIP.lines, "~")
end
''')
t1 = ev('sayTip(1, "Me smash")')
check('4a3 ... its tooltip: the line as said to you, and that the bracket changes',
      'Raaar!!! Me smash Gnome!' in t1 and '[' not in t1 and t1.endswith('~ ~The words in brackets are your own: they change with whoever it is said to.'), t1)
t2 = ev('sayTip(1, "crush you")')
check('4a4 ... a line with no place says nothing of brackets', 'brackets' not in t2 and 'crush you!' in t2, t2)
check('4b the lines on file are as they were', ev('#MinimalUIDB.bestiary[1].q') == 3 and ev('MinimalUIDB.bestiary[1].q[1].t') == 'Raaar!!! Me smash High Elf!')
# (0.1.883, the player: "i also want to make sure that this doesn't override our behavior for things like poisons you")
rt.execute('''
local q = MinimalUIDB.bestiary[1].q
q[#q + 1] = { t = "%s attempts to run away in fear!", k = "emote" }
q[#q + 1] = { t = "%s becomes enraged at the Dwarf!", k = "emote" }
q[#q + 1] = { t = "%s becomes enraged at the Sky Folk!", k = "emote" }
q[#q + 1] = { t = "%s spits at the Dwarf.", k = "emote" }
q[#q + 1] = { t = "%s spits at the Sky Folk.", k = "emote" }
''')
marks = ev('strip(1)')
check('4b2 the marks of what it does are all still there beside the Abilities rows and the folded lines',
      all(w in marks for w in ('Hostile', 'Elite', 'Caster', 'Stuns', 'Poison', 'Runs away in fear', 'Enrages')) and marks.count('Enrages') == 1, marks)
says = ev('section(1, "Says")') or ''
check('4b3 an emote that is a mark is not also a line; one that is not is a line, folded like the rest',
      'run away' not in says and 'enraged' not in says and says.count('; Mystic spits at the [Gnome].') == 1 and '"Mystic' not in says and 'Sky Folk' not in says and 'Dwarf' not in says and 'Me smash [Gnome]!' in says, says)
t3 = ev('sayTip(1, "spits at")')
check('4b3b ... the emote\'s tooltip has the creature\'s name and your race in it', 'Mystic spits at the Gnome.' in t3 and '%s' not in t3 and 'brackets' in t3, t3)
check('4b4 the Abilities rows as they were', 'Venom=poison' in (ev('section(1, "Abilities")') or '') and 'War Stomp=stuns' in (ev('section(1, "Abilities")') or ''))
rt.execute('local q = MinimalUIDB.bestiary[1].q for i = #q, 4, -1 do q[i] = nil end')
check('4c the "My target" pill is gone', 'ns.Pill(top, "My target"' not in SRC and '"My target"' not in SRC.replace('(A pill "My target"', ''))

print('%d checks, %d failed' % (checks, len(fails)))
sys.exit(1 if fails else 0)
