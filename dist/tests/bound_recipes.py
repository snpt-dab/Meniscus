"""A recipe whose result binds to its maker is marked (Professions.lua, "What a recipe makes binds to its maker").

Asked for 2026-12-06: "i really could have used a hint that something i was
crafting was soulbound on pickup, so i can't craft it for anyone else. we
should come up with a good way to really make it obvious."

Professions.lua is loaded WHOLE against a stand-in for the game: a trade
skill with eight recipes, items that answer `C_Item.GetItemInfo` in the
game's own order of values (the binding is the fourteenth), tooltips with
the game's "Binds when picked up" line, one item whose figure and tooltip
disagree each way, one the game has not fetched yet. The window is opened
by the game's event and looked at as drawn: rows, card, footer, tooltip.

    PYTHONPATH=<pylib> python dist/tests/bound_recipes.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
SRC = io.open(os.path.join(ADDON, 'Professions.lua'), encoding='utf-8').read()

n, fails = [0], []
def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' ' + str(got)))

HEAD = r'''
NOW, QUEUE, FRAMES, TIP, ASKED, LOADED, MODS = 100, {}, {}, {}, {}, {}, {}
LINKED, REMAINING, NOFIGURE = false, 0, false
local function noop() end
local function lines(t) if t == nil or t == "" then return 0 end local c = 1 for _ in tostring(t):gmatch("\n") do c = c + 1 end return c end
function widget(parent)
  local w = { parent = parent, shown = true, scripts = {}, level = 1 }
  function w:Show() self.shown = true end
  function w:Hide() self.shown = false if self.scripts.OnHide then self.scripts.OnHide(self) end end
  function w:SetShown(s) if s then self:Show() else self:Hide() end end
  function w:IsShown() return self.shown end
  function w:SetScript(s, f) self.scripts[s] = f end
  function w:GetScript(s) return self.scripts[s] end
  function w:HookScript(s, f) local o = self.scripts[s] self.scripts[s] = function(...) if o then o(...) end f(...) end end
  function w:SetText(t) self.text = t ~= nil and tostring(t) or "" end
  function w:GetText() return self.text end
  function w:SetLabel(t) self.text = t end
  function w:GetStringHeight() return lines(self.text) * 14 end
  function w:SetPoint(...) self.pt = { ... } end
  function w:GetPoint() return "TOPLEFT", nil, "TOPLEFT", 0, 0 end
  function w:SetSize(a, b) self.w, self.h = a, b end
  function w:SetWidth(a) self.w = a end
  function w:SetHeight(b) self.h = b end
  function w:GetWidth() return self.w or 100 end
  function w:GetHeight() return self.h or 20 end
  function w:GetFrameLevel() return self.level end
  function w:SetFrameLevel(l) self.level = l end
  function w:SetTexture(t) self.tex = t end
  function w:SetVertexColor(r, g, b, a) self.r, self.g, self.b, self.a = r, g, b, a end
  function w:SetTextColor(r, g, b) self.tr, self.tg, self.tb = r, g, b end
  function w:SetEnabled(e) self.enabled = e and true or false end
  function w:CreateTexture() return widget(self) end
  function w:CreateFontString() return widget(self) end
  function w:CreateMaskTexture() return widget(self) end
  function w:RegisterEvent(e) self.events = self.events or {} self.events[e] = true end
  function w:RegisterUnitEvent(e) self.events = self.events or {} self.events[e] = true end
  function w:IsMouseOver() return false end
  function w:HasFocus() return false end
  return setmetatable(w, { __index = function(_, k) if type(k) == "string" and k:match("^%u") then return noop end end })
end
function CreateFrame(kind, name, parent)
  local f = widget(parent)
  f.kind = kind
  if name then _G[name] = f end
  FRAMES[#FRAMES + 1] = f
  return f
end
UIParent, UISpecialFrames = widget(), {}
function wipe(t) for k in pairs(t) do t[k] = nil end return t end
function issecretvalue() return false end
function InCombatLockdown() return false end
function hooksecurefunc() end
function GetTime() return NOW end
function IsModifiedClick() return false end
C_Timer = { After = function(d, f) QUEUE[#QUEUE + 1] = f end, NewTicker = function() return { Cancel = noop } end }
function flush() for _ = 1, 20 do local q = QUEUE QUEUE = {} if #q == 0 then return end for _, f in ipairs(q) do f() end end end
CLOSE, CREATE_PROFESSION = "Close", "Create"
ITEM_BIND_ON_PICKUP, ITEM_BIND_QUEST = "Binds when picked up", "Quest Item"
MinimalUIDB = {}
GameTooltip = widget()
function GameTooltip:SetText(t) TIP = { t } end
function GameTooltip:AddLine(t) TIP[#TIP + 1] = t end
function GameTooltip:Hide() TIP = {} end

-- The game's own dialogs, as Blizzard_StaticPopup has them: shown with two
-- words put into the text; a dialog that can't be shown calls OnCancel with
-- NO dialog and answers nothing; hiding one calls neither answer.
POP, CRAFTS, STOPS, CASTING, CAN, NOPOP = nil, {}, 0, false, 1, false
StaticPopupDialogs, CANCEL = {}, "Cancel"
function StaticPopup_Show(which, a1, a2, data)
  local def = StaticPopupDialogs[which]
  if not def then return nil end
  if NOPOP then if def.OnCancel then def.OnCancel(nil, data) end return nil end
  POP = { which = which, text = string.format(def.text, a1, a2), data = data, def = def, frame = widget() }
  return POP.frame
end
function StaticPopup_Hide(which) if POP and POP.which == which then POP = nil end end
function yes() local p = POP POP = nil local r = p.def.OnAccept(p.frame, p.data) flush() return r end
function no() local p = POP POP = nil local r = p.def.OnCancel(p.frame, p.data, "clicked") flush() return r end
function UnitCastingInfo() if CASTING then return "Tailoring" end end

-- The things the recipes make. bind: the game's own figure (Enum.ItemBind).
PICKUP = "Binds when picked up"
ITEMS = {
  [101] = { name = "Robe of Binding", bind = 1, lines = { PICKUP, "Chest    Cloth", "30 Armor", "+3 Intellect" } },
  [102] = { name = "Plain Belt", bind = 2, lines = { "Binds when equipped", "Waist    Cloth", "12 Armor" } },
  [103] = { name = "Odd Charm", bind = 0, lines = { PICKUP, "Trinket" } },
  [104] = { name = "Quest Thing", bind = 4, lines = { "Quest Item" } },
  [105] = { name = "Late Hat", bind = 1, lines = { PICKUP, "Head    Cloth" }, late = true },
  [106] = { name = "Bolt of Cloth", bind = 0, lines = { "Crafting Reagent" } },
  [107] = { name = "Figure Says", bind = 1, lines = { "Finger" } },
}
ALTS = { [102] = { { who = "Alt", c = "MAGE", l = 20, slot = 6 } }, [103] = { { who = "Alt", c = "MAGE", l = 20, slot = 13 } } }
RECIPES = {
  { id = 1, name = "Robe of Binding", item = 101 }, { id = 2, name = "Plain Belt", item = 102 },
  { id = 3, name = "Odd Charm", item = 103 }, { id = 4, name = "Quest Thing", item = 104 },
  { id = 5, name = "Late Hat", item = 105 }, { id = 6, name = "Bolt of Cloth", item = 106 },
  { id = 7, name = "Figure Says", item = 107 }, { id = 8, name = "Enchant Cloak" },
}
local function link(id) return "|Hitem:" .. id .. "|h[" .. ITEMS[id].name .. "]|h" end
local function recipe(id) for _, r in ipairs(RECIPES) do if r.id == id then return r end end end
C_TradeSkillUI = {
  GetAllRecipeIDs = function() local t = {} for i, r in ipairs(RECIPES) do t[i] = r.id end return t end,
  GetRecipeInfo = function(id) local r = recipe(id) return { learned = true, name = r.name, icon = 1, relativeDifficulty = 3, categoryID = 1, numAvailable = CAN } end,
  CraftRecipe = function(id, c) CRAFTS[#CRAFTS + 1] = id .. "x" .. tostring(c) end,
  StopRecipeRepeat = function() STOPS = STOPS + 1 end,
  GetChildProfessionInfo = function() return { professionName = "Tailoring", skillLevel = 100, maxSkillLevel = 150, professionID = 1 } end,
  GetBaseProfessionInfo = function() return { professionName = "Tailoring" } end,
  GetCategoryInfo = function() return { name = "Things" } end,
  GetRecipeOutputItemData = function(id) local r = recipe(id) if not r.item then return {} end return { itemID = r.item, hyperlink = link(r.item) } end,
  GetRecipeSchematic = function() return { quantityMin = 1, quantityMax = 1, reagentSlotSchematics = {} } end,
  GetCraftableCount = function() return CAN end,
  GetRecipeRequirements = function() return {} end,
  GetRecipeDescription = function() return "" end,
  IsTradeSkillLinked = function() return LINKED end,
  IsTradeSkillGuild = function() return false end,
  IsNPCCrafting = function() return false end,
  GetRemainingRecasts = function() return REMAINING end,
  IsRecipeRepeating = function() return false end,
  GetTradeSkillTexture = function() return 1 end,
}
C_Item = {
  -- (the game's own order: name, link, quality, level, min level, type, subtype, stack, equip place,
  --  picture, price, class, subclass, BINDING, ...)
  GetItemInfo = function(id)
    local it = ITEMS[id]
    if not it or (it.late and not LOADED[id]) then return nil end
    return it.name, link(id), 2, 20, 15, "Armor", "Cloth", 1, "INVTYPE_CHEST", 1, 100, 4, 4, (not NOFIGURE) and it.bind or nil, 0
  end,
  RequestLoadItemDataByID = function(id) ASKED[id] = (ASKED[id] or 0) + 1 end,
  GetItemCount = function() return 5 end,
  GetItemNameByID = function(id) return ITEMS[id] and ITEMS[id].name end,
  GetItemIconByID = function() return 1 end,
}
local theme = setmetatable({}, { __index = function() return { 0.5, 0.5, 0.5, 1 } end })
ns = { Theme = theme, CreateFrame = CreateFrame, commands = {}, modules = {} }
function ns:NewModule(name, defaults)
  local m = { db = defaults }
  for k, v in pairs(SAVED or {}) do m.db[k] = v end -- (what a session before left in the saved settings)
  MODS[name] = m
  return m
end
function ns.Call(fn, ...)
  if type(fn) ~= "function" then return nil end
  local r = { pcall(fn, ...) }
  if r[1] then return unpack(r, 2) end
end
function ns.RoundedRect() return noop end
function ns.Pill(parent, label, onClick) local p = widget(parent) p.text = label p.click = onClick return p end
function ns:CreateShell(win) local s = widget(win) s.band = widget(s) return s end
function ns:CreateFooter(win) return widget(win) end
function ns:SetFont() end
function ns:Print() end
function ns.Timed(label, fn, ...) return fn(...) end
function ns.TipAnchor() end
function ns.ItemLines(l, most)
  local id = tonumber(l:match("item:(%d+)"))
  local it = ITEMS[id]
  if not it or (it.late and not LOADED[id]) then return nil, true end
  local out = {}
  for i, t in ipairs(it.lines) do out[i] = { t, 1, 1, 1 } end
  return out
end
ns.Alts = { on = true, ForAlts = function(item) return ALTS[item] end, Others = function() return 1 end,
            UpgradeCards = function(tip) tip:AddLine("cards") end, ClassHex = function() return "" end, SlotName = function() return "Chest" end }
'''
TAIL = r'''
P = MODS.Professions
BD = P.Bound
P:OnInit(P.db)
function fire(e, a)
  for _, f in ipairs(FRAMES) do
    if f.events and f.events[e] and f.scripts.OnEvent then f.scripts.OnEvent(f, e, a) end
  end
  flush()
end
fire("TRADE_SKILL_SHOW")
WIN = MinimalUIProfessions
D = WIN and WIN.detail
function row(name)
  for _, f in ipairs(FRAMES) do
    if f.lock and f.shown and f.entry and not f.entry.header and f.entry.name == name then return f end
  end
end
function locked(name) local r = row(name) return r and r.lock.shown or false end
function arrow(name) local r = row(name) return r and r.alt.shown or false end
function locks()
  local t = {}
  for _, f in ipairs(FRAMES) do
    if f.lock and f.shown and f.entry and not f.entry.header and f.lock.shown then t[#t + 1] = f.entry.name end
  end
  table.sort(t)
  return table.concat(t, ", ")
end
function pick(name) local r = row(name) r.scripts.OnClick(r) flush() end
function hover(name) TIP = {} local r = row(name) r.scripts.OnEnter(r) return table.concat(TIP, " | ") end
function y(w) local p = w.pt return p[#p] end
function press(p) p.click(p) flush() end
function made() return table.concat(CRAFTS, " ") end
function asked() return POP and POP.text or nil end
function count(what) return MinimalUIDB.bindmade and MinimalUIDB.bindmade[what] or 0 end
function whys() local s = {} for k, v in pairs(MinimalUIDB.bindmade or {}) do if type(v) == "number" then s[#s + 1] = k .. " = " .. v end end table.sort(s) return table.concat(s, "; ") end
'''
def world(pre=''):
    w = L.LuaRuntime(unpack_returned_tuples=True)
    w.execute(HEAD)
    w.execute(pre)
    w.execute('local f, err = loadstring(...) if not f then error(err) end f("Meniscus", ns)', SRC)
    w.execute(TAIL)
    return w

lua = world()
check('the window opens on the game\'s event', lua.eval('WIN ~= nil and WIN.shown and D ~= nil') is True)

# 1. the rows
check('a padlock on each recipe whose result binds, by the item\'s own figure', lua.eval('locks()') == 'Figure Says, Quest Thing, Robe of Binding', lua.eval('locks()'))
check('none on a piece that binds when equipped', lua.eval('locked("Plain Belt")') is False)
check('none on a recipe that makes no item', lua.eval('locked("Enchant Cloak")') is False and lua.eval('row("Enchant Cloak") ~= nil'))
check('a piece for an alt keeps its arrow', lua.eval('arrow("Plain Belt")') is True)
check('never the arrow and the padlock together', all(not (lua.eval('locked("%s")' % r) and lua.eval('arrow("%s")' % r)) for r in ('Robe of Binding', 'Plain Belt', 'Odd Charm', 'Quest Thing', 'Figure Says')))
check('the padlock is our picture, amber, in the arrow\'s place', 'micro_bound' in lua.eval('row("Robe of Binding").lock.tex')
      and lua.eval('row("Robe of Binding").lock.r') > lua.eval('row("Robe of Binding").lock.g') > lua.eval('row("Robe of Binding").lock.b')
      and lua.eval('row("Robe of Binding").lock.pt[4] == row("Robe of Binding").alt.pt[4] and row("Robe of Binding").lock.pt[2] == row("Robe of Binding").alt.pt[2]'))
check('the picture is a file', os.path.exists(os.path.join(HERE, 'Media', 'micro_bound.tga')))
check('a thing the game has not fetched: no padlock yet, and it is asked for', lua.eval('locked("Late Hat")') is False and (lua.eval('ASKED[105]') or 0) >= 1, lua.eval('ASKED[105]'))
check('on record, once each', lua.eval('count("binds: by the item\'s own figure")') == 3 and lua.eval('count("does not bind, by the item\'s own figure")') == 3, lua.eval('whys()'))
lua.execute('fire("BAG_UPDATE_DELAYED") fire("BAG_UPDATE_DELAYED")')
check('... and not again at every refresh', lua.eval('count("binds: by the item\'s own figure")') == 3 and lua.eval('count("does not bind, by the item\'s own figure")') == 3, lua.eval('whys()'))
check('... with the names of what binds', sorted(lua.eval('MinimalUIDB.bindmade.list').values()) == ['Figure Says', 'Quest Thing', 'Robe of Binding'], list(lua.eval('MinimalUIDB.bindmade.list').values()))

# 2. the card of a recipe that binds
lua.execute('pick("Robe of Binding")')
check('the card: a band across it', lua.eval('D.bound.shown') is True)
check('... saying it binds to you', lua.eval('D.bound.title.text') == 'Binds to you when made', lua.eval('D.bound.title.text'))
check('... and what that means', 'anyone else' in lua.eval('D.bound.why.text') and 'traded' in lua.eval('D.bound.why.text'), lua.eval('D.bound.why.text'))
check('... first under the name', lua.eval('y(D.bound)') == -78, lua.eval('y(D.bound)'))
check('... the item\'s own lines start under the band', lua.eval('y(D.item)') <= -78 - 38 - 8 + 1e-6, lua.eval('y(D.item)'))
check('... a padlock on the made item\'s picture', lua.eval('D.lock.shown') is True and 'micro_bound' in lua.eval('D.lock.icon.tex'))
check('... beside Create: the same words, in amber', 'Binds to you when made' in lua.eval('WIN.status.text') and '|cfff2b048' in lua.eval('WIN.status.text'), lua.eval('WIN.status.text'))
check('... the tooltip\'s own "Binds when picked up" is not said once more', 'Binds when picked up' not in lua.eval('D.item.text') and '30 Armor' in lua.eval('D.item.text'), lua.eval('D.item.text'))
lua.execute('pick("Quest Thing")')
check('a quest item made: the band too', lua.eval('D.bound.shown') is True and 'Quest Item' not in lua.eval('D.item.text'))

# 3. a recipe that does not bind
lua.execute('pick("Plain Belt")')
check('a piece that binds when equipped: no band', lua.eval('D.bound.shown') is False)
check('... no padlock on its picture', lua.eval('D.lock.shown') is False)
check('... nothing beside Create', lua.eval('WIN.status.text') == '', lua.eval('WIN.status.text'))
check('... its lines all there', 'Binds when equipped' in lua.eval('D.item.text') and '12 Armor' in lua.eval('D.item.text'))
check('... and they start under the band of the character it is an upgrade for (0.1.881)', lua.eval('y(D.item)') == -78 - 46 and lua.eval('D.alts.shown') is True, lua.eval('y(D.item)'))
lua.execute('pick("Bolt of Cloth")')
check('a reagent: no band, its lines at the top', lua.eval('D.bound.shown') is False and lua.eval('y(D.item)') == -78, lua.eval('y(D.item)'))
lua.execute('pick("Enchant Cloak")')
check('a recipe that makes no item: no band', lua.eval('D.bound.shown') is False and lua.eval('D.lock.shown') is False)

# 4. the figure and the tooltip disagree
check('the figure says "does not bind": no padlock before it is looked at', lua.eval('locked("Odd Charm")') is False and lua.eval('arrow("Odd Charm")') is True)
lua.execute('pick("Odd Charm")')
check('looked at, its tooltip says it binds: the band', lua.eval('D.bound.shown') is True)
check('... the row gets its padlock at once, and loses the arrow', lua.eval('locked("Odd Charm")') is True and lua.eval('arrow("Odd Charm")') is False)
check('... on record', lua.eval('count("the figure said no, the tooltip says it binds: taken as binding")') == 1, lua.eval('whys()'))
lua.execute('pick("Plain Belt") pick("Odd Charm") fire("BAG_UPDATE_DELAYED")')
check('... once, and it stays', lua.eval('count("the figure said no, the tooltip says it binds: taken as binding")') == 1 and lua.eval('locked("Odd Charm")') is True
      and lua.eval('arrow("Odd Charm")') is False, lua.eval('whys()'))
lua.execute('pick("Figure Says") pick("Plain Belt") pick("Figure Says")')
check('the figure says it binds, the tooltip has no such line: still marked', lua.eval('D.bound.shown') is True and lua.eval('locked("Figure Says")') is True)
check('... on record once', lua.eval('count("the figure says it binds, its tooltip has no such line: kept as binding")') == 1, lua.eval('whys()'))

# 5. a thing fetched late
lua.execute('LOADED[105] = true fire("GET_ITEM_INFO_RECEIVED")')
check('the thing arrives: its row gets the padlock', lua.eval('locked("Late Hat")') is True, lua.eval('locks()'))
lua.execute('QUEUE = {} for _, f in ipairs(FRAMES) do if f.events and f.events.GET_ITEM_INFO_RECEIVED then f.scripts.OnEvent(f, "GET_ITEM_INFO_RECEIVED") end end')
check('... and with nothing waited for, another arrival refreshes nothing', lua.eval('#QUEUE') == 0, lua.eval('#QUEUE'))

# 6. pointing at a row
check('pointing at a row with a padlock says so', lua.eval('hover("Robe of Binding")').startswith('Binds to you when made | ') and 'anyone else' in lua.eval('hover("Robe of Binding")'), lua.eval('hover("Robe of Binding")'))
check('pointing at an alt\'s piece says what it did', lua.eval('hover("Plain Belt")').startswith('An upgrade for'), lua.eval('hover("Plain Belt")'))
check('pointing at any other row says nothing', lua.eval('hover("Bolt of Cloth")') == '', lua.eval('hover("Bolt of Cloth")'))

# 7. someone else's recipes, and a craft under way
lua.execute('LINKED = true pick("Robe of Binding")')
check('another crafter\'s list: it binds to its maker', lua.eval('D.bound.title.text') == 'Binds to its maker' and 'for you' in lua.eval('D.bound.why.text'), lua.eval('D.bound.why.text'))
check('... beside "Viewing only"', lua.eval('WIN.status.text').startswith('Viewing only') and 'Binds to its maker' in lua.eval('WIN.status.text'), lua.eval('WIN.status.text'))
check('... and the row\'s tooltip says the same', lua.eval('hover("Robe of Binding")').startswith('Binds to its maker'))
lua.execute('pick("Plain Belt")')
check('... a piece that does not bind: "Viewing only" alone', lua.eval('WIN.status.text') == 'Viewing only', lua.eval('WIN.status.text'))
lua.execute('LINKED = false REMAINING = 2 pick("Robe of Binding")')
check('while crafting the footer says how many are left, as before', lua.eval('WIN.status.text').startswith('Crafting'), lua.eval('WIN.status.text'))
lua.execute('REMAINING = 0 P.search = "zzz" P:Refresh()')
check('no recipe to show: no band, no padlock', lua.eval('D.bound.shown') is False and lua.eval('D.lock.shown') is False)

# 8. a game that gives no figure: the tooltip's words
lua = world('NOFIGURE = true')
check('no figure given: padlocks by the tooltip\'s line', lua.eval('locks()') == 'Odd Charm, Quest Thing, Robe of Binding', lua.eval('locks()'))
check('... on record as such', lua.eval('count("binds: by its tooltip\'s line (the game gave no figure)")') == 3 and lua.eval('count("binds: by the item\'s own figure")') == 0, lua.eval('whys()'))
lua.execute('pick("Robe of Binding")')
check('... and the card has its band', lua.eval('D.bound.shown') is True)
lua.execute('LOADED[105] = true fire("GET_ITEM_INFO_RECEIVED")')
check('... a thing fetched late too', lua.eval('locked("Late Hat")') is True)
lua = world('NOFIGURE = true ITEM_BIND_ON_PICKUP = "Wird beim Aufheben gebunden" ITEMS[106].lines = { "Wird beim Aufheben gebunden" }')
check('the game\'s own words for it, whatever the language', lua.eval('locked("Bolt of Cloth")') is True, lua.eval('locks()'))

# 9. the names on record, from one session to the next
lua = world('MinimalUIDB = { bindmade = { list = { "Robe of Binding", "Old Thing" } } }')
names = list(lua.eval('MinimalUIDB.bindmade.list').values())
check('a name on record from before is not kept twice', names.count('Robe of Binding') == 1 and 'Old Thing' in names and len(names) == 4, names)

# 10. asked before making what binds (0.1.866; the player: "Yes, add a confirm")
lua = world()
lua.execute('pick("Robe of Binding") press(WIN.create)')
check('Create on a recipe that binds: asked first, in the game\'s dialog', lua.eval('POP ~= nil and POP.which') == 'MENISCUS_BIND_CRAFT', lua.eval('asked()'))
check('... nothing made yet', lua.eval('made()') == '', lua.eval('made()'))
check('... the question names the thing and says what binding means', 'Robe of Binding binds to you when made' in (lua.eval('asked()') or '')
      and 'trade' in lua.eval('asked()') and lua.eval('asked()').endswith('Make it anyway?'), lua.eval('asked()'))
check('... with the alert mark, a "Make it" and a Cancel', lua.eval('POP.def.showAlert') is True and lua.eval('POP.def.button1') == 'Make it' and lua.eval('POP.def.button2') == 'Cancel')
check('... on record', lua.eval('count("asked before making")') == 1, lua.eval('whys()'))
check('a no: the game hides the dialog (the answer returns nothing)', lua.eval('no()') is None)
check('... nothing made, on record', lua.eval('made()') == '' and lua.eval('count("asked: not made")') == 1, lua.eval('whys()'))
lua.execute('press(WIN.create)')
check('... and the next press asks again', lua.eval('asked()') is not None and lua.eval('made()') == '')
check('a yes: the game hides the dialog (the answer returns nothing)', lua.eval('yes()') is None)
check('... the recipe is made, once', lua.eval('made()') == '1x1', lua.eval('made()'))
check('... on record, with no craft seen under way a moment later', lua.eval('count("asked: made after a yes")') == 1
      and lua.eval('count("after a yes: no craft seen a moment later")') == 1 and lua.eval('count("after a yes: a craft was under way")') == 0, lua.eval('whys()'))
lua.execute('press(WIN.create)')
check('after a yes that recipe is not asked about again this session', lua.eval('asked()') is None and lua.eval('made()') == '1x1 1x1', lua.eval('made()'))
check('... nor counted as asked', lua.eval('count("asked before making")') == 2, lua.eval('whys()'))
lua.execute('pick("Quest Thing") press(WIN.create)')
check('another recipe that binds is asked about on its own', 'Quest Thing binds to you' in (lua.eval('asked()') or ''), lua.eval('asked()'))
lua.execute('KEPT = POP pick("Plain Belt")')
check('picking another recipe takes the question away', lua.eval('asked()') is None)
lua.execute('KEPT.def.OnAccept(KEPT.frame, KEPT.data) flush()')
check('a yes for a recipe no longer looked at makes nothing', lua.eval('made()') == '1x1 1x1' and lua.eval('count("asked: a yes for a recipe no longer looked at, nothing made")') == 1, lua.eval('whys()'))
lua.execute('pick("Quest Thing") press(WIN.create)')
check('... and that recipe is still asked about afterwards', lua.eval('asked()') is not None)
lua.execute('CASTING = true')
check('a yes with the cast seen', lua.eval('yes()') is None and lua.eval('made()') == '1x1 1x1 4x1' and lua.eval('count("after a yes: a craft was under way")') == 1, lua.eval('whys()'))
lua.execute('CASTING = false pick("Plain Belt") press(WIN.create)')
check('a recipe that does not bind is made at once, unasked', lua.eval('asked()') is None and lua.eval('made()') == '1x1 1x1 4x1 2x1', lua.eval('made()'))
lua.execute('pick("Odd Charm") press(WIN.create)')
check('the figure says no, its tooltip says it binds: asked', 'Odd Charm binds to you' in (lua.eval('asked()') or ''), lua.eval('asked()'))
lua.execute('WIN:Hide()')
check('closing the window takes the question away', lua.eval('asked()') is None and lua.eval('made()') == '1x1 1x1 4x1 2x1')
lua.execute('KEPT.def.OnAccept(KEPT.frame, { id = 3, count = 1 }) flush()')
check('... and a yes with the window shut makes nothing', lua.eval('made()') == '1x1 1x1 4x1 2x1', lua.eval('made()'))
lua.execute('fire("TRADE_SKILL_SHOW") pick("Late Hat") press(WIN.create)')
check('a thing the game has not fetched: made unasked (never in the way of a craft)', lua.eval('asked()') is None and lua.eval('made()').endswith(' 5x1'), lua.eval('made()'))
lua.execute('REMAINING = 2 pick("Figure Says") press(WIN.create)')
check('while a craft runs the pill is Stop: it stops, asks nothing, makes nothing', lua.eval('STOPS') == 1 and lua.eval('asked()') is None and not lua.eval('made()').endswith('7x1'), lua.eval('made()'))
lua.execute('REMAINING = 0 LINKED = true')
check('another crafter\'s list: nothing to ask about', lua.eval('BD.MustAsk({ id = 7, name = "Figure Says" })') is False)
lua.execute('LINKED = false pick("Figure Says")')
check('... your own: asked', lua.eval('BD.MustAsk(row("Figure Says").entry)') is True)
lua.execute('P.db.bindAsk = false N = #CRAFTS press(WIN.create)')
check('the setting off: made at once, unasked', lua.eval('asked()') is None and lua.eval('#CRAFTS == N + 1 and CRAFTS[#CRAFTS]') == '7x1', lua.eval('made()'))
lua.execute('P.db.bindAsk = true press(WIN.create)')
check('... on again: asked (an unasked craft is no yes)', lua.eval('asked()') is not None)

lua = world('CAN = 5')
lua.execute('pick("Robe of Binding") press(WIN.plus) press(WIN.plus) press(WIN.create)')
check('three at a time: the question says how many', (lua.eval('asked()') or '').endswith('Make 3 anyway?'), lua.eval('asked()'))
lua.execute('press(WIN.plus)')
check('changing the count takes the question away', lua.eval('asked()') is None and lua.eval('made()') == '')
lua.execute('press(WIN.create) press(WIN.minus)')
check('... down as well as up', lua.eval('asked()') is None and lua.eval('made()') == '')
lua.execute('press(WIN.createAll)')
check('Create all: asked, with the number it would make', (lua.eval('asked()') or '').endswith('Make 5 anyway?'), lua.eval('asked()'))
lua.execute('press(WIN.createAll)')
check('... a second press leaves one question, not two', (lua.eval('asked()') or '').endswith('Make 5 anyway?') and lua.eval('made()') == '')
lua.execute('REMAINING = 4 yes()')
check('... a yes makes them all', lua.eval('made()') == '1x5', lua.eval('made()'))
check('... and the repeats seen running are on record as a craft under way', lua.eval('count("after a yes: a craft was under way")') == 1
      and lua.eval('count("after a yes: no craft seen a moment later")') == 0, lua.eval('whys()'))
lua.execute('REMAINING = 0 press(WIN.create)')
check('... and Create is then unasked too (one yes a recipe)', lua.eval('asked()') is None and lua.eval('made()') == '1x5 1x3', lua.eval('made()'))

lua = world('StaticPopup_Show = nil')
lua.execute('pick("Robe of Binding") press(WIN.create)')
check('a game with no dialogs: the craft goes ahead', lua.eval('made()') == '1x1', lua.eval('made()'))
check('... on record', lua.eval('count("no dialog to ask with: made without asking")') == 1, lua.eval('whys()'))
lua = world('NOPOP = true')
lua.execute('pick("Robe of Binding") press(WIN.create)')
check('the game shows no dialog (too many up): the craft goes ahead', lua.eval('made()') == '1x1', lua.eval('made()'))
check('... on record, and not as a no', lua.eval('count("the game showed no dialog: made without asking")') == 1 and lua.eval('count("asked: not made")') == 0
      and lua.eval('count("asked before making")') == 0, lua.eval('whys()'))
lua.execute('press(WIN.create)')
check('... and that was no yes: the next press tries to ask again', lua.eval('count("the game showed no dialog: made without asking")') == 2, lua.eval('whys()'))

# the setting's row, run out of Panel.lua
PANEL = io.open(os.path.join(ADDON, 'Panel.lua'), encoding='utf-8').read()
a = PANEL.find('{ "Ask before making what binds to you", kind = "switch"')
b = PANEL.find('{ "What a reagent makes, on its tooltip"', a)
check('the setting has a row on the Professions page', a > PANEL.find('{ key = "professions"') > 0 and b > a)
lua = world()
lua.execute('ns.modules.Professions = P ROW = (loadstring("return " .. ...))()', PANEL[a:b].rstrip().rstrip(','))
check('... a switch, on by default', lua.eval('ROW.kind') == 'switch' and lua.eval('ROW.get()') is True and lua.eval('BD.Asks()') is True)
lua.execute('ROW.set()')
check('... off: no asking', lua.eval('ROW.get()') is False and lua.eval('BD.Asks()') is False and lua.eval('P.db.bindAsk') is False)
lua.execute('ROW.set()')
check('... and on again', lua.eval('ROW.get()') is True and lua.eval('BD.Asks()') is True)
check('... its note fits its line', len(lua.eval('ROW.note')) <= 60, len(lua.eval('ROW.note')))
check('... and the search knows other words for it', PANEL.count('["Ask before making what binds to you"] = "') == 1 and 'soulbound' in PANEL[PANEL.find('["Ask before making what binds to you"] = "'):][:160])
NOTES = io.open(os.path.join(ADDON, 'Guide.lua'), encoding='utf-8').read()
check('the guide\'s card says Create asks', 'Create asks first' in NOTES[NOTES.find('{ "The padlock"'):][:420])

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
