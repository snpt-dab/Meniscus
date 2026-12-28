local _, ns = ...
local CreateFrame = ns.CreateFrame
local T = ns.Theme

-- Patch notes: what changed between the version you last ran and this one,
-- shown once after an update.
--
-- THE RULE (CLAUDE.md, "Patch notes"): every version a player could notice
-- gets an entry in NOTES below, under its number (the last part of the
-- version: 0.1.717 is 717), written for a player: what is different on
-- screen, not how. dist/build.py refuses to build a version that has
-- neither an entry nor a place in QUIET (versions with nothing to notice:
-- tests, notes, a tool of ours).
--
-- How the window picks: MinimalUIDB.notesSeen is the last version whose
-- notes you closed (one for the whole account). After an update it shows
-- every entry above that number, up to the version you now run, newest
-- first; "Got it" moves the number up. A first install shows nothing.
-- "/men notes" shows the last ten versions' notes at any time;
-- "/men notes all" shows every one there is.

ns.NOTES = {
    [1279] = {
        "Curios: the game only writes what you found to disk when you log out or reload, so a crash can lose it. After a find (a card, an ability, a weapon, a relic) a Save pill now lights at the top of the Curios window: a click reloads the interface, which saves. It waits until a fight on the table or combat in the world is over.",
    },
    [1278] = {
        "Curios: the Focus Fire plan that comes with the game now comes starred: every card you get from then on starts with it as its first line. If you already have a Focus Fire plan, nothing changes; star it yourself, or use Add to all for the cards you already hold.",
    },
    [1277] = {
        "Curios: a plan now comes with the game, Focus Fire: Attack the enemy with the least health that is marked, else one in front, else any. It is in the Plans list; star it or use Add to all to put it on your cards.",
    },
    [1276] = {
        "Curios: a player's card now shows the player's own face and figure while they are in your group and in sight. Away from them it shows their class's emblem, as before.",
    },
    [1275] = {
        "Curios: on an open saved plan, Add to all and Delete now ask on the button itself: it lights and reads \"Add to 12?\" or \"Sure?\", and moving the mouse off takes the question back.",
    },
    [1274] = {
        "Curios: a saved plan can be a default. Click the star on its row in the Plans list: every card you get from then on starts with it as its first line.",
        "Curios: with a saved plan open, Add to all puts it first on every card that does not use it yet (it asks for a second click).",
    },
    [1273] = {
        "Curios: an expedition's row now says \"Reached 2 of 5\" for the furthest fight you ever got to there. Before, \"Fight 2 of 5\", which read as where the run stands.",
    },
    [1272] = {
        "Curios: the report has an Assist column and a fifth corner on its graph: the damage a card added to other cards' hits (a Might it gave, a Mark, an ability it brought back sooner). Dealt is now a card's own hits only.",
        "Curios: the tooltip of the plus under a stat now updates when the point is placed, without moving the mouse off it.",
    },
    [1271] = {
        "Skinning a corpse you never fought no longer counts as a kill in the bestiary, and gives no throw for a Curios card.",
        "A corpse found lying is no longer counted as a kill when it is your target as a fight ends.",
    },
    [1270] = {
        "Curios: a level's colour in the Roam level menu now goes by its larger groups, five or six enemies. Before, small groups made a level look easier than it was.",
        "Curios: in the report, a card that brings another card's ability back sooner (Rally, Quicken) is given part of what that ability then deals or heals.",
    },
    [1269] = {
        "Curios: someone you talk to can give a card once an hour each. Before, once a day.",
    },
    [1268] = {
        "Curios: after an expedition's boss, every hurt card gets half of its health back, the same as a fallen one. Before, only fallen cards did.",
    },
    [1267] = {
        "Curios: a zone of an expedition is now a map of paths that all end at its boss. It stands where the face-down card was. Click a lit place, then Set out.",
        "Curios: a pack is a fight with a supply after it. An elite is one strong enemy that gives a weapon and a supply. A rest has no fight: every card gets a third of its health back, and a fallen card stands up at a third.",
        "Curios: an expedition already under way gets a map too.",
    },
    [1266] = {
        "Curios: fixed an expedition fight taking cards that were low on vigor off the board (the supply chosen next then healed nobody). An expedition left that way gets its cards back when you open Curios.",
        "Curios: on an expedition, the victory report shows each card's health, so a supply can be chosen knowing who is hurt.",
        "Curios: the supplies have icons of their own.",
    },
    [1265] = {
        "Curios: when an ability levels up, the report now shows the change in the card's own numbers, as its tooltip does (\"Damage 6-11\" to \"7-12\") instead of a percent.",
    },
    [1264] = {
        "Curios: the merge box's heading over the abilities now reads \"Keep which innate ability card?\".",
    },
    [1263] = {
        "Curios: the merge box lists the skills the new card will have, and always shows its ability slots.",
        "Curios: the merge box says that what is slotted on the two lost cards returns to the inventory.",
        "Curios: \"Highest skill of the three\" now reads \"All trained skills\".",
    },
    [1262] = {
        "Curios: the merge box no longer shifts while you click in it. It keeps its top edge in place and only grows downward.",
    },
    [1261] = {
        "Curios: in the merge box any card of the kind can be the one kept. Each row has a Keep mark and a Lose mark; click a mark to change it.",
        "Curios: each row of that list shows the card's xp bar.",
    },
    [1260] = {
        "Curios: the merge box's headings now read \"Lose which two cards?\" and \"Keep which ability card?\".",
    },
    [1259] = {
        "Curios: the stat changes under each ability in the merge box are gone; the list beside the card shows them once an ability is picked.",
    },
    [1258] = {
        "Curios: the Merge button in the merge box now asks twice: the first press turns it into \"Click again\", the second merges.",
    },
    [1257] = {
        "Curios: with more than three of a kind, the merge box now lists them. The open card is marked KEEP, two are marked LOSE, and a click on a row changes which two are lost.",
    },
    [1256] = {
        "Curios: merging is now shown: the three cards fly from the roster into the card in the middle, which flashes and becomes the merged card. About two seconds; a click skips it.",
    },
    [1255] = {
        "In a fight, a buff of your own that is running low now shows in its pill's place, with the time left. It is a warning only: a click there does nothing until the buff has gone.",
    },
    [1254] = {
        "Curios: in the merge box the stat changes under each ability are now counted from the card as it is, the same way as the lines beside the card. Before, the two were counted from different starting points and could seem to disagree.",
    },
    [1252] = {
        "Bestiary: the Elite and Boss marks show their name only; the sentence under each is gone.",
    },
    [1250] = {
        "Curios: the Merge button's flash is calmer and reaches half as far.",
    },
    [1249] = {
        "Curios: stat points are told apart on a card's page: a gold mark and number for the card's own points (from its levels, only for that card), silver coins and a number for the points from spent cards (for any card).",
        "Curios: the plus under a stat says which kind of point it will use; a card's own are used first.",
    },
    [1248] = {
        "Curios: in the merge box each ability to choose from shows under it what it changes in the card's stats.",
    },
    [1247] = {
        "Curios: the Merge button's flash has the button's own pill shape.",
    },
    [1246] = {
        "Curios: a card keeps its portrait for good: the look it first shows is the one it has from then on, across sessions.",
    },
    [1244] = {
        "Curios: the merge box is laid out anew: the card as it will be on the left, what changes beside it with the arrows in one column, and Keep and Lose lists underneath.",
        "Curios: choosing an ability in the merge box shows which stats change with it; \"Highest level\" reads \"Maximum level\".",
        "Curios: where a carried card, ability or weapon came from is darkened until it is dropped.",
        "Curios: fixed: the little card under the mouse could show another look of the creature than the card it was picked up from. A card keeps one look for the session.",
        "Curios: the Merge button on a card's page flashes when that card can be merged.",
    },
    [1243] = {
        "Curios: a card you pick up is held by its middle, creature cards and ability or weapon cards alike.",
    },
    [1242] = {
        "Curios: thirteen new ability cards. Waken, Beckon and Unbowed bring a fallen card back; Puppet makes a fallen card fight on for you; Beguile turns an enemy on its own side; Fuse, Contagion and Tide go off a few turns later; Mimic uses another card's ability; Bequest, Spite and Fallout act when their card falls; Swap changes rows with a hurt ally.",
        "Curios: critical hits. One attack in 20 hits half again as hard, for both sides: a gold number with \"!\" and the cards shake.",
        "Curios: Merge opens a box that shows the card you get and what happens to xp, stat points and abilities, with Cancel and Merge.",
        "Curios: a small card follows the mouse when you pick a card up.",
        "Curios: sorting by name sorts by tier next.",
    },
    [1241] = {
        "Fixed: with the professions window stepped aside for Curios or the map, its button had to be pressed twice. One press now brings the window back, and the batch keeps going.",
    },
    [1240] = {
        "Professions: opening Curios or the map while a batch is being made no longer stops it. The professions window steps aside and comes back when you close them.",
    },
    [1238] = {
        "Curios: merging across two tiers is taken out again: it came to the same as giving the spare cards up for points. A merge is three cards of one creature and one tier, and still asks which ability to keep when they differ. Points a card already got from a mixed merge stay.",
    },
    [1237] = {
        "Mail: the To box suggests your characters in the Roster, then your guild, then your friends. Names of deleted characters and of players only met lately are no longer suggested.",
    },
    [1236] = {
        "Curios: three cards of one creature can now merge across two neighbouring tiers (two Commons and an Uncommon, say). The card is always of the higher tier, and gets 2 stat points to place for each higher-tier card put in.",
        "Curios: when the three cards were born with different abilities, Merge asks which one to keep.",
    },
    [1235] = {
        "Mail: the To box no longer suggests your own characters of the other faction.",
    },
    [1234] = {
        "Curios: three new always-on abilities. Resonance: the party's spells hit 20% harder. Feast: everyone in the party heals 6% of the damage it deals. Rain: heals the party every 3rd round, by its card's Spirit.",
        "Curios: Gorge now gives back exactly 15% of a hit (it gave 1 health at least, which was far more at low levels).",
    },
    [1233] = {
        "Bags full: the Destroy button and its question now say what the stack sells for.",
    },
    [1232] = {
        "Curios: healing is a quarter weaker: every heal, regen and shield, an enemy's too. Reprieve heals 150% instead of 200%. Salve is back to 50% a round.",
    },
    [1231] = {
        "Curios: a card born with a spell or a heal gives up half as much Strength, Stamina and Agility for it as before. Cards you already hold change too.",
    },
    [1230] = {
        "Curios: a first balance pass over the abilities, from simulated fights. Stronger: Toll (the new name of Tithe), Overload, Savage, Maul, Stoke, Overrun, Locusts, Bramble. Weaker: Sweep, Tailwind, Smoke, Bulwark, Salve.",
    },
    [1226] = {
        "Curios: a card from a normal kill is now 1 in 40. A creature whose Health in the bestiary has no ~ before it is found a quarter more often (elites too; rares and bosses as before).",
    },
    [1225] = {
        "Curios: a party whose highest card is 2 or more levels above a Roam's level earns less xp and finds less there (nothing at 4 above). The level menu says which levels.",
    },
    [1224] = {
        "Curios: what a fight finds now stands at the top of the report as its card, under FOUND.",
        "Curios: the arrows under each level-up card line up.",
    },
    [1222] = {
        "Curios: fleeing a fight pays at most 4 xp a card (it could pay more than winning an easy fight).",
    },
    [1221] = {
        "Curios: the level menu's difficulty colours no longer go missing out in the world, and Reveal no longer sometimes does nothing.",
    },
    [1220] = {
        "Fixed: chevrons of recipes no longer pinned stayed on the Pins list as it got shorter.",
    },
    [1219] = {
        "Pins: how many times is changed with two chevrons, on each pinned recipe's line and beside the Pin button. The button itself now pins and unpins.",
        "Pins: a click on a pinned recipe's name opens that recipe in the professions window.",
        "Pins: the list has a scroll bar, and a line under the total.",
    },
    [1218] = {
        "Pins: what you have enough of is green. A recipe with everything in hand gets a green name and a check, and so does the Total once you hold everything for every pin.",
    },
    [1217] = {
        "Curios: the crescent of the 3D portrait should no longer sit over a card's flat portrait the first time the card is opened.",
    },
    [1216] = {
        "Pins: with two or more recipes pinned, the list begins with a total of every material across all of them.",
    },
    [1215] = {
        "The right panel's auto tab shows your pinned recipes out of a fight while anything is pinned, and the objectives when nothing is.",
    },
    [1214] = {
        "Pin's tooltip reads \"one more\" and \"one less\".",
    },
    [1213] = {
        "New, a first version to try: pinned recipes. Pin, beside Create in the professions window, keeps a recipe in a new Pins tab of the console's right panel with what it still needs, so you can gather with the window shut.",
        "Click Pin for one more, right-click for one fewer (Shift: five). Making a pinned recipe counts it down.",
        "A material short for a pinned recipe says how many more in its tooltip, and the list says what lies in your bank or with your other characters.",
        "This version adds a file: restart the game, a reload is not enough.",
    },
    [1212] = {
        "Roster: a Forget button beside a character's money takes that character off the file, after a confirm. It is for a character you deleted: the addon is never told that one is gone.",
        "/men alts forget <name> does the same from the chat box.",
        "A new character of another class under a name already on file starts with a clean record.",
    },
    [1211] = {
        "Curios: fixed the turn list calling Plague, Stun, Venom, Hex and Bane \"Attack\"; a miss with one of them now says which ability it was.",
    },
    [1210] = {
        "Curios: fights in Zephras Isle have a background picture.",
    },
    [1209] = {
        "The card at the top of the screen that asked what its Line A reads (a test for the combat numbers) is gone.",
        "Combat numbers: the check behind a killing blow's number now tries for three minutes after login, not a quarter of one.",
    },
    [1208] = {
        "Curios: a normal kill is a card 1 time in 35 (1 in 30 in the last version); elites stay at 1 in 30.",
    },
    [1207] = {
        "Curios: cards are found more often: a kill is a card 1 time in 30 (1 in 50 before), a talk with an NPC 1 in 45 (1 in 60 before).",
    },
    [1206] = {
        "Curios: in the Plans list a plan's count of cards now includes the cards that use it as a line, and \"in N plans\" counts saved plans only.",
    },
    [1205] = {
        "Curios: a line of a plan can now be a whole saved plan (pick it in the line's first menu, in gold): its lines are tried in that place.",
        "Curios: a plan can be deleted from the Plans list (the x on its row, or Delete beside Back); it asks for a second click.",
        "Curios: a new plan made with + and left untouched is no longer kept.",
        "Curios: a stat with points placed on it shows its number in green on the card's page.",
    },
    [1204] = {
        "Curios: fixed a plan opened in the Plans list lying over the menu buttons at the left.",
    },
    [1203] = {
        "Curios: Durotar has its own background picture.",
    },
    [1202] = {
        "Curios: the large animated picture is gone from a card's page; its stats come first and its skills have more room.",
        "Curios: Roam's menu icon is an arrow.",
    },
    [1201] = {
        "Curios: fixed a plain grey icon being drawn over the round portrait.",
    },
    [1200] = {
        "Curios: another fix for the flat round portrait showing the previous card's face. If you switched to the model's head, /men curios face turns the flat picture back on.",
    },
    [1199] = {
        "Curios: fixed the round portrait showing the card you had opened before instead of the one you opened.",
    },
    [1198] = {
        "Curios: the round portrait on a card's page is now the flat picture, as a target frame has it. The first time a card is opened it may show the model's head for a moment first.",
        "Curios: if a round portrait comes up empty, /men curios face switches back to the model's head.",
    },
    [1197] = {
        "Curios: fixed the round portrait on a card's page showing a plain emblem for many creatures.",
    },
    [1196] = {
        "Curios: \"Free play\" is now Roam and \"Missions\" are Expeditions.",
        "Curios: under Roam, the zone you are standing in is listed first, and each zone shows how many of its creatures you have a card of.",
        "Curios: an expedition's row now leads with its boss, shows his relic, and keeps your record there (times cleared, or the furthest fight reached from now on). One not open yet shows only \"Locked\".",
        "Curios: the round portrait on a card's page is now a live model of the creature.",
    },
    [1195] = {
        "Curios: in the Plans list, click a plan to open it there and change its lines; the + makes a new plan, Back returns to the list.",
        "Curios: a plan open in the list is renamed or deleted from its own menu.",
        "Curios: Tirisfal Glades has a background picture.",
    },
    [1194] = {
        "Curios: Free play has its own button in the left menu: pick a zone from the list, and the level at the list's top.",
        "Curios: the zone and level menus are gone from the enemy's side, which now says the zone and level in words.",
        "Curios: zones with a picture show a strip of it behind their row, in Free play and in Missions.",
    },
    [1193] = {
        "Curios: the board is taller and your party's cards a little larger.",
        "Curios: the line of words that stood under the board (what a turn did, questions, hints) is at the footer's left now.",
        "Curios: a card page's footer is as high as the window's.",
    },
    [1192] = {
        "Curios: a card's page has a header like the main window's, with the card's face in the circle.",
        "Curios: the page has two buttons now, beside its level: Card (picture, stats, notes and skills) and Strategy (loadout over plan).",
    },
    [1191] = {
        "Curios: four buttons at the window's left edge now choose what the left column shows: your cards, the inventory, your saved plans, or the missions, each at full height.",
        "Curios: a card's page shows one part at a time, by three buttons under its level: the card (picture, stats, notes), its plan (room for 16 lines), or its loadout with its skills listed under it.",
        "Curios: a card's notes are in a box under its stats; the picture no longer turns over.",
    },
    [1190] = {
        "Curios: a fight won outside a mission can now give a weapon, nearly always a plain one. Missions still give better ones more often.",
        "Curios: on a card's page, Loadout and Skills are chosen from a dropdown in the box's corner; the Clear button there is gone.",
    },
    [1189] = {
        "Curios: Teldrassil has its own background picture in fights.",
    },
    [1188] = {
        "Curios: a card's page has a new view, SKILLS, beside LOADOUT: every ability the card has practised, with a pip for each rank and a gold line to the next. Abilities it is not wearing are dim.",
    },
    [1187] = {
        "Curios: Elwynn Forest has its own background picture in fights.",
    },
    [1186] = {
        "Curios: an ability's rank now belongs to the creature card that practised it, not to the ability card. A creature keeps its rank when the ability is taken out; another creature given that ability card starts at the first rank.",
        "Curios: the ranks you already had went to the creatures wearing those abilities; a ranked ability lying in the inventory gives its rank to the first creature that slots it.",
    },
    [1185] = {
        "Curios: the plan condition is called \"Near death\" again (health under 25%).",
    },
    [1184] = {
        "Curios: the plan condition \"Near death\" is now called \"Under a quarter\" (it always meant health under 25%).",
    },
    [1183] = {
        "Curios: plans can be saved under a name and shared between cards, in a menu over a card's plan (it replaces \"Copy from\"). A change to a shared plan on one card's page changes it for every card set to it.",
    },
    [1182] = {
        "Curios: a plan line that uses an ability with no condition, under a line of the same ability that has conditions, is now marked gold (point at its number to see why).",
        "Curios: the plan's scrollbar is no longer hidden behind the lines.",
    },
    [1181] = {
        "Curios: the red glow of a fight is now one glow across the whole board.",
    },
    [1180] = {
        "Curios: a zone's background picture is now one picture across the whole board, not one inside each panel.",
    },
    [1177] = {
        "Curios: Dun Morogh has a background picture behind the board too.",
    },
    [1176] = {
        "Curios: an extra turn earned by Agility now also brings the card's abilities a turn nearer. The extra turn is still a plain attack.",
        "Curios: Loch Modan has a background picture behind the board. It fades in when you set out and fades away at the report. Other zones follow as pictures are made.",
    },
    [1175] = {
        "Curios: the fight menu's \"By rules\" now reads \"By plan\".",
    },
    [1174] = {
        "Curios: the box of a card's rules is now headed \"Plan\".",
    },
    [1173] = {
        "Curios: fighting by hand, a card's choices now stand in a panel right beside it on the board instead of in the inventory's corner.",
        "Curios: the Attack tooltip says what the card holds after its stat: (Unarmed), or the weapon's kind.",
    },
    [1172] = {
        "Curios: relics lie in the inventory as tiles. Click one to equip it (gold border and a check mark), click it again to put it down. The Relic slot is gone and the inventory shows eight tiles.",
        "Curios: the deck's heading shows a hearth while a card is short of vigor, green while you are resting. It replaces the word that was hidden behind Clear slots.",
        "Curios: an ability's tooltip now says when it is held back, for example a stun is never used on an enemy that is stunned or just out of a stun.",
    },
    [1171] = {
        "Curios: each rule on a card's page stands in its own bordered card.",
        "Curios: a rule's grip dots are all the same size, and line up with its number and pill.",
        "Curios: the deck's rows have no grip dots; a row is still dragged as before.",
        "Curios: a card on the board shows its level as a number in a small disc.",
    },
    [1170] = {
        "The Reload button is now a small round button with an icon, in the bottom left corner of the screen.",
    },
    [1169] = {
        "Curios: a card's page and an enemy's page stay on the screen. Where there is no room beside the window, the page moves in over the window's edge.",
    },
    [1168] = {
        "Curios: a card in your deck is two lines now: its name, then its level, xp bar, attack and health, and vigor. Long names are no longer cut short.",
        "Curios: the deck's side and the window are narrower, so a card's page has room beside the window. The inventory shows three columns beside the Relic slot.",
    },
    [1167] = {
        "Curios: a card's page no longer runs off the edge of the screen: the window is a little smaller where it has to be so a page fits on each side.",
        "Curios: on a long rule the pill that adds a condition is a plain + so it stays on the line.",
    },
    [1166] = {
        "Curios: a card's rules read as sentences now: what it does, on whom, and under it when and and for each condition. Drag a rule by the dots before its number.",
        "Curios: a condition can ask about No enemy or No ally, so \"Mark on Any enemy when No enemy Has Mark\" marks only while nothing is marked.",
        "Curios: Copy from, over a card's rules, gives it another card's rules (those it can use). Rules of its own are asked for twice.",
        "Curios: a card's page is a little wider.",
    },
    [1165] = {
        "Curios: the icons are the earlier ones again",
    },
    [1164] = {
        "Curios: the inventory is one grid now, weapons first and then abilities, with no tabs",
        "Curios: its menu shows all, only weapons, only abilities, or one weapon kind or school you hold",
    },
    [1163] = {
        "Curios: every small icon is redrawn as a thin outline (stats, schools, effects, weapons, ability emblems, buttons)",
        "Curios: Strength is now a barbell, a cooldown an arrow coming round, Hex an eye",
        "Curios: the slot in the inventory is headed Relic",
    },
    [1162] = {
        "Curios: the talisman now has a tall slot of its own at the right of the inventory, showing its picture and name. Click it to change it. The small square after FRONT ROW is gone, and the inventory shows four cards to a row.",
    },
    [1161] = {
        "Curios: enemy cards now face your party instead of looking away from it.",
        "Curios: a card that is hit flinches (where its picture has such a movement).",
        "Curios: each deck row has a thin bar under its level showing how close the card is to its next level, and the deck can be sorted by \"Next level\".",
        "Curios: a fight by rules counts down 3 seconds on the Play button before it starts, and 5 seconds between rounds, then goes on by itself. Click the count to go on at once; Step holds the fight; Flee still works while the count runs.",
    },
    [1160] = {
        "Curios: \"FRONT ROW\" on an ability's small card no longer lies over the icons at its foot.",
    },
    [1159] = {
        "Curios: in the level menu a higher level is no longer coloured as easier than a lower one.",
    },
    [1158] = {
        "Curios: text, buttons and small icons in the window now come in a few set sizes; some titles and numbers are a size smaller, the footer's buttons a little lower.",
        "Curios: the window is slightly narrower, and its panels' corners match the cards'.",
    },
    [1157] = {
        "Curios: the light crossing the open card and its leaning to the mouse are removed.",
        "Curios: the card whose page is open has a gold frame on the board, and its row in the deck a gold ring.",
    },
    [1156] = {
        "Curios: only the card whose page is open leans to the mouse now, less than before, under a light that stays in one place.",
        "Curios: the card whose page is open has a white frame around it on the board.",
        "Curios: an ability's tooltip says \"Next level:\" before what its next level adds (it said \"+1:\").",
        "Curios: the small icons at the foot of an ability card are all one size.",
    },
    [1155] = {
        "Curios: between fights a card on the board leans toward the mouse: it shifts a little, its creature turns, a light follows the cursor and the far side is shaded.",
        "Curios: the plus under a stat now shows that stat's number even when the point would not change it yet (for example \"Attack Base 8 > 8\").",
    },
    [1154] = {
        "Curios: vigor comes back faster at an inn or in a city: a pip every 3 minutes (was 5). Elsewhere it is still 8.",
    },
    [1153] = {
        "Curios: the report after a fight has a chart beside the table: how much of your party's contribution came from damage dealt, damage taken, damage prevented and healing.",
        "Curios: click an enemy's card for its page, at the right of the window: its stats, what its type is weak to and resists, and what it does, with the school of each attack that hurts and whether your party is weak to it. Shift-click turns an enemy's card over now.",
        "Curios: an elite or a boss is announced when it turns up: a red band with its name, a flash and a boom.",
        "Curios: vigor now comes back everywhere, a pip every 8 minutes, every 5 at an inn or in a city. Losing a pip restarts that card's clock.",
        "Curios: a card left with no vigor after a fight flies back to its row in the deck.",
        "Curios: the card whose page is open is ringed in white in the deck, and shines on the board. The deck can be sorted by Level.",
    },
    [1152] = {
        "Curios: what a creature's type is weak to and resists is off the card faces. It is on the card's page now, in STATS: a row of four small pills, each with a tooltip. A card's tooltip still names them.",
        "Curios: left-clicking one of your cards during a fight opens its page.",
    },
    [1151] = {
        "Curios: creature types now matter. Each type is weak to two ability schools (20% more damage) and resists two (20% less); icons on every card show which, and the card's tooltip names them. It works both ways: enemy abilities meet your cards' types too. The plain Attack has no school and is never affected.",
        "Curios: every deck now has a first relic, Wayfarer's Charm: your cards take 20% less from Venom and Grave, the two schools people are weak to.",
        "Curios: a hit's number is followed by an up or down arrow when it landed harder or softer than plain, and by the school's emblem when the target's type was the reason.",
        "Curios: three new Grace abilities that deal damage: Gleam, Daystar and Scour.",
    },
    [1150] = {
        "Curios: an ability's tooltip now says its numbers for the card whose page is open (\"Spell damage 3-5\", \"Heals 14\") instead of a percent of a base. A hit is a range because every hit rolls between 55% and 100%.",
        "Curios: the plus under a stat also lists each ability the point would raise.",
    },
    [1149] = {
        "Curios: a card holding a staff or a wand now attacks with its Intellect instead of its Strength, and so does one holding any other weapon that has Intellect or a spell stat on the real item. The weapon's tooltip says \"Attack uses Intellect\".",
        "Curios: Tempest hits each enemy for 75% (was 90%), in line with Blaze and Sleet.",
    },
    [1148] = {
        "Curios: Blaze hits each enemy for 45% (was 60%). Its burn is unchanged.",
    },
    [1146] = {
        "Curios: every card's loadout now starts with its Attack: a locked card whose tooltip says what it scales with, which suit it hits harder and which softer, and that it is used automatically.",
        "Curios: with a stat point to place, point at a plus to see what that point would change before you place it.",
    },
    [1145] = {
        "New: Curios, a card game played with the creatures in your bestiary. Kills, talks and groups rarely leave a card; build a party of up to five, set its rules, and send it into a zone. Open it with /men curios; the guide has a card on it.",
    },
    [1144] = {
        "Curios: a rule that never gets a turn because the rules above it are always ready first is now marked on the card's page, like a rule under an Attack that always fits. Point at its number to see which rules take the turns.",
        "Curios: on the table a card's Agility now includes what always-on abilities give it (Drill, Tailwind, Quicksilver), shown in green.",
        "Curios: the small icons at the bottom of an ability card sit a little higher, clear of the level bar.",
    },
    [1143] = {
        "Fixed: the comparison beside an item opened from a chat link no longer flickers while the mouse is on that item's card.",
        "That comparison now has the dark look of the other tooltips.",
    },
    [1142] = {
        "Curios: a card that already has an ability of its own no longer draws a second one. Cards that drew a second one in the last build give it back the next time you open Curios; cards that had nothing keep theirs.",
    },
    [1141] = {
        "Curios: every card already in your deck draws one random ability of its own, once, the next time you open Curios (not earned cards or heroes).",
        "Curios: a card that draws a spell or a healing gets Intellect or Spirit 10 to use it, and pays for it with a little Strength, Stamina and Agility.",
    },
    [1140] = {
        "Curios: a card you find now comes with one random ability of its own. It takes no slot, cannot be moved to another card and is lost with the card. Cards you already have are unchanged.",
    },
    [1139] = {
        "Fixed: in the professions window, Shift and a left click on a recipe or on one of its materials now links it in chat (with the chat box open). The picture of what a recipe makes links the made item.",
        "Professions: a click on a recipe with Shift, Ctrl or Alt held no longer picks that recipe, as in the game's own window.",
    },
    [1138] = {
        "Trainer: a spell's tooltip now shows what changes from the rank you have also where the new rank adds an effect or is worded another way: new parts in green, changed numbers with their difference, your rank's text below.",
    },
    [1137] = {
        "Curios: a new card is marked in gold in the deck until you left-click its row.",
        "Curios: a won free-play fight gives an ability about 1 time in 15 when the win was sure, 1 in 6 when it was even, 1 in 3 when it looked lost.",
    },
    [1136] = {
        "Curios: winning a free-play fight gives an ability more often: about 1 win in 10 when the win was sure (was 1 in 25), 1 in 4 when it was even, 2 in 5 when it looked lost.",
    },
    [1134] = {
        "Fixed: Shift and a click on an item in your bags no longer puts it on or uses it. With the chat box open, Shift and a left click writes the item's link into it.",
        "Bags: with Shift, Ctrl or Alt held, a right click no longer uses an item and a left click no longer picks it up, as in the game's own bags. Shift and a right click still opens a clam or a chest.",
    },
    [1133] = {
        "Curios: a card with no vigor left is now called exhausted, so \"spent\" only means a card you gave up. The box that asks before you give up a card now says the card is destroyed permanently and what the lucky finds and the points are; its left button reads Cancel.",
    },
    [1132] = {
        "Curios: Flee between rounds is now a button at the bottom, left of Skip. It is dim while a round plays and can be pressed when the fight holds at a round's end. The controls under the round number no longer reach over the two sides.",
    },
    [1131] = {
        "Curios: you can now flee a fight between rounds (the mark beside Play and Step, click twice). Each card keeps part of the xp, more the more enemy health is gone, and pays one pip; a fallen card pays two and is not spent. Nothing is found unless the fight is won.",
    },
    [1130] = {
        "Curios: a new deck's first five cards are now drawn at random from the creatures you have met, and each comes with one random ability. Decks that already have their first cards are not changed.",
    },
    [1129] = {
        "Curios: each enemy of a group is now the same strength however many come. A group of three is a lucky find; a group of six is about four times as much to get through.",
    },
    [1128] = {
        "Curios: health recovered each round is no longer rounded up to a whole number; what is left over carries to the next round, so it is worth the same at every level. Vigil now heals a fifth of the healing base each round (it was a quarter).",
    },
    [1127] = {
        "Curios: a card that falls in a fight you win now earns the same xp as the cards left standing (it was half). It still pays two pips of vigor.",
    },
    [1126] = {
        "Curios: each fight now keeps a short account of what every card's rules chose each turn, so a card that seems to break its rules can be looked into afterwards",
    },
    [1125] = {
        "Curios: the notes on a card's page no longer call the card \"it\"",
    },
    [1124] = {
        "Curios: point at Vigor on a card's page, or at the pips of a row of the deck, to see what costs a pip and how pips come back",
    },
    [1123] = {
        "Curios: nine abilities that gained nothing from a level (Rally, Quicken, Calm, Smoke, Daze, Bellow, Numb, Dread, Mute) now do one more thing from +1, which grows with each level after; their tooltip says what +1 will bring",
    },
    [1122] = {
        "Curios: click a turn's row in the round list to open or shut it; the list scrolls with the mouse wheel when it is longer than its room; the number beside the round has a tooltip",
    },
    [1121] = {
        "Curios: a mark on a card says its number (\"Bleeding for 4 damage per round\"); the level-up cards on the after-battle report have tooltips; each card's contribution is written as a percent",
    },
    [1120] = {
        "Curios: every fight now leaves a small record in the saved file (party, enemies, level, outcome, rounds, who did what), for balancing; no names are kept, only creature numbers",
    },
    [1119] = {
        "Curios: no two cards of a creature are quite alike: a new card comes with a point or two moved between its stats, more often toward what its suit is good at; the five still add up to the same",
        "Curios: cards you already have are unchanged",
    },
    [1118] = {
        "Curios: RESTART the game once for this build (three new icons)",
        "Curios: in the round's list a turn that touched several cards has a line for each, its name and what it got",
        "Curios: By hand / By rules, the speed, Play / Pause and Step are one row of icons under the round's number; point at one for its name",
        "Curios: the round's list has the room the controls stood in",
    },
    [1117] = {
        "Curios: an enemy's Stamina, Strength and Intellect now match the health and attack on its card (two enemies of one level with the same Stamina have the same health)",
        "Curios: a fight by the rules runs by itself again and stops at the end of each round; Play runs the next round",
        "Curios: VICTORY and DEFEAT stand across the whole table",
        "Curios: on the report the arrows in the level-up lines sit on the line, and the card's picture stands plainly",
        "Curios: placing a stat point and putting a weapon on a card for the first time ask twice, since neither can be taken back",
    },
    [1116] = {
        "Curios: an ability's text now shows everything its level strengthens (Might, Ward, Mark, Thorns, Blur, Guard, drains), not only damage and healing.",
        "Curios: an ability card's header reads as one piece, \"Bolt +1\".",
    },
    [1115] = {
        "Curios: after a fight, anything that levelled up is shown as its card under LEVEL UP, with what the level changed (Health 69 to 76 and so on). Restart the game for this one, a reload is not enough.",
        "Curios: the report's numbers are grouped under Damage: Dealt, Taken, Prevented, Healed.",
        "Curios: an ability card's +1 is in its header now.",
    },
    [1114] = {
        "Curios: the report's xp bar is violet, like the xp line on the cards.",
    },
    [1113] = {
        "Curios: your cards on the board show their xp as a thin line under the health bar.",
    },
    [1112] = {
        "Curios: the report's star and bar now count everything a card did: damage, healing, damage it prevented (Ward, Guard, stuns, dodges) and half of what it took. A new column shows damage prevented.",
    },
    [1111] = {
        "Curios: the level menu colours each level by how hard it is for your party, from red (you would lose) to grey (you cannot lose).",
    },
    [1110] = {
        "Curios: the report shows each card's level with a bar to the next, says \"Damage taken\", and a level-up has a new sound.",
    },
    [1109] = {
        "Curios: after a mission's fight the report offers the three supplies itself. One click takes one and goes on.",
    },
    [1108] = {
        "Curios: a fight now ends with VICTORY or DEFEAT struck across the table, a gold light after a win, and a report: what each card did, a star on the one that did most, and what was won.",
        "Curios: an ability's use is now worth its cooldown, so one that is ready seldom levels as fast as one used often. Progress shows as xp (150 for the first level).",
    },
    [1107] = {
        "Curios: an enemy's card now shows the level it fights at, which is the level you chose, instead of the creature's level in the world.",
        "Curios: with enemies turned up, the heading shows the zone and level.",
        "Curios: Reveal is now Set out.",
        "Curios: a Reset vigor button for testing, left of Bestiary.",
    },
    [1106] = {
        "Curios: a mission far above your party now warns you. The line under the table shows its levels against yours in red, and Set out asks for a second click.",
    },
    [1105] = {
        "Curios: the zone menu is in two sections, Missions and Free play.",
    },
    [1104] = {
        "Curios: relics. The party carries one, chosen in a small square after FRONT ROW once you own one. Each mission boss gives its own the first time you beat it and bring it home.",
        "Curios: Chief's Collar: once a fight, your first card to fall stands again at a quarter health. Smuggler's Compass: your cards act first in round 1. War Banner: your attacks land harder for each enemy that falls.",
    },
    [1103] = {
        "Curios: a weapon now belongs to the first card that wears it. It can come off and go back on, be merged or discarded, but no other card wears it.",
        "Curios: on a mission, a fight nobody has won by round 60 is fought again instead of counting as lost.",
        "Curios: a mission's boss also pays lucky finds, more the further you press on, kept once you go home.",
        "Curios: on a mission, what a creature you have never met does is hidden until you have fought it once.",
        "Curios: a weapon won on a mission says At stake until you are home.",
    },
    [1102] = {
        "Curios: a boss fighting alone enrages. From round 20 its attacks land harder with every round.",
    },
    [1101] = {
        "Curios: a fight that drags draws more of a pack. From round 20 one more joins each round, in a free place or in the place of one that fell.",
        "Curios: a fight no longer stops at 30 rounds. The stop is at 60 now, far enough that you should never see it.",
    },
    [1100] = {
        "Curios: each supply offered on a mission has its picture.",
    },
    [1099] = {
        "Curios: missions. Choose one at the top of the zone menu and set out: four fights and the zone's boss, with wounds carried from fight to fight.",
        "Curios: after each mission fight you take one of three supplies, and now and then win a weapon. After a boss, go home with what you won or press on; a lost fight loses it.",
        "Curios: a kill gives its card only now. Weapons come from missions, abilities from fights you win in free play.",
    },
    [1098] = {
        "Curios: a kill no longer gives an ability. A fight you win at the table now and then does: any ability at all, more often the less likely the win looked.",
        "Curios: a kill still gives its card, and a weapon as before.",
    },
    [1097] = {
        "Curios: Merge, at the foot of a card's page: that card and two more of its creature and tier become one card of the next tier. It asks for a second click.",
        "Curios: three weapons of one kind and quality merge into one of the next quality, from the box a click on a weapon in the inventory opens.",
    },
    [1093] = {
        "Curios: Clear, on a card's page, takes that card's abilities and weapon out of their slots and back to the inventory.",
        "Curios: Clear slots, over the deck's list, does that for every card. It asks for a second click.",
        "Curios: click an ability or a weapon in the inventory to discard it. It is shown and asked about first; discarded, it is lost and gives nothing.",
        "Curios: Escape puts a Spend or Discard question away before it closes the window.",
    },
    [1092] = {
        "Curios: a card can be renamed. Click its name on its page, type, and press Enter; an empty box brings the creature's name back. Rares, earned cards and friends' cards keep their names.",
    },
    [1091] = {
        "Curios: the Arena is now called Curios. Its window, its guide card, its settings row and its chat lines say so, and /men curios opens it (/men arena still works).",
    },
    [1090] = {
        "Arena: enemy packs and bosses are about an eighth stronger, to go with the cards' new stats by suit.",
    },
    [1089] = {
        "Arena: a card's suit now leans its stats. Might cards have Strength 12 and Stamina 11, Guile cards Agility 14 and Strength 11, Sorcery cards Strength 7 and Intellect 12.",
        "Arena: the cards you already have change with it. Enemies are as they were.",
    },
    [1088] = {
        "Arena: a card shows its five stats as a row of chips under its ability discs; a green number has points spent on it",
        "Arena: \"Friendly\" no longer stands beside a card's kind",
    },
    [1087] = {
        "Arena: a Guard and a boon now last whole rounds from when they are given, whoever holds them; a Guard is 2 rounds (it was the enemy's next 4 attacks, so a pack used it up within the round)",
    },
    [1086] = {
        "Fixed a wand or bow shot whose number now and then went missing and then came up late, right behind the next shot's.",
        "Fixed a tick of a spell like Shadow Word: Pain now and then not showing when a shot landed in the same moment.",
    },
    [1085] = {
        "Arena: fixed the ability discs and the line a card says standing on its picture; they are in the box under it",
    },
    [1083] = {
        "Arena: a card's ability discs moved from its picture into the box under it, a little larger, with the line it says under them",
    },
    [1082] = {
        "Arena: a card's rules moved from its face to its tooltip, every rule a line; an enemy's card says there what it does",
        "Arena: a card's tooltip opens right beside the card",
        "Arena: the box on a card's face holds a line the creature says",
        "Arena: nothing under a party card before a fight: its level is in its corner, its xp on its page",
    },
    [1081] = {
        "Arena: a rule now says what to use, on whom, and when: a second menu beside an ability picks its target, and a rule's & adds a condition on a line under it, up to three",
        "Arena: an ability for one of your party (a Boon, a Mend) can be aimed: least health, most health, hits hardest, or self",
        "Arena: a condition can ask about the target, the card itself, an ally, anyone, the whole party, an enemy or every enemy: health, an effect it has or lacks, guarding, row, cooling, stunned",
        "Arena: an affliction with nobody named goes to an enemy that does not carry it yet",
        "Arena: a weaker effect no longer replaces a stronger one of its kind",
    },
    [1078] = {
        "Arena: a card that falls in a fight you win now earns half the experience. It still pays two pips of vigor.",
    },
    [1077] = {
        "Arena: a card's page has room for twice as many rules: eight plain ones, or four with a second condition each.",
        "Arena: a card's notes are now on the back of its picture on the page. Click the picture to turn it over.",
    },
    [1074] = {
        "Arena: the level menu beside the zone now lists every level of the zone, also those under your party's own, which is marked. A level you pick stays until you pick another or change zone.",
    },
    [1072] = {
        "Arena: beside the zone there is now a level menu. Pick any level from your party's own up to the zone's highest to meet stronger packs.",
        "Arena: the bestiary now writes down the subzone where a creature is first seen, so that mines and camps can become zones of their own later.",
    },
    [1071] = {
        "Arena: fights are harder. Every pack is now a match for five plain cards of its level, so a party with nothing done to it will usually lose. Abilities, weapons, stat points and rules are what win.",
        "Arena: a card no longer picks the weakest enemy by itself. It attacks any enemy in front unless one of its rules says which, such as \"Enemy: least health\".",
    },
    [1070] = {
        "Arena: a card's attack is now the damage it deals. A card with 7 attack hits for up to 7; nothing is multiplied behind the scenes.",
        "Arena: to match, everyone's health is smaller, yours and the enemy's alike. Fights last about as long as before.",
    },
    [1068] = {
        "Fixed: with separate bags, a bag whose card starts a second column (a herb pouch, say) had its item tooltips lying on top of it. The tooltip now sits to the left of the bags when a bag's card stands in its corner.",
    },
    [1067] = {
        "Arena: seven new abilities that work off Stamina. They deal, heal or shield a share of the card's own health: Barge, Overrun, Hunker, Palisade, Lick Wounds, and the always-on Heft and Carapace.",
    },
    [1066] = {
        "Hunter: three rare slips in the combat numbers. A shot landing with your pet's bite could still swap numbers with it; a shot landing in the same instant as your Arcane Shot showed its number over a second late; and your pet's Claw landing as your gun fired was shown as yours.",
    },
    [1065] = {
        "Arena: a found ability or weapon is shown about 30% smaller.",
        "Arena: each affliction has its own colour for its damage and its name: bleed crimson, burn orange, poison yellow-green, rot ochre.",
    },
    [1064] = {
        "Arena: from the back row only melee is softer now. Spells and wands hit at full strength from there.",
        "Arena: a rule can have a second condition. Press the & beside the + on a card's rules: both conditions must hold, and two about the party (or two about the enemy) must be true of the same one.",
    },
    [1063] = {
        "Arena: point at FRONT ROW or BACK ROW over your party for what the row does.",
        "Arena: only one of the party guards at a time. A second Guard (or Bulwark, or Oath) is kept until the first is used up.",
        "Arena: two new rule conditions, \"Party: 2+ cooling\" and \"Party: 3+ cooling\", for abilities like Rally.",
        "Fixed: the damage of a burn, poison, bleed or rot was written in a heal's green. It is orange now.",
    },
    [1061] = {
        "Fixed, hunter: after a gun or bow shot, your own melee swings were shown as your pet's (the paw) once you walked in beside it. They are told apart again as soon as you stop shooting.",
        "Fixed, hunter: a shot landing while your pet's first bite was still on its way could swap numbers with it, the shot wearing the paw.",
    },
    [1060] = {
        "Arena: some abilities are now always on. They are never used and have no cooldown: slotted on a card they hold for as long as it stands. 46 of them, among them ones that go by who is in the party (Pack Bond, Close Ranks, Coven, Demonbane), by the row, by health, and a few for the whole party.",
        "Arena: an always-on ability shows a check where the cooldown stands, and \"Always on\" in its tooltip. It needs no rule.",
    },
    [1059] = {
        "Arena: a round now has an Agility of its own (the average of everyone standing), shown beside the round's number. A card or enemy quicker than that saves up the difference and attacks once more when all have acted, up to three turns a round.",
        "Arena: an extra turn is a plain Attack: no ability, no cooldown moved, nothing worn off. Stunned, it is not taken.",
    },
    [1058] = {
        "Arena: a hit that stuns now sounds as the stun.",
        "Arena: six new abilities whose strength goes by who else is in the party: Packhunt and Lonefang (Beasts), Muster and Untamed (Humanoids), Pact and Shun (Demons). A player's card counts as a Humanoid.",
    },
    [1057] = {
        "Arena: \"Strike\" is called \"Attack\" now, in rules, tooltips and the guide.",
        "Arena: a spell is cast with a casting movement, and so are heals, wards and curses; a wand still shoots for a plain attack.",
        "Arena: when a fight is won, your cards still standing cheer.",
        "Arena: \"Spend this card\" now shows the card and asks first: Keep, its points, or luck.",
        "Arena: any card can be offered for luck, not only one you have two of.",
        "Arena: a card's page says more of its creature from the bestiary: occupation, where it was found, family, kills.",
        "Arena: a card's page says \"Fights won\" where it said \"Bosses beaten\".",
    },
    [1056] = {
        "Arena: five saved parties. The menu between the two rows' headings picks one; the board is kept in the party that is up as you change it, and picking another puts its cards on the board.",
        "Arena: a card with no vigor left stays in its party and takes its own place again once it has rested.",
        "Arena: enemy groups are three to six strong, three to a row. The large ones are the rare ones.",
        "Arena: an elite takes three places of a group and a rare two, and each strikes twice a round. An elite is no longer met alone as a boss; a boss still stands alone.",
        "Arena: in a dungeon zone a group is always full, two elites mostly.",
    },
    [1055] = {
        "Arena: in a rule's menu the three \"Party\" conditions are named \"Anyone\" (they look at the whole party, the acting card too).",
    },
    [1054] = {
        "Arena: in a fight every card stands in a ready stance, by the weapon it holds or bare-handed, and returns to it after each attack.",
        "Arena: a dagger stabs, and a staff, a polearm and a thrown weapon attack with their own movement.",
    },
    [1053] = {
        "In a fight, your weapon enchant is now offered in the same place as your self buff: the self buff while it is missing, then the enchant once the buff is on and the enchant is missing. The party frames no longer sit a row higher for it. /men oneplace old gives the enchant its own pill again.",
        "The one-place test plate below the middle of the screen is gone, with /men onetest.",
    },
    [1052] = {
        "Fixed: the talents window opened in a fight came up in the middle of the screen and moved to its place as the fight ended. Opened by the spellbook's Talents button, the mark above the console or the talents key, it now comes up in its place.",
        "Fixed: the pet training mark could come up at every login for skills the pet already knows.",
    },
    [1051] = {
        "Arena: a card holding a wand attacks with a wand's own movement.",
        "Arena: new sounds for a wand's hit, a bare-handed hit, a beast's claws, a miss, a heal and a stun.",
    },
    [1050] = {
        "Arena: combat text is plain outlined text again, in one column.",
        "Arena: a hit that has the better of its target's suit is red and larger; one that has the worse of it is gray and smaller.",
        "Arena: a Stun, Hex, Venom, Plague, Bane or Guard puts its mark on the card at once, with the turns left; the number on a mark is easier to read.",
        "Arena: a new condition for rules, \"Party: guarding\": whoever of your party is guarding.",
    },
    [1048] = {
        "A quickslot's row kept open by a right-click now closes at a reload or a logout. It used to be open again at the next login.",
        "Fixed: every item in the bags could be washed red after Disenchant was pressed with the bags shut, and stay red until a reload.",
        "Bags: a piece first looked at during a fight is no longer washed red for a line its tooltip only has in a fight.",
    },
    [1047] = {
        "Fixed: Arena: a card holding a weapon never showed its attack. Its picture was being reset to standing every frame, which cancelled the movement as soon as it started.",
    },
    [1046] = {
        "Arena: damage lines say \"Base\" like heals do (\"Damage 100% Base\", \"Poison 25% Base a round\"), and the share now includes the ability's level and the weapon's bonus, as the fight has always counted it.",
    },
    [1045] = {
        "Arena: a fight now starts held. Step shows one turn; Play lets it run, and Pause holds it again.",
        "Arena: while a fight is on, the panels behind the cards glow red, and the glow fades when it ends.",
        "Arena: a buff or other effect shows on its card the moment it lands, with a ring in its colour; shortened cooldowns show on the card they were for.",
        "Fixed: Arena: damage and other numbers over a card no longer sit on top of each other; they rise in one column.",
        "Arena: the small ability icons on a card have a tooltip, and the turns left on a cooldown are larger and outlined.",
        "Arena: a card that levels up lifts off the board and flashes in three beats.",
        "Arena: stat tooltips have no dash before the number (\"Attack Base 12\").",
        "Arena: a card holding a weapon tries an attack movement of its weapon's kind (a first try at the wand that never swings).",
    },
    [1044] = {
        "Arena: points waiting to be placed are now a gold mark on the corner of the card and of its Stats box, instead of the words \"to place\".",
        "Arena: a weapon's small card shows its kind (Wand, Bow) in the same header as an ability; its name is in the tooltip. An empty weapon slot is a sword with no plus.",
        "Arena: stat tooltips are shorter (\"Affects healing power\", \"Healing Base - 31\"), and heals read as a share of it (\"Heals 200% Base\").",
        "Arena: the card page's \"Abilities\" box is now \"Loadout\", an ability's progress reads \"to level\", and tooltip icons sit a little higher.",
    },
    [1042] = {
        "Fixed: an attribute's tooltip gave the total as its Base whenever there was a bonus (Spirit 50, Base 50, Bonus +10). Base is now the figure without the bonus or penalty.",
        "Base is left out of a stat's tooltip when nothing is added or taken, since it only repeated the figure. It shows beside a bonus or a penalty. The same for Armor and attack power.",
    },
    [1041] = {
        "Arena: every row of the turn order now says what that card will do this round, and to whom, before it acts.",
        "Arena: each row has its number in the order, and the same number is on the top left corner of its card.",
        "Arena: the next round's order is no longer shown.",
    },
    [1040] = {
        "Character sheet: an attribute's tooltip now has its name on the left and its figure on the right of the top row, where the figure had a row of its own under the name.",
        "The same for the resistances' tooltips and for Armor's.",
    },
    [1039] = {
        "Arena: Fixed: a fight closed with the X no longer plays itself out at once. It waits, paused, where you left it.",
        "Arena: one format for the words of a fight: \"Stunned\", \"Miss\", \"Absorbed\". A stun is one word, on the card until the turn is lost.",
        "Arena: an ability a card came with never leaves it. A spent card takes it along; the menu no longer offers it.",
        "Arena: \"twin\" is gone from the spend menu: it now says \"xp to another Spider\".",
        "Arena: /men arena anim <number> tries a movement on the cards at the table (to find why a wand's holder stands still).",
    },
    [1038] = {
        "Arena: a weapon card has its name in its header, as an ability card does",
        "Fixed: the grey line under a found card, ability or weapon (\"New weapon\") could not be read against the world; it is outlined and lighter now",
    },
    [1037] = {
        "Arena: an ability a card came with now levels up with use, like a slotted one; the level stays on the card and shows on its page",
        "Arena: a card given up for an ability it came with gives it at the level it reached, when that is higher than its tier's",
    },
    [1036] = {
        "Arena: the numbers and words that float off a card in a fight are small pills now, each ringed in its colour",
        "Arena: a heal, a regen and a shield say the amount they give when a card's page is open or it is that card's turn, instead of a percent",
        "Arena: the tray under the deck is the INVENTORY, with an Abilities tab and a Weapons tab; each has its own filter, weapons by kind",
    },
    [1035] = {
        "Arena: the fight's sounds are the game's own auto-battle ones now: attacks, spells, guards, statuses put on and taken off, a card down, the win and the loss",
        "Arena: an enemy going down while others still stand has a sound",
    },
    [1034] = {
        "Arena: Fixed heals sounding like an anvil: Mend, Regen and a cleanse now play the game's own auto-battle heal sound",
    },
    [1033] = {
        "Arena: a spent card now gives points that wait, as a level's points do: open any card's page and place them with the plus under a stat. The long menu of every card and stat is gone",
        "Arena: a spent card's xp goes by itself to another card of the same creature, if you have one",
    },
    [1032] = {
        "Arena: a card's rules are a list as long as you make it: the plus adds a rule, the x takes one out, and a rule's number is dragged onto another row to move it; the wheel scrolls a long list. A card's tier no longer limits its rules",
        "Arena: a card tries its abilities first and strikes when none can be used; a Strike rule then only says whom it strikes. The menu beside the plus has a card try its rules as listed instead",
        "Arena: an ability put on a card that has rules of its own gets a rule by itself",
    },
    [1031] = {
        "Arena: the numbers and words that float off a card in a fight are much larger and stay longer; a miss is MISS in white, and an ability shows its emblem with its name",
        "Arena: a card's health left is a number on its gauge",
        "Arena: an ability takes five times the uses to rise a level (30, 60, 100, 150)",
        "Arena: a rule that can never be used, because a Strike that always fits stands over it, has a red number on the card's page and a dull line on the card; point at the number to see which rule is in the way",
        "Arena: an ability that only works from the front row says FRONT ROW on its card",
    },
    [1030] = {
        "Arena: the weapon cards handed out before weapons became drops are taken back, once. Those weapons can still drop from a kill.",
    },
    [1029] = {
        "Arena: a fight now shows its rounds. Between the two sides stand the round's number and everyone in the order they act; the one acting is a larger row that says what it does, to whom, and what came of it.",
        "Arena: a turn is one beat with one sound, then a short wait; the wait is longer between rounds.",
        "Arena: what is on a card (a poison, a stun, a shield and so on) stays on its picture as a mark with the turns left. Point at a mark for its name.",
        "Arena: Pause and Step (one turn a click) stand over the fight's menus.",
        "Arena: a fight is fought by your cards' rules unless the menu says by hand.",
    },
    [1028] = {
        "Arena: a weapon card is now a drop. A kill now and then gives one, drawn from the weapons that have been in your bags or hands, a stronger one more rarely.",
        "Arena: a weapon card shows the weapon's name.",
    },
    [1027] = {
        "Arena: weapon cards. Every weapon in your bags or hands becomes a small card, once; \"Weapons\" in the tray's menu shows them.",
        "Arena: a humanoid card holds one weapon (drag it on, or right-click it with the card's page open) and holds it on its picture. Each kind does one thing; the tooltip says what.",
        "Arena: a card without hands fights as if it held a sword of its own tier.",
    },
    [1024] = {
        "Arena: a card's tooltip is now only its name and what each click does (page, in or out of the party, flip).",
        "Arena: the back of a card now also shows its level, attack and health, what it can do, and any points to place. Shift-click a card of your party, or click an enemy's, to see it.",
    },
    [1023] = {
        "Arena: /men arena weapon now shows a card of your deck too when no party is on the table.",
    },
    [1022] = {
        "Arena: a \"blow\" is called an attack now, everywhere.",
    },
    [1020] = {
        "Arena: a fight is now fought by hand, turn by turn. When a card of yours is up it stands raised and what it can do is laid out under your deck (where the ability tray is), with what its rules would do edged gold. Click a choice, then the card it is for; those it can be for are rimmed on the board.",
        "Arena: a menu over the speed's chooses \"By hand\" or \"By rules\". By rules a fight plays by itself as before; Skip lets the rules finish a fight in hand.",
    },
    [1019] = {
        "Arena: a trial for weapons in a card's hands. Type /men arena weapon while holding a weapon (or add an item's link or number): a sheet shows a card of your party, your target and you, each three ways, with what the game answered under each. /men arena weapon off takes the weapon away again; a click closes the sheet.",
    },
    [1018] = {
        "Arena: an ability now grows by every use of it, in a fight won or lost (it was by fights won). The gold line along the foot of its small card, and the last row of its tooltip, say how far it is to its next level.",
    },
    [1017] = {
        "Arena: a card now has a back. Shift-click a card of your party (or click an enemy's) to turn it over: its five stats as a web, how you came by it, and a line it says.",
        "Arena: a card just found says how you got it under its tier (\"Honored with Ironforge\", \"Defeated in Westfall\") and turns over by itself.",
        "Arena: an ability's tooltip is a row for each fact, each with its mark: school, who it is cast on, stat, rounds, what it does. Each school has its own emblem.",
        "Arena: \"Blow\" is now \"Damage\", with its share always said.",
    },
    [1016] = {
        "Arena: in a fight the card whose turn it is now stands raised with a light rim, and a streak runs from it to the one it acts on: red an attack, blue a spell, violet a curse, green a healing or a boon, grey a miss.",
        "Arena: a stunned card says STUNNED until the turn it loses, and the round's number stands over VS.",
    },
    [1015] = {
        "Arena: an ability's small card now shows what it does and who it is cast on, red for the enemy and green for your own side. Its tooltip shows the stat and the turns as icons.",
        "Arena: a card that rises a level flashes on the board with its new level, and an ability that grew by use is named with it. /men arena levelup shows it.",
        "Arena: Intellect and Spirit now count any spell or healing a card has, slotted ones too, and no longer say there is none.",
    },
    [1014] = {
        "Arena: a faction's heroes join your deck as your standing grows, one each at Honored, Revered and Exalted. A hero you have not met yet is owed until you target or point at them.",
        "Arena: a hero's card is never found on a kill or a talk, and can't be given up.",
    },
    [1013] = {
        "Arena: the enemy's side is as high as the board, and the boss or a pack stands at its middle, however many there are.",
        "Arena: VS is at the middle of the board's height, and the speed menu is at the bottom of the gap between the two sides.",
    },
    [1012] = {
        "Arena: a seat nobody rests in has a dashed outline; it turns whole when a card stands in it. The outline a carried card would take is dashed too.",
    },
    [1011] = {
        "Arena: every seat in a lane now has an outline: one, two or three, as many as cards stand there. An empty lane shows one at its middle.",
    },
    [1010] = {
        "Arena: an ability found is slammed onto the top left of the screen, with a red and cyan split and flashes; more of them the higher its level.",
        "Arena: \"/men arena find ability\" shows that without giving one.",
        "Arena: a card of someone you talked to no longer always has Mend: its ability goes by their title or trade. Cards you already have change too.",
        "Arena: Fixed Escape not closing the window. While a fight is being shown it asks first; Escape again stays.",
    },
    [1009] = {
        "Arena: fights play slower; a menu under \"VS\" plays them two or four times as fast.",
        "Arena: a party card shows a mark for every ability it has; one that none of its rules uses is faint.",
        "Arena: a used ability's mark clears steadily until it is back, and says the turns left.",
    },
    [1008] = {
        "Arena: the ability tray is a panel of its own under the deck's panel; the line between them is gone.",
    },
    [1007] = {
        "Arena: a card can be spent for one ability it came with instead of stat points; a higher tier gives the ability at a higher level.",
        "Arena: a line now separates the deck's list from the ability tray.",
    },
    [1006] = {
        "Arena: an ability's small card has a header with its name, and marks for its cooldown, who it is for and its stat.",
        "Arena: ability tooltips are short lines now, and no longer say \"boss\" where any enemy is meant.",
        "Arena: an ability a card came with is locked to it.",
        "Arena: a menu over the ability tray filters it by school.",
        "Arena: the front and back rows are lanes, always drawn.",
    },
    [1003] = {
        "Arena: a hundred abilities now, in ten schools: bleeds and burns, marks, wards, shields, drains, attacks at every enemy, and more.",
        "Arena: a creature tends to drop abilities of its own kind (a beast's are of fang and venom, a caster's of storm and frost).",
        "Arena: point at an ability's small card for exactly what it does.",
    },
    [1001] = {
        "Arena: abilities are small cards now, kept in a tray under your deck.",
        "Arena: drag an ability onto a card, or onto a slot on a card's page; drag it back to the tray to take it out.",
        "Arena: a card's page shows its abilities as small cards; point at one for what it does.",
    },
    [1000] = {
        "Arena: abilities can now be found on kills and slotted into any card on its page.",
        "Arena: a slotted ability goes back to your store when taken out, and levels up with fights won using it.",
        "Arena: ability slots by tier (1 to 3), one more for an elite's or rare's card; set between fights.",
    },
    [999] = {
        "Arena: a rule now picks its target: a heal lands on the ally it found, an attack or spell on the enemy it found.",
        "Arena: new rule choices for enemies: least health, most health, hits hardest, not afflicted, back row.",
        "Arena: \"Enemy: under half\" and \"over half\" now look at each enemy, not the whole pack.",
    },
    [997] = {
        "Arena: small discs on a card's picture show what it can do; one goes dark when used and fills again turn by turn.",
    },
    [995] = {
        "Arena: Flee, beside Fight, gets you out of a revealed foe; one time in two it costs each card a pip of vigor.",
        "Arena: locked in, a deck card can't be spent on a party card either.",
    },
    [994] = {
        "Arena: Reveal shows who you meet and locks your party in; then Fight starts the battle.",
        "Arena: locked in, cards can still change rows and rules, but none joins or leaves.",
    },
    [992] = {
        "Arena: who you meet in a zone is hidden until you press Fight.",
        "Arena: Move on, the text under the enemy's side, the suit arrows and the hint under a card's rules are gone.",
        "Arena: a found card is shown 25% smaller.",
        "Arena: a rare spawn's card drops 1 time in 3 (was 1 in 4).",
    },
    [991] = {
        "Arena: Weaker and Stronger are gone, and so is the choice between bosses and packs. Choose a zone in the menu over the enemy's side, each with its levels: your party meets creatures of that zone near its own level, mostly a pack, now and then an elite or a rare alone, a pack with a stranger from another zone, or something beyond you.",
        "Arena: what you meet stands there until you beat it. Move on, under it, leaves it and finds something else in the zone.",
        "Arena: under the enemy's side are the zone's own words: how many kinds of creature you have met there, what your party meets at its level, and how your fights there went.",
        "Arena: a card's rules are on its page now, beside the window, for whichever card's page is open. A card still in your deck can be given its rules too.",
        "Arena: a card of your party whose page is open stands raised; click it again to put the page away.",
    },
    [990] = {
        "Arena: every card's picture is framed the same way again: head and shoulders with a little more room, for people and creatures alike.",
        "Arena: the framing sheet (/men arena camtest) and /men arena mirror are gone; they were only there to choose this.",
    },
    [989] = {
        "Arena: card pictures are framed two ways now: townsfolk a little further back with room over the head, every other creature as a close head in profile.",
        "Arena: /men arena camtest shows your cards as framed now and, in its third column, creatures facing the other way; /men arena mirror puts that on your cards.",
    },
    [987] = {
        "Arena: /men arena camtest now shows your own cards in six picture framings side by side, lettered A to F, so one can be chosen for the cards.",
    },
    [986] = {
        "Arena: card pictures are framed as they were three versions back, which showed beasts as well as people; the closer framing since then pushed murlocs, gnolls and snakes out of the picture.",
    },
    [985] = {
        "Arena: a found card now appears at the top left of your screen and stays there, where before it was thrown up in the middle and drifted over.",
        "Arena: cards show head and shoulders again (a card's page still shows the whole figure); /men arena portrait switches.",
    },
    [984] = {
        "Arena: fixed a found card's picture going blank while the card flew in and drifted to the corner (since the last version).",
    },
    [981] = {
        "Arena: a found card's picture has its camera set again whenever the card changes size; that is what cut the head off head-and-shoulders pictures. Cards still show the whole figure until this is seen to work.",
    },
    [980] = {
        "Arena: fixed vigor coming back all at once when you log onto another character that was left at an inn. Your cards now share one rest clock: it runs while the character you are on is resting, and while you are logged out after leaving from an inn or city.",
    },
    [979] = {
        "The potions quickslot no longer shows what your character can't use yet: a potion of a level not reached, a bandage needing more First Aid, something for another class.",
        "The food and drink quickslot follows the same rule.",
        "They come onto the row when you reach the level or the skill (after the fight, if you are in one).",
    },
    [978] = {
        "Arena: cards show the whole figure again while the head-and-shoulders picture is being looked into; /men arena portrait still switches.",
        "Arena: a rare spawn now drops its card 1 time in 4 (was 1 in 12).",
    },
    [977] = {
        "Arena: the board has no empty slots any more. A row shows only the cards in it: one sits at the middle, two sit around the middle, three fill the column. Drop a card on a row and it joins it where you let go.",
        "Arena: fixed a card's picture cutting off the head of some figures: the picture is now aimed at the face.",
        "Arena: a Clear board button beside Fight takes every card off the board at once.",
        "Arena: a card's page no longer spells out each stat under the tiles. Point at a stat's tile to see what it does and what it comes to.",
        "Arena: a card's page has a Tier line; point at it to see what the tier does for the card.",
        "Arena: a found card now rests a quarter larger at the top left.",
        "Arena: talking to someone finds a card a little less often (1 in 60, was 1 in 40).",
    },
    [976] = {
        "Arena: a card's picture is now the creature's head and shoulders, and a card's page shows the whole figure from further back. Before, the head was cut off in both.",
        "Arena: /men arena portrait switches the cards between head and shoulders and the whole figure.",
    },
    [975] = {
        "Arena: a card found now drifts up to the top left of your screen and sits there, larger than before and about three seconds longer.",
    },
    [974] = {
        "A character who can hold a weapon in each hand now has an empty off hand counted: a one-handed weapon that could go there is marked as an upgrade on the character window's off-hand slot and its Crafts tab, in the professions window, in the bags and on loot.",
        "A one-hander that beats the main-hand weapon is still marked on the main hand. A second one of the weapon you hold counts for the empty off hand.",
        "For your other characters this starts once each has been played on this version.",
    },
    [973] = {
        "Arena: a card found is now a moment. It is thrown up into the middle of your screen, then slides to the left and sits there a little before it fades.",
        "Arena: the better the card's tier, the more is made of it: bigger, longer, with flashes, rings, rays and sparks of light in the tier's colour.",
        "Arena: /men arena fanfare turns that off or on, and /men arena find epic (or any tier) lets you look at it without finding anything.",
    },
    [972] = {
        "Arena: you can now fight packs as well as bosses. A menu over the boss changes Bosses to Packs: three or four plain creatures of one kind from your bestiary, wolves or a band of bandits.",
        "Arena: each of a pack strikes once a round and stands in a front or a back row. Your cards go for the one in front with the least health left; the fight is won when all are down.",
        "Arena: Weaker and Stronger step through the packs, and wins against a pack are counted apart from the bosses.",
    },
    [971] = {
        "Arena: the party holds five now, in two rows. The boss's plain attacks land on the front row; the back row is out of their reach while a card stands in front. A boss that casts reaches the back row all the same.",
        "Arena: from the back row a card strikes three tenths softer unless it has reach (Sorcery cards and hunters). Drop a card on the place you want it; a right click puts a card with reach behind and the others in front.",
        "Arena: each round the quickest acts first, by Agility, and the boss strikes twice. Bosses are made for a party of five now: a party of three will find them hard.",
        "Arena: a card that falls in a fight you win still earns its xp and pays two pips of vigor, not all of them. A new deck begins with five cards.",
        "Arena: Guard works only from the front row and takes the boss's next four attacks. A Stun costs the boss two attacks.",
    },
    [970] = {
        "Arena: the boxes to tick are gone. Drag a card from your deck onto the board to put it in the party; dropped on a card that is already there, it takes that card's place. A small card follows the mouse while you carry it and the places light up.",
        "Arena: a click on a card in your deck opens its page. A right click puts it in the party or takes it out. Cards on the board can be dragged to another place, or back to the deck.",
        "Arena: spending a card on another is now done from its page (\"Spend this card\" at the foot), where a pill also puts it in the party or takes it out.",
    },
    [969] = {
        "Arena: a card's page now opens as a panel of its own beside the Arena window (on its left; on its right where the left has no room), not under your deck's list. The list keeps all its rows.",
        "Arena: the page shows the creature itself, and its five stats as tiles like the ones on the character sheet, with what each comes to under them. Points to place go on with the plus under a tile.",
    },
    [968] = {
        "Arena: a card now has a page of its own. Right-click a card in your deck and pick \"Open its page\", or right-click a card of your party: the page is pinned under your deck's list, with its level, vigor, five stats, what each comes to and what its abilities do. The X, or the same right-click again, puts it away.",
        "Arena: points a card has earned can be placed on its page, with the plus beside each stat.",
        "Arena: the tooltip of a card of yours is much shorter: the rest moved to its page.",
    },
    [967] = {
        "Arena: a card now earns a point every time it rises a level, to place on any stat you like. Right-click the card in your deck and pick the stat. A card with points waiting shows its level in gold with a plus.",
        "Arena: higher tiers earn extra points as they level: Uncommon one more every fourth level, Rare every third, Epic every second, Legendary every level. Cards you had already levelled have their points waiting.",
        "Arena: a higher tier and an elite are no longer far stronger the day you find them. A tier adds a little (up to a quarter for Legendary), and an elite's card is a tougher card, not a wall.",
        "Arena: a card you spend on another also gives the points it had earned and never placed.",
    },
    [966] = {
        "Arena: a card's health and attacks now go by the card's own level, not by the level its creature has in the world. A level 1 card of a high creature or an elite is no longer far stronger than your other level 1 cards: it is a tougher card of level 1.",
        "Arena: each card level now counts for more than it did, so levelling a card matters more. Bosses are as they were.",
        "Arena: a card shows one level on its face, its own.",
    },
    [965] = {
        "Arena: every card now has five stats, on its tooltip: Strength (its attacks), Agility (how often attacks miss it), Stamina (its health), Intellect (its Bolt) and Spirit (its Mend).",
        "Arena: a Mend heals by the Spirit of the card that mends, where it used to heal three tenths of the mended card's health.",
        "Arena: any card can be spent on a card of your party: right-click it in your deck. It is gone, and the other card gets points in a stat the spent one was good at, more for a higher tier. This takes the place of folding in a duplicate, and a card has no most it can hold.",
        "Arena: the pips a fight costs are called vigor now, since Stamina is the stat for health.",
    },
    [959] = {
        "Right-click a quickslot on the map's rim (food, potions, professions) to keep its row open: it stays while you use things from it and click elsewhere, in a fight too. Click the quickslot to close it.",
        "A row kept open is open again the next time you log in.",
        "With the food's and the potions' rows both open, the potions' row stands on top of the food's.",
    },
    [958] = {
        "Arena: cards are found half as often as before, from kills and from talks alike.",
    },
    [956] = {
        "Arena: a small disc with a sword beside the minimap, outside its rim on the right, opens and closes the Arena.",
    },
    [954] = {
        "Arena: the window is drawn larger where the screen has room for it, up to a fifth larger: cards, list and words alike.",
        "Arena: the empty strip right of the boss is gone.",
    },
    [953] = {
        "Arena: the line under the panels no longer says what a win is worth before the fight. The xp is still told after a win.",
    },
    [952] = {
        "Arena: the results of trial fights are no longer shown: not the chance beside the boss, not the line under the panels, not \"falls N in 100\" under your cards. The line still says what a win is worth.",
    },
    [951] = {
        "Arena: the boss card no longer has a \"#\" number in its corner. Its place among the bosses is on the line under the card.",
    },
    [950] = {
        "A click on the x in a search box now keeps the cursor in the box, so you can type the next search at once.",
    },
    [949] = {
        "The mana orb's class colour stays in the clouds; the older way that coloured the bright spots and eddies is gone, so /men manacolor no longer takes \"clouds\" or \"spots\" (a number or reset still works).",
    },
    [948] = {
        "Fixed: the x in the search boxes did nothing. It now lights up when pointed at, a click empties the box, and it only shows while something is typed.",
    },
    [947] = {
        "Spending mana now stirs the whole mana orb: the cloudy patterns are shoved away from the surface and the liquid swirls round, carrying the eddies and bright spots with it, then settles.",
    },
    [946] = {
        "The class colour in the mana orb is carried by the slow cloudy patterns in the liquid again. The bright spots are white again, and the eddies their own rainbow.",
        "/men manacolor spots puts the colour back on the bright spots and eddies, /men manacolor clouds on the clouds, so the two can be compared.",
    },
    [943] = {
        "Arena: the party panel is now only as wide as its cards, so the window is narrower.",
        "Arena: fixed each card's line never showing: its level, xp and risk of falling, and after a fight what it earned or that it fell. It now sits under the card. The boss's line (\"Boss 219 of 269\") shows under the boss too.",
        "Arena: the window is a little taller to make room for those lines.",
    },
    [942] = {
        "The class colour in the mana orb has a quarter more colour in it, for every class. /men manacolor <number> tries another amount at once (0 is how it was, 50 is half as much again).",
    },
    [941] = {
        "Arena: a card's rules now line up with the edges of the boss panel above them.",
    },
    [940] = {
        "Fixed: the unused buttons list (/men tidy) showed a spell learned a day ago as never cast. A spell now gets four days of play on your bars before it is listed. Spells never cast start those four days with this update.",
        "Every search box (bags, bank, bestiary, spellbook, recipes, settings) has a small x at its right end that empties it.",
        "Fixed: the professions window opened by its key in a fight came up high on the left of the screen. It now opens in its usual place above the console.",
        "Raw mouse input: where the game's own setting says it is on, Meniscus now turns it on at every login without being asked. Settings, General, Mouse turns that off.",
        "Warlock: the class colour in the mana orb is a light lavender now, not a deep purple.",
    },
    [939] = {
        "Arena: your deck has its own panel at the left of the window, as tall as the party's, so far more cards are in view at once. The window is wider for it.",
        "Arena: a card's rules now sit on their own under the boss.",
    },
    [938] = {
        "Arena: your deck is now a list instead of tiles. Each row shows the card's suit, name, level, attack and health, and stamina; scroll it with the mouse wheel.",
        "Arena: a card in your party has its box ticked and its row outlined. The word \"Seated\" is gone.",
        "Arena: the list can be sorted: as found, party first, strongest, by tier, by suit or by name.",
    },
    [936] = {
        "Arena: fixed the labels on a deck tile running into each other. The tiles are a little wider, the card's level now sits beside its suit, and attack and health have the bottom line to themselves next to \"Seated\".",
    },
    [935] = {
        "Shaman totems: with the mouse anywhere in the totems' area, every element shows the arrow for its list, and pointing just above an orb is enough to reach it (no need to touch the orb first).",
    },
    [934] = {
        "Arena: explore every part of a zone and you earn that zone's signature card: an Epic card that is never found, only earned, and can't be given up. Zones you have explored already count from the start.",
        "Arena: the signature is the best rare or elite creature you have defeated in that zone (Elwynn Forest's is Hogger). Where you have defeated none yet, the card is owed and arrives with the kill.",
        "Arena: an earned card has a gold mark on its tile. The foot of the window counts your explorer cards; point at it to see each zone explored and its card.",
    },
    [933] = {
        "Shaman totems: the arrow that opens an element's list of totems is a small round button of ours now, centred over its orb, in place of the game's large one.",
    },
    [931] = {
        "Combat numbers, a hunter in melee beside the pet: Fixed a bite of the pet's being dropped, and a swing of your own shown late, when the pet's Claw landed in the same instant.",
        "Bestiary: a \"Says\" line that is said to many now shows your own race, class or name in its blue brackets.",
    },
    [930] = {
        "Arena: every card and every boss now has a suit, shown as a small emblem on its picture: Might, Guile or Sorcery. Might beats Guile, Guile beats Sorcery, Sorcery beats Might. A card whose suit beats the boss's hits 15% harder and is hit 15% softer; with the suits the other way round it is the reverse.",
        "Arena: a green arrow on a card, and on its tile in the deck, marks a suit that beats the boss on the table; a red arrow one the boss's suit beats. The forecast counts suits, and a card's tooltip says how it stands against the boss.",
        "Arena: beasts, and creatures that poison, sicken or stun, are Guile. Creatures with mana or spells, and anyone you talk to, are Sorcery. The rest are Might. A player's card goes by its class.",
    },
    [929] = {
        "Arena: cards no longer die. Each card has three pips of stamina; a fight costs one, and a card that falls is spent. Stamina comes back while you rest at an inn or in a city, logged in or out: a pip for every five minutes. Cards that had fallen for good are back.",
        "Arena: a find now has one of five tiers: Common, Uncommon, Rare, Epic, Legendary. A higher tier is stronger, can rise further and holds more rules (two for a Common card, up to four). Cards are found more often than before (about one kill in 25), and the two highest tiers are very rare. Elites, rare creatures and bosses give a better tier at least.",
        "Arena: right-click a card in your deck that you have two of to fold it into the other (a point of attack or health, and its xp), or to offer it for luck: your next finds roll their tier twice and keep the better.",
    },
    [928] = {
        "Bestiary: Fixed the search finding nothing for a drop's name until that creature's loot list had been opened. The first search after logging in can fill in over a second or two.",
        "\"Can be crafted by\" on an item's tooltip now names only characters of your own faction.",
    },
    [927] = {
        "The Arena is still put away, but it can be switched on for this computer alone while it is being reworked: type /men feature arena on, then /reload. /men feature arena off and a /reload put it away again.",
    },
    [926] = {
        "Damage meter: every character's rows now look like the thin style: the name and total with a thin line in the class colour under them, whatever bar style the meter is set to in Edit Mode. The soft full-height bar of 0.1.923 is gone.",
    },
    [925] = {
        "Fixed: now and then a damage-over-time tick showed as a plain white number with no emblem. It happened when the game's log ran a moment behind; the tick keeps its colour and emblem now.",
        "A wand's or bow's killing shot is coloured like your shots before it, in place of plain white.",
    },
    [923] = {
        "Damage meter: a row's bar is now a soft wash of the class colour with a bright line along its bottom, so the name and total read on any class. A priest's bar was solid white under white text. The thin style (a line under the name) is unchanged.",
    },
    [922] = {
        "The orbs take a click over nearly the whole disc. Before, only a square in the middle did: the top, bottom and sides of the circle took no click, seen as Click Casting doing nothing near the health orb's top. The pet's orbs too.",
    },
    [921] = {
        "Mana orb, with the class colour at Clear or Strong: a bright spot no longer stays a round dot of one colour until it fades. After a moment it spreads flat, its colour turns toward the mana's blue, and it weakens and stops sparkling, as if mixing in.",
    },
    [920] = {
        "Looking at another player: the attribute tiles no longer show a question mark on each. They show what that player's gear and buffs add (\"+5\" in green, or a dim \"+0\"), and the tooltip says that is all the game tells.",
        "Level-up card: level 40 says mounts and the riding skill have opened, level 60 the fast riding skill.",
    },
    [918] = {
        "The Arena card game is put away for now: its button on the bestiary, its command, its sounds, its setting and its card finds are gone. The bestiary's search box has its old width back.",
        "A deck you built is kept on file, untouched, in case the Arena comes back.",
    },
    [917] = {
        "The Arena has sounds: a fight starting, attacks, spells, misses, heals, guards, a card of yours falling, a win, a loss, a card levelling up, and a card found out in the world.",
        "They are the game's own sounds, picked by name and not yet heard by the one who picked them: say which are wrong. Skipping a fight plays only its ending.",
        "Options, Windows, \"Arena sounds\" turns them off, and so does /men arena sounds. Their volume is the game's sound effects volume.",
    },
    [916] = {
        "The Arena: your party is a column of three smaller cards on the left, each with its level, risk and rules written beside it. The boss's card on the right is larger.",
        "Weaker and Stronger moved under the boss. Your chance to win stands beside it. The deck and the rules moved under the boss too.",
        "On a screen too low for the window it is made smaller to fit.",
    },
    [915] = {
        "The Arena's table has two sides now: your party in a frame of its own on the left, the boss in one on the right, VS between them. The window is wider for it.",
    },
    [914] = {
        "The gathering marks on the world map no longer get in the mouse's way: a zone under them lights up and can be clicked as if the marks were not there.",
        "Pointing at a mark still says what it is.",
    },
    [913] = {
        "The Arena is now a deck game, a first draft. Cards are rare finds: from kills, from people you talk to, and from players you are grouped with. Seat up to three in a party, pick a boss from your bestiary and press Fight.",
        "Every card has its own level and xp. A card that falls in a fight is gone for good, so your chance to win and each card's risk are shown before you fight.",
        "Click a seated card to set its rules: what it does, and when (mend when someone is under half health, withdraw when near death, and so on).",
        "You start with three weak cards. The betting table and its tokens are gone.",
        "If you have not closed and restarted the game since 0.1.912, do so once: the Arena is a new file.",
    },
    [912] = {
        "New: the Arena, a card game on your bestiary. Three or four creatures you have met are dealt as trading cards with their payouts; back one, bet play tokens and watch the fight. Open it with the Arena button on the bestiary, or /men arena.",
        "The Arena is a new file: close the game completely and start it again for it to appear (a /reload is not enough).",
        "The bestiary's search box is a little narrower, to make room for the Arena button.",
    },
    [911] = {
        "An item's tooltip now says \"Can be crafted by\" and names which of your characters know a recipe for it, with their profession; for yourself, how many you could make from your bags.",
        "A character's recipes go on file when it opens its profession window. Open each profession once so the list is complete and exact.",
    },
    [910] = {
        "Fixed: at a trainer, \"Show unavailable\" did nothing and the list could come up empty when the game's own trainer filters were switched off. Our trainer window now switches them on itself.",
        "The trainer's button reads \"Hide unavailable\" while skills you can't learn yet are listed, and \"Show unavailable\" while they are not.",
    },
    [909] = {
        "Bestiary search: when some creature has all your words together in one thing (a drop called Light Hide), only such creatures are listed. Words spread over different things are used only when nothing has them together.",
        "Fixed: a recipe was washed red in the bags when the thing it makes needs a higher level than yours. A recipe is now judged by its own requirements only.",
    },
    [908] = {
        "A vendor paid in something other than coin (a currency, or things): the foot of the window now shows how much of it you hold, with its name. Point at it for the game's own tooltip.",
        "A price in a currency you hold too little of is red, as a coin price already was.",
        "Buying something paid for that way asks first, as the game's own vendor window does.",
        "Restock only buys what is paid for in coin.",
        "Bestiary: a vendor's wares paid for in a currency show the amount and its picture, once you have visited that vendor again.",
    },
    [906] = {
        "Fixed: the bestiary's search found a creature when two words of a search each stood in a different thing it drops (\"light hide\" found one that drops Light Feather and Deviate Hide). Two words of a thing's name must now be in one thing; words of different kinds still go together (\"elite beast\", \"serpent feather\").",
    },
    [905] = {
        "Totem list (the small arrow on an orb): a rounded plate, smaller icons so the list is not as large as the orbs, a round close button, and it stands over the middle of its orb.",
        "Fixed: the pet training mark stayed for some seconds after the last skill it stood for was learned. It goes as the skill is bought.",
    },
    [901] = {
        "Fixed: in a fight, the character sheet's tooltips lost what a stat gives (an attribute's attack power and crit, a row's base and bonus, damage per second). They now read as they stood when the fight began, and say so.",
        "Character sheet: the attribute graph keeps its shapes in a fight, as they stood when it began, and a raised or lowered attribute keeps its green or red.",
    },
    [899] = {
        "Fixed: with the Quick Cure pill standing over the health orb, your debuffs lay under it. They now end just short of the pill, beside it.",
        "Bestiary, Says: a line said to many now shows what changes in brackets, [race] or [class], in place of your own race or class. Point at the line to read it as said to you.",
    },
    [896] = {
        "Roster, bank view: a bank tab you have not given a picture shows a small strongbox in place of the game's red question mark. A picture you chose for a tab stays.",
    },
    [895] = {
        "Item comparisons: Spell Healing now has its own green emblem and Spell Damage carries the wand. Both were words alone.",
        "Roster: a character with no attributes on file yet shows \"?\" on each tile, with what its gear adds in green behind it, in place of a bare \"+3\" or \"+0\". The tile's tooltip says to play it once.",
    },
    [894] = {
        "Combat numbers: in melee beside your pet, its plain bites now get the paw too. In 0.1.893 they got it only while you were shooting or not attacking.",
    },
    [893] = {
        "Combat numbers: a pet's plain bites now carry the paw, as its Claw already did. They were drawn as your own hits, with the sword.",
        "Bestiary: a debuff left on your pet after a fight is learned like one left on you, so a creature your pet fights for you still gets its disease or poison on its page.",
    },
    [892] = {
        "Beast Training: the picked skill's highlight now fills its card exactly, rounded corners and all, and the bar at its left follows the card's rounded edge. It was a square patch and a square strip laid over a rounded card.",
    },
    [890] = {
        "Beast Training: after logging in, the game's first list shows skills your pet already knows as ones to learn. The first click on the pet training mark after a login now casts it twice, and if the list still looks wrong a Refresh list button on the window asks for it again. Whether the double cast is enough is not known yet.",
    },
    [889] = {
        "Beast Training: on the first open after logging in the game lists every skill as one to learn. Half a second in, the list is now asked for again by switching one of its filters; whether that puts it right is not known yet. Clicking the mark a second time still does.",
    },
    [888] = {
        "Bestiary: fixed creatures being marked with a debuff that another creature had put on you. A debuff still on you from an earlier fight is no longer given to the next thing you kill.",
        "Bestiary: every creature's debuff marks are cleared once and learned again by the stricter rule. Kills, loot, health, speech and places are untouched.",
        "Bestiary: a debuff whose caster is gone by the fight's end now shows on a creature's page only after two fights have ended that way.",
    },
    [886] = {
        "Bestiary: fixed a page showing no picture of its creature until it was clicked a second time. The picture is now asked for again by itself, a few times over the first seconds, until it comes.",
    },
    [885] = {
        "Professions: fixed a recipe's card running out of its frame and over the buttons under it when it had upgrade bands, many lines and many reagents. A card too tall for its frame now scrolls with the mouse wheel; a thin bar at its right edge shows where you are.",
    },
    [884] = {
        "Bestiary: the marks read more like the game. An elite: \"A hardened foe, stronger than its kind. Best faced with allies at your side.\" A boss: \"A master of its domain, and a battle all its own. Gather a party before you face it.\"",
        "Bestiary: \"Disables you\" no longer speaks of what the game says, and \"Likely tameable\" names the family and no more.",
        "Bestiary: a stun, root or fear still on you as a fight ends is asked about again then, so its kind and spell can be learned where the game tells them.",
    },
    [883] = {
        "Bestiary: lines a creature says to each class (\"Time to die, Paladin.\" / \"... Shaman.\") are now kept and shown as one line, as lines by race already were meant to be. A line where the game writes some other name for you in a race's place is folded in with them.",
        "Bestiary: someone you can only talk to no longer has a Health row.",
        "Bestiary: \"Where\" and \"Found in\" are one section for anyone with a place on file. Each place says its zone after its name; a zone with no place is a line under them.",
    },
    [882] = {
        "Hunter: on the pet tab, a pet that eats many kinds of food now lists them over as many lines as it takes, with \"Eats\" kept in front of the first.",
        "In the character window's lists, a short label beside a value too long for its row keeps its place; the value is the one cut short.",
    },
    [881] = {
        "Professions: on a recipe's card, an upgrade for another character of yours now has a band of its own (blue, under the green one for you) with the character, the slot and what changes against what they wear. Up to three characters are listed; more are counted in a line under them.",
    },
    [880] = {
        "Warrior: the Battle Shout ring is now brought back more surely at login, and is made as a fight begins if it is missing. If it still fails to come to the middle when a fight starts with the shout off, reload after that fight and tell us.",
        "A reminder ring in the middle of the screen no longer takes your clicks (a right-click on it there used to dismiss it). Right-click it in its corner to dismiss it.",
    },
    [879] = {
        "Hunter: the first Beast Training of a session should now open showing only what the pet can learn or can't learn yet, not what it already knows. If it still lists the known ones, close it and tell us: the next reload records what happened.",
    },
    [878] = {
        "Hunter: your pet's Claw shows the paw again, and its bites do too while you fight in melee beside it. Bites are told from your own swings by their rhythm, so now and then one may go to the wrong one.",
        "Hunter: a tick of your sting is no longer drawn as the pet's, nor a shot of yours that lands just after the pet claws.",
    },
    [877] = {
        "Professions: a recipe that makes an upgrade for the character you are on now wears the bags' green badge, beside the padlock or the arrow for your other characters. Its tooltip and a green band on its card say which slot and what changes.",
        "Professions: the \"For alts\" pill is now a list, \"Upgrades\": for me, for alts, or for anyone.",
    },
    [876] = {
        "Hunter: a click on the green pet training mark now opens Beast Training (it was only a sign). Out of a fight; its tooltip says so when a click will work.",
    },
    [875] = {
        "Bestiary: whoever you talk to is kept now too: vendors, trainers, flight masters, innkeepers, bankers, quest givers. Choose Non-hostile in the dropdown beside the search box to see them, by zone. Nobody is there until you have talked to them once on this version.",
        "Bestiary: such a page says where they stand, by subzone and map coordinates. Click the place to pin it on the map and open the map there; click it again to take the pin away. It takes the place of a map pin of your own.",
        "Bestiary: a vendor's page lists what they had for sale when you last looked, with prices. The search finds them by it: type a thing's name to see who sells it.",
    },
    [874] = {
        "Pet tab: a pet has no attributes on this game, so its card no longer shows five empty tiles and an empty graph. The resistances start the card, and under them: the pet's mood and what that does to its damage, training points, loyalty, what it eats, its health and power, crit and dodge.",
        "Pet tab: the pet should now stand on its shadow, whatever its shape (it floated above it), and the mouse wheel brings it nearer without lifting it. Not yet seen: a screenshot if it floats or sinks, please.",
        "Fixed: the pet tab never showed loyalty or training points. They are in the card now.",
        "Food button: its tooltip is in cards: what a click feeds (the food's own picture, how many are left), what is kept back for you, what the pet eats; the pet's mood beside the title.",
    },
    [873] = {
        "Bestiary: an elite's loot is cut like any other creature's: drops of one in five or better are listed, the rest wait under one row. Fixed: an elite listed every drop. Rares and bosses still show everything.",
        "Bestiary: what a creature casts and hits with is now a section of rows, \"Abilities\", under the loot: its picture, its name, and what is known of it (how hard it hit, stuns, poison...). The row of emblems at the top keeps to our own marks.",
        "Bestiary: a line a creature says to whoever is there (\"Me smash Dwarf!\", \"Me smash High Elf!\") is kept once, and shown as said to you. This needs two of them heard; one alone can't be told from an ordinary line.",
        "Bestiary: the \"My target\" pill is gone. The book still opens on your target.",
    },
    [872] = {
        "Hunter: the pet pill turns to the red heart as soon as the pet is dead. Fixed: it kept the two green crosses until it was clicked (it went by whether your target was dead, not your pet).",
        "Hunter: the green mark for pet training points now breathes while it shows, and flashes green and white as it comes up and every 45 seconds, like the talent mark.",
        "Beast Training: the list is gone over once as it opens, so the game's filters should apply from the start and not only after a skill is taught. Not yet seen to work: say if the known skills are still listed at first.",
    },
    [871] = {
        "World map: the list under the map is now three, Herbs, Deposits and Treasure, each there only when the open map has some. The kind you pick still gets a pill of its own, now after the lists, and stays in its list in the accent colour: pick it again there, or click its pill, to see everything.",
        "Chests you open are remembered on the world map from now on, as pale gold squares, the way herbs and veins are. None are on file yet. Say if something that is not treasure turns up among them.",
    },
    [870] = {
        "Map: under the map there is now one pill, \"6 kinds\", instead of a pill for each kind of node. It opens the list of every kind on that map.",
        "Pick a kind from the list to see only that one. It then gets a pill of its own; click that pill to see everything again.",
    },
    [869] = {
        "Map: the list behind the \"more\" pill under the map now shows each kind's ring in its colour, as the pills and the map do.",
    },
    [868] = {
        "Professions window: Have materials now starts off after every reload, login and change of character too, like Skill-ups.",
    },
    [867] = {
        "Professions window: the Skill-ups filter now starts off after every reload, login and change of character, instead of staying as you left it. Have materials is still remembered.",
    },
    [866] = {
        "Professions window: Create and Create all now ask before making something that binds to you. Say yes once and that recipe is not asked about again until you next log in or reload. Settings, Professions, \"Ask before making what binds to you\" turns the question off; the padlock and the amber band stay.",
    },
    [865] = {
        "Professions window: a recipe whose result binds to you when made (so you can't make it for anyone else) now says so four ways: a padlock on its row, a padlock on the item's picture, an amber band across the recipe's card, and the words beside Create.",
    },
    [864] = {
        "Paladins: while none of your auras is on, the aura buttons breathe red and the row flashes (as it starts, as a fight starts, every few seconds in a fight) until you put one on. Settings, Buffs, \"With no aura on\" for the pulse alone or nothing; /men aura test shows it.",
    },
    [863] = {
        "Fixed: on the world map, the pills under the map showed only as many kinds of herb and ore as fit there, and the rest had none. A last pill, \"3 more\", now stands for the kinds that do not fit: click it for the list, and pick one to see only that kind.",
    },
    [862] = {
        "Your debuffs now stand in a row over the health orb, larger than before, and your buffs have the whole room beside your portrait (eighteen at full size before they get smaller). To put the debuffs back beside the portrait: settings, Buffs, \"Your debuffs\", or /men debuffs panel.",
        "Bandages on the potion row count down to when the next one can be used: a dark sweep and the seconds left. The wait is learned from the game the first time: use a bandage on yourself once out of a fight, and from then on it counts in a fight too.",
        "Battle Shout's ring no longer leaves once the shout has run out. It waits, red, in its corner, and as a fight begins it comes to the middle of the screen and flashes until you shout. A right-click on it means not now. It starts from your next Battle Shout.",
    },
    [861] = {
        "Fixed: with two rows of buffs beside your portrait, a debuff stood half over the second row. Buffs and debuffs now share one grid there: buffs from the top, debuffs on the bottom row, rows closer together.",
        "With more than twelve buffs, or more than six debuffs, the icons of both get smaller together so that everything keeps its own place (before, only the buffs did).",
    },
    [859] = {
        "Fixed: with Disenchant waiting for an item, a left click on a piece of gear in the bags put it on instead of disenchanting it.",
    },
    [858] = {
        "New: the Roster can show one faction's characters. A second dropdown beside the sort: All factions, Alliance or Horde.",
    },
    [857] = {
        "Fixed: the Roster's bank view began with 32 empty slots (they were the keyring's) and showed the bank's tab as a crate. It shows the bank's tabs now, each under its own name once you have visited a banker, with a place for each tab still to buy.",
        "How many of an item a character holds in the bank was counted twice. Put right as you log in.",
        "New: attack power has an emblem of its own in comparisons (two crossed swords); ranged attack power has the bow.",
        "New: an eye on the right of the focus frame's portrait marks your focus. Point at it and it says so.",
    },
    [855] = {
        "New: Meniscus can turn raw mouse input on at every login, for a game that forgets it. Settings, General, Mouse, or /men rawmouse on. Off unless you switch it on.",
        "Fixed: the game's own professions window opening in a fight (from the menu's button) raised \"interface action blocked\" messages.",
    },
    [854] = {
        "Fixed: in a fight the character key opened the game's own character window beside ours. It opens and closes ours alone now, as it does out of a fight; the reputation key too.",
        "Fixed: in a fight the professions key opened the game's window instead of ours. It opens and closes ours now. In a fight the window shows your professions as they were when the fight began.",
        "In a fight the menu's own character and professions buttons still open the game's windows: the game lets no addon put its windows away then.",
    },
    [853] = {
        "Totems in a fight: a totem's last ten seconds now show there too. The orb washes red from the top as they begin and keeps pulsing, with a pop of light and a ring every three seconds, until the totem is gone. Not for a totem that lasts under fifteen seconds.",
    },
    [852] = {
        "Mana orb: the class colour has moved. The coloured mist over the mana is gone (the slow light patterns are plain again). The small bright motes now carry your class's colour, bright and saturated, and so does the swirl that turns up every few seconds.",
        "Totems: a totem's last ten seconds are much louder. The whole orb washes red in pulses and flashes at ten, seven, four and one seconds. Out of a fight only for now: in a fight the game keeps a totem's time to itself.",
        "Fixed: a dark crescent to the left of each totem orb.",
        "Fixed: with the focus frame standing above the totems, a tooltip lay across its end. The tooltip now sits just above the focus frame.",
        "Quick Buff in a fight: with two pills showing, the second stood to the right, off the character panel. They now stand one over another, and the party frames sit a row higher on a character that can have two.",
        "Talking to an NPC: a quest in its list could show no level. The game is now asked for the quest, and its level is filled in when the answer comes.",
    },
    [851] = {
        "Quick Buff, hunters: it could ask for Aspect of the Hawk while an aspect was already on. Any aspect on you now counts, whatever its rank or name, and the pill shown in a fight remembers the aspect you wear from one session to the next. If it still asks, type /men bug while it shows.",
        "Mana orb: the class colour at Clear is toned down to halfway between Subtle and what it was in the last version. What it was is now Strong.",
    },
    [850] = {
        "Mana orb: your class's colour could hardly be seen in the swirls. It is much clearer now: the slow light patterns lean to it, the swirls take more of it and are brighter, and threads of it drift through the mana.",
        "Settings, Class colour in the mana orb is now a choice: Off, Subtle (how it was), Clear (the new default) or Strong.",
    },
    [849] = {
        "Bestiary: a rare now carries a small star after its name in the list (a rare elite too, after its gold name), and the same star on its page in place of the diamond.",
        "Bestiary: a dropdown beside the search box shows only the rares, the elites or the bosses. It goes back to everything when you reload or log in.",
    },
    [848] = {
        "Fixed: a shaman's focus frame stood in the same place as the totems. With totems in the pet area the focus frame now stands just above them, where a hunter's stands above the pet's panel.",
        "With totems set to the character panel (Settings, Console) the focus frame is in the pet area as before.",
    },
    [847] = {
        "Fixed: Quick Buff asked a paladin for Blessing of Might over a Blessing of Wisdom they had cast on themselves. It went by class alone.",
        "Paladins: a blessing you cast on someone is now your choice for them. Quick Buff asks for nothing else while yours is on them, and asks for that same blessing as it runs low and once it has gone.",
        "To change what it keeps on someone, cast the other blessing on them once. Your choice for yourself is remembered between sessions; for others, until you reload or log out.",
    },
    [846] = {
        "New: a critical heal is celebrated. Where its number lands a ring of light runs out, a streak of light crosses it and a fountain of motes goes up; the number is larger and stays up longer.",
        "And if whoever was healed was near death (under about a third of their health), it is a rescue: rays of light turning slowly, a glow that beats twice like a heart, two more rings and a slow rise of golden motes. For your heals on others, and for any critical heal on you.",
        "Your heals on party and raid members should now show when they are critical. Until now they were drawn the same either way.",
        "/men cheer shows the celebration and /men cheer save the rescue, so you can look at them without waiting for one. Settings, Combat: \"A critical heal\" chooses between both, the celebration alone, or neither.",
    },
    [845] = {
        "The ring for a seal or a shout now flashes to catch your eye: as it lands in the middle of the screen, the moment it runs out, and every three seconds after that until you cast again.",
        "Settings, Buffs: \"A ring's flash\" chooses how strong. Soft is what you get to begin with, Strong is the talent mark's own flash, None is the ring as it was.",
    },
    [844] = {
        "Fixed: the totem orbs stood full and lit with no totem down. An empty orb now shows its totem's picture dimmed in dark glass, and fills only while that totem stands, with the time on its chip.",
        "Fixed: each orb's glass sat a little to the left of its totem's picture, so the two did not line up. The glass now lies on the picture, and so does the right-click that takes a totem away.",
        "Fixed: a tinted square showed behind each totem orb.",
    },
    [843] = {
        "Shamans: the totems are now orbs, about half as large again as before. An empty orb shows its totem's picture deep in dark glass, with a ring in its element's colour. With a totem down it fills with drifting liquid up to the share of its time that is left.",
        "The time left stands on a small chip on each orb's bottom edge. In a totem's last ten seconds the chip and a red light on the orb's ring pulse in turn.",
        "Call-all and recall are now two small discs on the top edge of the totems' panel, which gives the orbs the room.",
        "/men totems plain brings the earlier look back; /men totems orbs returns to this one.",
    },
    [842] = {
        "Fixed: /men totems listed seven old lines from an earlier version among its counts. They are gone.",
        "/men totems now says when a totem's time was read in a fight.",
    },
    [841] = {
        "Shamans: right-click a totem's button to take that one totem away, in a fight too. (A right-click there used to cast, like a left-click.)",
        "A dropped totem now pours into its button and the level rocks and settles; four dropped at once fill one after another. A totem taken away drains out.",
        "Each element moves in its own way inside the level: embers rise in fire, grains sink in earth, bubbles rise in water, wisps cross air. In a totem's last ten seconds its line and its time pulse.",
        "Settings, Console, Pet: \"Totem effects\" switches the movement off and leaves the level alone. So does /men totems fx.",
    },
    [840] = {
        "Shamans: the totem buttons now sit in the pet area, in a panel of their own and larger, while no pet is out. They no longer push the Quick Buff pill and the party up.",
        "A totem that is down lights its button in its element's colour up to the share of its time that is left, with a bright line at that level, and the time left stands under it. A totem that is not down is dimmed.",
        "Settings, Console, Pet: \"Totems\" puts the buttons back on the character panel. So does /men totems panel.",
    },
    [839] = {
        "The swirls in the mana orb take a faint colour from your class: gold for priests and paladins, deep violet for warlocks, pale violet for mages, green for druids, teal for shamans, yellow-green for hunters. It shows in the slow eddies and in the wisps a cast sends up. Settings, \"Class colour in the mana orb\" turns it off. Not yet seen in game.",
    },
    [838] = {
        "Fixed: opening the bank closed your bags if they were already open. They stay open now. Not yet confirmed in game.",
        "Bags you had open before going to the bank also stay open when you leave it. Bags the bank opened for you still close with it.",
    },
    [837] = {
        "The potion disc's flask sits one pixel higher, to match the mug below it.",
    },
    [836] = {
        "The food and drink disc's mug sits one pixel higher and one pixel further right, nearer the middle of its disc.",
    },
    [835] = {
        "The hearthstone disc's swirl sits one pixel further left, to go with the pixel up.",
    },
    [834] = {
        "The hearthstone disc's swirl sits one pixel higher.",
    },
    [833] = {
        "The light that crosses a skill-up pill in the loot feed keeps inside the pill's round ends, as on the Quick Buff pill. It also waits for its own pill when several go up in a row. Not yet confirmed in game.",
    },
    [832] = {
        "Fixed: the light that sweeps across the Quick Buff pill was cut off straight just inside each round end. It follows the pill's shape now. Not yet confirmed in game.",
    },
    [831] = {
        "Fixed: Disenchant opened the character window. It opens your bags now, as do Prospecting, Milling and Pick Lock. Not yet confirmed in game.",
        "Fixed: while a spell waited for an item, the character window came straight back after you closed it. A window is now opened once when the spell starts waiting, and what you close stays closed.",
    },
    [830] = {
        "Fixed: the Keys card in the bags was headed \"-1\". It says Keyring now.",
        "The Keys card shows the rows that hold your keys, and one more once they are full, in place of all thirty-two slots. Not yet confirmed in game.",
    },
    [829] = {
        "Fixed: Unlearn in the professions book (K) did nothing. It now unlearns the profession after you confirm, and says so in chat if the game does not take it. Not yet confirmed in game.",
    },
    [828] = {
        "On the \"currently equipped\" comparison card, the gains and losses are set like a column of figures: the numbers end at one place, and each word follows its number at the same distance. In 0.1.827 the words lined up only to within a pixel, and the distance from number to word varied. Not yet confirmed in game.",
        "Fixed: in an \"An upgrade for\" card, the gain could be drawn over the slot's name the first time a tooltip came up after a reload.",
    },
    [827] = {
        "On the \"currently equipped\" comparison card, the words after the gains and losses now start in one column: emblem, number, word, each on its own edge. They started wherever the number before them ended. Not yet confirmed in game; /men cmpcols old brings the earlier layout back.",
    },
    [826] = {
        "Fixed (not yet confirmed in game): the bank's \"Stack from bags\" skipped a profession bag such as a mining pack, and said there was nothing to add.",
        "What a profession bag holds is no longer counted as being in the bank. The count puts itself right the next time you open the bank.",
    },
    [825] = {
        "Gear comparisons now count armor: the \"An upgrade for\" cards, the comparison lines on an item's tooltip, and the comparison rows in our windows. Where the game's figures for an item leave armor out, it is read from the item's own tooltip. Not yet confirmed in game.",
    },
    [824] = {
        "Fixed (not yet confirmed in a fight): the chat line \"Interface action failed because of an AddOn\" during fights. It came after the game's talents window had been opened or closed by Meniscus; talents now open through the game's own button.",
        "The Talents button of the spellbook and the talent mark above the console work as before. The micro menu's spellbook button opens Meniscus's spellbook directly.",
        "When the game opens its own spellbook (from an alert, say), it is now left open instead of being swapped for Meniscus's. /men spellswin old brings the earlier behaviour back.",
    },
    [823] = {
        "New: a guide, the first entry at the left of the settings window (/men, or /men guide). Thirteen short topics on what the words mean and what each part of the addon does.",
        "On a guide card, a pill takes you to the settings page it speaks of, and a command shown on it can be clicked to put it in the chat box. /men guide roster (or any word) opens the topic that fits.",
        "The guide needs the game restarted once after this update; reloading the interface is not enough. The settings window is a little taller.",
    },
    [822] = {
        "Recast rings (seals and the like): Fixed a ring in the middle of the screen hopping to the right before travelling home when you cast the spell again. With two rings in the middle, the one that stays now slides to its new place.",
    },
    [821] = {
        "Cast bars: a bar that has finished fades out quickly instead of vanishing.",
    },
    [820] = {
        "Bestiary: a confirmed boss has a small skull after its name in the list on the left, and the skull as its mark on its page.",
        "Tooltips: a player whose level the game shows as ?? now gets the tooltip with emblems like everyone else, with ?? in the level bubble.",
    },
    [819] = {
        "The resource readout (/men perf) and its report now say how much memory the recorder (/men record) is holding, when it holds a lot. Only matters if you switched the recorder on.",
    },
    [818] = {
        "Roster: how the cards are sorted is now one small dropdown above them, with a third way, Last played.",
    },
    [817] = {
        "Roster, Bags and Bank: the grid is now the character's real bags, slot for slot, with the empty slots shown. Each character needs to be played once (and to open its bank once) before its layout is known; until then the old sorted grid shows.",
        "Roster, Bags and Bank: a row of the bags themselves sits above the grid: each bag with its size, an empty place where a bag is missing, a tinted rim on special bags. Point at a bag to light up its slots.",
        "Roster: how many ordinary slots are free is shown beside the Gear / Bags / Bank buttons.",
        "Roster: the character cards sit in a panel with a scrollbar when there are more characters than fit. Drag the bar or use the mouse wheel.",
    },
    [816] = {
        "Roster: the grey lines under tooltips that added nothing are gone (\"It has the skill.\", \"The heaviest it can wear.\", \"This is you.\").",
        "The figure trial (/men figtrial) is gone again: no way of drawing another character of yours in its own sex and gear was found.",
    },
    [814] = {
        "Food and drink: a mage's conjuring spells (food, water) sit at the end of the row, so more can be made from the same place.",
        "Potions: a warlock's Create Healthstone sits at the end of the row. Using a healthstone was already there, first in the row, for any class.",
        "Potions: a mage's mana gem is on the row with the mana potions, and the spell that makes it at the end.",
        "A trial: /men figtrial draws one of your other characters four ways side by side, to find a way that shows the right sex in its gear.",
    },
    [813] = {
        "The \"An upgrade for\" list in item tooltips is in order of level now, highest first.",
    },
    [812] = {
        "Roster: every character shows its Strength, Agility, Stamina, Intellect and Spirit now, gear counted in, without being played first.",
        "Fixed: a character's health, armor, money, professions, weapon kinds and rested state were lost every time you logged out of it (a /reload kept them). They stay now; each alt gets them back the next time you play it.",
        "Roster: your money, level bar, rested state and place are kept up to date while you play, not only when you log in.",
    },
    [811] = {
        "Roster, reworked: your characters are cards down the left (class emblem, level, a bar for how far into the level, blue while rested), sorted by level or by name with the two pills above them.",
        "Roster: click a character for its sheet: the Character tab's attribute tiles, graph and details on the right; in the middle its gear as slot, then piece, with Bags and Bank as grids of icons.",
        "Roster: a row of emblems says what a character can wear and hold (heaviest armour, then each kind of weapon); hover one for its name. Class skills and languages are gone.",
        "Fixed: a character's health, armour, money and attributes were saved as 0 when you logged out of it. Each alt shows its figures again once it has been played.",
        "The list as it was is still there: /men roster old (and /men roster new to come back).",
    },
    [810] = {
        "An alt's full sheet (Roster, \"Open the full sheet\") now lists its skills under the professions.",
    },
    [809] = {
        "Roster: each character now has a Skills line that opens to its weapon skills, Defense, languages and the rest, as the Skills tab lists them. A character shows it once it has been played again.",
    },
    [808] = {
        "Cast bar: pressing the key again while a spell is being cast no longer makes the bar vanish for the rest of the cast.",
        "Fixed: the \"An upgrade for\" cards sometimes fell back to plain lines the first time a tooltip was shown.",
    },
    [807] = {
        "Combat numbers: your pet's hits now get their paw, sand colour and smaller size while you and the pet are on the same enemy. Before, they were shown as your own.",
        "Combat numbers: your own shots are never shown as the pet's.",
    },
    [806] = {
        "Hunters: the Mend Pet button now shows two crosses, a bold one and a small one, as First Aid does.",
        "Hunters: while your pet is dead the same button casts Revive Pet and shows a heart. It stays after the pet's body is gone, until the pet is back.",
    },
    [805] = {
        "Hunters: a Mend Pet button, a small pill with a green cross left of the food button on the pet panel. Click to heal your pet, in a fight too. It appears once you know the spell.",
        "Fixed the breath bar lying across your target's cast bar: with a target it now rests just above where that bar shows.",
    },
    [804] = {
        "\"An upgrade for\" cards: the class emblem sits between the level and the name.",
        "\"An upgrade for\" cards: \"from level 4\" is gone. A character whose level is too low for the piece has its level in red.",
        "\"An upgrade for\" cards: the cards reach the tooltip's right margin; they stopped short of it.",
    },
    [803] = {
        "\"An upgrade for\" tooltips (bag items, profession recipes): each of your characters is now its own small card, with level and name on top and the slot, the gain and \"from level\" underneath.",
    },
    [802] = {
        "Character sheet: fixed figures running to a dozen decimals in a fight (Speed, Crit, Dodge, Block) and squeezing their labels down to dots.",
        "Character sheet: Damage, Hit, Bonus damage, spell Crit and Mana regen no longer vanish in a fight. Attack power and Mana regen show dimmed there: they are the figures from just before the fight.",
    },
    [801] = {
        "Trade window: redrawn in our look. Both portraits and names sit in a header band, each side has its own card with bordered item rows, and a side's card turns green with \"Accepted\" under the name once that side has accepted.",
    },
    [800] = {
        "Groups: your own leader crown is half the size and sits at the bottom left of your portrait.",
    },
    [799] = {
        "Groups: the leader's crown is our own drawing now, in a small bubble on the rim of the portrait instead of over the face. Yours sits at the outer upper corner; a group member's is smaller, at the inner upper corner.",
    },
    [798] = {
        "Tracking after a death: with two kinds on (Find Treasure and Find Herbs), the second one now really comes back. It is asked for again until it is on, and the chat line only names what is truly back on.",
    },
    [797] = {
        "Quick Buff in a fight: a pill that isn't showing no longer takes clicks. Before, the empty spot beside a showing pill still had a tooltip and cast its buff again when clicked.",
    },
    [796] = {
        "Item comparison: the emblems in front of the gain and loss lines sit two pixels higher, level with the words.",
        "Item comparison: spell damage of one school (\"Arcane Damage\", \"Fire Damage\" and the others) has an emblem now: the school's own emblem, solid. The same emblem in outline is that school's resistance.",
    },
    [795] = {
        "Item comparison: the stat emblems on the \"If you replace this item\" lines are back in front of the words, in the bags and in the auction house.",
    },
    [793] = {
        "Item comparison: the stat emblems on the \"If you replace this item\" lines now stand right after each line's words. In the last version they had drifted to the card's right edge, over the tooltip beside it.",
    },
    [792] = {
        "Item comparison: under \"If you replace this item\" the stat emblem now stands after the words, not before them. That is what stops the blinking in the auction house.",
        "Totem bar: the open list of totems is drawn on top of the Quick Buff pills, not under them.",
    },
    [791] = {
        "Totem bar: the list of totems for a slot now opens as a row of round icons on a dark plate above the slot, with a small x at its end to close it. It was a tall green column that stood over the party frames.",
        "Item comparison in the auction house: the stat emblems under \"If you replace this item\" should now hold steady.",
    },
    [789] = {
        "Item comparison: the stat emblems under \"If you replace this item\" are drawn a different way, so they should hold steady, in the auction house too.",
    },
    [788] = {
        "Item comparison in the auction house: the stat emblems no longer blink there either.",
    },
    [787] = {
        "Quick Buff: fixed an error that came up when the pill should have dimmed because you lacked the mana for the buff. It dims again.",
    },
    [786] = {
        "Item comparison: the small stat emblems under \"If you replace this item\" no longer blink twice a second.",
    },
    [785] = {
        "Groups: the leader now wears a small gold crown on top of their portrait. It shows on party members, on you when you lead, and on your target or focus when they lead your group.",
    },
    [783] = {
        "Quick Buff in a fight: every long buff you keep on yourself now gets its own pill while it is missing, not only the first (up to three, side by side to the right of the usual place).",
    },
    [782] = {
        "Quick Buff in a fight: the pill for your own buff now has the usual glow and coloured edge, and sits where the pill always sits. It stood off to the left with a plain border.",
        "When the weapon enchant is also missing in a fight, its pill appears to the right of that one.",
    },
    [781] = {
        "Quick Buff in a fight: a second pill now appears when your own long buff is missing (Lightning Shield, Inner Fire, an armor spell, an aspect). A click casts it. It sits beside the weapon enchant pill when both are needed.",
        "As with the weapon enchant, a click on that pill's spot casts the buff even while the pill is not showing.",
    },
    [780] = {
        "Shamans: the Quick Buff pill no longer lies over the lowest party member. The party now moves up with the pill when the totem bar is on the character panel.",
    },
    [773] = {
        "Character window: an attribute's tooltip now lists everything the game says it gives you. Agility shows crit chance and dodge, Intellect shows spell crit, Spirit shows health and mana regeneration. These lines were missing.",
    },
    [772] = {
        "The row of stat pictures in an \"An upgrade for\" tooltip sits level with its numbers; it hung a little low.",
    },
    [771] = {
        "Fishing: resting the mouse on the Fishing skill no longer equips your fishing pole. The pole goes on only after you try to cast Fishing without one; cast again to fish.",
    },
    [770] = {
        "Professions: the small stat picture on a recipe card (the shield before \"17 Armor\") sits lower, level with the words.",
    },
    [769] = {
        "Trainers: a cooking trainer's next skill level (\"Journeyman Cook\") is now set apart at the top of the list like at other profession trainers. The same goes for fishing, blacksmithing and others whose levels are named for the person.",
    },
    [768] = {
        "Buff and debuff tooltips: none come up empty any more (Find Herbs, a totem's buff), and all of them sit above the icons.",
    },
    [767] = {
        "Shamans: the Quick Buff pill no longer flashes for a moment as a fight ends while your weapon enchant is still on.",
    },
    [766] = {
        "Shamans: Quick Buff now offers your weapon enchant during a fight too, when it is missing or nearly out. Other buffs still wait for the fight to end, because the game hides them from addons in combat. While the pill is unseen in a fight, a click on its spot still casts the enchant.",
        "Shamans: the totem bar stays on the character panel in a fight. It used to jump back to the game's own place when a fight began and return when it ended.",
    },
    [763] = {
        "Shamans: the totem bar sits at the right end of the character panel's top edge, where other classes have their stance buttons.",
    },
    [762] = {
        "Shamans: the totem bar now sits on top of the character panel, at its left end, in the look of the other small buttons, instead of floating over the health orb in the game's own art. The Quick Buff pill moves up a row to make room. First stage: the flyout that lists your totems still has the game's look.",
    },
    [761] = {
        "The tooltips of your buffs and debuffs now sit above the icons, as the weapon enchant's does, instead of hanging below them.",
        "The experience pill no longer shows how far through the level you are, only the experience gained.",
    },
    [759] = {
        "The tooltip of a weapon enchant in your buffs (Rockbiter, a sharpening stone) is now a short one: the enchant and its time left, above the buff icons, with no comparison card. It used to be the whole weapon's card.",
        "Shamans: a stone's enchant on your weapon no longer counts as your weapon enchant for Quick Buff. Rockbiter Weapon was still not offered in the last version; this one writes down what the game says about the weapon so the cause can be read.",
    },
    [758] = {
        "Shamans: Quick Buff now offers your weapon enchant (Rockbiter Weapon and the others) when it is missing or nearly out. It was never offered before. The one offered is the one you cast last. Settings, Quick Buff, \"Offer Weapon imbue\" turns it off, as the switch beside it does for each other buff.",
    },
    [757] = {
        "Hunters: a green mark beside the talent mark while your pet has training points and a skill it could be taught with them right now. Its tooltip lists the skills and their cost. It knows what your pet can learn from the last time you had Beast Training open with that pet out, so open it once. Skills that cost no points are not reminded. Settings, \"Pet training points to spend\" turns it off.",
    },
    [756] = {
        "Pet training window: the Train button lights up under the mouse.",
    },
    [755] = {
        "Pet training window: the cost no longer flashes yellow on the rows you click to and from.",
    },
    [754] = {
        "Pet training window: a row is picked as you press the mouse button, not when you let go, and its mark shows at once.",
    },
    [753] = {
        "Pet training window: the first row shows the tint when picked (second try: the restyle was taking our own tint for the game's row art).",
    },
    [752] = {
        "Pet training window: the first row now shows the tint when it is the one picked.",
    },
    [751] = {
        "Pet training window: the row you have picked is marked (a tint and a bar on its left), and skill names are no longer cut short before you click them.",
    },
    [749] = {
        "Pet training window: the pet's name is centred in the title, and skill names are no longer cut short (\"Great Stami...\").",
    },
    [748] = {
        "Fixed (second try): the pet training window opening with an empty list. The list was there, drawn underneath the window's own panel.",
    },
    [747] = {
        "Fixed: the first Beast Training after logging in or reloading opened as an empty window.",
    },
    [746] = {
        "Beast Training: the game's pet training window is drawn in our dark look (the same window, recoloured; teaching works as before).",
    },
    [745] = {
        "Beast Training: the game's pet training window now opens in front of the spell book instead of behind it.",
        "Professions window: the stat pictures on the recipe card sit two pixels lower, level with the words.",
    },
    [744] = {
        "Professions window: an item's stat lines on the recipe card carry the small stat pictures, as in item tooltips.",
        "Character window: the \"can be crafted for this slot\" mark is back on the corner of the slot.",
    },
    [743] = {
        "Fixed: an empty gear slot in the character window showed no tooltip, so nothing said what could be crafted for it. It now names the slot and lists the craftable pieces like any other slot.",
    },
    [742] = {
        "Character window: a slot with nothing craftable for it yet now says in its tooltip what your characters could craft for it later, with the level each piece needs (nearest three). This shows on empty slots too.",
    },
    [741] = {
        "Character window: the small mark for \"one of your characters can craft something for this slot\" now stands beside the slot, on its outer side, instead of over the item's picture.",
    },
    [740] = {
        "Bags: gear that would be an upgrade for another character of yours (same realm and side, not bound to you) gets a blue arrow in the corner, judged the same way as crafted upgrades. The tooltip says who it is for and what it would change. A piece that is an upgrade for you keeps the green arrow. Settings, \"Mark upgrades for your other characters\" turns it off.",
    },
    [739] = {
        "Item tooltips: the small stat pictures on the \"Instead of ...\" lines now sit level with the words, and the gains and losses on the \"currently equipped\" card beside it carry the same pictures.",
    },
    [738] = {
        "Click casting: a binding on a spell's newest rank moves to the next rank when you train it, and says so in chat. A binding you put on a lower rank stays on that rank.",
        "The reminder ring for a short buff that is running out now stands lower on the screen, nearer the target's bar.",
    },
    [737] = {
        "Click casting: each binding now shows the rank it casts (\"Holy Light  Rank 2\"), in the list, in the box while you bind, and on the spell's card when the rank bound is not the one shown. The side panel is a little wider for it.",
    },
    [736] = {
        "Map discs rearranged: food and drink low on the left with the flask above it; the hearthstone low on the right with professions above it. The queue eye now stands just outside the rim on the left.",
    },
    [734] = {
        "Your debuffs: a debuff on you stood a row too high, over your buffs and out of the panel's top. It now stands at the bottom of the space beside your portrait.",
    },
    [733] = {
        "Hearthstone disc: moved from under the cast bar to just outside the map's rim, low on the left.",
    },
    [732] = {
        "Hearthstone: a small disc with the blue swirl on the map's left rim uses your hearthstone, so it no longer needs an action bar slot. While it cools it shows the minutes left; the tooltip names your home. It can be given a key (Key Bindings, AddOns). Settings, \"Hearthstone on the map\" turns it off. The swirl needs the game closed and started again to show.",
    },
    [731] = {
        "Professions window: the Fishing card now casts and drags Fishing itself, not Bait and Tackle.",
    },
    [730] = {
        "Damage meter: in a dungeon the game's meter threw a flood of errors (\"Your AddOns are experiencing a large number of errors\"). Not fixed yet: this build records what is needed to find the cause.",
    },
    [728] = {
        "Pets: only a hunter's pet shows a mood word; a warlock's demon no longer does.",
    },
    [726] = {
        "Mail: a third fix for the To box filling in a first name alone.",
    },
    [725] = {
        "Mail: a second fix for the To box filling in a first name alone.",
    },
    [724] = {
        "Mail: the To box fills in a character's whole name, not the first name alone.",
    },
    [723] = {
        "Tooltips: a second try at saying what a grimoire's spell does (the first showed nothing). It appears a moment after you hover.",
    },
    [722] = {
        "Tooltips: an item that teaches a spell (a pet grimoire, say) also says what that spell does, where the game will tell us.",
    },
    [721] = {
        "Bags: an item still loading is no longer washed red as if you couldn't use it.",
    },
    [720] = {
        "Hunter pets: the feed button never uses food that gives you a buff. Its tooltip says how many such foods are being kept for you.",
    },
    [719] = {
        "Professions: the recipe card shows what the made item does (its tooltip text), without a mouseover.",
    },
    [718] = {
        "Combat numbers: a heal of yours on someone you aren't targeting (a party member, say) now shows as a green number. Settings, Combat, \"Your heals on others\" turns it off.",
        "Level-up card: level 13 says the Dungeon Finder has opened.",
    },
    [717] = {
        "New: this window. After an update it lists what changed since the version you had.",
        "Bestiary: a creature's attacks on you are now learned from the game's damage meter (they were not being picked up).",
    },
    [716] = {
        "Fixed a cause of the game refusing to move its stance bar or show bar buttons during a fight.",
    },
    [715] = {
        "Bestiary: a dungeon creature known only by name, or only from its loot, is joined into one entry as soon as you fight it.",
    },
    [714] = {
        "Chat: a whisper opened as its own tab no longer has a black block hanging over the left edge; its tab and typing field match the others.",
    },
    [713] = {
        "Quest rewards no longer say \"Can't use: Retrieving item information\" while an item is still loading.",
        "Settings: old diagnostic buttons removed.",
    },
    [712] = {
        "Escape with the bags open closes the bags without also opening the game menu.",
    },
    [711] = {
        "Quick Cure: the old display was removed; the one drawn by the game (which works during a fight) is the only one.",
    },
    [710] = {
        "Paladins: whichever seal you last cast gets the recast ring, not only Seal of Righteousness.",
        "Level-up card: hunters are told about the pet quest at level 10.",
        "Right-click menus are restyled the moment they open; group frames fade at once when someone goes out of range.",
    },
    [709] = {
        "Cast bars: an enemy's cast is coloured from the first moment, and grey when it can't be interrupted.",
        "The Quick Buff pill no longer draws over the world map.",
    },
    [708] = {
        "Crafted upgrades for your other characters only suggest crafters of the same faction.",
    },
    [707] = {
        "Roster: another character's sheet shows a figure of its race in its gear where the game allows it. \"/men figure off\" shows the class emblem instead.",
    },
    [706] = {
        "Bestiary: a creature's health is learned from the game's damage meter, in a group as well as alone.",
    },
    [705] = {
        "Target frame: buffs and debuffs are drawn by the game in our look, so they keep updating during a fight.",
    },
    [704] = {
        "Hunter pets: what your pet eats comes from the game itself, not from what feeding had taught the addon.",
    },
    [703] = {
        "Hunter pets: the mood word comes from the game itself and changes at once.",
    },
}
-- Versions with nothing a player would notice: [number] = true.
ns.NOTES_QUIET = {
    [1253] = true,
    [1251] = true,
    [1245] = true,
    [1239] = true,
    [1229] = true,
    [1228] = true,
    [1227] = true,
    [1223] = true,
    [1179] = true,
    [1147] = true,
    [1135] = true,
    [1096] = true,
    [1095] = true,
    [1094] = true,
    [1084] = true,
    [1080] = true,
    [1079] = true,
    [1076] = true,
    [1075] = true,
    [1073] = true,
    [1069] = true,
    [1062] = true,
    [1049] = true,
    [1043] = true,
    [1005] = true,
    [1004] = true,
    [1002] = true,
    [998] = true,
    [996] = true,
    [993] = true,
    [988] = true,
    [983] = true,
    [982] = true,
    [964] = true,
    [963] = true,
    [962] = true,
    [961] = true,
    [960] = true,
    [957] = true,
    [955] = true,
    [945] = true,
    [944] = true,
    [937] = true,
    [932] = true,
    [924] = true,
    [919] = true,
    [907] = true,
    [904] = true,
    [903] = true,
    [902] = true,
    [900] = true,
    [898] = true,
    [897] = true,
    [891] = true,
    [887] = true,
    [860] = true,
    [856] = true,
    [815] = true,
    [794] = true,
    [790] = true,
    [784] = true,
    [779] = true,
    [778] = true,
    [777] = true,
    [776] = true,
    [775] = true,
    [774] = true,
    [765] = true,
    [764] = true,
    [760] = true,
    [750] = true,
    [727] = true,
    [729] = true,
    [735] = true,
}
-- Versions whose notes were ALL about one feature, by the feature's name
-- (Core.lua, `ns.FEATURES`). While that feature is on the shelf they are
-- not shown: nobody reads of a thing that is not there. (A version that
-- also changed something else does not belong here: reword its note.)
ns.NOTES_OF = { arena = { 912, 913, 915, 916, 917, 927, 929, 930, 934, 936, 938, 939, 941, 943, 951, 952, 953, 954, 956, 958, 965, 966, 967, 968, 969, 970, 971, 972, 973, 975, 976, 977, 978, 980, 981, 984, 985, 986, 987, 989, 990, 991, 992, 994, 995, 997, 999, 1000, 1001, 1003, 1006, 1007, 1008, 1009, 1010, 1011, 1012, 1013, 1014, 1015, 1016, 1017, 1018, 1019, 1020, 1022, 1023, 1024, 1027, 1028, 1029, 1030, 1031, 1032, 1033, 1034, 1035, 1036, 1037, 1038, 1039, 1041, 1044, 1045, 1046, 1047, 1050, 1051, 1054, 1055, 1056, 1057, 1058, 1059, 1060, 1063, 1064, 1065, 1067, 1070, 1071, 1072, 1074, 1077, 1078, 1081, 1082, 1083, 1085, 1087, 1088, 1089, 1090, 1091, 1092, 1093, 1097, 1098, 1099, 1100, 1101, 1102, 1103, 1104, 1105, 1106, 1107, 1108, 1109, 1110, 1111, 1112, 1113, 1114, 1115, 1116, 1117, 1118, 1119, 1120, 1121, 1122, 1123, 1124, 1125, 1126, 1127, 1128, 1129, 1130, 1131, 1132, 1133, 1136, 1137, 1140, 1141, 1142, 1144, 1145, 1146, 1148, 1149, 1150, 1151, 1152, 1153, 1154, 1155, 1156, 1157, 1158, 1159, 1160, 1161, 1162, 1163, 1164, 1165, 1166, 1167, 1168, 1169, 1171, 1172, 1173, 1174, 1175, 1176, 1177, 1180, 1181, 1182, 1183, 1184, 1185, 1186, 1187, 1188, 1189, 1190, 1191, 1192, 1193, 1194, 1195, 1196, 1197, 1198, 1199, 1200, 1201, 1202, 1203, 1204, 1205, 1206, 1207, 1208, 1210, 1211, 1217, 1221, 1222, 1224, 1225, 1226, 1230, 1231, 1232, 1234, 1236, 1238, 1242, 1243, 1244, 1246, 1247, 1248, 1249, 1250, 1254, 1256, 1257, 1258, 1259, 1260, 1261, 1262, 1263, 1264, 1265, 1266, 1267, 1268, 1269, 1270, 1272, 1273, 1274, 1275, 1276, 1277, 1278, 1279 } }
-- (Done once the saved file is read, where Core.lua has `ns.Shelve`: this
-- machine may have the feature switched on for itself. Nothing is shown
-- before that.)
local function shelve()
    for feature, list in pairs(ns.NOTES_OF) do
        if not (ns.Feature and ns.Feature(feature)) then
            for _, n in ipairs(list) do
                ns.NOTES[n] = nil
                ns.NOTES_QUIET[n] = true
            end
        end
    end
