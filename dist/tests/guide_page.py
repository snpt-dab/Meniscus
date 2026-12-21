"""The guide: what it says (Guide.lua) and its page in the settings window (Panel.lua).

Asked for 2026-12-02: "let's create a tutorial page for the addon to explain
terms, functionality, features, etc, to be part of /men".

Part 1 reads what the guide says and holds it to the addon as it is: every
emblem a card names is a file in Media, every settings page it offers is a
page of the window, every command it names is a command the addon has. A
card that names something taken out fails here.

Part 2 loads Panel.lua WHOLE against a stand-in for the game (with the
addon's own dropdown out of Theme.lua), opens the settings window and walks
the guide: where a new install lands, every topic laid out (nothing over
anything, everything inside its card), the pool of cards, scrolling, Next,
the pill to a settings page, a command put in the chat box, /men guide
<word>, and the window still opening when the guide is missing or broken.

    PYTHONPATH=<pylib> python dist/tests/guide_page.py [addon folder]
"""
import glob, io, os, re, sys
from lupa import lua51 as L

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
ADDON = sys.argv[1] if len(sys.argv) > 1 else HERE
def src(name):
    p = os.path.join(ADDON, name)
    if not os.path.exists(p): p = os.path.join(HERE, name)
    return io.open(p, encoding='utf-8').read()
PANEL, GUIDE, THEME, TOC = src('Panel.lua'), src('Guide.lua'), src('Theme.lua'), src('Meniscus.toc')

n, fails = [0], []
def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' ' + str(got)))

HEAD = r'''
PRINTED, CHATTED, FRAMES, STRINGS = {}, {}, {}, {}
local function noop() end
function widget(parent, kind)
  local w = { parent = parent, kind = kind, shown = true, scripts = {}, w = 0, h = 0, points = {} }
  local function fire(self, s) if self.scripts[s] then self.scripts[s](self) end end
  function w:Show() local was = self.shown self.shown = true if not was then fire(self, "OnShow") end end
  function w:Hide() local was = self.shown self.shown = false if was then fire(self, "OnHide") end end
  function w:SetShown(s) if s then self:Show() else self:Hide() end end
  function w:IsShown() return self.shown end
  function w:IsVisible() local f = self while f do if not f.shown then return false end f = f.parent end return true end
  function w:SetScript(s, f) self.scripts[s] = f end
  function w:HookScript(s, f)
    local old = self.scripts[s]
    self.scripts[s] = old and function(...) old(...) f(...) end or f
  end
  function w:SetSize(a, b) self.w, self.h = a, b end
  function w:SetWidth(a) self.w = a end
  function w:SetHeight(a) self.h = a end
  function w:GetWidth() return self.w end
  function w:GetHeight() return self.h end
  function w:SetText(t) self.text = t if self.kind == "EditBox" then fire(self, "OnTextChanged") end end
  function w:GetText() return self.text end
  function w:SetTexture(t) self.tex = t end
  function w:SetTextColor(r, g, b) self.color = { r, g, b } end
  function w:SetWordWrap(v) self.wrap = v end
  function w:SetSpacing(s) self.spacing = s end
  -- letters about half as wide as they are tall; a wrapped string is as tall as its lines
  function w:GetStringWidth() return #(self.text or "") * (self.size or 11) * 0.55 end
  function w:GetStringHeight()
    local lines = 1
    if self.wrap and self.w > 0 then lines = math.max(1, math.ceil(self:GetStringWidth() / self.w)) end
    return lines * ((self.size or 11) + 1) + (lines - 1) * (self.spacing or 0)
  end
  function w:ClearAllPoints() self.points = {} end
  function w:SetPoint(p, a, b, c, d)
    local pt
    if type(a) == "number" or a == nil then pt = { p = p, rel = self.parent, rp = p, x = a or 0, y = b or 0 }
    else pt = { p = p, rel = a, rp = b or p, x = c or 0, y = d or 0 } end
    self.points[#self.points + 1] = pt
  end
  function w:CreateTexture() return widget(self, "Texture") end
  function w:CreateFontString() local s = widget(self, "FontString") STRINGS[#STRINGS + 1] = s return s end
  function w:CreateMaskTexture() return widget(self, "Mask") end
  function w:CreateLine() return widget(self, "Line") end
  function w:GetParent() return self.parent end
  function w:SetFrameLevel(l) self.level = l end
  function w:GetFrameLevel() return self.level or 1 end
  return setmetatable(w, { __index = function(_, k) if type(k) == "string" and k:match("^%u") then return noop end end })
end
function CreateFrame(kind, name, parent)
  local w = widget(parent, kind)
  FRAMES[#FRAMES + 1] = w
  if name then _G[name] = w end
  return w
end
UIParent = widget()
UISpecialFrames = {}
PILL_OFF, PILL_HOVER = { 0.15, 0.15, 0.17, 1 }, { 0.21, 0.21, 0.24, 1 }
MEDIA = "M/"
Theme = { border = { 0.2, 0.2, 0.23, 1 }, accent = { 0.31, 0.76, 0.97, 1 }, text = { 0.92, 0.92, 0.94, 1 }, textDim = { 0.6, 0.6, 0.65, 1 } }
ns = { commands = {}, modules = {}, Theme = Theme, CreateFrame = CreateFrame, db = {}, profile = {} }
function ns:SetFont(fs, size) fs.size = size end
function ns:Print(s) PRINTED[#PRINTED + 1] = s end
function ns:NewModule() return {} end
function ns.RoundedRect() return noop end
function ns.EasePaint(_, paint) return paint end
-- (the shared pill, as far as the guide uses it: a label, a width from it, a click)
function ns.Pill(parent, label, onClick, opts)
  local b = CreateFrame("Button", nil, parent)
  b.pill = true
  b.h = opts and opts.h or 22
  b.fs = b:CreateFontString()
  b.fs.size = opts and opts.font or 11
  b.pad = opts and opts.pad or 24
  function b:SetLabel(l) self.fs.text = l self.w = math.max(self.fs:GetStringWidth() + self.pad, 44) end
  b.scripts.OnClick = onClick
  b:SetLabel(label or "")
  return b
end
ChatFrameUtil = { OpenChat = function(t) CHATTED[#CHATTED + 1] = t end }
MinimalUIDB = {}
'''
DROPDOWN = THEME[THEME.index('-- ── Dropdown (shared, 0.1.818)'):THEME.index('-- ── end of the dropdown')]

