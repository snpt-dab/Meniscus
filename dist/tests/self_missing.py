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
function M:SetVertexColor(r, g, b, a) self.va = a end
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
check('one buff and an enchant known: two rows are counted for the party to clear', G.QB.FightRows() == 2, G.QB.FightRows())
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
check('two buffs and an enchant known: three rows counted', G.QB.FightRows() == 3, G.QB.FightRows())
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

# 9. One place for two pills: the trial (0.1.907, /men onetest). The enchant's
# casting button is hung on the container as the guard is, over the buff's.
def rig(before=''):
    r = L.LuaRuntime(unpack_returned_tuples=True)
    r.execute(HEAD)
    r.execute('KNOWN["Rockbiter Weapon"] = { spellID = 8017, iconID = 136086 } ' + before)
    r.execute(CHUNK)
    for f in list(r.globals().TIMERS.values()):
        f()
    r.execute('TIMERS = {} ON = nil game()')
    return r
def olog(r):
    t = r.globals().MinimalUIDB['onetest']
    return [t[i] for i in range(1, len(t) + 1)] if t else []
def who(r, x, y):
    return r.eval('(function() local w = hit(%s, %s) return w and (w.name or w.kind) or "nothing" end)()' % (x, y))
rt = rig()
check('9a nothing is built until asked for', rt.eval('MeniscusOneTest') is None and rt.eval('MinimalUIDB.onetest') is None)
check('9b there is a command, and the help speaks of it', rt.eval('type(ns.commands.onetest)') == 'function'
      and '"/men onetest [off]' in io.open(os.path.join(ADDON, 'Panel.lua'), encoding='utf-8').read())
rt.execute('ns.commands.onetest("")')
lg = olog(rt)
check('9c built, the game refusing nothing', rt.eval('MeniscusOneTest ~= nil and QB.OneTest.ok == true') is True and not any('REFUSED' in s for s in lg), lg)
check('9d it says which two spells', any(s == 'buff Lightning Shield | enchant Rockbiter Weapon' for s in lg), lg)
check('9e kept on for the next login', rt.eval('MinimalUIDB.onetestOn') is True and 'look below the middle' in rt.eval('PRINTED[#PRINTED]'))
check('9f the pills in use are not touched: their own container, their own buttons', rt.eval('MeniscusOneGate ~= MeniscusSelfBuffGate and MeniscusOneTestCast ~= MeniscusSelfBuffCast') is True)
check('9g both buttons cast their own spell on you', rt.eval('MeniscusOneTestCast.attr.spell') == 'Lightning Shield' and rt.eval('MeniscusOneTestCast2.attr.spell') == 'Rockbiter Weapon'
      and rt.eval('MeniscusOneTestCast.attr.type') == 'spell' and rt.eval('MeniscusOneTestCast2.attr.unit') == 'player')
check('9h the enchant\'s button lies over the buff\'s', rt.eval('MeniscusOneTestCast2.level > MeniscusOneTestCast.level') is True)
r0 = [rt.eval('rect(MeniscusOneTest)')[i] for i in range(1, 5)]
mx, my = (r0[0] + r0[1]) / 2, (r0[2] + r0[3]) / 2
# the buff missing
rt.execute('ON = nil game()')
e = [rt.eval('rect(MeniscusOneTestCast2)')[i] for i in range(1, 5)]
check('9i buff missing: the enchant\'s button is a line one unit high at the top', abs((e[2] - e[3]) - 1) < 1e-6 and abs(e[2] - r0[2]) < 1e-6 and abs(e[0] - r0[0]) < 1e-6 and abs(e[1] - r0[1]) < 1e-6, e)
check('9j and the buff\'s button takes a click on the spot', who(rt, mx, my) == 'MeniscusOneTestCast' and who(rt, r0[0] + 2, r0[3] + 1) == 'MeniscusOneTestCast' and who(rt, r0[1] - 1, r0[2] - 2) == 'MeniscusOneTestCast', who(rt, mx, my))
def faceSeen(r, word):
    return r.eval('(function() local w, h = seen(find("FontString", function(x) return x.text == "%s" end).parent) return w * h end)()' % word)
