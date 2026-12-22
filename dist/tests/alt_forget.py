"""One character taken off the file (the Roster's Forget, /men alts forget <name>).

An addon is never told that a character was deleted, so it stayed on file
until now. Alts.lua is loaded WHOLE into a stand-in game (the world of
roster_view.py, its part 3), a login is played, and other characters are put
on file as the saved file holds them: the roster's record, everything kept
under "Name-Realm", the mail's list of your own names.

    PYTHONPATH=<folder with lupa> python dist/tests/alt_forget.py [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..')
ALTS = io.open(os.path.join(ADDON, 'Alts.lua'), encoding='utf-8').read()
EXTRAS = io.open(os.path.join(ADDON, 'Extras.lua'), encoding='utf-8').read()
RV = io.open(os.path.join(HERE, 'roster_view.py'), encoding='utf-8').read()
W0 = RV.index('WORLD = r"""') + len('WORLD = r"""')
WORLD = RV[W0:RV.index('"""', W0)]

fails, checks = [], 0


def check(name, ok, got=None):
    global checks
    checks += 1
    if not ok:
        fails.append(name)
        print('FAIL', name, '' if got is None else '| got: ' + str(got)[:300])


WIRE = r"""
function issecretvalue(v) return v == HIDDEN end
function wipe(t) for k in pairs(t) do t[k] = nil end return t end
HANDLER, EVENTS = nil, {}
function CreateFrame()
  local f = {}
  function f:RegisterEvent(e) EVENTS[e] = true end
  function f:SetScript(what, fn) if what == "OnEvent" then HANDLER = fn end end
  return f
end
ns.commands = {}
function ns:NewModule() return {} end
function ns:RealmName() return "Twin Peaks" end
function GetRealmName() return "Twin Peaks" end
SAID, RESETS, HEARD = {}, 0, 0
function ns:Print(...) SAID[#SAID + 1] = table.concat({ ... }, " ") end
function ns.RecipeIndexReset() RESETS = RESETS + 1 end
C_SkillInfo.GetSkillLineInfo = function() return nil end
function runDelay(d)
  local t = TIMERS
  TIMERS = {}
  local keep = {}
  for _, x in ipairs(t) do if x[1] == d then x[2]() else keep[#keep + 1] = x end end
  for _, x in ipairs(TIMERS) do keep[#keep + 1] = x end
  TIMERS = keep
end
function book() return MinimalUIDB.roster and MinimalUIDB.roster["Twin Peaks"] end
"""

# What the saved file holds of the others. Ann is the one to go.
FILE = r"""
local db = MinimalUIDB
local b = book()
b.Ann = { c = "MAGE", l = 12, t = 5, fa = "Alliance", g = { [5] = "robe" }, p = { Tailoring = { t = 5, r = { [100] = { n = "Robe" } } } } }
b.Bea = { c = "ROGUE", l = 30, t = 6, fa = "Alliance", g = { [5] = "vest" } }
b.Annabel = { c = "PRIEST", l = 8, t = 7, fa = "Alliance", g = {} }
db.roster.Other = { Ann = { c = "HUNTER", l = 44, t = 1 } }
db.inv = { ["Ann-Twin Peaks"] = { bags = { [1] = 2 }, bank = { [5] = 1 } }, ["Bea-Twin Peaks"] = { bags = {}, bank = {} },
           ["Ann-Other"] = { bags = {}, bank = {} }, ["Annabel-Twin Peaks"] = { bags = {}, bank = {} } }
db.recipes = { ["Ann-Twin Peaks"] = { [7] = { n = "Robe", r = {} } }, ["Bea-Twin Peaks"] = {} }
db.keepBuff = { ["Ann-Twin Peaks"] = {} }
db.petDied = { ["Ann-Twin Peaks"] = true }
db.usage = { ["Ann-Twin Peaks"] = { seen = {} }, ["Bea-Twin Peaks"] = { seen = {} } }
db.profiles = { Default = {}, ["Ann-Twin Peaks"] = { a = 1 } }
db.arena = { ["Ann-Twin Peaks"] = { deck = 1 } }
db.arenalog = { ["Ann-Twin Peaks"] = 1 }
db.chars = { ["Ann-Twin Peaks"] = "Default", ["Bea-Twin Peaks"] = "Default", ["Annabel-Twin Peaks"] = "Default",
             TwinPeaks = { ["Ann Smith"] = true, Bea = true, ["Annabel Lee"] = true, Me = true }, Other = { Ann = true } }
db.errors = { "a line that names Ann-Twin Peaks in words" }
db.realmName = "Twin Peaks"
"""


