local _, ns = ...
local CreateFrame = ns.CreateFrame
local T = ns.Theme

-- Tooltips: dark rounded card with a hairline border (item tooltips tint the
-- border by quality), class/reaction-colored unit names, theme font, and the
-- health bar as a thin flat line inside the card's bottom edge.
-- Blizzard's NineSlice frame stays but is invisible.

local TT = ns:NewModule("Tooltip", { enabled = true })

local TIPS = { "GameTooltip", "ItemRefTooltip", "ShoppingTooltip1", "ShoppingTooltip2",
               "ItemRefShoppingTooltip1", "ItemRefShoppingTooltip2",
               "EmbeddedItemTooltip", "WorldMapTooltip", "QuestScrollFrameTooltip" }

local function zero(obj)
    if not obj or obj.__muiZero then return end
    obj.__muiZero = true
    obj:SetAlpha(0)
    hooksecurefunc(obj, "SetAlpha", function(self, a) if a ~= 0 then self:SetAlpha(0) end end)
end

local function style(tip)
    if not tip or tip.__mui then return end
    tip.__mui = true
    zero(tip.NineSlice)
    -- Some tooltips draw a plain backdrop instead of a NineSlice.
    if tip.SetBackdrop and not tip.NineSlice then pcall(tip.SetBackdrop, tip, nil) end
    tip.__muiBorder = ns.RoundedRect(tip, -8, 0, 8, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(tip, -7, 1, 7, 0.06, 0.06, 0.07, 0.96)
end

local function setBorder(tip, r, g, b)
    if tip.__muiBorder then tip.__muiBorder(r, g, b, 1) end
end

local function styleFonts()
    for _, name in ipairs({ "GameTooltipHeaderText", "GameTooltipText", "GameTooltipTextSmall" }) do
        local fo = _G[name]
        if fo and fo.GetFont then
            local _, size, flags = fo:GetFont()
            pcall(fo.SetFont, fo, T.font, size or 12, flags or "")
        end
    end
end

local function styleHealthBar()
    local bar = _G.GameTooltipStatusBar
    if not bar or bar.__mui then return end
    bar.__mui = true
    bar:SetStatusBarTexture(T.bar)
    bar:SetHeight(3)
    bar:ClearAllPoints()
    bar:SetPoint("BOTTOMLEFT", GameTooltip, "BOTTOMLEFT", 8, 4)
    bar:SetPoint("BOTTOMRIGHT", GameTooltip, "BOTTOMRIGHT", -8, 4)
    -- Keep it inside the card: Blizzard re-anchors it below the tooltip.
    hooksecurefunc(bar, "SetPoint", function(self)
        if self.__muiAnchoring then return end
        self.__muiAnchoring = true
        self:ClearAllPoints()
        self:SetPoint("BOTTOMLEFT", GameTooltip, "BOTTOMLEFT", 8, 4)
        self:SetPoint("BOTTOMRIGHT", GameTooltip, "BOTTOMRIGHT", -8, 4)
        self.__muiAnchoring = false
    end)
    for _, r in ipairs({ bar:GetRegions() }) do
        if r ~= bar:GetStatusBarTexture() and r:IsObjectType("Texture") then r:SetAlpha(0) end
    end
    if bar.Border then zero(bar.Border) end
end

local function unitColor(unit)
    if UnitIsPlayer(unit) then
        local ok, _, token = pcall(UnitClass, unit)
        if ok and token and not issecretvalue(token) and RAID_CLASS_COLORS[token] then
            local c = RAID_CLASS_COLORS[token]
            return c.r, c.g, c.b
        end
    end
    local reaction = UnitReaction(unit, "player")
    if reaction and not issecretvalue(reaction) then
        if reaction <= 2 then return 0.85, 0.30, 0.30 end
        if reaction <= 4 then return 0.92, 0.78, 0.32 end
        return 0.40, 0.80, 0.50
    end
end

-- Another player's tooltip, with pictures for words. The game writes
--     Torinth Nightslayer / Legends of War / Level 22 Dwarf (Player) / Rogue / Alliance
-- which becomes
--     Torinth Nightslayer / Legends of War / 22 [dwarf] [rogue] [alliance]
-- The name keeps its colour, the guild its line; level, race, class and
-- faction share one line as a number and three small icons. A picture the
-- client doesn't have falls back to the word. Nothing is touched when the
-- tooltip's text can't be read (hidden in combat).
local function atlasOK(name)
    if not (C_Texture and C_Texture.GetAtlasInfo) then return false end
    local ok, info = pcall(C_Texture.GetAtlasInfo, name)
    return ok and info ~= nil
end
local ICON = 16
local function atlasMark(name) return string.format("|A:%s:%d:%d|a", name, ICON, ICON) end
local RACE_ATLAS = { Scourge = "undead", HighmountainTauren = "highmountain", LightforgedDraenei = "lightforged",
                     ZandalariTroll = "zandalari", KulTiran = "kultiran", DarkIronDwarf = "darkirondwarf",
                     MagharOrc = "magharorc" }
local FACTION_ATLAS = {
    Alliance = { "MountJournalIcons-Alliance", "AllianceEmblem", "bfa-landingbutton-alliance-up", "poi-alliance" },
    Horde = { "MountJournalIcons-Horde", "HordeEmblem", "bfa-landingbutton-horde-up", "poi-horde" },
}
local markCache = {}
local function raceMark(unit)
    local ok, name, token = pcall(UnitRace, unit)
    if not ok or type(token) ~= "string" or issecretvalue(token) then return nil end
    local okS, sex = pcall(UnitSex, unit)
    local gender = (okS and not issecretvalue(sex) and sex == 3) and "female" or "male"
    local key = "race:" .. token .. gender
    if markCache[key] == nil then
        local base = (RACE_ATLAS[token] or token):lower()
        local found = false
        for _, a in ipairs({ "raceicon-" .. base .. "-" .. gender, "raceicon128-" .. base .. "-" .. gender }) do
            if atlasOK(a) then found = atlasMark(a) break end
        end
        markCache[key] = found
    end
    return markCache[key] or (type(name) == "string" and not issecretvalue(name) and name) or nil
end
local function classMark(unit)
    local ok, name, token = pcall(UnitClass, unit)
    if not ok or type(token) ~= "string" or issecretvalue(token) then return nil, nil end
    local key = "class:" .. token
    if markCache[key] == nil then
        local a = "classicon-" .. token:lower()
        local found = false
        if atlasOK(a) then
            found = atlasMark(a)
        elseif CLASS_ICON_TCOORDS and CLASS_ICON_TCOORDS[token] then
            local c = CLASS_ICON_TCOORDS[token]
            found = string.format("|TInterface/Glues/CharacterCreate/UI-CharacterCreate-Classes:%d:%d:0:0:256:256:%d:%d:%d:%d|t",
                ICON, ICON, c[1] * 256, c[2] * 256, c[3] * 256, c[4] * 256)
        end
        markCache[key] = found
    end
    local word = type(name) == "string" and not issecretvalue(name) and name or nil
    return markCache[key] or word, word
end
local function factionMark(unit)
    local ok, token, name = pcall(UnitFactionGroup, unit)
    if not ok or type(token) ~= "string" or issecretvalue(token) then return nil, nil end
    local key = "faction:" .. token
    if markCache[key] == nil then
        local found = false
        for _, a in ipairs(FACTION_ATLAS[token] or {}) do
            if atlasOK(a) then found = atlasMark(a) break end
        end
        if not found and (token == "Alliance" or token == "Horde") then
            found = string.format("|TInterface/PVPFrame/PVP-Currency-%s:%d:%d|t", token, ICON, ICON)
        end
        markCache[key] = found
    end
    local word = type(name) == "string" and not issecretvalue(name) and name or nil
    return markCache[key] or word, word
end
-- Our own emblems (dist/icons.py: one flat sign per class, faction and
-- race, in the stroke of the rest of the set), tinted: the class in its
-- class colour, the faction blue or red, the race plain.
local OUR_CLASS = { WARRIOR = 1, PALADIN = 1, HUNTER = 1, ROGUE = 1, PRIEST = 1, SHAMAN = 1, MAGE = 1, WARLOCK = 1, DRUID = 1 }
local OUR_RACE = { Human = 1, Dwarf = 1, NightElf = 1, Gnome = 1, Orc = 1, Scourge = 1, Tauren = 1, Troll = 1,
                   BloodElf = 1, Draenei = 1 }
local FACTION_TINT = { Alliance = { 0.40, 0.62, 1.00 }, Horde = { 0.92, 0.32, 0.26 } }
local function ourMark(file, r, g, b, size)
    size = size or 15
    return string.format("|TInterface/AddOns/Meniscus/Media/micro_%s.tga:%d:%d:0:0:32:32:0:32:0:32:%d:%d:%d|t",
        file, size, size, math.floor(r * 255), math.floor(g * 255), math.floor(b * 255))
end
-- A class's emblem of ours as a texture file and its colour (0.1.804: for
-- the cards in a tooltip).
function ns.ClassEmblem(token)
    local file = (type(token) == "string" and OUR_CLASS[token]) and ("class_" .. token:lower()) or "class_other"
    local cc = type(token) == "string" and RAID_CLASS_COLORS and RAID_CLASS_COLORS[token]
    return "Interface/AddOns/Meniscus/Media/micro_" .. file .. ".tga", cc and cc.r or 0.9, cc and cc.g or 0.9, cc and cc.b or 0.9
