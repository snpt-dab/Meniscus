"""The numerals-only typeface's check at login, tried outside the game.

Nameplates.lua draws a combat log line as its amount in a typeface of ours
whose only ink is the numerals. Before using it the addon measures each make
of the file in the game. On 2026-12-22 a session's record read every later
make exactly as the first make had measured, and a card came up asking the
player a question: one string had been given every make in turn, the game
would not take three of them that session, and the string was measured in the
typeface it still had. This plays that session (and its neighbours) at the
real Nameplates.lua, loaded whole into mock.lua.

    PYTHONPATH=<folder with lupa> python dist/tests/digit_check.py [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..')
MOCK = io.open(os.path.join(HERE, 'mock.lua'), encoding='utf-8').read()
SRC = io.open(os.path.join(ADDON, 'Nameplates.lua'), encoding='utf-8').read()

fails, checks = [], 0


def check(name, ok, got=None):
    global checks
    checks += 1
    if not ok:
        fails.append(name)
        print('FAIL', name, '' if got is None else '| got: ' + str(got)[:400])


def session(knobs, seconds):
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(MOCK)
    rt.execute('PLAIN_BRACKET = true')      # the game as measured: a blank bracket is not wide
    rt.execute(knobs)
    load = rt.eval('function(src, name) local f, e = loadstring(src, name); if not f then error(e) end; return f end')
    rt.globals()['__chunk'] = load(SRC, 'Nameplates.lua')
    rt.execute('__chunk("Meniscus", ns)')
    rt.execute('ns.modules.Nameplates:OnInit({ enabled = true, numbersMode = "ours" }) fire("PLAYER_ENTERING_WORLD") run(%d)' % seconds)
    face = rt.eval('MinimalUIDB.digitface') or ''
    fail = rt.eval('MinimalUIDB.digitfail')
    fail = [fail[i] for i in range(1, len(fail) + 1)] if fail is not None else []
    texts = rt.eval('(function() local o = {} for i = 1, #LOG do o[#o + 1] = tostring(LOG[i].text) end return table.concat(o, "\\n") end)()')
    return face, fail, texts


def card(texts):
    return 'Line A' in texts or 'a test for the combat numbers' in texts


LATER = 'path:find("%-[rqp]%.ttf$")'

# A. An ordinary session: every file taken.
face, fail, texts = session('', 20)
check('A1 the first make that measures right is in use', 'In use: digits-manrope-r.ttf outlined.' in face, face)
check('A2 at the first try', ', try 1,' in face, face)
check('A3 a blank bracket is not taken for a wide one', 'first outlined: 24.0 / 24.0 / 48.0, one bracket 0.0, two 0.0 |' in face and '-p plain: 24.0 / 24.0 / 48.0, one bracket 0.0, two 0.0,' in face, face)
check('A4 nothing on file about a failure', fail == [], fail)
check('A5 no card', not card(texts))

# B. The session of 2026-12-22: the three later makes are not taken, all session long.
face, fail, texts = session('FONT_REFUSED = function(path) return %s end' % LATER, 260)
check('B1 none in use', 'None good: not in use.' in face and 'In use' not in face, face)
check('B2 each make not taken says so', face.count('would not load (the game answered no)') == 6, face)
check('B3 no make not taken is given a width', not any(('%s %s: 2' % (m, o)) in face for m in ('-r', '-q', '-p') for o in ('outlined', 'plain')), face)
check('B4 the first make is measured as itself', 'first outlined: 24.0 / 24.0 / 48.0, one bracket 0.0, two 0.0 |' in face, face)
check('B5 tried for three minutes: thirteen tries', ', try 13,' in face, face)
check('B6 NO CARD asks the player anything', not card(texts), [t for t in texts.split('\n') if 'Line' in t or 'test' in t])
check('B7 the session keeps one line of it', len(fail) == 1, fail)
check('B8 the line says how many would not load, and that it was the last try',
      len(fail) == 1 and '6 of 8 would not load, the last try:' in fail[0] and '-r outlined: would not load' in fail[0], fail)

# C. Not taken for the first forty seconds, then taken.
face, fail, texts = session('FONT_REFUSED = function(path) return GetTime() < 1040 and %s end' % LATER, 120)
check('C1 in use once the game takes it', 'In use: digits-manrope-r.ttf outlined.' in face, face)
check('C2 at the seventh try (1.5 s, four more 3 s apart, then 15 s apart)', ', try 7,' in face, face)
check('C3 the failing line is kept, with the try that came good', len(fail) == 1 and '6 of 8 would not load:' in fail[0] and 'THEN GOOD: try 7 at ' in fail[0]
      and fail[0].endswith('digits-manrope-r.ttf outlined'), fail)
check('C4 no card', not card(texts))
face2, fail2, _ = session('FONT_REFUSED = function(path) return GetTime() < 1040 and %s end' % LATER, 30)
check('C5 still trying at half a minute', 'None good yet: trying again.' in face2 and len(fail2) == 1 and 'THEN GOOD' not in fail2[0] and 'the last try' not in fail2[0], (face2, fail2))

# D. One make is never taken: the next that measures right is used, at once.
face, fail, texts = session('FONT_REFUSED = function(path) return path:find("%-r%.ttf$") end', 20)
check('D1 the next make is in use', 'In use: digits-manrope-q.ttf outlined.' in face and ', try 1,' in face, face)
check('D2 the make not taken says so', face.count('would not load') == 2 and '-r outlined: would not load' in face and '-r plain: would not load' in face, face)
check('D3 nothing kept about a failure', fail == [], fail)

# E. A game whose SetFont answers nothing.
face, fail, texts = session('FONT_SILENT = true', 20)
check('E1 in use all the same', 'In use: digits-manrope-r.ttf outlined.' in face, face)

# F. A game that raises at a file.
face, fail, texts = session('FONT_REFUSED = function(path) return path:find("%-r%.ttf$") and "raise" end', 20)
check('F1 said, and the next make used', '-r outlined: would not load (the game raised at it)' in face and 'In use: digits-manrope-q.ttf outlined.' in face, face)

# G. Every file taken and none measures right (blank letters with a width).
face, fail, texts = session('BROKEN_FONT = true', 260)
check('G1 none in use, no card', 'None good: not in use.' in face and not card(texts), face)
check('G2 on file: none refused', len(fail) == 1 and '0 of 8 would not load, the last try:' in fail[0], fail)

# H. Six sessions are kept, no more; older lines are not written over.
face, fail, texts = session('MinimalUIDB.digitfail = { "a", "b", "c", "d", "e", "f" } FONT_REFUSED = function(path) return %s end' % LATER, 260)
check('H1 six lines, the oldest gone, ours last', len(fail) == 6 and fail[0] == 'b' and fail[4] == 'f' and 'would not load' in fail[5], fail)

# J. A game that says nothing either way and does not take the three files:
# a make's string has no typeface then, and is not measured in another's.
face, fail, texts = session('FONT_SILENT = true FONT_REFUSED = function(path) return %s end' % LATER, 260)
check('J1 each says it has no typeface, none is measured', face.count('would not load (no typeface on the string after)') == 6
      and 'None good: not in use.' in face and not card(texts), face)

# I. In the source: the card and the one shared string are gone.
check('I1 no card left in Nameplates.lua', 'colourTest' not in SRC and 'Line A' not in SRC and 'colourCard' not in SRC)
check('I2 no string shared between makes', 'host.digitProbe ' not in SRC and 'host.digitWrap' not in SRC)

print('%d checks, %d failed' % (checks, len(fails)))
sys.exit(1 if fails else 0)
