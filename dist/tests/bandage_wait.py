"""The wait between bandages on the potion row, tried outside the game.

The player (0.1.861): "for first aid bandages in the potion flyout - it needs
to have a countdown for when the next one can be used".

Extras.lua from "Spells on the bag discs" to "Talent points waiting" (the
block "The wait between bandages" and the row itself) is run against the
stand-in world of disc_spells.py, with a clock, timers that wait their time,
debuffs that can be read out of a fight only (in one the call raises, as the
game's does), and a cooldown frame that keeps what it was given.

What is checked: nothing is drawn before the wait has been learned; it is
learned from the debuff that begins on you with a bandage's use, out of a
fight; the bandages in the row then carry the sweep and the seconds, other
things do not; in a fight the count runs off our own clock and is put right
when the fight ends; a bandage put on someone else starts nothing; what can't
be told apart is not guessed.

    PYTHONPATH=<folder with lupa> python dist/tests/bandage_wait.py [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Extras.lua'), encoding='utf-8').read()
PANEL = io.open(os.path.join(ADDON, 'Panel.lua'), encoding='utf-8').read()
BLOCK = SRC[SRC.index('-- ── Spells on the bag discs'):SRC.index('-- ── Talent points waiting')]
OTHER = io.open(os.path.join(HERE, 'disc_spells.py'), encoding='utf-8').read()
WORLD = OTHER[OTHER.index('WORLD = r"""\n') + len('WORLD = r"""\n'):]
WORLD = WORLD[:WORLD.index('\n"""\n')]
assert WORLD.count('local DO = {\n') == 1
WORLD = WORLD.replace('local DO = {\n', '''local DO = {
  SetCooldown = function(self, s, d) self.cdS, self.cdD = s, d; self.cdSets = (self.cdSets or 0) + 1 end,
  SetText = function(self, v) self.text = v end,
  SetHideCountdownNumbers = function(self, v) self.hideNums = v end,
  RegisterUnitEvent = function(self, e, u) self.events[e] = u end,
''')

MORE = r"""
NOW = 1000
function GetTime() return NOW end
HID = {}
function secret(v) return v == HID end
function ns:Print(s) SAID = s end
DEBUFFS, RAISE, HIDDEN_AURAS, ASKS = {}, false, false, 0
C_UnitAuras = { GetAuraDataByIndex = function(unit, i, filter)
  ASKS = ASKS + 1
  if FIGHT or RAISE then error("Auras cannot be accessed when secret while tainted") end
  if HIDDEN_AURAS then return HID end
  assert(unit == "player" and filter == "HARMFUL", "asked for something else")
  return DEBUFFS[i]
end }
function debuff(id, name, dur, began)
  DEBUFFS[#DEBUFFS + 1] = { spellId = id, name = name, duration = dur, expirationTime = (began or NOW) + dur }
end
function fade(id)
  for i = #DEBUFFS, 1, -1 do if DEBUFFS[i].spellId == id then table.remove(DEBUFFS, i) end end
end
TARGET = nil -- nil, "friend", "me", "enemy", "raises"
function UnitExists(u) if TARGET == "raises" then error("no") end return TARGET ~= nil end
function UnitCanAssist(a, b) return TARGET == "friend" or TARGET == "me" end
function UnitIsUnit(a, b) return TARGET == "me" end
ICD = {}
CC.GetItemCooldown = function(id) local t = ICD[id] return t and t[1] or 0, t and t[2] or 0 end
C_Item.GetItemSpell = function(id) local t = ITEMS[id] return t[4], t[5] end
ITEMS[301][4], ITEMS[301][5] = "First Aid", 7001
ITEMS[303] = { "Heavy Linen Bandage", 0, 7, "First Aid", 7002 }
TIMERS = {}
C_Timer = { After = function(d, fn) TIMERS[#TIMERS + 1] = { NOW + d, fn } end }
function runTimers()
  local again = true
  while again do
    again = false
    for i, t in ipairs(TIMERS) do
      if t[1] <= NOW + 1e-9 then table.remove(TIMERS, i); t[2](); again = true; break end
    end
  end
end
function pass(secs)
  for _ = 1, math.floor(secs * 10 + 0.5) do
    NOW = NOW + 0.1
    runTimers()
    local tick = BD.tick
    if tick and tick.shown and tick.scripts.OnUpdate then tick.scripts.OnUpdate(tick, 0.1) end
  end
end
function fire(e, ...)
  for _, f in ipairs(ALL) do
    if f.events[e] and f.scripts.OnEvent then f.scripts.OnEvent(f, e, ...) end
  end
  runTimers()
end
function use(spell, how)
  fire(how or "UNIT_SPELLCAST_SUCCEEDED", "player", "cast", spell)
end
function place(id)
  for i = 1, 12 do
    local b = FRAMES["P" .. i]
    if b and b.shown and b.item == id then return b end
  end
end
-- what a place of the row shows of the wait: "start/length/seconds/own numbers hidden"
function face(id)
  local b = place(id)
  if not b then return "no place" end
  return tostring(b.cd.cdS) .. "/" .. tostring(b.cd.cdD) .. "/" .. tostring(b.wait and b.wait.text or "") .. "/" .. tostring(b.cd.hideNums)
end
function said(what)
  local t = MinimalUIDB.bandage and MinimalUIDB.bandage.said
  return t and t[what] or 0
end
"""