end
if ns.Shelve then ns.Shelve(shelve) else shelve() end

local W, FOOTER_H, MAX_LIST = 480, 52, 380
local TOP = (ns.SHELL_H or 92) + 14
local FILL = { 0.06, 0.06, 0.07, 0.98 }
local win
local freshInstall = false

local function current()
    return ns.build or 0
end

-- The versions to show: above `from`, up to this one, newest first.
local function pick(from, most)
    local list = {}
    for n in pairs(ns.NOTES) do
        if n > from and n <= math.max(current(), from) then list[#list + 1] = n end
    end
    table.sort(list, function(a, b) return a > b end)
    if most then for i = #list, most + 1, -1 do list[i] = nil end end
    return list
end
ns.NotesPick = pick

local function build()
    win = CreateFrame("Frame", "MinimalUINotes", UIParent)
    win:SetSize(W, TOP + 100 + FOOTER_H)
    win:SetFrameStrata("DIALOG")
    win:SetToplevel(true)
    win:SetClampedToScreen(true)
    win:EnableMouse(true)
    win:SetMovable(true)
    win:RegisterForDrag("LeftButton")
    win:SetScript("OnDragStart", win.StartMoving)
    win:SetScript("OnDragStop", win.StopMovingOrSizing)
    win:SetPoint("CENTER", UIParent, "CENTER", 0, 60)
    win:Hide()
    table.insert(UISpecialFrames, "MinimalUINotes")
    ns.RoundedRect(win, -8, 0, 14, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(win, -7, 1, 13, unpack(FILL))

    win.shell = ns:CreateShell(win)
    win.shell:SetTitle("What's new")
    win.shell:SetIcon("Interface/Icons/INV_Misc_Note_01")
    win.shell:SetRing(T.accent)

    local sf = CreateFrame("ScrollFrame", nil, win)
    sf:SetPoint("TOPLEFT", win, "TOPLEFT", 18, -TOP)
    sf:SetPoint("TOPRIGHT", win, "TOPRIGHT", -22, -TOP)
    local child = CreateFrame("Frame", nil, sf)
    child:SetSize(W - 40, 10)
    sf:SetScrollChild(child)
    win.sf, win.child, win.lines = sf, child, {}
    win.thumb = win:CreateTexture(nil, "OVERLAY")
    win.thumb:SetWidth(3)
    win.thumb:SetColorTexture(0.32, 0.32, 0.36, 1)
    local function place()
        local range = math.max(0, win.contentH - sf:GetHeight())
        local at = math.max(0, math.min(win.at or 0, range))
        win.at = at
        sf:SetVerticalScroll(at)
        if range <= 0 then win.thumb:Hide() return end
        local h = sf:GetHeight()
        local size = math.max(24, h * h / win.contentH)
        win.thumb:Show()
        win.thumb:SetHeight(size)
        win.thumb:ClearAllPoints()
        win.thumb:SetPoint("TOPRIGHT", win, "TOPRIGHT", -10, -(TOP + (h - size) * at / range))
    end
    win.place = place
    win:EnableMouseWheel(true)
    win:SetScript("OnMouseWheel", function(_, d) win.at = (win.at or 0) - d * 40; place() end)

    win.footer = ns:CreateFooter(win, FOOTER_H)
    win.ok = ns.Pill(win.footer, "Got it", function()
        if MinimalUIDB and win.upTo then MinimalUIDB.notesSeen = math.max(MinimalUIDB.notesSeen or 0, win.upTo) end
        win:Hide()
    end, { h = 26, primary = true, minW = 90 })
    win.ok:SetPoint("RIGHT", win.footer, "RIGHT", -14, 0)
    win.hint = win.footer:CreateFontString(nil, "OVERLAY")
    ns:SetFont(win.hint, 10, "")
    win.hint:SetTextColor(unpack(T.textDim))
    win.hint:SetPoint("LEFT", win.footer, "LEFT", 16, 0)
    win.hint:SetText("/men notes shows these again")
end

local function line(i)
    local fs = win.lines[i]
    if not fs then
        fs = win.child:CreateFontString(nil, "OVERLAY")
        fs:SetJustifyH("LEFT")
        fs:SetJustifyV("TOP")
        fs:SetWordWrap(true)
        win.lines[i] = fs
    end
    fs:Show()
    return fs
end

-- list: version numbers, newest first. upTo: what "Got it" records (nil for a look back).
local function show(list, subtitle, upTo)
    if InCombatLockdown() then return false end
    if not win then build() end
    win.upTo = upTo
    win.shell:SetSubtitle(subtitle)
    local cw = W - 40
    local y, i = 0, 0
    for _, n in ipairs(list) do
        i = i + 1
        local head = line(i)
        ns:SetFont(head, 12, "", true)
        head:SetTextColor(T.accent[1], T.accent[2], T.accent[3])
        head:SetWidth(cw)
        head:SetText("0.1." .. n)
        head:ClearAllPoints()
        head:SetPoint("TOPLEFT", win.child, "TOPLEFT", 0, -y)
        y = y + 18
        for _, text in ipairs(ns.NOTES[n]) do
            i = i + 1
            local fs = line(i)
            ns:SetFont(fs, 11, "")
            fs:SetTextColor(unpack(T.text))
            fs:SetWidth(cw - 14)
            fs:SetText("\194\183  " .. text)
            fs:ClearAllPoints()
            fs:SetPoint("TOPLEFT", win.child, "TOPLEFT", 8, -y)
            y = y + math.max(14, (fs:GetStringHeight() or 14)) + 5
        end
        y = y + 9
    end
    for k = i + 1, #win.lines do win.lines[k]:Hide() end
    win.contentH = math.max(20, y - 9)
    win.child:SetHeight(win.contentH)
    local listH = math.min(win.contentH, MAX_LIST)
    win.sf:SetHeight(listH)
    win:SetHeight(TOP + listH + 12 + FOOTER_H)
    win.at = 0
    win:Show()
    win.place()
    return true
end

-- After an update: everything since the notes last closed.
local function afterUpdate()
    local db = MinimalUIDB
    if not db then return end
    local cur, seen = current(), db.notesSeen
    if cur <= 0 then return end
    if type(seen) ~= "number" then
        -- Never shown here. A first install has nothing to catch up on; a
        -- copy that was already in use gets what there is.
        if freshInstall then db.notesSeen = cur return end
        seen = 0
    end
    if seen >= cur then db.notesSeen = cur return end -- (also a step back to an older copy)
    local list = pick(seen)
    if #list == 0 then db.notesSeen = cur return end
    local from = seen > 0 and ("since 0.1." .. seen) or "the latest changes"
    if not show(list, "Meniscus " .. tostring(ns.version) .. "   \194\183   " .. from, cur) then
        return false
    end
end

ns.commands = ns.commands or {}
ns.commands.notes = function(rest)
    local all = type(rest) == "string" and rest:find("all")
    local list = pick(0, (not all) and 10 or nil)
    if #list == 0 then return ns:Print("No patch notes in this version.") end
    if not show(list, all and "every version with notes" or "the last ten versions with notes", nil) then
        ns:Print("Patch notes can't be opened in a fight.")
    end
end

do
    local f = CreateFrame("Frame")
    f:RegisterEvent("ADDON_LOADED")
    f:RegisterEvent("PLAYER_ENTERING_WORLD")
    f:RegisterEvent("PLAYER_REGEN_ENABLED")
    local owed, done = false, false
    f:SetScript("OnEvent", function(_, e, name)
        if e == "ADDON_LOADED" then
            if name ~= ns.name then return end
            -- (A saved table with none of what play leaves in it has never
            -- been played.)
            local db = MinimalUIDB
            freshInstall = type(db) ~= "table" or (db.chatSize12 == nil and db.perf == nil and db.bestiary == nil and db.roster == nil)
        elseif e == "PLAYER_ENTERING_WORLD" then
            if done then return end
            done = true
            C_Timer.After(4, function()
                local ok, res = pcall(afterUpdate)
                if ok and res == false then owed = true end
            end)
        elseif owed then
            owed = false
            C_Timer.After(1, function()
                local ok, res = pcall(afterUpdate)
                if ok and res == false then owed = true end
            end)
        end
    end)
end
