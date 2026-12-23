"""What took control of you, and the words of three marks (0.1.884).

In a fight the game hides every fact of a loss of control but its priority
(207 of 207 in the saved record): it is kept as "UNKNOWN". One still on you
as the fight ends is asked about again. The block out of Bestiary.lua is run
against a stand-in whose facts are hidden while FIGHT is set.

usage: python bestiary_control.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Bestiary.lua'), encoding='utf-8').read()

fails, checks = [], 0
def check(what, ok, got=None):
    global checks
    checks += 1
    if not ok:
        fails.append(what)
        print('  FAIL', what, '' if got is None else '-> ' + repr(got))

a = SRC.index('-- Stuns, fears and the like (0.1.588)')
b = SRC.index('-- Health, worked out.')
rt = L.LuaRuntime(unpack_returned_tuples=True)
rt.execute(r'''
HID = setmetatable({}, { __mode = "k" })
function hide(v) local h = {} HID[h] = v return h end
function secret(v) return HID[v] ~= nil end
DIAG, BOOK, CHANGED, FIGHT, ON, TARGET, CAN = {}, { [7] = { n = "Kodo" } }, 0, false, {}, 7, true
C_LossOfControl = {
  GetActiveLossOfControlDataCount = function() return #ON end,
  GetActiveLossOfControlData = function(i)
    local d = ON[i]
    if not d then return nil end
    if not FIGHT then return d end
    local h = {}
    for k, v in pairs(d) do h[k] = (k == "priority") and v or hide(v) end
    return h
  end,
}
C_Spell = { GetSpellName = function(id) return ({ [100] = "War Stomp", [200] = "Net" })[id] end }
function UnitCanAttack() return CAN end
function cc(id) local t = {} for n, k in pairs(BOOK[id].cc or {}) do t[#t + 1] = n .. "=" .. k end table.sort(t) return table.concat(t, ",") end
''')
HEAD = r'''
local B = {}
local function str(v) return type(v) == "string" and v ~= "" end
local function plain(v) return type(v) == "number" and not secret(v) end
local function isTrue(v) return v == true end
local function call(f, ...) if type(f) ~= "function" then return nil end local ok, x, y = pcall(f, ...) if ok then return x, y end end
local function count(t) local n = 0 for _ in pairs(t) do n = n + 1 end return n end
local function record(id) return BOOK[id] end
local function changed() CHANGED = CHANGED + 1 end
local function diag(key, what) DIAG[what] = (DIAG[what] or 0) + 1 end
local function npcID() return TARGET end
'''
rt.eval('function(src) local f, e = loadstring(src, "control"); if not f then error(e) end; return f end')(
    HEAD + SRC[a:b] + '\n_G.NOTE, _G.WAIT, _G.CREDIT = noteControl, controlWait, creditControl\n')()
ev, ex = rt.eval, rt.execute

print('1. in a fight, and as it ends')
ex('ON = { { locType = "STUN", spellID = 100, displayText = "Stunned", priority = 5 } }; FIGHT = true; NOTE()')
check('1a in a fight the kind and the spell are hidden: kept as not known', ev('cc(7)') == '?=UNKNOWN' and ev('DIAG["kind hidden"]') == 1 and ev('DIAG["got UNKNOWN"]') == 1, ev('cc(7)'))
check('1b ... what could be read is counted', ev('DIAG["priority readable"]') == 1 and ev('DIAG["spellID hidden"]') == 1)
ex('NOTE(true)')
check('1c asked again while it is still hidden: nothing more written, and said so', ev('cc(7)') == '?=UNKNOWN' and ev('DIAG["after the fight: kind still hidden"]') == 1
      and ev('DIAG["got UNKNOWN"]') == 1 and ev('DIAG["priority readable"]') == 1 and ev('#WAIT') == 0)
ex('FIGHT = false; C0 = CHANGED; NOTE(true)')
check('1d still on you as the fight ends, and told now: the kind and the spell take the place of the unknown one',
      ev('cc(7)') == 'War Stomp=STUN' and ev('DIAG["after the fight: got STUN"]') == 1 and ev('BOOK[7].c["War Stomp"]') == 100 and ev('CHANGED') > ev('C0'), ev('cc(7)'))
ex('C0 = CHANGED; NOTE(true)')
check('1e asked twice: written once', ev('cc(7)') == 'War Stomp=STUN' and ev('CHANGED') == ev('C0'))
ex('ON = {}; D0 = 0 for _ in pairs(DIAG) do D0 = D0 + 1 end; NOTE(true); D1 = 0 for _ in pairs(DIAG) do D1 = D1 + 1 end')
check('1f nothing left on you at a fight\x27s end (the usual thing): nothing written, nothing counted', ev('D0 == D1') and ev('cc(7)') == 'War Stomp=STUN')
ex('C_LossOfControl.GetActiveLossOfControlDataCount = nil; NOTE(true)')
check('1g a game that gives no count: still nothing counted at a fight\x27s end', ev('DIAG["nothing given"]') is None)
ex('NOTE()')
check('1h ... in a fight that is counted, as before', ev('DIAG["nothing given"]') == 1)
ex('C_LossOfControl.GetActiveLossOfControlDataCount = function() return #ON end')

print('2. whose it was')
ex('BOOK[8] = { n = "Spider" }; TARGET, CAN = nil, false; ON = { { locType = "ROOT", spellID = 200, displayText = "Rooted", priority = 3 } }; NOTE(true)')
check('2a no enemy targeted as the fight ends: it waits for the fight\x27s one kill', ev('#WAIT') == 1 and ev('WAIT[1].name') == 'Net' and ev('WAIT[1].kind') == 'ROOT' and ev('BOOK[8].cc') is None)
ex('CREDIT(8, WAIT[1].name, WAIT[1].kind, WAIT[1].sid)')
check('2b ... and is that one\x27s', ev('cc(8)') == 'Net=ROOT')
ex('BOOK[9] = { n = "Bear", cc = { ["?"] = "UNKNOWN" } }; CREDIT(9, "?", "UNKNOWN")')
check('2c a second unknown adds nothing', ev('cc(9)') == '?=UNKNOWN')
ex('CREDIT(9, "Maul", "STUN", 300)')
check('2d a named one learned later takes the unknown one\x27s place', ev('cc(9)') == 'Maul=STUN')
ex('ON = { { locType = "FEAR", spellID = 999, displayText = "Feared", priority = 4 } }; TARGET, CAN = 9, true; NOTE(true)')
check('2e a spell the game has no name for: the game\x27s own word for it', ev('cc(9)') == 'Feared=FEAR,Maul=STUN', ev('cc(9)'))

ex('BOOK[10] = { n = "Ogre", cc = { ["War Stomp"] = "UNKNOWN" } }; CREDIT(10, "War Stomp", "STUN", 100)')
check('2f a spell known by name whose kind was not: the kind learned later is written', ev('cc(10)') == 'War Stomp=STUN', ev('cc(10)'))
ex('CREDIT(10, "War Stomp", "UNKNOWN", 100)')
check('2g ... and a later unknown does not take it away', ev('cc(10)') == 'War Stomp=STUN')

print('3. the words')
check('3a the second look is asked for as a fight ends, twice, before the kills are settled',
      'pcall(noteControl, true)\n            C_Timer.After(0.3, function() pcall(noteControl, true) end)' in SRC
      and SRC.index('pcall(noteControl, true)') < SRC.index('pcall(fightEnd, kills, 1)'))
check('3b a disable\x27s mark no longer speaks of what the game says', 'does not say which in a fight' not in SRC
      and '"Can stun you, knock you down or otherwise take control of your character" .. (name ~= "?" and (" with " .. name) or "")\n                .. ".")' in SRC)
check('3c no "tougher than its level says" anywhere', 'than its level' not in SRC and 'tougher' not in SRC)
check('3d an elite\x27s and a boss\x27s marks are their names alone, no sentence under them',
      'ELITE_WORDS' not in SRC and 'BOSS_WORDS' not in SRC and 'hardened foe' not in SRC and 'master of its domain' not in SRC
      and 'add("micro_skull.tga", ELITE, "Boss")' in SRC and SRC.count('add("micro_achievement.tga", ELITE, "Elite")') == 1
      and 'add("micro_achievement.tga", ELITE, RANK[rk] or "Elite")' in SRC)
check('3e likely tameable: the family, and no more', '"Likely tameable", "A beast of the " .. r.f .. " family.")' in SRC and 'only a hunter is told' not in SRC)

print('%d checks, %d failed' % (checks, len(fails)))
sys.exit(1 if fails else 0)