n, fails = [0], []


def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' | got ' + str(got)))


def world(bag='BAG = { [301] = 5, [303] = 2, [200] = 3 }', learned=None):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(WORLD)
    lua.globals().CODE = BLOCK + '\nDISC_, isPotion_, potionRank_, buildFlyout_, BD_ = DISC, isPotion, potionRank, buildFlyout, EX.Bandage\n'
    lua.execute('assert(loadstring(CODE, "Extras.lua"))() DISC, isPotion, potionRank, buildFlyout, BD = DISC_, isPotion_, potionRank_, buildFlyout_, BD_')
    lua.execute(MORE)
    lua.execute(bag)
    if learned:
        lua.execute('MinimalUIDB.bandage = { id = 9001, secs = %s, name = "Recently Bandaged", after = 0 }' % learned)
    lua.execute('buildFlyout({ name = "Potions", row = "PotionRow", btn = "P", glyph = "g", title = "Potions", is = isPotion, '
                'rank = potionRank, extra = function(out) DISC.spells("potions", out) end, slot = 1, side = -1, label = "potion row" })')
    lua.execute('pass(10)')
    return lua, lua.globals()


def near(a, b, tol=0.05):
    return a is not None and abs(a - b) <= tol


# ── 1. the row knows its bandages ───────────────────────────────────────────
lua, g = world()
check('both bandages have a place in the row, and the potion', g.place(301) is not None and g.place(303) is not None and g.place(200) is not None)
check('a bandage\'s place is marked, a potion\'s is not', g.place(301).bandage is True and g.place(303).bandage is True and g.place(200).bandage is None,
      (g.place(301).bandage, g.place(200).bandage))
check('the spell each bandage casts is kept', g.BD.spells[7001] == 301 and g.BD.spells[7002] == 303, (g.BD.spells[7001], g.BD.spells[7002]))
check('the casts are listened for on you alone', any(f.events['UNIT_SPELLCAST_SUCCEEDED'] == 'player' and f.events['UNIT_SPELLCAST_CHANNEL_START'] == 'player'
                                                       for f in g.ALL.values()))
check('nothing is drawn before anything is known', g.place(301).wait is None and g.place(301).bdOn is None and g.BD.lock is None)
check('nothing has been asked of your debuffs yet', g.ASKS == 0, g.ASKS)

# ── 2. a use that leaves no debuff teaches nothing ─────────────────────────
g.use(7001)
lua.execute('pass(3)')
check('a use with no debuff: no countdown', g.BD.lock is None and g.place(301).wait is None)
check('... it is counted', g.said('a bandage used') == 1, g.said('a bandage used'))
lua.execute('pass(10)')
check('... and said on record that no debuff began', g.said('a bandage used: no debuff began on you with it') == 1 and g.MinimalUIDB.bandage.id is None)
g.use(5)
check('another spell is not a bandage', g.said('a bandage used') == 1)

