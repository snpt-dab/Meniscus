"""A one-hander and the off hand of a character who can hold a weapon in each (Theme.lua `ns.DualWields`, `judge`).

The player, on a rogue that had just learned to: "there's no indication on my character panel that there's a
craftable upgrade for the offhand slot". Read in the saved record of that session (`craftwhy`): every craftable
one-hander was "judged no better than what is worn" with the off hand EMPTY, because a one-hander was weighed
against the off hand only when a weapon was already held there.

Run here: Theme.lua's own table of slots, its own reader of an item's figures, and the judging from its first line
to `ns.JudgeUpgrade = judge`, as they stand in the file, in one chunk called the way the game calls a file. The
stand-in game answers `CanDualWield()` the ways a game can: yes, no, hidden, raising, or with no such call.

    PYTHONPATH=<folder with lupa> python dist/tests/offhand_upgrade.py [addon folder] [-v]
"""
import io, os, re, sys
from lupa import lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')


def src(name):
    return io.open(os.path.join(ADDON, name), encoding='utf-8').read()


THEME, ALTS = src('Theme.lua'), src('Alts.lua')


def cut(s, a, b):
    i = s.index(a)
    j = s.index(b, i) + len(b)
    return s[i:j]


CHUNK = ('local _, ns = ...\n'
         + cut(THEME, 'local SLOTS = {', 'ns.ItemStats = itemStats')
         + '\n' + cut(THEME, 'local upCache = {}', 'ns.JudgeUpgrade = judge\n'))

WORLD = r'''
MinimalUIDB = {}
ns = {}
HIDDEN = {}
function issecretvalue(v) return v == HIDDEN end
function wipe(t) for k in pairs(t) do t[k] = nil end end
CLASS = "ROGUE"
function UnitClass() return "Rogue", CLASS end
function ns.BestArmor() return 2 end
-- things: a link is its key
ITEMS = {}
local function thing(link, loc, class, sub, lvl, dps, stats)
    stats = stats or {}
    if dps then stats.ITEM_MOD_DAMAGE_PER_SECOND_SHORT = dps end
    ITEMS[link] = { loc = loc, class = class, sub = sub, lvl = lvl, stats = stats }
end
thing("dagger4", "INVTYPE_WEAPON", 2, 15, 8, 4.0)
thing("dagger5", "INVTYPE_WEAPON", 2, 15, 10, 5.0)
thing("sword6", "INVTYPE_WEAPON", 2, 7, 12, 6.0)
thing("sword9", "INVTYPE_WEAPON", 2, 7, 18, 9.0)
thing("mainonly7", "INVTYPE_WEAPONMAINHAND", 2, 7, 14, 7.0)
thing("offonly3", "INVTYPE_WEAPONOFFHAND", 2, 15, 6, 3.0)
thing("twohand8", "INVTYPE_2HWEAPON", 2, 8, 16, 8.0)
thing("pick", "INVTYPE_WEAPON", 2, 14, 20, 12.0)
thing("shield", "INVTYPE_SHIELD", 4, 6, 10, nil, { RESISTANCE0_NAME = 100 })
thing("orb", "INVTYPE_HOLDABLE", 4, 0, 10, nil, { ITEM_MOD_STAMINA_SHORT = 2 })
thing("ringA", "INVTYPE_FINGER", 4, 0, 10, nil, { ITEM_MOD_AGILITY_SHORT = 2 })
thing("ringB", "INVTYPE_FINGER", 4, 0, 12, nil, { ITEM_MOD_AGILITY_SHORT = 1 })
C_Item = {}
function C_Item.GetItemInfoInstant(link)
    local t = ITEMS[link]
    if not t then return nil end
    return 1, "kind", "sub", t.loc, 1, t.class, t.sub
end
function C_Item.GetDetailedItemLevelInfo(link) local t = ITEMS[link] return t and t.lvl end
function C_Item.GetItemStats(link) local t = ITEMS[link] return t and t.stats end
WORN = {}
function GetInventoryItemLink(unit, slot) return WORN[slot] end
-- the game's answer to "a weapon in each hand?": true, false, "hidden", "raises", or no call at all
ASKED = 0
function dual(v)
    if v == nil then CanDualWield = nil return end
    CanDualWield = function()
        ASKED = ASKED + 1
        if v == "raises" then error("no") end
        if v == "hidden" then return HIDDEN end
        return v
    end
end
function wear(main, off, more) WORN = more or {}; WORN[16] = main; WORN[17] = off end
function J(link, who)
    local r, at, gain = ns.JudgeUpgrade(link, who)
    return tostring(r) .. " " .. tostring(at) .. " " .. (gain and string.format("%.1f", gain) or "nil")
end
'''

RES = []


def check(what, ok, got=None):
    RES.append(bool(ok))
    if not ok or VERBOSE:
        print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or got is None else '   got: %r' % (got,)))