end
local function ourMarks(unit)
    local okC, _, ctoken = pcall(UnitClass, unit)
    local okR, rname, rtoken = pcall(UnitRace, unit)
    local okF, ftoken = pcall(UnitFactionGroup, unit)
    if not (okC and okR) or issecretvalue(ctoken) or issecretvalue(rtoken) then return nil end
    if type(ctoken) ~= "string" or type(rtoken) ~= "string" then return nil end
    local cc = RAID_CLASS_COLORS and RAID_CLASS_COLORS[ctoken]
    local class = ourMark(OUR_CLASS[ctoken] and ("class_" .. ctoken:lower()) or "class_other",
        cc and cc.r or 0.9, cc and cc.g or 0.9, cc and cc.b or 0.9)
    -- Forever's own races are not in the list by name (what the client
    -- calls them inside isn't known ahead of time): the sky elves are found
    -- by "sky" in either name, and every race met is noted with both its
    -- names (MinimalUIDB.raceSeen), so the next new one can be given a sign.
    local rfile = OUR_RACE[rtoken] and ("race_" .. rtoken:lower()) or "race_other"
    if not OUR_RACE[rtoken] then
        local shown = (type(rname) == "string" and not issecretvalue(rname)) and rname or ""
        if rtoken:lower():find("sky", 1, true) or shown:lower():find("sky", 1, true) then rfile = "race_skyelf" end
    end
    if MinimalUIDB then
        local seen = MinimalUIDB.raceSeen
        if type(seen) ~= "table" then seen = {}; MinimalUIDB.raceSeen = seen end
        if seen[rtoken] == nil then seen[rtoken] = (type(rname) == "string" and not issecretvalue(rname)) and rname or "?" end
    end
    local race = ourMark(rfile, 0.86, 0.86, 0.90)
    local faction
    if okF and type(ftoken) == "string" and not issecretvalue(ftoken) and FACTION_TINT[ftoken] then
        local t = FACTION_TINT[ftoken]
        faction = ourMark("faction_" .. ftoken:lower(), t[1], t[2], t[3])
    end
    return race, class, faction
end
-- The level, as the same bubble the portraits carry on their lower edge:
-- a dark grey disc in a hairline ring, the number inside, coloured by how
-- the level stands against yours. (A frame of ours laid over the line; the
-- line leaves room for it.)
local ORB = 19
local function levelOrb(tip)
    local o = tip.__muiLevel
    if o then return o end
    o = CreateFrame("Frame", nil, tip)
    o:SetSize(ORB, ORB)
    o:SetFrameLevel(tip:GetFrameLevel() + 5)
    o.ring = o:CreateTexture(nil, "ARTWORK", nil, 0)
    o.ring:SetTexture("Interface/AddOns/Meniscus/Media/circle.tga")
    o.ring:SetAllPoints()
    o.fill = o:CreateTexture(nil, "ARTWORK", nil, 1)
    o.fill:SetTexture("Interface/AddOns/Meniscus/Media/circle.tga")
    o.fill:SetPoint("TOPLEFT", 1.5, -1.5)
    o.fill:SetPoint("BOTTOMRIGHT", -1.5, 1.5)
    o.ring:SetVertexColor(T.border[1], T.border[2], T.border[3], 1)
    o.fill:SetVertexColor(0.17, 0.17, 0.19, 1)
    o.text = o:CreateFontString(nil, "OVERLAY")
    ns:SetFont(o.text, 10, "", true) -- (bold)
    o.text:SetPoint("CENTER", 0, 0)
    o.text:SetShadowOffset(1, -1)
    o.text:SetShadowColor(0, 0, 0, 0.9)
    o:Hide()
    tip.__muiLevel = o
    local function away(self) if self.__muiLevel then self.__muiLevel:Hide() end end
    tip:HookScript("OnHide", away)
    if tip:HasScript("OnTooltipCleared") then tip:HookScript("OnTooltipCleared", away) end
    return o
end
-- Why a player's tooltip was left as the game wrote it, and how often it
-- was dressed (MinimalUIDB.playertip: a count per outcome, and `last` =
-- the level line of the last one that could not be dressed; no names).
local function tipNote(why, last)
    if not MinimalUIDB then return end
    local d = MinimalUIDB.playertip
    if type(d) ~= "table" then d = {}; MinimalUIDB.playertip = d end
    d[why] = (tonumber(d[why]) or 0) + 1
    if last then d.last = last end
