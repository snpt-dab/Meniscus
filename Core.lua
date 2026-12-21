local ADDON, ns = ...

-- Every file makes its frames through this (each starts with
-- "local CreateFrame = ns.CreateFrame"), so trace mode (Perf.lua) can time
-- the handlers set on our own frames without touching anyone else's.
-- Frames made before the saved settings have loaded are kept in a list with
-- where they were made; Perf.lua picks the list up and clears it. With
-- tracing off this only passes through.
local rawCreateFrame = CreateFrame
ns.madeFrames, ns.madeSites = {}, {}
function ns.CreateFrame(...)
    local f = rawCreateFrame(...)
    local list = ns.madeFrames
    if list then
        list[#list + 1] = f
        ns.madeSites[#list] = debugstack(2, 1, 0)
    elseif ns.traceFrame then
        ns.traceFrame(f)
    end
    return f
end
local CreateFrame = ns.CreateFrame
_G.MinimalUI = ns
_G.Meniscus = ns

ns.name = ADDON
ns.modules = {}
ns.order = {}

local defaults = { profiles = {}, chars = {} }

-- ── Profiles ──────────────────────────────────────────────────────────────
-- Module settings live in MinimalUIDB.profiles[name]; each character picks
-- one (MinimalUIDB.chars[Name-Realm], default "Default"). ns.db is a view of
-- MinimalUIDB whose .modules is the active profile, so modules don't care.
local function deepcopy(t)
    if type(t) ~= "table" then return t end
    local c = {}
    for k, v in pairs(t) do c[k] = deepcopy(v) end
    return c
end
ns.deepcopy = deepcopy

-- (0.1.666: GetRealmName() answers the realm on some logins and "" on
-- others in this client, so everything kept per character was kept twice,
-- under "Name-Realm" and under "Name-": a tooltip said "X has 8" two times
-- over. The realm is now remembered once seen (MinimalUIDB.realmName) and
-- used whenever the game gives none, and the "Name-" records are folded
-- into "Name-Realm" at load: mergeCharKeys below.)
-- (0.1.826) WHICH NUMBERS ARE THE BAGS YOU CARRY, AND WHICH THE BANK'S.
-- Reported with a screenshot: "Stack from bags" said nothing in the bags was
-- held by the bank, with Pyrite in the mining pack and in the bank. The
-- saved bag layouts say why: on this game a character carries the backpack,
-- four bags AND one more (number 5, where both characters on file hold a
-- profession bag), and the walk stopped at four. The game's own source
-- (Constants.lua): NUM_TOTAL_EQUIPPED_BAG_SLOTS = NUM_BAG_SLOTS +
-- NUM_REAGENTBAG_SLOTS, and the bank's bags start after THAT
-- (ITEM_INVENTORY_BANK_BAG_OFFSET), not after NUM_BAG_SLOTS: four places
-- of ours took bag 5 for the bank's first bag. One answer for everybody:
function ns.BagLast()
    local total = _G.NUM_TOTAL_EQUIPPED_BAG_SLOTS
    if type(total) == "number" then return total end
    local last = type(_G.NUM_BAG_SLOTS) == "number" and _G.NUM_BAG_SLOTS or 4
    local extra = _G.NUM_REAGENTBAG_SLOTS
    return last + (type(extra) == "number" and extra > 0 and extra or 0)
end
function ns.BankBagFirst()
    local off = _G.ITEM_INVENTORY_BANK_BAG_OFFSET
    return (type(off) == "number" and off or ns.BagLast()) + 1
end
-- (0.1.857) THE BANK'S OWN SLOTS, AND A BANK KEPT IN TABS. Seen in the
-- Roster's bank view: a first "bag" of 32 empty slots, then a crate named
-- "Character Bank Tab Bag (DNT)" holding everything. READ in the game's own
-- bag numbers (BagIndexConstantsDocumentation.lua): on this game -1 is the
-- KEYRING (those 32 slots), there is no bank container of the old kind,
-- and the bank is tabs: containers 6 to 14 (CharacterBankTab_1..9), which
-- are also the numbers the old "bank bag" walk went by. So the keyring was
-- taken for the bank's own slots, and every tab was counted twice (once by
-- its number, once as a tab): each character's saved bank counts were
-- double. One answer for everybody:
function ns.BankOwn()     -- the bank's own container, or nil where the game has none
    local b, idx = _G.BANK_CONTAINER, Enum and Enum.BagIndex
    if type(b) ~= "number" then b = idx and idx.Bank end
    if type(b) ~= "number" then b = -1 end
    if idx and idx.Keyring == b then return nil end
    return b
end
function ns.BankInTabs()  -- this game keeps a character's bank in tabs
    return (C_Bank and type(C_Bank.FetchPurchasedBankTabData) == "function"
        and Enum and Enum.BankType and Enum.BankType.Character ~= nil) and true or false
end
function ns.BankTabs()    -- the tabs bought (the game's own list: ID, name, icon), or nil
    if not ns.BankInTabs() then return nil end
    local ok, tabs = pcall(C_Bank.FetchPurchasedBankTabData, Enum.BankType.Character)
    if ok and type(tabs) == "table" and #tabs > 0 then return tabs end
    return nil
end
-- ── end of bag numbers
local function liveRealm()
    local ok, r = pcall(GetRealmName)
    if ok and type(r) == "string" and not (issecretvalue and issecretvalue(r)) and r ~= "" then return r end
end
function ns:RealmName()
    local r = liveRealm()
    local db = MinimalUIDB
    if r then
        if db then db.realmName = r end
        return r
    end
    return db and type(db.realmName) == "string" and db.realmName or ""
end
function ns:CharKey()
    return (UnitName("player") or "?") .. "-" .. ns:RealmName()
end
local function deepmerge(w, l)
    for k, v in pairs(l) do
        if w[k] == nil then w[k] = v
        elseif type(w[k]) == "table" and type(v) == "table" then deepmerge(w[k], v) end
    end
    return w
end
local function mergeCharKeys(db)
    local realm = liveRealm() or (type(db.realmName) == "string" and db.realmName ~= "" and db.realmName) or nil
    if not realm then
        -- Not seen this session and not remembered: the realm most of
        -- the kept records carry.
        local seen, best, bestN = {}, nil, 0
        for name, t in pairs(db) do
            if type(t) == "table" and name ~= "profiles" then
                for k in pairs(t) do
                    local r = type(k) == "string" and k:match("^[^%-]+%-(.+)$")
                    if r then
                        seen[r] = (seen[r] or 0) + 1
                        if seen[r] > bestN then best, bestN = r, seen[r] end
                    end
                end
            end
        end
        realm = best
    end
    if not realm then return end
    db.realmName = realm
    -- Which of a pair is the newer: the kind of key this login would
    -- have written, had nothing changed.
    local bareWins = not liveRealm()
    local moved, folded = 0, 0
    for name, t in pairs(db) do
        if type(t) == "table" and name ~= "profiles" then
            local bare = {}
            for k in pairs(t) do
                if type(k) == "string" and k:match("^[^%-]+%-$") then bare[#bare + 1] = k end
            end
            for _, k in ipairs(bare) do
                local nk = k .. realm
                local a, b = t[k], t[nk]
                if b == nil then
                    t[nk] = a
                    moved = moved + 1
                else
                    folded = folded + 1
                    local w, l = a, b
                    if not bareWins then w, l = b, a end
                    if type(w) == "table" and type(l) == "table" and name ~= "inv" then
                        t[nk] = deepmerge(w, l) -- (what you own is taken whole from the newer: a sum of two bags would be wrong)
                    else
                        t[nk] = w
                    end
                end
                t[k] = nil
            end
        end
    end
    if moved + folded > 0 then
        db.keymerge = date("%Y-%m-%d %H:%M") .. ": " .. moved .. " records renamed, " .. folded .. " doubled ones folded"
    end
end

local function activateProfile()
    local db = MinimalUIDB
    -- Older versions kept settings in MinimalUIDB.modules: that becomes "Default".
    if db.modules then
        db.profiles.Default = db.profiles.Default or db.modules
        db.modules = nil
    end
    db.profiles.Default = db.profiles.Default or {}
    local name = db.chars[ns:CharKey()] or "Default"
    if not db.profiles[name] then name = "Default" end
    ns.profile = name
    ns.db = setmetatable({ modules = db.profiles[name] }, { __index = db, __newindex = db })
end

function ns:ProfileNames()
    local list = {}
    for name in pairs(MinimalUIDB.profiles) do table.insert(list, name) end
    table.sort(list, function(a, b)
        if a == "Default" then return true elseif b == "Default" then return false end
        return a < b
    end)
    return list
end

-- Switch this character to profile `name` (copying the current one into it
-- when it doesn't exist yet). Needs a reload; done right away.
function ns:UseProfile(name, copy)
    local db = MinimalUIDB
    if not db.profiles[name] then
        db.profiles[name] = copy and deepcopy(db.profiles[ns.profile]) or {}
    end
    db.chars[ns:CharKey()] = name
    ReloadUI()
end

local function merge(dst, src)
    for k, v in pairs(src) do
        if type(v) == "table" then
            if type(dst[k]) ~= "table" then dst[k] = {} end
            merge(dst[k], v)
        elseif dst[k] == nil then
            dst[k] = v
        end
    end
end

-- FEATURES ON THE SHELF: whole features kept in the code but switched off
-- for everyone, by name. `true` here brings one back as it was (then
-- /reload). A feature that is off shows NOWHERE: no window, no pill, no
-- command, no help line, no setting, no guide card, no patch note, and
-- nothing of it runs; what it saved stays in the saved file untouched.
-- Each file asks `ns.Feature("name")`; a setting's row, a guide card and a
-- help line say `feature = "name"` (Panel.lua, Guide.lua) and are left out,
-- the versions whose notes were about it are listed in Notes.lua
-- (`ns.NOTES_OF`).
--   arena   the card game on the bestiary (Arena.lua; 0.1.912 to 0.1.917).
--           Shelved 0.1.918, the player: "that was a fun diversion for a
--           bit, let's table the whole arena thing and feature flag it and
--           disable for now".
--           ON AGAIN, FOR EVERYONE (0.1.1145): it grew in a thread of its
--           own, on this machine alone (the saved file's word, below),
--           and is called Curios on screen. The player: "let's flip the
--           switch to include Curios alongside the main addon for
--           testers". `false` shelves it again.
ns.FEATURES = { arena = true }
function ns.Feature(name) return ns.FEATURES[name] == true end
-- THIS MACHINE'S OWN WORD (0.1.927; the Arena is worked on in a thread of
-- its own and has to be played without a tracked file differing from what
-- testers get). The saved file may say `features = { arena = true }`: that
-- brings a shelved feature back on this machine alone. `/men feature
-- <name> on | off` writes it (in no help line and no guide card: a tester
-- is not told of a thing that is put away), then /reload.
-- The saved file is read AFTER every file of the addon has run, so what a
-- file does as it loads about a shelved feature (take a settings row, a
-- guide card, a patch note away) is handed to `ns.Shelve(fn)` and done by
-- `ns.OpenShelf(db)`, once, as the saved file arrives (ADDON_LOADED, before
-- anything is built or shown). Handed over later than that, it is done at
-- once. Only a name in `ns.FEATURES` counts, and only `true`.
ns.shelf = {}
function ns.Shelve(fn)
    if ns.shelf then ns.shelf[#ns.shelf + 1] = fn else pcall(fn) end
end
function ns.OpenShelf(db)
    local own = type(db) == "table" and db.features or nil
    if type(own) == "table" then
        for name, on in pairs(own) do
            if on == true and ns.FEATURES[name] == false then
                ns.FEATURES[name] = true
                ns.featureOwn = ns.featureOwn or {}
                ns.featureOwn[name] = true
            end
        end
    end
    local list = ns.shelf
    ns.shelf = nil
    for i = 1, #(list or {}) do pcall(list[i]) end
end
function ns.FeatureCommand(rest)
    local db = MinimalUIDB
    local name, word = tostring(rest or ""):match("^%s*(%S*)%s*(%S*)")
    if name == "" then
        local names = {}
        for k in pairs(ns.FEATURES) do names[#names + 1] = k end
        table.sort(names)
        for _, k in ipairs(names) do
            local asked = type(db) == "table" and type(db.features) == "table" and db.features[k] == true
            local now = ns.Feature(k) and (ns.featureOwn and ns.featureOwn[k] and "on, for this machine alone" or "on") or "off (on the shelf)"
            local later = (asked and not ns.Feature(k)) and "; on after a /reload" or ((not asked and ns.featureOwn and ns.featureOwn[k]) and "; off after a /reload" or "")
            ns:Print(k .. ": " .. now .. later)
        end
        return
    end
    if ns.FEATURES[name] == nil then return ns:Print("No feature is called \"" .. name .. "\".") end
    if word ~= "on" and word ~= "off" then return ns:Print("/men feature " .. name .. " on | off") end
    if type(db) ~= "table" then return ns:Print("The saved settings are not there yet.") end
    if word == "on" then
        if type(db.features) ~= "table" then db.features = {} end
        db.features[name] = true
        ns:Print(name .. ": on for this machine. Type /reload to bring it in.")
    else
        if type(db.features) == "table" then
            db.features[name] = nil
            if next(db.features) == nil then db.features = nil end
        end
        ns:Print(name .. ": off for this machine. Type /reload to put it away.")
    end
end

-- Register a module. mod.OnInit(db) runs at PLAYER_LOGIN if enabled.
function ns:NewModule(name, moduleDefaults)
    local mod = { name = name, defaults = moduleDefaults or {} }
    self.modules[name] = mod
    table.insert(self.order, name)
    return mod
end

function ns:Print(...)
    print("|cff4fc3f7Meniscus|r", ...)
end

-- When the built-in defaults change, installs that already exist don't see
-- it: their profile was filled in with the defaults of the day and saved.
-- So each change of defaults is listed here as a revision: for every
-- profile that hasn't had it yet, a setting that still holds the OLD
-- default is moved to the new one (a setting someone changed themselves is
-- left as they set it). MinimalUIDB.defaultsRev[profile] remembers how far
-- a profile has come.
local DEFAULT_REVS = {
    -- 1 (2026-11-13): the author's own setup became the default.
    {
        { "Bags", "mode", "combined", "separate" },
        { "Minimap", "dome", false, true },
        { "XP", "span", "orbs", "bars" },
        { "UnitFrames", "hideBlizzard", false, true },
        { "UnitFrames", "playerStyle", "frame", "none" },
        { "UnitFrames", "player.x", -180, -310 }, { "UnitFrames", "player.y", -180, -354 },
        { "UnitFrames", "target.x", 180, 310 }, { "UnitFrames", "target.y", -180, -354 },
        { "UnitFrames", "focus.x", 196, 326 }, { "UnitFrames", "focus.y", -96, -249 },
        { "UnitFrames", "boss.x", 560, 326 }, { "UnitFrames", "boss.y", 140, 0 },
        { "UnitFrames", "portrait.dist", 1.2, 1.0 }, { "UnitFrames", "portrait.pop", 0.45, 0.35 },
        { "UnitFrames", "portrait.x", 0.06, 0.01 },
        font = { "inter", "manrope" },
    },
}
local function applyDefaultRevs(db)
    db.defaultsRev = db.defaultsRev or {}
    local fontDone = false
    for name, profile in pairs(db.profiles) do
        local have = db.defaultsRev[name] or 0
        for rev = have + 1, #DEFAULT_REVS do
            local list = DEFAULT_REVS[rev]
            for _, m in ipairs(list) do
                local t = profile[m[1]]
                local a, b = m[2]:match("^(.-)%.(.+)$")
                if t and a then t = t[a] end
                local key = b or m[2]
                if type(t) == "table" then
                    local cur = t[key]
                    local same = cur == m[3]
                        or (type(cur) == "number" and type(m[3]) == "number" and math.abs(cur - m[3]) < 0.0001)
                    if same then t[key] = m[4] end
                end
            end
            -- The font is one setting for the whole account.
            if list.font and not fontDone and db.font == list.font[1] then
                fontDone = true
                db.font, db.fontPath, db.fontBold = list.font[2], nil, nil
            end
        end
        db.defaultsRev[name] = #DEFAULT_REVS
    end
end

local f = CreateFrame("Frame")
f:RegisterEvent("ADDON_LOADED")
f:RegisterEvent("PLAYER_LOGIN")
f:SetScript("OnEvent", function(_, event, arg1)
    if event == "ADDON_LOADED" and arg1 == ADDON then
        MinimalUIDB = MinimalUIDB or {}
        pcall(ns.OpenShelf, MinimalUIDB) -- (this machine's own switches, then what waited for them)
        merge(MinimalUIDB, defaults)
        pcall(mergeCharKeys, MinimalUIDB)
        activateProfile()
        pcall(applyDefaultRevs, MinimalUIDB)
    elseif event == "PLAYER_LOGIN" then
        for _, name in ipairs(ns.order) do
            local mod = ns.modules[name]
            ns.db.modules[name] = ns.db.modules[name] or {}
            merge(ns.db.modules[name], mod.defaults)
            local mdb = ns.db.modules[name]
            if mdb.enabled ~= false and mod.OnInit then
                -- (With where it happened, kept in MinimalUIDB.moduleFail.)
                local ok, err = xpcall(mod.OnInit, function(e)
                    return tostring(e) .. "\n" .. (debugstack and debugstack(2, 12, 0) or "")
                end, mod, mdb)
                if not ok then
                    ns:Print("module", name, "failed:", (tostring(err):match("^[^\n]*")))
                    MinimalUIDB.moduleFail = MinimalUIDB.moduleFail or {}
                    MinimalUIDB.moduleFail[name] = { at = date("%Y-%m-%d %H:%M:%S"), err = tostring(err) }
                end
            end
        end
        -- Work that has to follow every module's setup, done here and now
        -- rather than a frame later: after a reload in the middle of a fight
        -- the game's combat lock comes down right after login, and a frame
        -- later is already too late to place anything protected.
        local after = ns.afterInit
        ns.afterInit = nil
        for i = 1, #after do pcall(after[i]) end
    end
end)

-- ns.AfterInit(fn): run once every module is set up, still inside login
-- (see above). Called later than that, it runs at once.
ns.afterInit = {}
function ns.AfterInit(fn)
    if ns.afterInit then ns.afterInit[#ns.afterInit + 1] = fn else pcall(fn) end
end

ns.commands = {}
ns.commands.feature = ns.FeatureCommand -- (a shelved feature on this machine alone: see ns.FEATURES)

-- ── Error recorder ────────────────────────────────────────────────────────
-- Records unique Lua errors (message + stack + count) into MinimalUIDB.errors
-- so they can be read from the SavedVariables file after a /reload.
-- Chains to the previous handler, so Blizzard's error display still works.
do
    local pending = {}
    local prev = geterrorhandler()
    seterrorhandler(function(msg, ...)
        local ok = pcall(function()
            local store = (MinimalUIDB and MinimalUIDB.errors) or pending
            local key = tostring(msg)
            local e = store[key]
            if e then
                e.count = e.count + 1
            else
                local n = 0
                for _ in pairs(store) do n = n + 1 end
                if n < 25 then
                    store[key] = { count = 1, stack = debugstack(3, 12, 0), time = date("%H:%M:%S") }
                end
            end
        end)
        if prev then return prev(msg, ...) end
    end)
    local f = CreateFrame("Frame")
    f:RegisterEvent("ADDON_LOADED")
    f:SetScript("OnEvent", function(_, _, name)
        if name ~= ns.name then return end
        MinimalUIDB = MinimalUIDB or {}
        -- (0.1.744: the last sessions' errors are kept in errorsPast, six
        -- deep. Twice the record asked for was gone because the player had
        -- logged another character in before it was read.)
        local old = MinimalUIDB.errors
        if type(old) == "table" and next(old) then
            local past = MinimalUIDB.errorsPast
            if type(past) ~= "table" then past = {}; MinimalUIDB.errorsPast = past end
            table.insert(past, 1, { v = MinimalUIDB.lastVersion, at = date("%m-%d %H:%M"), e = old })
            while #past > 6 do table.remove(past) end
        end
        MinimalUIDB.errors = {} -- fresh log each session
        for k, v in pairs(pending) do MinimalUIDB.errors[k] = v end
    end)

    -- Blocked/forbidden secure actions (taint) aren't Lua errors; record them too.
    local blocked = CreateFrame("Frame")
    blocked:RegisterEvent("ADDON_ACTION_BLOCKED")
    blocked:RegisterEvent("ADDON_ACTION_FORBIDDEN")
    blocked:SetScript("OnEvent", function(_, event, addon, func)
        local store = MinimalUIDB and MinimalUIDB.errors
        if not store then return end
        local key = event .. ": " .. tostring(addon) .. " -> " .. tostring(func)
        local e = store[key]
        if e then
            e.count = e.count + 1
        else
            store[key] = { count = 1, stack = debugstack(2, 12, 0), time = date("%H:%M:%S") }
        end
    end)

    -- (0.1.716) Why the game refused to move its stance bar in a fight, 663
    -- times in an evening, and to show bar buttons under the mouse, and
    -- blamed this addon. Its chat window, minimap, bag bar, buff frames and
    -- the rest are "Edit Mode systems", and on those SetPoint is the game's
    -- own wrapper, which ends by raising a flag on the Edit Mode manager
    -- ("an anchor changed"). Whenever one of OUR modules put such a frame
    -- back in its place, the flag was raised by us, and so carried our
    -- mark. The manager reads the flag every frame and then runs every
    -- system's "anchor changed" code: with our mark on it, what that code
    -- wrote on the action bars (their flyout direction) was marked too, and
    -- from then on the bars' own layout code counted as ours wherever it
    -- read that, which in a fight means refused.
    -- So: after any raising of that flag, if it carries an addon's mark it
    -- is taken down again (a field set to nothing carries no mark). The
    -- game's own raisings are left alone. All that is skipped is the game
    -- recomputing flyout directions for a move of ours, which moved none of
    -- its bars. "/men anchorflag old" puts this aside (after a /reload);
    -- what happened is counted in MinimalUIDB.anchorflag.
    local EM = _G.EditModeManagerFrame
    local note = function(what)
        local t = MinimalUIDB and (type(MinimalUIDB.anchorflag) == "table" and MinimalUIDB.anchorflag or {})
        if not t then return end
        MinimalUIDB.anchorflag = t
        t[what] = (t[what] or 0) + 1
    end
    if type(EM) == "table" and type(EM.OnEditModeSystemAnchorChanged) == "function" and type(issecurevariable) == "function" then
        hooksecurefunc(EM, "OnEditModeSystemAnchorChanged", function(self)
            if MinimalUIDB and MinimalUIDB.anchorFlagOld then return end
            local ok, clean = pcall(issecurevariable, self, "editModeSystemAnchorDirty")
            if not ok then return note("could not ask whose the flag is") end
            if clean then return note("raised by the game: left alone") end
            self.editModeSystemAnchorDirty = nil
            note("raised by an addon's move: taken down")
        end)
    else
        C_Timer.After(5, function() note("no Edit Mode manager, or no way to ask whose a field is: nothing done") end)
    end
end
-- WHO PLACES THE BARS AS OURS (0.1.824, MinimalUIDB.barsnap).
-- After every placing of the bottom bars by the game, the three fields of
-- each bar that the placing itself reads or writes are asked whose they
-- are. A fresh record each session (the one before under `prev`): `passes`
-- placings, `marked` of them found a field carrying an addon's mark, and
-- for the first six different findings `seen[what]` = when, the pass, in a
-- fight or not, and the calls that led to that placing. The first entry
-- names what did it. Read with Spellbook.lua, "left to the game".
do
    local BARS = { "MainActionBar", "MultiBarBottomLeft", "MultiBarBottomRight", "StanceBar", "PetActionBar",
        "MultiBarLeft", "MultiBarRight" }
    local KEYS = { "snappedToFrame", "isShownExternal", "showAllButtons" }
    local parts = {}
    local function marked()
        local n = 0
        for _, nm in ipairs(BARS) do
            local b = _G[nm]
            if type(b) == "table" then
                for _, k in ipairs(KEYS) do
                    local ok, clean = pcall(issecurevariable, b, k)
                    if ok and not clean then n = n + 1; parts[n] = nm .. "." .. k end
                end
            end
        end
        if n == 0 then return nil end
        return table.concat(parts, ", ", 1, n)
    end
    local f = CreateFrame("Frame")
    f:RegisterEvent("PLAYER_LOGIN")
    f:SetScript("OnEvent", function()
        local EM = _G.EditModeManagerFrame
        if not MinimalUIDB or type(EM) ~= "table" or type(EM.UpdateBottomActionBarPositions) ~= "function"
            or type(issecurevariable) ~= "function" then return end
        local old = MinimalUIDB.barsnap
        if type(old) == "table" then old.prev = nil else old = nil end
        local rec = { v = ns.version, passes = 0, marked = 0, seen = {}, prev = old }
        MinimalUIDB.barsnap = rec
        local kinds = 0
        hooksecurefunc(EM, "UpdateBottomActionBarPositions", function()
            rec.passes = rec.passes + 1
            if rec.marked >= 200 then return end -- (said often enough; no more words made)
            local what = marked()
            if not what then return end
            rec.marked = rec.marked + 1
            if kinds < 6 and not rec.seen[what] then
                kinds = kinds + 1
                rec.seen[what] = { at = date("%H:%M:%S"), pass = rec.passes, fight = InCombatLockdown() and true or false,
                    stack = debugstack(2, 18, 0) }
            end
        end)
    end)
end
-- WHAT OF THE GAME'S CARRIES OUR MARK (0.1.788, /men taintscan).
-- In the record of 2026-11-29: the game refused, in fights, to re-place its
-- totem bar (207 times, from the pet bar's own update), to show second-row
-- bar buttons under the mouse, and to set an attribute on a gamepad bar
-- button, each blamed on this addon. The anchor flag above is not it (its
-- count says the game raised every one). Those are the game's own paths,
-- so each of them READ something we wrote; the stacks don't say what.
-- issecurevariable(table, key) does. This lists every field of the bars,
-- their buttons and the Edit Mode manager, and every global, that is not
-- the game's own. Run once at the first refusal of a session (the state
-- as it then is) and on the command. Record: MinimalUIDB.taintscan.
do
    local done
    local function scan(why)
        if not MinimalUIDB or type(issecurevariable) ~= "function" then return end
        local out = { "v" .. tostring(ns.version) .. " " .. date("%H:%M:%S") .. " " .. tostring(why)
            .. (InCombatLockdown() and " (in a fight)" or "") }
        MinimalUIDB.taintscan = out
        local function add(s) if #out < 600 then out[#out + 1] = s end end
        local function fields(label, t)
            if type(t) ~= "table" then return end
            local n = 0
            for k in pairs(t) do
                if type(k) == "string" then
                    local ok, clean, who = pcall(issecurevariable, t, k)
                    if ok and not clean then
                        n = n + 1
                        if n <= 40 then add(label .. "." .. k .. " <- " .. tostring(who)) end
                    end
                end
            end
            if n > 40 then add(label .. ": " .. n .. " in all") end
        end
        local names = { "PetActionBar", "MultiCastActionBarFrame", "MainActionBar", "MultiBarBottomLeft",
            "MultiBarBottomRight", "MultiBarLeft", "MultiBarRight", "StanceBar", "EditModeManagerFrame",
            "EditModeUtil", "TooltipComparisonManager", "ActionBarController", "UIParent",
            "MainStatusTrackingBarContainer", "SecondaryStatusTrackingBarContainer", "OverrideActionBar",
            "GamepadMainActionBarFrame", "GamepadActionBarEditFrame",
            "GamepadMainActionBarFramePageUnitTopCenteredAnchorTopBarActionButton3",
            "MultiCastSummonSpellButton", "MultiCastRecallSpellButton" }
        for i = 1, 12 do
            names[#names + 1] = "ActionButton" .. i
            names[#names + 1] = "MultiBarBottomLeftButton" .. i
            names[#names + 1] = "MultiBarBottomRightButton" .. i
            names[#names + 1] = "MultiCastActionButton" .. i
        end
        for i = 1, 10 do
            names[#names + 1] = "PetActionButton" .. i
            names[#names + 1] = "StanceButton" .. i
        end
        for i = 1, 4 do names[#names + 1] = "MultiCastSlotButton" .. i end
        for _, nm in ipairs(names) do
            local t = _G[nm]
            fields(nm, t)
            if type(t) == "table" and type(rawget(t, "container")) == "table" then fields(nm .. ".container", t.container) end
        end
        -- the globals (ours are named Meniscus... / MinimalUI...: left out)
        local n = 0
        for k in pairs(_G) do
            if type(k) == "string" and not k:find("^Meniscus") and not k:find("^MinimalUI") and not k:find("^SLASH_") then
                local ok, clean, who = pcall(issecurevariable, k)
                if ok and not clean and who == ns.name then
                    n = n + 1
                    if n <= 150 then add("global " .. k) end
                end
            end
        end
        add("globals carrying our mark: " .. n)
    end
    local f = CreateFrame("Frame")
    f:RegisterEvent("ADDON_ACTION_BLOCKED")
    f:SetScript("OnEvent", function(_, _, addon, what)
        if done then return end
        done = true
        pcall(scan, "at the first refusal: " .. tostring(what))
    end)
    ns.commands = ns.commands or {}
    ns.commands.taintscan = function()
        pcall(scan, "asked")
        local t = MinimalUIDB and MinimalUIDB.taintscan
        ns:Print("Scan done: " .. (t and (#t - 1) or 0) .. " lines kept. /reload so they can be read.")
    end
end

ns.commands = ns.commands or {}
ns.commands.anchorflag = function(rest)
    if not MinimalUIDB then return end
    if rest and rest:find("old") then MinimalUIDB.anchorFlagOld = true elseif rest and rest:find("new") then MinimalUIDB.anchorFlagOld = nil end
    ns:Print("The Edit Mode anchor flag after our own moves: " .. (MinimalUIDB.anchorFlagOld and "left as it is, as before 0.1.716 (/men anchorflag new, then /reload)."
        or "taken down (/men anchorflag old, then /reload, puts that aside)."))
    for what, n in pairs(type(MinimalUIDB.anchorflag) == "table" and MinimalUIDB.anchorflag or {}) do ns:Print("  " .. what .. ": " .. n) end
end

-- /men profile                 list profiles (current marked)
-- /men profile use <name>      switch this character (reloads)
-- /men profile copy <name>     copy the current profile to <name> and use it
-- /men profile delete <name>   remove a profile (not the one in use / Default)
-- Put the active profile back to the built-in settings: every module's
-- options, window and frame positions, and the font. What the addon has
-- learned or been told is kept (what your characters own, restock amounts,
-- what your pet eats, bug reports). Reloads at once; the modules fill the
-- emptied profile with their defaults as they start.
function ns:ResetProfile()
    local db = MinimalUIDB
    if not db or not ns.profile then return end
    db.profiles[ns.profile] = {}
    db.font, db.fontPath, db.fontBold, db.fontInterMigrated = nil, nil, nil, nil
    db.panelPage = nil
    ReloadUI()
end
if StaticPopupDialogs then
    StaticPopupDialogs["MENISCUS_RESET"] = {
        text = "Reset Meniscus to its default settings?\n\nEvery option, frame position and the font go back to how a new install starts, for every character using the profile \"%s\". The interface reloads.",
        button1 = "Reset",
        button2 = CANCEL or "Cancel",
        OnAccept = function() ns:ResetProfile() end,
        timeout = 0, whileDead = true, hideOnEscape = true, showAlert = true,
    }
end
ns.commands.defaults = function()
    if StaticPopup_Show and StaticPopupDialogs and StaticPopupDialogs["MENISCUS_RESET"] then
        StaticPopup_Show("MENISCUS_RESET", tostring(ns.profile))
    else
        ns:ResetProfile()
    end
end

-- UI scale. The layout was designed at a UI scale of 0.65 and the game's
-- own default is far larger. The addon never changes the scale by itself:
-- the first time it finds a different one it asks, once per account
-- (MinimalUIDB.scaleAsked), and "/men scale" asks again.
local WANT_SCALE = 0.65
local function scaleNow()
    local s = UIParent and UIParent:GetEffectiveScale()
    return type(s) == "number" and s or nil
end
local function setScale()
    if InCombatLockdown() then return ns:Print("Not in combat: try /men scale again after the fight.") end
    local set = (C_CVar and C_CVar.SetCVar) or _G.SetCVar
    if not set then return ns:Print("This client won't let the UI scale be set from here: Esc > Options > Graphics > Use UI Scale.") end
    pcall(set, "useUiScale", "1")
    pcall(set, "uiScale", tostring(WANT_SCALE))
    ReloadUI()
end
if StaticPopupDialogs then
    StaticPopupDialogs["MENISCUS_SCALE"] = {
        text = "Meniscus is laid out for a UI scale of 0.65. Yours is %s, so things will look too large or too small.\n\nSet the UI scale to 0.65 now? The interface reloads. (You can change it back under Esc > Options > Graphics.)",
        button1 = "Set to 0.65",
        button2 = "Keep mine",
        OnAccept = function() setScale() end,
        timeout = 0, whileDead = true, hideOnEscape = true,
    }
end
local function offerScale(force)
    local db = MinimalUIDB
    local s = scaleNow()
    if not (db and s) then return end
    if math.abs(s - WANT_SCALE) < 0.02 then
        if force then ns:Print("The UI scale is already " .. string.format("%.2f", s) .. ".") end
        return
    end
    if db.scaleAsked and not force then return end
    db.scaleAsked = true
    if StaticPopup_Show and StaticPopupDialogs and StaticPopupDialogs["MENISCUS_SCALE"] then
        StaticPopup_Show("MENISCUS_SCALE", string.format("%.2f", s))
    else
        ns:Print("Meniscus is laid out for a UI scale of 0.65 (yours is " .. string.format("%.2f", s) .. "). /men scale sets it.")
    end
end
ns.commands.scale = function() offerScale(true) end
do
    local sf = CreateFrame("Frame")
    sf:RegisterEvent("PLAYER_ENTERING_WORLD")
    sf:SetScript("OnEvent", function(self)
        self:UnregisterAllEvents()
        C_Timer.After(5, function() if not InCombatLockdown() then pcall(offerScale) end end)
    end)
end

ns.commands.profile = function(_, raw)
    local verb, name = (raw or ""):match("^(%S*)%s*(.-)%s*$")
    verb = verb:lower()
    local db = MinimalUIDB
    if verb == "use" and name ~= "" then
        if not db.profiles[name] then return ns:Print("No profile '" .. name .. "'.") end
        ns:UseProfile(name)
    elseif verb == "copy" and name ~= "" then
        ns:UseProfile(name, true)
    elseif verb == "delete" and name ~= "" then
        if name == "Default" or name == ns.profile then return ns:Print("Can't delete that profile.") end
        db.profiles[name] = nil
        for k, v in pairs(db.chars) do if v == name then db.chars[k] = nil end end
        ns:Print("Deleted profile '" .. name .. "'.")
    else
        for _, n in ipairs(ns:ProfileNames()) do
            ns:Print((n == ns.profile and "> " or "  ") .. n)
        end
    end
end

ns.commands.errors = function()
    local n = 0
    for msg, e in pairs((MinimalUIDB and MinimalUIDB.errors) or {}) do
        n = n + 1
        ns:Print(string.format("x%d %s", e.count, msg))
    end
    if n == 0 then ns:Print("No Lua errors recorded this session.") end
end

SLASH_MINIMALUI1 = "/mui"
SLASH_MINIMALUI2 = "/men"
SLASH_MINIMALUI3 = "/meniscus"
SlashCmdList.MINIMALUI = function(msg)
    local rawCmd, raw = (msg or ""):match("^(%S*)%s*(.*)$")
    local cmd, rest = rawCmd:lower(), raw:lower()
    if cmd == "" and ns.TogglePanel then
        ns:TogglePanel()
    elseif cmd == "probe" and ns.RunProbe then
        ns:RunProbe()
    elseif ns.commands[cmd] then
        -- Catch errors so the chat box always closes and the error is visible.
        local ok, err = pcall(ns.commands[cmd], rest, raw) -- raw keeps case (profile names)
        if not ok then
            ns:Print("|cffff6666/men " .. cmd .. " failed:|r " .. tostring(err))
            local handler = geterrorhandler()
            if handler then pcall(handler, err) end -- also lands in /men errors
        end
    else
        ns:Print("Unknown command. /men opens the panel, /men help lists commands.")
    end
end

-- ── Version, and noticing a newer one ─────────────────────────────────────
-- An addon can't reach the internet, so it can't look for updates itself.
-- What it can do is tell other players' copies which version it is (hidden
-- addon messages to party / raid / guild) and listen for theirs. Hearing a
-- higher one is remembered (MinimalUIDB.newer*) and said in chat once per
-- session, until this copy has caught up. Updating itself happens outside
-- the game: "Update Meniscus.bat" in the addon folder.
do
    local PREFIX = "Meniscus"
    local meta = C_AddOns and C_AddOns.GetAddOnMetadata
    local okv, v = pcall(function() return meta and meta(ns.name, "Version") end)
    ns.version = (okv and type(v) == "string" and v) or "?"
    -- The last number of the version counts changes ("0.1.172" -> 172).
    ns.build = tonumber(ns.version:match("(%d+)$")) or 0

    local HOW = "To update: close the game and double-click \"Update Meniscus\" in the Meniscus addon folder."
    function ns.NewerVersion()
        local db = MinimalUIDB
        if db and (db.newerBuild or 0) > ns.build then return db.newerVersion or "?", db.newerFrom end
    end
    local function say()
        local nv, from = ns.NewerVersion()
        if nv then
            ns:Print("|cffffd36bA newer version is out:|r " .. nv .. " (you have " .. ns.version .. ")"
                .. (from and (", seen on " .. from) or "") .. ". " .. HOW)
        else
            ns:Print("Version " .. ns.version .. ". No newer version seen from other players. " .. HOW)
        end
    end
    ns.commands = ns.commands or {}
    ns.commands.version = say

    local lastSend = {}
    local function send(channel, target)
        if ns.build == 0 or not (C_ChatInfo and C_ChatInfo.SendAddonMessage) then return end
        local key, now = channel .. (target or ""), GetTime()
        if lastSend[key] and now - lastSend[key] < 60 then return end
        lastSend[key] = now
        pcall(C_ChatInfo.SendAddonMessage, PREFIX, "V:" .. ns.build .. ":" .. ns.version, channel, target)
    end
    local function announce()
        if IsInRaid and IsInRaid() then send("RAID") elseif IsInGroup and IsInGroup() then send("PARTY") end
        if IsInGuild and IsInGuild() then send("GUILD") end
    end

    local told = false
    local function heard(msg, sender)
        if type(msg) ~= "string" or (issecretvalue and (issecretvalue(msg) or issecretvalue(sender))) then return end
        local b, ver = msg:match("^V:(%d+):(%S+)")
        b = tonumber(b)
        if not b or not MinimalUIDB then return end
        local who = type(sender) == "string" and (Ambiguate and Ambiguate(sender, "short") or sender) or nil
        if who and who == UnitName("player") then return end
        if b > ns.build then
            if b > (MinimalUIDB.newerBuild or 0) then
                MinimalUIDB.newerBuild, MinimalUIDB.newerVersion, MinimalUIDB.newerFrom = b, ver:sub(1, 20), who
            end
            if not told then told = true; say() end
        elseif b < ns.build and type(sender) == "string" then
            -- Theirs is older: tell them directly, so they hear about it
            -- even if they joined after our last announcement.
            send("WHISPER", sender)
        end
    end

    local ef = CreateFrame("Frame")
    ef:RegisterEvent("PLAYER_ENTERING_WORLD")
    ef:RegisterEvent("GROUP_ROSTER_UPDATE")
    ef:RegisterEvent("CHAT_MSG_ADDON")
    local first = true
    ef:SetScript("OnEvent", function(_, event, prefix, msg, _, sender)
        if event == "CHAT_MSG_ADDON" then
            if prefix == PREFIX then pcall(heard, msg, sender) end
        elseif event == "PLAYER_ENTERING_WORLD" then
            if first then
                first = false
                if C_ChatInfo and C_ChatInfo.RegisterAddonMessagePrefix then
                    pcall(C_ChatInfo.RegisterAddonMessagePrefix, PREFIX)
                end
                local db = MinimalUIDB
                if db and db.newerBuild and db.newerBuild <= ns.build then
                    db.newerBuild, db.newerVersion, db.newerFrom = nil, nil, nil
                end
                -- A reminder at login while this copy is still behind.
                C_Timer.After(10, function()
                    if ns.NewerVersion() and not told then told = true; say() end
                end)
                -- Said once after each update, so it is plain that the
                -- new version is the one running.
                if db and ns.version ~= "?" and db.lastVersion ~= ns.version then
                    local was = db.lastVersion
                    db.lastVersion = ns.version
                    C_Timer.After(6, function()
                        ns:Print(was and ("Updated: now running version " .. ns.version .. " (was " .. was .. ").")
                            or ("Running version " .. ns.version .. "."))
                    end)
                end
            end
            C_Timer.After(8, announce)
        else
            C_Timer.After(2, announce)
        end
    end)
end

-- ── Raw mouse input, kept on ──────────────────────────────────────────────
-- (0.1.855, asked for: "every time i log in, i have to click a macro that
-- does this: /console rawMouseEnable 1 ... is there a way to have this
-- always enabled?") The game's own Config.wtf on that machine already held
-- `SET rawMouseEnable "1"`: the game keeps the setting and still does not
-- act on it at login. WHY is not known. So, with the switch on
-- (`MinimalUIDB.rawMouse`, for every character; off unless asked for), the
-- game is given the macro's own command as the world is entered and once
-- more three seconds later. `/console` is `forceinsecure(); ConsoleExec(msg)`
-- in the game's code (Blizzard_ChatFrameBase/Shared/SlashCommands.lua), so
-- the command from an addon is the same thing. Switching it off only stops
-- the asking: the game's setting is left as it is.
-- `MinimalUIDB.rawmouse`: the last eight askings, each with what the game's
-- setting read before it and whether the game took the command.
-- (0.1.940) The player: "this is not working as expected; i still have to
-- click the macro". READ in the saved file: no switch and not one asking on
-- record, so it had never been switched on (that takes a command or a click
-- in the settings, and the first report never asked for a second step). So
-- the switch has three states now: true (asked for), false (asked not to),
-- nothing (never said). Never said, the game's OWN setting decides: where it
-- reads "1" the player has asked the game for raw mouse input, and the
-- command is given at login without any switch of ours. A tester whose
-- setting reads "0" gets nothing, as before. One more asking ten seconds on
-- (the macro was always clicked well after login).
do
    local R = {}
    ns.RawMouse = R
    R.CVAR, R.AGAIN = "rawMouseEnable", { 3, 10 }
    -- "on" (asked for), "off" (asked not to), "game" (never said: as the
    -- game's own setting reads), "none" (no saved settings yet).
    function R.Mode()
        if type(MinimalUIDB) ~= "table" then return "none" end
        if MinimalUIDB.rawMouse == true then return "on" end
        if MinimalUIDB.rawMouse == false then return "off" end
        return "game"
    end
    function R.On()
        local m = R.Mode()
        if m == "on" then return true end
        return m == "game" and R.Read() == "1"
    end
    function R.Read()
        local get = (C_CVar and C_CVar.GetCVar) or GetCVar
        if type(get) ~= "function" then return nil end
        local ok, v = pcall(get, R.CVAR)
        if ok and v ~= nil then return tostring(v) end
        return nil
    end
    local function note(what)
        if type(MinimalUIDB) ~= "table" then return end
        local t = MinimalUIDB.rawmouse
        if type(t) ~= "table" then
            t = {}
            MinimalUIDB.rawmouse = t
        end
        t[#t + 1] = what
        while #t > 8 do table.remove(t, 1) end
    end
    -- True when the game took the command (or the setting).
    function R.Apply(why)
        local was, how, done = R.Read(), "no way to say it here", false
        if type(ConsoleExec) == "function" then
            local ok, took = pcall(ConsoleExec, R.CVAR .. " 1")
            done, how = ok and took ~= false, "the console's command"
        end
        if not done then
            local set = (C_CVar and C_CVar.SetCVar) or SetCVar
            if type(set) == "function" then
                done, how = pcall(set, R.CVAR, "1") and true or false, "the setting written"
            end
        end
        note((ns.version or "?") .. " " .. tostring(why) .. ": read " .. tostring(was) .. " before; "
            .. how .. (done and ", taken" or ", NOT taken") .. "; reads " .. tostring(R.Read()) .. " after")
        return done
    end
    function R.Set(on)
        if type(MinimalUIDB) ~= "table" then return end
        MinimalUIDB.rawMouse = on and true or false
        if on then
            local ok = R.Apply("switched on")
            ns:Print(ok and "Raw mouse input is on, and Meniscus will turn it on at every login."
                or "The game would not take the raw mouse command here.")
        else
            ns:Print("Meniscus no longer turns raw mouse input on at login. The game's own setting is left as it is.")
        end
    end
    ns.commands.rawmouse = function(rest)
        rest = (rest or ""):match("^%s*(%S*)")
        if rest == "on" then return R.Set(true) end
        if rest == "off" then return R.Set(false) end
        local m = R.Mode()
        ns:Print("Raw mouse input at login: " .. (R.On() and "on" or "off")
            .. (m == "game" and " (as the game's own setting says)" or "") .. ". The game's setting reads "
            .. tostring(R.Read()) .. ". /men rawmouse on | off")
    end
    local f = CreateFrame("Frame")
    f:RegisterEvent("PLAYER_ENTERING_WORLD")
    f:SetScript("OnEvent", function()
        local m = R.Mode()
        if not R.On() then
            -- (once a session, so the record says why nothing was asked)
            if m == "game" and not R.said then
                R.said = true
                note((ns.version or "?") .. " entering the world: no switch set and the game's own setting reads "
                    .. tostring(R.Read()) .. ": nothing asked")
            end
            return
        end
        R.Apply("entering the world" .. (m == "game" and ", by the game's own setting" or ""))
        for _, t in ipairs(R.AGAIN) do
            C_Timer.After(t, function()
                if R.On() then R.Apply(t .. " seconds on") end
            end)
        end
    end)
end
