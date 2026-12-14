"""The "x" that empties a search field (Theme.lua, 'A search field's "x"': ns.SearchX, ns.SearchClear).

The player: "there needs to be an "x" to clear search fields for any of our search fields anywhere, including
bestiary". The block is run as it stands against a stand-in text field that keeps its scripts and hooks apart, as
the game does, with a field scripted the way our six are.

    PYTHONPATH=<folder with lupa> python dist/tests/search_clear.py [addon folder]
"""
import io, os, re, sys
from lupa import lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..')


def src(name):
    return io.open(os.path.join(ADDON, name), encoding='utf-8').read()


THEME = src('Theme.lua')
A, B = '-- ── A search field\'s "x"', '-- ── end of a search field\'s "x"'
BLOCK = THEME[THEME.index(A):THEME.index(B)] if A in THEME else ''
# The file's own beginning, run as it stands before the block (0.1.948): the block is given the names
# Theme.lua really has, and no others. The stand-in of before made a global T, the name the other files give
# the theme; Theme.lua has none, so in the game the mark's first painting raised and the test never knew.
HEAD_END = 'ns.Theme = Theme\n'
HEAD = THEME[:THEME.index(HEAD_END) + len(HEAD_END)] if HEAD_END in THEME else ''

WORLD = r'''
MinimalUIDB = {}
ns = {}
MADE, NO_FRAMES = {}, false
local W = {}
W.__index = W
function W:SetSize(w, h) self.w, self.h = w, h end
function W:GetHeight() return self.h or 22 end
function W:SetPoint(...) self.pt = { ... } end
function W:SetFrameLevel(n) self.level = n end
function W:GetFrameLevel() return self.level or 1 end
function W:SetShown(v) self.shown = v and true or false end
function W:Show() self:SetShown(true) end
function W:Hide() self:SetShown(false) end
function W:IsShown() return self.shown end
function W:SetTexture(t) self.tex = t end
function W:SetVertexColor(r, g, b, a) self.col = { r, g, b, a } end
function W:CreateTexture() local t = setmetatable({ shown = true }, W) return t end
function W:SetScript(s, fn) self.scripts[s] = fn; self.hooks[s] = nil end
function W:HookScript(s, fn) self.hooks[s] = self.hooks[s] or {}; table.insert(self.hooks[s], fn) end
function W:Fire(s, ...)
    if self.scripts[s] then self.scripts[s](self, ...) end
    for _, fn in ipairs(self.hooks[s] or {}) do fn(self, ...) end
end
function W:GetText() return self.text end
function W:SetText(t) local was = self.text; self.text = t; if was ~= t then self:Fire("OnTextChanged") end end
function W:HasFocus() return self.focus == true end
function W:SetFocus() if not self.focus then self.focus = true; self:Fire("OnEditFocusGained") end end
function W:ClearFocus() if self.focus then self.focus = false; self:Fire("OnEditFocusLost") end end
function W:SetTextInsets(l, r, t, b) self.insets = { l, r, t, b } end
function W:GetTextInsets() if self.noInsets then error("no") end local i = self.insets or { 0, 0, 0, 0 } return i[1], i[2], i[3], i[4] end
function CreateFrame(kind, name, parent)
    if NO_FRAMES then error("no frames here") end
    local f = setmetatable({ kind = kind, parent = parent, shown = true, scripts = {}, hooks = {}, text = "" }, W)
    MADE[#MADE + 1] = f
    return f
end
-- a search field as our windows make one (Bags.lua's, to the line)
function field()
    local box = CreateFrame("EditBox")
    box:SetSize(130, 22)
    box:SetTextInsets(10, 10, 0, 0)
    box.hint = { shown = true }
    box:SetScript("OnEscapePressed", function(self) self:SetText(""); self:ClearFocus() end)
    box:SetScript("OnTextChanged", function(self)
        local t = self:GetText() or ""
        self.hint.shown = (t == "" and not self:HasFocus())
        self.query = t:lower()
        self.asked = (self.asked or 0) + 1
    end)
    box:SetScript("OnEditFocusGained", function(self) self.hint.shown = false end)
    box:SetScript("OnEditFocusLost", function(self) self.hint.shown = ((self:GetText() or "") == "") end)
    return box
end
function typed(box, t) box:SetFocus(); box:SetText(t) end
ns.CreateFrame = CreateFrame
function run(src)
    local f, e = loadstring(src, "Theme.lua")
    if not f then error(e) end
    f("Meniscus", ns)
end
'''
RES = []


