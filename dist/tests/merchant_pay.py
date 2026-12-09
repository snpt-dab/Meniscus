"""A vendor paid in something other than coin, tried outside the game.

Reported 2026-12-09 with two pictures: every ware of a vendor cost 45 of a
currency (Merchant's Favor, 55 held) and the merchant window's foot said only
"YOUR MONEY". The block "Paid for with something other than coin" of
Merchant.lua and the Restock block of Extras.lua are run against a stand-in
vendor that answers as the game's own merchant frame is answered
(Blizzard_UIPanels_Game/Mainline/MerchantFrame.lua): a line's other costs by
GetMerchantItemCostItem(line, 1..3) -> picture, amount, link, currency name;
the vendor's currencies by C_MerchantFrame.GetMerchantCurrencies(); what you
hold by C_CurrencyInfo.GetCurrencyInfo(id).quantity and, for a thing,
C_Item.GetItemCount(link, false, false, true).

    PYTHONPATH=<folder with lupa> python dist/tests/merchant_pay.py [addon folder] [-v]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
MSRC = io.open(os.path.join(ADDON, 'Merchant.lua'), encoding='utf-8').read()
ESRC = io.open(os.path.join(ADDON, 'Extras.lua'), encoding='utf-8').read()
A = MSRC.index('-- ── Paid for with something other than coin')
B = MSRC.index('local function qualityOf(link)')
PAYSRC = MSRC[A:B]
A = ESRC.index('-- ── Restock ─')
B = ESRC.index('-- ── Pet food ─')
RSRC = ESRC[A:B]

HEAD = r'''
MinimalUIDB = {}
PRINTED, BOUGHT, ASKED, TIPS = {}, {}, {}, {}
ns = { Call = function(fn, ...) if type(fn) ~= "function" then return nil end local r = { pcall(fn, ...) } if r[1] then return unpack(r, 2) end end }
function ns:Print(s) PRINTED[#PRINTED + 1] = s end
function ns:CharKey() return "me" end
function ns.TipAnchor() end
call = ns.Call
function secret() return false end
function num(v) return type(v) == "number" end
M = {}
T = { textDim = { 0.6, 0.6, 0.6 } }
function money(c) return c .. "c" end
YES, NO = "Yes", "No"

-- the vendor
SHOP, TAKEN, FAVOR, BAG, CANT = {}, {}, {}, {}, {}
function GetMerchantNumItems() return #SHOP end
function GetMerchantItemID(i) return SHOP[i] and SHOP[i].id end
function GetMerchantItemLink(i) return SHOP[i] and ("|cffffffff|Hitem:" .. SHOP[i].id .. "::::|h[" .. SHOP[i].name .. "]|h|r") end
function GetMerchantItemMaxStack() return 20 end
C_MerchantFrame = {
  GetItemInfo = function(i)
    local s = SHOP[i]
    return s and { name = s.name, texture = 1, price = s.price or 0, stackCount = s.lot or 1, numAvailable = -1, isUsable = true,
      hasExtendedCost = s.costs ~= nil }
  end,
  GetMerchantCurrencies = function() return TAKEN end,
}
function GetMerchantItemCostItem(i, j)
  local c = SHOP[i] and SHOP[i].costs and SHOP[i].costs[j]
  if c then return c[1], c[2], c[3], c[4] end
end
function CanAffordMerchantItem(i) if CANT[i] then return false end return true end
C_CurrencyInfo = { GetCurrencyInfo = function(id) return FAVOR[id] end }
C_Item = { GetItemCount = function(what, bank, uses, reagents)
  COUNTARGS = { bank, uses, reagents }
  local id = type(what) == "number" and what or tonumber(tostring(what):match("item:(%d+)"))
  return BAG[id] or 0
end, GetItemNameByID = function(id) return "thing " .. id end }
function BuyMerchantItem(...) BOUGHT[#BOUGHT + 1] = { n = select("#", ...), ... } end
function merchantItem(i)
  local info = C_MerchantFrame.GetItemInfo(i)
  if info then return info.name, info.texture, info.price, info.stackCount, info.numAvailable, info.isUsable, info.hasExtendedCost end
end
function CUR(id) return "|cff00aa00|Hcurrency:" .. id .. "|h[c]|h|r" end
function ITEM(id, name) return "|cffffffff|Hitem:" .. id .. "::::|h[" .. name .. "]|h|r" end

-- the game's question box
StaticPopupDialogs = {}
function StaticPopup_Show(which, a, b, data) ASKED[#ASKED + 1] = { which = which, text = a, data = data } end
function answerYes() local q = ASKED[#ASKED] StaticPopupDialogs[q.which].OnAccept(nil, q.data) end

-- frames, as far as the foot needs them
local W = {}
W.__index = W
local function widget(kind, parent) return setmetatable({ kind = kind, parent = parent, points = {}, shown = true, scripts = {} }, W) end
function W:SetHeight(h) self.h = h end
function W:SetWidth(w) self.w = w end
function W:SetPoint(p, rel, rp, x, y) self.points[#self.points + 1] = { p, rel, rp, x, y } end
function W:ClearAllPoints() self.points = {} end
function W:Show() self.shown = true end
function W:Hide() self.shown = false end
function W:SetScript(k, f) self.scripts[k] = f end
function W:SetText(s) self.str = tostring(s) end
function W:GetStringWidth() if NOWIDTH then return 0 end local plain = self.str:gsub("|T.-|t", "XX") return #plain * 6 end
function CreateFrame(kind, name, parent) return widget(kind, parent) end
function text(parent) return widget("FontString", parent) end
GameTooltip = {
  SetCurrencyByID = function(_, id) TIPS[#TIPS + 1] = "currency " .. id end,
  SetHyperlink = function(_, l) TIPS[#TIPS + 1] = "link " .. l end,
  SetText = function(_, s) TIPS[#TIPS + 1] = "text " .. s end,
  Show = function() end, Hide = function() end,
}
WIN = widget("Frame")
'''


def fresh(before=''):
    r = L.LuaRuntime(unpack_returned_tuples=True)
    r.execute(HEAD)
    r.execute(before)
    r.execute(PAYSRC)
    return r


fails = []
n = [0]


def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' | got ' + str(extra)) if extra != '' and not ok else ''))


rt = fresh()
ev, ex = rt.eval, rt.execute
PAY = 'M.Pay'

# The vendor of the report: every ware 45 of a currency, 55 held.
REPORT = '''
FAVOR = { [1901] = { name = "Merchant's Favor", iconFileID = 4000, quantity = 55 } }
TAKEN = { 1901 }
SHOP = {}
for i = 1, 30 do SHOP[i] = { id = 100 + i, name = "Recipe " .. i, price = 0, costs = { { 4000, i > 8 and 120 or 45, CUR(1901), "Merchant's Favor" } } } end
'''
ex(REPORT)

# ── 1. What a line costs ─────────────────────────────────────────────────────
check('1a a cost from its link: a currency, a thing, neither', ev('select(2, M.Pay.Kind(CUR(1901)))') == 1901 and ev('(M.Pay.Kind(CUR(1901)))') == 'c'
      and ev('(M.Pay.Kind(ITEM(77, "x")))') == 'i' and ev('select(2, M.Pay.Kind(ITEM(77, "x")))') == 77
      and ev('M.Pay.Kind("words")') is None and ev('M.Pay.Kind(nil)') is None and ev('M.Pay.Kind(5)') is None)
ex('p = M.Pay.Parts(1)')
check('1b the reported line: one part, 45 of the currency, 55 held', ev('#p') == 1 and ev('p[1].n') == 45 and ev('p[1].kind') == 'c' and ev('p[1].id') == 1901
      and ev('p[1].have') == 55 and ev('p[1].name') == "Merchant's Favor" and ev('p[1].tex') == 4000)
check('1c enough held: the amount in the plain colour, then the picture', ev('M.Pay.Text(p)') == '|cffeeeef245|r |T4000:14:14:0:0|t', ev('M.Pay.Text(p)'))
check('1d too little held (120 against 55): red', ev('M.Pay.Text(M.Pay.Parts(9))') == '|cfff26b66120|r |T4000:14:14:0:0|t', ev('M.Pay.Text(M.Pay.Parts(9))'))
check('1e exactly enough is enough', ev('M.Pay.Short({ n = 55, have = 55 })') is False and ev('M.Pay.Short({ n = 56, have = 55 })') is True
      and ev('M.Pay.Short({ n = 30, have = 55 }, 2)') is True and ev('M.Pay.Short({ n = 30 })') is None)
ex('SHOP[31] = { id = 500, name = "Trinket", price = 250, costs = { { 4000, 10, CUR(1901), "Merchant\'s Favor" }, { 7001, 3, ITEM(77, "Bear Claw") } } }; BAG[77] = 2')
ex('p = M.Pay.Parts(31)')
check('1f a currency and things: both parts, the things counted in the bags', ev('#p') == 2 and ev('p[2].kind') == 'i' and ev('p[2].id') == 77 and ev('p[2].have') == 2 and ev('p[2].name') is None)
check('1g counted as the game counts them (no bank, the reagent bank too)', ev('COUNTARGS[1]') is False and ev('COUNTARGS[2]') is False and ev('COUNTARGS[3]') is True)
check('1h each part its own colour', ev('M.Pay.Text(p)') == '|cffeeeef210|r |T4000:14:14:0:0|t  |cfff26b663|r |T7001:14:14:0:0|t', ev('M.Pay.Text(p)'))
ex('SHOP[32] = { id = 501, name = "Named", price = 0, costs = { { 4000, 10, nil, "Merchant\'s Favor" } } }; p = M.Pay.Parts(32)')
check('1i a currency named with no link: found among those the vendor takes', ev('p[1].kind') == 'c' and ev('p[1].id') == 1901 and ev('p[1].have') == 55)
ex('SHOP[33] = { id = 502, name = "Odd", price = 0, costs = { { 4009, 10, nil, "Something Else" } } }; p = M.Pay.Parts(33)')
check('1j a cost that can\'t be told: still shown, what you hold not known', ev('#p') == 1 and ev('p[1].kind') is None and ev('p[1].have') is None)
check('1k then the game\'s word on the line decides the colour', ev('M.Pay.Text(p)').startswith('|cffeeeef2') and ev('M.Pay.Text(p, true)').startswith('|cfff26b66') and ev('M.Pay.Text(p, false)').startswith('|cffeeeef2'))
check('1l a part known to be affordable is not red on the game\'s word', ev('M.Pay.Text(M.Pay.Parts(1), true)').startswith('|cffeeeef2'))
ex('SHOP[34] = { id = 503, name = "Gappy", price = 0, costs = { nil, { 4000, 7, CUR(1901), "Merchant\'s Favor" }, { 7001, 0, ITEM(77, "x") } } }')
check('1m places are looked at up to three, an empty one and a cost of nothing skipped', ev('#M.Pay.Parts(34)') == 1 and ev('M.Pay.Parts(34)[1].n') == 7)
check('1n a line paid in coin has no parts', ev('#M.Pay.Parts(99)') == 0)
ex('p = M.Pay.Parts(1, true)')
check('1o asked bare: what you hold is not looked up', ev('p[1].have') is None and ev('p[1].id') == 1901)

# ── 2. What the vendor takes at all ──────────────────────────────────────────
ex('l = M.Pay.Purse()')
check('2a the currency once, however many lines ask for it; then things', ev('#l') == 2 and ev('l[1].kind') == 'c' and ev('l[1].id') == 1901 and ev('l[1].have') == 55
      and ev('l[1].name') == "Merchant's Favor" and ev('l[1].tex') == 4000 and ev('l[2].kind') == 'i' and ev('l[2].have') == 2 and ev('l[2].name') == 'Bear Claw' and ev('l[2].tex') == 7001)
ex('TAKEN = {}; l = M.Pay.Purse()')
check('2b a vendor whose list says nothing: found from its lines', ev('#l') == 2 and ev('l[1].id') == 1901 and ev('l[1].have') == 55)
ex('C_MerchantFrame.GetMerchantCurrencies = nil; l = M.Pay.Purse()')
check('2c a game without that list: the same', ev('#l') == 2)
ex('SHOP = { { id = 1, name = "Bread", price = 25 } }; l = M.Pay.Purse()')
check('2d a vendor of coin alone: nothing', ev('#l') == 0)
ex('SHOP = {}; for i = 1, 400 do SHOP[i] = { id = i, name = "x", price = 1 } end; SHOP[300] = { id = 300, name = "far", price = 0, costs = { { 4000, 1, CUR(1901), "f" } } }')
check('2e a very long list is not read to its end', ev('#M.Pay.Purse()') == 0)

# ── 3. The foot ──────────────────────────────────────────────────────────────
ex(REPORT)
ex('C_MerchantFrame.GetMerchantCurrencies = function() return TAKEN end')
ex('shown = M.Pay.Foot(WIN, M.Pay.Purse())')
check('3a one currency: one chip, what you hold and its picture', ev('shown') == 1 and ev('WIN.purse[1].shown') is True and ev('WIN.purse[1].text.str') == '55 |T4000:14:14:0:0|t', ev('WIN.purse[1].text.str'))
check('3b at the foot\'s right end', ev('WIN.purse[1].points[1][1]') == 'BOTTOMRIGHT' and ev('WIN.purse[1].points[1][2] == WIN') is True and ev('WIN.purse[1].points[1][4]') == -20)
check('3c its name before it, as YOUR MONEY stands before the coin', ev('WIN.purseLbl.shown') is True and ev('WIN.purseLbl.str') == "MERCHANT'S FAVOR"
      and ev('WIN.purseLbl.points[1][1]') == 'RIGHT' and ev('WIN.purseLbl.points[1][2] == WIN.purse[1]') is True and ev('WIN.purseLbl.points[1][3]') == 'LEFT')
ex('WIN.purse[1].scripts.OnEnter(WIN.purse[1])')
check('3d pointed at: the game\'s own tooltip for the currency', ev('TIPS[#TIPS]') == 'currency 1901')
ex('FAVOR[1901].quantity = 10; M.Pay.Foot(WIN, M.Pay.Purse())')
check('3e what you hold changed: the chip says so, no second chip made', ev('WIN.purse[1].text.str').startswith('10 ') and ev('#WIN.purse') == 1)
ex('SHOP[31] = { id = 500, name = "Trinket", price = 250, costs = { { 4000, 10, CUR(1901), "f" }, { 7001, 3, ITEM(77, "Bear Claw") } } }; BAG[77] = 2; shown = M.Pay.Foot(WIN, M.Pay.Purse())')
check('3f two kinds: two chips, the second left of the first, no name', ev('shown') == 2 and ev('WIN.purse[2].shown') is True and ev('WIN.purse[2].points[1][1]') == 'RIGHT'
      and ev('WIN.purse[2].points[1][2] == WIN.purse[1]') is True and ev('WIN.purse[2].points[1][3]') == 'LEFT' and ev('WIN.purseLbl.shown') is False and ev('WIN.purse[2].text.str').startswith('2 |T7001'))
ex('FAVOR[1901].name = "Favor"; M.Pay.Foot(WIN, M.Pay.Purse())')
check('3f2 two kinds, the first with a short name: still no name', ev('WIN.purseLbl.shown') is False)
ex('SHOP[31] = nil; M.Pay.Foot(WIN, M.Pay.Purse())')
check('3f3 one kind again: its name is back', ev('WIN.purseLbl.shown') is True and ev('WIN.purseLbl.str') == 'FAVOR')
ex('SHOP[31] = { id = 500, name = "Trinket", price = 250, costs = { { 4000, 10, CUR(1901), "f" }, { 7001, 3, ITEM(77, "Bear Claw") } } }; M.Pay.Foot(WIN, M.Pay.Purse())')
ex('WIN.purse[2].scripts.OnEnter(WIN.purse[2])')
check('3g a thing\'s chip: the thing\'s tooltip', ev('TIPS[#TIPS]').startswith('link |cffffffff|Hitem:77'), ev('TIPS[#TIPS]'))
ex('for k = 2, 6 do FAVOR[k] = { name = "Coin " .. k, iconFileID = 10 + k, quantity = k }; TAKEN[#TAKEN + 1] = k end; shown = M.Pay.Foot(WIN, M.Pay.Purse())')
check('3h many kinds: three chips at most, the rest unseen', ev('shown') == 3 and ev('(function() local c = 0 for _, ch in ipairs(WIN.purse) do if ch.shown then c = c + 1 end end return c end)()') == 3)
ex('FAVOR[2].quantity = 12345678901234567890; FAVOR[3].quantity = 123456789012345; TAKEN = { 2, 3 }; SHOP = {}; shown = M.Pay.Foot(WIN, M.Pay.Purse())')
check('3i what would run into the page buttons is left out', ev('shown') <= 1, ev('shown'))
ex('TAKEN = {}; shown = M.Pay.Foot(WIN, M.Pay.Purse())')
check('3j a vendor of coin alone: every chip and the name put away', ev('shown') == 0 and ev('WIN.purseLbl.shown') is False
      and ev('(function() for _, ch in ipairs(WIN.purse) do if ch.shown then return false end end return true end)()') is True)
ex('FAVOR[9] = { name = "A Currency With A Very Long Name Indeed", iconFileID = 1, quantity = 5 }; TAKEN = { 9 }; shown = M.Pay.Foot(WIN, M.Pay.Purse())')
check('3k a long name is left out, the chip stays', ev('shown') == 1 and ev('WIN.purseLbl.shown') is False)
ex('FAVOR[8] = { name = "Favor", iconFileID = 1 }; TAKEN = { 8 }; M.Pay.Foot(WIN, M.Pay.Purse())')
check('3l what you hold not told: a question mark, not a nought', ev('WIN.purse[1].text.str').startswith('? '), ev('WIN.purse[1].text.str'))
ex('NOWIDTH = true; FAVOR[8].quantity = 5; shown = M.Pay.Foot(WIN, M.Pay.Purse())')
check('3m a width the game does not say: by the letters, never nothing', ev('shown') == 1 and ev('WIN.purse[1].w') > 10, ev('WIN.purse[1].w'))
ex('NOWIDTH = nil')

# ── 4. Buying ────────────────────────────────────────────────────────────────
ex(REPORT)
ex('SHOP[31] = { id = 600, name = "Bread", price = 25, lot = 5 }')
ex('M.Pay.Buy(31)')
check('4a paid in coin: bought at once, one lot as listed (no amount passed)', ev('#BOUGHT') == 1 and ev('BOUGHT[1][1]') == 31 and ev('BOUGHT[1].n') == 1 and ev('#ASKED') == 0)
ex('M.Pay.Buy(31, 12)')
check('4b paid in coin, an amount picked: passed on', ev('#BOUGHT') == 2 and ev('BOUGHT[2][2]') == 12 and ev('#ASKED') == 0)
ex('BOUGHT = {}; M.Pay.Buy(1)')
check('4c paid in a currency: asked first, nothing bought', ev('#BOUGHT') == 0 and ev('#ASKED') == 1 and ev('ASKED[1].which') == 'MENISCUS_BUY_OTHER')
check('4d the question names the thing, the amount and the currency', ev('ASKED[1].text') == "Buy |cffffffff|Hitem:101::::|h[Recipe 1]|h|r for 45 |T4000:14:14:0:0|t Merchant's Favor?", ev('ASKED[1].text'))
ex('answerYes()')
check('4e yes: bought, one lot as listed', ev('#BOUGHT') == 1 and ev('BOUGHT[1][1]') == 1 and ev('BOUGHT[1].n') == 1)
ex('BOUGHT = {}; ASKED = {}; M.Pay.Buy(9)')
check('4f too little held: no question, sent so the game says what is missing', ev('#ASKED') == 0 and ev('#BOUGHT') == 1 and ev('BOUGHT[1][1]') == 9)
ex('SHOP[32] = { id = 601, name = "Dust", price = 100, lot = 5, costs = { { 4000, 10, CUR(1901), "Merchant\'s Favor" }, { 7001, 1, ITEM(77, "Bear Claw") } } }; BAG[77] = 9')
ex('BOUGHT = {}; ASKED = {}; M.Pay.Buy(32, 10)')
check('4g ten of a lot of five: twice the cost, coin too', ev('#ASKED') == 1 and ev('ASKED[1].text') == "Buy 10 x |cffffffff|Hitem:601::::|h[Dust]|h|r for 20 |T4000:14:14:0:0|t Merchant's Favor and 2 |T7001:14:14:0:0|t |cffffffff|Hitem:77::::|h[Bear Claw]|h|r and 200c?", ev('ASKED[1].text'))
ex('answerYes()')
check('4h yes: the amount is passed on', ev('#BOUGHT') == 1 and ev('BOUGHT[1][1]') == 32 and ev('BOUGHT[1][2]') == 10 and ev('BOUGHT[1].n') == 2)
ex('BOUGHT = {}; ASKED = {}; M.Pay.Buy(32)')
check('4i a click on a lot of five says five', ev('ASKED[1].text').startswith('Buy 5 x '), ev('ASKED[1].text'))
ex('BOUGHT = {}; ASKED = {}; M.Pay.Buy(32, 30)')
check('4j thirty would need 60 of 55: no question', ev('#ASKED') == 0 and ev('#BOUGHT') == 1)
ex('BOUGHT = {}; ASKED = {}; M.Pay.Buy(1); SHOP[1] = { id = 999, name = "Other", price = 0, costs = { { 4000, 1, CUR(1901), "f" } } }; answerYes()')
check('4k the line is another thing by the time of the yes: nothing bought, and said', ev('#BOUGHT') == 0 and 'no longer for sale' in ev('PRINTED[#PRINTED]'))
ex(REPORT)
ex('BOUGHT = {}; ASKED = {}; SHOP[33] = { id = 502, name = "Odd", price = 0, costs = { { 4009, 10, nil, "Something Else" } } }; M.Pay.Buy(33)')
check('4l what you hold not known: asked, the name as the game gives it', ev('#ASKED') == 1 and ev('ASKED[1].text').endswith('for 10 |T4009:14:14:0:0|t Something Else?'), ev('#ASKED'))
ex('BOUGHT = {}; ASKED = {}; local keep = StaticPopup_Show; StaticPopup_Show = nil; M.Pay.Buy(1); StaticPopup_Show = keep')
check('4m a game without the question box: bought as before', ev('#BOUGHT') == 1 and ev('#ASKED') == 0)
d = ev('StaticPopupDialogs.MENISCUS_BUY_OTHER')
check('4n the question: yes and no, goes with Escape, never answers itself', d.button1 == 'Yes' and d.button2 == 'No' and d.hideOnEscape is True and d.timeout == 0)
ex('BOUGHT = {}; StaticPopupDialogs.MENISCUS_BUY_OTHER.OnAccept(nil, nil)')
check('4o a yes with nothing behind it buys nothing', ev('#BOUGHT') == 0)

# ── 5. How the window uses it (read off the source) ──────────────────────────
check('5a a card\'s price goes through it', 'local ct = PAY.Text(PAY.Parts(i), no)' in MSRC and 'call(_G.CanAffordMerchantItem, i) == false' in MSRC)
check('5b a click and a picked amount go through the question', 'PAY.Buy(i)' in MSRC and 'PAY.Buy(self.index, n)' in MSRC)
check('5c nothing else buys', MSRC.count('BuyMerchantItem') - PAYSRC.count('BuyMerchantItem') == 0, MSRC.count('BuyMerchantItem'))
check('5d the foot is filled at every look, and a fault in it leaves the window', 'local okP, purse = pcall(PAY.Purse)' in MSRC and 'pcall(PAY.Foot, win,' in MSRC)
check('5e the window hears when a currency changes', '"CURRENCY_DISPLAY_UPDATE"' in MSRC[MSRC.index('function M:OnInit'):])
check('5f the question goes when the vendor does', 'pcall(StaticPopup_Hide, PAY.DIALOG)' in MSRC[MSRC.index('local function close()'):MSRC.index('-- Blizzard\'s merchant frame: open but invisible')])
check('5g restock is not offered on a card paid for otherwise', 'ns.Restock.Coin(self.index)' in MSRC)

# ── 6. Restock keeps to coin ─────────────────────────────────────────────────
rr = L.LuaRuntime(unpack_returned_tuples=True)
rr.execute(HEAD)
rr.execute('''
function itemCount(id) return BAG[id] or 0 end
function itemName(id) return "thing " .. id end
function GetMoney() return 100000 end
''' + RSRC)
rr.execute('R = ns.Restock')
rv, rx = rr.eval, rr.execute
rx('''
FAVOR = { [1901] = { name = "Merchant's Favor", iconFileID = 4000, quantity = 55 } }
SHOP = { { id = 10, name = "Arrows", price = 3, lot = 200 }, { id = 11, name = "Elixir", price = 0, costs = { { 4000, 45, CUR(1901), "Merchant's Favor" } } },
         { id = 12, name = "Water", price = 25 }, { id = 13, name = "Both", price = 50, costs = { { 4000, 1, CUR(1901), "f" } } } }
R.Set(10, 400); R.Set(11, 5); R.Set(12, 3); R.Set(13, 2)
''')
check('6a what is short: the lines paid for in coin alone are counted', rv('R.Pending()') == 2, rv('R.Pending()'))
rx('R.Run()')
got = [rv('BOUGHT[%d][1]' % i) for i in range(1, rv('#BOUGHT') + 1)]
check('6b restock buys those and nothing paid for otherwise', sorted(set(got)) == [1, 3] and 2 not in got and 4 not in got, got)
check('6c and says what it bought', 'Arrows' in rv('PRINTED[#PRINTED]') and 'Elixir' not in rv('PRINTED[#PRINTED]'), rv('PRINTED[#PRINTED]'))
rx('ASKED = {}; StaticPopupDialogs.MENISCUS_RESTOCK = StaticPopupDialogs.MENISCUS_RESTOCK or {}; R.Ask(2)')
check('6d asked to keep a set amount of one: said why not, no box', rv('#ASKED') == 0 and 'paid for in coin' in rv('PRINTED[#PRINTED]'))
rx('R.Ask(3)')
check('6e a coin line is asked about as ever', rv('#ASKED') == 1 and rv('ASKED[1].which') == 'MENISCUS_RESTOCK')
check('6f coin or not, line by line', rv('R.Coin(1)') is True and rv('R.Coin(2)') is False and rv('R.Coin(3)') is True and rv('R.Coin(4)') is False)
rx('C_MerchantFrame.GetItemInfo = nil; function GetMerchantItemInfo(i) local s = SHOP[i] return s.name, 1, s.price, s.lot or 1, -1, true, true, s.costs ~= nil end')
check('6g by the older call too', rv('R.Coin(1)') is True and rv('R.Coin(2)') is False and rv('R.Coin(4)') is False and rv('R.Pending()') == 2)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