def world(guide=True, breakit=None, saved=''):
    """A fresh game: the stand-in, the dropdown, the guide's words (or not), the settings window's file."""
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(HEAD)
    lua.execute(DROPDOWN)
    load = lua.eval('function(s, name) local f, e = loadstring(s, name) if not f then error(e) end f("Meniscus", ns) end')
    if guide: load(GUIDE, 'Guide.lua')
    if saved: lua.execute(saved)
    if breakit: lua.execute(breakit)
    load(PANEL, 'Panel.lua')
    lua.execute(r'''
    function nav(key) for _, f in ipairs(FRAMES) do if f.key == key and f.text and not f.pill then return f end end end
    function guideView() for _, f in ipairs(FRAMES) do if rawget(f, "guide") then return f end end end
    function clickNav(key) local b = nav(key) b.scripts.OnClick(b) end
    function wheel(d) local c = G.clip c.scripts.OnMouseWheel(c, d) end
    function shownCards() local out = {} for _, c in ipairs(G.cards) do if c.shown then out[#out + 1] = c end end return out end
    function yOf(f) return f.points[1] and f.points[1].y or 0 end
    function xOf(f) return f.points[1] and f.points[1].x or 0 end
    function open() ns:TogglePanel(true) P = MinimalUIPanel V = guideView() G = V and V.guide end
    function close() ns:TogglePanel(false) end
    function searchBox() for _, f in ipairs(FRAMES) do if f.kind == "EditBox" then return f end end end
    ''')
    return lua

# ── Part 1: what the guide says, held to the addon ────────────────────────
lua = world()
G = lua.eval('ns.GUIDE')
topics = [G[i] for i in range(1, len(G) + 1)]
def cards(tp): return [tp.cards[i] for i in range(1, len(tp.cards) + 1)]
pages = dict(re.findall(r'\{ key = "(\w+)", title = "([^"]+)", groups', PANEL))
commands = set()
for p in glob.glob(os.path.join(HERE, '*.lua')):
    commands.update(re.findall(r'ns\.commands\.(\w+)\s*=', io.open(p, encoding='utf-8').read()))
