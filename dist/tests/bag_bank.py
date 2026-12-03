"""The bags stay open when the bank opens, and who may close them.

Reported on 0.1.837: "when i open my bank at a banker, if my bags are open,
the bank panel opens but it closes my bags. i need that to no longer happen".

Run here: Bags.lua's opening, closing and its hooks on the game's bag
functions, and Bank.lua's "The bags and the bank", against a stand-in whose
bag functions call one another the way the game's own do (read in its
source, Blizzard_UIPanels_Game/Mainline/ContainerFrame.lua: OpenAllBags ->
OpenBackpack -> ToggleBackpack -> ToggleBag with separate bags, the one
combined frame otherwise; CloseAllBags(frame) closes only for the frame
that opened them; BankFrame's OnShow / OnHide call OpenAllBags(self) /
CloseAllBags(self)). Hooks run after each call, the innermost first, as
hooksecurefunc's do. Time moves a frame at a time.

    PYTHONPATH=<folder with lupa> python dist/tests/bag_bank.py [-v] [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')


def part(name, a, b):
    s = io.open(os.path.join(ADDON, name), encoding='utf-8').read()
    i = s.index(a)
    return s[i:s.index(b, i)]


OURS = part('Bags.lua', 'function B:CanToggle()', '-- Vendor or bank open: right-click sells')
HOOKS = part('Bags.lua', '    for _, f in ipairs(blizzardContainers()) do hookContainer(f) end', '    local vendor = CreateFrame("Frame")')
BANK = part('Bank.lua', '-- ── The bags and the bank', '-- ── end of the bags and the bank')

GAME = r'''
NOW = 100
function GetTime() return NOW end
TIMERS = {}
C_Timer = { After = function(t, f) TIMERS[#TIMERS + 1] = f end }
function tick() NOW = NOW + 0.016 for round = 1, 2 do local l = TIMERS TIMERS = {} for _, f in ipairs(l) do f() end end end
function hooksecurefunc(name, fn)
  local orig = _G[name]
  _G[name] = function(...) local r = orig(...) fn(...) return r end
end
FIGHT = false
function InCombatLockdown() return FIGHT end
LOG = {}
function log(s) LOG[#LOG + 1] = s end
-- the game's bag frames
local function cframe(name)
  local f = { name = name, id = -99, shown = false, hooks = {} }
  function f:GetID() return self.id end
  function f:GetName() return self.name end
  function f:IsShown() return self.shown end
  function f:Show() if not self.shown then self.shown = true for _, h in ipairs(self.hooks) do h(self) end end end
  function f:Hide() self.shown = false end
  function f:HookScript(s, fn) if s == "OnShow" then self.hooks[#self.hooks + 1] = fn end end
  _G[name] = f
  return f
end
NUM = 5
for i = 1, NUM + 1 do cframe("ContainerFrame" .. i) end
cframe("ContainerFrameCombinedBags")
COMBINED = false
FRAME_THAT_OPENED_BAGS = nil
local function shownFor(id)
  for i = 1, NUM + 1 do local f = _G["ContainerFrame" .. i] if f.shown and f.id == id then return f end end
end
local function generate(f, id) f.id = id f:Show() end
local function freeFrame() for i = 1, NUM + 1 do local f = _G["ContainerFrame" .. i] if not f.shown then return f end end end
local function combinedFor(id) return COMBINED and id >= 0 and id <= 4 end
function IsBagOpen(id)
  if ContainerFrameCombinedBags.shown and id >= 0 and id <= 4 then return true end
  return shownFor(id) ~= nil
end
function IsAnyBagOpen() for i = 0, NUM do if IsBagOpen(i) then return true end end return false end
function GetBackpackFrame() local f = shownFor(0) return f end
function CloseBackpack()
  if COMBINED then local w = ContainerFrameCombinedBags.shown ContainerFrameCombinedBags:Hide() return w end
  local f = GetBackpackFrame() if f then f:Hide() return true end return false
end
function CloseBag(id)
  if combinedFor(id) then local w = ContainerFrameCombinedBags.shown ContainerFrameCombinedBags:Hide() return w end
  local f = shownFor(id) if f then f:Hide() return true end return false
end
function CloseAllBags(frame)
  if frame and frame:GetName() ~= FRAME_THAT_OPENED_BAGS then return false end
  FRAME_THAT_OPENED_BAGS = nil
  local c = CloseBackpack()
  for i = 1, NUM do c = CloseBag(i) or c end
  return c
end
function ToggleBag(id)
  if combinedFor(id) then
    if IsBagOpen(0) then ContainerFrameCombinedBags:Hide() else OpenBackpack() end
    return
  end
  local f = shownFor(id)
  if f then if id == 0 then CloseAllBags() else f:Hide() end
  else generate(freeFrame(), id) end
end
function ToggleBackpack()
  if COMBINED then if IsBagOpen(0) then ContainerFrameCombinedBags:Hide() else OpenBackpack() end
  else if GetBackpackFrame() then CloseAllBags() else ToggleBag(0) end end
end
function OpenBag(id)
  if combinedFor(id) then if not IsBagOpen(id) then generate(ContainerFrameCombinedBags, 0) end
  else if not shownFor(id) then generate(freeFrame(), id) end end
end
function OpenBackpack()
  if COMBINED then OpenBag(0) return end
  if not GetBackpackFrame() then ToggleBackpack() end
end
local function openAllInternal()
  OpenBackpack()
  for i = (COMBINED and 5 or 1), NUM do OpenBag(i) end
end
function OpenAllBags(frame)
  if IsAnyBagOpen() then return end
  if frame and not FRAME_THAT_OPENED_BAGS then FRAME_THAT_OPENED_BAGS = frame:GetName() end
  openAllInternal()
end
function ToggleAllBags()
  local open, total = 0, 1
  if IsBagOpen(0) then open = open + 1 CloseBackpack() end
  for i = 1, NUM do
    if not combinedFor(i) then total = total + 1 if IsBagOpen(i) then CloseBag(i) open = open + 1 end end
  end
  if open < total then openAllInternal() end
end
BankFrame = { GetName = function() return "BankFrame" end }
MerchantFrame = { GetName = function() return "MerchantFrame" end }
-- ours
ns = { modules = {} }
B = { db = {} }
ns.modules.Bags = B
pending = {}
OPENS, CLOSES = 0, 0
win = { shown = false }
function win:IsShown() return self.shown end
function win:Show() if not self.shown then self.shown = true OPENS = OPENS + 1 B.shownAt = GetTime() log("ours shown") end end
function win:Hide() if self.shown then self.shown = false CLOSES = CLOSES + 1 log("ours hidden") end end
MinimalUIBags = win
function build() end
function isInventoryBag(id) return id >= 0 and id <= NUM end
function date() return "12:00:00" end
MinimalUIDB = {}
'''


MORE = r"""
-- the bank's two halves: the game's frame (its OnShow / OnHide) and our window
function gameBankShows() OpenAllBags(BankFrame) end
function ourBankShows() BK.BagsOnOpen() end
function bankOpens(oursFirst) if oursFirst then ourBankShows() gameBankShows() else gameBankShows() ourBankShows() end end
function bankGoes()
  CloseAllBags(BankFrame)                                           -- the game's frame hides
  if BK.openedBags then BK.openedBags = false B:Close("bank") end   -- our window hides (Bank.lua, its OnHide)
