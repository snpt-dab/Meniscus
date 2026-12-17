"""The in-fight pill for a missing self buff, tried outside the game.

The "SELF BUFF IN A FIGHT" block of QuickBuff.lua is run against a stand-in
for the game's aura containers. The stand-in keeps the rules read in the
game's own code (Blizzard_AuraContainer and Blizzard_SharedXMLBase, build
1.60.1 71091): a group's options and their types; ten buttons made at once,
each handed to initializeFrame; includeSpellIDs as a map of spell numbers;
a container with a group is 1 by 1 empty, else its element's size; only a
frame made with DisableUntrustedLayoutScriptsTemplate may be anchored to
it; in a fight casting buttons can't be set up and aura buttons are closed.
The mechanism itself was seen working in game (trial of 0.1.779).

    PYTHONPATH=<folder with lupa> python dist/tests/self_missing.py [-v]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'QuickBuff.lua'), encoding='utf-8').read()
A = SRC.index('do -- SELF BUFF IN A FIGHT')
B = SRC.index('-- /men quickbuff : what it would cast now')
CHUNK = SRC[A:B]

HEAD = r'''
MinimalUIDB = {}
combat = false
function InCombatLockdown() return combat end
function date() return "12:00:00" end
TIMERS, PRINTED, EVENTS = {}, {}, {}
C_Timer = { After = function(_, f) TIMERS[#TIMERS + 1] = f end }
ns = { version = "test", commands = {} }
function ns:Print(str) PRINTED[#PRINTED + 1] = str end
function secret() return false end
function UnitClass() return "Shaman", "SHAMAN" end
CLASS_BUFFS = { SHAMAN = {
  { name = "Water Shield", self = true, any = { "Water Shield", "Lightning Shield" } },
  { name = "Weapon imbue", self = true, imbue = true, any = { "Rockbiter Weapon" } } } }
KNOWN = { ["Lightning Shield"] = { spellID = 324, iconID = 136051 } }
function known(n) return KNOWN[n] end
function namesOf(b) return b.any or { b.name } end
function bestSpell(b)
  for _, n in ipairs(namesOf(b)) do local i = known(n) if i then return n, i end end
end
ON = 324   -- the spell number of the buff now on you, or nil
C_UnitAuras = { GetAuraDataBySpellName = function(_, name)
  if ON and KNOWN[name] and KNOWN[name].spellID == ON then return { spellId = ON } end
end }

local TEMPLATES = { SecureActionButtonTemplate = 1, CustomAuraContainerTemplate = 1,
  DisableUntrustedLayoutScriptsTemplate = 1, DisableUntrustedScriptsTemplate = 1 }
ALL = {}
local function isUnder(w, top)
  while w do if w == top then return true end w = w.parent end
end
local function button(w)
  while w do if w.kind == "AuraButton" then return w end w = w.parent end
end
local M = {}
M.__index = function(t, k)
  local f = M[k]
  if f then
    return function(self, ...)
      if combat and button(self) then error("denied: auras are secret") end
      if combat and self.secure and (k == "SetAttribute" or k == "SetPoint" or k == "SetSize" or k == "Show" or k == "Hide") then
        error("blocked in a fight: " .. k)
      end
      return f(self, ...)
    end
  end
end
local function widget(kind, name, parent)
  local w = setmetatable({ kind = kind, name = name, parent = parent, points = {}, shown = true, level = 1 }, M)
  ALL[#ALL + 1] = w
  if name then _G[name] = w end
  return w
end
function M:SetSize(w, h) assert(type(w) == "number" and type(h) == "number", "SetSize: numbers") self.w, self.h = w, h end
function M:SetPoint(point, rel, relPoint, x, y)
  assert(type(point) == "string" and type(rel) == "table" and type(relPoint) == "string", "SetPoint: point, frame, point")
  if rel.grouped and not self.noLayoutScripts then
    error("a frame without the no-layout-scripts aspect can't be anchored to a container with a group")
  end
  -- (not known of the game: the one-place trial asks it. A game that says no:)
  if REFUSE_GUARDED and self.secure and rel.kind == "AuraContainer" then
    error("a guarded frame can't be anchored to an aura container")
  end
  self.points[#self.points + 1] = { point, rel, relPoint, x or 0, y or 0 }
end
function M:SetAllPoints(rel)
  rel = rel or self.parent
  self.points = { { "TOPLEFT", rel, "TOPLEFT", 0, 0 }, { "BOTTOMRIGHT", rel, "BOTTOMRIGHT", 0, 0 } }
end
function M:SetFrameStrata(s) self.strata = s end
function M:GetFrameLevel() return self.level end
function M:SetFrameLevel(n) assert(type(n) == "number") self.level = n end
function M:SetClipsChildren(v) self.clips = v end
function M:Hide() self.shown = false end
function M:Show() self.shown = true end
function M:IsShown() return self.shown end
function M:EnableMouse(v) self.mouse = v end
function M:RegisterEvent(e) EVENTS[e] = self end
function M:RegisterUnitEvent(e) EVENTS[e] = self end
function M:SetScript(_, f) self.script = f end
function M:HookScript(k, f) self.hooks = self.hooks or {} self.hooks[k] = f end
function M:GetHeight() local r = rect(self) return r[3] - r[4] end
NOW = 50
function GetTime() return NOW end
SPELLNAMES = { [324] = "Lightning Shield", [8017] = "Rockbiter Weapon" }
C_Spell = { GetSpellName = function(id) return SPELLNAMES[id] end }
-- a click: the press, then the release, as a casting button hears them
function click(w)
  if w.hooks and w.hooks.PreClick then w.hooks.PreClick(w, "LeftButton", true); w.hooks.PreClick(w, "LeftButton", false) end
end
function M:RegisterForClicks(...) self.clicks = { ... } end
function M:SetAttribute(k, v) self.attr = self.attr or {} self.attr[k] = v end
function M:SetText(s) self.text = s end
function M:SetTexCoord() end
function M:SetColorTexture() end
function M:SetTexture(v) self.texture = v end
function M:CreateTexture() return widget("Texture", nil, self) end
function M:CreateFontString() return widget("FontString", nil, self) end
local function made(self, n, opts)
  local out = {}
  for i = 1, n do
    local b = widget("AuraButton", nil, self)
    function b.SetIcon(me, tex)
      assert(type(tex) == "table" and tex.kind == "Texture", "SetIcon: a texture")
      assert(isUnder(tex, me), "SetIcon: the texture must be the button's child")
      me.icon = tex
    end
    if opts.initializeFrame then opts.initializeFrame(b) end
    out[i] = b
  end
  return out
end
local function checkOptions(opts, allowed)
  assert(type(opts) == "table", "options: a table")
  for k in pairs(opts) do assert(allowed[k], "options: unknown field " .. tostring(k)) end
  local cf = opts.candidateFilters
  if cf then
    assert(type(cf) == "table")
    assert(cf.includeSpellIDs == nil or type(cf.includeSpellIDs) == "table", "includeSpellIDs must be a table or nil")
  end
  assert(opts.initializeFrame == nil or type(opts.initializeFrame) == "function")
end
local SLOT = { templateNames = 1, initializeFrame = 1, candidateFilters = 1, sortMethod = 1, sortDirection = 1 }
local GROUP = { templateNames = 1, initializeFrame = 1, candidateFilters = 1, sortMethod = 1, sortDirection = 1,
  maxFrameCount = 1, layout = 1 }
local LAYOUT = { elementSpacing = 1, lineSpacing = 1, groupSpacing = 1, groupLineSpacing = 1, forceNewLine = 1,
  elementWidth = 1, elementHeight = 1, layoutIndex = 1 }
local function container(w)
  w.slots, w.groups = {}, {}
  function w.SetUnit(me, u) assert(type(u) == "string") me.unit = u end
  function w.SetEditModePreviewEnabled() end
  function w.SetAuraSlotCandidateFilters(me, key, cf)
    assert(me.slots[key], "no such slot")
    assert(type(cf) == "table" and (cf.includeSpellIDs == nil or type(cf.includeSpellIDs) == "table"))
    me.slots[key].opts.candidateFilters = cf
  end
  function w.SetAuraGroupCandidateFilters(me, key, cf)
    assert(me.groups[key], "no such group")
    assert(type(cf) == "table" and (cf.includeSpellIDs == nil or type(cf.includeSpellIDs) == "table"))
    me.groups[key].opts.candidateFilters = cf
  end
  function w.AddAuraSlot(me, key, filter, opts)
    assert(type(key) == "string" and key ~= "" and not me.slots[key], "slot key")
    assert(type(filter) == "string")
    checkOptions(opts, SLOT)
    local b = made(me, 1, opts)[1]
    me.slots[key] = { button = b, opts = opts }
    return b
  end
  function w.AddAuraGroup(me, key, filter, opts)
    assert(type(key) == "string" and key ~= "" and not me.groups[key], "group key")
    assert(type(filter) == "string")
    checkOptions(opts, GROUP)
    assert(opts.maxFrameCount == nil or type(opts.maxFrameCount) == "number")
    if opts.layout then
      for k, v in pairs(opts.layout) do assert(LAYOUT[k], "layout: unknown field " .. tostring(k)) end
    end
    me.groups[key] = { buttons = made(me, 10, opts), opts = opts }
    me.grouped, me.noLayoutScripts = true, true
  end
end
function CreateFrame(kind, name, parent, template)
  local w = widget(kind, name, parent)
  for tpl in (template or ""):gmatch("[^,%s]+") do
    assert(TEMPLATES[tpl], "no such template: " .. tpl)
    if tpl == "DisableUntrustedLayoutScriptsTemplate" then w.noLayoutScripts = true end
    if tpl == "SecureActionButtonTemplate" then
      w.secure = true
      if combat then error("a casting button can't be made in a fight") end
    end
  end
  if kind == "AuraContainer" then
    assert(template == "CustomAuraContainerTemplate", "an aura container needs its template")
    container(w)
  end
  return w
end
UIParent = widget("Frame", "UIParent")
UIParent.w, UIParent.h = 2000, 1200

-- What the game does as the buff comes and goes: slots show or hide their
-- button, a container with a group takes its element's size or 1 by 1.
local function matches(opts)
  local ids = opts.candidateFilters and opts.candidateFilters.includeSpellIDs
  return ON ~= nil and (ids == nil or ids[ON] == true)
end
function game()
  for _, w in ipairs(ALL) do
    if w.kind == "AuraContainer" then
      for _, sl in pairs(w.slots) do sl.button.shown = matches(sl.opts) end
      local width, height = 1, 1
      for _, g in pairs(w.groups) do
        local b = g.buttons[1]
        b.shown = matches(g.opts)
        if b.shown then
          local lay = g.opts.layout or {}
          width, height = math.max(lay.elementWidth or b.w or 0, 1), math.max(lay.elementHeight or b.h or 0, 1)
        end
      end
      if w.grouped then w.w, w.h = width, height end
    end
  end
end
-- Where a frame is, from its anchors: left, right, top, bottom.
local function pt(r, name)
  local x = name:find("LEFT") and r[1] or name:find("RIGHT") and r[2] or (r[1] + r[2]) / 2
  local y = name:find("TOP") and r[3] or name:find("BOTTOM") and r[4] or (r[3] + r[4]) / 2
  return x, y
end
function rect(w)
  if w == UIParent then return { 0, w.w, w.h, 0 } end
  local p = w.points
  assert(#p > 0, "a frame with no anchor: " .. tostring(w.name or w.kind))
  if #p >= 2 then
    local l, t, r, b
    for _, a in ipairs(p) do
      local x, y = pt(rect(a[2]), a[3])
      x, y = x + a[4], y + a[5]
      if a[1]:find("LEFT") then l = x end
      if a[1]:find("RIGHT") then r = x end
      if a[1]:find("TOP") then t = y end
      if a[1]:find("BOTTOM") then b = y end
    end
    return { l, r, t, b }
  end
  local a = p[1]
  local x, y = pt(rect(a[2]), a[3])
  x, y = x + a[4], y + a[5]
  local wd, ht = w.w or 0, w.h or 0
  local l = a[1]:find("LEFT") and x or a[1]:find("RIGHT") and x - wd or x - wd / 2
  local t = a[1]:find("TOP") and y or a[1]:find("BOTTOM") and y + ht or y + ht / 2
  return { l, l + wd, t, t - ht }
end
-- How much of a frame is seen: its own place cut by every clipping
-- ancestor, and nothing if it or an ancestor is hidden.
function seen(w)
  local r = rect(w)
  local l, rr, t, b = r[1], r[2], r[3], r[4]
  local q = w
  while q do
    if q.shown == false then return 0, 0 end
    if q.clips then
      local c = rect(q)
      l, rr, t, b = math.max(l, c[1]), math.min(rr, c[2]), math.min(t, c[3]), math.max(b, c[4])
    end
    q = q.parent
  end
  return math.max(rr - l, 0), math.max(t - b, 0)
end
-- Which frame takes the mouse at a point: the highest of those that take
-- it at all (a casting button, or a frame with the mouse enabled) that is
-- shown, has room, and lies under the point. Aura buttons never do.
function hit(x, y)
  local best
  for _, w in ipairs(ALL) do
    if (w.secure or w.mouse) and w.kind ~= "AuraButton" and #w.points > 0 then
      local up, q = true, w
      while q do if q.shown == false then up = false end q = q.parent end
      local r = rect(w)
      if up and r[2] > r[1] and r[3] > r[4] and x >= r[1] and x < r[2] and y <= r[3] and y > r[4] then
        if not best or w.level > best.level then best = w end
      end
    end
  end
  return best
end
-- The same, in a word: the given casting button, a guard, nothing, other.
function taker(x, y, castButton)
  local w = hit(x, y)
  if w == nil then return "nothing" end
  if w == castButton then return "cast" end
  if w.mouse and not w.secure then return "guard" end
  return "other"
end
function find(kind, pred)
  for _, w in ipairs(ALL) do if w.kind == kind and pred(w) then return w end end
end

-- (what the pill's own file gives the block)
H = 25
CIRCLE = "circle"
T = { accent = { 1, 1, 1 }, text = { 1, 1, 1 }, textDim = { 0.6, 0.6, 0.6 } }
QB = {}
-- (0.1.851: the block asks which of your buffs are this one through
-- QB.Worn, which in the game walks your buffs; here, by the names the
-- stand-in knows. The walk itself is tried in aspect_on.py.)
function QB.Worn(u, bf, out)
  local n = 0
  for _, name in ipairs(namesOf(bf)) do
    local a = C_UnitAuras.GetAuraDataBySpellName(u, name, "HELPFUL")
    if a then
      n = n + 1
      if out and a.spellId then out[a.spellId] = true end
    end
  end
  return n
end
SKIP, MAP = {}, false
function skipped(n) return SKIP[n] or false end
function optedIn() return false end
function mapUp() return MAP end
function shortName(x) return x end
function UnitName() return "Tester" end
function ns:SetFont() end
function M:CreateMaskTexture() return CreateFrame("MaskTexture", nil, self) end
function M:CreateLine() return CreateFrame("Line", nil, self) end
function M:AddMaskTexture() end
function M:SetBlendMode() end
function M:SetVertexColor(r, g, b, a) self.va = a self.vn = (self.vn or 0) + 1 end
function M:SetWordWrap() end
function M:SetTextColor() end
function M:SetThickness() end
function M:SetStartPoint() end
function M:SetEndPoint() end
function M:SetAlpha(a) self.alpha = a end
function M:GetWidth() return self.w end
function M:GetStringWidth() return #(self.text or "") * 6 end
function M:ClearAllPoints() self.points = {} end
function M:GetPoint(i) local p = self.points[i] if p then return p[1], p[2], p[3], p[4], p[5] end end
btn = CreateFrame("Button", "MinimalUIQuickBuff", UIParent)
btn.w, btn.h = 200, 25
function QB.Place() btn:ClearAllPoints() btn:SetPoint("BOTTOM", UIParent, "BOTTOM", 0, 110) end
'''

lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute(HEAD)
lua.execute(CHUNK)
G = lua.globals()
fails = []
n = [0]

def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' (' + str(extra) + ')') if extra and not ok else ''))

def log():
    t = G.MinimalUIDB['selffight']
    return [t[i] for i in range(1, len(t) + 1)] if t else []

def R(name):
    r = lua.eval('rect(%s)' % name)
    return [r[i] for i in range(1, 5)]

# 1. Made ahead of the first fight, hidden; the game refused nothing.
for f in list(G.TIMERS.values()):
    f()
check('made ahead of the first fight', G.MeniscusSelfBuff is not None)
check('hidden until a fight', G.MeniscusSelfBuff.shown is False)
check('the game refused nothing', not any('REFUSED' in s for s in log()) and any('built for' in s for s in log()), log())
check('the container is always shown (it follows buffs only then)',
      lua.eval('MeniscusSelfBuffGate.shown == true and MeniscusSelfBuffGate.parent == UIParent') is True)

# 2. A fight begins, the enchant's pill not set up.
check('armed', G.QB.SelfArm(False) is True)
lua.execute('face = find("FontString", function(w) return w.text == "Lightning Shield" end).parent cast = MeniscusSelfBuffCast')
W, H = G.face.w, 25
def state(on):
    lua.execute('ON = %s game()' % (on if on else 'nil'))
    return lua.eval('seen(face)')
fw, fh = state(324)
check('buff ON: the face is clipped away', fw == 0 or fh == 0, (fw, fh))
cl, fr = R('face.parent'), R('face')
check('buff ON: the clip begins well past the face', cl[0] - fr[1] >= 4, (cl, fr))
fw, fh = state(None)
check('buff MISSING: the whole face is seen', fw == W and fh == H, (fw, fh))
cl, fr = R('face.parent'), R('face')
check('buff MISSING: the clip reaches past every edge', cl[0] < fr[0] and cl[1] > fr[1] and cl[2] > fr[2] and cl[3] < fr[3], (cl, fr))
fw, fh = state(999)
check('another buff on you: still seen', fw == W and fh == H, (fw, fh))
check('the casting button lies exactly under the face', R('cast') == R('face'), (R('cast'), R('face')))
a = G.cast.attr
check('it casts the buff on you', a['type'] == 'spell' and a['spell'] == 'Lightning Shield' and a['unit'] == 'player')
fr = R('face')
check('alone: the face is centred where the pill sits', abs((fr[0] + fr[1]) / 2 - 1000) < 0.01 and fr[3] == 110, fr)

# Who takes a click on the pill's spot (0.1.797, reported: an unseen pill
# that still cast). Missing: the casting button, all over but one pixel row
# at the top. On, in a fight too: a guard of ours, over all of it.
def taker(x, y):
    return lua.eval('taker(%r, %r, cast)' % (x, y))
fr = R('face')
SPOTS = [((fr[0] + fr[1]) / 2, fr[3] + 12), (fr[0] + 0.5, fr[3] + 12), (fr[1] - 0.5, fr[3] + 12),
         ((fr[0] + fr[1]) / 2, fr[3] + 0.5), ((fr[0] + fr[1]) / 2, fr[2] - 1.5)]
state(None)
check('buff MISSING: a click anywhere on the pill casts', [taker(*s) for s in SPOTS] == ['cast'] * 5, [taker(*s) for s in SPOTS])
check('buff MISSING: the guard is no more than a line', taker((fr[0] + fr[1]) / 2, fr[2] - 0.5) in ('guard', 'cast'))
state(999)
check('another buff on you: still casts', [taker(*s) for s in SPOTS] == ['cast'] * 5)
state(324)
check('buff ON: no click on the spot reaches the casting button', [taker(*s) for s in SPOTS] == ['guard'] * 5, [taker(*s) for s in SPOTS])
check('buff ON: the top row too', taker((fr[0] + fr[1]) / 2, fr[2] - 0.5) == 'guard')
lua.execute('blockF = find("Frame", function(w) return w.mouse and w.noLayoutScripts end)')
check('buff ON: the guard covers the casting button exactly', R('blockF') == R('cast'), (R('blockF'), R('cast')))
check('buff ON: nothing is taken beside the pill', taker(fr[0] - 2, fr[3] + 12) == 'nothing' and taker(fr[1] + 2, fr[3] + 12) == 'nothing'
      and taker((fr[0] + fr[1]) / 2, fr[2] + 2) == 'nothing' and taker((fr[0] + fr[1]) / 2, fr[3] - 2) == 'nothing')
lua.execute('combat = true')
state(None)
check('it goes in a fight: a click casts again', [taker(*s) for s in SPOTS] == ['cast'] * 5)
state(324)
check('it comes back in a fight: dead again', [taker(*s) for s in SPOTS] == ['guard'] * 5)
lua.execute('combat = false')
check('the game refused nothing for the guard', not any('REFUSED' in s or 'no guard' in s for s in log()), log())

# The halo reaches 22 past the face: all of it inside the clip when the
# buff is missing, none of it when it is on. And the light's clock runs.
state(None)
cl, fr = R('face.parent'), R('face')
check('buff MISSING: the halo is inside the clip on every side',
      cl[0] <= fr[0] - 22 and cl[1] >= fr[1] + 22 and cl[2] >= fr[2] + 22 and cl[3] <= fr[3] - 22, (cl, fr))
state(324)
cl, fr = R('face.parent'), R('face')
check('buff ON: the clip begins past the halo too', cl[0] >= fr[1] + 22, (cl, fr))
lua.execute('for i = 1, 200 do MeniscusSelfBuffLight.script(nil, 0.02) end')
check('the light runs without a refusal', not any('light stopped' in x for x in log()), log())
check('the light moves (a halo layer has been faded)', lua.eval('(function() for _, w in ipairs(ALL) do if w.va and w.va > 0 and w.va < 1 then return true end end return false end)()') is True)

# 3. The world map: unseen while it is open.
lua.execute('MAP = true QB.SelfMapLook()')
check('map open: unseen', G.MeniscusSelfBuff.alpha == 0)
state(None)
check('map open, buff missing: a click on the spot casts nothing', [taker(*s) for s in SPOTS] == ['guard'] * 5, [taker(*s) for s in SPOTS])
lua.execute('combat = true MAP = false QB.SelfMapLook()')
check('map closed in a fight: a click casts again', [taker(*s) for s in SPOTS] == ['cast'] * 5 and G.MeniscusSelfBuff.alpha == 1)
lua.execute('MAP = true QB.SelfMapLook()')
check('map opened in a fight: dead, and nothing blocked', [taker(*s) for s in SPOTS] == ['guard'] * 5)
lua.execute('combat = false')
lua.execute('MAP = false QB.SelfMapLook()')
check('map closed: seen again', G.MeniscusSelfBuff.alpha == 1)

# 4. The fight ends; the next one has the enchant's pill too.
G.QB.SelfDisarm()
check('after the fight: hidden', G.MeniscusSelfBuff.shown is False and lua.eval('seen(face)') == (0, 0))
G.QB.Place()
check('armed beside the pill', G.QB.SelfArm(True) is True)
fr, br = R('face'), R('btn')
check('with the enchant pill: this one keeps the pill place', abs((fr[0] + fr[1]) / 2 - 1000) < 0.01, (fr, br))
# (0.1.852, seen: the second pill stood to the right, off the panel and into the orb. One over another now.)
check('with the enchant pill: that one stands a row over it, on the same middle', abs((br[0] + br[1]) / 2 - 1000) < 0.01 and abs(br[3] - fr[2] - 9) < 0.01, (fr, br))
check('one over the other: this one still on the usual line, nothing of the two overlapping', fr[3] == 110 and br[3] >= fr[2], (fr, br))
check('one buff, and no enchant known: one row is counted', G.QB.FightRows() == 1, G.QB.FightRows())
lua.execute('KNOWN["Rockbiter Weapon"] = { spellID = 8017, iconID = 1 }')
# (0.1.1053: the enchant stands in the buff's place; a row of its own only the old way)
check('one buff and an enchant known: still one row, the enchant in the buff\'s place', G.QB.FightRows() == 1, G.QB.FightRows())
lua.execute('MinimalUIDB.oneplaceOld = true')
check('the old way asked for: two rows are counted for the party to clear', G.QB.FightRows() == 2, G.QB.FightRows())
lua.execute('MinimalUIDB.oneplaceOld = nil')
lua.execute('SKIP["Weapon imbue"] = true')
check('the enchant switched off by the player: one row again', G.QB.FightRows() == 1, G.QB.FightRows())
lua.execute('SKIP["Weapon imbue"] = nil KNOWN["Rockbiter Weapon"] = nil')
check('a row is a pill\'s height and nine', G.QB.ROW_STEP == (fr[2] - fr[3]) + 9 and abs(br[3] - fr[3] - G.QB.ROW_STEP) < 0.01, G.QB.ROW_STEP)
fw, fh = state(None)
check('side by side: the whole face is seen when missing', fw == W and fh == H, (fw, fh))
fw, fh = state(324)
check('side by side: clipped away when on', fw == 0 or fh == 0, (fw, fh))
G.QB.SelfDisarm()

# 5. In a fight nothing is set up or moved.
lua.execute('combat = true')
check('asked in a fight: nothing done', G.QB.SelfArm(False) is False and G.MeniscusSelfBuff.shown is False)
lua.execute('combat = false')

# 6. The buff carries a number of its own: learned out of a fight only.
G.QB.SelfArm(False)
lua.execute('ON = 325 combat = true EVENTS.UNIT_AURA.script() game()')
check('a new number, in a fight: not learned', lua.eval('seen(face)') == (W, H))
lua.execute("""combat = false
C_UnitAuras.GetAuraDataBySpellName = function(_, name) if name == "Lightning Shield" then return { spellId = 325 } end end
EVENTS.UNIT_AURA.script() game()""")
fw, fh = lua.eval('seen(face)')
check('a new number, out of a fight: learned, the face goes', fw == 0 or fh == 0, (fw, fh))
lua.execute('ON = 324 game()')
fw, fh = lua.eval('seen(face)')
check('the number of the spell itself still counts', fw == 0 or fh == 0, (fw, fh))
check('nothing refused', not any('REFUSED' in s for s in log()), log())
G.QB.SelfDisarm()

# A second self buff: its own pill, to the right of the first, each
# following its own buff.
lua.execute("""KNOWN["Totemic Test"] = { spellID = 777, iconID = 1 }
CLASS_BUFFS.SHAMAN[3] = { name = "Totemic Test", self = true }
C_UnitAuras.GetAuraDataBySpellName = function() end
QB.Place()""")
check('two buffs: armed', G.QB.SelfArm(True) is True)
lua.execute('face2 = find("FontString", function(w) return w.text == "Totemic Test" end).parent')
f1, f2, br = R('face'), R('face2'), R('btn')
check('two buffs: the first keeps the pill place', abs((f1[0] + f1[1]) / 2 - 1000) < 0.01, f1)
check('two buffs: the second stands a row over the first, on the same middle', abs((f2[0] + f2[1]) / 2 - 1000) < 0.01 and abs(f2[3] - f1[3] - G.QB.ROW_STEP) < 0.01, (f1, f2))
check('two buffs: the enchant pill stands a row over the second, on the same middle', abs((br[0] + br[1]) / 2 - 1000) < 0.01 and abs(br[3] - f2[3] - G.QB.ROW_STEP) < 0.01, (f2, br))
lua.execute('KNOWN["Rockbiter Weapon"] = { spellID = 8017, iconID = 1 }')
check('two buffs and an enchant known: two rows counted, the enchant in the first one\'s place', G.QB.FightRows() == 2, G.QB.FightRows())
lua.execute('MinimalUIDB.oneplaceOld = true')
check('two buffs and an enchant known, the old way: three rows', G.QB.FightRows() == 3, G.QB.FightRows())
lua.execute('MinimalUIDB.oneplaceOld = nil')
lua.execute('KNOWN["Rockbiter Weapon"] = nil')
UFS = io.open(os.path.join(ADDON, 'UnitFrames.lua'), encoding='utf-8').read()
room = L.LuaRuntime(unpack_returned_tuples=True)
room.execute('ROWS, STEP = 0, 34 ns = { modules = { QuickBuff = { FightRows = function() if ROWS == "x" then error("no") end return ROWS end } } } UF = {}')
room.execute('ns.modules.QuickBuff.ROW_STEP = STEP')
room.execute(UFS[UFS.index('function UF.PillRoom()'):UFS.index('function UF:LayoutParty')].rsplit('\n--', 1)[0] if 'function UF.PillRoom()' in UFS else 'function UF.PillRoom() return 0 end')
def roomFor(rows):
    room.execute('ROWS = %s' % rows)
    return room.eval('UF.PillRoom()')
check('the party: no room more for no pill or one', roomFor(0) == 0 and roomFor(1) == 0)
check('the party: a row higher for each further pill', roomFor(2) == G.QB.ROW_STEP and roomFor(3) == 2 * G.QB.ROW_STEP, (roomFor(2), roomFor(3)))
check('the party: a count that can\'t be had costs nothing', roomFor('"x"') == 0 and roomFor('nil') == 0)
room.execute('ns.modules.QuickBuff = nil')
check('the party: no Quick Buff at all: nothing', room.eval('UF.PillRoom()') == 0)
check('the party is laid out with that room', '(B.stanceLift or 0) + UF.PillRoom())' in UFS)
check('two buffs: none reaches past the widest pill to either side (nothing off the panel)', min(f1[0], f2[0], br[0]) >= 900 - 0.01 and max(f1[1], f2[1], br[1]) <= 1100 + 0.01, (f1, f2, br))
lua.execute('ON = 324 game()')
check('first on, second missing: only the second is seen',
      0 in lua.eval('seen(face)') and lua.eval('seen(face2)') == (G.face2.w, 25))
lua.execute('ON = 777 game()')
check('second on, first missing: only the first is seen',
      lua.eval('seen(face)') == (W, H) and 0 in lua.eval('seen(face2)'))
def taker2(face, castName):
    r = R(face)
    return lua.eval('taker(%r, %r, %s)' % ((r[0] + r[1]) / 2, r[3] + 12, castName))
check('second on, first missing: the first casts, the second is dead',
      taker2('face', 'MeniscusSelfBuffCast') == 'cast' and taker2('face2', 'MeniscusSelfBuffCast2') == 'guard',
      (taker2('face', 'MeniscusSelfBuffCast'), taker2('face2', 'MeniscusSelfBuffCast2')))
lua.execute('ON = 324 game()')
check('first on, second missing: the other way round',
      taker2('face', 'MeniscusSelfBuffCast') == 'guard' and taker2('face2', 'MeniscusSelfBuffCast2') == 'cast')
lua.execute('ON = 777 game()')
check('each has its own casting button', G.MeniscusSelfBuffCast2.attr['spell'] == 'Totemic Test' and R('MeniscusSelfBuffCast2') == R('face2'))
check('nothing refused for the second', not any('REFUSED' in x for x in log()), log())
G.QB.SelfDisarm()
check('after the fight: both hidden', G.MeniscusSelfBuff.shown is False and G.MeniscusSelfBuff2.shown is False)
lua.execute('CLASS_BUFFS.SHAMAN[3] = nil')

# 7. A buff you said not to offer: no pill.
lua.execute('SKIP["Water Shield"] = true')
check('skipped: not armed, hidden', G.QB.SelfArm(False) is False and G.MeniscusSelfBuff.shown is False)

# 8. (0.1.851, a tester's hunter: "Aspect of the Hawk is popping up a
# quickbuff while it's already active".) The number a buff carries was
# looked for only when your buffs changed, out of a fight, after the pill
# was made, and forgotten at every reload. An aspect never ends, so nothing
# changes to look at. Now: kept in the saved file, and looked for as the
# pill is made and as a fight begins.
check('8a the number learned in part 6 is in the saved file',
      lua.eval('type(MinimalUIDB.selfIDs) == "table" and MinimalUIDB.selfIDs["Water Shield"][325] == true') is True)

def session(before='', made='', armed=''):
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(HEAD)
    rt.execute('ON = nil ' + before)
    rt.execute(CHUNK)
    rt.execute(made)
    for f in list(rt.globals().TIMERS.values()):
        f()
    rt.execute(armed)
    ok = rt.globals().QB.SelfArm(False)
    rt.execute('face = find("FontString", function(w) return w.text == "Lightning Shield" end).parent')
    return rt, ok

def hidden(rt, on):
    rt.execute('ON = %s game()' % on)
    fw, fh = rt.eval('seen(face)')
    return fw == 0 or fh == 0

WEARS = 'C_UnitAuras.GetAuraDataBySpellName = function(_, name) if name == "Lightning Shield" then return { spellId = %d } end end '
NOTHING = 'C_UnitAuras.GetAuraDataBySpellName = function() end '
rt, ok = session(before='MinimalUIDB.selfIDs = { ["Water Shield"] = { [888] = true, [5] = "x", junk = true } }')
check('8b a new session: armed', ok is True)
check('8c a number kept from an earlier session counts at the first fight, with nothing seen since', hidden(rt, 888))
check('8d what is not a kept number is not taken for one', not hidden(rt, 5))
check('8e the spell\'s own number still counts', hidden(rt, 324))
check('8f another buff: the face is seen', not hidden(rt, 999))
rt, ok = session(made=WEARS % 4444)
check('8g on you as the pill is made (logged in wearing it): its number is known, no change needed', ok is True and hidden(rt, 4444))
check('8h and written to the saved file', rt.eval('MinimalUIDB.selfIDs["Water Shield"][4444] == true') is True)
rt, ok = session(made=WEARS % 4444, armed=NOTHING)
check('8h2 seen as the pill was made, gone from sight as the fight begins: still known', ok is True and hidden(rt, 4444))
rt, ok = session(made=NOTHING, armed=WEARS % 5555)
check('8i put on after the pill was made, with no word from the game: known as the fight begins', ok is True and hidden(rt, 5555))
rt, ok = session(made=NOTHING, armed='combat = true ' + (WEARS % 6666) + 'EVENTS.UNIT_AURA.script() combat = false ' + NOTHING)
check('8j nothing is learned in a fight (what is read there is not to be trusted)', not hidden(rt, 6666))
check('8k and nothing written', rt.eval('MinimalUIDB.selfIDs == nil or MinimalUIDB.selfIDs["Water Shield"] == nil or MinimalUIDB.selfIDs["Water Shield"][6666] == nil') is True)
rt, ok = session(before='QB_WORN_BROKEN = true', made=WEARS % 4444)
rt.execute('QB.Worn = function() error("refused") end')
check('8l the walk refused: still armed, no error', rt.globals().QB.SelfArm(False) is True)
rt, ok = session(made=WEARS % 4444)
logged = [s for s in [rt.globals().MinimalUIDB['selffight'][i] for i in range(1, len(rt.globals().MinimalUIDB['selffight']) + 1)] if 'learned' in s]
check('8m each number is written down once', logged == ['learned: Water Shield carries the number 4444'], logged)

# 9. (0.1.1053) The weapon enchant in the self buff's place. Its casting
# button is hung on the container as the guard is, over the buff's; its face
# is under a clip the game opens with the buff on; whether the ENCHANT is
# missing is read by us, in a fight too. The fight's start is run by the
# file's own lines (the part of the event handler, and QB.FightLook).
I1 = SRC.index('                local okC, c = pcall(fightCast)')
I2 = SRC.index('                    pcall(QB.FightLook)\n                end\n', SRC.index('                fightCarried = okS and QB.SelfCarried() == true'))
HANDLER = SRC[I1:I2] + '                    pcall(QB.FightLook)\n                end\n'
I3 = SRC.index('        if e == "PLAYER_REGEN_ENABLED" and fightCarried then')
OVER = SRC[I3:SRC.index('        end\n', I3)] + '        end\n'
LOOK = SRC[SRC.index('function QB.FightLook()'):SRC.index('-- (force: a cast to set the pill up for as a fight begins, see above)')]
RIG = r"""
fightArmed, fightCarried = false, false
IMBUED = true                       -- true: the enchant is on; false: missing; "x": can't be told
function imbued() if IMBUED == "x" then error("no") end return IMBUED end
FIGHTCAST = { spell = "Rockbiter Weapon", unit = "player", icon = 136086 }
function fightCast() return FIGHTCAST end
shown = {}
function wipe(t) for k in pairs(t) do t[k] = nil end end
function QB.Refresh(self, c)
  btn:SetAttribute("type", "spell") btn:SetAttribute("spell", c.spell)
  QB.Place() btn:Show()