check('the settings window has its twelve pages', len(pages) == 12, len(pages))
check('the guide has topics', len(topics) >= 10, len(topics))
keys, titles = [t.key for t in topics], [t.title for t in topics]
check('every topic has its own key', len(set(keys)) == len(keys) and all(re.fullmatch(r'[a-z]+', k) for k in keys), keys)
check('every topic has its own title', len(set(titles)) == len(titles), titles)
check('no topic is called by a settings page\'s key but "console", "frames", "bars", "combat", "bags", "windows"',
      not (set(keys) & set(pages)) - {'console', 'frames', 'bars', 'combat', 'bags', 'windows'}, set(keys) & set(pages))
linked, bad = set(), []
for tp in topics:
    cs = cards(tp)
    if len(cs) < 3: bad.append((tp.key, 'fewer than three cards'))
    seen = set()
    for c in cs:
        title, body = c[1], c[2]
        fields = [k for k in c.keys() if k not in (1, 2)]
        if not title or not body: bad.append((tp.key, title, 'no title or no words'))
        if title in seen: bad.append((tp.key, title, 'twice in one topic'))
        seen.add(title)
        if len(body or '') > 340: bad.append((tp.key, title, 'over 340 letters: %d' % len(body)))
        if any(k not in ('icon', 'cmd', 'page') for k in fields): bad.append((tp.key, title, 'unknown field', fields))
        if re.search(r'\.lua|ns\.|MinimalUI|—', (title or '') + (body or '')): bad.append((tp.key, title, 'a code name or a long dash'))
        if c.icon and not os.path.exists(os.path.join(HERE, 'Media', c.icon + '.tga')): bad.append((tp.key, title, 'no such emblem', c.icon))
        if c.page:
            linked.add(c.page)
            if c.page not in pages: bad.append((tp.key, title, 'no such settings page', c.page))
        if c.cmd:
            m = re.match(r'/men (\w+)', c.cmd)
            if not m or m.group(1) not in commands: bad.append((tp.key, title, 'no such command', c.cmd))
        if tp.list and (c.icon or c.cmd or c.page): bad.append((tp.key, title, 'a term in a list carries more than its line'))
check('every card is whole and names only what the addon has', not bad, bad[:6])
check('every settings page is spoken of by some card', linked == set(pages), set(pages) - linked)
check('one topic is the list of words', sum(1 for t in topics if t.list) == 1)
check('the game reads Guide.lua before Panel.lua', 'Guide.lua\nPanel.lua\n' in TOC)
check('/men help names the guide', '"/men guide [topic]' in PANEL)
check('guide is a command', 'guide' in commands)
typed = lua.eval('ns.GuideTyped')
check('a command with a blank to fill in is typed up to the blank', typed('/men bug <what went wrong>') == '/men bug ', typed('/men bug <what went wrong>'))
check('... with a choice, up to the choice', typed('/men bags combined | separate') == '/men bags ', typed('/men bags combined | separate'))
check('... with an optional part, without it', typed('/men guide [topic]') == '/men guide ')
check('... a plain one whole', typed('/men prof blizz') == '/men prof blizz' and typed('/men scale') == '/men scale')
topic = lua.eval('ns.GuideTopic')
def key_of(word):
    i = topic(word)
    return i and topics[i - 1].key
check('a word finds a topic by its key', key_of('bars') == 'bars' and key_of(' Combat ') == 'combat', (key_of('bars'), key_of(' Combat ')))
check('... by a word of its title', key_of('cures') == 'buffs' and key_of('upkeep') == 'upkeep', (key_of('cures'),))
check('... by a card\'s title, a topic of cards before the list of words', key_of('roster') == 'alts' and key_of('orb') == 'console', (key_of('roster'), key_of('orb')))
check('... a term only the list has', key_of('dome') == 'words', key_of('dome'))
check('... and nothing for no word or an unknown one', key_of('') is None and key_of(None) is None and key_of('zzz') is None)

# ── Part 2: the page ──────────────────────────────────────────────────────
CONTENT_W = 660 - (176 + 20) - 18
lua.execute('open()')
check('the window opens', lua.eval('P ~= nil and P.shown') is True)
check('no failure on record', lua.eval('MinimalUIDB.guidefail') is None, lua.eval('MinimalUIDB.guidefail'))
check('a new install lands on the guide', lua.eval('V ~= nil and V.shown') is True and lua.eval('P.pageTitle.text') == 'Guide', lua.eval('P.pageTitle.text'))
check('... its entry lit, no settings page lit', lua.eval('nav("guide").on') is True and not lua.eval('nav("general").on'))
check('... on the first topic', lua.eval('G.cur()') == 1 and lua.eval('G.count.text') == '1 of %d' % len(topics) and lua.eval('G.dropdown.fs.text') == topics[0].title,
      (lua.eval('G.cur()'), lua.eval('G.count.text'), lua.eval('G.dropdown.fs.text')))
