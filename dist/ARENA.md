# The Arena: working notes

The Arena thread's own notes and open questions (since 2026-12-12, version 0.1.927). The
main thread keeps `CLAUDE.md` and `WAITING.md`; what stood at the handover is in
`CLAUDE.md` ("The Arena: a deck of cards found in the world ...", "Features on the
shelf ...") and is not repeated here. Newest decisions first.

## Where it stands

- Shelved for everyone since 0.1.918 (`ns.FEATURES = { arena = false }` in Core.lua).
- Since 0.1.927 one machine can have it on for itself: see "This machine's own switch".
- NOTHING of 0.1.913 to 0.1.917 has been seen in game (deck, finds, the window's layout,
  the scaled cards, the window on a low screen, the sounds). The first look is a first
  look: measure a screenshot before calling a layout seen.
- A rework of the game's rules is being whiteboarded (below). Nothing of it is built.

## This machine's own switch (0.1.927; Core.lua `ns.Shelve`, `ns.OpenShelf`, `ns.FeatureCommand`, `ns.featureOwn`)

Asked for at the handover; the player: "per-machine switch is fine".

- The saved file may say `MinimalUIDB.features = { arena = true }` (account-wide, on that
  machine only). `/men feature arena on | off` writes it and says to `/reload`;
  `/men feature` lists every shelved feature and whose word it is on by. The command is in
  no help line and no guide card on purpose (a tester is not told of a thing put away).
- The saved file is read AFTER every file of the addon has run. So what Guide.lua,
  Notes.lua and Panel.lua did about a shelved feature as they loaded (take the card, the
  notes, the settings row away) is now handed to `ns.Shelve(fn)` and done by
  `ns.OpenShelf(db)`: Core.lua calls it once at ADDON_LOADED, right after the saved file
  is there, with the switch already made. Handed over later than that, a function runs at
  once. A stand-in without `ns.Shelve` (a test) still does it at load.
- Only a name already in `ns.FEATURES` counts, and only `true`. A feature on for
  everyone is nobody's own (`ns.featureOwn` stays empty).
- The tracked flag stays `false`; both ship scripts still commit it so. Nothing in the
  folder has to differ from what testers get any more.
- While the Arena is on by this switch, the notes of the Arena's own versions
  (`ns.NOTES_OF.arena`) are shown again on that machine.
- Tests: `dist/tests/arena_deck.py` section 15 (228 checks in all: the block run out of
  Core.lua itself, then Guide.lua and Notes.lua whole with it, then Arena.lua, then the
  command); `dist/tests/guide_page.py` "this machine" (122 checks: Panel.lua whole).
  46 bugs put back one at a time, each caught (5 by a crash of the test).
- UNSEEN IN GAME. Not known: nothing here is new to the game (a saved table, a slash
  command), but the order "our ADDON_LOADED handler runs before anything builds the
  settings, the guide or the notes window" is read from the code, not seen.
- For the main thread (CLAUDE.md is not this thread's to edit): the bullet "Features on
  the shelf" says the flag has "no command and no setting"; since 0.1.927 there is the
  unlisted command and the saved switch, and a new shelved feature's load-time code goes
  through `ns.Shelve`.

## The rework: what the player has decided (2026-12-12)

In the player's words:

- Rarity: "i would like to really mix that up. getting a higher rarity should be a big
  deal, and there should be extreme rares. maybe 5 tiers to start."
- Earned cards: "how to leverage achievements to 'earn' cards. discover the whole zone?
  earn a card that represents something happening in that zone's story or quests or
  discoveries (elwynn forest, Hogger, example)."
- No permanent death: "i'm also reverting the idea of permanent death of cards. maybe it
  hits zero hp in battle, but then comes back to 1hp, or maybe there can be exhaustion or
  something that zeroes out on defeat."
- Strength and weakness: "some sort of minigame-type thing like a rock-paper-scissors
  type weakness vs strength, but let's whiteboard all that."

So: permanent death is OUT (the cards already marked `dead` in a saved deck come back
when this is built). Everything below is a proposal until the player picks.

## Whiteboard (proposals, Claude's; none built)

### The loop

Collect (kills roll a tier; feats give named cards) -> build (three seats, a suit that
answers the boss, rules) -> fight (worked out by the rules, forecast first) -> recover
(stamina) -> grow (xp, duplicates folded in). Each piece below is there to make another
one matter: stamina makes a wide deck matter, suits make WHICH cards matter, tiers make
a find matter.

### 1. Rarity: five tiers

- A tier belongs to the COPY found, not to the creature: any creature can turn up in any
  tier. Tier names and colours as the game's own item qualities (a player reads them at
  a glance): Common, Uncommon, Rare, Epic, Legendary.
- What a tier gives (numbers to tune): health and attack x1 / 1.15 / 1.35 / 1.6 / 2;
  the highest card level 10 / 12 / 15 / 18 / 20; rule slots 2 / 3 / 3 / 4 / 4; from Rare
  up a trait of its own; the frame's look (Epic a foil sheen, Legendary a moving one).
- Finds become MORE common and tiers do the rationing. A find about 1 kill in 25 (1 in 60
  now); of a find: 60 / 27 / 10 / 2.7 / 0.3 in 100. So an Epic is about one kill in 900
  and a Legendary one in 8,000: weeks of play, and seen by nearly nobody early on.
- Where it comes from sets the least it can be: a rare creature's card is Uncommon or
  better, an elite's or a dungeon boss's Rare or better, a world boss's Epic or better.
- Duplicates (open): three of one creature and tier fold into one of the next tier (a
  slow sure road beside luck), or a duplicate is simply xp for the one you have.
- "Extreme rares" beyond the five (open): a sixth, unlisted tier that only feats or a
  one-in-a-hundred-thousand find give; not in the first build.

### 2. Earned cards (feats)

- READ in the game's source for this build, not tried in game: the game's achievement
  window is not loaded for this flavour (`Blizzard_AchievementUI.toc`: mainline, tbc,
  wrath, cata, mists), so whether the player has the game's own achievements here is NOT
  KNOWN (asked). What is documented: `C_MapExplorationInfo.GetExploredMapTextures(map)`
  and `MAP_EXPLORATION_UPDATED` (what of a zone is discovered),
  `C_QuestLog.GetZoneStoryInfo`, `C_QuestLog.GetAllCompletedQuestIDs`.
- So feats are OUR OWN, measured from what the addon already knows:
  - Explorer: every part of a zone discovered -> the zone's signature card.
  - Naturalist: every kind of creature the book knows in a zone, killed.
  - Hunter of rares: a zone's rare creatures killed -> one of them, Rare or better.
  - Delver: every boss of a dungeon killed -> the last boss's card, Epic.
  - Arena feats: rungs of the ladder reached, a win with three Commons, and so on.
- The signature card ("Elwynn Forest: Hogger"): never dropped, only earned; a tier of
  its own choosing (Epic); says on the card how it was earned.
- Who the signature is (open): picked by rule from the player's own book (the strongest
  named, ranked creature met in that zone: no list to write, and true of THIS game), or a
  hand-written list zone by zone (exact, but "Forever is not classic": a list written
  from memory of another game may be wrong here). Proposed: the rule, with a short list
  of the player's own picks laid over it.