end
LAID = 0
ns.modules = { UnitFrames = { LayoutParty = function() LAID = LAID + 1 end } }
""" + LOOK + """
function begins()
  if not InCombatLockdown() then
""" + HANDLER + """
  end
  combat = true
end
function ends()
  combat = false
  local e = "PLAYER_REGEN_ENABLED"
  QB.SelfDisarm()
""" + OVER + """
  if fightArmed then fightArmed = false btn:SetAttribute("type", nil) btn:Hide() end
end
function look() QB.FightLook() if QB.SelfMapLook then QB.SelfMapLook() end end
"""
def rig(before='', known=True, timers=True):
    r = L.LuaRuntime(unpack_returned_tuples=True)
    r.execute(HEAD)
    r.execute(('KNOWN["Rockbiter Weapon"] = { spellID = 8017, iconID = 136086 } ' if known else '') + before)
    r.execute(CHUNK)
    r.execute(RIG)
    if timers:
        for f in list(r.globals().TIMERS.values()):
            f()
    r.execute('TIMERS = {} ON = nil game() btn:Hide()')
    return r
def rlog(r):
    t = r.globals().MinimalUIDB['selffight']
    return [t[i] for i in range(1, len(t) + 1)] if t else []
def who(r, x, y):
    return r.eval('(function() local w = hit(%s, %s) return w and (w.name or (w.mouse and not w.secure and "guard") or w.kind) or "nothing" end)()' % (x, y))
def RR(r, name):
    q = r.eval('rect(%s)' % name)
    return [q[i] for i in range(1, 5)]
def faces(r, sfx=''):
    r.execute("""fB = find("FontString", function(w) return w.text == "Lightning Shield" end).parent