check('... which is kept', lua.eval('MinimalUIDB.guideTopic') == 'start' and lua.eval('MinimalUIDB.panelPage') == 'guide')
# the sidebar: Guide, a hairline, the twelve pages, and room above the two pills at the foot
H = lua.eval('P.h')
gy = -lua.eval('yOf(nav("guide"))')
ys = [-lua.eval('yOf(nav("%s"))' % k) for k in pages]
check('the Guide entry is the first of the sidebar', all(gy + 24 < y for y in ys), (gy, ys[:2]))
check('the pages stand under each other, none on another', all(b - a >= 24 for a, b in zip(ys, ys[1:])), ys)
check('the last page ends above the pills at the foot', max(ys) + 24 <= H - (18 + 24 + 8 + 24) - 6, (max(ys) + 24, H - 74))

def layout(tp):
    """Every card of the topic showing: stacked, and everything of a card inside it."""
    out = []
    cs = cards(tp)
    shown = list(lua.eval('shownCards()').values())
    if len(shown) != len(cs): return ['%d cards up for %d' % (len(shown), len(cs))]
    y = 0
    for c, want in zip(shown, cs):
        top = -c.points[1].y
        if abs(top - y) > 0.01 and top < y: out.append((want[1], 'starts over the card before', top, y))
        if c.title.text != want[1] or c.body.text != want[2]: out.append((want[1], 'says something else'))
        if c.w != CONTENT_W or c.body.w != CONTENT_W - 24: out.append((want[1], 'width', c.w, c.body.w))
        body_end = 32 + c.body.GetStringHeight(c.body)
        foot = bool(want.cmd or want.page)
        if bool(c.icon.shown) != bool(want.icon): out.append((want[1], 'emblem'))
        if want.icon and c.icon.tex != 'Interface/AddOns/Meniscus/Media/%s.tga' % want.icon: out.append((want[1], 'emblem file', c.icon.tex))
        if bool(c.cmd.shown) != bool(want.cmd) or bool(c.link.shown) != bool(want.page): out.append((want[1], 'command or link showing wrongly'))
        if foot:
            for part, has in ((c.cmd, want.cmd), (c.link, want.page)):
                if not has: continue
                ptop = -part.points[1].y
                if ptop < body_end + 4: out.append((want[1], 'the foot runs into the words', ptop, body_end))
                if ptop + part.h > c.h - 6: out.append((want[1], 'the foot hangs out of the card', ptop + part.h, c.h))
            if want.cmd and want.page and c.cmd.w + c.link.w + 24 + 10 > CONTENT_W: out.append((want[1], 'command and link meet', c.cmd.w, c.link.w))
            if want.cmd and c.cmd.fs.text != want.cmd: out.append((want[1], 'command text'))
            if want.page and c.link.fs.text != 'Settings: ' + pages[want.page]: out.append((want[1], 'link text', c.link.fs.text))
        elif c.h < body_end + 8: out.append((want[1], 'the words hang out of the card', c.h, body_end))
        y = top + c.h + 4
    return out

tallest = None
for i, tp in enumerate(topics):
    lua.execute('V.Topic("%s")' % tp.key)
    check('topic "%s": shown, counted and named on the dropdown' % tp.key,
          lua.eval('G.cur()') == i + 1 and lua.eval('G.count.text') == '%d of %d' % (i + 1, len(topics)) and lua.eval('G.dropdown.fs.text') == tp.title)
    total, room, over, offset = lua.eval('G.extent()')
    if tp.list:
        rows = [r for r in lua.eval('G.rows').values() if r.term.shown]
        check('... the words: one line a term, no cards', len(rows) == len(cards(tp)) and len(lua.eval('shownCards()')) == 0, len(rows))
        ok = all(r.term.text == c[1] and r['def'].text == c[2] for r, c in zip(rows, cards(tp)))
        check('... each term with its own meaning', ok)
        stack = all(abs((a.y - a.h) - b.y) < 0.01 for a, b in zip(rows, rows[1:]))
        fit = all(r.h >= r['def'].GetStringHeight(r['def']) + 10 for r in rows)
        check('... lines under each other, each as tall as its words', stack and fit)
        check('... meanings beside the terms, inside the card', all(r['def'].points[1].x >= 12 + 80 and r['def'].points[1].x + r['def'].w <= CONTENT_W - 11 for r in rows))
    else:
        bad = layout(tp)
        check('... laid out: stacked, everything inside its card', not bad, bad[:3])
    has_next = i + 1 < len(topics)
    check('... Next names the topic after (none on the last)', bool(lua.eval('G.next.shown')) == has_next
          and (not has_next or lua.eval('G.next.fs.text') == 'Next: ' + topics[i + 1].title), lua.eval('G.next.fs.text'))
    check('... starts at its top', offset == 0 and lua.eval('yOf(G.content)') == 0)
    if not tp.list and (tallest is None or total > tallest[1]): tallest = (tp.key, total, room)

