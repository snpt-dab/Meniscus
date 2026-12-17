"""A quickslot's row kept open by a right click (Extras.lua "A quickslot's row
kept open": FP = EX.FlyPin, and buildFlyout).

Asked for (0.1.959): "let's add right-click functionality to the quickpips
around the minimap, right-click toggles a menu to stay open until closed".

Extras.lua from "Spells on the bag discs" to "Talent points waiting" (the
whole row builder) is run against a stand-in that keeps the game's rules for
guarded frames, written down from Blizzard_RestrictedAddOnEnvironment:

  * a guarded frame takes no show, hide, placing, size or attribute from
    ordinary code in a fight (counted in REFUSED, nothing happens);
  * a snippet sees a frame only as a handle with the game's own short list
    of methods; in a fight a handle of a frame that is not guarded is no use;
    a frame placed against must be guarded; no attribute whose name begins
    with "_" can be read or written; nothing of the game's globals is there;
  * a wrapped click runs the snippet before, the button's own action, and the
    snippet after only if the first handed back a word;
  * `Execute` is refused in a fight;
  * a hook of ours that runs while a snippet does is ordinary code again.

What is asked of it: what is open after each click, in and out of a fight;
whether a click elsewhere was swallowed; where two open rows on one side
stand (never over each other); what is remembered for the next login.

    PYTHONPATH=<folder with lupa> python dist/tests/quickslot_pin.py [-v] [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Extras.lua'), encoding='utf-8').read()
BLOCK = SRC[SRC.index('-- ── Spells on the bag discs'):SRC.index('-- ── Talent points waiting')]
GUIDE = io.open(os.path.join(ADDON, 'Guide.lua'), encoding='utf-8').read()
fails, n = [], [0]


def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' (' + str(extra) + ')') if extra != '' and not ok else ''))


WORLD = r"""
function secret(v) return false end
function num(v) return type(v) == "number" end
function wipe(t) for k in pairs(t) do t[k] = nil end return t end
function call(fn, ...)
  if type(fn) ~= "function" then return end
  local r = { pcall(fn, ...) }
  if r[1] then return unpack(r, 2) end
end
NOW = 100
function GetTime() return NOW end
ns = { version = "test", commands = {}, modules = {} }
function ns:CharKey() return "Made-Up" end
EX = {}
MinimalUIDB = {}
Enum = { SpellBookSpellBank = { Player = 0 }, SpellBookItemType = { Spell = 1, FutureSpell = 2 } }
C_SpellBook = { GetNumSpellBookSkillLines = function() return 0 end }
C_Spell = { GetSpellTexture = function(id) return "spell" .. id end, GetSpellCooldown = function() return { startTime = 0, duration = 0 } end }
ITEMS = { [101] = { "Tough Jerky", 0, 5, "Food" }, [200] = { "Minor Healing Potion", 0, 1, "" }, [201] = { "Minor Healthstone", 0, 0, "" } }
for i = 1, 9 do ITEMS[500 + i] = { "Bread number " .. i, 0, 5, "Food" } end
C_Item = {
  GetItemInfoInstant = function(id) local t = ITEMS[id] return id, "", "", "", 1, t[2], t[3] end,
  GetItemSpell = function(id) return ITEMS[id][4] end,
  GetItemIconByID = function(id) return "thing" .. id end,
}
function itemName(id) return ITEMS[id] and ITEMS[id][1] or ("item " .. id) end
BAG = {}
function scanIDs(t, bag) if bag == 0 then for id in pairs(BAG) do t[id] = true end end end
function itemCount(id) return BAG[id] or 0 end
CC = {}
T = { border = { 0.2, 0.2, 0.2 }, accent = { 0.9, 0.7, 0.1 }, text = { 1, 1, 1 } }
MEDIA = ""

FIGHT, SECURE, REFUSED, ERRORS, USED, EXECUTE_BROKEN = false, false, {}, {}, {}, false
function InCombatLockdown() return FIGHT end
ALL, FRAMES, DRIVERS = {}, {}, {}
local PT = { TOPLEFT = { 0, 1 }, TOP = { 0.5, 1 }, TOPRIGHT = { 1, 1 }, LEFT = { 0, 0.5 }, CENTER = { 0.5, 0.5 }, RIGHT = { 1, 0.5 },
             BOTTOMLEFT = { 0, 0 }, BOTTOM = { 0.5, 0 }, BOTTOMRIGHT = { 1, 0 } }
-- a thing drawn (a texture, a mask, a text): every method does nothing
function stub()
  local o = { isStub = true }
  setmetatable(o, { __index = function(_, k)
    if type(k) ~= "string" or not k:find("^%u") then return nil end
    return function(self, v) if k == "SetVertexColor" then self.color = v end end
  end })
  return o
end
local function script(f, what, ...)   -- a script of ours is ordinary code, whoever set it off
  local fn = f.scripts[what]
  if not fn then return end
  local s = SECURE
  SECURE = false
  fn(f, ...)
  SECURE = s