def world(dual='true'):
    rt = L.LuaRuntime()
    rt.execute(WORLD)
    rt.globals().SRC = CHUNK
    rt.execute('assert(loadstring(SRC, "Theme.lua"))("Meniscus", ns)')
    rt.execute('dual(%s)' % dual)
    return rt


def j(rt, link, setup='', who=None):
    if setup:
        rt.execute(setup)
    return rt.eval('J("%s"%s)' % (link, ', ' + who if who else ''))


# ── 1. A character who cannot: as it always was ──────────────────────────────
rt = world('false')
check('1a cannot: a weaker one-hander beside a weapon and an empty off hand is no upgrade', j(rt, 'dagger4', 'wear("dagger5")') == 'false nil nil', j(rt, 'dagger4'))
check('1b cannot: a stronger one is one for the main hand', j(rt, 'sword6') == 'true 16 1.0', j(rt, 'sword6'))
check('1c cannot: a second one of what is held is none', j(rt, 'dagger5') == 'false nil nil', j(rt, 'dagger5'))
check('1d cannot: and the record says no', rt.eval('MinimalUIDB.dualwield') == 'no', rt.eval('MinimalUIDB.dualwield'))

# ── 2. One who can, with a spare hand (the report) ───────────────────────────
rt = world('true')
check('2a can, off hand empty: a weaker one-hander is an upgrade for the OFF hand (the report)', j(rt, 'dagger4', 'wear("dagger5")') == 'true 17 4.0', j(rt, 'dagger4'))
check('2b one that beats the main hand is marked on the MAIN hand, by what it wins', j(rt, 'sword6') == 'true 16 1.0', j(rt, 'sword6'))
check('2c a second one of what is in the main hand is one for the off hand', j(rt, 'dagger5') == 'true 17 5.0', j(rt, 'dagger5'))
check('2d the stronger of two for the off hand wins by more (the slot\'s order)',
      float(j(rt, 'dagger5').split()[2]) > float(j(rt, 'dagger4').split()[2]))
check('2e a tool is never one, spare hand or not', j(rt, 'pick') == 'false nil nil', j(rt, 'pick'))
check('2f a weapon for the main hand alone is not put in the off hand', j(rt, 'mainonly7') == 'true 16 2.0' and j(rt, 'mainonly7', 'wear("sword9")') == 'false nil nil',
      (j(rt, 'mainonly7', 'wear("dagger5")'), j(rt, 'mainonly7', 'wear("sword9")')))
check('2g the record says yes', rt.eval('MinimalUIDB.dualwield') == 'yes', rt.eval('MinimalUIDB.dualwield'))

# ── 3. One who can, with no spare hand ───────────────────────────────────────
check('3a a two-hander in the main hand: the empty off hand is no place for a one-hander', j(rt, 'dagger4', 'wear("twohand8")') == 'false nil nil', j(rt, 'dagger4'))
check('3b and a stronger one-hander is still one for the main hand', j(rt, 'sword9') == 'true 16 1.0', j(rt, 'sword9'))
check('3c a weapon in each hand: weaker than both is none', j(rt, 'offonly3', 'wear("dagger5", "dagger4")') == 'false nil nil', j(rt, 'offonly3'))
check('3d a weapon in each hand: better than the off hand only goes there', j(rt, 'dagger5', 'wear("sword6", "dagger4")') == 'true 17 1.0', j(rt, 'dagger5'))
check('3e a weapon in each hand: better than both goes where it wins most', j(rt, 'sword9', 'wear("sword6", "dagger4")') == 'true 17 5.0', j(rt, 'sword9'))
check('3f a shield in the off hand: a weaker one-hander is none (nothing to weigh it against)', j(rt, 'dagger4', 'wear("dagger5", "shield")') == 'false nil nil', j(rt, 'dagger4'))
check('3g a thing held in the off hand: the same', j(rt, 'dagger4', 'wear("dagger5", "orb")') == 'false nil nil', j(rt, 'dagger4'))
check('3h both hands empty: the main hand first', j(rt, 'dagger4', 'wear()') == 'true 16 4.0', j(rt, 'dagger4'))
check('3i only the off hand holds a weapon: the main hand', j(rt, 'dagger5', 'wear(nil, "dagger4")') == 'true 16 5.0', j(rt, 'dagger5'))

# ── 4. What the game may answer ──────────────────────────────────────────────
rt = world('nil')
check('4a a game with no such call: as one who cannot, and no fault', j(rt, 'dagger4', 'wear("dagger5")') == 'false nil nil', j(rt, 'dagger4'))
check('4b and the record says so', rt.eval('MinimalUIDB.dualwield') == 'the game has no such call', rt.eval('MinimalUIDB.dualwield'))
rt = world('"raises"')
check('4c a call that raises: as one who cannot, and on record', j(rt, 'dagger4', 'wear("dagger5")') == 'false nil nil' and rt.eval('MinimalUIDB.dualwield') == 'the call raised',
      rt.eval('MinimalUIDB.dualwield'))