# the pool: a short topic after a long one leaves none of the long one's cards up
by_len = sorted([t for t in topics if not t.list], key=lambda t: len(cards(t)))
lua.execute('V.Topic("%s") V.Topic("%s")' % (by_len[-1].key, by_len[0].key))
check('a short topic after a long one: only its own cards', len(lua.eval('shownCards()')) == len(cards(by_len[0])), len(lua.eval('shownCards()')))
lua.execute('V.Topic("words") V.Topic("%s")' % by_len[0].key)
check('a topic of cards after the list: no line of the list left', not any(r.term.shown and r.term.IsVisible(r.term) for r in lua.eval('G.rows').values()))

# scrolling
check('some topic is taller than the page (or the test has nothing to scroll)', tallest[1] > tallest[2], tallest)
lua.execute('V.Topic("%s") wheel(-1)' % tallest[0])
total, room, over, offset = lua.eval('G.extent()')
check('the wheel moves the topic', offset == 40 and lua.eval('yOf(G.content)') == 40, offset)
lua.execute('for i = 1, 60 do wheel(-1) end')
total, room, over, offset = lua.eval('G.extent()')
check('... no further than its end', offset == over and over == total - room, (offset, over))
lua.execute('for i = 1, 60 do wheel(1) end')
check('... nor above its start', lua.eval('select(4, G.extent())') == 0)
lua.execute('wheel(-1) wheel(-1) V.Topic("start")')
check('another topic starts at its top again', lua.eval('select(4, G.extent())') == 0 and lua.eval('yOf(G.content)') == 0)

# Next
lua.execute('V.Topic("start") G.next.scripts.OnClick(G.next)')
check('Next goes to the topic after', lua.eval('G.cur()') == 2 and lua.eval('MinimalUIDB.guideTopic') == topics[1].key)
# the dropdown: the addon's one menu, a pick shows that topic
lua.execute('G.dropdown.scripts.OnClick(G.dropdown) MENUROWS = {} for _, f in ipairs(FRAMES) do if f.key and f.hl and f.shown then MENUROWS[#MENUROWS + 1] = f end end')
check('the dropdown lists every topic', lua.eval('#MENUROWS') == len(topics), lua.eval('#MENUROWS'))
lua.execute('for _, r in ipairs(MENUROWS) do if r.key == "combat" then r.scripts.OnClick(r) end end')
check('a pick shows that topic', lua.eval('G.cur()') == keys.index('combat') + 1 and lua.eval('G.dropdown.fs.text') == 'Combat', lua.eval('G.cur()'))

# a command, a link
lua.execute('V.Topic("start") for _, c in ipairs(shownCards()) do if c.cmd.shown and c.cmd.fs.text:find("bug", 1, true) then c.cmd.scripts.OnClick(c.cmd) end end')
check('a click on a command puts it in the chat box, up to its blank', lua.eval('#CHATTED') == 1 and lua.eval('CHATTED[1]') == '/men bug ', lua.eval('CHATTED[1]'))
lua.execute('for _, c in ipairs(shownCards()) do if c.link.shown and c.link.page == "frames" then c.link.scripts.OnClick(c.link) end end')
check('a click on a card\'s pill opens that settings page', not lua.eval('V.shown') and lua.eval('P.pageTitle.text') == 'Frames'
      and lua.eval('nav("frames").on') is True and not lua.eval('nav("guide").on') and lua.eval('MinimalUIDB.panelPage') == 'frames', lua.eval('P.pageTitle.text'))