### 3. No death: stamina

- A card has stamina, three pips. A fight costs one. A card brought to nothing in a
  fight is out for the rest of that fight and its stamina is emptied. A card with no
  pips can't be seated.
- Pips come back (open): with time (one every twenty minutes or so), faster while the
  character rests at an inn or in a city; or by play (one for every so many kills).
- The other reading of the player's words, kept as an option: no meter at all; a fallen
  card stands up again at 1 health and the fight goes on, each card once a fight.
- Stakes without death: a loss gives nothing and empties the fallen. Optional later: a
  few "skull" bosses where the old rule holds by the player's own choice, for more.

### 4. Strength and weakness

- A: three suits, a triangle. Might beats Guile, Guile beats Sorcery, Sorcery beats
  Might (names open). A card's suit is worked out from what the book knows of it (casts:
  Sorcery; poisons, stuns, a beast: Guile; else Might); a blow at the suit it beats is a
  quarter harder, at the suit that beats it a quarter softer. The boss has a suit too, so
  the party is picked to answer it; the forecast already counts it. On the card: an
  emblem in a corner; on the table: an arrow up or down beside each card.
- B: five suits, each beating two (more to learn, more to build around).
- C, the minigame proper: now and then in a fight the boss winds up and the player
  makes a call, one of three answers against the boss's hidden one. The fight is then
  not hands-off any more; the rules stay for everything between the calls.
- Proposed: A first (it makes deck-building a puzzle at once and costs little), C only
  after A has been played.

### Order of building (proposed)

1. A first look in game at what exists (switch on), so the layout's faults are known
   before more is put on the cards.
2. Stamina in place of death (small, and it changes how everything else is judged).
3. Tiers and the new find rates.
4. Suits (A).
5. Feats and signature cards (the largest; needs the exploration calls tried in game).

## Open questions for the player

1. Is a tier the copy's (any creature in any tier), with the source setting the least?
2. Duplicates: three fold into the next tier, or xp?
3. Recovery: stamina pips (by time and inn rest, or by kills), or "back at 1 health"?
4. Suits: the triangle first? And is a call made by the player in a fight wanted at all?
5. A zone's signature: by rule from the book, a list of the player's picks, or both?
6. Does this game have its own achievements for the player (its window is not loaded)?

Still open from before the shelf: what a beaten boss should give; which whens and
abilities are missing.
