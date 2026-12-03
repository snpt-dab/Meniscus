"""Stack from bags, and which bag numbers are yours (Bank.lua `deposit`, Core.lua `ns.BagLast`, 0.1.826).

Reported 2026-12-02 with a screenshot: the bank holds Pyrite, the mining
pack holds Pyrite, and "Stack from bags" answers "Nothing in your bags that
the bank already holds". The saved bag layouts say the mining pack sits in
bag number 5 on this game (a fifth place, after the four ordinary ones); the
walk over the bags stopped at four. The game's source says the bank's own
bags start after ALL the carried ones (ITEM_INVENTORY_BANK_BAG_OFFSET =
NUM_TOTAL_EQUIPPED_BAG_SLOTS), where four places of ours said "after four".

The real code is run: Core.lua's two answers, Bank.lua's helpers and its
deposit, against bags that can be picked from and put into.

    PYTHONPATH=<pylib> python dist/tests/bank_stack.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
ADDON = sys.argv[1] if len(sys.argv) > 1 else HERE
def source(name):
    p = os.path.join(ADDON, name)
    if not os.path.exists(p): p = os.path.join(HERE, name)
    return io.open(p, encoding='utf-8').read()
CORE, BANK, EXTRAS = source('Core.lua'), source('Bank.lua'), source('Extras.lua')
NUMBERS = CORE[CORE.index('function ns.BagLast()'):CORE.index('-- ── end of bag numbers')]
HELPERS = BANK[BANK.index('local function num(v)'):BANK.index('-- ── Buying space')]
DEPOSIT = BANK[BANK.index('-- ── Deposit what the bank already holds'):BANK.index('local function build()')]

n, fails = [0], []
def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' | ' + str(got)))

HEAD = r'''
ns = {}
PRINTS, ERRS, MOVES = {}, {}, 0
function ns:Print(s) PRINTS[#PRINTS + 1] = s end
function ns.Call(fn, ...)
  if not fn then return nil end
  local ok, a, b, c = pcall(fn, ...)
  if ok then return a, b, c end
end
call = ns.Call
function secret() return false end
BK, T = {}, { text = { 1, 1, 1 } }
BANK_CONTAINER = -1
-- [bag] = { size, family, slots = { [slot] = { id, count } } }; FITS[family][id] = it may go in
BAGS, MAXSTACK, FITS = {}, {}, {}
local function maxOf(id) return MAXSTACK[id] or 1 end
CC = {
  GetContainerNumSlots = function(bag) local b = BAGS[bag] return b and b.size or 0 end,
  GetContainerItemInfo = function(bag, slot)
    local s = BAGS[bag] and BAGS[bag].slots[slot]
    if not s then return nil end
    return { itemID = s[1], stackCount = s[2], isLocked = s.locked or false }
  end,
  GetContainerNumFreeSlots = function(bag)
    local b = BAGS[bag]
    if not b then return 0, 0 end
    local used = 0
    for _ in pairs(b.slots) do used = used + 1 end
    return b.size - used, b.family or 0
  end,
  PickupContainerItem = function(bag, slot)
    local b = BAGS[bag]
    if not b or slot > b.size then return end
    local s = b.slots[slot]
    if not CURSOR then
      if s then CURSOR = { s[1], s[2], bag, slot }; s.locked = true end
      return
    end
    local from = BAGS[CURSOR[3]]
    if bag == CURSOR[3] and slot == CURSOR[4] then s.locked = nil; CURSOR = nil return end -- put back
    if (b.family or 0) ~= 0 and not (FITS[b.family] and FITS[b.family][CURSOR[1]]) then return end -- refused
    if not s then
      b.slots[slot] = { CURSOR[1], CURSOR[2] }
    elseif s[1] == CURSOR[1] and s[2] + CURSOR[2] <= maxOf(s[1]) then
      s[2] = s[2] + CURSOR[2]
    else
      return -- (a swap: not something the deposit should ever ask for)
    end
    from.slots[CURSOR[4]] = nil
    MOVES = MOVES + 1
    CURSOR = nil
  end,
}
function CursorHasItem() return CURSOR ~= nil end
function ClearCursor()
  if CURSOR then BAGS[CURSOR[3]].slots[CURSOR[4]].locked = nil; CURSOR = nil end
end
C_Item = { GetItemMaxStackSizeByID = maxOf }
UIErrorsFrame = { AddMessage = function(_, s) ERRS[#ERRS + 1] = s end }
C_Timer = { NewTicker = function(dt, fn)
  local t = { fn = fn }
  function t:Cancel() self.dead = true end
  TICKER = t
  return t
end }
function run()
  local k = 0
  while TICKER and not TICKER.dead and k < 500 do TICKER.fn(TICKER); k = k + 1 end
  TICKER = nil
  return k
end
SHOWN = true
win = { IsShown = function() return SHOWN end }
function count(bag, id)
  local c, stacks = 0, 0
  for _, s in pairs(BAGS[bag].slots) do if s[1] == id then c = c + s[2]; stacks = stacks + 1 end end
  return c, stacks
end
function list(t) local o = {} for i, v in ipairs(t) do o[i] = tostring(v) end return table.concat(o, ",") end
PYRITE, SILVER, TIN, PICK, BREAD = 1001, 1002, 1003, 2001, 9
MAXSTACK[PYRITE], MAXSTACK[SILVER], MAXSTACK[TIN], MAXSTACK[BREAD] = 20, 20, 20, 20
FITS[1024] = { [PYRITE] = true, [SILVER] = true, [TIN] = true, [PICK] = true }
'''
def world(setup, numbers=None, helpers=None, deposit=None):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(HEAD + setup + chr(10) + (numbers or NUMBERS))
    lua.execute((helpers or HELPERS) + (deposit or DEPOSIT) + '\nfunction click() deposit() return run() end')
    return lua, lua.globals()

# The game as the saved layouts show it: four bags and a fifth place, a bank kept in tabs.
THIS_GAME = r'''
NUM_BAG_SLOTS, NUM_REAGENTBAG_SLOTS, NUM_TOTAL_EQUIPPED_BAG_SLOTS, ITEM_INVENTORY_BANK_BAG_OFFSET, NUM_BANKBAGSLOTS = 4, 1, 5, 5, 7
'''
TABS = r'''
Enum = { BankType = { Character = 0 } }
C_Bank = { FetchPurchasedBankTabData = function() return { { ID = 100 } } end }
BAGS[100] = { size = 48, family = 0, slots = { [1] = { 77, 2 }, [2] = { PYRITE, 3 }, [3] = { SILVER, 1 }, [4] = { 78, 2 }, [5] = { 79, 1 } } }
'''
PACK = r'''
BAGS[0] = { size = 20, family = 0, slots = { [1] = { BREAD, 4 } } }
BAGS[1] = { size = 6, family = 0, slots = {} }
BAGS[5] = { size = 4, family = 1024, slots = { [1] = { PICK, 1 }, [3] = { PYRITE, 3 }, [4] = { SILVER, 1 } } }
'''

# A. The report.
lua, g = world(THIS_GAME + TABS + PACK)
g.click()
check('A1 the Pyrite left the mining pack', g.count(5, g.PYRITE)[0] == 0, g.count(5, g.PYRITE))
check('A2 and the silver', g.count(5, g.SILVER)[0] == 0)
c, stacks = g.count(100, g.PYRITE)
check('A3 the bank holds it on the stack that was there', (c, stacks) == (6, 1), (c, stacks))
check('A4 the chat says two stacks went in', list(g.PRINTS.values()) == ['Deposited 2 stacks.'], list(g.PRINTS.values()))
check('A5 the pick stays (the bank has none)', g.count(5, g.PICK)[0] == 1)
check('A6 the bread stays', g.count(0, g.BREAD)[0] == 4)
check('A7 two things moved, no more', g.MOVES == 2, g.MOVES)
check('A8 nothing left in the hand', not g.CursorHasItem())
g.click()
check('A9 a second click says there is nothing more', list(g.PRINTS.values())[-1] == 'Nothing in your bags that the bank already holds.', list(g.PRINTS.values()))

# B. The ordinary bags as before.
lua, g = world(THIS_GAME + TABS + PACK + 'BAGS[1].slots[2] = { PYRITE, 5 }; BAGS[0].slots[7] = { SILVER, 2 }')
g.click()
check('B1 from the backpack, a bag and the pack', g.MOVES == 4 and list(g.PRINTS.values()) == ['Deposited 4 stacks.'], (g.MOVES, list(g.PRINTS.values())))
check('B2 all the Pyrite is in the bank', g.count(100, g.PYRITE)[0] == 11 and g.count(1, g.PYRITE)[0] == 0, g.count(100, g.PYRITE))

# C. A stack with no room for it: a free slot instead.
lua, g = world(THIS_GAME + TABS + PACK + 'BAGS[100].slots[2] = { PYRITE, 19 }')
g.click()
c, stacks = g.count(100, g.PYRITE)
check('C1 beside the full stack, not onto it', (c, stacks) == (22, 2), (c, stacks))

# D. The bank is full.
lua, g = world(THIS_GAME + TABS + PACK + 'BAGS[100] = { size = 2, family = 0, slots = { [1] = { PYRITE, 20 }, [2] = { 78, 1 } } }')
g.click()
check('D1 nothing moved', g.MOVES == 0 and g.count(5, g.PYRITE)[0] == 3, g.MOVES)
check('D2 it says the bank is full', list(g.ERRS.values()) == ['The bank is full.'], list(g.ERRS.values()))
check('D3 the Pyrite in the pack is not left locked in the hand', not g.CursorHasItem())

# E. The bank's window is shut: nothing.
lua, g = world(THIS_GAME + TABS + PACK + 'SHOWN = false')
g.click()
check('E1 nothing moved with the window shut', g.MOVES == 0 and len(list(g.PRINTS.values())) == 0, g.MOVES)

# F. This game's bag numbers with a bank kept in bags: bag 5 is yours, the bank's start at 6.
CLASSIC_BANK = r'''
BAGS[-1] = { size = 24, family = 0, slots = { [1] = { PYRITE, 3 } } }
BAGS[6] = { size = 6, family = 0, slots = { [1] = { SILVER, 1 } } }
'''
lua, g = world(THIS_GAME + PACK + CLASSIC_BANK + 'BAGS[5].slots[2] = { TIN, 4 }')
check('F1 the bank is its own slots and bag 6', g.list(g.BK.BankBags(g.BK)) == '-1,6', g.list(g.BK.BankBags(g.BK)))
g.click()
check('F2 Pyrite and silver went in', g.count(-1, g.PYRITE)[0] == 6 and g.count(6, g.SILVER)[0] == 2, (g.count(-1, g.PYRITE), g.count(6, g.SILVER)))
check('F3 what is only in the pack is not "held by the bank"', g.count(5, g.TIN)[0] == 4 and g.count(5, g.PICK)[0] == 1, g.count(5, g.TIN))
check('F4 two stacks, said so', g.MOVES == 2 and list(g.PRINTS.values()) == ['Deposited 2 stacks.'], (g.MOVES, list(g.PRINTS.values())))

# G. A game with four bags and no fifth place: bag 5 is the bank's first.
OLD_GAME = r'''
NUM_BAG_SLOTS, NUM_BANKBAGSLOTS = 4, 6
BAGS[0] = { size = 16, family = 0, slots = {} }
BAGS[1] = { size = 6, family = 0, slots = { [2] = { PYRITE, 2 } } }
BAGS[-1] = { size = 24, family = 0, slots = {} }
BAGS[5] = { size = 6, family = 0, slots = { [1] = { PYRITE, 3 }, [2] = { TIN, 1 } } }
'''
lua, g = world(OLD_GAME)
check('G1 the bank is its own slots and bag 5', g.list(g.BK.BankBags(g.BK)) == '-1,5', g.list(g.BK.BankBags(g.BK)))
g.click()
check('G2 the Pyrite from the bag joined the bank bag\'s stack', g.count(5, g.PYRITE) == (5, 1) and g.count(1, g.PYRITE)[0] == 0, g.count(5, g.PYRITE))
check('G3 one stack moved: the bank bag is not emptied into itself', g.MOVES == 1 and list(g.PRINTS.values()) == ['Deposited 1 stack.'], (g.MOVES, list(g.PRINTS.values())))

# H. The two answers by themselves.
def answers(setup):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute('ns = {}\n' + setup + NUMBERS)
    return lua.eval('ns.BagLast()'), lua.eval('ns.BankBagFirst()')
check('H1 this game', answers('NUM_BAG_SLOTS, NUM_REAGENTBAG_SLOTS, NUM_TOTAL_EQUIPPED_BAG_SLOTS, ITEM_INVENTORY_BANK_BAG_OFFSET = 4, 1, 5, 5\n') == (5, 6))
check('H2 four bags only', answers('NUM_BAG_SLOTS = 4\n') == (4, 5), answers('NUM_BAG_SLOTS = 4\n'))
check('H3 a fifth place and no total given', answers('NUM_BAG_SLOTS, NUM_REAGENTBAG_SLOTS = 4, 1\n') == (5, 6))
check('H4 a fifth place named but none there', answers('NUM_BAG_SLOTS, NUM_REAGENTBAG_SLOTS = 4, 0\n') == (4, 5))
check('H5 nothing given at all', answers('') == (4, 5), answers(''))
check('H6 the game\'s own offset wins', answers('NUM_BAG_SLOTS, NUM_TOTAL_EQUIPPED_BAG_SLOTS, ITEM_INVENTORY_BANK_BAG_OFFSET = 4, 5, 7\n') == (5, 8))

# I. Nobody says "the bank's bags start after four" any more.
for name, src in (('Bank.lua', BANK), ('Extras.lua', EXTRAS)):
    check('I ' + name + ': no bank bag counted from four', src.count('(_G.NUM_BAG_SLOTS or 4) + 1') == 0 and src.count('(_G.NUM_BAG_SLOTS or 4) + i') == 0,
          src.count('(_G.NUM_BAG_SLOTS or 4) + 1'))
check('I the bank asks in two places', BANK.count('ns.BankBagFirst()') == 2, BANK.count('ns.BankBagFirst()'))
check('I the counts and the layout ask too', EXTRAS.count('ns.BankBagFirst()') == 2, EXTRAS.count('ns.BankBagFirst()'))

# J. As it was: the report's answer.
OLD = DEPOSIT.replace('for bag = 0, ns.BagLast() do', 'for bag = 0, (_G.NUM_BAG_SLOTS or 4) do')
check('J0 the old way could be put back', OLD != DEPOSIT)
lua, g = world(THIS_GAME + TABS + PACK, deposit=OLD)
g.click()
check('J1 the old way says what the screenshot says', g.MOVES == 0 and list(g.PRINTS.values()) == ['Nothing in your bags that the bank already holds.'], list(g.PRINTS.values()))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