lua.execute('clickNav("guide")')
check('back through the sidebar: the guide where it was left', lua.eval('V.shown') is True and lua.eval('G.cur()') == 1 and lua.eval('P.pageTitle.text') == 'Guide')

# searching hides it, clearing the search brings it back
lua.execute('B = searchBox() B:SetText("orb")')
check('typing a search puts the guide away', not lua.eval('V.shown') and lua.eval('P.pageTitle.text') == 'Search', lua.eval('P.pageTitle.text'))
lua.execute('B:SetText("")')
check('... and clearing it brings the guide back', lua.eval('V.shown') is True and lua.eval('P.pageTitle.text') == 'Guide')

# /men guide
lua.execute('clickNav("bars") ns.commands.guide("roster", "roster")')
check('/men guide roster, the window open on another page: the guide at Your characters',
      lua.eval('V.shown') is True and lua.eval('G.cur()') == keys.index('alts') + 1 and lua.eval('P.pageTitle.text') == 'Guide', (lua.eval('G.cur()'),))
lua.execute('ns.commands.guide("combat", "combat")')
check('/men guide combat with the guide already up: that topic', lua.eval('G.cur()') == keys.index('combat') + 1 and lua.eval('G.dropdown.fs.text') == 'Combat', lua.eval('G.cur()'))
lua.execute('ns.commands.guide("roster", "roster")')
lua.execute('close() MinimalUIDB.panelPage = "bars" ns.commands.guide("", "")')
check('/men guide with the window closed: opens on the guide, the topic kept', lua.eval('P.shown') is True and lua.eval('V.shown') is True and lua.eval('G.cur()') == keys.index('alts') + 1)
lua.execute('PRINTED = {} ns.commands.guide("zzz", "zzz")')
check('/men guide with an unknown word: says the topics, keeps the topic', lua.eval('#PRINTED') == 1 and 'alts' in lua.eval('PRINTED[1]') and lua.eval('G.cur()') == keys.index('alts') + 1, lua.eval('PRINTED[1]'))
lua.execute('close() open()')
check('closed and opened again: still the guide, the same topic', lua.eval('V.shown') is True and lua.eval('G.cur()') == keys.index('alts') + 1)

# someone who has used the settings before stays where they were; an old topic key is forgiven
lua = world(saved='MinimalUIDB.panelPage = "bars" MinimalUIDB.guideTopic = "gone"')
lua.execute('open()')
check('a saved settings page is where the window opens', not lua.eval('V.shown') and lua.eval('P.pageTitle.text') == 'Bars' and lua.eval('nav("bars").on') is True, lua.eval('P.pageTitle.text'))
lua.execute('clickNav("guide")')
check('a topic key no longer there: the first topic', lua.eval('G.cur()') == 1 and lua.eval('MinimalUIDB.guideTopic') == 'start')

# the guide's words not read yet (an update taken with /reload alone)
lua = world(guide=False)
lua.execute('open()')
check('without Guide.lua: the window opens on the guide page with its one card',
      lua.eval('P.shown') is True and lua.eval('V == nil') and lua.eval('nav("guide") ~= nil') and lua.eval('P.pageTitle.text') == 'Guide', lua.eval('P.pageTitle.text'))
check('... which says a restart is needed', lua.eval('(function() for _, s in ipairs(STRINGS) do if s.text == "One restart needed" and s:IsVisible() then return true end end end)()') is True)
lua.execute('ns.commands.guide("orb", "orb") clickNav("general")')
check('... /men guide and the pages still work', lua.eval('P.pageTitle.text') == 'General', lua.eval('P.pageTitle.text'))

# the guide failing to build must not take the settings with it
lua = world(breakit='ns.Dropdown = nil')
lua.execute('open()')
check('the guide broken: the settings still open, on their first page', lua.eval('P ~= nil and P.shown') is True and lua.eval('P.pageTitle.text') == 'General', lua.eval('P and P.pageTitle.text'))
check('... no Guide entry, the pages where they were', lua.eval('nav("guide") == nil') and lua.eval('yOf(nav("general"))') == -(18 + 34), lua.eval('yOf(nav("general"))'))
check('... and why is on record', isinstance(lua.eval('MinimalUIDB.guidefail'), str), lua.eval('MinimalUIDB.guidefail'))
lua.execute('PRINTED = {} ns.commands.guide("", "")')
check('... /men guide says so instead of failing', lua.eval('#PRINTED') == 1 and 'could not be built' in lua.eval('PRINTED[1]'), lua.eval('PRINTED[1]'))

