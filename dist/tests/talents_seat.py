"""The talents window's place in a fight (Spellbook.lua "The talents window's place in a fight", ns.TalentSeat;
Windows.lua, ns.WindowSpot).

The player: "in combat the talents panel is kind of centered on the screen, when combat ends it moves to lower
left, which is where it normally is".

The game's rules, read in its source and kept by the stand-in:
  * its panel manager places the window in the middle in the instant it shows it (UIParentPanelManager.lua);
  * plain code may not move, show or hide a guarded frame in a fight, nor ask the game for a panel;
  * a guarded button's click may be wrapped out of a fight (SecureHandlerWrapScript: the header must be guarded
    itself); the wrap's second snippet runs after the click's action, with `owner` the header and nothing of the
    ordinary game but what guarded code is given; it may move a guarded frame in a fight (RestrictedFrames.lua);
  * a key can be given to a button out of a fight only.

Windows.lua is run WHOLE, Spellbook.lua from its first line to its "Data" block.

    PYTHONPATH=<folder with lupa> python dist/tests/talents_seat.py [-v] [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = args[0] if args else os.path.join(HERE, '..', '..')


def src(name):
    return io.open(os.path.join(ADDON, name), encoding='utf-8').read()


WINDOWS, SPELLS, EXTRAS = src('Windows.lua'), src('Spellbook.lua'), src('Extras.lua')
HEAD = SPELLS[:SPELLS.index('-- ── Data ──')]

WORLD = r'''
FIGHT, SECURE, REFUSED, BLOCKED, SNIPERR, LATER, EVENTS, PRINTS, BIND, MOVES = false, false, 0, 0, {}, {}, {}, {}, {}, 0
KEYS = { TOGGLETALENTS = { "N" } }
WRAPS_REFUSED = false
MinimalUIDB = {}
UISpecialFrames = {}
function InCombatLockdown() return FIGHT end
function GetTime() return 100 end
function date() return "12:00:00" end
function issecretvalue() return false end
local function guard(self, what)
    if FIGHT and self.guarded and not SECURE then REFUSED = REFUSED + 1; error("refused in a fight: " .. what) end
end
-- an addon's code runs as plain code, whatever called it
local function plain(fn, ...) local s = SECURE; SECURE = false; local ok, e = pcall(fn, ...); SECURE = s; if not ok then error(e, 0) end end
local W = {}
W.__index = W
function W:GetName() return self.name end
function W:IsProtected() return self.guarded == true, self.guarded == true end
function W:IsForbidden() return false end
function W:IsShown() return self.shown end
function W:GetAlpha() return self.alpha end
function W:GetScale() return self.scale end
function W:GetEffectiveScale() return self.scale end
function W:GetHeight() return self.h end
function W:GetWidth() return self.w end
function W:Fire(s, ...)
    if self.scripts[s] then plain(self.scripts[s], self, ...) end
    for _, fn in ipairs(self.hooks[s] or {}) do plain(fn, self, ...) end
end
local function show(self) if not self.shown then self.shown = true; self:Fire("OnShow") end end
local function hide(self) if self.shown then self.shown = false; self:Fire("OnHide") end end
function W:Show() guard(self, "Show") show(self) end
function W:Hide() guard(self, "Hide") hide(self) end
function W:SetShown(v) guard(self, "SetShown") if v then show(self) else hide(self) end end
function W:ClearAllPoints() guard(self, "ClearAllPoints") self.points = {} end
function W:SetPoint(p, rel, rp, x, y) guard(self, "SetPoint") MOVES = MOVES + 1 self.points[#self.points + 1] = { p, rp, x, y, rel } end
function W:SetScript(s, fn) self.scripts[s] = fn end
function W:GetScript(s) return self.scripts[s] end
function W:HookScript(s, fn) self.hooks[s] = self.hooks[s] or {}; table.insert(self.hooks[s], fn) end
function W:RegisterEvent(e) EVENTS[e] = EVENTS[e] or {}; table.insert(EVENTS[e], self) end
function W:RegisterForClicks() end
function W:StopMovingOrSizing() end
function W:GetCenter() return 200, 300 end
function W:SetAttribute(k, v) guard(self, "SetAttribute") self.attrs[k] = v end
function W:GetAttribute(k) return self.attrs[k] end
function W:GetFrameRef(k) return self.refs[k] end
-- where it stands, in its own units, from its last point
local function box(self)
    local p = self.points[#self.points]
    local sw, sh = UIParent.w / self.scale, UIParent.h / self.scale
    if not p then return nil end
    if p[1] == "BOTTOMLEFT" then return p[3], p[4] end
    if p[1] == "BOTTOMRIGHT" then return sw + p[3] - self.w, p[4] end
    if p[1] == "BOTTOM" then return (sw - self.w) / 2, p[4] end
    if p[1] == "TOP" then return (sw - self.w) / 2, sh + p[4] - self.h end
    if p[1] == "TOPLEFT" then return p[3], sh + p[4] - self.h end
end
function W:GetLeft() return (box(self)) end
function W:GetNumPoints() return #self.points end
function W:GetPoint(i) local p = self.points[#self.points]; if not p then return nil end return p[1], type(p[5]) == "table" and p[5] or nil, p[2], p[3], p[4] end
function W:GetBottom() local _, b = box(self) return b end
function W:GetRight() local l = box(self) return l and l + self.w end
function frame(name, guarded)
    local f = setmetatable({ name = name, guarded = guarded, shown = false, alpha = 1, scale = 1, h = 400, w = 380, points = {}, scripts = {}, hooks = {}, attrs = {}, refs = {} }, W)
    for k, v in pairs(W) do if k ~= "__index" then f[k] = v end end
    if name then _G[name] = f end
    return f
end
function hooksecurefunc(t, name, fn)
    local old = t[name]
    if type(old) ~= "function" then error("hooksecurefunc: no " .. tostring(name)) end
    t[name] = function(...) local a = old(...) plain(fn, ...) return a end
end
UIParent = frame("UIParent")
UIParent.h, UIParent.w = 768, 1366
UIParent.points = { { "BOTTOMLEFT", "BOTTOMLEFT", 0, 0 } }
function CreateFrame(kind, name, parent, template)
    local f = frame(name, template ~= nil and template:find("Secure") ~= nil)
    f.kind, f.template, f.shown = kind, template, true
    return f
end
function HideUIPanel(f) if FIGHT and not SECURE then BLOCKED = BLOCKED + 1 return end f:Hide() end
C_Timer = { After = function(t, fn) LATER[#LATER + 1] = fn end, NewTicker = function() end }
function later() local l = LATER; LATER = {}; for _, fn in ipairs(l) do fn() end end
function event(e) for _, f in ipairs(EVENTS[e] or {}) do f.scripts.OnEvent(f, e) end end
ns = { modules = {}, commands = {}, CreateFrame = CreateFrame, Call = function(fn, ...) if fn then return fn(...) end end }
function ns:NewModule(name, d) local m = { db = d }; self.modules[name] = m; return m end
function ns:Print(m) PRINTS[#PRINTS + 1] = m end
function GetBindingKey(a) local k = KEYS[a] or {} return k[1], k[2] end
function GetBindingAction(key, over) local b = over and BIND[key]; if b then return "CLICK " .. b.name .. ":LeftButton" end for a, k in pairs(KEYS) do if k[1] == key or k[2] == key then return a end end return "" end
-- who asked: the game's words for the calls that led here
function debugstack() return "[Interface/AddOns/Blizzard_UIParentPanelManager/Shared/UIParentPanelManager.lua]:1234: in function 'ShowUIPanel'\n[Interface/AddOns/Blizzard_FrameXMLUtil/Mainline/PlayerSpellsUtil.lua]:131: in function <Interface/AddOns/Blizzard_FrameXMLUtil/Mainline/PlayerSpellsUtil.lua:107>\n[Interface/AddOns/Blizzard_FrameXML/SecureTemplates.lua]:562: in function 'handler'\n" end
function SetOverrideBindingClick(owner, pri, key, name) if FIGHT then REFUSED = REFUSED + 1 error("blocked in a fight") end BIND[key] = { owner = owner, name = name } end
function ClearOverrideBindings(owner) if FIGHT then REFUSED = REFUSED + 1 error("blocked in a fight") end for k, b in pairs(BIND) do if b.owner == owner then BIND[k] = nil end end end
function SecureHandlerSetFrameRef(f, k, ref) if FIGHT then REFUSED = REFUSED + 1 error("blocked in a fight") end f.refs[k] = ref end
function SecureHandlerWrapScript(f, script, header, pre, post)
    if FIGHT then REFUSED = REFUSED + 1 error("blocked in a fight") end
    if WRAPS_REFUSED then error("Cannot wrap") end
    if not header or not header.guarded then error("Header frame must be explicitly protected") end
    if type(pre) ~= "string" then error("Invalid pre-handler body") end
    f.wrap = { script = script, header = header, pre = pre, post = post }
end
-- THE GAME'S OWN: the talents window, toggled by its micro menu button; shown, it is placed in the middle at once
function gameToggle()
    if FIGHT and not SECURE then BLOCKED = BLOCKED + 1 return end
    local f = PlayerSpellsFrame
    if not f then return end
    if f.shown then f:Hide() else f:Show() f:ClearAllPoints() f:SetPoint("TOP", UIParent, "TOP", 0, -41) end
end
TalentMicroButton = { Click = function() gameToggle() end }
-- guarded code is given this and no more
local function env(header)
    return { owner = header, PlayerInCombat = function() return FIGHT end, tostring = tostring, type = type }
end
-- a handle's rule: in a fight only a guarded frame may be touched
local function snippet(body, header, sig, ...)
    local f = assert(loadstring("local " .. sig .. " = ... " .. body))
    setfenv(f, env(header))
    SECURE = true
    local r = { pcall(f, ...) }
    SECURE = false
    if not r[1] then SNIPERR[#SNIPERR + 1] = tostring(r[2]) return nil end
    return r[2], r[3]
end
-- a click on a guarded button of ours (the mouse's release, or a key given to it)
function click(btn)
    local w, msg = btn.wrap, nil
    btn:Fire("PreClick", "LeftButton", false)
    if w then
        local nb, m = snippet(w.pre, w.header, "self,button,down", btn, "LeftButton", false)
        if nb == false then return end
        msg = m
    end
    if btn.attrs.type == "click" and btn.attrs.clickbutton then SECURE = true; btn.attrs.clickbutton.Click(); SECURE = false end
    if w and w.post and msg ~= nil then snippet(w.post, w.header, "self,message,button,down", btn, msg, "LeftButton", false) end
    btn:Fire("OnClick", "LeftButton", false)
    btn:Fire("PostClick", "LeftButton", false)
    later()
end
function press(key)
    local b = BIND[key]
    if b then click(_G[b.name]) else SECURE = true; gameToggle(); SECURE = false; later() end
end
function micro() SECURE = true; gameToggle(); SECURE = false; later() end   -- the micro menu's own button
function fight(on, late)
    if on then
        if late then FIGHT = true; event("PLAYER_REGEN_DISABLED") else event("PLAYER_REGEN_DISABLED"); FIGHT = true end
    else FIGHT = false; event("PLAYER_REGEN_ENABLED") end
end
function at(f) local p = f.points[#f.points]; if not p then return "nowhere" end return p[1] .. " " .. tostring(p[3]) .. " " .. tostring(p[4]) end
function notes(k) return (MinimalUIDB.talentseat or {})[k] or 0 end
'''
START = r'''
TAL = frame("PlayerSpellsFrame", true)
TAL.h, TAL.w = 460, 790
TAL:SetPoint("TOP", UIParent, "TOP", 0, -41)
CHAR = frame("MinimalUICharacter")
BEST = frame("MinimalUIBestiary")
local Wm = ns.modules.Windows
Wm:OnInit(Wm.db)
later()
MARK = ns.TalentsClicker("MeniscusTalentsMark", UIParent, "the mark")
'''
RES = []


def check(what, ok, got=None):
    RES.append(bool(ok))
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ('' if ok else '   got: %r' % (got,)))


def world(start=START, pre=''):
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(WORLD)
    rt.execute(pre)
    rt.execute('local _, ns = nil, ns\n' + WINDOWS.replace('local _, ns = ...', '', 1))
    rt.execute('local _, ns = nil, ns\n' + HEAD.replace('local _, ns = ...', '', 1))
    rt.execute(start)
    return rt


def clean(rt):
    return rt.eval('REFUSED') == 0 and rt.eval('BLOCKED') == 0 and rt.eval('#SNIPERR') == 0


LEFT, RIGHT, MID = 'BOTTOMLEFT 18 150', 'BOTTOMRIGHT -18 150', 'TOP 0 -41'

# 1. the report as it was: nothing handed to the guarded frame
rt = world()
rt.execute('fight(true) MeniscusTalentsSeat.attrs["seat-point"] = nil click(MARK)')
check('1a WITHOUT a place handed over, opened in a fight: in the middle, where the game put it (the report)', rt.eval('TAL.shown') is True and rt.eval('at(TAL)') == MID, rt.eval('at(TAL)'))
check('1b nothing asked that the game refuses', clean(rt), (rt.eval('REFUSED'), rt.eval('BLOCKED'), list(rt.eval('SNIPERR').values())))
check('1b2 and the record says so: not in its dock', rt.eval('notes("the mark: opened in a fight, NOT in its dock")') == 1 and rt.eval('notes("the mark: opened in a fight, found in its dock")') == 0, dict(rt.eval('MinimalUIDB.talentseat')))
rt.execute('fight(false)')
check('1c and it went to its dock only as the fight ended', rt.eval('at(TAL)') == LEFT, rt.eval('at(TAL)'))

# 2. the mark, in a fight
rt = world()
check('2a the button is wrapped, by a guarded frame of ours', rt.eval('MARK.wrap ~= nil and MARK.wrap.header == MeniscusTalentsSeat and MARK.wrap.script == "OnClick"') is True)
check('2b it still clicks the game\'s own talents button, on release', rt.eval('MARK.attrs.type') == 'click' and rt.eval('MARK.attrs.clickbutton == TalentMicroButton') is True and rt.eval('MARK.attrs.useOnKeyDown') is False)
rt.execute('fight(true)')
check('2c as a fight begins the window and its place are handed over', rt.eval('MeniscusTalentsSeat.refs.win == TAL') is True and rt.eval('MeniscusTalentsSeat.attrs["seat-point"]') == 'BOTTOMLEFT'
      and rt.eval('MeniscusTalentsSeat.attrs["seat-x"]') == 18 and rt.eval('MeniscusTalentsSeat.attrs["seat-y"]') == 150)
check('2d on record', rt.eval('notes("made ready as a fight began")') == 1)
rt.execute('click(MARK)')
check('2e THE MARK IN A FIGHT: the window is up, in its dock', rt.eval('TAL.shown') is True and rt.eval('at(TAL)') == LEFT, rt.eval('at(TAL)'))
check('2f by the screen, not by a frame', rt.eval('TAL.points[#TAL.points][5]') == '$screen' and rt.eval('#TAL.points') == 1)
check('2g nothing refused, no snippet failed', clean(rt), (rt.eval('REFUSED'), rt.eval('BLOCKED'), list(rt.eval('SNIPERR').values())))
check('2h on record: found in its dock', rt.eval('notes("the mark: opened in a fight, found in its dock")') == 1 and rt.eval('notes("the mark: opened in a fight, NOT in its dock")') == 0, dict(rt.eval('MinimalUIDB.talentseat')))
rt.execute('M = MOVES click(MARK)')
check('2i clicked again: closed, nothing more on record, the closed window not moved', rt.eval('TAL.shown') is False and rt.eval('MOVES == M') is True and rt.eval('notes("the mark: opened in a fight, found in its dock")') == 1 and clean(rt))
rt.execute('click(MARK)')
check('2j and opened again: in its dock again', rt.eval('TAL.shown') is True and rt.eval('at(TAL)') == LEFT and clean(rt))
rt.execute('N = #TAL.points fight(false)')
check('2k the fight over: where it was', rt.eval('at(TAL)') == LEFT and rt.eval('TAL.shown') is True)

# 3. the talents key
rt = world()
check('3a out of a fight the key is the game\'s', rt.eval('next(BIND)') is None)
rt.execute('fight(true)')
check('3b for the fight it is given to a button of ours', rt.eval('BIND.N ~= nil and BIND.N.name') == 'MeniscusTalentsKey' and rt.eval('MeniscusTalentsKey.wrap ~= nil') is True)
rt.execute('press("N")')
check('3c THE KEY IN A FIGHT: up, in its dock', rt.eval('TAL.shown') is True and rt.eval('at(TAL)') == LEFT and clean(rt), rt.eval('at(TAL)'))
check('3d on record as the key', rt.eval('notes("the key: opened in a fight, found in its dock")') == 1)
rt.execute('press("N")')
check('3e pressed again: closed', rt.eval('TAL.shown') is False and clean(rt))
rt.execute('fight(false)')
check('3f given back as the fight ends', rt.eval('next(BIND)') is None and clean(rt))
rt.execute('press("N")')
check('3g out of a fight: the game\'s toggle, and the docks place it as ever', rt.eval('TAL.shown') is True and rt.eval('at(TAL)') == LEFT and rt.eval('TAL.points[#TAL.points][5] == UIParent') is True)
rt = world(pre='KEYS.TOGGLETALENTS = { "N", "SHIFT-N" }')
rt.execute('fight(true)')
check('3h two keys: both', rt.eval('BIND.N ~= nil and BIND["SHIFT-N"] ~= nil') is True)
rt = world(pre='KEYS.TOGGLETALENTS = {}')
rt.execute('fight(true) click(MARK)')
check('3i no key bound: nothing taken, the mark as ever', rt.eval('next(BIND)') is None and rt.eval('at(TAL)') == LEFT and clean(rt))

# 4. the left dock taken as the fight begins
rt = world()
rt.execute('CHAR:Show() fight(true) click(MARK)')
check('4a it comes up in the right dock, the character window left alone', rt.eval('at(TAL)') == RIGHT and rt.eval('at(CHAR)') == LEFT and rt.eval('CHAR.shown') is True and clean(rt), (rt.eval('at(TAL)'), rt.eval('at(CHAR)')))
check('4b found in its dock, by its right edge', rt.eval('notes("the mark: opened in a fight, found in its dock")') == 1, dict(rt.eval('MinimalUIDB.talentseat')))
rt.execute('fight(false)')
check('4c after the fight: both where they were', rt.eval('at(TAL)') == RIGHT and rt.eval('at(CHAR)') == LEFT)
rt = world()
rt.execute('TAL.scale = 0.8 fight(true) click(MARK)')
check('4d a window drawn smaller: the place is in its own units', rt.eval('at(TAL)') == 'BOTTOMLEFT 22.5 187.5' and rt.eval('notes("the mark: opened in a fight, found in its dock")') == 1, rt.eval('at(TAL)'))

# 5. out of a fight nothing is different
rt = world()
rt.execute('click(MARK)')
check('5a opened out of a fight: the docks put it, the snippet does nothing', rt.eval('at(TAL)') == LEFT and rt.eval('TAL.points[#TAL.points][5] == UIParent') is True and clean(rt))
check('5b nothing on record for it', rt.eval('MinimalUIDB.talentseat') is None)
rt.execute('fight(true) fight(false) click(MARK) click(MARK)')
check('5c after a fight in which nothing was opened: as ever', rt.eval('at(TAL)') == LEFT and rt.eval('TAL.points[#TAL.points][5] == UIParent') is True and clean(rt))

# 6. what is not covered, and what must not break
rt = world()
rt.execute('fight(true) micro()')
check('6a the micro menu\'s own button in a fight: in the middle, as before', rt.eval('TAL.shown') is True and rt.eval('at(TAL)') == MID and clean(rt))
rt.execute('fight(false)')
check('6b and to its dock as the fight ends', rt.eval('at(TAL)') == LEFT)
rt = world(start=START.replace('TAL = frame("PlayerSpellsFrame", true)', 'TAL = frame(nil, true)'))
rt.execute('fight(true)')
check('6c no talents window yet as a fight begins: said, nothing handed over', rt.eval('notes("no talents window yet as a fight began")') == 1 and rt.eval('MeniscusTalentsSeat.attrs["seat-point"]') is None and clean(rt))
rt.execute('PlayerSpellsFrame = TAL click(MARK)')
check('6d it loads in the fight: up in the middle, nothing fails', rt.eval('TAL.shown') is True and rt.eval('at(TAL)') == MID and clean(rt), rt.eval('at(TAL)'))
rt = world()
rt.execute('fight(true, true)')
check('6e the lock already on (a reload in a fight): nothing asked of the game, and said', clean(rt) and rt.eval('notes("not made ready (the fight\'s lock had begun)")') == 1, dict(rt.eval('MinimalUIDB.talentseat') or {}))
rt.execute('click(MARK)')
check('6f the mark still opens the window', rt.eval('TAL.shown') is True and clean(rt))
rt = world(pre='WRAPS_REFUSED = true')
check('6g a game that refuses the wrap: the button is made all the same, and it is said', rt.eval('MARK ~= nil and MARK.wrap == nil') is True
      and any('could not be wrapped' in k for k in dict(rt.eval('MinimalUIDB.talentseat')).keys()))
rt.execute('fight(true) click(MARK)')
check('6h and opens the window where the game puts it', rt.eval('TAL.shown') is True and rt.eval('at(TAL)') == MID and clean(rt))
rt = world(pre='MinimalUIDB.spellswinOld = true')
rt.execute('fight(true)')
check('6i the old ways asked for: nothing handed over, no key taken', rt.eval('MeniscusTalentsSeat.attrs["seat-point"]') is None and rt.eval('next(BIND)') is None)
rt = world()
rt.execute('fight(true) fight(false) MinimalUIDB.spellswinOld = true fight(true) click(MARK)')
check('6j asked for between two fights: what was handed over is taken back', rt.eval('MeniscusTalentsSeat.attrs["seat-point"]') is None and rt.eval('at(TAL)') == MID and rt.eval('next(BIND)') is None, rt.eval('at(TAL)'))
rt = world(start=START.replace('local Wm = ns.modules.Windows\nWm:OnInit(Wm.db)\nlater()', ''))
rt.execute('fight(true) click(MARK)')
check('6k the docks switched off: no place, the game\'s own, and said', rt.eval('at(TAL)') == MID and rt.eval('notes("the docks have no place for it as a fight began")') == 1 and clean(rt))
rt = world()
rt.execute('fight(true) fight(false) PlayerSpellsFrame = nil fight(true)')
check('6l a window that is no longer there: what was handed over is taken back', rt.eval('MeniscusTalentsSeat.attrs["seat-point"]') is None and clean(rt))

# 7. the snippet is given nothing but what guarded code has
rt = world()
check('7a it asks only for the fight, the header\'s frame and its numbers',
      rt.eval('ns.TalentSeat.POST').count('owner:') == 4 and 'PlayerInCombat()' in rt.eval('ns.TalentSeat.POST') and '"$screen"' in rt.eval('ns.TalentSeat.POST'))
check('7b the first snippet lets the click through and asks for the second', rt.eval('ns.TalentSeat.PRE').strip() == 'return nil, "seat"')

# 8. who is wrapped, in the files
check('8a the pill and the mark say who they are', 'ns.TalentsClicker("MeniscusTalentsPill", tal, "the pill")' in SPELLS and 'ns.TalentsClicker("MeniscusTalentsMark", UIParent, "the mark")' in EXTRAS)
check('8b the window is never shown, hidden or moved by plain code in this block',
      'PlayerSpellsFrame:Show' not in HEAD and 'ShowUIPanel' not in HEAD and 'HideUIPanel' not in HEAD and 'f:SetPoint' not in HEAD[HEAD.index('local TS = {}'):])

# 9. the record of a fight, step by step (0.1.1079). Seen on 0.1.1077: "159 still behaves as it did before", and the counts of that session
# held no line at all for a click in a fight: whether the key reached our button, who showed the window and where it stood were not on record.
def log(rt):
    return list((rt.eval('MinimalUIDB.talentseatlog') or {}).values()) if rt.eval('MinimalUIDB.talentseatlog') is not None else []


rt = world()
rt.execute('ns.version = "0.1.T" fight(true)')
check('9a a fight begun is not written down by itself', log(rt) == [], log(rt))
rt.execute('press("N")')
lg = log(rt)
check('9b the key pressed in a fight: the fight\'s first line is written then, with the window, its place, the button, the key and what the key now does',
      len(lg) >= 1 and lg[0].startswith('0.1.T 100.00: a fight begins: the window is not up,') and '1 point(s)' in lg[0] and 'guarded itself' in lg[0] and 'its place BOTTOMLEFT 18.0 150.0' in lg[0]
      and "the key's button made and wrapped" in lg[0] and 'the talents command is on N;' in lg[0] and lg[0].endswith('that key now does: CLICK MeniscusTalentsKey:LeftButton'), lg[:1])
check('9c then the click as it arrives, the window as it shows with who asked for it, and where it stands after the click against what was asked for',
      len(lg) >= 4 and lg[1].endswith('the key: a click arrives (LeftButton, the release); the window is not up')
      and 'the window shows in a fight: up,' in lg[2] and 'the first TOP to TOP of UIParent by 0.0 -41.0' in lg[2]
      and lg[2].endswith("asked by: UIParentPanelManager.lua:1234 ShowUIPanel < PlayerSpellsUtil.lua:131 < SecureTemplates.lua:562 handler")
      and 'the key: after the click the window is up, left 18.0 bottom 150.0' in lg[3] and lg[3].endswith('asked for: BOTTOMLEFT 18.0 150.0'), lg[1:4])
check('9d and where it stands a frame and half a second on', len(lg) == 6 and 'a frame after it showed: up, left 18.0 bottom 150.0' in lg[4] and 'half a second after it showed: up, left 18.0' in lg[5], lg[4:])
rt.execute('press("N")')
lg = log(rt)
check('9e pressed again: the click, the window hiding, and that it is not up after', len(lg) == 9 and lg[6].endswith('a click arrives (LeftButton, the release); the window is up')
      and lg[7].endswith('the window hides in a fight') and lg[8].endswith('the key: after the click the window is not up'), lg[6:])
rt.execute('fight(false) press("N") press("N") click(MARK) click(MARK) fight(true) fight(false) fight(true) fight(false)')
check('9f out of a fight nothing is written, and fights with no talents in them leave no line', len(log(rt)) == 9, log(rt)[9:])
rt.execute('fight(true) micro()')
lg = log(rt)
check('9g the micro menu\'s own button in a fight: the fight\'s line and the showing, with no click of ours between', len(lg) == 13 and 'a fight begins' in lg[9] and 'the window shows in a fight' in lg[10]
      and not any('a click arrives' in l for l in lg[9:]), lg[9:])
rt = world(pre='KEYS = {}')
rt.execute('fight(true) press("N")')
lg = log(rt)
check('9h the talents command on no key: said, and the press is the game\'s own, with no click of ours', len(lg) >= 2 and 'the talents command is on NO key; that key now does: not asked' in lg[0]
      and 'the window shows in a fight' in lg[1] and not any('a click arrives' in l for l in lg) and rt.eval('at(TAL)') == MID, lg[:2])
rt = world(pre='WRAPS_REFUSED = true')
rt.execute('fight(true) press("N")')
lg = log(rt)
check('9i a button that could not be wrapped says so in the fight\'s line, and its click and where the window then stands are still written',
      "the key's button made, NOT wrapped" in lg[0] and any('a click arrives' in l for l in lg) and any('after the click the window is up' in l and 'the first TOP to TOP' in l for l in lg), lg)
rt = world(pre='SecureHandlerWrapScript = nil')
check('9j a game with no wrapping at all: the button is made, and the reason is on record (it used to be a silent no)', rt.eval('MARK ~= nil') is True and rt.eval('notes("the mark: not wrapped (the game has no wrapping of a script)")') == 1, dict(rt.eval('MinimalUIDB.talentseat') or {}))
rt = world()
rt.execute('fight(true) for i = 1, 30 do press("N") end')
check('9k the last forty lines are kept, the newest last', len(log(rt)) == 40 and log(rt)[-1].endswith('after the click the window is not up') or 'after it showed' in log(rt)[-1], (len(log(rt)), log(rt)[-1:]))
rt = world()
rt.execute('TAL.GetLeft = function() error("no") end fight(true) press("N")')
check('9l a place that can\'t be read costs the words, not the click', rt.eval('TAL.shown') is True and any("its place can't be read" in l for l in log(rt)) and clean(rt), log(rt)[:2])
rt = world(pre='debugstack = nil GetBindingAction = nil')
rt.execute('fight(true) press("N")')
check('9m a game that will not say who asked, or what a key does: said so, nothing breaks', any('asked by: not known here' in l for l in log(rt)) and 'that key now does: not asked' in log(rt)[0] and rt.eval('at(TAL)') == LEFT, log(rt)[:3])

rt = world()
rt.execute('fight(true) fight(false) MinimalUIDB.spellswinOld = true fight(true) click(MARK)')
check('9n a fight\'s unwritten first line is not carried into a later fight that was not made ready', len(log(rt)) >= 1 and 'a fight begins' not in log(rt)[0] and 'the mark: a click arrives' in log(rt)[0], log(rt)[:2])

print('\n%d checks, %d failed' % (len(RES), len(RES) - sum(RES)))
sys.exit(0 if all(RES) else 1)