# ── 3. learned out of a fight, and drawn ───────────────────────────────────
lua, g = world()
g.ICD[200] = lua.eval('{ 990, 120 }')
T = g.NOW
g.use(7001)
g.debuff(9001, 'Recently Bandaged', 60)
lua.execute('pass(0.7)')
book = g.MinimalUIDB.bandage
check('learned: the debuff\'s number, its length and its name', book.id == 9001 and book.secs == 60 and book.name == 'Recently Bandaged' and book.after == 0,
      (book.id, book.secs, book.name, book.after))
check('learned: on record', g.said('learned: the debuff a bandage leaves on you') == 1)
check('the wait runs from the debuff\'s start for its length', g.BD.lock is not None and near(g.BD.lock.start, T) and g.BD.lock.dur == 60 and g.BD.lock.sure is True)
b = g.place(301)
check('the bandage used carries the sweep and the seconds', near(b.cd.cdS, T) and b.cd.cdD == 60 and b.wait.text == 60 and b.cd.hideNums is True, g.face(301))
check('the other bandage too', near(g.place(303).cd.cdS, T) and g.place(303).wait.text == 60, g.face(303))
check('the potion keeps its own cooldown and no seconds of ours', g.place(200).cd.cdS == 990 and g.place(200).cd.cdD == 120 and g.place(200).wait is None, g.face(200))
sets = b.cd.cdSets
lua.execute('pass(10)')
check('ten seconds on: 50', b.wait.text == 50, b.wait.text)
check('the sweep was set once, not at every look', b.cd.cdSets == sets, b.cd.cdSets - sets)
g.ICD[301] = lua.eval('{ 5, 10 }')
g.fire('BAG_UPDATE_COOLDOWN')
check('a look at the bag\'s cooldowns leaves the wait on the bandage', near(b.cd.cdS, T) and b.cd.cdD == 60 and b.wait.text == 50, g.face(301))
g.use(7001, 'UNIT_SPELLCAST_CHANNEL_START')
check('what the same bandage says while its wait runs is no new use', g.said('a bandage used') == 1 and near(g.BD.lock.start, T), g.said('a bandage used'))
lua.execute('pass(48.9)')
check('a second before the end: 1', b.wait.text == 1 and b.bdOn is True, b.wait.text)
g.fade(9001)
lua.execute('pass(0.6)')
check('at the end the seconds go', b.wait.text == '' and b.bdOn is None and g.BD.lock is None, g.face(301))
check('... the game\'s own numbers may draw again', b.cd.hideNums is False)
check('... and the bandage\'s own cooldown is drawn again', b.cd.cdS == 5 and b.cd.cdD == 10, g.face(301))
check('... the look five times a second stops', g.BD.tick.shown is False)
asks = g.ASKS
lua.execute('pass(5)')
check('... and nothing is asked while nothing happens', g.ASKS == asks, g.ASKS - asks)

# taken off early (the debuff gone before its time)
lua, g = world(learned=60)
g.use(7002)
g.debuff(9001, 'Recently Bandaged', 60)
lua.execute('pass(3)')
check('known already: drawn after a use of the other bandage', g.place(303).wait.text == 57 and g.place(301).wait.text == 57, g.face(303))
g.fade(9001)
g.fire('UNIT_AURA', 'player')
lua.execute('pass(0.4)')
check('the debuff gone early: the countdown goes with it', g.BD.lock is None and g.place(301).wait.text == '' and g.place(301).bdOn is None, g.face(301))

# someone else bandages you
lua, g = world(learned=60)
T = g.NOW
g.debuff(9001, 'Recently Bandaged', 60)
g.fire('UNIT_AURA', 'player')
lua.execute('pass(0.4)')
check('bandaged by someone else: the wait shows all the same', g.BD.lock is not None and near(g.BD.lock.start, T) and g.place(301).wait.text == 60, g.face(301))

# the length is the game's to change
lua, g = world(learned=60)
g.use(7001)
g.debuff(9001, 'Recently Bandaged', 30)
lua.execute('pass(0.7)')
check('another length than the one on file: the game\'s, and kept', g.BD.lock.dur == 30 and g.MinimalUIDB.bandage.secs == 30, (g.BD.lock.dur, g.MinimalUIDB.bandage.secs))