end
-- may ordinary code do this to the frame now?
local function may(f, what)
  if f.guarded and FIGHT and not SECURE then REFUSED[#REFUSED + 1] = what .. " on " .. tostring(f.name or f.template or "a frame") return false end
  return true
end
function visible(f)
  while f do
    if not f.shown then return false end
    f = f.parent
  end
  return true
end
local F = {}
function F:IsShown() return self.shown end
function F:IsVisible() return visible(self) end
function F:Show() if not may(self, "Show") then return end if not self.shown then self.shown = true script(self, "OnShow") end end
function F:Hide() if not may(self, "Hide") then return end if self.shown then self.shown = false script(self, "OnHide") end end
function F:SetShown(v) if v then self:Show() else self:Hide() end end
function F:SetSize(w, h) if may(self, "SetSize") then self.w, self.h = w, h end end
function F:SetWidth(w) if may(self, "SetWidth") then self.w = w end end
function F:SetHeight(h) if may(self, "SetHeight") then self.h = h end end
function F:GetWidth() return self.w end
function F:GetHeight() return self.h end
function F:ClearAllPoints() if may(self, "ClearAllPoints") then self.pts, self.all = {}, nil end end
function F:SetPoint(point, rel, relpoint, x, y)
  if not may(self, "SetPoint") then return end
  if type(rel) == "number" then rel, relpoint, x, y = self.parent, point, rel, relpoint end
  self.pts[#self.pts + 1] = { point = point, rel = rel or self.parent, relpoint = relpoint or point, x = x or 0, y = y or 0 }
end
function F:SetAllPoints(rel) if may(self, "SetAllPoints") then self.all = rel or self.parent end end
function F:GetNumPoints() return #self.pts end
function F:SetAttribute(k, v)
  if not may(self, "SetAttribute") then return end
  self.attrs[k] = v
  script(self, "OnAttributeChanged", k, v)
end
function F:GetAttribute(k) return self.attrs[k] end
function F:SetScript(what, fn) self.scripts[what] = fn end
function F:GetScript(what) return self.scripts[what] end
function F:HookScript(what, fn)
  local was = self.scripts[what]
  self.scripts[what] = function(...) if was then was(...) end fn(...) end
end
function F:RegisterEvent(e) self.events[e] = true end
function F:RegisterForClicks(...) self.clicks = { ... } end
function F:SetFrameLevel(l) self.level = l end
function F:GetFrameLevel() return self.level end
function F:SetFrameStrata(s) self.strata = s end
function F:GetParent() return self.parent end
function F:IsMouseOver() return MOUSEOVER == self end
function F:CreateTexture() local t = stub() self.made = self.made or {} self.made[#self.made + 1] = t return t end
function F:CreateMaskTexture() return stub() end
function F:CreateFontString() return stub() end
-- (only a frame made from one of the game's guarded handler templates has these)
local H = {}
function H:SetFrameRef(label, ref)
  if not may(self, "SetFrameRef") then return end
  self.attrs["frameref-" .. label] = handle(ref)
end
function H:Execute(body)
  if FIGHT then error("Cannot use SecureHandlers API during combat") end
  if EXECUTE_BROKEN then error("Execute: not on this game") end
  run(self, "self", body, handle(self))
end
function frame(kind, name, parent, template)
  local f = { kind = kind, name = name, parent = parent, template = template, shown = true, attrs = {}, scripts = {}, events = {},
              pts = {}, w = 0, h = 0, level = (parent and parent.level or 0) + 1, strata = parent and parent.strata or "MEDIUM" }
  f.guarded = template and template:find("Secure") and true or false
  f.handler = template and template:find("SecureHandler") and true or false
  f.isAction = template and template:find("SecureActionButton") and true or false
  setmetatable(f, { __index = function(_, k)
    if F[k] then return F[k] end
    if H[k] then return f.handler and H[k] or nil end
    if type(k) == "string" and k:find("^%u") then return function() end end
  end })
  ALL[#ALL + 1] = f
  if name then FRAMES[name] = f end
  return f
end
function CreateFrame(kind, name, parent, template) return frame(kind, name, parent, template) end
UIParent = frame("Frame", "UIParent")
UIParent.fixed = { 0, 0, 1600, 900 }
DOME = frame("Frame", "Dome", UIParent)
DOME.fixed = { 700, 40, 200, 200 }
MinimalUI_MinimapDome = DOME
RIM_Y = 30
ns.modules.Minimap = { RimOffset = function(size) return math.sqrt(100 * 100 - RIM_Y * RIM_Y), RIM_Y end }
-- where a frame is: left, bottom, width, height
function rect(f)
  if f.fixed then return unpack(f.fixed) end
  if f.all then return rect(f.all) end
  local p = f.pts[1]
  if not p then return 0, 0, f.w, f.h end
  local l, b, w, h = rect(p.rel)
  local ax, ay = l + w * PT[p.relpoint][1] + p.x, b + h * PT[p.relpoint][2] + p.y
  return ax - f.w * PT[p.point][1], ay - f.h * PT[p.point][2], f.w, f.h
end

-- ── what a snippet sees of a frame: the game's own list of methods ──────────
HANDLE = {}
local OF = setmetatable({}, { __mode = "k" })
function handle(f)
  if not f.hd then f.hd = setmetatable({}, { __index = HANDLE }) OF[f.hd] = f end
  return f.hd
end
local function fr(h)
  local f = OF[h]
  if not f then error("not a frame handle") end
  if FIGHT and not f.guarded then error("a handle of a frame that is not guarded, in a fight") end
  return f
end
function HANDLE.IsShown(h) return fr(h).shown end
function HANDLE.IsVisible(h) return visible(fr(h)) end
function HANDLE.Show(h) local f = fr(h) f:Show() f:SetAttribute("statehidden", nil) end
function HANDLE.Hide(h) local f = fr(h) f:Hide() f:SetAttribute("statehidden", true) end
function HANDLE.GetAttribute(h, name)
  if type(name) ~= "string" or name:find("^_") then return nil end
  local v = fr(h).attrs[name]
  if type(v) == "table" and not OF[v] then return nil end
  return v
end
function HANDLE.SetAttribute(h, name, v)
  if type(name) ~= "string" or name:find("^_") then error("Invalid attribute name") end
  local tv = type(v)
  if tv ~= "string" and tv ~= "nil" and tv ~= "number" and tv ~= "boolean" and not OF[v] then error("Invalid attribute value") end
  fr(h):SetAttribute(name, v)
end
function HANDLE.GetFrameRef(h, label)
  local v = fr(h).attrs["frameref-" .. tostring(label)]
  if type(v) == "table" and OF[v] then return v end
  return nil
end
function HANDLE.ClearAllPoints(h) fr(h):ClearAllPoints() end
function HANDLE.SetPoint(h, point, rel, relpoint, x, y)
  local f = fr(h)
  if type(relpoint) == "number" then relpoint, x, y = nil, relpoint, x end
  if relpoint == nil then relpoint = point end
  if x == nil and y == nil then x, y = 0, 0 else x, y = tonumber(x), tonumber(y) end
  if not PT[point] then error("Invalid point '" .. tostring(point) .. "'") end
  if not PT[relpoint] then error("Invalid relative point '" .. tostring(relpoint) .. "'") end
  if not (x and y) then error("Invalid offset") end
  local real
  if type(rel) == "table" and OF[rel] then
    real = OF[rel]
    if not real.guarded then error("Invalid relative frame handle") end   -- **MUST** be protected
  elseif rel ~= nil then
    error("Invalid relative frame id '" .. tostring(rel) .. "'")
  end
  f:SetPoint(point, real or UIParent, relpoint, x, y)
end
function HANDLE.RunAttribute(h, name, ...)
  local f = fr(h)
  local body = f.attrs[name]
  if type(body) ~= "string" then error("Invalid snippet body") end
  return run(f, "self,...", body, h, ...)
end
-- a snippet, in the surroundings of `header`: nothing of the game's there
function run(header, sig, body, ...)
  local make, err = loadstring("return function(" .. sig .. ") " .. body .. "\nend", "snippet")
  if not make then ERRORS[#ERRORS + 1] = tostring(err) return end
  local fn = make()
  setfenv(fn, { owner = handle(header), control = handle(header) })
  local s = SECURE
  SECURE = true
  local r = { pcall(fn, ...) }
  SECURE = s
  if not r[1] then ERRORS[#ERRORS + 1] = tostring(r[2]) return end
  return unpack(r, 2)
end
function SecureHandlerWrapScript(f, what, header, pre, post)
  if not header.guarded then error("Header frame must be explicitly protected") end
  f.wrap = { header = header, pre = pre, post = post }
end
function RegisterStateDriver(f, what, cond)
  DRIVERS[#DRIVERS + 1] = f
  f.shown = FIGHT
end
function fight(on)
  if on then fire("PLAYER_REGEN_DISABLED") FIGHT = true else FIGHT = false end
  SECURE = true
  for _, f in ipairs(DRIVERS) do f:SetShown(on) end
  SECURE = false
  if not on then fire("PLAYER_REGEN_ENABLED") end
  runTimers()
end
function fire(e, ...)
  for _, f in ipairs(ALL) do
    if f.events[e] and f.scripts.OnEvent then f.scripts.OnEvent(f, e, ...) end
  end
end
local function hears(f, down)
  for _, c in ipairs(f.clicks or { "AnyUp" }) do
    if c == (down and "AnyDown" or "AnyUp") then return true end
  end
  return false
end
local function edge(f, button, down)
  if not visible(f) or not hears(f, down) then return end
  if f.wrap then
    local nb, msg = run(f.wrap.header, "self,button,down", f.wrap.pre, handle(f), button, down)
    if nb == false then return end
    -- (the button's own action: a guarded action button acts on the press)
    if f.isAction and down and f.attrs.type then USED[#USED + 1] = tostring(f.attrs.item or f.attrs.spell) end
    if f.wrap.post and msg ~= nil then run(f.wrap.header, "self,message,button,down", f.wrap.post, handle(f), msg, button, down) end
  elseif f.attrs._onclick and f.handler then
    run(f, "self,button,down", f.attrs._onclick, handle(f), button, down)
  end
end
-- the unseen button across the screen that is seen now, if any
function catcher()
  for _, f in ipairs(ALL) do
    if f.all == UIParent and f.kind == "Button" and visible(f) then return f end
  end
end
-- a click of the mouse on a frame. A disc lies under an unseen button that is
-- across the screen (the rows are in a higher layer): that one takes it.
function click(f, button)
  button = button or "LeftButton"
  local c = FIGHT and f.strata ~= "HIGH" and catcher()
  if c then f = c end
  MOUSEOVER = f
  fire("GLOBAL_MOUSE_DOWN", button)
  edge(f, button, true)
  edge(f, button, false)
  MOUSEOVER = nil
  runTimers()
  return c and "swallowed" or "taken"
end
-- a click on the world, away from everything of ours
function elsewhere()
  MOUSEOVER = nil
  fire("GLOBAL_MOUSE_DOWN", "LeftButton")
  local c = catcher()
  if c then edge(c, "LeftButton", true) edge(c, "LeftButton", false) end
  runTimers()
  return c and "swallowed" or "through"
end
TIP = {}
GameTooltip = stub()
function GameTooltip:SetOwner() TIP = {} end
function GameTooltip:SetText(s) TIP[#TIP + 1] = s end
function GameTooltip:AddLine(s) TIP[#TIP + 1] = s end
function GameTooltip:IsOwned() return false end
function ns:CreateText() return stub() end
function ns.Timed(label, fn) fn() end
function ns.AfterInit(fn) fn() end
TIMERS = {}
C_Timer = { After = function(d, fn) TIMERS[#TIMERS + 1] = fn end }
function runTimers()
  for round = 1, 4 do
    local t = TIMERS
    TIMERS = {}
    for _, fn in ipairs(t) do fn() end
  end
end
function send(e) fire(e) runTimers() end

-- ── what is asked ───────────────────────────────────────────────────────────
W = {}
function build(kind)
  if kind == "food" then
    W.food = buildFlyout({ name = "Food", row = "FoodRow", btn = "F", glyph = "g", title = "Food and drink", is = isFood,
      rank = function() return 0 end, slot = 0, side = -1, label = "food row" })
  elseif kind == "potions" then
    W.potions = buildFlyout({ name = "Potions", row = "PotionRow", btn = "P", glyph = "g", title = "Potions", is = isPotion,
      rank = potionRank, slot = 1, side = -1, label = "potion row" })
  else
    W.profs = buildFlyout({ name = "Profs", row = "ProfRow", btn = "R", glyph = "g", title = "Professions",
      spells = function(out) out[1] = 7 out[2] = 8 end, slot = 1, side = 1, label = "profession row" })
  end
  runTimers()
end
function both() build("potions") build("food") EX.FlyPin.Link(W.food, W.potions) runTimers() end
function open(k) return visible(W[k].fly) end
function kept(k) return W[k].kept == true and W[k].fly.attrs.pinned == true end
-- (the ring is the first thing the disc draws; lit = the accent colour)
function lit(k) return W[k].anchor.made[1].color == T.accent[1] end
function first(k) return FRAMES[(k == "food" and "F" or k == "potions" and "P" or "R") .. 1] end
-- the room a row's buttons take: left, bottom, right, top (nothing when none is seen)
function room(k)
  local l, b, r, t
  local pre = k == "food" and "F" or k == "potions" and "P" or "R"
  for i = 1, 12 do
    local f = FRAMES[pre .. i]
    if visible(f) then
      local x, y, w, h = rect(f)
      l, b = math.min(l or x, x), math.min(b or y, y)
      r, t = math.max(r or (x + w), x + w), math.max(t or (y + h), y + h)
    end
  end
  return l, b, r, t
end
function apart(a, b)
  local al, ab, ar, at = room(a)
  local bl, bb, br, bt = room(b)
  if not (al and bl) then return true end
  return ar <= bl or br <= al or at <= bb or bt <= ab
end
function bottom(k) local _, b = rect(W[k].fly) return b end
function top(k) local _, b, _, h = rect(W[k].fly) return b + h end
function right(k) local l, _, w = rect(W[k].fly) return l + w end
function disc(k) local l, b, w, h = rect(W[k].anchor) return l, b, l + w, b + h end
function onfile() return MinimalUIDB.quickPin ~= nil end
function notes(what) return (MinimalUIDB.quickpin or {})[what] or 0 end
function clean() return #ERRORS == 0 and #REFUSED == 0 end
function trouble() return table.concat(ERRORS, " / ") .. " | " .. table.concat(REFUSED, " / ") end
"""


def world(db=None):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(WORLD)
    if db:
        lua.execute(db)
    lua.globals().CODE = BLOCK + '\nDISC_, isPotion_, potionRank_, isFood_, buildFlyout_ = DISC, isPotion, potionRank, isFood, buildFlyout\n'
    lua.execute('assert(loadstring(CODE, "Extras.lua"))() DISC, isPotion, potionRank, isFood, buildFlyout = DISC_, isPotion_, potionRank_, isFood_, buildFlyout_')
    return lua


def ev(lua, s):
    return lua.eval(s)


# ── 1. a plain click is what it was ─────────────────────────────────────────
for where in ('out of a fight', 'in a fight'):
    lua = world()
    lua.execute('BAG = { [200] = 3, [201] = 1 } build("potions")')
    check('1a %s: the disc is there, its row closed' % where, ev(lua, 'visible(W.potions.anchor)') and not ev(lua, 'open("potions")'))
    if where == 'in a fight':
        lua.execute('fight(true)')
    lua.execute('click(W.potions.anchor)')
    check('1b %s: a click on the disc opens the row, not kept' % where, ev(lua, 'open("potions")') and not ev(lua, 'kept("potions")'))
    lua.execute('click(first("potions"))')
    check('1c %s: a thing used from it: used once, and the row closes' % where, ev(lua, '#USED') == 1 and not ev(lua, 'open("potions")'), ev(lua, '#USED'))
    lua.execute('click(W.potions.anchor)')
    r = ev(lua, 'elsewhere()')
    check('1d %s: a click elsewhere closes it (%s)' % (where, 'that click swallowed' if where == 'in a fight' else 'the click goes through'),
          not ev(lua, 'open("potions")') and r == ('swallowed' if where == 'in a fight' else 'through'), r)
    r = ev(lua, 'elsewhere()')
    check('1e %s: the next click elsewhere is nobody\'s' % where, r == 'through', r)
    lua.execute('click(W.potions.anchor) click(W.potions.anchor)')
    if where == 'in a fight':
        # (the unseen button lies over the disc too: the second click is swallowed and closes it, as before)
        check('1f in a fight: a second click on the disc closes it', not ev(lua, 'open("potions")'))
    else:
        check('1f out of a fight: a second click on the disc closes it', not ev(lua, 'open("potions")'))
    check('1g %s: nothing refused, no fault' % where, ev(lua, 'clean()'), ev(lua, 'trouble()'))
    check('1h %s: nothing written down as kept' % where, not ev(lua, 'onfile()'))

# ── 2. a right click keeps it open ──────────────────────────────────────────
for where in ('out of a fight', 'in a fight'):
    lua = world()
    lua.execute('BAG = { [200] = 3, [201] = 1 } build("potions")')
    if where == 'in a fight':
        lua.execute('fight(true)')
    lua.execute('click(W.potions.anchor, "RightButton")')
    check('2a %s: a right click on the disc opens the row, kept' % where, ev(lua, 'open("potions")') and ev(lua, 'kept("potions")'))
    check('2b %s: the disc\'s ring is lit, the mouse elsewhere' % where, ev(lua, 'lit("potions")') is True)
    lua.execute('click(first("potions")) click(first("potions"))')
    check('2c %s: things used from it: used, and the row stays' % where, ev(lua, '#USED') == 2 and ev(lua, 'open("potions")'), ev(lua, '#USED'))
    r = ev(lua, 'elsewhere()')
    check('2d %s: a click elsewhere goes through and the row stays' % where, r == 'through' and ev(lua, 'open("potions")'), r)
    check('2e %s: no unseen button lies across the screen for a kept row' % where, ev(lua, 'catcher()') is None)
    check('2f %s: nothing of it written down (kept until a reload, no longer)' % where, not ev(lua, 'onfile()'))
    r = ev(lua, 'click(W.potions.anchor, "RightButton")')
    check('2g %s: a right click on the disc closes it and lets it go' % where,
          r == 'taken' and not ev(lua, 'open("potions")') and not ev(lua, 'kept("potions")') and not ev(lua, 'onfile()'), r)
    check('2g2 %s: ... and the ring is plain again' % where, ev(lua, 'lit("potions")') is False)
    lua.execute('click(W.potions.anchor, "RightButton")')
    r = ev(lua, 'click(W.potions.anchor)')
    check('2h %s: kept again, then a plain click on the disc: closed and let go' % where,
          r == 'taken' and not ev(lua, 'open("potions")') and not ev(lua, 'kept("potions")') and not ev(lua, 'onfile()'), r)
    lua.execute('click(W.potions.anchor)')
    check('2i %s: opened by a plain click after that: not kept, and closes at a click elsewhere' % where,
          ev(lua, 'open("potions")') and not ev(lua, 'kept("potions")'))
    lua.execute('elsewhere()')
    check('2j ... it does', not ev(lua, 'open("potions")'))
    check('2k %s: nothing refused, no fault' % where, ev(lua, 'clean()'), ev(lua, 'trouble()'))
    tail = ', in a fight' if where == 'in a fight' else ''
    check('2l %s: counted in words' % where, ev(lua, 'notes("Potions: kept open%s")' % tail) == 2 and ev(lua, 'notes("Potions: let go%s")' % tail) == 2,
          dict(ev(lua, 'MinimalUIDB.quickpin') or {}))

# ── 3. a row open already, then a right click ───────────────────────────────
lua = world()
lua.execute('BAG = { [200] = 3 } build("potions") click(W.potions.anchor)')
check('3a open by a plain click', ev(lua, 'open("potions")') and not ev(lua, 'kept("potions")'))
lua.execute('click(W.potions.anchor, "RightButton")')
check('3b a right click on its disc keeps it: still open', ev(lua, 'open("potions")') and ev(lua, 'kept("potions")'))
lua.execute('elsewhere() click(first("potions"))')
check('3c ... and it stays through a click elsewhere and a thing used', ev(lua, 'open("potions")'))
# in a fight a row that is open and not kept has the unseen button over its disc: the right click closes it, as any click does
lua = world()
lua.execute('BAG = { [200] = 3 } build("potions") fight(true) click(W.potions.anchor)')
r = ev(lua, 'click(W.potions.anchor, "RightButton")')
check('3d in a fight the disc of an open row that is not kept is under the unseen button: the click closes the row',
      r == 'swallowed' and not ev(lua, 'open("potions")') and not ev(lua, 'kept("potions")'), r)
lua.execute('click(W.potions.anchor, "RightButton")')
check('3e ... and the next right click opens it kept', ev(lua, 'open("potions")') and ev(lua, 'kept("potions")') and ev(lua, 'clean()'), ev(lua, 'trouble()'))

# ── 4. fights beginning and ending ──────────────────────────────────────────
lua = world()
lua.execute('BAG = { [200] = 3 } build("potions") click(W.potions.anchor, "RightButton") fight(true)')
check('4a kept open, a fight begins: still open, nothing across the screen', ev(lua, 'open("potions")') and ev(lua, 'catcher()') is None)
r = ev(lua, 'elsewhere()')
check('4b ... a click on the world goes through', r == 'through' and ev(lua, 'open("potions")'), r)
lua.execute('click(first("potions")) fight(false)')
check('4c ... used in the fight, the fight ends: still open and kept', ev(lua, 'open("potions")') and ev(lua, 'kept("potions")') and ev(lua, '#USED') == 1)
lua.execute('click(W.potions.anchor)')
check('4d closed by a click on the disc', not ev(lua, 'open("potions")') and ev(lua, 'clean()'), ev(lua, 'trouble()'))
lua.execute('click(W.potions.anchor) fight(true)')
check('4e open and not kept, a fight begins: the unseen button is there, as before', ev(lua, 'catcher()') is not None)
lua.execute('elsewhere()')
check('4f ... and closes it at the next click', not ev(lua, 'open("potions")') and ev(lua, 'catcher()') is None)
lua.execute('click(W.potions.anchor, "RightButton") fight(false) fight(true)')
check('4g kept in one fight, into the next: nothing across the screen', ev(lua, 'open("potions")') and ev(lua, 'catcher()') is None and ev(lua, 'clean()'),
      ev(lua, 'trouble()'))
lua.execute('click(W.potions.anchor, "RightButton") click(W.potions.anchor)')
check('4h let go in a fight, opened by a plain click: the unseen button is back', ev(lua, 'open("potions")') and ev(lua, 'catcher()') is not None)

# ── 5. two rows on the left, both open ──────────────────────────────────────
for rim in (0, 30, 70):
    for where in ('out of a fight', 'in a fight'):
        lua = world()
        lua.execute('RIM_Y = %d BAG = { [200] = 3, [201] = 1, [101] = 5 } both()' % rim)
        tag = '%s, the discs %d up the rim' % (where, rim)
        home = ev(lua, 'bottom("potions")')
        _, _, _, dtop = ev(lua, 'disc("potions")')
        dleft = ev(lua, 'disc("potions")')[0]
        check('5a %s: the potions\' row begins at its own disc\'s corner' % tag, abs(home - dtop) < 1e-6 and abs(ev(lua, 'right("potions")') - dleft) < 1e-6)
        if where == 'in a fight':
            lua.execute('fight(true)')
        lua.execute('click(W.potions.anchor, "RightButton")')
        check('5b %s: potions kept open, food closed: at its own disc' % tag, abs(ev(lua, 'bottom("potions")') - home) < 1e-6)
        r = ev(lua, 'click(W.food.anchor, "RightButton")')
        check('5c %s: food kept open too: both open' % tag, r == 'taken' and ev(lua, 'open("food")') and ev(lua, 'open("potions")'), r)
        check('5d %s: the two rows do not lie over each other' % tag, ev(lua, 'apart("food", "potions")'),
              (ev(lua, 'room("food")'), ev(lua, 'room("potions")')))
        check('5e %s: the potions\' row stands on the food\'s, a gap of 4 over it' % tag, abs(ev(lua, 'bottom("potions")') - ev(lua, 'top("food")') - 4) < 1e-6,
              (ev(lua, 'bottom("potions")'), ev(lua, 'top("food")')))
        check('5f %s: ... and keeps its own distance from the map' % tag, abs(ev(lua, 'right("potions")') - dleft) < 1e-6, (ev(lua, 'right("potions")'), dleft))
        check('5g %s: it was over the food\'s row where it began (the reason for all this)' % tag, home < ev(lua, 'top("food")'))
        lua.execute('click(first("food")) click(first("potions"))')
        check('5h %s: a thing used from each: both stay, as they stand' % tag,
              ev(lua, '#USED') == 2 and ev(lua, 'open("food")') and ev(lua, 'open("potions")') and ev(lua, 'apart("food", "potions")'))
        lua.execute('click(W.food.anchor)')
        check('5i %s: the food\'s row closed: the potions\' is back at its disc' % tag,
              not ev(lua, 'open("food")') and ev(lua, 'open("potions")') and abs(ev(lua, 'bottom("potions")') - home) < 1e-6, ev(lua, 'bottom("potions")'))
        lua.execute('click(W.food.anchor)')
        check('5j %s: food opened by a plain click under a kept potions\' row: apart again' % tag,
              ev(lua, 'open("food")') and ev(lua, 'apart("food", "potions")') and abs(ev(lua, 'bottom("potions")') - ev(lua, 'top("food")') - 4) < 1e-6)
        lua.execute('click(first("food"))')
        check('5k %s: a thing eaten: the food\'s row closes, the potions\' comes down and stays open' % tag,
              not ev(lua, 'open("food")') and ev(lua, 'open("potions")') and abs(ev(lua, 'bottom("potions")') - home) < 1e-6)
        lua.execute('click(W.food.anchor) elsewhere()')
        check('5l %s: food opened and closed by a click elsewhere: the same' % tag,
              not ev(lua, 'open("food")') and ev(lua, 'open("potions")') and abs(ev(lua, 'bottom("potions")') - home) < 1e-6)
        check('5m %s: nothing refused, no fault' % tag, ev(lua, 'clean()'), ev(lua, 'trouble()'))
lua = world()
lua.execute('BAG = { [200] = 3, [101] = 5 } for i = 1, 8 do BAG[500 + i] = 1 end both()')
lua.execute('click(W.food.anchor, "RightButton") click(W.potions.anchor, "RightButton")')
_, fb, _, ft = ev(lua, 'room("food")')
check('5n nine kinds of food: two rows of it', abs((ft - fb) - 64) < 1e-6, (fb, ft))
check('5o ... and the potions\' row stands on the upper one', ev(lua, 'apart("food", "potions")') and abs(ev(lua, 'bottom("potions")') - ft - 4) < 1e-6,
      (ev(lua, 'bottom("potions")'), ft))
lua.execute('BAG = { [200] = 3, [101] = 5 } send("BAG_UPDATE_DELAYED")')
_, fb, _, ft = ev(lua, 'room("food")')
check('5p the bread eaten: one row of food, the potions\' row down with it', abs((ft - fb) - 30) < 1e-6 and abs(ev(lua, 'bottom("potions")') - ft - 4) < 1e-6)
home = ev(lua, 'disc("potions")')[3]
lua.execute('BAG = { [200] = 3 } send("BAG_UPDATE_DELAYED")')
check('5q no food left: its disc and row are gone, the potions\' row is at its own disc',
      not ev(lua, 'visible(W.food.anchor)') and not ev(lua, 'open("food")') and ev(lua, 'open("potions")') and abs(ev(lua, 'bottom("potions")') - home) < 1e-6)
check('5r ... the food\'s row is still the kept one', ev(lua, 'kept("food")') and not ev(lua, 'onfile()'))
lua.execute('BAG = { [200] = 3, [101] = 2 } send("BAG_UPDATE_DELAYED")')
check('5s food again: its row is back, open and kept, the potions\' on top of it',
      ev(lua, 'open("food")') and ev(lua, 'kept("food")') and ev(lua, 'apart("food", "potions")') and ev(lua, 'clean()'), ev(lua, 'trouble()'))
lua.execute('RIM_Y = 60 send("BAG_UPDATE_DELAYED")')
check('5t the discs moved along the rim: the rows follow and stay apart',
      ev(lua, 'apart("food", "potions")') and abs(ev(lua, 'right("potions")') - ev(lua, 'disc("potions")')[0]) < 1e-6)
# a fight: in the bags nothing may be placed by us; what guarded code places still is
lua = world()
lua.execute('BAG = { [200] = 3, [101] = 5 } both() click(W.potions.anchor, "RightButton") fight(true) BAG[101] = nil send("BAG_UPDATE_DELAYED")')
check('5u in a fight a change in the bags places nothing and nothing is refused', ev(lua, 'clean()'), ev(lua, 'trouble()'))
lua.execute('fight(false)')
check('5v ... the fight over: the food\'s disc goes', not ev(lua, 'visible(W.food.anchor)') and ev(lua, 'open("potions")') and ev(lua, 'clean()'), ev(lua, 'trouble()'))

# ── 6. the row on the right, alone ──────────────────────────────────────────
lua = world()
lua.execute('build("profs")')
pts = ev(lua, 'W.profs.fly.pts[1].point')
lua.execute('click(W.profs.anchor, "RightButton") click(first("profs")) elsewhere()')
check('6a the professions\' row: kept open by a right click, stays', ev(lua, 'open("profs")') and ev(lua, 'kept("profs")') and ev(lua, '#USED') == 1)
check('6b a row with none under it is never placed anew', ev(lua, '#W.profs.fly.pts') == 1 and ev(lua, 'W.profs.fly.pts[1].point') == pts == 'BOTTOMLEFT')
lua.execute('fight(true) click(W.profs.anchor, "RightButton") click(W.profs.anchor, "RightButton") fight(false)')
check('6c ... let go and kept again in a fight', ev(lua, 'open("profs")') and ev(lua, 'kept("profs")') and ev(lua, 'clean()'), ev(lua, 'trouble()'))

# ── 7. kept until a reload or a logout, no longer ───────────────────────────
# (0.1.1048; reported: "pinning a quickpip menu open keeps it open forever
# until i close it. let's have it close on reload/logout")
lua = world()
lua.execute('BAG = { [200] = 3, [101] = 5 } both() click(W.potions.anchor, "RightButton")')
check('7a kept: open and kept, and nothing of it goes on file', ev(lua, 'open("potions")') and ev(lua, 'kept("potions")') and ev(lua, 'MinimalUIDB.quickPin') is None,
      ev(lua, 'type(MinimalUIDB.quickPin)'))
DB = 'MinimalUIDB.quickPin = { ["Made-Up"] = { Potions = true, Professions = true } }'
lua = world(DB)
lua.execute('BAG = { [200] = 3, [101] = 5 } both()')
check('7b a login after an older version kept a row: every row closed and not kept',
      not ev(lua, 'open("potions")') and not ev(lua, 'kept("potions")') and not ev(lua, 'open("food")') and ev(lua, 'clean()'), ev(lua, 'trouble()'))
check('7c ... what that version wrote is off the file, said once in the record',
      ev(lua, 'MinimalUIDB.quickPin') is None and ev(lua, 'notes("rows kept open by an older version: forgotten")') == 1
      and ev(lua, 'notes("Potions: kept open")') == 0 and ev(lua, 'notes("Potions: opened again, kept open when last played")') == 0,
      dict(ev(lua, 'MinimalUIDB.quickpin') or {}))
lua.execute('send("BAG_UPDATE_DELAYED") send("BAG_UPDATE_DELAYED")')
check('7d ... and no change in the bags opens it', not ev(lua, 'open("potions")') and not ev(lua, 'kept("potions")'))
lua.execute('click(W.potions.anchor, "RightButton") send("BAG_UPDATE_DELAYED")')
check('7e a right click keeps it as ever, still with nothing on file', ev(lua, 'open("potions")') and ev(lua, 'kept("potions")') and ev(lua, 'MinimalUIDB.quickPin') is None)
lua = world(DB)
lua.execute('build("potions")')
check('7f a login with no potions: no disc, nothing open, the file let go all the same',
      not ev(lua, 'visible(W.potions.anchor)') and not ev(lua, 'open("potions")') and ev(lua, 'MinimalUIDB.quickPin') is None)
lua.execute('BAG = { [200] = 1 } send("BAG_UPDATE_DELAYED")')
check('7g a potion found: the disc shows, its row stays closed', ev(lua, 'visible(W.potions.anchor)') and not ev(lua, 'open("potions")') and not ev(lua, 'kept("potions")') and ev(lua, 'clean()'),
      ev(lua, 'trouble()'))
lua = world(DB)
lua.execute('build("potions") FIGHT = true BAG = { [200] = 3 } send("BAG_UPDATE_DELAYED") fight(false)')
check('7h the bags known only in a fight: nothing opened when it ends, nothing refused', not ev(lua, 'open("potions")') and not ev(lua, 'kept("potions")') and ev(lua, 'clean()'),
      ev(lua, 'trouble()'))
lua = world()
lua.execute('BAG = { [200] = 3 } build("potions")')
check('7i nothing on file: nothing said of forgetting', ev(lua, 'notes("rows kept open by an older version: forgotten")') == 0)
check('7j the guarded code has no word left for opening a row kept', '"open"' not in ev(lua, 'EX.FlyPin.OP') and ev(lua, 'EX.FlyPin.Book') is None)

# ── 8. a kept row emptied ───────────────────────────────────────────────────
lua = world()
lua.execute('BAG = { [200] = 1 } build("potions") click(W.potions.anchor, "RightButton") BAG = {} send("BAG_UPDATE_DELAYED")')
check('8a the last potion gone: the disc goes and the row with it', not ev(lua, 'visible(W.potions.anchor)') and not ev(lua, 'open("potions")'))
lua.execute('BAG = { [201] = 1 } send("BAG_UPDATE_DELAYED")')
check('8b a healthstone found: the row is back, open and kept', ev(lua, 'open("potions")') and ev(lua, 'kept("potions")'))
lua = world()
lua.execute('BAG = { [200] = 1 } build("potions") click(W.potions.anchor) BAG = {} send("BAG_UPDATE_DELAYED") BAG = { [201] = 1 } send("BAG_UPDATE_DELAYED")')
check('8c a row not kept, emptied and filled again: closed, as before', ev(lua, 'visible(W.potions.anchor)') and not ev(lua, 'open("potions")') and ev(lua, 'clean()'),
      ev(lua, 'trouble()'))

# ── 9. where our own code cannot reach the guarded code ─────────────────────
lua = world()
lua.execute('EXECUTE_BROKEN = true BAG = { [200] = 3 } build("potions") click(W.potions.anchor)')
r = ev(lua, 'elsewhere()')
check('9a a game that will not run our request: a click elsewhere still closes a row that is not kept', not ev(lua, 'open("potions")') and r == 'through', r)
check('9b ... and the record says so', any('could not reach the row' in str(k) for k in dict(ev(lua, 'MinimalUIDB.quickpin') or {})),
      dict(ev(lua, 'MinimalUIDB.quickpin') or {}))
lua.execute('click(W.potions.anchor, "RightButton") elsewhere()')
check('9c ... a kept row stays all the same (a click is the game\'s own road)', ev(lua, 'open("potions")') and ev(lua, 'kept("potions")'))

# ── 10. what the player is told ─────────────────────────────────────────────
lua = world()
lua.execute('BAG = { [200] = 3 } build("potions") W.potions.anchor.scripts.OnEnter(W.potions.anchor)')
tip = list(ev(lua, 'TIP').values())
check('10a the disc\'s tooltip: its name, and what a right click does', tip[:1] == ['Potions'] and any('Right-click' in t and 'open' in t for t in tip), tip)
lua.execute('click(W.potions.anchor, "RightButton") TIP = {} W.potions.anchor.scripts.OnEnter(W.potions.anchor)')
check('10b no tooltip over an open row', list(ev(lua, 'TIP').values()) == [])
check('10c the guide has a card for it and the word\'s line says it',
      '"Keeping a row open"' in GUIDE and 'Right-click a quickslot to keep its row open' in GUIDE and 'a reload or a logout closes it' in GUIDE and 'when you next log in' not in GUIDE and 'Right-click one to keep its row open' in GUIDE)
check('10d the snippets name nothing a snippet cannot have',
      all(w not in ev(lua, 'EX.FlyPin.OP') + ev(lua, 'EX.FlyPin.LAY') for w in ('SetShown', 'GetParent():', 'print', 'InCombatLockdown')))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
