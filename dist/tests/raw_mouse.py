# Raw mouse input kept on at login (0.1.855; Core.lua "Raw mouse input, kept on").
#
# Asked for: a macro with "/console rawMouseEnable 1" had to be clicked at
# every login. The block is run here against a stand-in for the game that
# writes down every console command and every setting written.
#
#   python dist/tests/raw_mouse.py [addon folder] [-v]
import io, os, sys
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')


def src(name):
    return io.open(os.path.join(ADDON, name), encoding='utf-8').read()


CORE, PANEL = src('Core.lua'), src('Panel.lua')
BLOCK = CORE[CORE.index('-- ── Raw mouse input, kept on'):] if '-- ── Raw mouse input, kept on' in CORE else ''

n, fails = [0], []


def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' (' + str(extra) + ')') if extra != '' and not ok else ''))


HEAD = r'''
EXEC, SETS, PRINTS, LATER, EVENTS = {}, {}, {}, {}, {}
CVARS = { rawMouseEnable = "1" }
MinimalUIDB = {}
ns = { commands = {}, version = "0.1.855" }
function ns:Print(m) PRINTS[#PRINTS + 1] = m end
C_CVar = {
  GetCVar = function(k) return CVARS[k] end,
  SetCVar = function(k, v) SETS[#SETS + 1] = k .. "=" .. tostring(v) CVARS[k] = tostring(v) return true end,
}
function ConsoleExec(c) EXEC[#EXEC + 1] = c return true end
function CreateFrame()
  local f = { scripts = {} }
  function f:RegisterEvent(e) EVENTS[e] = EVENTS[e] or {} table.insert(EVENTS[e], self) end
  function f:SetScript(s, fn) self.scripts[s] = fn end
  return f
end
C_Timer = { After = function(t, fn) LATER[#LATER + 1] = { t = t, fn = fn } end }
function later() local l = LATER LATER = {} for _, e in ipairs(l) do e.fn() end end
function enter() for _, f in ipairs(EVENTS.PLAYER_ENTERING_WORLD or {}) do f.scripts.OnEvent(f, "PLAYER_ENTERING_WORLD") end end
function clear() EXEC, SETS, PRINTS = {}, {}, {} end
'''


def game(extra=''):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(HEAD)
    lua.execute(extra)
    lua.execute(BLOCK)
    return lua


def said(lua):
    return [lua.eval('EXEC[%d]' % i) for i in range(1, lua.eval('#EXEC') + 1)]


check('0 the block is in Core.lua', BLOCK != '')
lua = game('CVARS.rawMouseEnable = "0"')
lua.execute('enter() later()')
check('1 no switch set and the game\'s own setting off: nothing is said to the game at login', said(lua) == [] and lua.eval('#SETS') == 0, said(lua))
check('1b and the record says why, once a session', lua.eval('#MinimalUIDB.rawmouse') == 1 and 'reads 0: nothing asked' in lua.eval('MinimalUIDB.rawmouse[1]'), lua.eval('MinimalUIDB.rawmouse[1]'))
lua.execute('enter() later() enter()')
check('1c not once per loading screen', lua.eval('#MinimalUIDB.rawmouse') == 1)
# the report: the switch was never set, the game's own setting reads on, the macro had to be clicked all the same
lua0 = game()
lua0.execute('enter()')
check('1d NO SWITCH SET and the game\'s own setting reads on: the command is given at login all the same', said(lua0) == ['rawMouseEnable 1'], said(lua0))
check('1e on record as the game\'s own setting\'s doing', 'entering the world, by the game\'s own setting: read 1 before' in lua0.eval('MinimalUIDB.rawmouse[1]'), lua0.eval('MinimalUIDB.rawmouse[1]'))
lua0.execute('later()')
check('1f and again three and ten seconds on', said(lua0) == ['rawMouseEnable 1'] * 3, said(lua0))
check('1g nothing of ours is written for it: the switch stays unset', lua0.eval('MinimalUIDB.rawMouse') is None)
lua0.execute('clear() ns.commands.rawmouse("")')
check('1h asked how it stands: on, as the game\'s own setting says', 'on (as the game\'s own setting says)' in lua0.eval('PRINTS[1]'), lua0.eval('PRINTS[1]'))
lua0.execute('clear() ns.commands.rawmouse("off") enter() later()')
check('1i asked not to: kept as a no, and nothing is said at login though the game\'s setting reads on', lua0.eval('MinimalUIDB.rawMouse') is False and said(lua0) == [], said(lua0))
lua.execute('ns.commands.rawmouse("on")')
check('2 /men rawmouse on: the macro\'s own command, at once, and kept for every character',
      said(lua) == ['rawMouseEnable 1'] and lua.eval('MinimalUIDB.rawMouse') is True and lua.eval('#PRINTS') == 1, said(lua))
