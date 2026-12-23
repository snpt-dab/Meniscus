local _, ns = ...
local CreateFrame = ns.CreateFrame
local T = ns.Theme

-- Bags: Meniscus's bag window, replacing Blizzard's bag frames.
--   mode "combined": one window with every bag in a single grid
--   mode "separate": one card per bag, stacked above a slim control card
-- Tiles: quality ring, item level on gear, stack counts, cooldowns, a coin
-- mark on junk, an accent glow on new items. Control area: search (dims
-- non-matches), Sort, Keys (keyring), bag slots, free slots, money.
--
-- Using items from bags is a protected action on this client, so every tile
-- is a SecureActionButton: right-click uses the item through Blizzard's
-- secure "item" action ("bag slot"), which also sells at merchants. Left
-- click / drag are ordinary pickups; a click with a key held (either
-- button) links, splits or does nothing, as the game's own bags do.
-- Secure tiles make their windows protected, so in combat ordinary addon code
-- can't open, close or rearrange them. The bag keys click a secure handler
-- (MinimalUIBagsToggle) that is allowed to show / hide them mid-fight; the
-- layout stays as it was until combat ends. Only if our window was never
-- built before the fight do Blizzard's bags open instead. Closing from
-- other places (a bag-bar click) still waits for combat to end.

local B = ns:NewModule("Bags", { enabled = true, cols = 10, sepCols = 4, showKeys = false, mode = "separate" })

local MEDIA = "Interface/AddOns/Meniscus/Media/"
local CIRCLE = "Interface/CharacterFrame/TempPortraitAlphaMask"
local TILE, GAP, PAD = 34, 4, 16
local HEADER, FOOTER = (ns.SHELL_H or 92) + 12, 44
local CARD_HEADER = 30
local FILL = { 0.06, 0.06, 0.07, 0.97 }
local EMPTY = { 0.09, 0.09, 0.10, 1 }
local PILL_OFF = { 0.13, 0.13, 0.15, 0.95 }
local PILL_HOVER = { 0.20, 0.20, 0.23, 1 }
local PILL_ON = { 0.86, 0.86, 0.89, 1 }
local TEXT_DARK = { 0.08, 0.08, 0.09, 1 }
local KEYRING = _G.KEYRING_CONTAINER or -2

local CC = C_Container or {}
local call = ns.Call
local function secret(v) return issecretvalue and issecretvalue(v) end
local function num(v) return type(v) == "number" and not secret(v) end

local function numSlots(bag)
    local n = call(CC.GetContainerNumSlots or _G.GetContainerNumSlots, bag)
    return num(n) and n or 0
end

local function itemInfo(bag, slot)
    if CC.GetContainerItemInfo then
        local info = call(CC.GetContainerItemInfo, bag, slot)
        return type(info) == "table" and info or nil
    end
    local icon, count, locked, quality, _, _, link, _, noValue, id = call(_G.GetContainerItemInfo, bag, slot)
    if not icon then return nil end
    return { iconFileID = icon, stackCount = count, isLocked = locked, quality = quality,
             hyperlink = link, hasNoValue = noValue, itemID = id }
end

local function pickup(bag, slot) call(CC.PickupContainerItem or _G.PickupContainerItem, bag, slot) end

-- Inventory bags: backpack + bags, the reagent bag if the client has one,
-- the keyring when toggled on.
local function bagList()
    local list = {}
    local last = _G.NUM_BAG_SLOTS or 4
    for bag = 0, last do table.insert(list, bag) end
    local reagent = _G.NUM_REAGENTBAG_SLOTS and _G.NUM_REAGENTBAG_SLOTS > 0 and last + 1
    if reagent and numSlots(reagent) > 0 then table.insert(list, reagent) end
    return list
end

local function shownBags()
    local list = bagList()
    if B.db.showKeys and numSlots(KEYRING) > 0 then table.insert(list, KEYRING) end
    return list
end

local function isInventoryBag(bag)
    if bag == KEYRING then return true end
    for _, b in ipairs(bagList()) do if b == bag then return true end end
    return false
end

-- ── The keyring ───────────────────────────────────────────────────────────
-- (0.1.830, reported with a screenshot: the Keys card was headed "-1" over
-- thirty-two empty tiles. The heading: `KEYRING or "Keyring"` was meant to
-- be the game's word for it, but KEYRING here is our own name for the
-- keyring's NUMBER (-1 on this game), which hides the game's word of the
-- same name. The tiles: every slot the keyring has was shown. The game's
-- own keyring (GetKeyRingSize, Blizzard_MainMenuBarBagButtons) shows the
-- rows that hold the keys, and one more once they are full; so does this,
-- in rows as wide as the card.)
local function bagName(bag)
    if bag == 0 then return BACKPACK_TOOLTIP or "Backpack" end
    if bag == KEYRING then
        local word = _G.KEYRING
        return (type(word) == "string" and not secret(word) and word ~= "") and word or "Keyring"
    end
    local name = call(CC.GetBagName or _G.GetBagName, bag)
    return (type(name) == "string" and not secret(name) and name ~= "") and name or ("Bag " .. bag)
end
-- total: the keyring's slots; filled(slot): is a key there; per: tiles in a row
function B.KeySlots(total, filled, per)
    per = (num(per) and per >= 1) and per or 4
    local top, count = 0, 0
    for slot = 1, total do
        if filled(slot) then top = slot; count = count + 1 end
    end
    local over = top % per
    local size
    if over == 0 and count < top then size = top else size = top + (per - over) end
    return math.min(size, total)
end
-- How many of a bag's slots get a tile: all of them, but for the keyring.
local function shownSlots(bag, per)
    local n = numSlots(bag)
    if bag ~= KEYRING or n == 0 then return n end
    return B.KeySlots(n, function(slot) return itemInfo(KEYRING, slot) ~= nil end, per)
end
-- ── end of the keyring

-- ── Small widgets ─────────────────────────────────────────────────────────
local win                         -- main window (combined) / control card (separate)
local cards = {}                  -- separate mode: cards[bag]
local holders, buttons = {}, {}   -- holders[bag] (ID = bag), buttons[bag][slot]
local pending = { layout = false, hide = false }

local function text(parent, size, bold, color)
    local fs = parent:CreateFontString(nil, "OVERLAY")
    ns:SetFont(fs, size, "", bold)
    fs:SetTextColor(unpack(color or T.text))
    return fs
end

local PILL_OPTS = { h = 22, pad = 24, minW = 44, dimIdle = true }
local function pill(parent, label, onClick)
    return ns.Pill(parent, label, onClick, PILL_OPTS)
end