# ── On the shelf (0.1.918): a feature switched off in Core.lua's ns.FEATURES ──
# The world above has no flags at all, which is "off".
FLAGS = 'ns.FEATURES = { arena = %s } function ns.Feature(name) return ns.FEATURES[name] == true end'
HELP = 'PRINTED = {} ns.commands.help() HELPN = 0 for _, l in ipairs(PRINTED) do if type(l) ~= "string" then HELPN = -100 elseif l:find("/men curios", 1, true) then HELPN = HELPN + 1 end end'
ROW = 'ROWS = 0 for _, s in ipairs(STRINGS) do if s.text == "Curios sounds" then ROWS = ROWS + 1 end end'
def shelf(flags):
    w = world(saved=flags)
    w.execute('open() clickNav("windows") ' + ROW + ' ' + HELP)
    w.execute('B = searchBox() B:SetText("arena sounds") FOUND = 0 for _, s in ipairs(STRINGS) do if s.text == "Curios sounds" and s.shown ~= false then FOUND = FOUND + 1 end end')
    return w
off, on, none = shelf(FLAGS % 'false'), shelf(FLAGS % 'true'), shelf('')
check('the shelf: on, the Arena has its setting on the Windows page and its two help lines', on.eval('ROWS') >= 1 and on.eval('HELPN') == 2, (on.eval('ROWS'), on.eval('HELPN')))
check('the shelf: off, no setting, no help line, nothing for the search to find', off.eval('ROWS') == 0 and off.eval('HELPN') == 0 and off.eval('FOUND') == 0, (off.eval('ROWS'), off.eval('HELPN'), off.eval('FOUND')))
check('the shelf: a game with no flags at all is off', none.eval('ROWS') == 0 and none.eval('HELPN') == 0)
check('the shelf: the help still says everything else, as words', off.eval('#PRINTED') == on.eval('#PRINTED') - 2 and off.eval('#PRINTED') > 20, (off.eval('#PRINTED'), on.eval('#PRINTED')))
off.execute("""
PG = { { key = "a", groups = { { items = { { "One" }, { "Two", feature = "x" }, { "Two b", feature = "x" }, { "Three", feature = "y" }, "words", { "Four" } } }, { title = "bare" } } }, { key = "guide" } }
ns.ShelveSettings(PG, function(f) return f == "y" end)
IT = PG[1].groups[1].items
""")
check('the shelf: a page loses the rows of what is off, keeps the rest in order', off.eval('#IT') == 4 and off.eval('IT[1][1]') == 'One' and off.eval('IT[2][1]') == 'Three' and off.eval('IT[3]') == 'words' and off.eval('IT[4][1]') == 'Four')
check('the shelf: the row and both help lines are marked in Panel.lua', '{ "Curios sounds", kind = "switch", feature = "arena",' in PANEL and PANEL.count('{ "arena", "/men curios') == 2)

# This machine's own switch (0.1.927): the saved file may say features = { arena = true }. It is read
# after Panel.lua has run, so the rows wait for it (Core.lua's own ns.Shelve / ns.OpenShelf, run from that file).
CORE = src('Core.lua')
# (0.1.1145: Core.lua says the Arena is ON for everyone. What a shelved feature does on one machine is still checked: the block is run with the flag off, as it stood.)
SWITCH = CORE[CORE.index('ns.FEATURES = {'):CORE.index('-- Register a module.')].replace('ns.FEATURES = { arena = true }', 'ns.FEATURES = { arena = false }')
def own(db):
    w = world(saved=SWITCH)
    w.execute('MinimalUIDB.features = %s ns.OpenShelf(MinimalUIDB)' % db)
    w.execute('open() clickNav("windows") ' + ROW + ' ' + HELP)
    return w
mine, theirs = own('{ arena = true }'), own('nil')
check('this machine: the saved file says on, the Arena has its setting and both help lines', mine.eval('ROWS') >= 1 and mine.eval('HELPN') == 2, (mine.eval('ROWS'), mine.eval('HELPN')))
check('this machine: the saved file says nothing, no setting and no help line', theirs.eval('ROWS') == 0 and theirs.eval('HELPN') == 0, (theirs.eval('ROWS'), theirs.eval('HELPN')))
check('this machine: the command for it is in no help line', not any('feature' in l for l in mine.eval('PRINTED').values()))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
