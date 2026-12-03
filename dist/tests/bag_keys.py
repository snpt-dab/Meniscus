"""The Keys card of the bag window, tried outside the game.

Reported on 0.1.829 with a screenshot: the card was headed "-1" over
thirty-two empty tiles. Run here: the part of Bags.lua between "The
keyring" and "end of the keyring" (the heading, and how many of the
keyring's slots get a tile) and placeBag, against a stand-in of this game:
the keyring is container -1 with 32 slots, and the game has a word of its
own called KEYRING.

    PYTHONPATH=<folder with lupa> python dist/tests/bag_keys.py [-v] [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Bags.lua'), encoding='utf-8').read()
NUMBER = 'local KEYRING = _G.KEYRING_CONTAINER or -2\n'
assert NUMBER in SRC
BLOCK = SRC[SRC.index('-- ── The keyring'):SRC.index('-- ── end of the keyring')]
PLACE = SRC[SRC.index('local function placeBag('):]
PLACE = PLACE[:PLACE.index('\nend\n') + 5]

HEAD = r"""
function issecretvalue() return false end
KEYRING_CONTAINER = -1
BACKPACK_TOOLTIP = "Backpack"
SLOTS = { [-1] = 32, [0] = 16, [1] = 8 }
ITEMS = { [-1] = {}, [0] = {}, [1] = {} }
NAMES = { [1] = "Small Brown Pouch" }
B = {}
CC = { GetBagName = function(bag) return NAMES[bag] end }
function call(fn, ...) if type(fn) == "function" then return fn(...) end end
function secret() return false end
function num(v) return type(v) == "number" end
function numSlots(bag) return SLOTS[bag] or 0 end
function itemInfo(bag, slot) return ITEMS[bag] and ITEMS[bag][slot] and { iconFileID = 1 } or nil end
PAD, TILE, GAP = 14, 60, 9
buttons = {}
function holderFor(bag) buttons[bag] = buttons[bag] or {} end
function newButton(bag, slot)
  local b = { bag = bag, slot = slot, shown = false }
  function b:ClearAllPoints() end
  function b:SetPoint(p, f, rp, x, y) self.x, self.y = x, y end
  function b:Show() self.shown = true end
  function b:Hide() self.shown = false end
  buttons[bag][slot] = b
  return b
end
function shown(bag) local c = 0 for _, b in pairs(buttons[bag] or {}) do if b.shown then c = c + 1 end end return c end
function keys(...) ITEMS[-1] = {} for _, s in ipairs({ ... }) do ITEMS[-1][s] = true end end
"""

fails, n = [], [0]


def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' (' + str(extra) + ')') if extra != '' and not ok else ''))


def game(extra=''):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(HEAD)
    lua.execute(extra)
    lua.execute(NUMBER + BLOCK.replace('local function bagName', 'function bagName').replace('local function shownSlots', 'function shownSlots')
                + PLACE.replace('local function placeBag', 'function placeBag') + '\nKEYS = KEYRING')
    return lua


# 1. The report: the card's heading.
lua = game('KEYRING = "Keyring"')
check('this game numbers its keyring -1', lua.eval('KEYS') == -1)
check('the Keys card is headed with the game\'s word, not the keyring\'s number', lua.eval('bagName(KEYS)') == 'Keyring', lua.eval('bagName(KEYS)'))
lua = game('KEYRING = "Schlüsselbund"')
check('in the game\'s own language', lua.eval('bagName(KEYS)') == 'Schlüsselbund', lua.eval('bagName(KEYS)'))
lua = game()
check('a game with no word for it: ours', lua.eval('bagName(KEYS)') == 'Keyring', lua.eval('bagName(KEYS)'))
check('the heading is always words', lua.eval('type(bagName(KEYS))') == 'string' and lua.eval('type(bagName(0))') == 'string' and lua.eval('type(bagName(3))') == 'string')
check('the other bags keep their names', lua.eval('bagName(0)') == 'Backpack' and lua.eval('bagName(1)') == 'Small Brown Pouch' and lua.eval('bagName(3)') == 'Bag 3',
      (lua.eval('bagName(0)'), lua.eval('bagName(1)'), lua.eval('bagName(3)')))

# 2. How many tiles: the rows that hold the keys, as the game's own keyring.
def size(keys, per=4, total=32):
    lua.execute('keys(%s)' % ', '.join(str(k) for k in keys))
    return lua.eval('B.KeySlots(%d, function(s) return ITEMS[-1][s] end, %d)' % (total, per))

check('no keys: one row, not thirty-two tiles', size([]) == 4, size([]))
check('three keys: one row', size([1, 2, 3]) == 4, size([1, 2, 3]))
check('a full row: a second row for the next key', size([1, 2, 3, 4]) == 8, size([1, 2, 3, 4]))
check('one key in the sixth slot: two rows', size([6]) == 8, size([6]))
check('a key in the eighth slot and room before it: two rows', size([1, 2, 8]) == 8, size([1, 2, 8]))
check('eight keys: three rows', size(range(1, 9)) == 12, size(range(1, 9)))
check('never more than the keyring has', size(range(1, 33)) == 32 and size([31]) == 32, (size(range(1, 33)), size([31])))
check('a card ten tiles wide: rows of ten', size([], per=10) == 10 and size(range(1, 11), per=10) == 20 and size([12], per=10) == 20,
      (size([], per=10), size(range(1, 11), per=10), size([12], per=10)))
check('a keyring smaller than a row', size([], per=10, total=6) == 6, size([], per=10, total=6))
check('every key is always among the tiles shown', all(size([k]) >= k for k in range(1, 33)))

# 3. On the card.
lua.execute('keys() LAST = placeBag({}, KEYS, 4, 30, 0)')
check('placed with no keys: four tiles', lua.eval('shown(KEYS)') == 4 and lua.eval('LAST') == 4, (lua.eval('shown(KEYS)'), lua.eval('LAST')))
lua.execute('keys(1, 2, 3, 4, 5) LAST = placeBag({}, KEYS, 4, 30, 0)')
check('five keys: eight tiles', lua.eval('shown(KEYS)') == 8 and lua.eval('LAST') == 8, lua.eval('shown(KEYS)'))
lua.execute('keys(2) LAST = placeBag({}, KEYS, 4, 30, 0)')
check('keys used up: back to four, the other tiles put away', lua.eval('shown(KEYS)') == 4 and not lua.eval('buttons[KEYS][5].shown'), lua.eval('shown(KEYS)'))
lua.execute('LAST = placeBag({}, 0, 4, 30, 0)')
check('an ordinary bag shows every slot', lua.eval('shown(0)') == 16 and lua.eval('LAST') == 16, lua.eval('shown(0)'))
lua.execute('SLOTS[-1] = 0 N = shownSlots(KEYS, 4)')
check('a game with no keyring: no tiles', lua.eval('N') == 0)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
