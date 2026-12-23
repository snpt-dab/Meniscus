"""The pill and the question that destroy the cheapest stack, tried outside the game.

Asked for: "when my bags are full, and the popup mid-screen allows me to
destroy the cheapest item i have, i need it to say how much money i'm
destroying if i select that option". Run here: moneyText and the block of
Bags.lua from the pill's comment to B.DropLine, as they stand.

    PYTHONPATH=<folder with lupa> python dist/tests/bag_destroy.py [-v] [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Bags.lua'), encoding='utf-8').read()
MONEY = SRC[SRC.index('local function moneyText(c)'):]
MONEY = MONEY[:MONEY.index('\nend\n') + 5]
BLOCK = SRC[SRC.index('-- With the "Cheapest: ..." warning comes a pill'):SRC.index('function B.DropLine(')]

HEAD = r"""
SLOT = {}            -- what lies in bag 0: [slot] = { hyperlink, stackCount, isLocked }
SHOWN, DELETED, SAID, PILL = {}, {}, {}, nil
CURSOR = nil
B = {}
ns = { Print = function(_, m) SAID[#SAID + 1] = m end }
function ns.Pill(parent, label, onClick)
    PILL = { label = label, onClick = onClick, shown = true }
    function PILL:SetLabel(l) self.label = l end
    function PILL:Show() self.shown = true end
    function PILL:Hide() self.shown = false end
    function PILL:SetFrameStrata() end
    function PILL:SetPoint() end
    return PILL
end
UIParent = {}
StaticPopupDialogs = {}
function StaticPopup_Show(which, a, b, data) SHOWN[#SHOWN + 1] = { which = which, text = string.format(StaticPopupDialogs[which].text, a, b), data = data } end
C_Timer = { After = function() end }
function ClearCursor() CURSOR = nil end
function GetCursorInfo() return CURSOR and "item" end
function DeleteCursorItem() DELETED[#DELETED + 1] = CURSOR; SLOT[CURSOR] = nil; CURSOR = nil end
local function secret() return false end
local function num(v) return type(v) == "number" end
local function itemInfo(bag, slot) return bag == 0 and SLOT[slot] or nil end
local function pickup(bag, slot) if SLOT[slot] then CURSOR = slot end end
"""
lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.globals().SRC = HEAD + MONEY + BLOCK
lua.execute('assert(loadstring(SRC, "Bags.lua (destroy the cheapest)"))()')
ev = lua.eval

checks, fails = 0, []
def check(what, ok, got=None):
    global checks
    checks += 1
    if not ok: fails.append(what); print('FAIL', what, '| got:', got)
    elif VERBOSE: print('ok  ', what)
def coins(text):
    """The numbers in a money text, gold silver copper as written, the pictures taken out."""
    import re
    return [int(n) for n in re.findall(r'(\d+)\|T', text)]

LINK = '|cffffffff|Hitem:2589::::::::|h[Linen Cloth]|h|r'
lua.globals().LINK = LINK
lua.execute('SLOT[3] = { hyperlink = LINK, stackCount = 4 }; B.OfferDestroy({ bag = 0, slot = 3, link = LINK, count = 4, worth = 4 * 113, icon = 1 })')
lab = ev('PILL.label')
check('a the pill names the stack, how many, and what it sells for (4 at 1s 13c: 4s 52c)',
      lab.startswith('Destroy Linen Cloth  x4') and coins(lab) == [4, 52] and ev('PILL.shown') is True, lab)
lua.execute('PILL.onClick(PILL)')
t = ev('SHOWN[1].text')
check('b the question names it and says what it sells for, on a line of its own',
      t.split('\n')[0] == 'Destroy %s?' % LINK and t.split('\n')[1].startswith('Sells for ') and coins(t.split('\n')[1]) == [4, 52] and ev('PILL.shown') is False, t)
lua.execute('SHOWN = {}; SLOT[3].stackCount = 6; B.OfferDestroy({ bag = 0, slot = 3, link = LINK, count = 4, worth = 4 * 113, icon = 1 }); SLOT[3].stackCount = 7; PILL.onClick(PILL)')
check('c a stack grown since the offer: the question says what is there NOW (7: 7s 91c)', coins(ev('SHOWN[1].text').split('\n')[1]) == [7, 91], ev('SHOWN[1].text'))
lua.execute('StaticPopupDialogs.MENISCUS_DESTROY.OnAccept(nil, SHOWN[1].data)')
check('d Yes: that stack is destroyed', list(ev('DELETED').values()) == [3] and ev('SLOT[3]') is None, list(ev('DELETED').values()))
lua.execute('DELETED, SHOWN = {}, {}; SLOT[5] = { hyperlink = LINK, stackCount = 1 }; B.OfferDestroy({ bag = 0, slot = 5, link = LINK, count = 1, worth = 20113, icon = 1 })')
lab = ev('PILL.label')
check('e one alone: no count; gold, silver and copper', 'x1' not in lab and coins(lab) == [2, 1, 13], lab)
lua.execute('SLOT[5] = { hyperlink = "|h[Other]|h", stackCount = 9 }; PILL.onClick(PILL)')
check('f another thing in the slot by then: the price as offered, never the other thing\'s count', coins(ev('SHOWN[1].text')) == [2, 1, 13], ev('SHOWN[1].text'))
lua.execute('StaticPopupDialogs.MENISCUS_DESTROY.OnAccept(nil, SHOWN[1].data)')
check('g and nothing is destroyed, said so', list(ev('DELETED').values()) == [] and len(ev('SAID')) == 1 and ev('SLOT[5]') is not None)
lua.execute('SHOWN = {}; SLOT[6] = { hyperlink = LINK, stackCount = 2 }; B.OfferDestroy({ bag = 0, slot = 6, link = LINK, count = 2, icon = 1 }); PILL.onClick(PILL)')
check('h no price known: the pill and the question without one, no fault', ev('PILL.label') == 'Destroy Linen Cloth  x2' and ev('SHOWN[1].text') == 'Destroy %s?\n' % LINK, ev('PILL.label'))

print('%d checks, %d failed' % (checks, len(fails)))
sys.exit(1 if fails else 0)