def game(before=''):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(WORLD)
    lua.execute(WIRE)
    lua.execute(before)
    lua.globals().SRC = ALTS
    lua.execute('assert(loadstring(SRC, "Alts.lua"))("Meniscus", ns) A = ns.Alts A:OnInit({}) runDelay(6)')
    return lua


# ── 1. Forget, by the pill ───────────────────────────────────────────────────
lua = game()
check('1a the login puts you on file', lua.eval('book() and book().Me and book().Me.c') == 'SHAMAN')
lua.execute(FILE)
lua.execute('A.Listen(function() HEARD = HEARD + 1 end)')
check('1b before: four on file', lua.eval('#A.Roster()') == 4, lua.eval('#A.Roster()'))
lua.execute('OK, WHY = A.Forget("Me")')
check('1c never the character you are on', lua.eval('OK') is False and lua.eval('WHY') == 'you are on that character' and lua.eval('book().Me ~= nil') is True,
      lua.eval('WHY'))
lua.execute('OK, WHY = A.Forget("Zed")')
check('1d a name not on file: no', lua.eval('OK') is False and lua.eval('WHY') == 'no such character on file', lua.eval('WHY'))
lua.execute('OK, WHY = A.Forget(nil) OK2 = A.Forget("")')
check('1e no name: no', lua.eval('OK') is False and lua.eval('OK2') is False)
check('1f so far nothing was written down or made anew', lua.eval('MinimalUIDB.altforget') is None and lua.eval('RESETS') == 0)
lua.execute('OK, N = A.Forget("Ann")')
check('1g Ann: done', lua.eval('OK') is True, lua.eval('N'))
check('1h ... from eight places', lua.eval('N') == 8, lua.eval('N'))
check('1i her record is gone from the roster, the others stay', lua.eval('book().Ann') is None and lua.eval('book().Bea.l') == 30
      and lua.eval('book().Annabel.l') == 8 and lua.eval('book().Me.c') == 'SHAMAN' and lua.eval('#A.Roster()') == 3)
check('1j everything under her own key is gone', all(lua.eval('MinimalUIDB.%s["Ann-Twin Peaks"]' % t) is None
                                                      for t in ('inv', 'recipes', 'keepBuff', 'petDied', 'usage', 'chars')))
check('1k another of yours whose name begins the same keeps everything', lua.eval('MinimalUIDB.inv["Annabel-Twin Peaks"] ~= nil') is True
      and lua.eval('MinimalUIDB.chars["Annabel-Twin Peaks"]') == 'Default' and lua.eval('MinimalUIDB.chars.TwinPeaks["Annabel Lee"]') is True)
check('1l Bea keeps everything', lua.eval('MinimalUIDB.inv["Bea-Twin Peaks"] ~= nil') is True and lua.eval('MinimalUIDB.usage["Bea-Twin Peaks"] ~= nil') is True
      and lua.eval('MinimalUIDB.chars["Bea-Twin Peaks"]') == 'Default' and lua.eval('MinimalUIDB.chars.TwinPeaks.Bea') is True)
check('1m her name is gone from the mail\'s list, kept under the realm without its space',
      lua.eval('MinimalUIDB.chars.TwinPeaks["Ann Smith"]') is None and lua.eval('MinimalUIDB.chars.TwinPeaks.Me') is True)
