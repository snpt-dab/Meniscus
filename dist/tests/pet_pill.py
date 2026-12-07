"""The Mend Pet / Revive Pet pill's two faces, tried outside the game.

Seen in game (0.1.871): "it did not turn into a heart until i clicked it. the
dead pet frame remained with the mend pet icon and tooltip. i clicked it and
it started casting revive pet".

Extras.lua's block "Mend Pet, beside Feed Pet" is run against a small stand-in
that keeps what each state driver and the macro were given. Those are then
read the way the game reads its conditions: "dead" and "exists" ask about the
unit the condition is aimed at ("@pet"), which is your TARGET where none is
named; "pet" asks only whether you have a pet. Every pairing of pet (none,
alive, dead) and target (none, alive, dead) is gone through: which face
shows, whether the pill shows, and what a click casts must not depend on the
target.

    PYTHONPATH=<folder with lupa> python dist/tests/pet_pill.py [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Extras.lua'), encoding='utf-8').read()
BLOCK = SRC[SRC.index('local MEND_PET, REVIVE_PET = 136, 982'):SRC.index('-- ── Mail waiting')]

WORLD = r"""
PET, TARGET, FIGHT = "alive", nil, false      -- nil / "alive" / "dead"
KNOWN = { ["Mend Pet"] = 136, ["Revive Pet"] = 982 }
DRIVERS, FRAMES, EVENTS = {}, {}, {}
MinimalUIDB = {}
local DO = {}
DO.__index = function(t, k)
  if DO[k] then return DO[k] end
  return function() end