rt = world('"hidden"')
check('4d a hidden answer with none before it: as one who cannot', j(rt, 'dagger4', 'wear("dagger5")') == 'false nil nil' and rt.eval('MinimalUIDB.dualwield') == 'hidden',
      rt.eval('MinimalUIDB.dualwield'))
check('4e and it is not called a plain answer', rt.eval('(select(2, ns.DualWields()))') is False)
rt = world('true')
j(rt, 'dagger4', 'wear("dagger5")')
rt.execute('dual("hidden")')
check('4f a hidden answer after a plain yes keeps the yes', j(rt, 'dagger4') == 'true 17 4.0', j(rt, 'dagger4'))
check('4g and both come back: can, and known', rt.eval('(ns.DualWields())') is True and rt.eval('(select(2, ns.DualWields()))') is True)
rt.execute('dual(false)')
check('4h a plain no after it takes it away', j(rt, 'dagger4') == 'false nil nil', j(rt, 'dagger4'))
rt = world('true')
rt.execute('wear("dagger5"); ASKED = 0')
j(rt, 'ringA'); j(rt, 'shield'); j(rt, 'twohand8'); j(rt, 'offonly3'); j(rt, 'mainonly7')
check('4i the game is asked only for a one-hander', rt.eval('ASKED') == 0, rt.eval('ASKED'))
j(rt, 'dagger4', 'wear("dagger5", "dagger4")')
j(rt, 'dagger4', 'wear("twohand8")')
check('4j and only where a hand could be spare', rt.eval('ASKED') == 0, rt.eval('ASKED'))

# ── 5. Another character of yours, by what it wrote down ─────────────────────
rt = world('false')
rt.execute('wear("sword9", "sword9")')
ALT = '{ c = "ROGUE", a = 2, g = { [16] = "dagger5" }%s }'
check('5a another character with the mark on file: its empty off hand counts, whatever you are', j(rt, 'dagger4', who=ALT % ', dw = true') == 'true 17 4.0',
      j(rt, 'dagger4', who=ALT % ', dw = true'))
check('5b one with none on file: as before', j(rt, 'dagger4', who=ALT % '') == 'false nil nil', j(rt, 'dagger4', who=ALT % ''))
rt = world('true')
rt.execute('wear("dagger5")')
check('5c you can, the other has no mark: yours counts, the other\'s does not', j(rt, 'dagger4') == 'true 17 4.0' and j(rt, 'dagger4', who=ALT % '') == 'false nil nil')
check('5d asking about another does not write the record of what the game said', rt.eval('MinimalUIDB.dualwield') == 'yes')
check('5e the other with a two-hander: no spare hand', j(rt, 'dagger4', who='{ c = "ROGUE", a = 2, g = { [16] = "twohand8" }, dw = true }') == 'false nil nil')

# ── 6. Everything else is as it was ──────────────────────────────────────────
for can in ('true', 'false'):
    rt = world(can)
    tag = 'can' if can == 'true' else 'cannot'
    check('6a (%s) a weapon for the off hand alone and an empty off hand: that slot' % tag, j(rt, 'offonly3', 'wear("dagger5")') == 'true 17 3.0', j(rt, 'offonly3'))
    check('6b (%s) a shield and an empty off hand: that slot' % tag, j(rt, 'shield').startswith('true 17'), j(rt, 'shield'))
    check('6c (%s) a shield beside a two-hander: none' % tag, j(rt, 'shield', 'wear("twohand8")') == 'false nil nil', j(rt, 'shield'))
    check('6d (%s) a ring with one finger bare: the bare one' % tag, j(rt, 'ringB', 'wear("dagger5", nil, { [11] = "ringA" })').startswith('true 12'), j(rt, 'ringB'))
    check('6e (%s) a ring you wear, the other finger bare: none, as before' % tag, j(rt, 'ringA') == 'false nil nil', j(rt, 'ringA'))
    check('6f (%s) a two-hander that beats the main hand: the main hand' % tag, j(rt, 'twohand8', 'wear("dagger5")') == 'true 16 3.0', j(rt, 'twohand8'))

# ── 7. The character's record ────────────────────────────────────────────────
READ = cut(ALTS, 'local function snapshot(fromChange, why)', 'figures(me)\n')
m = re.search(r'if ns\.DualWields then\s+local okD, dual, known = pcall\(ns\.DualWields\)\s+if okD and known then me\.dw = dual and true or nil end\s+end', READ)
check('7a a reading writes down whether the character can, from a plain answer only, and a no takes the mark away', m is not None)
check('7b the roster hears the spells\' own event and acts only when the answer changed',
      'pcall(ev.RegisterEvent, ev, "SPELLS_CHANGED")' in ALTS and re.search(r'elseif e == "SPELLS_CHANGED" then.*?if dual == dualWas then return end', ALTS, re.S) is not None)
check('7c no class is named for it anywhere', not re.search(r'DualWields[^\n]*(ROGUE|WARRIOR|SHAMAN|HUNTER)', THEME + ALTS))

print('\n%d checks, %d failed' % (len(RES), len(RES) - sum(RES)))
sys.exit(0 if all(RES) else 1)