end
function state() return (win.shown and "open" or "closed") .. ", shown " .. OPENS .. " hidden " .. CLOSES end
function notes() return table.concat(MinimalUIDB.bagclose or {}, " | ") end
"""

fails, n = [], [0]


def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' (' + str(extra) + ')') if extra != '' and not ok else ''))


def game(combined, bags_open):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(GAME)
    lua.execute('COMBINED = %s' % ('true' if combined else 'false'))
    lua.execute(OURS + '\n' + HOOKS)
    lua.execute('BK = { db = {} } ns.modules.Bank = BK')
    lua.execute(BANK)
    lua.execute(MORE)
    if bags_open:
        lua.execute('B:Open()')
    lua.execute('tick() tick() NOW = NOW + 30 OPENS, CLOSES = 0, 0')
    return lua


for combined in (False, True):
    m = 'one bag window' if combined else 'separate bags'
    for ours_first in (False, True):
        o = m + (', our bank window first' if ours_first else ", the game's bank frame first")
        # 1. The report.
        lua = game(combined, True)
        lua.execute('bankOpens(%s)' % ('true' if ours_first else 'false'))
        check(o + ': the bank opens with the bags open: they are still open', lua.eval('win.shown') is True, lua.eval('state()'))
        lua.execute('tick() tick() tick()')
        check(o + ': and a few frames on, and were never hidden on the way (no close and open again)', lua.eval('state()') == 'open, shown 0 hidden 0', lua.eval('state()'))
        check(o + ': the bank did not open them, so they are not its to close', lua.eval('BK.openedBags') is False)
        # 2. Whatever the game closes in that moment is refused, and written down.
        lua.execute('CloseAllBags() tick() tick()')
        check(o + ': the game closing all bags in that moment: refused', lua.eval('win.shown') is True and 'game close: refused' in lua.eval('notes()'), lua.eval('notes()'))
        lua.execute('ToggleBackpack() tick() tick()')
        check(o + ': the game toggling them in that moment: refused', lua.eval('win.shown') is True and 'game toggle: refused' in lua.eval('notes()'), lua.eval('notes()'))
        lua.execute('B:Close("window")')
        check(o + ': the window keeper closing them in that moment: refused', lua.eval('win.shown') is True and 'window: refused' in lua.eval('notes()'), lua.eval('notes()'))
        # 3. Your own hand always closes them.
        lua.execute('B:Close()')
        check(o + ': the X or the bag key in that moment: closed', lua.eval('win.shown') is False)
        # 4. The hold is short.
        lua = game(combined, True)
        lua.execute('bankOpens(%s) tick() NOW = NOW + 0.6 B:Close("window")' % ('true' if ours_first else 'false'))
        check(o + ': Escape a little later closes them', lua.eval('win.shown') is False)
        # 5. The bank goes: bags that were open before stay.
        lua = game(combined, True)
        lua.execute('bankOpens(%s) tick() NOW = NOW + 20 bankGoes() tick() tick()' % ('true' if ours_first else 'false'))
        check(o + ': the bank goes: bags that were open before it stay open', lua.eval('win.shown') is True, lua.eval('state()'))
        # 6. Bags the bank opened go with it.
        lua = game(combined, False)
        lua.execute('bankOpens(%s) tick() tick()' % ('true' if ours_first else 'false'))
        check(o + ': bags closed, the bank opens: they come up with it, once', lua.eval('state()') == 'open, shown 1 hidden 0', lua.eval('state()'))
        if ours_first:
            check(o + ': and are the bank\'s', lua.eval('BK.openedBags') is True)
            lua.execute('NOW = NOW + 20 bankGoes() tick() tick()')
            check(o + ': the bank goes: they go with it', lua.eval('win.shown') is False, lua.eval('state()'))

    # 7. Closed on the way in by something else, a moment before: put back, and yours.
    lua = game(combined, True)
    lua.execute('CloseAllBags() tick() tick()')
    check(m + ': (the game closing all bags with no bank about: closed, as before)', lua.eval('win.shown') is False)
    lua.execute('NOW = NOW + 0.2 ourBankShows() gameBankShows() tick()')
    check(m + ': closed by the game a moment before the bank opens: put back', lua.eval('win.shown') is True and 'put back' in lua.eval('notes()'), lua.eval('notes()'))
    lua.execute('NOW = NOW + 20 bankGoes() tick() tick()')
    check(m + ': and they stay when the bank goes', lua.eval('win.shown') is True)
    lua = game(combined, True)
    lua.execute('B:Close() NOW = NOW + 0.2 ourBankShows() gameBankShows() tick() NOW = NOW + 20 bankGoes() tick() tick()')
    check(m + ': closed by hand a moment before the bank opens: the bank\'s, and gone with it', lua.eval('win.shown') is False and lua.eval('OPENS') == 1, lua.eval('state()'))

    lua = game(combined, True)
    lua.execute('CloseAllBags() tick() tick() NOW = NOW + 30 ourBankShows() gameBankShows() tick() NOW = NOW + 20 bankGoes() tick() tick()')
    check(m + ': closed by the game half a minute before: the bank\'s, and gone with it', lua.eval('win.shown') is False and lua.eval('OPENS') == 1, lua.eval('state()'))

    # 8. A vendor, the mail: as before, without the close-and-open.
    lua = game(combined, True)
    lua.execute('OpenAllBags(MerchantFrame) tick() tick()')
    check(m + ': a vendor opens with the bags open: not hidden and shown again', lua.eval('state()') == 'open, shown 0 hidden 0', lua.eval('state()'))
    lua = game(combined, False)
    lua.execute('OpenAllBags(MerchantFrame) tick() tick()')
    check(m + ': a vendor opens with the bags closed: they open', lua.eval('state()') == 'open, shown 1 hidden 0', lua.eval('state()'))
    lua.execute('NOW = NOW + 5 CloseAllBags(MerchantFrame) tick() tick()')
    check(m + ': and close when the vendor goes', lua.eval('win.shown') is False)

    # 9. The game's own toggles (its bag buttons).
    for fn in ('ToggleAllBags', 'ToggleBackpack'):
        lua = game(combined, False)
        lua.execute(fn + '() tick() tick()')
        check(m + ': ' + fn + ' with ours closed: open, and still open a frame on', lua.eval('state()') == 'open, shown 1 hidden 0', lua.eval('state()'))
        lua.execute('NOW = NOW + 5 ' + fn + '() tick() tick()')
        check(m + ': ' + fn + ' again: closed', lua.eval('win.shown') is False, lua.eval('state()'))
        lua.execute('NOW = NOW + 5 ' + fn + '() tick() tick()')
        check(m + ': and again: open', lua.eval('win.shown') is True, lua.eval('state()'))

    # 10. Escape: the game closes all bags first; one press, one window.
    lua = game(combined, True)
    lua.execute('CloseAllBags() ns.EscClosedAt = GetTime() tick() tick()')
    check(m + ': Escape that closed another window of ours leaves the bags', lua.eval('win.shown') is True)

    # 11. In a fight the window can't be hidden: owed.
    lua = game(combined, True)
    lua.execute('FIGHT = true B:Close()')
    check(m + ': in a fight: not hidden, owed', lua.eval('win.shown') is True and lua.eval('pending.hide') is True)

# 12. The record is short.
lua = game(False, True)
lua.execute('for i = 1, 20 do B:Open() NOW = NOW + 2 CloseAllBags() tick() tick() end')
check('the record keeps the last twelve', lua.eval('#MinimalUIDB.bagclose') == 12, lua.eval('#MinimalUIDB.bagclose'))
lua = game(False, True)
lua.execute('for i = 1, 5 do B:Close() B:Open() NOW = NOW + 2 end')
check('closes by hand are not written down', lua.eval('MinimalUIDB.bagclose') is None)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