# ── 4. in a fight ───────────────────────────────────────────────────────────
lua, g = world(learned=60)
g.FIGHT = True
asks = g.ASKS
T = g.NOW
g.use(7001, 'UNIT_SPELLCAST_CHANNEL_START')
g.use(7001)
check('in a fight: the count runs off our own clock at once', g.BD.lock is not None and near(g.BD.lock.start, T) and g.BD.lock.dur == 60 and g.BD.lock.sure is False
      and g.place(301).wait.text == 60, g.face(301))
check('... the channel\'s start and the cast are one use', g.said('a bandage used, in a fight') == 1, g.said('a bandage used, in a fight'))
lua.execute('pass(8)')
g.use(7001)
check('... a word from the same bandage eight seconds on is no new use', g.said('a bandage used, in a fight') == 1 and near(g.BD.lock.start, T) and g.place(301).wait.text == 52, g.face(301))
g.fire('UNIT_AURA', 'player')
lua.execute('pass(4.5)')
check('... your debuffs are never asked for in a fight', g.ASKS == asks, g.ASKS - asks)
check('... and the count goes on', g.place(301).wait.text == 48, g.place(301).wait.text)
# the fight ends: the debuff says when it really began
g.debuff(9001, 'Recently Bandaged', 60, T + 0.8)
g.FIGHT = False
g.fire('PLAYER_REGEN_ENABLED')
lua.execute('pass(0.4)')
check('the fight over: put right by the debuff itself', near(g.BD.lock.start, T + 0.8) and g.BD.lock.sure is True and near(g.place(301).cd.cdS, T + 0.8), g.face(301))

# a fight that ends with no debuff on you
lua, g = world(learned=60)
g.FIGHT = True
g.use(7001)
lua.execute('pass(5)')
g.FIGHT = False
g.fire('PLAYER_REGEN_ENABLED')
lua.execute('pass(0.4)')
check('the fight over with no such debuff on you: the count is taken down', g.BD.lock is None and g.place(301).wait.text == '', g.face(301))

# who the bandage goes on, in a fight
for target, wanted, words in (('friend', False, 'a friend targeted: nothing starts'), ('me', True, 'yourself targeted: it starts'),
                              ('enemy', True, 'an enemy targeted: it starts'), ('raises', True, 'a target that can\'t be asked about: it starts')):
    lua, g = world(learned=60)
    g.FIGHT = True
    g.TARGET = target
    g.use(7001)
    check('in a fight, ' + words, (g.BD.lock is not None) == wanted, g.face(301))

# nothing learned yet: a fight shows nothing, and the fight's end can teach
lua, g = world()
g.FIGHT = True
T = g.NOW
g.use(7001)
lua.execute('pass(4)')
check('nothing learned, in a fight: no countdown (not guessed)', g.BD.lock is None and g.place(301).wait is None)
g.debuff(9001, 'Recently Bandaged', 60, T)
g.FIGHT = False
g.fire('PLAYER_REGEN_ENABLED')
lua.execute('pass(0.4)')
check('... learned as the fight ends, if it ends soon enough', g.MinimalUIDB.bandage.id == 9001 and near(g.BD.lock.start, T) and g.place(301).wait.text == 56, g.face(301))

# ── 5. what can't be told apart is not guessed ─────────────────────────────
lua, g = world()
g.use(7001)
g.debuff(9100, 'Curse of Slowness', 30)
g.debuff(9001, 'Recently Bandaged', 60)
lua.execute('pass(0.7)')
check('two debuffs begin with the use: the one named for a bandage', g.MinimalUIDB.bandage.id == 9001, g.MinimalUIDB.bandage.id)

lua, g = world()
g.use(7001)
g.debuff(9100, 'Curse of Slowness', 30)
g.debuff(9200, 'Weakened', 60)
lua.execute('pass(13)')
check('two begin, neither named for it: nothing learned', g.MinimalUIDB.bandage.id is None and g.BD.lock is None)
check('... and said so', g.said('a bandage used: several debuffs began with it, none named for it (not guessed)') == 1)

lua, g = world()
g.use(7001)
g.debuff(9200, 'Weakened', 60)
lua.execute('pass(0.7)')
check('one begins, whatever its name: learned', g.MinimalUIDB.bandage.id == 9200 and g.MinimalUIDB.bandage.name == 'Weakened')