check('2b and the player is told it is on', 'on at every login' in lua.eval('PRINTS[1]'))
lua.execute('clear() enter()')
check('3 at login: the command as the world is entered', said(lua) == ['rawMouseEnable 1'], said(lua))
check('3b and two more asked for, three and ten seconds on', lua.eval('#LATER') == 2 and lua.eval('LATER[1].t') == 3 and lua.eval('LATER[2].t') == 10)
lua.execute('later()')
check('3c which are given', said(lua) == ['rawMouseEnable 1'] * 3 and lua.eval('#PRINTS') == 0, said(lua))
check('3d the setting is not written while the console takes the command', lua.eval('#SETS') == 0)
lua.execute('clear() enter() ns.commands.rawmouse("off") later()')
check('4 switched off within the three seconds: the later ones are not given', said(lua) == ['rawMouseEnable 1'], said(lua))
check('4b off: kept as a no, the game\'s setting untouched, and said so',
      lua.eval('MinimalUIDB.rawMouse') is False and lua.eval('#SETS') == 0 and 'left as it is' in lua.eval('PRINTS[1]'))
lua.execute('clear() enter() later()')
check('4c and nothing at the next login', said(lua) == [])
lua.execute('clear() ns.commands.rawmouse("")')
check('5 /men rawmouse alone: says whether it is on and what the game\'s setting reads, changes nothing',
      said(lua) == [] and lua.eval('#PRINTS') == 1 and 'off' in lua.eval('PRINTS[1]') and 'reads 0' in lua.eval('PRINTS[1]'), lua.eval('PRINTS[1]'))
lua.execute('clear() ns.commands.rawmouse("ON  ")')
check('5b a word that is neither changes nothing', lua.eval('MinimalUIDB.rawMouse') is False and said(lua) == [])

# the record
lua = game('CVARS.rawMouseEnable = "0"')
lua.execute('ns.RawMouse.Set(true) for i = 1, 6 do enter() later() end')
rec = [lua.eval('MinimalUIDB.rawmouse[%d]' % i) for i in range(1, lua.eval('#MinimalUIDB.rawmouse') + 1)]
check('6 on record: the last eight askings and no more', len(rec) == 8, len(rec))
check('6b each with the version, when, what the setting read before, how, and whether it was taken',
      rec[-1].startswith('0.1.855 10 seconds on: read 0 before; the console\'s command, taken'), rec[-1])
check('6c and an asking at login is told from the later ones', 'entering the world: read' in rec[-3] and rec[-2].startswith('0.1.855 3 seconds on'), rec[-3])

# games that lack the console's command, or refuse it
lua = game('ConsoleExec = nil')
lua.execute('ns.RawMouse.Set(true)')
check('7 no console command here: the setting is written instead', lua.eval('SETS[1]') == 'rawMouseEnable=1' and 'on at every login' in lua.eval('PRINTS[1]'))
lua = game('function ConsoleExec() return false end')
lua.execute('ns.RawMouse.Set(true)')
check('7b the console answers no: the setting is written', lua.eval('SETS[1]') == 'rawMouseEnable=1')
lua = game('function ConsoleExec() error("not from here") end')
lua.execute('ns.RawMouse.Set(true)')
check('7c the console raises: no error of ours, the setting is written', lua.eval('SETS[1]') == 'rawMouseEnable=1')
lua = game('ConsoleExec = nil C_CVar.SetCVar = function() error("no") end')
lua.execute('R1 = ns.RawMouse.Apply("a try") ns.RawMouse.Set(true)')
check('7d neither is taken: no error, said, on record',
      lua.eval('R1') is False and 'would not take' in lua.eval('PRINTS[1]') and 'NOT taken' in lua.eval('MinimalUIDB.rawmouse[1]'))
lua = game('ConsoleExec = nil C_CVar = nil SetCVar = nil GetCVar = nil')
lua.execute('R1 = ns.RawMouse.Apply("a try") R2 = ns.RawMouse.Read()')
check('7e a game with none of it: no error', lua.eval('R1') is False and lua.eval('R2') is None)
lua = game('MinimalUIDB = nil')
lua.execute('enter() later() ns.RawMouse.Set(true)')
check('8 no saved settings yet: nothing is done, no error', said(lua) == [])

# the settings panel and the help
check('9 a switch on the General page, with words to find it by and a help line',
      '{ "Raw mouse input at every login", kind = "switch"' in PANEL
      and '["Raw mouse input at every login"] = "rawmouse' in PANEL
      and '"/men rawmouse [on | off]' in PANEL)
i = PANEL.index('{ "Raw mouse input at every login", kind = "switch"')
item = PANEL[i:PANEL.index('} },', i)].rstrip().rstrip(',')
lua = game('CVARS.rawMouseEnable = "0"')
lua.execute('ITEM = ' + item)
check('9b the switch reads off, a click turns it on, another off', lua.eval('ITEM.get()') is False)
lua.execute('ITEM.set()')
check('9c on', lua.eval('ITEM.get()') is True and said(lua) == ['rawMouseEnable 1'])
lua.execute('ITEM.set()')
check('9d off', lua.eval('ITEM.get()') is False)
lua = game()
lua.execute('ITEM = ' + item)
check('9f never set, the game\'s own setting on: the switch reads on, and a click turns it off for good', lua.eval('ITEM.get()') is True)
lua.execute('ITEM.set()')
check('9g off', lua.eval('ITEM.get()') is False and lua.eval('MinimalUIDB.rawMouse') is False)
note = lua.eval('ITEM.note')
check('9e its note is one short line', len(note) <= 60, len(note))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
