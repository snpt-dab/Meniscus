# Waiting for

What is built but not yet seen in game, and what each needs. Kept current as we work; newest state first in each line.

Last updated: 2026-12-02, version 0.1.810.

## Needs you, in game

| # | What | What to do | What to tell me |
|---|------|-----------|-----------------|
| 70 | Skills in the roster (0.1.809) | `/reload`, open the Roster tab; your own character has a "Skills" line now, each alt gets one after you have logged in to it once | Click "Skills": the groups and bars as on the Skills tab, professions not repeated. Anything missing that the Skills tab shows for that character (a group that was folded shut there)? Since 0.1.810 the alt's full sheet ("Open the full sheet") lists them too, under the professions: does the card read well with that many lines? |
| 69 | Damage meter looks wrong (asked 12-02; nothing of ours changed for it since 0.1.733, no error on record; the one thing the record says: the game's meter was found switched OFF at that login and the addon switched it on) | A screenshot of the meter as it looks wrong, and say whether it is still wrong after one more `/reload` | With the screenshot I can say which piece is not dressed. A styling error is now written to the record too |
| 68 | Cast bar gone while a spell was still being cast (0.1.808) | `/reload`, cast Wrath with the macro, press the key again during the cast | The bar stays up to the end of the cast. `/men cast` lists what was decided ("another attempt's ... kept" is the case that used to hide the bar). Still a cast with no bar? Tell me what the macro says, and `/reload` |
| 67 | Pet hits with a paw in the combat numbers (0.1.807) | On the hunter: `/reload` once, then fight at range with the pet on your enemy | Your shots in their usual colour; the pet's swings smaller, sand-coloured, with a paw. Any shot of yours with a paw, or pet swings still looking like yours? Then `/reload` and tell me: the record says what was decided for each hit |
| 66 | Mend Pet / Revive Pet button (0.1.805; 0.1.806: two crosses, a heart and Revive Pet while the pet is dead) | On the hunter: `/reload` with the pet out; later, let the pet die | A small pill with two green crosses left of the food pill; a click heals the pet, in a fight too. Pet dead: a red heart, a click revives; still there once the body is gone, until the pet is back. Not there at all? Then `/reload` once more and tell me, I read what the game said about the spells |
| 65 | Breath bar clear of the target's cast bar (0.1.805) | Underwater with a casting target | The breath bar rests just above the cast bar's place, and comes back down with no target |
| 64 | "An upgrade for" as cards (0.1.804 seen 12-01: "i like it") | When a piece with several stat changes turns up | YOUR CALL, open: the stat changes as a vertical list? Nothing changed for it yet |
| 63 | Character sheet in a fight (0.1.802) | `/reload`, open the sheet's Details, get into a fight with it open | Speed, Crit, Dodge, Block read as they do out of a fight (two decimals), labels whole. The same rows as out of a fight (Damage, Hit, Mana regen stay). Attack power and Mana regen dim during the fight, lit again after. Anything still long, missing or wrong? |
| 62 | Trade window redrawn (0.1.801) | `/reload`, open a trade with someone; put an item and some money in; have each side press Trade once, then change the offer | A header band with both portraits and names (none under the close button), a card per side, bordered rows, your money boxes inside your card. A side that accepts: its card edged green and "Accepted" under its name; plain again when the offer changes. Anything out of line, cut off or still in the old art? A screenshot tells me most |
| 61 | Tracking after a death with two kinds on (0.1.798) | `/reload`, have Find Treasure and Find Herbs on, die, come back; give it up to ten seconds | Both on again, and the chat line names only what truly came back. If herbs still stay off, `/reload` and I read `trackdiag`, which now holds every try and what the game answered |
| 60 | Unseen Quick Buff pills no longer take clicks in a fight (0.1.797) | `/reload` on the shaman; in a fight with Rockbiter on and Lightning Shield missing, move the mouse over the empty spot right of the pill and click it; then cast the shield and click where its pill was | No tooltip, no cast and no sparkles on an empty spot. A showing pill still casts on a click (all of it but perhaps its topmost pixel row). The spot is dead to the mouse while its pill is unseen: is that in your way anywhere? |
| 59 | Totem list as a row (0.1.791), on top of the Quick Buff pills (0.1.792) | `/reload` on the shaman, open a slot's list with a pill showing, pick one; open again and close with the x; once in a fight | The row above the slot, over the pills and not under them; picking and the x work. Or did you mean the totem BAR itself lies under the pills? A screenshot settles it |
| 58 | "Action blocked" in a dungeon (scan added 0.1.788) | `/reload`, play as usual with fights (a dungeon is best); after any fight, `/reload` once more. No need to wait for the popup | The record shows the game refusing to re-place its totem bar (207 times), to show second-row bar buttons under the mouse, and to set a gamepad bar button, all blamed on us, but no "forbidden" entry, which is what the Disable / Ignore popup is. At the first refusal the addon now lists which of the game's values carry our mark; I read `taintscan` and `errors`. Also: what stopped working until you reloaded? |
| 57 | Comparison card emblems in front of the words: SEEN in the bags 2026-11-30 (0.1.795). 0.1.796: two pixels higher; a school's spell damage ("Arcane Damage") gets the school's emblem SOLID, its resistance stays the same emblem in OUTLINE (preview: `dist/school-emblems-preview.png`) | `/reload`; point at gear in your bags (the belt with Arcane Damage), then in the auction house and hold still about three seconds | Emblems level with the words now? Arcane Damage: a solid pink star in front? Solid against outline: clear enough at that size? Auction house: steady? If it blinks, `/reload` once more and I read `cmptrace` |
| 56 | Group leader mark: our own crown in a bubble on the portrait's rim (0.1.799); yours at the bottom left and half the size (0.1.800) | `/reload`, be in a party; if you can, pass the lead to someone | You leading: a small bubble with a gold crown at your portrait's bottom left. A member leading: one at their portrait's upper inner corner, beside a tank's or healer's mark if they have one. Place and size right now? Moves when the lead is passed, gone when you leave? |
| 55 | Early warning in a fight: a trial of a game-drawn timer (0.1.784) | `/reload`, type `/men lowtest 0.9`, cast Lightning Shield, wait about a minute, out of a fight and in one; recast; `/reload` after | Below the middle of the screen: about a minute after the cast a plate "running low" wipes in from the left over a few seconds, and goes when the shield is recast or gone. I read `lowtest`. If it works, the in-fight pill gets the same early warning as out of a fight |
| 54 | Pill and party no longer collide (0.1.780) | `/reload` on the shaman, in a party, with a buff being offered | The pill sits between the character panel and the lowest party member, clear of both |
| 53 | In-fight pills for every self buff (0.1.783; glow and place confirmed 2026-11-29) | On a class with two long self buffs (priest, hunter), or the shaman with Rockbiter missing too | Each missing buff has its own pill: the first in the usual place, the next to its right, the weapon enchant last. Nothing shows for a buff that is on |
| 52 | Attribute tooltips complete (0.1.773) | `/reload`, mouse over each attribute on the character window | Agility: crit and dodge; Intellect: spell crit; Spirit: regen. Do the figures match the game's own sheet? |
| 51 | Buff tooltips: none empty, all above (0.1.768) | `/reload`, mouse over Find Herbs, the totem's buff, a timed buff, a debuff | Each has its words and sits above the icons. If one still hangs below, say which; I read `tiperr` |
| 50 | Weapon enchant offered in a fight (0.1.766) | Start a fight without Rockbiter (click it off first), or let it run out in one | The pill is there during the fight offering Rockbiter; click casts it; the pill goes; nothing odd about the pill after the fight |
| 49 | Totem bar on the console (0.1.766: its buttons now sit on a frame of ours, so the game can not move them in a fight) | `/reload` on the shaman, then a fight | Stays put when a fight starts and ends; still in the right place, round; click drops the totem; the arrow opens the list (in a fight too). A screenshot with the list open, for restyling the list |
| 46 | Weapon enchant on the Quick Buff pill | Offered now (your word, and the record: a stone on the weapon had counted as the enchant). Left to see: play on | Does it come back at a sensible moment when Rockbiter is nearly out? |
| 45 | Pet training points reminder (0.1.757) | `/reload`, cast Beast Training once with the pet out, close it | A green hunter mark beside the mail and talent marks while a skill is affordable; tooltip lists them; gone once nothing affordable is left. Does it come and go rightly? |
| 44 | Beast Training: the game's own window lifted over the spell book (0.1.745) and recoloured to our look (0.1.746, a first pass made without seeing it) | `/reload`, cast Beast Training from the spell book; pick rows, scroll, teach something | The look is seen (2026-11-28, your screenshot: good). The empty list is mended and the title centred (your word). 0.1.751: names given no fixed width (the record showed the widths asked for were right, yet rows drew cut), and the picked row marked. `/reload`, cast Beast Training: names whole before any click? Picked row plain to see? Teaching works? Does teaching still work? |
| 43 | Stat pictures on the recipe card, two pixels lower (0.1.745) | `/reload`, open a profession, pick a piece of gear | Level with the words now? |
| 30 | Damage meter errors in a dungeon (979 in one run). Two sweeps (0.1.742, 0.1.743) found nothing of ours on the meter; the error record was wiped by later logins, so since 0.1.744 the last six sessions' errors are kept | Run a dungeon as usual; any `/reload` or logout afterwards will do, in any order | Nothing to look at: I read `errorsPast` |
| 33 | Roster figure of the other sex: the game takes a race, not a sex | On a sheet of an alt of the other sex, click the small pill over the figure to step through the other ways | Does any way show the right sex IN its gear? Name it and it becomes the first choice for such alts. If none: wrong-sex figure, or the class emblem? |
| 31 | Fishing card drags Fishing (0.1.731) | `/reload`, K, drag the Fishing card to a bar; click the card | The bar gets Fishing (casts a line), not Bait and Tackle |
| 13 | The target’s buffs and debuffs drawn by the game in our look (0.1.705) | `/reload`. Target something with buffs or debuffs, out of a fight and in one (your own debuffs on an enemy will do). Hover an icon. Then `/reload` | Are the icons round with our ring (red for a plain debuff, the kind’s colour with a small emblem for magic, curse, disease, poison), debuffs first then buffs? Do they sit where the target’s icons sat? Do new ones appear and old ones go DURING a fight? Is there a dark sweep for the time left, and a stack number? Does the tooltip show? Can you still click the target frame through them? If anything is off: `/men buffs old`, `/reload` |
| 12 | Pet mood and pet food asked of the game (0.1.703-704; needs a hunter with a pet out) | `/reload`. Look at the pet’s name pill and the feed button; feed the pet from Content to Happy; hover the feed button; open the character window’s pet page. Then `/reload` | Is the mood word right, and does it change at once when the pet becomes happy (it used to stick until a reload)? Does the feed button count the right foods, and does its tooltip say "Eats: ..."? Does the pet page show the mood? If anything is off: `/men petmood old` goes back to the old way at once |
| 10 | The figure on another character’s sheet, made from your own figure given its race (0.1.707) | `/reload`, Roster, a character of ANOTHER race, open its sheet. Then one of your own race but the other sex. Then `/reload` | Is there a figure of the right race in that character’s gear (it will have your character’s build and face: the game takes a race, not a sex)? If there is only the class emblem, the game refused, and that is where it stays for now. `/men figure off` shows the emblem always |
| 15 | Cast bar: "can’t be interrupted" asked of the game (0.1.709) | `/reload`. Target enemies that cast: ordinary ones, and one whose cast can’t be interrupted if you meet one. `/men cast kick` says in chat what the game answered | Is an enemy’s cast amber the moment it starts (no flicker of another colour first), and grey for one that can’t be interrupted? A friendly target’s cast stays the accent colour. If colours go wrong: `/men cast kick old` |
| 20 | A whisper in its own tab (0.1.714) | `/reload`, then have a whisper open as its own tab (as in your picture) | No black block hanging over the left edge; the tab plain with the underline when selected; the typing field like the others, inside the wing. Also a whisper tab opened DURING a fight: is its typing field in place once the fight ends? |
| 21 | The game’s refusals in a fight (0.1.716) | `/reload`, play with fights as usual (target things, mouse over the bars in a fight). Then `/reload` | Nothing to look for on screen unless a bar, a spell flyout or the micro menu sits wrong; the saved errors tell the rest |
| 22 | Patch notes window (0.1.717) | QUIT the game and start it again (a new file: `/reload` is not enough). It should open by itself a few seconds after login, once. `/men notes` opens it again | Does it list the changes since 0.1.703, scroll with the wheel, and stay away after "Got it"? Looks: header band, text, footer |
| 24 | Your heals on others as numbers (0.1.718) | In a group, heal a party member you are NOT targeting (a mouseover or party-frame click heal) during a fight; also heal yourself | A green number near where your hits show for the heal on the other player; a heal on yourself shown once, not twice. If a heal on yourself doubles, say so |
| 25 | Recipe card shows the item's description (0.1.719) | Open a profession, pick recipes: a potion, a piece of gear, an enchant | The item's tooltip text (Use line, stats) under the name, above REAGENTS; nothing doubled; tiles not pushed off the card for long gear tooltips |
| 8 | Vendor value on loot rows (0.1.664) | Loot a corpse | Whether each sellable item shows its value at the right of its row |
| 3 | Dungeon creatures and bosses from the game’s meter (0.1.706, 0.1.715) | A dungeon in a group: trash and a boss. Then `/reload` | In the bestiary: a health and rank Boss for the boss; the dungeon’s creatures listed once each, with kills AND loot on the same entry (not one entry for the name and another for the loot) |
| 4 | Level-up card reasons (10: talents, hunters also the pet quest; 13: Dungeon Finder, 0.1.718) | Nothing to test | For each level where something new opens up in this game (a talent point, a new skill rank, mounts, a dungeon): which level and what. The card shown at level-up has a line for it; only level 10 is filled in |

## Read from the saved record after your next reload (nothing for you to do)

- `apicheck` (0.1.702): which of the calls the review below wants to build on really exist on this client (the game’s docs are shared between its flavours). Written four seconds after login; one `/reload` after that and it can be read.
- `pollcheck`: how often the game’s own signals spoke for menus and group range, and what our watcher still found first (17).
- `ringdiag`: each seal cast, by name and number, and whether it got a ring (2).
- `anchorflag`: how often the Edit Mode flag was raised by the game and by us (21); `errors` should no longer hold `StanceBar:SetPointBase()` or `MultiBarBottomLeftButton...:SetShown()`.
- `castkick`: how each cast’s "can it be interrupted" was answered (15).
- `dotpin`: what the game’s engine said of the marker during the trial, four times a second (14).
- `dolldiag`: whether the game made your figure of another race, and what each piece of gear answered (10).
- `metercheck`: what the game’s meter said of each enemy after each fight, what health was taken from it, and what the old way would have said (3).
- `liverows`: how many of the target’s icons the game let us dress, and the first thing it refused, if anything (13).
- `petcheck`: what the game’s pet calls said (mood 1-3, hidden, missing), and how its word on each food sits with what feeding had taught us (12).
- `alttrail`: how far the crafted-upgrades snapshot gets, and any failure's message (3).
- `curecontainer` (fresh each session): for you and each party member, how many faces the game let be made and dressed, any refusal’s words, whether auras were secret in the fight, and each kind of curable debuff that was read on you out of a fight (so that “nothing appeared” can be held against what was there) (11).
- `dolldiag`: for each way of standing a figure up, whether a model came and what the game answered to each piece of gear (10).
- `figdiag`: the body number this character measured, to check the table of race bodies against (10).
- `altdiag`: whether each character's weapon skills can be read by skill number (3).
- `grouphp`: the group-damage sums behind a boss's health (5).
- `instdiag`, `bestiaryTip`: what the game says about creatures inside a dungeon.

## Review against the game’s own source (2026-11-25): rework candidates, not started

Read in the source for this build; each still wants `apicheck` or one look in game before it is built on. In the order I would do them:

**Way back at every stage.** Each rework keeps the old code beside the new until you have seen the new work, with a chat command that switches back at once, and a git tag before and after each stage (`git tag -l "stage/*"`). Tags so far: `stage/before-pet-rework` (0.1.702), `stage/pet-1-mood` (0.1.703), `stage/pet-2-food` (0.1.704), `stage/before-aura-rows` (0.1.704), `stage/aura-1-target` (0.1.705), `stage/before-bestiary-meter` (0.1.705), `stage/bestiary-1-enemy-view` (0.1.706). The old code is deleted only in a last stage of its own, after your word.

1. IN PROGRESS (stages 1 and 2 built, see item 12; stage 3, removing the curves, ticker, learned diets and probes, waits for your word). Pet mood and pet food from `C_PetInfo.GetPetHappiness` / `GetPetFoodTypes` / `CanPetEatItem` (Bars.lua mood curves and ticker, Extras.lua learned diets; the Character sheet’s pet row calls a global that is not there).
2. IN PROGRESS (stage 1, the target, built: item 13; then focus and party, then the seal timer, each its own stage). Party, focus and target aura rows on aura containers (`AddAuraGroup`), so they stay live in a fight; a true seal timer from an aura slot on yourself (`includeSpellIDs` is allowed for your own buffs).
3. IN PROGRESS (stage 1, 0.1.706: health by the enemy view. Stage 2, 0.1.715: a creature in the book by name alone or number alone is made one from the meter’s line, which gives both; tags `stage/before-bestiary-2`, `stage/bestiary-2-true-number`. Built without a dungeon’s `metercheck` to go on: outdoors the meter names every creature with its number (60 healths in an evening, all agreeing with the old way where it had an answer); whether it does inside a dungeon is what item 3 will show. Still open: “what hit you” by view number named nothing in 69 fights. Stage 3, after your word: delete the old reading.)
4. IN PROGRESS (built 0.1.707: item 10; tags `stage/before-figure-by-race`, `stage/figure-1-by-race`). The alt’s figure: `actor:SetModelByUnit("player", ..., customRaceID)` then `TryOn` per saved item: right race and gear, but your own sex.
5. IN PROGRESS (built 0.1.709: item 15; tags `stage/before-cast-kick`, `stage/cast-kick-1`). Cast bar "can’t be interrupted" from `UnitCastingInfo`’s own return with `SetVertexColorFromBoolean`, not the hidden target frame’s shield.
6. STAGE 1 STANDS, stage 2 NOT built (2026-11-25), and the advice is to close this here. `pollcheck` was empty after an evening’s play (no menu opened, no group), so there is nothing to judge by; and by the code there is little to take away: the menu watcher only runs while a menu is open, and the look five times a second for group range also does the target and the portraits, so neither can go. The whole addon measures 0.09 to 0.27 ms a frame. Action range, list rows and window docking would be new machinery for no gain that can be measured. Tags `stage/before-poll-events`, `stage/poll-1-signals`.
7. DONE (0.1.712; tags `stage/before-click-edge`, `stage/click-edge-pinned`): the source shows the attribute only matters on action buttons registered for one edge, which is the Quick Cure pill and chips; pinned there. Unit frames never read it. Nothing to delete later. Click edge pinned with the `useOnKeyDown` attribute; CLAUDE.md’s note on click edges corrected.
8. DONE (0.1.713; tags `stage/before-probes-removed`, `stage/probes-removed`): about 1,150 lines gone from Probe.lua. Kept: `/men probe`, clicks, keyprobe, under, artprobe, winprobe, combatprobe, bug, deepprobe, the recorder, the level-by-level attributes, the buff values, the call check. Probe.lua: about a thousand lines of probes whose questions the source answers can go.

Checked and already the right way (do not re-audit): combat log tickets, colours and the logout filter; crit from UNIT_COMBAT’s flag; health and power through percent curves; cast bar timing; the action bars riding the game’s own buttons; bags, merchant, mail, taxi, loot values, tooltips, map buttons; the floating XP line (engine text, no switch); Quick Cure’s slots.

## Offered, not built

- A "mail to this alt" hint at the mailbox for crafted pieces flagged for an alt.
- Level and rank of dungeon creatures from nameplates seen to die.

## The quest dot (hidden since 0.1.604): what the game’s source shows

Read 2026-11-25 (`Blizzard_QuestNavigation/SuperTrackedFrame.lua`). Nothing in it mends the dot as built, but there are two leads, neither tried in game:

1. The marker’s place is the game engine’s, not its interface code’s: the code only copies where the engine’s own unseen frame is. So the leaping about was the engine having no true place for a QUEST here (it also rates every quest “invalid”). The engine can be given an exact place instead: a map pin (`C_Map.SetUserWaypoint` at the quest’s spot on the map, which we already work out, then `C_SuperTrack.SetSuperTrackedUserWaypoint(true)`). `C_Map.CanSetUserWaypointOnMap` answered yes on this client. Whether the engine then rates the target valid and holds the marker steady is the open question: one short trial would say. Cost: it uses the one map pin a player has.
2. The marker’s fading to nothing for an “invalid” target is a table in that file with a setter (`SuperTrackedFrame:SetTargetAlphaForState(state, alpha)`): the sanctioned way to keep it seen, in place of our holding its opacity every frame (which shimmered). It does nothing for where the marker is put.

Built 0.1.707 as a trial: `/men dotpin` (item 14); `/men dotpin force` adds lead 2.

**The trial’s result (2026-11-25, your report and `dotpin`): lead 1 does not mend it.** With the marker following a map pin the engine still rates the place “invalid” every time (state 0 in all forty readings), so the dot shows only when forced. Its place across the screen is right and follows your turning; its height is not (the marker sat near the top of the screen for a place 164 yards off): a pin has no height, and nor, evidently, does a quest’s spot any more. That is the same half-answer the dot had before it was hidden (right bearing, wrong height, which 0.1.5xx papered over by lifting it to the horizon). What worked before the game’s patch was the engine placing the marker itself; nothing in the game’s interface code brings that back. The dot stays hidden; the trial command stays for when the game changes.

## The game’s refusals in a fight, blamed on this addon (looked into 2026-11-25, 0.1.716)

The game refused to move its stance bar (663 times in one evening) and to show buttons of the lower left bar under the mouse (3 times). Cause, by the game’s own code: whenever one of our modules puts one of the game’s frames back in its place (chat, minimap, bag bar, buffs), the game’s anchoring wrapper raises a flag that then carried our mark into its action-bar layout. 0.1.716 takes the flag down again after our own moves. Reasoned, not yet seen to cure it: after a session with fights, the saved errors should have neither refusal, and `anchorflag` says how often the flag was taken down. `/men anchorflag old` then `/reload` if any bar, flyout or the micro menu behaves oddly.

## Settled recently

- Settled 2026-11-28 (your word): click bindings follow a trained rank; crafted upgrades between characters (Crafts tab, recipe-row arrow, "For alts" pill) good; the two "Call of Earth" rows at the trainer were not a fault of ours (the list is the game's own, row for row).

- Settled by your word, 2026-11-28: empty slot tooltip with its craftable pieces; bag gear marked for your other characters; stat pictures in item tooltips; reminder ring height; click casting shows the rank bound; map discs layout; a debuff on you under the buffs; feed button keeps buff food; quest rewards no longer "Retrieving item information"; Quick Cure; menus and group range. The craft mark went back to the slot's corner (0.1.744).
- Crafted weapons for the others (`altwhy`, 2026-11-28): the judging works. A Copper Mace is offered to the level 3 druid (slot 16, a gain of 2.5 damage per second over the staff). No dagger recipe is on file for any of your characters, so no dagger was judged.
- A creature's attacks on you from the meter (`metercheck`, 2026-11-28): 248 readings credited, 113 fights where the view named nothing.
- Hearthstone (`hearthdiag`): kept in the bags as item 6948 on this client.

- Escape closes the bags alone, no game menu (0.1.712): confirmed 2026-11-25.
- A ring for whichever seal you last cast (0.1.710): confirmed 2026-11-25.

- Quick Cure drawn by the game: “good to go, working as expected” (your word, 2026-11-25). The display before 0.1.693 was removed in 0.1.711 (tags `stage/before-cure-old-removed`, `stage/cure-old-removed`).
- Quick Buff pill no longer over the world map (0.1.709): good.
- Health from the game’s meter (0.1.706): works on ordinary creatures (your word; `metercheck` shows ten taken, each agreeing with the old way where that had an answer, and two fights the old way could not read). A dungeon boss is still to see.

- Crafted upgrades keep to one side (0.1.708): your word, 2026-11-25, that opposite sides can’t send each other gear. A character not played since 0.1.707 is placed by its race, as the game says.

- Righteous Fury through Quick Buff: "working as intended" (your word, 2026-11-25).
- Pets, seen in your screenshot (2026-11-25): the feed button’s tooltip says "Eats: Meat, Fish" in the game’s words, so the game’s pet calls are alive on this client; the mood word read Happy. Still to see: the word changing at once on feeding.

- CONFIRMED by your eyes (2026-11-25, on 0.1.692): the game’s aura button appeared during a fight the moment the debuff landed. The road works. (What you saw was the first try’s bare square; the rebuilt pill of 0.1.693 onward needs a `/reload` to be seen.)
- "Interface action failed because of an AddOn" at about 09:11 on 2026-11-25: its details are written at the next reload; read `errors` then.
- The aura container works on this client (record of 0.1.692): made, given a unit, a slot added for "what you can dispel", its button dressed: every step accepted. The survey it wrote, and then the game’s own source for this build (public: Gethe/wow-ui-source, branch `forever`), gave the rest: slots can be narrowed to a kind of debuff, a button is dressed once as it is made and may not be touched in a fight, and nothing can ask it whether it is shown.
- CORRECTION (2026-11-25, on re-reading the evidence): "no road is left" was wrong. Every road tried was a way of READING a debuff in a fight, and all of those are closed on purpose (the game’s notes for its 12.1 line, which Forever 1.60 carries). The same change added a way to have auras SHOWN without reading them: an `AuraContainer` given a unit and a filter, drawn by the game itself; the filter `HARMFUL|RAID` is "debuffs you can dispel". Under test from 0.1.692 (item 11). Not yet known to work here.
- Client fact (record of 0.1.690): asking the game whether a hidden aura passes the dispel filter (`IsAuraFilteredOutByInstanceID`) is refused in a fight with the same words as every other aura call.
- Client fact (record of 0.1.689): in a fight the game’s own debuff button holds its list place in the clear and everything else hidden (kind, picture, aura number); the border is not coloured but given a hidden atlas. A debuff’s kind cannot be read in a fight by any road.
- Disease smoke as a small faint waft: "looks good now" (it was drawn solid by a fault of mine: alpha set to 1 after the colour).
- Client fact (record of 0.1.682): in a fight every addon look at an aura gained in it is refused ("Auras cannot be accessed when secret while tainted"): by index, by slot, any filter.
- Quick Cure in a fight: the pill stays and the cure click works (your word, 2026-11-25).
- Critical hit numbers: 2.3 times was too much; back to 1.55.
- The rule for buffs (yours, 2026-11-25): under five minutes a ring, five minutes or more the Quick Buff pill. Righteous Fury moved to Quick Buff (offered once you have cast it; click the buff off to stop). Battle Shout is a ring only.
- Roster and the full sheet open and show (tiles, card). The emblem was shown because that character had no race or sex on file yet (not logged in since 0.1.672).
- Upgrade arrows for armour-only gains (0.1.668): confirmed.
- A character listed twice in item tooltips (0.1.666): fixed, confirmed.
- Map buttons in full screen: fine now.
- Why a character showed twice in a tooltip: the realm name comes back empty on some logins, so per-character records were kept under two keys. One remembered realm name now; doubled records folded at load (`keymerge` in the record says how many).
- Combat numbers 36 above the target frame: good. Professions window icons: good for now, may be refined later. Buff ring glides to mid-screen in a fight: seen.
- Seal ring runs through Judgement: confirmed ("looks good").
- In Forever, Judgement does NOT take the seal off (your word): the ring no longer ends on Judgement.
- Seals: asking for the buff by name is blind in a fight ("not there" right after the cast, 3 of 3). Out of a fight it answers, and a seal lasts 30 s.
- Why nothing was on file for crafted upgrades: `GetRealmName()` answers "" on this client. Fixed in 0.1.654 (realm asked three ways, else one book).
- Bestiary loot rows: the name does arrive (300-400 ms); the "Item 1234" placeholder is now a dim "...".
- The game's two map buttons do show in full screen: the "Exit full screen" pill is removed.
- Killing-blow numbers from log lines: confirmed by eye on 2026-11-24 (numbers show on the killing swing). Still not known: the crit look for those, and `/men logtext` can go with the old probes.
- A string holding a log line cannot be measured at all: 12 of 12 had no width in the ordinary typeface either. So the record can never say whether the numbers draw; the switch-off on width is harmless now and the question is items 1 and 2.
- The spellbook error ("cannot anchor protected frames") is not in the current session's record: old.
- Typeface check passes in game since 0.1.649 (the make with a speck of ink in the wide bracket).
- Red wash on bag items you can't use: confirmed.
- Dungeon headings and Boss rank in the bestiary: confirmed.
- Mail To box fills in both names: confirmed by the player 2026-11-26 (0.1.726). The fault was asking for "First-Realm " instead of "First ".
- Bags red wash on usable items: confirmed gone 2026-11-26 (0.1.721); it was items still loading.
- No mood word on a demon: confirmed by the player 2026-11-26 (0.1.728).
- Grimoire tooltip says what the taught spell does (found by name): confirmed by the player 2026-11-26 (0.1.723).