check('1n one of that name on another realm stays', lua.eval('MinimalUIDB.roster.Other.Ann.l') == 44 and lua.eval('MinimalUIDB.inv["Ann-Other"] ~= nil') is True
      and lua.eval('MinimalUIDB.chars.Other.Ann') is True)
check('1o the layouts stay, and the card game\'s tables', lua.eval('MinimalUIDB.profiles["Ann-Twin Peaks"].a') == 1
      and lua.eval('MinimalUIDB.arena["Ann-Twin Peaks"].deck') == 1 and lua.eval('MinimalUIDB.arenalog["Ann-Twin Peaks"]') == 1)
check('1p a list of words is left alone', lua.eval('#MinimalUIDB.errors') == 1)
check('1q the recipe indexes are made anew', lua.eval('RESETS') == 1, lua.eval('RESETS'))
lua.execute('runDelay(0.4)')
check('1r the windows are told', lua.eval('HEARD') == 1, lua.eval('HEARD'))
line = str(lua.eval('MinimalUIDB.altforget and MinimalUIDB.altforget[1]'))
check('1s on record: how, what it was, from where', lua.eval('#MinimalUIDB.altforget') == 1 and
      'by the pill: a level 12 MAGE taken off the file, from 8 places (roster, inv, keepBuff, petDied, recipes, usage, layout, mail)' in line, line)
check('1t ... and not by name', 'Ann' not in line, line)
lua.execute('OK, WHY = A.Forget("Ann")')
check('1u a second time: no such character', lua.eval('OK') is False and lua.eval('#MinimalUIDB.altforget') == 1)

# ── 2. The command ───────────────────────────────────────────────────────────
lua = game()
lua.execute(FILE)
check('2a a name in any case is found', lua.eval('A.FindName("ann")') == 'Ann' and lua.eval('A.FindName("ANNABEL")') == 'Annabel'
      and lua.eval('A.FindName("Bea")') == 'Bea' and lua.eval('A.FindName("zed")') is None and lua.eval('A.FindName("")') is None)
lua.execute('ns.commands.alts("forget zed", "forget Zed")')
check('2b /men alts forget <a name not on file>: said, and nothing goes',
      lua.eval('SAID[#SAID]') == 'Alts: no character of that name on file for this realm.' and lua.eval('#A.Roster()') == 4, lua.eval('SAID[#SAID]'))
lua.execute('ns.commands.alts("forget me", "forget Me")')
check('2c ... your own: said, and nothing goes', lua.eval('SAID[#SAID]') == 'Alts: not done: you are on that character.' and lua.eval('#A.Roster()') == 4,
      lua.eval('SAID[#SAID]'))
lua.execute('ns.commands.alts("forget  ann ", "forget  ann ")')
check('2d ... a name: that one goes, by the command', lua.eval('SAID[#SAID]') == 'Alts: Ann was taken off the file.' and lua.eval('book().Ann') is None
      and lua.eval('book().Annabel ~= nil') is True and 'by the command: a level 12 MAGE' in str(lua.eval('MinimalUIDB.altforget[1]')), lua.eval('SAID[#SAID]'))
lua.execute('ns.commands.alts("forget", "forget")')
check('2e /men alts forget alone still clears the realm, and you are read again',
      lua.eval('book().Bea') is None and lua.eval('book().Annabel') is None and lua.eval('book().Me.c') == 'SHAMAN'
      and 'were cleared' in str(lua.eval('SAID[#SAID]')), lua.eval('SAID[#SAID]'))