def check(what, ok, got=None):
    RES.append(bool(ok))
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok else '   got: %r' % (got,)))


def world():
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(WORLD)
    rt.globals().run(HEAD + BLOCK)
    return rt


check('0 the block is in Theme.lua', BLOCK != '')
check('0b and so is the file\'s beginning, which gives the theme its name here', HEAD != '' and 'local Theme = {' in HEAD)
check('0c the block reads the theme by this file\'s name for it, never by the other files\' T', 'Theme.text' in BLOCK and not re.search(r'(?<![\w.])T\.', BLOCK))
rt = world()
rt.execute('BOX = field(); X = ns.SearchX.Add(BOX)')
check('1a an empty field: the mark is made, and not shown', rt.eval('X ~= nil and X.kind == "Button" and X.parent == BOX') and rt.eval('X:IsShown()') is False)
check('1b at the field\'s right end, with a hit box larger than the mark', rt.eval('X.pt[1] == "RIGHT" and X.pt[2] == BOX and X.pt[3] == "RIGHT" and X.pt[4] < 0')
      and rt.eval('X.w') > rt.eval('X.tex.w') and rt.eval('X.w') <= 22, rt.eval('X.w'))
check('1c our own picture, dim at rest', rt.eval('X.tex.tex') == 'Interface/AddOns/Meniscus/Media/micro_clear.tga' and rt.eval('X.tex.col[1]') == 0.60
      and os.path.exists(os.path.join(ADDON, 'Media', 'micro_clear.tga')))
check('1d the typed words end short of it; the left margin is the field\'s own', rt.eval('BOX.insets[1]') == 10 and rt.eval('BOX.insets[2]') >= rt.eval('X.w') - rt.eval('X.pt[4]'), rt.eval('BOX.insets[2]'))
rt.execute('typed(BOX, "Silk")')
check('2a something typed: the mark shows', rt.eval('X:IsShown()') is True)
check('2b and the field\'s own search ran, as before', rt.eval('BOX.query') == 'silk' and rt.eval('BOX.asked') == 1)
rt.execute('X.scripts.OnEnter(X)')
check('2c pointed at: light', rt.eval('X.tex.col[1]') == 0.92, rt.eval('X.tex.col[1]'))
rt.execute('X.scripts.OnClick(X)')
check('3a CLICKED: the field is empty', rt.eval('BOX:GetText()') == '')
check('3b the field\'s own search heard the empty text (the list is whole again)', rt.eval('BOX.query') == '' and rt.eval('BOX.asked') == 2, rt.eval('BOX.asked'))
check('3c the cursor stays in the field (the player: "keep the cursor in the box"), so the hint stays away', rt.eval('BOX:HasFocus()') is True and rt.eval('BOX.hint.shown') is False)
check('3d the mark is gone, and dim for its next showing', rt.eval('X:IsShown()') is False and rt.eval('X.tex.col[1]') == 0.60)
rt.execute('X.scripts.OnEnter(X); X.scripts.OnLeave(X)')
check('3e pointed at and left: dim', rt.eval('X.tex.col[1]') == 0.60)
rt.execute('typed(BOX, "wool"); BOX:ClearFocus(); G = 0; BOX:HookScript("OnEditFocusGained", function() G = G + 1 end); X.scripts.OnClick(X)')
check('3f clicked in a field that had let go of the keyboard (after Enter): emptied, and the cursor is put in it, once',
      rt.eval('BOX:GetText()') == '' and rt.eval('BOX:HasFocus()') is True and rt.eval('G') == 1 and rt.eval('BOX.hint.shown') is False, rt.eval('G'))
rt.execute('typed(BOX, "silk"); BOX:Fire("OnEscapePressed")')
check('3g Escape still empties the field and lets go, with the hint back', rt.eval('BOX:GetText()') == '' and rt.eval('BOX:HasFocus()') is False and rt.eval('BOX.hint.shown') is True)
rt.execute('BOX:SetText("ore")')
check('4a text put there by code, not typed: the mark shows all the same', rt.eval('X:IsShown()') is True)
rt.execute('BOX:Fire("OnEscapePressed")')
check('4b emptied by Escape: gone', rt.eval('X:IsShown()') is False)
rt.execute('BOX:SetText("   ")')
check('4c blanks are something typed', rt.eval('X:IsShown()') is True)
rt.execute('BOX:SetText("")')
rt.execute('N = #MADE; X2 = ns.SearchX.Add(BOX); H = #BOX.hooks.OnTextChanged')
check('5a asked for twice: the same mark, nothing made, nothing hooked again', rt.eval('X2 == X') and rt.eval('#MADE == N') and rt.eval('H') == 1, rt.eval('H'))
rt.execute('BOX:SetFrameLevel(40); BOX:SetText("a")')
check('5b the field lifted onto a band afterwards: the mark is over it at the next look', rt.eval('X.level') == 42, rt.eval('X.level'))
rt.execute('BOX.text = ""; BOX:Fire("OnShow")')
check('5c the field shown again with other text than when it went: looked at', rt.eval('X:IsShown()') is False)