end
function DO.SetAttribute(self, k, v) self.attr[k] = v end
function DO.SetScript(self, k, fn) self.scripts[k] = fn end
function DO.CreateTexture(self) return setmetatable({ attr = {}, scripts = {} }, DO) end
function DO.RegisterEvent(self, e) EVENTS[e] = self; return true end
function DO.RegisterUnitEvent(self, e) EVENTS[e] = self; return true end
function DO.GetWidth() return 46 end
function CreateFrame(kind, name, parent)
  local f = setmetatable({ kind = kind, name = name, parent = parent, attr = {}, scripts = {} }, DO)
  FRAMES[#FRAMES + 1] = f
  if name then _G[name] = f end
  return f
end
UIParent = CreateFrame("Frame")
GameTooltip = CreateFrame("GameTooltip")
function UnitClass() return "Hunter", "HUNTER" end
function UnitExists(u) if u == "pet" then return PET ~= nil end return TARGET ~= nil end
function UnitIsDead(u) if u == "pet" then return PET == "dead" end return TARGET == "dead" end
function InCombatLockdown() return FIGHT end
function RegisterStateDriver(f, what, s) assert(what == "visibility"); DRIVERS[f] = s end
function UnregisterStateDriver(f) DRIVERS[f] = nil end
C_Spell = {
  GetSpellName = function(id) for n, i in pairs({ ["Mend Pet"] = 136, ["Revive Pet"] = 982 }) do if i == id then return n end end end,
  GetSpellInfo = function(name) return KNOWN[name] and { spellID = KNOWN[name] } or nil end,
}
C_SpellBook = { IsSpellKnown = function(id) return true end }
C_Timer = { After = function(_, fn) fn() end }
function wipe(t) for k in pairs(t) do t[k] = nil end return t end

-- The game's conditions, as it reads them.
local function unitState(u) if u == "pet" then return PET end return TARGET end
local function holds(bracket)
  local unit = "target"
  for word in bracket:gmatch("[^,]+") do
    word = word:gsub("^%s+", ""):gsub("%s+$", "")
    if word:sub(1, 1) == "@" then unit = word:sub(2)
    elseif word == "exists" then if unitState(unit) == nil then return false end
    elseif word == "dead" then if unitState(unit) ~= "dead" then return false end
    elseif word == "nodead" then if unitState(unit) == "dead" then return false end
    elseif word == "pet" then if PET == nil then return false end
    elseif word == "nopet" then if PET ~= nil then return false end
    else error("a condition this stand-in does not know: " .. word) end
  end
  return true
end
function decide(s)
  for clause in (s .. ";"):gmatch("([^;]*);") do
    local rest, any, ok = clause, false, false
    while true do
      local a, b, inner = rest:find("^%s*%[([^%]]*)%]")
      if not a then break end
      any = true
      if holds(inner) then ok = true end
      rest = rest:sub(b + 1)
    end
    if not any or ok then return (rest:gsub("^%s+", ""):gsub("%s+$", "")) end
  end
  return nil
end
function casts(btn)
  local m = btn.attr.macrotext
  return m and decide((m:gsub("^/cast%s*", ""))) or nil
end
function fire(e) local f = EVENTS[e]; f.scripts.OnEvent(f, e) end
"""

HEAD = r"""
local MEDIA = "media/"
local T = { border = { 0.3, 0.3, 0.3 }, accent = { 1, 1, 1 } }
local ns = { RoundedRect = function() return function() end end, CharKey = function() return "me" end,
             modules = { Bars = { petWell = { on = true, pill = true } } } }
local EX = { db = {} }
local call = function(f, ...) if type(f) ~= "function" then return nil end local ok, a, b = pcall(f, ...) if ok then return a, b end end
local function secret() return false end
local function num(v) return type(v) == "number" end
"""
TAIL = r"""
BUILD = buildPetMend
PILL = EX.PetPill
"""

fails = []
checks = 0
def check(ok, what):
    global checks
    checks += 1
    if not ok:
        fails.append(what)
        print('  FAIL', what)

def world(known=('Mend Pet', 'Revive Pet'), died=False, pet='alive'):
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(WORLD)
    rt.execute('KNOWN = {}')
    for k in known:
        rt.execute('KNOWN[%r] = %d' % (k, 136 if k == 'Mend Pet' else 982))
    if died:
        rt.execute('MinimalUIDB.petDied = { me = true }')
    rt.execute('PET = %s' % ('nil' if pet is None else repr(pet)))
    load = rt.eval('function(src) local f, e = loadstring(src, "pill"); if not f then error(e) end; return f end')
    load(HEAD + BLOCK + TAIL)()
    rt.execute('BUILD(); fire("PLAYER_ENTERING_WORLD")')
    rt.execute('BTN = MeniscusMendPet; MEND, REVIVE = nil, nil; for _, f in ipairs(FRAMES) do if f.parent == BTN then if not MEND then MEND = f else REVIVE = f end end end')
    return rt

def look(rt, pet, target):
    rt.execute('PET, TARGET = %s, %s' % ('nil' if pet is None else repr(pet), 'nil' if target is None else repr(target)))
    return (rt.eval('DRIVERS[BTN] and decide(DRIVERS[BTN])'), rt.eval('DRIVERS[MEND] and decide(DRIVERS[MEND])'),
            rt.eval('DRIVERS[REVIVE] and decide(DRIVERS[REVIVE])'), rt.eval('casts(BTN)'))

TARGETS = (None, 'alive', 'dead')

# 1. both spells known, the pet alive when the pill was set up (then it lives or dies in a fight)
print('1. both spells known')
rt = world()
for t in TARGETS:
    pill, mend, rev, cast = look(rt, 'alive', t)
    check(pill == 'show' and mend == 'show' and rev == 'hide', 'a living pet, target %s: the crosses (%s %s %s)' % (t, pill, mend, rev))
    check(cast == 'Mend Pet', 'a living pet, target %s: a click mends (%s)' % (t, cast))
    pill, mend, rev, cast = look(rt, 'dead', t)
    check(pill == 'show' and mend == 'hide' and rev == 'show', 'THE REPORT: a dead pet, target %s: the heart (%s %s %s)' % (t, pill, mend, rev))
    check(cast == 'Revive Pet', 'a dead pet, target %s: a click revives (%s)' % (t, cast))
    pill, mend, rev, cast = look(rt, None, t)
    check(pill == 'hide', 'no pet and none seen dead, target %s: no pill (%s)' % (t, pill))

# 2. the pet was last seen dead (its body has gone): the pill stays, as the heart
print('2. the pet last seen dead')
rt = world(died=True, pet=None)
for t in TARGETS:
    pill, mend, rev, cast = look(rt, None, t)
    check(pill == 'show' and mend == 'hide' and rev == 'show', 'no pet, last seen dead, target %s: the heart (%s %s %s)' % (t, pill, mend, rev))
    check(cast == 'Revive Pet', 'no pet, last seen dead, target %s: a click revives (%s)' % (t, cast))
    pill, mend, rev, cast = look(rt, 'alive', t)
    check(mend == 'show' and rev == 'hide' and cast == 'Mend Pet', 'the pet back, target %s: the crosses again (%s %s %s)' % (t, mend, rev, cast))

# 3. Mend Pet alone: a pill for a living pet only
print('3. Mend Pet alone')
rt = world(known=('Mend Pet',))
for t in TARGETS:
    pill, mend, rev, cast = look(rt, 'alive', t)
    check(pill == 'show' and mend == 'show' and rev == 'hide' and cast == 'Mend Pet', 'a living pet, target %s (%s %s %s %s)' % (t, pill, mend, rev, cast))
    pill, mend, rev, cast = look(rt, 'dead', t)
    check(pill == 'hide', 'a dead pet, target %s: no pill, there is nothing to cast (%s)' % (t, pill))
    pill, mend, rev, cast = look(rt, None, t)
    check(pill == 'hide', 'no pet, target %s: no pill (%s)' % (t, pill))

# 4. Revive Pet alone: a pill for a dead pet only
print('4. Revive Pet alone')
rt = world(known=('Revive Pet',))
for t in TARGETS:
    pill, mend, rev, cast = look(rt, 'dead', t)
    check(pill == 'show' and rev == 'show' and mend == 'hide' and cast == 'Revive Pet', 'a dead pet, target %s (%s %s %s %s)' % (t, pill, mend, rev, cast))
    pill, mend, rev, cast = look(rt, 'alive', t)
    check(pill == 'hide', 'a living pet, target %s: no pill (%s)' % (t, pill))
rt = world(known=('Revive Pet',), died=True, pet=None)
for t in TARGETS:
    pill, mend, rev, cast = look(rt, None, t)
    check(pill == 'show' and rev == 'show', 'no pet, last seen dead, target %s: the heart (%s %s)' % (t, pill, rev))
    pill, mend, rev, cast = look(rt, 'alive', t)
    check(pill == 'hide', 'the pet back alive, target %s: no pill (%s)' % (t, pill))

# 5. nothing asks about the target
print('5. every condition names the pet')
rt = world()
for name in ('BTN', 'MEND', 'REVIVE'):
    d = rt.eval('DRIVERS[%s]' % name)
    for br in __import__('re').findall(r'\[([^\]]*)\]', d or ''):
        words = [w.strip() for w in br.split(',')]
        asks = [w for w in words if w in ('dead', 'nodead', 'exists')]
        check(not asks or any(w == '@pet' for w in words), '%s: "[%s]" asks about a unit and names the pet' % (name, br))
check(rt.eval('PILL ~= nil and PILL.LIVES') == '[@pet,exists,nodead]', 'the condition for a living pet')

print('%d checks, %d failed' % (checks, len(fails)))
sys.exit(1 if fails else 0)
