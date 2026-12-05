"""Which blessing Quick Buff asks for (QuickBuff.lua, "WHAT YOU PUT ON SOMEONE IS WHAT IS KEPT ON THEM").

Reported 2026-12-04: "i cast Blessing of Wisdom on myself and it is reminding
me to cast Blessing of Might with my quickbuff."

The pill went by a table alone (a paladin gets Might) and never looked at
what the player had put on someone. The rule now: a blessing of yours on
someone is your choice for them; it is the one asked for again as it runs
low and after it has gone (you: kept in the saved file; others: for the
session), and nothing else is asked for over it.

The scan of QuickBuff.lua (everything from LONG_BUFF down to the button) is
run against a stand-in for the game: units with auras that have a caster, a
length and a time left; auras asked for by name and by place, with the
PLAYER filter as the game's notes give it. The old code fails.

    PYTHONPATH=<folder with lupa> python dist/tests/bless_choice.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
SRC = io.open(os.path.join(ADDON, 'QuickBuff.lua'), encoding='utf-8').read()
CHUNK = SRC[SRC.index('local LONG_BUFF = 300'):SRC.index('-- ── Button ─')]

n, fails = [0], []
def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' | got ' + str(got)))

HEAD = r'''
NOW = 1000
HIDDEN = {}
function issecretvalue(v) return v == HIDDEN end
function GetTime() return NOW end
function wipe(t) for k in pairs(t) do t[k] = nil end return t end
MinimalUIDB = MinimalUIDB or {}
PRINTED = {}
ns = {}
function ns:Print(s) PRINTED[#PRINTED + 1] = s end
function ns:CharKey() return "me-realm" end
QB = { db = { refresh = 2, groupMin = 3, skip = {} } }
MEDIA = "M/"

-- spells: name -> number, rank; KNOWN[name] = false takes one away
SPELLS = {
  ["Blessing of Might"] = { id = 103, rank = 3 }, ["Blessing of Wisdom"] = { id = 203, rank = 3 },
  ["Blessing of Kings"] = { id = 301, rank = 1 }, ["Blessing of Freedom"] = { id = 401, rank = 1 },
  ["Greater Blessing of Wisdom"] = { id = 501, rank = 1 },
  ["Power Word: Fortitude"] = { id = 601, rank = 1 },
}
RANKS = { [101] = 1, [103] = 3, [201] = 1, [203] = 3, [301] = 1, [401] = 1, [501] = 1, [601] = 1 }
KNOWN = {}
C_Spell = {
  GetSpellInfo = function(name)
    if type(name) == "number" then return { spellID = name, iconID = 1, maxRange = 30 } end -- (a number is a spell's number)
    local s = SPELLS[name]
    if s and KNOWN[name] ~= false then return { spellID = s.id, iconID = s.id + 9000, maxRange = 30 } end
  end,
  GetSpellSubtext = function(id) return RANKS[id] and ("Rank " .. RANKS[id]) or nil end,
  IsSpellPassive = function() return false end,
  IsSpellInRange = function() return true end,
  IsSpellUsable = function() return true end,
}
C_SpellBook = { IsSpellKnown = function() return true end }

-- units
UNITS = { player = { class = "PALADIN", guid = "G-me", auras = {} } }
ROLE, FAR = {}, {}
function UnitExists(u) return UNITS[u] ~= nil end
function UnitIsVisible() return true end
function UnitIsConnected() return true end
function UnitIsDeadOrGhost() return false end
function UnitAffectingCombat() return false end
function UnitInRange() return true, true end
function UnitDistanceSquared(u) return FAR[u] and 10000 or 4, true end
function IsInRaid() return false end
function GetNumGroupMembers() return 1 end
function GetRaidRosterInfo() end
function UnitIsUnit(a, b) return a == b end
function UnitGroupRolesAssigned(u) return ROLE[u] or "NONE" end
function UnitPowerType() return 0 end
function UnitLevel() return 40 end
function UnitClass(u) local c = UNITS[u] and UNITS[u].class return c, c end
function UnitGUID(u) return UNITS[u] and UNITS[u].guid end
function UnitName(u) return u end
function GetInventoryItemLink() return nil end

-- auras. by = who cast it ("player" is you). The game's PLAYER filter gives
-- only yours; FILTER_IGNORED plays a game that hands over everyone's;
-- NO_FIELD one that does not say whose an aura is.
FILTER_IGNORED, NO_FIELD, RAISES = false, false, false
ASKED_PLAYER = 0
local function data(a)
  local mine = a.by == "player"
  if NO_FIELD then mine = nil end
  return { name = a.name, spellId = a.id or (SPELLS[a.name] and SPELLS[a.name].id),
           duration = a.hidden and HIDDEN or a.dur, expirationTime = a.hidden and HIDDEN or (a.dur == 0 and 0 or NOW + a.left),
           isFromPlayerOrPlayerPet = mine }
end
C_UnitAuras = {
  GetAuraDataBySpellName = function(u, name)
    for _, a in ipairs(UNITS[u] and UNITS[u].auras or {}) do if a.name == name then return data(a) end end
  end,
  GetAuraDataByIndex = function(u, i, filter)
    if RAISES then error("no such filter") end
    local only = filter:find("PLAYER", 1, true) and not FILTER_IGNORED
    if filter:find("PLAYER", 1, true) then ASKED_PLAYER = ASKED_PLAYER + 1 end
    local k = 0
    for _, a in ipairs(UNITS[u] and UNITS[u].auras or {}) do
      if not only or a.by == "player" then
        k = k + 1
        if k == i then return data(a) end
      end
    end
  end,
}
-- helpers for the scenarios
function put(u, name, by, left, dur, id)
  local t = UNITS[u].auras
  for i = #t, 1, -1 do if t[i].name == name then table.remove(t, i) end end
  t[#t + 1] = { name = name, by = by or "player", left = left or 500, dur = dur or 600, id = id }
end
function off(u, name)
  local t = UNITS[u].auras
  for i = #t, 1, -1 do if not name or t[i].name == name then table.remove(t, i) end end
end
function join(u, class, guid) UNITS[u] = { class = class, guid = guid, auras = {} } end
function kept() return type(MinimalUIDB.blessKeep) == "table" and MinimalUIDB.blessKeep["me-realm"] or nil end
function diag(what) return MinimalUIDB.blessdiag and MinimalUIDB.blessdiag[what] or 0 end
function said(part)
  local c = 0
  for _, s in ipairs(PRINTED) do if s:find(part, 1, true) then c = c + 1 end end
  return c
end
'''

TAIL = r'''
function SCAN()
  scan()
  return nextCast and nextCast.spell or nil, nextCast and nextCast.unit or nil, count
end
BOUNCED = bounced
'''


def world(pre=''):
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(HEAD)
    if pre:
        rt.execute(pre)
    rt.execute(CHUNK + TAIL)
    return rt


def scan(rt):
    r = rt.eval('SCAN()')
    return (r[0], r[1], r[2]) if isinstance(r, tuple) else (r, None, 0)


def offered(rt):
    return scan(rt)[0], scan(rt)[1]


# ── 1. You, alone ──────────────────────────────────────────────────────────
rt = world()
check('1a nothing on you: the table speaks (Might)', offered(rt) == ('Blessing of Might', 'player'), offered(rt))

rt.execute('put("player", "Blessing of Wisdom", "player", 500, 600)')
check('1b THE REPORT: your own Wisdom on you, nothing is asked for', offered(rt) == (None, None), offered(rt))
check('1c and it is kept as your choice', rt.eval('kept()') == 'Blessing of Wisdom')
check('1d said once, by name', rt.eval('said("Quick Buff will keep Blessing of Wisdom on you")') == 1, rt.eval('#PRINTED'))
for _ in range(20):
    scan(rt)
check('1e not said again at later looks', rt.eval('#PRINTED') == 1, rt.eval('#PRINTED'))
check('1f written down once', rt.eval('diag("kept on you: Blessing of Wisdom")') == 1)

rt.execute('put("player", "Blessing of Wisdom", "player", 60, 600)')
check('1g running low: Wisdom is asked for, not Might', offered(rt) == ('Blessing of Wisdom', 'player'), offered(rt))
check('1h and it counts as one thing to cast', scan(rt)[2] == 1, scan(rt)[2])
rt.execute('put("player", "Blessing of Wisdom", "player", 121, 600)')
check('1i just over the time to ask: nothing', offered(rt) == (None, None), offered(rt))

rt.execute('off("player")')
check('1j gone (run out, or a death): Wisdom is asked for', offered(rt) == ('Blessing of Wisdom', 'player'), offered(rt))

# a new session: the saved file is all that is left
saved = rt.eval('kept()')
rt2 = world('MinimalUIDB = { blessKeep = { ["me-realm"] = "%s" } }' % saved)
check('1k after a reload with nothing on you: still Wisdom', offered(rt2) == ('Blessing of Wisdom', 'player'), offered(rt2))
check('1l and nothing is said about it', rt2.eval('#PRINTED') == 0)

# changing your mind is casting the other one
rt.execute('put("player", "Blessing of Might", "player", 590, 600)')
check('1m Might cast on yourself: nothing asked for', offered(rt) == (None, None), offered(rt))
check('1n the choice is Might now', rt.eval('kept()') == 'Blessing of Might')
check('1o said, once', rt.eval('said("Quick Buff will keep Blessing of Might on you")') == 1)
rt.execute('off("player")')
check('1p gone: Might', offered(rt) == ('Blessing of Might', 'player'), offered(rt))

rt = world()
rt.execute('put("player", "Blessing of Might", "player", 500, 600)')
scan(rt)
check('1q the table\'s own blessing seen on you: kept, with nothing said', rt.eval('#PRINTED') == 0 and rt.eval('kept()') == 'Blessing of Might')

# ── 2. Someone else's blessing is not your choice ──────────────────────────
rt = world()
rt.execute('put("player", "Blessing of Wisdom", "party1", 500, 600)')
check('2a another paladin\'s Wisdom on you: yours is still asked for (Might)', offered(rt) == ('Blessing of Might', 'player'), offered(rt))
check('2b and nothing is kept', rt.eval('kept()') is None)
rt.execute('off("player"); put("player", "Blessing of Might", "party1", 500, 600)')
check('2c another paladin\'s Might on you: covered, as before', offered(rt) == (None, None), offered(rt))
rt.execute('put("player", "Blessing of Wisdom", "player", 500, 600)')
check('2d yours and theirs: nothing', offered(rt) == (None, None), offered(rt))

# ── 3. The group ───────────────────────────────────────────────────────────
rt = world()
rt.execute('join("party1", "DRUID", "G-a"); join("party2", "DRUID", "G-b"); put("player", "Blessing of Might")')
check('3a two druids with nothing: the table (Might), the first of two', scan(rt) == ('Blessing of Might', 'party1', 2), scan(rt))
rt.execute('put("party1", "Blessing of Wisdom", "player", 500, 600)')
check('3b your Wisdom on the first: only the second is asked for', scan(rt) == ('Blessing of Might', 'party2', 1), scan(rt))
rt.execute('put("party2", "Blessing of Might", "player", 500, 600)')
check('3c both have yours: nothing', offered(rt) == (None, None), offered(rt))
rt.execute('put("party1", "Blessing of Wisdom", "player", 30, 600)')
check('3d the first one\'s runs low: Wisdom for them', scan(rt) == ('Blessing of Wisdom', 'party1', 1), scan(rt))
rt.execute('off("party1"); off("party2")')
r = scan(rt)
check('3e both gone: Wisdom for the first (remembered)', r[:2] == ('Blessing of Wisdom', 'party1') and r[2] == 2, r)
rt.execute('put("party1", "Blessing of Wisdom", "player", 500, 600)')
check('3f and Might for the second: no one\'s choice spills onto another', scan(rt) == ('Blessing of Might', 'party2', 1), scan(rt))
check('3g nothing is said about others', rt.eval('#PRINTED') == 0, rt.eval('#PRINTED'))
check('3h nothing of theirs goes into the saved choice', rt.eval('kept()') == 'Blessing of Might')
check('3i written down by kind only', rt.eval('diag("kept on a group member: Blessing of Wisdom")') == 1)
# the place is taken by someone else
rt.execute('join("party1", "DRUID", "G-c")')
check('3j someone new in that place: the table again', scan(rt)[:2] == ('Blessing of Might', 'party1'), scan(rt))
# your own choice is yours alone
rt = world('MinimalUIDB = { blessKeep = { ["me-realm"] = "Blessing of Wisdom" } }')
rt.execute('join("party1", "PALADIN", "G-p"); put("player", "Blessing of Wisdom")')
check('3k another paladin in the group gets the table\'s, not your own choice', scan(rt)[:2] == ('Blessing of Might', 'party1'), scan(rt))
# out of reach
rt = world()
rt.execute('join("party1", "DRUID", "G-a"); put("player", "Blessing of Might"); put("party1", "Blessing of Wisdom", "player", 30, 600); FAR.party1 = true')
check('3l yours running low on someone out of reach: not asked for', offered(rt) == (None, None), offered(rt))
# a GUID that can't be read
rt = world()
rt.execute('join("party1", "DRUID", HIDDEN); put("player", "Blessing of Might"); put("party1", "Blessing of Wisdom", "player", 500, 600)')
check('3m a hidden GUID: yours on them is still respected', offered(rt) == (None, None), offered(rt))
rt.execute('off("party1")')
check('3n and with it gone the table speaks, with no error', scan(rt)[:2] == ('Blessing of Might', 'party1'), scan(rt))
# a role
rt = world()
rt.execute('join("party1", "WARRIOR", "G-t"); ROLE.party1 = "TANK"; put("player", "Blessing of Might")')
check('3o a tank with nothing: Kings, as before', scan(rt)[:2] == ('Blessing of Kings', 'party1'), scan(rt))
rt.execute('put("party1", "Blessing of Might", "player", 500, 600)')
check('3p your Might on the tank: nothing', offered(rt) == (None, None), offered(rt))

# ── 4. Short ones, greater ones, two at once ───────────────────────────────
rt = world()
rt.execute('put("player", "Blessing of Freedom", "player", 8, 10)')
check('4a a short blessing of yours on you: nothing is asked for over it', offered(rt) == (None, None), offered(rt))
check('4b and it is no choice', rt.eval('kept()') is None)
check('4c nothing is said', rt.eval('#PRINTED') == 0)
rt.execute('off("player")')
check('4d once it has gone: the table', offered(rt) == ('Blessing of Might', 'player'), offered(rt))
rt.execute('put("player", "Blessing of Wisdom", "player", 500, 600); put("player", "Blessing of Freedom", "player", 3, 10)')
check('4e a short one beside your long one: nothing, and the long one is the choice',
      offered(rt) == (None, None) and rt.eval('kept()') == 'Blessing of Wisdom')

rt = world()
rt.execute('put("player", "Greater Blessing of Wisdom", "player", 800, 900)')
check('4f your greater Wisdom on you: nothing asked for', offered(rt) == (None, None), offered(rt))
check('4g kept as plain Wisdom', rt.eval('kept()') == 'Blessing of Wisdom')
rt.execute('put("player", "Greater Blessing of Wisdom", "player", 40, 900)')
check('4h running low: plain Wisdom is asked for', offered(rt) == ('Blessing of Wisdom', 'player'), offered(rt))
rt.execute('BOUNCED.player = { ["Blessing of Wisdom"] = NOW + 600 }')
check('4i the game said a stronger one is on you: not asked again', offered(rt) == (None, None), offered(rt))
rt.execute('NOW = NOW + 30; BOUNCED.player["Blessing of Wisdom"] = NOW - 1')
check('4j that word has run out: asked for again', offered(rt) == ('Blessing of Wisdom', 'player'), offered(rt))

rt = world()
rt.execute('put("player", "Blessing of Wisdom", "player", 500, 600); put("player", "Blessing of Might", "player", 500, 600)')
check('4k two long ones of yours, both fine: nothing', offered(rt) == (None, None), offered(rt))
rt.execute('put("player", "Blessing of Might", "player", 50, 600)')
check('4k2 the first of the two is the one kept', rt.eval('kept()') == 'Blessing of Wisdom', rt.eval('kept()'))
check('4l one of the two runs low: that one', offered(rt) == ('Blessing of Might', 'player'), offered(rt))

rt = world()
rt.execute('put("player", "Blessing of Wisdom", "player", 500, 600, 201)')
check('4m a weaker rank of yours than your best: the same blessing is asked for', offered(rt) == ('Blessing of Wisdom', 'player'), offered(rt))
rt = world()
rt.execute('put("player", "Blessing of Wisdom", "player", 500, 600); UNITS.player.auras[1].hidden = true')
check('4n its times hidden: taken as fine', offered(rt) == (None, None), offered(rt))
rt = world()
rt.execute('put("player", "Blessing of Wisdom", "player", 0, 0)')
check('4o one with no end: fine, and a choice', offered(rt) == (None, None) and rt.eval('kept()') == 'Blessing of Wisdom')

# ── 5. "Never offer this" and spells no longer known ───────────────────────
rt = world()
rt.execute('QB.db.skip["Blessing of Wisdom"] = true; put("player", "Blessing of Wisdom", "player", 30, 600)')
check('5a your Wisdom low, Wisdom set never to be offered: nothing (not Might either)', offered(rt) == (None, None), offered(rt))
rt.execute('off("player")')
check('5b gone: the table\'s next (Might)', offered(rt) == ('Blessing of Might', 'player'), offered(rt))
rt = world('MinimalUIDB = { blessKeep = { ["me-realm"] = "Blessing of Wisdom" } }; KNOWN = { ["Blessing of Wisdom"] = false }')
check('5c a kept choice you no longer know: the table', offered(rt) == ('Blessing of Might', 'player'), offered(rt))
rt = world('MinimalUIDB = { blessKeep = { ["me-realm"] = 7 } }')
check('5d a kept choice that is no name: the table, no error', offered(rt) == ('Blessing of Might', 'player'), offered(rt))

# ── 6. Games that answer otherwise ─────────────────────────────────────────
rt = world('FILTER_IGNORED = true')
rt.execute('put("player", "Blessing of Wisdom", "party1", 500, 600)')
check('6a a game that hands over everyone\'s auras: another\'s Wisdom is not taken for yours', offered(rt) == ('Blessing of Might', 'player'), offered(rt))
check('6b and that is written down, once', rt.eval('diag("asked for yours alone, and the game handed over one it says is not yours")') == 1)
for _ in range(5):
    scan(rt)
check('6c once a session however many looks', rt.eval('diag("asked for yours alone, and the game handed over one it says is not yours")') == 1)
rt.execute('put("player", "Blessing of Wisdom", "player", 500, 600)')
check('6d there too your own is respected', offered(rt) == (None, None), offered(rt))

rt = world('NO_FIELD = true')
rt.execute('put("player", "Blessing of Wisdom", "player", 500, 600)')
check('6e a game that does not say whose: the filter is trusted', offered(rt) == (None, None), offered(rt))
rt.execute('off("player"); put("player", "Blessing of Kings", "party1", 500, 600)')
check('6f and another\'s is not handed over, so not taken', offered(rt) == ('Blessing of Wisdom', 'player'), offered(rt))

rt = world('RAISES = true')
rt.execute('put("player", "Blessing of Wisdom", "player", 500, 600)')
check('6g a game that refuses the asking: the table as before, no error', offered(rt) == ('Blessing of Might', 'player'), offered(rt))
check('6h and the refusal is written down', rt.eval('(function() for k in pairs(MinimalUIDB.blessdiag or {}) do if k:find("raised", 1, true) then return true end end return false end)()'))

rt = world('C_UnitAuras.GetAuraDataByIndex = nil')
rt.execute('put("player", "Blessing of Wisdom", "player", 500, 600)')
check('6i a game without the call: the table as before, no error', offered(rt) == ('Blessing of Might', 'player'), offered(rt))

check('6i2 and that is no refusal: nothing written down', rt.eval('MinimalUIDB.blessdiag == nil'))

rt = world()
rt.execute('put("player", "Blessing of Wisdom", "player", 500, 600)')
scan(rt)
check('6j that the game lists your auras is written down', rt.eval('diag("the game lists auras when asked for yours alone")') == 1)

# ── 7. Other classes are left alone ────────────────────────────────────────
rt = world('UNITS.player.class = "PRIEST"')
check('7a a priest is offered Fortitude', offered(rt) == ('Power Word: Fortitude', 'player'), offered(rt))
check('7b and nobody\'s blessings are looked for', rt.eval('ASKED_PLAYER') == 0, rt.eval('ASKED_PLAYER'))
check('7c nothing is written', rt.eval('MinimalUIDB.blessdiag == nil and MinimalUIDB.blessKeep == nil'))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