fE = find("FontString", function(w) return w.text == "Rockbiter Weapon" and w.parent ~= btn end)
fE = fE and fE.parent""")
# what of a face is seen: its room under its clips, and nothing with a wrap or holder at no strength
def sees(r, f):
    w, h = r.eval('seen(%s)' % f)
    faint = r.eval('(function() local q = %s while q do if q.alpha == 0 then return true end q = q.parent end return false end)()' % f)
    return (0, 0) if faint else (w, h)
def setb(r, on, imb=None):
    if imb is not None:
        r.execute('IMBUED = %s' % imb)
    r.execute('ON = %s game() look()' % (on if on else 'nil'))
def count(r, what):
    return r.eval('MinimalUIDB.oneplace and MinimalUIDB.oneplace[%r] or 0' % what)

rt = rig()
lg = rlog(rt)
check('9a made ahead of the first fight with the pill, the game refusing nothing',
      rt.eval('MeniscusSelfBuffCastB ~= nil') is True and "the weapon enchant's part built" in lg and not any('REFUSED' in x for x in lg), lg)
check('9b its button is put away until a fight has the enchant', rt.eval('MeniscusSelfBuffCastB.shown') is False)
check('9c there is a command, and the help speaks of it', rt.eval('type(ns.commands.oneplace)') == 'function'
      and '"/men oneplace [old | new]' in io.open(os.path.join(ADDON, 'Panel.lua'), encoding='utf-8').read())
check('9d the trial is gone: no command, no rig, no help line', rt.eval('ns.commands.onetest') is None and rt.eval('QB.OneTest') is None
      and 'onetest [off]' not in io.open(os.path.join(ADDON, 'Panel.lua'), encoding='utf-8').read() and 'MeniscusOneTest' not in SRC)
check('9e one row is counted', rt.eval('QB.FightRows()') == 1 and rt.eval('QB.OnePlace()') is True)
rt.execute('begins()')
faces(rt)
check('9f a fight begins: the enchant is taken by the buff\'s pill, the usual pill stands down',
      rt.eval('fightCarried == true and fightArmed == false') is True and rt.eval('btn.shown') is False,
      (rt.eval('fightCarried'), rt.eval('fightArmed'), rt.eval('btn.shown')))
check('9f1 its key still casts the enchant on you (the pill itself not shown)', rt.eval('btn.attr.type') == 'spell' and rt.eval('btn.attr.spell') == 'Rockbiter Weapon'
      and rt.eval('btn.attr.unit') == 'player')
check('9f2 and is left where it stands, not raised a row', RR(rt, 'btn')[3] == 110, RR(rt, 'btn'))
a = rt.eval('MeniscusSelfBuffCastB.attr')
check('9g its button casts the enchant on you, and is there', a['type'] == 'spell' and a['spell'] == 'Rockbiter Weapon' and a['unit'] == 'player'
      and rt.eval('MeniscusSelfBuffCastB.shown') is True)
check('9h it lies over the buff\'s button and its guard', rt.eval('MeniscusSelfBuffCastB.level > MeniscusSelfBuffCast.level') is True)
check('9i the enchant\'s face says the enchant, with its picture', rt.eval('fE ~= nil') is True
      and rt.eval('find("Texture", function(w) return w.texture == 136086 and w.parent == fE end) ~= nil') is True)
spot = RR(rt, 'MeniscusSelfBuffCast')
W9, H9 = spot[1] - spot[0], spot[2] - spot[3]
mx, my = (spot[0] + spot[1]) / 2, (spot[2] + spot[3]) / 2
check('9j the pill stands where the usual pill does', abs(mx - 1000) < 0.01 and spot[3] == 110, spot)
check('9k both faces lie on the one spot', RR(rt, 'fB') == spot and RR(rt, 'fE') == spot, (RR(rt, 'fB'), RR(rt, 'fE'), spot))
corners = [(spot[0] + 0.5, spot[3] + 0.5), (spot[1] - 0.5, spot[3] + 0.5), (spot[0] + 0.5, spot[2] - 1.5), (spot[1] - 0.5, spot[2] - 1.5), (mx, my)]
def all_who(r):
    return sorted(set(who(r, x, y) for x, y in corners))
# buff missing, enchant on
setb(rt, None, 'true')
check('9l buff missing, enchant on: the buff\'s face alone', sees(rt, 'fB') == (W9, H9) and 0 in sees(rt, 'fE'), (sees(rt, 'fB'), sees(rt, 'fE')))
check('9m and the buff\'s button takes the click all over the spot', all_who(rt) == ['MeniscusSelfBuffCast'], all_who(rt))
e = RR(rt, 'MeniscusSelfBuffCastB')
check('9n the enchant\'s button is one unit high there, never less than nothing', e[2] - e[3] == 1 and e[1] - e[0] == W9, e)
# buff missing, enchant missing: the buff first
setb(rt, None, 'false')
check('9o both missing: the buff\'s face alone, its button takes the click', sees(rt, 'fB') == (W9, H9) and 0 in sees(rt, 'fE')
      and all_who(rt) == ['MeniscusSelfBuffCast'], (sees(rt, 'fB'), sees(rt, 'fE'), all_who(rt)))
ce = RR(rt, 'fE.parent')
check('9p both missing: the enchant\'s clip is a sliver left of everything, no size under nothing', ce[1] - ce[0] == 1 and ce[1] <= spot[0] - 22 and ce[2] > ce[3], ce)
# buff on, enchant missing
setb(rt, 324, 'false')
check('9q buff on, enchant missing: the enchant\'s face alone, whole', sees(rt, 'fE') == (W9, H9) and 0 in sees(rt, 'fB'), (sees(rt, 'fE'), sees(rt, 'fB')))
ce = RR(rt, 'fE.parent')
check('9r its clip reaches the halo\'s 22 past every edge', ce[0] <= spot[0] - 22 and ce[1] >= spot[1] + 22 and ce[2] >= spot[2] + 22 and ce[3] <= spot[3] - 22, (ce, spot))
check('9s and the enchant\'s button takes the click all over the spot', all_who(rt) == ['MeniscusSelfBuffCastB']
      and who(rt, mx, spot[2] - 0.5) == 'MeniscusSelfBuffCastB', all_who(rt))
check('9t exactly the spot', RR(rt, 'MeniscusSelfBuffCastB') == spot, RR(rt, 'MeniscusSelfBuffCastB'))
# buff on, enchant on
setb(rt, 324, 'true')
check('9u both on: nothing is seen', 0 in sees(rt, 'fE') and 0 in sees(rt, 'fB'), (sees(rt, 'fE'), sees(rt, 'fB')))
check('9v both on: the spot is dead to the mouse (a guard, no casting button)', all_who(rt) == ['guard'], all_who(rt))
# all of it once more in the fight's own order, nothing guarded touched (the stand-in raises)
check('9w the fight is on', rt.eval('combat') is True)
setb(rt, None, 'false')
st1 = (sees(rt, 'fB') == (W9, H9), all_who(rt))
setb(rt, 324)
st2 = (sees(rt, 'fE') == (W9, H9), all_who(rt))
setb(rt, 324, 'true')
st3 = (0 in sees(rt, 'fE'), all_who(rt))
setb(rt, None)
st4 = (sees(rt, 'fB') == (W9, H9), all_who(rt))
check('9x in a fight: buff cast, then the enchant, then the buff lost again', st1 == (True, ['MeniscusSelfBuffCast']) and st2 == (True, ['MeniscusSelfBuffCastB'])
      and st3 == (True, ['guard']) and st4 == (True, ['MeniscusSelfBuffCast']), (st1, st2, st3, st4))
# whether the enchant is on can't be told: as if it were on
setb(rt, 324, '"x"')
check('9y the enchant can\'t be told: not offered, the spot dead', 0 in sees(rt, 'fE') and all_who(rt) == ['guard'], (sees(rt, 'fE'), all_who(rt)))
# the world map
setb(rt, 324, 'false')
rt.execute('MAP = true look()')
check('9z the map open: nothing seen, the spot dead', 0 in sees(rt, 'fE') and 0 in sees(rt, 'fB') and all_who(rt) == ['guard'], (sees(rt, 'fE'), all_who(rt)))
rt.execute('MAP = false look()')
check('9A the map closed: the enchant again', sees(rt, 'fE') == (W9, H9) and all_who(rt) == ['MeniscusSelfBuffCastB'], (sees(rt, 'fE'), all_who(rt)))
# the light: the enchant's face is lit only while it can be seen
def lit(r, f):
    return r.eval('(function() local n = 0 for _, w in ipairs(ALL) do if w.parent == %s and w.vn then n = n + w.vn end end return n end)()' % f)
def run_light(r):
    r.execute('for i = 1, 5 do MeniscusSelfBuffLight.script(MeniscusSelfBuffLight, 0.02) end')
e0, b0 = lit(rt, 'fE'), lit(rt, 'fB')
run_light(rt)
e1, b1 = lit(rt, 'fE'), lit(rt, 'fB')
setb(rt, 324, 'true')
run_light(rt)
e2 = lit(rt, 'fE')
check('9B the light plays on the enchant\'s face while it is offered, and rests while it is not', e1 > e0 and e2 == e1 and b1 > b0, (e0, e1, e2, b0, b1))
# clicks are counted, once each
rt.execute('click(MeniscusSelfBuffCastB) click(MeniscusSelfBuffCast) click(MeniscusSelfBuffCast)')
check('9C who took a click is on record, a click counted once', count(rt, "in a fight: the enchant's button took a click") == 1
      and count(rt, "in a fight: the buff's button took a click") == 2 and count(rt, "a fight began: the enchant in the buff's place") == 1,
      [(k, v) for k, v in rt.eval('MinimalUIDB.oneplace').items()])
# the fight ends; the next has no enchant to offer (no weapon, or it can't be told)
rt.execute('ends()')
check('9D after the fight: nothing there', rt.eval('MeniscusSelfBuff.shown') is False and all_who(rt) == ['nothing'], all_who(rt))
check('9D2 and the key casts nothing until the usual looking says what', rt.eval('btn.attr.type') is None and rt.eval('fightCarried') is False)
rt.execute('FIGHTCAST = nil begins()')
setb(rt, 324, 'false')
check('9E a fight with no enchant to offer: its button put away, the spot dead with the buff on, nothing seen',
      rt.eval('MeniscusSelfBuffCastB.shown') is False and rt.eval('MeniscusSelfBuffCastB.attr.type') is None
      and rt.eval('fightCarried') is False and all_who(rt) == ['guard'] and 0 in sees(rt, 'fE') and rt.eval('btn.attr.type') is None, (all_who(rt), sees(rt, 'fE')))
setb(rt, None)
check('9F and the buff is offered as ever', sees(rt, 'fB') == (W9, H9) and all_who(rt) == ['MeniscusSelfBuffCast'])
rt.execute('ends() FIGHTCAST = { spell = "Rockbiter Weapon", unit = "player", icon = 136086 }')
# the old way, asked for
rt.execute('ns.commands.oneplace("old")')
check('9G the old way asked for: kept, said, the party laid out again', rt.eval('MinimalUIDB.oneplaceOld') is True and 'its own pill' in rt.eval('PRINTED[#PRINTED]')
      and rt.eval('LAID') == 1 and rt.eval('QB.FightRows()') == 2)
rt.execute('begins()')
br, fr = RR(rt, 'btn'), RR(rt, 'MeniscusSelfBuffCast')
check('9H the old way: the usual pill has the enchant, a row over the buff\'s', rt.eval('fightArmed == true and fightCarried == false') is True
      and rt.eval('btn.shown') is True and rt.eval('btn.attr.spell') == 'Rockbiter Weapon' and abs(br[3] - fr[3] - rt.eval('QB.ROW_STEP')) < 0.01, (br, fr))
setb(rt, 324, 'false')
check('9I the old way: the buff\'s pill has nothing of the enchant', rt.eval('MeniscusSelfBuffCastB.shown') is False and 0 in sees(rt, 'fE')
      and who(rt, mx, my) == 'guard', (sees(rt, 'fE'), who(rt, mx, my)))
check('9J and it is on record', count(rt, "a fight began: the enchant on its own pill, as asked") == 1)
rt.execute('ends() ns.commands.oneplace("new")')
check('9K back: forgotten, said, one row', rt.eval('MinimalUIDB.oneplaceOld') is None and "self buff's place" in rt.eval('PRINTED[#PRINTED]')
      and rt.eval('LAID') == 2 and rt.eval('QB.FightRows()') == 1)
rt.execute('ns.commands.oneplace("")')
check('9L asked with no word: said, nothing changed or laid out', rt.eval('MinimalUIDB.oneplaceOld') is None and rt.eval('LAID') == 2)
rt.execute('begins()')
check('9M and the next fight has it in one place again', rt.eval('fightCarried == true and fightArmed == false') is True and rt.eval('MeniscusSelfBuffCastB.shown') is True)
setb(rt, 324, 'false')
a1 = (sees(rt, 'fE') == (W9, H9), all_who(rt))
rt.execute('ends() begins()')
setb(rt, 324, 'false')
a2 = (sees(rt, 'fE') == (W9, H9), all_who(rt))
check('9M2 the enchant missing at the end of one fight and through the next: offered in both', a1 == (True, ['MeniscusSelfBuffCastB']) and a2 == a1, (a1, a2))
rt.execute('ends()')
# set up and not yet looked at: dead to the mouse, nothing seen
rt.execute('QB.SelfArm(false, FIGHTCAST) ON = 324 game()')
check('9M3 set up, before the first look: the spot dead, nothing seen', all_who(rt) == ['guard'] and 0 in sees(rt, 'fE') and rt.eval('QB.SelfCarried()') is True, all_who(rt))
rt.execute('QB.SelfDisarm() ON = nil game()')
check('9M4 put away: nothing taken any more', rt.eval('QB.SelfCarried()') is False)
# asked in a fight: nothing
rt.execute('combat = true')
check('9N asked in a fight: nothing taken, nothing touched', rt.eval('QB.SelfCarry()') is False and rt.eval('QB.SelfArm(false, FIGHTCAST)') is False and rt.eval('QB.SelfCarried()') is False)
rt.execute('combat = false')

# a game that refuses a guarded frame on a container: the enchant keeps its own pill
rt = rig('REFUSE_GUARDED = true')
lg = rlog(rt)
check('9O refused: the record names the step', any(x.startswith("the enchant's casting button, hung on the container: REFUSED") for x in lg)
      and "the weapon enchant's part built" not in lg, lg)
check('9P refused: the button is put away, two rows counted', rt.eval('MeniscusSelfBuffCastB.shown') is False and rt.eval('QB.OnePlace()') is False and rt.eval('QB.FightRows()') == 2)
rt.execute('begins()')
check('9Q refused: the usual pill has the enchant, a row up, as before', rt.eval('fightArmed == true and fightCarried == false') is True and rt.eval('btn.shown') is True
      and abs(RR(rt, 'btn')[3] - RR(rt, 'MeniscusSelfBuffCast')[3] - rt.eval('QB.ROW_STEP')) < 0.01)
faces(rt)
setb(rt, None, 'false')
st1 = who(rt, mx, my)
setb(rt, 324)
st2 = who(rt, mx, my)
check('9R refused: the buff\'s pill works as it did', st1 == 'MeniscusSelfBuffCast' and st2 == 'guard' and rt.eval('fE') is None, (st1, st2))
check('9S and it is on record', count(rt, "a fight began: the enchant on its own pill (its part in the buff's could not be made)") == 1)

# no weapon enchant known: nothing of the part is made
rt = rig(known=False)
check('9T no weapon enchant known: no part made', rt.eval('MeniscusSelfBuffCastB') is None and rt.eval('QB.FightRows()') == 1)
rt.execute('FIGHTCAST = nil begins()')
check('9U and a fight is as ever', rt.eval('fightCarried == false and fightArmed == false') is True and rt.eval('MeniscusSelfBuff.shown') is True)
rt.execute('ends()')
# learned later: made as the next fight begins
rt.execute('KNOWN["Rockbiter Weapon"] = { spellID = 8017, iconID = 136086 } FIGHTCAST = { spell = "Rockbiter Weapon", unit = "player", icon = 136086 } begins()')
check('9V an enchant learned later: made and taken as the next fight begins', rt.eval('fightCarried') is True and rt.eval('MeniscusSelfBuffCastB.shown') is True)
rt.execute('ends()')

# no self buff at all: the enchant on the usual pill, as ever
rt = rig('SKIP["Water Shield"] = true')
rt.execute('begins()')
check('9W no self buff: the usual pill has the enchant, one row', rt.eval('fightArmed == true and fightCarried == false') is True and rt.eval('btn.shown') is True
      and rt.eval('QB.FightRows()') == 1 and RR(rt, 'btn')[3] == 110 and rt.eval('MinimalUIDB.oneplace') is None, RR(rt, 'btn'))

# two self buffs: the enchant in the first one's place, the second a row up
rt = rig('KNOWN["Totemic Test"] = { spellID = 777, iconID = 1 } CLASS_BUFFS.SHAMAN[3] = { name = "Totemic Test", self = true }')
check('9X two buffs and the enchant: two rows', rt.eval('QB.FightRows()') == 2)
rt.execute('begins()')
faces(rt)
rt.execute('f2 = find("FontString", function(w) return w.text == "Totemic Test" end).parent')
check('9Y two buffs: the first has the enchant, the second has none of it', rt.eval('MeniscusSelfBuffCastB.shown') is True and rt.eval('MeniscusSelfBuffCastB2.shown') is False
      and rt.eval('fightCarried') is True)
s1, s2 = RR(rt, 'MeniscusSelfBuffCast'), RR(rt, 'MeniscusSelfBuffCast2')
check('9Z two buffs: the second a row over the first', abs(s2[3] - s1[3] - rt.eval('QB.ROW_STEP')) < 0.01, (s1, s2))
setb(rt, 324, 'false')
m1, m2 = ((s1[0] + s1[1]) / 2, (s1[2] + s1[3]) / 2), ((s2[0] + s2[1]) / 2, (s2[2] + s2[3]) / 2)
check('9Z2 first on, second and enchant missing: the enchant below, the second above, each its own button',
      who(rt, *m1) == 'MeniscusSelfBuffCastB' and who(rt, *m2) == 'MeniscusSelfBuffCast2' and sees(rt, 'fE')[0] > 0 and sees(rt, 'f2')[0] > 0,
      (who(rt, *m1), who(rt, *m2)))
rt.execute('ends() SKIP["Water Shield"] = true begins()')
check('9Z3 the first buff switched off: the second is the first now and takes the enchant; nothing left of the other',
      rt.eval('MeniscusSelfBuffCastB2.shown') is True and rt.eval('MeniscusSelfBuffCastB2.attr.spell') == 'Rockbiter Weapon'
      and rt.eval('MeniscusSelfBuff.shown') is False and rt.eval('fightCarried') is True and RR(rt, 'MeniscusSelfBuffCast2')[3] == 110)
rt.execute('ends() SKIP["Water Shield"] = nil begins()')
check('9Z4 and back: the second gives the enchant up', rt.eval('MeniscusSelfBuffCastB2.shown') is False and rt.eval('MeniscusSelfBuffCastB2.attr.type') is None
      and rt.eval('MeniscusSelfBuffCastB.shown') is True)

# a long enchant's name: the face is made wide enough for it
r1 = rig()
r2 = rig('KNOWN["Rockbiter Weapon"] = nil CLASS_BUFFS.SHAMAN[2].any = { "Flametongue Weapon Of Great Length" } KNOWN["Flametongue Weapon Of Great Length"] = { spellID = 9, iconID = 2 }', known=False)
check('9Z5 a longer enchant name makes the pill wider', r2.eval('MeniscusSelfBuffCast.w') > r1.eval('MeniscusSelfBuffCast.w'), (r1.eval('MeniscusSelfBuffCast.w'), r2.eval('MeniscusSelfBuffCast.w')))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