local function closeButton(parent, onClick)
    local b = CreateFrame("Button", nil, parent)
    b:SetSize(22, 22)
    local mask = b:CreateMaskTexture()
    mask:SetTexture(CIRCLE, "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
    mask:SetSize(20, 20)
    mask:SetPoint("CENTER")
    local bg = b:CreateTexture(nil, "BACKGROUND")
    bg:SetSize(20, 20)
    bg:SetPoint("CENTER")
    bg:SetColorTexture(0.16, 0.16, 0.18, 1)
    bg:AddMaskTexture(mask)
    local lines = {}
    for i, p in ipairs({ { -1, 1, 1, -1 }, { -1, -1, 1, 1 } }) do
        local l = b:CreateLine(nil, "ARTWORK")
        l:SetThickness(1.5)
        l:SetStartPoint("CENTER", b, p[1] * 4, p[2] * 4)
        l:SetEndPoint("CENTER", b, p[3] * 4, p[4] * 4)
        l:SetColorTexture(unpack(T.textDim))
        lines[i] = l
    end
    b:SetScript("OnEnter", function()
        bg:SetColorTexture(unpack(T.accent))
        for _, l in ipairs(lines) do l:SetColorTexture(unpack(TEXT_DARK)) end
    end)
    b:SetScript("OnLeave", function()
        bg:SetColorTexture(0.16, 0.16, 0.18, 1)
        for _, l in ipairs(lines) do l:SetColorTexture(unpack(T.textDim)) end
    end)
    b:SetScript("OnClick", onClick)
    return b
end

-- A dark rounded card that drags the whole bag set around.
local function newCard(name)
    -- Explicitly protected: the in-combat toggle can only show / hide
    -- frames that are (a card with no item tiles is not protected on its
    -- own, and one such card stopped the toggle before it reached the rest).
    local ok, f = pcall(CreateFrame, "Frame", name, UIParent, "SecureFrameTemplate")
    if not ok or not f then f = CreateFrame("Frame", name, UIParent) end
    f:SetFrameStrata("HIGH")
    f:SetToplevel(true)
    f:SetClampedToScreen(true)
    f:EnableMouse(true)
    f:RegisterForDrag("LeftButton")
    f:SetScript("OnDragStart", function()
        if InCombatLockdown() then return end
        win:StartMoving()
    end)
    f:SetScript("OnDragStop", function()
        win:StopMovingOrSizing()
        local p, _, rp, x, y = win:GetPoint(1)
        B.db.pos = { p, rp, x, y }
    end)
    ns.RoundedRect(f, -8, 0, 14, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(f, -7, 1, 13, unpack(FILL))
    f:Hide()
    return f
end

-- Show / hide a separate-mode card and tell the secure toggle about it
-- (out of combat only; in combat the toggle does the showing and hiding).
local function setCard(card, on)
    if InCombatLockdown() then return end
    card:SetShown(on)
    local tg = _G.MinimalUIBagsToggle
    if tg and card.ref then tg:SetAttribute("cardon" .. card.ref, on and true or false) end
end

-- ── Item tiles ────────────────────────────────────────────────────────────
local function holderFor(bag)
    if holders[bag] then return holders[bag] end
    local parent = (B.db.mode == "separate" and cards[bag]) or win
    local h = CreateFrame("Frame", nil, parent)
    h:SetAllPoints(parent)
    h:SetID(bag)
    holders[bag], buttons[bag] = h, {}
    return h
end

local function splitStack(self, n) call(CC.SplitContainerItem or _G.SplitContainerItem, self.bag, self.slot, n) end

-- Gear that goes into one of your equipment slots (not bags, ammo,
-- quivers or things you only use).
local NOT_EQUIP = { INVTYPE_BAG = true, INVTYPE_QUIVER = true, INVTYPE_AMMO = true, INVTYPE_NON_EQUIP_IGNORE = true }
local function equipsDirectly(bag, slot)
    local info = itemInfo(bag, slot)
    local link = info and info.hyperlink
    if not link or secret(link) then return false end
    local instant = (C_Item and C_Item.GetItemInfoInstant) or _G.GetItemInfoInstant
    local _, _, _, equipLoc = call(instant, link)
    if type(equipLoc) ~= "string" or equipLoc == "" or NOT_EQUIP[equipLoc] then return false end
    return true
end

-- ── A click on a tile while a spell waits for an item (0.1.859) ───────────
-- Reported: "left-clicking while having a disenchant cursor active, equips
-- the item instead of disenchanting it". READ in the game's
-- SecureTemplates.lua: the "item" action, which the left button was given
-- while a spell waited, does `EquipItemByName` for anything that can be
-- worn and is not worn, and only otherwise uses the slot. So Feed Pet,
-- whose food can't be worn, went right, and a piece of gear never could.
-- The same file holds the game's own road: after ANY click on a secure
-- action button, if a spell can take an item, the button's "target-bag"
-- and "target-slot" are handed to it (`C_Container.UseContainerItem`). So
-- a tile carries its own bag and slot under those names for the left
-- button, from the day it is made (nothing is switched as a spell starts
-- to wait, so it holds in a fight too), and the left button has no action
-- of its own. The character sheet's gear covers have gone this way all
-- along (Character.lua, "target-slot").
function B.Aiming() -- a spell is waiting that can take an item (the game's own test)
    local ok, want = pcall(function()
        local id = _G.SpellCanTargetItemID
        return (SpellCanTargetItem() or (id and id())) and true or false
    end)
    return ok and want == true
end
function B.AimAttrs(b, bag, slot)
    b:SetAttribute("type1", nil)
    b:SetAttribute("*target-bag1", bag)
    b:SetAttribute("*target-slot1", slot)
end
-- Before a click is acted on: will it give the tile's item to a spell? The
-- answer is kept from the press (by the release the spell may be spent),
-- so that nothing else is done with that click.
function B.AimPre(self, button, down)
    local now = button == "LeftButton" and self.bag >= 0 and B.Aiming() or false
    if down then self.aimed = now else self.aimed = self.aimed or now end
    return now
end
-- What became of such a click, once it is over: counted in
-- MinimalUIDB.aimclick. READ IT FIRST if this is reported again: "still
-- waits" means the game did not hand the item over.
function B.AimAfter(self, down)
    if down or type(MinimalUIDB) ~= "table" then return end
    local t = MinimalUIDB.aimclick
    if type(t) ~= "table" then t = {}; MinimalUIDB.aimclick = t end
    local what = B.Aiming() and "a tile clicked for a waiting spell: the spell still waits (not taken)"
        or "a tile clicked for a waiting spell: the spell took it"
    t[what] = (t[what] or 0) + 1
end
-- ── end of a click on a tile while a spell waits

-- ── A click on a tile with a key held (0.1.1134) ─────────────────────────
-- Reported: "we need to make sure we can shift+click an item in bags and
-- have it write to the chat log like in vanilla. right now it equips it
-- straight to the character". READ, ours against the game's: the game's own
-- bag button sends EVERY click with a key held, either button, to one
-- place (ContainerFrame.lua, `ContainerFrameItemButtonMixin:OnClick` ->
-- `OnModifiedClick`): the item's link is handed to
-- `HandleModifiedItemClick` (a link into the chat box that is open, the
-- dressing room), else a stack is split, else NOTHING. Ours: the right
-- button's use of the item is the attribute "*type2", and the star means
-- "with any key held", so Shift and a right click used the item, which for
-- gear is putting it on (and our own equipping of the very piece clicked
-- ran for it too); and a left click with a key held that found no chat box
-- open picked the item up. NOW as the game does: with a key held the right
-- button has no action (the game's own word for "none here" under each
-- key's name, so it holds in a fight too), and either button's click goes
-- to `B.ModClick`: the game's handler, a split, or nothing. One thing kept
-- from the game's own code: Shift and a right click on something that
-- holds loot still opens it (out of a fight: the block is lifted for that
-- one click). MinimalUIDB.bagmod counts each outcome in words.
B.MOD_KEYS = { "shift-", "ctrl-", "alt-", "ctrl-shift-", "alt-shift-", "alt-ctrl-", "alt-ctrl-shift-" }
function B.ModAttrs(b, open)
    for i = 1, #B.MOD_KEYS do b:SetAttribute(B.MOD_KEYS[i] .. "type2", (not open) and "" or nil) end
end
function B.Held() -- a key is held for this click (the game's own test)
    local ok, v = pcall(IsModifiedClick)
    return ok and v and true or false
end
function B.ModNote(what)
    if type(MinimalUIDB) ~= "table" then return end
    local t = MinimalUIDB.bagmod
    if type(t) ~= "table" then t = {}; MinimalUIDB.bagmod = t end
    t[what] = (t[what] or 0) + 1
end
-- Before a right click is acted on (the press, out of a fight): something
-- that holds loot, with the game's own key for it held, is opened as ever.
function B.ModPre(self, info)
    if self.modOpen then B.ModAttrs(self); self.modOpen = nil end
    if not (B.Held() and type(info) == "table" and info.hasLoot == true) then return false end
    local ok, loot = pcall(IsModifiedClick, "AUTOLOOTTOGGLE")
    if not (ok and loot) then return false end
    B.ModAttrs(self, true)
    self.modOpen = true
    return true
end
function B.ModPost(self)
    if self.modOpen then B.ModAttrs(self); self.modOpen = nil end
end
-- The click itself, once the game has had its turn: "link", "split",
-- "nothing".
function B.ModClick(self, button, info)
    local who = (button == "RightButton" and "right" or "left") .. " click, a key held: "
    if type(info) ~= "table" then B.ModNote(who .. "an empty slot, nothing done") return "nothing" end
    local link = info.hyperlink
    if type(link) == "string" and not (issecretvalue and issecretvalue(link)) and HandleModifiedItemClick and HandleModifiedItemClick(link) then
        B.ModNote(who .. "taken by the game (a link in the chat box, the dressing room)")
        return "link"
    end
    local n = info.stackCount
    local ok, split = pcall(IsModifiedClick, "SPLITSTACK")
    if ok and split and type(n) == "number" and not (issecretvalue and issecretvalue(n)) and n > 1 and not CursorHasItem() and not info.isLocked then
        if StackSplitFrame and StackSplitFrame.OpenStackSplitFrame then
            StackSplitFrame:OpenStackSplitFrame(n, self, "BOTTOMRIGHT", "TOPRIGHT")
        elseif OpenStackSplitFrame then
            OpenStackSplitFrame(n, self, "BOTTOMRIGHT", "TOPRIGHT")
        end
        B.ModNote(who .. "a stack, the split box")
        return "split"
    end
    local box = ChatFrameUtil and ChatFrameUtil.GetActiveWindow and ChatFrameUtil.GetActiveWindow()
    B.ModNote(who .. "nothing done (" .. (box and "a chat box was open" or "no chat box was open") .. ")")
    return "nothing"
end
-- ── end of a click on a tile with a key held

local nameCount = 0
local function newButton(bag, slot)
    local h = holderFor(bag)
    nameCount = nameCount + 1
    local b = CreateFrame("Button", "MinimalUIBagItem" .. nameCount, h, "SecureActionButtonTemplate")
    b.bag, b.slot = bag, slot
    b:SetSize(TILE, TILE)
    b:RegisterForClicks("AnyDown", "AnyUp")
    b:RegisterForDrag("LeftButton")
    -- Right-click: secure use (the keyring has nothing to use). While a vendor
    -- is open the secure use is switched off and right-click sells instead
    -- (the secure path would equip gear rather than sell it).
    if bag >= 0 then
        if B.interact then b:SetAttribute("*type2", nil) else b:SetAttribute("*type2", "item") end
        b:SetAttribute("item", bag .. " " .. slot)
        B.AimAttrs(b, bag, slot)
        B.ModAttrs(b)
    end
    b.SplitStack = splitStack
    -- A spell waiting for an item (Feed Pet, Disenchant): the game hands it
    -- this tile's item (above); nothing else should happen on that click.
    b:SetScript("PreClick", function(self, button, down)
        local now = B.AimPre(self, button, down)
        if now and ns.IsFeedingPet and ns.IsFeedingPet() then
            local fed = itemInfo(self.bag, self.slot)
            if fed and num(fed.itemID) then ns.lastFed, ns.lastFedAt = fed.itemID, GetTime() end
        end
        -- Right-clicking gear: Blizzard's secure "use item" equips gear BY
        -- NAME, so with two of the same item it put on the first one in
        -- your bags, not the one clicked. Out of combat the secure action
        -- is switched off for this click and the clicked piece itself is
        -- equipped (OnClick, below). In combat attributes can't change, so
        -- there the game's own (by-name) equip still happens.
        -- (0.1.1134: with a key held the right button uses nothing: see
        -- "A click on a tile with a key held".)
        if button == "RightButton" and self.bag >= 0 and down and not InCombatLockdown() then
            B.ModPre(self, itemInfo(self.bag, self.slot))
        end
        if button == "RightButton" and self.bag >= 0 and not B.interact and not InCombatLockdown() then
            if down then
                -- (A release outside the tile skips PostClick: put back what
                -- the last click switched off before deciding this one.)
                if self.savedType2 ~= nil then
                    self:SetAttribute("*type2", self.savedType2 or nil)
                    self.savedType2 = nil
                end
                self.equipThis = equipsDirectly(self.bag, self.slot)
            end
            if self.equipThis then
                self.savedType2 = self.savedType2 or self:GetAttribute("*type2") or false
                self:SetAttribute("*type2", nil)
            end
        end
    end)
    b:SetScript("PostClick", function(self, button, down)
        if self.savedType2 ~= nil and not down and not InCombatLockdown() then
            self:SetAttribute("*type2", self.savedType2 or nil)
            self.savedType2 = nil
        end
        if not down and not InCombatLockdown() then B.ModPost(self) end
    end)
    b:HookScript("OnClick", function(self, button, down)
        if self.aimed then B.AimAfter(self, down) return end
        if down then return end
        -- (0.1.1134) A key held: the game's handler, a split, or nothing,
        -- for either button. (Not for what holds loot, opened just now; and
        -- something on the cursor is still put down by a left click.)
        if (button == "LeftButton" or button == "RightButton") and not self.modOpen and B.Held() then
            local did = B.ModClick(self, button, itemInfo(self.bag, self.slot))
            if did == "nothing" and button == "LeftButton" and CursorHasItem() then pickup(self.bag, self.slot) end
            return
        end
        if button == "RightButton" and self.equipThis then
            self.equipThis = nil
            if not CursorHasItem() and itemInfo(self.bag, self.slot) then
                pickup(self.bag, self.slot)
                if CursorHasItem() then call(_G.AutoEquipCursorItem) end
            end
            return
        end
        if button == "RightButton" and InCombatLockdown() and not B.interact then
            -- In a fight the secure use above is what equips a weapon, and
            -- it was reported not to (an axe could not be put on from the
            -- bags mid-fight). So if the piece is still lying there unlocked
            -- after it has had its turn, it is picked up and equipped the
            -- plain way, which the game allows for weapons in a fight.
            local info = itemInfo(self.bag, self.slot)
            if info and not info.isLocked and not CursorHasItem() and equipsDirectly(self.bag, self.slot) then
                pickup(self.bag, self.slot)
                if CursorHasItem() then call(_G.AutoEquipCursorItem) end
                if CursorHasItem() then ClearCursor() end
            end
            return
        end
        if button == "RightButton" then
            if B.interact == "mail" then
                local ML = ns.modules.Mail
                if not CursorHasItem() and itemInfo(self.bag, self.slot) and ML and ML.AttachFromBag then
                    ML:AttachFromBag(self.bag, self.slot)
                end
                return
            end
            if B.interact == "bank" and not CursorHasItem() and itemInfo(self.bag, self.slot) then
                -- Deposit into the first free bank slot.
                local BK = ns.modules.Bank
                local tb, ts
                if BK and BK.FreeSlotIn then tb, ts = BK.FreeSlotIn(BK:BankBags(), true) end
                if tb then
                    pickup(self.bag, self.slot)
                    pickup(tb, ts)
                else
                    UIErrorsFrame:AddMessage(ERR_BANK_FULL or "Your bank is full.", 1, 0.1, 0.1)
                end
                return
            end
            local info = B.sellMode and not CursorHasItem() and itemInfo(self.bag, self.slot)
            if info then
                if info.hasNoValue then
                    UIErrorsFrame:AddMessage(ERR_VENDOR_DOESNT_BUY or "The merchant doesn't want that item.", 1, 0.1, 0.1)
                    return
                end
                pickup(self.bag, self.slot)
                call(_G.PickupMerchantItem, 0)
            end
            return
        end
        if button ~= "LeftButton" then return end
        pickup(self.bag, self.slot)
    end)
    -- (a slip of the mouse while a spell waits for a click is not a drag)
    b:SetScript("OnDragStart", function(self) if B.Aiming() then return end pickup(self.bag, self.slot) end)
    b:SetScript("OnReceiveDrag", function(self) pickup(self.bag, self.slot) end)
    b:SetScript("OnEnter", function(self)
        -- Your tooltip placement setting (Edit Mode / default anchor), not
        -- pinned beside the tile.
        if GameTooltip_SetDefaultAnchor then GameTooltip_SetDefaultAnchor(GameTooltip, self)
        else GameTooltip:SetOwner(self, "ANCHOR_RIGHT") end
        if itemInfo(self.bag, self.slot) then GameTooltip:SetBagItem(self.bag, self.slot) end
        if self.dropWorth and B.DropLine then B.DropLine(self.dropWorth, self.dropRank) end
        if self.alts and ns.Alts then
            local A = ns.Alts
            GameTooltip:AddLine(" ")
            GameTooltip:AddLine("An upgrade for", 0.45, 0.70, 1.00)
            A.UpgradeCards(GameTooltip, self.alts) -- (0.1.803: a card per character)
        end
        GameTooltip:Show()
        if self.glow:IsShown() and C_NewItems and C_NewItems.RemoveNewItem then
            pcall(C_NewItems.RemoveNewItem, self.bag, self.slot)
            self.glow:Hide()
        end
        -- At a vendor: the coin "sell" cursor, like Blizzard's bags.
        if B.sellMode and itemInfo(self.bag, self.slot) then
            if ShowContainerSellCursor then pcall(ShowContainerSellCursor, self.bag, self.slot)
            elseif SetCursor then pcall(SetCursor, "BUY_CURSOR") end
        end
    end)
    b:SetScript("OnLeave", function()
        GameTooltip:Hide()
        if B.sellMode and ResetCursor then ResetCursor() end
    end)

    b.ring = ns.RoundedRect(b, -8, 0, 7, T.border[1], T.border[2], T.border[3], 1)
    b.fill = ns.RoundedRect(b, -7, 1, 6, unpack(EMPTY))
    local mask = b:CreateMaskTexture()
    mask:SetTexture(MEDIA .. "rounded.tga", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
    mask:SetPoint("TOPLEFT", 2, -2)
    mask:SetPoint("BOTTOMRIGHT", -2, 2)
    b.icon = b:CreateTexture(nil, "ARTWORK")
    b.icon:SetAllPoints(mask)
    b.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
    b.icon:AddMaskTexture(mask)
    local hl = b:CreateTexture(nil, "HIGHLIGHT")
    hl:SetAllPoints(mask)
    hl:SetColorTexture(1, 1, 1, 0.12)
    hl:AddMaskTexture(mask)

    b.cd = CreateFrame("Cooldown", nil, b, "CooldownFrameTemplate")
    b.cd:SetAllPoints(mask)
    pcall(b.cd.SetDrawEdge, b.cd, false)

    local over = CreateFrame("Frame", nil, b)
    over:SetAllPoints()
    over:SetFrameLevel(b.cd:GetFrameLevel() + 1)
    b.over = over
    b.count = over:CreateFontString(nil, "OVERLAY")
    ns:SetFont(b.count, 10, "OUTLINE", true)
    b.count:SetPoint("BOTTOMRIGHT", b, "BOTTOMRIGHT", -3, 3)
    b.ilvl = over:CreateFontString(nil, "OVERLAY")
    ns:SetFont(b.ilvl, 9, "OUTLINE", true)
    b.ilvl:SetPoint("TOPRIGHT", b, "TOPRIGHT", -3, -3)
    b.junk = over:CreateTexture(nil, "OVERLAY")
    b.junk:SetSize(12, 12)
    b.junk:SetPoint("TOPLEFT", b, "TOPLEFT", 3, -3)
    b.junk:SetTexture("Interface/Buttons/UI-GroupLoot-Coin-Up")
    b.junk:Hide()
    -- Better than what you're wearing: a badge on the tile's bottom-left
    -- corner, built like the quest mark at the top (dark rim, coloured
    -- disc, dark glyph): a bright green disc with an up arrow. Still: the
    -- badge is enough on its own. (It was a bare arrow over the picture,
    -- and got lost on busy icons.)
    local upf = CreateFrame("Frame", nil, over)
    upf:SetSize(16, 16)
    upf:SetPoint("CENTER", b, "BOTTOMLEFT", 5, 5)
    local upRim = upf:CreateTexture(nil, "OVERLAY", nil, 0)
    upRim:SetTexture(MEDIA .. "circle.tga")
    upRim:SetVertexColor(0.04, 0.04, 0.05, 1)
    upRim:SetAllPoints()
    local upDisc = upf:CreateTexture(nil, "OVERLAY", nil, 1)
    upDisc:SetTexture(MEDIA .. "circle.tga")
    upDisc:SetVertexColor(0.36, 0.92, 0.46, 1)
    upDisc:SetPoint("TOPLEFT", 1.5, -1.5)
    upDisc:SetPoint("BOTTOMRIGHT", -1.5, 1.5)
    local upArrow = upf:CreateTexture(nil, "OVERLAY", nil, 2)
    upArrow:SetTexture(MEDIA .. "micro_up.tga")
    upArrow:SetVertexColor(0.03, 0.16, 0.06, 1)
    upArrow:SetPoint("TOPLEFT", 2, -2)
    upArrow:SetPoint("BOTTOMRIGHT", -2, 2)
    upf:Hide()
    b.up, b.upBack = upf, upf
    -- (0.1.740, asked for) An upgrade for another character of yours, by
    -- the same judging as crafted upgrades (Alts.lua): the same badge in
    -- blue, in the same corner. Yours comes first: a piece that is an
    -- upgrade for you shows the green one only.
    local altf = CreateFrame("Frame", nil, over)
    altf:SetSize(16, 16)
    altf:SetPoint("CENTER", b, "BOTTOMLEFT", 5, 5)
    local aRim = altf:CreateTexture(nil, "OVERLAY", nil, 0)
    aRim:SetTexture(MEDIA .. "circle.tga")
    aRim:SetVertexColor(0.04, 0.04, 0.05, 1)
    aRim:SetAllPoints()
    local aDisc = altf:CreateTexture(nil, "OVERLAY", nil, 1)
    aDisc:SetTexture(MEDIA .. "circle.tga")
    aDisc:SetVertexColor(0.45, 0.70, 1.00, 1)
    aDisc:SetPoint("TOPLEFT", 1.5, -1.5)
    aDisc:SetPoint("BOTTOMRIGHT", -1.5, 1.5)
    local aArrow = altf:CreateTexture(nil, "OVERLAY", nil, 2)
    aArrow:SetTexture(MEDIA .. "micro_up.tga")
    aArrow:SetVertexColor(0.03, 0.08, 0.20, 1)
    aArrow:SetPoint("TOPLEFT", 2, -2)
    aArrow:SetPoint("BOTTOMRIGHT", -2, 2)
    altf:Hide()
    b.alt = altf
    -- Cheapest to throw away (bags full): the same badge in red with the
    -- arrow pointing down, on the bottom-right corner.
    local dropf = CreateFrame("Frame", nil, over)
    dropf:SetSize(16, 16)
    dropf:SetPoint("CENTER", b, "BOTTOMRIGHT", -5, 5)
    local dRim = dropf:CreateTexture(nil, "OVERLAY", nil, 0)
    dRim:SetTexture(MEDIA .. "circle.tga")
    dRim:SetVertexColor(0.04, 0.04, 0.05, 1)
    dRim:SetAllPoints()
    local dDisc = dropf:CreateTexture(nil, "OVERLAY", nil, 1)
    dDisc:SetTexture(MEDIA .. "circle.tga")
    dDisc:SetVertexColor(0.95, 0.45, 0.40, 1)
    dDisc:SetPoint("TOPLEFT", 1.5, -1.5)
    dDisc:SetPoint("BOTTOMRIGHT", -1.5, 1.5)
    local dArrow = dropf:CreateTexture(nil, "OVERLAY", nil, 2)
    dArrow:SetTexture(MEDIA .. "micro_up.tga")
    dArrow:SetVertexColor(0.20, 0.04, 0.03, 1)
    dArrow:SetPoint("TOPLEFT", 2, -2)
    dArrow:SetPoint("BOTTOMRIGHT", -2, 2)
    dArrow:SetRotation(math.pi)
    dropf:Hide()
    b.drop = dropf
    -- Starts a quest you don't have yet: a gold disc with "!" in the top-left
    -- corner (and a gold ring). Items for a quest you're on get the ring only.
    -- A small badge sitting on the tile's corner (over the ring, not over
    -- the picture): a dark rim, a gold disc, and the drawn "!" from the
    -- micro menu's quest icon in dark.
    local bang = CreateFrame("Frame", nil, over)
    bang:SetSize(16, 16) -- (the upgrade arrow's badge size)
    bang:SetPoint("CENTER", b, "TOPLEFT", 5, -5)
    local rim = bang:CreateTexture(nil, "OVERLAY", nil, 0)
    rim:SetTexture(MEDIA .. "circle.tga")
    rim:SetVertexColor(0.04, 0.04, 0.05, 1)
    rim:SetAllPoints()
    local disc = bang:CreateTexture(nil, "OVERLAY", nil, 1)
    disc:SetTexture(MEDIA .. "circle.tga")
    disc:SetVertexColor(1.0, 0.80, 0.20, 1)
    disc:SetPoint("TOPLEFT", 1.5, -1.5)
    disc:SetPoint("BOTTOMRIGHT", -1.5, 1.5)
    local mark = bang:CreateTexture(nil, "OVERLAY", nil, 2)
    mark:SetTexture(MEDIA .. "micro_quest.tga")
    mark:SetVertexColor(0.10, 0.07, 0.02, 1)
    -- Drawn across the whole badge: its stroke is thinner in the texture
    -- than the arrow's, and at this size the two come out the same weight.
    mark:SetAllPoints()
    bang:Hide()
    b.bang = bang

    -- New-item glow: an accent halo one level BELOW the tile (only the rim
    -- around the tile shows), breathing until hovered.
    local glow = CreateFrame("Frame", nil, b)
    glow:SetAllPoints()
    glow:SetFrameLevel(math.max(b:GetFrameLevel() - 1, 0))
    ns.RoundedRect(glow, 0, -3, 9, T.accent[1], T.accent[2], T.accent[3], 0.95)
    local ag = glow:CreateAnimationGroup()
    ag:SetLooping("BOUNCE")
    local a = ag:CreateAnimation("Alpha")
    a:SetFromAlpha(1); a:SetToAlpha(0.25); a:SetDuration(0.9); a:SetSmoothing("IN_OUT")
    glow:SetScript("OnShow", function() ag:Play() end)
    glow:SetScript("OnHide", function() ag:Stop() end)
    glow:Hide()
    b.glow = glow

    buttons[bag][slot] = b
    return b
end

local function itemLevel(link)
    local f = (C_Item and C_Item.GetDetailedItemLevelInfo) or _G.GetDetailedItemLevelInfo
    local lvl = call(f, link)
    if num(lvl) and lvl > 1 then return lvl end
end

-- Item level only on real gear: weapons and armor, minus shirts/tabards.
-- (Ammo, quivers and bags are "equippable" too; ammo showed a stray "5".)
local NO_ILVL_SLOT = { INVTYPE_BODY = true, INVTYPE_TABARD = true, INVTYPE_AMMO = true,
                       INVTYPE_BAG = true, INVTYPE_QUIVER = true }
local function isGear(link)
    local instant = (C_Item and C_Item.GetItemInfoInstant) or _G.GetItemInfoInstant
    local _, _, _, equipLoc, _, classID = call(instant, link)
    if num(classID) then
        return (classID == 2 or classID == 4) and not NO_ILVL_SLOT[equipLoc]
    end
    return call((C_Item and C_Item.IsEquippableItem) or _G.IsEquippableItem, link) == true
end

local function matches(info)
    local q = B.search
    if not q or q == "" then return true end
    local link = info.hyperlink
    local name = link and not secret(link) and link:match("%[(.-)%]")
    return name and name:lower():find(q, 1, true) ~= nil
end

-- Is it a quest item, and does it start a quest you haven't taken?
local function questInfo(bag, slot)
    local f = CC.GetContainerItemQuestInfo or _G.GetContainerItemQuestInfo
    if not f then return false, false end
    local ok, a, b2, c = pcall(f, bag, slot)
    if not ok then return false, false end
    local isQuest, qid, active
    if type(a) == "table" then isQuest, qid, active = a.isQuestItem, a.questID or a.questId, a.isActive
    else isQuest, qid, active = a, b2, c end
    if secret(isQuest) or secret(qid) or secret(active) then return false, false end
    local starts = qid ~= nil and qid ~= 0 and not active
    return (isQuest or starts) and true or false, starts and true or false
end

-- ── What to throw away when the bags are full ─────────────────────────────
-- The stacks that would cost you least to drop: what the whole stack sells
-- for, lowest first, grey items before white ones. Never suggested: quest
-- items, things with no sale value, anything green or better, ammunition,
-- bags, keys, and anything you keep a restock amount of. While the bags
-- are full or nearly so (2 free or fewer) the three cheapest carry a small
-- red mark, and the tile's tooltip says what the stack is worth. When the
-- game says "Inventory is full", a pill names the cheapest one.
local DROP_SKIP_CLASS = { [1] = true, [6] = true, [11] = true, [12] = true, [13] = true }
-- A profession's tools sell for next to nothing and are exactly what must
-- not be thrown away (it offered up a Skinning Knife): never counted.
-- By item number, and any fishing pole by its kind.
local DROP_TOOLS = {
    [7005] = true,  -- Skinning Knife
    [2901] = true,  -- Mining Pick
    [5956] = true,  -- Blacksmith Hammer
    [6219] = true,  -- Arclight Spanner
    [10498] = true, -- Gyromatic Micro-Adjustor
    [4471] = true,  -- Flint and Tinder
    [5060] = true,  -- Thieves' Tools
    [9149] = true,  -- Philosopher's Stone
    [6218] = true, [6339] = true, [11130] = true, [11145] = true, [16207] = true, -- enchanting rods
    [22461] = true, [22462] = true, [22463] = true,                              -- enchanting rods (later)
    [20815] = true, -- Jeweler's Kit
    [20824] = true, -- Simple Grinder
    [39505] = true, -- Virtuoso Inking Set
    [40772] = true, -- Gnomish Army Knife
    [6256] = true, [6365] = true, [6366] = true, [6367] = true, [12225] = true, [19022] = true, [19970] = true, -- fishing poles
}
local priceCache = {}
local dropSet, dropList = {}, {}
local dropRank = {} -- which of the marked ones: 1 is the cheapest
-- (Why stacks were passed over, counted: read back from MinimalUIDB.dropdiag.)
local why = {}
local function pass(reason) why[reason] = (why[reason] or 0) + 1 end
local function stackWorth(info, bag, slot)
    local q, link = info.quality, info.hyperlink
    if not num(q) then return pass("quality unknown") end
    if q > 1 then return pass("green or better") end
    if info.hasNoValue then return pass("no sale value") end
    if info.isLocked then return pass("locked") end
    if type(link) ~= "string" or secret(link) then return pass("no link") end
    local id = info.itemID
    local c = num(id) and priceCache[id]
    if c == nil then
        local f = (C_Item and C_Item.GetItemInfo) or _G.GetItemInfo
        local _, _, _, _, _, _, _, _, _, _, price, classID, subID = call(f, link)
        if not num(price) then return pass("price not known (" .. type(price) .. ")") end -- not loaded yet: ask again next time
        local tool = (num(id) and DROP_TOOLS[id]) or (classID == 2 and subID == 20) -- (weapon, fishing pole)
        c = (price > 0 and not tool and not DROP_SKIP_CLASS[classID or -1]) and price or false
        if num(id) then priceCache[id] = c end
    end
    if not c then return pass("kept kind or free") end
    if questInfo(bag, slot) then return pass("quest item") end
    if num(id) and ns.Restock and ns.Restock.Get and ns.Restock.Get(id) then return pass("restocked") end
    local n = num(info.stackCount) and info.stackCount or 1
    return c * n, q, n, link
end
-- Strictly by what the stack sells for (grey junk used to go first whatever
-- its price); junk before a white thing only when they sell for the same.
local function byWorth(a, b)
    if a.worth ~= b.worth then return a.worth < b.worth end
    return a.q < b.q
end
-- Fills dropList (cheapest first) and dropSet (the first `mark` of them).
local function findCheapest(mark)
    for k in pairs(dropSet) do dropSet[k] = nil; dropRank[k] = nil end
    local n = 0
    for _, bag in ipairs(bagList()) do
        if isInventoryBag(bag) then
            for slot = 1, numSlots(bag) do
                local info = itemInfo(bag, slot)
                if info and info.iconFileID then
                    local worth, q, count, link = stackWorth(info, bag, slot)
                    if worth then
                        n = n + 1
                        local e = dropList[n]
                        if not e then e = {}; dropList[n] = e end
                        e.bag, e.slot, e.worth, e.q, e.count, e.link, e.icon = bag, slot, worth, q, count, link, info.iconFileID
                    end
                end
            end
        end
    end
    for i = n + 1, #dropList do dropList[i] = nil end
    table.sort(dropList, byWorth)
    for i = 1, math.min(mark or 0, #dropList) do
        local e = dropList[i]
        dropSet[e.bag * 1000 + e.slot] = e.worth
        dropRank[e.bag * 1000 + e.slot] = i
    end
    return dropList
end
-- Room for anything at all: free slots in ordinary bags only. A herb bag,
-- quiver or the like with space in it doesn't help when you loot a sword
-- (the game gives the bag's kind with its free count; 0 is an ordinary bag).
local bagNote = {}
local function freeSlots()
    local free = 0
    for k in pairs(bagNote) do bagNote[k] = nil end
    for _, bag in ipairs(bagList()) do
        if isInventoryBag(bag) then
            local f, family = call(CC.GetContainerNumFreeSlots or _G.GetContainerNumFreeSlots, bag)
            if num(f) then
                bagNote[#bagNote + 1] = "bag " .. bag .. ": " .. f .. " free, kind " .. tostring(family)
                if not (num(family) and family ~= 0) then free = free + f end
            end
        end
    end
    return free
end

-- Something you can't use (0.1.648): plate on a mage, a level you have not
-- reached, a weapon you have no skill in, another class's piece. The game's
-- own tooltip says which, by writing that requirement in red, so the
-- tooltip for the slot is asked for and looked through for a red line: one
-- rule for every kind of "can't", and it keeps up with what the game adds.
-- (Not counted: "Durability 0 / 40", red when a piece is broken, and
-- "Already known" on a recipe. Those are not about whether you could.
-- Nor, since 0.1.909, the lines of the thing a recipe makes.)
-- Failing colours in what the tooltip gives, the level alone is checked.
-- The tile's picture is washed red, as the game does in its own bags.
-- Kept by the item's link; thrown away when you gain a level or a skill.
--
-- THE MOMENT'S RED LINES (0.1.1048). Reported: "all my items in my inventory
-- were red-washed until i reloaded". ON RECORD in `cantwhy`: "Cannot be
-- disenchanted" and "Cannot change equip status while in combat", two red
-- lines the game writes on a bag slot's tooltip for the moment only: the
-- first while Disenchant waits for its item, on whatever it can't take; the
-- second in a fight. A verdict is kept by the link until a level, a skill
-- or a reload, so a tile first judged in such a moment stayed red after it:
-- and Disenchant pressed with the bags shut OPENS them (0.1.831), every tile
-- judged under the waiting spell. So while a spell waits for an item, or a
-- fight is on, the tooltip is not asked: what was judged before stands,
-- anything else goes by its level alone and is not kept, and the tiles are
-- looked at again once the moment is over (`B.cantOwed`, `B.CantSettle`,
-- run from the look at a waiting spell, which also hears a fight end).
-- MinimalUIDB.cantnow counts it, in words: READ IT FIRST.
function B.CantNow()
    if B.Aiming and B.Aiming() then return "a spell waits for an item" end
    local lock = _G.InCombatLockdown
    if lock and lock() then return "a fight" end
    return nil
end
function B.CantSettle()
    if not B.cantOwed or B.CantNow() then return false end
    B.cantOwed = nil
    if B.Refresh then pcall(B.Refresh, B) end
    return true
end
local cantUse, cantN = {}, 0
local function isRed(c)
    return type(c) == "table" and num(c.r) and num(c.g) and num(c.b) and c.r > 0.9 and c.g < 0.25 and c.b < 0.25
end
local KNOWN, DURABLE = _G.ITEM_SPELL_KNOWN or "Already known", (_G.DURABILITY or "Durability")
local function unusable(bag, slot, link)
    if type(link) ~= "string" or secret(link) then return false end
    local have = cantUse[link]
    if have ~= nil then return have end
    local verdict, sure = false, false
    local TI = C_TooltipInfo
    -- (0.1.1048) not asked while its red lines may be the moment's
    local now = B.CantNow()
    if now then
        B.cantOwed = true
        local db = MinimalUIDB
        if db then
            local t = db.cantnow
            if type(t) ~= "table" then t = {}; db.cantnow = t end
            local k = "the tooltip not asked, by the level alone: " .. now
            t[k] = (t[k] or 0) + 1
        end
    end
    local data = not now and TI and TI.GetBagItem and call(TI.GetBagItem, bag, slot)
    local lines = type(data) == "table" and data.lines
    if type(lines) == "table" and #lines > 0 then
        local coloured = false
        -- (0.1.909: of a recipe only its own lines count, not those of the
        -- thing it makes: Theme.lua "A RECIPE'S OWN LINES")
        local last = #lines
        if ns.OwnLines then
            last = ns.OwnLines(link, last, function(i)
                local l = lines[i]
                if type(l) == "table" then return l.leftText, l.type end
            end)
        end
        for i = 1, #lines do
            local l = lines[i]
            if type(l) == "table" then
                if l.leftColor ~= nil or l.rightColor ~= nil then coloured = true end
                local lt = l.leftText
                local skip = type(lt) == "string" and not secret(lt) and (lt == KNOWN or lt:find(DURABLE, 1, true) == 1)
                -- (0.1.721) Still being fetched: one red line that is no
                -- verdict (as on quest rewards, 0.1.713). Asked again.
                if type(lt) == "string" and not secret(lt) and lt == (_G.RETRIEVING_ITEM_INFO or "Retrieving item information") then
                    return false
                end
                if not skip and (isRed(l.leftColor) or isRed(l.rightColor))
                    and (not ns.OwnLine or ns.OwnLine(last, i, isRed(l.leftColor) and lt or nil)) then
                    verdict = true
                    -- Which red line said so, by its words: MinimalUIDB.cantwhy
                    -- (items washed red that the player could equip, 2026-11-26).
                    local db = MinimalUIDB
                    if db then
                        db.cantwhy = type(db.cantwhy) == "table" and db.cantwhy or {}
                        local rt = l.rightText
                        local said = (isRed(l.leftColor) and type(lt) == "string" and not secret(lt) and lt)
                            or (type(rt) == "string" and not secret(rt) and ("(right) " .. rt)) or "?"
                        local n = 0
                        for _ in pairs(db.cantwhy) do n = n + 1 end
                        if db.cantwhy[said] or n < 40 then db.cantwhy[said] = link:match("item:(%d+)") or "?" end
                    end
                end
            end
        end
        sure = coloured
        if MinimalUIDB and not MinimalUIDB.usediag then
            MinimalUIDB.usediag = "an item's tooltip lines " .. (coloured and "say their colours" or "do NOT say their colours: only the level is checked")
        end
    end
    if not verdict then
        -- (the level, asked plainly: also what is left if the lines say no colours)
        local f = (C_Item and C_Item.GetItemInfo) or _G.GetItemInfo
        local _, _, _, _, need = call(f, link)
        local mine = call(UnitLevel, "player")
        if num(need) and num(mine) then
            if need > mine then verdict = true end
            if not sure and lines then sure = true end
        end
    end
    if sure then
        if cantN > 400 then wipe(cantUse); cantN = 0 end
        cantUse[link] = verdict
        cantN = cantN + 1
    end
    return verdict
end
do
    local uf = CreateFrame("Frame")
    for _, e in ipairs({ "PLAYER_LEVEL_UP", "SKILL_LINES_CHANGED", "PLAYER_ENTERING_WORLD", "SPELLS_CHANGED" }) do pcall(uf.RegisterEvent, uf, e) end
    uf:SetScript("OnEvent", function() wipe(cantUse); cantN = 0 end)
end

local function updateButton(b)
    local info = itemInfo(b.bag, b.slot)
    if info and info.iconFileID then
        b.icon:SetTexture(info.iconFileID)
        b.icon:Show()
        b.icon:SetDesaturated(info.isLocked and true or false)
        b.cant = B.db.cantUse ~= false and unusable(b.bag, b.slot, info.hyperlink) or false
        if b.cant then b.icon:SetVertexColor(1, 0.30, 0.28) else b.icon:SetVertexColor(1, 1, 1) end
        b.fill(unpack(FILL))
        local n = info.stackCount
        b.count:SetText((num(n) and n > 1) and n or "")
        local q = info.quality
        local c = num(q) and q >= 2 and ITEM_QUALITY_COLORS and ITEM_QUALITY_COLORS[q]
        local isQuest, starts = questInfo(b.bag, b.slot)
        if isQuest then b.ring(1.0, 0.80, 0.20, 1)
        elseif c then b.ring(c.r, c.g, c.b, 1) else b.ring(T.border[1], T.border[2], T.border[3], 1) end
        b.bang:SetShown(starts)
        b.junk:SetShown(q == 0 and not info.hasNoValue and not starts)
        local link = info.hyperlink
        local lvl = link and not secret(link) and isGear(link) and itemLevel(link)
        b.ilvl:SetText(lvl and string.format("%d", lvl) or "")
        local up = lvl and ns.IsUpgrade and ns.IsUpgrade(link) or false
        b.up:SetShown(up); b.upBack:SetShown(up)
        -- For one of your others: gear that is not bound to you. (Judged
        -- by the item's number, as a recipe's product is: a piece with a
        -- random "of the ..." ending is judged without that ending.)
        local A = ns.Alts
        local alts = lvl and A and A.on and A.ForAlts and B.db.forAlts ~= false and not info.isBound
            and num(info.itemID) and A.ForAlts(info.itemID) or nil
        b.alts = alts or nil
        b.alt:SetShown(alts ~= nil and not up)
        b.dropWorth = dropSet[b.bag * 1000 + b.slot]
        b.dropRank = dropRank[b.bag * 1000 + b.slot]
        b.drop:SetShown(b.dropWorth ~= nil)
        -- The one to throw away first is the full red badge; the next two
        -- are the same badge smaller and faded, so the answer is one tile,
        -- with the runners-up still findable.
        local first = b.dropRank == 1
        b.drop:SetScale(first and 1 or 0.72)
        b.drop:SetAlpha(first and 1 or 0.55)
        b.glow:SetShown(C_NewItems and call(C_NewItems.IsNewItem, b.bag, b.slot) == true or false)
        local m = matches(info)
        b.icon:SetAlpha(m and 1 or 0.2)
        b.over:SetAlpha(m and 1 or 0.3)
    else
        b.icon:SetTexture(nil)
        b.icon:Hide()
        b.cant = false
        b.icon:SetVertexColor(1, 1, 1)
        b.fill(unpack(EMPTY))
        b.count:SetText("")
        b.ring(T.border[1] * 0.8, T.border[2] * 0.8, T.border[3] * 0.8, 1)
        b.junk:Hide()
        b.bang:Hide()
        b.ilvl:SetText("")
        b.up:Hide(); b.upBack:Hide()
        b.alts = nil
        b.alt:Hide()
        b.dropWorth = nil
        b.drop:Hide()
        b.glow:Hide()
    end
    local start, dur, enable = call(CC.GetContainerItemCooldown or _G.GetContainerItemCooldown, b.bag, b.slot)
    if info and num(start) and num(dur) and dur > 0 and enable ~= 0 and enable ~= false then
        b.cd:SetCooldown(start, dur)
    else
        b.cd:Clear()
    end
end

-- ── Layout ────────────────────────────────────────────────────────────────
-- Place a bag's tiles in a grid inside `frame`, starting at tile index i.
local function placeBag(frame, bag, cols, top, i)
    holderFor(bag)
    local n = shownSlots(bag, cols)
    for slot = 1, n do
        local b = buttons[bag][slot] or newButton(bag, slot)
        local row, col = math.floor(i / cols), i % cols
        b:ClearAllPoints()
        b:SetPoint("TOPLEFT", frame, "TOPLEFT", PAD + col * (TILE + GAP), -(top + row * (TILE + GAP)))
        b:Show()
        i = i + 1
    end
    for slot = n + 1, #buttons[bag] do buttons[bag][slot]:Hide() end
    return i
end

local function gridWidth(cols) return PAD * 2 + cols * TILE + (cols - 1) * GAP end
local function gridHeight(rows) return rows * (TILE + GAP) - GAP end

local function layoutCombined()
    local cols = B.db.cols
    local i, keysAt = 0, nil
    local bags = shownBags()
    for _, bag in ipairs(bags) do
        if bag == KEYRING then
            if i % cols ~= 0 then i = i + (cols - i % cols) end
            keysAt = i
        end
        -- Keys start on a fresh row, one label-height lower.
        i = placeBag(win, bag, cols, HEADER + (bag == KEYRING and 22 or 0), i)
    end
    local rows = math.max(1, math.ceil(i / cols))
    win:SetSize(gridWidth(cols), HEADER + gridHeight(rows) + (keysAt and 22 or 0) + FOOTER)
    if keysAt then
        win.keysLabel:ClearAllPoints()
        win.keysLabel:SetPoint("TOPLEFT", win, "TOPLEFT", PAD + 2,
            -(HEADER + math.floor(keysAt / cols) * (TILE + GAP) + 4))
        win.keysLabel:Show()
    else
        win.keysLabel:Hide()
    end
end

local function layoutSeparate()
    local cols = B.db.sepCols
    win:SetSize(math.max(gridWidth(cols) * 2 - PAD, 360), HEADER + FOOTER - 8)
    -- Cards stack upward from the control card, right-aligned, wrapping to a
    -- new column on the left when the screen runs out of height.
    -- Measured on the screen (the window sits above the console, and may
    -- be scaled): a stack that ran past the top was pushed back down by
    -- the screen clamp, onto the card below it, hiding that bag.
    local k = UIParent:GetEffectiveScale() / win:GetEffectiveScale()
    local maxH = UIParent:GetHeight() * k - 16
    local floor = win:GetBottom() or 40
    local anchor, colAnchor, used = win, win, floor + win:GetHeight()
    for _, bag in ipairs(shownBags()) do
        local card = cards[bag]
        -- Empty bag slots get no card and take no space (they used to keep
        -- their spot in the stack, hidden, leaving a gap).
        if card and numSlots(bag) > 0 then
            local n = placeBag(card, bag, cols, CARD_HEADER, 0)
            local h = CARD_HEADER + gridHeight(math.max(1, math.ceil(n / cols))) + PAD
            card:SetSize(gridWidth(cols), h)
            card:ClearAllPoints()
            if used + h + 8 > maxH then
                card:SetPoint("BOTTOMRIGHT", colAnchor, "BOTTOMLEFT", -8, 0)
                colAnchor, used = card, floor + h
            else
                card:SetPoint("BOTTOMRIGHT", anchor, "TOPRIGHT", 0, 8)
                used = used + h + 8
            end
            anchor = card
            card.title:SetText(bagName(bag))
        end
    end
end

local layout
B.Relayout = function() layout() end
function layout()
    if InCombatLockdown() then pending.layout = true; return end
    pending.layout = false
    if B.db.mode == "separate" then layoutSeparate() else layoutCombined() end
    -- Hide bags that are no longer listed (keyring toggled off, bag removed).
    local listed = {}
    for _, bag in ipairs(shownBags()) do listed[bag] = true end
    for bag, list in pairs(buttons) do
        if not listed[bag] then for _, b in pairs(list) do b:Hide() end end
    end
    if B.db.mode == "separate" and win:IsShown() then
        for bag, card in pairs(cards) do setCard(card, (listed[bag] and numSlots(bag) > 0) and true or false) end
    end
end

-- Where the tiles are (0.1.1068), for a tooltip put in the console's
-- corner (Tooltip.lua, `ns.TipLeftOf`): with separate bags every card that is
-- up (the control card holds no tiles), else the window. One kept list.
local tileBoxes = {}
function B.TileBoxes()
    for i = #tileBoxes, 1, -1 do tileBoxes[i] = nil end
    if not (win and win:IsShown()) then return tileBoxes end
    if B.db and B.db.mode == "separate" then
        for _, card in pairs(cards) do
            if card:IsShown() then tileBoxes[#tileBoxes + 1] = card end
        end
    else
        tileBoxes[1] = win
    end
    return tileBoxes
end

-- ── Footer / refresh ──────────────────────────────────────────────────────
local function moneyText(c)
    if not num(c) then return "" end
    local g, s, cp = math.floor(c / 10000), math.floor(c / 100) % 100, c % 100
    local parts = {}
    if g > 0 then table.insert(parts, string.format("%s|TInterface/AddOns/Meniscus/Media/circle.tga:9:9:2:0:32:32:0:32:0:32:230:194:90|t", BreakUpLargeNumbers and BreakUpLargeNumbers(g) or g)) end
    -- (Empty silver and copper are left off, as in every other window.)
    if s > 0 then table.insert(parts, string.format("%d|TInterface/AddOns/Meniscus/Media/circle.tga:9:9:2:0:32:32:0:32:0:32:184:188:198|t", s)) end
    if cp > 0 or #parts == 0 then table.insert(parts, string.format("%d|TInterface/AddOns/Meniscus/Media/circle.tga:9:9:2:0:32:32:0:32:0:32:201:138:82|t", cp)) end
    return table.concat(parts, "  ")
end

local function updateFooter()
    local free, total = 0, 0
    for _, bag in ipairs(bagList()) do
        total = total + numSlots(bag)
        local f = call(CC.GetContainerNumFreeSlots or _G.GetContainerNumFreeSlots, bag)
        if num(f) then free = free + f end
    end
    -- Full, or nearly: the count itself goes red and says so. (It was a
    -- red "Full" chip under the count, which is where the search box is:
    -- all that showed was a red smudge at the box's edge.)
    local room = freeSlots() -- (ordinary bags only)
    local count = string.format("%d of %d slots free", free, total)
    if room <= 2 then
        count = "|cfff27366" .. (room == 0 and "Full" or "Almost full") .. ":  " .. count .. "|r"
    end
    win.shell:SetSubtitle(count)
    win.shell:SetChip(nil)
    win.money:SetText(moneyText(GetMoney()))
    for _, t in ipairs(win.bagTiles) do
        local tex = GetInventoryItemTexture("player", t.inv)
        t.icon:SetTexture(tex)
        t.icon:SetShown(tex ~= nil)
        t.icon:SetDesaturated(false)
        t.icon:SetAlpha(1)
        for _, l in ipairs(t.plus or {}) do l:SetShown(not tex) end
    end
end

function B:Refresh()
    if not win or not win:IsShown() then return end
    if pending.layout and not InCombatLockdown() then layout() end
    -- Full or nearly: mark the three cheapest stacks to throw away.
    if B.db.cheapest ~= false and freeSlots() <= 2 then
        for k in pairs(why) do why[k] = nil end
        local ok, err = pcall(findCheapest, 3)
        if MinimalUIDB then
            local d = { "at " .. date("%H:%M:%S") .. "  free " .. freeSlots() .. "  candidates " .. #dropList
                .. "  ok " .. tostring(ok) .. (ok and "" or ("  " .. tostring(err))) }
            for _, l in ipairs(bagNote) do d[#d + 1] = l end
            for k, v in pairs(why) do d[#d + 1] = k .. ": " .. v end
            for k, v in pairs(dropSet) do d[#d + 1] = "marked bag " .. math.floor(k / 1000) .. " slot " .. (k % 1000) .. " worth " .. tostring(v) end
            MinimalUIDB.dropdiag = d
        end
    else
        if MinimalUIDB and B.db.cheapest ~= false then
            local d = { "at " .. date("%H:%M:%S") .. "  not full: free " .. freeSlots() }
            for _, l in ipairs(bagNote) do d[#d + 1] = l end
            MinimalUIDB.dropdiag = d
        end
        for k in pairs(dropSet) do dropSet[k] = nil end
    end
    for _, list in pairs(buttons) do
        for _, b in pairs(list) do if b:IsShown() then pcall(updateButton, b) end end
    end
    pcall(updateFooter)
end

-- Footer bag slots: the equipped bags (drag bags in and out).
local function makeBagTile(parent, index)
    local inv = call(CC.ContainerIDToInventoryID or _G.ContainerIDToInventoryID, index)
    if not inv then return end
    local t = CreateFrame("Button", nil, parent)
    t:SetSize(24, 24)
    t.inv = inv
    t.empty = select(2, call(GetInventorySlotInfo, "Bag" .. (index - 1) .. "Slot"))
    ns.RoundedRect(t, -8, 0, 6, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(t, -7, 1, 5, unpack(FILL))
    local mask = t:CreateMaskTexture()
    mask:SetTexture(MEDIA .. "rounded.tga", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
    mask:SetPoint("TOPLEFT", 2, -2); mask:SetPoint("BOTTOMRIGHT", -2, 2)
    t.icon = t:CreateTexture(nil, "ARTWORK")
    t.icon:SetAllPoints(mask)
    t.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
    t.icon:AddMaskTexture(mask)
    local hl = t:CreateTexture(nil, "HIGHLIGHT")
    hl:SetAllPoints(mask); hl:SetColorTexture(1, 1, 1, 0.12); hl:AddMaskTexture(mask)
    -- An empty slot: a plain "+" in place of a picture, so free slots are
    -- seen at a glance (and read as somewhere a bag can be dropped).
    t.plus = {}
    for i, q in ipairs({ { -4, 0, 4, 0 }, { 0, -4, 0, 4 } }) do
        local l = t:CreateLine(nil, "OVERLAY")
        l:SetThickness(1.6)
        l:SetColorTexture(T.textDim[1], T.textDim[2], T.textDim[3], 0.9)
        l:SetStartPoint("CENTER", t, q[1], q[2])
        l:SetEndPoint("CENTER", t, q[3], q[4])
        t.plus[i] = l
    end
    t.extra = index > (_G.NUM_BAG_SLOTS or 4)
    t:RegisterForClicks("LeftButtonUp")
    t:RegisterForDrag("LeftButton")
    local function swap()
        if CursorHasItem() then call(PutItemInBag, inv) else call(PickupBagFromSlot, inv) end
    end
    t:SetScript("OnClick", swap)
    t:SetScript("OnDragStart", function() call(PickupBagFromSlot, inv) end)
    t:SetScript("OnReceiveDrag", swap)
    t:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_TOP")
        if not GameTooltip:SetInventoryItem("player", inv) then
            GameTooltip:SetText(self.extra and "Empty profession bag slot" or "Empty bag slot", 1, 1, 1)
            GameTooltip:AddLine(self.extra and "Drop a herb, mining or other profession bag here."
                or "Drop a bag here.", 0.7, 0.7, 0.75)
        end
        GameTooltip:Show()
    end)
    t:SetScript("OnLeave", function() GameTooltip:Hide() end)
    return t
end

-- ── Build ─────────────────────────────────────────────────────────────────
local function build()
    win = newCard("MinimalUIBags")
    win:SetMovable(true)
    local pos = B.db.pos
    if pos then win:SetPoint(pos[1], UIParent, pos[2], pos[3], pos[4])
    else win:SetPoint("BOTTOMRIGHT", UIParent, "BOTTOMRIGHT", -60, 130) end
    table.insert(UISpecialFrames, "MinimalUIBags")
    -- The stack of cards depends on where the window sits: laid out again
    -- when the dock moves it.
    local relay = false
    hooksecurefunc(win, "SetPoint", function()
        if relay or B.db.mode ~= "separate" then return end
        relay = true
        C_Timer.After(0.05, function()
            relay = false
            if win:IsShown() and B.Relayout then pcall(B.Relayout) end
        end)
    end)

    win.shell = ns:CreateShell(win, { onClose = function() B:Close() end })
    win.shell:SetTitle("Bags")
    win.shell:SetIcon("Interface/Icons/INV_Misc_Bag_08")
    win.shell:SetRing({ 0.80, 0.62, 0.38 })
    local band = win.shell.band

    -- Search: rounded field with a placeholder (bottom-right of the band).
    local box = CreateFrame("EditBox", nil, win)
    box:SetAutoFocus(false)
    box:SetSize(130, 22)
    box:SetTextInsets(10, 10, 0, 0)
    ns:SetFont(box, 11, "")
    box:SetTextColor(unpack(T.text))
    ns.RoundedRect(box, -8, 0, 11, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(box, -7, 1, 10, 0.05, 0.05, 0.06, 1)
    local hint = text(box, 11, false, T.textDim)
    hint:SetPoint("LEFT", 10, 0)
    hint:SetText("Search")
    box:SetScript("OnEscapePressed", function(self) self:SetText(""); self:ClearFocus() end)
    box:SetScript("OnEnterPressed", function(self) self:ClearFocus() end)
    box:SetScript("OnTextChanged", function(self)
        local t = self:GetText() or ""
        hint:SetShown(t == "" and not self:HasFocus())
        B.search = t:lower()
        B:Refresh()
    end)
    box:SetScript("OnEditFocusGained", function() hint:Hide() end)
    box:SetScript("OnEditFocusLost", function(self) hint:SetShown((self:GetText() or "") == "") end)
    if ns.SearchX then ns.SearchX.Add(box) end
    win.search = box

    local sort
    if CC.SortBags or _G.SortBags then
        sort = pill(win, "Sort", function() call(CC.SortBags or _G.SortBags) end)
        sort:SetPoint("BOTTOMRIGHT", band, "BOTTOMRIGHT", -14, 14)
    end
    local keys
    -- (0.1.830: what the game says of its keyring, for the record. Its own
    -- keyring button is hidden where C_ActionBar.ShouldShowKeyring() is
    -- false; whether that is so here is not yet known.)
    if MinimalUIDB then
        local okK, shows = pcall(function() return C_ActionBar.ShouldShowKeyring() end)
        MinimalUIDB.keyring = "the game shows its keyring: " .. (okK and tostring(shows) or "not asked (no such call)")
            .. "; slots " .. numSlots(KEYRING) .. "; number " .. tostring(KEYRING)
    end
    if numSlots(KEYRING) > 0 then
        keys = pill(win, "Keys", function(self)
            if InCombatLockdown() then return end
            B.db.showKeys = not B.db.showKeys
            self.on = B.db.showKeys; self:Repaint()
            layout(); B:Refresh()
        end)
        keys.on = B.db.showKeys; keys:Repaint()
        if sort then keys:SetPoint("RIGHT", sort, "LEFT", -6, 0)
        else keys:SetPoint("BOTTOMRIGHT", band, "BOTTOMRIGHT", -14, 14) end
    end
    local left = keys or sort
    if left then box:SetPoint("RIGHT", left, "LEFT", -8, 0)
    else box:SetPoint("BOTTOMRIGHT", band, "BOTTOMRIGHT", -14, 14) end
    win.shell:Lift(box, sort, keys)
    win.keysLabel = text(win, 10, true, T.textDim)
    win.keysLabel:SetText("Keys")
    win.keysLabel:Hide()

    local line = win:CreateTexture(nil, "BORDER")
    line:SetColorTexture(T.border[1], T.border[2], T.border[3], 0.8)
    line:SetHeight(1)
    line:SetPoint("BOTTOMLEFT", PAD, FOOTER - 8)
    line:SetPoint("BOTTOMRIGHT", -PAD, FOOTER - 8)
    win.bagTiles = {}
    local x = PAD
    -- (The extra slot too, where the client has one: a herb pouch or other
    -- profession bag goes there, and had no tile.)
    local extraSlot = (_G.NUM_REAGENTBAG_SLOTS and _G.NUM_REAGENTBAG_SLOTS > 0) and 1 or 0
    for i = 1, (_G.NUM_BAG_SLOTS or 4) + extraSlot do
        local t = makeBagTile(win, i)
        if t then
            t:SetPoint("BOTTOMLEFT", win, "BOTTOMLEFT", x, 10)
            x = x + 28
            table.insert(win.bagTiles, t)
        end
    end
    win.money = text(win, 12, true)
    win.money:SetPoint("BOTTOMRIGHT", win, "BOTTOMRIGHT", -PAD, 16)

    if B.db.mode == "separate" then
        -- A card for every slot a bag can go in, used or not: cards are
        -- only made here, so a bag equipped later (a first herb pouch) had
        -- none and never showed until the next reload.
        for bag = 0, (_G.NUM_BAG_SLOTS or 4) + extraSlot do cards[bag] = newCard() end
        cards[KEYRING] = newCard()
        for _, card in pairs(cards) do
            card.title = text(card, 11, true, T.textDim)
            card.title:SetPoint("TOPLEFT", PAD + 2, -11)
            -- (A long bag name on a narrow card is cut short with dots, not
            -- left to run off the card's edge.)
            card.title:SetPoint("RIGHT", card, "RIGHT", -(PAD + 2), 0)
            card.title:SetJustifyH("LEFT")
            card.title:SetWordWrap(false)
        end
    end

    local tg = _G.MinimalUIBagsToggle
    if tg and SecureHandlerSetFrameRef then
        SecureHandlerSetFrameRef(tg, "win", win)
        local n = 0
        for _, card in pairs(cards) do
            n = n + 1
            card.ref = n
            SecureHandlerSetFrameRef(tg, "card" .. n, card)
        end
        tg:SetAttribute("cards", n)
    end

    -- Everything a showing needs: tiles laid out, and the secure toggle
    -- told which cards to show. (Also run once at login with the window
    -- shut: see B:Prime.)
    B.prepare = function()
        layout()
        if B.db.mode == "separate" then
            for bag, card in pairs(cards) do
                local want = numSlots(bag) > 0 and (bag ~= KEYRING or B.db.showKeys)
                setCard(card, want and true or false)
            end
        end
        B:Refresh()
    end
    win:SetScript("OnShow", function()
        call(PlaySound, SOUNDKIT and SOUNDKIT.IG_BACKPACK_OPEN)
        B.shownAt = GetTime()
        B.prepare()
    end)
    win:SetScript("OnHide", function()
        call(PlaySound, SOUNDKIT and SOUNDKIT.IG_BACKPACK_CLOSE)
        win.search:ClearFocus()
        if not InCombatLockdown() then
            for _, card in pairs(cards) do card:Hide() end
        end
        if C_NewItems and C_NewItems.ClearAll then pcall(C_NewItems.ClearAll) end
    end)
end

-- Made ready at login, out of sight. The window and its tiles are secure
-- and can't be built in a fight, so if the bags had not been opened since
-- logging in (or a reload), the bag key in a fight fell back to the game's
-- own bags, and using anything from those was refused ("blocked from an
-- action only available to the Blizzard UI"): reported with a health potion
-- mid-fight. Now ours is always built and laid out before the first fight,
-- and the secure toggle can show it.
function B:Prime()
    if win or InCombatLockdown() then return end
    build()
    if not (win and B.prepare) then return end
    B.prepare()
    if not win:IsShown() then
        for _, card in pairs(cards) do card:Hide() end
    end
end

-- Our windows hold secure tiles, so they can only open/close out of combat.
function B:CanToggle() return not InCombatLockdown() end

function B:Open()
    if not win then
        if InCombatLockdown() then return false end
        build()
    end
    if win:IsShown() then return true end
    if InCombatLockdown() then return false end
    win:Show()
    return true
end

-- Who closes the bags, and a hold on it (0.1.838). Reported: "when i open
-- my bank at a banker, if my bags are open, the bank panel opens but it
-- closes my bags". Every close says why: "hand" (the X, the bag key: the
-- default), "game toggle" / "game close" (the game's own bag functions,
-- hooked below), "window" (Windows.lua: Escape, or the game closing its
-- windows), "bank" (the bank going, for bags it opened). B:Hold(seconds):
-- for that long only a "hand" or "bank" close is taken (Bank.lua, as the
-- bank opens). What was closed or refused is kept, the last twelve, in
-- MinimalUIDB.bagclose: READ IT FIRST if the bags close unasked again.
local function closeNote(why, what)
    if not MinimalUIDB then return end
    local t = MinimalUIDB.bagclose
    if type(t) ~= "table" then t = {} MinimalUIDB.bagclose = t end
    t[#t + 1] = date("%H:%M:%S") .. " " .. why .. (what and (": " .. what) or "")
    while #t > 12 do table.remove(t, 1) end
end
B.CloseNote = closeNote
function B:Hold(seconds) self.holdUntil = GetTime() + (seconds or 0.5) end

function B:Close(why)
    why = why or "hand"
    if not win or not win:IsShown() then return end
    if why ~= "hand" and why ~= "bank" and (self.holdUntil or 0) > GetTime() then
        closeNote(why, "refused, the bank had just opened")
        return
    end
    if InCombatLockdown() then pending.hide = true; return end
    self.closedAt, self.closedWhy = GetTime(), why
    if why == "game toggle" or why == "game close" then closeNote(why, "closed") end
    win:Hide()
end

function B:Toggle()
    if win and win:IsShown() then self:Close("hand") else self:Open() end
end

-- ── Taking over Blizzard's bags ───────────────────────────────────────────
-- A Blizzard inventory bag frame that opens is closed at once and ours opens
-- instead — unless ours can't open (combat), then Blizzard's stays. Toggle
-- keys: if ours was already open before this frame, the toggle closes it.
local function blizzardContainers()
    local list = {}
    local i = 1
    while _G["ContainerFrame" .. i] do table.insert(list, _G["ContainerFrame" .. i]); i = i + 1 end
    if _G.ContainerFrameCombinedBags then table.insert(list, ContainerFrameCombinedBags) end
    return list
end

-- Hiding Blizzard's frame makes Blizzard report "bag closed" (CloseBackpack
-- etc.), which must not close ours: those reports are ignored while we hide.
local hidingBlizzard = false
-- What a toggle should do depends on whether ours was open BEFORE the key
-- press; Blizzard's frame showing during the toggle records that.
local blizzShownAt, wasOpenBefore = nil, nil

local function hookContainer(f)
    if f.__muiHooked then return end
    f.__muiHooked = true
    f:HookScript("OnShow", function(self)
        if self ~= _G.ContainerFrameCombinedBags and not isInventoryBag(self:GetID()) then return end -- bank
        -- Only the first Blizzard bag frame of a key press says what ours was
        -- before (later ones would see ours already open).
        if blizzShownAt ~= GetTime() then
            blizzShownAt, wasOpenBefore = GetTime(), (win and win:IsShown()) or false
        end
        if B:Open() then
            hidingBlizzard = true
            self:Hide()
            hidingBlizzard = false
        end
    end)
end

local function openedThisFrame() return B.shownAt == GetTime() end

-- The game's bag functions call one another: its OpenAllBags (a bank, a
-- vendor, the mail opening) goes OpenBackpack -> ToggleBackpack -> ToggleBag
-- when its own backpack is not up, which with ours it never is; and its
-- ToggleAllBags goes the other way, through OpenBackpack. Our hooks run
-- after each of them, the innermost first, so the LAST one to speak is the
-- call the game really made. So (0.1.838): what a toggle wants closed is
-- closed a moment later, and not at all if an "open" spoke after it. Before,
-- the inner toggle closed ours at once and the outer open put them back: a
-- close and an open at every bank, vendor and mailbox.
local askSeq, openSeq = 0, 0
local function askedOpen()
    askSeq = askSeq + 1
    openSeq = askSeq
    B:Open()
end
local function askedClose(why)
    askSeq = askSeq + 1
    local mine = askSeq
    C_Timer.After(0, function()
        if openSeq > mine then return end
        B:Close(why)
    end)
end

local function toggleHook()
    if blizzShownAt == GetTime() then
        -- Blizzard opened its bags in this call: close ours if it was
        -- already open, otherwise it just opened (keep it). (Not forgotten
        -- until the frame is over: the toggles inside one call each come by
        -- here, and a later one took ours, opened a moment before, for
        -- "open before".)
        if wasOpenBefore then askedClose("game toggle") end
        return
    end
    if not win or not win:IsShown() then B:Open()
    elseif not openedThisFrame() then askedClose("game toggle") end
end

-- Vendor or bank open: right-click sells / deposits instead of using
-- (see newButton). kind = "sell" | "bank" | "mail" | nil.
function B:SetInteract(kind)
    if InCombatLockdown() then return end
    self.interact = kind
    self.sellMode = kind == "sell"
    local on = kind ~= nil
    for bag, list in pairs(buttons) do
        if bag >= 0 then
            for _, b in pairs(list) do
                if on then b:SetAttribute("*type2", nil) else b:SetAttribute("*type2", "item") end
            end
        end
    end
end

-- Whether a spell is waiting for an item, as the last look found it. (Until
-- 0.1.859 this also gave every tile's left button the game's "item" action
-- for the wait, which equips gear: see "A click on a tile while a spell
-- waits". Nothing is switched on the tiles any more.)
function B:SetTargeting(on)
    self.targeting = on and true or false
end

-- ── A spell that wants an item ────────────────────────────────────────────
-- (0.1.831, reported: Disenchant pressed on the professions disc: "i
-- expected my bags to open, but instead, my character panel opened", and
-- its X closed it "for a fraction of a second ... but then the panel just
-- opens again", until the spell was let go. Two faults. (1) Every spell
-- that waits for an item opened the sheet, as if it wanted gear you wear;
-- only Feed Pet was known to want something out of the bags. Disenchant,
-- Prospecting, Milling and Pick Lock do too. (2) The look that opens the
-- window ran at every change of the cursor while the spell waited, and
-- opened it again each time. Now a window is opened ONCE for each time a
-- spell starts waiting; what you close stays closed.)
local FEED_PET = 6991
function ns.IsFeedingPet()
    local f = (C_Spell and C_Spell.IsCurrentSpell) or _G.IsCurrentSpell
    if not f then return false end
    local ok, on = pcall(f, FEED_PET)
    return ok and on == true
end
-- Spells that want something out of your bags, by the name the game knows
-- them under (a name the game does not know, or knows otherwise in another
-- language, is simply not found: the sheet opens, as before).
local BAG_AIM = { "Disenchant", "Prospecting", "Milling", "Pick Lock" }
local aimIds = {}
-- Two ways of knowing which spell waits. The game's "is this spell the
-- current one" (its notes say "being cast or queued"; whether a spell that
-- waits for an item counts is not written anywhere, Feed Pet has gone by
-- it). And, for a press on one of OUR buttons (the discs by the map), the
-- spell that button casts, told us as it is pressed: good for the wait
-- that starts within a moment of the press, and until that wait ends.
local hintId, hintAt, hintLive
function ns.AimHint(id) hintId, hintAt = id, GetTime() end
-- nil: no; else the spell's name
function ns.AimsAtBags()
    if ns.IsFeedingPet() then return "Feed Pet" end
    local cur = (C_Spell and C_Spell.IsCurrentSpell) or _G.IsCurrentSpell
    local info = C_Spell and C_Spell.GetSpellInfo
    if not info then return nil end
    local hinted = hintLive or (hintAt and GetTime() - hintAt < 1.5 and hintId) or nil
    for k = 1, #BAG_AIM do
        local name = BAG_AIM[k]
        local id = aimIds[name]
        if not id then
            -- (not kept while unknown: a profession may be learned later)
            local okI, t = pcall(info, name)
            id = okI and type(t) == "table" and num(t.spellID) and t.spellID or nil
            aimIds[name] = id
        end
        if id then
            if hinted == id then hintLive = id return name end
            if cur then
                local ok, on = pcall(cur, id)
                if ok and on == true then return name end
            end
        end
    end
    return nil
end
-- What to open NOW for a spell that wants an item: "bags", "sheet" or nil.
-- st: a table the caller keeps between looks. Once for each time a spell
-- starts waiting (and once more should the answer turn from one to the
-- other while it waits).
function ns.AimStep(st, want, bags)
    if not want then st.opened = nil return nil end
    local what = bags and "bags" or "sheet"
    if st.opened == what then return nil end
    st.opened = what
    return what
end
local function aimNote(what)
    if not MinimalUIDB then return end
    local t = MinimalUIDB.aimdiag
    if type(t) ~= "table" then t = {}; MinimalUIDB.aimdiag = t end
    t[#t + 1] = (date and date("%H:%M:%S ") or "") .. what
    while #t > 8 do table.remove(t, 1) end
end
local aimSt = {}
function B.AimLook()
    local ok, want = pcall(function() return SpellIsTargeting() and SpellCanTargetItem() end)
    want = ok and want and true or false
    B:SetTargeting(want)
    -- (the wait a press of ours started is over: its word no longer holds)
    if not want and hintLive then hintLive, hintAt = nil, nil end
    local spell = want and ns.AimsAtBags() or nil
    local open = ns.AimStep(aimSt, want, spell ~= nil)
    if open then aimNote("an item is wanted: " .. (spell and (spell .. ", the bags") or "the sheet")) end
    if open == "bags" and not InCombatLockdown() then B:Open() end
    -- (0.1.1048: tiles not judged by their tooltips during the wait, or a fight)
    if B.CantSettle then B.CantSettle() end
end
-- ── end of a spell that wants an item

-- With the "Cheapest: ..." warning comes a pill that stays put for a few
-- seconds: "Destroy <item>". Click it and the game asks once ("Destroy?"),
-- then the stack is gone: no opening the bags, finding it and dragging it
-- out. It checks that the same thing is still in that slot first.
-- (0.1.1233, asked for: "i need it to say how much money i'm destroying if
-- i select that option". The warning above the pill named the price, the
-- pill and the question did not.) Both say what the stack sells for, as it
-- lies in that slot when asked: the price of one times how many are there
-- now, so a stack that grew since the offer is not understated.
local destroyPill, destroyTok = nil, 0
function B.DestroyWorth(d)
    if type(d) ~= "table" or not num(d.each) then return nil end
    local info = itemInfo(d.bag, d.slot)
    local link = info and info.hyperlink
    local n = d.count
    if type(link) == "string" and not secret(link) and link == d.link and num(info.stackCount) then n = info.stackCount end
    return d.each * (num(n) and n or 1)
end
function B.DestroyLabel(d)
    local name = type(d.link) == "string" and d.link:match("%[(.-)%]") or "?"
    local worth = B.DestroyWorth(d)
    return "Destroy " .. name .. ((num(d.count) and d.count > 1) and ("  x" .. d.count) or "") .. (worth and ("   " .. moneyText(worth)) or "")
end
function B.DestroyAsk(d)
    local worth = B.DestroyWorth(d)
    return d.link, worth and ("Sells for " .. moneyText(worth)) or ""
end
if StaticPopupDialogs then
    StaticPopupDialogs["MENISCUS_DESTROY"] = {
        text = "Destroy %s?\n%s",
        button1 = _G.YES or "Yes", button2 = _G.NO or "No",
        OnAccept = function(_, data)
            if type(data) ~= "table" then return end
            local info = itemInfo(data.bag, data.slot)
            local link = info and info.hyperlink
            if type(link) ~= "string" or secret(link) or link ~= data.link or info.isLocked then
                return ns:Print("That stack has moved; nothing destroyed.")
            end
            pcall(ClearCursor)
            pickup(data.bag, data.slot)
            local kind = GetCursorInfo and GetCursorInfo()
            if kind == "item" then pcall(DeleteCursorItem) end
            pcall(ClearCursor)
        end,
        timeout = 20, whileDead = true, hideOnEscape = true, preferredIndex = 3,
    }
end
function B.OfferDestroy(e)
    if not (e and e.link and StaticPopup_Show and ns.Pill) then return end
    if not destroyPill then
        destroyPill = ns.Pill(UIParent, "Destroy", function(self)
            local d = self.data
            self:Hide()
            if d then
                local what, worth = B.DestroyAsk(d)
                StaticPopup_Show("MENISCUS_DESTROY", what, worth, d)
            end
        end, { h = 24, font = 11, pad = 28, ring = true })
        destroyPill:SetFrameStrata("HIGH")
        destroyPill:SetPoint("CENTER", UIParent, "CENTER", 0, -46)
        destroyPill:Hide()
    end
    local n = (num(e.count) and e.count > 0) and e.count or 1
    destroyPill.data = { bag = e.bag, slot = e.slot, link = e.link, count = n, each = num(e.worth) and e.worth / n or nil }
    destroyPill:SetLabel(B.DestroyLabel(destroyPill.data))
    destroyPill:Show()
    destroyTok = destroyTok + 1
    local tok = destroyTok
    C_Timer.After(12, function() if tok == destroyTok and destroyPill then destroyPill:Hide() end end)
end

function B.DropLine(worth, rank)
    GameTooltip:AddLine(" ")
    local lead = (rank == 2 and "Second cheapest to throw away") or (rank == 3 and "Third cheapest to throw away") or "Cheapest to throw away"
    GameTooltip:AddLine(lead .. ": the stack sells for " .. moneyText(worth), 0.95, 0.55, 0.50, true)
end
-- What is still lying in the open loot window, at its best: the most any
-- one of the things in it sells for. Returns nil when that can't be said
-- or doesn't settle it: no loot open, a price not known, or something in
-- there that is worth having whatever it sells for (a quest item, anything
-- green or better).
local function lootWorth()
    local n = call(_G.GetNumLootItems)
    if not num(n) or n == 0 then return nil end
    local f = (C_Item and C_Item.GetItemInfo) or _G.GetItemInfo
    local best
    for slot = 1, n do
        local tex, _, qty, _, quality, _, isQuest = call(_G.GetLootSlotInfo, slot)
        local link = tex and _G.GetLootSlotLink and call(_G.GetLootSlotLink, slot)
        if type(link) == "string" and not secret(link) then
            if secret(isQuest) or isQuest then return nil end
            if not num(quality) or quality >= 2 then return nil end
            local _, _, _, _, _, _, _, _, _, _, price = call(f, link)
            if not num(price) then return nil end
            local worth = price * (num(qty) and qty > 0 and qty or 1)
            if not best or worth > best then best = worth end
        end
    end
    return best
end
-- "Inventory is full": name the cheapest stack, wherever the bags window is.
do
    local last = 0
    local f = CreateFrame("Frame")
    f:RegisterEvent("UI_ERROR_MESSAGE")
    f:SetScript("OnEvent", function(_, _, _, msg)
        if not (B.db and B.db.cheapest ~= false) then return end
        if type(msg) ~= "string" or secret(msg) or msg ~= _G.ERR_INV_FULL then return end
        -- (Not twice for one click: the game can say "full" more than once
        -- for it. It was eight seconds, which also swallowed the next thing
        -- you tried to pick up from the same corpse after making room.)
        local now = GetTime()
        if now - last < 1.2 then return end
        last = now
        local ok, list = pcall(findCheapest, 3)
        local e = ok and list[1]
        if not (e and ns.FloatWarning) then return end
        local name = e.link:match("%[(.-)%]") or "?"
        -- Nothing left in the loot is worth more than the cheapest thing
        -- you carry: say so, and don't offer to destroy anything for it.
        local okW, there = pcall(lootWorth)
        if okW and there and there <= e.worth then
            ns.FloatWarning(e.icon, "Not worth making room", "loot " .. moneyText(there) .. ", cheapest " .. moneyText(e.worth))
            return
        end
        ns.FloatWarning(e.icon, "Cheapest: " .. name .. (e.count > 1 and ("  x" .. e.count) or ""), moneyText(e.worth))
        pcall(B.OfferDestroy, e)
        if B.Refresh then pcall(B.Refresh, B) end
    end)
end
-- Before it costs you something. Two warnings, both pills:
--   * the bags have just become full, or all but (one slot left);
--   * a quest is about to hand you items and there isn't room for them: a
--     turn-in with full bags fails ("... failed: Inventory is full"), and
--     the cheapest stack to throw away is named with it.
do
    local BAG_ICON = "Interface/Icons/INV_Misc_Bag_08"
    local born, lastFree = GetTime(), nil
    local function cheapestPill()
        local ok, list = pcall(findCheapest, 3)
        local e = ok and list[1]
        if not e then return end
        local name = e.link:match("%[(.-)%]") or "?"
        ns.FloatWarning(e.icon, "Cheapest: " .. name .. (e.count > 1 and ("  x" .. e.count) or ""), moneyText(e.worth))
        pcall(B.OfferDestroy, e)
    end
    local f = CreateFrame("Frame")
    f:RegisterEvent("BAG_UPDATE_DELAYED")
    f:RegisterEvent("QUEST_COMPLETE")
    f:SetScript("OnEvent", function(_, e)
        if not (B.db and B.db.cheapest ~= false and ns.FloatWarning) then return end
        local free = freeSlots()
        if e == "BAG_UPDATE_DELAYED" then
            -- Said once things have settled: looting several things at once
            -- reports the bags after each, and "1 slot left" was announced
            -- on the way to full, with nothing said when the last slot went.
            -- Half a second after the last change, what is true then is
            -- what is said: nearly full, or full (also when going from one
            -- slot to none).
            f.tok = (f.tok or 0) + 1
            local tok = f.tok
            C_Timer.After(0.5, function()
                if tok ~= f.tok then return end
                local now = freeSlots()
                if lastFree and now < lastFree and now <= 1 and GetTime() - born > 10 then
                    ns.FloatWarning(BAG_ICON, now == 0 and "Bags full" or "Bags nearly full", now == 0 and "no room" or "1 slot left")
                end
                lastFree = now
            end)
            return
        end
        -- QUEST_COMPLETE: the reward page is up.
        local fixed = call(_G.GetNumQuestRewards)
        local choices = call(_G.GetNumQuestChoices)
        local need = (num(fixed) and fixed or 0) + ((num(choices) and choices > 0) and 1 or 0)
        if need > 0 and free < need then
            ns.FloatWarning(BAG_ICON, "No room for the reward", free .. " free, " .. need .. " needed")
            pcall(cheapestPill)
            if B.Refresh then pcall(B.Refresh, B) end
        end
    end)
end

function B:OnInit(db)
    self.db = db
    -- (An answer about the others that had to wait for the game: look again.)
    if ns.Alts and ns.Alts.Listen then ns.Alts.Listen(function() pcall(B.Refresh, B) end) end
    local aim = CreateFrame("Frame")
    for _, e in ipairs({ "CURRENT_SPELL_CAST_CHANGED", "CURSOR_CHANGED", "PLAYER_REGEN_DISABLED", "PLAYER_REGEN_ENABLED" }) do
        pcall(aim.RegisterEvent, aim, e)
    end
    local queued = false
    aim:SetScript("OnEvent", function(_, e)
        if e == "PLAYER_REGEN_DISABLED" then B:SetTargeting(false) return end
        if queued then return end
        queued = true
        C_Timer.After(0, function()
            queued = false
            B.AimLook()
        end)
    end)
    db.cols, db.sepCols, db.mode = db.cols or 10, db.sepCols or 4, db.mode or "combined"
    for _, f in ipairs(blizzardContainers()) do hookContainer(f) end
    for _, fn in ipairs({ "ToggleAllBags", "ToggleBackpack", "ToggleBag" }) do
        if _G[fn] then hooksecurefunc(fn, toggleHook) end
    end
    for _, fn in ipairs({ "OpenAllBags", "OpenBackpack", "OpenBag" }) do
        if _G[fn] then hooksecurefunc(fn, askedOpen) end
    end
    for _, fn in ipairs({ "CloseAllBags", "CloseBackpack" }) do
        if _G[fn] then
            -- (0.1.712) Not closed here and now: on Escape the game calls
            -- CloseAllBags FIRST and only then looks for a window to close
            -- (CloseAllWindows). With ours closed already it found none,
            -- so the game menu opened as well and Escape had to be pressed
            -- twice. Left a moment, ours is still up when the game looks:
            -- the Esc stand-in (Windows.lua) closes the newest window and
            -- the game counts Escape as used. If that stand-in closed
            -- something on this press, this close is dropped (one Escape,
            -- one window); so is it if the bags were opened since.
            -- (0.1.838) Asked for the bank's own frame, as the bank goes:
            -- Bank.lua sees to the bags, which go with the bank only if it
            -- was the bank that opened them. The game closes "its" bags
            -- inside that call (CloseBackpack, hooked too): dropped as well.
            hooksecurefunc(fn, function(frame)
                if hidingBlizzard or openedThisFrame() then return end
                local BKm = ns.modules.Bank
                if frame and frame == _G.BankFrame and BKm and BKm.db then
                    B.keepAt = GetTime()
                    return
                end
                local at = GetTime()
                C_Timer.After(0, function()
                    if (ns.EscClosedAt or -1) >= at then return end
                    if (B.shownAt or -1) >= at then return end
                    if B.keepAt == at then return end
                    B:Close("game close")
                end)
            end)
        end
    end
    local vendor = CreateFrame("Frame")
    vendor:RegisterEvent("MERCHANT_SHOW")
    vendor:RegisterEvent("MERCHANT_CLOSED")
    vendor:SetScript("OnEvent", function(_, e) B:SetInteract(e == "MERCHANT_SHOW" and "sell" or nil) end)

    -- Bag keys: whatever you've bound to Open all bags, Toggle backpack or a
    -- single bag clicks our own toggle (Blizzard's routing for those differs
    -- per binding). In combat ours can't open, so Blizzard's bags open.
    -- A secure handler: in combat its snippet shows / hides our (protected)
    -- windows, which ordinary code may not. Out of combat the snippet does
    -- nothing and the normal toggle below runs.
    local toggle = CreateFrame("Button", "MinimalUIBagsToggle", UIParent, "SecureHandlerClickTemplate")
    toggle:SetAttribute("_onclick", [[
        if not PlayerInCombat() then return end
        local w = self:GetFrameRef("win")
        if not w then return end
        local show = not w:IsShown()
        if show then w:Show() else w:Hide() end
        for i = 1, (self:GetAttribute("cards") or 0) do
            -- Only cards that were showing (they hold item tiles, so they
            -- can be shown / hidden here); the others are hidden already.
            if self:GetAttribute("cardon" .. i) then
                local c = self:GetFrameRef("card" .. i)
                if c then
                    if show then c:Show() else c:Hide() end
                end
            end
        end
    ]])
    toggle:HookScript("OnClick", function()
        if InCombatLockdown() then
            -- Ours was never built: fall back to Blizzard's bags.
            if not win and _G.ToggleAllBags then ToggleAllBags() end
            return
        end
        B:Toggle()
    end)
    local owner = CreateFrame("Frame")
    local function bindKeys()
        if InCombatLockdown() then owner.pending = true; return end
        owner.pending = false
        ClearOverrideBindings(owner)
        local actions = { "OPENALLBAGS", "TOGGLEBACKPACK", "TOGGLEBAG1", "TOGGLEBAG2", "TOGGLEBAG3",
                          "TOGGLEBAG4", "TOGGLEBAG5", "TOGGLEREAGENTBAG", "TOGGLEKEYRING" }
        for _, action in ipairs(actions) do
            local keys = { GetBindingKey(action) }
            for _, key in ipairs(keys) do
                if key then SetOverrideBindingClick(owner, false, key, "MinimalUIBagsToggle") end
            end
        end
    end
    owner:RegisterEvent("PLAYER_ENTERING_WORLD")
    owner:RegisterEvent("UPDATE_BINDINGS")
    owner:RegisterEvent("PLAYER_REGEN_ENABLED")
    owner:SetScript("OnEvent", function(_, e)
        -- (The bags, made ready: a moment after coming into the world, when
        -- the bags' contents are known; after the fight if that was in one.)
        if not win then
            if e == "PLAYER_ENTERING_WORLD" then
                C_Timer.After(2, function() pcall(B.Prime, B) end)
            elseif e == "PLAYER_REGEN_ENABLED" then
                pcall(B.Prime, B)
            end
        end
        if e == "PLAYER_REGEN_ENABLED" and not owner.pending then return end
        bindKeys()
    end)

    local ev = CreateFrame("Frame")
    for _, e in ipairs({ "BAG_UPDATE", "BAG_UPDATE_DELAYED", "ITEM_LOCK_CHANGED", "BAG_UPDATE_COOLDOWN",
                         "PLAYER_MONEY", "BAG_NEW_ITEMS_UPDATED", "BAG_CONTAINER_UPDATE",
                         "PLAYER_REGEN_ENABLED", "UNIT_INVENTORY_CHANGED", "GET_ITEM_INFO_RECEIVED",
                         "QUEST_ACCEPTED", "QUEST_REMOVED", "QUEST_LOG_UPDATE" }) do
        pcall(ev.RegisterEvent, ev, e)
    end
    local dirty, relayout, acc = false, false, 0
    ev:SetScript("OnEvent", function(_, event)
        if event == "PLAYER_REGEN_ENABLED" and pending.hide then
            pending.hide = false
            if win then win:Hide() end
            return
        end
        if event == "BAG_CONTAINER_UPDATE" or event == "UNIT_INVENTORY_CHANGED" or event == "BAG_UPDATE" then
            relayout = true
        end
        if event == "PLAYER_REGEN_ENABLED" and pending.layout then relayout = true end
        if not win or not win:IsShown() then return end
        dirty = true
    end)
    ev:SetScript("OnUpdate", function(_, dt)
        if not dirty then return end
        acc = acc + dt
        if acc < 0.08 then return end
        acc, dirty = 0, false
        if relayout then relayout = false; layout() end
        B:Refresh()
    end)
end

-- Panel / slash: switch layout (applies on reload: secure tiles can't move
-- between windows once made).
function B:SetMode(mode)
    if self.db then self.db.mode = mode end
end

ns.commands.bags = function(rest)
    if rest == "combined" or rest == "separate" then
        B:SetMode(rest)
        return ns:Print("Bags: " .. rest .. " layout after /reload.")
    end
    if B.db then B:Toggle() end
end
