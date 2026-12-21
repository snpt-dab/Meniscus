"""What changes from the rank you have, in the trainer's tooltip (0.1.1138).

Reported with a picture of Mark of the Wild, Rank 2 against Rank 1: "i'm not
seeing the value differential between ranks 1 and 2 of mark of the wild like i
see for attack abilities".

Run here: the block of Trainer.lua between "What changes from the rank you
have" and its end, as it stands, against a tooltip that keeps its lines.

The Rank 1 texts below are MADE UP for the test (what the game's Rank 1 says
was not on file); the Rank 2 text is the picture's.

    PYTHONPATH=<folder with lupa> python dist/tests/rank_diff.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
SRC = io.open(os.path.join(ADDON, 'Trainer.lua'), encoding='utf-8').read()
A = '-- ── What changes from the rank you have'
Z = '-- ── end of what changes from the rank you have'
NEW = A in SRC
if NEW:
    BLOCK = SRC[SRC.index(A):SRC.index(Z)]
else:  # the code of before: its comparison, under the names the test asks by
    i = SRC.index('local function shape(s)')
    BLOCK = SRC[i:SRC.index('-- ── Data ─', i)] + '''
RK = {}
TR.Rank = RK
function RK.Compare(old, new)
  local n, o = compareText(old, new)
  if n then return n, o, "same" end
  return nil, nil, "equal"
end
'''

n, fails = [0], []


def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' | got ' + str(got)))


HEAD = r'''
MinimalUIDB = {}
TR = {}
SECRET = {}
function issecretvalue(v) return SECRET[v] == true end
function secret(v) return issecretvalue(v) end
ASKED, LATER, TEXT = {}, {}, {}
C_Spell = { RequestLoadSpellData = function(id) ASKED[#ASKED + 1] = id end,
            GetSpellDescription = function(id) if TEXT[id] == "RAISE" then error("no such spell") end return TEXT[id] end }
C_Timer = { After = function(t, f) LATER[#LATER + 1] = { t = t, f = f } end }
function later() local l = LATER; LATER = {}; for _, x in ipairs(l) do x.f() end return #l end
-- a tooltip that keeps its lines, each a text of its own under the game's names
function newTip(name)
  local tip = { lines = {}, name = name, owner = nil }
  function tip:GetName() return self.name end
  function tip:NumLines() return #self.lines end
  function tip:AddLine(s, r, g, b, wrap)
    local fs = { s = s, r = r, g = g, b = b }
    function fs:GetText() return self.s end
    function fs:SetText(v) self.s = v end
    self.lines[#self.lines + 1] = fs
    _G[self.name .. "TextLeft" .. #self.lines] = fs
  end
  function tip:IsOwned(o) return self.owner == o end
  function tip:Clear() for i = 1, #self.lines do _G[self.name .. "TextLeft" .. i] = nil end self.lines = {} end
  function tip:Text() local t = {} for i = 1, #self.lines do t[i] = self.lines[i].s end return table.concat(t, "\n") end
  return tip
end
GameTooltip = newTip("GameTooltip")
G, R, E = "|cff5fd38a", "|cffe06060", "|r"
'''

lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute(HEAD)
lua.globals().SRC = BLOCK
lua.execute('assert(loadstring(SRC, "Trainer.lua"))()')
lua.execute('RK = TR.Rank')
cmp = lua.eval('function(o, n) local a, b, c = RK.Compare(o, n) return a, b, c end')
G, R, E = '|cff5fd38a', '|cffe06060', '|r'

# ── 1. the same wording (an attack): as it has always been
new, old, how = cmp('Wounds the target causing 15 damage over 9 sec.', 'Wounds the target causing 28 damage over 12 sec.')
check('the same wording: each changed number gets its difference', new == 'Wounds the target causing 28 %s(+13)%s damage over 12 %s(+3)%s sec.' % (G, E, G, E), new)
check('... the old numbers red', old == 'Wounds the target causing %s15%s damage over %s9%s sec.' % (R, E, R, E), old)
check('... said as the same wording', how == 'same', how)
new, old, how = cmp('Lasts 1.5 sec and costs 10.', 'Lasts 2 sec and costs 10.')
check('a part number: one place after the point, the unchanged number left alone', new == 'Lasts 2 %s(+0.5)%s sec and costs 10.' % (G, E), new)
new, old, how = cmp('Deals 20 damage.', 'Deals 20 damage.')
check('nothing differs: nothing written', new is None and old is None and how == 'equal', (new, old, how))

# ── 2. the report: a rank that adds something and says its length another way
R1 = "Increases the friendly target's armor by 25 for 30 min."
R2 = "Increases the friendly target's armor by 88 and all attributes by 3 for 1 hour."
new, old, how = cmp(R1, R2)
check('Mark of the Wild: the armor gets its difference, what is new is green, the other length is not subtracted',
      new == "Increases the friendly target's armor by 88 %s(+63)%s %sand all attributes by 3%s for %s1 hour.%s" % (G, E, G, E, G, E), new)
check('... the old rank: its armor and its length red', old == "Increases the friendly target's armor by %s25%s for %s30 min.%s" % (R, E, R, E), old)
check('... said as other wording', how == 'other', how)
if NEW:
    # ── 3. other wordings
    new, old, how = cmp("Increases the friendly target's armor by 25.", "Increases the friendly target's armor by 88 and all attributes by 3.")
    check('a number that ends its sentence: the full stop stays the sentence\'s', new == "Increases the friendly target's armor by 88 %s(+63)%s %sand all attributes by 3.%s" % (G, E, G, E), new)
    check('... and in the old text', old == "Increases the friendly target's armor by %s25%s." % (R, E), old)
    new, old, how = cmp('Deals 25.', 'Deals 88.')
    check('the same wording, a number at the end: "88 (+63)."', new == 'Deals 88 %s(+63)%s.' % (G, E) and old == 'Deals %s25%s.' % (R, E), (new, old))
    new, old, how = cmp('Armor by 25 for 30 min.', 'Armor by 88 and stamina by 3 for 60 min.')
    check('the same measure after a new part: the length IS subtracted', new == 'Armor by 88 %s(+63)%s %sand stamina by 3%s for 60 %s(+30)%s min.' % (G, E, G, E, G, E), new)
    new, old, how = cmp('Slows the target by 30% and stuns it for 2 sec.', 'Slows the target by 40% for 3 sec.')
    check('a rank that loses words: they are red in the old text',
          old == 'Slows the target by %s30%s%% %sand stuns it%s for %s2%s sec.' % (R, E, R, E, R, E) and new == 'Slows the target by 40 %s(+10)%s%% for 3 %s(+1)%s sec.' % (G, E, G, E), (new, old))
    new, old, how = cmp('Heals 10 by 20 now.', 'Heals 30 by 40 and by 50 now.')
    check('the earliest words that fit are paired', new == 'Heals 30 %s(+20)%s by 40 %s(+20)%s %sand by 50%s now.' % (G, E, G, E, G, E), new)
    new, old, how = cmp('Heals the target for 5 over 3', 'Heals the target for 5 over 3. Instant.')
    check('a number that differs only by its full stop is no change', new == 'Heals the target for 5 over 3. %sInstant.%s' % (G, E) and old == 'Heals the target for 5 over 3', (new, old))
    new, old, how = cmp('First line.\n\nHeals 5.', 'First line.\n\nHeals 9 and more.')
    check('the spaces and line breaks of the text are kept', new == 'First line.\n\nHeals 9 %s(+4)%s %sand more.%s' % (G, E, G, E), repr(new))
    new, old, how = cmp('Summons a wolf to fight at your side.', 'Increases your armor by 30 for 5 min.')
    check('too little in common: no marks, the old rank\'s text as it is', new is None and old == 'Summons a wolf to fight at your side.' and how == 'apart', (new, old, how))
    new, old, how = cmp('Deals 5 fire damage.', 'Deals 5  fire damage.')
    check('other spacing only: nothing to mark', new is None and old is None and how == 'equal', (new, old, how))
    new, old, how = cmp('', R2)
    check('no text yet for the rank you have: to be asked for', new is None and old is None and how == 'wait', how)
    new, old, how = cmp(R1, '')
    check('... or for the new rank', how == 'wait', how)
    new, old, how = cmp(None, R2)
    check('no text at all: nothing', new is None and how == 'none', how)
    lua.execute('SECRET["hidden words"] = true')
    new, old, how = cmp('hidden words', R2)
    check('a hidden text is not read', new is None and how == 'none', how)
    check('half in common is enough, under half is not', lua.eval('RK.ALIKE') == 0.5)
    new, old, how = cmp('a b c d', 'a b x y')
    check('... half: marked', how == 'other', how)
    new, old, how = cmp('a b c d e', 'a b x y z')
    check('... two of five: not', how == 'apart', how)
    new, old, how = cmp('a b', 'a b c d e f')
    check('... counted against the SHORTER text: a short rank grown long is still marked', how == 'other' and new == 'a b %sc d e f%s' % (G, E), (new, how))
    new, old, how = cmp('Heals by 5 and by 7.', 'Heals by 9.')
    check('a part the new rank lost: the FIRST of two like parts is the one compared', new == 'Heals by 9 %s(+4)%s.' % (G, E) and old == 'Heals by %s5%s %sand by 7.%s' % (R, E, R, E), (new, old))

    # ── 4. into the tooltip
    lua.execute('''
    function show(e, lines)
      GameTooltip:Clear()
      for _, s in ipairs(lines) do GameTooltip:AddLine(s) end
      return RK.Write(GameTooltip, e, C_Spell.GetSpellDescription)
    end
    function counted(what) local t = MinimalUIDB.rankcmp or {} return t[RK.HOW[what]] or 0 end
    TEXT[11] = "Increases the friendly target's armor by 25 for 30 min."
    TEXT[12] = "Increases the friendly target's armor by 88 and all attributes by 3 for 1 hour."
    MOTW = { name = "Mark of the Wild", rank = "Rank 2", spellID = 12, have = { n = 1, id = 11 } }
    ''')
    how = lua.eval('show(MOTW, { "Mark of the Wild", "50 Mana", "Instant", TEXT[12] })')
    text = lua.eval('GameTooltip:Text()')
    want = '\n'.join(['Mark of the Wild', '50 Mana', 'Instant',
                      "Increases the friendly target's armor by 88 %s(+63)%s %sand all attributes by 3%s for %s1 hour.%s" % (G, E, G, E, G, E),
                      'Rank 2  (you have Rank 1)', ' ', 'Rank 1:',
                      "Increases the friendly target's armor by %s25%s for %s30 min.%s" % (R, E, R, E)])
    check('the picture\'s tooltip: the changes in its own description line, the rank you have below', text == want and how == 'other', text)
    check('... on record, with both texts', lua.eval('counted("other")') == 1 and lua.eval('MinimalUIDB.rankwords["Mark of the Wild"]') == lua.eval('TEXT[11] .. " || " .. TEXT[12]'))
    how = lua.eval('show(MOTW, { "Mark of the Wild", "A description worded some other way." })')
    check('the description line not found: the marked text is added', lua.eval('GameTooltip.lines[2].s') == 'A description worded some other way.'
          and lua.eval('GameTooltip.lines[4].s').startswith("Increases the friendly target's armor by 88 "), lua.eval('GameTooltip:Text()'))
    lua.execute('TEXT[21], TEXT[22] = "Summons a wolf to fight at your side.", "Increases your armor by 30 for 5 min."')
    how = lua.eval('show({ name = "Odd", rank = "Rank 2", spellID = 22, have = { n = 1, id = 21 } }, { "Odd", TEXT[22] })')
    check('too little in common: the description untouched, the old rank\'s text under it', how == 'apart' and lua.eval('GameTooltip:Text()') ==
          'Odd\nIncreases your armor by 30 for 5 min.\nRank 2  (you have Rank 1)\n \nRank 1:\nSummons a wolf to fight at your side.', lua.eval('GameTooltip:Text()'))
    how = lua.eval('show({ name = "New", rank = "Rank 1", spellID = 22 }, { "New", TEXT[22] })')
    check('a spell you have no rank of: its rank, nothing else', how is None and lua.eval('GameTooltip:Text()') == 'New\nIncreases your armor by 30 for 5 min.\nRank 1', lua.eval('GameTooltip:Text()'))
    how = lua.eval('show({ name = "Same", rank = "Rank 2", spellID = 22, have = { n = 2, id = 22 } }, { "Same", TEXT[22] })')
    check('the very rank you have: nothing compared', how is None and lua.eval('GameTooltip:NumLines()') == 3)
    how = lua.eval('show({ name = "No rank", spellID = 12, have = { n = 0, id = 11 } }, { "No rank", TEXT[12] })')
    check('a spell with no rank word: "What you know now:"', lua.eval('GameTooltip.lines[4].s') == 'What you know now:', lua.eval('GameTooltip:Text()'))
    lua.execute('TEXT[31] = "RAISE"')
    how = lua.eval('show({ name = "Gone", rank = "Rank 2", spellID = 12, have = { n = 1, id = 31 } }, { "Gone", TEXT[12] })')
    check('a spell the game raises on: nothing, nothing raised', how == 'none' and lua.eval('GameTooltip:NumLines()') == 3, how)
    lua.execute('for i = 1, 12 do TEXT[100 + i] = "a b c d " .. i; show({ name = "Spell " .. i, rank = "Rank 2", spellID = 12, have = { n = 1, id = 100 + i } }, { "x" }) end')
    check('the texts of eight spells are kept, no more', lua.eval('(function() local n = 0 for _ in pairs(MinimalUIDB.rankwords) do n = n + 1 end return n end)()') == 8)
    lua.execute('MinimalUIDB = nil')
    how = lua.eval('show(MOTW, { "Mark of the Wild", TEXT[12] })')
    check('no saved settings yet: compared all the same', how == 'other', how)
    lua.execute('MinimalUIDB = {}')

    # ── 5. a text the game has not loaded yet
    lua.execute('''
    TEXT[41] = ""
    LATE = { name = "Late", rank = "Rank 2", spellID = 12, have = { n = 1, id = 41 } }
    ROW = { entry = LATE }
    ENTERS = 0
    function enter(row)
      ENTERS = ENTERS + 1
      GameTooltip.owner = row
      local how = show(row.entry, { row.entry.name, TEXT[row.entry.spellID] })
      if how == "wait" then RK.Later(row, row.entry, enter) else row.rankTry = nil end
      return how
    end
    ''')
    how = lua.eval('enter(ROW)')
    check('no text yet: the game is asked for both ranks', how == 'wait' and list(lua.eval('ASKED').values()) == [41, 12], list(lua.eval('ASKED').values()))
    check('... and looked at again 0.3 s on', lua.eval('#LATER') == 1 and lua.eval('LATER[1].t') == 0.3)
    lua.execute('TEXT[41] = TEXT[11]; later()')
    check('... the text there by then: compared, and no further look', lua.eval('ENTERS') == 2 and lua.eval('#LATER') == 0 and lua.eval('ROW.rankTry') is None
          and lua.eval('GameTooltip.lines[2].s').find('(+63)') > 0, lua.eval('GameTooltip:Text()'))
    lua.execute('TEXT[41] = ""; ENTERS = 0; enter(ROW); for i = 1, 10 do later() end')
    check('a text that never comes: four more looks, then no more', lua.eval('ENTERS') == 5 and lua.eval('#LATER') == 0, lua.eval('ENTERS'))
    lua.execute('ROW.rankTry = nil; ENTERS = 0; enter(ROW); GameTooltip.owner = nil; later()')
    check('the mouse gone from the row: not looked at again', lua.eval('ENTERS') == 1 and lua.eval('#LATER') == 0, lua.eval('ENTERS'))
    lua.execute('ROW.rankTry = nil; ENTERS = 0; enter(ROW); ROW.entry = MOTW; later()')
    check('the row showing another spell by then: not looked at again', lua.eval('ENTERS') == 1, lua.eval('ENTERS'))
    lua.execute('ROW.entry = LATE; ROW.rankTry = nil; ENTERS = 0; C_Spell.RequestLoadSpellData = nil; enter(ROW); later()')
    check('a game with no asking: still looked at again', lua.eval('ENTERS') == 2, lua.eval('ENTERS'))

    # ── 6. the row itself (Trainer.lua as written)
    i = SRC.index('    r:SetScript("OnEnter", function(self)')
    row = SRC[i:SRC.index('    r:SetScript("OnClick"', i)]
    check('the row writes through it and looks again while it waits',
          'RK.Write(GameTooltip, e, C_Spell and C_Spell.GetSpellDescription)' in row and 'RK.Later(self, e, self:GetScript("OnEnter"))' in row)
    check('... and leaving the row ends the looks', row.count('self.rankTry = nil') == 2)
    check('the comparison of before is gone', 'compareText' not in SRC)

print('passed %d of %d' % (n[0] - len(fails), n[0]))
sys.exit(1 if fails else 0)
