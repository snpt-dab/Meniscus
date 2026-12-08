"""The focus frame's mark, and the attack power emblem (0.1.857).

Asked for: "a pip icon to the right (3oclock) position of the focus frame
unit portrait with something like an eye or another 'focus'-related concept,
with a tooltip of 'Focused Unit' or similar". And seen in a comparison:
"+16 Attack Power" in words alone, out of the column of emblems.

Part 1 runs the real `UF:CreateFocusMark` (UnitFrames.lua) against a stand-in
that keeps what a frame was told. Part 2 runs the real emblem list out of
Theme.lua, with the game's names for the stats and without them.

    PYTHONPATH=<folder with lupa> python dist/tests/focus_mark.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
UFS = io.open(os.path.join(ADDON, 'UnitFrames.lua'), encoding='utf-8').read()
THEME = io.open(os.path.join(ADDON, 'Theme.lua'), encoding='utf-8').read()
HOME = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')  # pictures and their drawing: always the addon's own
ICONS = io.open(os.path.join(HOME, 'dist', 'icons.py'), encoding='utf-8').read()


def cut(src, a, b):
    i = src.index(a)
    return src[i:src.index(b, i)]


MARK = cut(UFS, "-- ── The focus frame's mark", 'function UF:CreateRestIndicator()')

n, fails = [0], []


def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' | got ' + str(got)))


HEAD = r'''
MADE = {}
local function widget(kind, parent)
  local o = { kind = kind, parent = parent, scripts = {}, kids = {}, masks = {} }
  function o:SetSize(w, h) self.w, self.h = w, h end
  function o:GetWidth() return self.w end
  function o:SetPoint(p, rel, rp, x, y)
    if type(rel) == "number" then x, y, rel, rp = rel, rp, nil, nil end
    self.point = { p = p, rel = rel, rp = rp, x = x or 0, y = y or 0 }
  end
  function o:SetAllPoints() self.all = true end
  function o:SetFrameLevel(l) self.level = l end
  function o:GetFrameLevel() return self.level or 1 end
  function o:CreateTexture(name, layer) local t = widget("Texture", self) t.layer = layer self.kids[#self.kids + 1] = t return t end
  function o:CreateMaskTexture() return widget("Mask", self) end
  function o:SetTexture(t) self.tex = t end
  function o:SetColorTexture(r, g, b, a) self.col = { r, g, b, a } end
  function o:SetVertexColor(r, g, b, a) self.tint = { r, g, b, a } end
  function o:AddMaskTexture(m) self.masks[#self.masks + 1] = m end
  function o:EnableMouse(on) self.mouse = on end
  function o:SetScript(what, fn) self.scripts[what] = fn end
  if CLICKS ~= "none" then
    function o:SetMouseClickEnabled(on)
      if CLICKS == "refused" then error("not here") end
      self.clicks = on
    end
  end
  return o
end
function CreateFrame(kind, name, parent) local o = widget(kind, parent) MADE[#MADE + 1] = o return o end
TIP = { lines = {} }
GameTooltip = {}
function GameTooltip:SetOwner(o, a) TIP.owner, TIP.anchor, TIP.lines, TIP.shown = o, a, {}, false end
function GameTooltip:SetText(s) TIP.lines[1] = s end
function GameTooltip:AddLine(s) TIP.lines[#TIP.lines + 1] = s end
function GameTooltip:Show() TIP.shown = true end
function GameTooltip:Hide() TIP.shown = false end
T = { border = { 0.3, 0.3, 0.34, 1 }, accent = { 0.47, 0.67, 1.0 } }
MEDIA = "Interface/AddOns/Meniscus/Media/"
MASKS = 0
function newMask(parent, d) MASKS = MASKS + 1 return { d = d } end
AV = widget("Frame") AV:SetSize(40, 40) AV:SetFrameLevel(7)
UF = { focus = { avatar = AV, avatarSide = "RIGHT" } }
'''


def game(clicks='taken', src=MARK):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.globals().CLICKS = clicks
    lua.execute(HEAD)
    lua.globals().SRC = src
    lua.execute('assert(loadstring(SRC, "UnitFrames.lua"))()')
    return lua


# ── 1. the mark ─────────────────────────────────────────────────────────────
lua = game()
lua.execute('UF:CreateFocusMark() M = UF.focus.focusMark')
check('made, and kept on the focus frame', lua.eval('M ~= nil and #MADE') == 1, lua.eval('#MADE'))
check('the portrait\'s child: there whenever the focus frame is', lua.eval('M.parent == AV'))
check('at three o\'clock: on the portrait\'s rim to the right of its middle, level with it',
      lua.eval('M.point.p') == 'CENTER' and lua.eval('M.point.rel == AV') and lua.eval('M.point.rp') == 'CENTER'
      and lua.eval('M.point.x') == 20 and lua.eval('M.point.y') == 0, (lua.eval('M.point.x'), lua.eval('M.point.y')))
check('the bubble of the other marks: about a third of the portrait across', lua.eval('M.w') == 14 and lua.eval('M.h') == 14, lua.eval('M.w'))
check('over the portrait and its other badges', lua.eval('M.level') == 19, lua.eval('M.level'))
check('round: ring and fill each cut by a circle', lua.eval('MASKS') == 2 and lua.eval('#M.kids[1].masks') == 1 and lua.eval('#M.kids[2].masks') == 1)
tex = lua.eval('M.icon.tex')
check('the eye, a picture of ours that is there', tex == 'Interface/AddOns/Meniscus/Media/micro_focus.tga'
      and os.path.isfile(os.path.join(HOME, 'Media', 'micro_focus.tga')), tex)
check('... and drawn by dist/icons.py', "I['focus']" in ICONS)
check('the eye inside the bubble, in the accent colour', lua.eval('M.icon.w') == 10 and lua.eval('M.icon.tint[1]') == 0.47
      and lua.eval('M.icon.tint[3]') == 1.0 and lua.eval('M.icon.layer') == 'OVERLAY', lua.eval('M.icon.w'))
check('it takes the mouse being there, and no clicks', lua.eval('M.mouse') is True and lua.eval('M.clicks') is False,
      (lua.eval('M.mouse'), lua.eval('M.clicks')))
lua.execute('M.scripts.OnEnter(M)')
check('under the mouse: "Focused unit", shown beside the mark', lua.eval('TIP.lines[1]') == 'Focused unit' and lua.eval('TIP.shown') is True
      and lua.eval('TIP.owner == M') and lua.eval('TIP.anchor') == 'ANCHOR_RIGHT', lua.eval('TIP.lines[1]'))
check('... with a line saying what that is', lua.eval('#TIP.lines') == 2 and 'focus' in lua.eval('TIP.lines[2]'), lua.eval('TIP.lines[2]'))
lua.execute('M.scripts.OnLeave(M)')
check('the mouse gone: the tooltip gone', lua.eval('TIP.shown') is False)
lua.execute('UF:CreateFocusMark()')
check('asked for again: still one mark', lua.eval('#MADE') == 1 and lua.eval('UF.focus.focusMark == M'))
# a larger portrait
lua = game()
lua.execute('AV:SetSize(64, 64) UF:CreateFocusMark() M = UF.focus.focusMark')
check('a larger portrait: still on its rim, the bubble larger with it', lua.eval('M.point.x') == 32 and lua.eval('M.w') == 22, (lua.eval('M.point.x'), lua.eval('M.w')))
# games that differ
for clicks in ('none', 'refused'):
    lua = game(clicks)
    lua.execute('OK, ERR = pcall(UF.CreateFocusMark, UF)')
    check('a game where clicks can\'t be let through (%s): the mark all the same, with its tooltip' % clicks,
          lua.eval('OK') is True and lua.eval('UF.focus.focusMark ~= nil') and lua.eval('UF.focus.focusMark.scripts.OnEnter ~= nil'), lua.eval('ERR'))
lua = game()
lua.execute('UF.focus = nil OK = pcall(UF.CreateFocusMark, UF)')
check('no focus frame: nothing made, nothing raised', lua.eval('OK') is True and lua.eval('#MADE') == 0)
i = UFS.index('pcall(self.CreateLeaderMarks, self)')
check('made with the other marks as the frames are built', UFS[i:i + 120].count('pcall(self.CreateFocusMark, self)') == 1)

# ── 2. the attack power emblem ──────────────────────────────────────────────
EMB = cut(THEME, 'local STAT_WORDS = {', '-- Pings:')
NAMES = r'''
ITEM_MOD_STRENGTH_SHORT, ITEM_MOD_AGILITY_SHORT, ITEM_MOD_STAMINA_SHORT = "Strength", "Agility", "Stamina"
ITEM_MOD_INTELLECT_SHORT, ITEM_MOD_SPIRIT_SHORT, RESISTANCE0_NAME = "Intellect", "Spirit", "Armor"
ITEM_MOD_ATTACK_POWER_SHORT, ITEM_MOD_RANGED_ATTACK_POWER_SHORT = "Attack Power", "Ranged Attack Power"
ITEM_MOD_DAMAGE_PER_SECOND_SHORT, ITEM_MOD_SPELL_POWER_SHORT = "Damage Per Second", "Spell Power"
'''


def theme(names=True, src=EMB):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute('ns = {} function wipe(t) for k in pairs(t) do t[k] = nil end end')
    if names:
        lua.execute(NAMES)
    lua.globals().SRC = src + '\nMARKS = STAT_MARK CANON = canon\n'
    lua.execute('assert(loadstring(SRC, "Theme.lua"))()')
    return lua


AP = 'Interface/AddOns/Meniscus/Media/micro_stat_ap.tga'
for names in (True, False):
    how = 'by the game\'s name for it' if names else 'by its English words, the game\'s name missing'
    lua = theme(names)
    f, r, g, b = lua.eval('ns.StatMarkParts("Attack Power")') or (None, None, None, None)
    check('attack power has an emblem (%s)' % how, f == AP and r == 0.95, f)
    mk = lua.eval('ns.StatMarkByName("Attack Power", 14, 2)')
    check('... as markup in a line of text too (%s)' % how, bool(mk) and 'micro_stat_ap.tga:14:14:0:2' in mk and mk.endswith(':242:84:91|t'), mk)
    f2 = lua.eval('(ns.StatMarkParts("Ranged Attack Power"))')
    check('ranged attack power is the bow, not the swords (%s)' % how, f2 == 'Interface/AddOns/Meniscus/Media/micro_stat_ranged.tga', f2)
    check('written in any case (%s)' % how, lua.eval('(ns.StatMarkParts("attack power"))') == AP and lua.eval('(ns.StatMarkParts("ATTACK POWER"))') == AP)
    f3 = lua.eval('(ns.StatMarkParts("Stamina"))')
    check('the others are what they were (%s)' % how, f3 == 'Interface/AddOns/Meniscus/Media/micro_stat_sta.tga'
          and lua.eval('(ns.StatMarkParts("Armor"))') == 'Interface/AddOns/Meniscus/Media/micro_stat_defense.tga', f3)
    check('a stat with no emblem still has none (%s)' % how, lua.eval('ns.StatMarkParts("Bananas")') is None
          and lua.eval('ns.StatMarkParts("Power")') is None and lua.eval('ns.StatMarkByName("Attack")') is None)
    # (0.1.895) seen in a comparison in words alone: "+19 Spell Healing", "+6 Spell Damage"
    fh, rh, gh, bh = lua.eval('ns.StatMarkParts("Spell Healing")') or (None, 0, 0, 0)
    check('spell healing has an emblem of its own, green (%s)' % how, fh == 'Interface/AddOns/Meniscus/Media/micro_stat_heal.tga' and gh > rh and gh > bh, fh)
    fd = lua.eval('(ns.StatMarkParts("Spell Damage"))')
    check('spell damage is the wand (%s)' % how, fd == 'Interface/AddOns/Meniscus/Media/micro_stat_spell.tga', fd)
    check('... neither taken for a school\'s damage, nor half a name for either (%s)' % how,
          lua.eval('(ns.StatMarkParts("Fire Damage"))') == 'Interface/AddOns/Meniscus/Media/micro_stat_fire_dmg.tga'
          and lua.eval('ns.StatMarkParts("Healing")') is None and lua.eval('ns.StatMarkParts("Spell")') is None and lua.eval('ns.StatMarkParts("Damage")') is None)
    mh = lua.eval('ns.StatMarkByName("spell healing", 14, 2)')
    check('... as markup in a line the game wrote (%s)' % how, bool(mh) and 'micro_stat_heal.tga:14:14:0:2' in mh, mh)
lua = theme()
lua.execute('ITEM_MOD_SPELL_HEALING_DONE_SHORT, ITEM_MOD_SPELL_DAMAGE_DONE_SHORT = "Spell Healing", "Spell Damage"')
mk1 = lua.eval('ns.StatMark(CANON("ITEM_MOD_SPELL_HEALING_DONE_SHORT"), 14, 0)')
mk2 = lua.eval('ns.StatMark(CANON("ITEM_MOD_SPELL_DAMAGE_DONE_SHORT"), 14, 0)')
check('whatever the game names the stat, one whose label reads "Spell Healing" gets the emblem', bool(mk1) and 'micro_stat_heal.tga' in mk1, mk1)
check('... and "Spell Damage" the wand', bool(mk2) and 'micro_stat_spell.tga' in mk2, mk2)
lua = theme()
missing = [m[1] for m in lua.eval('MARKS').values() if not os.path.isfile(os.path.join(HOME, 'Media', 'micro_%s.tga' % m[1]))]
check('every emblem in the list is a picture that is there', not missing, missing)
check('the swords are drawn by dist/icons.py', "I['stat_ap']" in ICONS)
ap = open(os.path.join(HOME, 'Media', 'micro_stat_ap.tga'), 'rb').read()
ml = open(os.path.join(HOME, 'Media', 'micro_stat_melee.tga'), 'rb').read()
check('... and are not the one sword of damage per second over again', ap != ml and len(ap) > 18)
check('by its key', lua.eval('ns.StatMark("ITEM_MOD_ATTACK_POWER_SHORT")') is not None and 'micro_stat_ap' in lua.eval('ns.StatMark("ITEM_MOD_ATTACK_POWER_SHORT")'))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