# ── 3. Another class under a name on file ────────────────────────────────────
OLD = r"""
MinimalUIDB.roster = { ["Twin Peaks"] = { Me = { c = "%s", l = 40, t = 1, sk = { "Fire", 1, 1, 0 }, g = { [1] = "hat" },
                                                 p = { Tailoring = { t = 1, r = { [100] = { n = "Robe" } } } } } } }
MinimalUIDB.recipes = { ["Me-Twin Peaks"] = { [7] = { n = "Robe", r = {} } } }
MinimalUIDB.inv = { ["Me-Twin Peaks"] = { bags = { [1] = 2 }, bank = { [5] = 1 }, tabs = { { [9] = 3 } }, at = 77 } }
MinimalUIDB.keepBuff = { ["Me-Twin Peaks"] = { "Arcane Intellect" } }
KEPT, KEPTREC, KEPTINV = MinimalUIDB.roster["Twin Peaks"].Me, MinimalUIDB.recipes["Me-Twin Peaks"], MinimalUIDB.inv["Me-Twin Peaks"]
"""
lua = game(OLD % 'MAGE')
check('3a the record is the same table, begun anew', lua.eval('book().Me == KEPT') is True and lua.eval('KEPT.c') == 'SHAMAN' and lua.eval('KEPT.l') == 16
      and lua.eval('KEPT.p') is None and lua.eval('KEPT.sk == nil or KEPT.sk[1] ~= "Fire"') is True, (lua.eval('KEPT.c'), lua.eval('KEPT.l')))
check('3b the old one\'s recipes are emptied where they are', lua.eval('MinimalUIDB.recipes["Me-Twin Peaks"] == KEPTREC') is True and lua.eval('next(KEPTREC)') is None)
check('3c what it carried: the bank emptied, the bags left to be read again',
      lua.eval('MinimalUIDB.inv["Me-Twin Peaks"] == KEPTINV') is True and lua.eval('next(KEPTINV.bank)') is None and lua.eval('next(KEPTINV.tabs)') is None
      and lua.eval('KEPTINV.at') is None and lua.eval('KEPTINV.bags[1]') == 2)
check('3d settings of one character are left', lua.eval('MinimalUIDB.keepBuff["Me-Twin Peaks"][1]') == 'Arcane Intellect')
line = str(lua.eval('MinimalUIDB.altforget and MinimalUIDB.altforget[1]'))
check('3e on record', lua.eval('#MinimalUIDB.altforget') == 1 and 'another class under a name on file (MAGE then, SHAMAN now): begun anew' in line, line)
check('3f the indexes made anew', lua.eval('RESETS') == 1)
lua.execute('for _ = 1, 3 do A.ReadNow() end')
check('3g a later reading does not do it again', lua.eval('#MinimalUIDB.altforget') == 1 and lua.eval('RESETS') == 1)
lua = game(OLD % 'SHAMAN')
check('3h the same class under the name: nothing is thrown away', lua.eval('KEPT.p ~= nil') is True and lua.eval('next(KEPTREC) ~= nil') is True
      and lua.eval('KEPTINV.bank[5]') == 1 and lua.eval('MinimalUIDB.altforget') is None and lua.eval('KEPT.l') == 16)

# ── 4. The record keeps eight ────────────────────────────────────────────────
lua = game()
lua.execute('for i = 1, 11 do book()["Alt" .. i] = { c = "ROGUE", l = i } end for i = 1, 11 do A.Forget("Alt" .. i) end')
check('4a eight lines, the oldest gone', lua.eval('#MinimalUIDB.altforget') == 8 and 'a level 4 ROGUE' in str(lua.eval('MinimalUIDB.altforget[1]'))
      and 'a level 11 ROGUE' in str(lua.eval('MinimalUIDB.altforget[8]')), lua.eval('MinimalUIDB.altforget[1]'))

# ── 5. In the source ─────────────────────────────────────────────────────────
check('5a Extras.lua gives the way to make its indexes anew', 'function ns.RecipeIndexReset() useIndex, makeIndex = nil, nil end' in EXTRAS)
check('5b the help names the command', '/men alts forget <name>' in io.open(os.path.join(ADDON, 'Panel.lua'), encoding='utf-8').read())

print('%d checks, %d failed' % (checks, len(fails)))
sys.exit(1 if fails else 0)