lua, g = world()
g.debuff(9300, 'Old Wound', 60, g.NOW - 5)
g.use(7001)
g.debuff(9400, 'Brief Sting', 5)
lua.execute('pass(13)')
check('a debuff from before the use, and one too short: neither is it', g.MinimalUIDB.bandage.id is None and g.BD.lock is None, g.MinimalUIDB.bandage.id)

lua, g = world()
g.use(7001)
lua.execute('pass(11)')
g.debuff(9001, 'Recently Bandaged', 60)
lua.execute('pass(2)')
check('a debuff that begins eleven seconds after the use is still taken', g.MinimalUIDB.bandage.id == 9001)

lua, g = world()
g.RAISE = True
g.use(7001)
lua.execute('pass(1)')
check('debuffs that can\'t be read out of a fight: no error, on record', g.said('your debuffs could not be read out of a fight') >= 1 and g.BD.lock is None)
lua, g = world()
g.HIDDEN_AURAS = True
g.use(7001)
lua.execute('pass(1)')
check('... or handed over hidden: the same', g.said('your debuffs could not be read out of a fight') >= 1 and g.BD.lock is None)

lua, g = world()
asks = g.ASKS
g.fire('UNIT_AURA', 'player')
lua.execute('pass(1)')
check('with nothing learned and no bandage used, a change of your auras asks nothing', g.ASKS == asks, g.ASKS - asks)

# ── 6. the row changes under a running wait ────────────────────────────────
lua, g = world(learned=60)
g.use(7001)
g.debuff(9001, 'Recently Bandaged', 60)
lua.execute('pass(1)')
b = g.place(301)
lua.execute('BAG[301] = nil')
g.fire('BAG_UPDATE_DELAYED')
lua.execute('pass(1)')
check('the last of a bandage used up: its place no longer carries the wait', b.bandage is None or b.item == 303, (b.bandage, b.item))
free = [f for f in g.ALL.values() if f.bdOn and not f.bandage]
check('... no place that is not a bandage shows seconds', not free and all((f.wait is None or f.wait.text == '') for f in g.ALL.values() if f.attrs and not f.bandage and f.wait is not None))
check('... the bandage left still counts', g.place(303).wait.text == 58, g.face(303))

# the only bandage used up: its place goes to something else, or to nothing
lua, g = world(bag='BAG = { [301] = 1, [200] = 3 }', learned=60)
g.use(7001)
g.debuff(9001, 'Recently Bandaged', 60)
lua.execute('pass(1)')
b = g.place(301)
check('one bandage and a potion: the bandage counts', b.wait.text == 59 and b.bdOn is True, g.face(301))
lua.execute('BAG[301] = nil')
g.fire('BAG_UPDATE_DELAYED')
lua.execute('pass(1)')
check('the only bandage used up: no place of the row carries the wait', g.place(301) is None
      and not [f for f in g.ALL.values() if f.bdOn] and (b.wait.text == '') and b.cd.hideNums is False, (b.bdOn, b.wait.text, b.item))
check('... the potion is as it was', g.place(200) is not None and (g.place(200).wait is None or g.place(200).wait.text == ''))

# ── 7. the command ─────────────────────────────────────────────────────────
lua, g = world()
g.ns.commands.bandage('')
check('/men bandage, nothing learned: says how it is learned', 'not learned yet' in g.SAID and 'out of a fight' in g.SAID, g.SAID)
lua, g = world(learned=60)
g.ns.commands.bandage('')
check('/men bandage, learned: the length and the debuff', '60 s' in g.SAID and 'Recently Bandaged' in g.SAID, g.SAID)
g.use(7001)
g.debuff(9001, 'Recently Bandaged', 60)
lua.execute('pass(1)')
g.ns.commands.bandage('forget')
check('/men bandage forget: forgotten, the count taken down', g.MinimalUIDB.bandage.id is None and g.MinimalUIDB.bandage.secs is None and g.BD.lock is None
      and g.place(301).wait.text == '' and 'forgotten' in g.SAID, g.SAID)
check('the command has its help line', '"/men bandage [forget]' in PANEL)

# ── 8. where it is wired ───────────────────────────────────────────────────
check('a row of spells does not listen', 'if not spec.spells then BD.Listen(function() update() end) end' in SRC)
check('nothing about the wait is a number from another game', '60' not in SRC[SRC.index('-- ── The wait between bandages'):SRC.index('-- ── end of the wait between bandages')])

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
