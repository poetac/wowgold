# Goblin Ledger in game (the addon)

The addon folder is still `WowGold` (the Mac sync and SavedVariables depend on the name); in the AddOns list it
shows as **Goblin Ledger** (0.3.0). It never acts on its own: every game action is one click of yours (owner, Nov 28).
It never posts, buys, bids, sells or cancels (searches and purchases happen in Auctionator's windows); the "Sell
flips" button went with merchant flips in 0.13.0 (owner, Dec 27: "Remove flips entirely")
(`tests/test_addon.py::test_never_acts_in_the_game` greps for any game action). Auctionator does the auction house
work; Goblin Ledger adds what Auctionator doesn't know.

Files (TOC order): `WowGold_Data.lua` (the data, inert), `WowGold.lua` (recording, events, the JSON reader),
`Widgets.lua` (templates, coins, rows, the scrolling list), `UI.lua` (tooltip, shared summaries, login, slash commands),
`Merchant.lua` (the merchant floor), `QuestLog.lua` (the ledger window), `Consumables.lua` (the consumables kits), `AHPanel.lua` (the auction house panel), `Minimap.lua` (minimap button, addon compartment, key bindings), `Options.lua` (settings, `/gl debug`),
`Trainer.lua`, `Rewards.lua`, `Pace.lua` and `Town.lua` (0.10.0: "Leveling help" below), `Character.lua` (the
character sheet), `Traits.lua`, `QuestSync.lua` and `Extras.lua` (the quest log and the rest of the character,
0.11.0), plus
`Bindings.xml` (loaded by the game, not listed in the TOC). Both TOCs list the same files.

## Opening it
- **The coin by the minimap**: click opens or closes the ledger, right-click opens the settings, drag moves it round
  the edge (remembered). Its tooltip is the day at a glance (headline, the reserve goal's fund when there is one, else your level against
  60 and the gold made this week, War Chest, what's waiting).
- **The addon compartment** (the button that lists addons by the minimap): the same.
- **A key**: Options > Keybindings > AddOns > Goblin Ledger: open or close the ledger, open Wagers, show or
  hide the auction house panel. Nothing is bound by default.
- **Chat**: `/gl` (also `/wg`, `/wowgold`, `/goblinledger`).

| Command | What it does |
|---|---|
| `/gl` | open or close the ledger (on the page you left it) |
| `/gl quests`, `wagers`, `bags`, `arena`, `scout` | open the ledger on that page |
| `/gl panel` | at the AH: show or hide the panel; elsewhere: turn the panel on or off |
| `/gl ah` | also open the whole ledger at the auction house (off by default) |
| `/gl options` | the settings page |
| `/gl list` | rebuild Auctionator's "Goblin Ledger buys" shopping list |
| `/gl buffs` | shows or hides the kit check; `/gl buffs holy`, `shadow` or `auto` picks the spec's lists; `/gl buffs list` prints the rows (0.15.0); `/gl buffs full` or `compact` (0.16.1) |
| `/gl kit` | the consumables under their min for your level, from need to nice to have, in chat (at the auction house it also rebuilds their Auctionator list); `/gl kit budget 5` sets the restock budget in gold (0: no limit); `/gl kit set 8 25 <item>` keeps at least 8 and restocks to 25; `/gl kit reset [item]` (0.14.0) |
| `/gl minimap` | show or hide the minimap coin |
| `/gl scale 1.1`, `/gl reset` | window scale (0.6-1.5); put the windows back |
| `/gl xp` | this session's XP an hour, when the next level comes at that pace, rested XP, the hours left to 60 (0.10.0) |
| `/gl train` | what your class trainer costs level by level to 60, from the last time you opened its window (0.10.0) |
| `/gl clock` | the market clock: buy time, sell time or neutral, kind by kind, and when the next good hour comes; also at the top of the auction house panel and in the minimap coin's tooltip (0.13.0) |
| `/gl town` | what is worth doing before you leave town: restock, train, repair, disenchant, bags (0.10.0) |
| `/gl pvp` | your PvP kills: honorable kills today, yesterday and in all, your killing blows today, rank, honor, the last kill (0.16.0) |
| `/gl debug` | write a report of every screen into `WowGoldDB.uiReport` (below); `/reload` sends it |
| `/gl dump [page]` | print a page as plain text in chat |
| `/gl bug`, `/gl bug <what happened>` | report a problem: a window to write it in (or saved at once); it becomes a GitHub issue after the next sync, and the window gives a line to paste into Discord when this computer has no sync |
| `/gl scan`, `/gl help` | rescan bags and professions; the list above in chat |

## When you log in
Two lines in chat at most, a few seconds after the login chatter, once per login (nothing on loading screens; after a
`/reload` only "N decisions saved for the toolkit" when there are some). From "Your next 10 minutes" when the data file
has it: `level 44 of 60 by ~Jan 9 · +12g this week · today: post 6 items at the auction house (~29s), skin Thick
Leather in Desolace` and `Also: 2 wagers to decide. /gl` (with a riding goal, as before Dec 12, the
line leads with it instead: `riding 14g / 90g (~12 days) · today: ...`). From older files: gold to the goal, then
`Today (~14 min): sell 6, buy 4, decide 3 wagers, 4 alerts. /gl`. A line says so when the data is over 36 hours
old. Settings can turn it off.

**Old data.** Past 36 hours the data is stale and every screen says so: the header's "data 3d old" turns orange, the
Quests page names the plan's day ("plan from Nov 29 02:28") and opens with "This plan is 3d old: prices have moved
since. Is the Mac sync running?", and the auction house panel's first line is "Prices are 3d old: check Auctionator's
before you buy."

## The ledger window
A native window (the game's `ButtonFrameTemplate`: portrait, title, close button, inset) with a parchment page, tabs
along the bottom like the character sheet, a resize grip, and Escape to close. It opens where the game's left-hand
windows do (not over your character) and remembers its place, size, scale and page. Above the page: a bar, the reserve
goal's fund when there is one (your gold on every character, live), else your level against the target ("Level 44 /
60 · raid Jan 12", the live level; hover for the pace and what the raid week needs), the War Chest (play money) left, the data age, a gear for the settings,
and today's headline (one line; hover for all of it). Each page has a one-line summary (two when it needs them) and,
where it helps, a sort button. Hover a line for the item's own tooltip plus the details; click it at the auction house
to search it in Auctionator; shift-click to link the item in chat. Section titles fold and unfold (remembered). Text
never runs under a control and is never cut off: a line is as tall as its wrapped text needs at the window's width.
Lists build only the rows that fit and scroll with the wheel or the bar.

- **Quests**: in this order: *Your next 10 minutes* (first, since riding was bought on Dec 12, the leveling row:
  "Level 44 of 60", your live level, with "about Jan 9 at your pace; Jan 12 needs 0.52 a day" under it, orange and
  "(behind)" when the pace falls short, and the pace, the levels a day needed and the raid week in its tooltip; then
  the gold row: "Gold: 123g 45s · +12g this week" with your gold on every character, live, and the gold a day since
  the week's first day; then the toolkit's steps, each with its minutes and gold, leaving out its leveling and gold
  steps the live rows already say; an auction house step has a Search button for all its items; with a riding goal
  in the data, the riding goal with the days to go at this week's pace, and once your gold reaches it the riding row
  comes first and says what is left: the level the goal names against your highest character, or getting the gold
  onto the one who trains),
  *Sell*, *Farm today*, *Wagers to place* and *Long shots* (the staked wager cards you haven't skipped, with the card's
  quantity and max price, and Auctionator's last price when it's in range), then *Hold*, *Workshop* and *Alerts* (the
  last three folded until you open them).
- **Wagers**: *Your wagers* first (what you bought for a card you placed: paid to the copper as the auction mail
  says, the lowest listing and the gain if sold now, break-even, "you placed 44% of 88c by Dec 8", and an orange "in
  the mail until Dec 27" while the units sit in auction mail; the plan's advice is in the tooltip; purchases of one
  item for the same card are one line, "x12 paid 35s 44c", with the range each cost in the tooltip; a purchase you
  never clicked Place for reads "target 2g 37s by Dec 4", the card's for that item when you bought it), then *Settled*
  (sold wagers with their result), the odds check (how honest the cards' chances have been), then *Wagers to place*,
  *Long shots* and *Watching* (no stake; folded until you open it, Dec 26). A card on an item you already hold a wager on reads "yours x80" and
  "today's estimate": it is never offered again. Place records the numbers the card showed (they change every run). Each card is two lines, numbers first: `trust 38 · 44% · +1g 92s / bad week — · expected
  +1g 47s`, then `Thorium Shells x256  buy max 36c, sell 1s 17c by Dec 8` (and "not on offer now (35%)" when the
  price rarely comes down to yours). The chance is coloured (green likely, amber a coin flip, orange a long shot); the
  bad week is the one once you've bought. **Place** / **Skip**; **Undo** for this session's clicks; a decision made in
  Discord shows as Placed / Skipped. Sort by expected gold, chance, trust or upside. When the War Chest is paused (the
  owner's choice: until riding), every card shows as watching and the page says "War Chest opens after riding; the
  training dummy keeps learning".
- **Bags**: everything every character holds (bags always; bank and mail as of when you last opened them): count,
  market price each, value, and a tag (sell / vendor it / hold). Sort by value, count or name.
- **Arena** (its tab shows only while Gladiators wait; `/gl arena` opens it any time): Gladiators waiting to be hired (**Hire** / **Pass**), the top challengers with their steadiness (green when
  it beats the murloc line) and return.
- **Scout** (its tab shows only while findings wait; `/gl scout` opens it any time): research findings waiting for your decision (**Accept** / **Ignore**), exactly like ticking the GitHub
  issue.

Tabs carry a count of what's waiting (wagers to decide, findings, Gladiators). A "Send now" button
shows after you decide something: it reloads the interface so the Mac sync uploads your clicks within a minute or two.

## At the auction house
A slim panel docks beside the auction house window (right of it, or left when the screen has no room; both the
current `AuctionHouseFrame` and the classic `AuctionFrame`): the War Chest left (live: today's buys from the purchase
log come off it), the reserve goal's bar when there is one, then one list: *Buy today* (the same list as the Quests
page and Auctionator's shopping list, ✓ when you placed it), the consumables kits and *Sell today*, each with a Search
button, and the **Wager** and **Restock** buttons. Under it: **Search all** (the panel's items in one Auctionator
search) and **Open ledger**. Its close button hides it until the next visit (`/gl panel` brings it back). After a
search the "now" prices update. Until 0.13.0 it also had a Flips tab (bargains, merchant flips, Search flips) and a
toast for a big flip; they were removed (owner, Dec 27, "Remove flips entirely": a real flip was still listed one hour
later 1-3% of the time, so they were gone before he got there). Auctionator's "Goblin Ledger buys" list is rebuilt from the same buy list on every visit and
after every Place or Skip, so a skip anywhere takes the item off it.

**Consumables (0.5.0; owner, Dec 14).** Under *Buy today* the panel lists the consumables kits for your class and the
level you are now (`config/consumables.yaml`, the one source; the dashboard's Shopping page shows every line): one
section per kit, in the file's order (the leveling kit is ranked by value for each gold), each line "have/carry" and
"buy N" with today's price, marked high when it stands over 25% above its usual price. What you carry is this
character's bags, bank and mail as last seen, plus what you bought at the auction house since the mailbox was last
opened (it waits there). A line ends and its upgrade starts at a level (Lesser Mageblood to 54, Greater Mageblood from
55), so the list follows you as you level; at 60 the raid list joins as its own kit. Auctionator's **"Goblin Ledger
consumables"** list is rebuilt on every visit with what is missing (optional lines left out; an item in two kits
counts once, the larger shortfall), each capped 25% over its usual price; **Search all** looks those up too. The item
tooltip adds "Consumables: keep 5-10, you have 4". Each line says its rank (owner, Dec 18: "always rank by value from
need this to probably dont need this"): **Need**, **Worth it**, **Nice to have** or **Probably don't need** (the
file's `tier`; the last is optional), and `/gl kit` prefixes each line with it. The mage alt has its own kit.

**Restock (0.6.0; owner, Dec 14: "an easier experience purchasing the highest value consumables ... when I stop back in
a city").** A tall **Restock** button sits at the foot of the Buy & sell tab whenever a kit applies: it names the next thing to buy
("Restock: Superior Healing Potion x10"), top of the list first (the most value for each gold). A click searches that
one item in Auctionator, capped 25% over its usual price, and the status line says how many and the most to pay; you
buy in Auctionator's window, the count updates and the button moves to the next line. Right-click skips a line until
the auction house closes. The consumables section opens with a **budget** row ("Restock budget: 5g · 4 of 6 to buy
fit, 4g 10s · 2 wait", -1g / +1g; `/gl kit budget 5`; 0 or past the total is no limit): the lines that fit, in order,
stop at the first that doesn't, like working down the page and stopping when you've spent enough. The Auctionator list
and Search all take only what fits; the button's tooltip shows the whole run with each line's cost.

**Min and restock levels (0.14.0; owner, Dec 27: "a min qty on hand and a restock value similar to how a storeroom
manages inventory otherwise every time i use a consume i get an alert to buy more").** Each line has a **min** (the
least to keep on hand: bags, bank and mail together, so spare stock can sit in the bank) and a **restock level** (the
file's `qty`). A line asks for nothing while you hold the min or more; under it, it asks for enough to get back to the
restock level, and only those lines reach the Restock button, the Auctionator list, `/gl kit` and the town line. The
file sets `min` per line (`config/consumables.yaml`, from his measured use; left out, half the restock level).
`/gl kit set 8 25 Lobster Stew` (a shift-clicked link works too) sets your own two numbers for that line on this
character, kept in its saved record so the sync carries them back; `/gl kit reset Lobster Stew` (or `reset` alone, for
every line) goes back to the file's. A row shows "have/restock" with "min 8" under it, and hovering it says both. When
something is under its min, the town line and `/gl kit` add the market clock's word on consumables: "buy time now",
or "wait if you can (12% dear); cheaper from Sat 1 pm". A restock needed before tonight's dungeon is still worth buying.

**Kit check (0.15.0; owner, Dec 27: "use our app UI to remind me which consumes to take on which cooldown (sepearae
for holy vs shadow)").** A small window (`KitCheck.lua`; drag it anywhere, `/gl buffs` shows or hides it, the setting
"Kit check window") lists, for the spec you are in, one row a slot: the potion, food, each kind of elixir, the weapon
oil and the camp. A slot is the kit line's `slot` in `config/consumables.yaml`; the spec is its `spec` (left out: every
spec), compared with the talent tree holding the most points in the active talent group, so switching talents switches
the lists (`/gl buffs holy`, `shadow` or `auto`, or a click on the spec word, sets it by hand). A row is green while a
buff of its slot is up, whichever line gave it, with its minutes left; yellow in its last minutes (food 2, elixirs and
oils 5) with the next one to take; red "drink Cleric's Elixir (2)" when it is down and you carry one; grey "none in
your bags" for a Need / Worth it line you carry none of. Every potion shares one 2-minute cooldown, so the potion row
is one timer ("ready in 1:30, then Major Mana Potion") naming your spec's potion first (Holy: Major Mana; Shadow: Major
Healing); every camp feature shares one hour, so the camp row is that timer. The oil you apply is learned from its cast
(account-wide, `WowGoldDB.kitOils`), so the row names it and says when the other spec's oil is on. Entering a dungeon
or raid prints one line with what to take (the nudges setting). In combat the client may hide buffs and cooldowns from
addons: the window keeps counting down what it read before the pull, says so, and reads again when the fight ends; a
potion drunk in combat is timed from its cast. Display only: it never uses an item (rule 3). Since Dec 28 (owner: "less dialog in kit check - just the basic info no need to explain stuff") each row is the
slot, then the item and its count or the minutes left, with colour carrying the rest; tooltips say only the item and
how many are in your bags. A **Motes** row (owner, Dec 28: "keep magical awareness up to gather motes") shows while
you carry the Elemental Attractor (281371): Magical Awareness (1297774, 2 hours) with its minutes left, red when it is
down.

0.16.1 (owner, Dec 28 after Sunken Temple: "reminders for inner fire touch of weakness along with fear ward ... the fish
bowl and campfire reminders are just about my stock not about cooldowns or buff being on ... make the ui smaller so it
doesn't get in the way during dungeons"): rows for **Inner Fire** (minutes and charges; yellow under 1 minute or 5
charges), **Touch** (Touch of Weakness) and **Fear Ward** (only in a group or while it is on you: "ready", or its
3-minute cooldown after you ward the tank), each only for a spell you know (`C_SpellBook.IsSpellKnown`, any rank). The
**Camp** row reads the camp buff (Fish Bowl, or the campfire's Cozy Fire) and its minutes; with no buff it is red
("place one") when the shared hour is over and "cd" while it runs. The window is smaller (14-pixel rows, 190 wide,
lighter backdrop) and **compact by default**: green rows hide, the potion always shows, and an empty window says "all
up"; `/gl buffs full` shows every row again. The buffs it sees are kept by name and spell id in `WowGoldDB.kitAuras`
(80 at most) so a sync confirms the Fish Bowl buff's real id.

0.16.2 (owner, Dec 31): the sync showed the camp's buff is **Camp Benefits** (1229741, 1 hour); the Fish Bowl puts no
aura of its own name on you, so the Camp row read red with the buff up. It now reads Camp Benefits, and "sitting"
(yellow) during Welcoming Campfire's minute. The compact window shows the **Potion** row only when a Need / Worth it
potion of your spec is missing from your bags ("id rather only get a warning if i don't have a pot i should have"),
healing and mana alike; `/gl buffs full` still shows the potion and its cooldown.

0.16.3 (owner, Dec 31: "the user should be able to choose from a list or check boxes based on their class and level
to decide if they want to track relevant buff cooldowns etc."; "i want fear ward added to my tracker"; "same with
shadow protection"): **what to track** is a list of check boxes, one a row this character can have: the kit's slots
for your class and level, the Motes row, and the class buffs you know (priest: Inner Fire, Touch of Weakness, Fear
Ward, Power Word: Fortitude, Divine Spirit, Shadow Protection; mage: Arcane Intellect, and one Armor row for Frost, Ice,
Mage or Molten Armor). A group version (Prayer of Fortitude, Arcane Brilliance) fills its row. Open it with the "+" on
the kit check, a right-click on the window, the settings page's "Kit check: what to track..." or `/gl buffs track`;
`/gl buffs track <row>` flips one row. Saved in `WowGoldDB.ui.kitTrack`. Fear Ward is now a row solo too ("ready",
or its cooldown).

0.16.4 (owner, Jan 2, after a missed Mooncloth: "build mooncloth timer into our buff addon. Only when out of combat in
city or something so it's not a bother"; "all the important, cool downs, such as moon cloth reminded"): **long
cooldowns** show only while you rest (a city or an inn) and are out of combat: **Mooncloth** (its time left, yellow
"ready" when it can be made), an Alchemy **Transmute** (they share one cooldown; the mage's Arcanite path), and the
**Hearthstone** (only while it cools). A character sees a row only for a recipe it knows (synced recipes or saved
cooldowns). Time left is the spell's own cooldown when the client gives it, else the ready time saved when the
profession window was last open. Coming to rest with one ready prints one chat line ("Mooncloth is ready to make.")
once a session, under the Town check setting. Each is a box in the picker. Dismissing a timer is for later.

**Buying wagers (0.7.0, Dec 14; the real-wager scoreboard found 13 of 15 real trades bought without Place and 5 that
paid 3g 14s over their cards' limits).** A tall **Wager** button sits above Restock while today's War Chest buys hold a
card: it names the next one with what is left to buy and the stake ("Wager: Peacebloom x20, 2g 40s"), placed cards
first, long shots last. A click searches that card in Auctionator capped at the card's "buy at X or less" (an older
Auctionator without the advanced search gets a plain search, and the status line says the cap is on you), and the
status line says how many and the most to pay. **The buy places the wager**: a purchase of an item the panel searched
this visit writes the same Place the Wagers page's button writes, with the card's terms (`via: "buy"` on the decision,
kept in the inbox and the wager log), so nothing has to be remembered afterwards. One Place covers every buy of the
card (the toolkit links buys from 72 hours after a Place). Buying in parts keeps the button on what is left ("x12");
a buy over the limit is said in the status line. The "Buy today" rows read "Peacebloom 8/20" once bought, and their
Search is the same capped search. A buy of a card's item that did **not** come through the panel's search (Mageweave
for tailoring) stays a plain purchase, as `capital.link: placed_only` wants, but its row says "bought, not placed" with
a **Place** button (`via: "ask"`). Right-click passes over a card until the auction house closes (not a Skip of the
card). Nothing is bought for you: the search is your click and the buying is Auctionator's window (rule 3).

**Flips you take yourself (owner, Nov 28 to Dec 27).** Search flips, flip lots and the Sell flips button at a merchant
were removed in 0.13.0 with the rest of the flips. Old "buy" log rows keep their `flip = true`; an old `flipLots` table
in SavedVariables is left alone and no longer read.

## The merchant floor
A merchant always pays an item's vendor price, so that is the lowest an item can really sell for.

- **The game client is the ground truth.** Forever changes some vendor prices, so offline datasets go stale. Every item
  the addon sees (bags, bank, mail, your auctions, tooltips you hover, wagers and
  quests) has the price the client reports written to `WowGoldDB.vendor[itemID] = {p = copper, t = time, c = character}`;
  0 means a merchant won't buy it. The table keeps the 10,000 most recently seen items. The toolkit merges it into
  `static/vendor_sell_client.json` on the data branch.
- **Every item on the market, after login** (Dec 7). The data file lists the items to price in `vc`: the latest
  snapshot's flips and suspect items, what you hold, then every item on the market (those your client hasn't priced
  first). About 25 seconds after login the addon asks the client for each (`GetItemInfo`, read-only), 8 every quarter
  second, and writes the answer down; one the server sends later is written when it arrives. An item priced in the
  last 20 hours is skipped, so the first login of a day takes about 4 minutes in the background for ~7,500 items.
  Why: on Dec 7 five flip alerts were built on the game data files' 2g 50s for camping reagents a merchant pays 50s
  for. The toolkit now counts a flip as money only at your client's price; any other is marked unconfirmed.
- **Vendor, don't post.** When Auctionator's last scan saw an item you hold listed at least 10% (and 2c) under what a
  merchant pays, it reads "vendor your N, don't post them"; old scans are greyed. Without the panel, chat gets a
  one-line summary at the auction house. (Buying such listings to vendor them, merchant flips, was removed Dec 27.)
- **Sell lines.** When the client says a merchant pays at least what a *Sell* line's price brings after the auction
  house's 5% cut, the line says so in orange ("A merchant pays 15s each, more than the auction house after its cut:
  sell them to a merchant.", "merchant 15s"), on the Quests page and the panel's *Sell today*. Only the client's own
  price counts here, never the toolkit's.

You do every purchase and every sale yourself.

## The item tooltip
At most two lines: the market price we track (and its 24-hour change), then the one thing that matters most, in this
order: the AH is under the merchant floor ("vendor, don't post"), your wager, your target, the forecast. A consumable
in your kit adds a third: how many to carry and how many you have. Settings can turn it off.

## Disenchant, auction or vendor (0.8.0)
For green, blue and purple gear the tooltip adds one line with the call and what the others pay, for quick decisions
mid-dungeon: "GL Disenchant ~66s 50c | AH 28s 50c · vendor 20s", "GL Vendor ~20s | DE needs Enchanting", "GL Keep:
may be an upgrade | ilvl 52 vs your 50", "GL Epic: your call". `/gl loot` sorts the gear in your bags the same way
with totals, and at a merchant one chat line (once a visit) names the pieces worth more disenchanted than sold, so a
quick sell doesn't lose them. Nothing is clicked for you. Settings: "Disenchant, auction or vendor on gear" (on).
- **Disenchant**: the expected outputs (`Loot.lua`: the Classic table by quality and item level; green 46-50 uses
  Forever's observed odds, 84/14/2% instead of 75/20/5%, from Wowhead's Forever counts in
  `research/tailoring-2026-12-14/data/forever_disenchant_observed.json`, which match Classic closely at 26-45; from
  0.11.3 greens of item level 51 and up use the observed odds too: 51-55 Dream Dust 73% x3.6, Lesser Eternal 24%
  x1.65, Small Brilliant 3%; 56-60 Illusion Dust 74% x1.55, Greater Eternal 23% x1.6, Large Brilliant 3%; 61-65
  Illusion Dust 74% x3.5, Greater Eternal 22% x2.5, Large Brilliant 3% (Wowhead Forever disenchant lists, Dec 25-26,
  2026, n = 1,561 / 404 / 806, `research/gaps-2026-12-25/enchanting.md`; owner's yes, Dec 25; numbers only, no new
  line or button) priced at the synced market (the lower of typical and lowest listing, like the Bags page; Auctionator's scan
  when the sync has none), less the 5% cut. Weapons swap dust and essence chances; that and blues are Classic, not
  seen on Forever. Epics are never called for disenchanting.
- **Auction**: Auctionator's last scan of that exact item (its link, so the suffix counts), less the cut; called only
  when it beats the next best by 25% and 10s (greens sit for days and cost a deposit). Never for a soulbound copy or a
  bind-on-pickup piece.
- **Vendor**: the client's merchant price.
- **Keep**: a piece your class wears in earnest (armor type by level, its weapons, shields), needing at most 3 levels
  above yours, with a higher item level than you wear in that slot (the character sheet's last reading; the lower of
  two rings or trinkets; an empty slot counts as 0). Item level is a rough guide, hence "may be". What you wear gets no
  line.
- **Skill**: none needed on Forever: Enchanting 1 disenchants any green or blue (wow-professions.com's Forever
  disenchanting guide, Mobalytics, Wowhead's Forever leveling guide; Classic's skill per tier doesn't apply). A
  character without Enchanting gets no disenchant call.

## Leveling help (0.10.0; waits on an in-game test)
Four chat lines for the road to 60, each built on what the addon already reads. None of them clicks, learns, picks
or buys anything (rule 3); `tests/test_addon_coach.py` runs them in the mock client.

**The trainer's bill** (`Trainer.lua`). Opening any trainer's window makes the addon read the list the window
shows: each spell or recipe, its rank, the level it needs, its price, and whether you can learn it now. One line a
visit: "Aelthalyste: 3 spells to learn now for 4g 20s (you have 10g 3s). Levels 49-60: 31 more, 58g. /gl train
lists it by level." (with too little gold: "you have 3g: 1g 20s short"). `/gl train` prints the class trainer's
bill level by level from the last reading, and what has come due since. The reading is saved on the character
(`trainers[npc] = {at, npc, ts, line, lvl, un, api, s = {{n, r, lv, c, s, x}}}`, the eight newest trainers, 250
lines each), so the sync gives the toolkit his real training cost: `wowgold training` prints it
(`src/wowgold/training.py`; `ledger/inventory.json: chars.<key>.trainers`). This replaces the gold plan's widest
guess (Dec 18: class training 48-60 about 60g, somewhere between 40g and 110g).
- The window's filter is left alone. With "Unavailable" unticked only what you can learn now is listed, and the
  line asks you to tick it.
- A later rank of a talent you never took (Mind Flay for a Holy priest) is marked `x` and left out of the totals:
  a line whose missing ability no other line of the window teaches. A rank that waits on the rank before it counts.
- The class trainer is the newest trainer that is not a profession's and lists at least 8 lines (a riding or weapon
  trainer has one or two). A profession trainer's recipes you can't learn yet "wait on skill".
- Both shapes of `GetTrainerServiceInfo` are read (Classic: name, rank, kind; later clients: name, kind, texture,
  level); `api` on the reading says which answered. **Not seen in the real client yet**: which shape Forever uses,
  and whether its window lists the unavailable ranks to 60.

**The quest reward pick** (`Rewards.lua`). At a quest that offers a choice of rewards, one line: "Reward: most gold
is [Leather Vest of the Monkey], ~1g 3s disenchanted; Wrist of the Owl 66s 50c, Peacebloom 25c. But [Hood of the
Eagle] (item level 52 against your 50) may be an upgrade." The values are the gear tooltip's (the client's merchant
price; the disenchant table at synced prices less the cut, only with Enchanting; the auction house only for a
reward that doesn't bind and clearly beats the rest); anything that isn't gear counts at its merchant price times
the count, or its market price when it can be sold. Rewards within 1s of each other: "sell for about the same".
Once a quest; a reward the client hasn't loaded is looked at again when it arrives. You click the reward.

**Your pace, live** (`Pace.lua`). The toolkit's level-60 date comes from synced XP samples; `/gl xp` says what the
session you are playing pays: "This session: +14k XP in 1 h 00 min, 14k an hour logged in (28k an hour in play).
Level 48 in about 4 h 26 min at that." and "To 60: 2.12M XP, 151 h at this session's pace, 95 h at 22k an hour (your
measured rate). Jan 12 is 24 days away: 3.9 hours a day." Two rates because much logged-in time is away from the
keyboard: XP over the time since login (the toolkit's basis), and XP over the time between gains, leaving out gaps
over five minutes. The leveling row's tooltip in the ledger gains the session line. No polling: it counts on the
XP events the game sends. On a **level up**, two lines at most: "Level 48. 12 to go to 60, 2.05M XP, about 91 h of
play. Jan 12 needs 3.8 hours a day." and "Training: 3 spells waiting, 7g 10s (you have 3g); new in your kit:
Superior Mana Potion x10." (the trainer's last reading; the kit lines that start at the new level).

**The town check** (`Town.lua`). Arriving in a rest area (a city or an inn: walking in, a hearthstone, a boat), one
line when there is something to do: "In town: restock 3 consumables (~1g 20s; /gl kit), train 4 spells (6g 10s),
repair (your most worn piece is at 25%), disenchant 2 pieces before you sell (~1g 30s), only 2 bag slots free."
Nothing to do: nothing said. Not at login (the login summary speaks there), and at most once in 15 minutes.
`/gl town` prints it any time.

Settings: "Quest reward pick" (`rewardHint`) and "Town check and level-up lines" (`nudges`), both on. The trainer
line is always said (it answers a window you opened). `/gl debug` carries what each would say now.

## Settings
Options > AddOns > Goblin Ledger (the game's Settings panel; a small window of its own on a client without it), the
gear in the ledger, right-click on the coin, or `/gl options`: the auction house panel (on), also
open the ledger at the auction house (off), the login summary (on), the tooltip line (on), disenchant/auction/vendor on gear (on), the quest reward pick (on), the town check and
level-up lines (on), the minimap coin (on), window
scale, and reset positions. All in `WowGoldDB.ui` (a few values; the old `showPlanAtAH` moves to `ledgerAtAH`).

## Safety and the client
- Every template is checked with `C_XMLUtil.GetTemplateInfo` before use and every window has a plain fallback
  (`ButtonFrameTemplate`, `DefaultPanelTemplate`, `InsetFrameTemplate`, `PanelTabButtonTemplate` with the game's
  `PanelTemplates_*`, `UIPanelButtonTemplate`, `UIPanelCloseButton*`, `UICheckButtonTemplate`, `BackdropTemplate`).
  Templates used and missing go into the debug report.
- Guarded APIs: `C_Item.GetItemIconByID` / `GetItemIcon` / `GetItemInfoInstant`, `C_Item.GetItemInfo` / `GetItemInfo`,
  `HandleModifiedItemClick` / `ChatFrameUtil.InsertLink` / `ChatEdit_InsertLink`, `Settings.*` /
  `InterfaceOptions_AddCategory`, `SetResizeBounds` / `SetMinResize`, `SetMaxLines`, `GetNumLines`, `C_UI.Reload` /
  `ReloadUI`, `C_Timer.NewTimer`, `SOUNDKIT`, `GetMinimapShape`, `TooltipDataProcessor` / `OnTooltipSetItem`.
- No polling: the minimap coin runs `OnUpdate` only while you drag it; everything else is events (bags, money, item
  names arriving for rows on screen, search results), coalesced into one redraw. Nothing is protected or hooked on
  Blizzard frames (the panel only anchors to the auction house window); close buttons hide our own frames directly
  (`HideUIPanel` does nothing in combat).
- Errors in a page are caught: the page says so, and the last 12 go into `WowGoldDB.uiErrors` for the sync.
  Nothing the game calls into the addon can throw a Lua error dialog: event handlers, the purchase hooks on
  `C_AuctionHouse`, timers (`WG.After`), clicks, key bindings, the addon compartment and slash commands all go
  through `WG.Try` / `WG.Guard`, which record the error there (and in the bug report) and say it once a session in
  chat with `/gl bug`, so it is never hidden. Goblin Scout does the same into `WowGoldScoutDB.errs` (the last 10,
  counted in `/scout`, sent with a `/scout bug`). `tests/test_addon_robust.py` feeds both what the real client can
  hand them.
- Secret strings (0.9.1): the client can hand an event a string an addon may not read (Dec 10, 2026: twelve
  `CHAT_MSG_SYSTEM` errors in one evening). `WG.IsSecret` (`issecretvalue`, where the client has it) skips them in
  `CHAT_MSG_SYSTEM` and `UI_ERROR_MESSAGE`; a sale skipped that way is still logged from its mail.
- The saved file stays bounded: the log (6000 rows), seen mail (3000, pruned past 40 days), decisions (500), merchant
  prices (5000), item names (3000, the newest kept), errors and bug reports (12 and 20). A character the game saved
  once without its realm (Forever's `GetRealmName()` reads `""` at times) is folded into its realm entry at login, so
  its gold counts once toward the mount. A data file with a newer `schema` than the addon reads says so at login.
- The data file is checked once when it is read, against the keys below: a field of the wrong kind (a string where a
  number goes, a number where a list goes, a row that isn't a table) is dropped and the rest kept, so an older, newer
  or broken file never breaks a screen (every screen copes with a missing field). The debug report lists what was
  dropped. Parts of `WowGoldDB` that aren't tables (an older version, a hand edit) start afresh at login.
- Globals: only `WowGold`, `WowGoldDB`, `WowGoldData` and the names the game needs (slash commands, `BINDING_*`, the
  compartment and binding functions `GoblinLedger_*`, and named frames `GoblinLedger*`); a test checks it.

## Goblin Scout (`addon/WowGoldScout`)
A second, separate addon that remembers the auction house prices you see (browsing, searches, Auctionator's Full
Scan) with the time you saw them, in its own SavedVariables (`WowGoldScoutDB`), so its file carries nothing else.
It only listens to what the game already sent: it never searches, scans or clicks, and never reads a seller's name.
The owner's Mac sync uploads it; friends use the uploader in `friends/` (docs/FRIENDS.md). `/scout` says what it
holds (and, from 0.3.1, what the game's addon meter reads for it), `/scout off`/`on` pauses it, `/scout bug <text>`
reports a problem. From 0.3.1 every piece of work (a browse list, a Full Scan, the price index) runs a slice per frame
(at most 500 rows or about 3 ms), to stay under the game's addon performance warning. 0.3.2 (Dec 28) stops writing
the game's global `SlashCmdList` (0.3.1 ran `SlashCmdList = SlashCmdList or {}`, which tainted it, so the game blocked
its own protected calls and blamed "WowGoldScout" in a popup); `tests/test_addon_taint.py` keeps both addons from
assigning any game global.

## The debug report (`/gl debug`)
Nobody can see the game from the toolkit, so `/gl debug` writes `WowGoldDB.uiReport = {at, version, lines}`: the
client build, templates used and missing, the settings API, the auction house frame, Auctionator, the tooltip hook,
the minimap shape and angle, the screen size and UI scale, the data file's age, the ledger's size and place, every
page's rows as plain text (`text | sub | right | columns | state | [buttons]`), the auction house panel, the login
lines and recent errors (at most 420 lines). A `/reload` sends it with the next sync (`sync/<account>/WowGold.lua` on
the data branch).

## How a decision reaches the toolkit
1. You click Place / Skip / Accept / Ignore / Hire / Pass. The addon writes `{uid, kind, target, action, at, by}` into
   `WowGoldDB.decisions` and says "Saved. /reload sends it now (or it goes when you log out)." **Undo** works for this
   session's clicks only (older ones were already sent).
2. A `/reload` ("Send now") or logout makes the client write SavedVariables; the Mac sync uploads `WowGold.lua` to the
   data branch within a minute or two and starts the pipeline.
3. `ledger.ingest_sync` turns each new decision into a line of `inbox/decisions.jsonl` (deduplicated by uid; the same
   inbox takes Discord decisions), and merges the vendor prices.
4. The inbox processor applies it. The next data file lists it under `done` (and on the card as `dc`), and the ledger
   shows it as decided.

## Mail and sales (the ledger)
A sale is logged once: the mail's key is its subject, what its invoice says (deposit, cut and quantity stay when you
take the money; the mail's own money drops to 0, which used to log every sale twice) and its arrival in 30-minute steps
(a neighbouring step counts as the same mail). `GetInboxInvoiceInfo` returns `invoiceType, itemName, playerName, bid,
buyout, deposit, consignment, moneyDelay, etaHour, etaMin, count, commerceAuction`; Forever has been seen putting the
stack size in a price field, so the sale (`gross`) is the mail's money + the cut - the deposit when the money is there,
else the larger of bid and buyout, and the quantity is `count`, else the subject's "(N)", else 1. Sold rows also keep
the raw `bid`, `buyout`, `count`, `commodity` and `delay` so the toolkit can check. A mail an older version already
logged isn't logged again after the update.

Your listings: a post of gear (`PostItem`) logs `auctions` (one per piece for an item that doesn't stack) and `unit`,
the price of one piece: before Dec 2, 2026 it logged the buyout over the pieces (31 writs at 31s each read "unit 100"),
which `ledger.normalize_events` repairs when it reads the log. The game's `AUCTION_CANCELED` (logged `cancelled_now`)
fires whenever an auction leaves your list, sold, expired or cancelled (Nov 30: the alt's posts went within a minute
and the sale mails followed); from Dec 2, 2026 its row carries `asked` (true only when you clicked cancel on that
auction in the last ten minutes), and `ah_notice` records the auction house's own sold, expired or removed notice
where the client sends one. Older rows say "sold or cancelled" until a mail says which.

## Fishing: your own catch log
Each time a fishing catch opens its loot window the addon notes what was in it (`catch`: item, quantity, zone,
subzone), and each "Your fish got away!" (`fish_away`). Nothing is cast, looted or clicked: it reads the window you
already see. The toolkit turns the log into your own waters (`farming.catch_stats`): casts, catches per 10 minutes at
your own pace (from a phone over remote desktop that is not a guide's 30), and what a catch held, valued at today's
prices with the fish you can cook counted cooked. After about ten minutes of fishing your pace replaces the estimate;
a water with 60 casts or more is named in "On your walk" when it pays more than the table's pick. Until then the
plan ranks waters from `config/gathering.yaml: fishing.waters` (catch shares from other players' logs and Classic's
tables, each a finding you accepted).

## Income: your own yields, gold, quests, level and reputation
Every land-gathering number in the plan (`config/gathering.yaml: yields`: herbs a node, nodes and skins per 10
minutes) is an estimate. The addon now records what you earn, so they can become yours. It only listens: nothing is
cast, looted, clicked or opened for you. Each log is its own table, apart from the auction log, so a day of grinding
can't push purchases and sales out; each is created at login when missing and replaced when a damaged file left
something that isn't a table.

| Table | One row per | Fields | Keeps the newest |
|---|---|---|---|
| `WowGoldDB.loot` | loot window | `t, c, src, zone, sub, lvl, items = {{i = id, q = qty}}, coin`; `npc` on a `creature` or `skinning` row | 2,500 |
| `WowGoldDB.money` | change of gold (same reason within 10 s joined: selling a bag is one row) | `t, t2, c, d = change, m = gold after, why, n` | 2,500 |
| `WowGoldDB.quests` | quest turned in (`QUEST_TURNED_IN`) | `t, c, q = quest id, title, xp, money, lvl` | 1,000 |
| `WowGoldDB.progress` | XP sample (login, level up, then at most every 15 minutes) or reputation change | `k = "xp": lvl, xp, max, rest`; `k = "rep": f = faction id, n, s = standing, v = value` | 1,500 |

- **Where a loot window came from (`src`)**: `fishing` (`IsFishingLoot`); else the gathering spell you finished in the
  3 seconds before it (`UNIT_SPELLCAST_SUCCEEDED` for the player, by spell id for every Classic rank of Herb Gathering,
  Mining, Skinning and Opening, then by name): `herb`, `mining`, `skinning`, `container` (a chest's lock); else the
  loot's own GUID (`GetLootSourceInfo`): `creature` (a corpse), `container` (an item opened from your bags, a clam),
  `object` (any other game object); else `other`. Coin in the window is added to its row (`coin`) when the gold
  arrives. A corpse's row (`creature`, `skinning`) also carries `npc`, the creature id inside its GUID, so a dungeon
  boss looted without its rare drop still counts as a kill (`research/studies/dungeon_farm.py`). The fishing catch log (`catch`, `fish_away` in `WowGoldDB.log`) is unchanged; a catch also gets a loot row.
- **Why gold changed (`why`)**, a best guess from what was open: `quest` (turned in within 3 seconds), `loot`,
  `merchant` (sales and repairs), `mail`, `auction`, `trainer`, `flight`, `trade`, else `other`. The first reading
  after login only sets the baseline, and gold reading 0 for no reason (the client tearing a character down) is skipped.
- **The character record** (`WowGoldDB.chars[...]`) also carries `xp, xpMax, xpRested, xpAt` and `reps =
  {[faction id] = {n, s, v, lo, hi}}` with `repsAt` (standing 4 Neutral ... 6 Honored ... 8 Exalted; `lo`/`hi` bound
  the current standing). The cities of both factions (Undercity 68, Orgrimmar 76, Thunder Bluff 81, Darkspear
  Trolls 530, ...) are read by id even when their header is folded in the reputation window.
- **The character sheet** (0.4.0, `Character.lua`), read at login, 6 seconds later, and when it changes
  (`PLAYER_EQUIPMENT_CHANGED`, `CHARACTER_POINTS_CHANGED`, `CURRENCY_DISPLAY_UPDATE`), each with its own time:
  - `gear = {[slot] = {i, n, e, h, il, q, d, dm}}`, `gearAt`: item id, name, enchant id, healing bonus (the first
    number after "healing" on the tooltip, `C_TooltipInfo.GetInventoryItem`; else the item's stats), item level,
    quality, durability. Slots 1-3, 5-18 (no shirt, no tabard). A reading with every slot empty (a character still
    loading) keeps the last one.
  - `talents = {tabs = {{n, p, r = {[talent] = rank}}}, free, spent}`, `talentsAt`: Classic trees
    (`GetTalentInfo(tab, i)`); `free` from `UnitCharacterPoints`.
  - `currency = {[id] = {n, q, m}}`, `currencyAt`: the currency list, plus Merchant's Favor (3402) by id even when its
    header is folded.
  - `legacy = {e, max, q, s, t = {[tree id] = spent}}`, `legacyAt` (0.9.2): Legacy points earned on the account (the
    renown level of the Legacy reward track, `C_MajorFactions.GetCurrentRenownLevel(2802)`), the points that exist
    (`C_Traits.GetMaxAvailableTraitCurrency(4225, false)`), and unspent / spent on this character with what each of
    the three trees holds (`C_Traits.GetTreeCurrencyInfo`). The ids come from the client's `Constants.LegacyConsts`.
  - `ach = {cats = {[category] = {n, p}}, a = {[achievement id] = {n, c, d, me, lp, on, k = {done, total}, m =
    {{n, q, r}}}}}`, `achAt` (0.9.2): every achievement the client lists (`GetCategoryList`, `GetAchievementInfo(category,
    index)`, the calls the Legacy window makes): done on the account (`d`), earned by this character (`me`), the Legacy
    points it gives (`lp`, `C_Traits.GetTraitCurrencyForAchievement`), the day earned, and for one this character has
    not earned the criteria still open (`m`; for "Explore <zone>" the areas not found yet). Read at login, 6 seconds
    later, and 5 seconds after `ACHIEVEMENT_EARNED` or `CRITERIA_EARNED`. A reading with no achievement at all (a
    client still loading) keeps the last one; an achievement whose call throws is left out, not the list.
  - `explored = {[zone map id] = {n, o}}`, `exploredAt` (0.9.2): the explored overlays on each zone's map
    (`C_MapExplorationInfo.GetExploredMapTextures`; 0 = never visited), for the zones under Azeroth (map 947, else
    Kalimdor 1414 and the Eastern Kingdoms 1415). Read again 5 seconds after `MAP_EXPLORATION_UPDATED`.
  - `sheetApi = {gear, talents, currency, legacy, ach, explored}`: which client call answered, or `missing` (also in
    `/gl debug` and a bug report): the first sync with a version says what Forever's client allows.
  Read only: nothing is equipped, learned, repaired or spent (`test_never_acts_in_the_game` greps for those calls).
  Nothing is tracked, searched or bought in the Legacy trees either (`tests/test_legacy.py`). `wowgold legacy`
  (`src/wowgold/legacy.py`) reads the three 0.9.2 readings from the inventory: points, the challenges done and open,
  and the Explorer sweep (each "Explore <zone>" on this character, the areas left, the zone maps still blank).
  The coach's **Character** section (`src/wowgold/character.py`) reads it: upgrades per slot against
  `config/gear.yaml`, unspent talent points, Undercity to Honored, Merchant's Favor against what it buys, the next
  profession rank to train, and the update step when the synced addon is older than the repository's
  (`inventory.json: addon_version`).
- **Recipes are his own** (0.4.0): a profession window opened from a link in chat, a guild list or an NPC crafter
  (`C_TradeSkillUI.IsTradeSkillLinked` / `IsTradeSkillGuild` / `IsNPCCrafting`), or for a profession the character
  doesn't have, writes nothing; recipes under a profession he doesn't have are dropped by the addon and by the ingest
  (an alt showed 78 Enchanting recipes from someone else's window, Dec 14).

The toolkit (`farming.yield_stats`) splits each activity into sessions at 5-minute gaps and measures, per activity and
zone, windows per 10 minutes, units a window, gold an hour at today's prices and each scarce material's drop rate,
with a 90% range from resampling sessions. The plan shows them beside the assumed values (`plan.json: farm.yields`)
and keeps ranking by the assumed ones: switching is an assumption change, so once an activity has 5 sessions and the
assumed value falls outside the measured range, the research update proposes it as a finding (`measured_yield`) for
you to accept or ignore.

## Dungeons and questing, from two addons you already run (0.9.0)
Two other addons keep exactly what "is a dungeon worth it?" needs, and their saved variables are globals the game
loads for every addon, so Goblin Ledger reads them at each loading screen and at logout and copies the numbers only.
Nothing in either addon changes, and nothing happens when one isn't installed.

| From | Copied to | Fields | Never copied |
|---|---|---|---|
| Dungeon Journal (`ForeverDungeonJournalCharacterDB.runLog.runs`) | `WowGoldDB.runs`, one row a run (the last 150 a character, this character's rows replaced each time) | `c, id, dg = dungeon, t = start, t1 = end, done, open, kills, kxp = kill XP, oxp = other XP inside, coin, iv = merchant value of your loot, away = seconds released or outside, deaths` | `party`, loot winners and rolls, `exportKey`, every other player's name |
| Dungeon Journal (`rpgQuests`) | `chars[...].dungeonQuests` | the ids of the dungeon quests it has seen you do | |
| RestedXP Guides (`RXPCTrackingData.profiles[<name> <realm>].levels`) | `chars[...].levelLog`, `levelLogAt` | per level: `s`, `f` = /played seconds at start and end, `ws`, `wf` = wall-clock start and end, `mob = {zone = XP}`, `quest = {zone = XP}` | `RXPCComms`, guids, realm data |

A loading screen (into or out of a dungeon) also takes an XP sample, so the 15-minute samples split cleanly at the
door. The coach's **Dungeons vs questing** section and the Discord card's line (`src/wowgold/sessions.py`) set them
side by side: the journal's runs (time from first pull to end, kill XP, coin plus merchant value) against questing
measured from the XP samples outside runs, and, until there are enough of those, RestedXP's questing-only levels.
RestedXP times a level in /played, AFK included, so its pace is shown as a floor and a "focused" figure (the best
quarter of those levels).

## The quest log and the rest of the character (0.11.0)
Three files, each read only and each bounded (a short list, read once a few seconds after its own event, never in a
loop): `QuestSync.lua`, `Traits.lua`, `Extras.lua`. `tests/test_addon_questsync.py` holds the list of every client
call they may make; a call that accepts, abandons, tracks, learns, commits, switches or asks the server for
anything is not on it. The calls were read from Forever's own interface code (Gethe/wow-ui-source, branch `forever`,
1.60.1 build 71619). **Nothing here has run in the real client yet** (Dec 25): `sheetApi` says, per reading, which
call answered or what was missing, so the first sync shows what worked.

| Reading (on `chars[...]`, each with its `...At`) | From | Fields |
|---|---|---|
| `questlog` | `C_QuestLog.GetInfo` over the log, `GetQuestObjectives`, `IsComplete`, `GetQuestTagInfo` | `n` quests, `max`, `q = {{i id, t title, l level, z zone header, k tag (Dungeon, Elite, Raid), g group size, f frequency, c = 1 ready to turn in, x = 1 failed, o = {{t text, h have, r required, d = 1 done}}}}` |
| `talents` (Forever has no `GetTalentInfo`) | the trait trees as the talent window reads them: `C_SpecializationInfo.GetCombatConfigIDForSpecGroup`, `C_Traits.GetConfigInfo`, `GetTreeNodes`, `GetNodeInfo`, `GetGroupDisplayInfoByTreeID` | the same `tabs`, `free`, `spent` as before for the active talent group, plus `g` (the active group) and `specs = {[group] = {tabs, free, spent, code = export string}}` |
| `perks` | the three Legacy trees (`Constants.LegacyConsts`), `C_Traits.GetConfigIDByTreeID` | `{[tree id] = {n, p = points spent in it, r = {[perk] = rank}}}` |
| `done` | `C_QuestLog.GetAllCompletedQuestIDs` | `n`, `ids` (sorted) |
| `where` | `GetRealZoneText`, `GetSubZoneText`, `C_Map.GetBestMapForUnit`, `GetBindLocation`, `IsResting` | `z, s, m, h = hearthstone inn, r = 1 resting` |
| `stats` | `UnitStat`, `GetSpellBonusHealing`, `GetSpellBonusDamage`, `GetSpellCritChance`, `GetManaRegen` | the five stats, `hp, mana, armor, heal, sp = {[school] = n}, crit, regen, regenCast, haste`: as worn and buffed at that moment |
| `lockouts` | `GetSavedInstanceInfo` (what the client already knows; never requested) | `{{n, d, raid, r = unix reset time, k, of}}` |
| `played` | the `TIME_PLAYED_MSG` event when something else asks (RestedXP at login, or `/played`) | `t` total seconds, `l` at this level |
| `guide` | RestedXP's `RXPCData` | `g` group, `n` guide name, `s` step |
| `flights` | RestedXP's `RXPCData.flightPaths` or Dungeon Journal's `flightPoints`, the longer list | flight point names |
| `WowGoldDB.flightTimes` (account) | Dungeon Journal's `ForeverDungeonJournalDB.flightTimes` | `{["from>to"] = seconds}` |

Never copied: Dungeon Journal's `party`, `runLogNames` and `exportKey`, RestedXP's `RXPCComms`, any other player's
name, guild, chat or macros. The quest log's events arrive in bursts (every kill that counts fires one), so a change
only marks the log and one reading follows 5 seconds later; a change still waiting at logout is read then.

The ingest (`src/wowgold/questlog.py`) cleans each reading into `ledger/inventory.json` with plain names
(`questlog.quests[].title`, `ready`, `objectives[].have/need`; `where.hearth`; `talents.specs[]`; `flight_times` on
the inventory), newest reading winning. **`wowgold quests [--char main|alt|name] [--json]`** prints it for a
session: the log by zone with what is ready to hand in, where he is, the guide step, talents, perks, lockouts, and
how old each reading is.

## PvP kills (0.16.0; waits on an in-game test)
**Owner, Dec 28**: "i want to track pvp kills". `Pvp.lua` writes `pvp` onto the character, read only:
- the client's own counters: honorable kills today and yesterday (with dishonorable kills), in all, and the highest
  rank ever held (`GetPVPSessionStats`, `GetPVPYesterdayStats`, `GetPVPLifetimeStats`);
- Forever's PvP rank and its points (the renown track 2800 that the character window's PvP tab reads) and Honor Points;
- `days`: honorable kills and his killing blows on players, day by day (120 days);
- `kills`: his last 300 killing blows on players from `PARTY_KILL`: time, class, race, zone, battleground or not. The
  other player's name is never written (the GUID lookup answers it; it is dropped).
Read after login, a few seconds after a kill or a rank change, and at logout. `/gl pvp` (or `/gl kills`) prints two
lines; `wowgold quests` prints a PvP line and the last week's days.
Unknown until his client answers: whether Forever fills the classic kill counters (if not, `sheetApi.pvp` says
"missing" and only the killing-blow log counts), and whether `PARTY_KILL` hides who is who in battlegrounds.

## The data file (`WowGold_Data.lua`, written by `site.addon_data`)
**Inert.** The file is one Lua long string of JSON:

```
-- Generated by wowgold ... Inert: a single string of JSON that Goblin Ledger decodes; nothing in it runs.
WowGoldDataRaw = [==[{"schema":1,...}]==]
```

The bracket level is one the payload never contains, so the string can't be closed early, and the addon decodes it
with its own small JSON reader (no `loadstring`; object keys that are whole numbers become numbers; nesting is capped).
`site.addon_file_is_inert(text)` checks the shape; the Mac sync should refuse anything else before installing it
(a regex: comment lines, then exactly `WowGoldDataRaw = [=*[...]=*]` with the closing bracket only at the end). An
older file (a Lua table in `WowGoldData`) still loads. The real 7,185-price file is 550 KB (was 826 KB) and decodes in
about 0.1 s at login.

Keys (all optional; copper ints; times in unix seconds; a deadline day is 12:00 UTC so it reads as the same day
everywhere; older files' 00:00 UTC days read the same):

| Key | Shape |
|---|---|
| `schema`, `generated`, `dataAsOf`, `src`, `want` | as before (want: item ids the client should name) |
| `prices[id]` | `{m = market, n = min, q = qty, s = sold a day, lo, md, hi, c = 24h change x1000}` |
| `forecasts[id]` | `{b = best median, d = day}` |
| `targets[id]` | `{t = target, d = day, k = kind, id}` |
| `inventory[id]` | `{total, where}` |
| `plan.headline`, `plan.minutes` | today's line |
| `plan.sell`, `plan.buy`, `plan.hold`, `plan.wild` | `{i, n, q, p (price / max), t (target), w (why)}`; zero-quantity rows are dropped |
| `plan.farm`, `plan.craft`, `plan.alerts` | as before |
| `plan.n10` | "Your next 10 minutes": `{m = minutes, steps = {{k = "ah"/"farm"/"craft"/"riding"/"wager"/"leveling"/"gold", t = title, d = detail, m = minutes, g = gold, items = {{i, n, q, p}}}}, riding = {g = goal, h = have, e = days to go, p = gold a day, e10/e50/e90 = P10/P50/P90 days to riding, lv = P50 days to level 40 (0 once there)}, lv = {l = synced level, t = target level, b = "YYYY-MM-DD" to reach it by, p = pace and n = needed, levels a day x100, e = days to the target at the pace, d = days left, o = 1 on track / 0 not, h = hours of play left and w = at this many hours a week (when the date is the hours he plays), x = XP an hour, m = 1 his own measured rate / 0 a guide's}, gd = {h = gold at sync, w = made this week (can be negative), p = per day, s = "YYYY-MM-DD" the week counts from}}`; the four outlook keys are integers and each is left out when unknown or later than a year; any key of `lv` and `gd` may be missing |
| `plan.wc` | War Chest `{b = budget, x = exposure, a = available, s = staked, p = paused {u = goal id, n = name, g = gold, s = "riding"}}` |
| `plan.goal` | reserve goal `{n = name, s = short name ("Riding (40)"), g = gold, pr = progress 0..1}` |
| `plan.oc` | odds check `{v = verdict ("too early", "honest so far", "too optimistic", "too cautious"), g = graded, n = needed, s = said, h = happened}` |
| `wagers` | `{id, k = kind, i, n, q, e = entry max, c = cost, t = target, by = day, f = floor, st = stop, ph = chance, pp = any profit, pd = doubles, pv = halves, pf = chance it's on offer at your price, pg = chance once bought, up = upside, dn = bad week, db = bad week once bought, ev = expected, r = risk, tr = trust 0-100, an = the price the card reads, sm = too small to stake, pu = numbers are per unit, evs = events, dc = "place"/"skip" decided anywhere, w = why, src = source}` |
| `scout` | pending findings `{id, t = title, s = summary}` |
| `arena` | `{season, murloc, top = {{n, d, f = steadiness, r = return}}, glad = {{id, n, d}}}` |
| `cons` | consumables kits (`consumables.addon`): `{k id, n name, c class, p per, w note, l = [{i, n, q carry (none: as needed), a from level, b to level, o optional, t tier 1-4, w note, u usual price}]}` |
| `vc` | item ids whose merchant price the addon asks the client for after login, most needed first (`site.addon_vendor_check`) |
| `done` | `{[target] = action or true}`: decisions the toolkit processed |
| `doneUids` | `{[uid] = true}`: lets the client forget its own processed decisions after a day |

## Testing it without the game
`tests/test_addon.py` runs every Lua file on Lua 5.1 (lupa) inside a mock of the client that records sizes, anchors,
visibility through the parent chain, text, colours, bars, sliders and scripts, emulates the Mainline templates the addon
uses (checked against Blizzard's FrameXML), and measures text (6 px a character, 5 in the small fonts). It clicks
buttons, tabs, the minimap coin and the settings, checks that no shown text is wider than its lines allow,
that long lists scroll by whole rows, that everything still builds with no templates at all, and the SavedVariables
round trip through the toolkit's parser and `ledger.ingest_sync`.

## What to check in a screenshot (view-only; you open the screens)
1. **Login** (right after the loading screen): at most two Goblin Ledger lines in chat, coin icons in the amounts, the
   level line first (the riding line when a riding goal is back). Nothing more on later loading screens.
2. **Minimap**: the gold coin sits on the minimap's edge (round border, no square box). Hovering it: the day-at-a-glance
   tooltip. Also in the addon compartment list.
3. **`/gl` (Quests)**: the window opens at the left (not over your character), with the round coin portrait, the
   "Goblin Ledger" title, six tabs along the bottom edge like the character sheet (the current one raised, counts in
   brackets), the bar with its text inside (blue "Level 44 / 60 · raid Jan 12" with no reserve goal, gold for a goal), the War Chest line and "data ..." in the header, the headline on
   one line under them, and a parchment page with dark text: section titles in brown with -/+ fold icons, item icons on
   the left, no line running under the Sort button or the buttons, no "..." anywhere, the scroll bar only when the page is
   longer than the window. The em dash for zero ("bad week —") renders as a dash, not a box.
4. **Wagers tab**: two lines per card, numbers first, the chance in colour, Place and Skip as red buttons on the right
   (or the paused line and "watching" when the War Chest waits for riding), the odds check line at the top.
5. **Drag the corner** to resize and the title to move: rows re-wrap; `/reload` and `/gl` come back in the same place.
6. **At the auction house**: the panel docks flush against the right edge of the auction house window, the same height,
   with the War Chest line, the goal bar (only when there is a reserve goal), sections with Search buttons, and Search all / Open ledger at the bottom.
   Click one Search: Auctionator's Shopping tab shows that item.
7. **Hover a row** (any page): the item's own tooltip, then our lines. **Shift-click** a row with the chat box open:
   the item link goes in.
8. **Settings** (gear or right-click the coin): Options > AddOns > Goblin Ledger with six check boxes and the scale
   buttons.
9. **`/gl debug`** then `/reload`: the report reaches the data branch for the toolkit to read.