check('9k the buff\'s face is seen whole, the enchant\'s not at all (a line)', faceSeen(rt, 'Lightning Shield') >= 190 * 22 - 1e-6 and faceSeen(rt, 'Rockbiter Weapon') <= 190 + 1e-6, (faceSeen(rt, 'Lightning Shield'), faceSeen(rt, 'Rockbiter Weapon')))
# the buff on
rt.execute('ON = 324 game()')
e = [rt.eval('rect(MeniscusOneTestCast2)')[i] for i in range(1, 5)]
check('9l buff on: the enchant\'s button is the whole spot', all(abs(e[i] - r0[i]) < 1e-6 for i in range(4)), (e, r0))
check('9m and takes the click everywhere on it', who(rt, mx, my) == 'MeniscusOneTestCast2' and who(rt, r0[0] + 2, r0[3] + 1) == 'MeniscusOneTestCast2' and who(rt, r0[1] - 1, r0[2] - 2) == 'MeniscusOneTestCast2', who(rt, mx, my))
check('9n the enchant\'s face is seen whole, the buff\'s not at all', faceSeen(rt, 'Rockbiter Weapon') >= 190 * 22 - 1e-6 and faceSeen(rt, 'Lightning Shield') == 0, (faceSeen(rt, 'Rockbiter Weapon'), faceSeen(rt, 'Lightning Shield')))
check('9o outside the spot nothing of the rig takes the mouse', who(rt, r0[0] - 3, my) == 'nothing' and who(rt, r0[1] + 3, my) == 'nothing' and who(rt, mx, r0[3] - 3) == 'nothing' and who(rt, mx, r0[2] + 3) == 'nothing')
# in a fight: the game sizes it; nothing of ours is asked of a casting button
rt.execute('combat = true ON = nil game()')
check('9p in a fight, the buff gone: the click is the buff\'s again', who(rt, mx, my) == 'MeniscusOneTestCast')
rt.execute('ON = 324 game()')
check('9q in a fight, the buff back: the enchant\'s', who(rt, mx, my) == 'MeniscusOneTestCast2')
# the record of clicks
rt.execute('combat = false ON = nil game() click(MeniscusOneTestCast) NOW = NOW + 0.2 EVENTS.UNIT_SPELLCAST_SUCCEEDED.script(nil, "UNIT_SPELLCAST_SUCCEEDED", "player", "x", 324)')
lg = olog(rt)
check('9r a click is written once, at the press, with what could be read', lg[-2:] == ['out of a fight, Lightning Shield missing: the buff\'s button took the click', '   then cast: Lightning Shield'], lg[-3:])
rt.execute('ON = 324 game() NOW = NOW + 5 click(MeniscusOneTestCast2) NOW = NOW + 0.2 EVENTS.UNIT_SPELLCAST_SUCCEEDED.script(nil, "UNIT_SPELLCAST_SUCCEEDED", "player", "x", 8017)')
lg = olog(rt)
check('9s the other button, the buff on', lg[-2:] == ['out of a fight, Lightning Shield on: the enchant\'s button took the click', '   then cast: Rockbiter Weapon'], lg[-3:])
check('9s2 two clicks so far, two lines: the release is not written', sum(1 for s in lg if 'took the click' in s) == 2, lg)
rt.execute('click(MeniscusOneTestCast2) NOW = NOW + 30 EVENTS.UNIT_SPELLCAST_SUCCEEDED.script(nil, "UNIT_SPELLCAST_SUCCEEDED", "player", "x", 324)')
lg = olog(rt)
check('9s3 a click that cast nothing, and a cast half a minute on: not its outcome', lg[-1].endswith("the enchant's button took the click"), lg[-2:])
k = len(lg)
rt.execute('NOW = NOW + 30 EVENTS.UNIT_SPELLCAST_SUCCEEDED.script(nil, "UNIT_SPELLCAST_SUCCEEDED", "player", "x", 324)')
check('9t a cast long after a click is not written as its outcome', len(olog(rt)) == k)
rt.execute('combat = true click(MeniscusOneTestCast2) EVENTS.UNIT_SPELLCAST_SUCCEEDED.script(nil, "UNIT_SPELLCAST_SUCCEEDED", "player", "x", 9999)')
lg = olog(rt)
check('9u in a fight the buff is not read; a spell with no name is written by its number', lg[-2:] == ['in a fight: the enchant\'s button took the click', '   then cast: 9999'], lg[-3:])
rt.execute('combat = false for _, f in ipairs(TIMERS) do f() end')
check('9v its height is written down once', sum(1 for s in olog(rt) if s.startswith('the enchant\'s button\'s height reads: 22')) == 1, olog(rt)[-2:])
# asked again, switched off, asked in a fight
rt.execute('ns.commands.onetest("")')
check('9w asked again: nothing made twice', rt.eval('(function() local c = 0 for _, w in ipairs(ALL) do if w.name == "MeniscusOneTestCast2" then c = c + 1 end end return c end)()') == 1)
rt.execute('ns.commands.onetest("off")')
check('9x off: put away, and not built at the next login', rt.eval('MeniscusOneTest.shown') is False and rt.eval('MinimalUIDB.onetestOn') is None)
check('9y put away, nothing of it takes the mouse', who(rt, mx, my) == 'nothing')
rt.execute('ns.commands.onetest("")')
check('9y2 on again: shown', rt.eval('MeniscusOneTest.shown') is True and rt.eval('MinimalUIDB.onetestOn') is True)
rt = rig()
rt.execute('combat = true ns.commands.onetest("")')
check('9z in a fight it is not built, and says so', rt.eval('MeniscusOneTest') is None and 'leave the fight' in rt.eval('PRINTED[#PRINTED]'))
# a game that refuses a guarded frame on a container: said plainly, nothing half made takes the mouse
rt = rig('REFUSE_GUARDED = true')
rt.execute('ns.commands.onetest("")')
lg = olog(rt)
check('9A refused: the record names the step', any(s.startswith('THE TRIAL: the enchant\'s casting button, hung on the container: REFUSED') for s in lg) and rt.eval('QB.OneTest.ok') is None, lg)
check('9B and the player is told to reload', 'refused' in rt.eval('PRINTED[#PRINTED]'), rt.eval('PRINTED[#PRINTED]'))
check('9C the refused button is put away', rt.eval('MeniscusOneTestCast2.shown') is False)
# a character with no weapon enchant: nothing to try
rt = L.LuaRuntime(unpack_returned_tuples=True)
rt.execute(HEAD)
rt.execute(CHUNK)
rt.execute('ns.commands.onetest("")')
check('9D no weapon enchant known: not built, said, and not kept on', rt.eval('MeniscusOneTest') is None and 'no self buff and weapon enchant' in rt.eval('PRINTED[#PRINTED]') and rt.eval('MinimalUIDB.onetestOn') is None)
# kept on: built by itself after a reload
rt = rig('MinimalUIDB.onetestOn = true')
check('9E kept on in the saved file: built a few seconds after login', rt.eval('MeniscusOneTest ~= nil and QB.OneTest.ok == true') is True)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