# odd fields
rt = world()
rt.execute('BOX = field(); BOX.GetTextInsets = nil; X = ns.SearchX.Add(BOX)')
check('6a a field that can\'t say its margins: the usual left one', rt.eval('X ~= nil') and rt.eval('BOX.insets[1]') == 10)
rt = world()
rt.execute('BOX = field(); BOX.noInsets = true; X = ns.SearchX.Add(BOX)')
check('6b one that raises when asked: the same, no fault', rt.eval('X ~= nil') and rt.eval('BOX.insets[1]') == 10)
rt = world()
rt.execute('BOX = field(); BOX:SetTextInsets(14, 10, 2, 3); X = ns.SearchX.Add(BOX)')
check('6c other margins are kept but the right one', rt.eval('BOX.insets[1]') == 14 and rt.eval('BOX.insets[3]') == 2 and rt.eval('BOX.insets[4]') == 3)
rt = world()
rt.execute('BOX = field(); BOX:SetText("x"); X = ns.SearchX.Add(BOX)')
check('6d a field with text in it already: shown from the start', rt.eval('X:IsShown()') is True)
rt = world()
rt.execute('BOX = field(); NO_FRAMES = true; OK, X = pcall(ns.SearchX.Add, BOX)')
check('7a a game that will not make the mark: no fault reaches the window, nothing returned', rt.eval('OK') is True and rt.eval('X') is None)
check('7b and it is on record', 'no frames here' in (rt.eval('MinimalUIDB.searchx') or ''), rt.eval('MinimalUIDB.searchx'))
check('7c the field is as it was', rt.eval('BOX.insets[2]') == 10 and rt.eval('BOX.clearX') is None and rt.eval('BOX.hooks.OnTextChanged') is None)
rt = world()
rt.execute('BOX = field(); BOX.SetTextInsets = function() error("no margins to set") end; N = #MADE; OK, X = pcall(ns.SearchX.Add, BOX)')
check('7e a fault AFTER the button is made (as seen in game on 0.1.947): on record, and no half-made mark is left showing',
      rt.eval('OK') is True and rt.eval('X') is None and 'no margins' in (rt.eval('MinimalUIDB.searchx') or '')
      and rt.eval('#MADE == N + 1 and MADE[#MADE].kind == "Button" and MADE[#MADE].shown == false'), rt.eval('MinimalUIDB.searchx'))
rt.execute('OK2, X3 = pcall(ns.SearchX.Add, nil)')
check('7d no field: nothing, no fault', rt.eval('OK2') is True and rt.eval('X3') is None)

# every search field of ours has one, asked for after the field's own scripts are set
for name in ('Bags.lua', 'Bank.lua', 'Bestiary.lua', 'Panel.lua', 'Professions.lua', 'Spellbook.lua'):
    s = src(name)
    calls = [m.start() for m in re.finditer(r'if ns\.SearchX then ns\.SearchX\.Add\(box\) end', s)]
    made = s.find('local box = CreateFrame("EditBox"')
    later = re.search(r'(?<![\w.])box:SetScript\(', s[calls[0]:]) if calls else True
    check('8 %s: its search field has the mark, asked for once, after the field\'s scripts' % name,
          len(calls) == 1 and 0 <= made < calls[0] and 'box:SetScript("OnTextChanged"' in s[made:calls[0]] and not later, (len(calls), bool(later)))
others = [n for n in sorted(os.listdir(ADDON)) if n.endswith('.lua') and re.search(r'CreateFrame\("EditBox"', src(n))]
check('8z and no other file makes a text field with a search in it (Mail and Dialogs: fields to write in)',
      set(others) - {'Bags.lua', 'Bank.lua', 'Bestiary.lua', 'Panel.lua', 'Professions.lua', 'Spellbook.lua'} <= {'Mail.lua', 'Dialogs.lua', 'Arena.lua'}, others)

print('\n%d checks, %d failed' % (len(RES), len(RES) - sum(RES)))
sys.exit(0 if all(RES) else 1)
