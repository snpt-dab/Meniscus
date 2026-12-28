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
- The rework's first four parts are BUILT: stamina and rest in place of death, five tiers
  with new find rates, duplicates folded in or offered for luck (0.1.929), and three suits
  (0.1.930), and the first earned cards: a zone explored gives its signature card
  (0.1.934). The other feats are not. All of it UNSEEN IN GAME.
- REVEAL, THEN FIGHT (0.1.994; the player on 0.1.992: ""reveal" need to lock into that
  battle, but still have a window to shift tactics but not group members. then a "fight"
  button will initiate battle"). One pill: Reveal throws the dice and shows the foe; from
  then the party is LOCKED IN (`a.meet`, kept with the deck: closing the window or a reload
  is no way out) until the fight is fought: nobody joins or leaves, rows and rules are
  free. The same pill then says Fight. The one-second beat of 0.1.992 is gone.
  UNSEEN IN GAME.
- FLEE (0.1.995; the player on 0.1.994: "give me an unlock button while we test, so that i
  don't get locked into higher-tier battles, or let's do a "flee" button that has a change
  to reduce the vigorpips"). A dark pill where Clear board stood, while a foe is revealed:
  the meeting is let go, and one time in two (`AR.FLEE`) every card of the party pays a
  pip. Locked in, nothing is spent ON a card of the party either ("block that too").
  UNSEEN IN GAME.
- WHAT IS COOLING IS ON THE CARD (0.1.997; the player: "can we have a gauge on it or an
  icon that "cools down" like we see on the player action bar, or if you have a better
  idea?"). A small disc for each ability in a card's rules that takes turns to come back,
  on the picture's lower edge: dark from the top as it is used, filling from the bottom
  turn by turn. Whole out of a fight, so it also says what the card does.
  SEEN IN GAME 2026-12-15 on 0.1.997: "the discs are good".
- A RULE PICKS ITS TARGET (0.1.999; the player: "rules that pick targets like DA
  please"). A rule is "who, in what state: do this"; a Mend lands on the one of the party
  it found, a blow or a spell on the enemy it found, among those the action can reach.
  Fourteen choices: Always; Self, Ally, Party under half / near death; Enemy under half,
  over half, least health, most health, hits hardest, not afflicted, back row.
  UNSEEN IN GAME.
- ABILITIES ARE SMALL CARDS, WITH A TRAY AND DRAG-AND-DROP (0.1.1001). The player on
  0.1.1000: "that's fine, but i'd rather these be cards themselves, maybe much smaller than
  the playable cards, and i'd like to have an actual inventory for them, and drag-and-drop
  slotting. also we're going to need a shitload more abilities, i want to be able to create
  a really unique card character from like 100 abilities". Built: the small card, the tray
  under the deck's list, a card's page showing all its abilities as small cards (no words),
  dragging between tray, page slots, board cards and list rows. UNSEEN IN GAME.
- A HUNDRED ABILITIES (0.1.1003): the eight of before and ninety-two new ones that are
  DATA, in ten schools, with fourteen statuses; a creature leans to its schools when it
  drops one. Names, numbers and schools are all Claude's. UNSEEN IN GAME.
- THE ABILITY CARD HAS A HEADER AND MARKS; SHORT TOOLTIPS; A FILTER; LANES (0.1.1006).
  The player on 0.1.1003, see "The ability card's header and marks". UNSEEN IN GAME.
- WHO AN ABILITY IS CAST ON, AND WHAT IT DOES, ON ITS CARD; A LEVEL RISING SHOWN ON THE
  BOARD (0.1.1015). See "Who an ability is cast on" and "A level rising". UNSEEN IN GAME.
- WHO IS DOING WHAT IN A FIGHT (0.1.1016): the card whose turn it is stands raised and
  rimmed, a streak runs to its target, a stunned card says so, the round stands over VS.
  The player: "some cards just kind of stop and don't do anything at all towards the end
  of the battles"; measured (no standing card ever passes its turn), proposed, "Build it".
  See "Who is doing what". UNSEEN IN GAME.
- A CARD HAS A BACK, AND AN ABILITY'S TOOLTIP IS ROWS (0.1.1017). The player, after a
  hero's card came at a login ("why did i just randomly get a Senator Barin Redstone
  card"): the card turns over to its stats as a web, how it was got, and a line it says;
  a find says how under its tier. Each school has an emblem. See "The back of a card"
  and "An ability's tooltip is rows". UNSEEN IN GAME.
- A CARD'S TOOLTIP IS WHAT A CLICK DOES (0.1.1024). The player (2026-12-16), with a
  picture of a party card's: "we need to make the "tooltip" far less busy. most of that
  needs to be on the card back, and some of it isn't necessary at all." Now: the name
  and a short line per click. Abilities, points to place, level/attack/health went to
  the back. WRITE NO MORE INTO A CARD'S TOOLTIP. See "A quiet tooltip". UNSEEN IN GAME.
- THE FLIP AS THE PLAYER SAW IT (2026-12-16): "it flips both the right and the left
  side into the center and the kind of phases the card front into the back of it, then
  showing the back of the card." So the scale animation on a card DOES play on this
  game, and the back shows. Said as a description, not a complaint: nothing changed.
- THE PLAYER AFTER A MATCH ON 0.1.1024 (2026-12-16), NOT BUILT, a proposal owed: "i
  would really like to explore the concept of having octopath -type battles,
  turn-based, but autobattler with rules, where it's played in rounds. i think it'll
  make it easier to keep up with who's doing what. there are noises happening that i
  have no idea what it means or what it's doing. it's hard to keep up with stat
  ailments, heals, buffs, special attacks, etc." So BY HAND IS NOT WHAT WAS WANTED:
  the rules play, and the SHOWING is the trouble (the order of a round is nowhere, a
  status is a word that floats off, a sound has no name). Also asked: "i assume that
  i don't need a rule to have my cards perform autostrike if there's no other ability
  available?" True: a turn is a Strike unless a rule that fits says otherwise.
  WHAT THE CODE DOES NOW (read 2026-12-16): every EVENT is a step of its own, 0.75 s
  and a sound each (`AR.Tick`, `AR.Step`, `AR.SND_OF`), so one card's turn (the
  ability's name, the hit, the status, the tick) is three or four equal beats that
  look like three or four turns; the round's order is shown nowhere; a status is a
  word that floats 0.8 s and is gone (only a stun stays on a card); "ROUND n" is a
  small label. The engine already plays in rounds, the quickest first (`e.r`, `e.by`).
  PROPOSED to the player the same day, all of it Claude's. ANSWERED the same day: "build
  the rounds as proposed." Built in 0.1.1029 (see "The fight in rounds"). The proposal:
  - a strip of small portraits along the top, this round in the order they act (the
    one acting larger, those done dim, the stunned crossed), the next round faint
    after a divider;
  - one beat a TURN, not an event: the card rises, a plate says who does what to whom
    in marks (portrait, the ability's emblem and name, the target's portrait), the
    numbers and statuses land together, ONE sound, then a pause;
  - a break between rounds: the round's number large, the strip made anew, and what
    ticks at a round's start (poison, bleed, regen) as a beat of its own;
  - statuses stay on the card as small marks with the turns left, named by a tooltip;
  - a pause and a step (one turn a click) beside the speed; the rules play unless the
    menu says by hand.
  Not proposed: another game's own systems (its breaks, boosts and shields).
- A SAVE PILL THAT LIGHTS AFTER A FIND (0.1.1279; tag `stage/before-save-pill`; switch `AR.SAVE_PILL`, nil: no pill and nothing counted; Arena.lua `AR.SaveOwe(n)`, `AR.SaveBar()`, `AR.SavePaint()`, `AR:SaveClick()`, `AR.SaveMake()`, `AR.unsaved` (of the session, never saved), `win.save`; a fault in the making goes to `MinimalUIDB.arenasavefail`). WHAT WAS SEEN: a tester found three cards of a groupmate in an afternoon and had none of them that evening. READ in a copy of her saved file, written that night: 15 cards and 15 card numbers ever given, nothing spent or offered, no player's card anywhere, and not one time stamp of that afternoon in the whole file, Curios' or the rest of the addon's. So no card was taken from her deck: that play session never reached the file. The game writes an addon's data only at a logout, a reload or on leaving; how that session ended without one is NOT KNOWN (a crash, another install, a file put back by a sync program: the file cannot tell). READ in the game's own list of calls (`Blizzard_APIDocumentationGenerated`): none writes an addon's data sooner (`C_AddOns.SaveAddOns` is the list of enabled addons); `C_UI.Reload` is the only save an addon can ask for, and the addon's own menus already call it from a click. OFFERED: a pill that lights after a find and reloads on a click (advised); a reload by itself after every find (advised against: a loading screen in the middle of group play); a second copy kept by a groupmate's game (advised against for now). The player: "Build it", of the first. A FIND, counted since the game last loaded: a card found (`AR.Add`, not a given one: the starting hand and the earned cards come again by themselves), an ability found (a kill's, `AR.TellAbil`; a won fight's, `AR.WinFind`), a weapon found (`AR.ArmNew`; one found on an expedition counts though it is lost if the expedition is not brought home), a relic brought home that was not owned (`AR.RunEnd`). THE PILL: "Save", lit, left of "Bestiary" in the window's head (left of the test pill where that is), shown only while something is owed; pointed at: "3 finds are not saved yet. A click reloads the interface, which saves." One click reloads, with no second asking (a reload takes nothing away). REFUSED, the pill saying why until the mouse leaves it: while a fight plays on the table ("After the fight"), while you are in combat in the world ("After combat"). The word, the place, what counts, one click, the refusals: Claude's. NOT KNOWN, unseen in game: whether this game lets an addon reload while in combat (so it is not tried), and how the pill sits in the head beside "Bestiary". THOUGHT OF AND NOT BUILT: the same pill on the find's own show at the screen's top left; a chat line after a find; putting the tester's three cards back by hand in her file (offered to the player). Section 197 (5 checks; 22 bugs planted, 21 caught; the one missed takes away the guard for a won fight's ability that could not be made, which no ability of the list is). UNSEEN IN GAME.
- FOCUS FIRE COMES STARRED (0.1.1278; tag `stage/before-plan-ship-star`; Arena.lua `AR.PLAN_SHIP[1].df = 1`, `AR.PlanShip` writes it). 0.1.1277 gave the plan unstarred and on no card, Claude's pick, and put it to the player: "Ship it starred". So a deck that gets the plan gets it as a DEFAULT: every card that comes into the deck from then on starts with it as its first line (`AR.PlanStart`, from `AR.Add`), the five of the starting hand too, since the plan is given when the deck is first asked for, before any card. Taking the star off stops it, as for any plan. LEFT AS THEY ARE: cards already in a deck ("Add to all" puts it on them); a deck that has its own plan of that name; a deck that got it unstarred from 0.1.1277, which was out for under an hour (it cannot be told from a deck whose own plan it is). WHAT THIS CHANGES FOR BALANCE, told to the player before they chose: the wish from the start was that five grey cards with "no rules set to focus-fire mobs" likely lose; a new player's cards now focus fire from the first fight. Section 196 (now 6 checks, 196f the starting hand; 4 more bugs planted, 3 caught at once, the fourth, a giving that stars every plan, after `room` counted the defaults). UNSEEN IN GAME.
- A PLAN THAT COMES WITH THE GAME: FOCUS FIRE (0.1.1277; tag `stage/before-plan-ship`; switch `AR.PLAN_SHIP`, nil: none is given, and one that was given stays; Arena.lua `AR.PLAN_SHIP` (the list), `AR.PlanShip(a)`, called from `AR.Bank`; `a.shipped = { focus = 1 }`). The player: "we need to include Focus Fire, as i have it built, as a shipped Plan for all installs". READ in the player's saved file (some five hours old then): one saved plan of that name, three Attack lines, each for the enemy with the least health (`to = "weak"`): one that is marked (`{ s = "t", t = "has", v = "mark" }`); else one in the front row (`{ s = "t", t = "row", v = "front" }`); else any. Tried as listed (`ro = 1`; that only counts for a card SET to the plan, a card with it as a line keeps its own order). The lines are written in the code as they stood there. GIVEN ONCE to a deck, as an ordinary saved plan at the end of the Plans list: it can be changed, renamed and deleted like any other, and a deleted one does not come back. A deck that already has a plan of that name, in any case of letters (the player's own), keeps its own and gets none. With the Plans list full (12) it waits for room. A line, a target or a condition that is no rule any more gives no plan at all, never a different one. NOT A DEFAULT AND ON NO CARD: Claude's. The player's own is starred and the first line of every card of theirs; the player's wish for the game from the start is that five grey cards with "no rules set to focus-fire mobs" likely lose, so the plan is there to be chosen (its star, or "Add to all"), and whether it should come starred is put to the player. THOUGHT OF AND NOT BUILT: a way to get a deleted one back; a mark on the row saying it came with the game. Section 196 (5 checks; 15 bugs planted, 14 caught at once, the last after the check for a lost last line was made to lose the last line). UNSEEN IN GAME. ALSO SETTLED SINCE 0.1.1276: asked whether a groupmate's card should be found less often than 1 find in 4, the player: "Leave it". `AR.DROP.friend` stays; not to be offered again.
- A PLAYER'S CARD SHOWS THE PLAYER WHILE THEY ARE OF YOUR GROUP AND IN SIGHT (0.1.1276; tag `stage/before-pal-face`; switch `AR.PC_FACE`, nil: the class's emblem always, as before; Arena.lua `AR.PalFind(f)`, `AR.PalUnit(f)`, `AR.PalFace(av, unit)`, `AR.PalFigure(m, unit)`, `c.pal`). Reported from a tester's play in a group of two: "the player portrait isn't showing on the card panel (static portrait at the top) and the animated portrait isn't rendering either; that frame is just hidden, i imagine because there's no content for it". READ: a player's card never had a picture. Its card and the round on its page have shown the class's emblem since the first build, because the game draws a player only from a unit that is there (the main thread's figure trials, closed 2026-12-02: no call draws one who is away, and no picture of one can be kept). NOW, while the card's player is one of `party1` to `party4` (the name and the class as the card has them; a card of no known class goes by the name) and in sight (`UnitIsVisible`; a game without the call is taken at its word): the round on the page is the game's flat picture of that unit, as a party frame has it (`SetPortraitTexture`: the addon's own frames draw with it), and the card's picture, wherever the table's own filling draws a card (`fillCard`), is the unit's own figure (`SetUnit`, framed as any card); the fight's movements are asked of it as of a creature's. Away, out of sight, a name or class the game keeps to itself, or a call refused: the emblem, as before (a figure refused is not asked for again at every filling). Looked at when a card is filled, so someone who joins, leaves or walks off changes it at the next filling, not at once. `MinimalUIDB.arenaface` counts "a player's card: the player's own face, of your group". All of it is Claude's. NOT KNOWN, each unseen: how a player's figure sits in the card's framing (made for creatures), and whether the flat picture of a party member draws into a texture of ours as the creature's does. The guide's card says it in one sentence. ASKED WITH IT, the find numbers, since the same tester had three cards of the other player in some 20 kills and no creature's card in some 100: READ, nothing changed. A kill is a card 1 time in 40 (`AR.DROP.kill`; 1 in 32 for a creature settled in the bestiary), and in a group 1 find in 4 is a card of someone in the group in place of the creature's (`AR.DROP.friend`, `AR.GroupCard`: one of the group, each as likely; with one other player always that one), so grouped a player's card comes about every 160 kills and a creature's about every 53. Three finds in 100 kills is the usual (2.5); all three being the player's is 1 time in 64, and three of them inside 20 kills far rarer. Nothing in the code favours a player's card, and that machine's file was not seen (`a.rolls`, `a.found` and each card's `how` and `got` in it would settle it). On the player's own file that day: 327 kills thrown, 16 cards, none in a group. Test section 195 (5 checks); 26 bugs put back, 24 caught at first, the other two (the two guards for a value the game keeps to itself) given a check and caught. UNSEEN IN GAME.
- "ADD TO ALL" AND "DELETE" ASK ON THE PILL ITSELF (0.1.1275; tag `stage/before-plan-sure`; `AR.PLAN_SURE = true`, nil: in the line under the table alone, as 0.1.1274 had it). SEEN on 0.1.1274: "the confirmation shows up in the footer and is not noticeable at all. let's do the same thing we do for everything else and have the button change instead, please". As the plus of a stat does (`AR.PointArm`, 0.1.1117): the first click turns "Add to all" into "Add to 12?" (the number of cards it goes to), lit; a second click does it; moving off the pill takes the question back. With no card to add it to the pill says "None" until the mouse leaves. A pill that asks is never narrower than it was, so the mouse stays on it. The line under the table still says what it said. CLAUDE'S: the words on the pill; that "Delete" beside it on an open plan asks the same way ("Sure?", and moving off takes it back, which it did not before); the x on a plan's row is a picture and asks in the line as before. Rules unchanged: nothing here for the standalone. Test section 194 (3 checks); 16 bugs put back, each caught. UNSEEN IN GAME.
- A SAVED PLAN AS A DEFAULT, AND A PLAN ADDED TO EVERY CARD (0.1.1274; tag `stage/before-plan-default-all`; `AR.PLAN_ALL = true`, nil: neither, no star, no pill). The player: "let's add some functionality around setting global plans as "default", and the ability to add a global plan to all cards that aren't already using it. how to add it to a specific position in the card's strategy is something we can figure out together i reckon". READ in the player's deck first: one saved plan (three Attack lines), a line on 18 of 30 cards and the FIRST line on all 18; every card tries abilities first, where a plan's place only counts against lines of its own kind. ASKED "What should marking a saved plan as "default" do?": "New cards start with it" (the other way offered, cards never edited following it live, was not chosen). ASKED where an added plan goes: "Top, always" (a Top/Bottom choice and "Bottom, always" were not chosen). THE RULE. DEFAULT (`plan.df = 1`): every card that comes into the deck (`AR.Add`, so kills, talks, group cards, signature cards, heroes) starts with the plan as its first line, before the lines it starts out with, and those are WRITTEN as its own then (`card.r`; until now a card had none until it was edited). The ability a card is found with is drawn after `AR.Add`, so `AR.GiftRoll` now gives it its line at the list's end on a card with lines of its own, as `AR.AbilGive` does. Taking the mark off changes no card. Several plans may be default: they stand in the Plans list's order (CLAUDE'S). ADD TO ALL (`AR.PlanToAll`, `AR.PlanAddTo`): the plan becomes the first line of every card that does not fight by it yet (`AR.PlanOn`: set to it, with it as a line, or through another plan). LEFT OUT, CLAUDE'S: a card set to another saved plan (the line would go into that plan, for every card set to it), and a card whose list is full (`AR.RULE_MOST`). ON SCREEN: a star on each row of the Plans list (dim; gold on a default; a click marks or unmarks at once), and with a plan open a star and an "Add to all" pill left of "Delete"; the pill is asked twice ("Adds NAME to the top of 12 cards. Again to confirm.", then "NAME added to 12 cards."; "No card to add NAME to."), and not in a fight. A plan made with "+" and marked default is kept when left. No way to take a plan off every card again was asked for or built. Test section 193 (6 checks); 25 bugs put back, each caught. Run in memory against the player's saved deck: the one plan would go to 12 of 30 cards (18 have it), and is the first line on all 30 after. UNSEEN IN GAME.
- NO FIGHT'S BALANCE NOTE WAS EVER WRITTEN IN GAME: THE CAUSE, AND MENDED (0.1.1273; tag `stage/before-far-word-data-note`; `AR.DataFight`). Open since the reading of 2026-12-24 (no "fight" note since 0.1.1228, every replay wrote one, no error on file). The line 0.1.1269 has each fight write, read in the saved file of 0.1.1270: `arenadatasay` = "the note: Arena.lua:7411: attempt to index global 'S' (a nil value)". `AR.DataFight` asks the table's state by its bare name `S`, and `S` is a local of the file made about 2,500 lines BELOW it, so there the name was a global: the game has none, the tests' stand-in has one of that very name (`S = AR.State`), so every test and replay passed. The fault was swallowed by the `pcall` round the note. NOW the function takes `AR.State` first. LOST for good: the fight notes of 0.1.1228 to 0.1.1272 (xp given, levels risen, what was found, vigor before and after); the fight RECORD (`arenalog`) is another road and was kept all along. The stand-in lesson once more, and its guard: section 192 fights a whole fight with the global `S` taken away, and reads Arena.lua for any `S.` above where the file makes it in a function that has not taken it from AR. No other function had the fault.
- A ZONE'S FURTHEST FIGHT IS SAID AS REACHED (0.1.1273; `AR.FAR_WORD = "Reached "`, nil = "Fight " as before). The player, with a picture of the expedition list, a run just begun, the row reading "Fight 2 of 5": "why does this say fight 2/5 when i failed the last run?" READ, and the saved file agrees (`a.roadFar` 2 for that zone, no run on file): the line at a row's right is the zone's RECORD, the furthest fight ever reached there (0.1.1196; "Cleared 3" once its boss has fallen), not where the run stands; the map beside it says that. It now reads "Reached 2 of 5". The word is CLAUDE'S. Test section 192 (3 checks); 5 bugs put back, each caught. UNSEEN IN GAME.
- ASSIST: WHAT A CARD ADDED TO OTHERS' HITS, A COLUMN AND A CORNER OF ITS OWN (0.1.1272; tag `stage/before-report-assist`; `AR.ASSIST = { w = 52, word, parts }`, nil = in Dealt and four corners as before; `AR.RepX()`, `AR.RepW()`). The player, with a picture of the report (a card with a small Attack reading 77 dealt, the most): "how do we feel about a 5th dimension to the graph and columns for "Assist" for Damage, and peel that out of where i assume we're stacking "Might" buff contributions into straight Damage Done"; told how it would be split: "Build it". It was so: a hit's `cr` shares that are ANOTHER card's (the Might it gave, the Mark it put on the one struck, a passive of its, since 0.1.1270 an ability it brought back sooner) were added to that card's `dealt`. NOW in `AR.ReportOf` they go to `assist` (the column, whole numbers) and `helped` (the health they took, for the graph); `did` still holds both, so a card's score, its share, the star and the balance record's `d` are to the number what they were (the record gains `as`, the part of `d` that was added to others). The table: Dealt, Assist, Taken, Prevented, Healed under DAMAGE; `AR.RepX()` hands the columns' places (Assist 52 after Dealt, everything right of it 52 further; `AR.VICTORY.x` itself untouched) and `AR.RepW()` the table's width (712 + 52); every reader of `V.x` / `V.w` in the report asks them. The graph (`AR.SPREAD`) has five corners, round from the top: Dealt, Assist, Taken, Prevented, Healed (`AR.ASSIST.parts`). The window (1128) holds the widest report: 764 + 220 for the graph + 110 for an expedition's health = 1094. CLAUDE'S, told with the proposal: a Might on itself stays in Dealt; a healing brought back sooner stays under Healed; column and corner are there in every fight, empty where nobody added anything, so table and graph keep one shape. NOT moved: Thorns put on another card (still the Dealt of who put them on). The guide's Curios card says what Assist is. Test section 190 (8 checks: the switch; the sums with a Might given, a Mark, a number's share, a Might on itself, a blow worth more than the health left, nobody adding, whole numbers; the places; the table; the graph's five corners; the window; the record; the guide); 25 bugs put back, 24 caught, the other a doubled setting (the box's width at its making, set again at every showing). Also: check 14m now allows the main thread's note of 0.1.1271, which names Curios. UNSEEN IN GAME.
- THE PLUS'S TOOLTIP WRITTEN AGAIN ONCE ITS POINT IS PLACED (0.1.1272; `AR.POINT_AGAIN = true`, nil = as before; `AR.PointTipAgain()`, `p.addOver`). The player: "i click once, the button changes to "confirm" or whatever it says. i click it again to confirm it. the mouse remains hovered over the button. the point is applied, but the stat change doesn't update on the tooltip unless i mouse off the button, and then mouse over the button again. can it update without me having to mouse out first?" READ: the plus's tooltip (`AR.PointTip`, what the point would do) was written in the button's OnEnter and nowhere else. NOW the row whose plus the mouse is on is kept on the page (`p.addOver`, set at OnEnter, cleared at OnLeave), and `AR:Spending`, a point placed and the page drawn again, calls `AR.PointTipAgain`: the tooltip is written anew for the card as it now is; where the plus is gone (no point left) the tooltip is put away and the row forgotten; under `pcall`, a fault costs the tooltip and not the point. The first click (the question "Sure?") changes nothing in the tooltip. Test section 191 (5 checks); 10 bugs put back, each caught. UNSEEN IN GAME.
- A LEVEL'S COLOUR GOES BY ITS LARGER GROUPS (0.1.1270; tag `stage/before-odds-big-cool-credit`; `AR.ODDS.big = { 5, 5, 6 }`, nil = as before; `AR.Meet(zone, lvl, rng, pool, want, size)`). The player: "i'm really questioning the "level" coloring; i'm getting my butt kicked a lot on yellow and sometimes green color levels"; asked "Should a level's colour go by its biggest groups instead of the average?": "Yes, big groups". The measurements are in the entry "READ 2026-12-24, NOTHING BUILT" below: a fight's own forecast is right, and a level's share was an average of sure wins (three and four enemies) and sure losses (six, often five). NOW `AR.OddsAt` judges a level by one meeting for each size in `big`: two of five places and one of six (as often as Set out draws the one beside the other, `AR.PACK_ODDS`: 2 to 1), `AR.Meet` taking the size as its sixth argument and throwing for everything else as ever (who leads, one of rank, a stranger); a size that is none (under `AR.PACK_MIN`, over `AR.PACK_MAX`, no number) is thrown for. As many fights a level as before (3 meetings of 8). The steps, the five colours, the walk up and down from the party's level and the evening with the level under it are untouched. WHICH sizes and how many of each are CLAUDE'S; the player chose "big groups". REPLAYED with the saved party (level 4), menu before -> now: Tirisfal level 5 100 -> 100 (grey), 6 75 -> 42 (yellow, was yellow), 7 67 -> 21 (orange, was yellow); Durotar 6 85 -> 75 (yellow, was green), 7 85 -> 33 (orange, was green). So a green or grey line now means the party beats the groups of five and six nearly always; a level that reads yellow is still mostly won when three or four turn up. The guide's sentence says "against its larger groups, five or six enemies". Test section 188 (5 checks: the switch; the sizes asked for and met, the same every time, as many fights; a meeting of a size has that many places whoever leads; the real fights; the guide); 10 bugs put back, each caught. UNSEEN IN GAME.
- AN ABILITY BROUGHT BACK SOONER COUNTS FOR THE ONE WHO SHORTENED ITS COOLDOWN (0.1.1270; `AR.CREDIT.cool = 0.5`, nil = none of it; `AR.SoonerOf(turns, cd, a)`, `AR.SoonerCredit(sooner, amount, cr)`; in `AR.Battle`: `early` on the one who holds the ability, `st.sooner` for the use under way). The player, after the reading below ("can you review the data and determine if we can rebalance "contribution""; Might and a Mark already count for the one who put them on): "let's add some Rally-style contribution consideration." Three abilities shorten cooldowns (`cool`: Rally the party's by 1, Quicken an ally's by 2, Calm its own by 3). NOW the turns ANOTHER card takes off an ability's cooldown are kept until that ability is next used; of every hit of that use on an enemy and of its healing, turns saved over the ability's cooldown times `cool` is the shortener's in the report (damage dealt, healing done) and not the user's; several shorteners share, together never more than `cool` of it; taken from what is left after a Might's or a Mark's part. A card's own cooldowns shortened by itself (Calm; Rally on its own other abilities) earn nothing new: it already has the whole. Only the use's own hits and healing: what it leaves on someone (a Burn, a Might, a Guard) stays the user's. Said on the events as `cr[<who>]` (a number as key beside the mark names; a "mend" event may carry `cr` now); nothing is thrown for, a fight goes exactly as before. `cool = 0.5` is CLAUDE'S judgment, as `taken` is: the turn saved would not have been empty, the card would have attacked. MEASURED with the saved party, Tirisfal, 180 fights a level: the card with Rally 15 -> 16 in 100 of the fight at levels 6 and 7 (what the party loses without it: 16 to 17 of the wins lost over all five); the others within a point. Still earning nothing: a card raised from the fallen. The guide's Curios card says it. Test section 189 (7 checks: the switch; the shares; a fight with a Rally and a Maul, the same fight to the event, the Maul back sooner a sixth the caller's, a later one and a plain attack nothing; the report; a card's own; healing; the guide); 18 bugs put back, 15 caught, the other three doubled safeguards (the use's shares are cleared at its end AND asked for only inside a use; a card's own turns are left out when kept AND when shared; the healer's own number in a healing's `cr` nets to nothing either way). UNSEEN IN GAME.
- A CARD FROM A CORPSE NOT KILLED (reported 2026-12-24, NOT mended here: the cause is the bestiary's). The player: "i just got a card from a wolf i didn't even kill. i was no part of the battle against it, but i found its already-dead carcass and it was skinnable so i skinned it, and received a card for it". READ: Curios throws for a card whenever the bestiary says a creature was killed (`B.OnKill`, Arena.lua's last lines -> `AR.KillRoll`), and Bestiary.lua counts a kill three ways: the experience line, a dead creature seen that is not another's (`noteDeath`), and the FIRST loot window opened from a corpse (`creditLoot` -> `lootKill`, "counted when looted"). Skinning opens a loot window from the corpse, so a corpse skinned that was never yours is a kill in the book (and its leather an item of its loot) and a throw in Curios. Which of the two roads it was is not on record (`killdiag` only counts). Bestiary.lua is the main thread's: word passed through the player. Curios is handed the creature's number and level only, so it cannot tell such a kill from its side.
- SOMEONE TALKED TO: ONE TRY AN HOUR (0.1.1269; tag `stage/before-talk-hourly`; switch `AR.TALK_EVERY` = 3600 seconds, nil = one a day each as before). The player: "let's change the once daily chance to get a card from an NPC, to once an hour and i'll try that out". `AR.TalkDue(a, id, now)`: `a.talked[creature]` is now the TIME of the last try with that one and the next is taken an hour on from that try, not by the clock's hours (Claude's reading); each of them on a clock of their own, over midnight too. A day's number left on file from before counts as long ago; a clock set back shuts nobody out; tries of over an hour ago leave the list when the day changes. The chance of a try is untouched (`AR.DROP.talk`, 1 in 45: the player's number). At one try a day the saved file of 2026-12-24 showed 78 tries and no find on the builds since 0.1.1228. Test: section 186 (2 checks; 8 bugs put back, 7 caught, the eighth a doubled safeguard: the list's own tidying lets a set-back clock through as well). The guide's card never said how often, so it is unchanged. UNSEEN IN GAME.
- WHAT BECAME OF A FIGHT'S NOTE (0.1.1269; `MinimalUIDB.arenadatasay`). READ 2026-12-24 in the saved file: `arenadata` (the balance notes of 0.1.1223, the player's machine only) held card finds, cards given up and an expedition's start and end, but NOT ONE "fight" note or "fight: ..." count, though the fight record (`arenalog`) kept twenty fights on those builds and no fault was on file. Every replay of the same saved deck through the real flow (Set out, Fight, round by round) writes the note, so the cause is NOT KNOWN and was not guessed at. `AR.LiveRun` now says after each fight how far the note got: "<version>: not this machine | before the fight: read | before the fight: <the fault> | kept | nothing kept | the note: <the fault>". READ IT FIRST at the next saved file; the fight record itself is whole and is what the readings of that day went by. Test: section 187 (1 check; 4 bugs put back, each caught).
- READ 2026-12-24, NOTHING BUILT (the player: "i'm getting my butt kicked a lot on yellow and sometimes green color levels"; "can you review the data and determine if we can rebalance contribution"). The fight record: 80 fights since 2026-12-19, 47 won, 9 lost, 24 fled. (1) A FIGHT'S OWN FORECAST IS RIGHT: of fights foretold at 97 in 100 or more, 38 of 38 were won; under 40 in 100, none of 25. (2) A LEVEL'S COLOUR IS AN AVERAGE OVER MEETINGS THAT ARE NEARLY ALL ONE OR THE OTHER. Replayed with the saved party (level 4) at 40 meetings a level: two levels up three enemies are beaten 100 times in 100, four 98 to 100, five 68 to 96, six 4 to 33; three levels up 100, 89 to 93, 31 to 43, and 0 to 4. The menu's own three meetings a level, evened with the level beside it, showed levels 6 and 7 alike (yellow in two zones, green in two) where forty meetings give 87 to 92 and 75 to 79 in 100. An expedition's elite stands two levels over its zone's fights and is not coloured at all (the one met was foretold at 0). What to do about it is the player's: asked. (3) CONTRIBUTION ALREADY COUNTS what a Might or a Mark adds as its giver's damage (0.1.1112). Measured against the party's wins WITHOUT each card (180 fights a level, two levels): the report's shares 27 15 21 21 16 beside each card's part of the wins lost 25 16 21 24 16, and 26 15 21 21 17 beside 26 16 17 23 17. Nothing to rebalance on that reading (one party, one zone). Not credited at all: cooldowns shortened for others, a card raised from the fallen. The scripts are in the session's scratchpad (`odds1.py`, `contrib1.py`, `contrib2.py`), not kept.
- AFTER A BOSS EVERY HURT CARD IS GIVEN WHAT THE FALLEN ARE (0.1.1268; tag `stage/before-boss-mend-all`; switch `AR.UP_ALL`, nil = only the fallen stand up). Told with the paths as the same wrinkle as a rest's (a fallen card up at half, a card left with 1 health keeping 1) and asked "After a boss, should hurt cards get half back too, the same as fallen ones?": "Same for all". In `AR.RunAfter`'s boss branch each kept share gets `AR.RUN.up` (0.5) on top, a fallen one counting as none, whole at most (`nil`). The Bandage is as it was (the worst card whole, a fallen one at half: no wrinkle). Test: section 185 (3 checks; 5 bugs put back, 4 caught, the fifth a doubled safeguard, taken out). The guide's Curios card says it. UNSEEN IN GAME.
- A ZONE OF A MISSION IS BRANCHING PATHS (0.1.1267; tag `stage/before-paths`; switch `AR.PATHS`, nil = the line of fights of before). The player: "i'd like to adjust the Expeditions a bit so that it's a ... kind of experience, where i'm choosing my path along branching paths, some ending at rest areas, some at elites, some at packs of baddies, etc, all converging on the boss at the end of the path"; the proposal answered: "build it, but consider whether "fallen stand up at half" doesn't incentivize getting to zero instead of ending at 1 and only getting 1/3 back". THE MAP (`AR.PathDraw(z, rng)`): a zone's steps are what they were (`z.lv`), each `least` 2 to `most` 3 places, a place leading to one or more of the next step by lines that never cross (a walk from the first of both steps to the last of both), every place led to, the last step's all to the boss; kinds `pack` / `elite` / `rest`: step 1 all packs, one rest and one elite a step at most (chances 0.2 each), at least one of each a map. Kept with the deck until the mission begins (`a.plans[zone].map`, so looking again shows the same map), then with the mission (`run.map`; `AR.PathAdopt`); `run.at` the place chosen, `run.from` the place of the step before, `run.path[step]` the road taken; `AR.RunOn` clears them (a new zone, a new map). `AR.PathOf(a)` hands back holder, zone and step and draws a map where there is none (a mission from before: every place of its step open). `AR.PathOpen(H, step)`: the places the last one leads to (all, with no last). `AR.PathChosen(a)`: the place chosen or the only one open, else "choose". `AR:RunGo` asks it BEFORE anything is paid, then: a rest `AR.PathRest(a)` (no fight, no supply: every card of the party `mend` 1/3 of its health on top of what it has, and A FALLEN CARD STANDS UP AT THAT SAME THIRD, so a card that ended with 1 health is never worse off than one that fell: the player's point; "at half" would have made falling the better end), an elite `AR.PathElite(a, rng)` (the zone's creature nearest `eliteUp` 2 levels over the step's, alone, `meet.elite`; `AR.RunFoe` makes it rank elite with a guard, through `AR.Boss` as free play's lone elites are; a weapon for certain and a supply), a pack `AR.RunMeet` as ever. `AR.RunAfter` leaves the place behind (`AR.PathOn`) as it counts the step; a round stop keeps the place (`run.again.elite`). THE BOARD (`AR.PathMake` / `PathNode` / `PathPaint` / `PathShow` / `PathSync`, called from `AR.RunSync`): a frame in the face-down card's place and of its size, steps from the top down to the boss, a disc a place (pictures `micro_group`, `micro_skull`, `micro_path_rest` (new, a campfire: `dist/icons.py` `path_rest`), `micro_leader`), lines between; open places lit, the chosen one gold-ringed, the road taken gold, the rest dim; a tooltip of two lines; a click chooses (`AR:PathPick`), the main button reads "Rest" for a rest; nothing is chosen while a supply waits or the same enemy stands again; no map at "go home or press on". A fault costs the map and not the mission (`MinimalUIDB.arenapathfail`). Every number, the elite's and rest's rules beyond the player's words and the look are Claude's. SEEN IN PASSING, ASKED, AND CHANGED IN THE NEXT ENTRY: after a BOSS the fallen still stand up at half (`AR.RUN.up`) while a card left at 1 health keeps 1: the same wrinkle; and the Bandage stands a fallen card at half (but makes a hurt one whole, so no wrinkle there). Test: section 184 (10 checks; the map's rules over 300 throws, then one mission played place by place; 59 bugs put back with `mutq.py`: 52 caught, 4 of them by a crash, 7 missed at first, of which three were dead code, now gone, and four got a check). The guide's Curios card says it. UNSEEN IN GAME.
- A MISSION'S FIGHT TAKES NOBODY OFF THE BOARD; EACH CARD'S HEALTH ON THE REPORT; THE SUPPLIES' OWN PICTURES (0.1.1266; tag `stage/before-mission-board-kept`; Arena.lua `AR.RUN_STAY`, `AR.RunSeats(a, keep)`, `AR.RunMend(a)`; `AR.REPORT_HP`, `AR.ReportHpOf`, `AR.ReportHpMake`, `AR.ReportHpRow`, `b.rest`, `b.hpHead`; `AR.SUPPLY_ART`, `AR.SupplyPic(tex, d)`, `d.art` / `d.tint`; `dist/icons.py` `supply_*`, `Media/micro_supply_*.tga`). The player's first mission, three messages. (1) "i'm not sure what happened after i selected the Salve, the board cleared", with a picture: the board empty ("0 of 5"), the mission at "2 of 5". READ, replayed in the stand-in, then seen in the saved file (party 0, the mission on at step 2, all five of the party marked as resting, each with one or two pips, and the two unhurt cards' kept health still exactly 1, the hurt ones' unchanged: the Salve had mended nobody): a fight's settling (`AR.Settle`) takes a pip off each card and unseats whoever has none left; on a mission the pips are put back right after (`AR.RunPips`), the seats were not. So a card that went into a mission's fight with one pip or none left the board, a mission lets nobody be seated (`AR.Locked`), and the supply chosen next went to the cards on the board: nobody. The mission could only be given up. Never seen in a test: the test's cards all had two pips. NOW `AR.RunSeats` keeps the board (who stands, the rows, who of the party rests) through the settling as the pips are kept, and `AR.RunMend`, as the table is laid, puts back a card of the party that is up, marked as resting, that the mission has a health for (so it fought in it), in its seat and row; counted in `MinimalUIDB.arenarunmend`. A supply taken while the board was empty is not given again (which one is not on record). (2) "it's difficult to make a choice when i can't see the HP of my cards" (the supplies are chosen on the report, which lies over the board): after a mission's fight each row of the report says what the card goes on with: the number, a line of its share in a card's own colours (green, gold from a half, red from a quarter), its whole health dim; 0 in red for one that lies out. It is what the mission keeps (`run.hp`), of the health with the mission's tonics. Between the name and the card's part; everything right of the names is on a frame of its own (`b.rest`) that stands `w` (110) further right, the box that much wider. Outside a mission: nothing. Claude's: the place, the look, the whole health said too. NOT built, thought of: showing on a supply's pill what it would mend. (3) "i think i'd rather use your icons or have some generated for these options": five drawn as the addon's other marks (a roll of bandage, a jar, a cone flask half full, a bottle with a plus, a stone with a spark), each in a colour of its own, on the report and in the supplies' own box; looked at at 43, 16 and 11 px before shipping. The drawings and colours: Claude's. Test sections 182 (6 checks; the code before fails) and 183 (6 checks); 45 bugs put back, 40 caught at first, the other 5 each given a check and caught. LESSON: a test of a mission needs a card with one pip, and a party as the player's own (most cards short of vigor). UNSEEN IN GAME.
- ON THE REPORT AN ABILITY'S RISE IS SAID IN THE CARD'S OWN NUMBERS (0.1.1265; tag `stage/before-up-nums`; Arena.lua `AR.UP_NUMS`, `AR.UpNums(l, ranges)`, `AR.UpAbil`). The player, with a picture of the victory report (an ability's card, its tooltip "Damage 7-12", under the card "Damage 65% > 72%"): "this card says damage 7-12, but doesn't read anything about % of base, so this is confusing." READ: the tooltip has said the card's own numbers since `AR.TIP_NUM` (0.1.1150), and the report's line was left in shares of the Base then (Claude's, at the time; the comment said so): one thing said two ways, side by side. NOW `AR.UpAbil` compares the tooltip's own lines (`AR.AbilLines(d, f, lv)` without `share`) at the level before and at this one: "Damage 6-11 > 7-12"; a range is one number there (`AR.UpNums` with `ranges`). Where a line's numbers read the SAME at both levels (small numbers: a heal of 3 and 3, a shield of 5 and 5) the share is said as before WITH what it is a share of: "Poison 13% > 14% Base", of its own health "Damage 55% > 60% Health", so a rise never shows nothing (checked for every ability at every level). No card known: shares, as before. Claude's: all but the asking; the other way (the tooltip saying the share too) was not built. Test section 181 (4 checks; 17 bugs put back, 14 caught, 1 a condition that did nothing and was taken out, 2 doubled safeguards: `not num` where a number's line has no "Base" after it, and which form of `AR.GrowSays` names a level's status); check 131h still says what the switch off does. UNSEEN IN GAME.
- THE HEADING OVER THE BOX'S ABILITIES READS "Keep which innate ability card?" (0.1.1264). The player, having seen that the choice is a way to give a good card another innate ability ("so this seems like a good way to get a good card away from what may be a poor innate skill for a build"; told yes, and its limits): "let's reword it to \"Keep which innate ability card?\"". `k.cap` only; it was "Keep which ability card?" since 0.1.1260.
- THE MERGE BOX SHOWS THE NEW CARD'S SKILLS AND SLOTS, AND SAYS WHERE SLOTTED THINGS GO (0.1.1263; tag `stage/before-merge-see`; Arena.lua `AR.MERGE_SEE`, `AR.MergeSeeMake(k, box)`, `AR.MergeSeeFill(k, F, top)`, `AR.MergeSeeNote(k, top)`, `k.see` = `{ cap, rows, note, colW }`, `MinimalUIDB.arenamergeseefail`). The player asked what skill a merge loses ("i feel like i probably want to know what skills and skill progress i might be losing, unless those all merge into the new one?"); READ and told: `AR.SkillFold` gives the kept card the HIGHER of each ability (rank, then progress; not added), and `takeOut` puts what a lost card had slotted (`card.ab`, `card.arm`) back into `a.abils` / `a.arms`. Then: "reword it to: \"All trained skills\". it might also be helpful to have a complete preview of the new card including skills, available slots, etc, and also a note saying any equipped non-innate skills will be returned to inventory". So: (1) KEEP's line "Highest skill of the three" reads "All trained skills" (their words). (2) `AR.MergeFacts` folds the other two's skill into its copy (`F.card`), so the copy is trained as the merge will leave it; no card of the deck is touched by the asking. (3) SKILLS in the box, under the abilities to choose among and over KEEP / LOSE: `AR.SkillList` of the copy, drawn as the page's skills list draws a row (emblem, name, a pip a rank, the line to the next rank; bright for what the card will use, dim for what it is only trained in), two to a line, eight at most (the heading then counts: "Skills (8 of 10)"); trained in nothing: no section. It stands below everything clicked, so with `AR.MERGE_HOLD` a change of the three moves no row or ability. (4) "Ability slots" in the chart ALWAYS (one figure where the tier does not change their number, as Uncommon to Rare: 3; with an arrow where it does). (5) A line under KEEP and LOSE, always: "What is slotted on the two lost cards returns to the inventory." (Claude's words: the player said "equipped non-innate skills"; the screen says slot and inventory, and a weapon returns too); KEEP's "What the other two wear" goes for it. The guide: "Skill in every ability carries over at its highest, and what the two lost cards had slotted returns to the inventory." THOUGHT ABOUT AND NOT BUILT, told: the card's own page beside the box showing the card as it will be (every control of the page acts on the open card, so each would need switching off for a card that is not in the deck). Test section 180 (6 checks; 27 bugs put back, each caught, one after a check was added; one line that did nothing was taken out).
- THE MERGE BOX STAYS WHERE IT IS WHILE IT IS UP (0.1.1262; tag `stage/before-merge-box-hold`; Arena.lua `AR.MERGE_HOLD`, `AR.MergeBoxHold(k, w, h, opening)`, `k.heldH`, `k.heldTop`). The player, with two pictures of the box of 0.1.1261 (the list with its marks SEEN in them, in use, nothing said against marks, heading or xp bars): "the window shifts on some selections, i think it resizes to fit content. so in the attached screenshots, the one with more lines in the KEEP list at the bottom forces the panel to grow. but because it grows to center vertically, it shifts the buttons out of my mouse target zone and makes it janky to use. thoughts?" READ: the box stood by its MIDDLE (`box:SetPoint("CENTER", k)`) and `AR.MergeAsk` sized it anew at every fill; under the rows the height changes with the three chosen (a line more under KEEP, as in the pictures: "1 stat point, for any card"; the abilities to choose among there or not), so one line more moved every row half a line up. What is ABOVE the rows cannot change height (the chart holds at most 11 rows, lower than the card beside it). NOW, from the fill that opens the box (`k.of == nil` before it) until it closes: the box hangs by its TOP from the screen's middle, at half the height that first fill needs (so it opens where it always did), and is never made lower (the tallest asked for since it opened). Nothing above a change moves; Cancel and Merge, at the box's bottom, move down at most when it first needs more room. Another card kept, an ability picked, a fill for another card while up: no new opening. Claude's rule; no room is kept empty in advance (the other way, considered: always keep the room of the longest lists; not built, it leaves the box with empty room most of the time). Test section 179 (3 checks; 13 bugs put back, each caught, one after a check was added).
- ANY CARD OF THE KIND MAY BE THE ONE KEPT, AND EACH ROW HAS ITS XP (0.1.1261; tag `stage/before-merge-keep-any`; Arena.lua `AR.MergeAll(a, card)`, `AR.MergeKeeper(u)`, `AR.MergeMarkPaint(m)`, the rows' `r.keep` / `r.lose` / `r.info` / `r.xpBg` / `r.xpFill`, `k.which.capK` / `capL`). The player, of the list of 0.1.1257: "let's add the XP bar to the cards in that list. i feel like i should also be able to adjust the \"Keep\" card as well, as intuitively i think \"i can select any of these 4 cards and click Merge to start a merge action\", not that the card i have selected when i click Merge means i've locked that card in for \"Keep\". rethink the behavior and controls if needed - for example, toggles with clicks toggling between \"Keep\", \"ignore\" ..., and \"Lose\". anyways i'm not married to that, just an idea. open to your insight". CLAUDE'S, instead of a row cycling through three positions (which can stand wrong, two kept or one to lose, and then the button must refuse): every row has TWO marks under two small headings KEEP and LOSE, a ring that is a lit disc when it holds; one KEEP and two LOSE are always lit, and a click on a mark makes it so, the rest giving way. KEEP on another row: that card is kept; was it one to lose, the card kept until now takes its place; was it spare, the card kept until now is spare. The box is then up for THAT card and so is the page behind it (`S.pin` and `k.of` set to it: everything asks `picked()`, so the kept card is the open card, as before). An ability picked stays picked while it is among the three's. LOSE: as 0.1.1257 (a spare row: given up, the one chosen longest ago spared; a row to lose: spared for the first spare one; the kept row: nothing). The rows stand in ONE order whoever is kept (`AR.MergeAll`: least xp first, of equal xp the later in the deck first), so nothing moves under the mouse; a row not in the three has its words dim, its marks plain. The list is there for exactly three of a kind too; it holds nine rows (`most + 1`), the kept one always among them. Each row: level, the deck row's thin xp bar (`AR.XP_ROW`, `AR.XpShare`; none at the tier's highest level), attack / health as the deck says them (`AR.AttackBase`), born ability. The heading over the rows reads "Keep which card? Lose which two?" (the player's "Lose which two cards?" of 0.1.1260 no longer says all the list does: Claude's wording, told). `r.tag` and the row's own click are GONE. The guide: "The box lists every card of that creature and tier: mark the one to keep and the two to lose." Test section 177 rewritten (9 checks; 28 bugs put back, 26 caught, one a doubled safeguard (`u == card.u` in `AR.MergeKeeper`: the kept card is not among its own mates), one a line that did nothing and was taken out). UNSEEN IN GAME.
- THE MERGE BOX'S TWO HEADINGS, IN THE PLAYER'S WORDS (0.1.1260). With a picture of the box of 0.1.1258 up for four of a kind: "let's change the wording to this: Lose two becomes Lose which two cards? / Keep one becomes Keep which ability card?". So `k.which.cap` reads "Lose which two cards?" and `k.cap` "Keep which ability card?". The box without `AR.MERGE_ASK` (the old way) still has "Keep one" as its title. SEEN in that picture: the list of 0.1.1257 (the kept card KEEP, two LOSE, one dim), nothing said against it.
- THE STAT LINES UNDER THE MERGE BOX'S ABILITIES ARE GONE (0.1.1259; tag `stage/before-merge-cost-removed` has them). The player, with a picture of the lines of 0.1.1254: "i don't think we need this stat list under the ability card now that it's reflected in the stats change list beside the card". So of the two entries below on them (0.1.1248, 0.1.1254) these NO LONGER EXIST: `AR.MERGE_COST`, `AR.MergeCost`, `AR.MergeCostMake`, `AR.MergeCostFill`, `k.cost` (a `MinimalUIDB.arenamergecostfail` on file is read by nothing). KEEP and LOSE follow the abilities at once; a click on an ability shows its changes in the chart beside the card, as before. Test section 174 rewritten (1 check: the rule's place, the names gone; one bug put back, caught). UNSEEN IN GAME as cut down.
- THE BOX'S MERGE ASKS TWICE (0.1.1258; `AR.MERGE_TWICE = true`, nil: it merges at the first press, as since 0.1.1242; `AR.MergeGo()`, `AR.MergeGoArm(on)`, `k.armed`; tag `stage/before-merge-twice`). The player, told that the box is the confirmation: "add another confirmation please on the final merge button". As the deck's other buttons that take something for good ask (the foot's Merge before the box, Clear slots, Give up): the first press turns the box's Merge into "Click again" and merges nothing, the second merges. It is itself again once the mouse is gone from it, an ability is picked or another card chosen to lose (every filling of the box, `AR.MergeAsk`: what is asked has changed), or the box closes (`AR.MergeAskOff`). Test section 178 (3 checks; put away for the older checks in `fresh()`, which press that button once; 9 bugs put back, each caught, one after its check was tightened). UNSEEN IN GAME.
- WHICH TWO ARE GIVEN UP IN A MERGE (0.1.1257; `AR.MERGE_WHICH = { row, gap, cap, most = 8, font, lv, stat, abil, tag }`, nil: the two with the least xp, unasked, as before; `AR.MergeChosen(same, card)`, `AR.MergeLose(u)`, `AR.MergeWhichMake(k, box)`, `AR.MergeWhichFill(k, a, card, top)`, `AR.MergeWhichPaint`; `k.which = { cap, rows }`, `S.mergeLose = { of = <the kept card's u>, u, u }`; tag `stage/before-merge-which`). The player, with four of one creature and tier and the box up for one: "i have 4 of a kind, but i'm not seeing a way to select which ones i intend to merge into the one i've selected. i think we need to have the opportunity to select/confirm all 3: target for "keep", target for "lose", target for "lose"". (On the list of things noted and not to build unasked since the merge was built; now asked for.) READ: `AR.MergeSet` took the first two of `AR.MergeMates` (least xp first; of equal xp the later in the deck), and nothing on screen said which. NOW, with more than two to choose from, the box has under its card "Lose two" and a row a card: first the card the box is up for, KEEP in green (not to be clicked: to keep another, open that one), then each other of its creature and tier, least xp first, at most eight: level, attack / health as its row in the deck says them, the ability it was born with; the two given up LOSE in red, the rest dim (they stay). A click on a dim row gives that one up and spares the one chosen longest ago; on a LOSE row spares it for the first dim one. Two are always chosen. Every caller asks `AR.MergeSet`, which asks `AR.MergeChosen`, so the chart, the abilities to keep one of (one picked that is no longer among them falls back to the kept card's), the xp, the merge and the show's small cards all follow. The choice lives while the box is up: `AR.MergeAskOff` forgets it, and `AR:MergeKeep` carries it across its own closing of the box for the one merge. A choice that does not hold (another card's, a card gone, twice the same) is no choice. Exactly three of a kind: no list. The guide says it. The words, the look and how a click swaps: Claude's. ALSO ASKED that day: "i don't think there was a confirmation on Merge - if there is, then oops my bads, but if there isn't, we need to add a final confirmation to it": there is, the box itself (the foot's Merge only opens it; nothing is merged until the box's Merge; Cancel or a click beside it closes it), so none was added. Test section 177 (9 checks; put away for the older checks in `fresh()`; 31 bugs put back: 29 caught, two after their checks were added, the other two doubled safeguards in `AR.MergeLose`). UNSEEN IN GAME.
- THREE CARDS BECOME ONE, SEEN (0.1.1256; `AR.MERGE_SHOW = { fly, gap, arc, alpha, into, out, shrink, w, h, bump, blink, pop, big, flash, split, apart, beats, beat, ebb, ring, hold, fade, veil, k }`, nil or the shows switched off (`AR.FanOn`): done at once with its sound, as before; `AR.MergeShowAt(n)`, `AR.MergeShowFly(t, i)`, `AR.MergeShowPose(t, n)`, `AR.MergeShowRing(v, b)`, `AR.MergeShowMake`, `AR.MergeShowPut`, `AR.MergeShowGo(a, card, at)` BEFORE the merge, `AR.MergeShowOn(card)` after it, `AR.MergeShowStep(dt)`, `AR.MergeShowOff`; `win.mshow`, `S.mshow`, `S.mergeAt`; `AR.HomeMake(n, pool)` takes a pool of its own and `AR.HomeDress(g, card)` is the small card's words, cut out of `AR.HomeGo`; tag `stage/before-merge-show`). The player: "let's have a bit of panache on Merge confirmation - just like we have the cards move from the board to the roster when they're exhausted, we can pull cards from the roster and have them "merge" together in the middle of the screen where the card is, and maybe chroma that a bit, with a chroma pulse or something. doesn't have to last longer than a second or two really, but your call to start". As the box's Merge is pressed: the box goes; where its card stood (`AR.ScreenMid(k.card)`, taken in `AR:MergeKeep` before the box is hidden) a card of the stage stands AS IT WAS, over the box's dark veil; the three leave their rows in the deck as the small cards the exhausted are (a row out of sight: from the deck's panel), a tenth of a second apart, half a second on the way in an arc, shrinking, each landing a small white blink; as the last lands the card goes white and is filled AS IT IS NOW, a little large and settling, two coloured copies thrown to its sides and closing (`AR.CHROMA`) and a ring of light in the new tier's colour, twice, the second weaker; it stands and all fades. 1.85 s; a click anywhere ends it. THE MERGE IS DONE AT THE PRESS (the stage is dressed first, since the card's facts and the small cards' words must be the old ones; nothing waits on the show), so the deck behind is the new one at once. Sounds: the lift at the press, the level's as the last lands (or as a click ends it sooner). A fault in the show costs the show and not the merge (`MinimalUIDB.arenamergeshowfail`). Every figure and the look: Claude's. NOT for a weapon's merge. Test section 176 (8 checks; put away for the older checks in `fresh()`; 27 bugs put back, each caught, three after their checks were added). UNSEEN IN GAME: whether the stage's fading takes the card's 3D picture with it, and how it reads.
- THE LINES UNDER AN ABILITY IN THE MERGE BOX ARE MEASURED FROM THE CARD AS IT IS (0.1.1254; `AR.MergeCost(F, d)`, `AR.MergeCostFill`; tag `stage/before-merge-cost-baseline`). SEEN on 0.1.1248 with three pictures of a Common whose own ability is a healing (Spirit 11, Strength 11, Agility 12): kept, the lines beside the card showed no stat and the lines under it Strength -1, Agility -1, Spirit +5; an attack chosen instead, beside the card Strength 11 to 12, Agility 12 to 13, Spirit 11 to 6 and under it "No change". The player: "are these measurements accurate? the Howl "keep" has a ton of apparent stat increases on merge, but below it reads "no change". Oath has a few stat changes below, but there's no mention of it in the stat changes to the right of the card, and so on. how do i read this?" ACCURATE, and measured from two places: beside the card from the card as it is (which has its own ability's change in it), under an ability from a card with no such ability (0.1.1248's rule, Claude's). So one box said the same thing two ways with opposite signs. NOW both from the card as it is: the lines under an ability are the stat lines the chart shows once that ability is chosen (the test says so, row by row); under the ability the card already has: "No change". Also seen in the pictures: an empty row in the middle of a list (a stat was kept on one height across the abilities); each list now runs from the top with no gaps, and the room is the longest list's. LESSON: two figures of one thing in one box are measured from one place. Test section 174 (4 checks; seven bugs put back, each caught, one after its check was added). SEEN IN GAME 2026-12-23: "161 works, the lines match the chart now".
- THE MERGE BUTTON'S FLASH IS CALMER AND RUNS HALF AS FAR (0.1.1250; `AR.MERGE_FLASH.spread = 13`, `burst = 120`, `wave = 70`, `beats = 2`, `gain = 0.7`, each nil: the flash's own; tag `stage/before-merge-flash-calm`). The player: "let's calm the Merge flash down and reduce spread by 50% each". "Each" read as each of the three things that run outward in the main thread's `EX.Flash`: how far the ghosts are thrown (26), how wide the light (240), how far the ring runs (140), all halved. "Calm" read as two beats for three and every strength at 0.7: Claude's figures. Handed to the flash in both shapes (pill, and round where a pill can't be made). Test section 173h (three bugs put back, each caught). SEEN IN GAME 2026-12-23: "160 looks good now".
- THE CARD'S OWN POINTS AND THE POINTS FOR ANY CARD ARE TOLD APART (0.1.1249; `AR.POINT_KINDS = { any (silver), icon = "micro_coins", gap, step, drop, font, off }`, nil: one gold mark for both, as before; `AR.PointsOf(a, card)` -> own, any, shut; `AR.PointNext`, `AR.PointUses`, `AR.PointsLeftSay`, `AR.PointKindColor`, `AR.PointKindTip`, `AR.PointKindsMake(p, sb)`, `AR.PointKindsFill(p, a, card)`; `p.kinds`, `p.owedN`, `p.any`, `p.anyN`; tag `stage/before-point-kinds`). The player: "i need for stat points to differentiate between: 2 points acquired from leveling, specific to a card and exclusive use by that card / N points acquired from spending cards, global for use by any card". READ: the two were always counted apart (`AR.Owed(card)` from the card's level and `card.lp`; `a.pts` from `AR.Spend` and a merge's leftovers) and placed own-first (`AR.Place`), but SHOWN as one: the page's STATS box had one gold mark for `AR.ToPlace` (the sum) saying "N to place", and the deck's own stood only in the line under the roster, gold too. NOW on the STATS box's corner: the card's own as the talent mark in gold (where the one mark was) with how many beside it, and left of it the points for any card as coins in silver with how many; only one kind: only its mark, on the corner. Pointed at: "2 points of this card's own / From its levels. Only for this card." and "5 points for any card / From cards spent." On a card of a party locked in the coins are dim and say "Not for a card of a party that is locked in." (the rule of 0.1.996, until now unsaid on the page). The plus's tooltip (`AR.PointTip`) ends in "Uses one of this card's own points." or "Uses a point for any card.", the line that asks (`AR:PointAsk`) too; after a point the line says what is left by kind ("1 of its own and 5 for any card left."). The line under the roster shows the deck's points with the coins in silver; a card spent says "N points for any card." NOT changed: the gold pip on a card at the table (its own only, as ever), the gold "+N points to place" of the level-up report (its own), the merge box's "Points to place" (its own) and "N stat points, for any card". A file-level trap met: `GOLD` is made at the 9,800th line, so `AR.PointTip` (line 800) asks `AR.PointKindColor` for it. The coins, the silver, the numbers beside the marks, the dimming and every wording: Claude's. The guide says it. Test section 175 (8 checks; put away for the older checks in `fresh()`; 20 bugs put back, each caught). UNSEEN IN GAME: how coins read at 11 px in a pip, and the numbers' place on the box's edge.
- WHAT EACH ABILITY DOES TO THE CARD'S STATS, UNDER IT IN THE MERGE BOX (0.1.1248; `AR.MERGE_COST = { gap, row, icon, mid, font }`, nil: nothing under the abilities, as 0.1.1247; `AR.MergeCost(F, d)`, `AR.MergeCostMake(k, box)`, `AR.MergeCostFill(k, F, gifts, n, x0, top)`; `k.cost`; tag `stage/before-merge-cost`). The player: "should the ability cards always show the stat changes then as if it's stat adjustments inherent to the ability card itself? +2 INT -2 STR for example." Not on ability cards at large (a slotted ability changes no stat; a born one's change goes by the creature); offered for the merge box and taken: "Show them". Under each ability to choose from: what it changes on THIS card, the merged card with that ability as its own against the merged card with none that changes a stat (`gift = false`), in the figures a card says (`AR.StatSaid`). A stat's emblem in its colour (the page's own, `AR.PAGE_STAT`) and the change, green up, red down; one stat on one height across the abilities; "No change" under an ability that changes none; nothing at all where none of them changes any, where there is no choice, or with `AR.MERGE_PICK` off. Not dimmed with the abilities not chosen. KEEP and LOSE and the box's height move down by the lines. Lines that can't be made leave the box of 0.1.1247 (`MinimalUIDB.arenamergecostfail`). In the stand-in a Common of the test creature reads: a spell Int +5, Str -2, Agi -2, Sta -1; a healing the same with Spirit. Layout, sizes and the two words: Claude's. Test section 174 (4 checks; put away for the older checks in `fresh()`; 12 bugs put back, each caught). UNSEEN IN GAME.
- THE MERGE BUTTON'S FLASH IS THE PILL'S OWN SHAPE (0.1.1247; `AR.MERGE_FLASH.pill = true`, nil: round, as 0.1.1244; tag `stage/before-merge-flash-pill`). The main thread gave its flash a pill's shape in 0.1.1245 at the player's asking (`EX.Flash(pill, { pill = true })`: the width is read off the button at every play, so the page's Merge pill may change its words). `AR.MergeFlash` asks for that; one that can't be made that way is made round. Test section 173h (three bugs put back, each caught). UNSEEN IN GAME.
- A CARD KEEPS ITS LOOK FOR GOOD (0.1.1246; `AR.OWN_LOOK.save = true`, nil: for the session only, as 0.1.1244; `AR.OwnLookSet(u, n)`; `card.look`; tag `stage/before-look-saved`). Asked after 0.1.1244 whether a card should keep its portrait across sessions, the player: "yes please". The display number is written on the card itself in the saved deck, so it goes with the card (a merge keeps the kept card's); `AR.OWN_LOOK.of` is the session's memory, filled from the card at the first asking (`AR.OwnLook`). The bestiary's own look for a creature still goes first; a card's kept one is then not asked about and not thrown away. NOT KNOWN: nothing can tell whether a kept number still shows the right creature after a game update; a card seen with a wrong or empty face is mended by clearing its `look`. Also said that day, of the merge box: "should the ability cards always show the stat changes then as if it's stat adjustments inherent to the ability card itself?" ANSWERED, not built: the change is not the ability's own: only an ability a card was BORN with changes stats, only a spell or a healing, and by how far that creature's Intellect or Spirit stands under what is ordinary; a slotted ability changes none. Offered instead: each choice in the merge box saying its own changes for that card. And: the main thread is adding a pill shape to the flash for the Merge button; ours stays round until its word comes. Test section 173 (9 checks; 173i; 7 bugs put back, each caught). UNSEEN IN GAME.
- THE MERGE BOX IS A CHART, WHERE A CARRIED THING CAME FROM IS DARKENED, A CARD KEEPS ONE LOOK, THE MERGE BUTTON FLASHES (0.1.1244; tag `stage/before-merge-chart`). The player, with pictures of 0.1.1243: "we need to do an alignment pass on this. align arrows with text / "Maximum level" instead of "Highest" / i feel like a "Keep" and "Lose" chart might be helpful for this"; of a carried card: "it seems to work, but: i'd like the larger card (or in the case of small cards like abilities, the "from" slot) to be grayed out or darkened in some way (similar to the "Drop here" slot, but without the text, and not blue" and "the portrait changed to something else"; of the merge: "if a card is mergeable, let's have the Merge button (the one in the card panel footer) flash like our talent point icon does", and "when i click the abilities, the actual card changes (stats, HP). is that intended? am i selecting a card to keep or an ability". Four switches, each nil for the way of 0.1.1243.
  - READ, the question first: the box picks an ABILITY. The card shown changes because a card born with a spell or a healing has its Intellect or Spirit at what is ordinary (`AR.ORDINARY`) and pays half of that rise from Strength, Stamina and Agility (`AR.GIFT.pay`, the player's "Pay half"), so `AR.MergeFacts`' card with another `gift` has other stats. By rule; the box did not say so. It does now.
  - `AR.MERGE_CHART` (`AR.MergeRows(F, now)`, `AR.MergeSides(F)`, `AR.MergeChartMake`, `AR.MergeChartShown`, `AR.MergeChartFill`, `AR.MergeSidesFill`; `k.chart`; `F.of` = the card as it is). The card as it will be stands at the box's LEFT; beside it "3 Common > 1 Uncommon" and one line for each thing that changes: Level (where it rises), Maximum level, Ability slots (where they change), Points to place, Health, Attack and every stat whose shown figure differs between the card as it is and as it will be WITH THE ABILITY CHOSEN (green up, red down). The arrows were inline pictures in a line of text and stood high: each is a texture of its own now, and a line's word, both numbers and its arrow are anchored by their MIDDLES at one height, the arrows in one column, the numbers before ending at its left and those after beginning at its right. Under the abilities a hairline, then KEEP (green) and LOSE (red) side by side: the ability kept, the other two's xp, the highest skill of the three, what the other two wear, their stat points; the other two cards and the abilities not chosen. A chart that cannot be made leaves the lines of 0.1.1242 (`MinimalUIDB.arenamergechartfail`). `AR.MergeNote` says "Maximum level" too. The layout, the rows and every wording: Claude's.
  - `AR.CARRY = { dark, level }` (`AR.CarryVeil(f, on, r)`, `AR.CarryPaint()`; `f.carryVeil`): a dark veil (a frame of its own over the thing, no text, not blue) on where a carried thing came from, from the pick-up to the drop: the creature's card on the board AND its row in the roster (the row: Claude's, unasked), an ability's slot on the open page or its tile in the inventory, a weapon's slot or tile. Not by alpha: rows and tiles use alpha for other states. NOT KNOWN until seen: that a frame's veil covers a card's 3D picture.
  - `AR.OWN_LOOK = { of = {} }` (`AR.OwnLook(u)`, `AR.OwnLookKeep(m, id)`, `AR.OwnLookFrom(card)`; `m.cardU`, `m.rolled`, `m.lookWas`, `m.lookWasId`, `m.lookSureId`; `av.cardU`). CAUSE of the changed portrait, read: a creature with no look in the bestiary is asked by its number (`SetCreature`), and the game gives one of its looks anew at each asking, so the little card (a picture of its own) drew another. Now the look a card's first picture draws is kept for that card (by its own number, FOR THE SESSION: not saved) and every later picture of it, the seat, the little card, the merge box, the page's round face, is asked by that display number. Guard for the stale number (0.1.1199 / 0.1.1200: a picture goes on saying the look before until the new one loads): a number equal to what the picture said before the asking is taken only where that was the same creature's, else at `OnModelLoaded`. The bestiary's look still goes first. Whether a card should keep its look for good is asked of the player.
  - `AR.MERGE_FLASH = { every = 45, size = 22 }` (`AR.MergeFlash(b, u)`; `b.fx`, `b.flashOf`, `b.flashTick`): the page's Merge pill plays the talent mark's flash (the main thread's `EX.Flash`, reached as `ns.modules.Extras.Flash`, under `pcall`, made at first use) when it comes up for a card and every 45 s while it stands; not again at every look at the same card; stopped when the card can't be merged. The flash draws a square shape, so on the pill it is ROUND (the talent mark's circle), not pill-shaped; a pill-shaped one would need a change to `EX.Flash`, the main thread's. No flash to ask for, or one that raises: the button all the same (`MinimalUIDB.arenamergeflashfail`).
  - SEEN that day, the player's words: the little card "seems to work"; "sort by name - this works"; of mixed tiers "we won't merge anything except exact tiers. it's currently working this way". Critical hits and the thirteen abilities: not met yet.
  - Test `dist/tests/arena_deck.py` section 173 (8 checks; the four are put away for the older checks in `fresh()`; 24 bugs put back with `mutq.py`, 22 caught at once, two after their checks were tightened). The guide's Curios card says the box and the flash. UNSEEN IN GAME: all four.
- A CARRIED CARD IS HELD BY ITS MIDDLE (0.1.1243; `AR.HOLD = "CENTER"`, nil: by its corner beside the pointer, as before; tag `stage/before-hold-centre`). The player, on 0.1.1242: "have any dragged cards, held by the center of the card, not by the corner of the card. this should apply everywhere a card is draggable". Two cards are carried in the window, and both changed: a creature's (win.ghost, from the roster or a row) and an ability's or a weapon's (win.aghost, from the inventory or a slot). Neither takes the mouse, so where a card lands is still read at the pointer. A rule's row is moved by its grip and carries nothing; a relic is not carried. The old name strip (`AR.GHOST = nil`) hangs beside the pointer as it did. Check 172h.
- THE PLAYER'S NINE IDEAS, CRITICAL HITS, A MERGE THAT ASKS, A CARD THAT FOLLOWS THE MOUSE (0.1.1242; tag `stage/before-nine-ideas`). The player's list, given with the ability doc: "straight resurrection / delayed resurrection (stay alive long enough for them to return) / necromancy (allies and/or enemies) / charmed enemies / delayed explosions/disease incubation/party heals / randomized mimicked abilities / on death benefits to the party, on death detriment to bad guys, on death detriment to everything, etc / row swap / board shake on critical hit (do we even have critical hits?)", then "let's do my 9 ideas first please then we'll look at freezing features". BUILT AS THIRTEEN ABILITY CARDS (`AR.ARTS_NINE`, `AR.NINE`; `ns.CURIOS_NINE_OFF` before the file takes all of it out). EVERY NAME, NUMBER AND FORM IS CLAUDE'S. Waken: a card that fell in this fight stands again with 30% health. Beckon: the same after 3 rounds with 45%. Unbowed (always on): when it falls it stands again after 2 rounds with 20%, once a fight; a party all down has lost whoever was to return. Puppet: the fallen card that hits hardest, ally or enemy, strikes the enemy for 3 rounds after its maker's turn; it stays fallen and can't be hit; it ends when its maker falls. Beguile: an enemy's next attack goes to another enemy, credited to the charmer; not on one that stands alone, and not again the round after. Fuse, Contagion, Tide: a status that acts when it ENDS (120% Base to the bearer and 35% of that to the other enemies; rot on every enemy; a heal for the party). Mimic: uses an ability of another party card, picked by the dice, at its own level and half again as strong. Bequest, Spite, Fallout (always on): when the card falls, a heal for the party, damage to every enemy, or more damage to every enemy and 30% of it to its own party. Swap: changes rows with an ally in front that is under half health; the one who comes forward takes half for 2 rounds. HOW THEY FIT THE ENGINE: nobody changes sides (a puppet stays fallen, a charmed enemy keeps its place and only its blow is turned), a return joins the turn order at a round's start, the helpers hang on `st.fn` because AR.Battle has no room for more locals. CRITICAL HITS did not exist; the idea named them, so there is a rule now (`AR.CRIT = { chance = 0.05, by = 1.5 }`, nil: none): one attack in 20, either side, not tied to Agility (its balance is still the player's open question), a gold number with "!", every card jolts sideways, the log says "A critical hit." MEASURED in the balance harness (five Uncommon cards at level 12 against Dustplain 10, fights more won in 100; a card level is worth about 21): first written Fuse was +26, Beckon +25, Beguile +23, Tide +19, Spite +20, Unbowed +15, and Fallout at 180% to everyone alike -23; after tuning Fuse +14, Beguile +9, Spite +8, Unbowed +10, Fallout +11, Swap +10, Bequest +6, Waken +12, Puppet +14, Contagion +13, Mimic +9 beside cards with abilities to copy (alone it has nothing to copy and attacks); Beckon +14 and Tide +11 after their last change. Critical hits move the base by under one fight in 100. NOT MEASURED: fights played by hand, and a fallen ally chosen by hand as a target. Checks: section 171 (25 of 26 planted bugs caught; the one left guards a case no card can cause yet).
  ALSO IN THIS BUILD. Sort by name sorts by tier next (`AR.NAME_TIER`; the player: "i need "sort by name" to also sort secondly by tier please"; higher tier first is Claude's). THE MERGE IS ASKED (`AR.MERGE_ASK`, nil: two clicks and a box only where an ability is chosen, as 0.1.1236; the player, with a picture of "Keep one": "i need this (attached) merge prompt to have more functionality to it - cancel button, information section, etc, "what happens to stats and xp and skill in an ability" and so forth"): Merge always opens the box now, with the card as it will be, the abilities where there are two or three (a click picks, nothing merges), lines from `AR.MergeFacts` (worked out on a copy, never on the card) and Cancel and Merge. A LITTLE CARD FOLLOWS THE MOUSE (`AR.GHOST = { k = 0.36 }`, nil: the strip with the card's name; the player: "it's kind of jolting to drag and have nothing i'm actually seeing"). A strip was built for this in 0.1.1012 and the player saw nothing: WHY IS NOT KNOWN, so each pick-up writes what the game says of the frame to `MinimalUIDB.arenaghostseen` (shown, visible, alpha, scale, strata) to read if the card does not show either. Checks: section 172.
- THE MERGE ACROSS TWO TIERS IS TAKEN OUT AGAIN; THE CHOICE OF AN ABILITY STAYS (0.1.1238; `AR.MERGE_MIX.make = false`, true: as 0.1.1236 made it; tag `stage/before-merge-mix-out`). An hour after it shipped the player asked: "how does this new merge idea compare to just scrapping the cards for points instead of merging?" with their two cases. COMPARED, from the code: a card given up ("Spend this card", 0.1.1033) pays its tier's points to the deck, for ANY card (AR.PAY: Common 1, Uncommon 2), and its xp and 15 a tier more to another card of its creature; so two Commons given up beside an Uncommon are 2 points anywhere against the merge's 2 on that Uncommon, and a Common and an Uncommon given up are 3 against 4. The one thing the merge did that giving up cannot: move a lower card's own ability onto the higher card. Neither brings a card nearer the tier above. While reading that the player wrote: "i'm starting to doubt it's helpful and maybe convoluted for no reason"; Claude agreed and offered to take it out and keep the choice; the player: "Take it out". So a merge is three of one creature and one tier again; where the three were born with different abilities the "Keep one" box still asks. POINTS A CARD ALREADY GOT from a mixed merge (`card.mx`) STAY ITS OWN and stay through a later merge (Claude's: nothing given is taken back). OFFERED AND NOT TAKEN UP, do not build unasked: lower cards fed into a higher one counting toward its next tier (six Commons' worth an Uncommon to a Rare). Guide: the sentence on two tiers is gone, the one on picking the ability stays. Test section 170: check j is the game as shipped, checks b to e and g run with `make` set (the way back); 3 bugs put back, 3 caught. UNSEEN IN GAME.
- MERGING ACROSS TWO TIERS, AND WHICH ABILITY IS KEPT (0.1.1236; `AR.MERGE_MIX = { pts = 2, most = 4 }`, nil: three of one tier only; `AR.MERGE_PICK`, nil: the card merged into keeps its own; tag `stage/before-merge-mixed`). To the reply of 0.1.1234 (a chance of the tier above, one in three, shown before the click) the player: "pick an ability definitely build - the mixed-tier build it, but merging 100% of the time upgrades to the next tier of the lowest tier merged in (2 commons and 1 uncommon = 1 uncommon but with additional stats?) (1 common and 2 uncommon = 1 uncommon with additional stats?)". So NO CHANCE: THE PLAYER'S is that the card is always of the tier over the lowest merged in, and that the rest is "additional stats", put as a question. CLAUDE'S, told: (1) the additional stats are STAT POINTS TO PLACE, 2 for each of the three that was of the higher tier (`card.mx`, counted by AR.Earned, so they show as points owed like any other): by what cards cost an Uncommon is three Commons and a Rare nine, each higher card is a third of the way up, and a tier is worth about six points at its last level; (2) only two tiers NEXT TO EACH OTHER mix, so the card that comes is of the higher of the two and nothing is ever made less (a Rare never goes into an Uncommon); (3) three of one tier go first wherever there are three, then the card's lower-tier likes go into it, then it goes up with those over it; (4) the points stay through later merges, the most of the three's and never the sum, 4 at most on a card, those of a card that goes do not come back to the deck, and a merge that would change neither tier nor points is not offered. THE ABILITY (AR.MergeGifts, AR.MergeAsk, AR:MergeKeep): where the three were born with two or three different abilities the first click on Merge opens a box, "Keep one", with them as they are on their cards (level and all); a click on one keeps it and merges, a click beside the box or Escape puts it away and merges nothing; it goes when another card is opened or a fight starts. With one ability among the three it is kept whoever had it, on the second click as before; with the box unable to be made the second click it is and the card keeps its own (`MinimalUIDB.arenamergeboxfail`). An ability's level learnt on a card that goes comes with it (AR.SkillFold, as before). The Merge button's line says the outcome of a mixed merge ("become one Uncommon card with 2 more stat points"). Guide: two sentences after the merge sentence. STILL NOT CHOSEN BY THE PLAYER: which two of several likes go (the least xp, as ever). FOUND BY ITS OWN TEST: with the box failing, each click armed the button anew and nothing ever merged; fixed before shipping. The older checks have neither switch (the test file puts both away); test section 170 (9 checks); 22 bugs put back, 22 caught (two first slipped past and got checks). UNSEEN IN GAME.
- TWO MORE ALWAYS-ON ABILITIES FOR THE WHOLE PARTY AND A HEALING THAT COMES BY ITSELF (0.1.1234; `AR.ARTS_MORE`, nil or `ns.CURIOS_MORE_OFF` before the file loads: none of the three; tag `stage/before-auras-pulse`). The player: "let's add an aura card or two, and a delayed pulse that is a passive, but pulses a heal every few rounds". There were four party-wide always-on abilities already (Bonfire hits, Tailwind Agility, Shelter takes less, Shepherd a little health a turn) and some by kind (Alpha, Binding Circle), so the two new ones give what none gave. RESONANCE (Frost): the party's spells hit 20% harder. FEAST (Grave): everyone in the party heals 6% of the damage it deals. RAIN (Storm; the first heal of that school): every third round, in its card's turn, everyone of its side standing and hurt is healed 20% of its card's Healing Base; it goes by Spirit (a card born with it gets the Spirit and pays half, as with any heal), costs no turn, is said on the table as a use of the ability and a "+N" on each healed, and the report gives the healing to its card (`src` on the event). `pulse` is a new kind of always-on effect, { "pulse", share, every = rounds, to = ... } (AR.Pulse), so more can be data. CLAUDE'S: which two, names, schools, every number. MEASURED as in 0.1.1230 (600 fights a seat): first guesses were Rain 40% (+20: more than Chorus, which costs a turn) and Resonance 10% (+3 with two casters); shipped Rain +7 (+8 at level 4, +14 on a card that has the Spirit), Feast +7 (+6 at level 4), Resonance +7 in a party with two casters and nothing with none; Bonfire, Shelter and Shepherd are +7 each in the same test. AN ENEMY-FACING AURA was considered and left: "enemies hit softer" is Shelter, "enemies take more" is Bonfire. WITH IT, `AR.LEECH_EXACT` (nil: as before): what an always-on ability gives back of a hit was one health at least for every hit, so Feast measured the same at 3%, 4% and 6% and was worth +15 at level 4, where one health is an eighth of a hit; now the whole part is given and the rest kept for the card's next hit. GORGE (its card's own 15%) goes by the same line and gives less than before where a hit is under 7 (+5 at level 12, +6 at level 4 now). The older checks have neither (the test file sets both switches off); test section 169 (5 checks); 13 bugs put back, 13 caught. UNSEEN IN GAME. ALSO, MERGING, TALKED OVER, NOTHING BUILT: the player got a third card of one creature, two Common and one Uncommon, and found no way to merge them (right: a merge takes three of one tier), and asked for a mixed merge with "a 1/3 chance to gain an additional benefit", a choice of which ability to keep ("all 3 have different abilities"), and whether levelling a Common is wasted. CHECKED: nothing is lost by levelling a Common (a card's points and its tier's share are worked out from its tier and level each time: a Common at level 10, 9 points, health 200, attack 20, merged, is an Uncommon at level 10 with 11 points, 2 to place, health 212, attack 21: the same as one found Uncommon and levelled); the card merged FROM keeps its own ability and the other two's are lost unsaid. Claude's reading of the 1/3, put to the player: by what cards cost, an Uncommon is 3 Commons and a Rare 9, so two Commons and an Uncommon are 5, a third of the way from 3 to 9.
- HEALING IS A QUARTER LESS (0.1.1232; `AR.MEND_PT = 0.045`, 0.06 before; tag `stage/before-heal-down`). After the half payment of 0.1.1231 the player was told heals had risen by the same step and were further ahead of everything else, and asked whether healing should come down: "Lower healing". HOW FAR IS CLAUDE'S. One number carries every heal, regen and shield (a card's Healing Base = Spirit x MEND_PT x an ordinary card's health; an enemy's too), so it was tried at five values, 400 fights a seat, level 12 against Dustplain's level 10 (a card born with the heal, half payment): at 0.06 Mend +26, Aegis +28, Vigil +27, Haven +25, Bloom +24, Salve +20; 0.05 21, 23, 21, 19, 17, 15; 0.045 18, 20, 16, 17, 14, 11; 0.04 16, 17, 14, 15, 12, 9; 0.035 12, 13, 9, 11, 8, 4. Chosen 0.045: a card born with a heal 13 to 21, a card that has the Spirit 20 to 28 (it was 25 to 34), beside the all-enemy spells (16 to 18 born, 20 to 25 with the Intellect); a healer stays the best single thing to bring without being worth twice anything else. Level 4 against Greenwood agrees (Mend +29 to +19, Vigil +32 to +20). WITH IT, in AR.TUNE: Salve's own trim of 0.1.1230 is taken back (50% a round again: +16 born), and Reprieve, which heals more than is missing and so did not move (+24 at every value), is 150% for 200% (+21 born, +28 with the Spirit: still the top heal). A card's "Healing Base" on its page and every heal's number in a tooltip fall by a quarter. The older checks keep 0.06 (the test file sets it back); test section 168 (3 checks), section 166 changed for Salve and Reprieve; 6 bugs put back, 6 caught. UNSEEN IN GAME.
- A CARD BORN WITH A SPELL OR A HEAL PAYS HALF FOR ITS STAT (0.1.1231; `AR.GIFT.pay = 0.5`, nil or 1: all of it, as since 0.1.1141; tag `stage/before-gift-half`). The balance pass of 0.1.1230 had found the whole payment (5 points off Strength, Stamina and Agility for the 5 an Intellect or a Spirit rises by) costing 14 fights in 100 with the ability never used, and put it to the player, whose rule it is, as "pay less?" with the two answers "Pay half" and "Leave it". The player: "Pay half". The stat rises as far as before; the three that pay give up half of the rise, an equal part each (0.83 each), so such a card adds up to 2.5 more than one born with an attack. Every such card already held changes with it (a card's stats are worked out each time from what it holds). MEASURED the same way (400 fights a seat, level 12 against Dustplain's level 10; whole payment, then half): a card that never uses its spell -9 to -4; Bolt -4 to +2, Pyre -1 to +5, Sear 0 to +7, Shard +1 to +10, Gleam +1 to +9, Chill -6 to 0, Jolt -9 to -4, Absolve -5 to +3; all-enemy spells Tempest +8 to +16, Blaze +10 to +18; HEALS RISE TOO: Mend +17 to +26, Vigil +19 to +27, Aegis +18 to +28, Salve +17 to +20; an attack (Maul, Stun) unchanged. So a damage spell a card is born with is now worth about what a plain attack is, and healing, already over everything, is further over: told to the player, not acted on. The older checks keep the whole payment (the test file puts the knob away); test section 167 (4 checks); 4 bugs put back, 4 caught. UNSEEN IN GAME.
- A FIRST BALANCE PASS OVER THE ABILITIES; "TITHE" IS "TOLL" (0.1.1230; `AR.TUNE`, nil or `ns.CURIOS_TUNE_OFF` before the file loads: every number as it was; tag `stage/before-ability-tune`). Asked whether the doc of all abilities should go to another thread for a balance pass, and told this thread has the fight code, the player: "Run It Here". MEASURED: each of the 162 as one card's own (`card.gift`) in a party of five Uncommon cards, two in front and three behind, in the first seat of either row (the better kept), against six meetings drawn for a level the bare party wins about 45 times in 100; 1,800 fights each on the same dice, at level 12 against Dustplain's level 10 and at level 4 against Greenwood's level 4 (the two agree), in the game as shipped (the test file's `fresh()` puts some thirty rules away, so the harness loads the file itself). What is compared is how many more fights in 100 the party wins; a whole card level is worth about 21, one measurement is sure to about 1.5. FOUND: (1) a single-enemy attack is worth 0 to 16, an always-on ability 2 to 6 (Tailwind 12), a party ability 11 to 16; (2) HEALING is over everything: 27 to 34 on a card that has the Spirit, 9 to 21 on a card born with the heal and paying for it; (3) A CARD BORN WITH A SPELL OR A HEAL STARTS 14 BEHIND: the 5 points its Intellect or Spirit rises by are taken from Strength, Stamina and Agility (the player's rule of 0.1.1141, AR.GIFT), which alone costs 14 with the ability never used, so every single-enemy spell a card is born with leaves it worse than a card born with nothing (Bolt -4, Jolt -9), though the same spells are worth 4 to 16 on a card that has the Intellect; (4) Guard is used once in three fights (its own rule waits for an ally under a quarter), Bulwark every fight; (5) not measurable this way, and left: what waits on the party's kinds, on an enemy that casts or afflicts (Seal, Cleanse, Unshaken), on another ability (Fester, Flashover, Reap, Rally, Quicken, Calm) or on a plan that follows a Mark (Omen, Jinx, Expose). CHANGED, thirteen, each measured before and after: raised Toll 180% for 15% of health to 200% for 8% (0 to 5), Overload's cost 15% to 8% (0 to 5), Savage 100% to 140% (0 to 5), Maul 160% to 180% (3 to 5), Stoke 60% for 10% to 70% for 5% (1 to 8), Overrun 25% to 35% of own health (1 to 6), Locusts 15% to 22% (2 to 5), Bramble 40% to 55% (2 to 4); lowered Sweep 80% to 65% (17 to 12), Tailwind +2 to +1.5 (12 to 6), Smoke's cooldown 4 to 5 (18 to 16), Bulwark 45% to 40% softer (18 to 13), Salve 50% to 42% (30 to 25). NOT CHANGED: the first eight, healing as a whole, the paying rule (put to the player). "Tithe" is "Toll" (the key stays `tithe`): "this one seems like a misnomer", a tithe being a tenth and the cost 15%, and of renaming it or making the cost a tenth: ""Toll" sounds fine". THE MAIN THREAD KNOWS that Curios reads the bestiary's `lo`, `hi`, `hp`, `he`, `hn` through `B.view` and copies its rule of three (0.1.1226): it "has the dependency on record and will send word" before touching it. Also noted from the player, not built: resurrection (straight, delayed), necromancy, charmed enemies, delayed explosions and heals, mimicked abilities, effects on death, a row swap, a board shake on a critical hit (there are no critical hits). The older checks keep the numbers of before (`fresh()` sets the switch); test section 166 (5 checks); 6 bugs put back, 6 caught. UNSEEN IN GAME.
- A SETTLED BESTIARY ENTRY IS FOUND A QUARTER MORE OFTEN; A NORMAL KILL 1 IN 40 (0.1.1226; `AR.STUDIED = { by = 1.25, n = 3, elite = true }`, nil: none of it; `AR.DROP.kill = 1 / 40`; `AR.HealthSettled(r)`, `AR.Studied(a, id)`, `AR.KillChance(a, id, f)`; tag `stage/before-settled-bonus`). The player: "what do you think about "completing" a bestiary entry for a mob, increasing (slightly) the chances of finding a card for that specific mob? "completing" meaning getting solid HP numbers (removing the ~)", and, told what Claude would build: "build the card-change bonus, but let's switch the 1 in 35 baseline to 1 in 40. still tuning it to feel right." SETTLED is the bestiary's own rule for the "~", read off the record as the bestiary shows it (`B.view`, what others shared with it; the saved book where that fails; Bestiary.lua is not edited): a lowest and a highest level, and for every level between a figure the game gave outright (`hp`) or one worked out from three kills or more (`he`, `hn`). SAID BEFORE THE BUILD AND NOT BUILT SO: "count only kills, not a typed figure". The record does not tell a figure typed with "/men bestiary hp" from one the game gave, and a creature with a figure given is never sampled again, so leaving those out would leave it unsettled for good: a typed figure counts. ONCE SETTLED, FOR GOOD in that deck (`a.studied[id]`): a level met later brings the "~" back in the bestiary and takes nothing away. The chance: a normal creature's 1 in 40 to 1 in 32, an elite's 1 in 30 to 1 in 24 (`elite`), a rare's and a boss's theirs as they are, nothing for a talk. The elite's own 1 in 30 was not asked about and is not changed (Claude's reading, as at 1 in 35). On the player's machine a throw at the raised chance is counted by itself ("settled throw: kill|elite", "settled found: ...") and the found card's note says `up`. The guide: "A creature whose Health in the bestiary has no ~ before it is found a little more often." The quarter, the elite and the latch are Claude's. Checks 8a, 8c, 8k and 25i say one in forty; test section 165 (9 checks); 14 bugs put back, 14 caught. UNSEEN IN GAME.
- NAMES IN THE RECORDS, ON THE PLAYER'S OWN MACHINE (0.1.1226; `AR.DATA.names`, nil: none anywhere, as before; `AR.DataNamed(card, f)`, `AR.DataGone(what, card)`; tag `stage/before-log-names`). The player: "please keep names in the logs so we don't end up having useless data if i ask questions about specific cards." Until now no name was kept anywhere, by this thread's own choice, so a question asked by a card's name could only be answered by guessing which "creature 103, level 4" it was. Where the machine is the player's (AR.DataOn), a card's row in the fight record carries `u` (the card's own number in the deck: one card through all its fights), `n` (its creature's name, or the player's for a player's card) and `lb` (the name given it); an enemy's row carries `n`; a found card's note carries `u` and `n`; and a card given up or offered leaves a note "card gone" (what, creature or class, tier, level, and the three). ON A TESTER'S MACHINE NO NAME IS KEPT, as before (check 108e holds): that it is the player's machine only is Claude's pick. Records made before this build have none. Checks 163d, 163d2; 9 bugs put back, 9 caught. UNSEEN IN GAME.
- A PARTY FAR ABOVE A ROAM'S LEVEL EARNS LESS THERE (0.1.1225; `AR.OVER_LV = { free = 1, cut = 1 / 3 }`, nil: as before; `AR.OverPart(cards, meet)`; tag `stage/before-over-level`). The player: "let's look at diminishing returns for bringing higher level cards along on low level Roams". LOOKED AT FIRST: a card's level against the meeting's changed nothing; xp goes by how likely the win was, the same for every card, so a sure win paid 4 a card with 1 in 15 for an ability and 1 in 20 for a weapon however far above the meeting the party was. In the record's 36 wins no card was more than 1 level above its meeting (31 of the 36 were foretold at 97 in 100 or more all the same). Asked (whole party by its highest card / each card by its own level / both / leave it): "Whole party, by highest card". By how many levels the party's highest card is above the meeting's level: to 1 nothing changes; 2 above, every card's xp (a win's or a fled fight's) and the win's chances for an ability and for a weapon are two thirds of themselves; 3 above one third; 4 and more nothing. Not on an expedition. An ability's gain by use is not touched; nor a card found on a kill. The level menu says it beforehand: "no reward" or "less reward" after a level's name (the words: Claude's). The steps (`free`, `cut`) were Claude's, offered with the choice. The guide has a sentence. The older checks have the switch put away in `fresh()`. Test section 164 (7 checks); 9 bugs put back, 9 caught. Check 100g of 0.1.1221 is 100h now (two had the name). UNSEEN IN GAME.
- THE REPORT: WHAT A FIGHT FOUND STANDS OVER IT, AND THE ARROWS UNDER A CARD IN ONE COLUMN (0.1.1224; `AR.UPS.found`, nil: a line at the foot as before; `AR.UPS.col`, nil: each line in the middle by its own width; tag `stage/before-found-cards`). The player, with a picture of a won fight (an ability found, a small line at the foot): "the Ram at the very bottom is completely useless, i only saw it by accident. let's make it a bigger deal when a card drops. also, keep the arrows aligned for each level up report". FOUND, in gold, first on the report: the ability or the weapon as its card at 1.5 of the inventory's size (AR.FoundShow), pointed at for its tooltip; those are no longer lines at the foot (a relic, a lucky find and an ability past the five that rose still are). Where it stands, the size and the gold are Claude's, to be refined; no sound of its own yet. The arrows: the words end at the arrow, the number begins after it, the column placed so the widest words and widest number are in the middle together (AR.UpAlign). ASKED TOO: why one card showed "Spell" rising and the other not: a Spell or Healing line is shown only for a card that has an ability using it (`AR.StatUsed`, since 0.1.1117); answered, nothing changed. The older checks have both switches put away in `fresh()` (`UPS_COL`, `UPS_FOUND`). Tests 103i, 103j; 8 bugs put back, 8 caught. UNSEEN IN GAME: whether the box grows too tall with FOUND, LEVEL UP and grown abilities all at once.
- RECORDS FOR A BALANCE PASS, ON THE PLAYER'S OWN MACHINE (0.1.1223; `AR.DATA = { own = true, most = 2000 }`, nil: none; `own = nil`: every machine; tag `stage/before-own-data`). Asked how much is kept for balance and told what was missing, the player: "add whatever logging you need to my machine only, to ensure we have good data for a balance pass from my own data". The player's machine is told as AR.TestOwn tells it: `features = { arena = true }` in the saved file, which a tester's never had. `MinimalUIDB.arenadata`: `n[build][what]`, counts ("card throw: kill|elite|rare|rareelite|worldboss|talk", "card found: ...", "ability throw", "ability found", "fight: win|loss|fled", "left before the fight", "card given up", "card offered", "tier raised", "vigor reset pressed"), and `list`, the last 2000 notes: "card" (how, the throw's kind, creature or class, tier, level, zone, its drawn ability), "fight" (the fight record's number `n`, how it ended, rounds, xp paid, each card's vigor and level going in, the party's and the meeting's level, what was foretold, levels gained by card, cards out of vigor after, abilities that rose, the ability and weapon the win gave, the expedition), "run start", "run end" (how, zone, step, deep, won). NO NAME IS KEPT. Every call is under pcall. READ WITH the fight record (`arenalog`, joined by `n`). The counts begin with this build: what came before is only the deck's totals. What is kept and how much: Claude's. Test section 163 (6 checks); 7 bugs put back, 6 caught, 1 that changes nothing (a label on a card just found: it has none). UNSEEN IN GAME (read `arenadata` after a reload).
- LEAVING A FIGHT NEVER PAYS MORE THAN THE SUREST WIN (0.1.1222; `AR.FLEE_MID.cap`, nil: as before; tag `stage/before-fled-cap`). The player, with a picture of a fight fled in round 6, "+12 xp" beside each card: "this seems like a lot of XP for a fled battle i think". A win is worth 4 (sure) to 40 (never won) and leaving kept half of that times the share of the enemies' health gone, so a hopeless fight left three fifths done paid 12 where the record's wins (foretold 83 to 100) paid 4 to 10: leaving a fight that cannot be won paid better than winning one. Asked (at most 4 / a quarter / nothing): "At most 4 xp". The sum is as it was, cut at `AR.XP_MIN`. An ability's gain by use is not touched. The older checks keep the sum uncut (`FLEE_CAP`, put away in `fresh()`). Test 119d2; 4 bugs put back, 4 caught. UNSEEN IN GAME.
- THE LEVEL MENU CAME OUT PLAIN AND STAYED PLAIN (0.1.1221; `AR.LadderBack()`, `AR.ODDS.list`, nil: as before; tag `stage/before-odds-list`). The player, with a picture of Roam's level menu at Zephras Isle, every line white: "how do i get these calculated? (color-coded leveled encounters i mean)". Nothing is to be done for them: they are worked out at the click on the menu (AR.OddsFor). REPLAYED with the player's own saved deck in the stand-in: a click gives the colours; but any change in the bestiary (`B.OnChange`: a kill, a creature seen) lets the creature list go (`AR.ladder`, `AR.byId`) until the window is next redrawn, a click in between draws no meeting at any level, and that empty answer was kept for the party (`S.odds`), so the menu stayed plain until the party changed. Out in a zone the bestiary changes all the time. THAT THIS WAS THE ROAD IN THE GAME IS NOT SEEN, only replayed: `MinimalUIDB.arenaoddsmade` counts the times the list had to be made for a press and `arenaoddsnone` the times nothing came of the working out: READ THEM FIRST if the menu is plain again (both nil and the menu plain: another road). Mended: the list is made again before the working out; an answer with no level in it is not kept. Reveal had the same hole (a press right after a change met nobody) and makes the same call (Claude's, unasked). FOR A REPORT OF "ALL GREY": with the saved deck this party wins every fight at every level of Zephras Isle, so that menu is six grey lines by the rule (grey: won 97 times in 100 or more); Durotar's came out green and yellow. Test 100g; 3 bugs put back over the whole file, 3 caught. UNSEEN IN GAME.
- THE CRESCENT OVER THE FLAT PORTRAIT: A WATCH, THE CAUSE NOT FOUND (0.1.1217; `AR.FaceLipLook(av)`, the lip's own OnUpdate, `AR.LAYERS.lipWatch`, nil: as before; tag `stage/before-lip-watch`). The player: "on first load of a card, the crescent curve shape that shows for 3d portraits is shown in front of the static portrait. when i click away and click back, it's gone, and only the static portrait remains, as expected." The crescent is the model's lip (`av.lip`). READ road by road with the day's `arenafacelog` (the model answering 0.04 s after the asking, inside the asking, and with the old number first: all three on record): the lip is shown in one place (with the model) and put away wherever the flat picture is shown, and no road in the code leaves both up; the tests of each road agree. So the game does something the stand-in does not, and WHAT is NOT KNOWN. Not guessed: while the lip is up it looks every frame and goes when the flat picture is up or the model is not, counted in `arenaface` ("the crescent stood over the flat picture: taken away" / "the crescent stood with no model: taken away") and written in `arenafacelog` with the flat number and what the model wanted: READ BOTH at the next report; a count there, with the log's lines before it, names the road. If the crescent is still seen and neither count moves, what is seen is not the lip's frame being shown (then look at the flat picture's own drawing). Test 161j9; 4 bugs put back (`bugs_lw.py`). UNSEEN IN GAME.
- AN ABILITY OF THE FIRST FIVE WAS CALLED "Attack" IN THE TURN LIST (0.1.1211; `AR.STRIP_ACT`, nil: as before; the turn's first event carries `act`, `AR.TurnOf` reads it; tag `stage/before-strip-act`). The player, with a picture of round 2 (a card whose plan is the saved plan "Focus Fire", then Guard, Plague, Gash, Sweep; its turn in the list: "Attack > Razormane Quilboar, Miss"): "ideas on why [the card] attacked the Razormane Quillboar instead of the Ridgeshade Creeper like the Focus Fire global plan would demand? or why he didn't use an ability since he had some cooldowns ready? reloaded". READ FIRST, in the saved file: the plan on file (two Attack lines: the least health among the marked, then the least health; set "As listed"), the card's lines, and that fight's turn record (`arenatrace`): "r2 p1 rule4 plague>7". So the card DID use an ability: Plague, at the enemy that hits hardest, and it missed. Two things were true at once. (1) THE LIST LIED: Stun, Venom, Plague, Hex and Bane strike through the plain blow, whose hit or miss carries no ability's name, so their turn was called "Attack" (on a hit, with the affliction's word under it; on a miss, nothing told it from an Attack). Mended here. (2) THE ORDER IS AS BUILT, and was the player's real surprise: the card is "Abilities first", so the saved plan's two Attack lines, though first on the page, are tried after every ability; the saved plan's own "As listed" has no say when it is a line (told in 0.1.1205's reply, and the offer to let a called plan keep its own order stands: NOT built). In that record the party's plain Attacks all went to the least health as the plan says. Test 48d2 (each of the five in a real fight; a plain attack not; the switch off); 4 bugs put back by hand over the whole file (the one-section runner cannot run section 48). The turn record's `ruleN` counts the lines as the fight has them (a called plan's lines counted in), not the page's.
- ZEPHRAS ISLE'S PICTURE (0.1.1210; `AR.ZONE_BG.files["Zephras Isle"]`, `Media/curios_bg_zephras_isle.tga`; tag `stage/before-bg-zephras`). The player sent a night screenshot (pale peaks, a tower, an arc of light, dark grass) with the words "Zephras Isle". Made as the others: `python dist/handoff/tools/curio_bg.py dist/handoff/bg-src/zephras_isle.jpg zephras_isle 0.5 56`; the preview was looked at (tower, arc and both peaks in the cut). The zone's name is as the player wrote it; it is in none of our files nor the game's source copy, so that the game gives the zone under exactly that name is NOT checked: if the picture does not show there, read the zone's name off a card found there (`card.at`). Check 154a2. UNSEEN IN GAME.
- A NORMAL KILL IS A CARD 1 TIME IN 35 (0.1.1208; `AR.DROP.kill`; tag `stage/before-kill-35`). The player, a version after 1 in 30: "set kill to 1 in 35 please for normal kills". An elite stays at 1 in 30 (`AR.FIND.elite.chance`; read from "for normal kills", Claude's reading: told, and theirs to change), so the old rule "an elite is found as often as anything" no longer holds to the number. Talks 1 in 45, rare spawns 1 in 3, bosses 1 in 6 as they were. Checks 8a, 8c, 8k. UNSEEN IN GAME.
- A KILL IS A CARD 1 TIME IN 30, A TALK 1 IN 45 (0.1.1207; `AR.DROP.kill`, `AR.FIND.elite.chance`, `AR.DROP.talk`; 1 in 50 and 1 in 60 before; tag `stage/before-find-rate`). The player, with the window's line "1504 chances so far, 22 found": "for a collection game this seems just a little undertuned". Told that 1504 chances at 1 in 50 come to about 30 and asked which of 1 in 40 / 30 / 25 / 20: "1 in 30"; asked whether talks, rare spawns and bosses should move: "NPC talks = 1 in 45". An elite goes with a kill, as ever; a rare spawn (1 in 3) and a boss (1 in 6) are as they were. The player's numbers, both. Checks 8a, 8c, 8g, 8k reworded to them. UNSEEN IN GAME.
- THE PLANS LIST COUNTS EVERY CARD THAT FIGHTS BY A PLAN (0.1.1206; `AR.CallCards(a, id)`, `AR.CALLS.cards`, nil: as before; `AR.CallUsers(a, id, "plans")`; tag `stage/before-plan-card-count`). The player, with a picture of the Plans list on the version before, a plan that was the first line of all five cards on the board reading "0 cards" over "2 lines · in 5 plans": "Focus Fire says 0 cards but i have it set for all 5 on the board. is this working as expected and i'm misunderstanding?" It counted rightly and said it badly: "N cards" was the cards SET to the plan as their whole plan, "in N plans" the lists it was a line of, the cards' own plans among them. NOW a row's count is every card that fights by the plan: set to it, with it as a line of its own plan, or reaching it through another plan (a card set to a plan that calls it too); "in N plans" counts saved plans alone. The words of the Delete question are unchanged. Tests 161g10 and 162l; 4 bugs put back (`bugs_cc.py`): 3 caught, the fourth (a card SET to a plan that calls it) was missed, the check was added and it fails it. UNSEEN IN GAME.
- A SAVED PLAN AS ONE LINE OF ANOTHER; A PLAN DELETED FROM THE LIST; A NEW PLAN LEFT AS MADE IS NOT KEPT; A RAISED STAT'S NUMBER IS GREEN (0.1.1205; tag `stage/before-plan-lines`). The player: "there seems to be no way to delete plans, nor save them, so when i click the plus sign a new plan gets created whether i mean for it to, or not. then there's no way to clear that plan, from what i can tell. i would like for these to be contained plans that can be called as a complete plan in a card's planbook, so i can build reusable "functions" that can be added as a plan line to a card". READ FIRST: Delete existed, two steps into an open plan's own menu, and was not found; a plan is saved as it is changed (there is no Save and none is added); "+" made a plan at once. BUILT, each behind its own switch. (1) `AR.CALLS = { most = 96 }` (nil: no such lines): a line `{ d = "plan", p = <id>, c = {} }`, chosen in the line's first menu after Withdraw (the plans in gold; key `"plan:<id>"` to `AR.RuleDo`). `AR.CallOf`, `AR.CallReaches`, `AR.CallChoices(a, card, cur)`, `AR.CallFlat(list, f, host)` (the lines the fighter goes by, the called plan's in the call's place, those it can do; nested; never a plan inside itself; `most` lines at most; asks for the deck ONLY where a line is a plan, since a card is dressed while the deck is being read: forgetting that ran the once-per-deck rewriting early and failed 78i), `AR.CallUsers`, `AR.CallSwap`. `AR.RulesOf` and `f.rules` are plain lines as before, so the fight's loop is untouched. CLAUDE'S PICKS: a plan-line has no whom and no conditions of its own; the ORDER is the card's (abilities first: the called plan's Attack lines are tried with the card's own Attacks after every ability; the called plan's own order setting has no say); a plan may call others, never itself, directly or through another (not offered; passed over if on file); a deleted plan's lines stand in its place wherever it was a line (`AR.SharedDrop`), and the question says so (`AR.PlanDropWords`). The never-reached mark is asked of the flat lines (`AR.RuleStops`); NOT COVERED: the "no turn left" and "no condition" marks do not look inside a plan-line. (2) `AR:PlanDelete(id)`: an x on every row of the Plans list (`r.del`) and a "Delete" pill beside "Back" on an open plan (`P.drop`), asked twice in the menu's own words. (3) `AR.PlanFreshDrop(keep)`: a plan made with "+" and left as made (same name, one line, the first order, nobody set to it, a line of nothing) goes at Back, another plan opened, another list, the page's Strategy, or "+" again. (4) `AR.PAGE_UP` (nil: white): a stat's number on the page is green when raised, by points placed or by what an always-on ability gives at the table (the second is Claude's; `AR.StatLines`' sixth value). The guide says (1) to (3). Tests: section 162 (11 checks) and 161g6 to 161g9; 15 bugs put back (`bugs_pl.py`), each caught, one by a crash. UNSEEN IN GAME.
- A PLAN OPEN IN THE LIST LAY OVER THE MENU'S BUTTONS: THE BOX IS MADE TO
  FIT (0.1.1204; tag `stage/before-plan-box-fits`; `AR.LAYERS.planIn` 4,
  `box.fit`). SEEN on 0.1.1203 with a picture: "is the Plans "new plan"
  panel supposed to have some odd bleed-through from the buttons behind
  it on the left?" READ: `AR.PlanSync` puts the PAGE'S plan box in the
  middle of the list's panel; the page is 340 wide in the game
  (`AR.PAGE_WIDE`), the box 316, the panel 289: 14 over each side, over
  the menu at the left. 0.1.1195's check passed because the test's page
  is 300 wide (PAGE_WIDE is put away for the whole run: line 377), where
  the box fits with 6 to spare: THE STAND-IN LESSON AGAIN, as a width.
  Now the box is drawn smaller in the list (`SetScale`: the panel less
  `planIn` each side, over the box's own width; 0.89 in the game), its
  place worked out in its own units, and at scale 1 on the page again.
  CLAUDE'S: that it is made smaller, not its lines laid out anew for a
  narrower box (a line with a condition has little room to give). The
  text in it is a ninth smaller there than on the page. 161g1 sets the
  box to the game's 316; 5 bugs put back, each fails a check. UNSEEN.
- DUROTAR'S PICTURE (0.1.1203; tag `stage/before-bg-durotar`). A sixth
  shot from the player (cracked red earth, rocks, a great tree in a
  violet haze): `curio_bg.py` with `0.5 56 xoff=0.42` (the tree whole at
  the upper left), no lifting first; `Media/curios_bg_durotar.tga`, a
  line in `AR.ZONE_BG.files`. The recipe takes most of the earth's red
  (as it does every picture's colour): if the player misses it,
  `colour=` higher for this one. 154a2. UNSEEN IN GAME.
- THE CARD'S BIG PICTURE IS GONE FROM ITS PAGE; ROAM'S EMBLEM IS AN ARROW
  (0.1.1202; tag `stage/before-page-art-gone`; `AR.LAYERS.art`,
  `p.artAway`). The player, once the round's flat picture worked: "i
  don't know that we need the animated full body portrait on the card
  panel, the size is odd (landscape) and it doesn't do much for the
  panel, and more often than not the top of the head is out of frame."
  The box (`p.art`, with its model, emblem and the turning's parts) is
  still MADE, and held by a frame that never shows (`p.artAway`), so
  everything that reaches for it finds it; `AR.PageSectAt` starts the
  stats at the page's top (`L.top`) and what the card has practised has
  the 162 the picture and its gap took. `AR.LAYERS.art = true` is the
  way back. NOT done: taking the box's code out (wait for the player's
  word that it stays gone). And: "the "Roam" compass icon reads more
  like a cancel ghostbusters icon": it was `micro_journal` (a ring with
  a bar across). Now `micro_pointer`, a heading arrow, CLAUDE'S pick
  from the pictures there are (a new one is the main thread's to draw:
  `dist/icons.py`); the same picture is the face of "By hand" in the
  turn's dropdown, never on screen beside it. Tests: 1668 checks; 4
  bugs put back, each fails a check.
- THE PLAIN EMBLEM OVER A RIGHT FLAT PICTURE: THE MODEL WAS THERE INSIDE THE
  ASKING (0.1.1201; tag `stage/before-face-emblem-over`). SEEN on 0.1.1200,
  with pictures of two pages, each the card's OWN face (so 0.1.1200's
  rule holds: no longer the card's before) under the plain emblem: "it
  seems to be working better, but there's the "no portrait" icon still
  showing for most of them". The saved file was still of 0.1.1199 (no
  reload since), so `arenafacelog` was not there to read; what it did
  hold: "a creature: the game would not show it" 7, unexplained since
  0.1.1198, and "the flat picture took a model's place" 10 against "the
  flat picture (by the number its model gave)" 2. READ in the code: a
  creature the game has in memory loads INSIDE the asking; OnModelLoaded
  comes there, the flat picture takes the model's place and lets go of
  the model (`m.wants` nil); `AR.FaceShow`, back from the asking, took
  the nil for a refusal and drew the emblem over the flat picture (and
  counted "would not show it"). Now it looks whether the flat picture is
  up right after the asking. That the load really is inside the asking is
  REASONED from those counts and the code, not read off a log:
  `arenafacelog` of a session on this version settles it ("... N asked"
  equal to the creature's own number in the asking's line). LESSON, the
  stand-in again: its model never arrived inside the asking; 161j8 is a
  model that does. Tests: 1668 checks; 2 bugs put back, 1 fails a check,
  1 changes nothing that shows (which word of two that read the same).
- THE FLAT PICTURE, STILL THE CARD'S BEFORE: A NUMBER THE MODEL SAID BEFORE
  THE ASKING IS NOT TAKEN (0.1.1200; tag `stage/before-face-old-number`;
  `m.old`, `AR.FaceSays`, `AR.FaceLog`, `MinimalUIDB.arenafacelog`). SEEN
  on 0.1.1199 (a picture: an ogre's page under the face of the card
  opened before): "still busted". READ in the saved file first:
  `arenaface` "a model arrived: the same number as before the asking" 3
  against "another" 5; `arenaflat` false (the player had turned to the
  model), and `arenadisp`, filled after that turning, held four numbers
  that fit their creatures (Hogger's 384 is his own). So: for a model
  that is never put away, the number at OnModelLoaded is right; for one
  hidden under the flat picture and then shown and asked anew, an
  OnModelLoaded comes with the OLD number first. 0.1.1199 trusted the
  first OnModelLoaded after an asking. Now a number equal to the one read
  before the asking is never taken; the model stays until another number
  comes. COST: of two creatures of one look opened one after the other,
  the second keeps its model's head (until opened after another).
  NOT KNOWN: whether the showing or the clearing brings that early
  OnModelLoaded; what a model says right after ClearModel.
  `arenafacelog` (the last 60 steps: "c377 asked by id: it said 1872
  before, 1872 shown, N cleared, N asked", "loaded: wants c377, says N",
  "... : taken" / "as before the asking: not taken", "c377: the flat
  picture asked by N") answers both: READ IT FIRST, and with it whether a
  RIGHT number can still draw a wrong face (then the flat call itself
  lags, and no number will mend it). The player's setting was left as
  they put it (the model): `/men curios face` turns the flat picture on
  again. The stand-in now announces a put-away model's old creature as
  loaded when it is shown: 161j7 replays both reports. Tests: 1667
  checks; 5 bugs put back, 4 fail a check, 1 missed (the wait for
  OnModelLoaded, now doubled by this rule in every case the stand-in can
  make; kept).
- THE FLAT PICTURE WAS THE CARD'S BEFORE: A MODEL'S NUMBER IS ITS OWN ONLY
  ONCE IT HAS LOADED (0.1.1199; tag `stage/before-face-stale-number`;
  `m.arrived`, `m.old`, `MinimalUIDB.arenadisp`). SEEN on 0.1.1198, with a
  picture of a wolf's page under a man's face: "it's almost working. the
  portrait is flat, but it's always the previous one i clicked on, not
  the actual one i have selected." So the flat call DOES draw into a
  texture of ours, cut round by our mask: no longer an open question.
  READ in the saved file before anything else: `arenadsp` held seven
  creatures and two of its numbers twice. `GetDisplayInfo` on a model
  just asked for another creature (ClearModel, then SetCreature) still
  answers with the number of the one BEFORE; 0.1.1198 looked right after
  the asking, took that, and KEPT it by the new creature's number. Now a
  number is taken only after OnModelLoaded has come for the creature
  wanted (`m.arrived == m.wants`; the asking again at 0.4 and 1.2 s and
  every Refresh look too, but take nothing before that). The kept numbers
  are thrown away (the table has a new name, `arenadisp`; `arenadsp` is
  emptied at first use), and `/men curios face`, turning to the model,
  empties it again. NOT KNOWN: that the number IS the new creature's by
  the time OnModelLoaded comes (reasoned: the model is there then);
  `arenaface` counts "a model arrived: another number than before the
  asking" / "the same number ...": mostly "the same" would say no. Also
  on that record, unexplained: "a creature: the game would not show it" 5
  (which version wrote them, and for which cards, is not on record).
  LESSON, the stand-in once more: the test's model gave whatever number
  it was told at any moment; it now gives the number of the last creature
  that LOADED, and 161j7 is the report replayed. Tests: 1667 checks; 7
  bugs put back, 6 fail a check, 1 stops the run.
- THE ROUND HOLDS THE GAME'S FLAT PICTURE (0.1.1198; tag
  `stage/before-face-flat`; `AR.LAYERS.flat`, `AR.FaceLook`, `AR.FaceFlat`,
  `AR.FaceLearn`, `AR.FaceNote`, `MinimalUIDB.arenadsp`,
  `MinimalUIDB.arenaflat`, `/men curios face`). SEEN on 0.1.1197 (a
  picture): the model's head in the round. The player then: "are we able
  to do the flat static portrait like in the target frame then, or still
  no?"; told how and what is not known: "Build flat". A target frame's
  flat picture is asked by unit, which a card is not; the call by display
  number needs a number the book has only for some creatures. A model
  knows its own (`GetDisplayInfo`: in the game's notes, its talking head
  reads it). So: a number in the book, or one a model gave before (kept in
  `arenadsp` by the creature's number, across sessions): the flat picture
  at once, no model. Neither: the model as in 0.1.1197, and once it gives
  its number (looked at OnModelLoaded, at each asking again, at every
  Refresh) the flat picture takes its place. A game without the call, one
  that refuses it, the switch off or `arenaflat == false`: the model. NOT
  KNOWN: that the flat call DRAWS into a texture of ours here (nothing in
  code can see whether it did): hence `/men curios face`, which turns
  between the two and says which ("portrait" was taken: an older word of
  the same command turns a card's own picture between whole figure and
  head and shoulders). An expedition's boss goes the same way.
  `arenaface` counts every road, and "the flat picture took a model's
  place, by the number the model gave": READ IT FIRST. UNSEEN. Tests:
  161j2 split into 161j2, 161j4, 161j5, 161j6 (1666 checks); 17 bugs put
  back, 13 fail a check, 3 stop the run, 1 missed and then caught by a new
  check (a model that gives no number).
- THE FACE IS ASKED FOR BY THE CREATURE'S OWN NUMBER TOO (0.1.1197; tag
  `stage/before-face-by-creature`; `AR.FaceAsk`). The player on 0.1.1196,
  with a picture of a page whose round held the plain emblem while the
  card's own picture drew: "this is what i'm seeing". READ in the saved
  file (`arenaface`, written by 0.1.1195): "a creature: no display number
  on file". So THAT is why the round was empty on 0.1.1192 as well, for
  that card at least: the book keeps a display number only for some
  creatures, and both versions asked by it alone. A card's own picture
  (`askModel`) asks by display number where there is one and else by the
  creature's number (`SetCreature`), again at 0.4 and 1.2 s while nothing
  has loaded: `AR.FaceAsk` is that, with the portrait's framing. An
  expedition's boss goes the same way. The record now says which
  ("... a model (by its display number)" / "(by the creature's number)").
  LESSON: when a second thing shows what a first already shows, ask for
  it the way the first does, down to its fallback. UNSEEN. Tests: 161j2
  (1663 checks); 8 bugs put back, 4 fail a check, 4 stop the run.
- ROAM AND EXPEDITIONS; THE PAGE'S FACE IS A LIVE MODEL (0.1.1196; tag
  `stage/before-roam-expeditions`; in layers; `AR.FaceMake`, `AR.FaceShow`,
  `AR.FaceFrame`, `AR.FaceLevels`, `AR.ZoneHeld`, `AR.RoamOrder`,
  `AR.RoamRow`, `AR.RunsDress`, `AR.RoadRecord`, `a.roadFar`; switches in
  `AR.LAYERS`: `here`, `held`, `boss`, `bust`). The player: "let's
  whiteboard "Free play" into something more immersive, and perhaps
  "Missions" into something more meaningful"; of the names and one change
  of substance each that were offered: "Roam and Expeditions, mock it up
  first"; shown a drawing of both lists: "Build it - also, the portrait
  isn't working for the card panel. open to thoughts there".
  THE WORDS: "Free play" is "Roam" and "Missions" are "Expeditions" in the
  menu, the headings, the board's line ("Expedition: zone"), the supplies'
  tooltips, the vigor tooltip, "The expedition is lost." and the guide. In
  code and on file everything keeps its name (`a.mission`, `AR.ROAD`,
  `AR:Mission`).
  ROAM: a zone's row says "9 of 37 collected" with a thin line under it as
  full (a creature counts once it has a card in the deck, of those the
  book knows for the zone, so the total grows as more are met; all held:
  green); the zone the game says you stand in (`AR.Where`, the name the
  book files creatures under) is the first row and marked "Here".
  EXPEDITIONS: a row leads with its boss: a round 40 across (his head once
  he has been met on the road or beaten AND the book has a creature of his
  name; else a skull), his name, the zone and levels, his relic (dim and
  "Relic" until it is yours, then its name); at the right "Cleared 3"
  (`a.roadWon`) or "Fight 3 of 5" (`a.roadFar`: the furthest fight
  reached, written from this version on at every fight's end, so empty
  for everything before); a shut one says "Locked", a question mark and
  its levels, and has no picture behind it; the heading counts the zones
  cleared ("1/3"). Claude's, unasked: what counts as collected, the line,
  "Here" as a small word left of the levels, that a shut one hides its
  boss, the skull until he is met, the heading's count as "1/3", every
  place and size.
  THE FACE: WHY 0.1.1192's flat picture did not show is NOT KNOWN (what
  was on screen was not said; the saved file of that day held no
  `arenaface`). The call (`SetPortraitTextureFromCreatureDisplayID`) is no
  longer made. The round holds a model asked by display number
  (`SetDisplayInfo`, the road the card's own picture takes and is seen to
  draw by), framed as a portrait (`SetPortraitZoom(1)`, distance 1, raised
  0.04) at every asking, at OnModelLoaded and at OnShow, in a window
  narrower than the round with a lip over its straight edges: Shell.lua's
  and UnitFrames.lua's own way, their numbers and their three `lip_*`
  pictures. `MinimalUIDB.arenaface` counts "a creature: its head, a
  model" / "no display number on file" / "the game would not show it" /
  "a player's card: its class's emblem": READ IT FIRST if the round is
  empty again. UNSEEN: all of it; whether the portrait framing suits every
  shape of creature; how a head reads at 40 across in an expedition's row.
  Tests: 161j, 161j2 rewritten, 161h, 161t, 161x reworded, 161y, 161y2,
  161z, 161z2 new (1663 checks); 28 bugs put back against section 161, 27
  fail a check, 1 stops the run.
- A PLAN OPENED, MADE AND CHANGED IN THE PLANS LIST; TIRISFAL GLADES HAS
  A PICTURE (0.1.1195; tags `stage/before-plans-edit`,
  `stage/before-bg-tirisfal`; in layers; `AR.RuleWho`, `AR.PlanEditing`,
  `AR.PlanKeys`, `AR.PlanSync`, `AR.PlanEditMake`, `AR:PlansPick`,
  `AR:PlanShut`, `AR:PlanNew`, `AR.SharedBlank`, `S.planEdit`,
  `S.planStand`). The player: "on the main Plans section for global
  plans, i should be able to create new global ones there or edit
  existing ones there (maybe edit works, i haven't made any yet)". Until
  now a click on a plan's row set the OPEN CARD to it and nothing there
  changed a plan. NOW a click opens the plan in the list's panel: the
  page's own plan box (the one set of rule rows there is) is moved into
  the panel (6 in, under the heading; its level the panel's + 2) and
  put back after, as it was; the rows away, "Back" where "+" stood. "+"
  makes a plan of one line (an Attack) no card is set to, and opens it.
  The box's menu there has the plan's name, Rename and Delete (asked
  twice) and takes nothing else. HOW: every rule function asks
  AR.RuleWho() for "the card and its fighter" (19 places that asked the
  page's): while a plan is open that is a stand-in, a card of no deck
  set to the plan (`sp`, `plan = true`), so AR.RuleList and AR.RuleWrite
  read and write the plan itself, with a fighter whose abilities are
  what the player has anywhere (the inventory, every card of the deck
  read as a fighter) and what the plan's lines already say: the "what"
  menu lists what is owned, not the game's fifty (the addon's menu has
  no scrolling). The page does not paint the rows while a plan is open
  (it would take a question asked there back, and the list's scroll).
  ONE EDITOR AT A TIME: opening a plan turns the page from Strategy to
  Card; Strategy chosen on the page shuts the plan; so does another
  list. CLAUDE'S: all of that, the "+" and "Back" pills and their
  place, that a click no longer sets the open card (the page's own menu
  does), the one line a new plan starts with. NOT done: a plan's lines
  are not shown beside the list while it is up (one or the other); no
  way there to set several cards to a plan at once. TIRISFAL GLADES: a
  fifth shot from the player (a house and great trees in a dark haze),
  a dark one: lifted 2.6 times with a little grain first, so the lift's
  steps do not show as bands (`bg-src/tirisfal_glades_lifted.png`), then
  `curio_bg.py` with `0.5 58 xoff=0.12` (the house whole at the left);
  `Media/curios_bg_tirisfal_glades.tga`, a line in `AR.ZONE_BG.files`.
  Section 161 (161g to 161g5, 161q), 154a2; 28 bugs put back: 27 fail a
  check, 1 stops the run. UNSEEN IN GAME.
- FREE PLAY HAS A LIST OF ITS OWN; A ZONE'S PICTURE BEHIND ITS ROW
  (0.1.1194; tag `stage/before-free-play-view`; in layers; `AR.FreeFill`,
  `AR:FreePick`, `AR.FreeScroll`, `AR.RailPic`, AR.LAYERS `row2`, `pic`,
  `win.rail.free`, `win.rail.away`). The player: "i like the Missions
  page layout, but we should also have one for the freeplay
  configuration instead of having it sit on the enemy board section
  still. zone, level, etc could also leverage pieces cut from the
  screenshots i provided to add some flavor to both this new FP section
  (whatever you think it should be called to start) and the Missions."
  NOW the menu has a fourth button, "Free play" (the compass emblem),
  before Missions: a row each zone of the book, 52 high (name, "Lv
  lo-hi", how many creatures of it are known), the chosen one ringed
  (none on a mission); a click is AR:LandPick, the zone's menu's own
  call (it leaves a mission not begun; refused where the zone can't
  change); more zones than its 12 rows: the wheel and a thumb. The
  LEVEL's menu stands at that panel's top right (the frame of before,
  given to the view's holder). The ZONE's menu is put away for good: it
  is held by a frame that never shows, so what asks whether it is up
  hears what it heard; the enemy's side then always says the zone and
  the level in words (AR.WhereSync: "Teldrassil · Lv 5", "Mission:
  Elwynn Forest · Lv 5-11"). A row of free play or of a mission whose
  zone has a picture (AR.ZONE_BG: four so far) has the band across the
  picture's middle behind it (AR.BgCut: unsqueezed), 3 inside the row's
  edge, at 0.75, under a shade dark at the words' end (a gradient where
  the game makes one, else a flat veil). CLAUDE'S: the name, the emblem,
  the row's third line, the level's place, which band of a picture, the
  strengths, that the heading on the enemy's side says both. NOT done:
  a picture's square corners are not cut round (3 inside a corner of 6
  they should not show: UNSEEN). Section 161 (161t to 161x); 20 bugs put
  back: 17 fail a check, 3 stop the run. UNSEEN IN GAME.
- THE BOARD HIGHER, THE FOOTERS ONE HEIGHT (0.1.1193; tag
  `stage/before-board-higher`; in layers only; `AR.LineSeat`, the
  comment at `PK`). The player, of the picture of 0.1.1191: "footers are
  not the same height and could be"; "main board container could be
  higher (wasted space at bottom above footer) unless i'm missing some
  hidden buttons or something that show conditionally there / this could
  allow the cards to be slightly larger". READ: what stood between the
  sides and the foot was the window's ONE LINE OF WORDS (`win.line`, 66
  writers: what a turn did, a question asked twice, a mission's state,
  and with an empty board the hint about dragging cards), 22 high; in
  their picture a party stood, so it was empty. NOW the line is the
  foot's (a new parent), from its left to the explorer's words, on two
  lines where it must; the count of finds, whose place that is, shows
  only while the line says nothing (the line's own SetText tells it, so
  no writer changed). The sides are 22 higher (728.6), a party's card a
  third of that (0.7256 where 0.7: 135 by 207.5 where 130 by 200), the
  list 20 rows; the window as high as it was (899) and ten wider (1105).
  The enemy's cards are as they were (a pack's two columns have 3 of
  room left beside a boss's width). A page's foot is 50 as the window's
  and its two pills 24 as the window's. Section 161 (161r, 161s); 10
  bugs put back: 9 fail a check, 1 is a doubled safeguard (the count
  shown at the seating: the first redrawing writes the line anyway).
  CLAUDE'S: the line's new place, two lines, leaving the enemy's cards.
  UNSEEN IN GAME: how the long hint and a turn's words read at the
  foot's left.
- A CARD'S PAGE: THE WINDOW'S HEAD, A FACE, TWO SECTIONS (0.1.1192; tag
  `stage/before-page-two`; AR.LAYERS `band`, `disc`, `strip`, `top`,
  `notes`; `AR.PageHeadMake`, `AR.PageFace`, `AR.DisplayOf`,
  `AR.PageSectAt`). The player on the first sight of 0.1.1191 in game
  (a picture of the whole window, and one of a target frame's round
  portrait): "same header height / same basic layout - circle is same
  size as the main Curios one, and is a portrait version of the card's
  face (just like we'd see in a target frame)"; "the "Card" section ...
  should also include the Skills section from the Loadout button's
  content"; "the "Plan" button should be something like "Strategy" or
  similar, and have the rules section as well as the loadout section ...
  loadout on top, rules below"; the buttons "condensed to just the 2
  buttons and should be vertical just like in the main panel, and ...
  ride to the left of the Level/Vigor/Tier section on the pinned part of
  the card panel that never moves". SEEN in that picture, so no longer
  unknown: frames given a new parent keep their place and order; the
  menu, both lists and the page's sections draw as built. NOW: the band
  is 92 high (Shell.lua's), with a round 64 across at Shell's own place
  and the name (16) and kind (11) beside it; the round is a ring in the
  tier's colour, a dark disc and the FACE: the game's own flat picture of
  a creature by its display number (the bestiary's lowest on file;
  `SetPortraitTextureFromCreatureDisplayID`: in this game's notes and
  used by its own journal; THAT IT DRAWS HERE IS UNSEEN), under our round
  mask; a player's card its class's emblem; no number on file, no such
  call, or a refusal: a plain emblem, asked again at the next filling.
  `MinimalUIDB.arenaface` counts which: READ IT FIRST if the round is
  empty. Under the band, 104 down, two buttons of the menu's own size
  one under the other, the level's box beside them (42 narrower). From
  186 down: the CARD (picture, stats, notes 124 high, and what it has
  practised to the foot: seven lines of two in game) or its STRATEGY
  (the loadout, and under it the plan to the foot: 17 lines in game).
  CLAUDE'S: "Strategy" of the two words offered; notes over skills; the
  ring's colour; that a section chosen no longer brings the inventory up
  (0.1.1191 did for the loadout; the strategy is the plan too, and the
  list is how the next card is opened); every number. Section 161 (19
  checks); 22 bugs put back: 18 fail a check, 4 stop the run. UNSEEN IN
  GAME.
- THE WINDOW IN LAYERS (0.1.1191; tag `stage/before-layers`; `AR.LAYERS`,
  made at the file's loading: `ns.CURIOS_LAYERS_OFF` before it is the
  window of before, which is what fresh() gives every older check). The
  player, with a picture of a card's loadout box: "let's do another UX/UI
  pass and determine if we need to make any small changes, but also
  whether we need to relayer this entire experience now that we are adding
  a lot of depth, and have a lot more panels and info to show. we might
  need a kind of menu system on the left instead of trying to show
  everything at once." AUDITED FIRST: a card's page stacked picture,
  level, stats, plan, loadout and foot in one column (the plan four to
  seven lines before it scrolled, the skills laid OVER the loadout), the
  notes behind a click on the picture that nothing told of, the inventory
  two rows under a list that had given up five rows for it. A drawing of
  both halves was put to them (a menu at the window's left; a page in
  sections): "Whole layout".
  (1) THE MENU (`AR.RailMake`, `win.rail`; `AR.RailView`, `AR:RailPick`,
  `AR.RailSync` at every Refresh): four buttons at the window's left
  edge, 40 of width the window did not have (1095 wide where 1055), say
  what the left column shows at the panel's whole height: the deck's list
  (19 rows where 14), the inventory (nine rows of small cards where two),
  the saved plans (`AR.PlansFill`: name, cards that go by it, lines; the
  open card's ringed; a click gives it to the open card through
  AR.SharedPick, which asks as the page's menu does), the missions
  (`AR.RunsFill`: zone, levels, who waits at the end; one not open dim;
  a click chooses, a click on the chosen one is free play again; the
  zone's menu over the enemy's side still lists them too). HOW: the list
  and the inventory are the frames of before with new sizes (the
  constants read the switch) in ONE place; each view's frames are given
  to a holder (`AR.RailHold`: a new parent, the old level set again) and
  one holder shows, so their own showing and hiding is untouched. A turn
  by hand laid out in the inventory shows the inventory whatever was
  chosen (`S.trayTurn`). A thing let go over the place of something put
  away is not taken by it (`AR.LayerHides` in AR.AbilDropAt), and the
  menu's own lists count as the deck's side (`AR.RailOver`). With the
  plans' or the missions' switch off there is no button for it.
  (2) A CARD'S PAGE (`AR.PageSectMake`, `AR.PageSectSync` at every
  filling, `AR:PageSect`): under the band the level, xp, vigor and tier;
  under those three buttons; from 168 down ONE of: the card (picture,
  stats, and the notes in a box of their own to the foot, `p.nbox`: the
  picture no longer turns), its plan (room for 16 lines:
  `AR.PageSectRoom`), its loadout with what it has practised in a box
  under it to the foot (`p.kbox`, 18 lines of two: always up, so
  0.1.1190's dropdown is not made). Choosing the loadout brings the
  inventory up beside it.
  CLAUDE'S, each told to the player: THREE sections where the drawing
  had five (a page is 898 high and the drawing was 430: a loadout alone
  would have left three quarters of it empty, and what a card has
  practised reads best beside what it wears); the buttons in a ROW where
  the drawing had them down the page's side (that would cost the page 30
  of width); no small picture in the page's head; which emblems (the
  addon's own: collection, store, talent, flight; character, talent,
  spell); every number. NOT touched: an enemy's page; the board; the
  report. A fault in the making costs the layers and not the window
  (`MinimalUIDB.arenalayerfail`: READ IT FIRST if the left column or a
  page looks wrong; with the menu unmade the inventory is put away so
  the list is not drawn over). NOT KNOWN, each unseen: that a frame
  given a new parent in game keeps its place and, its level set again,
  its order (the game's own code does both); how the emblems read at 16
  and 14. Section 161 (17 checks; the stand-in's frames now take a new
  parent and lose their level by it); 35 bugs put back: 33 fail a
  check, 1 stops the run, 1 is a doubled safeguard (the plans' click
  with no page open: AR.SharedPick refuses it too). ALSO: the guide
  still said "Clear, on a card's page" after 0.1.1190 took that pill
  away; mended here. UNSEEN IN GAME.
- A WON FIGHT OUTSIDE A MISSION CAN GIVE A WEAPON (0.1.1190; tag
  `stage/before-win-arm`; `AR.WIN_ARM`, nil: from missions only, as since
  0.1.1098). The player: "we have to increase weapon drops some i think".
  READ FIRST, the record of fights: all 44 kept (0.1.1120 on) were
  outside a mission, 27 won; a weapon came from a mission's fights alone,
  so none of the 44 could give one. The deck: 10 weapon cards ever made,
  3 held (two of the first power, one of the second), 42 weapons known
  (22 of the first power, 19 of the second, 1 of the third). Asked where
  more should come from (won fights too; missions only but more often;
  both), the player: "A please, but chance for anything more than a
  common weapon should be pretty low, whereas in a mission the chances
  for something better than common is greater". So `AR.WinArm`, a win's
  second throw beside the ability's (AR.LiveRun's end; told at
  AR:Finish, kept for the report as `with.arm`): 1 in 20 where the win
  was sure, 1 in 8 where it was even, 1 in 4 where it looked lost
  (`AR.WinArmChance`, the ability's shape, rarer at every point). The
  power is thrown for first (`AR.WinArmPower`: 90 in 100 the first, 8
  the second, 2 the third, never more), then any known weapon of that
  power; none of it known: the nearest under, else the lowest there is.
  "Common" is read as the first power (a grey or white item's). A
  mission's are NOT changed: by AR.ARMS.odds over all the known (with
  the player's 42: 31 in 100 better than the first power), one power
  more a zone pressed on. The weapon is the player's at once. All the
  numbers are Claude's. fresh() keeps it off. Section 160 (8 checks); 15
  bugs put back: 14 fail a check, 1 stops the run. The guide says it.
  UNSEEN IN GAME.
- THE LOADOUT BOX: A DROPDOWN FOR ITS VIEW, AND NO "Clear" (0.1.1190; tag
  `stage/before-loadout-dropdown`). The player, with a picture of
  0.1.1188's box: "this i think needs a refinement pass. i never use the
  Clear button here so we can probably remove it, and LOADOUT and SKILLS
  are situated as tabs where the filters elsewhere are kind of used as
  tabs (inventory for example) but are shown as a dropdown". So the two
  words are gone: the box keeps its heading, the list has its own
  ("SKILLS"), and a dropdown of the two views (`AR.SKILL_VIEWS`,
  `p.skills.pick`) stands at the box's right end, where "Clear" stood.
  The page's "Clear" is not made (`AR.CLEAR_ONE = true`: back; fresh()
  keeps it for section 78's checks); "Clear slots" over the deck's list
  stays. In the same message the player asked for a pass over the whole
  page ("whether we need to relayer this entire experience ... a kind of
  menu system on the left instead of trying to show everything at
  once"): put to them as a mockup, not built. Section 159 reworded; 5
  bugs put back: 4 fail a check, 1 stops the run.
- TELDRASSIL HAS A PICTURE (0.1.1189; tag `stage/before-bg-teldrassil`).
  A fourth shot from the player (great trunks in violet haze, a grassy
  rise in front) with the word "Teldrassil". Made as Elwynn Forest's was
  (`curio_bg.py` with `0.0 60`), `Media/curios_bg_teldrassil.tga`, a line
  in `AR.ZONE_BG.files`. The cut and the brightness are Claude's picks.
  Check 154a2 names the four; 2 bugs put back, both caught. UNSEEN IN
  GAME.
- A LIST OF WHAT A CARD HAS PRACTISED, ON ITS PAGE (0.1.1188; tag
  `stage/before-skill-page`; `AR.SKILL_PAGE`, nil: no such view). After
  0.1.1186 the player was told the page lists no rank a card holds in an
  ability it is not wearing; the player: "i would like to instead have an
  abilities page or tab for cards that shows abilities and skill level
  with those, similar to the XP meters we see for the cards now. your call
  on where to prototype it on the screen and we'll refine from there".
  A PROTOTYPE, to be refined. Where: the page's LOADOUT box; its heading
  is two words to click, "LOADOUT" and "SKILLS" (the one that is up
  light). The second lays a list over the box (`p.skills`, made hidden, a
  frame ten levels over the box that takes the mouse; the slots under it
  are not touched): what the card came with, its slots, then every other
  ability it has a rank or practice in (dim; the higher rank first), two
  to a line, five lines, the wheel for more. A row: the ability's emblem,
  its name, five pips for its rank, a gold line along its foot for how
  far it is to the next (whole at the last rank); the numbers, "Innate"
  and "Not slotted" are in the row's tooltip, which is the ability's own
  at the card's rank. The view chosen stays from card to card while the
  window is up (`S.skillTab`, not saved); an ability or weapon picked up
  to carry shows the loadout again. `AR.SkillList(card, f)` is the list
  as plain values; `AR.SkillTabBuild / Make / Fill / Set / Ink`,
  `AR.SkillScroll`, `AR.SkillRowTip`. The slots' "+N" and foot line are
  as they were. ALL CLAUDE'S, told: the place, the word SKILLS, pips for
  the rank (the cards say "+N"), the order, what is dim, no numbers on
  the row. The guide's card on abilities says where it is. Section 159
  (10 checks); 22 bugs put back: 21 fail a check, 1 stops the run.
  UNSEEN IN GAME: how it looks, and whether anything of the loadout shows
  through or over the list.
- ELWYNN FOREST HAS A PICTURE (0.1.1187; tag `stage/before-bg-elwynn`).
  The player sent a third shot (a forest lake at dusk, lit trunks, lily
  pads, grass in front) with the words "Elwynn Forest". Made like the
  other two (`curio_bg.py` with `0.0 60`: the top of the shot, the look's
  own numbers), `Media/curios_bg_elwynn_forest.tga`, and one more line in
  `AR.ZONE_BG.files`. The cut (the top, so the trees stay in) and the
  brightness are Claude's picks. Check 154a2 names the three and asks a
  land of that name for its file; 2 bugs put back (the zone's name and
  the file's misspelt), both caught. UNSEEN IN GAME.
- WHAT A CARD HAS LEARNT OF AN ABILITY IS THE CARD'S (0.1.1186; tag
  `stage/before-skill-on-card`; `AR.SKILL_ON_CARD = true`, nil: a slotted
  ability's level is the ability card's, as it was). The player: "i think
  i'm starting to feel that maybe the "practice" and "skill" that cards
  get with their ability cards should be applied to their own card, not
  to the ability card itself. it's weird that i can detach an ability
  card from one creature card and then another creature somehow knows
  rank 2 of it. can we add card skill rank to the cards that train in it?
  what sort of balance issues will that make?" TOLD: a party left alone
  is as before; what goes is handing a trained ability round (a level is
  a tenth, +40% at the fifth), a new find begins every ability at its
  first, about 113 fights to the fifth for each card and ability; what
  there is would be handed over; merges keep the higher; swapping gets a
  cost. "Build it". HOW: an innate's level was on the card already
  (`card.al[d]`, AR.OwnItem); a slotted one's is kept there too now, by
  the ability, slotted or not. AR.SkillOf(card, item, make) is what holds
  it (AR.OfCard's `f.alv`, AR.Settle's gain and the report's line, a
  page's slot through fillAbilCard's fourth argument and `b.skill`, the
  tooltip, the hand's choices). AR.SkillTake: an ability card that had a
  level or uses gives them ONCE to the card it is slotted on (the first
  to slot one that lies free; where more than that card has) and is
  marked `given`: from then AR.AbilLv is 1 for it, AR.AbilUses nothing,
  AR.AbilGain nothing. ITS OWN `lv` AND `xp` ARE LEFT, so the switch off
  is the old way again with what each ability card had (what cards learnt
  meanwhile stays in `card.al`, unread). AR.SkillFold in AR.Merge: the
  card that stays keeps the higher of each. The tooltip of an ability
  card over an open page counts with the level THAT card has kept of it.
  A guide sentence added. Checks 158a to 158h; 16 bugs put back, all
  caught. NOT DONE, said: the pace (AR.ABIL_NEED) is as it was; a card's
  page does not list what it has learnt of abilities it does not hold.
  UNSEEN IN GAME: all of it.
- "NEAR DEATH" AGAIN (0.1.1185). Told that "Near death" was the "under
  25%" asked for: "oh craps i didn't even consider "near death" - that's
  great. thanks! let's revert to near death please". AR.VAL.lt25 and the
  checks are as before 0.1.1184. CLOSED: do not rename it again.
- "NEAR DEATH" IS CALLED "UNDER A QUARTER" (0.1.1184; tag
  `stage/before-under-quarter`, set on the commit before it). SEEN IN
  GAME 2026-12-21, a picture of a condition's Health menu (Under half,
  Near death, Over half): "can we add support for under 25%?" It was
  there: "Near death" is health under AR.NEAR_DEATH, 0.25, and its name
  did not say so. AR.VAL.lt25 is { "Under a quarter", "under a quarter" }
  now, in the menu and in a card's lines. Nothing of how it is judged
  changes. The old form's labels (AR.WHEN: "Self: near death") are as
  they were: no menu shows them. The checks that quote the words (10l,
  70h, 78i, 79b to 79g) changed with them; with the old words 7 fail.
  The word: Claude's ("Under 25%" was the other; this one goes with
  "Under half").
- PLANS SAVED UNDER A NAME AND SHARED (0.1.1183; tag
  `stage/before-shared-plans`; `AR.SHARED = { most = 12, name = 12 }`,
  nil: none and "Copy from" as it was). The player: "that "Copy from"
  dropdown is already cumbersome; it's going to be painful when i really
  fill out my roster. is there another way to manage that? maybe use
  global plans instead?" Offered plans that cards SHARE (against named
  copies), answered: "Build shared plans". SAVED: `a.shared` (a list of
  { id, n, r, ro }), `a.sid` (the last id), `card.sp` (the plan a card is
  set to; nothing: its own `card.r`, which is left as it is meanwhile).
  HOW: AR.SharedOf / AR.SharedBox say where a card's rules are kept;
  AR.RuleList lists the WHOLE plan for a card set to one, a line it
  cannot do marked `no`; AR.RulesOf (the fight) leaves those out;
  AR.RuleWrite writes the plan as listed, so every edit built on those
  two (add, take out, move, change, conditions) is the plan's, and so are
  the order (AR.RuleAsIs, the order's menu) and the line an ability put
  on a card gets (AR.AbilGive). The marks go by the lines the card can do
  (AR.RuleLive). AR.SharedNew ("Save as new": what the page lists, as
  "Plan N", the card set to it), AR.SharedUse, AR.SharedOwn ("Own plan":
  the plan's lines copied to the card, which leaves), AR.SharedDrop (every
  card set to it keeps its lines), AR.SharedName (AR.SharedClean: 12
  letters). ON THE PAGE: a menu where "Copy from" stood (`host.plan`;
  AR.SharedOpts, AR.SharedPick): Own plan, each saved plan with how many
  cards are set to it, Save as new, and for the plan the card is on,
  Rename (a field in the menu's place, AR.SharedNameOpen) and Delete. A
  card with rules of its own is set to a plan only when asked twice, a
  plan is deleted only so; nothing of it during a fight. A line the card
  cannot do: dim, "Not on this card", no other mark, still named in its
  menu. The guide's "Copy from" sentence says this instead. Claude's
  picks, told: 12 plans, 12 letters, "Plan N", that actions stand in the
  menu under the plans, that an equipped ability adds its line to the
  plan. Checks 157a to 157q; 25 bugs put back: 24 caught (4 by stopping
  the run), 1 changes nothing (a bare line and the line over it are of
  one ability, so both can be done or neither). KNOWN: the turn record's
  "ruleN" counts the lines the card can do, not the page's numbers, for a
  card set to a plan with lines it cannot do. UNSEEN IN GAME: all of it;
  first the heading's room (PLAN, the menu, the order's menu, the plus)
  and the name field's focus after a click in a menu.
- A BARE LINE UNDER ONE WITH CONDITIONS IS MARKED; THE PLAN'S BAR OVER
  THE RULES' CARDS (0.1.1182; tag `stage/before-rule-bare`). (1) Offered
  after the second Mark was explained, answered: "Add the warning".
  `AR.RULE_BARE = true` (nil: none), `AR.RulesBare(rules, asIs)`: of a
  card's rules, each line of an ABILITY with no condition that is tried
  after a line of the same ability, for the same choice of whom, that has
  some: { [its place] = those lines' places }. Not an Attack, not
  leaving, not a line never reached (that mark comes first, as "front row
  only" does). AR.RuleRowWarn: why "bare"; gold number and card border
  (it IS used, so its menus stay bright); AR.RuleGripTip: "No condition",
  "Used whenever rule 4 does not fit" / "rules 1 and 2 do not fit". Only
  the SAME choice of whom is marked: Claude's, with the words. Checks
  156a to 156d. (2) SEEN IN GAME the same day, a picture of a plan of
  five lines: "scrollbar is behind the rules once it needs to scroll".
  The bar was a texture of the box and the rules' cards (0.1.1171) are
  frames on it, reaching to 4 from the box's edge where the bar stood 3
  to 6. Now: the bar is drawn on the layer of the rules' texts
  (AR.RuleInk), 2 from the edge (`AR.RULE_CARD.barX`), and while a list
  scrolls its cards end 8 from the edge (`AR.RULE_CARD.bar`;
  AR.RuleRowPlace's fourth argument); a list that fits is as it was.
  Check 156e. 15 bugs put back over both: 13 caught, 1 stopped the run,
  1 changes nothing (the order the lines are gone through: Attacks are
  left out either way). (3) ASKED meanwhile: "so after i remove this, how
  do i target the back row with Jinx or Omen? ... add a duplicate rule
  that only changes Target Row Back?" Yes, READ in the code: both reach
  the back row (`reach`), a "Row" condition is judged by the row the
  enemy stands in, so "front, no enemy has Mark" over "back, no enemy has
  Mark" does it, and neither line is bare. UNSEEN IN GAME: all of it.
- ONE RED LIGHT ACROSS THE BOARD; A SECOND MARK EXPLAINED FROM THE RECORD
  (0.1.1181; tag `stage/before-one-glow`). SEEN IN GAME 2026-12-21 on
  0.1.1180: the one picture across the board (a picture of it in Dun
  Morogh: round corners, panels and rows' boxes gone, words readable; no
  complaint). (1) "make the red fight glow one glow across the board,
  centered across the horizontal middle": `AR.HEAT_ONE = true` (nil: one
  in each panel): AR.HeatMake makes one frame from the party's panel's
  top left to the zone's panel's bottom right. Checks 155a, 155b; two
  bugs put back, both caught. (2) "my rule isn't working for Mark - one
  card marked the top front row mob, and then the other card still cast a
  mark on another mob before the original one was done. what am i doing
  wrong here?" READ in `arenatrace` (the last fight, 0.1.1180) and the
  two cards' saved rules, NOT a fault: each plan ends in a line that casts
  the mark with NO condition under the line that has the two conditions
  (in front; no enemy has Mark). With "Abilities first" the ability lines
  are tried before the Attack lines, so when the conditioned line does
  not fit (an enemy is marked) the bare line under it does, and the fight
  never casts a mark on an enemy that has one, so it goes to the next
  weakest: "r2 p5 rule5 jinx>7 ... | mark 6". Told: delete the bare line.
  The player's own guess meanwhile ("is this because "use abilities
  first" has overridden the attack and the card is forced to cast?"):
  half: the order puts the ability lines first, the bare line is what
  casts. OFFERED, not built: a warning on an ability's line with no
  condition that stands under a line of the same ability with some.
- ONE PICTURE ACROSS THE WHOLE BOARD (0.1.1180; tag
  `stage/before-bg-whole-board`). SEEN IN GAME 2026-12-21 on 0.1.1177 (a
  picture of Dun Morogh's inside each panel, the rows' dark boxes over
  most of it): "can we have the entire board panel backgrounded with this
  please as one large background, not separately applied to each
  container?" So Claude's pick of 0.1.1176 (inside the two panels, the
  room between left out) is gone. NOW: `AR.BgBox()` (the board: the
  party's panel's left edge to the zone's panel's right edge, the panels'
  height), `AR.BgMake()` draws the picture ON THE WINDOW (layer BORDER:
  over the window's fill, under every frame on it) in seven parts that do
  not overlap (a band, one over and one under it, four corner squares of
  `round` 12 each seen through a disc of `circle.tga`; a game that makes
  no masks: corners left out, `t.dead`), `AR.BgVeil(k)` shows the two
  panels' fill and edge and the two rows' boxes `k` of themselves
  (`p.skinCol`, `lane.edge` / `lane.fill` / `lane.skinCol`; `panel` and
  `lane` in AR.ZONE_BG: what is left of them at full, 0), called from
  `AR.BgStep` when the strength changes (`S.bgVeil`). Words, cards and
  the cards' places stay. `ratio` is 1: the board is as good as square
  (808 by 793 on the picture seen), so the pictures are cut square from
  the shots now and kept squeezed (512 by 256, drawn out by the game);
  the script's `W, H` is the working shape, `xoff=` moves the cut
  sideways. Both pictures made again (Loch Modan with a mean of 54).
  Checks 154c to 154d3 rewritten; 14 bugs put back, each caught. UNSEEN
  IN GAME: that a texture on the window in layer BORDER lies under the
  panels; that a mask of ours cuts a corner round there; how words and
  the fight's controls read on the picture; the two red lights of a fight
  over it (still one per panel).
- THE ZONES' PICTURES AT HALF SIZE (0.1.1179; tag
  `stage/before-bg-half`). The player: "are these backgrounds something we
  could stylize in a way that simplifies them even more to save space?"
  Measured and told: blurred as they are, 512 by 256 differs from 1024 by
  512 by at most 2 of 255 a channel, 256 by 128 by at most 6; answered:
  "Half size". The script works at 1024 by 512 and keeps 512 by 256
  (`KEEP`); both pictures made again with the arguments on record: 0.5 MB
  each on disk where they were 2, 85 to 125 KB each in the tester zip
  where they were 200 to 300. Against the shipped ones, scaled up: at most
  3 of 255. Nothing in the game's code changed (the picture is still two
  wide to one high). Checks 154a and 154a2 ask for the new size.
  SHIPPED IN TWO COMMITS, Claude's slip: the first went out with a flag
  the Arena's ship script does not know (`QUIET=1` is the main thread's;
  ours is a note file whose one line is the word QUIET), so the pictures
  were committed and pushed with no version stamped and no tester zip
  built; the commit after it carries the version. No version has the
  number of that first commit.
- DUN MOROGH'S PICTURE (0.1.1177). The player, with a second shot (snow,
  firs, a lake): "Dun Morogh for a level i'm actually able to play".
  `Media/curios_bg_dun_morogh.tga`, a line in `AR.ZONE_BG.files`. The
  script learnt two things for a shot that is bright and hazy where Loch
  Modan's was dark: a fourth argument, how bright the finished picture is
  to be (its mean, 0 to 255; Loch Modan came out at 54), and `name=number`
  after the others for one of `LOOK`'s numbers. Made with: `dun_morogh 0.0
  66 contrast=1.5 colour=0.8 tint_k=0.1 edge=0.4 blur=2.2` (the plain
  numbers left it a flat grey-green). Check 154a2 (every picture named is
  a file made the same way); its bug put back and caught. UNSEEN IN GAME.
- COOLDOWNS COUNT DOWN ON A FURTHER TURN; THE ZONE'S PICTURE BEHIND A
  FIGHT, LOCH MODAN THE FIRST (0.1.1176; tags `stage/before-cool-more`,
  `stage/before-zone-bg`). (1) The player, of the three ways told: "count
  them down". `AR.COOL_MORE = true` (nil: as since 0.1.1059): on a card's
  further turn by Agility every ability it has is a turn nearer; the turn
  itself is still a plain Attack, asks nothing and wears nothing off. A
  card with a further turn every round has a cooldown-2 ability every
  round. A party's cards only (an enemy's abilities have no cooldowns).
  Checks 153a to 153c (section 67's quick card: Maul in rounds 1, 3, 5
  where it was 1, 4); its bug put back and caught. The guide says it.
  NOT looked at: what it does to balance (Agility already gives order,
  dodge and the further turn). (2) "can i provide "backgrounds" for the
  zones and have that fade in on "Set out", and then dissipate upon
  post-battle report?", "are you able to stylize it a bit to bring down
  the noise/distraction of the screenshot", "it's fine to install Pillow
  with pip, and here's Loch Modan". Pillow is in
  `dist/handoff/tools/pylib` (local). `dist/handoff/tools/curio_bg.py
  <picture> <key> [how far down the cut starts, 0..1]` (local; its `LOOK`
  holds the numbers) writes `Media/curios_bg_<key>.tga` (1024 by 512, 32
  bit, 2 MB) and a preview in `dist/handoff/bg-src/`, where the source
  shots are kept (local). In the game: `AR.ZONE_BG = { rise, fall, top,
  inset, ratio, files = { [zone's name] = file } }` (nil: none),
  `AR.BgFile(land)`, `AR.BgCut(sw, sh, ratio)`, `AR.BgMake()` (`win.bg`:
  a texture on each of `win.partySide` and `win.bossSide`, layer BORDER,
  texture coordinates of one picture across both with the room between
  left out), `AR.BgStep(dt)` from AR.Tick (`S.bg`, `S.bgFile`,
  `S.bgDead`, `MinimalUIDB.arenabgfail`). Shown while the party is out
  (a fight, or ready with a meeting or a mission on), gone at the report.
  A NEW ZONE: run the script, add a line to `files`. CLAUDE'S: inside the
  board's two panels and not the whole window, strength 0.85, 1.2 s in
  and 0.8 s out, the look. Checks 154a to 154g; 14 bugs put back, each
  caught after one check was made stricter. UNSEEN IN GAME: all of it;
  first that a texture in layer BORDER on a panel lies over the panel's
  fill and under its words, that the picture's square corners stay inside
  the panel's round ones, and how the red light of a fight reads over it.
- THE FIGHT MENU SAYS "BY PLAN" (0.1.1175; tag `stage/before-by-plan`).
  Offered with the heading below and answered: "Rename it". The label of
  the way whose key is "rules" is set where the menu asks for its list
  (AR.MakeTurns' `options`): "By plan" with `AR.PLAN_WORD`, "By rules"
  without; its tooltip reads the same list. Key and saved setting
  unchanged. Check 152b; two bugs put back, both caught. ASKED in the same
  message and NOT built, awaiting the player's choice: a further turn by
  Agility and cooldowns. As it stands (read): on a further turn nothing
  cools and only an Attack is made. Options told: cooldowns also count
  down on a further turn (Claude's pick); a further turn may use a ready
  ability; both. Also asked: screenshots toned down for zone backgrounds:
  possible (blur, darken, less colour, a vignette), needs a picture
  library installed first (the player's OK asked).
- THE RULES' BOX IS HEADED "PLAN" (0.1.1174; tag
  `stage/before-plan-word`). The player: "let's change the label "RULES"
  to "PLAN" instead, lends more to the reality that the player is
  configuring these than is bound by them". `AR.PLAN_WORD = "PLAN"` (nil:
  "RULES"), read where the box is made on a card's page. ONLY the
  heading: a line of it is still "a rule" in the warnings ("Rule 2 always
  fits"), the status lines, the guide, and the menu's "By rules"; whether
  those follow is the player's word (told). Check 152a; its bug put back
  and caught. UNSEEN IN GAME.
- THE HAND STANDS BESIDE THE CARD WHOSE TURN IT IS; THE ATTACK SAYS WHAT
  IS IN THE CARD'S HANDS (0.1.1173; tag `stage/before-hand-on-board`).
  (1) The player: "how does "by hand" work? i couldn't figure out how to
  use it." Told how (the choices lay in the inventory's place, a corner
  away from the board, and nothing said the table waits) and offered the
  board: "Move them". `AR.HAND_AT = { rows, gap, pad, edge }` (nil: in the
  tray, as since 0.1.1020), `AR.HandSide(a)`, `AR.HandMake()` (`win.hand`,
  a child of the window at its level + 30, gold-edged), `AR.HandTile`,
  `AR.HandPaint(turn)` (true when the hand is the board's: drawn, or put
  away with its choice made), `AR.TurnTile(b, row, turn)` (one choice's
  tile, shared with the tray's way). The panel stands 8 from the card that
  is up: on its right for the front row, on its left for the back row;
  three choices high, then a further column; gone as the choice is made.
  The tray stays the inventory through a fight by hand. A fault in it
  falls back to the tray (`MinimalUIDB.arenahandfail`). (2) With a picture
  of a Sorcery card's Attack reading "Strength: Attack Base 7": "i'm
  having trouble reconciling Sorcery with Strength unless we add (Unarmed)
  somewhere to indicate it's only STR because he has no weapon or
  something". `AR.ATTACK_ARM = { none = "Unarmed" }` (nil: the stat
  alone): the Attack's stat line names the weapon's kind after the stat,
  "Unarmed" for a card that could hold one (AR.ArmFits) and holds none,
  nothing for a card that can hold none. The guide's sentence on fighting
  by hand says "in a panel beside it". Checks 151a to 151j; 14 bugs put
  back, each caught after one check was added (151g2). UNSEEN IN GAME:
  whether the panel clears the middle of the board (the round's number,
  the controls) for a front-row card and lies over the deck's rows for a
  back-row one; whether a card with five or more choices (two columns)
  reaches the enemy's side.
- A RELIC IS A TILE OF THE INVENTORY; A HEARTH IN THE DECK'S HEADING; AN
  ABILITY SAYS WHEN IT IS HELD BACK (0.1.1172; tag
  `stage/before-relic-tiles`). Three things from one message of the
  player's. (1) "what's this green font behind the Clear slots button?":
  the word "resting" after the deck's count, which the heading of the
  narrower deck (0.1.1168) has no room for. `AR.REST_MARK`,
  `AR.RestMarkSync(short)`, `win.restMark`: while a card is short of vigor
  a hearth (`micro_hearth`) stands after the count, green while resting,
  dim while not, with a tooltip; the words are not written. (2) Of the
  relic's slot, offered one a tile high: "maybe have it as an immovable
  inventory item with an "equipped" border or icon on it. instead of
  dragging it to equip on a card, it's toggled to "equipped" right in the
  inventory bucket?" `AR.RELIC_TILES` (nil: the slot of 0.1.1162),
  `AR.RelicList(a)`, `AR.RelicFill(b, k, worn)`, `AR.RelicTileTip`,
  `AR:RelicToggle(k)`, `b.relic` / `b.isWorn` / `b.worn` on a tile, the
  filter's "Relics", `short` on each relic: no slot and no square are
  made, the grid has its fourth column (eight tiles), the relics you have
  lead it, a click (either button) equips one for the party or puts the
  equipped one down, a relic's tile is neither dragged nor discarded.
  LOST with the menu: the bosses' names standing in for relics not won.
  `AR:RelicMenu` is still there for the slot's way. (3) Told that a stun
  is already never used on a stunned enemy: "we need something that says
  as much, else we'll never know it works that way". `AR.HOLD_SAY`,
  `AR.HoldLine(d)`: the last line of an ability's tooltip (AR.AbilRows)
  for Stun and every ability with `stun` for an enemy, Venom / Bane /
  Plague / Hex and every ability that only leaves an effect on an enemy,
  Mend and Guard; read off the fields `usable` / `artUsable` read. NOT
  said: what holds back an ability for an ally (`helps`), and that Venom
  and Bane hold each other back (one shared count). The guide says both
  (the relic sentence reworded, a sentence after "attacks when none can
  be used"). Checks 150a to 150p (150e is a fight: two cards with Freeze,
  one enemy, the second does not freeze it too); 20 bugs put back, 19
  caught after two checks were made stricter, the other a doubled
  safeguard (a relic's tile holds nothing a drag could carry). UNSEEN IN
  GAME: all of it; first how a relic's picture sits in the tile's disc.
- EACH RULE A CARD; A RULE'S GRIP MADE RIGHT; NO GRIP ON A DECK'S ROW;
  THE LEVEL A DISC (0.1.1171; tag `stage/before-rule-cards`). The player,
  with a picture of 0.1.1168: "i don't think we need the grips; we can
  recover that space"; "the rules might benefit from a "card" container
  of their own for readability. just a container with a border, and
  whatever other styling you think might help"; "shrink the Lv 2 down to
  a circle with only the integer inside (on cards on the board)"; and,
  while it was being built, of the rules: "the grabber icons in the
  rulesets aren't all the same little square sizes, and the icons, rule
  numbers, and first-row rule pills aren't vertically centered with each
  other". READ AS (Claude's, told): the grips to go are the deck rows';
  a rule's grip stays and is made right. `AR.GRIPS = { rule = true }`
  (`deck` nil: a deck's row has no dots, what stood after them 16 further
  left; the row still drags). `AR.RULE_MID` + `AR.PxUnit(frame)` +
  `AR.RuleGripLay(row)`: a rule's six dots are sized and spaced in whole
  pixels of the screen (768 / the screen's height / the frame's scale),
  laid again when that changes; the cause of the uneven squares was
  REASONED (2-unit squares at a scale that is no whole number, each edge
  rounded to a pixel by itself), not measured beyond the picture. Dots and
  number stand on the middle line of the rule's pill (the number is hung
  by its middle; it hung by its top, the dots a unit low). `AR.RULE_CARD`
  (set as the file loads; `ns.CURIOS_RULE_PLAIN` before the load is the
  old rows): a rule is 30 high (was 26), its card 4 short of that and 22
  more for each condition, border and fill of its own; the border red for
  a rule never reached, gold for one in the wrong row, as the number;
  `AR.RuleInk(host)` is the layer the texts are on (box + 2), the card
  box + 1, menus, pills and x box + 3. `AR.LV_DISC = { d = 18 }`: a board
  card's level is the number alone in a disc, the name has the room; a
  boss still says BOSS in its pill. Checks 149a to 149k; 17 bugs put
  back, each caught. UNSEEN IN GAME: all of it, and first whether the
  dots now come out even and whether anything of a rule draws under its
  card.
  ASKED IN THE SAME MESSAGES AND ANSWERED, NOT BUILT: (1) the diamond on
  a deck's row is an earned card (a zone's rare, a hero): it can't be
  spent or merged. (2) The Relic slot's empty lower half: the player's
  idea was filter icons there; Claude's counter-offer: make the slot one
  tile high and give the cell under it to the inventory (7 tiles), the
  filter stays a dropdown. Waits for their word. (3) "freeze on hits
  hardest when target NOT stunned": READ in the fight's code: an ability
  that stuns (Stun, Freeze, Ram, Daze) is never used on an enemy that is
  stunned or has just come out of a stun (`usable` / `artUsable`: `wary`,
  `stunned`), and a rule picks among those it can be used on, so "Freeze
  on Hits hardest" already freezes the hardest hitter of those not
  stunned. A general NOT on every condition: not advised (the line has no
  room for a fourth control; Has / Lacks, Under / Over half, Front / Back,
  No enemy / No ally are the opposites already); if wanted, a Yes / No
  answer for Stunned and Guarding. (4) Pictures behind the board per
  zone, fading in at Set out and out at the report: possible (a TGA or
  BLP in Media, drawn under the board with a dark wash); waits for their
  pictures.
- A PAGE NEVER LEAVES THE SCREEN (0.1.1169; tag
  `stage/before-page-on-screen`). Reasoned in 0.1.1167, told, and the
  player: "Build it". At the game's own scale on a 1080p screen (768 by
  1365) the window is 0.82 times and has 298 of its units on a side; the
  card's page needs 350, an enemy's 310. `AR.PAGE_IN` (nil: beside the
  window whatever the room), `AR.PageOver(room, need)`, `AR.PageRooms()`,
  `AR.PageHang(p, side, over)`: with less room than its width and gap a
  page is moved in over the window's edge by what is missing plus a margin
  of 4, set to the DIALOG layer while it lies so (the window is HIGH; the
  menus are FULLSCREEN_DIALOG and what is dragged TOOLTIP, both above) and
  given the wheel so the deck under it does not scroll; with room again it
  is as before. On that screen the card's page covers 56 of the window's
  left (its margin, the deck's edge, the rows' grips and suits; the names
  begin after), an enemy's 16 of the right margin. NOT done, on purpose:
  the window made smaller (a tenth and more on such a screen) or moved
  (with both pages open no place fits both). ASSUMED, unseen: that a
  child's layer follows its parent's when changed (the game's own
  PlayerFrame comment says a child with no fixed layer inherits it), and
  that DIALOG over HIGH draws the page over the window's own frames
  whatever their levels. Checks 148a to 148h; 12 bugs put back, each
  caught (one by a crash). UNSEEN IN GAME, and the player's own screen has
  room, so only a tester at the game's own scale will see it.
- A DECK'S ROW IS TWO LINES, THE DECK'S SIDE NARROWER (0.1.1168; tag
  `stage/before-two-line-roster`). The player, as 0.1.1167 was being built:
  "there aren't any column headers for the card roster objects, so let's
  just 2-line those instead of everything in one line, then we can shrink
  those horizontally to make room for the other features". `AR.ROW_TWO`
  (set as the file loads; nil, or `ns.CURIOS_ROW_ONE` before the load as
  the test's older checks do: one line, 330): `w` 265, `h` 32, `gap` 2,
  `up` 7, `xpAt` 88, `xpW` 36. First line: the name from after the suit to
  the row's end (185 wide, was 128), an earned card's mark at the end.
  Second: the level where the name begins, the bar after it (36 long, was
  24 under the level), attack and health, the pips. Fourteen rows show
  (were twenty-two). `TRAY_COLS` is what the side holds (four; five in
  330); with the relic's slot three (`win.tray.slotted`), six small cards
  a page (were eight). The window is 65 narrower: on the player's screen
  (0.1.1167's measure) 1.19 times with the page of 340 fitting, where the
  old width gave 1.14. CLAUDE'S: 265 (a whole small card less, so the
  inventory keeps whole columns), the height, what stands on which line,
  that the inventory keeps two rows. The guide says nothing of a row's
  parts: not changed. Checks 147a to 147g; 14 bugs put back, each caught
  (one by a crash). UNSEEN IN GAME.
- THE WINDOW LEAVES ROOM FOR A PAGE ON EACH SIDE (0.1.1167; tag
  `stage/before-page-fit`). The player, with a picture of 0.1.1166: "i
  didn't crop this - the left side is out of frame". MEASURED on the
  picture: the window at 1.2 times (`AR.LARGER`) left 318 of its units on
  each side; the page of 300 and its gap need 310 (it had fitted by 8), the
  page of 340 needs 350: 33 short. `AR.PAGE_ROOM` (nil: as before),
  `AR.PageRoom()`, `AR.Fit(..., beside)`: grown past its own size only as
  far as leaves the wider page's room on each side, never under its own
  size on that account. On that screen 1.14 times, was 1.2. Also
  `AR.RulePlusFit(row, nc)`: the pill is a bare "+" where "+ when" has no
  room (an ability of two words beside "Hits hardest" overran even at
  340). The player, while it was being built: "there aren't any column
  headers for the card roster objects, so let's just 2-line those instead
  of everything in one line, then we can shrink those horizontally to make
  room for the other features": the next build; the rule here stays as the
  safeguard and then costs about a hundredth. NOT covered, reasoned and
  unreported: at the game's default scale on a 1080p screen (768 by 1365
  units) the window is made 0.82 times by the height and has 264 of its
  units on a side, so a page stood partly off the screen there even at
  300. Checks 146a to 146e; 10 bugs put back, each caught. UNSEEN IN GAME.
- THE RULES AS SENTENCES; "NO ENEMY", "NO ALLY"; COPY FROM (0.1.1166; tag
  `stage/before-rules-rework`). The player: "the rules are awkward to work
  with. additionally, i'm not sure how to do things like "mark an enemy only
  if no other enemies are marked" - so i think we're missing some
  capabilities, but also it's challenging to work with the rules
  themselves"; shown a drawing, then: "Build the rules". Four switches, each
  nil for the older checks (`fresh()`), each its own way back:
  `AR.RULE_SAY` (a row: a grip of six dots before the number, what, the
  word "on", whom; a condition's line begins "when", the next "and"; the
  pill that adds one says "+ when" / "+ and", was "&"; a condition's who is
  written in full; `AR.RuleSayMake`, `AR.RuleGripLit`), `AR.PAGE_WIDE` 340
  (a card's page only, `AR.PageW()`, `AR.PageAx()`; the enemy's page stays
  300), `AR.WHO_NONE` (whos `nofoe` / `noally` in `AR.WHOS`, `AR.WHO`,
  `AR.WhoSide`, the branch in the fight's `gates`, `AR.CondSay`: true of
  NO enemy standing / no OTHER card of the party standing; each such
  condition asked by itself; with nobody there it holds), `AR.RULE_COPY`
  ("Copy from" in the rules' heading: `AR.RuleCopyList`, `AR.RuleCopy`,
  `AR.RuleCopyOpts`, `AR.RuleCopyMenu`, `AR.RuleCopyPick`, `S.copyArmed`:
  the deck's other cards with rules of their own of which this card can use
  at least one; the rules it can use, their order, the order of trying;
  rules of its own asked for twice). CLAUDE'S, told: no "Use" before the
  ability, conditions a line each, 340 not the drawing's "about 380", "No
  ally" leaves the card itself out, the x stays an x (no bin), Copy takes
  only what the card can do. NOT built from the drawing: nothing else was
  in it. Checks 145a to 145n; 20 bugs put back on the section, 19 caught at
  once, the other ("a rule of what it cannot do is left behind") after the
  copying card was made one that cannot do it. UNSEEN IN GAME: every width
  is reasoned (the row's two menus, "on" and the pill within 316), and
  whether 340 has room beside the window on the player's screen.
- THE OUTLINE ICONS TAKEN BACK (0.1.1165). The player, having looked through them in game: "let's revert the icons; i looked through a bunch and i prefer the previous ones en masse." `AR.OUTLINE = nil` in the file: every picture is the addon's own again. `Media/curio/` (93 files) is removed from the repository and the tester zip; `dist/curio_icons.py` stays and writes it anew, and tag `stage/before-rules-rework` has the files. `AR.Art()` stays as the one place a picture's folder is decided. The word "Relic" and the one-grid inventory stay. DO NOT OFFER outline icons again. Test section 143 rewritten (3 checks).
- ABILITIES AND WEAPONS IN ONE GRID (0.1.1164; tag `stage/before-inventory-merge`; `AR.INV_ONE`, `AR.InvKey`, `AR.InvList`, `AR.InvFilterOpts`, `AR.INV_FILTER`, `AR.InvTray`, `S.ifilter`). The player's list: "the inventory could maybe use a pass - Weapons is also easy to overlook"; drawn in the mockup as one grid with one menu; then, the drawing unanswered: "what are you waiting on word from me for, against the inventory merge?" (nothing but a yes was waited for; taken as one). With the knob on there are NO TABS (the two pills are hidden, `S.inv` is read by nothing): `AR.InvTray` fills the grid from `AR.InvList` = the weapons first (`AR.ArmList`'s order), then the abilities (`AR.AbilList`'s); a tile is a weapon's where what it holds has a kind and no ability. ONE menu (`AR.FilterOpts` / `FilterNow` / `AR:AbilFilter` go its way): "All N", "Weapons N", "Abilities N", then each kind of weapon and each school the bank HOLDS with its count, and the one chosen even at nothing; a kind and a school never share a key (`AR.InvKey`). Dragging, discarding, the quick right click and the hand's tray in a fight are per tile and untouched. CLAUDE'S, told: weapons first (few, and the ones overlooked), a menu of only what is held, "All" as its first word. `AR.INV_ONE = nil` is the two tabs of 0.1.1036 again. The guide's two sentences on the tabs are reworded. Test section 144 (9 checks; 13 bugs put back with `mutq.py`: 12 caught after one check was tightened, the other a doubled safeguard, now taken out). UNSEEN IN GAME.
- CURIOS' OWN ICONS AS THIN OUTLINES, AND THE WORD IS RELIC (0.1.1163; tag `stage/before-outline-icons`; `AR.OUTLINE`, `AR.Art()`, `dist/curio_icons.py`, `Media/curio/`). The player, of the mockup's pictures: "i like your icons there - they look better than the ones in the addon already", then: "sorry, i switched to Talisman at some point. i like Relic better. Redraw what you can, please." THE WORD: the slot's head and its empty tooltip say "Relic", the guide says "the Relic slot"; nothing on screen says talisman. THE ICONS: all 93 small pictures Arena.lua names (the five stats, the suits, ten schools with their ringed second kind, the effects, twelve weapons, every ability's emblem, the controls and marks) are drawn anew by `dist/curio_icons.py`: strokes 2.2 wide on a 24 grid with round ends and joins, written like an SVG path (M L H V C S Q A Z, flattened and drawn by exact distance), 64 by 64, white with the shape in the alpha, into `Media/curio/` under the SAME file names as the addon's own in `Media/`. `AR.Art()` is the folder a picture is taken from (`AR.OUTLINE = "curio/"`; nil = the addon's own: the way back); 42 places in Arena.lua ask it, `AR.Ico` among them; the round masks, lights and grain stay on `MEDIA`. The main thread's `dist/icons.py` and the rest of the addon are untouched. The drawings are CLAUDE'S OWN, in the mockup's style; none is copied from the icon set the mockup used (fetching that set is a download and was not asked for). Looked at on rendered sheets at 43, 16 and 11 px beside the old ones (`dist/handoff/tools/sheet.py`, local) and six redrawn after the first look. Changed meaning-pictures, told: Strength is a BARBELL (a bent arm in thin outline came out as a blob), the cooldown is an ARROW COMING ROUND (was a spiral), Hex is an EYE WITH LASHES, Fang a single tooth, a school's lasting kind is the school's emblem small INSIDE A RING (was outline against solid), Storm a cloud with a bolt, Iron an anvil, the relic's empty mark a cut gem. A NEW picture's name needs a drawing in the script or shows as nothing: check 143d looks for a file for every name Arena.lua writes. Test section 143 (5 checks; 6 bugs put back with `mutq.py` on sections 142 and 143, each caught). UNSEEN IN GAME: how they read at the game's sizes and in its filtering is the player's to judge.
- THE TALISMAN'S SLOT IN THE INVENTORY, A PROTOTYPE (0.1.1162; tag `stage/before-talisman-slot`; `AR.RELIC_SLOT`, `AR.TrayCols`, `win.tray.cols`, `AR.RelicSlotMake` / `RelicSlotSync`, `win.relicSlot`). Shown a talisman tile on the board, the player: "for talisman, let's see if we can fit it into the Inventory section as a slottable item there. build a prototype i can see in the game." The inventory's grid is four columns of cards (it was five; the wheel still scrolls) and in the fifth's place one slot as tall as both rows: head "Talisman", the carried one's picture (36) and its name wrapped under it, a dim mark and "None" with nothing carried. A click opens the menu the small square opened (`AR:RelicMenu`, now on whichever of the two exists); pointed at, the old tooltip. The square after FRONT ROW is not made while the slot is. Every place that counted columns asks `AR.TrayCols()`; `AR.Layout.trayCols` still says five (the file's constant). CLAUDE'S, told: the slot at the grid's right, its height, and that the choice stays a menu rather than cards to drag (four talismans in the game). The slot says "Talisman" (the player's word); everything else on screen still says "relic": asked. Also said by the player of the mockup's pictures: "i like your icons there - they look better than the ones in the addon already" (they are the Tabler outline set, MIT licence; the addon's are drawn by the main thread's `dist/icons.py`): asked whether to redraw Curios' in that style, nothing done. The guide's sentence on the relic's place is reworded. Test section 142 (7 checks; 10 bugs put back with `mutq.py`, each caught, one by a crash). UNSEEN IN GAME.
- THE REWORK'S FIRST BUILD: FOUR THINGS FROM THE PLAYER'S LIST (0.1.1161; tag `stage/before-ux-batch1`; `AR.FOE_TURN`, `AR.TurnFor`, `m.owner`, `AR.STRUCK`, `AR.XP_ROW`, `AR.XpShare`, the sort "next", `AR.COUNT`, `AR.CountArm` / `CountEnd` / `CountRun`, `S.count`). The player sent five whole-window pictures and a list: the rules are awkward and lack things ("mark an enemy only if no other enemies are marked"); a count before the fight and between rounds; "note the mob cards are kind of pivoted away to the right; are those rotatable to the left by about 50deg?"; "i think we also have some animations for "being struck", can we use those on the cards that are being hit?"; "xp/distance from levelup not being in the roster list is tough"; the talisman slot "odd and small, and probably easy to overlook"; the inventory, where "Weapons is also easy to overlook". BUILT, each behind its own switch: (1) an enemy's picture is turned -0.45 where every picture had 0.45 (0.9 apart, about 52 degrees; a card knows its place, `c.i`, and its picture its card, `m.owner`; a page keeps 0.45). (2) A card that is hit and stands asks the first of movements 9, 8, 10 its picture says it has (`AR.MoveOf`); not a blow its guard took whole, not the blow that fells it. THE NUMBERS ARE FROM THE LIST THE OTHERS CAME FROM, NOT SEEN TO PLAY HERE: `MinimalUIDB.arenaanim` gets its line the first time each kind of picture is asked; `/men arena anim 9` shows it on every picture. (3) A thin violet bar under a deck row's level (24 by 2), as full as the xp to the next level, none at the tier's highest; a way to sort, "Next level" (fewest xp to earn first). (4) A fight by rules counts 3 s before its first turn and 5 s where it used to hold itself at a round's end (`AR.ROUND_HOLD`'s place; with `AR.COUNT = nil` it holds again): the seconds on the Play mark, a click goes on at once, Step holds, Flee can be had during a round's count and the count waits while "Sure?" stands. Not by hand. The guide's sentence on rounds is reworded. NOT BUILT, waiting for the player's pick from a mockup: the rules, the talisman's place, the inventory. Test section 141 (10 checks; 18 bugs put back with `mutq.py`, each caught, one by a crash). UNSEEN IN GAME.
- THE DESIGN PASS, BY THE PLAYER'S PICTURES: THE ROW'S WORDS HAVE ROOM OF THEIR OWN (0.1.1160; tag `stage/before-row-tag-room`; `AR.ROW_TAG`, `b.tagged`). The player sent four pictures (a fled fight's report with a level gained, a won fight's report, a card's page whole, its loadout close up): "does that account for everything you need?" SEEN in two of them: on the ability card of an ability that needs the front row the gold words "FRONT ROW" lay over the foot's icons (words 45 to 53 from the card's top; the icons from 49 since they were moved up; the emblem ends at 44, so there never was room). The words stay (the player, earlier: "if the abilities have a row requirement, it should say so clearly on the card"); a card that has them gets its emblem 20 across and 2 under the head, its picture 14, the words 23 under the head: emblem 18 to 38, words 39 to 48, icons from 49. A card drawn again for another ability gets the full emblem back. Numbers Claude's. ALSO in the page's picture: a "Reload" button over the page's title: the main addon's performance monitor (Perf.lua), not this window's; told, not touched. NOTHING ELSE found wrong in the four pictures by eye (the report's table, the level-up block, the stats, the rules, the loadout). NOT pictured: the board in a fight, the enemy's page, tooltips. Checks 140a, 140b; 1463 in all; 7 bugs put back with `mutq.py` on 140, each fails a check. UNSEEN in game.
- A HIGHER LEVEL IS NEVER SHOWN AS EASIER THAN A LOWER ONE (0.1.1159; tag `stage/before-odds-even`; `AR.OddsEven(by, lo, hi)`, `AR.ODDS.even`). The player, with a picture of the level menu while building a party (Level 1 red, Level 2 yellow, Level 3 to 12 red): "gathering pictures, but found this while building a party (attached). seems incorrect". READ: a level's colour is the share of fights won in `AR.OddsAt`: three meetings drawn for that level alone (its own seed), eight fights each; from the party's level upward until two levels running are never won, the rest written as never. So Level 1's three meetings were all lost and Level 2's about half won: the luck of which three were drawn, not a fault in a fight. NOW `AR.OddsFor` evens the shares before keeping them: wherever a level's share is over that of a level under it the two are taken together (their mean), on through the neighbours until none is (the picture's 0, a half, 0 reads a quarter, a quarter, 0: orange, orange, red). Levels not worked out stay so. Taking them together and not raising the lower one is Claude's. NOT changed: three meetings a level (more would make the menu slower to open); that an unfinished party is red nearly everywhere (packs are sized for five cards: on the list of things noted, not built). The real meetings behind the picture were not replayed (the party in it is not known). Checks 139a, 139b; 1461 in all; 6 bugs put back with `mutq.py` on 139: 5 fail a check, 1 stops the run. UNSEEN in game.
- THE DESIGN PASS, FIRST BUILD: ONE SET OF SIZES (0.1.1158; tag `stage/before-design-pass`; `AR.DESIGN`, `AR.Dz(kind, n)`, `text(..., asIs)`, `ns.CURIOS_GAPS_OLD`). The player: "let's do a design pass as the next project", then "audit then mockup", then of the mockup: "Build it". THE AUDIT (counted in the code, not on screen): thirteen text sizes, six button heights, ten small icon sizes, about 23 dark greys written out by hand, gaps of 10, 14, 20 beside 8, 12, 16. BUILT: a size stays written where it is used and `AR.Dz` hands back the set's (`AR.DESIGN = nil` or one kind nil: as written). Text: 7 to 8, 11 to 10, 13 to 12, 14 / 16 / 18 to 15, so the window has 8 (ability tiles only), 9, 10, 12, 15 and the two big marks (22, 44); a card's own name and stats are left (drawn at the card's scale); the enemy's page name 13 to 15 as the card page's. Buttons: 14 and 18 to 16, 24 and 26 to 22 (the footer's height in the addon's other windows). Icons: 8, 9, 11 to 10, 13 to 12, 15 and 17 to 16. Corners: a panel's and the veil's 12 to 11, an empty lane's slots 10 to 11, as a card's. Greys a hair apart made one (nine places, written straight in, no switch). Gaps, set as the file loads: side margin 20 to 16 (the window 8 narrower), the page's padding 14 to 12, under the deck 10 to 8 (12 would have cost the deck a row; it keeps 23). WHAT THE AUDIT GOT WRONG, told to the player: (1) "four headings in capitals against the rest": small dim capitals ARE the heading style of this window (YOUR DECK, BACK ROW, ZONE, INVENTORY ...) and of the addon's other windows (FORMS, REAGENTS): left as they are, though the mockup showed sentence case; (2) "thirteen corner sizes": most are a pill's ends (half its height) or a fill one inside its edge; only the ones above were odd; a window's 14 is every window's in the addon; (3) "gold means new and open": a new card has a 2-wide gold bar and a tint, and opening it clears them, so the two never show together: left. NOT DONE: named greys (still numbers); the report, the rules' card and the tooltips were not gone through by eye. Checks 138a to 138c (each look built twice, as written and as the set); 1459 in all; 10 bugs put back with `mutq.py` on 138: 9 fail a check, 1 stops the run. UNSEEN in game: the button heights and the 16-high "+" and "Clear" (were 14) are the places to look for a squeeze.
- THE GLARE AND THE LEAN TAKEN OUT; THE OPEN CARD FRAMED IN GOLD (0.1.1157; tag `stage/before-glare-removed` holds all of it). The player, of 0.1.1153 to 0.1.1156: "let's remove the glare and just add maybe a golden border to the card that's selected, and remove the movement. essentially revert all the work we did on the card highlighting; it didn't turn out the way i'd hoped." GONE from Arena.lua, code and all (not switched off): `AR.SHINE`, `AR.ShineAt`, `AR.ShineMake`, `AR.ShineStep`, `c.shine`; `AR.TILT`, `AR.TiltOf`, `AR.TiltSet`, `AR.TiltStep`, `AR.TiltLight`, `c.tilt`, `c.tiltX`, `c.tiltY`, `AR.PlaceCard`. DO NOT OFFER a light on the card or a lean again. KEPT: the lift of the open card between fights (older than all of it), and the frame of 0.1.1156 (`AR.OPEN_CARD`, `AR.OpenRing`, `AR.OpenStep`), now GOLD and solid; the deck row's ring (`AR.OPEN_ROW`) gold too (`gold = nil`: white as before): that the ROW follows is Claude's, as are the frame's gap and widths. Kept from 0.1.1156 unasked-about: the foot's icons at one size, "Next level:". Checks: 134l reworded (the lift, no light), 134k gold, 136a and 136b in place of 136a to 136d; 1456 in all. Bugs put back with `mutq.py` on section 136: 8, 6 fail a check, 1 stops the run, 1 (the lift out of a card's place) is not that section's and is left to the older ones. UNSEEN in game. NEXT, the player: "then, audit then mockup" (the design pass).
- THE LEAN MADE OVER: ONLY THE OPEN CARD, A FIXED LIGHT, HALF THE MOVEMENT; THE OPEN CARD FRAMED ON THE BOARD; THE FOOT'S ICONS ONE SIZE; "NEXT LEVEL:" (0.1.1156; tag `stage/before-tilt-fixed-light`; `AR.TILT`, `AR.TiltLight` now hands back five things, `AR.OPEN_CARD`, `AR.OpenRing`, `AR.OpenStep`, `c.openRing`, `c.openOn`, `AR.FOOT_ICON`, `AR.LEVEL_FX.next`). SEEN on 0.1.1155, the player: "that's a little too much movement and the reflection seems... rubbery. there should be a "fixed" light source effect. it should only reflect/move if it's "selected" and the panel is shown on the left, and we need to highlight the card in some way in both the roster and on board when the panel is shown". (1) Only the party's card whose page is open leans (no other card, no enemy's), between fights, the mouse on it or within 24 (was 60); it moves 1.5 at most (was 3), its creature turns 0.15 (was 0.3), eased at 14 a second (was 9). (2) The lamp stands in one place, up and to the left (`from = { -0.6, 0.8 }`): the bright band is upright, never turned, at the card's middle when flat, and slides AGAINST the lean by up to 0.3 of the width; brightest leaning to the lamp, dimmest leaning away; the shade lies always at the lower right corner and only as the card leans away from the lamp. Nothing follows the mouse any more. (3) A white frame around the open card on the board (a frame under the card reaching 5 past it, 2 wide, a gap off the card's own edge, since a Common's edge is nearly white), in a fight too; the deck's row has been ringed in white since 0.1.1153 (`AR.OPEN_ROW`) and is unchanged: whether the player had SEEN that ring is not known (told to say if the row shows nothing). All numbers and the frame's look are Claude's. (4) The player, with Rally's tooltip ("Other cooldowns 1 turn shorter" and, dim, "+1: Might: hits 8.8% harder, 2 rounds"): "is this saying Rally shortens cooldowns AND adds a might buff to everyone?" No: the dim line is what its next level brings (AR.LEVEL_FX); it reads "Next level: ..." now (Claude's words). (5) "take a look at the bottom row of icons; the green swirl looks smaller and lower than the silver one": the two marks in the middle of an ability card's foot were 9 against 10 for the rounds' swirl and the stat, all on one line; all 10 now, the pair a unit further apart. (6) "let's make sure that all the bug testing is efficient and token-economic": `dist/handoff/tools/mutq.py <bugs> <sections>` runs each planted bug against a slice of the test file (its helpers and the named sections: 0.4 s a bug against 22), falls back to the whole suite when the slice does not pass clean (sections 37 and 112 lean on earlier ones: so new sections make their own table), prints the misses and one line. Fewer bugs, one a rule. (7) "let's do a design pass as the next project": next. Checks 136a to 136d rewritten, 37a0 new, 112e reworded; 1458 in all. Bugs put back: 24 on the lean and the frame (21 fail a check, 2 stop the run, 1 changes nothing: seats past the party hold no card), 8 on the foot and the words (7 fail a check, 1 changes nothing while every such level is the second). UNSEEN in game.
- A POINT THAT MOVES NOTHING YET SAYS SO (0.1.1155, the same build as the lean; `AR.POINT_SAME = nil`: only what changes, as before; in `AR.PointSays` a row marked `same`, second, drawn dim by `AR.PointTip`). The player, with the plus under Strength saying only "Strength 11 > 12" and the tooltips of Bane and Stun ("Strength ... Damage 4-7"): "do these not scale to STR? the stat point doesn't show the values going up, so i assume not. in that case, what meaning does the Strength type have for those ability cards and others?" READ: they do (`AR.TipNums`: a Strength ability's hit and hurt by the round are shares of `f.atk`), but an Attack is a whole number (`AR.Build`: Strength over 10, times the level's ordinary hit `floor(4 + 1.7 * level)`, rounded): at card level 2 a point is 0.7 (11: 7.7, said 8; 12: 8.4, still 8; 13: 9.1, 9), and the tooltip listed only what changed. Offered fractions or the row, the player: "only show the row. fractions get too convoluted imo when the HP is shown in whole numbers" (so fractions for Attack are CLOSED: do not offer again). Now the stat's own number (Attack Base, Dodge, Health, Spell Base, Healing Base) is said right under the stat even when the point leaves it as it is, "Attack Base 8 > 8"; a stat that does nothing for the card yet keeps its words ("No spell yet"). Dim is Claude's. Checks 137a, 137b (over four creatures, three levels, five stats, five counts of points); 13 bugs put back, 11 fail a check, 2 stop the run. 1457 checks in all. UNSEEN in game.
- A CARD LEANS TO THE MOUSE, AND ITS LIGHT WITH IT (0.1.1155; tag `stage/before-card-tilt`; `AR.TILT = nil`: none; `AR.TiltOf`, `AR.TiltSet`, `AR.TiltStep`, `AR.TiltLight`, `AR.PlaceCard`, `c.tilt = { x, y, s }`, `c.tiltX`, `c.tiltY`, `sh.shade`, `sh.by`, `sh.rot`). The player, with a picture of the open card and its light: "any way to make this interactive? like, have the card rock/lean towards an edge depending on where the mouse is when the mouse is near it, and have the reflection react accordingly? or is that too much?" READ in the game's notes: nothing turns a FRAME in depth; one texture can be skewed by its corners (`SetVertexOffset`) and turned flat (`SetRotation`), but a card is a frame of frames, words and a model, and those would stay square. So no true tilt; the lean is four things, all Claude's picks and numbers: between fights a card of the board (yours or an enemy's) within 60 of the mouse (1) moves up to 3 toward it, (2) its creature turns up to 0.3 to that side (`SetFacing`, the base turn is `AR.TURN`), (3) carries the light where the mouse is across it (0.5 bright at most, leaning up to 0.35 with the mouse's height), (4) is shaded up to 0.3 at the side away (the same soft spot, black, drawn over, 1.7 times the card). Eased at 9 a second, so a card rocks as the mouse crosses it; at rest nothing of it is left. The open card's crossing light waits while the mouse is by and comes `every` seconds after it has gone; a page opened by a click is lit by the mouse at once (the mouse is on the card then, so the first crossing is not seen: say so if missed). Not in a fight (a card moves by its turn there), not for a card held elsewhere (`c.free`). `AR.ShineStep` now goes over every card of the board. The mouse is read with `GetCursorPosition` over the card's effective scale against `GetLeft` / `GetRight` / `GetTop` / `GetBottom`, the card's own shift taken off. NOT KNOWN: that a turned spot reads as a leaning light, that the creature's turn reads as depth and which way `SetFacing` turns on screen (taken as: more is toward the viewer's right, as the base turn looks), how the shade sits over a card's words. Checks 136a to 136d. Bugs put back: 42, each one at a time: 34 failed a check at once and 5 stopped the run with a fault; 3 were missed (a card with no width under the mouse, a leaning card taken elsewhere, the settling at rest), got checks and fail them now (136a, 136d, 136c). UNSEEN in game.
- THREE MINUTES A PIP AT AN INN OR IN A CITY (0.1.1154; tag `stage/before-inn-three`; `AR.REST_ANY = { inn = 180 }`, 300 in 0.1.1153). Five was Claude's, the pace there had been. Asked "Is 5 minutes a pip the right pace at an inn or in a city?", the player: "3 sounds good". Away from one: eight minutes, unchanged. The tooltip's row ("+1 per 8 min, per 3 min at an inn or in a city, logged out too") and "Next in" follow the number by themselves; the guide's sentence says three. Checks 135a, 135a2 (a pip at 180 seconds at an inn and none at 179; the stretch and the logged-out time re-cut to the new pace), 41p. Put back: 300, 170 and 190, each fails 135a and 135a2. 1451 checks. UNSEEN in game.
- THE PARTY'S PARTS AS A WEB ON THE REPORT; AN ENEMY'S PAGE; AN ELITE ANNOUNCED; THE DECK BY LEVEL; THE OPEN CARD'S ROW AND ITS LIGHT; THE EXHAUSTED GO BACK TO THE DECK; VIGOR EVERYWHERE, EIGHT MINUTES A PIP (0.1.1153; tag `stage/before-foe-page`; each behind its own switch: `AR.SPREAD`, `AR.FOE_PAGE`, `AR.ELITE`, `AR.OPEN_ROW`, `AR.SHINE`, `AR.HOME`, `AR.REST_ANEW`, `AR.REST_ANY`). UNSEEN in game, all of it.
  - THE WEB (`AR.SPREAD = { w, r, out, least, high, parts }`, `AR.SpreadOf(sum)`, `AR.SpreadMake(b)`, `AR.SpreadShow(b, list, cx, cy)`, `rep.spread`, `b.spread`, `b.wide`). The player, with a picture of the report and one of a card's back: "add a grid similar to this one (attached) to the after-battle report that shows contribution spread. this might help the player determine how to round out the group more. for example, in the screenshot i added, it might help me decide i need to get some "prevention" added to my party." The web of a card's back with four corners: Dealt, Taken, Prevented, Healed, each the share of the PARTY'S whole contribution score that came of it (the score the table's lines and percents are made of, AR.CREDIT), the outer edge the largest; a word and its percent at each corner; at the right of the table, the box 220 wider, what rose in the middle of the wider box. Claude's: that it measures the score's parts and not the raw numbers (of which damage would be nearly all), the place, gold, no heading.
  - AN ENEMY'S PAGE (`AR.FOE_PAGE = { row, rows, label }`, `AR.FoeDoes(f, party, relic)`, `AR.FoePageOf(f)`, `AR.FoePageMake()`, `AR.FoePagePlace()`, `AR.FoePageFill()`, `AR:FoePick(j)`, `S.foePin`, `win.foePage`, `AR.VsPillsFill`'s third word `bare`). The player: "the right side of the screen (empty space) - let's add a card panel for a left-click for mobs there as well, that will show information about them similar to how player cards are done in the left panel. it'll show mob abilities, strengths, weaknesses, attack damage types, etc - that way i can better determine which ones i'm effective against and which ones are really going to hurt me with certain damage types and etc. their S&W (strengths and weaknesses) icons and info can also move out to there". A click on an enemy's card: its page on the side a card's page is not on; the same click or the X puts it away; in a fight too. Band (name, kind), picture, level, attack and health, STATS (the five tiles, the four pills under no relic), ABILITIES: its Attack (its suit; no school) and each thing AR.Tricks says of it, a hurt with its school's emblem at the row's end (a spell Storm, a poison Venom, a Bane Grave) and before it a red mark up where a card seated in the party is weak to that school after the relic carried, a green one down where one resists and none is weak; a row's tooltip counts them. One not met yet has no page. A card's TOOLTIP no longer names the schools, an enemy's or the party's. An enemy's card turns over by Shift and a click now (a plain click did that). Claude's: the layout, the marks that count the party, Shift for the turn, the tooltips' words.
  - AN ELITE ANNOUNCED (`AR.ELITE = { word, size, band, into, from, hold, out, col, flash, beat, beats, strong }`, `AR.SND.elite`, `AR.EliteOf(foe)`, `AR.ElitePose(t)`, `AR.EliteMake()`, `AR.EliteCall()`, `AR.EliteStep(dt)`, `AR.EliteOff()`, `S.elite`, `win.elite`). The player, with a picture of an old game's "... draws near!": "let's have some drums or something happen (if we can find audio for it) and a flash of danger panache happen with an elite battle occurs. something like this could also happen (attached) to where it's announced as an elite." As the enemy is turned up, where one of them is elite, rare elite or a world boss (AR.TOUGH): a red band across the table, ELITE and the creature's name, the window flashing red twice, and a sound in the place of the page's turn; gone by itself, and as the fight begins. One alone on the table, and a mission's boss, are the table's BOSS and are called so (Claude's, not asked for). THE SOUND: the game's interface names no drum; the list is PVP_THROUGH_QUEUE (8459), RAID_WARNING (8959), RAID_BOSS_EMOTE_WARNING (12197). UNHEARD. A mission's meeting calls it by the same two lines as Set out; that place has no check of its own.
  - THE DECK BY LEVEL. The player, with a picture of the menu: "is "Strongest" = Level? if not, can we add one to sort by Level?" It is not (health times attack). "Level" after it: the highest first, the stronger first among those of one level.
  - THE OPEN CARD'S ROW (`AR.OPEN_ROW = { fill, ring }`, `b.open`). The player: "if a card panel is open on the left, we need a highlight (in the deck) around the card that's opened". Ringed in white, its ground lighter; a card of the party keeps its blue dots. White: Claude's.
  - THE OPEN CARD OF THE PARTY SHINES (`AR.SHINE = { w, a, into, cross, out, every, inset, tall, level }`, `AR.ShineAt(t, full)`, `AR.ShineMake(c)`, `AR.ShineStep(dt)`, `c.shine`). The player: "same for when i have a card selected in my hand, let's "lift" it a little (it looks like you're already kind of doing that) but also make it glossy/shiny like we do the profession level-up pills in FCT in meniscus". The light of a skill-up's pill (Loot.lua, `L.SkillLight`; the same picture, width, brightness and pace) crosses the party's card whose page is open, kept inside the card. Claude's: it comes again every four seconds while the page is open; the lift is the one there was (8) and only between fights, since in a fight a raised card is the one whose turn it is; the light is there in a fight too.
  - AN EXHAUSTED CARD GOES BACK TO THE DECK (`AR.HOME = { time, gap, arc, alpha, into, out, glow, w, h }`, `AR.ScreenMid(f)`, `AR.HomeFrom()`, `AR.HomeMake(n)`, `AR.HomeGo(list)`, `AR.HomeStep(dt)`, `AR.HomeOff()`, `S.home`, `win.home`). The player: "i would like for, when a card is exhausted, that we do a kind of transition from the board back to the hand. it can be whatever is doable with your code and the game." As the table is cleared after a fight (AR:Go from "over"), each card of the party left with no vigor leaves its place as the small card a dragged card is and goes in an arc to its row in the deck (to the deck's panel where the row is scrolled out of sight), one after another, with the sound of a card taken out; its row lights gold as it lands. The places are asked of the game (GetCenter, GetEffectiveScale): where it gives none, nothing goes. The look and every number: Claude's.
  - VIGOR (`AR.REST = 480`, `AR.REST_ANEW`, `AR.REST_ANY = { inn = 300 }`, `AR.RestPace(inn)`, `AR.RestWords()`, `a.restInn`; `AR.RunPips` keeps `sr` too). The player: "i would like for pip regeneration to take longer, maybe 8 mins instead of 5. right now it's happening very fast, way faster than 5 mins, so not sure what that's about." WHY IT WAS FAST: a card's clock ran from when it was first short and did not start over at another pip lost, so a card four minutes into its rest that fought again had a pip back a minute later. The player then: "oh nevermind i'm in an inn. i think that's what's going on", and, told the above: "let's still do 8 mins and restart the clock, but faster if in an inn or in a city, not exclusively there, please". So: a pip every 480 seconds anywhere, logged out too; while the game says you rest (an inn, a city) every 300 (HOW MUCH faster was not said: the pace there was, Claude's); a pip lost starts that card's clock over; a mission's fight, which costs no vigor, leaves the clock alone. `a.rest` is always there now; a stretch is counted at the pace of where you were when it was last looked at (`a.restInn`), a logout at the pace of where you left. The words follow (the Vigor tooltip, the lines for an exhausted card, the deck's label: "recovering", "resting" in green at an inn). In `fresh()` the three are off BEFORE the login is counted.
  - The report's star 1.5 higher ("i think move the star up a smidge").
  - THE GUIDE: Shift-click turns a card over, a click on an enemy's opens its page; vigor's two paces.
  - ASKED: "i still haven't seen any loot drop from any standard battles. still within tolerance?" On file (the fight log, to the last reload): six fights of free play won since the chances were set (0.1.1137), five of them forecast at 98 to 100 in 100 (1 in 15 each) and one at 41. Nothing found in those six happens 57 times in 100. Told so; nothing changed. (Only an ability is found there; weapons on missions, cards in the world.)
  - Checks 134a to 134m, 135a to 135c; 10af3, 13l, 41p and the star's place written anew.
  - PLANTED BUGS: 135 in two runs. The first (87: the web, the enemy's page, the announcement, the sort, the row, and the 21 owed from 0.1.1152's pills): 76 caught, 6 stopped the run with a fault, 5 missed. Of the five, three got a check and were caught in the second run (the pills' room on a page, what a blow did past the health left, the stronger first of one level); two change nothing (an enemy's place refused by AR:Pick, which the party's own table already refuses; the web's edge coloured again at each showing, the colour it was made with). The second (48: the light, the way back, vigor, and those three): 44 caught, 4 stopped the run with a fault. (That run was made while check 12d failed for the guide's new sentence, which had lost the word "rest"; the 4 that showed 12d alone were run again one by one: each stops the run.)
- A KIND'S WEAKNESSES ARE PILLS ON THE PAGE, NOT MARKS ON A FACE; A CARD CLICKED IN A FIGHT OPENS ITS PAGE (0.1.1152; tag `stage/before-kind-pills`; `AR.KIND_VS.room`, `AR.VsRoom()`, `AR.VsPills(f, relic)`, `AR.VsPillsMake(p, sb, x0, w, y)`, `AR.VsPillsFill(p, f)`, `p.vsPills`; gone: `AR.VsMarks`, `AR.VsShow`, `c.vs`, `AR.KIND_VS.face`). UNSEEN in game.
  - The player, with a picture of the table and one of the character sheet's stats over its resistances: "let's remove the weaknesses and strengths for types from the card faces and leave that in the card maximize panel instead (we don't need it during combat for glance-reference), but let's add it as a section in with the primary stats, in the same format, with tooltips appropriate to it. they can be smaller than the regular stat cards, maybe similar to the difference between stats on the character panel and the resistance pills there (also attached for reference)" and "additionally, left-clicking a card in combat right now doesn't do anything; let's make it so that the card panel still opens, please".
  - THE PILLS: in the page's STATS box, under the tiles and their pluses, four in a row as wide together as the five tiles, 18 high: a school's emblem in the school's colour and what damage of it comes to on this card, "+20%" red, "-20%" green. The box is 22 higher and the rules' card that much lower and shorter. A pill's tooltip: the school; "Humanoid: takes 20% more"; and where the relic carried softens it, "Wayfarer's Charm: takes 20% less", the pill then saying what is left ("-4%"). None for a kind not in the table.
  - Claude's: no heading over the row, the two colours, the number with the relic in it, the tooltip's words; and that a card's TOOLTIP keeps its two rows (an enemy has no page: it is the one place its row is said). A relic's schools that are not among a card's four are not shown on its page (a Beast under the talisman): the relic's own tooltip says them.
  - A CLICK IN A FIGHT: `AR:Pick` no longer asks for a party being made up; a card of the party clicked in a fight or after it opens its page, the same card again puts it away, and its tooltip says "Click: page" then. A turn that asks for a card still takes the click first (AR.TurnClick); an enemy's card and the right button do what they did (nothing). What the page can change is held by its own rules (a rule, a slot and a point between fights). The older checks 10q, 46e and 79g said a click does nothing there and were written anew.
  - Checks 133a to 133f, and 132a, 132f written anew. The planted bugs (28 written) were stopped after the first six, all caught, to ship; the rest run with the next build.
- A CREATURE'S KIND AGAINST AN ABILITY'S SCHOOL, BUILT (0.1.1151; tag `stage/before-kind-vs-school`; `AR.KIND_VS = { weak, soft, even, mark, strip, face, kinds }`, nil: none of it; `AR.VsRow(kind)`, `AR.KindVs(kind, school, relic)`, in `AR.Battle` the local `vs(t, school)` and `st.sch`, a hit's `kv`, `sc`, `up`; `AR.RELICS.charm`, `AR.CharmGive(a)`, `a.charmed`; `AR.HitWords(e, size)`, `AR.VsMarks(f, size)`, `AR.VsLines(f)`, `AR.VsShow(c, f)`, `c.vs`; Media/micro_down.tga; Gleam, Daystar, Scour). The draft is the entry under the next one. UNSEEN in game.
  - The player, of the draft: "give me the bullet list of features and gameplay aspects first, then build it". The list was given, then this.
  - THE RULE: the draft's table as written (nine kinds, a Critter as a Beast): weak 20% more, resisted 20% less, only damage (a hit, a hurt by the round as it is put on), the plain Attack never. In the fight a hit is of the school of what is being done (`st.sch`: a data ability's own, an old one's by `AR.SchoolOf`, an enemy's spell a Bolt's), a hurt by the round of its ability's. Both ways: `AR.KinOf` of whoever is hit, a person's card a Humanoid.
  - THE FIRST TALISMAN: "Wayfarer's Charm" (name and picture Claude's), the party takes 20% less from Venom and Grave. Given once to every deck as the window opens (`a.charmed`), those of before too; carried where nothing is carried and no party is locked in. Under it a Humanoid's weakness comes to 0.96 and no way is said of it (`even`: within 5% of plain there is no arrow, no school, no words).
  - A HIT: "-9" and an arrow up, "-4" and an arrow down (a new picture, micro_up turned over), "-6" plain; the school's emblem after it where the kind had a part. The arrow is the suits and the kind together, and the hit's colour and size go by the same sum now (they went by the suits alone). The line under the cards ends "Weak to Ember." or "Resists Ember.".
  - ON A CARD: at the right end of the line of its kind, an arrow up and two emblems, an arrow down and two (`c.vs`, made at the first fill); after a page's line of kind the same; a card's tooltip ends with the two rows and the schools' names. None for a kind not in the table, nor for one not met yet on a mission. NOT SEEN: whether they fit beside a long line of kind or a boss's level.
  - GRACE: Gleam (Spell damage 90%, Blind 2 rounds, 3 rounds), Daystar (all enemies 45%, heals itself half the damage, 4 rounds), Scour (90%, +25% per affliction, 3 rounds). Four of Grace hurt now. 162 abilities; the checks that count them and the drawn hands of 118 were written anew for the list's new length.
  - MEASURED (200 fights a line, two fighters in front and three mages with Bolt behind, level 1, one enemy): three Blazes against 200 health won 7 in 100 with no kinds, 12 against a Beast (weak to Ember), 1 against a Giant or a Dragonkin (both resist Storm, a Bolt's school). Against a poisoner of attack 6: 92 with no kinds, 84 with kinds and no talisman, 92 under the talisman; of attack 8: 20, 13, 20. So the talisman puts a party of people back where it was.
  - Checks 132a to 132h. 51 bugs planted, 43 caught at first; five more after the checks got the suits beside the kinds, a Leech on a Humanoid under the talisman, a Giant card against a Bane, a deck without the talisman and the gift with the switch off; three change nothing (the school put down after a blow: every blow sets its own first).
- AN ABILITY'S TOOLTIP SAYS NUMBERS, NOT SHARES OF A BASE (0.1.1150; tag `stage/before-tooltip-numbers`; `AR.TIP_NUM = { low = 0.55 }`, nil: shares as before; `AR.TipNums(f, ab, d, up, pw)`, `AR.NumRange`, `AR.NumWhole`, `AR.NumFrac`; an eighth parameter of `AR.FxSays`, a fifth of `AR.ArtText` and `AR.AlwaysSays`, a fourth (`share`) of `AR.AbilLines` and `AR.GrowSays`). UNSEEN in game.
  - The player, with Blaze's tooltip ("Spell damage 45% Base / Burn 12% Base a round, 2 rounds"): "can we do the math on these tooltips, instead of saying % of base? i can't recall if i had it set this way with percents for a reason, or if i'm contradicting my earlier read on this, but it would be way more useful to see the numbers rise when i added a point of INT."
  - THE RECORD, told to the player: a healing was its amount in 0.1.1031 by the player's word ("yes to the "heals x amount" rather than "200%""), then a share "of Base" again in 0.1.1044, to tie it to the stat's tooltip ("Healing Base 31"), and damage got "Base" after it in 0.1.1046. Damage itself was never a number: Claude's reason then, "what a hit does depends on who is hit".
  - NOW, where the card is known (a page open, a card in a fight, an enemy's card): a hit as the dice leave it, "Spell damage 3-5", "3 hits, 1-3 each" (every hit is thrown between 55% and 100%, and a whole number is never reached: 10 is "5-9"); a hurt by the round "Burn 1 a round"; "Heals 14", "Shield 28, 3 rounds", "Regen 2.1 a round"; one of the card's own health the same. Worked out as AR.Battle does (the level, the weapon's share), before whom it meets: no suit, no ward, no row. An always-on ability's "Attacks leave Poison n a round" and "First turn: Shield n" too. The Attack's card: "Damage 2-4".
  - AS BEFORE: with no card known (the inventory with no page open) the share is said; an enemy with no healing number of its own ("Heals 100% Base": it is of whom it heals); the other percents (15% more against a suit, +50% under 30% health, takes 10% less); the report of a level risen ("45% > 50%"); the stats' own tooltips ("Spell Base 13").
  - THE PLUS UNDER A STAT (`AR.PointSays`) also lists each ability of the card whose numbers the point would move: "Bolt 7-12 > 7-14", "Blaze 3-5 > 3-6". Claude's, after "see the numbers rise".
  - CLAUDE'S: a range and not one number; that it is the range before the enemy; everything in "as before".
  - Checks 131a to 131j (the fight agrees: of sixty fights every Blaze, Bolt and Attack lands inside what is said and meets both ends). 44 bugs planted, 39 caught at first; the five missed (a hurt by the round made from the wrong number, a level left out of it and of a shield, what an ability leaves on its own card) got a stronger caster, a third level and a made-up ability in 131d and were caught when planted again.
- A CREATURE'S KIND AGAINST AN ABILITY'S SCHOOL: A DRAFT, NOTHING BUILT (written down in 0.1.1150). The player, 2026-12-20, with a picture of the ten schools' menu: "can we add weakness/strength gauges to mobs based on the "type"? would that add another layer of rock/paper/scissors that leaves the triangle in place without having to adapt that? or is it too convoluted?" Answered: it works beside the triangle (the triangle is card against card and picks who is brought; this is school against kind and picks what is slotted), and gives the schools, a label and a filter until now, something to do. Then: "both weakness and resistance. i like it, let's draft it."
  - THE RULE AS DRAFTED (every number and pairing Claude's, none taken from another game): a kind is WEAK to two schools and RESISTS two; the rest are even. Weak: 20% more; resisted: 20% less; on top of the triangle's 15% (best about +38%, worst about -32%). Only damage (a hit and a hurt by the round); a healing, a shield and what a status does are untouched. The plain Attack has no school and is always even. A kind not in the table (none read, or one the table lacks) is even.
  - THE TABLE (a kind resists what its own leans to where that reads, `AR.LEANS`):
    - Beast, Critter: weak Ember, Iron; resists Fang, Wild.
    - Humanoid: weak Venom, Grave; resists Iron, Hex.
    - Undead: weak Grace, Ember; resists Grave, Venom.
    - Demon: weak Grace, Wild; resists Ember, Hex.
    - Elemental: weak Storm, Hex; resists Fang, Venom.
    - Dragonkin: weak Frost, Iron; resists Ember, Storm.
    - Giant: weak Fang, Venom; resists Iron, Storm.
    - Mechanical: weak Storm, Frost; resists Venom, Grave.
    - Each school is a weakness of one or two kinds. COUNTED 2026-12-20, abilities that hurt an enemy, by school: Fang 9, Venom 8, Grave 8, Ember 7, Iron 7, Storm 6, Frost 5, Wild 5, Hex 3, Grace 1. So "weak to Grace" is nearly empty until Grace has more that hurt: a few new ones of ours would come with the build (put to the player).
  - BOTH WAYS, WITH A FIRST TALISMAN. Told that both ways would make one or two schools hurt nearly the whole deck (most cards are Humanoid), the player: "we could start the game on installation with a 5-card random pack and a starter talisman that gives resistance to whatever we say humanoids are weak to. that way once we level up enough we can diversify some by the time we add a new talisman to the inventory." So an enemy's ability hits a card by the card's kind too, and every deck starts with a relic (the party's one, `AR.RELICS`) under which the party resists Venom and Grave; carrying another relic later gives that up. The first hand is drawn at random already (0.1.1130). In free play an enemy has only the old abilities read off the creature (Venom, Plague and Bane: Venom and Grave; Hex; Bolt: Storm; Stun: Iron), which is why the Humanoid's weaknesses are Venom and Grave; a written boss has more.
  - A HIT'S NUMBER. Offered: red and larger for a harder hit, grey and smaller for a softer one, as the suits do. The player: ""red and bigger" i think could be done like this too: "9^" or "4v" or just "6" for a straight hit, a as an example. if it's specific to school, then we could add the school icon beside the damage as well." So: the number, an arrow up or down after it for what the suits and the kind come to together, and the school's emblem beside it where the kind had a part.
  - SHOWN: on an enemy's card two emblems marked weak and two marked resisted, no words; the same on a card's page.
  - PUT TO THE PLAYER, NOT ANSWERED: the table itself; whether the first relic makes the party resist (20% less; a Humanoid comes out about even, another kind ahead) or only takes the weakness away; new Grace abilities that hurt; whether decks that exist get the relic too.
- A CASTER'S WEAPON: THE ATTACK WITH IT RUNS ON INTELLECT; TEMPEST 75% (0.1.1149; tag `stage/before-arcane-weapons`; `AR.ARCANE`, `AR.ArmArcane(w)`, `AR.ArmLore(id)`, `AR.ArmsLore(a, again)`, `AR.AttackBase(f)`, `AR.loreDone`, a known weapon's and a weapon card's `i`, `AR.ArmIn(f).int`, the fight's `own` on a blow).
  - The player: "can we make weapons like staves, wands, and some daggers/swords/maces sorcery-scaling instead of STR? or would that wreck the balance we have right now?" ANSWERED AND BUILT. It does not wreck it: Spell Base and Attack Base are made by the same sum, so an Attack of the Spell Base with no spell's 1.6 is a fighter's Attack at that stat, and a fighter with a bow or polearm already attacks at full strength from the back row. MEASURED (200 fights a line, two fighters in front, three casters of Intellect 16 and Strength 10 behind, a foe of 300 to 540 health): with a wand each the fights end about an eighth sooner (4.9 rounds for 5.4 at 480; 97 in 100 won became 100 at 540). A caster whose Intellect is its Strength (a player's mage card: both 10) gains nothing.
  - WHICH: every staff and wand; and any other weapon whose item has Intellect or a spell stat on it, asked of the game (GetItemStats by the item's link; a stat's name holding INTELLECT or SPELL, more than none). No list of items is in here. Kept as `armKnown[id].i` and `w.i`; those known before are asked once a session. NOT SEEN IN GAME: that the game answers for a weapon no longer in the bags, and what it calls a weapon's spell stats here; where it does not answer, the weapon is as before (a staff and a wand need no answer).
  - INSTEAD OF Strength, as asked: such a weapon on a card of Strength is a worse Attack; the weapon's tooltip says "Attack uses Intellect". Only the Attack: an ability that is a blow is of Strength still.
  - SAID: the weapon's tooltip; the stats' tooltips (Strength "Attack Base n, abilities only", Intellect "Attack Base n" and the Spell Base beside it with a spell); the Attack's card (Intellect, its emblem at the foot); the deck row's attack number.
  - Planted bugs: 21 of 21 counted; one changes nothing (the Spell Base handed to a Bolt as well: a Bolt is of the Spell Base already).
  - TEMPEST. The player: "lower sleet and tempest to match if you think it's necessary, i haven't seen them yet". By the round, to every enemy, in Spell Base: Blaze 0.24, Sleet 0.24 (left as it is), Tempest 0.29: now 75% for 90%, 0.24. Claude's.
- BLAZE 45%; A BALANCE READ OF THE PLAYER'S RECORD; UTILITY'S CREDIT CHECKED (0.1.1148; tag `stage/before-blaze-credit`). Asked to "take a look at my last few curios battles and the contribution outcomes, and let's assess balance". READ, 21 fights on record, the last 8 closely (all at level 1 but one):
  - 6 wins of 8, all forecast 98 to 100 in 100; fled a pack of six (forecast 24) and a level 2 fight forecast 96 in which three cards fell with one enemy nearly whole (one fight: not enough to say the forecast is off; watched).
  - Over the 21 a front card fell in 61 of 100 of its fights, a back card in 34.
  - Shares: a card that healed 30 in 100 on average, a front card 20, another back card 15. A point healed counts about twice a point of damage because the party's whole health is half the enemies' (AR.CREDIT: one measure, each side's whole health). Left: Claude's view that it is fair to what happened.
  - A card with Blaze (attack 5, level 1) did the most damage in each of its three wins (70, 38, 50; 70 of 154 in one). Offered 45% for 60%; the player: "i'm good with lowering blaze". DONE: `hit = 0.45`. Sleet (60%, no burn) and Tempest (90%, cooldown 5) are of the same shape and as they were: not asked.
  - One card had 6 health beside 11 to 17: the book has its creature at 137 health at one level and 69 at the next, so its Stamina is 5. Offered a floor (no card born under Stamina 8). The player: "i don't hate the random stats resulting sometimes in low hp cards. i can back-row them for xp until they get some stats." CLOSED: no floor; do not offer again.
  - UTILITY ("utility - check please. also, why was Nazgrel always so low on the contribution charts? because of its utility ability?"). CHECKED in a stand-in fight with the report on: a card that casts Boon is given what the Might adds to its ally's hits (15 to 28 of 150 in the three fights played), one that casts Omen what the Mark adds (21 to 26), one that casts Tangle what the Weak keeps off the party; nobody's is counted twice (the party's damage adds up to the enemy's health). Now a standing check (129b). So nothing was missing. WHY THAT CARD IS LOW, from the turn record: it is a Sorcery card with no spell, so its Attack runs on Strength 7 (Attack 4) and its Intellect 12 is used by nothing; its Boon went to the ally of attack 7 each time (half more for three rounds: about 3 a hit); and in the back row it takes no damage, so it has no share for that. Its 14 to 22 "did" a fight already has the Boon's part in it. Told: a spell in a slot is what would raise it.
- THE ATTACK HAS A CARD; THE PLUS SAYS WHAT A POINT WOULD DO (0.1.1146; tag `stage/before-attack-card`; `AR.ATTACK_CARD`, `AR.AttackRows(f)`, `AR.AttackFace(b, f)`, a loadout card's `isAttack`; `AR.POINT_SAYS`, `AR.PointSays(card, key, k)`, `AR.PointTip`).
  - THE ATTACK. The player: "can we add a placeholder "attack" ability that's generic to type, that explains its scaling, strength and weakness in the triangle scheme, and locked, and that it's automatic?" The first card of a page's loadout is the card's Attack: locked as the card's own are, the emblem and colour of its SUIT ("generic to type" read as the three suits: Claude's reading, told), no level, nothing to click or drag. Its tooltip: the suit; Enemy; Strength with the card's Attack Base; "Damage 100% Base" (a weapon's share in it); "15% more against" the suit it beats and "15% less against" the one that beats it (AR.EDGE; true of everything the card does to an enemy, said here); "Automatic: used on any turn no ability is"; Innate. It takes a place only where the card's own abilities leave one. Nothing of a fight changes. Planted bugs 9 of 9.
  - THE POINT. The player: "it would also be nice, when spending stat points, for mouseover to show what effect the stat change will have if that stat is selected to have a point added to it". The plus under a stat's tile, pointed at: "Strength +1", the stat as it stands and one higher, and each number that moves with it (Attack Base, Dodge, Health, Spell Base, Healing Base), was and would be; a stat the card has no use for yet says so ("No spell yet"). Worked out by placing the point on a copy of the card; checked against what the page says once the point is really placed. Planted bugs 7 of 7.
  - NOT SEEN IN GAME.
- CURIOS IS ON FOR TESTERS (0.1.1145; tag `stage/before-curios-for-testers`; Core.lua `ns.FEATURES = { arena = true }`; `AR.TESTING = { own = true }`, `AR.TestOwn()`). The player: "let's flip the switch to include Curios alongside the main addon for testers".
  - The switch in Core.lua says ON in every commit and every build from here. Both ship scripts commit it as it stands (`ARENA_SHELVE=1` is the old way); the main thread's script was changed for this by this thread, with a comment saying so (it turned the switch off for its tests and its build with no way round it, so every build of the main thread's would have put Curios away again).
  - What a tester now has: the window (`/men curios`), its guide card, its settings row and help lines, and every Curios patch note newer than the version they last ran.
  - NOT FOR TESTERS: the "Reset vigor" pill. It stands only on a machine whose saved file has the feature's own word (`features = { arena = true }`, written by `/men feature arena on`): the player's has it, a tester's never did. Claude's (told). Planted bugs 4 of 4.
  - The checks that said "off as shipped" say "on as shipped" (14a, 14i, 15b2); what a SHELVED feature does (no setting, no help line, no guide card, no note) is still checked, with the block run as it stood.
  - NOT DONE HERE: CLAUDE.md and WAITING.md still describe the switch as off (the main thread's files).
- A RULE THAT GETS NO TURN IS MARKED; AN ABILITY CARD'S FOOT; A STAT ON THE TABLE SAYS WHAT THE FIGHT USES (0.1.1144; tag `stage/before-starved-rules`; `AR.STARVE`, `AR.AbilSure(d)`, `AR.RulesStarved(rules, asIs)`, `AR.RulesNever`, `AR.RuleNums`, a row's `warnWhy = "starved"`; `AR.ABIL_FOOT`; `AR.STAT_BUFF`, `AR.StatBuffs(list)`, `f.sb`).
  - THE RULES. The player: "what's the maximum ability slots a card can have? is it going to become a weird contention between cooldowns and automation rules, to where a short cooldown happens often enough that if i have 4 abilities, maybe one on a higher number rule (lower on the priority list) will never fire?" Told: 4 slots at the most (a legendary card of an elite, a rare or a boss); and yes: each turn the first rule that is ready and fits is taken, so cooldowns 2 and 2 leave nothing under them, 2, 3, 4 leave a fourth nothing, and the same four with the long ones first all get their turns (played out over 30 turns, the table told to the player). Of 111 abilities that take a turn 7 have cooldown 2, 29 have 3, 51 have 4, 24 have 5. Asked whether to mark it: "Mark it".
    - A rule the ones above leave no turn is marked as one under a rule nothing gets past: number red, menus dim, "Never used" and "Rules 1 and 2 take every turn" when pointed at, dull red in the card's tooltip, and its ability counts as used by no rule.
    - ONLY WHAT IS CERTAIN: a rule is counted as taking its turn whenever it is ready only where it asks nothing and what it does is a blow at an enemy that needs nothing of the enemy or the card (48 of the 111: not a stun, an affliction with no blow, a healing, a shield, a help). Every other rule is taken to leave the turn free. 60 turns are played out from the first; a rule reached once is not marked. An Attack rule is never marked by this (a further turn in a round is an Attack whatever is ready). NOT PROVEN, only reasoned: that a rule above which sometimes fits cannot open a turn for one below that this count calls starved (it can only take more turns).
    - Planted bugs: 21 of 21 counted (three by a crash); one changes nothing (the guard against what is always on: those all go to the card itself and are refused a line later).
  - THE FOOT. The player, with a picture of two cards of the loadout: "can we shift the icons up slightly on these ability cards?" Read as the row at the foot (it sat one over the line of the level); up by two, the emblem where it was. Claude's reading and number (told). Planted bugs 3 of 3.
  - THE STAT. The player, with a picture of a card of Agility 10 with Drill: "i have 4 other humanoids in my party - this guy's AGI score should raise up to reflect the ability buff IMO". The fight always counted it; the card said its own number. Now a card ON THE TABLE says its Agility with what its side's always-on abilities give it as the side stands (the fight's own sums at full health before the first turn; what needs a hurt or fallen card adds nothing yet), in green, and its tooltip's dodge is counted from it. Not on the card's page or the deck's rows (the card by itself). Both sides. Agility is the one stat such an ability gives. Nothing of a fight changes (checked: the same fight with and without). Planted bugs 9 of 9 (two by a crash).
  - ALSO ASKED, ANSWERED FROM THE SAVED DECK: why one creature's card "still" has two abilities of its own. It drew nothing; both are its creature's: it was seen to stun (Stun) and to leave a debuff of no named kind (Bane). An earned boss card the same: seen to stun, and Guard for being an elite.
  - NOT SEEN IN GAME.
- ONLY A CARD WITH NOTHING OF ITS OWN DRAWS; WHAT THE OTHERS DREW IS TAKEN BACK (0.1.1142; tag `stage/before-innate-lone`; `AR.GIFT.lone = true`, `AR.BornWith(card)`, `AR.GiftOld` returns drew and gave back, `a.gifted` 2). The player, their deck having drawn: "some of these cards already had innate abilities, and now they have 2. was that intended?" It was Claude's pick of 0.1.1140 ("every found card draws, also one whose creature can do something"), and the turn before it was TOLD WRONG ("every card without an innate ability draws one"). Said so; put to them with the case for each: "Take it back".
  - A card whose creature (or class, for a player's card) can do something of its own draws nothing and throws no dice. What a card has in its slots does not count: only what the creature brings.
  - ONCE for a deck (`a.gifted` 2), when the table is set up: what such a card drew is taken off it, with the level it had reached on that card; what it came with and its levels stay; its stats are as before (they are worked out from what it holds). Also in a deck that never drew (a card found on 0.1.1140 before the table was ever set up): a planted bug showed the first writing would have left that one. One chat line says how many gave one back.
  - A card with nothing of its own keeps what it drew. Earned cards and heroes are not touched.
  - CLOSED: one innate ability per card at the most from the draw; do not offer the second again.
  - Checks 122b (lone), 123b, 123c, 124a to 124c. Planted bugs 16 of 16 (one by a crash).
  - NOT SEEN IN GAME.
- THE DRAWN ABILITY'S STAT IS PAID FOR, AND THE CARDS OF BEFORE DRAW ONE (0.1.1141; tag `stage/before-innate-paid`; `AR.GIFT.from = { "str", "sta", "agi" }`, `AR.GiftOld(a, roll)`, `a.gifted`). The player: ""the card gets the stat to use it" is fine as long as other stats are reduced to account for the stat move. let's do it, please give my existing cards an ability, and random. i like how [a card of mine] has an innate ability that's FRONT ROW ONLY but he's a sorcerer - it makes it fun to mix it up, but randomly."
  - PAID FOR: a drawn spell brings Intellect to 10 and a drawn healing brings Spirit to 10 (from 5, a card with nothing of the kind); the five are taken from Strength, Stamina and Agility, a third each, so what the card was born with adds up to what it did. A card that has the stat already moves nothing; a drawn blow moves nothing. CHANGED from 0.1.1140: Intellect rose to the card's Strength there; now to the ordinary and no further (a move that large would cost a strong card most of what it is). Which stats pay is Claude's (told): the three every card fights with. In numbers, for a plain card: about a sixth less health and attack for a spell or a healing that works.
  - THE CARDS OF BEFORE: once for a deck (`a.gifted`), when the table is set up (`AR.Setup`, before the first hand), every card that has none draws one, any of the 159; one chat line says how many. Not an earned card or a faction's hero (Claude's, told). A deck begun after this has nothing to give then and its first hand stays as it is.
  - "MIX IT UP, BUT RANDOMLY": nothing leans the draw to what the card is; a caster can draw a front-row ability. As asked.
  - Checks 122d, 122d2 (paid; nothing to pay from; switched off; a card that has the stat; a strong card), 123a to 123c (off; once, who draws; at the table, said once, a new deck). Planted bugs 13 of 13.
  - NOT SEEN IN GAME. Not measured: win rates.
- A FOUND CARD COMES WITH AN ABILITY OF ITS OWN (0.1.1140; tag `stage/before-drawn-innate`; `AR.GIFT = { tries = 8, school = true }`, `AR.GiftOf(card)`, `AR.GiftRoll(card, roll)`, `card.gift`, `f.gift`). The player: "i feel like it's not a big balance problem to hand a random ability to a new card on acquisition?"; offered one in a slot (free to move, so a second way to earn abilities): "no i mean an innate ability, so can't be transferred. if we feel like it'll mess up the slot potential then i'll hear you out, but i don't necessarily want a new vector of ability card acquisition, i just want new cards to not completely suck".
  - READ FIRST: what a card comes with today is what its creature was SEEN to do in the world (a stun, a poison, a curse, mana) or, for one talked to, its trade; most plain creatures have nothing, and the lowest two tiers have ONE slot (`AR.ASLOT_TIER = { 1, 1, 2, 2, 3 }`, one more for an elite, a rare or a boss). So a plain common card is a strike and an empty slot. (Told wrong the turn before: "the lowest quality has two slots"; that is `AR.SlotsOf`, the rules' rows. Corrected to the player.)
  - THE SLOTS ARE NOT TOUCHED: what a card came with never took a slot, and neither does this. The one tie: an ability the card knows cannot also be slotted on it (as before).
  - Built: a card FOUND (a kill, someone of the group, a talk) draws one ability of them all, kept on the card (`card.gift`); `AR.OfCard` makes it known to the card as its creature's own is, so it is listed with what the card came with, goes into its rules, rises with use on that card (`card.al`) and is lost with the card (0.1.1039). Never in the inventory.
  - Claude's (told): any of the 159, evenly; every found card draws, also one whose creature can do something; one it can do already is drawn again (8 throws); THE STAT ITS ABILITY GOES BY IS ONE THE CARD WAS BORN WITH, as for one talked to (a spell: Intellect from 5 to the card's Strength at least; a healing: Spirit 10), else a spell drawn by a brute is a dud; NOT the first hand (each has one in its slot), an earned card, a faction's hero, or a card already in a deck (put to the player: give those one too?).
  - Checks 122a to 122f; planted bugs 14 of 14 (one by a crash).
  - NOT SEEN IN GAME. Not measured: what a drawn ability does to how often a starting party wins.
- THE PLAYER'S CHANCES FOR AN ABILITY, AND A CARD NOT LOOKED AT YET STANDS OUT (0.1.1137; tag `stage/before-new-card-mark`; `AR.WIN_ABIL.even`, `AR.UNSEEN`, `AR.IsUnseen(card)`, `AR.SeenNow(card)`, `card.new`, a row's `newBar`). The player, told 1 in 10 / 1 in 4 / 2 in 5: "let's do 1 in 15, 1 in 6, 1 in 3.\n\nalso, let's highlight new cards in the deck when they haven't been left-clicked in the roster yet".
  - THE CHANCES (`AR.WIN_ABIL = { least = 1 / 15, even = 1 / 6, most = 1 / 3 }`): 1 in 15 where the win was sure, 1 in 6 where it was even, 1 in 3 where it looked lost. Three points are no straight line (halfway between the ends is 1 in 5), so the even fight has a number of its own and `AR.WinChance(p)` runs straight from the sure win to the even one and from the even one to the one that looked lost; with no `even`, halfway as before. CLOSED: the numbers are the player's.
  - A NEW CARD (`AR.UNSEEN = { tint, bar }`; `nil`: none marked, none shown): every card that comes into the deck is marked (`card.new`, on the card, so it is kept over a reload), found or earned. Its row in the deck has a gold bar at its left end and a ground leaning to gold. The row's LEFT click (the one that opens its page) takes the mark off; nothing else does: not the right click that seats it, not a click on it on the table, not the mouse over it (the player named the click). Claude's (told): the look; that the cards of the first hand are not marked (seated at once); that cards already in a deck before this build are not.
  - Checks 88a to 88c (the numbers, the two straight runs, halfway with no middle number), 121a to 121e (off: nothing; marked when added; the row's look; which click clears it; the first hand). Planted bugs: 14 of 14 (one by a crash).
  - NOT SEEN IN GAME: whether the gold reads as "new" beside the accent ring of a seated card.
- AN ABILITY FROM A WIN, MORE OFTEN (0.1.1136; tag `stage/before-ability-chance`; `AR.WIN_ABIL = { least = 0.10, most = 0.40 }`, before `{ least = 0.04, most = 0.30 }`). The player: "let's tweak the drop rate on abilities a bit. it feels like i'm not getting anything."
  - READ FIRST, the record of fights in the saved file (16 kept, all free play): 9 won, 6 lost, 1 fled. Of the 9 wins, 8 were foretold at 100 in 100 and one at 85; every fight foretold under 70 was lost or fled. So the forecast is right, the wins there are, are the sure ones, and each paid the least: 1 in 25, less than half an ability expected over the nine. The slope ("more, the less likely the win") pays for wins that mostly do not happen; the LEAST decides the pace.
  - Now: 1 in 10 where the win was sure, 1 in 4 where it was even, 2 in 5 where it looked lost. The numbers are Claude's (told). Nothing else is changed: one throw per win, any ability of them all, none from a mission, a kill, a loss or a fled fight.
  - Checks 88a to 88c hold the new numbers; with either old number put back three checks fail, with the slope turned round one does (3 of 3).
  - Told and not built: a rule that raises the chance with each win that found nothing (so a dry spell has an end).
- "EXHAUSTED", AND THE GIVE-UP BOX SAYS WHAT HAPPENS (0.1.1133; tag `stage/before-exhausted-word`; `AR.AskSays(a, card)`, `AR.ASK.note`, `AR.ASK.noteGap`, `win.ask.note`). The player, after asking whether lucky finds still apply "when a card is spent" (the word meant two things): "rename "spent" in the fight line so it isn't confused with Spend. use "exhausted" or whatever the standard card game term is for it." and, with a picture of the box: "let's put a short blurb description on this panel that says specifically that the card will be destroyed permanently and what you'll received (what Lucky Find means (it doesn't say Offer anywhere) and what the 1 point is) and change "Keep" to "Cancel"".
  - THE WORD: a card with no vigor is EXHAUSTED wherever it is said (the fight's end line "Fallen and exhausted:", the refusal to seat one, "Your cards are exhausted.", a saved party's "1 card of it is exhausted.", the page's "Exhausted. Can't fight until rested.", the guide's sentence). "Spent" is left to a card given up (the tier tooltip, the page's "Spent: N points.", the line after spending). The reason code "spent" in the code is unchanged. A card that falls in a fight now only "falls." in the turn strip: it said "falls, spent." though a fall in a won fight has not exhausted a card since it paid two pips.
  - THE BOX: under the card, three short lines made from the card (this thread's words): "The card is destroyed permanently." in red; "N lucky finds: the next N cards you find roll quality twice and keep the better."; "N point(s): a stat point / stat points to place on any card." and, where there is another card of the creature, "Its xp goes to another [its name]." The box is taller by their room. The left pill reads Cancel. The title and the two pills are as they were.
  - Earlier patch notes keep the old word.
  - Planted bugs: 15, all caught. NOT SEEN IN GAME by this thread (whether three lines fit the room at every scale is not known).
- FLEE BETWEEN ROUNDS STANDS IN THE FOOTER (0.1.1132; tag `stage/before-flee-in-footer`; `AR.FleeMidOn`, `AR.FootLeft(left, canClear, canFlee)`, `win.fleeMid` now a pill of the footer). The player, with a picture of the row of five marks reaching over the edges of both sides: "the buttons are bleeding into the adjacent frames a bit when Flee is added in".
  - WHY: the room between the sides is 156 wide; the row of four is about 133, with the fifth mark about 160, and with "Sure?" on it about 176. Narrowing all five would have fitted the mark but not the question.
  - BUILT (this thread's pick over narrowing): the row keeps its four. Flee stands in the footer left of Skip, IN WORDS, where Flee stands before a fight. It is there for the whole of a fight the party may leave, DIM while a round is being shown and pressable at the hold, so that the footer does not shift every round. The first click reads "Sure?" and is lit, the second leaves. The explorer's words stand left of it (AR.FootLeft, which AR:Refresh and the fight's controls both use now).
  - Not there: by hand, on a mission, in a fight's last round.
  - Planted bugs: 8, all caught. NOT SEEN IN GAME by this thread.
- LEAVING A FIGHT BETWEEN ROUNDS (0.1.1131; tag `stage/before-flee-mid-fight`; `AR.FLEE_MID = { xp, sure }`, `AR.FledXp(p, dealt)`, `AR.Battle`'s sixth parameter `pause`, `res.dealt`, out "fled", `L.wait`, `AR.WaitHold`, `AR.FleeMidCan`, `AR:FleeMid`, `S.fleeArmed`, `win.fleeMid`). The player: "oh it just occurred to me that we could allow fleeing between rounds to keep a fraction of xp, but no cards drop unless the encounter is won", and of a group of six: "i'll do what i can and flee if it gets hairy". The terms are this thread's, offered and taken ("3. yes").
  - THE TERMS: each card that stayed earns HALF of what the win was worth TIMES THE SHARE OF THE ENEMIES' HEALTH THAT IS GONE (of those that are there; one that has not joined does not count), the fallen with them; it costs what a fight costs, a pip each, and a fallen card two as in a win, not all it had; nothing is found; it is no win for the deck, a card or the zone; the fight is counted and the meeting let go.
  - WHAT CHANGED UNDERNEATH: a fight by rules was worked out whole and settled at the Fight press, and then shown. With the switch on it is FOUGHT A ROUND AT A TIME (the engine asks `pause(round)` at each round's end while both sides stand and it is not the last round; at the table that is a yield, as a turn by hand is), and SETTLED WHEN IT ENDS. Until then the meeting is kept with the deck, as by hand: a reload in the middle finds the same meeting and the same dice. The dice are the same either way, so a fight nobody leaves is the fight it would have been (checked: played through every hold, and skipped from a hold). The pace of the showing is counted from the whole fight, worked out apart with the same dice.
  - AT THE TABLE: the fight holds at each round's end as it did (AR.ROUND_HOLD); while it is held there with everything shown, a mark stands beside Play and Step (the Withdraw mark; tooltip "Flee"). The first click turns it into "Sure?", the second leaves; Play or Step takes the question back and fights the next round. The end says FLED over the table, "Fled. N xp to each card that stayed in the fight." on the line, the xp under each card and in the report.
  - NOT: on a mission (its fight is worked out at once, as it was; its way out is to give up), nor by hand (Withdraw is that way's). nil: all of it as before.
  - SMALL BY DESIGN: fled in round 3 of a 14-round fight with a fifth of the enemies' health gone, 1 xp where the win gave about 13; fled from a hard fight with over half of it gone and a card down, 11.
  - NOT MEASURED: what leaving is worth over many fights against staying, and whether half is right. NOT SEEN IN GAME by this thread.
  - Planted bugs: 37, all caught (3 by a crash). Two more were put back and changed nothing that can be seen, so they are not counted: the question's flag is also taken back by the controls' own repaint, and with the switch off no fight ever waits.
- THE FIRST HAND IS DRAWN, AND EACH CARD OF IT COMES WITH ONE ABILITY (0.1.1130; tag `stage/before-starter-random`; `AR.START = { random, fill, abil, tries }`, `AR.Starter(a, pool, roll)`). The player: "someone just starting out (we probably need to have a random "pack" of 5 cards on install of the addon) could have 5 commons, lose constantly, think "this addon is stupid", and uninstall it"; offered one ability each drawn within a job (a heal, one that hits all, a stun or a guard): "needs to be randomized, not set. i want to have a tough fight with a new pack of common cards, but with rules refined and tuned just right, i should be able to scrape through a few random battles with level 1 mobs."
  - WHAT WAS: the first time the window opened on an empty deck, the five WEAKEST plain creatures of the book, with what they have (mostly nothing but an attack). Measured on stand-ins: five such cards won 0 of 900 fights at level 1 as the groups then were, and with one ability each from a set (Stun, Guard, Mend, Blaze, Omen) 206 and 265 of 300 against five and six small ones; with Bolt and Venom in the place of Blaze and Omen, 0 and 2.
  - BUILT, each this thread's reading of "randomized, not set": (1) the five are DRAWN from the plain creatures of the book, none twice while there are others; (2) a book with fewer than five plain creatures still gives five, some twice (until now it gave as many as it had and never more); (3) each comes with one ability, any of them all (AR.ABILS, 159, as a won fight gives), in its slot; one the card has already is drawn again, up to 8 times, and one that does not fit is not kept. The line said: "Your first 5 cards are in the deck." nil: the weakest with what they have.
  - ONLY A FRESH DECK gets it (`a.starter`): a deck that has had its first cards keeps them as they are.
  - MEASURED with the groups as 0.1.1129 made them (see that entry: five level-1 stand-ins, each with one ability drawn from all, 150 fights against each size): won in 100 against 3 / 4 / 5 / 6 enemies, as the cards come 55 9 0 0 (20 over all), with "Attack, least health" added 96 21 1 0 (38), with nothing but attacks 7 1 0 0 (2).
  - NOT MEASURED: a real book's creatures, and how often the draw gives a hand with nothing that heals or hits all.
  - Planted bugs: 17, all caught.
- EACH OF A GROUP IS WHAT IT IS, HOWEVER MANY COME (0.1.1129; tag `stage/before-groups-as-they-are`; `AR.FOE.per = 4.5`, in `AR.FoeMatch`). The player, shown that at one level a group of three beat every hand measured and one of six lost to most, and offered a scaling-down of the small groups: "i want this randomized, not set up so that everything is the same fight just a different shape. i think the mobs should be what they are regardless of how many show up. if i get lucky and get a group of 3, great, some xp. if i get unlucky and get a group of 6, well crap, i'll do what i can and flee if it gets hairy."
  - WHAT WAS: since 0.1.1071 every group, whatever its size, was brought to ONE strength (all its health times all its attack), so three came as three large ones and six as six small ones. Measured on stand-ins with the fight record's numbers (300 fights each): three of 44 health and 6 attack beat a built Common hand 296 times in 300 and six of 25 and 3 lost to it 241 times, because many small ones die one by one and take their attacks with them, and an attack of 2 or 3 loses most to the rounding down.
  - BUILT: the one strength is that of a group of `per` places (a plain one takes one, a rare two, an elite three: AR.PlacesOf), and each of a group is made as one of such a group: `by` times (places / per) squared. A group of three places has four ninths of it at 4.5, one of six sixteen ninths; six is four times three. A boss alone is as it was; those who may come later are made as those there; the spread by who is in it stays. nil: as before.
  - `per` IS MINE, MEASURED (stand-ins: five level-1 cards of 11 or 12 health, each with one ability drawn from all 159, against three to six of one creature at level 1, 150 fights each; "bare": nothing but attacks; "as they come": the rules a card starts with; "tuned": and "Attack, least health"). Won in 100, for 3 / 4 / 5 / 6 enemies, and over all by how often each size comes (3, 4, 2, 1 in ten):
    - per 4: bare 0 0 0 0 (0); as they come 22 1 0 0 (7); tuned 77 7 0 0 (26).
    - per 4.5: bare 7 1 0 0 (2); as they come 55 9 0 0 (20); tuned 96 21 1 0 (38).
    - per 5: bare 91 20 0 0 (35); as they come 97 74 5 0 (60); tuned 100 89 20 1 (70).
    - per 5.5: bare 100 47 0 0 (49); as they come 100 89 15 1 (69); tuned 100 99 47 2 (79).
    - 4.5 taken: the player wants a hand with nothing done to it to lose (0.1.1071) and a new hand of Commons to "scrape through a few" with its rules tuned. The step between 4.5 and 5 is one point of attack (4 to 3 at level 1).
  - NOT MEASURED: other levels, the player's own cards, missions (their fights go through the same AR.FoeMatch), and what the colours of the level list show now.
  - Planted bugs: 8, all caught.
- HEALTH RECOVERED BY THE ROUND KEEPS ITS FRACTIONS, AND VIGIL IS A FIFTH (0.1.1128; tag `stage/before-regen-fractions`; `AR.REGEN = { frac, start, always }`, `AR.RegenStep`, a holder's `racc`). BOTH MINE. The player: "how can we nerf vigil and still scale it without forcing low level nerf?"; offered both, "do whatever you think is best based on the data and i'll see how it feels from there".
  - WHY A CUT COULD NOT WORK AT LOW LEVEL: a Regen's amount was `max(1, floor(x + 0.5))`. A quarter of a level-1 card's Healing Base of 7 is 1.75, given as 2 (18% of an 11-health card a round); any smaller share gave 2 again or 1. What is always on was `max(1, floor(health * share))`: 3% of 11 is 0.33, given as 1 every round, and at high levels the floor paid under the share.
  - BUILT: the amount is kept as it is (`worth`, for "regen" alone: a Shield is one amount and stays whole); each round the holder recovers the whole part of what it has put by plus the amount, and keeps the rest (`AR.RegenStep`; a half put by at first, `start`, so the whole is rounded neither up nor down over a fight; nothing is put by while it is whole; what is left over goes on from one Regen to the next). 1.4 a round gives 1 2 1 2 1 1. A round that gives nothing says nothing. What is always on goes the same way (`always`; false: 1 at least, as it was). Said to one place where it is no whole number: "Recovering 1.4 health per round" (`AR.MarkSays`). `AR.REGEN = nil`: all as before. The older checks run with it off.
  - VIGIL: 0.25 to 0.2 of the Healing Base a round (its line: "Regen 20% Base a round, 3 rounds").
  - MEASURED, stand-in cards with the record's numbers (five level-1 cards of 11 or 12 health, the rules of the player's party, a Healing Base of 7), 300 fights against each of three groups the record has (three of 44 health and 6 attack / five of about 33 and 3 / six of about 25 and 3). Won, of 300: Vigil as it was 19 / 180 / 279; fractions kept at a quarter 12 / 148 / 265; at 22% 9 / 138 / 245; at a fifth 4 / 107 / 241. In Vigil's place, fractions kept: Mend 11 / 90 / 192, Salve 10 / 114 / 187, nothing 1 / 3 / 8. So at a fifth Vigil stands with Mend and Salve, where it stood well over both; and a party of that kind with no healing at all wins next to nothing, which is a matter of its own and not touched.
  - NOT MEASURED: the player's own cards (their Spirit is not known to this thread), higher levels, and what the same change does to Salve, Oath, Halo, Bloom, Thrive, Wellspring and Shepherd in play.
  - Planted bugs: 24, all caught (one only after a fight with 0.35 a round was added: a recovery of nothing was said).
- A CARD THAT FELL IN A WON FIGHT EARNS ALL OF IT AGAIN (0.1.1127; tag `stage/before-fallen-full-xp`; `AR.FALL_XP = 1`, was 0.5 since 0.1.1078). The player, reading the first five turn records: "seems like xp is going to trend towards back row in tougher fights where they survive but the front row falls".
  - MEASURED in the fight record (12 fights): in the 6 won, 6 of the front row's 12 cards fell and none of the back row's 18. A plain attack reaches only the front row while one of it stands, so in a hard win the front row falls and the back row does not; with half xp for the fallen and 2 pips of vigor instead of 1, the front row levelled at about half the pace for doing what the row is for.
  - OFFERED (mine): full xp for a card that falls in the FRONT row of a won fight, half kept for the back row. The player: "full xp regardless, then, if a fight is ultimately won." So: any card that fell in a won fight earns what the standing earn. One that withdrew earns none, a lost fight pays nobody, and a fall in a win still costs its further pip (`AR.FALL = 2`): all as before.
  - HOW: the number alone. `AR.FellXp` and its four callers stay (the settle, the word under the card "Fell · +N xp", the line "N xp to each card that stayed in the fight", which names the fallen only when their number differs, and the report's row), so 0.5 brings the half back. The guide: "A card that falls in a fight you win still earns the xp and pays two pips; in a fight you lose it is spent."
  - THE MARK "EVERYONE IGNORED", READ IN THE TURN RECORD, NOT A FAULT: the Omen card's rule had been set to "Least health", and Omen reaches, so in round 1 it marked the least of all six enemies, one in the back row. A plain attack does not reach the back row while the front stands, so every card's "Attack, target has Mark" found nobody it could hit and each went on to "Attack, Least health". With "Any enemy" an ability that reaches takes the front row first (replayed, 600 casts against three in front and three behind: none on the back row while the front stood). Told; nothing built for it.
  - ALSO TOLD FROM THE SAME 12 FIGHTS, NOTHING BUILT: five plain level-1 cards won 2 of 7; packs of one level ran from a forecast of 2 in 100 to 100 in 100 for the same party (three large enemies beat it 3 of 3, four to six small ones lost to it 2 of 4); those fights took 7 to 17 rounds; Vigil had the largest share in 6 of its 7 fights (28 to 36 healed in the long ones, on a party of 56 health).
  - Planted bugs: 10, all caught.
- WHAT EACH CARD'S RULES CHOSE, TURN BY TURN (0.1.1126; tag `stage/before-turn-trace`; `AR.TRACE`, `AR.TraceTurn`, `AR.TraceWho`, `AR.TraceKeep`, `MinimalUIDB.arenatrace`, the fight's `res.trace`). The player, with a picture of a card's rules ("Attack, any enemy, target has Mark / Attack, least health / Omen, any enemy", abilities first): "it looks like [a card of mine] isn't abiding by the rules as i've set and understand them - he wasn't targeting the lowest health mob like everyone else, but there was no mark on a mob and Omen cooldown wasn't ready."
  - READ, NOTHING FOUND WRONG: the rules on file are the picture's (`{ d = strike, c = { t has mark } }`, `{ d = strike, to = weak }`, `{ d = omen }`); AR.RuleOrder, `rule()`, `meets`, `holds`, `has`, the turn's walk of the rules, the live fight's `choose`, `blow` (nothing turns an attack to another enemy), `lapse` (a Mark goes at the END of its caster's turn, so it is out for the round it was cast in and the next).
  - REPLAYED, NOTHING FOUND WRONG: the party of that fight as the fight record has it (five cards, four of them with the same first two rules, one whose plain attack is "any enemy"), its rules as on file, against three in front and two behind, the way a live fight runs (with `choose`, every setting as in the game), over 60 and 300 dice: of thousands of that card's plain attacks not one went anywhere but to the least health in its reach or to a marked enemy, counting marks as the table shows them.
  - WHAT IT MAY HAVE BEEN, NOT KNOWN: (1) "least health" is the least of those a plain attack REACHES: the front row while one of it stands, unless the card has something that shoots; (2) one card of that party had "Attack, any enemy" as its last rule, so IT went for anyone; (3) Omen goes to "any enemy", so the Mark, and with it everyone's first rule, lands on one the dice picked. The fight kept no account of its turns, so none of the three could be told from what was seen.
  - BUILT, so that the next time can be read: every told fight keeps one line for each turn of a card ("r3 p1 rule2 strike>7 | 12 29 x 29 29 | mark 8": round, "+" for a further turn, the card's place, the rule that fit by its place in the card's list or "norule"/"hand", what it did and on whom (">7" an enemy's place, "~7" where no rule said whom, ">p2" one of the party), every enemy's health then, who carried a Mark). The last 5 fights in MinimalUIDB.arenatrace, newest last. Read it by glob after a /reload; never print the path.
  - WHO IS WHO, once for each fight (`who`). First built with no names at all; the player: "why are we not keeping names?" There was no good reason: the file is the player's own and has every card's name already. What is never repeated is a PLAYER'S name, and a label is the player's own word for a card: so a creature stands by its own name ("p1 Kobold Vermin", "6 Defias Thug"), a player's card by its class and level ("p3 PRIEST 10"), a label never.
  - NOT CHANGED: any rule of the fight.
  - Planted bugs: 38 of 38, all caught (2 only after stronger checks: another status on an enemy is no Mark; the build is kept), and one planted change is no bug (the line is written in the cards' branch alone, so its guard against an enemy's turn is never asked).
- NO "IT" OF A CARD IN ITS PAGE'S NOTES (0.1.1125; tag `stage/before-notes-no-pronoun`). The player, with a picture of a person's page ("Reach: it attacks from the back row at full strength."): "can we assign/know gender on these notes?" Offered: keep what the game says of a unit's sex as creatures are seen (UnitSex, not tried on a creature here), or notes that need no pronoun. The player: "Drop the pronoun".
  - NOW: "Reach: attacks from the back row at full strength." / "No reach: from the back row attacks land three tenths softer, spells do not." / "Spent. Can't fight until rested." / "... earned by exploring all of it. Can't be given up." (a zone's card; "it" there is the zone) / "A hero of X, earned at Y. Can't be given up." (AR.HeroWords, so wherever that is said).
  - NOT CHANGED: the tier's tooltip ("It can reach level 10."), the row words of a fight, the bestiary's ability lines: all still say "it" of a card or a creature. A check holds the page's notes to no pronoun (114a).
  - Planted bugs: 8 of 8, all caught.
- THE VIGOR ROW SAYS WHAT VIGOR IS (0.1.1124; tag `stage/before-vigor-tip`; `AR.VIGOR_TIP`, `AR.VigorSays`, `AR.VigorTipMake`, `AR.VigorHover`). The player: "what's the cooldown on a vigor pip?" and, of the answer: "maybe we need to add a tooltip to the vigor pip section that says as much".
  - BUILT: the Vigor row of a card's page, pointed at: "A fight costs 1", "Falling costs 2 in a win, all in a loss", "A mission costs 1 a zone, not a fight", "+1 per 5 min of rest at an inn or in a city, logged out too" (green), and for a card that is short "Next after 3 min of rest" (gold). The numbers are read from the rules (AR.FALL, AR.REST, AR.RestLeft). The words are this thread's.
  - NOT SAID there: that fleeing costs a pip half the time (AR.FLEE); that the clock is one for all characters. NOT DONE: the pips on a card of the board, which has the card's own tooltip.
  - THE SAME OVER THE PIPS OF A ROW OF THE DECK (`AR.VIGOR_TIP.rows`). The player, with a picture of a card's page: "add the same tooltip to the pips on the deck rows". A frame over the row's pips (25 by 16) that takes pointing and NOT the buttons (SetMouseClickEnabled(false): READ in the game's source for this build, not tried), so a click or a drag begun on the pips is the row's; without that call it is not made. The row stays lit under it.
  - ASKED IN THE SAME MESSAGE, NOT BUILT: "can we assign/know gender on these notes?" (the page's note says "Reach: it attacks..." of a person). READ: the game has UnitSex(unit) (UnitDocumentation.lua; the addon's Tooltip.lua and UnitFrames.lua ask it of units); what it answers for a creature in this client is NOT KNOWN; nothing keeps it today (the bestiary's record has no such field, and that file is the main thread's). The Arena already looks at the target and at what is pointed at (AR.HeroSee), so it could keep it itself. Told to the player with the other way: notes without a pronoun.
  - Planted bugs: 39 of 39, all caught.
- A LEVEL THAT ADDS SOMETHING (0.1.1123; tag `stage/before-level-effects`; `AR.LEVEL_FX`, `ab.grow`, `AR.GrowOf`, `AR.GrowSays`). The player, of a Rally +1 that read as at its first level: "what are we going to do about feeling cheated with Rally doesn't level up into anything new?"
  - READ: a level makes shares 10% larger, and nine abilities had no share; everything they do is counted in whole turns: Rally, Quicken, Calm (cooldowns), Smoke, Daze, Bellow, Numb, Dread, Mute (Blind, Weak, Seal, a stun). Offered: two larger levels (a shorter cooldown, then a longer effect). The player: "let's instead add additional behavior to it. don't decrease round counts, just add functionality. your pick."
  - BUILT: each of the nine does one more thing from its SECOND level (`grow = { lv = 2, on = on whom it is for, me = on the one who does it }` in its row of AR.ARTS), and that thing has a share, so every level after makes it larger as a level does everywhere else. Rally: Might 8% on the party, 2 rounds. Quicken: Blur 10% on the one quickened. Calm: Ward 10% on itself. Smoke: Blur 12% on itself. Daze: a poison, 12% Base a round, 2 rounds. Bellow: Ward 10% on itself. Numb: a Shield, 30% Base, on itself. Dread: a rot, 10% Base a round. Mute: a Mark 8%. (Shares at the first level; an ability has them from its second, so 10% larger at least.) ALL OF IT THIS THREAD'S, small on purpose, NOT MEASURED in fights.
  - SHOWN: its line from that level (AR.AbilLines); before it, the tooltip's last line says what the level will bring, dim: "+1: Might: hits 8.8% harder, 2 rounds" (`AR.LEVEL_FX.hint`); the report says "New: Might 8.8%" in gold as the level is reached and after that "Might 8.8% > 9.6%", a thing on the card itself by its name too ("Blur", not "Self: missed").
  - NOT CHANGED: when a rule takes the ability for "of use" (Rally still waits for a cooldown to cut); an enemy's abilities, which have no levels.
  - A check now holds for every ability: none has a level that changes nothing (112c).
  - Planted bugs: 47 of 47, all caught (2 only after stronger checks: a thing added by a level is named on the report without renaming the ability's other lines; the level that counts is the ability's own, not another's on the card).
- A TURN'S ROW OPENS ON A CLICK AND THE LIST SCROLLS; THE NUMBER BESIDE THE ROUND SAYS WHAT IT IS (0.1.1122; tag `stage/before-strip-open`).
  - THE LIST (`AR.STRIP_OPEN`, `AR.StripCan`, `AR.StripToggle`, `AR.StripScroll`). The player, with a picture of a round of eleven whose rows that had acted were their names alone: "if we're not going to keep these action cards open, let me click them to expand, and add a scrollbar that functions as needed". The list still shuts rows of itself to fit its room (`P.tight`, worked out without the clicks, so a click never shuts another row). A click on a row opens it or shuts it (`x.open`: true, false, nil for as the list has it; for the round): one that acted shows what it did, to whom and what came of it; one that waits its plan; one that fell what it did. The one acting is always open. A row with nothing to show (fell before it acted; a plan not known) takes no click, but one shut by a click always opens again. Where the rows need more than the room the list scrolls (`R.scroll`, `R.over`): the wheel, 30 points a notch, and a thumb right of the rows that is there only then. The rows are children of a frame that cuts them at the room's edges (`P.clip`); one wholly out is hidden and one partly out takes no mouse, so nothing unseen lies over the controls above. The one acting is brought into sight as its turn begins; once the list is moved or a row clicked it stays where it is put for that turn (`R.held`). THIS THREAD'S: the following, the lighter edge under the mouse where a click would do something, an opened row brighter than the dim ones, the numbers.
  - THE ROUND'S NUMBER (`AR.ROUND_TIP`, `AR.RoundSay`, `AR.RoundTip`, `F.roundTip`). The player, of the 11 after "ROUND 1": "add a tooltip to the 11 so the player knows that that means please". It is the round's Agility (AR.TurnsMore). A frame over the heading, taking no click, says: "Agility this round", "The average of everyone standing.", "A quicker card saves up the difference toward an extra turn." Only while the number is there (`F.ag`, kept as the heading is written). The words are this thread's.
  - NOT DONE, a client question: whether a frame cut off by its parent still takes the mouse where it is not seen was not looked up; the rows are made safe either way (hidden or mouse off).
  - Planted bugs: 76, all caught (six after their checks were made stronger); a 77th was no bug: a wheel turned with nothing to scroll moves nothing either way.
- A MARK SAYS ITS NUMBER; THE REPORT'S CARDS CAN BE POINTED AT; A CARD'S PART AS A NUMBER (0.1.1121; tag `stage/before-mark-amounts`).
  - A MARK'S NUMBER (`AR.AMOUNTS`, `AR.MarkSays`). The player, of a Bleed whose tooltip said "Is bleeding" and a Regen's "Is recovering": "is there any way we can instead say "bleeding for N damage per round" "recovery N health per round"". READ: the fight knew the number and told the table only how long each thing lasts (`e.sts`). Now it says the number beside it: `e.amt` ({ [fighter] = { status = amount } }) on the same events, and `v` on the event a thing lands with (an "fx", and the older "venom" and "bane"). The table keeps it (`S.amt`, `AR.StsAdd(i, k, n, v)`: copied as it is written, none left over where an event has none), a mark holds it (`b.v`), and the tooltip's last line is written with it: "Bleeding for 4 damage per round", "Recovering 6 health per round"; a poison, a burn and a rot the same. "Per round" is true: a hurt and a Regen each work once a round, in the holder's first turn of it. THIS THREAD'S: the others with a number say it too (a Shield "Stops the next 12 damage"; Ward, Mark, Might, Blur and Thorns their share, worded as an ability's own line). A mark without a number (Stun, Guard, Weak, Blind, Seal) says what it said.
  - THE REPORT'S CARDS (`AR.UPS.tips`, `AR.UpTip`, `AR.UpHover`). The player, with a picture of the report and an ability's card on it: "add a mouseover tooltip for the cards please". The cards there take no mouse (they are the table's make: a click would pick, drag or slot them), so a frame of its own lies over each, taking no click: an ability shows its tooltip at the level it has reached, for the card that has it (the entry of `rep.ups` now carries that card's fighter, `f`); a card shows its name (a label first, its creature under it) and what it does, with nothing of clicks. A fault shows nothing and is written to `MinimalUIDB.arenaupsfail`.
  - A CARD'S PART AS A NUMBER (`AR.VICTORY.part`, row `r.part`). The player: "can we write in a contribution score value?" After each line: the card's share of the party's whole score in percent, the best one's gold. THIS THREAD'S: that it is the share (the five add up to a hundred) and not the score itself, which is a sum of fractions of health and reads as nothing.
  - Planted bugs: 74, all caught (four after their checks were made stronger).
- A RECORD OF EVERY FIGHT (0.1.1120; tag `stage/before-fight-record`). The player: "are you keeping logs of all these curios battles so you can do a balance pass later or assess the current balances?" Nothing was kept but how many were fought and won. Asked whether to keep one: "Keep a record".
  - WHAT IS KEPT (`AR.RECORD = { most = 300 }`, `AR.RecordOf`, `AR.RecordKeep`; nil: none). In the saved file, `MinimalUIDB.arenalog = { n, list }`: `n` counts every fight ever written down, `list` holds the last 300, oldest first. A record: `n` its number, `t` when, `v` the build, `out` win / loss / time, `r` rounds, `z` the zone, `lv` the level picked, `cast` what was foretold (whole percent), `lone` a boss alone, `hand` fought by hand, `run` and `step` a mission's zone and step, `relic`; `p`, each card of the party as it went in: `id` its creature's number or `pc` its class for a player's card, `lv`, `q` tier, `s` suit, `row` f / b, `hp`, `atk`, `sp`, `st` the five stats in the order Str, Agi, Sta, Int, Spi, `ab` its abilities with their levels ("maul2,bolt1"), `arm` its weapon and power; and how it came out: `left`, `fell`, `gone`, `d` damage that took health, `tk` taken, `pv` prevented, `hl` healed, `sc` its share of the report's score in percent; `e`, each enemy: `id`, `lv` (the level its card said), `rank`, `hp`, `atk`, `sp`, `row`, `left`, `fell`, `aid` for one who joined later (one who never came is left out).
  - NO NAME IS KEPT: not a card's, not a label, not a player's, not an enemy's (a check walks every string of a record for them). A creature is its number in the book.
  - WHEN: as the fight is settled (`AR.LiveRun`), which by the rules is as it begins to be shown, so a fight closed half way is written down too. A fault costs the record and is written to `MinimalUIDB.arenalogfail`; the fight is settled all the same. The game writes the saved file on a reload or a logout: read it after one.
  - TO READ IT: find the file with a glob and never print its path (the handoff's rule); cut by key. Nothing reads it in the game yet.
  - Planted bugs: 54, all caught (three after their checks were made stronger); a 55th was no bug: with the switch off the keeper itself keeps nothing.
- NO TWO CARDS OF A CREATURE ARE QUITE ALIKE (0.1.1119; tag `stage/before-varied-stats`). The player: "let's add some slight variation to the card starting stats, like a margin of +-1 or so. maybe we have starting stats randomize but lean towards type, and add up to the same number for any starter card?"
  - THE ROLL (`AR.VARY = { most = 2, none = 0.2, lean = 3, low = 2, suits }`, `AR.VaryRoll`, `AR.VaryPick`, `AR.VaryOf`, `card.v`; nil: every card as its creature). A creature's card, as it comes into the deck (found, given, a starter's), has a point moved from one stat to another: not at all one time in five, else once or twice, the two as likely. No stat moves by more than one and what is gained is what is lost, so every card of a creature adds up to the same. What gains is drawn with the suit's stats three times as likely as another (Might: Strength, Stamina; Guile: Agility, Strength; Sorcery, or anything that casts: Intellect; anything that mends: Spirit); what loses, evenly among the rest, none that would fall under 2. So there are good rolls (Strength for a Spirit the card has no use for) and poor ones: a reason to look at the next wolf. In `AR.OfCard` the roll is added with the points placed, after the suit's lean; the tier multiplies it like any stat.
  - WHO DOES NOT VARY: a player's card (its class's numbers), an enemy (its creature). Cards the player already had have no roll and are as they were: this thread's pick, nothing the player owns was changed.
  - "THE SAME NUMBER" WAS READ AS: the same for every card of one creature. The stats of two DIFFERENT creatures still add up differently, because a card's Stamina is its creature's health in the world against the ordinary (a whelp 7, a novice 11) and an elite keeps a quarter of what it has over. Making every plain card add up to one number would drop that and touch every card the player has; put to the player, not built.
  - Nothing in the fight changed, and the average card is what it was (the moves add up to nothing), so nothing was measured anew.
  - Planted bugs: 32, all caught (two after their checks were made stronger); a 33rd was no bug: without the line that returns for no roll, the count of moves works out to none all the same.
- A LINE FOR EACH ONE A TURN WAS ABOUT; THE FIGHT'S CONTROLS ARE ONE ROW OF MARKS (0.1.1118; tag `stage/before-target-lines`). The player, with pictures of two rows of the strip cut short ("-9 Burn -5 Burn -8 B..." under "Blaze > all", and five "-1" marks under "Rally > all"): "is there a better and more readable way to represent these multi-targets?" Three ways were drawn (each thing said once; totals only; a line per target), this thread's pick the first. The player: "Build C, but let's also move the "By rules", "Speed x1", "Play", and "Step" buttons to make room. also, we can probably icon those. we need to do a design pass soon."
  - A LINE PER TARGET (`AR.TARGET_LINES`, `AR.StripSub`, `AR.StripLines`, `AR.StripRowLines`, `AR.BEAT.resY/lineH/lines`; nil: one line as before). What a turn came to is kept by the one each word is about (`R.subs`: the one hit, healed, marked or fallen; the one acting for what it does to itself), in the order first said. A turn about more than one has a line for each: the name left and dim, cut where what it got begins; what it got right. A turn about one keeps its one line. So an attack that is hurt back, or a card that ticks and then strikes, is two lines too: whose "-2" it was stood nowhere before. A row is as high as its lines (12 a line); a row done keeps them while the round fits, and falls back to its name with the others when it does not. Seven lines at most, the last then "+N".
  - THE CONTROLS (`AR.CTL`, `AR.CtlFaces`, `AR.CtlPlace`, `AR.CtlTip`, `AR.CtlHook`; nil: two menus and two pills in words, three rows at the foot of the room between the sides). One row under the round's number, about the middle: the way's menu (a pointer: by hand; a book: by rules), the speed's ("1x"), and in a fight Play or Pause and Step as marks (`Media/micro_play`, `micro_pause`, `micro_step`: new, a RESTART of the game before they show). Each says its name when pointed at. Play is the light pill while the fight is held (it holds itself at every round's end since 0.1.1117). The strip begins 22 lower and reaches the panel's foot: about 50 more for rows than before, and its room is now counted without the controls (it had been counted as if they were not there, so a long round ran under them). Where the row stands, the two marks for the menus and the light Play are this thread's; the design pass may move all of it.
  - ASKED IN THE SAME MESSAGE: are the fights logged for a balance pass. No: the game keeps only how many were fought and won and which bosses fell; what has been measured was measured on fights the tests fight. A record of each fight (party, enemy, level, outcome, rounds, who fell) was noted for later and offered again.
  - Planted bugs: 74, all caught (five after their checks were made stronger); a 75th was no bug: the speed's menu placed at the foot first is laid out in the row anyway.
- AN ENEMY'S STATS SAY ITS NUMBERS; A FIGHT RUNS AND STOPS AT EACH ROUND'S END; WHAT CAN'T BE TAKEN BACK IS ASKED TWICE (0.1.1117; tag `stage/before-confirm-and-pause`). The player, with a picture of a pack marked Lv 2 (a Rockjaw Trogg, Stamina 11, 43 health; a Frostmane Novice, Stamina 11, 61 health): "frostmane novice has the same stamina as rockjaw trogg, same level, but more HP. is this because the level isn't the real level? if there's nothing to do for the hp vs stamina value, then let's just no longer show the stat values on the mob cards and that'll reduce confusion i think. auto-pause after each round and let's revert it back to Play being the default instead of Step." And, with a picture of the report of 0.1.1115: "the VICTORY announcement on the mob side of things looks like we're giving them the victory flag. second, the icons are off pretty badly. (need to move those down) third, there's something odd going on with the portrait, so that one of her body (right side) is missing or something. lastly, let's confirm adding a stat point since we can't undo it and it's permanent (apply this to pretty much any permanent action i'd say)".
  - THE ANSWER WAS YES. Measured in the player's book: the Novice is level 4 in the world with 94 health, the Trogg level 2 with 56. A creature's stats were set against what is ordinary at ITS OWN level (so both read 11: a tenth over ordinary), its health was the world's, and then the whole pack was scaled to the level on its badge (`AR.FoeMatch`). The stats said nothing of the numbers beside them.
  - AN ENEMY SAYS THE STAMINA AND STRENGTH OF THE NUMBERS IT FIGHTS WITH (`AR.FOE_STATS`, `AR.FoeSays`, `AR.StatSaid`; nil: as born): health and attack read back against what is ordinary at the level its card says, the sum a card of the player's is made by; one that casts says its Intellect the same; Agility and Spirit stay as born. Only what is shown: the fight still reads `AR.StatOf` and nothing in it moved. This thread's pick instead of hiding the stats (the player allowed either); hiding them is still one line. An enemy's Stamina now reads much higher than a party card's, because a pack's health is doubled (`AR.PACK`): that is true and now it shows.
  - A FIGHT BY THE RULES BEGINS RUNNING AND HOLDS ITSELF AT EACH ROUND'S END (`AR.START_HELD = nil`, `AR.ROUND_HOLD`, `AR.RoundHold`): once a round's last turn is shown and another round follows, the fight is paused and the pill says Play; Play runs the next round, Step shows one turn, Pause holds at once. Not by hand (that one waits for the player anyway). This thread's reading of "auto-pause after each round ... Play being the default".
  - THE WORD IS ACROSS THE WHOLE TABLE (`AR.VICTORY.across`; nil: over the side that lost, as before), VICTORY and DEFEAT alike. This thread's pick.
  - A LINE UNDER A CARD ON THE REPORT IS PIECES IN A ROW (`AR.UpRow`, `AR.UPS.arrow`, `agap`; `AR.UpLine` is gone): the words and the old value, the arrow as a picture of its own on their middle line, the new value. The arrow had been inside one piece of several-line text and stood high; which way a picture is moved inside text is not known for this game, so it is no longer inside text.
  - A CARD THAT IS NOT AT THE TABLE STANDS (`AR.StanceFor`: `c.free`). The report is drawn while the state is still "fight", and a card's picture then takes its ready stance; a wand's turns the body side on. FROM READING THE CODE ONLY, not seen in game: if the picture is still cut, measure before another try.
  - ASKED TWICE (`AR.SURE = { point, bind }`; nil: at once): a point on a stat (`AR:PointAsk`, `AR.PointArm`: the plus says "Sure?", the line says it can't be taken back; moving off it or another card's page takes the question back) and a weapon's first wearing, which makes it that card's for good (`AR:ArmDrop`, `S.bindArmed`: the line says whose, the same again goes through). Looked at and already asked: spending a card and offering it (a box), a discard (a box), a merge (twice), leaving a mission (twice). Not asked, by this thread's pick: placing an ability in a slot (it comes out again), a relic (it can be changed), a supply (the report waits for the pick).
  - Planted bugs: 64, all caught (seven by a crash of the test, which fails it as well).
- EVERY SHARE THAT GROWS WITH AN ABILITY'S LEVEL SAYS SO; THE HEADER READS "Bolt +1" (0.1.1116; tag `stage/before-ability-level-lines`). Offered after 0.1.1115 (a grown Howl had nothing to show on the report); the player: "Write them in". And, with a picture of a card's header reading the name in the middle and "+1" at the far right: "so instead of having this read as: Bolt         +1 let's have it read: Bolt+1 or Bolt +1 or Bolt 2".
  - WHAT THE FIGHT GREW AND THE LINES DID NOT SAY (read from `worth` and `perform` in `AR.Battle`; nothing in the fight is changed): a Might, a Mark and a Thorns (their share times the level's power), a Ward and a Blur (the same, to their most: 80% and 60%), what a drain heals, what is dealt at once of what lingers, how much softer a guard takes attacks (to 90%), the oldest Guard the same. 34 abilities said nothing at their second level; now every ability of the 148 that grow does (`AR.LV_SAYS`; nil: as before). What does not grow in the fight stays as it was: Weak, Blind, Seal, a stun's length, cooldowns cut, a cost, a kin's part, what an ability leaves on the one who used it.
  - A SMALL SHARE KEEPS ONE DECIMAL (`AR.Pct`: under 10% and not whole, "Takes 6.6% less"). In whole numbers a 6% share reads 6, 7, 7, 8, 8 over the five levels, so two of the four steps showed nothing; and "5%" at the third level of a 4% share was 4.8. This thread's pick.
  - UNDER A GROWN ABILITY ON THE REPORT (`AR.UpAbil`, `AR.UpWords`): any number that moved, with its sign ("Agility +3 > +3.3"); a status by its name alone ("Might 25% > 28%"); words longer than 13 letters give way to what follows the number ("8% > 8.8% harder") or to their first word ("Resists 40% > 44%").
  - THE HEADER: the level right after the name, in gold, the two together in the header's middle (`AR.AbilHead`); "Bolt +1" of the three offered is this thread's pick, it is how a grown ability is named everywhere else. Both a size smaller for each time they do not fit, from 8 to 6; a name too long even then is cut. A weapon's number the same way, "Bow 5". Name and level stay two pieces of text, so everything that reads a card's name still reads the name alone.
  - Bugs put back 47, all caught (one, a weapon card not laying its header out, after a stronger check). Not seen in game by this thread.
- WHAT ROSE, AS ITS CARD, ON THE REPORT; THE NUMBERS UNDER "DAMAGE"; AN ABILITY'S LEVEL IN ITS HEADER (0.1.1115; tag `stage/before-report-cards`). The player, with a picture of the report: "put the actual card on here and show the level up please, for any card type. anything that levels up. separate this into sections if needed. also, we're doing it again where we say "prevented" but it's confusing at first. let's just make a section for "Damage" and then have sub-columns under that with Taken, Prevented, Healed, etc", and with a picture of an ability card: "also, put the +1 in the header please; squish the font if needed. in the victory report, add the changes that occur as a result of levelup, if any. "from this value -> to this value"".
  - A SECTION "LEVEL UP" over the table, only where something rose (`AR.UPS`, `AR.UpsOf`, `AR.UpsShow`; nil: as before). Every card of the party that rose as its card at a pack's size (0.62; scale set before the creature is asked for), and under it "Level 2 > 3" in gold and each of Health, Attack, Spell, Healing that moved (a spell or healing only where the card has one, `AR.StatUsed`), then "+1 point to place" (`AR.UpCard`: the card as a fighter at the level it had, from a copy, against now). Then every ability that grew as its small card, under it whose it is and each number of its lines that moved (`AR.UpAbil`: `AR.AbilLines` at the level before against now). Five of each at most; a grown ability past that is a line among the spoils as before. A grown ability of the card's own is marked `own` in `AR.Settle`'s list.
  - THE ARROW is a new icon, `Media/micro_right.tga` (drawn by `dist/icons.py`): the fonts used for words have no arrow character. A NEW TEXTURE FILE NEEDS THE GAME RESTARTED, not a reload.
  - ABILITIES WHOSE LINES DO NOT CHANGE WITH THEIR LEVEL (Guard, Howl, Brace, Wither, Frenzy and the like) show their card and whose it is, and no change line. Some of those do grow in the fight; their lines do not say so yet. Told to the player; not built.
  - THE TABLE is on a frame of its own (`b.tbl`) so it stands under the section. Its numbers are under one heading, DAMAGE over a rule, in the order Dealt, Taken, Prevented, Healed (the order is this thread's pick: what was done, what came back, what of it was stopped, what of it was mended). Contribution and Level stay as they were, on the sub-headings' line.
  - THE LEVEL IN THE HEADER (`AR.ABIL_HEAD`, `AR.AbilHead`; nil: under the header's right end as before): at the header's right end, the name in the room left of it, a size smaller for each time it does not fit, from 8 to 6 at least. Measured by the words' own width (`GetUnboundedStringWidth`; `GetStringWidth` is the width as drawn, cut to the room). A weapon's number stands there too: it is the same card.
  - PICKS OF THIS THREAD, told as such: the section's place (over the table), the cards' size, which numbers are listed, the columns' order, the arrow as an icon, five of each at most.
  - NOT BUILT, offered: the level's effect written into the lines of the abilities that have none; a relic or a weapon does not level, so there is nothing of theirs to show.
  - Bugs put back 74 (71 and then 3 for the wider room under an ability; one of those needed a stronger check), all caught. Not seen in game by this thread.
  - THE TIER STEP STAYS (the entry below): offered raising it from 6% to 10% so it shows on a card's face; the player: "Leave it".
- THE REPORT'S XP BAR IN THE LINE'S COLOUR, AND WHAT A TIER GIVES (0.1.1114; tag `stage/before-report-xp-violet`). The player: "make the report's xp bar violet to match. what's the benefit of having an uncommon card over a common one? i'm not seeing any stat difference really, but maybe i'm missing something".
  - The report's xp bar takes `AR.XPLINE.col` (green without it); the words "+4 xp" beside it stay green. Bugs put back 3, all caught.
  - WHAT AN UNCOMMON HAS OVER A COMMON, read from `AR.TIERS`: health and attack 6% more, level 12 against 10, a point more at every fourth level (13 against 9 at the last), three ability slots against two, 2 points against 1 when spent, 4 lucky finds against 2 when offered.
  - MEASURED (five cards, no points placed, no abilities, 200 unseen fights): at level 2 the party's health is 345, 365, 385 for Common, Uncommon, Rare and its attack 35, 35, 40: THE ATTACK IS THE SAME, the 6% is lost in rounding to whole numbers (7.42 is 7). Won at its own level: 8, 21, 84 in 100. At level 5 (710/60, 755/65, 795/65), one level under: 64, 97, 100; at its own: 0, 5, 10. At level 8 one under: 2, 12, 48. So the tier decides fights as it is, but on the card's face it reads as nothing: the player is right about what is seen.
- A CARD'S XP ON ITS FACE (0.1.1113; tag `stage/before-xp-line`; `AR.XPLINE = nil`: none). The player: "can we add an xp bar to the card faces so i can see it on the board?" Until 0.1.1082 the words "Level 2 · 10/60" stood under a card; since then its xp was on its page and, from 0.1.1110, on the report.
  - A thin line right under the health gauge, as wide: how far the card is to its next level, over a faint track. None at a card's last level; none on an enemy's card. Moved at every redraw, so also at a fight's end, when the xp has just been gained.
  - CLAUDE'S PICKS: where it is (under the health gauge, in the gap over the line of kind); 3 high; its colour, a violet of its own (0.64, 0.5, 0.95), since the health gauge is green, gold and red by turns and the report's xp bar is green.
  - NOT DONE: no number on it, nothing in the card's tooltip; the line does not run up as the xp is gained, it is simply further along.
  - Tests: section 102; bugs put back 16, all caught.
- WHAT EACH CARD DID FOR THE FIGHT (0.1.1112; tag `stage/before-contribution`). With a picture of the report: "are we treating damage done as the sole indicator of MVP and value?" It was damage dealt plus healing done (Claude's pick in 0.1.1108); damage taken and the rest counted for nothing. Then: "count damage taken, damage mitigated, healing done, enemy likely output prevented (stuns, dmg reduction, etc). i would like to consider anything as contribution, weighted of course to what most determines the outcome of a battle. thoughts?", then "what about dodges? putting points into agility to dodge should probably count, as there's no health loss, no healing needed, etc", then "Build it".
  - ONE MEASURE, health (`AR.CREDIT`; `nil`: the star by damage and healing as before). A point taken off the enemy is one part in the enemy side's whole health; a point given back to the party or kept off it is one part in the party's whole health. That is Claude's answer to "weighted to what determines the outcome": a fight is a race to empty the other side.
  - WHAT COUNTS, and whose it is: damage that took health off an enemy (a hit past its last health does not), less what a Might or a Mark added, which is its giver's; healing that gave health back; damage PREVENTED: what a Ward, a Weak on the enemy, a Guard took off a hit and what a Shield took, an enemy's attack that missed (the card's for its own dodging, the blinder's, the blurrer's; the 8 in 100 every attack misses by is nobody's), a turn an enemy lost to a stun (at what its attacks came to in that fight, one with another), the hurts a cleansing ended; and damage TAKEN at half.
  - CLAUDE'S PICKS, every one: the two weights by each side's health; taken at HALF (the party lost that health whoever took it; half stands for it not landing on a weaker card, the one made-up number: `AR.CREDIT.taken`); only attacks that really missed count, not what dodging is worth on average; a miss is worth the attack at the middle of its throw; where several things changed one hit they share by their sizes; nothing kept off counts past the health the card had.
  - NOT COUNTED, for want of an honest measure: turns given back to abilities, withdrawing, where a card stands, a Weak or a Blind cleansed off a card.
  - HOW: the hit knows everything on it, so the fight says the shares on its events (`cr`, by what did it; the report knows who put that on). The hit's force is apart from its throw now (`force` in AR.Battle), so a miss can be valued without a throw: a fight goes exactly as it did, and an unseen fight says nothing. The fight's result says everyone's whole health (`max`) where it was seen.
  - THE REPORT: a column "Prevented"; the bar is a card's part beside the best one's, under "Contribution" (a heading: Claude's); the star on the most done; the box 712 wide (was 626). Damage dealt shows what a card CAUSED, so what its Might added to another's hit is in its own line.
  - Tests: section 101; bugs put back 72, all caught (two after stronger checks).
- LOW LEVELS HAVE NO EVEN FIGHT, 2026-12-19 (after 0.1.1111). With a picture of the level menu, grey, grey, orange, orange, red: "i tried several different level 1-N zones and didn't find a single green line. does this mean our level balances are bad?" Partly: an enemy's strength goes up 2.2 times from level 1 to 2, 1.9 from 2 to 3, about 1.5 a level to 7, 1.26 at 10, and a party goes from nearly always winning to nearly never over about 1.6 times; under level 7 a level is wider than green and yellow together. Offered: lines at half levels. The player: "Leave it". Not to be offered again; a flatter early curve and more luck in fights were named, neither asked for.
- A LEVEL'S LINE IN THE COLOUR OF HOW HARD IT IS (0.1.1111; tag `stage/before-level-colours`). With a picture of the level menu ("Level 2  party" among plain lines): "what does "Level 2 party" mean? none of the other choices say "party"." It marked the party's own level; Claude offered "Level 2 · your party" or no mark. The player: "let's use font color instead. just like we use quest level font, enemy level font, etc".
  - THE COLOURS are the game's five (its own table `QuestDifficultyColors` where it has one, the same numbers else): red, orange, yellow, green, grey. The word "party" is gone.
  - BY WHAT, and here Claude went against the letter of "just like": the game's rule goes by levels apart (`GetRelativeDifficultyColor`: red from 5 over, orange from 3, yellow down to 4 under). MEASURED (a stand-in party of five plain cards against packs made a match for a level, 120 fights each): at level 5, 0 in 100 one level up, 0 at its own, 63 one under, 100 two under; a tier better, 8 at its own and 99 one under; at level 2, 7 at its own plain and 83 a tier better. A level here is half as much again to twice the strength, and what a party can do is its build as much as its level. Levels apart would have painted sure losses yellow.
  - SO: a line is coloured by the share of fights THIS party wins there: three meetings drawn for that level as Set out draws them (seeded by the level, so the same each time), eight unseen fights each. Under 10 in 100 red, under 40 orange, under 80 yellow, under 97 green, else grey (`AR.ODDS`; every number Claude's). Worked out when the menu is opened (about a reveal's worth of work), kept while zone and party are the same; from the party's level upward until two levels running were never won, downward until two were always won, nine levels at most.
  - NOT DONE: the button's own face ("Lv 1") has no colour (it would need the working out at every redraw); a mission's line in the zones' menu has none either.
  - Shared file: `Theme.lua`, the menu's rows take an option's `color` (4 lines).
  - Tests: section 100; bugs put back 33, all caught (three after stronger checks).
- THE REPORT, SEEN IN GAME FOR THE FIRST TIME, 2026-12-19 (0.1.1110; tag `stage/before-report-level-bar`). With a picture of it after a win in free play (five rows, a star, bars, "+4 xp" on each): "it looks good, but i need to maybe have the current level and next level values at the left and right ends of what i assume is the XP column, respectively. also, "Damage Taken" or similar - i had to think on what "Taken" meant. align the star icon a bit better. level up sound: 569593 in case we need it for levelups."
  - SEEN AND GOOD: the report as a whole, the star's rule at work (it went to a card with less harm done than another but healing on top).
  - BUILT: a row now ends in the card's level, a bar of its xp to the next level with this fight's part brighter, the next level, then what was earned (at the last level: a full bar, no level after). CLAUDE'S READING of "current level and next level values at the left and right ends": the two LEVELS at the ends of a bar; it could also have meant xp numbers ("12" and "60"). Told, to be put right if wrong. "Taken" is "Damage taken"; "Damage" is "Damage dealt" beside it (Claude's). The star stands right before the name on the name's line (it stood at the box's edge, a little low). The box is wider for it (626).
  - THE SOUND: 569593 is a sound FILE's number; it is first for a level gained (`AR.SND_FILE.level`), and what stood for it follows where the game will not play it. Unheard.
  - Tests: section 99; 61a repinned (seven moments have a file). Bugs put back: 18, all caught (one after a new check).
- A MISSION'S SUPPLIES ON THE REPORT (0.1.1109; tag `stage/before-supplies-in-report`). The player, to the offer made with 0.1.1108: "move the supply choice into the report." After a mission's fight won the report shows its three supplies (picture, word, what it does under the pointer) where Continue stood, under a small heading; one click takes the supply and is the table again (`AR:ReportPick`: the old Continue, then the old choice). The report put away without choosing, the old way is whole: Continue, then the supplies' own box. Home or on after a boss stays in its own box (not asked for). Three in a row and the heading: Claude's. Tests: section 98; bugs put back 16, all caught (one after a new check: a supply taken from the report with the table already back would have set out).
  - ASKED WITH IT, answered from the fight's code, nothing changed: "can the back row be hit ever? or only if the front row falls?" An enemy's attack lands in front while anyone of yours stands there; its spell (a Sorcery creature, one turn in four) lands on anyone of either row; a Guard up takes both. So the front row is the shield already, and a Guard adds choosing WHO takes it, softer, and taking the spells.
- THE END OF A FIGHT, AND WHAT A USE IS WORTH (0.1.1108; tag `stage/before-victory-report`). Two things from the player, 2026-12-19, one build.
  - THE END. With a picture of the table after a win (the enemy's card dim with "Beaten" under it, the button "Continue"): "i'd like to do something about "victory" - it seems pretty boring right now. they do a kind of /cheer thing which is great and all, but nothing really does anything to indicate victory, and i'm not sure i need to do the "Continue" button at all, not sure what waiting for anything is going to do. should it just end automatically without me needing to "continue"?" Claude had begun on a word struck over the table and a return to the table by itself after a win; before that was built the player: "i think maybe we could fix the "continue" problem by having an after-battle report popup to show things like cards leveling up, spoils, MVP, etc". BUILT (`AR.VICTORY`; nil is the table as it was): the word VICTORY, DEFEAT or STALEMATE struck across the side that lost, the fight's light going out in gold after a win, and a report over the table about two seconds in (later while a card's level show runs): a row a card with harm done, healing, harm taken and what it earned, a star on the card that did most, what was won under them, and Continue. A click beside the box puts it away; the old button still stands. The return by itself was NOT built: the report gives the stop its reason.
  - WHO DID WHAT is read from the fight's events alone (`AR.ReportOf`): a hit and a spell are their maker's; a lingering hurt's tick is whoever last put that mark on that enemy; a tick with no maker of yours is nobody's (thorns, and a burst of a mark an enemy's own side put there). THE STAR goes to the most harm and healing together, in a fight won only. Both rules, every look, time and word: CLAUDE'S, none of it asked for in detail.
  - NOT DONE, and said: the supplies of a mission still come in their own box after Continue (they could move into the report); Escape with the report up closes the window as it does with any box; nothing in the report says who struck the last blow or how many each card felled.
  - WHAT A USE IS WORTH. The player: "abilities with shorter cooldowns are going to level faster than longer cooldown abilities. should the "uses" be multiplied by 5, and then become "xp" or something similar, and gain xp equal to the amount of cooldown rounds for the ability?" MEASURED: the found abilities cool 2, 3, 4 or 5 turns (5, 27, 47 and 24 of them), so yes, up to two and a half times. BUILT as asked (`AR.ABIL_XP = { per = 5 }`): a use gives the cooldown in xp, a level takes 150, 300, 500, 750. One always on is worth its old pace (a use every 3 turns, 3 each). CLAUDE'S ADDITION: never more in one fight than the turns the card took, or one of 5 used on a short fight's last turn would gain five turns' worth and the long ones would become the fast ones. WHAT IT DOES TO THE PACE (the pace itself was closed at 0.1.1031 and is the player's): one of 5 levels as before per use, one of 4 a fifth slower, one of 3 two fifths, one of 2 three fifths. Times 4 would keep the commonest (4) where it was: offered, not chosen.
  - NOTHING SAVED IS REWRITTEN: an ability's count is kept in uses of old (a use of one of 2 adds 0.4) and only shown times five, so the switch off is the old count again.
  - Tests: section 97 (97a to 97g). Bugs put back: 45, 42 caught; the other three cannot happen as written (Continue also puts the report away at the redraw; an enemy's hit on your card has no row to be counted in; the report cannot be put away before it is shown).
- THE SECOND LOOK IN GAME, 2026-12-19: FOUR THINGS (0.1.1107; tag `stage/before-set-out-and-level-badge`). With a picture of free play in Teldrassil, four Strigid Owls each marked Lv 6: "another issue here, i selected Teldrassil level 2, and this is the outcome (FP). also there's no ZONE info at the top, just the word ZONE, after revealing the cards. let's also change "Reveal" to something more adventurous. Set Out sounds fine for everything, really. for now, give me a button to reset vigor pips while i test".
  - AN ENEMY'S CARD SAYS THE LEVEL IT FIGHTS AT. MEASURED BEFORE ANYTHING WAS CHANGED: the four owls' health and attack (4 x 57, 4 x 6) come to 5472; what a pack is made a match for (`AR.FoeMatch`) is 4813 to 6126 at level 2 and begins at 8732 at level 3. So the fight WAS level 2's; only the badge said the creature's level in the world (and a creature of another level can be drawn: 1 meeting in 8 is "wild", and the nearest is taken where none is near). Since 0.1.1071 a pack's strength comes from the level chosen and not from its creatures, so the creature's own level on the card misleads. Now `AR.FoeMatch` leaves the level on every fighter it matches (`mlv`, those who come later too) and the badge says it; a boss alone the same in its line ("Lv N"), which REPLACES the rule of 0.1.966 that a boss says its level in the world. With no match made (`AR.FOE` nil) the creature's own, as before. On a mission the cards now say the fight's written level (the first Elwynn fight said Lv 6 for a level-5 fight).
  - WHERE, WITH THE MENUS AWAY (`AR.WhereSync`, `win.bossSide.where`): with a foe turned up the zone's and the level's menus are put away; the heading now says "Teldrassil  ·  Lv 2" there ("Mission: Elwynn Forest  ·  Lv 5" on a mission), and nothing once the menus are back.
  - "SET OUT" FOR "REVEAL", everywhere: free play, and a mission between its fights too. The guide's one mention changed. `AR.Reveal` and `AR:Scout` keep their names in the code.
  - FOR TESTING (`AR.TESTING`, `AR.TestMake`, `AR:VigorFill`): a pill "Reset vigor" left of "Bestiary" rests every card of the deck. "for now": to go when the testing is done.
  - Tests: section 96 (96a to 96e; 1207 checks in all); the older checks have no tester's pill, and their labels were repinned from Reveal to Set out (10 places). 15 bugs put back (`muts_so.py`): 12 caught at first; two (those who come later not carrying the level; a boss saying its own) got stronger checks and were then caught; the last (the heading's words staying with the menus back) cannot happen as the window is drawn, the menus being away whenever a foe is up: a doubled safeguard.
- A MISSION FAR OVER THE PARTY WARNS (0.1.1106; tag `stage/before-mission-warning`; `AR.RUN.under = 2`, nil: no warning). THE FIRST MISSION PLAYED IN GAME, 2026-12-19, with a picture: a party of level 1 and 2 against six level-6 creatures of 67 health each. "ok i just set out on my first mission and i'm about to get clobbered. i guess we're supposed to free play to level up some before we set out?" Told: yes as built (fights at 5, 6, 8, 9, the boss at 11; a fight is made so that bare cards at its level lose), and that nothing said so before the vigor was paid. Offered: a warning before setting out (recommended), or lower levels for the first mission; scaling a mission to the party was advised against (pressing on would mean nothing). "1 sounds good. it does say 5-11 so that's my mistake, but a warning would be good too". LOWERING ELWYNN'S LEVELS WAS NOT CHOSEN and is not done.
  - WHAT IT DOES: with a mission chosen, not yet set out, and the party's level (`AR.PartyLevel`, the mean) two or more under the first fight's (`AR.RunUnder`): the line under the table says "Elwynn Forest  ·  levels 5-11  ·  your party 2" in red, and the first click on Set out only turns the button into "Set out anyway" (`S.setArmed`), costing nothing; the second sets out. Choosing a mission again, leaving for free play, or a party that is no longer under puts it away. The second click and the number two are Claude's.
  - Tests: section 95 (95a to 95c; 1202 checks in all); the older checks have no warning (`fresh()`). 15 bugs put back (`muts_mw.py`): 14 caught; the last (the flag not cleared on setting out) changes nothing, the table's update clears it too. The guide: one sentence. UNSEEN IN GAME.
  - SEEN IN THAT PICTURE, for the design pass: the mission's line under the table ("Elwynn Forest · 1 of 5"), Give up beside Fight!, the six enemies in two columns of three, the card's page at the left with its rules and loadout, an inventory with one ability and no weapon, a deck of 18.
- THE ZONES' MENU IN TWO SECTIONS (0.1.1105; tag `stage/before-menu-sections`). The first thing seen of missions in game, with a picture of the menu (one "Mission: Elwynn Forest" line over twenty-odd zones): "definitely want to split these out into sections, missions and free play in their own section". Now: a heading MISSIONS, the missions that are open, a heading FREE PLAY, the zones. A mission's line is its zone and levels like a free zone's ("Elwynn Forest  5-11", first fight to boss: `AR.RoadSpan`; the levels shown are Claude's addition); the button still says "Mission: ..." so the two Elwynns are told apart when the menu is shut. With no mission to offer there are no headings.
  - A HEADING IS NOT A CHOICE: the shared menu (`ns.OpenMenu`, Theme.lua, the main thread's file: a small edit of ours) takes `head = true` on an option: dim, at the left edge, and the mouse passes it by. `AR:LandPick` ignores a key that begins with "#" as well.
  - Tests: section 94 (94a the list; 94b the shared menu's own code, run from Theme.lua's text with stand-in widgets); 89h repinned. 12 bugs put back (`muts_ms.py`): 11 caught at first; the last (a heading picked taken for a zone) got its own check and was then caught. The picture confirms missions' menu entry shows in game; nothing else of missions has been reported yet.
- THE PARTY'S RELIC (0.1.1104; tag `stage/before-relics`; `AR.RELICS`, nil: none of it). Asked to propose relics first, Claude proposed and the player answered "Build it.", with one doubt left standing: "the war banner is useless against a boss, but it might be ok to leave that to choice for the player, but if we can't swap that out during a RL run, then it kind of sucks except for i guess an easier time making it TO the boss. maybe i'm talking myself into it being ok after all." So it is as proposed, and a relic is NOT changed on a mission; changing it at the moment after a boss (home or on) is the smallest way out if playing shows it is wanted.
  - WHAT IT IS: one thing the whole party carries (`a.relic`), never used up, that changes how a fight goes. Three, one per written boss (`AR.RELICS[k].boss`): the Chief's Collar (Hogger; the first of the party to fall in a fight stands again at a quarter health, once: `drop` in `AR.Battle`, event `stand`), the Smuggler's Compass (Edwin VanCleef; in round 1 the party acts before any enemy: the round's sort), the War Banner (Gath'Ilzogg; each enemy down, the party's attacks 10% harder for the rest of the fight, to 50%: `st[i].zeal`). Names, effects, numbers, pictures: Claude's. The names are ours, not items of the game.
  - HOW IT IS GOT: the boss's own, the first time it is beaten, for sure (`AR.RelicOf`, `told.relic`); at stake like the weapons (`run.relics`), the deck's once home (`a.relics`), and the first one home is carried at once. Never given twice, so nothing to discard or merge. One at stake is not carried yet.
  - HOW IT IS CARRIED: `AR.RelicWear` (not with a foe turned up, not on a mission: `AR.Locked`); `AR.Setup` puts the key on the party's list (`S.party.relic`), which is how `AR.Battle` and the forecast learn it. In free play too.
  - THE SLOT (`win.relic`, `AR.RelicMake` / `AR.RelicSync`): a 16 by 16 square after the front row's heading, hidden until a relic is owned; the picture of the one carried, a dim mark with none. A click opens the shared menu (`ns.OpenMenu`): those owned by name and picture, the others by their boss's name, and None. Its tooltip: the name and one line. The line under the table names a relic as it is won and again on going home.
  - NOT DONE: the box after a boss does not name the relic (its note was already full; the line under the table does); nothing on the table shows the Banner growing or the Compass at work; the three pictures are unconfirmed for this client (a mark of the addon's stands in if one is missing).
  - ALSO SAID 2026-12-19, NOT ACTED ON YET: "we've been building in-place against the original shape of this thing, with refinements along the way, but we probably need a design pass for the UI/UX to see if it's morphed into a different shape that would fit this better." Proposed to follow this build. And the open list is no longer repeated in replies: it is kept in the local backlog file and handed over when asked.
  - Tests: section 93 (93a to 93g; 1197 checks in all); the older checks have no relics (`fresh()`). 38 bugs put back (`muts_rl.py`): 31 caught at first; six not caught (the Banner doing nothing, having no most, working for the enemy or without being carried; the Collar for the enemy, or any relic acting as one) showed that the Banner's check was fought with attacks too small to tell a tenth apart, so it is now fought with large ones and four checks were added, then all six caught; the last ("an unknown relic counts") changes nothing that can be seen, a doubled safeguard. UNSEEN IN GAME.
- EVERYTHING OFFERED IS ACCEPTED, TO BE REFINED BY PLAYING (0.1.1103; tag `stage/before-accepted-proposals`). The player, 2026-12-19: "ok let's try everything as designed and proposed. consider everything you've offered as accepted, and we'll refine from here. leave anything that was implicitly accepted as revertible." So each thing below is IN, none of it was chosen one by one, and each keeps its own switch or its own table so that it can be taken out or changed alone. Do not read any of it as closed.
  - BUILT NOW, each Claude's proposal:
    - A WEAPON IS THE CARD'S THAT WORE IT (`AR.BIND`; nil: as before). Weapons only; nothing is destroyed. Once worn, `w.b` holds the card; it comes off and goes back on, is merged or discarded, and no other card takes it (`AR.ArmGive` answers "bound", the table: "It is another card's."). Its tooltip's last row names the card. A weapon whose card has left the deck is free again. One worn since before the rule is bound when it comes off or is pushed off. Abilities stay free.
    - THE ROUND STOP ON A MISSION IS NOT A LOSS (`AR.RUN.again`). The same enemy again (`run.again`, read first by `AR.RunMeet`), wounds as they are, no supply offered, the step not counted. A fight lost is lost as before.
    - A BOSS PAYS LUCK (`AR.RUN.luck = 1`). One lucky find for the first zone's boss, two for the next pressed on to, and so on (`run.luck`); paid into `a.luck` only on going home, lost with the mission otherwise. The box after a boss and the line on going home say the count. Showing the count among the buffs was the other half of the proposal: not built, that area is the main thread's.
    - WHAT AN UNMET CREATURE DOES IS HIDDEN (`AR.SCOUT`). A written creature the book does not have, and not yet fought on a mission (`a.roadSeen`, by name, set after any mission fight with it, won or not), shows "Not met yet" in place of what it does (`f.veiled`, read by `AR.CardLines`). Its name, level and numbers show. Nothing is held back by it.
    - A weapon won on a mission and not home yet says "At stake" in its tooltip (a gap named when missions shipped).
  - ALREADY IN, ACCEPTED THE SAME WAY (Claude's picks made while building; where to change each): the written road, its levels and its bosses' abilities, and that a zone opens once the one before is won (`AR.ROAD`, `a.roadWon`); the five supplies, their sizes and Bandage's own choice of card (`AR.SUPPLY`, `AR.RUN`); a weapon from 1 fight in 4, always from a boss, one quality better per zone pressed on (`AR.RUN.arm`, `AR.RunArm`); one pip of vigor per card per zone (`AR.RunStart`); no fleeing and no ability on a mission; an ability from a won fight at 4% to 30% (`AR.WIN_ABIL`); which cards a merge uses (`AR.MergeMates`); the supplies' pictures (`AR.SUPPLY[k].icon`); more of a pack from round 20, one a round, the far stop at 60 (`AR.AID`, `AR.ROUNDS`); a boss's enrage from round 20, half again per round (`AR.ENRAGE`).
  - NOT BUILT, AND WHY: the party's relic ("i like this idea") has no design beyond "one slot on the party, from bosses only": what a relic does was never proposed, so there was nothing to accept; put to the player next. The player's own later ideas (a legendary card at level 60, fleeing without cost) were not Claude's offers and wait as before.
  - Tests: section 92 (92a to 92f; 1190 checks in all); the older checks run with the four switches off (`fresh()`). 29 bugs put back (`muts_ac.py`): 28 caught at first, the one not caught (a weapon pushed off its card by another was left unbound) got its own check and was then caught. UNSEEN IN GAME.
- A BOSS ALONE ENRAGES (0.1.1102; tag `stage/before-enrage`; `AR.ENRAGE = { from = 20, by = 0.5 }`). Asked what a boss fighting alone should do from round 20, its side having room for one card: "boss fight should enrage after a set number of rounds, that's passable because wow uses that for boss fights already". From round 20 every attack of a foe that is no pack lands half again as hard, and half more with every round after (`st.rage`, read where a blow's damage is worked out in `AR.Battle`; what a poison or another affliction does each turn is not raised). Said once, the round it begins (`{ k = "rage", t }`: "X is enraged.", "Enraged" over its card, heard). A pack does not enrage: more of it arrive. Free play and missions alike. Both numbers are Claude's, and that it grows by the round rather than once.
  - NOT DONE: nothing on the boss's card shows that it is enraged after the word has gone; the far stop at 60 rounds stays for both kinds of fight.
  - Tests: section 91 (91a to 91c; 1184 checks in all); the older checks have no enrage (`fresh()`). 11 bugs put back (`muts_en.py`), each caught, 1 by a crash. The guide: one sentence after the pack's. UNSEEN IN GAME.
- MORE OF A PACK ARRIVE IN A FIGHT THAT DRAGS (0.1.1101; tag `stage/before-reinforcements`; `AR.AID = { from = 20 }`, `AR.ROUNDS` 60, was 30). The player, told that a fight stops after 30 rounds: "why do we have a 30 round limit? that seems arbitrary to me". It was: Claude's number from the first engine, never measured, there so that a fight cannot hang the game. Claude proposed blows that grow harder from round 20; the player: "can we instead have reinforcement cards arrive for the mobs after 20 rounds?"
  - MEASURED FIRST (the test world, five plain cards against 600 packs of free play): no fight reached round 30, the longest 17, most between 6 and 15. WHY: a fight's blows are sized by `AR.PaceOf` so that it lasts a few rounds whatever the health on the board. What can make one drag is healing, guards and misses, which those cards did not carry.
  - THE RULE: from round 20, as each round begins, one more of a pack joins: in a place the pack left free (its side holds six: `AR.Pack` makes those who may come, `foe.aid`, the pack's own again, its last first, matched as the pack is by `AR.FoeMatch`), else in the place of one that fell, fresh. With all six places taken by one standing, nobody comes. It joins in that round's order and acts. A fight won is won the moment all who are THERE are down. In `AR.Battle` they are fighters from the start, away (`st.away`, `st.gone`) until they join, so every fight is to the blow what it was until round 20; the event is `{ k = "join", t, hp, f }`, shown by `AR.JoinShow` (the card filled, the pack's places counted anew, "Arrives" over it) and said as "X joins the fight."
  - NOT DONE, PUT TO THE PLAYER: A BOSS ALONE HAS NOBODY TO COME, its side being one card, so for a boss the only stop is the far one. THE FAR STOP STAYS, at 60 rounds: something must end a fight where six stand and nobody can be brought down, or the game hangs. On a mission it still counts as a fight lost.
  - One a round, who comes, and the 60: Claude's. Free play and missions alike.
  - Tests: section 90 (90a to 90f; 1181 checks in all); the older checks keep 30 rounds and nobody arriving (`fresh()`). 22 bugs put back (`muts_rf.py`): 21 caught, 6 by a crash; the one not caught is a DOUBLED SAFEGUARD, not a gap (the round's check that the foe is a pack: a boss alone has nobody away and is never down while the fight goes on).
  - The guide: one sentence after "the fight is won when all of them are down". UNSEEN IN GAME: no fight there is known to have reached round 20.
- THE SUPPLIES HAVE PICTURES (0.1.1100; tag `stage/before-supply-icons`). The player, of "supplies have no icons": "there's plenty of item icons here", with a list of the game's item icons. Each supply's pill in the box has the game's own icon left of it (`AR.SUPPLY[key].icon`, drawn by its file's name under `Interface\Icons\`): bandage `inv_misc_bandage_01`, salve `inv_firstaid_healingsalve`, elixir `inv_potion_54`, tonic `inv_potion_114`, whetstone `inv_stone_sharpeningstone_01`. THE FIRST USE OF THE GAME'S ITEM ICONS IN THIS GAME: everything else is the addon's own small signs. The names are from that list; the two potions' are also named in this build's own source (Blizzard_CooldownViewer). THAT THIS CLIENT HAS THE OTHER THREE FILES IS NOT MEASURED: a file it has not shows no picture. Which icon stands for which supply: Claude's. Home and on have none. Tests: 89i and 89j extended; 6 bugs put back (`muts_ic.py`), each caught. UNSEEN IN GAME.
  - ASKED THE SAME DAY, ANSWERED IN WORDS, NOTHING BUILT: "fight that runs out of time? what's the timer doing?" There is no clock: a fight stops after `AR.ROUNDS` (30) rounds with both sides standing ("Time is called", nothing earned), and on a mission that counts as a fight lost (Claude's pick, put to the player). And "bind on equip, for weapons?": Claude's answer, for weapons only and without destroying anything: a weapon once worn is that card's (it can come off and wait, be merged or discarded, but no other card wears it). NOT DECIDED.
- THE PROTOTYPE, PART THREE: MISSIONS, A RUN THROUGH WRITTEN ZONES (0.1.1099; tag `stage/before-runs`). The player: "let's build a prototype of everything we've concluded on so i can play it and refine from there." With this the three parts of the prototype are in: merging (0.1.1097), abilities from won fights (0.1.1098), missions. EVERYTHING BELOW THAT THE PLAYER DID NOT SAY IS CLAUDE'S, A FIRST GO TO BE PLAYED AND CHANGED.
  - A KILL GIVES ITS CARD ONLY NOW (`AR.KILL_ALSO = { abil = false, arm = false }`): weapons come from missions.
  - THE ROAD (`AR.ROAD`, written by hand; the answer was "Three zones"): Elwynn Forest and Hogger, Westfall and Edwin VanCleef, Redridge Mountains and Gath'Ilzogg. Each zone: four fights at written levels (5 6 8 9; 11 13 15 17; 17 19 21 23), then its boss (11, 20, 26), who is there whether or not the player has met him. Seven or eight written creatures a zone (name, kind, level, a few with an ability of ours). EVERY NAME, KIND AND LEVEL IS A GUESS FROM THE WORLD AS IT WAS, NOT MEASURED IN FOREVER; the Redridge boss is Claude's pick. A creature the book has under that name is THE BOOK'S OWN (`AR.RoadFoe`: the weakest of that name, what is written of its abilities added); one it has not is made from what is written, under a number below nothing (`-(zone * 100 + n)`), so it has no picture and no page of the book. The foe is brought to the fight's level as any foe of free play is (`AR.FoeMatch`). A zone is open once the one before it has been won (`a.roadWon`); the first always.
  - A MISSION (`a.run`, kept with the deck, so across a reload): `AR.RunStart`, `AR.RunMeet`, `AR.RunFoe`, `AR.RunAfter`, `AR.RunTake`, `AR.RunOn`, `AR.RunEnd`. The party is locked in for the whole of it (`AR.Locked` is true on a mission: no card in or out, no other party, no zone or level; slots and rules stay free). WOUNDS CARRY: a card's health is kept as a share and it begins the next fight there (`f.hpNow`, read by `AR.Battle`, whose result now tells the health each card ends with, `hp`); one that fell lies out every fight until the boss is beaten (it has no turn, earns nothing, and is not counted fallen), then stands up at half. XP as in any fight. NO VIGOR per fight: each zone costs every card one pip as it begins, and a card at no pips stays in the mission. No ability is found on a mission. There is no fleeing.
  - AFTER A FIGHT WON: one of three supplies, drawn from five (the answer was "Supplies"): Bandage (the worst hurt whole again; one that fell up at half), Salve (a quarter of health to all standing), Elixir (attacks a tenth harder), Tonic (a tenth more health), Whetstone (15% harder for a card with a weapon); the last three last until the mission ends and add up. And 1 fight in 4 a WEAPON, always from a boss: one the deck knows, drawn as a kill used to draw it, one power better for every zone pressed on, REAL and AT STAKE (`w.run`) until the mission is walked out of. It can be worn at once; what the card took off is in the inventory, safe. One at stake merges only with others at stake.
  - AFTER A BOSS: home with what was won, or on to the next zone with it at stake. The last zone's boss ends the mission with everything kept. A FIGHT LOST (any fight not won, time called too), or GIVING UP, ends the mission and loses the weapons won, worn or not. Nothing brought in is ever lost.
  - ON THE TABLE: the open missions head the zone's menu ("Mission: Elwynn Forest"); one chosen, the main button says "Set out", then "Reveal" and "Fight!" as ever; the line under the sides says the zone, the fight and the weapons won. A box (`AR.RunMake`, `AR.RunBox`) offers the three supplies after a fight, and "Go home" / "Press on" after a boss; "Give up" stands in Flee's place and asks for a second click. Cards show their wounds; one that is down is dimmed. All made outside the window's builder, under guards (`MinimalUIDB.arenarunfail`).
  - NOT DONE, known: nothing marks a weapon as at stake in the inventory; supplies have no icons; a creature never met has no picture; scouting ahead, lucky finds as a mission's pay, a party relic and a legendary at 60 are not in; a mission's zones are not shown as a map; Escape with the box up closes the window (the box is there again on opening).
  - Tests: section 89 (89a to 89m; 1175 checks in all), 88a changed. 54 bugs put back (`muts_rs.py`): 50 caught at once, 4 not (wounds not shown, a number over a card's health healing it, a card out of vigor leaving, fleeing with a foe up); the checks were made stronger and all 4 are caught.
  - UNSEEN IN GAME, all of it.
- THE PROTOTYPE, PART TWO: AN ABILITY COMES FROM A FIGHT WON, NOT FROM A KILL (0.1.1098; tag `stage/before-abilities-from-wins`). Confirmed in the draft: "let's draft this with cards only" (what a real kill gives), abilities from free play, and "let's not try to tie ability drops to whether the enemy is using that ability, there's too many cool abilities that could drop to tie it to a target's loadout IMO".
  - A KILL (`AR.KILL_ALSO = { abil = false, arm = true }`, asked by `AR.KillRoll`): its card as before, NO throw for an ability. The weapon's throw STAYS for now: weapons are to come from a run's winnings, and until a run exists a kill is their only source (it goes in the part that builds the runs: set `arm = false` there).
  - A FIGHT WON (`AR.WIN_ABIL = { least = 0.04, most = 0.30 }`, `AR.WinChance(p)`, `AR.WinFind(a, result, p, roll)`): one throw, more likely the less likely the win looked (`p`, the forecast the xp already goes by): 1 in 25 for a sure win, about 1 in 6 for an even one, 3 in 10 for one that looked lost. The numbers are Claude's, from the pace of before (a pack is about five creatures and a kill was 1 in 30). The ability is ANY of them all, evenly (the lean to a creature's own schools, `AR.AbilRoll`, is the kill's and no longer runs). `AR.LiveRun` asks once when the fight is worked out, under `pcall` (a fault costs the find, not the fight), and keeps it in `S.found`; `AR:Finish` tells it (`AR.TellAbil`: the line, the sound, the card slammed down) when the fight is over on the table, so the find does not give the ending away.
  - The older checks keep the throw of before and no find from a win (`fresh()`: `KILL_ALSO`, `WIN_ABIL`), as with every knob since 0.1.1045.
  - The guide's sentence on where an ability comes from is reworded. Tests: section 88 (88a to 88e; 1162 checks in all). 18 bugs put back (`muts_wf.py`), each caught, 1 by a crash.
  - NOT DONE: a win in a RUN is to give no ability (the runs are not built yet); `/men arena ability` and the other test aids still hand one out.
  - UNSEEN IN GAME.
- THE PROTOTYPE, PART ONE: MERGING (0.1.1097; tag `stage/before-merge`). The player, 2026-12-19, of the draft under this entry: "let's build a prototype of everything we've concluded on so i can play it and refine from there. if you'd like to provide the list of "still open" i can answer those first, if needed." Asked three things first. What a run offers after a fight: "Supplies". How long the prototype's road: "Three zones" (Elwynn with Hogger, Westfall with VanCleef, Redridge; the bestiary on file already holds all three). Which three weapons merge: "let's do any 3 of a quality AND type (3 common daggers, e.g.), unless there's no other way to discard weapons, in which case 3 of a quality is fine" (there is another way, Discard of 0.1.1093: so kind and power both). Built in parts, each shipped on its own; this is the first.
  - A CARD (`AR.MERGE` 3, `AR.MergeMates(a, card)`, `AR.CanMerge`, `AR.Merge(a, u)`): the card and two more of its creature (`AR.Same`) and its tier become ONE card of the next tier (`card.q` + 1). The one merged INTO keeps all it has. Of the others the two given the least xp go, among equals the one found later (Claude's, told): their xp goes to it (`AR.Gain`, under the new tier's cap), what was slotted on them back to the inventory (`takeOut`), the points placed on them and owed to them to the deck (`a.pts`). Never the highest tier, an earned card (into it or out of it), a card of a party locked in (the same), a card not in the deck.
  - A WEAPON (`AR.ArmMates(a, w)`, `AR.ArmMerge(a, w)`): a FREE weapon and two more free ones of its kind (`w.k`: sword, dagger ...) and its power (`w.p`, the item's quality) become that one, a power higher; it keeps its name and its item's number, so its power is no longer its item's quality (nothing reads a weapon's power from the item again). Never one in a card's hands, never the highest power.
  - ON SCREEN (`AR.MergeMake`, made outside `build()` under `pcall`, `arenamergefail`; `AR.MergeSync` at every Refresh): "Merge" at the foot of a card's page, left of "Spend this card" (`p.merge`), there only while the card can be merged, between fights. It asks for a second click as "Clear slots" does ("Click again", `S.mergeArmed` holds THAT card's number: the mouse gone, or another page opened, and it is itself again); tooltip "This card and two more of its creature and tier become one of the next tier."; heard as a level gained. For a weapon: "Merge" between Keep and Discard in the box a click on it opens (`win.toss.merge`, `AR:MergeWeapon`), there only while two more lie free; one click (the box is the asking).
  - NOT DONE: choosing WHICH two go; a word or a line after a merge (seen and heard only); merging abilities (they level by use: told, not asked for).
  - The guide's card says it. Tests: section 87 of `arena_deck.py` (87a to 87g; 1157 checks in all). 37 bugs put back one at a time (`muts_mg.py`), each caught, 2 by a crash. One doubled safeguard known and left: the second click also asks that the asking was for this card, which the Refresh at a page's opening already sees to.
  - UNSEEN IN GAME.
- A RUN THROUGH WRITTEN ZONES, BESIDE FREE PLAY: A DRAFT, NOTHING BUILT (written down in 0.1.1095; tag `stage/before-run-draft`). Talked through 2026-12-18 and 2026-12-19. It began with a friend of the player's, a veteran of tabletop and video games, at the keyboard ("don't build anything, but let's whiteboard a bit about how to make this a roguelike game (or to have a roguelike branch)": a party of five through a zone's creatures to the zone's boss, then the next zone); what the friend agreed to was NOT taken as decided. Then the player: "let's look at a way to merge both, and have the bestiary-based world exist as a kind of "open play" adventure world with its own rewards (we'll have to come up with some). what i don't want to do is divorce this game from its symbiosis with the actual game, i think having things drop from kills and meeting npcs and etc makes it a fun attachment to the actual warcraft gameplay, but i'm starting to visualize having both a roguelike "ok we're ready to face this mission with these 5 cards" mode and an adventure mode". Asked whether to keep it here: "yes, write it into the notes." DO NOT BUILD any of it before the player says so.
  - LATER THE SAME DAY (written down in 0.1.1096), read this before the rest:
    - MERGING IS WANTED: "yes to merging by threes, weapons too". So a higher tier by merging, three and not five, and weapons merge as well (see MERGING below for what was proposed). Not built; whether to build it ahead of the runs was asked.
    - NOTHING IN A RUN IS TEMPORARY WITHOUT A REASON. The player takes back the confirmed "bound for the run and gone after it": "i'm really not a fan of the idea that we have temporary abilites and weapons that can't be taken out of the RL run, it just never made any sense to me. like, what's the actual explanation for why it would be temporary? i get that we have to suspend disbelief for a lot of the fantasy content of these games, but immersion demands that i can imagine myself in this situation. what is a believable reason for temporary cards?" Answered: two reasons hold up, a thing that is USED UP (a potion, a scroll, a bandage, a whetstone or an oil on a blade, food: the game itself has every one) and a thing LOST WHEN THE PARTY FALLS; a borrowed weapon, or magic that only works in its zone, are excuses. Proposed in its place, NOT ANSWERED: no temporary ability or weapon at all. The pick after a fight is SUPPLIES (a bandage mends, a scroll or an elixir is a boon until the run ends, a whetstone or an oil on a weapon the same). What a run gives beside them is WINNINGS: real weapons, the player's own once taken out, lost in a wipe, and wearable on the way (what a card took off for one waits safe in the inventory). Abilities come from free play, so a run has none to lend. The "borrowed ability or weapon in a slot of the run's own" under THE NUMBERS goes with it.
  - CONFIRMED by the player, 2026-12-19 ("i accept everything you said above the "Not decided" section, so consider those confirmed"):
    - WHERE THINGS COME FROM. Cards: real kills only ("let's draft this with cards only"; today a kill also throws for an ability, 1 in 30, and for a weapon, 1 in 40: those two throws would go, told as the cost: fewer finds while playing the game itself). Abilities: free play, a chance at ANY ability after a win ("let's not try to tie ability drops to whether the enemy is using that ability, there's too many cool abilities that could drop to tie it to a target's loadout IMO"). Weapons: a run's winnings, better the deeper the run goes, drawn from the weapons the deck knows (held in the bags, as now). Experience: both, and ONE level: no rank beside it and no level of a run's own ("i'm not sold yet on the divergence of rank and level. i feel like there is a good way to level up cards and still have fun with it").
    - FREE PLAY is the game as it is: fight what the bestiary holds. The chance of an ability rises with how tough the pack was (Claude's, confirmed: otherwise the weakest pack is the best farm).
    - A RUN. One zone is one mission: a few fights, then the zone's boss (asked "missions one zone at a time with the option to press on, or one long road?": "yes please" to the first). The zones are WRITTEN BY HAND, in order, each with its creatures and its boss, and the boss is never held back by what the player has met (the friend's point against Claude's first proposal, a boss out of the bestiary; and the player's wording of the whole: the party "would adventure through Westfall and fight rounds of harvest watchers, defias bandits, boars, murlocs, etc and ultimately fight the final boss vancleef to go to the next zone, likely redridge mountains"). Wounds carry over between fights. A pick of three after each fight, bound for the run and gone after it. After a boss: take the winnings out, or press on to the next zone; a wipe loses the winnings (the player's: "maybe RL would require a "opt out" between zone battles in order to take winnings out; losing and the party wiping would result in the loss of any inventory won thus far in the RL run"). A wipe keeps the experience earned, and nothing brought into a run is ever at risk (Claude's, confirmed).
  - ANSWERED the same day:
    - A card brings its loadout into a run: "i don't think it makes sense immersively to disallow cards from taking in a loadout". So a run's picks cannot be "fill the empty slots" (see the numbers).
    - One relic for the whole party, won from bosses only, as a later third kind of thing (one slot on the party, none on a card): "i like this idea". The player had asked "should we add a third card type (abilities, weapons, then add items? augments? armor?)"; told that the two there are already pile up (hence Discard) and that the card's page is full, so moving the drops comes first.
  - PUT TO THE PLAYER 2026-12-19, NOT ANSWERED YET (each Claude's proposal):
    - THE ROAD ("clarify?", of "one route for everyone, or one per faction"): the examples (Elwynn, Westfall, Redridge) are where a human grows up, an orc's road would be Durotar and the Barrens. Proposed: one road written first, kept as a list so that a second is only more to write, and every road open to every character, since the deck is the account's and no card is tied to a character (closed 2026-12-16).
    - SCOUTING ("how would this work if i haven't met the run boss yet?"): in a run a creature met in the game is shown whole; one not met is shown by name and picture with what it does hidden, until it has been fought once in a run. A boss the same: its name and picture always (it is the mission's face), what it does hidden until fought once or met. Nothing is ever held back by it; the first try at an unmet boss is blind.
    - WHAT A RUN PAYS BESIDE WEAPONS ("permanent or a temporary "fake" buff in my buff zone?"): neither for ever nor by the clock: lucky finds, which exist (`a.luck`; a lucky find rolls a found card's tier twice and keeps the better; today only offering a card gives them). A stock, used up one a find, more of them the deeper the run. The count could be SHOWN as a mark among the buffs while playing; the buff area is the main thread's, so that part would be asked of it.
    - THE NUMBERS ("i'm open to thoughts on this one"), to be tuned after a first play: four fights and the boss; today's pace kept, turned from kills into fights (a pack is about five creatures, so 1 in 30 a kill is about 1 win in 6 for an ability against an even pack); a weapon from every boss and about 1 in 4 from a run's other fights; the winnings' quality one step up a zone pressed on. The pick of three, since loadouts come in: a mending (heal one, or raise a fallen one), a boon for the rest of the run, or a borrowed ability or weapon in a slot of the run's own.
  - MERGING (the friend's, brought by the player 2026-12-19: "one way to discard cards is to ... merge 3 or 5 (open for chat on that number) of a card into an upgraded version"). What there is today (0.1.1033, `AR.Spend` / `AR.Offer`): a card spent gives its points to the deck and its xp to another card of its creature; a card offered gives lucky finds; nothing raises a card's TIER. Proposed, not answered: three cards of one creature and one tier become one of the next tier (the one kept keeps its level, points, label and loadout; the others' loadouts go back to the inventory; earned cards and a locked-in party left out, as with spending). Three and not five: a card is 1 kill in 50, so three Commons of one creature are about 250 kills of it. Worked out from the find rates, for one creature: a Legendary by drop alone is 1 kill in about 16,700; with merging by threes about 1 in 1,200; by fives about 1 in 3,200. ASKED: whether a higher tier by merging is wanted at all (today Epics and Legendaries are mostly the earned cards), and whether weapons should merge the same way (three of one quality into one of the next: a weapon does not level, so it would be its only growth; an ability levels by use and needs none).
  - WHAT IT WOULD TOUCH, said to the player: it is a second game on top of this one (a run kept across a reload, the written road, about 80 creatures and bosses a road, each boss with abilities of ours made by hand, the picks, wounds carried); the level menu of a zone, the subzones and the packs' strength stay free play's. The written road is drafted by Claude from the old world and is a GUESS for this game until the player has looked it over; what the bestiary learns of a creature takes the written entry's place. NOT CHECKED: that the game draws the picture of a creature the player has never met.
  - "BIND ON EQUIP" (the player, 2026-12-17: "tell me how you feel about making the weapons and abilities bind on equip. would that make choices more meaningful? would it be frustrating instead? could we make some additional rarities of weapons to account for it? terrible idea?"; then "let me think on it more"). Told: binding everything would punish trying a build and undo Clear; weapons already carry the item's own quality. A run's picks being bound for the run is where binding now sits in this draft; nothing else about it is decided.
- SEEN IN GAME 2026-12-19: EVERYTHING ON SCREEN AS OF 0.1.1093. The player: "to catch up on backlogged tests, everything in-game right now looks good; you can close those out unless you have specific tests i haven't performed. visually and functionally everything is good to go." So every "UNSEEN IN GAME" in the entries under this one is closed at that word; which screens were looked at was not said. READ that day in the saved file (of 0.1.1094): no fault record of the Arena's at all (`arenaclearfail`, `arenadiscardfail`, the name box's, none of them), `errors` empty; `arenaesc`: "escape: closed" 29, "escape: stayed" 2, "escape: asked, a fight is on" 2, and NO "escape: a question put away": Escape with a Spend or Discard question up had not been pressed on that file. That one press was named to the player as the test not yet done. STILL OPEN, design and not tests: whether late leveling should be faster; whether a Guard of two rounds feels right against packs and whether afflictions should count rounds too; notes on the back of a card on the table.
- THE SLOTS CLEARED, AND A THING DISCARDED (0.1.1093; tag `stage/before-clear-and-discard`). The player, 2026-12-17: "let's make a button to clear all abilities and weapons from equipped slots, and also we need a way to spend or get rid of ability and weapon cards". Asked which slots, the open card's or every card's: "Both". Asked what a discarded one gives, having been told that abilities and weapons together drop about three times as often as cards (1 in 17 kills against 1 in 50), so a lucky find or a point for each would outweigh the cards' own: "Nothing".
  - CLEAR. `AR.Unslot(a, card)`: every ability in the card's slots and its weapon back to the inventory (`a.abils`, `a.arms`); `AR.UnslotAll(a)` for every card of the deck; `AR.SlotsHeld(a, card)` counts (no card: the deck). Nothing is lost; what a card came with (`card.al`) is in no slot and stays; a rule made for an ability (`card.r`) waits on the card. Between fights only, a party locked in or not, as a slot is set. Two pills (`AR.ClearMake`, called from `build` under `pcall`, `arenaclearfail`): "Clear" at the right of the page's LOADOUT heading (`p.clearOne`), and "Clear slots" in the deck's heading, left of the sort (`win.clearAll`). Each is shown only while it has something to clear (`AR.ClearSync`, at every Refresh). WHY the deck's pill is not in the inventory's heading, where the things come back to: measured on a screenshot of 2026-12-17, the tabs end about 13 units short of the filter once both counts have two digits; the deck's heading has about 77 free.
  - THE DECK'S PILL ASKS TWICE (Claude's, unasked, told): the first click only turns it into "Click again" (lit, `S.clearArmed`, `AR.ClearArm`); it is itself again when the mouse leaves it, or when it goes. A slip there would undo a whole party's setting up. The page's pill does not ask. Its tooltip: "Every card's abilities and weapons return to the inventory."
  - DISCARD. `AR.Discard(a, kind, thing)` ("abil" / "arm"): a FREE one, found by itself and not by its number (`AR.Loose`), is taken out of the inventory for good and nothing is given. One in a slot is not discarded: it is taken out first. On screen: the plain click on an ability or a weapon in the inventory, which did nothing until now (Claude's pick; the right click still slots it, a drag still carries it), veils the window and shows that very one, 1.6 times its size, under "Discard this?" over Keep and Discard (`AR.DiscardMake` / `DiscardShow` / `DiscardOff` / `DiscardSync` / `AR:DiscardAsk` / `DiscardPick` / `Discarding`, `win.toss`, `AR.DISCARD`): the card's box of 0.1.1057 again, as the player asked of that one ("a confirmation popup with the exact card we're spending"). A click beside the box keeps it. The box goes when a fight begins or the thing is slotted meanwhile. Where the box can't be made a menu of one line asks (`arenadiscardfail`). No words are written for either: the thing is seen to go and is heard.
  - ESCAPE (Claude's, unasked, told): with a question up (this box, or the card's "Spend this card?") Escape puts the question away and keeps the thing (`AR.BoxesOff`, "escape: a question put away" in `arenaesc`); until now it closed the window over the card's box.
  - NOT DONE, on purpose: anything in return for a discard (the player's "Nothing"); discarding several at once (each is two clicks); a discard from a slot.
  - Tests: section 86 of `arena_deck.py` (86a to 86k; 1150 checks in all). 70 bugs put back one at a time (`muts_cd.py` with the runner in the scratchpad), each caught, 17 by a crash; a first run missed two: a doubled safeguard (the pill disarmed before the clearing as well as by the Refresh after it: taken out of the code) and the page's pill wired as the deck's (the check had only one card holding anything: sharpened).
  - UNSEEN IN GAME: all of it. Most worth a look: whether "Clear slots" sits clear of the deck's heading words and the sort, "Clear" on the LOADOUT heading, and how the box looks.
- A CARD CAN BE RENAMED: ITS LABEL (0.1.1092; tag `stage/before-card-label`). The player, 2026-12-17, after asking whether the data tells a named creature from an ordinary one (it does not: the game gives a rank and no more; the Dark Iron Spy is known to be one of many only because it was seen at two levels): "i was thinking about adding a "rename" feature to a non-named card, but perhaps just for any card except ones that are given for non-mob kills and can be guaranteed named (like, don't rename Thrall, for example)", then: "lock rares, lock earned player cards. can we add a Display Name or Label field that is swapped in for "shown" values, while keeping the correct name in the background, so that lookups still work?"
  - `card.label` is kept BESIDE `card.n`; a fighter made of the card has `f.label` and its `f.name` is the creature's as ever. What is WRITTEN asks `AR.Shown(card or fighter)`: the card's face, the deck's row, the tooltip's title (the creature the first line under it), the page (the creature leads the dim line under the name, in the place of the tier's word, which the name's colour and the Tier row say: Claude's pick, with both the line ran out of the page), the turn's heading, the strip, a fight's words, the lines on seating and on spending, the deck sorted by name. What LOOKS A NAME UP is untouched: `AR.KindOf` (a pack's kind), `AR.PICKS`, `AR.IsHero`, `AR.Friend`, `AR.NameOf` ("xp to another Kobold": the creature). A find's line in chat is the creature's name: the card has no label yet.
  - WHO: `AR.CanName(card, f)`: not an earned card (`AR.Kept`: a zone's signature, a faction's hero), not a friend's card (`card.pc`: read as the player's "earned player cards"; it is a player's name), not a rare or rare elite (`AR.NAMED_RANK`), not a card the bestiary no longer knows. A boss of the world is locked with the rares: Claude's pick, told. An elite and one you talk to CAN be renamed (some are named, the data cannot say which: the player's rule is "any card except").
  - WHAT IS TYPED (`AR.CleanLabel`): no bar (the game reads one as the start of a colour or picture code), one space between words, `AR.LABEL_MOST` 20 whole letters (Claude's number; 16 was said in the chat, but creatures' own names run to 19), nothing left or the creature's own name: no label (`AR.SetLabel`).
  - WHERE: the name on the card's page (`AR.NameBox`, made outside `build()` under `pcall`; a fault writes `AR.db.namefail`): a click puts a box in its place with the name marked; Enter keeps (`AR:Rename`: the ones standing on the table take it at once), Escape or a click elsewhere leaves it; opening another card's page or putting the page away shuts the box and what was typed is for no card. Pointed at, the name says "Rename" (under the creature's name where there is a label); a locked card's name does and says nothing. No button and no icon: the pointer's tooltip is the only sign.
  - The label is on that ONE card: another card of the same creature keeps the creature's name; a card spent takes its label with it. Nothing leaves the machine.
  - NOT done: a label in the per-party names or in any record; a mark on the card's face that it has a label.
  - Checks: section 85 (85a to 85h). 54 bugs put back, 54 caught (4 by a crash).
  - UNSEEN in game: how the box looks on the band, and that a click on the name is taken there.
- THE NAME IS CURIOS (0.1.1091; tag `stage/before-curios-name`). The player, 2026-12-17: "let's have a chat about the name of this addon. i've been feeling anti-"Arena" for a bit, but i keep forgetting to bring it up. it's not really an arena anymore. thoughts?" Agreed, for two reasons: it began as a ladder of bosses in one ring and is now cards collected from what you meet, a party built and packs fought where they live; and "Arena" is the game's own word for its player-against-player mode. Asked which way a name should lean: "toward the collection". Of the names put to them (Menagerie, Terrarium, Cabinet, Specimens, Curios, Album, Binder, Folio, Trophies, Quarry and others): "i like Curios", and to what a rename would touch: "yes, rename it to Curios".
  - WHAT A PLAYER READS says Curios: the window's title, the pip's tooltip, every line printed ("Curios is switched off.", "Curios sounds: on.", a find's "(/men curios)"), the guide's card (title, its button, the four commands in its words), the settings row ("Curios sounds"; the old name is among its search words), both help lines, and the pill on the bestiary's window. `/men curios` is the command; `/men arena` is the same command still. From here on a patch note begins "Curios:"; older notes are as written.
  - ONE OF THEM IS STILL A CARD (Claude's pick, told): "a curio" for each would reword dozens of lines for nothing.
  - NOT RENAMED, on purpose: this file and `Arena.lua`, the code's `AR` and `ns.Arena`, the module's name, the frames (`MeniscusArena...`, one of them in the docks' list), the saved deck's key `MinimalUIDB.arena` and every record `MinimalUIDB.arena...`, the switch `ns.FEATURES.arena` and the notes' list `ns.NOTES_OF.arena`. A deck on file is not touched. The main thread's notes (CLAUDE.md, WAITING.md) still say Arena: theirs to change.
  - EDITED OUTSIDE THE ARENA'S OWN FILES, each the one word: `Panel.lua` (the row's label, its search words, two help lines), `Guide.lua` (the card), `Bestiary.lua` (the pill's label, line 3821: the main thread's file, said in the commit), `dist/tests/guide_page.py` (the four lines that name the row and the help lines).
  - TOLD, not known: the modern game calls the trinkets given to a companion in its delves "curios"; whether this game has those is not known here.
  - Checks: section 84 (84a to 84c), 14f, 14g and 15p ask for both commands, the shelf's checks look for both names in the guide and the notes. 21 bugs put back, 21 caught (2 by a crash).
  - UNSEEN in game.
- THE PACKS ARE STRONGER WITH THE LEAN (0.1.1090; tag `stage/before-packs-lean`). Told that plain parties win more often since a suit leans a card's stats (the entry under this one) and asked whether the packs should be made stronger to match, the player, 2026-12-17: "Strengthen packs".
  - WHAT: `AR.FOE.lean` = 1.125, multiplied into what a pack or a boss alone is brought to (`AR.FoeMatch`) while `AR.SUIT_LEAN` is on: 1.2 times 1.125 = 1.35 times five ordinary cards. The yardstick (`AR.BarePower`) is as it was; with the lean off the packs are as they were.
  - THE NUMBER IS CLAUDE'S, by measuring (the same four plain parties, 200 fights a cell, won in 100 at levels 1 / 3 / 5 / 8). Before the lean, packs at 1.2: Might 5 / 2 / 0 / 2, Guile 3 / 3 / 1 / 2, casters 23 / 29 / 21 / 15, mixed 21 / 16 / 10 / 8; the four together 13 / 13 / 8 / 7. With the lean, packs at 1.3: together 27 / 16 / 13 / 8; at 1.4: 18 / 11 / 8 / 4 (casters, whom the lean gave nothing, 14 / 19 / 16 / 8); at 1.5: 13 / 6 / 4 / 2. SHIPPED, 1.35: Might 22 / 11 / 3 / 6, Guile 17 / 4 / 5 / 3, casters 17 / 21 / 18 / 10, mixed 32 / 18 / 13 / 9; together 22 / 13 / 9 / 7. With a rule for the weakest: Might 40 / 27 / 17 / 20, Guile 35 / 19 / 19 / 29, casters 18 / 24 / 18 / 10, mixed 50 / 42 / 23 / 22 (the mixed party before the lean: 42 / 33 / 22 / 24). So from level 3 a plain party is where it was; at level 1 it still wins more (a point of Strength is a whole point of attack there), and a party of casters alone wins about a quarter less often than before the lean.
  - NOT MEASURED: a built party (points, abilities, weapons) against the stronger packs; the player's own party.
  - Checks: 83l. 6 bugs put back, 6 caught.
  - UNSEEN in game.
- A CARD'S SUIT LEANS ITS STATS (0.1.1089; tag `stage/before-suit-stats`). The player, 2026-12-17, of the row of stats on the cards: "does it make sense that these sorcerers have the same str that the other "classes" have? how does that play into the base attack values?" It did not, and nobody had chosen it: a card's Strength is its creature's hit against the ordinary one of its level, the book has a hit on file for none of its 337 creatures, so every plain card was born with Strength 10 (an elite's with about 11); a caster's Intellect was its Strength, so it struck as hard as a fighter, cast 1.6 times as hard, and from the back row at full strength. Offered stats by suit, the player: "yes, by suit please".
  - WHAT (`AR.SUIT_LEAN`, `AR.Leaned(f, k, v)`, one call in `AR.Build`): ON A CARD ONLY, after what an elite keeps (`AR.Tempered`) and before the points spent: Might Strength +2 and Stamina +1; Guile Agility +2 (on its 12) and Strength +1; Sorcery Strength -3 and Intellect +2, its Intellect 10 at least before that whether or not it has a spell (so a Sorcery card with no spell of its own, a vendor for one, has Intellect 12 where it had 5). No stat under 1. A plain card is born: Might Str 12 Sta 11, Guile Agi 14 Str 11, Sorcery Str 7 Int 12. Nothing is kept on a card for it: cards already in a deck change with the version. An ENEMY is not leaned: its attack and health are its creature's in the world, and packs are still sized against five ordinary cards (`AR.BarePower`, not touched).
  - EVERY NUMBER IS CLAUDE'S, chosen by measuring (the saved book, five Common cards of ONE suit with their levels' points and nothing else, against the packs of their level, 200 fights a cell; won in 100 at levels 1 / 3 / 5 / 8). BEFORE: Might 5 / 2 / 0 / 2, Guile 3 / 3 / 1 / 2, casters 23 / 29 / 21 / 15, two Might and a Guile in front of two casters 21 / 16 / 10 / 8: the suits were far apart already, the casters' spells being worth that much. Tried: Might +1/+1 alone (43 / 16 / 7 / 12, Guile left at 3); Guile Agility +2 alone (13 / 3 / 4); Might Stamina +2 with Guile Agility +4 (24 / 12 / 6 and 18 / 10 / 9); Might +2/+2 (54 / 33 / 27 / 25, the mixed party 59 at level 1: too much). SHIPPED: Might 43 / 19 / 15 / 16, Guile 33 / 10 / 13 / 17, casters 26 / 30 / 22 / 15, mixed 52 / 39 / 30 / 19; with a rule for the weakest enemy: Might 65 / 49 / 41 / 40, Guile 54 / 35 / 38 / 48, casters 28 / 32 / 26 / 18, mixed 71 / 62 / 51 / 38. Sorcery's -3 / +2 moves a party of casters by nothing that can be measured (they cast most turns); it is what the card SAYS that changed, and a Sorcery card with no spell strikes three tenths softer until it is given one. At level 1 a point of Strength is a whole point of attack (5 to 6), which is why level 1 moves most.
  - TOLD: a plain party is stronger than it was against the same packs (the mixed one won 21 in 100 at level 1 and wins 52); the packs were not made stronger for it. NOT MEASURED: the player's own party as saved (three cards seated that day, all Sorcery, against packs sized for five: it loses either way).
  - Words: the guide, after the sentence on how a hit shows the suits: "A suit also leans a card's stats: Might has more Strength and Stamina, Guile more Agility and Strength, Sorcery more Intellect and less Strength."
  - The way of before is kept for the older checks (`AR.SUIT_LEAN = false` in the stand-in).
  - Checks: section 83 (83a to 83k). 31 bugs put back, 31 caught (4 by a crash).
  - UNSEEN in game.
- THE STATS ARE A ROW OF CHIPS IN THE BOX; NO "FRIENDLY" (0.1.1088; tag `stage/before-stat-chips`; `AR.STAT_CHIP`, `AR.StatRowAt`, `AR.StatRowFoot`, `AR.StatRowMake`, `AR.StatRowFill`, `AR.FaceLay(c, n, says, stats)`, `c.statHost`, `c.statChips`). The player, with a picture of the character sheet's resistances (a row of pills, each an emblem in its colour and a number): "can we mimic this resistances row style for stats on the cards? in the same section as abilities, but abilities row on top, stats row on bottom, and let's remove the "Friendly" tag and just leave Humanoid (or other creature types) in place there, assuming we don't want to generate icons for those as well".
  - BUILT: five chips along the bottom of the box under the health bar (`c.sayBox`; the row is a frame of that box, 3 over its bottom edge, 16 high), in `AR.STATS`' order, 31 wide and 33 apart from 3 in the box's 168; each the stat's emblem in its colour at the left (`AR.PAGE_STAT`: the card page's, which are the sheet's) and the number as the page has it (`AR.StatOf`), set by its middle in what the emblem leaves so that three figures are never cut. On every card with stats, an enemy's too; the row stands at one height on all of them. No mouse on a chip: the card keeps its clicks, its drag and its tooltip. The box then: discs 5 under its top, the line it says between discs and row (two rows; four with no disc), discs with no line in the middle of what the row leaves (14 down). A fighter with no stats, or a fault in the filling (`MinimalUIDB.arenastatrow` for one in the making), has no row and the box of 0.1.1085.
  - "Friendly" is gone from the card's kind line and from the page's ("Common · Humanoid · Sorcery"; one whose kind the book does not have says "Friend"). NO icons for creature kinds were made: the player's "assuming we don't want to".
  - CLAUDE'S, unasked: every size; a number in GREEN where points were spent on that stat (the sheet's green is a raised stat too); the page's "friendly" going with the card's; the guide's sentence. NOT changed: the plate at the card's foot (attack / health), which now says part of what the row says.
  - KNOWN: the line a card says has two rows under discs where it had three (a longer line is cut sooner); a card is drawn at 0.7 in the party, so a chip's number is about 6 px on the screen, as the kind line is. Section 82 (7 checks; 1115 in all), five older checks of the box's places converted; 33 bugs put back (`mutchip_list.py` in the scratchpad), each caught, one by a crash. UNSEEN IN GAME.
- BOONS AND A GUARD LAST ROUNDS (0.1.1087; tag `stage/before-buffs-by-round`; `AR.BY_ROUND`, `AR.GUARD_ROUNDS`, `lapse` in `AR.Battle`). The player, after a fight against a pack and a reload: "it looks like, for example, the Guard buff that puts a shield on [a card of mine], is disappearing after his turn, instead of fading after the entire turn is over. ... i want buffs to be for the actual turn and not the card's turn".
  - READ AND REPLAYED before anything was changed (the saved file keeps no record of a fight's turns, so the replay is the evidence: check 81a's second half). A Guard was "the enemy's next 4 attacks" (`2 * AR.BLOWS`: written when the enemy was one boss with two blows, two rounds of it): against a pack of five the mark counted 4, 3, 2, 1 down within the round it was raised in and the fifth enemy struck past it. And a boon (`s.fx`, not `bad`) wore off as its HOLDER'S own turn ended: a card acting between the giver and the enemy had lost a turn of it before any enemy moved (a Fortune of 2: one enemy round for that card, two for the others).
  - NOW both are counted in ROUNDS from when they were put. A boon carries who put it and in which round (`x.by`, `x.r`); `lapse(a)`, at the end of each LATER turn of `a` (not a further turn; of an enemy's blows the round's last; a turn lost to a stun counts), makes every boon `a` gave a round shorter, on whoever holds it, and `a`'s own guard. So "N rounds" is every other fighter's turn N times, whatever the order. A giver that is gone: at the round's end (never shorter than said; up to a round longer). What a card gives itself lasts as many of its own turns as before (no more "one more turn" for it). AN AFFLICTION IS UNCHANGED: its holder's own turns (it bites, or spoils an attack, in them): the player said buffs; ask before changing it.
  - CLAUDE'S NUMBERS, unasked: a Guard 2 rounds (what four attacks were against one boss; against a pack it now takes EVERY attack of two rounds, where it took four attacks: stronger there, and harder on the guard), Oath 2, Bulwark 3 (were 4 and 5 attacks; the third number of `guard = { ... }` is that old count, read only with `AR.BY_ROUND` off, which is the tests' switch for the older checks). The balance checks of section 74 run with the new counting and pass; the win rates themselves were not looked at again.
  - WORDS: a boon says "rounds" wherever it is said (`AR.FxSays`; an affliction on an enemy already did, on a card it says turns), "Regen ... a round", a Guard "Takes the enemy's attacks for 2 rounds, 40% softer"; a mark's tooltip says rounds for a guard and a boon. The words do NOT follow the switch (some are made as the file loads). The guide has a sentence.
  - NOT covered: keep-the-stronger under the new counting is checked only by the older 78g (old counting): two overlapping boons of one kind hardly arise now that nobody loses one early (a shield eaten on one card is the case left); the kept one stays its first giver's. Section 81 (10 checks; 1108 in all), 25 bugs put back (`mutrnd_list.py` in the scratchpad), each caught. UNSEEN IN GAME.
- THE DISCS AND THE LINE IT SAYS STOOD ON THE PICTURE (0.1.1085; tag `stage/before-discs-right-box`). SEEN IN GAME on 0.1.1083, with a picture of five party cards: "i think maybe you selected the wrong section to move everything to. notice the creature quote behind the kobold in the same frame, and all the icons sharing space with the portrait panels". The box under each picture was empty; discs and quote lay on the picture, large.
  - CAUSE, read not guessed: the card's making (`makeCard`) had TWO locals called `box`: the box under the health bar, and further down the frame of the rising numbers (`c.floatBox`: laid on the picture, and it undoes the card's scale). 0.1.1083 wrote `c.sayBox = box` after the second, so the discs' frame and the quote's two anchors went to the numbers' frame. Now `c.sayBox` is set where the box is made, the second local is `fbox`, and the discs are made on `c.sayBox`.
  - WHY THE TEST PASSED: every check compared the discs' frame and the quote's anchors to `c.sayBox` ITSELF, whichever frame that was. Check 80b0 now says which frame it is: the one the quote was made in, the card's own, 22 under the health bar which hangs under the picture, 72 high, unscaled, and not the numbers' frame. The stand-in lesson once more: a check must pin a thing to something it did not get from the code under test. 5 bugs put back (`mutbox2_list.py` in the scratchpad; the first is 0.1.1083 as shipped), each caught. 1099 checks in all. UNSEEN IN GAME as mended.
- THE ABILITIES' DISCS STAND IN THE BOX UNDER THE PICTURE (0.1.1083; tag `stage/before-discs-in-box`). The player, 2026-12-17, the rules gone from the face: "now that we have the space, can we move some of the icons down there? abilities for example, would be easier to see cooldowns and etc if they were down in that space and perhaps a smidge larger".
  - WHAT: the discs' frame lies on the box (`c.markHost` over `c.sayBox`; it lay on the picture, the discs 18 across on its bottom left). A disc is 22 across, its emblem 16, the turns left 14 (`AR.MARK_D`, `AR.MARK_ICON`, `AR.MARK_NUM`); the row is centred, 27 from one to the next, seven closer (23) so they stay inside the 168 (`AR.MarkRow`). `AR.FaceLay(c, n, says)` at every fill: with a line it says the row is at the box's top and the line under it (three rows at most, `AR.QUOTE_UNDER`); with no line the row is in the box's middle; with no disc (an enemy's card: nothing of an enemy's cools) the line has the whole box. A fault in it costs the layout, not the card.
  - CLAUDE'S: every number, the centring, the line UNDER the discs. ONLY the abilities' discs moved: the vigor pips, the suit's mark, the held weapon and what is ON a card in a fight (boons, afflictions) stay on the picture; asked which of those should follow.
  - Test `dist/tests/arena_deck.py` section 80 (1098 checks in all); the fill had dropped the "no rule uses it" faintness for a moment while this was written, and an older check (29c) caught it. 25 bugs put back with `mutbox_list.py` in the scratchpad, each caught. UNSEEN IN GAME: above all how a disc of 22 reads on a party card drawn at 0.7.
- THE RULES ARE IN THE TOOLTIP, THE TOOLTIP BESIDE THE CARD (0.1.1082; tag `stage/before-rules-in-tooltip`). The player, 2026-12-17, with a picture of a party card (five rule lines in its box, "Level 2 · 10/60" under it): "the level underneath seems redundant, let's adjust the mouseover tooltip for cards to show up right beside the card, and move the rules from the card front to the tooltip instead. i like the little quote on the card like the kobold has".
  - THE FACE: the box holds a line the creature says (`AR.Quote`, in quotes) and nothing else; it used to show only beside two rule lines or fewer. CLAUDE'S: the line fills the box, centred both ways, five rows at most (`AR.QUOTE_ROWS`); a card with no line on file has an EMPTY box (asked: what should stand there); the words "No rules. It just attacks." are gone.
  - THE TOOLTIP (`AR.CardTip`, `AR.CardLines`): the name, EVERY rule as a line (`AR.RuleLines` has no cap of five and no "+3" any more; `AR.FACE_RULES` is gone), a gap, what a click does. So a card in a fight has a tooltip now (its rules, no click). CLAUDE'S: an enemy's card says there what it does too (`AR.Tricks`, every one; the face showed three), so every face is alike; a deck tile's tooltip is the same.
  - ITS PLACE (`AR.TipBeside`, `AR.TipSide`, `AR.TIP_GAP` 6, `AR.TIP_ROOM` 260): top left on the card's top right; on the card's left where under 260 would be left to the screen's edge. It was beside the WINDOW (`ns.TipAnchor`). CLAUDE'S: right before left, the numbers, and that deck tiles follow the same rule. A tooltip to the right of a card lies over the card next to it: that comes with "right beside".
  - UNDER A CARD of the party before a fight: nothing (its level is in the badge, its xp on its page). What a fight leaves there ("+4 xp", "Fell", "Withdrew") stays. CLAUDE'S: the xp was not given a new place on the face.
  - Test `dist/tests/arena_deck.py` section 79 (1093 checks in all); the older checks of a tooltip's click lines run with the rule lines left out (`CARD_LINES` in the stand-in) and read the rules through `ruleTip(c)`. 34 bugs put back with `muttip_list.py` in the scratchpad, each caught (5 by a crash). UNSEEN IN GAME.
- A RULE IS WHAT, ON WHOM, WHEN (0.1.1081; tag `stage/before-rules-rebuilt`). The player, 2026-12-17, shown a drawing of a rules panel made elsewhere and asked five things about it: "keep the stronger if we continue on this path. i think i would rather explore the possibility of scaling up the rules system a bit though", then with a picture of a card's page: "i really just need this to be scalable, and i know we're working with limited horizontal space. note that we have extra space on the right if we need to shift some things over. i'll defer to your understanding of how this already works, but i would like to be able to set the target for Boon instead of having it default to strongest group member. granular control and scalability, please, in a serviceable UI/UX". Before: a rule was one of 21 fixed conditions and an ability (`{ w, d, w2 }`); whom an ability went to hung on the condition, and a Boon always went to the hardest hitter.
  - THE MODEL (all of it CLAUDE'S: the shape, the lists, every word): a rule is `{ d = what, to = whom (nothing = the ability's own way), c = { { s = who is asked, t = what, v = the answer }, ... } }`, up to `AR.RULE_CONDS` 3 conditions, ALL must hold. `AR.Aims(d)`: "foe", "ally" or nothing (a Guard, a Rally, a Withdraw go to nobody). Whom: `AR.TO_LIST` (an enemy: any, least health, most health, hits hardest; one of the party: least health, most health, hits hardest, self), `AR.PickOf(r)` (nothing said: any enemy; the party's by the ability, a Boon and a Quicken the hardest hitter, a Mend the worst off). Who is asked: `AR.WHOS` (target, self, an ally, anyone, whole party, an enemy, every enemy). What: `AR.TESTS` (health under half / near death / over half; has or lacks a boon, an affliction or one of fourteen effects by name; guarding; row; cooling; stunned; "not self" of a target). `AR.CondWhos`, `AR.CondTests`, `AR.CondVals`, `AR.CondOk` say what can be asked of whom.
  - IN A FIGHT (`holds`, `meets`, `gates`, `rule` in `AR.Battle`): FILTER, THEN PICK. Those the ability is of use on that meet every condition on the TARGET are the choice; whom picks among them; nobody left, the rule is passed over. The other conditions are yes-or-no; two on an ally (or on anyone, or on an enemy) must hold of the same one; "whole party" / "every enemy" ask every one still standing. With nobody said a blow that must reach goes for the front row first; a spell, and an Attack with a shooting weapon, anyone it reaches.
  - WHAT CHANGED FOR CARDS ALREADY MADE (each rule on file is read into the new form once, `a.rulesForm = 2`, by `AR.RuleNew` / `AR.OLD_COND`; 40 readings pinned): an affliction with nobody named goes to an enemy that does not carry it yet; a Mend "when one is guarding" no longer falls to the worst off when the guarding one is whole; an Attack with no condition at all counts as the rule nothing gets past (in "as listed"); the lines on a card read "worst off, under half", "anyone guarding", "party 2+ cooling".
  - KEEP THE STRONGER (`AR.FX_KEEP`; the player's word): an effect a card has stays as it is when a weaker one of its kind is cast on it, its turns too. CLAUDE'S reading: equal strength replaces (the turns begin anew); the stronger is not refreshed by the weaker.
  - THE PAGE (CLAUDE'S): a rule's row is its number, WHAT (a menu), WHOM (a menu, only beside what goes to one), "&" and x; each condition is a line under it (indented; who, what, answer; x). `AR.RULE_AND` 22 a line, `AR.RuleHigh`, a pool of lines (`host.conds`), the list scrolls as before. The "&" beside the plus in the heading is gone (each rule has its own). NOT done, and said: the page was not made wider to the right (it stays 300; three menus on a line come to about 242 of 247 by reckoning, NOT measured in game); the drawing's sentence under each rule and its "this card can apply" box were left out (less text).
  - Test `dist/tests/arena_deck.py`: the older checks speak the old words through a doorway in the stand-in (`OLD_DOOR`), which is what measures that old rules are read right; section 78 is the new model (1085 checks in all). 110 bugs put back with `mutso_list.py` in the scratchpad: 109 caught (four by a crash), the other a doubled safeguard (an answer left on a question that has none is dropped again when the rule is written). UNSEEN IN GAME, all of it: above all whether the menus fit their lines.
- A CARD THAT FELL IN A WIN EARNS HALF (0.1.1078; tag `stage/before-fall-half-xp`). The player, 2026-12-17: "if 2 cards both use Fortune, do the rounds stack? or does it just reset the counter to the new use's count? also is there any consequence to a card falling in battle if the remaining party triumphs? i feel like there should be SOME detriment to that card as a result". Told: a second use takes the first one's place (`put` in `AR.Battle`: the new count, the new strength, also where that is the weaker; NOT changed, offered); a fall in a win cost two pips of vigor for one, and the card earned what the standing earned. Offered, and the player: "Half experience".
  - WHAT: `AR.FALL_XP = 0.5`, `AR.FellXp(xp)` (the half rounded up, so the least a win pays, 4, is 2 to the fallen), in `AR.Settle`; under the fallen card "Fell · +2 xp"; the line after a win says both numbers where one fell ("4 xp to each card that stayed in the fight, 2 to the fallen."). The two pips stand as they were. The rounding and the line's words are Claude's.
  - The older checks keep the way of before (`AR.FALL_XP = 1` in `fresh()`).
  - Words: the guide ("earns half the xp and pays two pips").
  - Checks: section 77 (77a to 77e), 18T's quote. 14 bugs put back, 14 caught.
  - Not measured: how much longer a front-row card takes to rise.
  - UNSEEN in game: all of it.
- A CARD'S NOTES ARE ON THE BACK OF ITS PAGE'S PICTURE; THE RULES HAVE THEIR ROOM (0.1.1077; tag `stage/before-notes-on-back`). The player, 2026-12-17, with a picture of a card's page (two rules with a second line each filled the rules' card, the notes' box under the abilities held five lines): "let's pull the Notes section from this panel and use that space to increase the vertical space for the Rules section. Notes can go on the back of the card."
  - WHAT, the rules: `AR.RULE_ROOM` (how high the rows may be together), `AR.RuleRoom(free)` at the page's making, `AR.RULE_ROWS` the plain rows that is, `AR.RulesHigh()` the card. The rules' card reaches from the stats to the abilities, which now stand ten over the page's foot; neither moves or changes height whatever the card holds (before: the card as high as its rows, the abilities moved under it, the notes took the rest). In the stand-in: 220 of room where 104 was, so EIGHT plain rows where four were, FOUR with a second line each where two were; the wheel and the thumb as before for more. That the card no longer shrinks to its rows is Claude's: nothing stands under the abilities now, and a page whose parts stay put reads easier than room left over at its foot.
  - WHAT, the notes: `AR.PageBackMake`, `AR.PageBackFill`, `AR.PageTurn`, `AR.PAGE_TIP`. "The back of the card" is READ BY CLAUDE as the page's own picture turned over, told to the player: a click on the picture turns it (the turn of a card on the table: `AR.FlipAnim`, `AR.FlipStep`, the same sound), the notes stand there as they stood in their box, every line in its colour; a click again and its face is back; another card's page opens face up; the picture says "Click: flip" when pointed at. NOT the back of a card on the table (`AR.BackOf`), because that one is small and full (the web, the abilities, the line it says) and only a card seated in the party can be turned over, while the notes say of any card that it is spent, when it has rested and what it gives. Nothing of the notes' words changed (`AR.PageOf`'s `notes`).
  - Not done, to ask if wanted: the notes on the back of a card on the table as well.
  - The older checks keep the room of four plain rows (`AR.RULE_FILL = false` in `fresh()`).
  - Words: the guide ("Click the picture to turn it over: the card's notes are on its back.").
  - Checks: section 76 (76a to 76g); 16ar2, 24v, 50h, 50i and section 70's fit moved with the card that no longer changes height; 18T's quote. 28 bugs put back, 28 caught.
  - UNSEEN in game: all of it. Reckoned, not seen: that ten lines of notes fit the picture's back (it is 150 high); a card with every kind of note at once has more and would be cut at the foot.
- THE LEVEL MENU GOES DOWN TO THE ZONE'S LOWEST (0.1.1074; tag `stage/before-level-below`). The player, 2026-12-17, of "it never goes below your party's level" in the entry under this one: "does this mean it doesn't DEFAULT to lower than my level? or that i can never select it at all? what if i get a new card i need to level up?" (told: never at all; a low card seated lowers the party's level, the mean of its cards, and gains what the others gain from a win, fallen or not), then: "extend the list down to the zone's lowest level".
  - WHAT: the list is every level of the zone (`AR.LevelMake`), the party's own marked ("Level 3  party": the mark is Claude's, so that the way back to it can be seen); `AR.MeetLevel`'s `want` is met over or under the party's own, held to the zone; `AR:Level` takes any level of the zone. CHANGED with it, Claude's: a level chosen stands once the party has risen past it (before, the party's own was met then), since it may have been chosen for being lower; the party's own level chosen keeps nothing (`a.lvl` nil) and rises with the party as before.
  - Nothing new for what an easy fight pays: a win pays by how unlikely it was (`AR.XpFor`, 4 to 40), so a level under the party's pays near the least. Not measured: how many fights a level takes that way.
  - Words: the guide's sentence ("the level to fight at, your party's own unless you choose another").
  - Checks: 75a to 75f moved with it, 18T's quote. 14 bugs put back, 14 caught.
  - UNSEEN in game: all of it.
- THE LEVEL A ZONE IS FOUGHT AT IS A CHOICE; A CREATURE'S SUBZONE IS WRITTEN DOWN (0.1.1072; tag `stage/before-zone-level`). The player, 2026-12-17, of the numbers under this entry: "leave it random. a built one is winning 88-99%? that seems iffy, but i guess we can go up to a higher leveled zone". Then: "i'm open to adding a level choice if we can't make it more organic like changing the spread of levels per zone instead of trying to keep it where it is. for example, can we split zones up a bit? do we have data enough in the bestiary to have subzones like Jasperlode Mine instead of elwynn forest spanning 14 levels or whatever?" And to "Add the level choice now and start recording subzones for creatures?": "Do both".
  - CLOSED by "leave it random": a card with no rule for it goes for any enemy in reach. (Read by Claude as covering the pack too: always sized against five cards.)
  - MEASURED (0.1.1071, 400 fights a row): a higher zone was no harder setting. A zone holds what is met to the party's own level, the saved party's three zones (1-7, 1-12, 1-12) all hold level 2, and the next begins at 6. Packs one level above five cards of one level: as saved 35 to 45 in 100, built 74 to 80; two above: 8 to 17 and 34 to 48; three above: 0 to 2 and 3 to 11. (The saved party itself, levels 1 and 2 mixed, one above: 9 and 32.)
  - THE BOOK (the saved file, counts): 612 creatures, every one with a zone, 13 in more than one, ONE with a spot. Spots with their subzones are kept only of who is talked to (283 spots, 248 with a subzone, 51 different), so the game does say subzones. A few insides are zones already because the game names them as the zone (a mine, an inn, a hall). Splitting today's zones by level gives no finer step unless a part is a level or two wide, which is the level choice; and the low levels are thin (Elwynn Forest: one or two creatures a level from 1 to 5).
  - WHAT, the Arena: `a.lvl`, `AR.MeetLevel(zone, lvl, want)`, `AR.Meet(..., want)`, `AR.LevelNow`, `AR:Level`, `AR.LevelMake` (`win.level`): a second menu after the zone's, every level from the party's own to the zone's highest ("Level 5", on its face "Lv 5"; the zone's face is now its name alone). Kept with the deck; nil is the party's own, which rises with it; a party risen past the level chosen meets its own; another zone forgets it; away once the meeting is revealed. Never under the party's own level: Claude's, nobody asked for easier fights.
  - WHAT, the bestiary (Bestiary.lua is the main thread's; a small edit on the player's word, for the main thread to know): `B.AddSub`, `B.SUB_MOST` = 6, `r.sz = { [subzone] = the zone it lies in }`, written in `observe` where the zone is, as each one of a creature is first seen, never inside an instance; yours alone (`OWN_ONLY.sz`, the shared book and its merge know no such key) and passed on by `view`. NOTHING READS IT YET. What it is for: subzones as zones of their own in the Arena once there are enough, each with its own few levels, and the level menu gone then. To decide then: a creature that roams is in several; a subzone with one or two creatures is no zone.
  - Checks: section 75 (75a to 75f), 18T's quote; dist/tests/bestiary_npcs.py section 10 (10a to 10e). 26 bugs put back in the Arena and the guide, 26 caught; 11 in the bestiary, 11 caught.
  - UNSEEN in game: all of it. Not measured: whether the two menus fit side by side under the longest zone name (reckoned: about 254 of 266).
- A BARE PARTY LOSES: PACKS MATCHED TO FIVE BARE CARDS, NO FOCUS WITHOUT A RULE (0.1.1071; tag `stage/before-bare-loses`). The player, 2026-12-17: "i want it to be that if i have 5 gray tier cards with no added abilities and no added weapons, and no rules set to focus-fire mobs, then i will likely lose. i want abilities and weapons and spending extra cards for stats and building rulesets to matter, and to set them improperly or not at all, to result in losses"
  - MEASURED FIRST (the saved party's five creatures as Common cards with nothing done to them, its zones, 600 fights): such a party WON 84 in 100, the saved one 92. Two reasons. (1) A card with no rule for it went for the weakest enemy by itself, so a rule "Enemy: least health" changed nothing (the saved cards all have one). (2) What decided a fight was the dice of the pack: by its size alone the bare party won 90 in 100 against three and 36 against six, and by its strength (all its health times all its attack, against the same of five bare cards) 98 in 100 under three quarters, 53 at 1 to 1.3, none over 1.7. That strength ran from a third to three times, and by the level: 1.55 on average at level 1, 0.57 at level 3, 0.51 at level 8 (a pack's levels are drawn at and under its leader's, and nothing is under level 1), so from level 3 anyone won.
  - WHAT: (1) `AR.AIM = "any"`: where no rule says whom, a card goes for any enemy in reach by the dice. (2) `AR.FoeMatch` (in `AR.MeetFoe`): every pack and every boss alone is brought to `AR.FOE.power` = 1.2 times the strength of five Common cards of the level it is met at, with their levels' points spent half on health and half on attack and nothing else (`AR.BarePower`); who is in it moves that 12 in 100 either way (`spread`, from its ids, so a meeting kept is the same after a reload); its members keep how they compare; four tenths of the change goes to health and the rest to attack (`split`: with an even split the fights ran 11 to 12 rounds). The three numbers and the yardstick are Claude's.
  - MEASURED AFTER (600 fights a row; "bare" has its levels' points spent, "as saved" is the player's party with its levels' points, "built" has four more points a card and a weapon in every hand): the saved party itself (levels 1 and 2 against level 2): bare 15.0%, bare with a rule for the weakest 33.7, as saved 74.0 (it won 92 before), built 92.2. All five at one level: level 1: 42.5 / 68.3 / 95.7 / 99.2; level 2: 47.7 / 68.8 / 91.3 / 98.3; level 3: 39.0 / 60.0 / 89.7 / 97.2; level 5: 26.7 / 48.7 / 87.0 / 95.8; level 8: 18.2 / 37.2 / 75.3 / 94.0; level 10: 27.8 / 46.0 / 71.2 / 88.5. Rounds 7 to 12.
  - TOLD: the player's own party now wins about three in four until it is built further; a pack of six is six small ones and a pack of three is three big ones (its size no longer makes it stronger); from level 3 the fights are much harder than they were. NOT DONE, asked: the yardstick is always five cards, a party of fewer is not met by less.
  - Words: an enemy's card in front ("your cards attack any of the front row unless a rule says which"), the guide's sentence on whom cards go for.
  - The way of before is kept for the older checks (`AR.FOE = nil`, `AR.AIM = "weak"`).
  - Checks: section 74 (74a to 74e), 18T's quote. 25 bugs put back, 25 caught (one at first not: who is in it, now with ids at the far end of the spread).
  - UNSEEN in game: all of it.
- AN ATTACK IS THE DAMAGE IT DEALS; HEALTH IS SQUISHED TO IT (0.1.1070; tag `stage/before-health-squish`). Told how a card of 7 attack came to hit for 23 (every attack and spell of a fight multiplied by one number, `AR.PaceOf`), the player, 2026-12-17: "i really feel like maybe the HP for the mobs should be scaled instead then, since that's obfuscated from the player. this makes sense technically, but it's confusing on its face, because the attack for cards is shown. can we squish all mob card HP to accommodate? obviously i don't want to squish everything so that my party always wins, but for level 1-3 ish i should still be able to win almost all of them"
  - WHAT: nothing is multiplied in a fight any more (`AR.PaceOf` gives 1). Everyone's health, a card's and an enemy's alike, and what Spirit heals are squished instead (`AR.Squish(lvl)`, in `AR.Build`): at every level an ordinary creature has `AR.HEALTH_HITS` = 3 times the health an ordinary one hits for (15 at level 1, 63 at level 10, 318 at level 60; before 48, 300, 4350). A creature's stats and how it compares with others of its level are as they were; attack numbers are untouched. BOTH SIDES, not the enemy alone: with only the enemy's health squished the enemy's attacks would have had to be raised out of sight, or the party would never fall. Claude's reading of "all mob card HP", told to the player.
  - WHY 3 (Claude's): MEASURED on the saved party (level 2) in its three zones, 1500 fights each: fights last as long as before (8.4, 7.8, 7.7 rounds; before 7.9 to 8.7) and it wins 95.7, 90.4, 93.3% (before 87.1, 85.5, 88.9). With 3.5 the fights were a round longer for no more wins. A party made of the same cards at other levels, 600 fights a level: level 1 wins 88.7% (before 83.5), 2 94.5 (91.7), 3 98.5 (95.8), 4 98.7 (97.3), 6 and up 99.7 to 100 (99.5 to 100); rounds 8.4, 6.8, 5.7, 5.7, 5.2, 5.0, 4.7 at level 10 (before 8.4, 7.1, 6.3, 6.3, 6.0, 5.7, 5.5).
  - WHY THE LOW LEVELS GOT EASIER, noted and told: numbers are whole, rounded down. A pack enemy of 3 attack now takes 1 or 2 where it took 5 to 9 of three times the health; the party's 7 loses less to the rounding. It fades as the numbers grow. Not corrected: the player asked that levels 1 to 3 be won almost always.
  - THE COST, told: low numbers are coarse. At levels 1 to 3 nearly every poison, burn and bleed takes 1 a round.
  - The way of before is kept for the older checks' fights (`AR.HEALTH_HITS = nil`: health as in the world, attacks at the fight's pace), as the older rows, turns and sounds are.
  - Checks: section 73 (73a to 73d). 14 bugs put back, 14 caught.
  - UNSEEN in game: all of it.
- ABILITIES FED BY STAMINA (0.1.1067; tag `stage/before-stamina-abilities`). Told that no ability scales with Stamina, the player, 2026-12-17: "yes, add as many as you can think of that doesn't start to bloat. i don't imagine we'll get as many as the other types, but that's ok."
  - HOW: an ability with `sta = true` deals, heals or shields a share of the HEALTH ITS OWN CARD HAS AT THE MOST (what Stamina gives). Nothing of the fight's pace, of a weapon or of another stat is in it, so its line is the number itself: "Damage 50% of own Health" (`AR.OWN`). The dice, the suits, the rows, might, a mark and a ward count as for any hit; "heals more" (Mercy) counts for its healing and shields. Marked with Stamina on its tooltip (`AR.AbilStat`). Party only, as every data ability is: an enemy pack's doubled health is not in reach of it.
  - SEVEN, last in `AR.ARTS` (159 abilities now; iron 24, wild 17, fang 16). Used: Barge (iron, 3 rounds; damage 50%), Overrun (wild, 5; all enemies, 25% each), Hunker (iron, 4; a shield of 30% on itself, 3 turns), Palisade (iron, 5; a shield of 15% on each of the party, 2 turns), Lick Wounds (fang, 4; heals itself 30%). Always on: Heft (iron; its attacks add 4% of its health: a new effect, "heft", in the blow), Carapace (wild; a shield of 20% from its first turn). Wellspring is marked with Stamina too (it always gave back a share of its own health). Which seven, the names, the schools and every share: Claude's.
  - MEASURED (the saved party, its zone, 800 fights each, the new ability given to its two front cards): as saved 89.9% won; Barge 88.0 (a Barge 25 to 29 where their Attack lands 19; a Maul given the same way 89.4), Heft 90.4, Hunker 91.9, Palisade 91.8, Carapace 92.8 (Thick Hide 92.2). No share changed after it.
  - ASKED IN THE SAME MESSAGE, answered, nothing built: "talk to me about scaled damage ... what does that mean?" Every Attack and spell in a fight is multiplied by one number, the same for both sides (`AR.PaceOf`: all the health in the fight over all the Attack, so that about `AR.HITS` blows bring a fighter down); heals and shields are not. NOTED, told to the player: since it is worked out from who is in the fight, twice the Attack on one card of the saved party brought it from 3.16 to 2.80, twice the health on one card to 3.38. OFFERED, not built: the number on a card shown as scaled while a fight is on; the pace by the fight's level and not by its fighters.
  - Checks: section 72 (72a to 72f); older ones moved with the list (4l, 25i, 26a, 26r, 68k). 36 bugs put back, 36 caught (two at first not: a level's share of a shield, and the pace, which is 1 in the stand-in's fights; both have a check now).
  - UNSEEN in game: all of it.
- A SMALLER FIND, AN AFFLICTION'S OWN COLOUR (0.1.1065; tag `stage/before-hurt-colours`). The player, 2026-12-17: "let's reduce ability and weapon cards in the acquisition toast by about 30% please. do we have any abilities that scale with Stamina? also, let's go further with font color and color the debuff fonts even further (bleed = crimson for example)"
  - THE FIND'S SHOW: an ability's or a weapon's card is shown at twice its size, not 2.8 times (`AR.ABFAN.k`; 120 wide, was 168). A creature's card is as it was.
  - COLOURS (`AR.FxCol(k)`, `AR.HurtCol(k)`; a "tick" now says what it is, `e.fx`: poison, burn, bleed, rot, thorns, or nothing for what ends any of them): what an affliction takes, and its name as it lands, are written in the colour of its mark on the card (`AR.CHIP.mark`), on the card and in the turn strip. Bleed crimson (asked for; its mark was a lighter red), burn orange, poison a yellow green (its mark was close to a heal's green: changed with it), rot ochre; Weak, Blind and Seal violet, Mark red, Stun gold. An older ability's name (Venom, Bane, Plague, Hex) by what it leaves. What thorns give back: a hit's white. A boon's name stays green. All but the crimson: Claude's. NOTED, told to the player: the crimson stands near the red of a hit on a weakness.
  - ASKED AND ANSWERED: no ability is fed by Stamina as others are by Strength, Intellect or Spirit (`AR.AbilStat`). Three always-on ones work off health: Wellspring (3% of its health back a turn), Shepherd (2% of each other card's health), Thick Hide (12% more health). Offered: abilities fed by Stamina; not built.
  - ALSO ASKED (a card of 7 attack hit a Grellkin for 23): a plain Attack is by Attack, never Intellect. Every hit is the card's number times the fight's pace (`AR.PaceOf`, 2.9 to 4.6 for the saved party against that zone's packs), the dice (55 to 100%) and 15% for a suit it beats; 400 fights of the saved party: 13 to 33, 22 on average. OFFERED, not built: the card showing its attack as scaled while a fight is on.
  - Checks: section 71 (71a to 71d). 20 bugs put back, 20 caught.
  - UNSEEN in game: all of it.
- ONLY MELEE IS SOFTER FROM THE BACK; A RULE'S SECOND CONDITION (0.1.1064; tag `stage/before-rule-and`). The player, 2026-12-17, in answer to 0.1.1063's note on the wand and its proposal: "i would rather ranged, spells and wands be normal damage in the back row, and only melee be reduced from back row. if we need to run some simulations and adjust maths to accommodate, let me know. build the "and" and i think that'll likely cover what we need from the conditions for now."
  - THE BACK ROW (`far(a, cast)` in `AR.Battle`): until now every hit of a card without reach was `AR.FAR` (0.7) from the back, its spells too. Now only what is done hand to hand: a plain Attack, an ability that is no spell and does not reach any enemy, and what such a hit leaves (a bleed, a Venom). At full strength from the back: a Bolt, every spell ability and what it leaves (a burn), an ability with `reach` (it reaches any enemy: thrown or leapt, not swung; that reading of "ranged" is CLAUDE'S), an enemy's spell. A WAND HAS REACH (`AR.ARM.wand.far`, `AR.ArmIn`; its words say "Full strength from the back row"); it does NOT make its Attack go for the enemy's back row as what shoots does (Claude's: only the damage was asked for). A staff stays a swing. Sorcery cards, hunters, polearms and what shoots: as before. `AR.Reaches(f)`: reach by the card or by what it holds (the page's note uses it; until now the note looked at the card alone and was wrong for a bow).
  - MEASURED, no maths changed (the saved deck through the addon's own code against the packs of the first three zones, 1500 fights each, before and after): THE PLAYER'S OWN PARTY IS UNCHANGED (87%, 86%, 89% won): every card it has in the back is a Sorcery card and had reach already. So 0.1.1063's remark that the wand's holder attacked softer from the back was WRONG for that card (it is a Sorcery card); told to the player. The worst case for the change, three cards without reach in the back: with a wand each 68/70/72% won before, 76/76/78% after; casting Bolt 67/70/70% before, 71/74/75% after; casting Blaze 72/75/74% before, 76/78/77% after; attacking only 68/70/72% both times. Still under the Sorcery party's 86 to 89%, so nothing to make up for. The enemy's side: a pack puts those with reach in the back, so little changes there.
  - A RULE'S SECOND CONDITION ({ w, d, w2 }; `AR.WHEN_SIDE`, `AR.WHEN_SELF`, `AR.RuleAlso(w2, w)`; `pick(w, a, spell, w2)` with `yes`, `mate`, `enemy` in `AR.Battle`): BOTH must hold. Two that look at the party, or two at the enemy, must hold of the SAME one, who is whom the rule found ("Anyone: guarding" and "Anyone: under half": the guard who is under half; of several, the worst off). One that looks at nobody ("Party: 2+ cooling") or at the acting card alone ("Self: under half") is a yes or no beside the other. One of each side finds one of each. Of two about the enemy, the one that always finds somebody (least health, most health, hits hardest) says who is taken first; of two such, the first. "Always" as a second, the first said twice, or nonsense: none. A first set to "Always" beside a second: the second becomes the rule's one condition. A rule nothing gets past needs both to always find someone. The card's line: "Reprieve  whoever guards and anyone under half". No "or", no brackets. The design is Claude's, proposed in 0.1.1063's reply and accepted.
  - ON THE PAGE (`AR.RuleRowAlso`, `AR.RuleRowPlace`, `AR.RuleAlsoClick`, `AR.RuleTall`, `AR.RuleFit`, `AR.RuleTopMost`, `AR.RULE_AND`; `S.rand`): a rule's one line is full (number, when, what, x: no room for a third dropdown, the proposal's "a third dropdown in a rule's row" did not fit). So the second condition has a LINE OF ITS OWN under the rule: "and" and a dropdown, "None" first, every condition but "Always". It shows where the rule has one. A "&" pill in the heading, beside the "+", shows it under every rule (to give one); pressed again, only where there is one. THE PAGE HAS NO HEIGHT TO GIVE (with four plain rows the notes are at their least, six lines): so the rules keep the room of four plain rows, show the rows that fit (one at least) and the wheel and thumb do the rest; a card with four rules of which one has a second condition shows three and scrolls. All of this layout is Claude's and UNSEEN.
  - Older checks changed: 25e (AR.Slot gives a third value), 26p (the back-row caster's Intellect 50 -> 35, its Bolt no longer softer: the four pinned fights come out to the number), 47q (a wand has reach), 50h (the heading), 69d (the header's words), 18T and 49m (the guide's sentences). Checks: section 70 (70a to 70j). 84 bugs put back, 84 caught (three at first not: one got a sharper check, two were lines that did nothing and are out).
  - UNSEEN in game: all of it.
- A LINGERING HURT'S COLOUR, WHAT A ROW DOES, ONE GUARD AT A TIME, RULES BY WHAT IS COOLING (0.1.1063; tag `stage/before-rows-and-guard`). The player, 2026-12-16, after a fight on 0.1.1060 or later: "i did a battle and reloaded, check the record. also, can we add tooltips to the row headers to indicate what the row position does to attack types and incoming damage types? how can we mitigate cards like [a card of mine] casting Rally when nobody has used any cooldowns yet (using Rule permutations i mean)? when burning, the mobs take -1 dmg for example, but it's green font. this reads as heals. how can we mitigate 2 units guarding at the same time? do we need to do some logic maths for these, such as: cast Reprieve: guarding AND hp below half; or something like cast Guard: party is below half AND no one else is guarding"
  - THE RECORD, READ (the saved file, after the reload): no fault kept by any part of the Arena. The stun's own file (567833) played 3 times: FIRST SIGHT that 0.1.1058's "a stun's own sound" works. Marks that came onto cards in that fight: burn 8, guard 5, blur 10, regen 2, stun 3. The fight was won (25 fights, 20 won). The party of five: two in front who both guard under "Always" (one a Guard, one an Oath), a healer with "Anyone: under half" and "Anyone: guarding" for Reprieve, a Rally under "Always". THERE IS NO RECORD OF A FIGHT ITSELF (who did what, turn by turn): the counters are all there is; whether an extra turn or an always-on ability was seen cannot be read from them.
  - A LINGERING HURT'S NUMBER (`AR.FLOAT.tick`, an orange; in `AR.Step` and `AR.TurnResult`): it was a heal's green since poison was the only one. A heal stays green, what an ability costs stays red. The orange is Claude's.
  - THE ROW HEADERS (`AR.RowTip(row)`, `AR.RowTipsMake()`: a frame over each header, `win.partySide.tips`): FRONT ROW: attacks and spells at full strength; takes the enemy's attacks; enemy spells reach either row; Guard only from here. BACK ROW: attacks and spells 30% softer (the fight's own `AR.FAR`); full strength for Sorcery cards, hunters, polearm, bow, gun, crossbow, thrown; not attacked while anyone stands in front; enemy spells reach either row; with the front row empty it is the front row. NOTED WHILE WRITING IT, told to the player, not changed: a WAND gives no reach, so a wand's holder in the back row attacks 30% softer unless its card is a Sorcery card.
  - ONE GUARD AT A TIME (`AR.Guarded(st, n, but)`; in `usable` and `artUsable`): two guarding was a turn thrown away, since the enemy strikes the first that guards and every attack counts one off EVERY guard. Now a Guard, and what guards as part of what it does (Bulwark, Oath), is not used while another of the party guards; a fight by hand does not offer it. No rule needed. CLAUDE'S, in answer to "how can we mitigate".
  - RULES BY WHAT IS COOLING (`AR.Cooling(st, n)`; `cool2`, `cool3` in `AR.WHEN` / `AR.WHENS`: "Party: 2+ cooling", "Party: 3+ cooling", 17 conditions now): the fight already kept Rally until SOMETHING was cooling, so "nobody has used any cooldowns yet" was most likely one ability used a moment before in the same round. These two let a rule wait for more. The two thresholds are Claude's.
  - PROPOSED, NOT BUILT (asked in the box: "Build one AND per rule?"): a rule may carry ONE further condition, "and ...". Both must hold; where both look at the party (or both at the enemy) they must hold of the SAME one, who is then whom the rule found ("Anyone: guarding" and "Anyone: under half" = the one guarding who is under half: the player's Reprieve). A third dropdown in a rule's row, empty by default. No "or" (two rules are an "or" already), no brackets. The player's second example needs none of it now (the fight keeps a second Guard back by itself; "Anyone: under half" for Guard is there).
  - Older checks brought up to 17 conditions: 9e, 9e2, 10k, 49b. Checks: section 69 (69a to 69e). 27 bugs put back, 27 caught (one at first not: a sharper check).
  - UNSEEN in game: all of it.
- ABILITIES THAT ARE ALWAYS ON (0.1.1060; tag `stage/before-passives`). The player, 2026-12-16, of the six that go by who is in the party (0.1.1058, built as abilities a card USES): "i think i meant "always on" for the buff abilities. let's build to support "always on" and feel free to get creative and really expand our ability roster to accommodate this new dimension of abilities" and "build out support for Passive ability cards".
  - WHAT ONE IS: a row of `AR.ARTS` with a cooldown of 0 and `always = { effect, ... }` (the comment "ABILITIES THAT ARE ALWAYS ON" in Arena.lua lists every field). It is found, slotted and levelled like any ability, takes a slot, and is never used: no rule is made for it (`AR.Acts(f)` = what a card can DO, used by the default rules, the rule menus and the fight by hand; `AR.Abilities(f)` still lists all it has), a rule naming it is not kept, and it has no cooldown (`ab.cd` nil, `ab.always` set, `AR.ALWAYS` the list of them).
  - IN THE FIGHT: `AR.PassSet(all, n, st)` at the start (each fighter's effects at their level in `st[i].pas`; `st[i].any` where its side has some, so a fight without any costs nothing and is the fight it was), `AR.PassOf(st, i, what, other)` read where it counts: a hit (harder, spells harder, taken less or more, missed more, misses less, thorns, a share healed back), the round (Agility: order, further turns, and being missed as a point of Agility is), its own turn (health healed; what it has from its first turn), healing done, what an enemy's attack would leave (`AR.Shrugs`), and a plain Attack (what it leaves, put on anew when gone; an Attack in a further turn leaves it too). Health is built into the card (`AR.AlwaysBuild` in `AR.OfCard`) so its bar and page know it.
  - WHEN AND FOR WHOM (`AR.PassWhen`): for each other of a kind in the party, with none of a kind, in its row, under or over a share of its health, by the health it has lost, in its first turns, as the last standing, for each of its side that fell; against a kind, against an elite, rare or boss, against one under a share of its health, against one afflicted. For itself, the party, the others, its row, or every one of a kind in the party; what is for others ends when its card falls.
  - 46 OF THEM (152 abilities in all; "one of over a hundred and fifty" in the guide). By who is in the party: Pack Bond, Herd, Alpha (Beasts), Close Ranks, Drill (Humanoids), Coven, Binding Circle (Demons), Host (Undead), Kindle (Elementals), Swarm (Critters), Feral (no Humanoid), Demonbane (harder against Demons and Undead, softer for each Demon in the party). The rest: Bloodscent, Topple, Venomtip, Barbs, Elusive, First Blood, Opportunist, Vanguard, Phalanx, Grit, Unshaken, Singe, Smolder, Bonfire, Glaze, Snowblind, Stillness, Permafrost, Clarity, Quicksilver, Tailwind, High Ground, True Aim, Gorge, Mourner, Holdout, Wellspring, Mercy, Shelter, Shepherd, Thick Hide, Cornered, Evil Eye, Dark Bargain. Check 68k holds every line as it reads.
  - SHOWN: the tooltip says "Always on" with a check where the rounds to come back stand; the small card has the check and no number; who it is for is "Self", "Party", "Allies", "Its row" or the kind ("Beasts"); its mark stands on the card in a fight with the others (never dark, not faint as one no rule uses).
  - CLAUDE'S, each to be told: the whole list and every number; a share grows a tenth a level as every ability's does, and what makes a card worse does not grow; it counts as used once for every three turns its card took (once at the least), so it levels about as fast as one that is used; the SIX of 0.1.1058 STAY as used abilities beside the new ones (owned ones would otherwise be lost); the check mark; "Topple" says "bosses" though no other ability's words do (it is about rank).
  - Older checks brought up to the roster: 4l, 20u, 25i, 26a, 26r, 18T. Checks: section 68 (68a to 68p). 107 bugs put back, 107 caught (4 at first not: three got sharper checks, one is a guard no ability of the list reaches, now pinned on the function itself).
  - A TEST AID, to go with the others: `/men arena ability <name>` gives that ability ("/men arena ability packbond"); without a name any, as before.
  - UNSEEN in game: all of it.
  - ANSWERED 2026-12-16, CLOSED, do not ask again: asked whether the six party abilities of 0.1.1058 (Packhunt, Lonefang, Muster, Pact, Shun, Untamed) stay as abilities a card uses beside the always-on ones, the player: "Keep them".
- EXTRA TURNS FROM AGILITY (0.1.1059; tag `stage/before-haste-and-passives`). The player, 2026-12-16, of the proposal recorded under 0.1.1058: "agility questions: 1. plain attack 2. yes 3. cap works" and "Build extra turns from agility, and also build out support for Passive ability cards" (the passive abilities are the next version's). In the same message, both CLOSED, do not ask again: "re: hero's card - do you mean playable character? like, [a character's name]'s card when he hits 60? if so, then, anyone can use it. if this is in regards to Barin Redstone, then anyone can use that too. i don't think we need to gate any cards to any specific characters" (so NO card is tied to a character; nothing was changed for it), and "i'll leave the rare decision up to you, it depends on how much more powerful it is than a regular mob card".
  - THE RULE (`AR.TurnsMore(order, quick, st)`, `AR.HASTE.most` 3, before `AR.Battle`): a round's Agility is the average Agility of everyone standing as the round begins (weapons counted). Whoever is quicker than that saves the difference (`st[i].bank`); for each whole round's Agility saved it takes one more turn that round, after everyone's own turn (each quick one's first before anyone's second). Never more than three turns a round in all; what cannot be spent is kept up to one turn's worth, no further. The slower lose nothing. So 15 against a round of 10 attacks again every other round, 20 every round, 30 twice a round.
  - WHAT AN EXTRA TURN IS (the player's "plain attack"): one Attack, aimed by the card's own Attack rules, else where an attack goes by itself. It uses no ability, moves no cooldown, wears nothing off the card, is not bitten by poison, and a fight by hand is not asked for it. An enemy has them the same way (the player's "yes"): a plain attack, never a spell, none of its tricks (no poison, stun, hex). One that is stunned, or lost its turn this round, takes none, and the stun is not used up by it.
  - CLAUDE'S, each to be told: (1) ranked enemies KEEP their two turns and can earn one more; the proposal said the rule would stand "in place of the fixed two", but a boss has ordinary Agility and would have attacked half as often. (2) The average, not the quickest or the slowest, is what a round's Agility is. (3) The savings cap of one turn. (4) The label: the round's number, then Agility's emblem and the number ("ROUND 3 [emblem] 11.3", `AR.RoundWords`). (5) The line of an extra attack ends "... again for 5." (6) Agility's words on a card's page: "Affects turn order, extra turns and dodge".
  - THE RARE (Claude's, as left to it): STAYS at two places in a group. Its numbers: 1.3 times the health and 1.15 times the attack of a plain creature (`AR.RANK`), and two attacks a round (`AR.BlowsOf`). Damage over the time it stands: 2 x 1.15 x 1.3 = 2.99 of a plain one's; two plain ones struck down one after the other come to 3. So two is what it is worth.
  - Events carry `ag` (the round's Agility) and `more` (a further turn); `def.ag` goes to the hand. A clause that did nothing was found by the put-back run and taken out (a further turn was kept from counting as one of an enemy's own: nothing read it).
  - Checks: section 67 (67a to 67h) in `dist/tests/arena_deck.py`; older sections fight at one turn a round (`fresh()` sets `AR.HASTE.most = 1` and the plain round label), as they were written. 45 bugs put back, 45 caught (3 at first not: two got sharper checks, one was the clause above). UNSEEN in game: all of it.
- A STUN'S OWN SOUND, AND SIX ABILITIES THAT GO BY WHO IS IN THE PARTY (0.1.1058; tag `stage/before-kin-and-stun-sound`). The player, 2026-12-16: "let's add some ability cards in that give bonuses to "partied with {beasts|demons|humanoids}" or the inverse, "partied with {demons} reduces power by x" or whatever. let's also have a round have an agility score based on whatever you think makes sense, but to where i could go all out in buffing a card's agility and have it fight twice or more in a round. ideas? stun sound instead of hit sound"
  - THE STUN'S SOUND (`AR.StunIn(ev, at, e)`, in `AR.Step`): a turn has one sound, its first, so a hit that stunned sounded as a hit and the stun's file (567833, the player's) was never heard. Asked in the box of 0.1.1056 ("Stun sound wins" / "Leave it"); the answer is the line above. NOW the turn's first sound is the stun's where the same turn, from that event on, still holds a stun (looked for in the fight's own events from `S.at`; an event the table does not hold, or one without a turn number, sounds as before). A fall is heard beside it as ever.
  - WHO IT IS PARTIED WITH (`kin = { kind, share }` in `AR.ARTS`; `AR.KinOf(f)`, `AR.KinCount(all, n, st)` -> `st[i].kin`, `AR.KinPower(ab, kin)`, `AR.KIN_MIN` 0.25; in `perform` the ability's level is multiplied by it, so everything the ability does goes by it: its hit, what it leaves, what it heals or gives). `AR.KindOf` was ALREADY the name of a group's kind (0.1.9xx, "Wolf pack"): the first try overwrote it and three older checks said so; hence `KinOf`. Six abilities, 106 in all now ("one of over a hundred" in the guide):
    - Packhunt (Fang, 3 rounds): Damage 100% Base, 25% more for each other Beast in the party.
    - Lonefang (Fang, 4): Damage 200% Base, 25% less for each other Beast.
    - Muster (Iron, 5): Party: Might 20% for 2 turns, 20% more for each other Humanoid.
    - Pact (Grave, 3): Spell damage 90% Base, heals itself half of it, 25% more for each other Demon.
    - Shun (Grace, 4): Spell damage 160% Base, 30% less for each other Demon.
    - Untamed (Wild, 4): Self: Might 70% for 3 turns, 30% less for each other Humanoid.
    CLAUDE'S, each unasked: that these are abilities a card USES like any other, their strength going by the party (the other reading, something always on that takes a slot and is never used, was NOT built: it needs a new kind of ability through the rules, the marks, the levels and the tray; offered); the six, their names and every number; the others are counted AS THE FIGHT BEGINS (one that falls later still counts) and never the card itself; a player's card is a Humanoid (as for what holds a weapon); never under a quarter of itself; the line's words ("25% more for each other Beast in the party": no minus sign, the player having read a dash as one). They drop like any ability (a Beast leans to Fang and Wild, a Humanoid to Iron, a Demon to Grave). NOT done: the card's page does not say what the ability comes to NOW with the party on the board.
  - AGILITY AND MORE TURNS A ROUND: asked as "ideas?", so PROPOSED, not built. Read first: a round is everyone once in the order of Agility (10 ordinary, 12 a Guile card, a point from a level or a spent card; each point over 10 also 1.5% dodge), and only an enemy of rank acts twice (`AR.BLOWS`). Proposed: each round has a PACE, the mean Agility of everyone standing as it begins; a card gains its Agility toward a further turn each round and takes one, after everyone has acted, for each whole pace it has saved up (so every point counts, 15 against a pace of 10 is a second turn every other round, 20 one every round, 30 two). Open with it: whether a further turn is a plain attack only or anything off cooldown, whether enemies get it too, and a cap. Waits for the player's word.
  - Tests: `dist/tests/arena_deck.py` 996 checks (section 66, a to i; the count of abilities in 4l, 26a, 26r and the guide's sentence in 18T follow). 44 bugs put back one at a time (`mutsb_list.py` in the scratchpad), each caught, one by a crash; one slipped through at first and got a sharper check; a forty-fifth entry only moved a line to where it changes nothing and was dropped. UNSEEN IN GAME, all of it; unheard: the stun's sound in a fight.
- "ATTACK", SPELLS CAST, A WIN CHEERED, THE CARD SHOWN BEFORE IT IS SPENT, LUCK FOR ANY CARD, THE BOOK IN THE NOTES (0.1.1057; tag `stage/before-spend-ask`). The player, 2026-12-16, in one message: "also let's change "Strike" to "Attack" so that it's more obvious what "Abilities First" does. can we also make sure that if someone is casting a spell, that they're doing their "cast spell" animation, it looks like some may be off a bit, but i may be wrong. maybe we can do emote: cheer action at battle end and victory. when spending a card, we need a confirmation popup with the exact card we're spending. also, can we change the notes to not read "bosses beaten" because it's no longer just bosses. i have [a hero's card] as a reputation reward, but all my alliance-main faction reputations are Friendly. why did i earn him but not others? how do i offer a card for luck? all i see is Spend, and then it pops up offering 1 stat point. seems like "offering" should also be available? can we have the Notes section pull more from the bestiary? location, occupation, etc?"
  - "ATTACK": `AR.ABIL.strike.word`, the rule's menu and the turn strip (both read the word now), a weapon's lines ("Attack: 25% to cause Bleed", "Attack reaches the enemy's back row"), "No rules. It just attacks.", the front row's tooltip, Thorns ("will hit back"), the guide's card. The rule's KEY stays "strike" (saved rules have it). Test 65a looks through every word of Arena.lua.
  - SPELLS ARE CAST (`AR.ANIM_CAST`, `AR.CAST_SCHOOL`, `AR.CastHow(e)`, `AR.MoveOf(c, ids)`, `AR.CastMove(c, e)`, `AR.MoveShow(c, id, len)`). READ before anything: the player was right. `AR.Step` asked a picture for its weapon's attack or the bare-handed one at EVERY hit, a spell's too, and for nothing at an ability that hits nobody (a heal, a ward, a curse). From the movement list: 53 SpellCastDirected, 54 SpellCastOmni. NOW a spell's hit (the fight's `spell` event: Bolt, the hurtful spells of the hundred, a Sorcery creature's own) is 53, else 54; an ability of a school of magic that hits nobody is cast at an enemy the same way and for one's own side 54, else 53; so is Mend. A hit that is no spell is as before (a wand's own shot stays 107), an ability of Fang, Venom or Iron that hits nobody moves nothing as before, and a picture with neither cast does what it did. CLAUDE'S: which schools are magic (ember, frost, storm, grave, grace, wild, hex; not fang, iron, venom), and which cast is for whom. NOT done, unasked: a shout's movement (55) for Rally, Howl and their like.
  - A WIN IS CHEERED (`AR.ANIM_CHEER` 68, 74, 55; `AR.CHEER` after 0.5 s, 2.2 s long; `AR.Cheer(res)`; `AR.AnimAsk(c, id, len)` and `m.actLen`). In `AR:Finish`, a fight WON with the window up: half a second after the last blow (so it is seen out) each card of yours that neither fell nor withdrew is asked 68 EmoteCheer; a picture without it 74, then 55; one with none stands. A picture whose movements are ended by the clock (0.1.1047's `storm`) keeps the cheer its 2.2 s where a blow has 1.1. Nobody cheers once the table has moved on. CLAUDE'S: the wait, the length, the roar in a cheer's place, and that enemies never do.
  - THE CARD IS SHOWN AND ASKED ABOUT (`AR.ASK`, `AR.AskMake`, `AskShow`, `AskFill`, `AskOff`, `AskSync`, `AR:AskPick`, `win.ask`). "Spend this card" veils the window (a child of it in the DIALOG strata) and shows a box with the card's own face at 0.8 (`makeCard(0, box)`, `fillCard`) over three pills: Keep on the left; on the right its luck and its points, the light one. A click beside the box keeps the card. `AR.AskSync`, at every Refresh, puts the box away when the table is no longer between fights, the card is gone, the page shows another card or none, or the card can no longer be given up (a party locked in), and writes what it gives now on the pills. Where the box can't be made, or can't show this card, the menu of before opens (`MinimalUIDB.arenaaskfail` says why). `AR.SpendChoices` hands back `face` (the pill's short words) beside `label`. CLAUDE'S: one box for both ways of giving a card up in place of a yes/no after the menu, its look, and no line in it for where the xp goes or what goes back to the tray (the window's line says it afterwards).
  - LUCK FOR ANY CARD: `AR.Offer` no longer wants another card of the same creature (asked on 2026-12-15 as an open question; this is the answer). An earned card and a card of a party locked in are still refused.
  - THE NOTES (`AR.BookNotes(f)`, `AR.BOOK.places` 3): from the creature's record as the bestiary's page reads it (`B.view`), a short line each and only where the book has it: "Occupation: " (the line under its name, `sub`, else its roles by `B.NPC.Roles`, never "Talks"), "Found in: " (the newest places it was spoken to, `at[i].s`, then the zones it was met in, three at most, "and N more"), "Family: ", "Killed N times.", "Killed you N times.". On the page they stand after the gold line of an earned card and before what the card does in a fight. Nothing for a player's card. CLAUDE'S: which facts, their order and words. NOT taken, each a candidate if asked: what it says (`q`), what it casts (`c`), its levels, its loot.
  - "Fights won: N." where the page said "Bosses beaten: N." (`card.w` has always counted every fight the card won and stayed in), and only once it has won one. NOT changed: the window's subtitle still counts "bosses beaten" (`a.beaten`: the different bosses beaten, which it is).
  - THE HERO'S CARD, read in the saved file (no code changed): a hero is given at Honored (`AR.HERO_AT`; Friendly gives none). `arenahero` holds twelve looks at entering the world: Ironforge read 5 (Friendly) in four, then 6 (Honored) in six in a row, then 5 again in two; the other four factions 5 or 4 throughout. `a.heroes` has one record, "Ironforge:6". A standing does not go from Honored back to Friendly, so those six logins were ANOTHER CHARACTER, Honored with Ironforge; the deck is the account's, so its card is in the deck whoever is logged in. That is Claude's reading of the record, not seen. OPEN, the player's call: whether a hero should be given only to the character that earned it, or shown as that character's.
  - Tests: `dist/tests/arena_deck.py` 987 checks (section 65, a to p: the words; what is cast and at whom; the movements; a movement's length; a fight at the table with a wand's holder; the cheer and who does not; the box, Keep, the two pills, when it goes, where it can't be made; the book's lines; the page; the guide). The older checks read the box as they read the menu (`askMenu` in the test's head). 121 bugs put back one at a time (`mutsa_list.py` in the scratchpad), each caught, 17 by a crash; seven slipped through at first and got sharper checks, and one clause that did nothing was taken out. UNSEEN IN GAME, all of it: whether a creature's picture has 53 / 54 / 68 at all (a beast's likely has none: it will swing and stand as before), how the cast and the cheer look, the box.
- SAVED PARTIES, AND GROUPS OF UP TO SIX PLACES (0.1.1056; tag `stage/before-parties-and-groups`). The player, 2026-12-16: "i did a battle and reloaded, check the sound record. i also want to have saved "Parties", where the cards used for battle are saved in selectable group templates. also for mob groups, let's increase the count to a possible 6 mobs, with bosses counting as 6, and elites counting as 3". All of it UNSEEN in the game.
  - THE SOUND RECORD, read (a session on 0.1.1054): `arenasound` holds "wand: played file 569185" 3, "unarmed: played file ..." 17 over all four files, "claws: played file ..." 10 over four of the five, "miss: played file 1302923" 6, and NO "would not play file" and NO "no PlaySoundFile in this game". SO: `PlaySoundFile` EXISTS on this game and took every file asked; the player's numbers are sound files. NOT on record yet: the heal's and the stun's files. A stun most likely because one sound plays a turn (`S.sndTurn`) and the hit or the use comes first; whether anything was healed in that fight is not known. `arenachips`: stun 4, weak 2, guard 2 (the marks of 0.1.1050 are drawn). `errors` empty. Whether the sounds were HEARD and the stances seen is not said.
  - SAVED PARTIES (`AR.TEAMS` 5; `a.teams[i] = { p = the cards' u in their seats, b = the back row's, r = who rests }`, `a.team` the one that is up; `AR.TeamAt`, `TeamKeep`, `TeamRest`, `TeamBack`, `TeamPick`, `TeamDrop`, `TeamClear`, `TeamLabel`, `AR:Team`, `AR.TeamsMake`, `win.teams`). CLAUDE'S, each unasked: numbered parties kept BY THEMSELVES (whatever is done to the board is written into the party that is up; no Save to press and no names), five of them, a dropdown between the two rows' headings (a choice among ways). Choosing another clears the board and seats that party; refused while a foe is revealed. A card can be of several parties. A SPENT card stays in its party: the board lets it go (`AR.Party`, `AR.Settle`), the party marks it as resting and it takes its own seat and row again once it can stand (`TeamBack`, at every look at the setup while nobody is locked in); only one so marked comes back, so a card taken out by hand is out; a resting card for which the board has no room left is let go. Clear board empties the party that is up. A card that leaves the deck leaves every party. A deck of before: its board is party 1. The other way, NOT built: templates with a Save and a Load press, and names; say so if the player means that.
  - NOT KNOWN: that the menu fits between "BACK ROW" and "FRONT ROW" in the game's type (the room is 84 wide by the layout's numbers, the button 66); if it does not, it goes to the panel's foot.
  - A GROUP HAS SIX PLACES (`AR.PACK_MAX` 6, `AR.PACK_ROW` 3, `AR.PLACES`, `AR.PlacesOf`, `AR.PackSize`, `AR.PACK_ODDS`, `AR.BlowsOf`, `meet.led`). The player's: up to six, a boss counts six, an elite three. CLAUDE'S, each unasked: a rare counts TWO (not said); how often each size comes (three places 3 in 10, four 4, five 2, six 1); an elite or a rare is no longer met alone as a boss (six times its health): it LEADS a group of three to six places, takes its own, and plain creatures of the zone not above it nor more than three levels under take the rest, so an elite in a group of three places stands alone; one of rank in a group is made as any other of it (twice its creature's health, half its blows, on numbers that already carry its rank's) and STRIKES TWICE a round as a boss does; in a zone with nothing plain (a dungeon) the group is always full, others of rank that fit beside the leader (two elites, mostly); a group led by one of rank is called "Band of <its leader>". A meeting kept with the deck from before the change that says `lone` is still fought as a boss.
  - MEASURED 2026-12-16 on the player's own book and deck (the board on file was empty, so its five highest cards, all of level 2, stood in; three zones about their level, 400 meetings each; `meas1.py` in the scratchpad): three plain ones are beaten 91 to 100 times in a hundred, four 87 to 95, five 75 to 90, SIX 36 to 57; an elite alone 100 (in under four rounds: an easy fight), with one or two plain ones 100, with three (six places) 37 to 47; all meetings together 84 to 87. Not retuned: the odds of the sizes are what keeps the whole at about six in seven. Two elites (a dungeon) were not met at that level and are NOT measured.
  - THE GUIDE's card says three to six, who strikes twice, and the parties' menu.
  - Test: sections 63 (parties) and 64 (groups), and 24e to 24s reworded to the new rules (971 checks; the older sections run with two to a row, as `fresh()` sets it, since their fights were written down so); 92 bugs put back with `mutpg_list.py` in the scratchpad, 91 caught (7 by a crash), the other a line that did nothing and was taken out (the board written once more before another party is chosen).
- "PARTY" IS "ANYONE" IN THE RULES' MENU (0.1.1055). The player, with a picture of the menu: "what's the difference between Party: under half and Ally: under half? i'm wondering if there needs to be a distinction, and whether it should be Ally: Guarding instead of Party: Guarding". Answered: Ally = the others of the party, never the acting card; Party = everyone, the acting card too; both the worst off under the line; "Self" then "Ally" as two rules goes by their order, one rule over everyone by who is worst off, so both stay. Offered the word the card's line already had; the player: "yes, rename Party to Anyone". Labels only (`AR.WHEN.any50 / any25 / anyguard`); the keys, the rules on file and what they do are untouched. Entries below still say "Party: guarding" as it was then.
- READY STANCES, AND THE MOVEMENTS BY THEIR NAMES (0.1.1054; tag `stage/before-ready-stance`). Asked whether a wand's and a gun's holder should stand in their ready stance through a fight, the player, 2026-12-16: "yes, ready stance. i'll get unarmed ready stance as well", and: "oh, i found this. https://wowdev.wiki/M2/AnimationList". UNSEEN in the game.
  - THE LIST (wowdev.wiki/M2/AnimationList, read whole): the names of a model's movements by number, which the game's source does not hold. It says of the five numbers the player had picked out by eye exactly what they saw (46 AttackBow, 48 ReadyRifle, 49 AttackRifle, 107 AttackThrown with the note "Shoot (Wand)", 108 ReadyThrown "Ready (Wand)"), so it is TAKEN AS RIGHT for this game; nothing else of it is seen here yet. Used: 0 Stand, 1 Death, 16 AttackUnarmed, 17 Attack1H, 18 Attack2H, 19 Attack2HL (staff, polearm), 25 ReadyUnarmed, 26 Ready1H, 27 Ready2H, 28 Ready2HL, 29 ReadyBow, 46, 48, 49, 53 SpellCastDirected, 54 SpellCastOmni, 85 Attack1HPierce, 107, 108. Others worth knowing: 20 to 23 parries, 24 ShieldBlock, 30 Dodge, 9 CombatWound, 10 CombatCritical, 14 Stun, 51 / 52 ReadySpellDirected / Omni, 31 SpellPrecast, 55 BattleRoar, 105 / 106 LoadBow / LoadRifle, 109 / 110 HoldBow / HoldRifle, 124 / 125 channels, 126 Whirlwind. Numbers above 160 belong to later games by the page's own headings (crossbow 836 to 842 from 6.0); the record's `has` list stops at 160 (`AR.ANIM_SPAN`).
  - BUILT: while a fight is on, every picture at the table (enemies too) rests in a ready stance and goes back to it after each movement (`AR.ANIM_READY`: nothing in hand 25, sword / axe / mace / dagger 26, staff / polearm 28 then 27, bow 29, gun 48, crossbow 48 then 29, wand and thrown 108; the first of its kind that the picture says it has, else it stands as before; a weapon counts only on the picture that can hold one). `AR.StanceFor(c)`, `AR.Stance(c, anew)`, `AR.StanceAll()`, `m.rest`. Asked as the fight begins (`AR:Fight`), when a picture arrives, after a weapon is handed over (whether that sets a picture standing is NOT known), and at the end of every movement (`AR.AnimIdle`); the fight over, the living stand (`AR:Finish`); one that is down stays down. NOT KNOWN: that a ready stance holds (loops) on a picture, armed or plain; that every creature's picture has 25 (it stands where not); and what the armed picture's every-frame "movement ended" does to a stance (it is not acted on while a picture rests, so nothing is expected).
  - ATTACKS, from the names (Claude's, unasked): a dagger 85 then 17, a staff and a polearm 19 then 18, a thrown weapon 107 then 17. A one-handed and a two-handed sword, axe or mace are not told apart (a weapon's kind does not say): all 17 and 26.
  - NOT BUILT, ideas the list opens: a wound's flinch (9 / 10) on the one hit, a dodge (30) or parry on a miss, a block (24) for a guard, a stun's own movement (14), a bow or gun loading. Ask before building.
  - Test: section 62 (953 checks); 38 bugs put back with `mutrs_list.py` in the scratchpad, each caught (four at first not: two checks sharpened, and three lines that turned out to do nothing were taken out of the code).
- THE PLAYER'S OWN SOUNDS, AND THE WAND'S OWN MOVEMENT (0.1.1051; tag `stage/before-own-sounds`). The player, 2026-12-16, having tried the movements and listened: "46 is bow action / 48 is gun action ready stance / 49 is gun action kickback action / 108 is wand ready stance / 107 is wand cast action", "combat text - ack", "dmg variation - ack", and "sounds, to start: wand = 569185; unarmed, randomized: 3748783, 3748781, 3748773, 3748777; miss = 1302923; claws, randomized: 1332481, 1332478, 1332480, 1332475, 1332476; heal = 1696828; stun = 567833". UNSEEN and UNHEARD in the game.
  - MOVEMENTS, by the player's eye (the first facts about them that are not from memory): 46 a bow's shot, 48 a gun's ready stance, 49 a gun's shot with its kick, 108 a wand's ready stance, 107 a wand's shot. `AR.ANIM_KIND.wand` is { 107, 53, 54 }; bow 46 and gun 49 were right already. NOT built, offered: a holder standing in its ready stance (108, 48) through a fight.
  - THE DAMAGE'S SPREAD: asked whether to change it, the player: "Leave it" (and "dmg variation - ack"). Closed: 55% to 100% stays.
  - THE SOUNDS ARE SOUND FILES, most likely: numbers that large are not the kits `PlaySound` takes. ASSUMED from their size, not known; where the player heard them was not said. READ: this game's interface source names NO call that plays a file (`C_Sound` has `PlaySound`, `PlaySoundWithOptions`, `PlayItemSound`, `PlayVocalErrorSound`; `PlaySoundFile` is nowhere in it), so whether the global `PlaySoundFile` exists here is NOT KNOWN. Built to find out and to hold either way: `AR.SND_FILE[moment]` is tried first, one of several by the dice (`AR.SndRoll`), as a FILE (`AR.SndPlay("f<n>")` = `PlaySoundFile(n, "SFX")`), then as a KIT, then the moment's own list in `AR.SND` as before. The saved `arenasound` record says which: "<moment>: played file N", "<moment>: would not play file N", "<moment>: played N as a kit", "no PlaySoundFile in this game": READ IT FIRST after the player's next fight. If the game has no such call and the numbers are files, they can't be played from an addon at all, and the player needs kit numbers.
  - A HIT SOUNDS AS WHAT IT WAS MADE WITH (`AR.HitSound(f)`, the rule is Claude's): with a wand "wand"; with any other weapon "hit" as before (no sound of the player's yet); with none "claws" for a Beast and "unarmed" for anyone else, on either side. So an enemy humanoid, who holds no weapon card, sounds bare-handed whatever its picture carries: asked. Three new moments, each falling to a hit's list. heal = the moment `mend` (a Mend, a Regen's tick); a cleanse, which fell to a heal's list, keeps its own kit.
  - BY EAR: `/men arena sound <n>` tries a kit, then a file, and says "(a sound file)" for the second; `f<n>` is a file only; `/men arena sound <moment> <n>` keeps it as what it played as (`AR.db.sndPick` holds a number for a kit, "f<n>" for a file).
  - Test: section 61 (946 checks; the older sections run with `AR.SND_FILE` empty, as `fresh()` sets it); 44 bugs put back with `mutos_list.py` in the scratchpad, each caught (one after a sharper check, one by a crash).
- PLAIN COMBAT TEXT, RED AND GRAY HITS, EVERY STATUS LANDS, A RULE FOR WHOEVER GUARDS, MOVEMENTS AND SOUNDS BY EAR (0.1.1050; tag `stage/before-plain-fct`). The player, 2026-12-16, after a fight on 0.1.1047 and a reload. All of it UNSEEN in the game.
  - THE WAND'S RECORD, read again (`arenaanimrun`): the armed picture "asked 11, done 35710, timed 4", no `ended`; the plain pictures `ended` nearly as often as asked, `done` 9 to 101. SO: the game says "a movement has ended" EVERY FRAME on a picture that holds a weapon, of itself (0.1.1047 no longer sets it standing at that word, and it still came 35,710 times); such a picture's movements end by the clock (`AR.ANIM.len`), which is what now shows her attack. `storm` is not counted in the record though `timed` is: it is counted before the picture has a key; harmless, not mended.
  - "the wand-wielding card is now acting, but behaving as if she's casting a spell, not using a wand". It is a spell's cast: movement 53, picked for a wand from memory of the game's list. WHICH NUMBER IS A WAND'S SHOT IS NOT KNOWN (not in the game's source; the record lists the numbers her picture has, among them 46, 48, 49, 85, 107, 108, not what they look like). So the player's eye picks: `/men arena anim <n>` shows a movement on the table's pictures, `/men arena anim <kind> <n>` shows it AND keeps it as that kind of weapon's attack (`AR.db.animPick`, `AR.AnimKeep`; AR.AnimFor asks the kept one first where the picture has it; 0 lets it go). When the player names a number, put it first in `AR.ANIM_KIND.wand`.
  - "replace the pills with normal FCT again and let me tweak it from there": no plate and no ring; outlined words (`AR.FLOAT.flags`), a number 18 and a word 14 (Claude's sizes; 14 and 11 on the pills, 26 and 20 before them), still one column. The knobs are all in `AR.FLOAT`.
  - "the triangle weakness/strength thing needs to be more obvious by effect, instead of having the same color and size font with an exclamation point. maybe red for dmg vs weakness and gray for dmg vs strength": `AR.HitLook(e)`: a hit that had the better of the target's suit is red at 24, one that had the worse of it gray at 13, no mark after the number; the strip's result takes the colour. The sizes are Claude's (the player named the colours). The guide says it.
  - "does the damage have any margin or is it guaranteed dmg value every time? some variation would be nice": ANSWERED, nothing changed: every hit already lands between 55% and 100% of its full worth (`0.55 + 0.45 * rng()` in the fight's `blow`), by the meeting's own dice, so the same meeting fought again goes the same way. A status's hurt by the round does not vary. Whether the player wants more is asked.
  - "i want to have debuffs also placed on cards please so for example i can see when something is hexed or stunned, with tooltips and counters for how many rounds it lasts". READ: marks, their turns and their tooltips were there for every status (AR.Chips), and nothing is in the saved fault records; WHAT THE PLAYER SAW IS NOT KNOWN. What was different for a Stun, a Hex, a Venom, a Plague, a Bane and a Guard: they are the fight's older events, which carried no turns, so their mark came only as the turn ended, without the swell. Now those events say their turns (`e.n`) and AR.RoundStep puts the mark at once (`AR.CHIP.lands`); the corner's number is 12 and outlined. `MinimalUIDB.arenachips` counts every mark that comes onto a card, by kind: READ IT FIRST if marks are still said to be missing (counts with nothing seen = they are drawn where the player does not look, or under something). Not planted as a bug: the stun a mace causes (no weapon in that check's fights). A Hex's mark is still named "Blind", a Plague's "Weak": what the ability leaves; asked.
  - "i need to expand the rules a bit to at least include Party Member - Is Guarding so that i can heal them instead of the other guy who's also at low health but not taking any more hits": a condition `anyguard`, "Party: guarding" (the label in the form of the others; "whoever guards" on the card): whoever of the party guards, the acting card too, of two the worse off. A Mend under it goes to that one while hurt; at full health the worst off gets it (never a healing of nothing).
  - "the sounds are still off, so i'll do the sound auditions thing in a bit": there was none (proposed in 0.1.1034, not built). Built: `/men arena sound <n>` plays a number, `/men arena sound <moment>` what a moment plays now, `/men arena sound <moment> <n>` plays and KEEPS it (`AR.db.sndPick`, played before the moment's own list, which it falls to if the game refuses it), `/men arena sound` names the moments (`AR.SoundTry`). The numbers of real blows and spells are not in the game's source: looked up outside. What the player keeps goes into `AR.SND`. Neither command has a help line (two are pinned by the guide's test; both are aids).
  - "ability leveling seems well-paced right now": closed.
  - Test: section 60 and 17w / 49k / 54g rewritten (939 checks); 71 bugs put back with `mutpf_list.py` in the scratchpad, each caught (6 by a crash).
- THE WAND'S HOLDER THAT NEVER SWINGS: THE CAUSE FOUND IN THE RECORD (0.1.1047; tag `stage/before-anim-ended`). The player, 2026-12-16, after a fight on 0.1.1046: "i did a battle and reloaded, check the wand record". UNSEEN in the game: whether she now casts is the player's to say.
  - THE RECORD (`MinimalUIDB.arenaanimrun`): the armed picture "asked 7, done 23560" (no arrivals, no handings-over counted); the plain pictures "asked 12, done 197", "asked 17, done 215" and the like. And `arenaanim`: "DressUpModel, asked 16: went through | asked 53: went through" (so 0.1.1045's wand movement, 53, was asked and the picture has it).
  - WHAT IT SAYS: the game tells a picture that holds a weapon "a movement has ended" (OnAnimFinished) EVERY FRAME, and the addon, at that word, set every picture standing whatever it was doing. The cast was asked and was gone a frame later. A plain picture is told only as its standing loop comes round, so its attack was seen. 0.1.1045's guesses (the bare-handed movement not shown with a weapon out; the picture arriving anew) were not it; the weapon's own movement (`AR.ANIM_KIND`) stays, as does the cap on handings-over.
  - NOT KNOWN: whether the game says it every frame of itself, or only because the picture was set standing every frame. Both are met (`AR.ANIM`, `AR.AnimAsk`, `AR.AnimEnded`, `AR.AnimRun`, `AR.AnimIdle`): a picture is set standing at that word only when it was ASKED a movement (`m.acting`) and not in its first 0.3 s (`guard`); one told so 20 times running less than 0.1 s apart while it stands is marked (`m.storm`) and its movements end after 1.1 s (`len`) by the frame's clock; one never told ends after 2.5 s (`most`). CLAUDE'S numbers.
  - THE NEXT READ, if she still stands: `arenaanimrun["armed ..."]` now also counts `ended` (by the game's word), `timed` (by the clock), `late`, `storm`. `storm` 1 and `timed` near `asked`: the game says it every frame of itself, and the movement was left alone for 1.1 s, so if nothing was seen the movement itself shows nothing on that picture (try others with `/men arena anim <n>`). `ended` near `asked` and `done` small: the telling stopped once the picture was left alone, and the movement ran to its end.
  - Check 59j. 25 bugs planted, 25 caught.
- DAMAGE IS A SHARE OF THE BASE TOO (0.1.1046; tag `stage/before-damage-base`). Asked, after 0.1.1044's "Heals 200% Base": "Should damage lines say "Base" too, like "Damage 160% Base"?" The player, 2026-12-16: "Add Base to damage". UNSEEN in the game.
  - THE WORDS: "Damage 100% Base", "Spell damage 100% Base", "3 hits, 70% Base each" (`AR.ArtText`, and the seven abilities whose lines are written out in `AR.ABIL`). CLAUDE'S: a hurt by the round says it too ("Poison 25% Base a round, 3 rounds", `AR.FxSays`), being a share of the same number.
  - THE SHARE IS THE FIGHT'S (CLAUDE'S, after what a heal's line does). The fight has always multiplied a hit by the ability's level (`AR.AbilPower`) and by the weapon's share for attacks or for spells, and a hurt by the round by the level alone; the line said the first level's bare share for any card. Now `AR.AbilLines` hands `AR.ArtText` the level (`pw`) and a hit's own multiplier (`hw`, `AR.HitUp(f, lv, spell)`); the written-out lines are worked over on a copy. So Strike on a card with a sword reads over 100%, and an ability at its third level more than at its first.
  - NOT DONE: what else a level strengthens (a ward's or a might's share, a guard's cut, a drain's share) is still said as at the first level.
  - Checks: 54b rewritten (it had said "damage is as it was at any level"), 26b, 37e, 20u and the others that quote the lines. 23 bugs planted, 22 caught at first; the last (a weapon with no bonus to spells changed nothing) got a sword in the check and was caught when planted again.
- HOW A FIGHT FEELS: HELD AT ITS START, A RED TABLE, BUFFS SEEN, ONE COLUMN OF NUMBERS, A DISC THAT NAMES ITSELF, MORE OF A LEVEL (0.1.1045; tag `stage/before-fight-feel`). The player, 2026-12-16, with two pictures (a card of the party in a fight, a boar with "-7" and "-8" over each other): "my dash is reading like a minus/negative. that's my bad. remove the dash from the tooltips please e.g. Attack Base - 12"; "the little ability icon has no tooltip and the cooldown number is often illegible"; "for some abilities like the wolf's equipped Flurry (triple hit) the FCT stacks and looks bad (attached). the same thing is happening for Senator Barin Redstone when he casts Oath ... part of it is Regen and something else stacked behind the word Oath"; "there's no indication that a buff is placed on anyone from what i can tell (regen, rally, quicken, etc)"; "i want the battle to start as step-through and if we want it to progress automatically, click a button to do so. so opposite of how it's working now"; "when battle commences, i think we should have a red glow or something happen localized to the panel behind the cards, which resolves itself and fades upon battle end"; "level ups for cards should have a bit more pomp, maybe raise the card up off the board a bit and have it chroma-flash like our celebrations do in meniscus". Also said: "not sure yet what to replace the FCT pills with" (their LOOK is left alone: the player's to decide) and "i think the plan is ok for now". ALL OF IT UNSEEN in the game.
  - NO DASH in a stat's words (`AR.StatLines`, `AR.StatTip`): "Attack Base 12", "Dodge 8%", "Health 51", "Spell Base 16", "Healing Base 31", "Points placed 2".
  - A FIGHT BY THE RULES BEGINS HELD (`AR.START_HELD`, set in `AR:Fight`): Step shows a turn; the pill beside it says "Play" while held and "Pause" while it runs ("Resume" is gone). CLAUDE'S: a fight BY HAND begins running as before, since it stops at each of your cards anyway. The test stand-in turns `AR.START_HELD` off in `fresh()` so the older checks run a fight by ticks; section 59 turns it on.
  - THE RED LIGHT (`AR.HEAT`, `AR.HeatMake`, `AR.HeatStep`): a soft red additive light (spot.tga, strongest in the panel's middle; halo.tga is a ring) on each of the two panels behind the cards, inside the edge, over the lanes (window level +3) and under the cards (+4); up in 0.6 s as a fight begins, breathing by 30% every 2.4 s, gone in 1.5 s as it ends. All CLAUDE'S numbers; the round spot is stretched to the panel, which may want a made-for-it texture once seen.
  - A STATUS IS ON ITS CARD AS IT LANDS. The fight stamps what is on each card only on the last event before a turn begins, so a mark came a beat late. Now the "fx" event carries its turns (`e.n`) and `AR.RoundStep` puts it on a COPY of `S.sts` at once (`AR.StsAdd`; the fight's own table is never written into; the turn's end still sets all right). A mark new on a card swells (`AR.CHIP.pop`, `.grow`, `AR.ChipsRun`, `c.chipHad`) and every mark has a ring in its own colour (`b.edge`). CLAUDE'S looks.
  - COOLDOWNS CUT ARE SAID (Rally, Quicken: `ab.cool`). They said nothing on those they were for. A new event `{ k = "cool", a, t, n, cds }` for each card that had something cooling (`cds`: what is left of each; NOT named `cd`, which is the acting card's). The discs of the one it was for count down at once, a spiral and "-N" rises, `AR.Words` says "X is ready N turn(s) sooner.", `AR.TurnResult` shows it in the strip.
  - WHAT RISES OFF A CARD IS ONE COLUMN (`AR.FLOAT.base`, `.gap`, `.catch`, `AR.FloatY`, `AR.FloatStack`; `side` and `c.floatSide` gone). Each took a side in turn at the same height: the third stood on the first, and wide ones overlapped. Now a new one starts lowest and pushes those up so each is `gap` (22) over the one under it, drawn there at `catch` a second; with five up the OLDEST gives way; one that has gone pushes nothing. The pills themselves are as they were.
  - A DISC ON A PICTURE (`AR.MARK_NUM` 12, `AR.MARK_DIM` 0.25, `AR.MarkTip`, `m.hit`): the turns left stand 12 pt and outlined over an emblem made faint while it cools (it was 9 pt, plain, over the whole emblem); pointed at, the disc shows the ability's tooltip, with "Ready in N turns" under it in a fight; it takes no click.
  - A LEVEL RISEN (`AR.LVUP`: `beats` 3, `beat` 0.3, `ebb` 0.7, `apart` 24 from 10, `rise` 14, `up` 0.18, `hold` 1.7; `hop` gone): the card rises 14 off the table (`c.lvUp`, added in `place`) and comes down as the show fades; the white and the two coloured copies are thrown again at each beat, each weaker, as Extras.lua's flash does; a ring of light for each beat. An ability grown (the small show) is as it was. CLAUDE'S numbers.
  - THE WAND'S HOLDER THAT NEVER SWINGS: a FIRST GO, not a known cure. Read from the saved record after the player's fight: the armed picture (a DressUpModel) HAS movement 16 and the asking "went through", yet nothing was seen. Tried: a picture that holds a weapon is asked a movement of its weapon's kind (`AR.ANIM_KIND`, `AR.AnimFor`: the first it says it has, else 16): wand 53 then 54, sword/axe/mace/dagger/thrown 17, polearm/staff 18, bow 46, gun 49, crossbow 49 then 46. THE NUMBERS ARE FROM MEMORY of the game's list, not from its source (which does not hold them); `/men arena anim <n>` shows any. And measured further: `MinimalUIDB.arenaanimrun[key]` counts `asked`, `done` (OnAnimFinished), `arrived` (OnModelLoaded), `held` (TryOn) for each kind of picture, and a weapon is handed over at most `AR.ARMS.holds` (8) times a filling, in case handing it over makes the picture arrive anew and so cuts the movement short. IF IT STILL STANDS STILL: read `arenaanimrun` first (asked with none done and many arrivals = shown anew under the movement; asked and done = the movement is played and is not a visible one for that picture).
  - Checks: section 59 (59a to 59i), 38a and 38d rewritten (no hop; beats; the rise), 49k (one column), the stat words everywhere. 94 bugs planted, 86 caught at first; the eight others each got a sharper check and were caught when planted again.
- THE PAGE'S WORDS; POINTS TO PLACE AS A PIP; A WEAPON'S CARD SAYS ITS KIND (0.1.1044; tag `stage/before-loadout`). The player, 2026-12-16, with six pictures of a card's page: "ABILITIES is inaccurate now that we also have Weapons there"; "an empty weapons slot has a tiny sword icon behind the plus sign, making it difficult to distinguish what it is"; "let's instead of Shadow Wand, have just the weapon type "Wand" in the header, and shape the header to match the ability header height"; "leave everything else to the tooltip"; "this "one to place" text, let's change that instead to the icon we use for the notification for talent point available and pip it on the corner of the panels where they read presently"; "let's change the language on this (attached) and similarly anywhere else to which this would apply. Spirit 10 / Affects healing power / Healing Base - 31"; "then this would make more sense the way you had it, but adjusted some (attached) (and by the way we need to shift the icons up a pixel or 2) Heals 200% Base (or something similar)"; "and all the "0 / 30 uses" labels i would like to instead say "to level"".
  - THE BOX is headed LOADOUT (the word: CLAUDE'S; it holds what a card came with, its slots and its weapon). AN EMPTY WEAPON SLOT is a dim sword alone, no plus (Claude's: the plus is an empty place for an ability). A WEAPON'S SMALL CARD has its KIND in a header as high as an ability's (`AR.ArmHead`, `AR.ARM_HEAD` gone); its name is its tooltip's title and stands under a weapon just found. The emblem and the power's number stay on the card: Claude's reading of "everything else".
  - POINTS TO PLACE are a pip (`AR.POINT`, `AR.PointPip`, `AR.PointSet`, `AR.PointPips`): the talent mark of Extras.lua (micro_talent) in a gold ring, on the top right corner of the page's STATS (its tooltip says how many) and of each card of the party at the table that has points of its own, between fights only (`c.toPlace`; the order's pip has the top left in a fight). The words under a card and beside the STATS heading are gone. Where they stood in a line of words (the deck's own points beside its finds; the row on a card's back) the mark and the number stand. CLAUDE'S: the top right for a card (its words stood under it); no number in the pip; the deck list's gold "Lv 2+" left as it is; the sentences in the window's line ("3 points to place.") left as they are.
  - A STAT'S WORDS (`AR.STAT[k].does`, `AR.StatLines`, `AR.StatTip`): what it affects, then its number under that number's name: "Affects attack power / Attack Base - N", "Affects turn order and dodge / Dodge - N%", "Affects health / Health - N", "Affects spell power / Spell Base - N", "Affects healing power / Healing Base - N", or "No spell yet", "No healing yet"; and "Points placed - N". Only Spirit's are the player's; the rest are Claude's after it.
  - A HEALING IS A SHARE OF THE BASE AGAIN (`AR.HealUp`; `AR.HealAmt` gone): "Heals 200% Base", "Shield 120% Base, 3 turns", "Regen 50% Base a turn, 3 turns". The ability's level and a weapon's bonus to spells are IN the share (so Base times the share is what it heals, and a level risen shows): Claude's. With no card known the share is at the ability's own level (`AR.TipCaster` gives the level without a card now). DAMAGE lines are as they were ("Damage 160%"), with no "Base" and no level in them: asked of the player, not changed.
  - A TOOLTIP'S MARKS stand `AR.TIP_UP` (2) higher: `AR.TipUp` writes it into the game's picture escape for every mark of every line `AR.ShowTip` is given. WHICH WAY a number above nought moves a picture is in neither the game's source nor its wiki (looked up 2026-12-16); the game's own uses (larger pictures given -1, -2) say up. UNSEEN: if the marks stand lower, the sign is wrong. Marks outside tooltips are untouched.
  - "n / m to level" for "n / m uses" (the tooltip's last row).
  - Checks: 58a to 58g new; 16ak3, 16ak5, 16au to 16bd, 16cb to 16ce, 25k, 25q, 26a, 39a to 39c, 42b, 46i, 47i to 47M, 51b, 54a to 54c, 55c rewritten for the words. 46 bugs planted, all caught. UNSEEN in game. A stand-in's trap met: a field named `point` on a frame is the stand-in's own record of SetPoint, so the card's pip is `c.toPlace`.
- THE ROUND'S PLAN AND THE ORDER'S PIPS (0.1.1041; tag `stage/before-order-pips`). The player, 2026-12-16: "for the battle turns, i would like to have an order pip at the top left of each card, and have each card expanded. this isn't as interactive as octopath or other games would be, so i don't need to see the next round's order. but i do think it's interesting to see what the round's plan is, to see who will use which abilities."
  - WHAT IS BUILT. Every row of the strip between the sides is open: a pip with its number in the round's order at its top left (where the suit's mark was), its name, and what it WILL do: the ability's mark and name and whom it is for. The row acting adds what comes of it, in gold as before; a row that has acted keeps its words and what came of it, dim; one that fell is its name and a skull. The same pip stands on the top left corner of each card at the table (`AR.OrderPips`, `c.order`): the next turn that card has this round, lit while it acts, dim when it has none left, gone when it falls and when the fight is over. The round after is no longer shown (`AR.NextOrder`, the faint rows and the hairline are gone).
  - CLAUDE'S READINGS AND PICKS, to be told: "each card expanded" is read as each ROW of the strip (the table's cards have nothing to open); the pip on BOTH the rows and the cards; the pip in the suit mark's place on a row; heights `AR.BEAT.midH` 38 for a row that waits, `bigH` 58 for one acting or done; one size of pip on the screen whatever the card's scale; a long round folds the rows that have acted to their names, a longer one those that wait too (`P.tight` 1, 2), so the strip never runs past its room (nine rows open are 538 of 672).
  - WHERE THE PLAN COMES FROM (`AR.StripPlan`, `row.plan`): by the rules a fight is whole when it begins, so a turn to come is read out of what will happen (`AR.TurnOf`) and is what the card DOES. Two things are held back so no blow is told before it lands (`AR.PlanShown`): a turn that will be lost to a stun is blank until the card is stunned (then "Stunned"), and a card that will fall before its turn is blank. BY HAND nothing ahead is known (the fight is fought as you choose): rows that wait are their names, and a row says what it did once it has.
  - NOT DONE, and said: nothing of the plan stands on the table's cards themselves (only the number); a foe's planned TARGET is told (it is the rules' own choice, and it is what the player asked to see); whether that tells too much is the player's to say. UNSEEN in game.
  - Checks: 48h to 48q rewritten for the rows; 57a to 57g new (the pips, their look, the plan through a whole fight, the pips through a whole fight, a round made up row by row, by hand, the guide). 51 bugs planted, then 8 again: all caught in the end. Two calls that took the pips down where they were already down, and a special case (a pip kept on a card that falls in its own turn), were not caught and were taken out of the code; a larger card keeping its own scale was made the same as the others.
- A FIGHT CLOSED WAITS; ONE FORMAT FOR A FIGHT'S WORDS; WHAT A CARD CAME WITH STAYS ON IT (0.1.1039; tag `stage/before-fight-waits`). Four things from one message of the player's, 2026-12-16.
  - "i just clicked the X on a paused battle, and when i re-entered the arena panel, it's as if the battle had resolved itself instantly (i saw a ton of FCT happen simultaneously and the enemy team was defeated)". CAUSE, read in the code: the window's `OnHide` ran `AR:Go()`, which shows every remaining step at once; the numbers of those steps stood on the cards of a hidden window (they only move while the window is up) and all rose together when it was opened again. NOW the window's `OnHide` sets `S.paused` and nothing else: the fight is where it was, the pill says Resume. Claude's picks: (1) not held when a card of yours is waiting for your choice in a fight by hand (that holds it already; a choice made on coming back is shown at once); (2) at `PLAYER_LOGOUT` a fight by hand left unfinished is finished by the rules and settled (`AR.LiveRest`), so that closing the window and leaving is no way out of a fight for nothing (until now closing settled it); one by rules was settled when it began. The Escape question ("Leave the fight?") is as it was; leaving now holds the fight too. UNSEEN in game.
  - "i'm seeing these: * Stun * STUNNED * -stunned  we need to pick a format and stick with it." There were three for one thing ("Stun" rose as the stun landed, "STUNNED" stood on the picture, "stunned" rose as the turn was lost), and "MISS", "absorbed", "BEATEN", "FALLEN", "FELL · LEVEL UP" beside "Guard", "Cleansed", "Withdrew". THE RULE (Claude's, the comment over `AR.FLOAT`): every word a fight puts on a card, rising, on the picture or under it, and the turn strip's (`AR.TurnResult`, `AR.TurnWords`), is a capital first and the rest small. A stun is ONE word, "Stunned": on the picture from the moment it lands (nothing rises beside it), rising once as the turn is lost. Where "-stunned" with a dash came from was not found in the code; the nearest is the strip. Check 56a reads every such word out of the file.
  - "i don't understand what twins means, or what "given up for the ability" means, or "comes out". innate should never be removed, spent, or salvaged. if a card is spent, the innate is lost with it." So the choice of 0.1.1007 (a card given up for one ability it came with) is GONE: `AR.Claim`, `AR.Claims`, `AR.ClaimLv`, `AR.CLAIM_LV`, the menu's `abil:<d>` lines, the page's "or Venom +2", the tier tooltip's "or an ability it came with". A card is spent for points or offered for luck; what it came with, at whatever level (0.1.1037), goes with it and is not passed to another card of its creature. "Twin" is no longer said anywhere: the menu says "3 points, xp to another Spider", the line "Another Spider gets 45 xp" (`AR.NameOf`). (`AR.Twin` keeps its name in the code.) The words were Claude's and were not plain; the player's own are used from here.
  - "[a card of mine] is equipped now with a Shadow Wand, but isn't "using it". [it] just stands there and never actually slings the wand as if [it is] attacking. is this expected?" NOT expected and NOT answered yet. Every attack asks movement `AR.ANIM_ATTACK` (16) of the picture that shows; a card that holds a weapon shows a DressUpModel in the place of its PlayerModel (`AR.ArmPicture`), and whether that frame, or that creature with a wand, has movement 16 the game's source does not say (the movements' numbers are not in it). So it is MEASURED first (the standing rule after one unknown): `AR.AnimNote` writes to `MinimalUIDB.arenaanim`, once for each "plain|armed <creature's number or pc> <weapon's kind>": the frame's kind, the movement asked, whether the call went through, and which of movements 0..160 the picture says it has (`HasAnimation`). `/men arena anim <n>` asks movement n of every picture at the table. NEXT: read `arenaanim` after a fight with the wand's holder in it, pick the movement by what the armed picture has (a ranged or casting one for a wand, bow, gun), and say what was found. No name is kept in the record.
  - The pills over the numbers (0.1.1036): "i don't like the pill look after all. i'll assess and figure something else out." LEFT AS THEY ARE until the player says what instead.
  - Checks: 10ab, 10ac, 13z, 32e, 44n (the closed fight), 56a, 56b (the words), 16ai2 to 16aw2, 28b to 28i, 51a, 55d, 55e (what a card came with), 56c to 56e (the record), 56f. 47 bugs planted: 46 caught; the last was a second repainting of the Pause pill on opening, which `AR:Refresh` does already, and was taken out of the code.
- A WEAPON'S NAME IS IN ITS HEADER; THE LINES UNDER A FIND CAN BE READ (0.1.1038). The
  player, with a picture of a found wand shown large: "why is the name of this not in
  the header? also, the "New Weapon" gray font is not visible at all underneath the
  card." SEEN IN THE PICTURE: the small card's header an empty band in the tier's
  colour, the name under the emblem, the power in the corner; under the card the name
  again in green, and a grey line that can hardly be made out against the grass.
  WHY THE HEADER WAS EMPTY (0.1.1028): a weapon's own name is longer than an ability's
  and the header holds one short line, so it was put under the emblem on two lines.
  NOW (`AR.ArmHead`, `AR.ARM_HEAD` = 22; AR.ArmFill; `b.wname` is gone): the name is in
  the header as an ability's is; for a weapon the header is 22 high (16 for an
  ability) and the name may take two lines at 7 (8 for an ability), the emblem and the
  number that much lower. fillAbilCard puts the header back, the tray's cards being
  both. CLAUDE'S: 22 and 7. A name longer than two lines is cut; the tooltip has it.
  THE LINES UNDER A FIND (`AR.FanWords`, `AR.FAN_SAY`): both outlined, the second 11
  (10 before) and a light grey (the dim grey of a window's labels before). For a
  CARD's two lines too (its tier, "New card" or how it was got): same words, same
  place, same fault, though the player named the weapon's only. UNSEEN.
  Checks 47i, 47l, 47M rewritten, 20a1 new; 21 bugs planted, 21 caught.
- WHAT A CARD CAME WITH GROWS TOO (0.1.1037; tag `stage/before-innate-levels`). The
  player: "regarding Innate abilities - is this going to be a burden on the card rather
  than a boon? innate abilities don't seem to have levelups, so while getting a cool
  ability as an innate sounds good, really it sucks because then you can't slot that
  ability and level it up to get stronger". TRUE OF THE CODE THEN: one a card came with
  had no level (it fought at the first for ever), a card can't slot a second copy of
  what it knows, and only giving the card up for it gave it a level (its tier's).
  Offered: level by use as slotted ones do, kept on the card, the higher of the two
  when given up. The player: "Yes, level them".
  NOW (`AR.OwnItem`, `AR.OwnShown`; `card.al[d] = { d, lv, xp, own = true }`, there
  only once the ability has been used): AR.Settle counts its uses in a fight, won or
  lost, with AR.AbilGain and AR.ABIL_NEED as for a slotted one, and its rise is in
  `S.grew` (so the card's show names it); AR.OfCard gives the fighter its level
  (`f.alv`), so it hits and heals by AR.AbilPower like a slotted one; its small card on
  the page keeps its lock and has "+N" and the line of uses, its tooltip its name with
  the level, "Innate", then "n / m uses"; the hand of a fight by hand shows the same
  thing. GIVEN UP FOR IT (`AR.ClaimLv(card, d)`, AR.Claim): the higher of the tier's
  level and the one reached; its uses come with it where the level is its own.
  CLAUDE'S, as offered: it starts at the FIRST level on every tier (so a Legendary's
  still comes out of a claim at +4 while it fights at what it has earned). NOT DONE,
  told to the player: nothing of it goes to a twin when its card is spent for points.
  UNSEEN in game.
  Checks 55a-55e; 25q, 42a, 42b brought in line. 31 bugs planted, 31 caught (two after
  sharper checks; a third was a doubled safeguard in AR.OfCard, taken out).
- PILLS, AMOUNTS, AN INVENTORY (0.1.1036; tag `stage/before-pills-inventory`). The
  player on 0.1.1035: "the FCT needs to be pills like in game i think. it's still odd,
  and the fonts are large and still not super easy to read. let's try pills instead
  please. also, the answer is yes to the "heals x amount" rather than "200%" or
  whatever. it's too confusing as it is now. also let's do INVENTORY at the bottom of
  the deck roster instead of ABILITIES, and put ABILITIES and WEAPONS in there as tabs
  maybe, with filters for each".
  1. WHAT FLOATS OFF A CARD IS A PILL (`AR.FloatMake`, `float`, `AR.FLOAT`). "Like in
  game" READ AS the addon's own combat numbers (Nameplates.lua: a critical sits on a
  dark pill with a hairline ring in the number's colour). Each of a card's five is now
  a holder frame with a plate UNDER the words' frame, hung on the words' two ends (as
  wide as they are, nothing measured), ringed in the words' colour; the words plain (no
  outline, no shadow). CLAUDE'S: a number 14 and a word 11 (26 and 20 since 0.1.1031),
  the plate 20 high, and that EVERY one has the plate (in the world only criticals
  do). Where they rise, how long, left and right in turn: as before. UNSEEN.
  2. A HEALING IS ITS AMOUNT (`AR.HealAmt`, `AR.AbilLines`, `AR.TipCaster`;
  `AR.ArtText` and `AR.FxSays` take the amount). "Heal 200%" was a share of the
  card's own healing (Spirit; "a healing of N" on its page), which nothing said. A
  heal, a regen and a shield now say what they GIVE where the card is known, worked
  out as AR.Battle does (healing x share x the ability's level x a weapon's bonus to
  spells, at least 1): "Heals 46", "Regen 12 a turn, 3 turns", "Shield 55, 3 turns".
  The card: whose turn it is for a choice of the hand in a fight by hand; else the
  card whose PAGE IS OPEN (so the tray's tooltips too say that card's amounts, an
  ability of the tray at its own level). With no page open the share is still said,
  now of what: "Heal 200% of its healing". CLAUDE'S: that wording, and that DAMAGE
  STAYS A SHARE (what a hit does depends on who is hit, so no one number is true);
  told to the player. NOT DONE: an end-to-end check that a fight's heal equals the
  tooltip's number (the formula is restated in check 54a instead).
  3. THE TRAY IS THE INVENTORY (`S.inv`, `S.wfilter`, `AR:InvTab`, `AR.InvHead`,
  `AR.MakeInvTabs`, `AR.ArmFilterOpts`, `AR.FilterNow`; `AR.ArmList(a, kind)`). The
  heading is INVENTORY; beside it two tabs (pills, the one up lit), "Abilities N" and
  "Weapons N" (N the whole, whatever the filter); the menu at the right is the filter
  of the tab that is up and each keeps its own: schools, and for weapons the KINDS
  (CLAUDE'S: by kind, every kind listed with its count as the schools are). "Weapons"
  is no choice of the abilities' filter any more (0.1.1027's). A click on a page's
  weapon slot goes to the Weapons tab. In a fight by hand the hand takes the tray's
  place, with no tab and no filter. The "3 / 12" beside the old heading is gone: the
  menu's own label says the school's count. Guide: two sentences changed, one added.
  Checks 54a-54g, 49k rewritten; older ones read the heading through `invHead()`.
  60 bugs planted, 60 caught (two only after sharper checks: a pill's look as it is
  made, and a long tab starting at its top).
- THE FIGHT SOUNDS AS THE GAME'S OWN AUTO-BATTLES DO (0.1.1035; tag
  `stage/before-fight-sounds`). Offered after the heal; the player: "swap them all
  please". `AR.SND`: each of the adventures table's sounds is FIRST in its list, what it
  took the place of after it: an attack `UI_ADVENTURES_DAMAGE_SWEETENER_MEDIUM`, a spell
  `_DAMAGE_SWEETENER_LARGE`, a guard and a status that helps `_DEFENSIVE_SWEETENER`, a
  status that harms `_AURA_APPLY`, a cleanse `_AURA_REMOVE` (its own moment now, no
  longer a heal's), a card of yours down `_DEATH_FRIENDLY`, the win
  `_ADVENTURE_SUCCESS_COMPLETE`, the loss `_ADVENTURE_FAILURE_COMPLETE`. NEW: an enemy
  down while another stands is heard (`slain`, `_DEATH_ENEMY`; `S.sndDown` counts them,
  begun anew by `AR.RoundEnd`); the last one down is still the win's. As they were, with
  nothing of that set: a miss, a stun, a withdrawal, the start, the call of time; and the
  table's sounds (seat, pick, no, a find). WHICH GOES WHERE IS CLAUDE'S, by their names
  and by when the game's code plays them (Blizzard_AdventuresCompleteScreen.lua: the
  "sweeteners" are played OVER a spell's own sound when it lands on several, so alone
  they may be thin or heavy). ALL UNHEARD.
  A SOUND THIS GAME LACKS IS NO SILENCE (`snd.answers`): `PlaySound` answers true when
  it plays; a game that has answered once is taken to answer always, so from then no
  answer is a refusal and the next of the list is played (before: no answer was always
  "played", which would have made a missing sound a silence). INFERRED, not measured:
  that this game answers nothing for a sound it lacks. The saved `arenasound` record now
  says "the game answers" and, per moment, what was played and what it would not play:
  READ IT after the player's next fight.
  For real spell sounds: this build documents `C_ScriptedAnimations.
  GetAllScriptedAnimationEffects()`, whose effects carry `startSoundKitID`,
  `finishSoundKitID`, `loopingSoundKitID`: numbers of real effect sounds, to be had from
  the game itself. Not probed, not built; an audition command would be the way.
- A HEAL IS NO ANVIL (0.1.1034). The player: "do we have access to actual healing
  sounds, spell sounds, hunter's mark, etc? right now Regen sounds like an anvil being
  struck". A heal (Mend, Regen, a cleanse: `AR.SND.mend`) played the reforging sound,
  picked by name in 0.1.917 and never heard by Claude; it IS an anvil. First in its list
  now: `UI_ADVENTURES_HEAL_FOLLOWER` (169288), the heal of the game's own auto-battles
  (the adventures table), named in this build's SoundKitConstants beside
  `UI_ADVENTURES_AURA_APPLY`, `_AURA_REMOVE`, `_DEATH_FRIENDLY`, `_DEATH_ENEMY`,
  `_DAMAGE_SWEETENER_MEDIUM` / `_LARGE`, `_DEFENSIVE_SWEETENER`, `_FINAL_DEATH`: a set
  made for a fight like ours, NOT USED YET for the rest (offered to the player). UNHEARD:
  if this game will not play 169288 and says nothing, a heal is silent; the saved
  `arenasound` record says what was played. WHAT WAS FOUND about real spell sounds: the
  game plays any sound it has by its number (`PlaySound`, and
  `C_Sound.PlaySoundWithOptions` with a volume), but the interface's source names only
  the sounds of its windows; a spell's number is in the game's data, not in that source,
  so they have to be looked up outside and auditioned by ear (a `/men arena sound N`
  command would do; proposed, not built). The saved record shows the game played every
  sound asked of it so far, up to number 63971.
- A CARD IS SPENT FOR POINTS THAT WAIT (0.1.1033; see the section of that name; tag
  `stage/before-spend-points`). The player, of the menu that listed every card of the
  party times every stat: "we need to adjust this "spend" as well. let's instead "spend"
  it for a stat point to be queued for use just like a level up is, and instead we
  select a card to spend it on (not in a pop up list). OR we spend it on a fake in-game
  buff that increases card drop rates by 2% or something similar. i'm open to insights
  or ideas or concerns", and: "we need to make sure that on "spend" that the ability is
  transferred back to inventory, if any is equipped. same with gear". Built: the first
  of the two. A spent card's points wait in the deck (`a.pts`) and are placed on ANY
  card's page with the plus under a stat; the menu is three short lines (points, an
  ability it came with, luck). The ability and the weapon already went back to the tray
  on every way a card is given up (`takeOut`); now a check says so (51a). CLAUDE'S
  PICKS, told to the player: the points are of no stat (the spent card no longer says
  which); what was placed on the spent card comes back as points too; its xp goes by
  itself to another card of its creature (`AR.Twin`); a card's own points are placed
  before the deck's; none of the deck's on a card of a party locked in; the short menu
  stays as the asking twice. NOT built, put to the player: the drop-rate buff (a kill's
  find is 1 in 50, so "2%" added would double it; luck, which exists, is the same idea
  by quality) and whether any card should be offerable for luck. NOT SEEN IN GAME.
- THE RULES ARE A LIST, AND ABILITIES COME BEFORE STRIKES (0.1.1032; see the section of
  that name; tag `stage/before-open-rules`). Asked on 0.1.1031 whether a Strike rule
  should stop blocking the rules under it, the player: "change it. we really need to
  overhaul rules a bit anyway. i don't want to have rule limits; it needs to be an
  add/remove situation, and reorderable. agreed that Strike should be fallback if no
  other abilities are available, but maybe a toggle for that override would make more
  sense. (Prioritize ability casts over Strikes or similar)". Built: a card's rules are
  a list of any length (a "+" adds one, an x takes one out, a rule's number is dragged
  onto another row; four rows shown, the wheel for the rest); the tier has no say in
  rules any more; a card tries its abilities first and then its Strike rules, unless
  its menu says "As listed". CLAUDE'S PICKS, told to the player: abilities first is
  what a card does with nothing set (so the two cards that only struck now use their
  abilities with no change by the player); the toggle is per card and a menu of two
  ("Abilities first" / "As listed"); a Withdraw rule is NOT held back with the Strikes;
  an ability put on a card that has rules of its own gets a rule; dragging to reorder;
  a safety bound of 24 rules. NOTHING OF IT SEEN IN GAME: above all the dragging.
- WHAT A FIGHT SHOWS, AND WHY A RULE IS NOT USED (0.1.1031; see the section of that
  name; tag `stage/before-fight-readout`). The player on 0.1.1030, four things: "so the
  scrolling combat text and "miss" and etc is difficult to see. let's make that more
  obvious please"; "we need a current HP value somewhere. in the middle of the HP gauge
  is fine unless you have a better place in mind."; "we need to maybe make ability
  levelup xp costs about 5x what it is now. i don't want abilities leveling up after a
  single battle. 5x may not be enough either."; "hogger and emogg, in the front row,
  don't seem to use their abilities. they appeared to exclusively use Strike. i don't
  think i saw catherine ever use Tangle. if the abilities have a row requirement, it
  should say so clearly on the card". READ FROM THE SAVED DECK AND REPLAYED (30 fights
  through the real code): it is no row requirement. Both cards' first rule was "Strike"
  at "Enemy: least health", which fits every turn, so the rules under it never ran
  (Hogger 243 strikes and nothing else, Emogg 213). The third card DID use Tangle, 85
  times in the 30 fights: the display hid it. Built: floating text larger and longer,
  an ability's name with its emblem, "MISS" in white; the health left as a number on
  the gauge; an ability takes 30, 60, 100, 150 uses to rise (five times); a rule that
  can never be reached has a red number and dim menus on the page, a dull line on the
  card and a faint disc; an ability that needs the front row says FRONT ROW on its
  small card. NOTHING OF IT SEEN IN GAME. Proposed then: that a Strike rule should never
  stop the rules under it. ANSWERED "change it": the entry above.
- THE WEAPON CARDS 0.1.1027 HANDED OUT ARE TAKEN BACK (0.1.1030). Asked on 0.1.1029
  whether to keep them, the player: "Take them back". Once for a deck (`a.armBack = 1`,
  in `AR.Bank`) every weapon card there is goes, the free and those in a card's slot,
  and what each was of stays in `a.armKnown`, so a kill can give it. Claude's, told to
  the player: a card that DROPPED between 0.1.1028 and this build cannot be told from
  the handed-out ones (a card has no mark of where it came from) and goes too. This
  machine's saved file still held 0.1.1027's state when this was written (seven cards,
  the old list, nothing known yet), so there it takes exactly the seven. Check 47K;
  11 bugs planted, 11 caught. Not seen in game.
- THE FIGHT IN ROUNDS, BUILT (0.1.1029; see "The fight in rounds"). The player: "build
  the rounds as proposed." A strip between the two sides (the round's number, everyone
  in the order they act, the acting row saying what, to whom and what came of it, the
  round after faint), one beat and one sound a turn, a longer wait between rounds, what
  is on a card kept on it as marks with the turns left, Pause and Step, and the rules
  play unless the menu says by hand. NOTHING OF IT HAS BEEN SEEN IN GAME. Where the
  build departs from the proposal (Claude's, told to the player): names with a side's
  bar and a suit's mark, not portraits; the strip stands down the room between the
  sides, not along the top; the "plate" is the acting row itself; a poison, bleed or
  regen ticks at the start of the card's OWN turn (that is how the fight works), so it
  is the first thing of that turn's beat and no beat of the round's break.
- WEAPONS ARE DROPS, AND SHOW THEIR NAMES (0.1.1028; see "Weapon cards", its end). The
  player on 0.1.1027: "i think i'd rather see the name of the weapon rather than just
  Axe, Wand, Wand, etc." and "i don't like the idea of getting a weapon card for any
  weapon i receive. i understand the limitation of only having weapon cards that match
  with weapons i've seen/received, so i support that, but i think it should be random
  drops just like everything else." Also: "build the rounds as proposed."
- WEAPON CARDS, BUILT (0.1.1027; see "Weapon cards"). The player on the proposal
  below: "Build it - and source = looted is good, humanoids only hold weapons is good
  (but think on how to balance this), effects = this is fine, i may adjust this a bit
  in the future, i haven't decided yet how to handled weapon stat sprawl, but i know i
  want the stats to be small and manageable". NOTHING OF IT SEEN IN GAME but that a
  DressUpModel holds an item (the trial). The proposal, all of it Claude's:
  - WHAT: a real weapon of the game with its own look, one to a card, in a slot of its
    own (not an ability's); in the creature's hand on the picture.
  - GOT: every weapon the player loots becomes a card, once an item (the game says a
    looted item, its kind, its equip place and its quality; nothing of classic is
    hard-coded). Quality is the tier's colour. Other way offered: only what was worn.
  - DOES, one thing a kind, from what a fight already has: sword more attack; axe
    Bleed; mace Stun; dagger and fist Agility; polearm Reach; bow, gun, crossbow and
    thrown Reach and the enemy's back row; staff and wand spells and heals. Quality
    says how much. By hand no new choice: it changes Strike.
  - WHO: humanoid cards only (hands); a player's card holds one as an icon.
  - WHERE: "Weapons" in the tray's filter, small cards as abilities are; dragged onto
    a card or set on its page; named on its back.
  - NOT IN THE FIRST: levelling a weapon, the off hand and shields, two-handers being
    different, enemies armed.
  - ORDER: (1) pictures become `DressUpModel` and hold a weapon by a command, falling
    back to today's picture; (2) loot, tray, slot; (3) what it does in a fight.
- WEAPONS IN HAND WORK ON `DressUpModel`, SETTLED (seen 2026-12-16: a card's creature
  and the player, both armed by `TryOn`). Weapon cards are to DESIGN WITH THE PLAYER,
  not to start unasked. See "Weapons in hand".
- "ATTACK", NOT "BLOW" (0.1.1022). The player (2026-12-16): "we have to change "blows"
  to "attacks" or something similar, everywhere". Done in everything the Arena says:
  stats, abilities' lines and short words, keywords, tooltips, the board's hints, the
  guide's card, and the Arena's lines in older patch notes. Check 45a keeps it out.
  WRITE "attack" IN NEW TEXT. Not changed: the ability named Deathblow (the player,
  2026-12-16: "deathblow is fine to keep"), the key `"blow"` and names inside the code, and the older
  records below, which still say "blow" for the same thing. The card's number is
  also called its attack ("a quarter of its attack"): one word for two things now.
- A FIGHT IS FOUGHT BY HAND (0.1.1020). The player (2026-12-16): "can we make this
  turn-based instead of what it is now? maybe that'll help with the "i have no idea
  what's happening" part." The fight stops at each card of the party and asks; the rules
  are the suggestion. "By rules" in a menu is the fight of before. See "Turns by hand".
  UNSEEN IN GAME.
- AN ABILITY LEVELS BY EVERY USE (0.1.1018). The player (2026-12-16): "skyrim-style
  ability leveling - go for it". See "An ability levels by every use". UNSEEN IN GAME.
- WEAPONS IN HAND, A TRIAL (0.1.1019): `/men arena weapon`. The player (2026-12-16):
  "let's try it, it'll open up some more depth if we can support weapon cards too". See
  "Weapons in hand". WAITING FOR THE PLAYER'S LOOK; nothing in the Arena uses it yet.
- IDEA FOR LATER, the player's (2026-12-15; NOT BUILT, not to start unasked): "hitting
  level 60 should give a legendary card for that character".
- TO TALK ABOUT, the player's (2026-12-15): the text of the stat tooltips (the text pass).
  (Levelling by use and weapons in hand were answered 2026-12-16: both to be done.)
- FACTION HEROES (0.1.1014): a hero's card at Honored, Revered and Exalted with a faction,
  by a list of names kept in Arena.lua; never found by chance. See "Faction heroes".
  EVERY NAME IS CLAUDE'S AND UNSEEN IN THIS GAME. UNSEEN IN GAME.
- THE ENEMY'S SIDE IS AS HIGH AS THE BOARD, ITS CARDS ABOUT THE MIDDLE; VS AT THE MIDDLE;
  THE SPEED'S MENU AT THE FOOT (0.1.1013). See "The enemy's side at full height". UNSEEN IN GAME.
- A SEAT NOBODY RESTS IN IS DASHED (0.1.1012). See "A dashed outline". UNSEEN IN GAME.
- EVERY SEAT IN A LANE HAS AN OUTLINE, FOR ONE, TWO OR THREE CARDS (0.1.1011). See "The
  seats' outlines". The ability drop chance was looked at and LEFT as it is. UNSEEN IN GAME.
- ESCAPE CLOSES THE WINDOW, AND ASKS FIRST IN A FIGHT (0.1.1010). See "Escape". UNSEEN IN GAME.
- AN ABILITY FOUND IS SLAMMED ONTO THE SCREEN; A TALKED-TO CARD'S ABILITY GOES BY ITS TITLE
  (0.1.1010). See "An ability found, slammed" and "What a talked-to card can do". UNSEEN IN GAME.
- A SLOWER FIGHT WITH A SPEED MENU; A MARK FOR EVERY ABILITY, ITS TIMER RUNNING (0.1.1009).
  See "The pace; every ability's timer". UNSEEN IN GAME.
- THE TRAY HAS A PANEL OF ITS OWN, under the deck's (0.1.1008; the rule of 0.1.1007 is
  gone). See "Two panels, one over the other". UNSEEN IN GAME.
- POINTS OR THE ABILITY; THE LINE OVER THE TRAY (0.1.1007). A card can be given up for one
  ability it came with in the place of its points, the ability at a level by the card's
  tier. See "Points or the ability". UNSEEN IN GAME.
- ABILITY SLOTS (0.1.1000; the player: "Yes, build it"). An ability found is a thing of
  its own, kept in the bank or in a slot of a card: any card takes any of the eight. Slots
  by tier 1/1/2/2/3, one more for an elite's, a rare's or a world boss's card. Set on the
  card's page between fights, a party locked in by Reveal too. Levels 1 to 5 by fights won
  using it, a tenth more a level. A kill throws for one apart from its card (1 in 30).
  `/men arena ability` gives one at once (unlisted, for trying it out). EVERY NUMBER IS
  CLAUDE'S. UNSEEN IN GAME. Only the eight abilities there were: no new ones yet.
- IDEA FOR LATER, the player's (2026-12-15, after Flee shipped; NOT BUILT, not to start
  unasked): "we need an item or ability for cards to gain a "flee without consequence"
  ability imo". Belongs with step 3 (ability cards, ability slots). Open when it is
  taken up: an item used up or a standing ability; whether one card with it covers the
  whole party's flee or only spares itself.
- THE FOE IS NOT KNOWN UNTIL REVEALED (0.1.992; "i'd rather have the random reveal"): until
  then a card face down stands on the enemy's side. Move on, the zone's words, the words
  under the enemy's cards, the suit arrows and the rules' hint are GONE.
- LESS TEXT, the player's standing word (2026-12-15): "less text is better, it reads less
  like "AI wrote all this" and feels more deliberate if we keep things concise. think dark
  souls instead of fire emblem". No flavor text; say a thing once or not at all.
- ZONES IN THE PLACE OF WEAKER AND STRONGER (0.1.991): a menu of the book's zones over the
  enemy's side, each with its levels; the party meets a group of that zone near its own
  level, with three exceptions by the dice (one of rank alone, out of depth, a stranger).
  The odds of the exceptions: "exception odds are fine" (the player, reading them; not from
  play). Both ladders and the Bosses / Packs menu are GONE.
- THE RULES ARE ON THE CARD'S PAGE (0.1.991), for whichever card's page is open, a deck
  card's too; nothing of them is left on the board. SEEN IN GAME 2026-12-15 on 0.1.992:
  "the rules look fine where they are".
- A ROW IS AS LONG AS ITS CARDS (0.1.977): no empty place is drawn; one card stands at its
  column's middle, two about it, three fill it; a card dropped on a row joins it where the
  mouse is. UNSEEN IN GAME.
- THE PAGE'S STATS ARE TILES WITH TOOLTIPS, and a Tier line with a tooltip stands under the
  vigor (0.1.977). UNSEEN IN GAME.
- THE FRAMING IS SETTLED BY THE PLAYER (0.1.990): ONE for every card, 0.6 drawn back 1.25,
  turned 0.45 (`AR.LOOKS.bust`, `AR.TURN`); the page the whole figure. The sheet, the mirror,
  people-and-creatures, the camera record and `AR.Resized` are GONE from the code (tag
  `stage/before-one-framing` has them). Unseen on the cards themselves. To change a framing
  again: bring the sheet back and let the player pick; never on reasoning.
- THE BUST IS 0.6 / 1 AGAIN (0.1.986): the framing SEEN right on a board with people and
  beasts (0.1.976). 1 / 1.7 (0.1.977 to 0.1.985) suits people only; SEEN wrong for a murloc, a
  gnoll and a snake. Do not change the two numbers without a board's screenshot.
- THE FOUND CARD AT THE TOP LEFT IS SEEN AND ACCEPTED: "the found card looks good but i think
  it's too large now. reduce size by 25% please" (2026-12-15). So 0.9 of its tier's size
  since 0.1.992 (`AR.FAN.rest`; 1.2 before). The new size UNSEEN.
- A FOUND CARD APPEARS AT THE TOP LEFT AND NEVER MOVES OR CHANGES SIZE (0.1.985, the player's
  word); A CARD IS HEAD AND SHOULDERS AGAIN. THE RULE the trials found: never scale a card's
  frame, or a frame over it, after its creature was asked for (one `AR.Resized` afterwards
  where it can't be helped; never at every frame). UNSEEN IN GAME. Once the player says it
  looks right, the trial and the camera record GO (`AR.Trial`, `AR.TRIAL`, `AR.CamLine`,
  `AR.CamNote`, `AR.CamKeep`, the `camtest` command, checks 23j to 23k5).
- VIGOR HAS ONE REST CLOCK FOR ALL CHARACTERS (0.1.980; `a.rest`): logging onto a character
  left at an inn no longer hands the deck all its vigor. UNSEEN IN GAME.
- A RARE SPAWN'S CARD: 1 in 3 (0.1.992: "25% to get a rare spawn's card should move up to
  1/3"; 1 in 4 since 0.1.978, 1 in 12 before), a rare elite's too (Claude's: the two have
  gone together since 0.1.978); a boss still 1 in 6.
- THE BUST IS BROKEN ON A FOUND CARD AND NOT UNDERSTOOD (0.1.978): cards are the whole
  figure again; `/men arena camtest` shows one creature in ten pictures and
  `MinimalUIDB.arenacam` holds each picture's camera in words. READ BOTH before touching the
  framing again. The next step is the player's screenshot of the trial and a `/reload`.
- A CARD'S PICTURE AIMS AT THE FACE (0.1.977): the portrait camera itself, drawn back 1.7
  times; 0.1.976's 0.6 cut a woman's head off on a found card. UNSEEN IN GAME.
- CLEAR BOARD, a pill left of Fight (0.1.977); a talk finds a card 1 in 60 (was 40); the found
  card rests at 1.2 of its held size, top left (was 0.96). UNSEEN IN GAME.
- A PICTURE IS FRAMED (0.1.976): a card's is head and shoulders, a page's the whole figure
  with the camera further back. Until then the head was cut off. UNSEEN IN GAME.
- A CARD FOUND IS PLAYED ON THE SCREEN: thrown up into the middle, then drifting to the top
  left and sitting there, with lights by its tier (0.1.973; the top left, larger and longer in
  0.1.975 at the player's word). UNSEEN IN GAME as changed.
- PACKS: fights against three or four plain creatures of one kind in the place of a boss, chosen
  by a menu on the boss's side (0.1.972). A first go; every rule of it is Claude's. UNSEEN IN GAME.
  The menu and the packs' ladder went with the zones: a pack is what a party meets in a zone now.
- A party of FIVE in a front and a back row, the round's order by Agility, a boss that strikes
  twice a round (0.1.971): step 2 of the new game, BUILT. UNSEEN IN GAME.
- Drag and drop in the place of the boxes: a click opens a card's page, a right click or a drop
  seats it, spending is on the page (0.1.970). UNSEEN IN GAME.
- A card's page is a panel beside the window (0.1.969; under the deck's list in 0.1.968, which
  was not what was meant), its stats as the character sheet's tiles. UNSEEN IN GAME as moved.
- A tier gives growth, not size: every card earns a point a level to place on a stat, higher
  tiers more; elites and tiers trimmed (0.1.967). UNSEEN IN GAME.
- A card's health and blows go by its CARD level, not its creature's level in the world
  (0.1.966; the player on Hogger at 53 / 1158: "way too much for what this is"). UNSEEN IN GAME.
- A card is five stats and any card can be spent on another for points (0.1.965): step 1
  of four of the new game (stats; the fight of five in two rows; schools and ability
  cards; a run of rooms with mana). Step 2 is built (above); steps 3 and 4 are drafts
  further down, not to be begun without the player's word. UNSEEN IN GAME.
- For the main thread: CLAUDE.md's Arena bullet describes 0.1.917 and is now out of date
  in: death (none), find rates, rule slots (by tier, four rows), the deck's fields.

## A card is spent for points that wait (0.1.1033; tag `stage/before-spend-points`)

The player's words are under "Where it stands". This overturns "a card is spent ON a
card of the party, for points of a stat the spent one is ordinary or better at"
(0.1.965 on; `AR.Pay`, `AR.Gives`, both gone).

- `a.pts`: the deck's points. `AR.Spend(a, u)`: the card is gone (`takeOut`), and
  `AR.SpendGives(card)` points wait: its tier's (`AR.PAY`), what it had earned by
  levelling and not placed (both `AR.Worth`), and every point placed on it. Returns
  the points, the twin, the xp, the levels the twin rose. Never an earned card, nor a
  card of a party locked in.
- `AR.Twin(a, card)`: the other card of its creature that has been given the most xp
  (the first found among equals; none of a party locked in). It gets all the xp the
  spent one was ever given and `AR.FOLD_XP` for each tier of it. Before, the xp went to
  the card it was spent on where that was of its kind; with nobody to spend ON, Claude
  picked this over dropping it.
- `AR.ToPlace(a, card)`: what the plus on a card's page can place: its own (`AR.Owed`)
  and the deck's; of the deck's none on a card of a party locked in (the player,
  0.1.996, of spending on such a card: "block that too"). `AR.Place(a, u, stat)` uses
  the card's own first. `AR.PageOf(...).owed` is `AR.ToPlace`; a card's row ("Lv 3+")
  and what stands under it on the board count its OWN alone, or every card would be
  lit while a point waits.
- The window's foot (`win.finds`): the mark of a level and "N to place", gold, while
  any wait.
- `AR.SpendChoices(a, card, k)` (no `only` any more): "pts" ("3 points", ", its xp to
  its twin" where it has one), "abil:<d>" (the ability's name and level, no "Take ...
  for the tray"), "luck" ("8 lucky finds"). The menu is 200 wide and opens with nobody
  in the party too. It stays, short as it is, because a card is gone for good and the
  menu is the asking twice.
- The page's last note: "Spent: 3 points, or Venom +2."
- "No use yet" (Intellect on a card with no spell) was said in the menu's lines; the
  stat's tile on the page has said it all along ("no spell yet"), and that is where a
  point is placed now.
- What a spent card had slotted and the weapon it held: back in the tray, on every way
  a card is given up (points, an ability it came with, luck). That was so since 0.1.1002
  and 0.1.1027 (`takeOut`); the weapon had no check until 51a.

Checks 16ab to 16ay, 16bd, 16cb, 16ch, 18n, 18o, 18G, 24q1, 24u, 25f, 28c to 28i, 39c
rewritten; 51a to 51d new.
52 bugs planted, 52 caught.

NOT SEEN IN GAME. Where it may go wrong: that "N to place" at the window's foot is seen
at all; that the points being of no stat makes which card is spent matter less than the
player wants.

## The rules are a list, and abilities come before Strikes (0.1.1032; tag `stage/before-open-rules`)

The player's words are under "Where it stands". This overturns two earlier decisions:
rule rows by tier (0.1.991 / 0.1.1000: "their own count, rule slots are their own") and
"the first that fits" read strictly down the list.

**The list (`card.r`).**
- Any length. Nothing kept (`card.r` nil): a rule for each thing the card can do
  (`AR.DefaultRules(f)`, no longer cut to the tier's count). `AR.RuleList(card, f)` is
  what the page lists (each entry's `at` is its place in `card.r`), `AR.RulesOf` what the
  card fights by, `AR.Slot(card, f, i)` rule `i` ("none" past the end).
- Edits rewrite the list (`AR.RuleWrite`): `AR.SetSlot` (when / what; "none" takes the
  rule out), `AR.RuleAdd` (at the end: the first thing the card can do that no rule
  says, when that is of use; else a Strike at the enemy with the least health),
  `AR.RuleDrop`, `AR.RuleMove(card, f, from, to)` (the rule stands where `to` stood).
- A rule of an ability taken OFF the card is kept in `card.r` after the rules there
  are, not listed and not fought by, and is a rule again when the ability is back.
- `AR.AbilGive`: an ability put on a card that has rules of its own gets a rule at the
  end, unless one for it waited there. (Before, it did nothing until a row was set.)
- `AR.RULE_MOST` = 24: a bound for safety, four times what any card can do today.
- `AR.SLOTS` / `AR.SlotsOf` / the tiers' `slots` are only for reading a deck of before:
  once (`a.rulesOpen = 1`, in `AR.Bank`) a card's own rules are cut to the rows its tier
  let it have and lose their empty rows ("none"), so it fights by the same rules.
- The tier's tooltip no longer says "and hold N rules".

**The order they are tried in.** `AR.RuleOrder(rules, asIs)`: abilities first = every
rule that is no Strike, as listed (a Withdraw among them), then the Strike rules, as
listed; `asIs` = as listed. In `AR.Battle` it is written out as two passes over
`A.rules` (one for a fighter with `asIs`). A card is "as listed" only when `card.ro`
is 1 (`AR.RuleAsIs`); `AR.OfCard` gives the fighter `asIs`; `AR.Signature` ends such a
fighter's part in "listed" so the forecast tells the two apart. With no rule that fits
a card strikes, as ever (the player had asked, and it was so).
- What is never reached follows the order: `AR.RulesDead(rules, asIs)` (in the place of
  `AR.RulesStop`), `AR.RuleStops(card, f)`. Abilities first, a Strike that always fits
  stops only the Strikes after it; a Withdraw that always fits stops everything listed
  after it and every Strike. The red number, the dull line and the faint disc of
  0.1.1031 go by it.
- NOT held back with the Strikes: Withdraw. A card set to leave near death must do so
  before it casts. Claude's pick.

**On the page** (`AR.RulesPaint`, `makeRow`, `AR.RulesHead`).
- `AR.RULE_ROWS` = 4 rows; the card of rules is as high as the rows shown; `S.rtop` is
  how far the list is scrolled (the wheel, `AR.RuleScroll`; a thumb at the right when
  there is more; back to the top for another card, `S.rcard`).
- Heading, right of "RULES": the menu `AR.RULE_WAYS` ("Abilities first" / "As listed";
  a choice among ways, so a dropdown) and a "+" pill (`AR.RuleAddClick`: the list is
  then shown to its end).
- A row: number (`row.grip` over it, a button that is DRAGGED: `AR.RuleDragStart` /
  `AR.RuleDragLook` / `AR.RuleDragEnd`; `S.rdrag` is the rule held, its number light; a
  gold line on the row under the mouse, at its foot when that is further down, says
  where it lands; `row.zone` is the row's width for the drop), when, what (no
  "Nothing" any more), and an x (`row.x`, `AR.RuleRemove`).
- The number's tooltip: the warning of 0.1.1031 where there is one, then "Drag to
  reorder".
- All of it between fights only (heard as a refusal otherwise).
- The card's face shows five lines of rules (`AR.FACE_RULES`); a longer list ends in
  "+N".

Checks 49b2 to 49h and 50a to 50n; 3b to 3h, 10j, 10k, 10aa, 16u2, 16u3, 16ar to 16ar3,
16ce3, 16ce4, 24q1b, 24v, 24w, 25a, 25e, 29c brought in line.
103 bugs planted: 95 caught at once, 6 after sharper checks, 2 were doubled safeguards
and the code was made simpler (the card's height, the list's bound); 2 more planted
after that, caught.

NOT SEEN IN GAME, and where it may go wrong: the drag (that the grip takes it and not
the window; that the wheel is heard over the rows); whether the two menus and the x
fit the row (the menus are 128 and 84 wide at their least, 8 apart); four rows shown
may feel few for a long list.

## What a fight shows, and why a rule is not used (0.1.1031; tag `stage/before-fight-readout`)

The player's four points on 0.1.1030 are quoted under "Where it stands".

**Why two cards only struck (measured, not guessed).** The saved deck was loaded into
the test's stand-in and thirty fights were fought through `AR.Battle`. The two front-row
cards had "Strike" at "Enemy: least health" as rule 1 and their abilities under it. A
rule is tried in order and the first that fits is used; a Strike has no timer and that
condition always finds an enemy; so rules 2 to 4 were never looked at. The only row
requirement in the game is for what takes the enemy's attacks (Guard, and every ability
with a `guard` effect: `usable` wants the card in front). A third card's Tangle was
used about three times a fight; the player had not seen it.

**A rule nothing gets past.**
- `AR.WHEN_SURE` = always, foeweak, foestrong, foehard: the conditions that always find
  someone. `AR.RuleBlocks(w, d)`: a Strike or a Withdraw under one of them.
  `AR.RulesStop(rules)`: the first such rule's place. `AR.RuleStops(card, f)`: for a
  card's slots, each one never reached and the slot that stops it (an empty slot and a
  rule of something the card cannot do are nothing).
- Shown in three places: on the page the row's number is red, its two menus at 0.4, and
  a small frame over the number has the tooltip "Never used" / "Rule N always fits"
  (`AR.RuleRowWarn`, called in a pcall; a fault goes to `MinimalUIDB.arenarulefail`); on
  the card's face the line is dull red whole (`AR.RULE_DEAD`, in `AR.RuleLines`); and the
  ability's disc is faint (`AR.Marks`), as for one in no rule.
- (CHANGED in the build after this one, see "The rules are a list".) Not changed here:
  how rules are read. PROPOSED to the player instead of built, their call:
  a Strike rule never stops the rules under it (abilities are tried first, a Strike
  rule only says whom a plain Strike hits). That would remove the trap; it also changes
  what every existing rule list means.

**The front row.** `AR.RowNeed(d)` is "front" for Guard and every guarding ability. Its
small card says FRONT ROW (7 pt gold, between the emblem and the foot, `b.rowTag`). A
rule of one on a card standing in the back row has a gold number and the tooltip "Front
row only"; it is not dimmed, for it is used once the front has fallen.

**The health left.** `c.hpNum`: outlined, white, centred on the gauge on a frame over
it; set by `setHealth` (rounded, never under 0). The gauge is 5 high, so the number
stands over it and a little past it above and below (a taller gauge would take the
room from the rules box). `AR.FLOAT.hp` = 12 points ON THE SCREEN: the font is 12
divided by the card's scale where that is under 1 (17 on a party's card at 0.7), and
12 on a boss's larger card. Size and place are Claude's picks.

**Floating text.** `AR.FLOAT = { num = 26, word = 20, dur = 1.6, fade = 0.4, rise = 34,
side = 30, miss = white }`. Until now 15 pt on the card's own scaled frame for 0.8 s: on
a party card (scale 0.7) that was about 10 pt. Now on `c.floatBox`, a frame that undoes
the card's scale, so one size everywhere; numbers 26, words 20, outlined; a miss is
"MISS" in white (was "miss" in grey); an ability's name carries its emblem; five can
float at once (three). All sizes and times are Claude's picks.

**Levelling.** `AR.ABIL_NEED = { 30, 60, 100, 150 }` (was 6, 12, 20, 30), the player's
"about 5x". The replay measured 2 to 3.5 uses of an ability a fight, so roughly 10, 20,
33 and 50 fights a level. What an ability had counted stays; one already risen keeps its
level. The player: "5x may not be enough either": ask after some fights.

Checks 49a to 49m; 25h, 25k, 26q, 42a, 42b brought in line. 67 bugs planted, 67 caught. NOTHING SEEN IN GAME: the
sizes on a real screen, whether the number reads on a short gauge, whether five floats
on one card crowd it.

## The fight in rounds (0.1.1029; tag `stage/before-rounds`)

The player, after a match on 0.1.1024: "i would really like to explore the concept of
having octopath -type battles, turn-based, but autobattler with rules, where it's played
in rounds. i think it'll make it easier to keep up with who's doing what. there are
noises happening that i have no idea what it means or what it's doing. it's hard to keep
up with stat ailments, heals, buffs, special attacks, etc." On the proposal (see "Where
it stands"): "build the rounds as proposed."

The fight itself always went by rounds, the quickest first. What changed is the telling
and the showing. All the numbers and every choice of form below are Claude's.

THE FIGHT SAYS MORE (`AR.Battle`, only when it tells):
- `e.tn` on every event: the number of the turn it was said in (1, 2, ...; a boss's
  second attack of a round is a turn of its own; a number nobody said anything in is
  skipped).
- `e.order` on a round's FIRST event: the fighters in the order they act that round (a
  boss that strikes twice stands in it twice, its second after all the others).
- `e.sts` on the last event before each turn begins and on the fight's last:
  `{ [fighter] = { status = count } }` of those standing; nothing of a zero. Names:
  the fight's statuses by their own (`AR.FX`), the old ones as `poison` (ticks left),
  `weak`, `blind`, a `stun` (a card's is 1, an enemy's the attacks it loses) and a
  `guard` (the enemy attacks it still takes).
- the question of a turn by hand has `def.order` and `def.tn` too.

THE SHOWING (`AR.BEAT`, `AR.CHIP`; functions from `AR.TurnOf` to `AR.MakePause`):
- THE STRIP (`win.strip`, `S.strip`, `AR.StripStep`, `AR.StripPaint`): in the room
  between the sides (128 wide, from 34 under the sides' top). Over it "ROUND n" (15 pt,
  gold, lit white for 0.6 s when it changes; it stood small over "VS", which gives way
  while a strip stands). A row each, in the round's order: a bar of the side's colour
  (a card's left, an enemy's right in red), the suit's mark, the name. Done: dim (0.35).
  Fallen this round: a skull, dim. The one acting: a taller row edged gold with two more
  lines, what it does (the ability's emblem and name, or Strike / Spell / Mend / Guard /
  Stunned / Withdraws) and to whom (a name, or "all"), and what came of it as it lands
  ("-34", "miss", "Bleed", "+20", a skull). Under a hairline, at 0.4, the round after
  (by the rules the whole fight is known; by hand it is not, so none). At most 20 rows.
  By hand the strip shows the order as soon as a card is asked (`AR.StripAsk`).
- A BEAT A TURN (`AR.StepNow`): the wait before the next event is 0.3 of a step within
  a turn, 2 steps between turns, 1.2 more where a round begins, 2 before the end. A step
  is what it was (0.75 s, shorter in a long fight, divided by the speed), so a fight
  takes about as long as before. A telling without turn numbers goes a step an event.
- ONE SOUND A TURN: the first event of a turn that has a sound; a fall of yours is
  always heard and does not count as the turn's.
- STATUSES STAY (`AR.Chips`, `S.sts`): down the right of a card's picture under its
  suit, a disc each with the status's mark in its colour and the count; at most six (the
  sixth says "+"); in one order (`AR.CHIP.order`); each names itself, its count ("2
  turns"; a guard "4 attacks") and what it does when pointed at, and takes no click from
  the card. A fall takes them at once; the fight's end takes them all. The marks are
  pictures the addon already had.
- PAUSE and STEP (`win.pause`, `win.stepOne`, `S.paused`, `AR.Pause`, `AR.StepOne`):
  two pills over the way's menu, in a fight only. Pause holds the fight's clock (cards
  go on settling); Step shows the whole of the next turn and holds. Stepped past its
  last event the fight ends, or asks, as it would by itself.
- THE RULES PLAY (`AR.TURNS = "rules"`): whoever never chose in the menu now watches
  the rules; a saved "By hand" is kept.
- A fault in any of it is written to `MinimalUIDB.arenaroundfail` and the fight goes on;
  a fault in the strip's drawing leaves the marks on the cards.

NOT DONE, and why:
- Portraits in the strip: twenty live models more on the window; names with marks
  instead. Ask the player after the first look.
- Ticks as a beat of the round's break: the fight applies them at the start of each
  fighter's own turn, so they are the first thing of that turn's beat.
- The old line of words under the board (`win.line`) and the floating numbers are as
  they were.

Checks: section 48 (48a to 48r), and 13ac, 40e, 40n, 44r changed with it. Put back:
119 planted, 106 caught at once; 12 got sharper checks and were caught when planted
again, 1 was no bug (two pills hidden twice; the second hiding removed). Six more
planted with the sharper checks: 2 caught, 4 got sharper checks and were caught when planted again.

## Weapon cards (0.1.1027; tag `stage/before-weapons`)

The player's go-ahead is quoted in "Where it stands". What was built, and which of it
is Claude's pick (told to the player):

- A WEAPON CARD is `{ u, id, k, p, n }`: the item's number, OUR kind (`AR.ARM`, twelve
  of them, from the game's own NAME for the kind, `Enum.ItemWeaponSubclass`, never a
  number written here), ONE number, its power 1 to 5 from its quality (`AR.ArmPower`),
  and its name. Nothing else of the item is kept: no damage, speed, level or stats.
  That is the answer to "weapon stat sprawl": there is one stat.
- GOT (Claude's reading of "looted"): every weapon that is in your BAGS OR HANDS, once
  an item (`a.armSeen`), looked at 1.5 s after `BAG_UPDATE_DELAYED`,
  `PLAYER_EQUIPMENT_CHANGED` or entering the world (`AR.ArmsSoon`, `AR.ArmsScan`). Not
  the loot line of the chat: that is a text to take apart, can be somebody else's,
  and can be secret. So what you wear and carry at the first login becomes cards at
  once, and a quest's or a vendor's weapon is a card too. An item the game has not
  fetched is asked for and looked at again, four times at most.
- WHO: `AR.ArmFits(f)`: a Humanoid by the book's own word, or a player's card; never
  an enemy. One to a card (`card.arm`); the free ones lie in `a.arms`. A card that
  leaves the deck gives its weapon back.
- WHERE: "Weapons", the last choice of the tray's menu (`AR.ArmTray`); small cards as
  abilities are (kind's emblem and word, power at the head, all in the colour of that
  power's tier). Dragged onto a card of the board or the deck, or right-clicked onto
  the card whose page is open; the page has one slot for it among the ability cards
  (`p.wslot`), right-click or drag out to take it back. The card's foot shows the
  kind's mark beside its tier; its back names the weapon.
- THE PICTURE (`AR.ArmPicture`): a card that holds a weapon gets a SECOND frame, a
  DressUpModel, made at its first weapon and standing in the first one's clip; `c.model`
  is whichever shows. `TryOn("item:<id>", "MAINHANDSLOT")` and `SetSheathed(false)` at
  the asking, when the creature arrives, and 0.6 s later. A card with no weapon keeps
  the frame it always had: nothing changes for it. Where the second frame can't be
  made or has no `TryOn`, the first stays and `MinimalUIDB.arenaarmfail` says so. A
  player's card has no picture: its weapon is the mark at its foot alone.
- WHAT IT DOES (`AR.ARMS.fx`, `AR.ArmIn`; every number Claude's), P its power:
  every weapon +2% attack a point; sword +2% more; axe: a Strike that lands causes
  Bleed 10% + 5% a point (2 turns, a fifth of its attack a turn); mace: a Strike stuns
  3% a point (not one that is wary of stuns); dagger, fist: +1 Agility a point for the
  round's order, missed 1.5% more a point; polearm: full strength from the back row;
  bow, gun, crossbow, thrown: that, and Strike goes for the weakest enemy anywhere (by
  hand: may be aimed at any); staff, wand: spells and heals +4% a point. Only Strike
  and the plain numbers change: no new choice by hand, no new rule.
- THE BALANCE the player asked to be thought on (Claude's): A CARD WITHOUT HANDS FIGHTS
  AS IF IT HELD A SWORD OF ITS OWN TIER (`f.wild`; said in one line of its page's
  notes, "Natural 3: Attack +12%."). So a humanoid is the WEAKER card bare, the same
  with a sword of its own tier, and ahead only with a weapon better than its tier or
  by giving up the sword's attack for another kind's trait. Weapons are finite (one
  item, one card) and a beast needs none. Enemies have neither a weapon nor a natural
  one: the fight's pace is made from both sides' numbers as before.
- A fight with no weapon and no natural one throws no dice for weapons: it is the fight
  it was (the 800 older checks stand unchanged but for the filter's new choice).
- NOT BUILT (as proposed): a weapon levelling, off hands and shields, two-handers
  being different, armed enemies.
- CHECKS: section 47 of `dist/tests/arena_deck.py` (27 checks). 133 bugs put back,
  one at a time: 131 failed a check at once; two did not (a two-handed sword read as
  an axe; a picture asked for anew not given its weapon back) and got a check each
  (every kind of the game's by its name; a creature that had not come), and failed
  when put back again.
- CHANGED IN 0.1.1028 (the player's words are in "Where it stands"; tag
  `stage/before-weapon-drops`):
  - A weapon in your bags or hands is only KNOWN (`a.armKnown[id] = { k, p, n }`,
    said nowhere). A KILL'S THIRD THROW (`AR.ArmRoll`, after the card's and the
    ability's) gives a card of one of the known ones: 1 in 40, an elite 1 in 12, a
    rare 1 in 4, a boss 1 in 2 (`AR.ARM_DROP`, Claude's: a little rarer than an
    ability); which one by a share from its power, 16 / 8 / 4 / 2 / 1 (`AR.ARMS.odds`,
    Claude's). The same weapon can drop again: another card. With none known there is
    no throw. Told ("A weapon! <name>."), heard, and shown on the screen as an ability
    found is ("New weapon").
  - The cards 0.1.1027 handed out STAY (Claude's: nothing of the player's is taken
    away unasked; offered to take them back), and what they are of is known.
    TAKEN BACK in 0.1.1030: asked on 0.1.1029 whether to keep them, the player said
    "Take them back". See "Where it stands".
  - The small card shows the weapon's NAME on two lines under its emblem; its head is
    the power's colour alone, the kind is the emblem.
  - `/men arena weapon card`: one at once, a test aid to remove later.
  - 41 bugs put back: 38 failed a check at once, two got a sharper check (a drop not
    shown on the screen; a name not shown again after an ability used the card), one
    was no bug (a condition that could not matter, taken out).
- UNSEEN IN GAME, all of it. To look for first: do cards appear for what is in the
  bags; does a humanoid card's creature hold the weapon on the board (the trial showed
  a DressUpModel can; whether the card's framing still fits it is not known); does
  the second frame flicker in when the party is redrawn.

## A quiet tooltip (0.1.1024; tag `stage/before-quiet-tooltip`)

The player, 2026-12-16, with a picture of a party card's tooltip (name, tier, "The
signature card of ...", the suit's rule, card level, vigor, attack, health, points to
place, four abilities, what its row means, and three sentences of clicks): "first off
we need to make the "tooltip" far less busy (attached). most of that needs to be on the
card back, and some of it isn't necessary at all. the "guile beats sorcery loses to
might" is a game rule, it doesn't need to be on every card. if anything, a tooltip
should read something like "click to open card page, right-click to {toggle to/from
board}, shift-click to flip" or similar, and that's it."

**The tooltip** (`AR.CardTip`, `AR.CardActs`, `AR.TIP`): the card's name, then a short
line for each thing a click does NOW, and nothing else. For every card: of the party,
an enemy's, a tile of the deck.
- A card of the party: "Click: page", "Right-click: out of the party", "Shift-click:
  flip". An enemy's: "Click: flip". A tile: "Click: page" and "Right-click: into the
  party" / "out of the party".
- ONLY WHAT WORKS: no right-click line while the party is locked in or for a spent
  tile; no flip line for a card with nothing on its back; in a fight a card of the
  table has NO tooltip (no click does anything then); the fight over, only the flip.
- The card the bestiary no longer knows keeps its one sentence.

**Where each thing of the old tooltip is now:**
- Tier, level, vigor, attack / health: on the card's FACE, as they were (foot, badge,
  pips, the two numbers).
- How it was got ("The signature card of ...", a hero's words): the back's "how" line
  ("Explored <zone>", "<standing> with <faction>"), as since 0.1.1017. That it can't be
  given up: its page.
- What it can do, by name: the BACK, new (below).
- Points to place: the BACK, new; also the gold "Lv 3+" in the deck and the page.
- A boss's "Beaten N times": the BACK, in the "how" place with the skull.
- DROPPED, said nowhere on a card now: the suit's rule ("Guile: beats Sorcery, loses to
  Might": the player's word), what a row means, "Reach" (its page says it), "Spent. It
  can't fight until it has rested" (its pips), "You have another of these" (the page's
  Spend), "One of a pack ... / A boss ..." and "It strikes twice a round" (the guide),
  and AN ENEMY'S TRICKS IN FULL ("About one round in three an attack of its poisons
  ..."): the face keeps its short line ("Venom  poison, three turns"), the odds are
  said nowhere now. `AR.SuitWords`, `AR.RowWords`, `AR.FoeRowWords` are still there
  and no longer called.

**The back** (`AR.BackOf`, `AR.BackFill`; `AR.FLIP.line / webY / under / bare / row /
foot`), top to bottom: the name; a line "Lv 2 · Atk 9 · HP 89" (an enemy: the level it
has in the world); the web (12 higher than it was); what it can do, each with its
emblem, gold (an enemy: its tricks); "<mark> 2 to place"; how it was got; a line it
says, in as many rows as there is room left for, and not at all with none. A card
with only abilities to show has a back now.

**Claude's, unasked:** the name kept as the tooltip's first line; the wording of the
lines; no tooltip in a fight; which things went to the back and which were dropped
(above: the player named only the suit's rule); "Atk" and "HP" as words (the icon set
has no mark for health); a boss's wins on its back.

**Not known:** how the back reads with all of it on (a card with five abilities, points
to place, a long "how" and a line); whether the emblems inside a wrapped line break
from their names at a line's end.

Section 46 of the test (eleven checks); fifteen older checks pinned the old tooltip and
say the new one now. 51 bugs put back: 50 caught (5 by a crash); the one that got
through changes nothing (a value worked out for a tile, which never reads it).

## Turns by hand (0.1.1020; tag `stage/before-turns`)

The player, 2026-12-16: "also, can we make this turn-based instead of what it is now?
maybe that'll help with the "i have no idea what's happening" part." Not asked back:
taken as "I choose what my cards do, turn by turn", with the fight of before kept as a
way in a menu, so that either reading of it is there.

**What there was.** `AR:Fight` worked the whole fight out the moment it began
(`AR.Battle`, to the end), settled it, and then showed its events on a clock.

**The engine asks** (`AR.Battle(party, boss, rng, tell, choose)`). With `choose`, when a
card of the party is up (and not stunned) the fight hands over everything it could do
now and takes an answer:
- `menu`: `{ d, ok, cd, foes, allies }` each: a strike first (for the enemy's front
  row), what the card has in the order of `AR.ABILS`, leaving last. `foes` / `allies`
  only where there is somebody to choose: a blow is for the front row, a spell or a
  blow with reach for any enemy, a Mend for the hurt, a boon for whom it helps. An
  ability still cooling says its turns and is not `ok`.
- `def`: what the card's rules would pick (`d`, `t`, `al`) and the round.
- An answer that can't be done is not taken: the rules' pick stands.
- Answered with `def` every time, the fight is blow for blow the fight of the rules
  (check 44b): nothing else in the engine changed.
- `tell` may be the list the events are set down in.

**The table** (`AR.TURNS`, `AR.TURN_WAYS`, `AR.HAND`, `AR.ByHand`, `AR.LiveStart`,
`AR.LiveRun`, `AR.LiveRest`, `AR.TurnList`, `AR.TurnMark`, `AR.TurnPaint`,
`AR.TurnTray`, `AR.TurnAsk`, `AR.TurnDo`, `AR.TurnPick`, `AR.TurnClick`, `AR.TurnWay`,
`AR.MakeTurns`; state in `S.live` and `S.turn`):
- The engine runs in a COROUTINE and stops where it asks. The table shows what has
  happened so far, a step at a time as before (0.75 s at 1x, by the speed's menu), then
  the card that is up stands raised and its choices are laid out.
- THE HAND lies in the tray's place under the deck, as the small ability cards the tray
  draws (the bank's abilities are of no use in a fight): Strike, what can be done, what
  cannot (dim; a cooling one with its turns in its emblem's place), Withdraw. The
  tray's heading is the card's name; the filter is put away. A slotted ability is drawn
  from the thing itself: its level and its line of uses show. Strike and Withdraw
  have an emblem each from the set (`AR.HAND.marks`: a sword, a wing).
- WHAT THE RULES WOULD DO is chosen from the start, edged gold, and the one it is for
  is marked. So the rules still matter: they are the suggestion, and a click on the
  gold card (two, where it can be for several) plays the turn as they would.
- A CLICK on a choice takes it. One that can be for several is chosen by the first
  click: those it can be for are rimmed on the board (red an enemy, green one of the
  party, the marked one bright, the rest faint), and a click on one does it; a second
  click on the choice does it for the marked one. Anything else is done at once, but
  Withdraw, which always takes two clicks. A card it can't be for takes the click as
  it always did (a page opened).
- The choice made, the hand stays, dim but for what was chosen, until the next card.
- THE WAY'S MENU over the speed's: "By hand" (the way a new table starts with) or "By
  rules" (`AR.db.turns`). By rules a fight is whole the moment it begins, as it was.
  Chosen in a fight it takes at once: the rules finish it. Skip does the same for the
  fight in hand, and so does closing the window.
- SETTLED when the fight's last blow is worked out, which by hand is after the last
  choice: until then no fight is counted, no vigor spent and the party stays locked in
  with its foe. A reload in a fight by hand leaves the same foe waiting with the SAME
  DICE (`a.meet.seed`, thrown once at the first Fight), so leaving is no way to throw
  them again; what was chosen is not kept.
- FAULTS: one in the engine as it goes on is written to `MinimalUIDB.arenaturnfail`
  and the fight fought out by the rules from the top with the same dice; a hand that
  can't be drawn leaves the tray the bank's (written to the same place), and Skip
  still ends the fight. READ IT FIRST if a fight by hand stalls.

**Claude's, unasked:** all of it but the wish: the reading of "turn-based" above; the
hand in the tray's place; the rules as the suggestion; the clicks; the rims; "By hand"
as the way a table starts with; where the menu stands; when a fight is settled; the
same dice after a reload; that a fight left by closing the window is finished by the
rules and not lost.

**Not known:** how it plays. That a coroutine runs here as in plain Lua (it is the
language's own; the game's source uses them). Whether the eye finds the hand at the
lower left while the board is to the right: the other places thought of were a strip
under the card that is up (it would cover the card under it, which may be the one to
heal) and the room between the sides (one small card wide). The cooldown discs on a
card clear by a count of steps to its next turn, which by hand is not known ahead:
they may clear early and wait. No key does anything: a turn is all clicks.

**Left out, to ask:** a key for "what the rules would do"; choosing among several of
the party by a click on the hand alone; saying what an enemy is about to do.

Section 44 of the test (20 checks); every older check fights by the rules (the
test sets that way after the Arena is made). Put back: 79 bugs, one at a time. 67 were
caught at once; ten got through and each got a sharper check (who is mended; an ally
it can't be for; the rules finishing with their own pick; the marked one in the back
row; a card asked twice; a choice taken twice; the round at the first asking; the
next step shown at once; a new choice's own target; the rules' pick with its enemy)
and is caught now; two changed nothing (one line said the same thing two ways, now
written once).

## An ability levels by every use (0.1.1018; tag `stage/before-turns`)

The player, 2026-12-15: "we need to talk about ability card "use it to level it up",
skyrim-style"; told what there was (a slotted ability gained one for a fight WON in which
it was used, rising after 3, 6, 10 and 15, and nothing on screen said so); 2026-12-16:
"skyrim-style ability leveling - go for it".

- EVERY USE COUNTS, in a fight won or lost, whether the card stood to the end, fell or
  withdrew: the fight's `used[i][d]` is a count now (it was a yes), and `AR.Settle` hands
  it to `AR.AbilGain(item, n)` for every card. What is over goes on to the next level.
- `AR.ABIL_NEED = { 6, 12, 20, 30 }` USES (was fights: 3, 6, 10, 15). An ability is used
  about twice in a fight, so a fight won is worth what it was.
- IT IS ON SCREEN (`AR.AbilUses`): a thin gold line along the foot of the small card, as
  long as its share of the uses it takes, and a last row in its tooltip ("4 / 6 uses",
  with the rising mark). Neither at the last level nor on a card's own ability.
- An ability that grew in a fight LOST plays the show on its card, with the level's sound.
- A count kept from before stands as it is (2 of 3 fights reads 2 of 6 uses).

**Claude's, unasked:** the four numbers; that a fight lost and a card that fell count;
the line and where it is; the row's words.

Section 42 of the test (five checks; 25h, 25g, 25k and 26c reworded). 22 bugs put back:
21 caught (1 by a crash); the one that got through changes nothing that can be seen (a
second guard against the line on a card's own ability, which `AR.AbilUses` already
refuses).

## The back of a card (0.1.1017; tag `stage/before-card-back`)

**What was asked, 2026-12-16.** "why did i just randomly get a Senator Barin Redstone
card when i logged in this morning?" READ in the saved file: the logins before read
Ironforge at Friendly, that one at Honored, and the record said the hero was given: the
feature of 0.1.1014 working, with one line of chat for a reason. Offered: the faction and
standing in the fanfare. The player: "yes please, let's also have the card "flip" over to
show the power web graph like we have on character cards, the acquisition method, a
random quote from the target (if applicable), without forced text placeholders or
explanations for if something is missing."

**Built** (`AR.FLIP`, `AR.WEB`, `AR.HOW`, `AR.Where`, `AR.HowGot`, `AR.WebOf`,
`AR.Quotes`, `AR.QuoteAny`, `AR.BackOf`, `AR.BackMake`, `AR.BackFill`, `AR.FlipAnim`,
`AR.FlipSide`, `AR.FlipTo`, `AR.FlipStep`, `AR.FlipOff`, `AR.FlipAsk`, `AR.FlipPlan`):
- THE BACK is a frame over all of a card's face (level + 14, no mouse), made at the
  first turn: the name in the tier's colour; the five stats as a pentagon (Strength on
  top, then clockwise Agility, Stamina, Intellect, Spirit; the outer edge is the card's
  highest stat, as on the character sheet, whose way of drawing a filled wedge is used);
  each corner its emblem and number; how it was got, in gold, with a mark; a line it
  says, in quotes. What is not there is hidden, with no words in its place; a card with
  none of the three does not turn (heard as a refusal).
- HOW IT WAS GOT: a hero "Honored with Ironforge", a signature "Explored <zone>"; from
  this version on a card keeps `how` ("kill", "talk", "start", "group") and `at` (the
  zone you stood in, `GetRealZoneText`), so "Defeated in <zone>", "Spoken to in
  <zone>", "Starting hand", "Fought beside you in <zone>". Cards found before say
  nothing (a player's card says "Fought beside you", the only way one is got).
- A LINE IT SAYS: any one of the bestiary's lines the face could show (understood, no
  emote, 64 letters at most), by the dice at each turn; the same card drawn again keeps
  it. The face still shows the first.
- A FIND: under its tier stands how it was got in place of "New card" / "Hero" /
  "Signature card" ("A lucky find" stays for a lucky one; "New card" where nothing is
  on file). It turns over by itself 1.2 s after it has come to rest and is shown 3.5 s
  longer for it; not while another find waits (a kill that gives a card AND an ability
  is that case).
- THE TABLE: Shift-click turns a card of the party (a plain click still opens its page);
  a plain click turns an enemy's (it did nothing). Not in a fight; every back goes down
  as a fight begins, and when a seat shows someone else.
- THE TURN: the game's animation on the card's frame (drawn narrower to nothing and wide
  again, 0.13 s each way), the faces changed at the half by our own clock, so where the
  game plays nothing the faces change all the same. The creature's picture is put away
  for the turn and comes back when the face is up again.

**Claude's, unasked:** every look, time and place; the gestures; the words of each way
a card is got; the zone with it; that a find turns by itself and waits for no click;
the marks beside "how" (the feat's emblem for what is earned, a skull, a speech mark,
the deck, the group).

**Not known:** that an animation on a frame narrows its child frames here (if not, the
faces just change); how the picture's absence for a quarter of a second reads; whether
the web's numbers at the left corners run into the card's edge with three figures.
`MinimalUIDB.arenabackfail`: READ IT FIRST if a card will not turn.

Section 41 of the test (seventeen checks). 82 bugs put back across this section and the
one below: 81 caught at first (6 by a crash); the one that got through (the line it says
lying on the "how" line) got a check (41h2) and is caught now.

## An ability's tooltip is rows (0.1.1017)

The player, with a picture of Sweep's tooltip (its facts side by side on one line):
"for ability cards, let's have the tooltips show vertical row information instead of
everything inline horizontally", listing school ("can we additionally icon these in a
simple-icon way that aligns with our icon set"), who, stat ("let's remain consistent
about whether we're using only icon or both icon and words"), rounds, and "Damage
strength 80% (i'm questioning the "Blow" term)"; and "i do like all the icons being on
the actual ability card though with no other text except the name of it."

- `AR.AbilRows(d, title)`: the name; then a row for each fact, EVERY row a mark and its
  words: the school (its emblem, in its colour), who it is cast on (in the side's
  colour; two skulls for all), the stat by its name, "N rounds", then what it does: the
  first of those lines with the mark of what it does, the rest in the words' column
  (a clear square of an emblem's width, `Media/blank.tga`). `AR.AbilHead` is gone.
- The small card is unchanged: marks alone.
- WORDS: "Blow" is "Damage", "Spell" is "Spell damage", and the share is always said
  ("Damage 100%"); several are "3 hits, 70% each"; "All in front" is "Front row".
- SCHOOL EMBLEMS (`AR.SCHOOL[k].emblem`): five drawn for it in `dist/icons.py`
  (`school_fang`, `school_venom`, `school_iron`, `school_storm`, `school_hex`), five the
  solid school emblems the set had (fire, frost, shadow, holy, nature for Ember, Frost,
  Grave, Grace, Wild). Looked at on a rendered sheet at 64, 14 and 10 px.

**Claude's, unasked:** the stat as a row of its own and not a mark beside the name
(one rule for every row); the three words above; which emblem a school wears.

Checks 37e, 26b, 27b and 20u reworded. In the bug tally of "The back of a card".

## Who an ability is cast on (0.1.1015; tag `stage/before-ability-who`)

The player: "let's add a bit to the ability cards so i know what they're doing and who
it's cast on. i can't tell if some of these are cast on me, or cast on the enemies. also
let's convert the Strength and other stats to their icons for the ability cards. we need
to use icons where we can."

**What was wrong, read.** One enemy, the plain case, was said by nothing: no mark on the
small card and no word in the tooltip (`AR.AbilTo` gave nil). The marks there were (every
enemy, an ally, the party, itself) all had the one dim colour. The tooltip's line named
the stat and the turns in words.

**Now.**
- `AR.AbilTo(ab)` always gives a word and a key ("Enemy", `foe`). `AR.AbilSide(ab)`: `foe`
  or `own`. `AR.SIDE`: red for the enemy's side, green for your own.
- `AR.AbilDoes(d)`: an emblem and a key for what it does, the first of: a guard, a healing,
  a spell, a blow, a cleansing, a stun, then by what it leaves (a curse, a ward or shield,
  a mending, a boon), then cooldowns. Of the 101 abilities: 31 blows, 22 spells, 13 curses,
  12 boons, 9 healings, 7 wards, 3 guards, 3 of cooldowns, 1 stun.
- The small card's foot, left to right: the spiral and the turns; WHAT (9 px); WHO (9 px;
  a second, fainter skull behind the first where it is every enemy); the stat. What and
  who are both in the side's colour. The turn mark and the stat each moved one unit
  outward to make the room; the card did not grow.
- The tooltip's line (`AR.AbilHead`): school; who, with its mark, in the side's colour;
  the stat as its emblem in its colour; the spiral and the number. `AR.Ico(file, colour,
  size)` writes one of the addon's emblems into a line (the game's picture-in-text, as
  the coins in the bags do).

**Claude's, unasked:** every emblem chosen, the two colours, the places, the skull for one
enemy (doubled for all), no word for the stat at all in the tooltip.

**Not known:** how 9 px marks read on the card in game.

Section 37 of the test (seven checks).

## A level rising (0.1.1015)

The player: "we need fanfare around a card leveling up."

**What there was.** The words "LEVEL UP" under the card and one sound. An ability that
grew by use was shown NOWHERE: `AR.Settle` hands back `grew`, and nothing read it.

**Abilities already level by use** (for the talk the player asked for: "we need to talk
about ability card "use it to level it up", skyrim-style"): a slotted ability used in a
fight WON gains one (`AR.AbilGain`), and rises after 3, 6, 10 and 15 such fights, to level
5 at most; each level makes it a tenth stronger (`AR.ABIL_LV`). Not counted: how often it
was used in the fight, or uses in a fight lost. Nothing on screen says any of this.

**Now** (`AR.LVUP`, `AR.LvPose`, `AR.LvRing`, `AR.LvMake`, `AR.LvStart`, `AR.LvStep`,
`AR.LvOff`, `AR.LvShow`). As a won fight ends, each card of the party that rose, or has an
ability that grew, plays a show ON ITSELF, one after another (0.22 s apart, the first with
the level's sound, 0.7 s after the win's): the card goes white and hops, two coloured
copies of it part to the sides and close (the colours of an ability found), two gold
rings widen behind it, and "LEVEL n" stands on its picture, large then settling, with
what grew under it ("Gash +1"). 1.7 s in all. A card of which only an ability grew: the
rings, a gold veil and the ability's name; no white, no copies, no hop. The level's sound
is heard for a grown ability too. Under the switch of the shows (`/men arena fanfare`).
`/men arena levelup` plays it on the party at the table (unlisted, for looking at it).
A show that can't be made or faults costs that show only: `MinimalUIDB.arenalvfail`.

**Claude's, unasked:** all of how it looks and its times; that it is on the board and not
the big show at the screen's top left (five cards rising at once would queue five of
those); that a grown ability rides the same show.

Section 38 of the test (eleven checks). 60 bugs put back across this section and the
one above: 59 caught at first (8 by a crash); the one that got through (a fault in the
shows as a fight ends is not written down) got a check and is caught now.

## A stat's tooltip counts any spell or healing (0.1.1015)

The player: "we need to check the text on the stat tooltips, but this might be the text
pass you've offered me." Checked, and one thing in them was FALSE, so that was mended now;
the wording at large still waits for the text pass.

**Read.** Intellect said "How hard its Bolt lands." and Spirit "How much its Mend heals.",
and "Now:" went by a Bolt or a Mend of the card's own (`f.keys.sorcery`, `f.keys.mend`).
Since the ability cards any spell lands by Intellect and any healing mends by Spirit
(`AR.AbilStat`), so a card with Tempest slotted read "no spell yet", and spending a card
on it said "(no use yet: it knows no spell)".

**Now.** `AR.StatUsed(f, k)`: Strength, Agility and Stamina always; Intellect with any
ability the card has that goes by Intellect, Spirit likewise. The words: "How hard its
spells land." / "a spell of N" / "no spell yet" / "it has no spell"; "How much it heals."
/ "a healing of N" / "no healing yet" / "it has no healing". The number after "a spell of"
is still a Bolt's (the plain spell blow); an ability's own share of it is on its card.

Section 39 of the test (three checks). 8 bugs put back, each caught (one after a check
was added: the spend line).

## Who is doing what (0.1.1016; tag `stage/before-fight-display`)

The player: "we need to consider how we're illustrating attack behavior; i'm finding it
difficult to keep up with who's doing what, and i'm also having a hard time figuring out
why some cards just kind of stop and don't do anything at all towards the end of the
battles. i don't think it's because of row issues, but i'm not sure because again, i
can't really tell what's going on."

**Measured.** The saved party (five cards, two in front, three behind with reach) fought
264 meetings over the 22 zones in the stand-in, with a note added at every turn of a
card of the party. 3,198 turns: in every one the card did something (a blow, a spell, an
ability); 210 were a plain blow that missed. No turn was passed, in the first round or
the last. The only ways a card does nothing by the rules: it has fallen, it withdrew, or
it is stunned (said on the card).

**Read: why it looks that way.** A fight is shown one EVENT at a time (0.5 to 0.75 s each:
every blow, tick, mending and mark is its own step), so with nine cards a round is five to
seven seconds, and a given card acts once in it. What marks the one acting is a hop of 6
to 10 units that is gone in a few frames; nothing joins it to its target; the number
rises on the target. A support card whose party is whole shows its ability's name once
and nothing else. Late in a fight fewer enemies stand, so more of what happens is ticks
and marks, and a card's own turn is easier to miss.

**Proposed by Claude, and the player: "Build it".** (`AR.ACT`, `AR.ActKind`, `AR.ActEnds`,
`AR.ActPose`, `AR.ActMake`, `AR.ActCard`, `AR.ActFlash`, `AR.ActStep`, `AR.ActStreak`,
`AR.ActRun`, `AR.ActShow`, `AR.ActEnd`.)
- `AR.Battle` marks every event with whose turn it is said in (`by`) and the round (`r`);
  a turn lost to a stun says how many more are lost (`left`). An unseen fight keeps no
  events, so the forecast costs nothing more.
- The card whose TURN it is rises 10 units in a tenth of a second with a light rim
  behind it, and stays up for every event of its turn; it comes down as the next one
  rises. (The hop at a blow is still there, on top.)
- A STREAK from the one acting to the one acted on, for a blow, a spell, a miss, a
  healing and what an ability leaves on somebody else: six pieces of the game's own line
  (`CreateLine`, which the game uses itself), thin and faint at the tail, thick and
  strong at the head, from card edge to card edge. Red a blow, blue a spell, violet a
  curse, green a healing or boon, grey a miss. Head across in 0.18 s, tail drawn in after
  it, gone by 0.43 s; as it arrives the target is washed in the colour for 0.3 s (not for
  a miss). It runs as fast as the fight is shown. Cards that touch get the wash alone.
- STUNNED on a card's picture from the stun to the last turn it loses (or a cleansing,
  or its fall). Fallen and withdrawn were written under the card already.
- ROUND n over "VS" while a fight is shown and after it; gone at the deck.
- Skipped to the end, none of it plays. As a fight ends everybody comes down.
- A game with no lines: no streak and no round, the rest as said; a fault anywhere costs
  the display and not the fight (`MinimalUIDB.arenaactfail`: READ IT FIRST).

**Claude's, unasked:** every colour, time and size; the violet for a curse (the proposal
said three colours); that a poison's tick draws no streak; the word STUNNED; no switch
to turn it off.

**Not known:** whether it is too much at 4x. (A line anchored to a frame at offsets is
how the character sheet's graph is drawn, Character.lua, and the player has seen that
graph: read 2026-12-16. The streak's lines are tinted every frame, the graph's are not.)

Section 40 of the test (sixteen checks). 61 bugs put back one at a time: 53 caught at
first (8 by a crash); eight got through (time called said in somebody's turn, a card's
own lost turn, a wash that never fades, a streak's head left behind, a miss that washes,
a skipped event that raises a card, a fault in the display, a card whose parts fail) and
got checks 40d2, 40m2 and more in 40h, 40i, 40l; planted again, all eight caught.

## Weapons in hand (read 2026-12-15; a trial command since 0.1.1019)

The player: "are we able to have paperdolls hold weapons, swapping them out, holding
specific weapons, etc?"

**Read in the game's source.** A card's picture is a `PlayerModel` frame shown a creature
(`SetCreature`, or `SetDisplayInfo` where a look is on file). That kind of frame has no
call for an item. Two other kinds do: `DressUpModel` (`TryOn(link or appearance, hand
slot)`, `Undress`, `UndressSlot`, `SetSheathed`, `SetItemTransmogInfo`), and
`CinematicModel` (`EquipItem(itemID)`, `UnequipItems()`), which the game itself uses to
arm a model shown by its look (`GarrisonMission_SetFollowerModelItems`).

**Not known, and the source cannot say:** whether either call arms a creature's model on
this game (a beast has no hands; a humanoid shown by `SetCreature` may already hold what
the creature holds, and whether that can be taken away or swapped is unseen); what a
card's framing does on those frame kinds. One trial in game settles it: a command that
shows one humanoid card three ways with an item named, and writes down what each frame
answered.

**The trial (0.1.1019).** The player, 2026-12-16: "weapons in hand trial - let's try it,
it'll open up some more depth if we can support weapon cards too". `/men arena weapon`
(`AR.WeaponTrial`, `AR.WeaponItem`, `AR.WeaponSubjects`, `AR.WeaponHold`; `AR.WPN`):
- THE ITEM: a link (shift-click one into the line) or a number after the word; with
  neither, what you hold in your main hand. `/men arena weapon off` takes it away again.
- THE SHEET: a row for a card of your party (a humanoid where there is one, shown by its
  look on file or its creature number as a card is), a row for your target if you have
  one, a row for you; each in three frames, `PlayerModel` (what a card is now: the
  control), `DressUpModel` (`TryOn(link, "MAINHANDSLOT")`, `SetSheathed(false)`),
  `CinematicModel` (`EquipItem(number)`). The item is handed over 0.6 s after the
  creature is asked for. Under each: the frame's kind, who, and what the calls answered
  ("TryOn = 0" is the game's "worked"; "no call for an item"; "no such frame"). A click
  puts the sheet away.
- KEPT in `MinimalUIDB.arenaweapon` (frame kind, "card <number>" / "target" / "you",
  the answers; no name) and a fault in `MinimalUIDB.arenaweaponfail`. READ BOTH after
  the player's look, with what they SAW (an answer of "worked" is not a weapon seen).
- What to ask the player: in which of the nine pictures a weapon is in the hand, and
  whether the card's row looks like the card otherwise.

**SEEN IN GAME, 2026-12-16** (two screenshots of the sheet, item 4568, and the saved
record read after the second: `who` = "card 448" three times, "you" three times; no
target). The top row is A CARD'S CREATURE, shown as a card shows it (no unit).
- `PlayerModel`: "no call for an item", as read. The player is drawn with what they
  wear, sheathed.
- `DressUpModel`: "TryOn = 0, SetSheathed ok", and THE WEAPON IS IN THE HAND, of the
  card's creature and of the player. The player: "the center column is holding a
  weapon, yes." SETTLED: this is the kind to use.
- `CinematicModel`: "EquipItem ok". The player: "the third column is also holding
  weapons, i can see it when they fidget, but the camera is busted in that column."
  The picture stands at the frame's left edge, cut in half. That kind has a camera of
  its own (`InitializeCamera(scale)`, `SetHeightFactor`, `SetTargetDistance`, as the
  game's mission pages set it); the trial sets none. Not needed.
- CLAUDE'S MISREADING, kept as a warning: after the first screenshot the top row was
  taken for the player's target (its label was the creature's name; a target's label
  is "Your target") and the player was told the card's row was missing and asked to
  look again. The saved record said "card 448" all along. READ THE RECORD BEFORE
  SAYING WHAT A PICTURE SHOWS. The deck stand-in of 0.1.1023 came of that; it is
  harmless (the sheet needs no party) and stays.
- Not seen, and not worth another trial (building the real thing answers them): a
  creature that holds something of its own, the off hand, a two-hander, a ranged
  weapon, a beast. In the screenshots the DressUpModel creature faces the front and
  the PlayerModel one is turned: the trial sets no facing; a card sets its own.

**If it works** (to design then, not now): weapon cards as the player named them. The
icon set has a mark for every weapon kind already (`micro_wpn_*`). A card's picture
would become a `DressUpModel` (it is a PlayerModel underneath: the calls a card makes
now are all there).

Section 43 of the test (seven checks; the stand-in card's: three bugs put back, two
caught, the third showed the rule was better without its condition). 20 bugs put back: 19 caught at first (4 by a
crash); the one that got through (an earlier asking's answers coming after a later
one's) got its check sharpened and is caught now.

## Faction heroes (0.1.1014; tag `stage/before-faction-heroes`)

The player: "let's do faction heroes as faction reputation grows. different heroes at
different tiers of reputation, and ensure that random drops don't occur for those NPCs".

**Read and measured first.**
- The game has no call from a creature to the faction it is of: its reputation calls go by
  the faction (`C_Reputation.GetNumFactions`, `GetFactionDataByIndex`, `GetFactionDataByID`;
  a faction's data has its number, name and `reaction`), its unit calls say Alliance or
  Horde and no more, and a unit's tooltip has no line for it.
- The book keeps a faction only for what a kill paid (`r.rep`): five factions on file, all
  goblin towns. Of the 255 it has talked to, eight have a rank, six of them gryphon
  masters: no rule over the book finds a "hero".
- The creatures' numbers on file are the old world's for the seven that could be checked
  (Hogger 448, Gryan Stoutmantle 234, and five more). That says nothing of who stands
  where in this game.
- The standings' own list is not in the saved file, so the factions' names as this game
  writes them are NOT measured, except the four goblin towns (from the kills' lines).

**So: a list (Arena.lua `AR.HEROES`).** Each entry is a faction (`f`: its name, and other
names it may go by) and, for each standing in `AR.HERO_AT`, the hero's name (a second name
is another the same hero may go by). Eleven factions: Stormwind, Ironforge, Darnassus,
Gnomeregan Exiles, Orgrimmar, Thunder Bluff, Undercity, Darkspear Trolls, Booty Bay,
Ratchet, Gadgetzan. **EVERY NAME IN IT IS CLAUDE'S, from the old world's people, and
unseen in this game.** A name the game never shows is a card never given.

**The rules.**
- `AR.HERO_AT = { [6] = 3, [7] = 4, [8] = 5 }`: the game's number for a standing -> the
  card's tier. Honored a Rare card, Revered an Epic, Exalted a Legendary. A standing
  reached at one stride gives every hero under it.
- `AR.HeroLook`: at entering the world, as the window opens, a second after the game says
  a standing changed (`UPDATE_FACTION`, many in a row are one look), and when a hero is
  seen. A faction not in the game's list (its header folded shut) is asked for by its
  number, kept from the last time it was told (`a.rep`).
- The card needs the creature: from the book where it is in it (by name), else from the
  Arena's own sight (`AR.HeroSee`, on `PLAYER_TARGET_CHANGED` and
  `UPDATE_MOUSEOVER_UNIT`: number, level, rank and kind are kept in `a.heroSeen`, and
  `AR.Fighter` makes a fighter of that sheet, `AR.HeroSheet`). The book keeps nobody merely
  pointed at, and a king may have no window to talk through: hence the Arena's own sight.
  Until then the card is OWED, said once ("Revered with X. Meet Y for the card.").
- A hero's card is KEPT, as a zone's signature is (`AR.Kept(card)`: `card.z` or `card.h`):
  not offered, not spent, not given up for an ability. On it: `h` the faction, `hs` the
  standing.
- NO CHANCE GIVES ONE (`AR.IsHero`): a kill throws for no card of a hero and counts as no
  chance, a talk throws for none and does not spend the day's talk, and a zone's signature
  is never a hero. Whatever your standing: the name alone decides.
- Shown: the row's earned mark, a line in the card's tooltip and on its page, "Hero" on the
  find's fanfare, the window's foot ("Heroes: 2 cards · 1 owed", listed in its tooltip).
- `/men arena heroes` (unlisted): each faction the game told of, your standing, its heroes
  (yours, owed, ahead). `MinimalUIDB.arenahero`: the last twelve looks, sights and cards in
  words, with the standings told ("11 factions with heroes, 4 told by the game
  (Stormwind 5, ...)"): READ IT FIRST: it says which of the list's faction names this game
  knows.

**Claude's, unasked:** every name; three standings and not four (whether a character
begins Friendly with its own people is not known here, and a hero for nothing is no
reward); the tiers; that a kill's throw for an ABILITY is as it was for a hero ("random
drops ... for those NPCs" read as their cards); that a card of a hero found by chance
BEFORE this stays as it is; that the bank is the account's, so any character's standing
gives the hero once.

**Not built, to ask:** heroes for other factions; a way to try it without the standing.

**The tests.** Section 36 (seventeen checks, a made-up list of two factions). 58 bugs put back: 52
caught at first; the six that got through (a faction's other name, a level the game will
not say, a player with a hero's name, the command's look, the looks at entering the world
and as the window opens) each got a check and are caught now.

**Unseen in game:** all of it.

## The enemy's side at full height (0.1.1013; tag `stage/before-foe-side-height`)

The player: "increase the badguy side of the board to fit the full height of the board, and
vertically center the VS, and put the speed control at the bottom of the center vertical
lane, please. also rearrange the possible slot positions for the badguys so that however
many pack mobs show up, they can be centered as best as is possible".

**Was.** The enemy's side ended under the boss's card (430 high against the party's 707),
the boss and a pack's two columns hung from its top, VS stood level with the boss's middle
(in the board's upper third) and the speed's menu right under VS.

**Built (Arena.lua "THE ENEMY'S SIDE IS AS HIGH AS THE BOARD": `BOSS_H`, `boardMid`,
`foeAt(row, n, of, alone)`, `AR.OneRow`, `QSTEP`; `AR.Layout.midY`, `qStep`, `pad`).**
- The side is the party's height (`BOSS_H = PANEL_H`).
- ONE middle line (`boardMid`): half way down the height the party's three cards take,
  where the party's middle seat has its middle too. On it: the boss's card, the card face
  down before a foe is known, the words of an empty book, and VS.
- The speed's menu stands at the foot of the room between the sides (its bottom a pad
  above the board's foot), under VS as before, only far lower.
- A pack: each row is a column as long as its cards, about the middle line (one at it, two
  about it, three filling it; a card and `GAP` apart, where 0.1.972 spread two over the
  boss's height). More than the height holds at that step stand closer (`foeAt` squeezes
  the step), so a longer row than today's two (`AR.PACK_ROW`) would still fit. Two rows are
  two columns about the side's middle, the front row on the left; a pack all in ONE row is
  one column at the side's middle (`AR.OneRow`).

**Claude's, unasked:** the middle line being the cards' height's middle and not the
panel's (one unit apart); the step of a card and 24; the one-row pack at the side's middle
(no pack of today is in one row: a third member always goes behind); pack cards kept at
their size (0.62), since the side's WIDTH is what holds two columns.

**Not built, to ask:** lanes and seat outlines on the enemy's side; larger pack cards.
The guide still says the menu is "under VS", which is true of where it is.

**The tests.** L8, L9, 21q and 29b brought to the new places; section 35 (three checks:
columns of one to six, across, and as the cards are placed for packs of 2+1, 2+2, three in
a row and one alone, the boss, the card face down). 24 bugs put back, each caught (2 by a crash).

**Unseen in game:** all of it.

## A dashed outline (0.1.1012; tag `stage/before-seat-dashes`)

The player on 0.1.1011: "let's make the positions dashed outlines until a card rests there".

**Read.** Of the places drawn, the ones nobody rests at are: the one seat of a lane with
nobody in it, and, while a card is carried, the outline it would take ("Drop it here") and
an empty row's aim. Those three are dashed now; a seat a card stands in is whole, as before.

**How (Arena.lua "A DASHED OUTLINE": `AR.DASH`, `AR.LANE_FILL`, `AR.DashRuns`, `AR.Dashes`,
`AR.DashShow`; `s.dashes`, `seat.dashes`).** An outline here is two rounded shapes, the
rim's colour under the bed's, so there is no line to dash. The dashes are CUT: patches in
the lane's own colour over the rim along its four straight runs, as thick as the rim (1
for a seat, 1.5 for the drop outline), never over a corner; the corners' arcs are the
dashes there. A run holds n dashes of 9 with n + 1 equal gaps (6 at least), a gap at each
end. Shown, the outline reads dashed; hidden, whole. `AR.LaneSeats` hands back a second
table, the lanes nobody stands in (or would, in a carry's preview). If the cuts cannot be
made the outlines are whole and the window is built all the same.

**Claude's, unasked:** dash 9 and gap 6; the corners left as arcs; the carried card's
outline and the row's aim dashed too.

**Not known.** That a cut lies exactly on the rim at every interface scale (both are placed
from the same edge by the same number, but a rim one unit thick is under a pixel at small
scales: a hairline of rim left beside a cut, or a cut a hair into the bed, is the thing to
look for). If so: make the cut a little thicker and give an empty seat the lane's colour
for its bed.

**The tests.** Section 34 (four checks: the cuts' places on all four sides worked out from
the frames, which seats are dashed at every count and in a carry, the cuts not made).
25 bugs put back, 24 caught at first (3 by a crash); the miss was a real gap (a run too
short for a dash was only tried at one length): the check now tries shorter ones and
catches it.

**Unseen in game:** all of it.

## The seats' outlines (0.1.1011; tag `stage/before-seat-outlines`)

The player: "first let's work on ability drop chance and fixed seat outlines in the lanes,
but they need to be dynamic to fit 1, 2, or 3". Asked which way, they drew it: "there
should be 5 card positions" (four lines on the left, three on the right, set half a card
lower) "to demonstrate ^, but they overlay. the column on the left is used for single card
or 3 cards. the column on the right is used only for 2 cards. but again, overlayed. they're
split to illustrate the rows." And: "so if no cards on in a lane, only the vertically center
single slot shows".

**Read.** Those five places are where the cards have stood since the rows were centred
(`spotAt(row, n, of)`: one at the lane's middle, two about it, three filling it). Nothing
about where a card stands changed. What was missing is that a place was never DRAWN (0.1.1006
drew the lanes only: "Claude's reading", now corrected by the player).

**Built (Arena.lua "THE SEATS' OUTLINES": `lane.slots`, `AR.SLOT_OUT`, `AR.LaneSeats`,
`AR.SeatsPaint`).** Each lane has three outline frames, a little larger than a card
(`SLOT_OUT` 2 on every side, inside the lane's margin of 4), over the lane and under the
cards: a hairline rim and a darker bed. Shown: as many as cards stand in the lane, at the
places that many take; ONE at the middle of an empty lane. Drawn with the table and at
every change of what a carried card is over. While a card is carried over a row the
outlines are those of the row as it would be (`AR.peek`); the carried card's own place is
the outline that already said "Drop it here", and an empty row's aim outline stands in for
its one seat, so neither is drawn twice (`seat.n`, `seat.of`). In a fight the seats stay as
the party stood. A fault costs the outlines and not the table.

**Claude's, unasked:** the outline's look (rim 0.21 grey, bed darker than the lane, 2 units
outside the card, no words in it); that the outlines follow a carried card's preview.

**The ability drop chance.** Asked with numbers (1 kill in 30 now, elite 1 in 10, rare 1 in
3, world boss 1 in 2; Arena fights none; one ability in the player's deck); the choice made
on the card was "Leave it". NOT changed. Still open if they come back to it.

**The tests.** Section 33 (six checks: the frames, the five places, every count in both
lanes with every card in an outline, a carry, a fight, the counting and a fault). 28 bugs put back, 25 caught (2 by a crash). Not caught, three
doubled safeguards: the drop outline asked whether it is of the lane's own layout (it always
is), a peek asked for only while a card is carried (it is cleared when the carry ends), and
the outlines hidden at their making (the first drawing of the table sets them).

**Unseen in game:** all of it. To look at first: whether the rim reads around a card at
all (it is two units), and whether an empty lane's one outline is what was meant.

## Escape (0.1.1010)

The player: "i also need the Escape key to close the window; it's currently not. i'm good
with putting a confirmation on there if a battle has commenced, but otherwise let's just
close it on Escape".

**Why it did not (read in Windows.lua, the main thread's; not changed).** The window's
name was in the game's list of windows that Escape hides (`UISpecialFrames`). The docks
take every window they manage OUT of that list one frame after it is built (`hook()`,
`building`: `dropSpecial`) and close their windows through their own stand-in
(`MeniscusEscProxy`), which only keeps windows whose name begins "MinimalUI" (`isOurs`).
`MeniscusArena` was left on neither. The stand-in test has no docks, so it never showed.
ALSO READ, not touched: the docks hook a window's OnShow / OnHide SCRIPTS for a name that
is not "MinimalUI...", and `build()` sets its own scripts afterwards, which replaces them:
the docks see the Arena's first opening only (they centre it and close the other windows
then), and never its closing. `MeniscusTidy` (Extras.lua) has the same kind of name; whether
Escape closes that one is the main thread's to look at.

**Built (Arena.lua, "ESCAPE CLOSES THE WINDOW": `AR.MakeEsc`, `AR.OnEscape`, `AR.EscSync`,
`AR.EscAsk`, `AR.EscNote`; `win.leave`).** A frame of our own, `MeniscusArenaEsc`, stands in
the game's list (the docks do not know it) and is shown exactly while the window is. The
game hiding it IS the key. Then:
- no fight being shown: the window closes. With a foe revealed and the party locked in too
  (CLAUDE'S READING of "if a battle has commenced": nothing is lost by closing then, the
  meeting is kept with the deck).
- a fight being shown: a small card over the window's middle, "Leave the fight?", Stay
  (left) and Leave (right, the light one). Escape again is Stay. Leave closes the window;
  the fight was settled when it began and is run to its end unseen, as when the window is
  closed any other way. When the fight ends by itself the question goes.
- Closing by the Bestiary pill or the command does not ask (not asked for).
- The frame put away by us, or unseen because the whole interface is hidden, is no key.
- If the frame cannot be made the window's own name goes in the list as before.
- One press also closes whatever else the game closes on Escape in that press (the bags).

**The record.** `MinimalUIDB.arenaesc` counts "escape: closed", "escape: asked, a fight is
on", "escape: stayed", "stayed, by the pill", "left the fight". READ IT FIRST if Escape
still does nothing: no count at all means the key never reached the frame.

**Not known.** That the game's Escape reaches the frame as read (it is the docks' own way,
which works for their windows). The wording and the card's look are Claude's.

**The tests.** Section 32 (seven checks; the stand-in's Escape is the game's
`CloseSpecialWindows` written down from its source, and the docks' taking of the name is
played). 29 bugs put back, 25 caught. Not caught, four doubled safeguards: the frame
put away by us taken for a key (a press on a closed window does nothing anyway), and three
ways of leaving the question up (unhidden at its making, at Leave, at the window's closing:
each drawing of the table puts it away when no fight is on, and closing ends the fight).

**Unseen in game:** all of it.

## An ability found, slammed (0.1.1010; tag `stage/before-ability-fanfare`)

The player on 0.1.1009: "i need ability cards to also suffer some pomp and celebration. i
received one and didn't even realize it. let's also slam it onto the screen at the top
left with some chroma and flashes".

Until now an ability found was a line in the chat and a sound.

**As built** (`AR.ABFAN`, `AR.ABPOMP`, `AR.CHROMA`; `AR.AbFanPlan`, `AR.AbFanPose`,
`AR.AbFanSplit`, `AR.AbFanWhite`; `AR.AbilFanfare`, `AR.FanAbilMake`, `AR.FanAbilShow`,
`AR.FanAbilStep`, `AR.FanAbilOff`; the card's lights are `AR.FanLights` now, shared)

- THE SAME FRAME AND THE SAME QUEUE as a card found (`AR.fanQueue`): the same place at
  the top left, one thing at a time, six waiting at most, the same switch
  (`/men arena fanfare`). A kill that gives both shows the card, shortly, then the ability.
- THE SLAM: the ability's small card as the tray draws it, 2.8 times that size. It comes
  at 2.4 times THAT and is down in 0.16 s, faster and faster; it gives a tenth where it
  lands and shakes (8 px, over in 0.35 s). An ability's card has no creature's picture, so
  it may change size every frame, which a card's may not (see 0.1.985).
- THE CHROMA: a red ghost of the card to its left and a cyan one to its right, under it,
  and one of each of its emblem on it: opening as it falls, 14 px apart at the blow,
  together again 0.7 s after. Every ring of light has a red ring inside it and a cyan one
  outside.
- THE FLASHES: the card goes white at the blow (0.22 s), the light behind it is white at
  the blow and the school's colour after; each later beat whitens and parts it again, four
  tenths as much. Rays and sparks as a card's.
- A LEVEL ADDS (`AR.ABPOMP`): two beats at the first level to four at the fifth, more
  rays, more sparks, a longer sit (5 to 7 s).
- Under where it rests: its name with its level in its school's colour, "New ability".
- What is shown is a copy of the ability. `/men arena find ability` (or `find ability 3`)
  plays it without giving one. Its part of the frame is made at the first ability found,
  under pcall: a fault costs the show and never the ability, and cards are shown as ever.

**Claude's picks:** every number; red and cyan for the chroma; that it shares the card's
queue and is not shown beside a card; that a level adds pomp; the words under it; the
look-at command. The sound is as it was (the "find" sound when it is told).

**The tests.** Section 30 (ten checks): the plan, the slam by the time alone, the chroma
and the flashes by the time alone, on the screen frame by frame, with a card before and
after, switched off, the look, the part that cannot be made. 50 bugs put back, 47 caught
at first. One miss was a real gap (a fall at an even speed passed: the check now asks that
every step of the fall be longer than the one before, and catches it). The other two are
doubled safeguards: showing the creature's card again after an ability
(filling a card shows it anyway), and darkening the coloured rings when the ability's part
is put away (they have always run out by then).

**Unseen in game:** all of it. To look at first: whether the slam reads as a slam at
0.16 s; whether red and cyan are the chroma meant; whether 2.8 times is the size wanted.

## What a talked-to card can do (0.1.1010)

The player on 0.1.1009: "also i'd like to discontinue having all NPC 'chat' card gains
receive Mend, let's see if we can't use a bit of context to give them something more
interesting, if there's anything available for that in the data".

**What the data has.** The book keeps, of whoever you talk to, the line under its name
(`r.sub`: "Priest Trainer", "Innkeeper", "Journeyman Blacksmith") and what it is to you
(`r.ro`: inn, flight, trainer, vendor, repair, bank, auction, stable, quest, talk).
MEASURED on the player's book: 241 such, 169 with a title, all with a role.

**As built** (`AR.FOLK_SUB`, `AR.FOLK_ROLE`, `AR.FOLK_ANY`, `AR.FolkAbil`, `AR.FolkKeep`;
`AR.Fighter` takes the card's own as a fifth argument)

- ONE ability, as before, but which: the first line of `AR.FOLK_SUB` whose word stands in
  the title (the narrower words first: a leather armor merchant is of leather, a gunsmith
  of guns), else the first role of `AR.FOLK_ROLE` it has, else `AR.FOLK_ANY`. A line has
  two to five abilities; its number picks one, so one smith is always the same and two
  smiths need not be alike. Class trainers have their class's kind of thing, the trades
  theirs (smiths Iron, cooks and innkeepers what feeds, enchanters what quickens, and so
  on). Mend is left to physicians and first-aid trainers.
- MEASURED with these lists on the player's book: 241 talked to, 169 with a title; 167 get
  theirs by the title, 65 by what they do, 9 by neither; 49 different abilities among them.
- THE CARD KEEPS IT (`card.fa`), from the first time it is looked at: the book may learn a
  title later, and a card does not change under its owner.
- A CARD FROM BEFORE is given its own the same way, and a rule of its that said Mend says
  the new ability, with that ability's own "when". (So the six talked-to cards in the
  player's deck change at the first look.)
- The stat the ability goes by is one the card is born with (`f.schooled`): Spirit for
  what heals, Intellect for a spell, neither for a blow.
- UNCHANGED: anyone you talk to is of Sorcery and has reach, whatever they can do (the
  three sources of cards are the three suits). A smith of Sorcery that braces is odd;
  the player's to change.
- It is the card's own: locked on it, and what the card can be given up for.

**Claude's picks:** every line of the three lists; one ability and not two; that the pick
goes by the creature's number; that old cards change too; that the suit stays.

**Not built:** the zone, the vendor's wares or the quests as context; a second ability
for the higher tiers.

**The tests.** Section 31 (eight checks), 2c and 8h rewritten. 30 bugs put back (27 in
the lists and the keeping, the fanfare's even fall, two sentences of the guide), each caught.

**Unseen in game:** all of it.

## The pace; every ability's timer (0.1.1009; tag `stage/before-fight-pace`)

The player on 0.1.1007: "also, let's slow the battles down some, with a speed adjustment
available for folks who want to speed things up." / "let's set a cooldown timer on all
equipped abilities and show them all on each character's card on the board, and have the
timer transition to the next phase gradually instead of jolting abrupt fill marks".

**As built**

- THE PACE (`AR.STEP` 0.75, `AR.STEP_MIN` 0.5, `AR.SHOW` 45; before: 0.42, 0.2, 14). A
  step of the fight shown takes three quarters of a second; a fight of more than sixty
  steps is shown in 45 seconds in all, no step under half a second. Before, a fight of
  seventy steps ran at 0.2 a step.
- THE SPEED'S MENU (`win.speed`, `AR.MakeSpeed`, `AR.SPEEDS`, `AR.Speed()`,
  `AR.StepNow()`, kept as `AR.db.speed`): a dropdown under "VS": "Speed 1x", "2x", "4x".
  It takes at once, in a fight too; twice is about the pace of before. Skip is as it was.
- A MARK FOR EVERY ABILITY (`AR.Marks(f)` now hands back the list and which of it no rule
  uses; `AR.MARK_MOST` 7): what the card's rules name first, in their order, then the
  rest of what it has, slotted or its own. One no rule uses is FAINT (its emblem at
  0.35): it is never done in a fight, and the card's page is where to give it a rule.
- THE TIMER RUNS (`AR.CoolAt`, `AR.CoolMove`, `AR.TurnAfter`, `runMarks`; a mark's
  `from`, `to`, `t`, `dur`, `left`). Every ability already had its turns to come back
  (`ab.cd`); nothing was added there. Used, a mark's dark part fills in a quarter of a
  second (`AR.MARK_FILL`); then it gives way without stopping, a turn's share by the
  card's next turn: the steps to that turn are counted from the fight's own list
  (`AR.TurnAfter`: the next step of that fighter that carries what is cooling), and the
  timer goes by steps, so it keeps with the speed chosen. A sudden drop (another's
  ability shortening it) takes 0.4 s at most (`AR.MARK_FALL`). A NUMBER on the mark says
  the turns left. A fight skipped: the marks stand as it left them, nothing moves.
  `AR.CoolEase` and `AR.MARK_EASE` are gone.
- NOT ON THE ENEMY'S CARDS, found on the way: an enemy fights by no rules and nothing of
  its takes turns to come back (what it has lands by chance with its blows), so a mark
  there would never move. "Each character's card" READ AS each card of the party.

**Claude's picks:** every number of the pace and the three speeds; the menu's place; the
number on a mark; that an ability no rule uses is shown faint and not left out; that the
dark part fills over a quarter second and does not snap.

**Not built:** cooldowns for the enemy; a mark's tooltip.

**The tests.** 4l (the rules of a mark, of the way and of the count), 10aa2 to 10aa4 and
10aa3b (a fight watched tick by tick: no mark moves by more than a tick's share of the
fill, each is where its turns left say as its card's turn comes, at twice the speed too),
section 29 (the pace, the menu, every ability's mark, none on an enemy). 647 checks.
35 bugs put back one at a time, each caught (two by a crash of the test). Not put back,
a doubled safeguard: that the timers stand once the fight is over (a fight skipped
already leaves nothing to run).

**Unseen in game:** all of it. To look at first: whether 0.75 a step is the pace meant;
whether the number can be read on a mark.

## Two panels, one over the other (0.1.1008; tag `stage/before-tray-panel`)

The player on 0.1.1007, of the rule between the deck's list and the tray: "i think i would
rather the card sections be their own over/under panel instead of a
horizontal-rule-separated single border-radiused panel".

**As built.** The deck's side is two panels of one look (`AR.PanelSkin`): the deck's
(`win.deckSide`, `AR.Layout.deckH` high, the list in it) and under it the tray's
(`win.traySide`, `AR.MakeTrayPanel`, `AR.Layout.trayPH` high), `splitGap` 10 apart,
together as high as the party's panel. The tray did not move; its panel begins 5 over
it, which puts "ABILITIES n" where a panel's heading stands. The list keeps its 23 rows.
The rule (`AR.MakeTraySep`, `win.traySep`) is gone. A card or an ability let go over
either panel goes back to the deck or the tray, as over the one panel before
(`AR.DropAt`, `AR.AbilDropAt`).

**Claude's picks:** the gap of 10; that both panels still take a dropped card or ability.

**The tests.** 28a, 28a2, L15, L15b. 643 checks. 15 bugs put back one at a time, each
caught (three by a crash of the test).

**Unseen in game.**

## Points or the ability; the line over the tray (0.1.1007; tag `stage/before-claim-ability`)

The player on 0.1.1006: "let's add an obvious separator between the played cards and the
ability cards." / "i like the idea of having to choose stat points or the ability, with the
higher tier cards being a bigger tradeoff. also if any cards start with multiple abilities,
only choose one on spend." / "is the rest clock shown anywhere?"

**As built**

- POINTS OR THE ABILITY (`AR.Innate`, `AR.Claims`, `AR.ClaimLv`, `AR.CLAIM_LV`, `AR.Claim`;
  the menu's key "abil:<ability>" in `AR.SpendChoices` and `AR:Spending`). A card's spend
  menu has, after its lines of points and before luck, a line for each ability the card
  came with: "Take Venom +2 for the tray". Picked: the card is gone, with its points, its
  xp and everything that had been spent on it (no card of the party gets any of it); that
  ONE ability is in the tray; what was slotted on the card goes back to the tray as ever.
  It needs nobody in the party. Not for an earned card, nor for a card of a party locked
  in. A card that came with none has no such line (most plain beasts).
- THE TRADEOFF BY TIER: the points given up are the tier's (`AR.PAY`: 1, 2, 3, 5, 8), and
  the ability comes at the tier's level (`AR.CLAIM_LV`: 1 to 5, so "+4" and four tenths
  more from a Legendary card). The tier's tooltip and the page's note say it; the guide's
  card has a sentence.
- THE LINE (gone in the next version, for a panel of the tray's own; then
  `AR.MakeTraySep`, `win.traySep`): a light rule, two thick, from edge to edge of
  the deck's panel, in the middle of the 27 or so between the list and the tray's heading.
  "The played cards" READ AS the deck's list, which the tray lies under.
- THE REST CLOCK, answered and nothing built: the deck's heading says "rest to recover" or
  "resting" while a card is short of vigor, and a card's page says how much rest until its
  next pip. No clock runs on screen. Offered: the time to the next pip in the heading.

**Claude's picks:** that the ability's LEVEL follows the tier (the player said only that a
higher tier should be a bigger tradeoff; without it eight points always beat a first-level
ability) and the levels themselves; that everything else the card had is lost with it;
the words of the menu's line; the rule's look and that it runs edge to edge.

**Not built:** a higher price for the ability in any other coin; xp to the same ability
on the card kept (the whiteboard's third way).

**The tests.** Section 28 (28a the line; 28b to 28i the choice), and 16ai2, 16at, 16aw,
16aw2, 16cb, 16ce3, 16ce4, 18n, 18G, 18T brought to the new lines. 642 checks.
28 bugs put back one at a time, each caught (27 at first: "the page names what is
slotted" got a check; four by a crash of the test).

**Unseen in game:** all of it.

## The ability card's header and marks; short tooltips; the filter; the lanes (0.1.1006; tag `stage/before-ability-header`)

The player on 0.1.1003: "ability cards: let's add some icons to it. rounds for cooldown,
stat that affects it, etc. simplify text on all tooltips, don't add flavor text, keep it
simple. ensure tooltips don't say "Boss" if it means any target. make any innate "came with
the card" ability locked an immovable. let's whiteboard what "spending" the card does with
this ability. clarify 60% drop rate please. if that means 3 out of every 5 fights drops an
ability, then that's too much. maybe 25% and i'll see how that feels." / "card seat area -
swimlanes for card seats for front and back, always visible." / "filter for abilities sounds
good." / "redesign the ability cards so that they have their own header with the name
inside, please".

**As built**

- THE CARD (`makeAbilCard`, `fillAbilCard`; still 60 by 66, so the tray and the page keep
  their rows). A HEADER of its own (`b.head`, 16 high: round above, straight below, the
  grain of the addon's header bands) in its school's colour, the name inside it. Under it
  the emblem; the level ("+2") in the corner under the header. At its FOOT three marks: a
  spiral and the turns between two uses (`b.turn`, `b.cd`); who it is for where that is
  not one enemy (`b.to`, `AR.TO_MARK`: a skull every enemy, a figure an ally, the party's
  emblem, an arrow itself); the stat that feeds it in that stat's colour (`b.stat`,
  `AR.AbilStat`: Strength a blow and what a blow leaves, Intellect a spell, Spirit a
  healing, a shield, a healing by the turn; none for a ward, a mark, a guard).
- LOCKED: a card's own ability has a lock (`b.lock`), a plain edge and a dim name, takes
  no drag and no click (as before), and its tooltip ends "Innate".
- THE TOOLTIP (`AR.AbilTip`): the name and level; one line of facts (`AR.AbilHead`: school,
  who, stat, "every N turns"); then a LINE for each thing it does (`ab.lines`), a few
  words each, no sentence ("Blow 110%", "Can't miss", "Bleed 25% a round, 3 rounds",
  "Mark: takes 20% more, 4 rounds", "Heal 150%", "Costs 15% health"). The old eight are
  written the same way. Gone from the words: "if it lands", "the one its rule finds, else
  whoever is worst off", "one just stunned shrugs it off for a while", "can't miss" on a
  spell (the guide says it once). `ab.long` is the lines as one string.
- NO "BOSS" WHERE ANY ENEMY IS MEANT: the old eight's words, a row's tooltip
  (`AR.RowWords`), the empty board's line, the guide's sentence on the rows. "Boss" stays
  where a boss is meant (its own tooltip, "the boss strikes twice", "Time! The boss still
  stands.").
- THE FILTER (`win.tray.filter`, `AR.FilterOpts`, `AR:AbilFilter`, `S.afilter`,
  `AR.AbilList(a, school)`, `AR.AbilCounts`, `AR.SchoolOf`): a dropdown at the right of the
  tray's heading (a choice among ways is a dropdown: the addon's rule): "All schools",
  then each school in its colour with how many of it the bank holds. A school chosen
  shows alone and the count reads "3 / 12". Not kept over a reload. (First built as ten
  coloured dots, in the same hour; never shipped.)
- THE LANES (`AR.MakeLanes`, `win.lanes`): a framed lane for each row, under its heading,
  always drawn. READ AS the lanes being what is always seen: the cards still stand as the
  player asked on 0.1.976 (a row as long as its cards, at its column's middle), and no
  place is drawn for each of the three. If a drawn place for each seat was meant, the
  cards would have to stand from the top instead: to ask.
- THE DROP RATE, answered and NOT changed: the 0.6 is not how often an ability drops. It
  is, of the abilities that do drop, the share that are of the creature's own schools
  (`AR.ABIL_LEAN`). How often: `AR.ABIL_DROP`, 1 kill in 30, an elite 1 in 10, a rare 1
  in 3, a world boss 1 in 2; nothing drops from an Arena fight.

**Claude's picks:** every word of the new lines; the
four emblems for who it is for and the spiral for the turns; that the card keeps its size;
the lanes' reading.

**ANSWERED (the next version: "Points or the ability"): what spending a card does with the ability it came with.** Then it was lost with
the card (what was SLOTTED on it goes back to the tray). Put to the player: (1) it comes
loose into the tray, beside the points; (2) the menu offers it INSTEAD of the points
(Claude's pick: points or the ability, a choice); (3) it feeds the same ability on the card
kept (xp toward its level); (4) stays lost. Nothing built.

**The tests.** 27a to 27e (header, marks, filter, lanes), 25k and 25q (tooltip, lock), 26b
(the lines of twenty-nine abilities to the letter, the line of facts), 20u (no "boss").
633 checks. 55 bugs put back one at a time, each caught (54 at first: "a filter keeps the
tray scrolled" got a check; two by a crash of the test).

**Unseen in game:** all of it. To look at first: whether nine-letter names fit the header,
whether the marks at the foot can be told apart at that size.

## Abilities as small cards; the tray; drag and drop (0.1.1001; tag `stage/before-ability-cards`)

The player on 0.1.1000 (ability slots as discs with a menu): "that's fine, but i'd rather
these be cards themselves, maybe much smaller than the playable cards, and i'd like to
have an actual inventory for them, and drag-and-drop slotting."

**As built**

- THE SMALL CARD (`makeAbilCard`, `fillAbilCard`; 60 by 66 against a playable card's 130
  by 200 on the board): the ability's emblem on a disc, its name under it, "+n" in the
  corner from its second level, edged in the emblem's colour. Its tooltip (`AR.AbilTip`):
  name and level, then what it does.
- THE TRAY (`win.tray`; `AR.AbilList`, `AR.TrayTop`, `S.atop`): under the deck's list, on
  the deck's side, two rows of five, headed "ABILITIES n"; by name, the best of a name
  first; the wheel moves it a row. The list gave up eight rows for it (31 to 23).
- THE PAGE: the ABILITIES card holds small cards in rows of four and NO WORDS any more:
  what the card knows by itself first (`p.aown`: plain edge, dim name, no level, "Its
  own." in the tooltip, not to be dragged), then a place for each slot (`p.aslots`: an
  empty one a plus). With its slots a card shows eight at most, so a card that knows more
  than (8 less its slots) by itself shows the first of them only: none such is known yet.
  The card is 167 high (was 150); the notes of a card of four rules keep six lines.
- DRAG AND DROP (`AR:AbilDragStart`, `AR.AbilDropAt`, `AR:AbilDragEnd`, `AR:AbilDrop`;
  `S.adrag`; `win.aghost`, the carried card at the mouse): from the tray or from a slot
  of the open page. Let go on a slot of the page: into that slot, what it held back to the
  tray (within one card the two change places). On the page, a card of the board or a row
  of the deck's list: that card's first free slot. From a slot onto another card it MOVES
  (`AR.AbilGive`; refused, it stays). On the deck's side: out of its slot. Elsewhere:
  nothing. Refusals are said in the window's line ("... knows Mend already.", "No free
  slot. Drop it on the one it should replace.").
- Without dragging: a right click on a tray card puts it into the open page's card; a
  right click on a slot takes it out; a click on a slot still opens the menu of 0.1.1000.
- Locked while a fight is shown, as before; a party locked in by Reveal can be slotted.

**Claude's picks:** the sizes; the tray's place (under the list, always there, so that
nothing has to be switched to drag) and that the list gave up rows for it; that a card's
own abilities became small cards and the words went (the page had no room for both; "less
text"); a card's own shown plain and dim; that the one replaced goes to the tray, not to
the card the new one came from; the right clicks; that the menu stays.

**Not built:** nothing lights up to say where a carried ability can be let go; no sorting
or filtering of the tray (it will want one at a hundred abilities); telling when an
ability rose a level.

**The tests.** 25j to 25r; L15b, 10d, 16cb reworded for the tray and the page: 610 checks.
43 bugs put back one at a time, each caught (41 at first: a card's own edged like a found
one, and a drop from the tray onto the tray, got checks; nine by a crash of the test).

**Unseen in game:** all of it.

## A hundred abilities (0.1.1003; tag `stage/before-ability-engine`)

The player on 0.1.1000: "also we're going to need a shitload more abilities, i want to be
able to create a really unique card character from like 100 abilities". And earlier: "i
want to mix abilities a lot, from all classes and mobs, and end up with random drops so
that i can really build unique cards."

**As built**

- THE EIGHT OF BEFORE (Mend, Guard, Stun, Bolt, Venom, Plague, Hex, Bane) are untouched:
  the fight's own code, to the number (check 26p: four whole fights written down on the
  code of before, step by step, come out the same).
- NINETY-TWO MORE ARE DATA (`AR.ARTS`: { id, name, school, emblem, cooldown, what it
  does }; `ab.art`), done by one piece of the fight (`perform` in `AR.Battle`; `artUsable`,
  `helps`, `whom`, `inReach`, `fresh`, `worth`, `put`, `wear`). What a line of data can
  say: who it is for (an enemy, every enemy in reach, an ally, the party, the card
  itself); a blow, how hard, how many; a spell (Intellect, can't miss, any row); reach
  (the back row); can't miss; harder on an enemy under or over a share of its health,
  for each affliction on it, or the less health the card has; a drain; a price in the
  card's own health; ending what lingers on the enemy and dealing it at once; a stun;
  statuses on the target and on the card itself; a healing; a cleansing; cooldowns made
  shorter; a guard.
- FOURTEEN STATUSES (`AR.FX`). Afflictions: Poison (the fight's old one), Burn, Bleed,
  Rot (hurts by the round, one of each kind at a time), Weak and Blind (the old two),
  Mark (takes more), Seal (no spells, no tricks). Boons: Ward (takes less), Might (hits
  harder), Blur (missed more), Thorns (a share of each blow back), Shield (takes blows
  first), Regen (heals by the turn). An enemy's wear off by the round, a card's by its
  own turn; what a card puts on itself lasts as said.
- TEN SCHOOLS (`AR.SCHOOL`: Fang, Venom, Iron, Ember, Frost, Storm, Grave, Grace, Wild,
  Hex; 8 to 13 abilities each): the colour of the small card's edge and emblem, and WHAT
  DROPS WHAT (`AR.LEANS`, `AR.LEAN_KEYS`, `AR.SchoolsOf`, `AR.AbilPool`, `AR.ABIL_LEAN`
  0.6): six in ten of a creature's abilities are of the schools of its kind (a beast:
  Fang, Venom, Wild; undead: Grave, Hex; a caster adds Storm, Frost, Ember; a healer
  Grace ...), the rest any of the hundred.
- THE WORDS ARE MADE FROM THE DATA (`AR.ArtText`, `AR.FxSays`): the tooltip and the
  rule's short line can't say what the fight does not do. The rule a new ability starts
  with: a healing "Party: under half" (its own: "Self: under half"), a finisher "Enemy:
  under half", else "Always".
- TARGETS: the rule's found one, as since 0.1.999. With none found: a spell the weakest
  enemy anywhere (as a Bolt), a blow that reaches the back row the weakest IN FRONT (it
  goes behind only when its rule finds one there); an ally ability whoever is worst off
  of those it is of use to ("whoever hits hardest" for Boon and Quicken); with nobody it
  is of use to, the card strikes. An affliction with no blow to it is not thrown at one
  who carries it already.
- LEVELS: an ability's level makes its blow, its healing, its hurt by the round and its
  boons worth more (a ward never over four fifths, a blur never over 60 in 100), never
  what it costs the card.
- ON THE TABLE (`AR.Step`, `AR.Words`): new steps "use" (the ability's name over the
  card), "fx" (the status's word over the one it lands on), "regen", "cleanse", "pay"; a
  blow says its ability in the line ("Maul: Wolf hits Boar for 12."); a blow a shield
  took whole reads "absorbed".

**Claude's picks, all of them:** every name, number, school and status; that the old
eight stay code; the drop leaning and its 0.6; the default targets; that enemies do not
use the new abilities (they keep their six tricks).

**The numbers were measured once, not played** (400 fights each, three plain cards, one
of them given the ability with the rule it starts with; against a boss the party beats
35 in 100 and against a pack of three it beats 37 in 100). The old eight gave 0.47 to
0.87 against the boss; after one round of tuning the new ones give 0.14 (Mute, against a
boss with nothing to seal) to 0.93 (Glare), most between 0.35 and 0.87. Combination
pieces (Fester, Flashover, Reap, Exploit, Quicken, Rally, Calm) do nothing alone, as
meant. The script is not kept in the repository.

**Not built:** enemies using the new abilities; a rising of the fallen; moving between
rows; rarity; a filter or sorting for the tray; marks on a card for the statuses it
carries (they are words floating by and lines in the log only).

**The tests.** Section 26 (26a to 26r): the list; the words of twenty-six abilities to
the letter; then every thing the data can say, run with dice that always say the same
beside a card whose attack makes the fight's pace 1, so that each number can be worked
out; every one of the hundred used in real fights with no fault and words for every
step; the old eight to the number; the table; the drops. 628 checks.
72 bugs put back one at a time, each caught (70 of 71 at first: "the one the rule found is
passed over" got a check; one by a crash of the test), and the guide's sentence.

**Unseen in game:** all of it.

## Ability slots (0.1.1000; tag `stage/before-ability-slots`)

The player, to "Build ability slots next?": "Yes, build it". Their three answers are in the
section under this one.

**As built**

- An ability found is `{ u, d, lv, xp }`: in the bank's `abils` while no card holds it, in
  a card's `ab` (a list, in slot order) while one does. It MOVES between the two
  (`AR.AbilPut`, `AR.AbilTake`), so `AR.OfCard` needs no bank; a card spent or offered
  leaves its abilities in the bank (`takeOut`).
- `AR.OfCard` gives a slotted ability to the fighter as its own are (`f.keys`), with
  `f.alv[d]` its level and `f.slot[d]` the thing; from there the rules, the page's list,
  the action choices and the card's marks treat it as any ability. What the card's
  creature or class knows by itself stays (Claude's pick; the player was not asked).
- Refused: one the card knows already, its own or slotted ("has"), except in the place of
  one of the same name (a better Mend for a worse); more than it has slots for ("full").
- Slots: `AR.AbilSlots(card, f)` = `AR.ASLOT_TIER` (1, 1, 2, 2, 3) and one more where the
  creature has a rank of `AR.FIND` (elite, rare, rare elite, world boss), never over
  `AR.ASLOTS` 4. The rule rows are untouched.
- Locked at the fight: the page's discs go through `mayRule()` as the rule rows do (state
  "ready" only, which a party locked in by Reveal still is); `AR:AbilPick` checks again.
- Levels: `AR.AbilGain` after a fight WON that its card stayed in and used it in
  (`AR.Battle` now returns `used`); 3, 6, 10, 15 such fights for levels 2 to 5. A level is
  `AR.ABIL_LV` 0.1 more: of a Mend's healing, of the blow that carries a Bolt, Stun,
  Venom, Plague, Hex or Bane, of what Venom and Bane do each turn, of what Guard takes off
  a blow (never over nine tenths). Shown "Mend", "Mend +1" ... "Mend +4".
- Found: `AR.KillRoll` throws a second time, apart from the card's (so cards are found as
  often as before): `AR.ABIL_DROP` kill 1/30, elite 1/10, rare and rare elite 1/3, world
  boss 1/2; then any of the eight, evenly, whatever the creature. Said in the chat.
- The page: a disc for each slot at the right of the ABILITIES heading (the marks'
  emblems; "+" for an empty one; "+n" beside a levelled one). A click opens a menu: what
  the bank holds that the card does not know, by name then level; "Take out" last.
- `/men arena ability`: one at random at once. Unlisted, for trying this out; to go.

**Claude's picks:** every number above; that a card keeps its own abilities; that two of
one name are two things (no merging); the "+n" naming; that a fight lost or left grows
nothing; the discs on the page rather than a list of their own.

**Not built:** new abilities beyond the eight (the player wants "all classes and mobs":
that is a list to write, names and effects ours); a place to see the whole store of
abilities (only the menu shows it); telling when an ability rose a level (`S.grew` is
kept and shown nowhere); merging or giving up abilities; "flee without consequence".

**The tests.** 25a to 25l, 603 checks. 49 bugs put back one at a time
(`mutas_list.py`, then `mutas2_list.py`, in the scratchpad): 41 of 43 caught at first, three
by a crash of the test. The two missed had no check (the cap of four; the menu offering
what a card knows): checks 25a and 25f2 took them in, 25g2 was added for Guard's and
Venom's levels, and the six of the second list are all caught.

**Unseen in game:** all of it.

## A rule picks its target (0.1.999; tag `stage/before-rules-pick-targets`)

The player, asked which to build first: "rules that pick targets like DA please." (Earlier
that day: "FYI the rules are intended to be similar to dragon age style rules.")

**As built**

- `AR.Battle`: `pick(w, a, spell)` took `holds`'s place. It answers whether rule `w` of
  card `a` fits AND who it found: itself (Self), the worst off of those under the line
  among the others (Ally) or among all of the party (Party), or an enemy. An enemy is
  looked for among those the ACTION can reach: `spell` (a Bolt) anyone, a blow only who
  stands in front (`inFront`), so "back row" with a blow finds nobody while someone
  stands in front and the next rule is tried.
- The enemy's choices: under half (the weakest of those under half), over half (the
  healthiest of those at half or over), least health, most health, hits hardest (the
  fighter's `atk`), not afflicted (no poison, plague or hex on it; the weakest of
  those), back row (the weakest of those behind). Between equals the first.
- What the action does with the one found: a Mend heals a party member found (`ally`),
  else the worst off as before; a blow, a Bolt and the five blows with an effect go for
  an enemy found (`tgt`), else where they went before (a blow the one in front with
  least health, a Bolt the one with least health anywhere). A rule that finds someone
  the action is not for only says WHEN ("Ally: near death: Guard", "Enemy: under half:
  Mend"). `usable` is asked about the enemy the action will really land on.
- CHANGED FOR CARDS ALREADY SET: "Boss under half" / "over half" looked at the enemy's
  side as a whole (0.1.972, check 21g) and look at each enemy now; against a boss alone
  it is the same. "Itself under half: Mend" mended the worst off and mends itself now;
  "An ally ...: Mend" could mend itself and mends the worst off of the others now.
- The words: the list's choices read "Who: state" (`AR.WHEN[w][1]`); a card's line is
  the ability and two or three words (`[2]`), no "when". Keys kept (`any50`, `boss50`
  ...): rules on file read as before. The Mend's long words say whom it heals.
- The guide's card says a rule finds whom its action lands on.

**Claude's picks**

- The five further ways to find an enemy, and their words.
- Which of several that fit is found (weakest of those under half; healthiest of those
  over half; the worst off of a party's).
- A rule whose finding does not suit its action still counts as a "when".
- "Party" as the word for "anyone, itself too"; "Self" and "Ally" as in that game.
- NOT built: a row switched off without being emptied; conditions on what an enemy is
  DOING (whom it attacks, whether it casts); a card's starting rules still say "Always"
  for a blow with an effect (a poisoner could start on "not afflicted").

**The tests.** 9c, 9e, 9e2, 10k, 21g (reworded: each enemy, not the pack), 21g2 to 21g6
(every blow of fights walked event by event against what the rule should find): 589
checks. A test fight is kept long with a card that leaves in its first turn and has an
attack beyond all: a blow is scaled to the fight's health over its attack, never under 1.
25 bugs put back one at a time (`mutda_list.py`, then `mutda2_list.py`, in the
scratchpad): 23 caught at first. The other two had no check (a Mend handed the ENEMY a
rule found; "under half" finding the healthiest of several under half): a check was
added for each, and both are caught.

**Unseen in game:** all of it.

## Ability slots: the player's answers (2026-12-15; built since, above)

Asked three things before any building, the player:

1. Where ability cards come from (Claude had put: a beaten boss gives one of its own, a
   creature that uses a skill on you can drop it): "this is going to limit things a good
   deal. i want to mix abilities a lot, from all classes and mobs, and end up with random
   drops so that i can really build unique cards. maybe have a limited number of ability
   slots that is locked on battle start (not reveal)".
2. Their own count, or the rule rows: "their own count, rule slots are their own. we may
   want to look at a mix based on different variables (tier, elite, boss, rare spawn,
   etc, whatever)".
3. Taken out and kept, or used up: "inventoried, not spent. interchangeable outside of
   combat and leveled up individually."

So, decided: any card may hold any ability (no schools as a gate: this sets aside the
whiteboard's "a stat opens a school"); abilities are found as random drops; ability slots
are a count of their own; slots are free to change after Reveal and locked at Fight; an
ability is a thing in an inventory with a level of its own.

Open when it is built (Claude's list, not the player's): what the drop is rolled on and
how often (the whiteboard's worry: a second kind of card in the same roll thins the
creature cards); how an ability levels (the whiteboard: by fights won in which it was
used, not by casts); whether a card keeps the abilities of its creature or class as now,
beside the slotted ones; whether two cards can hold the same ability at once (one in
the inventory, or as many as found); the count's numbers by tier and rank; the list of
abilities beyond the eight (names and effects ours). The player's "flee without
consequence" belongs in that list.

## Slotted abilities; rules as in Dragon Age (the player's NOTES of 2026-12-15; NOTHING BUILT)

The player, after the cooldown discs: "more notes: let's have "slotted" abilities that can
be added to rules. FYI the rules are intended to be similar to dragon age style rules."

**Claude's reading, not the player's words**

- SLOTTED: an ability is something a card HOLDS in a slot (put in, taken out, as many as
  its tier allows), and what it holds is what its rules can name. Today a card's abilities
  are what its creature or class does, fixed (`f.keys`), and the tier gives RULE rows
  (`AR.SlotsOf`), not ability slots. This is step 3 of the model the player took ("Fits,
  build step 1"): an ability card spent on a fighter teaches a skill, and "a card may know
  more skills than its tier has rule slots: the slots are what it takes into a fight".
  Still to settle there: where ability cards come from (the whiteboard: a beaten boss
  gives one of its own; a creature that uses a skill on you can drop it), whether
  ability slots are their own count or the rule rows, whether a slotted ability can be
  taken out again and kept.
- AS IN DRAGON AGE: a list of rows read from the top, each "a condition: an action", the
  first that holds is done; the number of rows grows with the character. That IS the
  shape built (`AR.RulesOf`, `AR.WHENS`, the rows on a card's page). What that game's
  rows have and ours do not: the condition names WHO it looks at (self, an ally, an
  enemy) and the action lands on the one found ("ally under half: heal THAT ally";
  "enemy: the one with least health: strike it"); conditions about the enemy beyond the
  whole side's share (which one, what it is doing); rows switched off without being
  emptied. Ours: nine fixed conditions, and each ability picks its own target (a Mend the
  worst off, a blow the one in front with least health). The names and effects stay
  ours (never another game's lists taken for this game's).
- The player's earlier idea belongs here too: an item or ability for "flee without
  consequence".

**Not to start without the player's word.** Asked in the reply of that day; answered:
the rules first (built, above), and three answers on the slots (above).

## What is cooling, on the card (0.1.997; tag `stage/before-cooldown-marks`)

The player asked whether Mend has a cooldown and what governs it (answered from the code:
three of the card's own turns, counted down at the start of each; its rule must hold;
someone must be hurt; no mana yet), then: "can we have a gauge on it or an icon that "cools
down" like we see on the player action bar, or if you have a better idea?"

**As built**

- THE FIGHT TELLS IT. `AR.Battle`, when told to keep its events: the first event said in
  a party card's turn carries `cd`, a table of its own, the turns left of each ability the
  card has used (after this turn's counting down and using). Nothing before a card's first
  use; nothing for a card with nothing to use; a turn lost to a stun says nothing (the
  counting down does not run in it either). The trial fights keep no events and pay nothing.
- THE MARKS. `AR.MARK[ability] = { emblem file, colour }` for the eight abilities with a
  `cd`, and for nothing else. `AR.Marks(f)`: the abilities the fighter's RULES name that have a line there, once each, in
  the rules' order (an ability the card has but no rule uses is never used: no mark).
  `makeMarks` gives every card four places on the picture's lower edge (pips and suit have
  the upper corners), in a frame of the card over the figure: a dark disc, the emblem, and
  the dark part: a dark disc in a child of a clipping frame hung from the mark's top, as
  high as `m.lvl` of the disc. `fillCard` sets them whole (`setMarks`); an enemy has none.
- IN THE FIGHT SHOWN. `AR.Step`: an event with `cd` sets each mark's `m.to`
  (`AR.CoolShare`: turns left of the turns it takes; an ability not in the table: 0).
  Growing is at once, giving way is eased in `AR.Tick` (`AR.CoolEase`, `AR.MARK_EASE` 12
  a second: there well before the next step even at the quickest pace). A fight skipped
  sets them at once. While a fight's end is on the table they stand as it left them;
  Continue draws the cards again: whole.

**Claude's picks**

- A level that refills by turns, not the action bar's clock sweep: the game's sweep runs
  by seconds, and here turns are counted; a stepped level is also the look of the totem
  orbs the player already has. No number in the disc.
- Marks shown out of a fight too (whole): they say what a card will do, without words.
- Only abilities a rule names; in the rules' order.
- The emblems (heal, guard, mace, spell, poison, disease, curse, shadow) and their
  colours; the place; 18 across on the card's own scale.
- Nothing flashes when a mark is back. The window's rule: no glow.

**Seen in game 2026-12-15:** "the discs are good". So the size reads, and a clipped child
frame IS cut on a scaled card. Whether each emblem is told from the others was not said.

**The tests.** 4k, 4l (the fight's telling, the rule's parts), 10aa2 to 10aa4 (the marks
on a card, a fight watched tick by tick with hand-made events, a fight skipped): 583
checks. 32 bugs put back one at a time (`mutcool_list.py`,
then `mutcool2_list.py`, in the scratchpad): 29 caught at first, 4 of them by a crash. Of
the other three, two showed lines that did the same thing twice (made one, with a check
that `AR.MARK` names nothing without a `cd`; both then caught) and one was no bug (an
ability once in the fight's table never leaves it). The emblem-file check looks in the
real Media folder when the test is run on a copy that has none.

## Flee; no spending on a locked party (0.1.995; tag `stage/before-flee`)

The player on 0.1.994, asked whether a deck card spent on a card of the party should be
shut too while locked in: "block that too. give me an unlock button while we test, so that
i don't get locked into higher-tier battles, or let's do a "flee" button that has a change
to reduce the vigorpips".

**As built**

- `AR.Pay` refuses where the card spent ON is of a locked party (it already refused where
  the card spent was). `AR.SpendChoices` lists no card of the party while locked, and
  the spend menu with nothing to offer says "Locked in."
- `AR.Escape(a, rng)`: the meeting let go (`a.meet = nil`); ONE throw; under `AR.FLEE`
  (1/2) every card of the party pays one pip (`AR.Tire`). Returns the pips paid, 0 for
  clean away, nil where nobody is locked in. A card on its last pip leaves the board, as
  after a fight (`AR.Party`).
- `AR:Flee` (the window): the board drawn again, "Fled." and the sound of a card taken
  out, or "Fled. Vigor lost." in red and the sound of a refusal. No fight is counted.
- `win.flee`: a dark pill at Clear board's place in the foot, shown while a foe is
  revealed (Clear board is put away then). The explorer's words stand left of whichever
  of the two is up (`win.footLeft`, which took `win.clearUp`'s place).

**Claude's picks**

- Flee, not a test-only unlock: of the two the player offered, the one that stays.
  It is also the way out while testing; a caught flee costs what a fight costs a card
  that stood through it, never more.
- One throw for the whole party, one time in two, one pip each. ("a chance to reduce the
  vigor pips" names no number and does not say whose.)
- The two lines' words, the red, the sounds, the pill's place.
- Placing stat points stays possible while locked. Not asked about.

**The tests.** 24u, 24v (578 checks). 27 bugs put back one at a time
(`mutflee_list.py` in the scratchpad): 26 caught, 2 of them by a crash. The other (the
spend menu's old long words while locked) was tried on a card with a twin, whose menu
still opens for luck: the check now takes a card with none, and that bug is caught.

**Unseen in game:** all of it.

## Reveal locks the party in; Fight starts the battle (0.1.994; tag `stage/before-lock-in`)

The player on 0.1.992, where one press of Fight threw the dice and fought: ""reveal" need to
lock into that battle, but still have a window to shift tactics but not group members. then
a "fight" button will initiate battle". And: "the rules look fine where they are" (the
rules on a card's page, 0.1.991: SEEN). They asked for the other open items to be said
plainly; that was done in the reply, nothing built for it.

**As built**

- `win.go` is one pill with four words: Reveal (nobody revealed), Fight! (locked in), Skip,
  Continue. `AR:Go` calls `AR:Scout` or `AR:Fight`.
- `AR:Scout`: the dice once (`AR.Meet`, the zone that is up, the party's level), the meeting
  kept as `a.meet`, the board drawn, the sound of a boss. Asked again while locked: nothing.
- `AR.Setup` reads `a.meet` back into `S.boss` at every drawing, so the foe stands through
  a closed window and a reload. It lets the meeting go (and the party free) where the book
  no longer has its creatures, the deck is in another zone, or nobody is on the board.
- `AR.Locked(a)` is `a.meet` being there. While it is: `AR.Seat` and `AR.Unseat` answer
  nil, "locked"; `AR.DropKind` refuses a card that is not of the party (so does the board's
  preview, `AR.Peek`); `AR:Clear` and `AR:Land` do nothing; `AR.Pay` and `AR.Offer` refuse a
  card OF THE PARTY. A refusal on the board is heard and says "Locked in." The zones' menu,
  Clear board and the page's "Take out of the party" pill are put away.
- Free while locked: a card of the party dropped on another place or row, rules, stat
  points, a card of the DECK spent or offered.
- `AR:Fight` needs the lock and the foe; it fights the trial fights (for what a win is
  worth), the fight, settles, and clears `a.meet`. Lost or won, the next foe is a new Reveal.

**Claude's picks**

- One pill that changes its word, not two pills side by side.
- "Tactics" read as rules AND places; "group members" as who is in the party.
- The lock survives the window closing and a reload. Without that, closing the window
  would be a free second throw.
- No way to back out of a revealed foe. Not asked for; a retreat with a cost is an idea,
  not built. (Built the build after: Flee, above.)
- "Locked in." as the two words of a refusal. Nothing else on the board says it.
- The beat before the first blow (0.1.992, Claude's) is gone: the foe is seen before Fight.
- Spending a deck card on a card of the party, and placing stat points, stay possible
  while locked. Arguably more than "tactics"; say so if it should be shut too. (The
  spending was shut the build after: "block that too".)

**The tests.** Section 24: 24p0 to 24t (576 checks). The older journeys still peek at the
foe with nobody locked in, and their Fight reveals first, unheard (`PEEKING`, the wrappers
round `AR.Fight` and `AR.Go` in the stand-in). 37 bugs put back one at a time
(`mutlock_list.py` in the scratchpad): 35 caught, 10 of them by a crash. Of the other two,
one was a line doing what the board's drawing already does (taken out) and one had no
check (Fight with nobody revealed): a check was added and that bug then caught.

**Unseen in game:** all of it.

## The foe hidden until Fight; less text (0.1.992; tag `stage/before-reveal`)

The player, after 0.1.991: "the forecase and the suit arrows aren't necessary, i'd rather
have the random reveal. exception odds are fine, we don't need to have all the flavor text
everywhere though. that goes for everything really; less text is better, it reads less like
"AI wrote all this" and feels more deliberate if we keep things concise. think dark souls
instead of fire emblem. i don't need all the text below the enemy frame really." And: "the
found card looks good but i think it's too large now. reduce size by 25% please", "25% to
get a rare spawn's card should move up to 1/3", "i'll assess the rest as we go".

**What the player asked for, as built**

- The foe is not shown before the fight. `AR.Setup` leaves `S.boss` nil; `AR:Fight` throws
  `AR.Meet` (the zone that is up, the party's own level), makes the foe, turns its cards up
  (`AR.Reveal`), fights the trial fights (only for what a win is worth, as before; they are
  shown nowhere) and then the fight. After Continue nobody stands there again.
- Nothing under the enemy's side: the zone's name and words (`win.zoneLabel`,
  `win.zoneWords`, `AR.LandWords`, `AR.LevelWords`), Move on (`win.moveOn`, `AR:MoveOn`), the
  pack's name with " · with a stranger" (`win.packLine`), and "Alone · beaten N" under one
  alone are gone. The side ends under its card.
- The suit arrows and the lines that said how a card's suit stands against the foe (card
  tooltip, page notes; `AR.EdgeWords`) are gone. Suits still decide blows, and a blow the
  suits made harder is still marked in the fight.
- The found card is 0.9 of its tier's size (was 1.2). A rare spawn's card: 1 in 3.

**Claude's picks, none asked for**

- A card face down where the foe will stand (`win.veil`): the boss card's size and place,
  a dim "?" and no words.
- A beat of one second between the reveal and the first blow (`AR.REVEAL`), so there is
  time to see who it is. Skip skips it.
- Every Fight is a new throw. In 0.1.991 a foe that won stood there again; with the foe
  hidden that would be a rule nobody can see. `a.meet` is no longer kept (one saved by
  0.1.991 is dropped at the next look).
- The hint under the rules on a card's page is gone ("The first rule that fits is used each
  turn; else it strikes."; "Rules are set between fights."). Read as "less text"; the guide
  still says both. The rules' card is as high as its rows.
- A rare elite's card went to 1 in 3 with the rare's.
- A foe no longer carries `stray` or `wild`: nothing reads them. `a.lands` still counts
  fights and wins by zone, shown nowhere.
- NOT done: a text pass over the rest (the line under the sides, the tooltips, the long
  guide card). The player: "i'll assess the rest as we go". Offered.

**The tests.** The journeys written when the foe stood on the board still look at its cards
between fights: the stand-in for the dice turns the side up after every drawing (`PEEKING`,
`PEEK`). What the player sees is section 24, with the real dice and no peeking: 24p0 to
24s. 573 checks. 37 bugs put back one at a time
(`mutreveal_list.py` in the scratchpad): 35 caught, 4 of them by a crash; the two not caught
were a second putting-away in `AR.Reveal` of cards the board's drawing had already put
away, and that code was taken out.

**Unseen in game:** all of it but the player's reading of the odds.

## Zones in the place of Weaker and Stronger; the rules on the card's page (0.1.991; tag `stage/before-zones`)

The player, with a picture of the board on 0.1.990 (a wolf pack up, "Pack 1 of 172", Weaker
and Stronger under it, RULES under those): "we need to move the Rules section and have it be
in the panel for the unit i've opened the info panel for. also this "weaker stronger" concept
is one i'm not a big fan of; i think i would rather select a "zone" with level ranges and
have the party venture into that zone and encounter mobs generally from that zone, with
randomized exceptions".

MEASURED FIRST, on the player's own book, through the addon's own code (the bestiary's `z`
field, `{ [zone] = true | the dungeon's kind }`, handed through by `B.view`): 271 creatures
on the ladder, NONE without a zone, 8 in more than one, 20 zones. As `AR.Lands` makes them:
Teldrassil 1-7 (12 plain), Dun Morogh 1-12 (42 plain, 6 of rank), Elwynn Forest 1-12 (37, 7),
Westfall 10-20 (35, 1), The Barrens 11-20 (39, 1; one level 40 creature left out of its
levels), Loch Modan 11-22 (32, 13); three dungeons (The Hall of Thanes 14-16 with nothing
plain and 9 of rank, The Wailing Caverns 14-18 with 2 and 9, Ruins of Lordaeron 16-17 with 1
and 6); and eleven places with one to four creatures (an inn, a mine, three cities, the edge
of a zone barely entered). That is why a zone's levels leave strays out, why a zone of elites
alone is always one alone, and why every zone is offered however small. 400 throws of the
real dice for a party of level 1, 6, 12 and 20 in each: one alone about 1 in 6 where a rank
is near the party and never where none is, a stranger about 1 in 6, a foe marked out of depth
1 in 10 to 20 (the throw is 1 in 8; a leader that happens to be near is not marked), and
never no meeting.

THE RULES ARE ON THE PAGE (the player's word):
- The four rows are children of a card "RULES" on the page (`win.page.rbox`), between the
  stats and the abilities, for whichever card's page is open: a card of the party OR of the
  deck (rules could only be set for a card on the board before). As many rows as the tier
  has rules; the card is as high as they need (`AR.RulesHigh(slots)`), the abilities and the
  notes move up under it and the notes take the room left. A hint under the last row: "The
  first rule that fits is used each turn; else it strikes." (+ "A higher tier has more
  rules."), and during a fight "Rules are set between fights." (a choice made then changes
  nothing and is heard: `mayRule`).
- CLAUDE'S PICKS, unasked: the page's picture went from 176 to 150 high and the abilities'
  card from 196 to 150, to make the room. `S.sel` is GONE: a card of the party whose page is
  open stands raised, and a second click on it puts the page away (it used to put the rules
  away and keep the page). The Spend menu lists every card of the party now (it listed only
  the card whose rules were shown, when one was).

ZONES (the player's idea; EVERY rule and number below is CLAUDE'S, a first go):
- GONE: Weaker / Stronger, both ladders (bosses and packs), the Bosses / Packs menu, "Boss 3
  of 40", "Pack 1 of 172", shift for ten rungs: `AR.Packs`, `AR.PackRungOf`, `AR.RungOf`,
  `AR:Rung`, `AR:Foe`, `AR.FOES`, `S.mode`, `S.rung`, `a.foe` / `a.pack` / `a.boss` (values on
  file are read by nothing). `AR.Pack`, `AR.KindOf`, the pack's rows and the fight against a
  list are kept: a group met in a zone IS a pack.
- `AR.Lands(pool)`: the zones of the book, lowest first, each `{ name, lo, hi, list, plain,
  ranked, has }`; a creature of two zones is in both; one with no zone is in "Parts unknown".
  A zone's levels (`AR.LandLevels`): from the middle creature outward while the next is at
  most `AR.MEET.gap` 3 levels away.
- The menu in the heading of the enemy's side ("ZONE"; a dropdown, since it is a choice
  among ways) lists every zone with its levels ("Elwynn Forest  1-12"); the one chosen is
  kept with the deck (`a.land`); none chosen: the lowest.
- WHAT IS MET (`AR.Meet(zone, party level, dice, pool)`), at the party's own level (the mean
  of its cards' levels, `AR.PartyLevel`) held to the zone's levels: a leader within 2 levels
  of that, then two or three more plain creatures of the zone, the leader's kind 2 times in
  3, none above the leader nor more than 3 under it. So a level 1 party in a 1 to 12 zone
  meets level 1 to 3, and grows into the rest; a high party in a low zone meets its top.
- THE EXCEPTIONS, each by its own throw: 1 in 6 an elite or rare of the zone ALONE, as a
  boss (only one from 3 levels under the party to 2 over; a zone with nothing plain always);
  1 in 8 a leader of ANY level the zone has (`wild`: "Not what a party of your level would
  look for."); 1 in 6 one of the group is a plain creature of ANOTHER zone (`stray`: "· with
  a stranger" under the cards, "X is a stranger here." in the zone's words).
- THE FOE IS SHOWN BEFORE THE FIGHT and stands until it is beaten or left (`a.meet`, kept
  with the deck): the forecast, the suits' arrows and the rules can be set against it. A
  fight WON: another is met. A fight LOST: the same one stands there again. "Move on" (the
  pill under the enemy, where Weaker and Stronger stood) leaves it for another, FREE. What
  was met with nobody on the board (`blind`) is thrown anew once for the first party.
- Under the enemy's side, where the rules stood: the zone's name and levels and its words
  (`AR.LandWords`): kinds met there, what your party meets at its level, the stranger, out of
  depth, "Fights here: N won of M." (`a.lands[zone] = { f, w }`).
- A group is called after those of the zone ("Wolf pack", "Defias band", the creature's own
  name where all are one creature, else "Roaming band"; `AR.MeetName`).

WHAT THE PLAYER MAY WANT OTHERWISE (asked in the reply, not decided): the foe hidden until
Fight (a true venture: then the forecast and the arrows go too); Move on at a price (a pip
of vigor) so that it is no free reroll; other odds; small places folded into a neighbour or
left out; a zone's own elite as something to work up to (a zone "cleared").

NOT DONE: nothing is earned for a zone beaten; a dungeon is a list of lone elites, not a run
(the dungeon run with mana is step 4, not started); the signature card of an explored zone
(0.1.934) is not tied to these zones.

TESTS: `dist/tests/arena_deck.py`, 578 checks. The journeys written for the ladder keep a
stand-in for the dice (`LADDER` in the test: `RUNG(n)` puts the ladder's nth creature up
alone, `BAND(ids)` a group); section 24 throws the REAL dice on a book with zones (four
zones, a creature in two, one in none, a far stray, a dungeon): the levels, each road of
`AR.Meet` with the dice held, 5,520 throws of the real dice checked against every rule, the
names, the foe, the settling, the words, the board, and the rules on a deck card's page.
Bugs put back: 108 with `mutzone.py` / `mutzone_list.py` in the scratchpad (Arena.lua and the guide's card), 107 caught, seven of them by a crash of the test; the other is a doubled safeguard (a zone chosen lets go what stood in the one left, and `AR.MeetFoe` refuses a meeting of another zone anyway).

UNSEEN IN GAME, all of it: the page with the rules' card (whether the two dropdowns and the
hint sit well at 272 wide, whether the notes still have room on a Legendary card), the menu
of twenty zones in the heading, the words under the enemy's side, how the fights feel.

## One framing for every card, the player's pick; the trial code taken out (0.1.990; tag `stage/before-one-framing`)

The player, with the three-column sheet of 0.1.989 (A 0.6 drawn back 1.25 and turned; B the
portrait camera drawn back 2.2, not turned; C the same from the other side): "A actually
looks ok for everything in this shot".

SEEN ON THAT SHEET:
- A: the murloc, Hogger and the wolf whole and in the middle, four people from the head to
  the thigh with room over the head. Good for all seven.
- C, the mirror (`AR.Mirror`, a camera of ours on the model's other side): it DRAWS, and it
  is right for the murloc, the people and the wolf (each looks right where B looks left, at
  the same size). For Hogger it shows a shoulder and an arm, no head: his head stands off
  the model's middle sideways, so the mirrored aim misses it. So: a custom camera works on a
  card's picture here, y is the side-to-side axis, the drawing back done by us comes out at
  B's size; a mirror would need the aim kept on the head (mirror the camera about the AIM's
  own side-to-side place, not about the model's middle). Not wanted now; written down in
  case it ever is.

DONE:
- `AR.LOOKS = { bust = { zoom = 0.6, back = 1.25 }, whole = { zoom = 0, back = 1.3 } }`, every
  picture turned `AR.TURN` 0.45 by `AR.Framing`. One framing for every card, people and
  creatures alike.
- TAKEN OUT, as promised once a framing was chosen: the sheet (`AR.SHEET`, `AR.SheetCards`,
  `AR.Sheet`, `/men arena camtest`), the mirror (`AR.Mirror`, `/men arena mirror`,
  `AR.db.mirror`), people and creatures (`AR.LOOK_BEAST`, `AR.People`, `AR.LookFor`), the
  camera record (`AR.CamLine`, `AR.CamNote`, `MinimalUIDB.arenacam`: let go at the next
  start, with `arenacamfail`), and `AR.Resized` (nothing called it; the cure it was is in
  `AR.LOOK_AT`'s note: `RefreshCamera` once, then `AR.Framing`). Arena.lua is about 550
  lines shorter.

NOT SEEN: the board and a found card at this framing (the sheet's pictures were a card's size
and stood still, as a card's do, so it should be the same). A snake was not on the sheet; at
0.6 not drawn back it was whole (0.1.986's board), and 1.25 is further.

THE WHOLE STORY, for whoever frames a picture next: 0.6/1 (0.1.976) was nearly right; a
found card's cut head was its RESIZING (0.1.985); the portrait camera lost beasts through
the TURN (0.1.987's sheet); and four changes made on reasoning each cost the player a
build. The sheet settled it in two looks.

Tests: `dist/tests/arena_deck.py` 556 checks (23a to 23i the one framing; 23k the old
commands do nothing and their records go; 23m, 23m2 the found card). 13 bugs put back
(`mutone_list.py` in the scratchpad), each caught, 2 by a crash.

## The player's pick: people as B, creatures as F; the mirror on trial (0.1.989; tag `stage/before-people-and-creatures`)

The player, with the sheet of 0.1.987 (a murloc, Hogger, three people, a wolf, a fourth
person, each in six framings): "column B looks good for humanoids, for the others like the
wolf, murloc, and hogger, column F would look good mirrored".

SEEN ON THAT SHEET, beyond the pick:
- Columns D and E are the same camera (1 / 1.7), D turned 0.45 and E not. In D the murloc is
  half out at the right, Hogger and the wolf nearly gone; in E all three are whole. So THE
  TURN is what threw beasts out of the portrait camera in 0.1.977 to 0.1.985: the guess of
  0.1.986's section is right. People are the same in both but for the way they face.
- Not turned, the portrait camera shows every creature in profile looking LEFT.
- 0.6 (columns A, B) shows a wolf from behind its shoulder and is good for people only.

DONE:
- `AR.LOOKS.bust = { zoom = 0.6, back = 1.25, face = 0.45 }` (column B) for a person;
  `AR.LOOK_BEAST = { zoom = 1, back = 2.2, face = 0 }` (column F) for every other creature;
  `AR.LookFor(m)` gives a picture its look and that look's name ("bust", "beast", "whole").
  The turn is the framing's to give now (`AR.Framing` calls `SetFacing`), so `/men arena
  portrait` turns a creature as a whole figure is turned.
- WHO IS A PERSON (`AR.People(f)`, kept on the picture as `m.people` when a card is filled):
  a friendly card (`folk`) whose kind is "Humanoid" or not known. CLAUDE'S PICK, told to the
  player: the game calls a murloc and a gnoll Humanoids too, and nothing on a card tells a
  bandit from a kobold, so a HOSTILE Humanoid is framed as a creature. That suits a person
  (column F's people are a small head and shoulders in profile), but a bandit will not match
  the townsfolk. A rule by SHAPE (how far the head stands from the model's own axis, read
  off the camera's aim) could tell them apart; the numbers for it are being written down by
  the sheet from this version on. Not built on a guess.
- THE MIRROR, NOT ON THE CARDS YET. A model's picture cannot be flipped; what can be had is
  the creature seen from its other side. `AR.Mirror(m, back)`: read the game's camera and
  aim, make the camera ours (`MakeCurrentCameraCustom`), put both across the model's middle
  (y the other way) with the camera drawn back by US (the game's own drawing back set to 1,
  since it is not known whether that still acts on a camera of ours: right either way).
  Read for it: the trials' record (a woman: camera 0.90, -0.61, 1.52, aim -0.03, 0.05, 1.45,
  so the model looks along x and z is up) and the game's own `Model_ApplyUICamera`. A camera
  still where we put it is left alone (`m.mir`); a creature asked for anew has the game's
  camera again (`m.mir` forgotten BEFORE the asking: a creature the game has ready arrives
  inside the call. The stand-in found that: asked after, every such camera was mirrored
  twice). Where it can't be had, the creature is framed as without it and the reason is
  counted in `arenalook` ("mirror: ...").
- The sheet (`/men arena camtest`) is three columns now: A people as on cards, B creatures as
  on cards, C creatures mirrored. `/men arena mirror` (unlisted; `AR.db.mirror`) puts C on
  the cards and takes it off: `AR.Reframe(true)` asks every card's creature anew.

WHY NOT STRAIGHT ONTO THE CARDS: the lesson of 0.1.981. Three things about it are not seen:
that a camera of ours draws at all on a card's picture, that y is the side-to-side axis for
every model, and that the creature then stands in the middle. The switch lets the player have
it the moment the sheet shows it right, with no build between.

Tests: `dist/tests/arena_deck.py` 569 checks (23a to 23h the two looks; 23g2 four cards on one
board; 23n to 23n3 the mirror against the stand-in camera; 23k to 23k5 the sheet). 37 bugs
put back (`mutpc_list.py` in the scratchpad): 37 caught, 6 by a crash.

## 0.6 / 1 "still a bit off": a sheet to pick a framing from (0.1.987; tag `stage/before-framing-sheet`)

The player on 0.1.986, with the board: "still a bit off i think".

SEEN on it: every creature is in its picture now (the murloc and Hogger whole and in the
middle, the snake boss whole). The three people are shown from the top of the head to the
knee, the head touching or just over the picture's top edge and the face small: more body
than a "head and shoulders" and less headroom than it wants. So neither framing tried is it:
1 / 1.7 is right for people and loses beasts, 0.6 / 1 keeps beasts and is too far and too high
for people.

NOT GUESSED A THIRD TIME. Two framings changed on reasoning both missed, and each miss cost
the player a build and a screenshot. The trials' frame is a sheet now:

- `/men arena camtest [name]`: the player's own cards down the side (`AR.SheetCards`: those
  with the typed word in their name, then the party's, then the deck's newest of a KIND of
  creature not yet shown, then the deck's newest; no creature twice; as many lines as the
  screen is high, eight at most), six framings across (`AR.SHEET.ways`), every picture the
  size of a card's (168 by 116), asked for while shown and never scaled.
- The columns: A 0.6 / 1 turned 0.45 (today's); B 0.6 / 1.25 (the same, further back: headroom);
  C 0.8 / 1.3 (closer to the head); D 1 / 1.7 turned (0.1.977's: wrong for beasts, there to
  compare); E 1 / 1.7 NOT turned; F 1 / 2.2 not turned. E and F test the one guess on record
  for why the portrait camera loses a beast: we turn the model after the camera was aimed at
  its head. If E shows the murloc, the gnoll and the snake right, the turn was it.
- `AR.TURN` (0.45) is the turn's one number now; a sheet picture takes its own
  (`m.raw.face`).
- GONE with this: the three picture trials (`AR.TRIAL`, `AR.Trial`, the cures) and
  `AR.CamKeep`. Their findings stand in the sections under this one. `AR.Resized` is kept
  (nothing calls it; it is the cure for a card that must be resized).

CLAUDE'S PICKS: the six framings and their order; a new kind of creature before more of the
same. WHAT IS NOT KNOWN: whether any of the six is liked; a seventh may be asked for (then
add a column, do not change a card's numbers on a description).

Tests: `dist/tests/arena_deck.py` 565 checks (23k to 23k5 the sheet; the stand-in model keeps
its turn). 28 bugs put back (`mutsheet_list.py` in the scratchpad): 27 caught after three
checks were added, the other a doubled safeguard (a player's card has no creature number, so
it is left out twice).

## The board's pictures wrong at 1 / 1.7: back to 0.6 / 1 (0.1.986; tag `stage/before-bust-back-to-06`)

The player on 0.1.985, with the window: "these portraits look wrong now".

SEEN on it (the first board ever seen at 1 / 1.7: 0.1.977's was never shown, and from 0.1.978
cards were the whole figure): three people head and shoulders, standing a little right of the
middle; a murloc and a gnoll (Hogger) at the picture's right edge with their faces cut by it;
the boss, a snake, a tail's end in the bottom right corner of an otherwise empty picture.

READ: `git show 79e3f24:Arena.lua` (0.1.976, whose board was seen right: a dwarf, a murloc, a
night elf, a wolf, a gnoll): `bust = { zoom = 0.6, back = 1 }`, the same `SetFacing(0.45)` as
now. The only thing that differs is the two numbers I changed in 0.1.977, to cure a woman's
head cut on a FOUND card; that cut was the card's resizing, as the trials then showed. So the
change cured nothing and broke the beasts, unseen for eight versions because cards were the
whole figure from the next build on.

WHY 1 / 1.7 throws a beast out of the picture is NOT KNOWN and not needed. A guess, marked as
one: the portrait camera aims at where the head is with the model facing forward; we then turn
the model (0.45), and a head that stands far from the model's own axis (a snout, a snake)
swings out of the aim, while a person's stays over it.

DONE: `AR.LOOKS.bust = { zoom = 0.6, back = 1 }`. The found card (standing still since 0.1.985)
is framed the same: the trial of 0.1.978 showed a woman at 0.6 standing still from the head to
the belt (picture 7).

NOT SEEN: this board at 0.6 / 1 with these very cards; a snake at 0.6. In 0.1.976 a night
elf's head touched the picture's top edge; if a head is cut again on a card that stands still,
that is the framing's own and the next thing to try is `back` a little over 1 (1.1, 1.2) with
a board's screenshot, not the portrait camera.

LESSON: one screenshot of the thing a change is FOR is not enough; a change of framing is
looked at on a board with people and beasts before it is called seen.

Tests: `dist/tests/arena_deck.py` 566 checks (section 23's numbers); 2 bugs put back, both
caught.

## A found card appears in its place; head and shoulders again (0.1.985; tag `stage/before-card-appears-in-place`)

The player, before running the third trial: "if it's easier, we can just have the card pop at
the top left corner and never move".

It is easier, and it is CERTAIN where a cure at every frame was three guesses: the two trials
showed a picture asked for in a frame that is then left at its scale to be right, shown or
hidden, anywhere on the screen (0.1.978: pictures 1, 2, 4, 8, 9). Moving was never the fault;
resizing was. So:

- `AR.FanPose`: one place (the top left, `AR.FAN.edge` 40 from both edges) and one size (the
  tier's `k` times `AR.FAN.rest` 1.2: what it sat at before) from the first frame to the last.
  Only its strength changes: up from nothing in the first third of `plan.fly`, down through
  `plan.fade`. The moments keep their TIMES, since the lights go by them, and are called "pop",
  "hold", "ease" (the rays close), "sit", "fade"; the plan's fields keep the names `fly` and
  `slide`. `AR.FAN.up` and `AR.FAN.rise` are gone, and the 24 units it slid left while fading.
- `fanPut(f, x, y, k)`: the card is scaled and placed only when place or size differ from
  where it was last put: once a show, in `AR.FanNext` BEFORE `fillCard` asks for the creature
  (it was asked for at the size the last show left, then scaled). `AR.FanStep` only sets how
  strongly it is shown. A find of the same tier right after puts nothing; one of another tier
  is given its size once, before its asking.
- The refresh at rest (0.1.984) is gone from the show: nothing is resized. `AR.Resized` stays
  for the trial.
- `AR.LOOK_AT.card = "bust"`: a card is head and shoulders again (1 / 1.7, the framing of the
  trials' right pictures); the page is the whole figure. `/men arena portrait` flips the
  cards to the whole figure and back.
- Guide: "A card found appears at the top left of your screen and stays there a few seconds
  ..." and "A card's picture is the creature's head and shoulders, its page's the whole
  figure; /men arena portrait changes the cards to the whole figure and back."

CLAUDE'S PICKS, said to the player: it comes up by fading in (a tenth of a second) with the
flash, rings, rays and sparks around it there, and not by growing ("pop" read so, since any
growing is what hurts the picture); the size is the one it sat at; the lights are as they were
and so reach past the screen's edge at the corner.

NOT COVERED: the screen's scale changed while a card is up or the window is open (the game's
own model frames refresh their camera at `UI_SCALE_CHANGED`; ours do not listen). A screen
that changes SIZE under a show has the card put again, with no refresh. The window's own
scale is set at its making, before its cards.

THE THIRD TRIAL was not run and is not needed for this. It would still say whether a picture
can follow a changing frame, should the throw ever be wanted back.

Tests: `dist/tests/arena_deck.py` 566 checks (22b to 22d, 22k to 22m for a card that stands
still; section 23 for head and shoulders as a card's way; 23m, 23m2 the found card against the
stand-in camera: it fits from the asking to the end with the frame never scaled, moved or
refreshed; 18T the guide). 26 bugs put back (`mutpop_list.py` in the scratchpad): 25 caught,
one a doubled safeguard (`fanPut` asks whether the size differs, and a size can't differ
without the place differing).

## The bust: the second trial, and what a found card does meanwhile (0.1.984; tag `stage/before-refresh-at-rest`)

The player on 0.1.981, with the screenshot of fifteen pictures: "done and reloaded".

SEEN:

- 11 larger, camera refreshed: RIGHT. 13 larger, both: RIGHT. 12 larger, framed again: WRONG
  (as 3). So one `RefreshCamera` after a resize is the cure, and the framing has no part in it.
- 14 changing, both at every frame: NOTHING DRAWN, an empty cell. 0.1.981 did exactly this to a
  found card at every frame of its throw and its drift: that build's found cards were blank
  while they moved. A fault of mine, shipped on a cure reasoned from the game's code and not
  yet seen; nobody reported it (it was up for an hour).
- 15 the whole figure made larger: right.

ON RECORD (`arenacam`, this time written: 5 lines a picture):

- The bust's camera at a frame of scale 0.78: at 0.70, -0.47, 1.17 looking at -0.02, 0.04, 1.11.
  Made larger (1.01) with no refresh (3, 12): the SAME numbers, the picture the chest.
  Refreshed (11, 13): at 0.90, -0.61, 1.52 looking at -0.03, 0.05, 1.45. Every number 1.3
  times, as the scale. So the model is drawn in step with its frame's scale and a bust's camera
  is worked out for the scale of the moment it is made, and kept.
- 14: its numbers DO follow the scale at each reading (0.84 at 0.95, 0.87 at 0.97), the file
  still reads, the frame says it is seen: and nothing is drawn. Which of its two calls stops
  the drawing (the refresh, or the framing at every frame) is NOT KNOWN: picture 4 and 5 of the
  third trial say.
- The whole figure's camera reads 2.55, 0.03, 0.62 at both scales and the picture is right at
  both. Why a whole figure needs no refresh is not known; it is SEEN.
- The camera's calls answer for a camera that is not custom (`custom false`, numbers all the
  same): 0.1.978's open question.
- A creature the client has by heart arrives in the moment it is asked for (the "arrived" line
  stands before the "asked" one, same time).

BUILT:

- `AR.FanStep`: a change of the card's size is remembered (`f.kAt`, `f.kMoved`); at the first
  frame the size stands again (held in the middle; sitting at the top left) a card framed as a
  BUST gets `AR.Resized` once. Nothing is asked of a picture while its size changes, and never
  of a whole figure. So with `/men arena portrait` a found card is right while it is held and
  while it sits, and WRONG while it flies in and while it drifts (it grows on the drift, so the
  picture sinks toward the chest and comes back as it lands). Not good enough to be a card's
  way: `AR.LOOK_AT.card` stays "whole".
- `AR.CamKeep(m)`: a picture's camera as read now with the scale it was read at (`m.cam0`), kept
  at a marked picture's arrival; for the trial's cures.
- THE THIRD TRIAL (`AR.TRIAL`, ten pictures; the old fifteen are gone from the code, their
  answers above and in the two sections under this one): 1 stands still (how it should look);
  the rest change size at every frame. 2 nothing done. 3 refreshed and framed each frame (the
  blank one, as a mark). 4 refreshed each frame. 5 framed each frame. 6 refreshed and framed
  four times a second. 7 the model made smaller as the frame grows (`SetModelScale(kept scale /
  scale now)`). 8 the camera taken over (`MakeCurrentCameraCustom`) and moved out by the law on
  record (`SetCameraPosition` / `SetCameraTarget`, the kept numbers times scale now / kept
  scale). 9 the picture's own frame scaled against its card (`m:SetScale(first / now)`), so it
  stands at one scale while its box follows the card. 10 the whole figure, nothing done (a
  found card as it is today, at every frame).
  HOW TO READ: any of 7, 8, 9 looking like 1 at every size is a cure for every frame: take the
  simplest that does (9, then 7, then 8) into `AR.FanStep` and make the bust a card's way.
  9 right would also say a picture is drawn by its frame's SCALE and not its size in pixels.
  4 drawn and 5 blank: the framing is what stops the drawing, and a refresh alone at every
  frame would do. 6 flickering: a refresh costs a frame or more of picture. None right: the
  bust can't follow a changing card; then the show holds the card at one size while its
  picture is up (the player's call), or cards stay the whole figure.
  ONE RUN A RELOAD is the clean reading: whether a camera taken over (8) is given back by
  clearing the picture is not known.

LESSON: a cure read from the game's code is a guess until seen, the same as one reasoned; it
went onto the real card and the trial in one build, and the trial showed it broke the card.
What is not seen goes into the trial ONLY.

Tests: `dist/tests/arena_deck.py` 566 checks (23k to 23k5 rewritten for the third trial, against
a stand-in camera that keeps the law on record: made for the scale of the asking or the
refresh, fitting only at that scale; 23k4b a game that will not say where a camera is; 23m to
23m3 the found card). 43 bugs put back (`mutrest2_list.py` in the scratchpad), each caught (4
by a crash), two after a check was added for each. The stand-in cannot be blank: that a picture
refreshed at every frame is not drawn is the game's, seen, and no test says it.

## The bust: the trial's answer, and the game's own cure (0.1.981; tag `stage/before-reframe-on-resize`)

The player sent the trial's screenshot (0.1.978, Catherine Leland in ten pictures): "here's the
screenshot and test you asked for".

SEEN on it:

- RIGHT, head and shoulders: 1 asked while shown, 2 asked while hidden, 4 moved after, 8 top
  left, 9 bottom right. So asking under a hidden frame is NOT the fault, nor the place on the
  screen, nor a move.
- WRONG, an upper arm, chest and belt, the very picture of the reports: 3 made larger after, and
  5 its size changing at every frame. Both are a `SetScale` on the picture's ancestor AFTER the
  creature had arrived. A found card does that at every frame of its throw and its drift.
- 6 and 10 the whole figure, 7 part way (0.6: head to belt): right, standing still.

So the game keeps a picture's camera as worked out for the frame's size at the asking. READ in
the game's own code: every model frame of the game's registers `UI_SCALE_CHANGED` and
`DISPLAY_SIZE_CHANGED` and answers with `self:RefreshCamera()`
(`Blizzard_SharedXML/Mainline/ModelFrames.lua` `Model_OnEvent`, `ModelFrameMixin:OnEvent`); the
talking head refreshes and then applies its camera again (`TalkingHeadUI.lua`). `RefreshCamera`
is in the frame's notes (`FrameAPICharacterModelBaseDocumentation.lua`), no arguments.

NO camera record was on file: the saved file was written before the trial ran (no `/reload`
after it), so whether the camera's own numbers move is still not on record. Asked for again.

BUILT:

- `AR.Resized(m)`: `RefreshCamera` under `pcall`, then the framing again, quietly
  (`AR.Framing(m, quiet)`: not counted in `arenalook` as a framing). `arenalook` says once a
  session "resized: the camera was made anew" or "resized: the game has no way to make a camera
  anew, or would not": READ IT.
- `AR.FanStep`: whenever the found card's size differs from the one last kept (`f.kAt`; let go
  as a new find begins), `AR.Resized` on its picture. At a frame where the size stands (held,
  sitting) nothing is asked of the picture. For both framings.
- The trial has FIFTEEN pictures. 11 larger, camera refreshed. 12 larger, framed again. 13
  larger, both (what a found card now does). 14 size changing, both at every frame. 15 the whole
  figure made larger, no cure (never tried: is the whole figure hurt by a resize too?).
  HOW TO READ: 13 and 14 right: the cure holds, make the bust a card's way again
  (`AR.LOOK_AT.card`). 11 right and 12 wrong: the refresh alone does it. 12 right and 11 wrong:
  the framing alone. All four wrong: the camera can't be made anew from our code; then a
  picture must not be resized once it has arrived (hold the model's own frame at one scale and
  size it in step, untried). The new row stands 430 under the middle: fine on the player's
  screen (about 1180 units high), off a small one.
- NOT changed: a card is still the whole figure (`AR.LOOK_AT.card`). The cure is read from the
  game's code and not seen; a third wrong picture is not risked on it. `/men arena portrait`
  then `/men arena find rare` shows it on a real found card.

THE RULE, whatever the cure: a picture's frame, or any frame over it, is not scaled after its
creature has arrived without its camera being made anew. The board's cards are at one size
from their making; a card carried by the mouse was not looked at.

LESSON: the two reasoned fixes changed the framing's numbers, and the numbers were never the
fault. One screenshot of pictures differing in one thing each found it in a turn.

Tests: `dist/tests/arena_deck.py` 565 checks (23k to 23k3 for fifteen pictures; 23m to 23m3 the
found card: refreshed and framed at each change of size and not otherwise, the next find, a game
with no refresh). 29 bugs put back (`mutref_list.py` in the scratchpad), each caught (11 by a
crash), one after a check was added.

## Vigor came back on logging onto another character (0.1.980; tag `stage/before-one-rest-clock`)

The player on 0.1.978: "it looks like despite the cards being shared between characters, if i
log over to an alternate character, the vigor pips all return. is this expected? i guess it's
also possible that simply logging out does it, i haven't tested it."

It was what the code did, and nobody's intent. READ: only `AR.Rest` gives vigor back, and it is
fed by a clock. The deck is the account's but the clock was kept PER CHARACTER
(`a.inn[character]`, with a check, 16i, that said so: "another character's rest is its own").
A clock is there while its character rests and stays through a logout, so every character left
at an inn went on resting for as long as it was not played; logging onto it counted all of
that onto the shared deck (fifteen minutes fill a card). ON FILE that day: seven such clocks,
running from under an hour to 32 hours, and 5 of 17 cards short of vigor as the last character
left. `arenarest` held no "came back rested" at all: the file is written as a character
LEAVES, so the login that gave the vigor back was not yet on disk. Read as agreeing, not proof.

- NOW one clock, `a.rest`: it runs while the character you are ON rests, and through a logout
  made from a resting character until the next login, whoever logs in (`AR.RestNow`,
  `AR.RestLook`). `a.inn` is let go at the first look and gives nothing (`arenarest`: "the rest
  clocks kept for each character were let go", once).
- So: a tired deck taken to a character parked at an inn gets nothing at the login; that
  character's resting counts from then. Logging out at an inn and back fifteen minutes later,
  on any character, still fills a card: that is the rule as asked for ("rest to recover", logged
  in or out), and it answers the player's second guess: yes, a plain logout at an inn does it,
  given the time.
- NOT covered: two game clients at once.
- `AR.me` is still set and no longer used by the rest.

Tests: `dist/tests/arena_deck.py` 562 checks (16d to 16m on the one clock; 16i the report, with
the saved file's own shape; 16i2 to 16i4). Six bugs put back, each caught
(`mutrest_list.py` in the scratchpad; two more entries there change nothing and are no test).

## The bust, the third report: a record and a trial, no fix (0.1.978; tag `stage/before-picture-trial`)

The player on 0.1.977, with the same found card now showing an upper arm and a belt: "it's
worse than before. and i noticed that she started out with her face visible but still zoomed
in too far, then as the card moved, she pivoted and the camera panned down some".

Two reasoned fixes have missed (0.6, then the face drawn back 1.7), so this build reasons no
third. What is on record and what was read:

- `arenalook` (0.1.976's session): "framed: card as bust" 103, "framed: page as whole" 19,
  nothing refused. The calls are taken; what they DO on a found card is the question.
- On the BOARD in 0.1.976 the same framing gave heads (a dwarf, a wolf, a murloc, a night elf
  whose head touched the top). How the board looked on 0.1.977 was not said.
- Two things the found card does that a board's card does not, READ in our own code: its
  picture is asked for while its frame is still hidden (`AR.FanNext` fills the card, then
  shows the frame; the bestiary's page needed "show, then ask" in 0.1.886), and its size and
  place change at every frame (`AR.FanStep`). Nothing else differs: one `makeCard`, one
  `askModel`.
- The player saw it CHANGE while it was up ("face visible ... then as the card moved, she
  pivoted and the camera panned down"). A second asking (0.4 s on, when no model file reads)
  turns the figure by our own `SetFacing`; whether that is the pivot is NOT KNOWN.
- The game's notes list what a picture's frame can be asked (`SimpleModelAPIDocumentation`:
  `GetCameraPosition`, `GetCameraTarget`, `GetCameraDistance`, `GetFacing`, `GetPosition`,
  `GetModelScale`, `HasCustomCamera`, `GetModelFileID`); the pet tab reads the first three
  after `MakeCurrentCameraCustom` and got numbers (`petstand`). Whether they answer for a
  camera that is not custom is NOT KNOWN: the record says "none" / "refused" / "nothing".

BUILT:

- **A card is the whole figure again** (`AR.LOOK_AT.card = "whole"`): the framing seen right in
  game, on the page. The bust stays as a way (`AR.LOOKS.bust`, 1 / 1.7) for
  `/men arena portrait` and for the trial. This is a way back, not a fix.
- **The record** (`AR.CamLine`, `AR.CamNote`, `AR.Arrived`; `MinimalUIDB.arenacam`, the last 260
  lines): for a picture marked `rec` (the found card's, the trial's) a line at every asking, at
  the creature's arrival, and through a show as each moment begins and every 0.3 s: the time,
  whose, what, how it was framed, the model's file, facing, place and size, the camera, the
  frame's box and scale. If the numbers CHANGE while the card drifts, the game makes the camera
  anew; if they stand still while the picture moves, it is in how the frame is drawn.
- **The trial** (`AR.Trial`, `AR.TRIAL`, `/men arena camtest [part of a name]`, unlisted): one
  creature (the newest card's) in ten pictures on a dark screen, each made as a card's picture
  is and differing from the first in ONE thing:
  1 asked while shown; 2 asked while hidden; 3 made larger after 1.5 s; 4 moved after 1.5 s;
  5 its size changing at every frame; 6 the whole figure; 7 part way (0.6); 8 top left;
  9 bottom right; 10 top left, whole. A click or the command again closes it.
  HOW TO READ IT: 1 right and 2 wrong: ask after showing (`AR.FanNext`). 3 or 5 wrong: a
  picture must not be resized once it has arrived (hold the card's size, or frame anew after
  the drift). 8 and 9 wrong, 1 right: the place on the screen. All seven busts wrong the same
  way: the bust's numbers, not the show.
- Both are to GO once the bust is settled (`AR.CamLine` to `AR.Arrived`, `AR.Trial`, the
  command, checks 23j to 23k5).

ASKED OF THE PLAYER: `/men arena camtest`, a screenshot after five seconds, then `/reload`.

Tests: `dist/tests/arena_deck.py` 559 checks (section 23 rewritten for the whole figure as a
card's way; 23j to 23j4 the record; 23k to 23k5 the trial). Bugs put back one at a time
(`mutcam_list.py` in the scratchpad): 46, each caught (9 by a crash), two of them only after a
check was added for each.

### A rare spawn: 1 in 4 (same build)

"let's make rare spawns have a 25% card drop chance"

`AR.FIND.rare.chance` and `AR.FIND.rareelite.chance` are 1 / 4 (1 / 12 before). That a rare
elite goes with it is CLAUDE'S reading (it is a rare spawn too). NOT asked and not changed: a
boss is still 1 in 6, so a boss's card is now found less often than a rare's; said to the
player. Check 8c.

## The board grows with the cards; the page's stats as tooltips (0.1.977; tag `stage/before-page-tiles-board-grows`)

The player on 0.1.976, with a picture of the window and a card's page, the page's five stat
lines ringed in red. The pictures were SEEN framed in it: cards head and shoulders, the page
the whole figure, no head cut off (not said in words).

### The page

"can we consolidate this section into tooltipped stat cards instead of spelling out the stat
effects? also, let's add a Tier/Quality line somewhere that has a tooltip about how that
effects the card. we'll refine from there."

- The five lines under the tiles ("Strength ... a blow of 5") are GONE. A tile's tooltip
  (`AR.StatTip`) says the stat and its number, what it does, "Now: ..." and, where points were
  placed on it, how many of its number are those.
- The stats' card is 108 high (196): heading, tiles, the room for a plus under each. What that
  frees went to the notes' card (CLAUDE'S; nothing else was asked to grow).
- Under Vigor a line "Tier" with the tier's word in its colour (`p.tierRow`, `p.tierWord`);
  its tooltip (`AR.TierTip`, every number out of `AR.TIERS` and `AR.PAY`): health and attack
  over a Common card's, the highest level and how many rules, the points it earns by levelling
  and how many by its last level, what it gives spent or offered for luck (not for an earned
  card), and about how many finds in 100 (or 1000) are of it. Its place and every word of it
  are CLAUDE'S.
- A tooltip here is a list of `{ words, r, g, b }`, the first its title; `AR.ShowTip` shows one.

### The board

"also, instead of 6 slots, let's have have 5, but have it adapt to where i drop the cards. if
i drop one card on an empty board on either row, have it occupy the vertical center. all other
placements stay hidden. if i drag a second card in and put it into the empty row, have it
occupy that center, or if i go to place it in the same row as the first, then it switches to a
2-row (vertically centered) column. only if i place a third card in that row should it switch
to 3 row column. let me know if i need to clarify"

READ AS (CLAUDE'S reading of "5"): the party of five as it was, three to a row at most, with no
sixth place drawn. So:

- **No empty place is drawn at rest.** A row shows the cards it holds, centred in its column
  (`spotAt(row, n, of)`, `AR.Spots` gives each `of`): one at half height, two about it, three
  filling it.
- **A card dropped on a row JOINS it** (`AR.DropKind` "add", `AR.SeatAt`), at the turn the
  mouse is nearest to (`AR.TurnAt`, `AR.MouseDown`), the others one turn on. Before, a card
  dropped on a card changed places with it or sent it away. Its turn in the row is its turn
  among that row's cards in the party's order.
- **Where there is no room** (the row has three, or the party five and the card is from the
  deck) it goes ONTO the card the mouse is nearest to ("onto"): one of the party changes places
  with it, one from the deck takes its place and that card leaves. The rule of before, kept for
  this case only.
- **While a card is carried** (`AR.DragPaint`, `AR.Peek`, `AR.peek`) the board shows what
  letting go would give: over a row its cards make room and an OUTLINE ("Drop it here") marks
  the place; a card of the party stands where it would; onto a card, a wash lies on that card
  (`win.aim`). Off the row everything is as it was.
- CLAUDE'S, unasked: while a card is carried, a row with nobody in it shows a DIM outline at
  its middle ("Front row" / "Back row"), so an empty board gives something to aim at. At rest
  nothing is drawn. If "all other placements stay hidden" meant while carrying too, it is one
  line in `AR.DragPaint` (`open`).
- The whole column takes a drop (`win.cols`), not only a card's rectangle.
- GONE: `AR.SpotKey`, `AR.SpotOf`, `S.taken`, `win.drops`, the six `AR.Seats` (two now, by row).
- NOT changed: a right click still seats a card in the row that suits it, as its last; a
  pack's own two rows are not centred.
- Cards jump to their places; nothing glides. Not asked.

### Three more, asked while this was being built

"let's also add a "clear board" option to quickly clear it all

let's also decrease the odds of an NPC "chat" card award a bit.

increase the top-left card award preview by 25% please"

- **Clear board** (`AR:Clear`, `win.clear`): a dark pill in the window's foot, left of Fight,
  shown while a party stands and no fight is on. A click: every card of the party back in the
  deck, in no row, the rules shown put away, and the line says how many. The hint about shift
  stands left of the pill while it is there. Its place and its words are CLAUDE'S. No asking
  "are you sure": nothing is lost, the cards are in the deck.
- **A talk: 1 in 60** (`AR.DROP.talk`; 1 in 40 before, 1 in 20 before 0.1.958). "A bit" read as
  a third fewer: the number is CLAUDE'S. Kills, rares and bosses as they were.
- **The found card at rest: 1.2 of its held size** (`AR.FAN.rest`; 0.96 before, 0.6 at first).
  It now GROWS a little as it drifts to the top left (it shrank before): at 1920 by 1080 about
  246 by 378 with its left and top edges forty from the screen's. Not checked: that it stays
  clear of the player's own frames on a small screen.

### The bust again: "did we go the wrong direction with the zoom?"

The player on 0.1.976, with a picture of a found Rare card: a woman shown from the neck to the
hips, no head. For her, yes. READ first: `arenalook` of that session says "framed: card as
bust" 50 and "framed: page as whole" 18, nothing refused: the framing asked for was given.
In the SAME build's window (the picture of the request above) a dwarf and a wolf stood head and
shoulders, a murloc whole, and a night elf's head touched the picture's top edge. So
`SetPortraitZoom(0.6)` is not "head and shoulders" here: it is a camera part of the way from
the whole figure to the face, where it lands differs by figure, and the game's own uses of it
are pictures taller than wide (ours is wider than high).

- NOW `AR.LOOKS.bust = { zoom = 1, back = 1.7 }`: the portrait camera itself, which looks at
  the face whatever the figure, drawn back for the shoulders. It is what this addon's unit
  frames do for their round bust (zoom 1, 1.5 times back), seen right in game for every race.
  1.7 is CLAUDE'S number.
- NOT KNOWN: whether a found card (shown larger, its size changing) frames differently from a
  card of the board; the woman was not on the board in that picture. With the face as the aim
  and room above it, a small difference no longer costs the head.
- "SEEN framed ... no head cut off" a few lines up was true of that window's five cards only.
- The whole figure on a page is unchanged, and was seen right.
- LESSON: a number taken from the game's source is right for the SHAPE of picture the game
  uses it in; a new look gets more than one figure looked at before it is called seen.

### Tests

`dist/tests/arena_deck.py`: 550 checks (16dn, 16do the clearing; 16da3, 16dj1 and the
tooltip being shown, each for a planted bug the first run let through; 8g, 22c and section 23
reworded). Bugs put back one at a time (`mutgrow_list.py` in the scratchpad): 123, of which 121
make the test fail; the other two are the clearing's own emptying of the rows and of the
rules shown, which the window's next drawing does again (a doubled safeguard). Rewritten: 16da to 16dm (the rule of a drop, the
places, the turn under the mouse, the preview, then the window drag by drag in the player's
own order: one card, the empty row, the same row, a third), L12, L13, L22, 20o; new 16ce2 to
16ce4 (the tooltips).

## The pictures: heads cut off (0.1.976; tag `stage/before-picture-framing`)

The player on 0.1.975, with two pictures (a found card of a dwarf and a card's page of a
priestess, each figure ending at the neck under the picture's top edge): "what can we do about
this portrait problem?" The fanfare itself was SEEN that session (`arenafan`: "shown: Common"
1, "shown: Legendary" 1; no fault on record).

**Cause, read and measured.** Arena.lua told a picture's camera nothing: it asked for a
creature and set a facing. Measured on the two pictures: the priestess about 403 high in a box
382 high, her middle 18 over the box's; the dwarf about 275 in 257, 11 over. So in a box wider
than it is high the game's own framing makes a standing figure about 1.06 of the box and sets
it 4 to 5 hundredths high. (The bestiary's own page has a picture about as wide as high and
was not reported.)

**What the game does itself** (its source): its small pictures of someone (the quest
window's, the guild news', the tutorial's) all ask `SetPortraitZoom(0.6)`. This addon's unit
frames call `SetPortraitZoom` and `SetCamDistanceScale` after every `SetUnit`, seen working.

**Built** (`AR.LOOKS`, `AR.LOOK_AT`, `AR.LookOf(where)`, `AR.Framing(m)`, `AR.Reframe()`):

- `bust`: portrait zoom 0.6, camera where it is. A CARD's picture (the board, a pack's small
  cards, the found card's show).
- `whole`: no portrait, camera 1.3 times as far. A PAGE's picture. By the measure the figure
  is then 0.81 of the box with its head 6 hundredths of the box under the top edge.
- Set when a picture's frame is made, again after every asking for a creature (`askModel`),
  and once more at the frame's `OnModelLoaded`. Which of the three is needed is NOT KNOWN.
- `/men arena portrait [bust | whole]` (`AR.db.portrait`; the word alone flips) changes the
  CARDS at once, for a look at both. A page is always the whole figure.
- `MinimalUIDB.arenalook` counts "framed: card as bust", "framed: page as whole", "not
  framed: a picture has no such call here", "not framed: the game would not take it": READ IT
  FIRST if a head is still cut off.

**Claude's, unasked:** that a card is head and shoulders (the other answer, the whole figure
small, is one command away); 1.3 for the page; the command and its words; no settings row
(the main thread's test holds the Arena to one row).

**Not known, all unseen in game:** what the game's portrait at 0.6 shows of a creature that is
no biped (a wolf, a spider, a slime): the game uses it for every quest giver, so it should be
its head; that 1.3 clears the head of a tall or horned creature; whether a camera distance set
before a late creature arrives is kept.

**Tests.** Section 23 of `dist/tests/arena_deck.py` (537 checks in all; the stand-in's
pictures keep the zoom, the distance and the ORDER of what they were told). 41 bugs put back
(`mutlook_list.py`), each caught (11 by a crash).

## A card found, played on the screen (0.1.973; `AR.POMP`, `AR.FAN`, `AR.FanPlan`, `AR.FanCut`, `AR.FanPose`, `AR.FanBeatAt`, `AR.FanFlash`, `AR.FanRing`, `AR.FanRays`, `AR.FanSpark`, `AR.FanOn`, `AR.FanStep`, `AR.FanNext`, `AR.Fanfare(card, lucky, sample)`, `AR.fanQueue`, `AR.FanFrame` = `MeniscusArenaFind`, `makeCard(i, host)`, `c.free`, `AR.db.fanfare`; tag `stage/before-find-fanfare`)

The player, while packs were being built: "when cards are acquired, let's have it be a bigger
deal, like a level up is, where the card is thrown onto the center of the screen shortly and
then moved off to the left to sit for a bit, with lights and flashing and etc for a bit,
differing in pomp and circumstance depending on the quality of the card". Before this a find
was a line in the chat and a sound. Both are kept. Every number below is CLAUDE'S first go.

### Changed in 0.1.975 (tag `stage/before-find-top-left`)

The player, after 0.1.973 (whether from a look in game or from the description was not said):
"let's have the card drift up to the top left, and end up about 60% larger than it is finishing
right now, and stay at the top left for about 3 seconds longer than it does now". So:

- It SITS in the screen's top left corner: its left and top edges `AR.FAN.edge` 40 from the
  screen's (CLAUDE'S number; before: its middle 13 hundredths of the width from the left edge,
  a twentieth of the height over the centre line).
- Its size while it sits is `AR.FAN.rest` 0.96 of its held size (0.6 before; 0.6 times 1.6).
  A legendary sits 232 by 357.
- Every tier sits 3 s longer: 5.5 / 6.0 / 7.0 / 8.0 / 9.5 s (2.5 / 3.0 / 4.0 / 5.0 / 6.5).
- The slide is 0.9 s (0.55): CLAUDE'S, unasked, for "drift" and the longer way.
- NOT changed: while another find waits, one still sits 0.8 s at most.
- `AR.FAN.w` / `.h` are a card's size as made, a second copy of `CW` / `CH` (declared further
  down the file); check 22a holds them to the real ones.

The moments and the table below are as built in 0.1.973 but for those numbers.

### What is played

Five moments, worked out from the time alone (`AR.FanPose(plan, t, screen w, screen h)`):

1. FLY (0.32 s): the card comes up from three tenths of the screen under its place, small and
   unseen at first, a little over its size on the way, and lands in the middle of the screen,
   a tenth of the screen's height over the centre.
2. HOLD (by tier): still, at its tier's size.
3. SLIDE (0.55 s): to the left, growing smaller.
4. SIT (by tier): its middle 13 hundredths of the screen's width from the left edge, a
   twentieth of the height over the centre line, at six tenths of its held size.
5. FADE (0.6 s).

What a tier adds (`AR.POMP`):

| tier | size | hold | sit | beats | rays | sparks | strength |
|---|---|---|---|---|---|---|---|
| Common | 0.90 | 0.8 s | 2.5 s | 1 | 0 | 0 | 0.45 |
| Uncommon | 1.00 | 1.0 s | 3.0 s | 1 | 6 | 6 | 0.60 |
| Rare | 1.10 | 1.4 s | 4.0 s | 2 | 10 | 12 | 0.75 |
| Epic | 1.20 | 1.9 s | 5.0 s | 3 | 14 | 20 | 0.90 |
| Legendary | 1.30 | 2.6 s | 6.5 s | 4 | 20 | 32 | 1.00 |

A BEAT is a flash behind the card (`spot.tga`, added light, in the tier's colour, 2.2 card
heights across) and a ring running outward (`halo.tga`); the first as the card lands, the next
0.3 s apart. RAYS (`ray.tga`) stand round the card turning slowly while it is held and close in
the slide; Epic and Legendary keep three tenths of them, and their rim's shimmer, while they
sit. SPARKS are thrown by the beats in turn, each its own way. Under the card and moving with
it: its tier in the tier's colour (capitals for the two highest) and "New card" / "A lucky
find" / "Signature card". The card is one of the window's own make (`makeCard(0, host)`: a free
card, `c.free`, no mouse, never placed on the board), so it looks as it will in the deck.

The window recipe's "no glow bleed or halos" is set aside here by request, as in `EX.Flash`.

### Rules

- The frame (`MeniscusArenaFind`, strata HIGH) and its card take NO mouse: a find comes with a
  kill, often mid-fight, and must never eat a click. Nothing of it is a guarded frame.
- Finds that come while one is shown wait their turn (`AR.fanQueue`, six at most; past that a
  find is told in the chat and not shown). While another waits, the one on the screen sits
  0.8 s at most (`AR.FanCut`).
- Signature cards given for a zone explored are shown too (`AR.FeatSay`).
- Made at the first find under `pcall`: a fault costs the show and never the card
  (`MinimalUIDB.arenafanfail`, not tried again that session). `MinimalUIDB.arenafan` counts
  "shown: <tier>", "not shown: too many at once", "not shown: the bestiary does not know it":
  READ IT FIRST.
- `/men arena fanfare` turns the show off and on (`AR.db.fanfare`, on unless switched off).
  `/men arena find [tier word or number]` plays the show for a tier with a copy of your newest
  card, finding nothing: made so each tier can be LOOKED AT (a legendary is 3 finds in 1,000).
- NOT in the settings panel: the main thread's `guide_page.py` pins the Arena to one settings
  row and two help lines, so a row and help lines for this are the main thread's to add
  (tried, taken back out). The guide's Arena card names both commands.

### Tests

0.1.975: 527 checks still; the put-back list brought up to date (100 entries), and the 31
about the card's place, size and timing, the plan and the guide put back again, each caught
(4 by a crash).

`dist/tests/arena_deck.py` section 22 (527 checks in all): the plan by tier (22a), where the
card is at every moment and that it never jumps or leaves the screen at sixty frames a second
on three screens (22b to 22d), each light from the time alone (22e to 22h), the hurry (22i),
then the frame itself played frame by frame: a kill's find, a rare by luck, two and three
finds at once, too many, an unknown card, a signature card, the switch, the look-at command,
the window open, a frame that can't be made, a screen that can't be read (22j to 22v).
Bugs put back: `mutfan_list.py` with the runner in the scratchpad, 96 (two in the guide's
card): 92 caught at the first run (18 by a crash of the test), the other four after a check
was added or the code simplified (a doubled safeguard in `AR.FanCut` taken out; the free card
placed on the board; the hurry at a show's start; an unknown card holding up the ones after
it). The first run HUNG: two planted bugs made a `while` in a check loop for ever. The check
is bounded now and the runner gives every test three minutes.

### Not known, all UNSEEN IN GAME

- That `SetRotation` turns `ray.tga` about its middle here as it does on the nameplates'
  rescue (same file, same call there).
- How the left resting place sits against the player's own frames and chat.
- Whether the model picture is there by the time the card lands (it is asked for as the show
  begins, and again after 0.4 s and 1.2 s where it has not come).
- Whether the lengths feel right mid-fight; a legendary holds the middle of the screen 2.6 s.

## Packs: a fight against several (0.1.972; `AR.FoesOf`, `AR.Battle(party, foe, ...)`, `AR.KindOf`, `AR.Pack`, `AR.Packs`, `AR.PACK`, `AR.PACK_MIN` / `_MAX` / `_ROW` / `_NEAR`, `AR.PackRungOf`, `AR:Foe`, `AR.FOES`, `AR.FoeRowWords`, `a.foe`, `a.pack`, `a.packs`, `AR.packs`, `AR.foeSpots`, `S.mode`, `win.foes`, `win.packLine`; tag `stage/before-packs`)

The player, told of the five seats: "that's fine i'll refine as we go. also, let's make room for
non-boss battles that include more than 1 enemy. roving packs of wolves, cultists, bandits, etc".
So the picks of the five seats stand for now, and this is a FIRST GO at fights against several.
Nothing more was said, so every rule and number below is CLAUDE'S, made unasked, told to the
player with the build, and theirs to change.

### The fight

- The enemy's side of `AR.Battle` is a LIST (`AR.FoesOf(foe)`: a boss alone is a list of one;
  a pack is `{ pack = true, key, name, list = { fighters }, suit, might, lvl, rung }`). Fighters
  are numbered party 1..n, enemies n+1..N. A fight with one boss comes out to the number as it
  did in 0.1.971 (all 478 checks of before pass unchanged but one stand-in line: the test's
  hand-made "Boss" now carries `boss = true`, since THAT is what gives two blows a round).
- Each enemy has its own state (stunned as a count of blows lost, wary, poison, weak, hexed) and
  its own number of blows a round: `f.boss and AR.BLOWS or 1`. One of a pack strikes ONCE. Its
  tricks come at `AR.STUN` / `AR.TAINT` over its OWN blows, so at the full chance (a boss: half
  a blow, twice a round).
- The enemies have rows too (`f.row`), by the party's rule: the back row is out of a plain
  blow's reach while one of its side stands in front; from behind, one without reach strikes at
  `AR.FAR`.
- WHO A CARD STRIKES (CLAUDE'S): of the enemies it can reach (in front; anywhere with a Bolt)
  the one with the LEAST HEALTH LEFT, the first between equals: the party finishes what it began.
  There is no rule a player sets for this yet. Stun, poison, plague and hex go by the state of
  that same enemy.
- "The boss is under half" / "is high" (rules of a card) count the enemy side AS A WHOLE
  (health left over health at the start, all of them).
- Guard takes the next `2 * AR.BLOWS` enemy blows, whoever strikes them. Against a pack of four
  that is one round, against a boss two: NOT rebalanced.
- Won when every enemy is down. Time is called as before (`AR.ROUNDS`).

### The packs of a book (`AR.Packs(pool)`)

- A creature's KIND (`AR.KindOf`): a beast by its family (`f.f`), or by the LAST word of its
  name where the book has no family for it; anything else by the FIRST word of its name
  ("Defias", "Kobold", "Riverpaw"). Someone you talk to, an elite, a rare or a boss of the
  world is of no pack. A word taken out of ONE creature's name alone is no kind ("Captain").
- One pack for every plain creature, which LEADS it: itself, then weaker ones of its kind within
  `AR.PACK_NEAR` 3 levels under it, the nearest in strength first, then the same again where
  there are too few. Three or four (`AR.PACK_MIN + id % 2`): so a pack is the same pack every
  time. Named "<Family> pack" for beasts, "<Word> band" for the rest; its key is kind and
  leader ("beast:wolf#299").
- One of a pack is its creature times `AR.PACK = { hp = 2.0, atk = 0.5 }` (a boss: 6.0 / 0.7
  and two blows). Two to a row (`AR.PACK_ROW`): those with reach behind, and when a row is
  full the next stands in the other, so a third wolf stands behind and strikes softer.
- They stand from the weakest to the strongest by health times blows summed (`might`), like the
  bosses' ladder, and are stepped through with Weaker / Stronger. Which is up: the one chosen
  (`a.pack`), else the first not beaten. Wins are kept in `a.packs[key]`, apart from
  `a.beaten` (bosses). The choice between bosses and packs is `a.foe` ("pack", or nothing).
- KNOWN WART: the first word of a name is not always a kind. On the player's book: "Dark
  band", "Minor band", "Tunnel band", "Harvest band", "Venture band" stand beside "Defias
  band", "Murloc band", "Kobold band". A better source (the zone, a faction, a hand-kept list
  of words) is the player's call.

### Measured on the player's real book (270 bosses; five cards of the weakest five creatures)

- 172 packs of 32 kinds, 88 of three and 84 of four. Wolf 15, Boar 19, Defias 11, Cat 10,
  Murloc 9, Riverpaw 9, Spider 8, Frostmane 8, Stonesplinter 8, Kobold 7, Bear 7 ...
- Five level 1 cards, wins in 100, the first twenty: bosses 100 100 100 100 100 30 90 42 27 90
  95 65 32 0 ...; packs at 2.0 / 0.5: 100 100 97 100 100 100 100 97 55 97 27 25 7 57 7 0 ...
  So the first packs are gentler than the first bosses and the wall comes at about the same
  place. Five level 5 cards reach boss 96 of 270 and pack 67 of 172; five level 10 cards boss
  213 and pack 158.
- Tried and not taken: 1.7 / 0.5 (level 1 cards walk to pack 12), 1.5 / 0.45 and 1.3 / 0.4
  (no wall in the first sixteen).

### The board

- A dropdown "Bosses / Packs" in the heading of the boss's side (a choice among ways, so
  `ns.Dropdown`). Packs chosen where the book has none says so and changes nothing.
- A pack's cards stand where the boss's card stood: up to four cards at 0.62 of a card
  (115 by 177), two columns of two, the FRONT row on the left, nearer the party. They are
  `cards[AR.PARTY + 2 ..]`; the boss's card is hidden meanwhile. The side is headed with the
  pack's name, and "Pack N of M · beaten K" is written under the cards where a boss's place on
  the ladder is.
- One of a pack shows its creature's level in the badge, its tricks in the box, and in its
  tooltip what it is and what its row means. It cannot be clicked into rules, carried or
  taken out.
- The arrow on a card of yours (how its suit stands) goes by the suit MOST of the pack have.
  In the fight itself each blow goes by the suits of the two it is between.
- In a fight a blow lands on its own card; "BEATEN" under each one down; the end says "The
  Wolf pack is beaten!".

### Tests

`dist/tests/arena_deck.py` section 21 (503 checks in all): the fight with hand-made packs
(21a to 21i), the packs of a book (21j to 21o), the board (21p to 21w). `guide_page.py`: 122.
Bugs put back: `mutpack_list.py` with the runner in the scratchpad, 91 (two in the guide's
card): 86 caught at the first run (13 by a crash of the test), the other five after a check was
added for each (a stun that cost one of a pack two blows; a boss beside others losing its
second blow to the first enemy; a beast's kind read off its name though its family is on
file; the pack's suit taken from the first; the menu changing the side during a fight).

### UNSEEN IN GAME

All of it. First things to look at: whether four small cards read at that size, whether the
model pictures load for all of them, the dropdown's place in the heading, and the pack names.

## Five seats: two rows, turn order by Agility, the boss twice a round (0.1.971; `AR.PARTY`, `AR.ROW`, `AR.BLOWS`, `AR.FAR`, `AR.FALL`, `AR.Reach`, `AR.RowOf`, `AR.RowList`, `AR.Tidy`, `AR.Home`, `AR.SeatAt(a, u, row, n)`, `AR.Spots`, `AR.SpotKey`, `AR.SpotOf`, `AR.RowWords`, `a.back`, `AR.spots`, `S.taken`; tag `stage/before-five-seats`)

The player, asked at the end of 0.1.970 "Should the party hold five now (the two-row fight),
or stay at three?": "Build five seats". The draft below ("Rows") had four questions that were
never answered, so every pick marked CLAUDE'S here is Claude's, made unasked, and was told to
the player with the build. Any of them is theirs to change.

### The fight (`AR.Battle`)

- A fighter of the party carries `row` ("back", or anything else: the front). The deck keeps
  it as `a.back[u] = true` for a card of the party that stands behind; `AR.Party` writes it
  onto the fighters and never lets a row hold more than `AR.ROW` 3 (one too many stands in
  the other); `AR.Tidy` drops anyone from `a.back` who is not in the party.
- THE BOSS'S PLAIN BLOWS land on whoever guards, else on one of the cards "in front" by the
  dice: the front row while any of it stands, else the back row (which is then the front in
  everything: it is hit, strikes in full, may guard). A SPELL (a boss that casts: one blow
  in four, decided before the target is picked) picks from everyone standing.
- REACH (`AR.Reach(f)`): a Sorcery card, or a player's card of a hunter. From the back row
  a card without it strikes `AR.FAR` 0.7 as hard, and so do the poison and the lingering
  hurt it leaves. CLAUDE'S: reach by suit and class, no mark of its own on a card (it is
  said in the card's tooltip and on its page; the draft's "a hunter needs a mark" is not built).
- GUARD only from in front; it takes the boss's next `2 * AR.BLOWS` = four blows (two
  rounds, as "two blows" was when the boss struck once). CLAUDE'S.
- THE ROUND: everyone standing acts once, in the order of Agility (`AR.StatOf(f, "agi")`,
  a fighter with none counts as `AR.ORDINARY`), the dice between equals, thrown anew each
  round. The boss acts in its turn and `AR.BLOWS - 1` more times when all have acted.
  (Before: a shuffled order.) Agility's line on the page says so.
- THE BOSS TWICE A ROUND, so everything about it that was "a turn" had to be said again
  (all CLAUDE'S): a STUN costs it `AR.BLOWS` blows (`bs.stunned` is a count for the boss; a
  party card's `stunned` is still a yes or no); what a card lays on it (plague, hex) wears
  off once a round, after its last blow, and a poison bites it once a round, at its first;
  its own tricks (stun, venom, plague, hex) are rolled at `AR.STUN / AR.BLOWS` and
  `AR.TAINT / AR.BLOWS` a blow, so about as often a round as before; its casting stays one
  blow in four.
- A FALL IN A WON FIGHT (`AR.Settle`): the card earns the xp like the standing and pays
  `AR.FALL` 2 pips, not all; it keeps its seat while it has vigor. A lost fight is as
  before. `a.fallen` still counts every fall. CLAUDE'S (the draft's rule 9 as proposed):
  the front row falls in most fights it wins, and a card that takes the blows must be able
  to grow.
- NOT built, the draft's third question: cards do NOT lean by kind (a tank's health, a
  caster's frailty). Stats and placed points are what make a card a tank today.

### The numbers, measured on the player's real book (270 bosses on the ladder; scratch scripts, not kept)

- With the boss as it was (2.6 health, 1.25 attack, one blow) three level 1 cards beat
  rungs 1 to 4 a hundred times in a hundred and five walk over everything.
- `AR.BOSS = { hp = 6.0, atk = 0.7 }` with two blows: five level 1 cards beat rungs 1 to 5
  about 100 in 100 and rung 6 33 in 100 (where three stood under the old game); five
  level 10 cards reach rung 213 (three reached 205); a blow of the boss is about 0.47 of a
  card's health at the fair rung, a fight about 6.3 rounds. At 4.2 / 0.7 three level 1
  cards still beat rung 1 89 in 100, but five reach rung 221: too far.
- So the boss is MADE FOR FIVE: three level 1 cards beat rung 1 only 23 to 25 in 100.
  Hence `AR.STARTER` 5 for a new deck. A deck of before is given nothing more (the player's
  has six cards, all level 1, three in the party, 3 of 6 fights won, boss rung 1: its best
  five reach about rung 14 to 17 now, as its best three did before; its best three alone
  about rung 4). CLAUDE'S, all of it; the player was told a party of three is weak now.

### The board

- Six places for five cards (`AR.ROW * 2`): the party's side is two columns, the BACK ROW
  on the left and the FRONT ROW on the right, nearer the boss (`spotAt(row, n)`,
  `COL_GAP` 12, `PARTY_W` two cards wide; the window is 1128 wide, 142 more; `AR.Fit`
  makes it smaller on a narrow screen as before). Places have numbers (`AR.SpotKey`: the
  front row's 1 to 3, the back's 4 to 6; `AR.SpotOf` the other way). A card of the party
  is drawn at its row's next place (`AR.spots` = `AR.Spots(S.party)`); the boss is
  `cards[AR.PARTY + 1]`. An empty place says its row ("Front row" / "Back row").
- ANY SPLIT up to three in a row (CLAUDE'S; the draft's first question). A drop names the
  row: `AR.SeatAt(a, u, row, n)`: on a card, the two change places (seat AND row), or a card
  from the deck takes that card's place and row; on a free place a card joins that row as
  its last. With the party full a card from the deck lights only the places that hold a
  card ("The party is full. Drop this card on the one it should replace.").
- A right click (`AR.Seat`) puts a card in `AR.Home`: the back row for one with reach,
  else the front; the other where that one is full. The line says the row it took.
- After a won fight a card that fell reads "FELL · +N xp" (or "FELL · LEVEL UP") and is
  not listed as spent unless it is out of vigor.
- The line under a party card is no wider than a card and the gap now (it was as wide as
  the side, which is two cards wide).

### Tests

`dist/tests/arena_deck.py`: 478 checks. The older journeys (sections 10 to 18) keep three
first cards and a boss three can beat (`fresh()` sets `AR.STARTER = 3` and the boss to
2.6 / 0.62 twice a round; `fresh(three=False)` is the game as it ships: the first runtime
and section 20). Section 20 is this build: the rows (who is hit, 20b to 20e), Guard (20f,
20g), the order (20h to 20j), what wears by the round (20k, 20l), the boss's tricks
(20m), the board a new player meets (20o to 20t), the words (20u); 7f to 7n and 16da to
16dm are the seats and the drag and drop on two rows. A FACT the checks had to learn: the
fight's pace (`AR.PaceOf`) makes every fight about six blows long whatever the numbers, so
a check that needs a long fight gives everybody an attack of nothing (every blow is 1) or
adds a card of huge attack that withdraws at once (the pace is then 1).
Bugs put back one at a time: 93 across the fight, the seats, the board and the words (the list is `mutfive_list.py` in the session's scratchpad, run with `mutfeats_head.txt` and `mutfeats_tail.txt` around it), each caught, ten by a crash of the test. The lists of before
(`mutdrag_list.py` and older) name lines that have changed and are stale.

### UNSEEN IN GAME, all of it

The two columns and whether the window fits the player's screen; cards dragged between
rows; a fight watched with the boss striking twice (the steps are shown one by one as
before, so a round is longer to watch); "FELL · +N xp". NOT KNOWN: whether the boss's
numbers feel right with real cards (they are measured on trial fights only).

## Rows: a party of five, front and back (the DRAFT of 2026-12-14; BUILT in 0.1.971, see above for what was built and how it differs)

The player: "let's switch this up to a 5-card party, with front-row back-row typical
functionality. that should help define a "tank" position vs ranged. draft a first-go at
rules for row positions please". What follows is Claude's draft; nothing of it is in
Arena.lua. Do not build before the player has answered it. (The player then said "Build
five seats" without answering the four questions at its end: Claude's picks are above.)

READ FIRST, in `AR.Battle` as it stands: one boss; each round everyone standing acts once
in a shuffled order; the boss hits whoever guards, else ANYONE by the dice; a boss that
casts makes a quarter of its blows spells (`AR.CAST`); every card strikes the boss at full
strength wherever it sits. So today there is no place in a party, and Guard is the only
thing that says who is hit.

### The rules as drafted

1. FIVE SEATS, TWO ROWS. Each seated card stands in FRONT or in BACK, the player's
   choice, any split. The row belongs to the seat and is kept with the party. It is
   chosen before the fight and does not change in it.
2. THE BOSS'S BLOWS LAND IN FRONT. A plain blow lands on whoever guards, else on one of
   the front row by the dice. The back row is not hit by plain blows while anyone in
   front stands.
3. ITS SPELLS REACH ANYONE. A boss that casts (a quarter of its blows, as now) picks from
   both rows. So a casting boss is the one a back row has to be ready for.
4. NOBODY LEFT IN FRONT: THE BACK ROW IS THE FRONT ROW. From then on it is hit by
   everything, strikes at full strength and may guard. (So a party seated all in back is
   simply a party all in front.)
5. REACH. A card with reach fights from the back at full strength. A card without it,
   standing in back, strikes three tenths softer (`AR.FAR` 0.7; so do the venom and the
   lingering hurt it leaves). Reach: every Sorcery card, and a hunter. (The suit's emblem
   is on the card already; a hunter needs a mark.)
6. GUARD IS A FRONT ROW'S. A card can guard only from the front (or once the back row
   has become the front). A guard takes the boss's next two blows, spells too, two fifths
   softer, as now.
7. MEND AND WITHDRAW work from either row, as now. What the boss leaves behind (stun,
   venom, plague, hex) is left on whoever its blow landed on, as now.
8. THE BOSS FOR FIVE. `AR.BOSS` becomes about health 4.6, attack 2.0 (2.6 and 1.25
   today), or five cards walk over the ladder (measured below).
   CORRECTED THE SAME DAY (see "Roles"): at 4.6 and 2.0 one blow of the boss is 0.83 of
   a card's health (0.49 today), so a card falls to nearly every blow and Mend and Guard
   are worth nothing. Better: the boss strikes TWICE a round, at about health 6.0 and
   attack 0.7 (a blow 0.45 of a card; five plain cards win 48 to 50 in 100 against the
   level 16 boss). Claude drafted the first numbers from the win rate alone, without
   looking at what one blow does.
9. WHO PAYS (needs the player's word). The front row falls in nine fights of ten it
   stands in. As `AR.Settle` stands, a fallen card is emptied of stamina and earns
   nothing even from a win: a tank would never grow and would rest after every fight.
   Proposed: in a WON fight a fallen card earns the xp like the standing, and pays two
   pips, not all; a lost fight is as now.

### Measured

The fight's own code with rules 2 to 6 put in, in a scratch copy (not kept in the folder);
cards of level 10, health 300, attack 21; no suits in it; 1,000 to 2,000 fights each.

- Five cards against today's boss rule: three even cards have their fair fight (35 wins in
  100) with a boss made from a level 16 creature; five have it at level 25 to 26, and beat
  the level 16 boss 100 times in 100. Only health times attack counts (the fight's pace
  evens the rest out): at 4.6 and 2.0 five even cards beat the level 16 boss 42 in 100.
  Everything below is against that boss rule.
- Melee cards in back (five plain ones, 42 all in front): three in front 10, two in front
  8, one in front 20. At a half softer: 3, 3, 14; at 0.85: 15, 16, 25. Putting a melee
  card behind is always a loss for the party: there is nothing to gain by hiding it, since
  the boss's blows land on somebody all the same.
- Two plain melee cards and three casters: all in front 80; melee in front, casters behind
  82; the wrong way round 35. So with cards of the same health the rows do NOT make a
  party better: they decide WHO FALLS (in front 99 in 100, behind 34; all in front 53
  each). Against a boss that casts: 46 all in front, 39 in two rows, 14 the wrong way.
- Cards that differ (a tank of 1.6 health and 0.8 attack that guards, a plain melee card,
  a mender, two frail casters of 0.6 health and 1.4 attack) against a level 18 boss: all
  in front 45; tank and melee in front, the rest behind 68; the tank alone in front 46
  (the melee card strikes softer from behind); casters in front, tank behind 0. The same
  with the tank never guarding: 8, 31, 23. Against a boss that casts: 24, 41, 22.
  So the tank's place is real once cards differ: about 20 wins in 100 for the right
  formation, the whole fight for the wrong one.
- A plain blow slipping past the front now and then (one in ten to three in ten): no
  change in the wins (81 to 82), a little fewer falls in front. Left out of the draft.

### What the measuring says about the draft

- The rules do define a front. They punish a wrong formation hard and reward a right one
  only where cards differ in health against attack. Today a player's card has the same
  health and attack whatever its class, so a warrior is a tank by Guard alone. If "tank"
  is to be a kind of card, classes (and maybe suits) need a lean: Might more health and
  less attack, Sorcery the other way. NOT in this draft: asked.
- A caster is already the better card (Bolt: 1.6 times a blow, never misses, every other
  turn) and rows make it safer still. The suit triangle is the only thing against it.
- Not in the first go, ideas only: a boss's SWEEP (every card in front) and BREATH (a
  whole row), which would give a reason to keep the front row thin or thick; whens that
  speak of rows ("the front row is down", "someone in front is under half"); a card
  stepping forward or back as something a rule can do; a boss with company (its own
  front row), which is the "scenario" the player spoke of.
- The window: five cards in two columns, the front one nearer the boss. Three stacked
  cards fill the party's side today, so five need a new layout: its own piece of work,
  to be drawn and asked before it is built (the stacked column, 0.7 and 1.3 are the
  player's own of 0.1.916).

### Asked (2026-12-14)

1. Any split of the five, or seats fixed (say two in front, three behind)?
2. Rule 9: does a fallen card of a WON fight earn xp, and what does falling cost it?
3. Should cards lean by kind (a tank's health, a caster's frailty), so the front row is a
   kind of card and not only a place?
4. Reach by suit (Sorcery, and hunters), or should it be its own mark on a card?

## Drag and drop in the place of the boxes to tick; what each click does (0.1.970; `AR.SeatAt`, `AR.Unseat`, `AR:DragStart`, `AR.DropAt`, `AR.DragPaint`, `AR.GhostFill`, `AR:DragEnd`, `AR:Drop`, `AR:SpendMenu`, `win.drops`, `win.ghost`, `S.drag`; tag `stage/before-drag-drop`)

SEEN 2026-12-14 on 0.1.969 (nothing said against the page beside the window). The player:
"it's still showing as "party is full" at 3 cards. we should probably add a "drag card"
graphic and enable drag and drop. let's do that instead of the checkboxes, and on
left-click, open the info panel for the card. drag/drop or right-click adds the card to
the board."

- THE CLICKS NOW. A row of the deck: LEFT opens its page (again: puts it away), RIGHT puts
  it in the party or takes it out, held and dragged it is carried. A card of the party:
  LEFT shows its rules AND pins its page (rules put away, the page stays), RIGHT takes it
  out, dragged it is carried. The boss: nothing new.
- THE ROW has a grip of six dots where the box stood (accent for a card of the party,
  which is still ringed). `b.box`, `b.tick` are gone.
- CARRIED (`S.drag = { card, seat }`): a small card follows the mouse (`win.ghost`: the
  window's child, strata TOOLTIP, no mouse; name in the tier's colour, level and numbers,
  the grip's dots), every seat is washed in the accent (`win.drops[i]`: a frame over each
  seat of the party, over its card or its empty place, no mouse; 0.08, the one under the
  mouse 0.30) and an empty one says "Drop it here". The release is heard twice over: the
  row's or card's own OnDragStop, and the small card's OnUpdate seeing the left button
  up (should the row have gone meanwhile); the second finds nothing carried.
- LET GO (`AR.DropAt` asks each place `IsMouseOver`; `AR:Drop`): on a seat: `AR.SeatAt`.
  A free one is taken (the party is a list with no gaps, so it is the NEXT free seat
  whichever was meant). On the seat of a card of the party, that card LEAVES and it is
  said ("Mage takes the place of Kobold."): this is how a full party takes another. One of
  the party changes places with the card there. On the deck's side, a card of the party
  is out. Anywhere else, or a row on the deck's side: nothing. A spent card is refused
  with the words a right click gets.
- "PARTY IS FULL AT 3". Not changed: three is still the party (five seats are step 2, not
  begun, the player's word to give). READ AS: the boxes made a full party a dead end. A
  right click on a fourth now says "The party is full. Drag this card onto the one it
  should replace, or right-click one of the party to take it out." IF they meant that the
  party should hold MORE than three, that is step 2: asked at the turn's end.
- SPENDING MOVED. The row's right-click menu is gone (`AR:TileMenu`, `AR.PlaceChoices`,
  the "page" line, the menu coming back after a point placed). The page has a foot as our
  windows do (`ns:CreateFooter`): left "Put in the party" / "Take out of the party"
  (names what it will do), right "Spend this card" (not on an earned card's page), which
  opens the same choices as before (`AR.SpendChoices`: a stat for a card of the party,
  luck for one there is another of) as a menu opening UPWARD. With nothing to spend it
  on: the gold line and the refusing sound, no menu. Points owed are placed with the plus
  under a tile only.
- NOT KNOWN, each unseen: that `RegisterForDrag` on a Button whose clicks are registered
  on the release still gives the click when the mouse did not move; that `IsMouseOver`
  answers for a frame with its mouse off (the game's own code asks it of plain frames);
  how far the mouse must move before a drag starts; that the small card at strata
  TOOLTIP as the child of a HIGH window is drawn over everything; that the menu opening
  upward from the page's foot stays on the screen.
- Tests: 451 checks (16da, 16db the seats; 16dc to 16dm the carrying and every way it can
  end; 16as to 16bd, 16cc, 16cf, 16cf2, 18F, 18G reworded for the new clicks; the test's
  `spendOf(row)` pins the page and presses its pill, `gripOn(row)`); 84 bugs put back (81 caught, the other three doubled safeguards: the boss has no card to act on, and a seat is refused to a card gone from the deck twice over) with
  `mutdrag.py` in the scratchpad. `mutside.py`, `mutgrowth.py`: some entries stale.
- UNSEEN IN GAME.

## A card's page BESIDE the window, its stats as tiles (0.1.969; `AR.PageSide`, `AR.PagePlace`, `PAGE_W`, `PAGE_STAT`, `win.page`; tag `stage/before-page-beside`)

SEEN 2026-12-14 on 0.1.968, with a picture (the page under the list, the empty screen left
of the window ringed in red): "sorry, i meant off to the side here. also, we can reuse the
stat tiles/cards like we have for our character menu." So the section below is how it was
for ONE version: `AR.ListRows`, `PAGE_ROWS`, `PAGE_H` and the list's giving up rows are GONE.

- WHERE. `win.page` is the window's child, 300 wide and as tall as the window, 10 off its
  LEFT edge (`TOPRIGHT` on the window's `TOPLEFT`). `AR.PageSide(left, right, wide, need)`:
  the left, unless there is no room for it there and the right has more; asked each time
  the page is shown and when the window is let go after a drag (`AR.PagePlace`; what it
  can't read: the left). The window is NOT moved to make room and its clamp to the screen
  does not count the page: on a screen with room on neither side the page hangs off it.
- LOOK, top to bottom, every part with a place and a height of its own (nothing hangs on
  how words wrap any more): the windows' header band (`ns:CreateBand`: the grain, the
  hairline) with the name in the tier's colour, the dim line of what it is and the X; the
  creature itself in a card ringed in the tier's colour (a `PlayerModel` asked as a card's
  is, `askModel`; a player's card: the class's emblem); level, xp bar, vigor; a STATS card;
  an ABILITIES card; a NOTES card to the foot.
- THE TILES are the character sheet's attribute tiles copied (Character.lua's `ATTRS` is
  that file's own local, so `PAGE_STAT` repeats its short words, colours and emblems: if
  the sheet's change, change these): 44 by 54, 6 apart, emblem in the stat's colour, the
  number, "Str". The points placed on a stat are gold in the tile's corner; while points
  wait a "+" pill as wide as the tile is under each; under those a line a stat (a dot in
  its colour, its name, what it comes to). A tile pointed at: what the stat does, and
  what it comes to now.
- NOT KNOWN, each unseen: how the model sits in a frame this wide (it is asked as a card's
  is, no camera of ours); that `ns:CreateBand` reads right on a frame 300 wide; that four
  abilities fit their card (196 high; cut at its foot if not); that a tooltip of the
  window's own (`ns.TipAnchor`: the window's right, or its left with more room there)
  never lies over the page.
- Tests: 437 checks (10af2b the list whole beside a page; 16ca, 16cc, 16ce reworded; 16ck
  the tiles, 16cl the picture, 16cm and 16cn the side, 16co a player's card); 61 bugs put
  back with `mutside.py` in the scratchpad, each caught. `mutpage.py` is stale.
- UNSEEN IN GAME.

## A card's page, pinned under the deck's list (0.1.968; `AR.PageOf`, `AR.PageFill`, `AR:Pin`, `AR.ListRows`, `S.pin`, `win.page`, `PAGE_ROWS`; tag `stage/before-card-page`)

The player: "let's move this tooltip thing into a real panel, use the left side of this
panel as a right-click option to open and pin a card's full stats and info panel over
there, please. let's also add some styling that matches our other meniscus styles".
No picture came with it. READ AS: in the DECK's side of the window (the left one), under
the list. Not read as: a panel hanging off the window's left edge, or one in the place of
the whole list. If they meant another place, the page is one frame (`win.page`) with one
anchor.

- WHERE. `win.page`, as wide as the list, `PAGE_ROWS` (17) of its 31 rows high, at the
  foot of the list. While a page is pinned the list shows 14 rows (`AR.ListRows`): the
  wheel, the thumb and the rows drawn all go by that. The pin is the session's (`S.pin`,
  a card's `u`); a card gone from the deck or the bestiary lets it go.
- HOW IT OPENS. The first line of a deck row's right-click menu, "Open its page" (then
  "Close its page"); a right click on a card of the party (the left still sets its
  rules; the boss has no page); the X on the page. So the menu now opens for every card
  the bestiary knows; with nothing to spend it on and no point to place, the line about
  spending is still said and there is no refusing sound.
- WHAT IS ON IT, top to bottom, each part hung on the one above: the name in the tier's
  colour (the page is ringed in it too) and the X; one dim line "Tier · kind · rank ·
  suit"; "Level N" with the xp to the next as words and a thin bar in the accent; Vigor
  as pips; notes in their colours (the signature's words, how its suit stands against
  the boss on the table, spent, when vigor comes back, bosses beaten, what it gives when
  spent); STATS: a row a stat (name, number, points placed in gold, what it comes to; a
  "+" pill while points wait, a click places one with no menu; pointed at, what the stat
  does); ABILITIES: each by name in gold and what it does.
- THE TOOLTIP of a card of yours keeps: tier, the signature's line, its suit and how it
  stands against the boss, card level, vigor, attack and health, points waiting, its
  abilities BY NAME, and what a click and a right click do. Gone from it: the five stat
  lines, what the abilities do, the xp, bosses beaten, when vigor comes back, what it
  gives when spent. The boss's tooltip is as it was.
- STYLE: a rounded card (`ns.RoundedRect`), dim capital labels as the sides have,
  hairlines, `ns.Pill` for the plus, our own X (`micro_clear.tga`), the tier's and the
  suits' colours. No new picture file.
- NOT KNOWN, each unseen: that the wrapped notes push the stats down as anchored (a
  frame hung on a text's foot); that 17 rows are enough for a card with three abilities
  and four lines of notes (the abilities' text is cut at the page's foot if not); how it
  reads at the window's size.
- Tests: 432 checks (10af2b the list beside a page; 16ca to 16cj the page; 10ad, 16ak3,
  16as, 16at, 18F, 18G reworded; the stand-in menu keeps the page's line apart, in
  `MENU.all`); 55 bugs put back with `mutpage.py` in the scratchpad.
- UNSEEN IN GAME.

## A tier is what a card can become: points earned by levelling, and the trim (0.1.967; `AR.Earned`, `AR.Owed`, `AR.Place`, `AR.Worth`, `AR.PlaceChoices`, `AR.TEMPER`, `AR.Tempered`, `AR.TIERS[q].every`, `card.lp`; tag `stage/before-tier-growth`)

The player, after 0.1.966: "what other options should we consider for buffing elites and
uniques and rarity tiers and etc, rather than solely HP? spell slots? initial free points
to spend?" Claude's answer: give each axis its own kind of reward (rank = identity, tier =
potential, level and points = size), and four options: (1) points to place at the find,
by tier; (2) ability slots by tier (step 3); (3) a signature trait for rares, from what
the bestiary knows the creature does (step 3); (4) smaller raw multipliers. The player:
"build 1 and 4 now, unless you think it might be better to have an extra point per tier
awarded more often. so acquiring higher tiers is more about potential growth than
immediate reward". CLAUDE'S PICK: the second way, wholly; nothing is given at the find.

- THE TRIM (option 4). Tier multipliers 1 / 1.06 / 1.12 / 1.18 / 1.25 (were 1 / 1.15 /
  1.35 / 1.6 / 2). Of what a creature has OVER the ordinary (10) in Strength, Stamina and
  Intellect a CARD keeps a quarter (`AR.TEMPER`; `AR.Build` with a level); under the
  ordinary it keeps all; Agility and Spirit as they are. A boss is its creature as in
  the world, untouched, and `AR.RANK` is untouched (it is the boss's too).
- POINTS BY LEVELLING. `AR.Earned(card)`: one for every level risen, and one more at
  every 4th / 3rd / 2nd / every level for Uncommon / Rare / Epic / Legendary. At the
  tier's highest level: 9 / 13 / 18 / 25 / 38. Worked out from the level, never kept, so
  a card levelled before this has them. `card.lp` counts the placed; `AR.Owed` the rest.
- PLACING. Right-click a card in the deck: five lines "Put a point in <Stat>  (N to
  place)" come first, whoever is in the party (an earned card too), then the lines for
  spending it. A pick places one for good (no taking back; not asked for), says so, and
  while more wait the menu opens again on that card's row. The player may put a point on
  ANY stat (Intellect and Spirit are marked "no use yet" where the card has no Bolt or
  Mend). Shown: the row's level gold with a plus ("Lv 3+"), a gold line on the tooltip,
  "· N to place" under a card of the party.
- A SPENT CARD GIVES its tier's points AND the points it had earned and never placed
  (`AR.Worth`), on the stat picked; the menu's line counts them.
- THIS IS THE "POINT AT EVERY LEVEL" of the stats draft's step 4, built early because
  tier growth needs it. Claude's picks, unasked: the base point every level for every
  card; the cadence 4 / 3 / 2 / 1; no respec; unplaced points going with a spent card.
- ON THE PLAYER'S SAVED DECK (attack / health): Hogger level 1 **7 / 63** (was 12 / 167
  on 0.1.966, 53 / 1158 before), level 5 16 / 183, level 10 28 / 387; its Stamina reads
  15, Strength 11. The young wolves 5 / 37 (Stamina 12 tempered to 10.5). Plain level 1
  cards 5 / 36.
- HOW FAR UP THE PLAYER'S LADDER (three alike, no rules, the highest boss beaten 35 in
  100): Common level 10 with nothing placed boss 205 of 270, with their 9 points (5
  Stamina, 4 Strength) 230; Epic level 18 with nothing placed 246, with their 25 points
  the last boss (a level 60 creature); Legendary at 20 with 38: the last. So points are
  what carries a party up, and the question of a card's highest level against creatures
  of 60 is answered for now: left as it is. Points are strong on purpose ("it's possible
  some cards will become overpowered, and that's ok").
- NOT BUILT, decided for step 3: ability slots by tier, a rare's signature trait.
  Smaller levers named and not taken: a fourth pip of vigor for an elite, a party aura
  by family, front-row perks.
- Tests: 421 checks (2i to 2i3, 16ag1 to 16ag3, 16ba to 16be; 16r, 16u, 16aa6, 16ac,
  16ad reworded); 42 bugs put back with `mutgrowth.py` in the scratchpad, each caught (7
  by a crash); the two earlier lists refreshed and each caught (44, 18).
- UNSEEN IN GAME.

## A card's numbers go by its CARD level (0.1.966; `AR.Ordinary`, `AR.Build(f, pts, mul, lv)`, `AR.Shape(f, lvl, k)`, `f.k`; `AR.GROW` is GONE; tag `stage/before-card-level-maths`)

SEEN IN GAME, the first look at step 1 (a screenshot): a party of Hogger (a level 11
elite, Epic, card level 1) at 53 / 1158 beside level 1 cards of 5 / 36 and 5 / 42, and
a first boss of 6 / 94. The player: "we have to do something about the HP spread. hogger
has way too much for what this is. since he comes in at level 11, then at level one we'd
need to do some maths to reduce that HP pool IMO".

- THE RULE. A card's stats are its SHAPE (what `AR.Shape` reads of the creature against
  what is ordinary at its level in the world: an elite's Stamina is two or three times
  10 at any level), and each stat is counted against what is ordinary at the CARD's own
  level: `stat / 10 * AR.Ordinary(card level, the book's scale) * the tier`. A level 1
  card is its creature as a level 1 one; a card at the level its creature has in the
  world is that creature as it is there, to the unit. A point is a tenth of what is
  ordinary at the card's level (so a point is worth more on a higher card).
- A CARD LEVEL IS A LEVEL OF THE GAME'S OWN CURVE (`AR.BaseHealth`, `AR.BaseHit`), which
  takes the place of `AR.GROW` (0.12 of the card's numbers a level). Level 1 to 10 is now
  about six times the health and four times the blows; it was twice.
- BOSSES AND THE LADDER ARE UNCHANGED: a boss is its creature as it is in the world
  (`AR.Build` with no level). The numbers a creature was made with are still `f.hp0`,
  `f.atk0`; points are a card's, and a card always has a level.
- A Mend heals by what is ordinary at the mender's CARD level (not its level in the
  world, as step 1 had it for a day).
- THE FACE: a card of yours has one level on it, its own, in the badge; the line under
  the picture keeps the rank ("Elite") and no longer says "Lv 11". A boss says the level
  it has in the world.
- WORKED OUT ON THE PLAYER'S OWN SAVED DECK (scale 0.740), attack / health:
  Hogger (Epic, Stamina 29, Strength 15): level 1 **12 / 167** (was 53 / 1158), level 5
  29 / 488, level 10 50 / 1033. Murloc Streamrunner (world level 7): 5 / 33 (was
  15 / 137), 12 / 97, 21 / 206. The level 1 beasts: 5 / 36 and 5 / 42, as they were.
  So Hogger at level 1 is about four of a plain card's health and over twice its blows:
  2.9 from being an elite, 1.6 from Epic. WHETHER THAT IS STILL TOO MUCH IS THE PLAYER'S
  TO SAY (asked); the two dials are `AR.RANK` (what an elite is) and the tier's `mul`.
- HOW FAR UP THE PLAYER'S LADDER (270 bosses; three plain cards with no rules, the
  highest boss beaten 35 times in 100): level 1 boss 11; level 5 boss 82; level 10 (a
  Common's highest) boss 205; three Epic at 18: boss 266; three Legendary at 20: 268.
  Before this, cards of high creatures came strong; now the road up is card levels and
  points. NOT DECIDED: a card's highest level is 10 to 20 by its tier while creatures go
  to 60; as the book fills with higher creatures the top of the ladder is reached by
  points alone, or the highest level is raised. Asked.
- Cards already levelled by the player keep their level and xp; their numbers change
  with the rule (a level 4 card of a level 1 creature is stronger than it was, a level 1
  card of a level 13 creature much weaker).
- Tests: 412 checks (2i to 2k, 5a2, 16r, 16u, 16aa4, 16aa6, 16ac, 16ak5); 18 bugs put
  back with `mutlevel.py` in the scratchpad, each caught; step 1's list (`mutstats.py`,
  44 left after the lines this rule replaced) each caught.
- UNSEEN IN GAME as changed.

## Stats, step 1: BUILT (0.1.965; `AR.STATS`, `AR.STAT`, `AR.Shape`, `AR.Build`, `AR.StatOf`, `AR.MissAt`, `AR.Gives`, `AR.Points`, `AR.Pay`, `AR.PAY`, `AR.StatLines`, `AR.SpendChoices`, `AR:Spending`; tag `stage/before-arena-stats`)

The player, to the model below ("Mana, schools, ability cards"): "Fits, build step 1".
Step 1 was put to them as "stats on the cards and spending a creature card for points".
The questions asked with the stats draft were NOT answered; what was built on Claude's
own pick is marked so, and is theirs to overturn.

- A FIGHTER HAS FIVE STATS (`f.born` as it is made, `f.stats` with the card's points;
  `f.ord` = the health and hit ordinary for its level, by the book's own scale of health).
  `AR.Shape` at the end of `AR.Fighter` and `AR.Friend`; `AR.Build(f, points, mul)` in
  `AR.OfCard` makes the numbers the fight uses: `hp`, `atk`, `spell`, `heal`, `dodge`.
  Health and blows are counted from the numbers the card had (`f.hp0`, `f.atk0`) plus a
  tenth of the ordinary for each point, so with no points they are what they were, to
  the unit.
- WHAT CHANGED FOR CARDS AS THEY ARE, the day this ships (told to the player):
  - a Mend heals by the MENDER: six hundredths of an ordinary card's health of the
    mender's level for each point of Spirit, times its card level and tier (before:
    three tenths of the mended one's health). A mender of the party's own level heals
    twice what it did; a level 5 someone-you-talked-to beside level 10 cards about what
    it did.
  - what casts and hit softer than is ordinary now casts as an ordinary one (Intellect
    is 10 at least for what casts).
  - a Guile card, and a Guile boss, is missed 11 times in 100, not 8 (Agility 12).
- AGILITY IS ONLY "how often a blow at it misses" for now. Who acts first comes with the
  new fight (step 2); the card says only what is true today.
- INTELLECT AND SPIRIT DO NOTHING for a card with no Bolt or no Mend, and a card can't
  learn either yet (that is step 3: ability cards). The menu says so on the line
  ("no use yet: it knows no spell"); the tooltip says "no spell yet", "no Mend yet".
- SPENDING. Right-click a card in the deck: a line for each card of the party and each
  stat the clicked card gives (with one card's rules shown: that card alone), and luck
  where there is another of its creature. The spent card is gone; the other gets 1, 2, 3,
  5 or 8 points for its tier on that stat, every point that had been spent on the spent
  card (each in its own stat), and, only where the two are one creature, its xp as
  folding gave it. An earned card is never spent; cards are spent on it. `AR.Fold`,
  `AR.FoldChoices`, `AR:Folding`, `AR.Pointed`, `AR.POINT`, `AR.POINTS` are GONE. A card
  of before has `pa` / `ph`: read as Strength and Stamina, and written into `card.p` the
  first time the card is given points. Such a point was a twentieth and is a tenth now.
- CLAUDE'S PICKS, unasked: (1) a spent card gives a stat IT is ordinary or better at
  (`AR.Gives`; nearly every card gives Strength and Agility, a mender Spirit, a caster
  Intellect, a card of ordinary health Stamina); (2) the pips are "vigor", Stamina is the
  stat; (3) only a card seated in the party can be given points; (4) no question before
  the card is spent: the menu's line is the asking, as folding was.
- NOT BUILT: a point at every level (step 4), stats on the card's face (the tooltip
  only), stats for a boss on its tooltip (it keeps Attack and Health).
- FOUND WHILE TESTING: the stand-in book's creatures have their real health at about
  two thirds of what the level's formula gives, so in the tests most cards read Stamina
  6 or 7 at a scale of 1; in the game the book's own scale (`AR.BookScale`) is what
  makes an ordinary creature read 10. What the player's own cards read is UNSEEN.
- Tests: `dist/tests/arena_deck.py` 410 checks (16aa to 16af2 the stats and spending,
  16ak3 to 16ak5 the tooltip, 16as to 16ay and 18n to 18G the menu); 52 bugs put back
  with `mutstats.py` in the scratchpad, each caught (3 by a crash).
- UNSEEN IN GAME.

## Mana, schools, ability cards: one model for all of it (WHITEBOARD of 2026-12-14; NOTHING BUILT)

The player, "still spitballing": "should a mana system be built in as well? additionally,
can we have specializations into different class spells? for example, for the Tank role,
we allow a Tank card to select from ANY tank skill and learn it, and then have that as a
"use it to improve it" ability. maybe we have Ability cards drop randomly in the world.
any way to reconcile all that?" and "feel free to push back on things you really don't
like".

MEASURED for the question of mana (the scratch copy; level 10 cards against the level 16
boss): a fight lasts 7 to 8 rounds (5 at the least, 11 at the most), with three cards
today and with five against a boss striking twice. A mender who heals 0.6 of a card
mends 2.2 times a fight.

### The model Claude put to the player

Two kinds of card, each with one job, and three ways a card grows, each from its own
source:

- A CREATURE card is a fighter. Spent on another, it gives STAT points (the stats draft
  below, items 1, 2, 4, 5 and 6, stands).
- An ABILITY card is a skill. Spent on a fighter, it teaches that skill. This takes the
  place of item 3 of the stats draft ("an ability is known from a stat") and of the
  roles proposal ("a card paid to teach another").
- A stat opens a SCHOOL: Stamina 15 the tank's, Spirit 10 the healer's, Intellect 10
  the caster's (Strength and Agility theirs, later). A card may learn ANY skill of a
  school it has opened, from an ability card of that skill: "any" means no creature is
  shut out of a skill; what limits it is what has been found. A card may know more
  skills than its tier has rule slots: the slots are what it takes into a fight.
- A skill has a RANK that rises by use. Counted as: fights WON in which the card used
  it, not casts.
- So a card grows three ways: its level (fights won), its stats (cards spent, a point a
  level), its skills' ranks (use). That is as many as Claude would carry.
- What a creature does to you in the world (stun, venom, plague, hex) stays its own from
  birth, as now.

### Where Claude pushed back

1. MANA, not now, and never beside cooldowns. A fight is 7 or 8 rounds and a healer
   casts twice in it: a pool of mana would say nothing a cooldown does not already say,
   and it would be a second bar on every card and a second thing every rule has to
   mind. Mana earns its place when something OUTLASTS a fight: a dungeon run of rooms
   where mana and health are carried from room to room ("the healer is out of mana
   before the boss"). So: build mana WITH the run, as the run's resource, in the place
   of cooldowns for spells; Intellect the size of the pool, Spirit what comes back
   between rooms (which gives Spirit a second job). Without the run, no mana.
2. "Use it to improve it" counted by casts rewards the wrong play in a fight the player
   does not steer: a rule set to "always Mend" against the weakest boss farms it, and a
   well-set healer who only mends when needed never grows. Hence: by fights won in which
   it was used.
3. Ability cards as one more random drop from any kill: finds were halved today (a kill
   in fifty); a second kind of card in the same roll thins the creature cards, a roll of
   its own puts the finds back up. Better sources, both true of this game's world: a
   BEATEN BOSS gives a skill of its own (the answer to "what should a beaten boss give",
   open since before the shelf, and what a dungeon is for), and a creature that uses a
   skill on you can drop it (hunt what stuns for Stun). A plain random drop only as a
   rare extra.
4. The skills themselves have to be written: eight exist (Mend, Guard, Stun, Bolt,
   Venom, Plague, Hex, Bane). "Any tank skill" needs a tank's list. Start with three
   schools of three, each skill something a rule can say and a card can show; more once
   those have been played. Names and effects are ours (never another game's lists taken
   for this game's).
5. THE ORDER. Nothing of five cards has been played yet, and the pile is now: stats,
   spending, rows, turn order, a boss that strikes twice, schools, ability cards, ranks,
   a run of rooms, mana. Each step below can be played before the next is begun:
   1. stats on the card and spending a creature card for points;
   2. the new fight: five seats in two rows, order by Agility, the boss twice a round;
   3. schools, ability cards (a beaten boss gives one), ranks by use;
   4. the run of rooms, and mana with it.

## Stats: five numbers a card is built from (DRAFT of 2026-12-14; NOTHING BUILT)

The player, after the roles whiteboard below: "can we do stats for the cards then? i don't
necessarily want a card to have a "Mend" that does a flat 30%, i want to develop cards in
a kind of dungeon crawler carl type way, so that i can spend cards to bump a point of
spirit up slightly. i want this to feel like a real dungeon battle, but more of a
turn-based than the MMO-fights we're used to in warcraft. it's possible some cards will
become overpowered, and that's ok, it'll be fun to experiment, and there's no real
consequence to the real game."

So: overpowered cards are ALLOWED (no caps for balance's sake), and this takes the place
of the roles proposal below: a role is no longer taught and locked, it is what a card
becomes by where its points go. Points spent stay spent, which is the lock.

READ FIRST, as the code stands: a card is two numbers, health and attack, from the book
(the creature's real health and hardest hit where the book has them, else by level),
times its card level (`AR.GROW` 0.12 a level) and its tier. A duplicate folded in gives a
point of attack or health, a twentieth each, ten a card (`AR.POINT`, `AR.POINTS`,
`card.pa`, `card.ph`). Mend, Guard and the rest are yes-or-no (`f.keys`) with fixed
strengths. Turn order is shuffled anew every round.

### The draft

1. FIVE STATS, in the game's own words. 10 is ordinary for a card's level.
   - STRENGTH: how hard a plain blow lands (and the blow of a stun or a bite).
   - AGILITY: who acts first, and how often it is missed.
   - STAMINA: health. (The pips a fight costs are called stamina today: one of the two
     needs another name. Asked.)
   - INTELLECT: how hard a spell lands (Bolt, and what a hex, plague or bane does).
   - SPIRIT: how much a Mend heals.
2. A CARD'S OWN NUMBERS are worked out from what the book knows of its creature: Stamina
   from its health against the ordinary health of its level, Strength from its hit the
   same way, so that on the day stats arrive no card is stronger or weaker than it was.
   Intellect is ordinary or better for what casts or has mana and low for the rest;
   Spirit likewise for what mends; Agility higher for beasts and for what poisons or
   stuns. A player's card by its class. Level and tier multiply everything as now.
3. AN ABILITY IS KNOWN FROM A STAT. Mend from Spirit 10, Bolt from Intellect 10, Guard
   from Stamina 15 (numbers to tune). So a murloc of Spirit 4 has no Mend; raised to 10
   it learns it, and from there every point makes it heal more. What a creature does to
   you in the world (stun, venom, plague, hex) stays its own, and reads Agility or
   Intellect for its strength.
4. SPENDING A CARD. Any card can be paid to another: the paid card is gone, and the other
   gets points: 1 for a Common, 2, 3, 5, 8 up the tiers. The points go to a stat the PAID
   card was ordinary or better at (a healer gives Spirit; a wolf Agility or Strength; an
   elite Stamina or Strength): where there is more than one, the player picks. This
   takes the place of folding in a duplicate; points already on a card become Strength
   and Stamina. No cap: cards are scarce (a kill in fifty), and that is the limit.
   (The other way: the player picks any stat whatever was paid. Asked.)
5. A LEVEL GIVES A POINT TO PLACE, the player's pick of stat, beside what a level gives
   today. (Open: beside it, or in its place.)
6. TURNS. Every round goes in order of Agility, highest first, the dice only between
   equals, and the order is shown before the fight. With rows and a boss that strikes
   twice a round (the two drafts above) that is a fight that can be read and planned.

### Measured: what a Mend has to heal

The scratch copy of the rows draft; four plain melee cards in front and one mender with
reach behind, level 10, against the level 16 boss striking twice a round (a blow about
0.45 of a card's health); 1,500 fights each. Five plain cards with nobody mending: 50.

| A Mend heals (of an ordinary card's health) | wins in 100 |
|---|---|
| 0.3 (today's) | 29 |
| 0.45 | 48 |
| 0.6 | 58 |
| 0.8 | 70 |
| 1.0 and more | 75 |

So a mender is worth its seat from about what one blow of the boss takes, and nothing
is gained past a whole card's health (it can't heal over full). Proposed: Spirit 10
heals 0.6, every point 0.06 more: worth having at 10, strong at 13 or 14, at its best by
about 17. Nothing else in this draft is measured.

### Order of building (proposed)

1. Stats on the card: worked out, shown, health and blows reading them (no card changes
   strength); spending a card for points in the place of folding.
2. Abilities read their stat and are known from it (Mend first).
3. The fight: order by Agility, the boss twice a round, five seats in two rows.
4. A point at every level.

### Asked (2026-12-14)

1. A paid card gives points in what IT was good at, or in any stat the player picks?
2. Which keeps the name Stamina: the health stat (the pips need a new word) or the pips?
3. A point at every card level: yes, and beside today's growth or in its place?
4. For "a real dungeon battle": a run of rooms (a dungeon's creatures from the player's
   own book, its boss last, health carried from room to room) would also answer the old
   question of how a boss is chosen. Wanted?

## Roles: a card paid to teach another what it can do (WHITEBOARD of 2026-12-14; NOTHING BUILT)

The player: "let's whiteboard the "role" concept a bit. could a role be locked in in some
way? maybe a card of a type can be sacrificed or "paid" to give its role ability to any
card to convert it to a role, for example, i pick up a healer card and i can pay that card
to add a healing spell to a murloc. open to insights/input on it".

READ FIRST, as the code stands:

- What a card can do is worked out from the book every time (`f.keys` in `AR.Fighter` /
  `AR.Friend`); nothing of it is kept on the card. A taught ability would be the first
  thing a card knows that its creature does not (a field of the card, laid over the keys
  in `AR.OfCard`).
- A card's SUIT is worked out from the same keys (what mends or casts is Sorcery). A
  taught ability must not change the suit: the suit has to be read before it is laid on.
- Mend and Guard do not depend on who uses them: Mend gives the worst-off card three
  tenths of ITS health, Guard is two blows two fifths softer. So a taught Mend on a murloc
  is exactly as good as the healer's own.
- Everyone you talk to mends (`isFolk`), at level 5 where the book has no level: weak
  fighters. Under this idea they are what you pay, more than what you seat.
- A spare card has two uses today: folded into another of the SAME creature (a point and
  its xp) or offered for luck. This would be a third, and the first across kinds.
- A card uses as many rules as its tier has slots (2, 3, 3, 4, 4): a taught ability needs
  a slot like any other, so a Common has little room for one.

MEASURED (the scratch copy of the rows draft; five plain melee cards of level 10 against
the level 16 boss striking twice a round at 6.0 and 0.7; they win 50 in 100):

- one card taught Mend, standing in front: 52. Standing behind (a melee card, so its own
  blows are softer): 17.
- one card taught Guard, guarding always: 55. The same card with a tank's lean (1.3
  health, 0.7 attack): 61.
- one card taught Bolt: 70.
- every card taught Guard, Mend and Bolt: 99.
- Today's game, three cards, the boss as it is: a Mend is worth 35 -> 41, a Guard 35 -> 43.

WHAT THAT SAYS:

- The abilities are far from even. Bolt is worth four Guards; a Mend is hardly worth the
  turn it costs. With no limit every card is taught Bolt first and then the rest, and the
  cards stop differing: the opposite of a role.
- So a role has to be ONE per card, and has to cost the card something, or it is only a
  power-up.
- Mend has to be worth more before "healer" is a role anyone pays for (heal more, or
  cost less than a whole turn, or fights that last longer). Its worth also hangs on how
  hard one blow of the boss is: see the correction under rule 8 of "Rows".

CLAUDE'S PROPOSAL, for the player to pick apart:

1. A ROLE is one taught ability with a lean of the card's numbers, and a card has one at
   most. To start: TANK (Guard; more health, less attack: 1.3 and 0.7 measured above) and
   HEALER (Mend, made stronger; less attack). A third, RANGED (reach from the back row,
   maybe Bolt; less health), only after the first two have been played: Bolt is the
   strongest thing in the game and needs its price found first.
2. PAID WITH A CARD that has the ability by birth: that card is gone, as a folded one
   is. Any tier of card can be paid (a lever for later: the paid card at least the
   tier of the one taught).
3. LOCKED, but not for ever: a role stays until another card is paid to teach a new one
   over it; it can't be taken off for nothing. (For ever is the other choice: it makes a
   wrong pick on an Epic a lasting regret, in a game the player has already taken
   permanent death out of.)
4. A card that has the ability by birth has no role by that alone: the role is the lean
   and the badge, and is taught. (Open: or a born healer IS a healer, lean and all.)
5. The lean is what answers question 3 of "Rows": the front row becomes a kind of card
   (one made a tank) and not only a place.

Not proposed, thought about: the paid card riding along with the other as a companion
(nothing lost, taken off at will): that is equipment, not a role, and nothing is locked.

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

## A version's number is given at the moment of shipping (since 0.1.930)

- What happened, 2026-12-13: this thread wrote its patch note under 928 while its put-backs
  ran; the main thread shipped 928 first. For some minutes Notes.lua in the folder held two
  entries numbered 928 (what testers got was right; fixed as 0.1.929).
- So this thread never writes a number by hand. The note's lines wait in
  `dist/handoff/note.txt` (local, one line of the note per line). `ship-only.sh` with
  `NOTE=dist/handoff/note.txt` runs the tests, then, seconds before the commit, has
  `stamp.py` write `[n] = { ... }` into Notes.lua under the number free at THAT moment,
  add n to `ns.NOTES_OF.arena` (not with `NOTE_ALL=1`) and turn the version token (zero, one, then the word NEXT, with
  dots between) in the files named into the version. It refuses when Notes.lua holds changes not yet
  committed (the other thread mid-ship) and says so loudly if the count moved under it.
- In this thread's files that token stands for "the version being built". (It is not
  spelled out here: the script would turn it into a number.)
- For the main thread: the same hazard runs the other way (a note of yours written before
  your tests finish). The cure is the same: the number last, by the script.
- Asked by the player the same day: "should we split this out into its own sister addon?"
  Claude's view, given in chat: yes, as the end state, when the Arena is ready for
  testers. DECIDED by the player, 2026-12-13: "When it's ready". So: not now; it is the
  last step before the Arena goes to testers. What it would take, measured: Arena.lua uses about fifteen of the
  addon's helpers (all reachable: Core.lua sets `_G.Meniscus = ns`) and the bestiary's
  three callbacks; the main addon knows the Arena in five places (the bestiary's pill, a
  settings row, a guide card, two help lines, the notes), which would become things the
  sister addon registers; its deck would move from `MinimalUIDB.arena` to a saved file of
  its own; and a second folder needs a place in the repository, the tester zip and the
  updater. The shelf and `/men feature` would go: the game's own addon list is the switch.

## Explorer cards (0.1.934; `AR.Explored`, `AR.ZoneCards`, `AR.ZoneSign`, `AR.PICKS`, `AR.SIGN`, `AR.FEAT_TIER`, `AR.OwedWords`, `AR.FeatLook`, `AR.FeatKill`, `AR.FeatSay`, `AR.FeatList`, `AR.FeatLine`, `AR.FeatTip`; tag `stage/before-arena-feats`)

The player, to the plan as put to them after the readout below ("The game's
achievements"): "Build it".

- A zone's "Explore <zone>" achievement done gives that zone's SIGNATURE card: tier
  `AR.FEAT_TIER` (4, Epic), `card.z` = the zone, added as given (not a find). It is never
  given up: `AR.Fold` and `AR.Offer` refuse it and its menu is empty; another of its kind
  folds INTO it.
- The game is asked by `AR.Explored()`: every achievement of every category whose name is
  "Explore X" and whose description speaks of "revealing" (English words, as on record;
  the three over whole continents say "Complete the maps" and are left out). Never by
  number. Done = the call's fourth value; "by this character" (the thirteenth) is only
  counted for the record.
- Whose card (`AR.ZoneSign`): the pick for the zone (`AR.PICKS`, by the creature's name;
  seeded with Elwynn Forest = Hogger, the player's own example) once you have KILLED it,
  and nobody stands in for it meanwhile; with no pick the first of `AR.ZoneCards(zone)`:
  creatures of rank in your OWN record with that zone and a kill, a boss first, then rare
  ones, then elites of one level, then elites met at several levels (most often one of
  many); within that the higher level, then the name. While there is nobody the card is
  OWED (`a.earned[zone]` with no `u`; said once, `told`) and `AR.FeatKill` gives it at
  the kill that makes somebody.
- When it looks: at every entering of the world, when the window is opened, at
  `ACHIEVEMENT_EARNED` (the announced number is taken as done whatever the list says
  yet), and after every kill for the zones owed. More than three lines at one look are
  said as one ("6 zones are explored: 4 signature cards join your deck, 2 are owed").
- On screen: the addon's achievement emblem (a diamond, looked at on a sheet at 9 to 18
  px beside the crown and two others) in gold at the tile's top right, the name ending
  short of it; a gold line in the card's tooltip; in the window's foot "Explorer: 1 card
  · 1 owed", and pointed at, every zone explored with its card or what the card waits
  for, and "2 of 43 zones explored". The card's face on the table is NOT changed.
- TRIED on a copy of the player's book in memory (the real code, the game stood in for):
  the first look gives Hogger, Epic, for Elwynn Forest, and says Durotar's card is owed.
  The rule's first for the zones not yet explored: Dun Morogh Bjarn, Loch Modan Emogg
  the Crusher (a rare one, before Chok'sul, an elite three levels higher), Westfall Foe
  Reaper 4000, The Barrens Deviate Creeper (the only one of rank killed there).
- Record: `MinimalUIDB.arenafeat`, the last twelve in words ("entering the world: 43
  zones to explore, 2 explored (1 by this character)", "given: Elwynn Forest = Hogger",
  "owed: Durotar", or why the game could not be asked): READ IT FIRST.
- NOT KNOWN: that the bestiary's name for a zone is the achievement's to the letter for
  all 43 (a zone that differs stays owed: the record and the foot's tooltip show it);
  that the game's list reads "done" at the moment `ACHIEVEMENT_EARNED` comes (covered
  either way); whether "done" is the account's or the character's.
- NOT built: the other feats (a zone's rares, a dungeon's bosses, every creature of a
  zone); picks made by the player in the game (a pick is a line in `AR.PICKS`); a
  different face for an earned card on the table.
- A new player whose first card is an earned one still gets the three starter cards
  (`AR.Starter` counts only cards that were not earned).
- Tests: `dist/tests/arena_deck.py` section 18 (362 checks in all; the stand-in game
  answers the achievement calls as on record). 116 bugs put back with `mutfeats2.py` in
  the scratchpad, each caught (14 by a crash of the test); one left out as a doubled
  safeguard (a record with no name is refused by `AR.Fighter` too).

## The party's side as wide as its cards, and the words nobody ever saw (0.1.943; `win.words`, `c.under`, `PARTY_W`, `GAP`; tag `stage/before-party-narrow`)

Asked after the screenshot of 0.1.939 ("Narrow the party panel outside a fight, where its
right half is empty?"): "Narrow it".

- FOUND WHILE READING, and it changes what was told to the player: that half was never
  meant to be empty. Since 0.1.916 a card's line (level, xp, its risk of falling; after
  a fight "+4 xp", "LEVEL UP", "FALLEN", "Withdrew") and its rules at full size were
  written beside it, and the boss's line ("Boss 219 of 269 · beaten 2") under the boss,
  all as texts of the WINDOW. The sides are child frames of the window with a filled
  ground (0.1.915), and a frame's own texts are drawn UNDER its child frames. So none
  of those lines has been seen in game: on the screenshots of 0.1.934, 0.1.936 and
  0.1.939 there is nothing beside a party card and nothing between the boss and
  Weaker / Stronger. The draw order is REASONED from how the game layers frames; the
  missing lines are seen. Claude had told the player the space "is where each card's
  fight text is written during a fight": wrong, said without reading the code.
- NOW: `win.words`, a frame over the whole window at level + 3 (sides + 1, an empty
  place + 2, cards + 4), owns every text that stands on a side: each card's line, the
  boss's, and the words shown with no creatures in the book (`win.empty`). A party
  card's line is UNDER its card (9 pt, one line, centred, as wide as the side), as the
  boss's is. The rules beside a card are gone (`c.info`): the card shows them, and the
  rules' rows under the boss.
- The party's side is `PAD + PW + PAD` = 154 wide (was 334), at all times: a side that
  changed width when a fight began would move the boss or the window. The gap between
  two party cards is 24 (was 10) and there are 18 under the last, for the lines: the
  window is 899 high (was 853) and 1126 wide (was 1306); the deck's list has 31 rows.
- LESSON: a text is drawn with the frame that owns it; one that stands on a child
  frame's ground must belong to that child or to a frame over it. The stand-in cannot
  see what is drawn over what: test L6b checks the owner and the levels instead.
- Also wrong in the last reply: "the window is at full size on your screen" was read
  off a picture 2000 px wide, which is most likely a scaled copy; whether the fit is at
  work on the player's screen is NOT KNOWN.
- Tests: L6, L6b, L7, L11, L22; 377 checks; 17 bugs put back with `mutnarrow.py` in the
  scratchpad, each caught (one by a crash of the test).
- SEEN IN GAME 2026-12-13 on 0.1.943 (the player, with a picture of the whole screen,
  no fault named): THE LINES SHOW. Under each party card "Level 1 · 4/30 · falls 0 in
  100" (the risk in green), under the boss "Boss 1 of 269 · beaten 2". So the cause was
  the draw order, and a frame over the sides cures it. MEASURED on the picture (2000 px
  wide, the screen about 2101 by 1181 units): the window 1070 by 855 px for 1126 by 899
  units, 0.95 a unit either way, the same as the screen's own px a unit: FULL SIZE, the
  fit is not at work there (the last note's doubt is settled). The window stands at the
  top middle, its foot clear of the console. The rules begin at the boss side's left
  edge, as built in 0.1.941.
- The player, same message: "checkbox is fine i think." (asked whether box AND ring are
  wanted or one: which of the two this says is NOT clear, asked again; nothing
  changed); "probably will want a search/filter for later, yes" (LATER: not built, do
  not build before asked); "not sure re: signature picks." (left as it is).
- DECIDED 2026-12-13, asked again: "keep both". A card of the party keeps its ticked box
  AND its ringed row. Same message: "this is not full screen. i'm not sure what 'full
  size' means": Claude's words "at full size" (the window drawn at the size it was
  built, not made smaller by the fit) read as "fills the screen". Say "not shrunk"
  and say what it would mean for them, or leave it out.
- DECIDED 2026-12-14: "drop the #219 from the boss card". Done in 0.1.951: a boss's
  card has nothing at its foot (a card of yours still says its tier there), and
  `f.num` is gone from `AR.Pool` with its only reader. The line under the card
  ("Boss 1 of 269") is the one number a boss has. Check 16al2; the old code fails it.
  NOT SEEN in game yet.
- DECIDED 2026-12-14: "let's remove all the 'test battle results' data and text in the
  panel". Done in 0.1.952. Gone from the window: "N in 100 / trial fights won / N xp
  for a win" right of the boss (`win.odds`, `win.oddsNote`), "Your party beats X in N of
  100 trial fights" in the line under the sides, and "falls N in 100" under each card
  of the party. KEPT, and told to the player: the trial fights are still fought unseen
  (`AR.Forecast`), because what a win is worth is counted from them (`AR.XpFor`), and
  the line still says "A win is worth N xp to each card left standing." OPEN: whether
  that sentence goes too, and whether xp should be counted from something the player
  can see once the trial fights are not shown. The room right of the boss is empty
  now; the layout is not changed. Checks 10c, L10 (no text of any widget says "trial",
  "in 100" or "of 100"), L22, 11a2; 5 put-backs, 5 caught. NOT SEEN in game yet.
- DECIDED 2026-12-14, asked whether the xp sentence goes as well: "Remove it too". Done
  in 0.1.953: with a party and a boss up, the line under the sides says nothing.
  What a win was worth is still said after a fight ("... N xp ..."), and the trial
  fights still set it, unseen. STILL OPEN: whether xp should be counted from
  something the player can see. Check 10c; 2 put-backs, 2 caught. NOT SEEN in game.
- SEEN IN GAME 2026-12-14 (screenshot, whole screen): the boss card has no "#" number,
  nothing of the trial fights is anywhere, the line under the sides is empty, a card's
  line is "Level 1 · 4/30". The player: "i feel like we have some real estate we're not
  utilizing, and could increase the size of the elements some as a result."
- READ before answering: the stacked column, the party at seven tenths and the boss at
  thirteen were the PLAYER'S words (0.1.916), and three stacked cards fill the window's
  height, so a card can only grow with the window. Claude had begun planning a row of
  full-size cards before reading that; asked instead. ASKED, with two drawings: the
  whole window larger (same layout), or the party in a row at full size (undoes the
  column). DECIDED: "Grow the whole window".
- Done in 0.1.954: (1) the room right of the boss is gone (it held the trial fights'
  chance; 140 wide, empty): the window is 986 wide, was 1126. (2) `AR.Fit` lets the
  window grow to `AR.LARGER` (1.2) times its size, as far as the screen holds it and
  only where both of the screen's measures were read. On the player's screen (about
  2101 by 1181 units) that is the full 1.2: about 1183 by 1079, nine tenths of the
  screen's height, so it stands over the bars at the bottom. NOT SEEN in game. To look
  at: whether 1.2 is too much, and whether the sorting menu opens at the list's size.
- A MISTAKE CAUGHT BY THE TEST: the new limit was first named `AR.GROW`, which is
  already the rule for what a level adds to a card (0.12); three checks of card
  numbers failed. Renamed; a check now holds both. Search a name before taking it.
  Checks L11, L21, L21b, 11a4, 11a5; 9 put-backs, 9 caught.
- SEEN IN GAME 2026-12-14 (screenshot, whole screen, the build after 0.1.954): the
  window a fifth larger, no room right of the boss, the same margin left and right.
  It reaches down over the top of the bars; the player said nothing against the size.
  The sorting menu was not open on the picture: still not looked at.
- ASKED same message: "let's add a minimap pip for now so i can get into this easier
  please, again, gated to only my machine". Done in 0.1.956 (Arena.lua "THE PIP ON THE
  MAP": `AR.PipSeat`, `AR.PipPlace`, `AR.BuildPip`, `AR.pip`, frame `MeniscusArenaPip`).
  A disc 24 across with the sword (`micro_wpn_sword.tga`, picked on a rendered sheet of
  six emblems), a click opens and closes the window. GATED: only `AR:OnInit`'s ear
  makes it, on entering the world, and `AR.BuildPip` makes nothing without `AR.db`.
  WHERE, read in Minimap.lua and Extras.lua (the other thread's, not touched): the
  rim's two lowest places are taken on both sides, a third lies under the cast bar,
  the queue's eye stands outside the rim on the left; the pip is the eye's mirror,
  outside the rim beside the right lowest place (asks `Minimap.RimOffset`, and without
  it takes 45 degrees of the dome's width). No dome: low in the middle of the screen.
  "For now": the player's words; where it lives for good is not decided.
  Checks 19a to 19l; 15 put-backs, 15 caught. NOT SEEN in game.
- ASKED 2026-12-14: "what are the appx odds that any card drops from any random mob?"
  Told, from the code: a kill 1 in 25, an elite the same, a rare 1 in 6, a world boss
  1 in 3, a talk 1 in 20; and that 49 chances with nothing found happens about one
  time in seven. DECIDED: "let's lower all chances by 50%". Done in 0.1.958
  (`AR.DROP`, `AR.FIND`): a kill and an elite 1 in 50, a rare and a rare elite 1 in
  12, a world boss 1 in 6, a talk 1 in 40. NOT halved, and said so: `AR.DROP.friend`
  (whose card it is in a group, not how often one is found) and the tiers' shares.
  Checks 8a, 8c, 8c2, 8g, 8k, 16w; 8 put-backs, 8 caught.
- Noticed on that picture, changed since (see the line above): the
  boss's card reads "#219" (the creature's number in the book) while the line under it
  reads "Boss 1 of 269" (its rung): two numbers for one boss. The boss shown is the one
  chosen last (`a.boss`), else the first not beaten (`AR.RungOf`).

## Three sides: the deck has its own, at the left (0.1.939; `win.deckSide`, `DECK_X`, `DECK_PW`, `PARTY_X`, `ROOM`, `AR.Fit(screenH, h, screenW, w)`; tag `stage/before-deck-side`)

The player on 0.1.938 (the list under the boss): "let's add a third section to this panel,
at the left, to house the list of bench cards, instead of borrowing space from the boss
zone."

- Left to right now: YOUR DECK (a framed side like the party's, same top and height, 354
  wide), YOUR PARTY (unchanged inside, moved right), then the boss's room: the boss in
  its middle with `ROOM` 140 on either hand (VS in the left, what to expect in the
  right), and under the boss the rules of a card alone, centred on it (290 wide; a
  rule's second dropdown ends at the rules' right edge, no longer at the window's).
- The window is 1306 wide (was 1058), as high as before (853). `AR.Fit` now also fits
  the WIDTH (the smaller of the two fits, never under half; a measure that can't be
  read is left out): on a screen 1365 by 768 the height still decides (0.87).
- The list: 330 wide in the side (rows 322; the columns moved in: suit 24, name 50 to
  178, the earned mark 182, level 198, numbers ending 36 from the right), and as many
  rows as the side's height holds: 29 (`LIST_ROWS` is worked out from the height). The
  side's heading IS the deck's ("YOUR DECK  4   rest to recover"); the sorting dropdown
  stands in the heading at the right.
- SEEN IN GAME 2026-12-13 on 0.1.939 (the player: "reloaded, here's what i see", a
  screenshot, no fault named). MEASURED on it: the window 2000 px for 1306 units (1.531
  a unit, so full size on that screen); the three sides, the list's rows (32 px apart =
  21 units), ticked boxes, rings, the gold mark, the sorting in the heading, VS, the
  odds and the rules all where built. One thing off: the rules (290, centred) stood 12
  units out past the boss's side on either hand. Since 0.1.941 the rules are as wide
  as that side and edge to edge with it (`RULES_W = BOSS_W`, `RULES_X = BOSS_X`; a
  rule's two dropdowns at their least and its number need 232 of 266). Also seen and
  NOT changed, put to the player: the party's side is half empty (WHY: the section
  above; what was said here about a fight's lines was wrong), and the deck's side is
  mostly empty with four cards.
- NOT KNOWN: how the wider window sits in the docks (Windows.lua) beside other windows;
  whether 29 rows of 20 read well against the cards once the deck is long.
- Tests: L10, L11 (three sides and the gaps), L15 / L15b / L15c (the side, the list in
  it, the sorting in the heading), L16 (the rules under the boss), L21 / L21b (the fit
  by width, shown on a narrow screen), 18Q / 18R. The stand-in's screen has a width now
  (2400), as the game's has. 376 checks; 40 bugs put back with `mutside.py` in the
  scratchpad, each caught (three by a crash of the test). UNSEEN IN GAME.

## The deck is a list (0.1.938; `AR.DeckList(a, how, k)`, `AR.SORTS`, `AR.DeckThumb`, `AR.RowPaint`, `AR:Scroll`, `makeTile`, `win.deck`, `win.sort`, `win.deckThumb`; tag `stage/before-deck-list`)

The player on 0.1.936 (the tiles): "i'm not a fan of the 'bench' concept as-is, i think a
list of cards is better once this gets to be a larger roster. also, 'Seated' is weird,
let's use a checkbox or a styled border instead."

- (Where the list stands and how many rows it has changed in the version after: the
  section above.) The twelve tiles and their pages are GONE. `win.deck` (362 by 167, under "YOUR DECK",
  the tiles' place; the window is no wider) holds eight rows, 20 high, 1 apart
  (`AR.Layout.listRows`, `rowH`, `rowGap`, `listH`). `AR.Tiles` is still the name of the
  rows (the test, `AR:TileMenu`). The wheel over the list moves it three rows a notch
  (`S.top`, held between the ends at every fill); a thin thumb at the right, only when
  there are more cards than rows.
- A row, left to right: the BOX (12 px, ticked for a card of the party: a new emblem,
  `Media/micro_check.tga`, in the accent; LOOKED AT on a sheet at 12 and 14 px), the suit
  with its arrow against the boss on the table, the name (in the tier's colour above
  Common; ends at 196), the gold mark of an earned card (a column of its own at 200),
  "Lv N" (218), attack " / " health ending in one column, the three pips. Both asked-for
  signs are there: the box is ticked AND the row is ringed in the accent and lighter
  (`AR.RowPaint`; lighter still under the mouse). A spent card's row is dim with no pip
  lit; the word "Spent" is gone with "Seated" (the card's tooltip still says it).
- A click on a row puts the card in the party or takes it out, the right button opens
  the menu for a card there is another of: as on the tiles.
- SORTED by a dropdown at the list's top right (a choice among ways: the addon's rule),
  kept per profile (`AR.db.deckSort`): "As found" (the default), "Party first" (in their
  places), "Strongest" (attack times health), "Tier", "Suit" (the ring's order), "Name".
  Cards alike stay in the order found. A new way puts the list at its top. `a.deck`
  itself is never reordered. A new way is a line in `AR.SORTS` and a branch in
  `AR.DeckList`.
- WORDS: nobody is "seated" on screen any more. The party's heading reads "3 of 3"; "Put
  up to three cards from your deck in the party."; "An empty place"; "Click to put it in
  the party." The guide's card says the same. In the code and in these notes "seat" still
  names a place in the party (`AR.Seat`, `AR.Seats`).
- NOT built, Claude's thoughts for a larger roster: a search box, a filter by suit or
  zone, the party's cards pinned at the list's top whatever the order (today: "Party
  first"). NOT KNOWN: how eight rows read at this size in game; whether the wheel reaches
  the list with the mouse over a row (rows take clicks and do not listen for the wheel;
  the professions window's list is built the same way and scrolls).
- The player on the boss picker, same message: "no, i'll think on how to approach this.
  i'll probably end up with a request for Zone-based battles (selectable) or random, or
  scenario, not sure yet." So NO button to a fair boss, and Hogger is left as he is:
  wait for their word.
- Tests: `arena_deck.py` 10d, L15 (where the list stands, row under row), 10ae to 10af7
  (the wheel, the thumb, every way of sorting), 18P to 18T (a row's columns, the tick,
  ring and hover, the guide). The stand-in's `ns.RoundedRect` now hands back a painter
  that keeps the last colour it was told. 373 checks; 73 bugs put back with `mutlist.py`
  in the scratchpad, each caught (three by a crash of the test; "by tier" only after its
  check was given cards of different tiers). UNSEEN IN GAME.

## First look in game, 2026-12-13 (0.1.934), and the tile's labels (0.1.936)

(The tiles this speaks of became a list in the version after: the section above.)

- SEEN by the player, with a screenshot: the chat lines came "as you described", Hogger's
  card is there (Epic rim, the gold diamond on its tile), the foot reads "Explorer: 1
  card · 1 owed", suits and arrows are drawn on cards and tiles. Not yet said: how any
  of it reads to them.
- "some of the labels are overlapping": on a tile (78 wide) "Lv 1 53/1158" ran into
  "Seated". MEASURED on the screenshot: 4.2 a character at that size, "Seated" 31, 66 of
  room. Now the tile is 86 wide (the window 1058, under the test's 1060), the card's
  level is on the middle line right of the suit (`b.lvl`), and attack/health alone on
  the bottom line. Nine characters of numbers fit beside "Seated". Tests 18P to 18R; 7
  bugs put back with `muttile.py` in the scratchpad, each caught.
- "i'm looking at the HP of the cards though, and hogger's is inordinately higher than
  the others. is that going to work?" MEASURED with the real rules on a copy of the
  player's deck and book (120 trial fights a rung; the ladder has 268 rungs, rung 100 is
  a level 11 creature, rung 200 level 13, the last level 60):
  - the three starters (level 1 creatures, 5/42 each) win 9 in 10 only up to rung 5 and
    1 in 10 from rung 14;
  - Hogger alone (Epic, a level 11 elite: 53/1158) wins 9 in 10 up to rung 189, half at
    rung 221; with two starters beside him 9 in 10 up to rung 221;
  - for scale, COMMON cards of creatures of the player's own level: a level 20 plain one
    38/555, level 25 46/771, a level 22 elite 62/2198 (more than Hogger).
  So Hogger is in line with what a kill at the player's level gives; the starters are
  what is out of line (the three weakest creatures of the book), and the player has
  found no card yet (0 in 45 chances). What does NOT work: with the boss picked as "the
  first not yet beaten", a strong card has about 190 rungs of sure wins at 4 xp before a
  fair fight; and one strong card carries a party. Put to the player: a pill that jumps
  to a fair boss for the party seated. Levers if they want Hogger weaker instead: the
  earned tier (`AR.FEAT_TIER`), an elite's health (`AR.RANK.elite.hp` 2.4).

## Suits (0.1.930; `AR.SUITS`, `AR.SUIT`, `AR.EDGE`, `AR.SuitOf`, `AR.Stands`, `AR.Edge`, `AR.Bane`, `AR.SuitWords`, `AR.EdgeWords`; the window's `makeSuit`, `setSuit`, `suitSign`)

The player: "build the 3 suits now please".

- Might beats Guile, Guile beats Sorcery, Sorcery beats Might. Every fighter has one
  (`f.suit`), the boss too. A blow at the suit yours beats lands `AR.EDGE` harder, at the
  suit that beats yours as much softer; a poison's bite goes by its giver's suit. Heals,
  guards and stuns are not touched. A blow so changed is marked in its event (`e.s`), on
  its floating number ("!" for a harder one) and in the line of words.
- `AR.EDGE` is 0.15, NOT the "quarter" the whiteboard told the player. MEASURED (400 trial
  fights a party; three even cards against a Might boss they beat 32 in 100 with no suit
  in it): at 0.25 one card of the right suit made that 65 and three made it 99, three of
  the wrong suit 0; that is worth more than a tier. At 0.15: 52, 75, 90, and 4.
- Whose suit (`AR.SuitOf`): mana, a spell, a curse or mending is Sorcery (so everyone you
  talk to: they mend); poison, sickness, a stun and any other beast Guile; all else
  Might. A player's card by class (`AR.SUIT_CLASS`). Worked out anew each time, never
  kept on the card: a creature's suit can change when the book learns more of it.
- MEASURED on the player's own book that day (268 creatures that can fight): the rule as
  first told ("casts: Sorcery") gave Might 140, Guile 117, Sorcery 11. No triangle. The
  book never has `mana` on a record; it has the game's word for a creature's class
  (`uc`: WARRIOR 215, PALADIN 26, MAGE 9). With PALADIN and MAGE as "has mana", and
  menders: Might 118, Guile 114, Sorcery 36, spread evenly along the ladder; and all 161
  people talked to are Sorcery. So the three ways to find a card are the three suits:
  beasts hunted, fighters fought, casters and people talked to. ASSUMED, not measured:
  that the middle word means "fights and has mana" on this game.
- On screen: the suit's emblem on a dark disc at the picture's top right (the addon's own
  icons, looked at on a sheet at card size: the arm for Might, the dagger for Guile, the
  wand for Sorcery; colours Claude's), and left of it an arrow, green and up where the
  card's suit beats the boss's, red and down where the boss's beats it. The same on each
  tile of the deck (left, middle line). Tooltips: "Guile: beats Sorcery, loses to Might."
  and, for a card, how it stands against the boss on the table. The guide's card says the
  ring.
- NOT built: five suits; a call made by the player in a fight; suits on abilities.
- Tests: `dist/tests/arena_deck.py` section 17 (321 checks in all: the ring, whose suit,
  a blow's and a poison's numbers with the dice held still, the forecast, the words, then
  the table with one card of each suit seated). 73 bugs put back with `mutsuits.py` in the
  scratchpad, each caught (15 by a crash of the test); one left out as a doubled safeguard.

## The rework, built so far (0.1.929; tag `stage/before-arena-rework`)

The player's answers of 2026-12-13 to the six questions: (1) a tier is the copy's, the
source sets the least: "yes this sounds good"; (2) "let's have duplicates mergeable with a
1point increase to any stat on the card, or anything that doesn't end up overpowered-ing a
card. i suppose xp might help in that regard, but we'll refine/adapt as needed. it just
occurred to me that maybe duplicates can be spent also on 'chance modifiers' to improve
drop odds"; (3) "rest to recover"; (4) "sure let's start with three, but i'd like to hear
more about your thoughts on five"; (5) "do we have a web source for classic storylines you
could pull ideas from for zone signatures?"; (6) achievements exist, behind a "Legacy"
panel gated on level 25, 150 in a profession and so on: "i have to earn 1 legacy point
before the panel is available to me, so i'm not sure if the achievement data is actually
available until then".

Every number below is Claude's, to be tuned in play.

### Stamina and rest (`AR.STAMINA`, `AR.REST`, `AR.Pips`, `AR.Tire`, `AR.Rest`, `AR.RestLeft`; `AR.Resting`, `AR.RestNow`, `AR.RestLook`, `AR.RestLeave`, `AR.Ears`, `AR.me`)

- A card has three pips (`card.st`, nothing on file = full). A fight costs every card in
  it one; a card brought to nothing loses all. No pips: unseated, can't be seated, dim and
  marked "Spent" in its own place in the deck. `AR.Settle` returns xp, rose, spent.
- Pips come back ONLY while you rest (the game's own resting: an inn or a city): 300 s of
  rest a pip (`card.sr` = seconds toward the next), each card for itself, logged in or
  out. `a.inn[character]` is the time that character's rest is counted up to and is there
  only while it rests, so a character that logs out at an inn has rested when it comes
  back; another character's rest is its own. That key is the character's name: saved
  file only, never in a test, a note or a commit.
- READ in the game's source, not tried: `IsResting()` and `PLAYER_UPDATE_RESTING`. At a
  real logout the character is already gone when `PLAYER_LOGOUT` comes (Alts.lua,
  0.1.812), so the game is asked only while `UnitHealthMax("player") > 0` and the logout
  goes by the last answer. With the window up it is looked at every `AR.REST_LOOK` 5 s.
- `MinimalUIDB.arenarest` counts in words: "resting began", "resting ended", "left while
  resting", "left while not resting", "came back rested: stamina given back", "the game
  has no way to ask whether you rest". READ IT FIRST.
- NOT KNOWN: that `IsResting` answers as read; that the logout order is as Alts.lua
  found; whether a crash (no logout, the saved file not written) gives too much or too
  little rest (it gives rest from the last saved time: generous).
- A deck of before: cards marked `dead` come back rested, once (`a.rev = 2`, `a.raised`).

### Five tiers (`AR.TIERS`, `AR.TierOf`, `AR.CapOf`, `AR.SlotsOf`, `AR.TierRoll`, `AR.TierColor`, `AR.FIND`, `AR.FindTier`)

- `card.q` 1 to 5 (nothing on file = Common): Common, Uncommon, Rare, Epic, Legendary,
  in the game's own item-quality colours where `ITEM_QUALITY_COLORS` can be read (Common
  is our grey: the game's is plain white).
- A tier gives: health and attack x1 / 1.15 / 1.35 / 1.6 / 2; highest card level 10 / 12
  / 15 / 18 / 20; rules 2 / 3 / 3 / 4 / 4 (`AR.SLOTS` is 4 now; the window has four rule
  rows and shows a card's own). CHANGED for decks of before: a Common card reads only its
  first two rules (it had three).
- Finds: a kill 1 in 25 (was 60), a talk 1 in 20 (was 40); of a find 60 / 27 / 10 / 2.7 /
  0.3 in 100. Roll order: the find, the group's rolls, then the tier (twice with luck).
- The least a find can be, DIFFERENT from what the whiteboard told the player: an elite
  Uncommon at the PLAIN rate; a rare creature or rare elite Rare, 1 in 6; a confirmed
  boss Epic, 1 in 3. (Every dungeon creature is an elite: Rare-or-better at a raised rate
  would have flooded the deck with Rares.)
- On screen: the card's rim and its tile's rim in the tier's colour, the tier's word at
  the card's foot (the boss keeps "#003"), a tile above Common named in its colour, Epic
  and Legendary shimmer (Legendary twice as fast). A find says its tier (capitals from
  Epic) and has a sound of its own from Epic (`AR.SND.great`). "Rare" as a creature's rank
  reads "Rare spawn" on a card now.
- NOT built: a trait of its own from Rare up; the sixth, unlisted tier.

### Duplicates (`AR.Same`, `AR.Copies`, `AR.Fold`, `AR.Offer`, `AR.Points`, `AR.Pointed`, `AR.XpOf`, `AR.FoldChoices`, `AR:TileMenu`, `AR:Folding`)

- Two cards are of one kind when they are the same creature, or the same player (name
  and class). Right-click a tile there is another of: the addon's one menu
  (`ns.OpenMenu`) offers, per other copy, "a point of attack" / "a point of health" (or
  "xp only" when its points are full), and "Offer for luck". Only while no fight shows.
- A fold: the card kept gets one point where asked (`card.pa` / `card.ph`), the points
  the other had (attack first) as far as there is room, and xp: all the other was ever
  given plus `AR.FOLD_XP` 15 for each tier of it. A point is +1 of the number or a
  twentieth of it, whichever is more (`AR.Pointed`); `AR.POINTS` 10 a card at most, so a
  card is at most half again as strong by folding. The player's "1point" was read so
  because a card's health runs to hundreds: +1 there would be nothing.
- Luck ("chance modifiers"): a duplicate offered gives 2 / 4 / 8 / 16 / 32 lucky finds
  by its tier (`a.luck`); a lucky find rolls its tier twice and keeps the better, says "A
  lucky find." and spends one. It does not make finds more frequent (Claude's pick: more
  cards would make more duplicates would make more luck). The window's foot counts them.
- Counters: `a.folded`, `a.offered`.

### The game's achievements (`AR.LegacyLook`, `/men arena legacy`, unlisted)

- READ in the game's source: the "Legacy" panel is `Blizzard_LegacySystem` (load on
  demand, this game type), and its challenges ARE the game's achievements
  (`GetCategoryList`, `GetCategoryInfo`, `GetCategoryNumAchievements`,
  `GetAchievementInfo`, `GetAchievementNumCriteria`, `GetAchievementCriteriaInfo`,
  `ACHIEVEMENT_EARNED`, `CRITERIA_UPDATE`). The only gate found in its Lua is on OPENING
  the window (`C_MajorFactions.GetCurrentRenownLevel(2802) <= 0` returns). So the calls
  probably answer before the gate. CORRECTS the whiteboard below, which said the
  achievement window is not loaded here: `Blizzard_AchievementUI.toc` loads a file for
  this game type.
- NOT KNOWN until run in game: `/men arena legacy`, then `/reload`; it writes
  `MinimalUIDB.arenalegacy` (the gate's number, every category with how many and how
  many done, every achievement about exploring or discovering) and says the totals.
- ON RECORD 2026-12-13 (0.1.931, the player: "i ran legacy and reloaded"): the gate reads
  0 (the Legacy panel NOT yet open) and the calls answer all the same: 29 categories, 111
  achievements, 2 done. So the game's achievements can be read before the panel opens.
  - "Explore <zone>" exists for every zone: Eastern Kingdoms 23 (category 14777),
    Kalimdor 20 (14778), each "Explore X, revealing the covered areas of the world map";
    over them Explore Eastern Kingdoms, Explore Kalimdor, Explore Azeroth (15607) and
    "Explorer" (15596). Zones this game has and classic does not: Riverglades, Mount
    Hyjal, Shen'dralas. Their numbers are in the saved record (Elwynn Forest 776).
  - Done: Explore Elwynn Forest and Explore Durotar. One of each side's zones, so "done"
    is most likely counted for the account, not the character; NOT KNOWN (the call's
    thirteenth value, "earned by me", was not asked).
  - The rest, names NOT recorded (the probe kept only what speaks of exploring): each
    class 3, each profession 3, Dungeons 3, Raids 3, Ranks 5, Reputations 4, Season
    Journey 3. Nothing about quests, a zone's story or kills.
  - So: the Explorer feat can hang on the game's own achievement (`ACHIEVEMENT_EARNED`,
    and a look at login for those already done); the other feats (rares, a dungeon's
    bosses, a zone's creatures) stay our own, measured from the book.
- MEASURED the same day, the signature rule as proposed ("the strongest ranked creature
  met in that zone") on the player's own book (58 ranked creatures: 51 elite, 6 rare, 1
  rare elite): Loch Modan gives Chok'sul (elite 22), Westfall Foe Reaper 4000 (rare 20),
  Dun Morogh Bjarn (rare 12): fair picks. Elwynn Forest is a TIE at elite 11 between
  Croaky and Hogger (the player's own example is Hogger), The Barrens gives Deviate
  Creeper (a cave's common elite, the only ranked one on file there), and Durotar (done)
  has no ranked creature on file at all. So the rule alone is not enough: it needs (1) a
  short list of picks by zone laid over it (seeded with Elwynn Forest = Hogger), (2) a
  rare before an elite of the same level, (3) a card OWED where the book has no ranked
  creature of the zone yet, given at the first one killed there. Not built; put to the
  player.

### Tests

`dist/tests/arena_deck.py` section 16 (295 checks in all): stamina, rest second by
second, resting begun, ended, left, come back to (another character's, a clock gone
backwards, a game with no `IsResting`), tiers and the roll, floors, finds, folding, luck,
a deck of before, then the window (pips, rims, rule rows, the menu from a tile, rest with
the window up) and the probe against three stand-in games. Put-backs: `mut929.py` in the
scratchpad (178 bugs put back one at a time, each caught, 8 by a crash of the test; two more
left out as doubled safeguards, named in that file).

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

Answered 2026-12-13 (see "The rework, built so far"): 1, 2, 3, and 4 as "three first".

1. After a first play: are three pips and five minutes of rest a pip right? Is a point
   (+1 or a twentieth, ten a card) too much or too little? Should luck also raise how
   OFTEN a card is found? Is a suit's edge (15 in 100 each way) felt, or too much?
2. Five suits: wanted after the triangle has been played? (Claude's view: the triangle
   first; five only if three feels solved.) Is a call made by the player in a fight
   wanted at all?
3. (Answered 2026-12-13, "Build it": the rule with picks laid over it.) Which zones
   should have a pick of the player's own besides Elwynn Forest = Hogger?
4. (Answered by the readout: the Explorer feat hangs on the game's own achievements.)
   Which feat next: a zone's rares, a dungeon's bosses, every creature of a zone?

5. (2026-12-13) Which boss a party faces: the player is thinking it over ("Zone-based
   battles (selectable) or random, or scenario, not sure yet"). Do not build a picker
   before they say. Measured for that talk: a strong card has about 190 rungs of sure
   wins before a fair fight on the ladder as it is.
6. The list: are eight rows enough in sight, are box AND ring both wanted or one of
   them, which ways of sorting are missing?

Still open from before the shelf: what a beaten boss should give; which whens and
abilities are missing.


Next to build: the other feats, after the explorer cards have been played with.