end
local function compactPlayer(tip, unit)
    if tip.__muiLevel then tip.__muiLevel:Hide() end
    local style = TT.db and TT.db.tipIcons or (TT.db and TT.db.icons == false and "off") or "ours"
    if style == "off" then return end
    local okP, isPlayer = pcall(UnitIsPlayer, unit)
    if not okP or issecretvalue(isPlayer) or not isPlayer then return end
    local okL, level = pcall(UnitLevel, unit)
    if not okL or issecretvalue(level) or type(level) ~= "number" then return tipNote("level hidden or no number") end
    local race = raceMark(unit)
    local class, classWord = classMark(unit)
    local faction, factionWord = factionMark(unit)
    if style == "ours" then
        local r2, c2, f2 = ourMarks(unit)
        if r2 then race, class, faction = r2, c2, f2 or faction end
    end
    if not (race and class) then return tipNote("no emblems") end
    -- The lines the game wrote: the level line, and those that are just
    -- the class and the faction.
    -- (0.1.820, reported with a screenshot: "not all opposing players seem
    -- to be generating our icon-based tooltip"; the one shown read "Level
    -- ?? Orc (Player)". The level line was looked for by the number
    -- UnitLevel gives, "??" only where that is below zero. The tooltip's
    -- words are the engine's, not Lua's, so the source does not say what
    -- UnitLevel gives for a player the game writes "??" for: the line is
    -- found by either, and the bubble says what the game WROTE. The count
    -- in `playertip` says which it was.)
    local n = tip:NumLines()
    local levelLine, drop = nil, {}
    local number = level > 0 and tostring(level) or nil
    local unsaid, paren = false, nil
    for i = 2, n do
        local fs = _G["GameTooltipTextLeft" .. i]
        local t = fs and fs:GetText()
        if issecretvalue(t) then return tipNote("a line hidden") end
        if type(t) == "string" and t ~= "" then
            local open = t:find("(", 1, true)
            if not levelLine and open and number and t:find(number, 1, true) then
                levelLine = fs
            elseif not levelLine and open and t:find("??", 1, true) then
                levelLine, unsaid = fs, true
            elseif levelLine and (t == classWord or t == factionWord) then
                drop[#drop + 1] = fs
            elseif not levelLine and open then
                paren = t -- (the last such line: a guild's name may hold a bracket too)
            end
        end
    end
    if not levelLine then
        return tipNote("no level line", "UnitLevel " .. (number or "below zero") .. "; the line: " .. tostring(paren))
    end
    local wantLevel = (unsaid or not number) and "??" or number
    tipNote(not unsaid and "done" or (number and "shown ?? (UnitLevel said a number)" or "shown ?? (UnitLevel below zero)"))
    -- Room for the orb (a dark disc of its size, which it then covers),
    -- then the three emblems.
    local row = ourMark("up", 0.06, 0.06, 0.07, ORB):gsub("micro_up", "circle") .. "  " .. race .. "  " .. class
    if faction then row = row .. "  " .. faction end
    levelLine:SetText(row)
    levelLine:SetTextColor(T.text[1], T.text[2], T.text[3])
    local orb = levelOrb(tip)
    local dc
    if level > 0 and not unsaid then
        local fn = _G.GetCreatureDifficultyColor or _G.GetQuestDifficultyColor
        local okD, c = pcall(fn, level)
        if okD and type(c) == "table" and c.r then dc = c end
    end
    local dr, dg, db2 = dc and dc.r or 0.90, dc and dc.g or 0.30, dc and dc.b or 0.28
    orb.text:SetText(wantLevel)
    orb.text:SetTextColor(dr, dg, db2)
    orb:ClearAllPoints()
    orb:SetPoint("LEFT", levelLine, "LEFT", 0, 0)
    orb:Show()
    for _, fs in ipairs(drop) do
        fs:SetText(nil)
        fs:Hide()
    end
    -- Wide enough for the name: with the long "Level 22 Dwarf (Player)"
    -- line gone, the tooltip shrank to the icon row and cut the name short.
    local nameFS = _G.GameTooltipTextLeft1
    local okW, w = pcall(function() return nameFS and nameFS:GetUnboundedStringWidth() end)
    if okW and type(w) == "number" and not issecretvalue(w) and tip.SetMinimumWidth then
        tip:SetMinimumWidth(math.ceil(w) + 24)
        if not tip.__muiMinHook then
            tip.__muiMinHook = true
            tip:HookScript("OnHide", function(self)
                if self.__muiMinW then self.__muiMinW = nil; pcall(self.SetMinimumWidth, self, 0) end
            end)
            if tip:HasScript("OnTooltipCleared") then
                tip:HookScript("OnTooltipCleared", function(self)
                    if self.__muiMinW then self.__muiMinW = nil; pcall(self.SetMinimumWidth, self, 0) end
                end)
            end
        end
        tip.__muiMinW = true
    end
    tip:Show() -- (fits the tooltip to its fewer lines)
end

local function onUnit(tip)
    if tip ~= GameTooltip then return end
    local _, unit = tip:GetUnit()
    if not unit then return end
    pcall(compactPlayer, tip, unit)
    local r, g, b = unitColor(unit)
    if r then
        local line = _G.GameTooltipTextLeft1
        if line then line:SetTextColor(r, g, b) end
        setBorder(tip, r * 0.6, g * 0.6, b * 0.6)
    end
end

-- The game's own stat lines get our emblems in front, as our comparisons
-- have: "+1 Stamina", "65 Armor", and the gains and losses the game lists
-- under "If you replace this item..." (which is shortened to "If
-- equipped:"). Only the text of lines it has already written is changed.
-- Returns true if anything was.
-- (0.1.789, reported twice: the emblems on the "currently equipped" card's
-- gains and losses blinked, worst in the auction house, where the card is
-- taken down and rewritten five times a second. Writing them back sooner
-- (0.1.786, 0.1.788) did not help: an emblem written INTO a line of text is
-- drawn a moment after the text each time the line is set. The coin beside
-- the sell price, a picture of its own, never blinked. So on those lines the
-- emblem is now a picture of its own too, standing in a gap of spaces at
-- the line's start; it stays up while the game rewrites the words.)
-- (0.1.792, from the second watch: after our marking the card is cleared
-- and filled ONCE MORE with none of the game's Lua line-writers called (the
-- comparison is also driven from the game's own side, says its code), so
-- no hook of ours sees that fill, and the words are plain for one drawn
-- frame, five times a second. So the words are left alone altogether: no
-- gap is written into them. The emblem stands AFTER the line's words, a
-- picture hung on the line's right end, and is never taken down while the
-- card is rewritten: only when a later look finds the line gone.)
-- (0.1.795: IN FRONT of the words again, where the emblem stood until
-- 0.1.791; the player: "it looks way better that way". What had made the
-- front blink: the gap is written into the words, and in the auction house
-- the game refills the card once more after every look of ours that hangs
-- on its refill. What was missed until the record of 0.1.791 was read by
-- its TIMES: the watch's look that found the words plain carries the same
-- time as the refill before it, so it ran in the same frame, after the
-- unseen refill and BEFORE the frame was drawn. A look made there puts the
-- gap back in time. That look now hangs on the end of the game's own
-- tooltip tick (GameTooltip's OnUpdate, which is what rebuilds the tooltip
-- five times a second there) and on the main tooltip coming up: afterTick.)
local GAP_PX = 18    -- room in front of the words: the emblem and a little air
local PAD = "      " -- that room, in blanks; counted again from the font's own measure
-- (0.1.1143) THE COMPARISON CARDS, every pair of them. Reported: an item
-- linked in chat, clicked, its card pointed at: "icons flash over and over
-- just like we saw in the auction house a while ago". Read in the game's
-- source (ItemRef.lua): the card a chat link opens has a pair of its own,
-- ItemRefShoppingTooltip1 / 2, and while the mouse is on that card its
-- OnUpdate fills the pair anew every 0.2 s (GameTooltip_ShowCompareItem).
-- Everything below went by the main tooltip's pair BY NAME, so on the other
-- pair only the late road ran (the item post-call's next frame): plain
-- words under the old emblems for one drawn frame, five times a second.
-- The game's source names no third pair.
local CARDS = { "ShoppingTooltip1", "ShoppingTooltip2", "ItemRefShoppingTooltip1", "ItemRefShoppingTooltip2" }
local IS_CARD = {}
for k = 1, #CARDS do IS_CARD[CARDS[k]] = true end
-- Who fills a pair at its own tick, and the pair's first card.
local OWNERS = { { "GameTooltip", "ShoppingTooltip1" }, { "ItemRefTooltip", "ItemRefShoppingTooltip1" } }
-- (0.1.827) THE WORDS IN ONE COLUMN. Reported with a screenshot of the
-- card: "why are the stat icons and values scattered a bit". Measured on
-- it: the four emblems share one middle and the four numbers one left edge,
-- but "-4", "-1", "-3" and "+2" are 20, 14, 19 and 23 wide in this
-- typeface, and each word starts right after its number: at 86, 81, 86 and
-- 89. So a narrower number gets a blank PICTURE as wide as it falls short
-- of the card's widest number (blanks come only in whole widths; a picture
-- written into the words takes the width it is given), and every word
-- starts at one place. (0.1.827 put it after the number; 0.1.828 in front,
-- see below.) The picture is clear, so nothing of
-- it can blink where the card is rewritten. Numbers are measured on a line
-- of our own in the card's typeface, each once. One gain or loss alone
-- needs none. "/men cmpcols old" leaves the words where the game put them;
-- MinimalUIDB.cmpcols says what was done and how much room the picture
-- really took (unseen in game when written).
-- (0.1.828, seen in game on 0.1.827: the words stood in one column to
-- within a pixel each way, and the room between number and word went from
-- seven pixels to sixteen. Measured on that screenshot: one unit of ours
-- is two of the screen's pixels there, and the picture was asked for in
-- whole units. So (1) the picture stands IN FRONT of the number now: the
-- numbers END at one place, as a column of figures does, and each word
-- follows its number as closely as the game wrote it; (2) the picture's
-- width is asked for to the hundredth where the game takes that (asked of
-- it once, on our own line: `fractions`); where it does not, the gap's own
-- blanks make up the part of a unit (`leadFor`).)
local SP_FILE = "|TInterface/AddOns/Meniscus/Media/blank.tga:1:"
local SP_FIND = "|TInterface/AddOns/Meniscus/Media/blank%.tga:1:[%d%.]+|t"
local spOf, spKept = {}, 0
-- whole: asked for in whole units
local function spacer(px, whole)
    local key = whole and string.format("%d", math.floor(px + 0.5)) or string.format("%.2f", px)
    local s = spOf[key]
    if s == nil then
        s = tonumber(key) > 0 and (SP_FILE .. key .. "|t") or ""
        if spKept >= 300 then wipe(spOf); spKept = 0 end
        spOf[key] = s
        spKept = spKept + 1
    end
    return s
end
-- A line's words as the game wrote them: without our gap and our spacer.
local function bareOf(text)
    local s = text:gsub("^ +", "")
    if s:find(SP_FILE, 1, true) then s = s:gsub(SP_FIND, "") end
    return s
end
-- The number a gain or loss starts with, as written (its colour kept), and
-- what follows it. nil where the line does not start with a number.
local function numberOf(bare)
    local head = bare:match("^|c%x%x%x%x%x%x%x%x[+-]?[%d,%.]+|r") or bare:match("^|c%x%x%x%x%x%x%x%x[+-]?[%d,%.]+")
        or bare:match("^[+-]?[%d,%.]+")
    if not head then return nil end
    local rest = bare:sub(#head + 1)
    if not rest:find("^%s") then return nil end
    return head, rest
end
local function colourless(s)
    s = s:gsub("|c%x%x%x%x%x%x%x%x", "")
    s = s:gsub("|r", "")
    return s
end
local function colsNote(what)
    if not MinimalUIDB then return end
    local t = MinimalUIDB.cmpcols
    if type(t) ~= "table" then t = {}; MinimalUIDB.cmpcols = t end
    t[what] = (t[what] or 0) + 1
end
-- How wide some words are in a line's typeface: measured on a line of our
-- own, each once for a typeface.
local meter, mFile, mSize, mFlags
local numW, numKept = {}, 0
local function meterFor(fs)
    if meter == false or not fs.GetFont then return nil end
    local file, size, flags = fs:GetFont()
    if type(file) ~= "string" or type(size) ~= "number" then return nil end
    if not meter then
        local okF, fr = pcall(CreateFrame, "Frame")
        local m = okF and fr and fr.CreateFontString and fr:CreateFontString(nil, "ARTWORK")
        if not m then meter = false return nil end
        meter = m
    end
    if file ~= mFile or size ~= mSize or flags ~= mFlags then
        if not pcall(meter.SetFont, meter, file, size, flags) then return nil end
        mFile, mSize, mFlags = file, size, flags
        wipe(numW)
        numKept = 0
    end
    return meter
end
local function widthOf(fs, words)
    local m = meterFor(fs)
    if not m then return nil end
    local w = numW[words]
    if w == nil then
        m:SetText(words)
        w = m:GetStringWidth()
        if type(w) ~= "number" or issecretvalue(w) or w <= 0 then return nil end
        if numKept >= 200 then wipe(numW); numKept = 0 end
        numW[words] = w
        numKept = numKept + 1
    end
    return w
end
-- The widest number among a card's gains and losses that take an emblem;
-- nil where there are fewer than two, or nothing can be measured.
local function column(tip, name, n)
    if MinimalUIDB and MinimalUIDB.cmpcolsOld == true then return nil end
    local delta, widest, count = false, nil, 0
    for i = 2, n do
        local fs = _G[name .. "TextLeft" .. i]
        local text = fs and fs:GetText()
        if type(text) == "string" and not issecretvalue(text) and text ~= "" then
            if text == "If equipped:" or text == _G.ITEM_DELTA_DESCRIPTION or text == _G.ITEM_DELTA_MULTIPLE_COMPARISON_DESCRIPTION then
                delta = true
            elseif delta then
                local head, rest = numberOf(bareOf(text))
                local stat = head and colourless(rest):match("^%s+(.+)$")
                if stat and ns.StatMarkParts and ns.StatMarkParts(stat) then
                    local w = widthOf(fs, colourless(head))
                    if not w then colsNote("could not measure") return nil end
                    count = count + 1
                    if not widest or w > widest then widest = w end
                end
            end
        end
    end
    if count < 2 then return nil end
    return widest
end
-- Does the game take a picture's width in parts of a unit? Asked of it
-- once, on our own line: a picture of three, of three and a half, of four.
local fracs
local function fractions(fs)
    if fracs ~= nil then return fracs end
    local m = meterFor(fs)
    if not m then return false end
    local function w(n)
        m:SetText("0" .. SP_FILE .. n .. "|t0")
        local v = m:GetStringWidth()
        return type(v) == "number" and not issecretvalue(v) and v or nil
    end
    local a, b, c = w("3"), w("3.50"), w("4")
    fracs = (a and b and c and math.abs(c - a - 1) < 0.05 and math.abs(b - a - 0.5) < 0.05) and true or false
    if MinimalUIDB then
        local t = MinimalUIDB.cmpcols
        if type(t) ~= "table" then t = {}; MinimalUIDB.cmpcols = t end
        t.fractions = (a and b and c)
            and string.format("a picture of 3.50 is %.2f wider than one of 3, one of 4 is %.2f wider: %s", b - a, c - a,
                fracs and "parts of a unit are taken" or "whole units only")
            or "could not be read: whole units only"
    end
    return fracs
end
-- How wide a blank is in a line's typeface.
local function blankOf(fs)
    local a, b = widthOf(fs, "0    0"), widthOf(fs, "00")
    if not (a and b) or a <= b then return nil end
    return (a - b) / 4
end
-- What stands in front of a number that falls `d` short of the card's
-- widest: the gap's blanks and a clear picture. nil: the gap alone.
local function leadFor(fs, d)
    if d < 0.05 then return nil end
    if fractions(fs) then return PAD .. spacer(d) end
    -- Whole units only: a blank more or fewer in the gap makes up the part
    -- of a unit, where that comes closer than the nearest whole picture.
    local e0, n0 = 0, math.floor(d + 0.5)
    local err0 = math.abs(n0 - d)
    local bw = err0 > 0.2 and blankOf(fs)
    if bw then
        for e = -2, 3 do
            local n = math.floor(d - e * bw + 0.5)
            if e ~= 0 and #PAD + e >= 1 and n >= 0 then
                local err = math.abs(e * bw + n - d)
                if err < err0 - 0.05 then e0, n0, err0 = e, n, err end
            end
        end
    end
    local s = string.rep(" ", #PAD + e0) .. spacer(n0, true)
    if s == PAD then return nil end
    return s
end
-- The first few pictures written each session: what was asked for and how
-- much wider than the gap alone the line's front came out (measured on our
-- own line).
local tookSaid = 0
local function tookNote(fs, held)
    if tookSaid >= 8 or not MinimalUIDB then return end
    local m = meterFor(fs)
    if not m then return end
    local t = MinimalUIDB.cmpcols
    if type(t) ~= "table" then t = {}; MinimalUIDB.cmpcols = t end
    if tookSaid == 0 or type(t.took) ~= "table" then t.took = {} end
    tookSaid = tookSaid + 1
    m:SetText(held)
    local with = m:GetStringWidth()
    m:SetText(PAD .. bareOf(held))
    local without = m:GetStringWidth()
    local blanks = #(held:match("^ *"))
    local asked = held:match("blank%.tga:1:([%d%.]+)|t") or "none"
    if type(with) == "number" and type(without) == "number" and not issecretvalue(with) and not issecretvalue(without) then
        t.took[#t.took + 1] = string.format("%d blanks, picture %s: %.2f wider than the gap alone", blanks, asked, with - without)
    else
        t.took[#t.took + 1] = blanks .. " blanks, picture " .. asked .. ": could not be read"
    end
end
-- ── end of the words in one column
-- Puts the gap in front of a line's words. Returns the text the line holds
-- now, and whether it had to be written.
-- lead: what stands in front of the words in place of the gap alone (the
-- gap's blanks and a picture, `leadFor`); nil for the gap.
local function gapLine(fs, text, lead)
    local bare = bareOf(text)
    local want = (lead or PAD) .. bare
    if text == want then return want, false end
    -- (the blanks are counted on a line with the gap alone in front; every
    -- card has one, its widest number's)
    local w0 = (not lead) and (text == bare) and fs.GetStringWidth and fs:GetStringWidth() or nil
    fs:SetText(want)
    if type(w0) == "number" and not issecretvalue(w0) then
        local w1 = fs:GetStringWidth()
        if type(w1) == "number" and not issecretvalue(w1) and w1 > w0 then
            -- (how many blanks make the room, in this typeface at this size)
            local n = math.ceil(GAP_PX / ((w1 - w0) / #PAD) - 0.01)
            if n < 3 then n = 3 elseif n > 14 then n = 14 end
            if n ~= #PAD then
                PAD = string.rep(" ", n)
                want = PAD .. bare
                fs:SetText(want)
            end
        end
    end
    return want, true
end
local function deltaMark(tip, i, fs, file, r, g, b, text)
    local pool = tip.__menMarks
    if not pool then
        pool = {}
        tip.__menMarks = pool
    end
    local t = pool[i]
    if not t then
        t = tip:CreateTexture(nil, "OVERLAY")
        t:SetSize(14, 14)
        pool[i] = t
    end
    -- (0.1.792-794 it stood after the words; a tooltip line is as wide as
    -- its card, so only its LEFT end says where the words are.)
    t:ClearAllPoints()
    -- (0.1.796, the player on a screenshot of 0.1.795: "could be shifted up
    -- a pixel or two". It stood one pixel under the line's middle; one over
    -- it now.)
    t:SetPoint("LEFT", fs, "LEFT", 0, 1)
    t:SetTexture(file)
    t:SetVertexColor(r, g, b, 1)
    t:Show()
    t.used = true
    -- (the line it stands on and what that line must say: `stale` below)
    t.line, t.text = fs, text
end
-- (0.1.791, from the watch of 0.1.790 in the auction house: five times a
-- second the card is filled, marked by us, then CLEARED AND FILLED AGAIN by
-- a road that does not pass the refill we follow, and is drawn once with
-- plain lines before the late road marks it. Whatever road fills the card,
-- each gain or loss line is written by the game's GameTooltip_AddHighlightLine:
-- that is followed now, and the line marked the moment it is written.)
local function markDeltaLine(tip, text)
    if TT.db and TT.db.statMarks == true then return end -- (emblems for words: markStats' own way)
    local name = tip and tip.GetName and tip:GetName()
    if type(name) ~= "string" or not IS_CARD[name] then return end
    if type(text) ~= "string" or issecretvalue(text) then return end
    local plain = text:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
    local stat = plain:match("^[+-][%d,%.]+%s+(.+)$")
    if not stat or not ns.StatMarkParts then return end
    local file, r, g, b = ns.StatMarkParts(stat)
    if not file then return end
    local i = tip:NumLines() or 0
    local fs = _G[name .. "TextLeft" .. i]
    local now = fs and fs:GetText()
    if type(now) ~= "string" or issecretvalue(now) or now ~= text then return end
    local held = gapLine(fs, text)
    deltaMark(tip, i, fs, file, r, g, b, held)
end
-- sweep: emblems on lines that are no longer gains or losses are taken
-- down. Only the LATE looks (a frame after the card is filled) ask for it.
-- (0.1.793: the look made while the card is still being filled, before its
-- gains and losses are written, took every emblem down, and where the game
-- then filled the card by a road we can't follow they stayed down for a
-- drawn frame: the blink, by one more door.)
local function markPass(tip, sweep)
    -- (off unless asked for: words by default. 0.1.739, asked for: the
    -- gains and losses the game lists on the "currently equipped" card get
    -- the emblem in front whatever the switch says, the word kept, like
    -- our own "Instead of ..." lines beside it.)
    local all = TT.db and TT.db.statMarks == true
    local name = tip.GetName and tip:GetName()
    if not name or not ns.StatMarkByName then return false end
    local changed = false
    local wide = false -- a gapped line is now wider than its card: lay the card out again
    local delta = false -- past the game's "If you replace this item..." line
    local n = tip:NumLines() or 0
    if tip.__menMarks then for _, t in pairs(tip.__menMarks) do t.used = false end end
    -- (0.1.827: the widest number of the card's gains and losses, so that
    -- the words after them start at one place)
    local col = (not all) and column(tip, name, n) or nil
    for i = 2, n do
        local fs = _G[name .. "TextLeft" .. i]
        local text = fs and fs:GetText()
        if type(text) == "string" and not issecretvalue(text) and text == "If equipped:" then delta = true end
        -- (a line holding our own spacer is still one of the game's lines)
        if type(text) == "string" and not issecretvalue(text) and text ~= ""
            and (not text:find("|T", 1, true) or text:find(SP_FILE, 1, true)) then
            if (_G.ITEM_DELTA_DESCRIPTION and text == _G.ITEM_DELTA_DESCRIPTION)
                or (_G.ITEM_DELTA_MULTIPLE_COMPARISON_DESCRIPTION and text == _G.ITEM_DELTA_MULTIPLE_COMPARISON_DESCRIPTION) then
                delta = true
                if all and text == _G.ITEM_DELTA_DESCRIPTION then
                    fs:SetText("If equipped:")
                    changed = true
                end
            elseif not all then
                if delta then
                    local bare = bareOf(text)
                    local plain = colourless(bare)
                    local stat = plain:match("^[+-]?[%d,%.]+%s+(.+)$")
                    local file, r, g, b
                    if stat and ns.StatMarkParts then file, r, g, b = ns.StatMarkParts(stat) end
                    if file then
                        local lead
                        if col then
                            local head = numberOf(bare)
                            local w = head and widthOf(fs, colourless(head))
                            if w then lead = leadFor(fs, col - w) end
                        end
                        local held, wrote = gapLine(fs, text, lead)
                        if wrote and lead then tookNote(fs, held) end
                        if wrote then
                            changed = true
                            local sw, lw = fs:GetStringWidth(), fs.GetWidth and fs:GetWidth()
                            if type(sw) == "number" and type(lw) == "number" and not issecretvalue(sw)
                                and not issecretvalue(lw) and sw > lw + 0.5 then
                                wide = true
                            end
                        end
                        deltaMark(tip, i, fs, file, r, g, b, held)
                    end
                end
            else
                -- "+47 Armor", "-2 Stamina", "65 Armor" (colour codes kept).
                local plain = text:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
                local stat = plain:match("^[+-]?[%d,%.]+%s+(.+)$")
                -- (No drop: beside tooltip text the usual two pixels down sat it low.)
                local mark = stat and ns.StatMarkByName(stat, 14, 2)
                if mark then
                    -- The emblem stands for the word: "65 Armor" becomes
                    -- the shield and "65". (Cut from the game's own text,
                    -- so its colours stay.)
                    local at = text:find(stat, 1, true)
                    if at then text = (text:sub(1, at - 1):gsub("%s+$", "")) .. text:sub(at + #stat) end
                    fs:SetText(mark .. " " .. text)
                    changed = true
                end
            end
        end
    end
    if sweep then
        if tip.__menMarks then
            for _, t in pairs(tip.__menMarks) do if not t.used then t:Hide() end end
        end
        -- (a whole card has been looked at: what `stale` goes by)
        tip.__menDirty = nil
        tip.__menN = n
        if col then colsNote("cards with the words in one column") end
    end
    return changed, wide
end
-- (0.1.827: the count of blanks in the gap is taken on the first line that
-- has no spacer; if it changed under a look, the lines before that one hold
-- the old count, so the card is looked at once more.)
local function markStats(tip, sweep)
    local pad = PAD
    local changed, wide = markPass(tip, sweep)
    if PAD ~= pad then
        local c2, w2 = markPass(tip, sweep)
        changed, wide = changed or c2, wide or w2
    end
    return changed, wide
end
-- /men cmpcols [old | new]: the words of the comparison card's gains and
-- losses in one column (new), or where the game put them (old).
ns.commands.cmpcols = function(rest)
    if rest == "old" then MinimalUIDB.cmpcolsOld = true elseif rest == "new" then MinimalUIDB.cmpcolsOld = nil end
    for _, nm in ipairs(CARDS) do
        if _G[nm] then _G[nm].__menDirty = true end
    end
    ns:Print("Comparison card: the words after the numbers " .. (MinimalUIDB.cmpcolsOld == true
        and "stand where the game put them (/men cmpcols new)." or "start in one column (/men cmpcols old puts that aside)."))
    local t = type(MinimalUIDB.cmpcols) == "table" and MinimalUIDB.cmpcols or {}
    for what, v in pairs(t) do if type(v) == "number" then ns:Print("  " .. what .. ": " .. v) end end
    if type(t.fractions) == "string" then ns:Print("  " .. t.fractions) end
    for _, s in ipairs(type(t.took) == "table" and t.took or {}) do ns:Print("  " .. s) end
end
-- Has the card been filled again since it was last looked at whole? Cheap,
-- and makes nothing: it is asked every frame a comparison card is up.
-- Cleared (every refill starts with that, the unseen one too: "card:
-- cleared" in the record), another count of lines, or an emblem's line no
-- longer saying what it said.
local function stale(tip)
    if tip.__menDirty then return true end
    if (tip:NumLines() or 0) ~= tip.__menN then return true end
    local pool = tip.__menMarks
    if pool then
        for _, t in pairs(pool) do
            if t:IsShown() and t.line and t.line:GetText() ~= t.text then return true end
        end
    end
    return false
end
-- The look that lands before the frame is drawn. where: "tick" (the end of
-- the game's own tooltip tick), "show" (the main tooltip came up), "card"
-- (a frame of the card's own, should neither of those have run after the
-- refill). Counts of what each had to put right go into the watch's record.
-- (MinimalUIDB.cmplook: how often each card had to be put right, and from
-- where: "<card>: put right at the tick's end" and so on.)
local LOOKS = { tick = "the tick's end", show = "its tooltip coming up", card = "the card's own frame" }
local function lookNote(name, where)
    local db = MinimalUIDB
    if type(db) ~= "table" then return end
    if type(db.cmplook) ~= "table" then db.cmplook = {} end
    local what = name .. ": put right at " .. (LOOKS[where] or tostring(where))
    db.cmplook[what] = (db.cmplook[what] or 0) + 1
end
local function afterTick(where)
    for k = 1, #CARDS do
        local tip = _G[CARDS[k]]
        if tip and tip:IsShown() and not tip.__menMarking then
            local okS, is = pcall(stale, tip)
            if not okS or is then
                local okM, did, wide = pcall(markStats, tip, true)
                if okM and did then lookNote(CARDS[k], where) end
                if TT.trace then
                    TT.trace(CARDS[k] .. " looked at whole (" .. where .. "): wrote=" .. tostring(okM and did)
                        .. (okM and "" or " FAILED " .. tostring(did)))
                end
                -- (laid out again only where a line outgrew the card: seldom)
                if okM and wide then
                    tip.__menMarking = true
                    pcall(tip.Show, tip)
                    tip.__menMarking = nil
                end
            end
        end
    end
end
-- The game's own refill of a pair has ended (TooltipComparisonManager:
-- RefreshItems): each card is whole, so this look may sweep.
-- (0.1.788: shown or not. In the auction house the card is taken down and
-- refilled five times a second, and is not yet up again at this point;
-- waiting for "shown" left the emblems to the late road, and they went on
-- blinking there.)
function TT.CardsRefilled()
    for k = 1, #CARDS do
        local name = CARDS[k]
        local tip = _G[name]
        if tip and not tip.__menMarking then
            local okM, did = pcall(markStats, tip, true)
            if TT.trace then TT.trace(name .. " refill: marked=" .. tostring(okM and did) .. " shown=" .. tostring(tip:IsShown())) end
            if okM and did and tip:IsShown() then
                tip.__menMarking = true
                pcall(tip.Show, tip)
                tip.__menMarking = nil
            end
        end
    end
end
-- (0.1.795) The look that lands before the frame is drawn hangs on the end
-- of the tick of whoever fills a pair (the main tooltip, which rebuilds
-- itself and its cards in the auction house; 0.1.1143: the chat link's
-- card, which refills its own pair), on that tooltip coming up, and on a
-- frame of the pair's first card. Each only asks `stale`.
local function tickLook()
    if ns.Timed then ns.Timed("comparison emblems", afterTick, "tick") else afterTick("tick") end
end
local function showLook() afterTick("show") end
local function cardLook() afterTick("card") end
function TT.HangLooks()
    for k = 1, #OWNERS do
        local owner, first = _G[OWNERS[k][1]], _G[OWNERS[k][2]]
        if owner and owner.HookScript then
            pcall(owner.HookScript, owner, "OnUpdate", tickLook)
            pcall(owner.HookScript, owner, "OnShow", showLook)
        end
        if first then
            local ok, own = pcall(CreateFrame, "Frame", nil, first)
            if ok and own and own.SetScript then own:SetScript("OnUpdate", cardLook) end
        end
    end
end
TT.LineWritten = markDeltaLine
TT.IsCard = function(name) return IS_CARD[name] == true end

-- (0.1.722, redone 0.1.723) An item that teaches a spell (a grimoire, a
-- book) says only "Use: Teaches Imp Blood Pact (Rank 1)": what the spell does
-- is added under it. The game names only the spell that does the teaching
-- (seen 2026-11-26: the tooltip line's spellID, the item's triggered spell
-- and its use spell are all that one, described "Teaches ..."). So the
-- taught spell is found by its name: the spell numbers are walked once per
-- name (a few thousand a frame) for spells called that, with or without the
-- leading word ("Imp"), and the one of the same rank whose description is
-- not itself "Teaches ..." is used. English wording. What was found:
-- MinimalUIDB.teachdiag.
local taughtSaid, taughtBusy = {}, false
local SCAN_TO, SCAN_STEP = 40000, 4000
local function plain(v) return type(v) == "string" and not issecretvalue(v) and v ~= "" and v or nil end
local function teachNote(key, note)
    local db = MinimalUIDB
    if not db then return end
    db.teachdiag = type(db.teachdiag) == "table" and db.teachdiag or {}
    local n = 0
    for _ in pairs(db.teachdiag) do n = n + 1 end
    if db.teachdiag[tostring(key)] or n < 20 then db.teachdiag[tostring(key)] = note end
end
local function taughtLines(tip, text)
    tip:AddLine(" ")
    tip:AddLine(text, 0.78, 0.78, 0.82, true)
end
-- Among the spells of that name: the rank asked for, described, not a teacher.
local function settle(key, ids, rank, tip, try)
    local best, any, waiting = nil, nil, false
    for _, id in ipairs(ids) do
        local okD, d = pcall(C_Spell.GetSpellDescription, id)
        d = okD and plain(d) or nil
        local okS, sub = pcall(C_Spell.GetSpellSubtext, id)
        sub = okS and plain(sub) or nil
        if not d then
            waiting = true
            if C_Spell.RequestLoadSpellData then pcall(C_Spell.RequestLoadSpellData, id) end
        elseif not d:find("^Teach") then
            any = any or d
            if not best and rank and sub == rank then best = d end
        end
    end
    if not best and waiting and try < 6 then
        C_Timer.After(0.3, function() settle(key, ids, rank, tip, try + 1) end)
        return
    end
    taughtBusy = false
    local text = best or any
    taughtSaid[key] = text or false
    teachNote(key, #ids .. " spells of that name; " .. (best and "rank matched" or any and "rank NOT matched, first used" or "none described"))
    if text and tip:IsShown() then
        local ok, _, link = pcall(tip.GetItem, tip)
        if ok and plain(link) and link:find("item:" .. key .. ":", 1, true) then
            taughtLines(tip, text)
            pcall(tip.Show, tip)
        end
    end
end
local function scan(key, names, rank, tip)
    taughtBusy = true
    local ids, at = {}, 1
    local getName = C_Spell.GetSpellName
    local function step()
        local to = math.min(at + SCAN_STEP - 1, SCAN_TO)
        for id = at, to do
            local ok, n = pcall(getName, id)
            if ok and n and not issecretvalue(n) and names[n] and #ids < 40 then ids[#ids + 1] = id end
        end
        at = to + 1
        if at <= SCAN_TO then C_Timer.After(0, step) else settle(key, ids, rank, tip, 0) end
    end
    step()
end
local function taught(tip, data)
    if type(data) ~= "table" or type(data.lines) ~= "table" then return end
    if not (C_Spell and C_Spell.GetSpellName and C_Spell.GetSpellDescription and C_Spell.GetSpellSubtext) then return end
    local LT = Enum and Enum.TooltipDataLineType
    local learnType = LT and LT.ItemSpellTriggerLearn
    local said
    for _, ln in ipairs(data.lines) do
        local lt = plain(ln.leftText)
        local what = lt and lt:match("^[^:]+: (Teach.+)$")
        if what or (learnType and ln.type == learnType and lt) then said = what or lt break end
    end
    local key = type(data.id) == "number" and data.id or nil
    if not (said and key) then return end
    local text = taughtSaid[key]
    if text then return taughtLines(tip, text) end
    if text == false or taughtBusy then return end
    local name, rank = said:match("^Teach%a* (.-) %((.-)%)%.?$")
    if not name then name = said:match("^Teach%a* (.-)%.?$") end
    if not plain(name) then taughtSaid[key] = false return end
    local names = { [name] = true }
    local rest = name:match("^%S+ (.+)$")
    if rest then names[rest] = true end
    scan(key, names, rank, tip)
end

local function onItem(tip, data)
    pcall(taught, tip, data)
    -- (First, and whatever follows: the "Equipped" comparison tooltips
    -- can't say which item they hold, and gave up below before this ran.)
    pcall(markStats, tip)
    -- (The comparison's gains and losses are written after this: once more
    -- on the next frame, and the tooltip laid out again if that changed it.)
    C_Timer.After(0, function()
        if not tip:IsShown() then return end
        local okM, did = pcall(markStats, tip, true)
        if okM and did then pcall(tip.Show, tip) end
    end)
    local ok, _, link = pcall(tip.GetItem, tip)
    if not ok or not link or issecretvalue(link) then return end
    local q = C_Item and C_Item.GetItemQualityByID and C_Item.GetItemQualityByID(link)
    local c = q and ITEM_QUALITY_COLORS and ITEM_QUALITY_COLORS[q]
    if c and q > 1 then setBorder(tip, c.r, c.g, c.b) end
end

-- The focus frame in the tooltip's corner (0.1.852, seen: with the focus
-- frame standing over the totems, a tooltip lay across its right end). The
-- frame stands in that corner whenever it makes way for the totems or for a
-- pet's panel. Given the corner (x: the tooltip's right edge, y: its bottom
-- edge, in the screen's units), this is the height the tooltip's bottom
-- edge goes to instead, just over the frame and its portrait, or nil while
-- the frame is not up or is nowhere near. A tooltip's width is not known
-- when it is placed, so "near" is anywhere a tooltip could reach.
local TIP_REACH, TIP_OVER = 400, 6
function ns.TipOverFocus(fo, x, y)
    if not (fo and fo.IsShown and fo:IsShown() and fo.GetLeft) then return nil end
    local l, r, t, b = fo:GetLeft(), fo:GetRight(), fo:GetTop(), fo:GetBottom()
    local s, us = fo:GetEffectiveScale(), UIParent:GetEffectiveScale()
    for _, v in ipairs({ l or false, r or false, t or false, b or false, s or false, us or false }) do
        if type(v) ~= "number" or issecretvalue(v) then return nil end
    end
    local k = s / us
    l, r, t, b = l * k, r * k, t * k, b * k
    local av = fo.avatar
    if av and av.IsShown and av:IsShown() and av.GetTop then
        local at, as = av:GetTop(), av:GetEffectiveScale()
        if type(at) == "number" and type(as) == "number" and not issecretvalue(at) and not issecretvalue(as) then
            t = math.max(t, at * as / us)
        end
    end
    if l >= x or r <= x - TIP_REACH then return nil end -- (beside the tooltip's column)
    if t <= y or b >= y + TIP_REACH then return nil end -- (under the corner, or far above it)
    return t + TIP_OVER
end

-- Bag tiles in the tooltip's corner (0.1.1068). Seen, with a picture: a
-- herb pouch's card stood in this corner (with separate bags, a card that
-- does not fit the stack's height starts a new column to the LEFT of the
-- bags, at the bottom), and the tooltip of a tile in it lay over the card:
-- "i can't see what i'm doing". Given the corner (x: the tooltip's right
-- edge, y: its bottom edge) and the frames that hold bag tiles, this is
-- where the right edge goes instead: just left of every one of them that
-- stands in the tooltip's column, the next column over too.
local TIP_GAP = 8
local function tipNum(v) return type(v) == "number" and not issecretvalue(v) end
function ns.TipLeftOf(x, y, boxes)
    if type(boxes) ~= "table" then return x end
    local us = UIParent:GetEffectiveScale()
    if not tipNum(us) then return x end
    for _ = 1, 8 do
        local moved = false
        for i = 1, #boxes do
            local f = boxes[i]
            if f and f.IsShown and f:IsShown() and f.GetLeft then
                local l, r, t, b, s = f:GetLeft(), f:GetRight(), f:GetTop(), f:GetBottom(), f:GetEffectiveScale()
                if tipNum(l) and tipNum(r) and tipNum(t) and tipNum(b) and tipNum(s) then
                    local k = s / us
                    l, r, t, b = l * k, r * k, t * k, b * k
                    if l - TIP_GAP < x and r > x - TIP_REACH and t > y and b < y + TIP_REACH then
                        x, moved = l - TIP_GAP, true
                    end
                end
            end
        end
        if not moved then break end
    end
    return x
end

-- Default tooltip position: with the console's wings up, tucked into the
-- corner where the plate's top edge meets the right wing (the damage meter /
-- objectives panel), instead of the screen's bottom-right corner. Only the
-- default anchor: tooltips that follow the cursor or that a window places
-- itself are left alone.
local function consoleCorner(tip)
    if tip ~= GameTooltip or tip:GetAnchorType() ~= "ANCHOR_NONE" then return end
    local B = ns.modules.Bars
    local plate = B and B.plate
    local wing = plate and plate.meterWell
    if not (plate and plate:IsShown() and wing and wing:IsShown()) then return end
    local x, y = wing:GetLeft(), plate:GetTop()
    if not (x and y) then return end
    x = x - 2
    -- (bag tiles may be standing in this corner: then left of them)
    local Bg = ns.modules.Bags
    if Bg and Bg.TileBoxes then
        local okB, boxes = pcall(Bg.TileBoxes)
        local okX, nx = pcall(ns.TipLeftOf, x, y + 2, okB and boxes or nil)
        if okX and type(nx) == "number" and nx < x then
            x = nx
            if MinimalUIDB then MinimalUIDB.tipcorner = (tonumber(MinimalUIDB.tipcorner) or 0) + 1 end
        end
    end
    -- (the focus frame may be standing in this corner: then on top of it)
    local UFm = ns.modules.UnitFrames
    local ok, over = pcall(ns.TipOverFocus, UFm and UFm.focus, x, y + 2)
    if ok and over then y = over - 2 end
    local k = UIParent:GetEffectiveScale() / tip:GetEffectiveScale()
    tip:ClearAllPoints()
    tip:SetPoint("BOTTOMRIGHT", UIParent, "BOTTOMLEFT", x * k, (y + 2) * k)
end

-- ── Cards inside a tooltip (0.1.803) ──────────────────────────────────────
-- Asked for, with a screenshot of the "An upgrade for" list: two characters,
-- three lines each, run together as one block of text: "tables or subcards
-- or something similar to break these up". A tooltip is a frame like any
-- other, so frames of ours can lie inside it: room is made with blank lines
-- (as the game's own GameTooltip_InsertFrame does; that one is not called,
-- it writes a field on the tooltip from our code) and a stack of cards is
-- laid over them.
--
--     ns.TipCards(tip, cards)   call after the lines above are written and
--                               before tip:Show(). False: no cards made
--                               (write lines instead).
--     a card: { badge = "3",            small disc, top left (a level)
--               badgeColor = { r, g, b }, the disc's number (white without)
--               icon = file, iconColor = { r, g, b },   an emblem after the disc
--               title = "Name",         top row, beside the disc (markup)
--               corner = "seen 2 h ago",top row, right, dim
--               label = "Cloak",        second row, dim
--               body = "+2 Armor",      second row, after the label (markup)
--               note = "from level 4" } second row, right, amber
--
-- Two rows to a card. Each card is as wide as the widest row of any, and
-- the tooltip is held at least that wide while they show. Cards go away
-- when the tooltip is cleared or hidden.
local CARD = { h = 40, gap = 4, pad = 8, orb = 16, icon = 15, top = 2, minW = 190 }
local function tipLine(tip, i)
    if tip.GetLeftLine then
        local ok, fs = pcall(tip.GetLeftLine, tip, i)
        if ok and fs then return fs end
    end
    local n = tip.GetName and tip:GetName()
    return n and _G[n .. "TextLeft" .. i] or nil
end
local function cardText(c, size, bold, col)
    local fs = c:CreateFontString(nil, "OVERLAY")
    ns:SetFont(fs, size, "", bold)
    fs:SetTextColor(col[1], col[2], col[3])
    fs:SetWordWrap(false)
    return fs
end
local AMBER = { 0.88, 0.69, 0.38 }
local function tipCard(tip, k)
    local st = tip.__muiCards
    if not st then
        st = { cards = {} }
        tip.__muiCards = st
        st.holder = CreateFrame("Frame", nil, tip)
        st.holder:SetFrameLevel(tip:GetFrameLevel() + 3)
        st.holder:Hide()
        local function away(self)
            local s = self.__muiCards
            if not s.up then return end
            s.up = false
            s.holder:Hide()
            pcall(self.SetMinimumWidth, self, 0)
        end
        -- (0.1.804, seen in the first screenshot: the cards ended about
        -- sixteen short of the tooltip's right margin. How much the game
        -- adds to the least width is not in its Lua, so the cards take the
        -- tooltip's real inner width once it has one: as far from the
        -- right edge as the lines start from the left. Never narrower than
        -- their widest row.)
        local function fit(self)
            local s = self.__muiCards
            if not (s.up and s.first) then return end
            local ok, l, tl, w = pcall(function() return s.first:GetLeft(), self:GetLeft(), self:GetWidth() end)
            if not ok then return end
            -- (0.1.808: a tooltip not yet laid out has no left edge. The
            -- three were looked at with ipairs over a list, which stops at
            -- the first nil: nothing was looked at, the sum below failed,
            -- and the whole list fell back to plain lines.)
            local function known(v) return type(v) == "number" and not issecretvalue(v) end
            if not (known(l) and known(tl) and known(w)) then return end
            s.holder:SetWidth(math.max(s.wide, math.floor(w - 2 * (l - tl) + 0.5)))
        end
        st.fit = function() fit(tip) end
        tip:HookScript("OnShow", fit)
        tip:HookScript("OnSizeChanged", fit)
        -- (and once on the next frame: a tooltip shown again at the size it
        -- had fires neither)
        st.holder:SetScript("OnUpdate", function()
            if st.late then st.late = false; fit(tip) end
        end)
        tip:HookScript("OnHide", away)
        if tip:HasScript("OnTooltipCleared") then tip:HookScript("OnTooltipCleared", away) end
    end
    local c = st.cards[k]
    if c then return c, st end
    c = CreateFrame("Frame", nil, st.holder)
    ns.RoundedRect(c, -6, 0, 7, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(c, -5, 1, 6, 0.105, 0.105, 0.12, 1)
    c.ring = c:CreateTexture(nil, "ARTWORK", nil, 0)
    c.ring:SetTexture("Interface/AddOns/Meniscus/Media/circle.tga")
    c.ring:SetSize(CARD.orb, CARD.orb)
    c.ring:SetPoint("LEFT", c, "TOPLEFT", CARD.pad, -12)
    c.ring:SetVertexColor(T.border[1], T.border[2], T.border[3], 1)
    c.disc = c:CreateTexture(nil, "ARTWORK", nil, 1)
    c.disc:SetTexture("Interface/AddOns/Meniscus/Media/circle.tga")
    c.disc:SetPoint("TOPLEFT", c.ring, "TOPLEFT", 1.5, -1.5)
    c.disc:SetPoint("BOTTOMRIGHT", c.ring, "BOTTOMRIGHT", -1.5, 1.5)
    c.disc:SetVertexColor(0.17, 0.17, 0.19, 1)
    c.badge = cardText(c, 9, true, T.text)
    c.badge:SetPoint("CENTER", c.ring, "CENTER", 0, 0)
    c.icon = c:CreateTexture(nil, "ARTWORK", nil, 2)
    c.icon:SetSize(CARD.icon, CARD.icon)
    c.title = cardText(c, 12, true, T.text)
    c.corner = cardText(c, 10, false, T.textDim)
    c.corner:SetPoint("RIGHT", c, "TOPRIGHT", -CARD.pad, -12)
    c.label = cardText(c, 11, false, T.textDim)
    c.body = cardText(c, 11, false, T.text)
    c.note = cardText(c, 10, false, AMBER)
    c.note:SetPoint("RIGHT", c, "BOTTOMRIGHT", -CARD.pad, 12)
    st.cards[k] = c
    return c, st
end
local function width(fs)
    local ok, w = pcall(fs.GetStringWidth, fs)
    return ok and type(w) == "number" and not issecretvalue(w) and w or 0
end
local WHITE = { 1, 1, 1 }
function ns.TipCards(tip, cards)
    if not (tip and type(cards) == "table" and #cards > 0 and tip.SetMinimumWidth) then return false end
    local ok, res = pcall(function()
        local n0 = tip:NumLines()
        tip:AddLine(" ")
        local first = tipLine(tip, n0 + 1)
        if not first then return false end
        local st
        -- Each card's texts, and the widest row of all.
        local wide = CARD.minW
        for k, d in ipairs(cards) do
            local c
            c, st = tipCard(tip, k)
            local hasBadge = d.badge ~= nil and d.badge ~= ""
            c.ring:SetShown(hasBadge); c.disc:SetShown(hasBadge); c.badge:SetShown(hasBadge)
            c.badge:SetText(hasBadge and tostring(d.badge) or "")
            local bc = type(d.badgeColor) == "table" and d.badgeColor or T.text
            c.badge:SetTextColor(bc[1], bc[2], bc[3])
            -- (the second row starts after the disc: the disc is a margin)
            local x2 = CARD.pad + (hasBadge and (CARD.orb + 6) or 0)
            local x = x2
            -- (0.1.874: a thing's own picture, by its number, is drawn
            -- in its own colours unless a colour is given)
            local picture = type(d.icon) == "number"
            local hasIcon = type(d.icon) == "string" or picture
            c.icon:SetShown(hasIcon)
            if hasIcon then
                local ic = type(d.iconColor) == "table" and d.iconColor or (picture and WHITE) or T.text
                c.icon:SetTexture(d.icon)
                c.icon:SetVertexColor(ic[1], ic[2], ic[3], 1)
                c.icon:ClearAllPoints()
                c.icon:SetPoint("LEFT", c, "TOPLEFT", x, -12)
                x = x + CARD.icon + 5
            end
            c.title:ClearAllPoints()
            c.title:SetPoint("LEFT", c, "TOPLEFT", x, -12)
            c.title:SetText(d.title or "")
            c.corner:SetText(d.corner or "")
            c.label:ClearAllPoints()
            c.label:SetPoint("LEFT", c, "BOTTOMLEFT", x2, 12)
            c.label:SetText(d.label or "")
            local lw = width(c.label)
            -- (0.1.828, seen once, on the first tooltip after a reload:
            -- "Legs" with the gain drawn over it. The body stood at an
            -- offset worked out from the label's width, and that width read
            -- as nothing the first time. It hangs on the label's right end
            -- now, wherever that turns out to be. MinimalUIDB.tipzero
            -- counts the times a label with words read as nothing wide.)
            c.body:ClearAllPoints()
            if (d.label or "") ~= "" then
                c.body:SetPoint("LEFT", c.label, "RIGHT", 8, 0)
                if lw <= 0 and MinimalUIDB then MinimalUIDB.tipzero = (tonumber(MinimalUIDB.tipzero) or 0) + 1 end
            else
                c.body:SetPoint("LEFT", c, "BOTTOMLEFT", x2, 12)
            end
            c.body:SetText(d.body or "")
            c.note:SetText(d.note or "")
            local cw, nw = width(c.corner), width(c.note)
            local top = x + width(c.title) + (cw > 0 and (14 + cw) or 0) + CARD.pad
            local bottom = x2 + (lw > 0 and (lw + 8) or 0) + width(c.body) + (nw > 0 and (14 + nw) or 0) + CARD.pad
            wide = math.max(wide, top, bottom)
        end
        wide = math.ceil(wide)
        -- Room: blank lines, enough of them for the stack; what is over
        -- goes into the cards' height, so the stack fills its room.
        local okL, lh = pcall(first.GetLineHeight, first)
        lh = okL and type(lh) == "number" and not issecretvalue(lh) and lh >= 6 and math.floor(lh + 0.5) or 12
        local n = #cards
        local need = CARD.top + n * CARD.h + (n - 1) * CARD.gap
        local lines = math.ceil((need + 2) / (lh + 2))
        for _ = 2, lines do tip:AddLine(" ") end
        local room = lines * lh + (lines - 1) * 2
        local h = CARD.h + math.floor((room - need) / n)
        for k = n + 1, #st.cards do st.cards[k]:Hide() end
        local holder = st.holder
        holder:ClearAllPoints()
        holder:SetPoint("TOPLEFT", first, "TOPLEFT", 0, -CARD.top)
        holder:SetSize(wide, room - CARD.top)
        for k = 1, n do
            local c = st.cards[k]
            c:ClearAllPoints()
            c:SetPoint("TOPLEFT", holder, "TOPLEFT", 0, -(k - 1) * (h + CARD.gap))
            c:SetPoint("TOPRIGHT", holder, "TOPRIGHT", 0, -(k - 1) * (h + CARD.gap))
            c:SetHeight(h)
            c:Show()
        end
        -- (wide enough whatever the game adds; the cards then take what
        -- the tooltip really has, see `fit`)
        tip:SetMinimumWidth(wide + 20)
        st.up, st.first, st.wide, st.late = true, first, wide, true
        holder:Show()
        st.fit()
        return true
    end)
    if not ok then
        if MinimalUIDB then MinimalUIDB.tipcards = tostring(res):sub(1, 200) end
        if tip.__muiCards then tip.__muiCards.holder:Hide() end
        return false
    end
    return res
end

function TT:OnInit(db)
    self.db = db
    if GameTooltip_SetDefaultAnchor then
        hooksecurefunc("GameTooltip_SetDefaultAnchor", function(tip) pcall(consoleCorner, tip) end)
    end
    for _, name in ipairs(TIPS) do pcall(style, _G[name]) end
    styleFonts()
    pcall(styleHealthBar)

    -- Border resets when a tooltip is cleared (before it's filled); the
    -- unit/item handlers tint it while it's being filled.
    for _, name in ipairs(TIPS) do
        local tip = _G[name]
        if tip then
            tip:HookScript("OnShow", function(self)
                style(self); zero(self.NineSlice)
                if IS_CARD[name] and not self.__menMarking then
                    C_Timer.After(0, function()
                        if not self:IsShown() then return end
                        local okM, did = pcall(markStats, self, true)
                        if TT.trace then TT.trace(name .. " late road: marked=" .. tostring(did) .. (okM and "" or " FAILED")) end
                        if okM and did then
                            self.__menMarking = true
                            pcall(self.Show, self)
                            self.__menMarking = nil
                        end
                    end)
                end
            end)
            pcall(tip.HookScript, tip, "OnTooltipCleared", function(self)
                setBorder(self, unpack(T.border))
                -- (0.1.795: nothing of ours is taken down here, the card is
                -- only noted as filled anew: afterTick looks at it)
                self.__menDirty = true
            end)
        end
    end
    -- (0.1.786, seen: the emblems on the "currently equipped" card's
    -- gains and losses blinked twice a second. The game refills that card
    -- every time the main tooltip refreshes (TooltipComparisonManager:
    -- RefreshItems clears and rewrites its lines), and the emblems came
    -- back only a frame later through the OnShow road above. They are put
    -- back in the same breath now, right after the game's refill; the
    -- OnShow road stays for whatever shows the card another way.)
    -- WHAT HAPPENS, FRAME BY FRAME (0.1.790). Three fixes for the blinking
    -- emblems on the auction house's comparison card were reasoned and
    -- wrong. So it is watched: the first time the card comes up with the
    -- auction house open, three seconds are written down: each show, hide
    -- and refill of the card, and at every drawn frame whether the card is
    -- up, whether its last line carries the gap, and whether an emblem
    -- picture is up. Record: MinimalUIDB.cmptrace.
    do
        local log, frame, untilT, last
        local clears = 0
        local watcher = CreateFrame("Frame")
        local function state()
            local tip = _G.ShoppingTooltip1
            local n = tip:NumLines() or 0
            local fs = _G["ShoppingTooltip1TextLeft" .. n]
            local text = fs and fs:GetText()
            local up = 0
            for _, t in pairs(tip.__menMarks or {}) do if t:IsShown() then up = up + 1 end end
            return (tip:IsShown() and "card up" or "card DOWN") .. " | lines " .. n
                .. " | last line " .. ((type(text) == "string" and text:sub(1, 1) == " ") and "gapped" or "PLAIN")
                .. " | emblems up " .. up
                .. " | alpha " .. string.format("%.2f", tip:GetAlpha() or -1)
        end
        local function say(s)
            if log and #log < 400 then log[#log + 1] = string.format("f%d %.3f %s", frame, GetTime(), s) end
        end
        local function start()
            if log or not MinimalUIDB then return end
            log = { "v" .. tostring(ns.version) .. " " .. date("%H:%M:%S") }
            MinimalUIDB.cmptrace = log
            frame, untilT, last = 0, GetTime() + 3, nil
            TT.trace = say
            watcher:SetScript("OnUpdate", function()
                frame = frame + 1
                local ok, s = pcall(state)
                s = ok and s or ("could not look: " .. tostring(s))
                if s ~= last then last = s; say("AT FRAME: " .. s) end
                if GetTime() > untilT then
                    watcher:SetScript("OnUpdate", nil)
                    TT.trace = nil
                    say("end of the watch, " .. frame .. " frames")
                end
            end)
        end
        local st = _G.ShoppingTooltip1
        if st then
            st:HookScript("OnShow", function()
                local ah = _G.AuctionHouseFrame or _G.AuctionFrame
                if not log and ah and ah.IsShown and ah:IsShown() then start() end
                if TT.trace then TT.trace("card: shown") end
            end)
            st:HookScript("OnHide", function() if TT.trace then TT.trace("card: hidden") end end)
            pcall(st.HookScript, st, "OnTooltipCleared", function()
                if not TT.trace then return end
                -- (0.1.795: the first few times, by whom: what the unseen refill is)
                clears = clears + 1
                local by = ""
                if clears <= 6 and debugstack then
                    local ok, s = pcall(debugstack, 2, 8, 0)
                    by = ok and (" BY " .. tostring(s):gsub("%s*\n%s*", " < ")) or ""
                end
                TT.trace("card: cleared" .. by)
            end)
        end
        GameTooltip:HookScript("OnShow", function() if TT.trace then TT.trace("main tooltip: shown") end end)
        GameTooltip:HookScript("OnHide", function() if TT.trace then TT.trace("main tooltip: hidden") end end)
    end
    if type(GameTooltip_AddHighlightLine) == "function" then
        hooksecurefunc("GameTooltip_AddHighlightLine", function(tip, text)
            local ok, e = pcall(markDeltaLine, tip, text)
            if TT.trace then
                local okN, nm = pcall(function() return tip:GetName() end)
                TT.trace("line written on " .. tostring(okN and nm) .. ": " .. (ok and "looked at" or ("FAILED " .. tostring(e))))
            end
        end)
    end
    if type(TooltipComparisonManager) == "table" and type(TooltipComparisonManager.RefreshItems) == "function" then
        pcall(hooksecurefunc, TooltipComparisonManager, "RefreshItems", TT.CardsRefilled)
    end
    -- (who looks at a card before the frame is drawn: "The comparison
    -- cards, every pair of them" above)
    TT.HangLooks()
    if TooltipDataProcessor and Enum and Enum.TooltipDataType then
        TooltipDataProcessor.AddTooltipPostCall(Enum.TooltipDataType.Unit, function(tip) pcall(onUnit, tip) end)
        TooltipDataProcessor.AddTooltipPostCall(Enum.TooltipDataType.Item, function(tip, data) pcall(onItem, tip, data) end)
    else
        GameTooltip:HookScript("OnTooltipSetUnit", function(tip) pcall(onUnit, tip) end)
        GameTooltip:HookScript("OnTooltipSetItem", function(tip) pcall(onItem, tip) end)
    end
end
