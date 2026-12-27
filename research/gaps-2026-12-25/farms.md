# farms: gold per hour at 60 for the priest, from checked parts (Dec 25, 2026)

Game: WoW: Forever. Grades: **measured** (his records / our house 114 rows), **sourced** (Blizzard post, Wowhead Forever
tooltip), **guide** (third party, unchecked), **unknown**. Raw material: `raw-farms/` (scripts `measure.py`,
`m3.py`, `m4.py`, `m6.py`, `build.py`; `01-blizzard-posts.md`, `02-guides.md`, `03-foreverdb-loot.json`,
`04-wowhead-tooltips.psv`).

**Limit of this work.** `www.wowhead.com/forever/npc=` pages returned 403 and then a "Human Verification" page to the
browser on Dec 25, so no NPC `drops` lists with count/outof were read. Used instead: the item tooltips on
`nether.wowhead.com` (Sell Price, binding, "Dropped by", "Drop Chance" as a percent with no sample count) and
foreverdb.net's dungeon pages ("dropped in N of M kills", players' addon counts in Forever; third party, so guide grade).
Trash-mob loot tables were not read at all.

## 1. Corrections to what we held

| # | Claim as held | Answer | Grade | Source | Correction |
|---|---|---|---|---|---|
| 1 | "cap 5 dungeon entries an hour (Nov 20 hotfix; per character or account unclear)"; income60.yaml L74 "Forever caps instances at 5 an hour (Nov 20 hotfix, A)" | Blizzard's text, section "November 20, 2026" (posted Nov 21 00:18 UTC): "Players can now reset and enter each dungeon a maximum of 5 times per hour (was 10)." It says **each dungeon**. No post says per character, account or realm. No daily cap appears in any of the 29 hotfix posts (Nov 6 to Dec 19). Guides read it as 5 in total ("at most 5 dungeons per hour in total", conquestcapped, guide). | text sourced; scope **unknown** | https://us.forums.blizzard.com/en/wow/t/wow-forever-hotfixes-december-18-2026/2403040/14 | Quote the line; stop writing "5 instances an hour" as settled. Whether a second dungeon has its own 5, and whether an alt shares the count, is unknown. |
| 2 | "Dec 9: dungeon crafting materials sell for 80% less" (income60.yaml L74-75, study L60) | No Blizzard post says this (hotfix thread and all 180 Blizzard-tracker posts since Oct 29 searched). The source blog says it was "discovered through the latest hotfix data" (datamined). It covers six boss materials only (Golem Heart, Maker's Spark, Essence of Anarchy, Bottled Screams, Undeath Engine, Lich's Index Finger), 2g50s to 50s. Golem Heart sells for 50s now. | now-price sourced; "was 2g50s" and the date guide | Wowhead Forever tooltip item 273127 "Sell Price: 50" silver; `static/items.jsonl` 273127 sell 5000 (API, Dec 22); instant-carry.com blog | Reword: "six endgame boss materials vendor for 50s (sourced); a blog reports they were 2g50s before about Dec 9 (datamined, no Blizzard post)". It is not a general nerf of dungeon vendor loot: boss blues still vendor for 0.5g to 5.6g (tooltips below). |
| 3 | "ZF boss vendor ~12g a run (conquestcapped table)"; "ZF Shadow 38g/h est., 65 reported" | 7 bosses of the fast route: **11.3g of blue items a run at vendor**, from Wowhead Forever tooltips (drop % x Sell Price; Zum'rah's three from foreverdb counts 20/51, 18/51, 13/51). Greens and recipes on those bosses add about 1.7g (foreverdb counts, n 45-53 kills a boss). All boss blues are Bind on Pickup. ZF bosses in Forever drop new items (ids 2746xx) beside the old ones. | sourced (percent, no counts) + guide counts | `04-wowhead-tooltips.psv`, `03-foreverdb-loot.json`, `build.py` | The 12g a run is confirmed to within 1g from primary tooltips. The g/h still rests on runs an hour, which nobody measured for him (section 4). |
| 4 | "Maraudon Shadow 35-45g/h calculated" (income60.yaml L161 `[20, 35, 45]`, C) | Rotgrip 1.99g + Gizlock 2.44g + Princess 3.32g = **7.75g of blues a run at vendor** (tooltips), +0.4g recipes/greens (foreverdb, n 9-15); Landslide +1.63g. The guide's 9g a run needs coins and extras we could not check. **He owns the Scepter of Celebras** (item 17191 in his bank; quest 7046 turned in Dec 23). | sourced + measured (Scepter) | tooltips; `ledger/inventory.json`, `ledger/quests` | income60.yaml L161: `[20, 35, 45]` -> `[23, 33, 45]` (3, 4, 5 runs an hour x 7.75 / 8.2 / 9.0g); comment: parts sourced, runs an hour assumed. |
| 5 | "DME Shadow ~45-90g/h reported" | Zevrim 1.93g + Hydrospawn 2.49g + Lethtendris 2.92g + Pimgib 0.60g = **7.9g a run at vendor, 8.5g when the pieces under 1.95g are disenchanted** (Large Brilliant Shard nets 1.95g on 114, 98 sure sales a day). Essence of Water nets 3.78g (34 sure sales a day), drop rate 14% (guide) or 3 of 8 (foreverdb): +0.5 to 1.4g. The guide's 15g a run and its 60-80g/h rest on books, the Ace of Elementals and trash, whose drop rates we have from no source. | blues sourced; rest unknown | tooltips; `daily/114` Dec 18-24 | Hold DME at 21-33g/h from checked parts; label 45-90 "guide, unchecked". |
| 6 | Books priced from a guide (Holy Bologna ~20g, Harnessing Shadows ~33g, Nostro's ~290g; "PvP realm prices") | On house 114, Dec 18-24 medians of the daily low: Holy Bologna 42.5g, Harnessing Shadows 84.5g, Codex of Defense 49g, The Emerald Dream 27g, Nostro's 460g, Ace of Elementals 47g. **Sure sales a day: 0 for every one**; listings gone a day (upper bound): 5 to 12. | measured | `daily/114/2026-12.csv`, 7 days | A book is worth its price only as a one-off sale; never multiply it by a drop rate into an hourly rate above about one sale a day. |
| 7 | income60.yaml L13 "Nothing here is measured from his own play yet" | Stale. Section 2 below. | measured | | Edit the comment (section 6). |
| 8 | Dec 7/8 hotfix | "Bind-on-Pickup rewards from encounters are now restricted to players that were present when the boss was defeated. This includes the Tribute chest at the end of Dire Maul." So selling boss BoP loot to a buyer who walks in after the kill is closed. | sourced | hotfix thread post 20 | Drop any "sell the Blackstone Ring to a buyer" idea unless the buyer is in the room at the kill. |
| 9 | "a farm may get nerfed" (general) | Blizzard, Nov 17: "When a single location proves so lucrative that it overshadows all other sources, we generally adjust it". Accounts that farmed one bugged pack in Blackmaw Hold were economy-locked, had the gold removed, and "significant abusers" suspended. No hotfix names ZF graveyard, DM tribute/Cho'Rush, lashers, Maraudon or Stratholme as a farm. Nothing on duo play or boosting. | sourced | https://us.forums.blizzard.com/en/wow/t/actions-for-blackmaw-hold-abuse-november-17/2419757/1 | Boss-loot vendoring is ordinary play; a route that uses a bug (wall jumps are a grey area, unknown) should be flagged to him as his call. |

Other Blizzard lines that touch income (all sourced, hotfix thread 2403040): Nov 10 "Most quests level 48 and higher now
additionally reward gold" (and no XP-to-gold at 60); Nov 11 vendor price of "some crafted armor items" reduced; Nov 13
(under The Drowned City) non-boss enemies respawn after 2 hours (was 1); Dec 8 Craftsman's Writs one-time; Dec 11 Damaged
Undermine Supply Crate yields raised; Dec 15 Shaper's Terrace bosses drop Tarnished Undermine Reals; Dec 19 letter: changes
of this size "will not be the norm going forward".

## 2. Measured: what his own play has paid (priest, levels 38-53; groups; not farming)

Files: `ledger/runs` (Dungeon Journal copy), `ledger/loot` (Dec 16-25, 1,022 rows), `ledger/quests`,
`ledger/accountant_days.json` (Dec 14-25), prices `daily/114` on the market day, vendor `static/vendor_sell_client.json`.

**Dungeon runs, his share** (Dungeon Journal: coin + merchant value of what he took; clock runs first pull to end, no
forming or travel; repairs not taken off):

| run | level | minutes | kills | coin | merchant value | per run-hour |
|---|---|---|---|---|---|---|
| Razorfen Downs Dec 2 | about 38 | 49 | 192 | 1.17g | 2.87g | 4.99g |
| Drowned City Dec 4 | about 40 | 82 | 223 | 1.69g | 1.74g | 2.50g |
| Drowned City Dec 6 | about 41 | 87 | 264 | 2.93g | 4.01g | 4.78g |
| Krol'dok Stronghold Dec 10 | about 44 | 111 | 186 | 0.90g | 4.09g | 2.69g |
| Zul'Farrak Dec 20 | 47 | 63 | 340 | 2.28g | 5.47g | 7.34g |
| Zul'Farrak Dec 20 | 48 | 56 | 282 | 2.01g | 3.15g | 5.55g |
| Maraudon Dec 23 | 50 | 99 | 306 | 1.53g | 11.88g | 8.16g |
| Alcaz Prison Dec 24 | 51 | 29 | 79 | 3.92g | 3.47g | 15.39g |

n = 8 runs, 9.6 run-hours: **6.0g a run (median; 3.4 to 13.4), 5.3g a run-hour (median; 2.5 to 15.4; pooled 5.5)**. The four
runs at 47-51: 8.2g a run-hour pooled. These are group runs with greed rolls at levels below 60; they say nothing about a
solo boss farm.

**What dropped on the corpses he opened** (loot log, the four runs at 47-51, repeat openings of one corpse removed): 24 to
67 corpses a run of 79 to 340 kills; vendor value 8.8g to 20.0g a run, at the better of auction (after the cut) and vendor
9.9g to 22.2g; pooled 14.0g a run-hour at vendor, 15.4g at best price. This is part of the party's loot (most corpses were
opened by others), so it is a floor on what the whole party's run dropped and a ceiling on nothing. One full check of the
boss math: on Dec 20 the seven ZF boss corpses he opened held blues worth 12.5g at vendor (model: 1.0 to 2.4g a boss).

**Questing at 48-53** (loot rows and quest turn-ins outside runs, joined into stretches with gaps under 10 minutes, 20
minutes or longer): n = 12 stretches, 12.2 active hours, Dec 20-25, Tanaris, Hinterlands, Azshara, Searing Gorge, Felwood.

| per active hour | pooled | median | quartiles | range |
|---|---|---|---|---|
| quest gold | 4.47g | 3.42g | 2.56 - 8.68 | 0 - 30.6 |
| coin from corpses | 0.65g | 0.66g | 0.33 - 0.96 | 0 - 2.2 |
| loot at vendor | 3.17g | 3.18g | 1.20 - 5.70 | 0.6 - 9.4 |
| loot at auction-or-vendor | 4.24g | 4.71g | 2.13 - 6.57 | 0.9 - 11.6 |
| **quest gold + coin + loot at vendor** | **8.29g** | 8.07g | 6.14 - 16.55 | 3.1 - 31.6 |
| kills | 39 an hour | | | |

Per hour **logged in** (Accountant, 12 days, 42.0 hours outside runs, AFK included): quest gold 1.70g, coin 0.47g, loot
from the log at vendor 1.02g: about **3.2g an online hour**. Accountant's merchant line (3.09g an hour) is not used: it
holds the Tailoring crafts he sold on Dec 23 (69g that day). Two stretches include skinning (dropped Dec 23).

What this covers: a level 47-53 priest questing and healing groups. Nothing at 60, nothing solo in a dungeon, no farm.

## 3. Built rates for the solo farms (Shadow, level 60)

Price rule: every boss blue here is Bind on Pickup, so its value is the vendor price from the Wowhead Forever tooltip, or
the shard when that nets more on 114 (Large Brilliant Shard 1.95g, 98 sure sales a day; Small Brilliant 0.71g; Large
Radiant 0.95g: so only Dire Maul's cheap pieces are worth disenchanting, and which shard a 47-54 blue gives in Forever is
itself unchecked). No auction value is counted above a day's sure sales.

| farm | per run from checked parts | what is assumed | low / mid / high an hour |
|---|---|---|---|
| **Zul'Farrak, 7 bosses** (Antu'sul 1.65g, Theka 0.96g, Zum'rah 1.62g, Ruuzlu 1.68g, Ukorz 2.44g, Velratha 1.23g, Gahz'rilla 1.55g) | 11.3g blues (sourced) + 1.7g greens and recipes (foreverdb counts) = 13.0g. Stairs event adds Bly 1.50g, Nekrum 1.07g, Sezz'ziz 1.58g. | Run time 9-12 min is a guide's figure for "every class"; Theka turns immune to Shadow (guide: finish with Smite or a wand); the route uses a wall jump onto the Chief's terrace; Gahz'rilla needs the Mallet of Zul'Farrak, which is not in his bags or bank (measured) : without it 9.7g + 1.5g. Boss coin not counted (unknown). | **34** (3 runs, blues only) / **52** (4 runs x 13.0) / **65** (5 runs x 13.0, the cap) |
| **Maraudon, 3 bosses by Scepter** (he has it) | 7.75g blues (sourced) + 0.4g; Landslide +1.8g | 10-12 min a run (guide); reset needs a walk out or a second character as party leader (guide) | **23** (3 x 7.75) / **33** (4 x 8.2) / **45** (5 x 9.0) |
| **Dire Maul East, 3 bosses + Pimgib** | 8.5g (blues at vendor or shard) + 0.5g Essence of Water (14%, guide) = 9.0g | 15-20 min a run (guide); pre-raid gear; books, Ace of Elementals, Felcloth and trash not counted (rates unknown) | **21** (2.5 x 8.5) / **33** (3.5 x 9.5) / **60** (4 x 15g, the guide's run total, unchecked) |

Reading: the vendor value of a run is now a checked number for all three. The hourly figure is that number times runs an
hour, and runs an hour for *this* priest in *his* gear is unmeasured. If "each dungeon" means what it says, alternating ZF
and Maraudon would lift the cap; unknown.
Dec 27 recheck (`gold60-recheck-2026-12-27.md` section 1): the only player reports say the cap is per account and shared by
all dungeons; plan it that way (alternating does not lift it) until his test says otherwise.

**Duo sketch** (he heals or plays Shadow beside a partner). Sourced: the same boss tables, and the Dec 8 rule that BoP loot
needs you present. Measured: in two ZF full clears his coin share was 2.0g and 2.3g and the corpses he opened held
10.4g and 16.7g at vendor. Assumed: party of five in those runs (the journal's party list is not copied), so about 10g of
coin a full clear; a duo at 60 clears all ten bosses in about 30 minutes. Then a full ZF clear is roughly 15.5g blues +
2.2g greens/recipes + 10g coin + trash items (4g or more) = about 32g, two clears an hour, split in two: **about 30g an
hour each**, below the solo boss route's mid. A duo pays when it opens dungeons a Shadow priest cannot solo (Stratholme
for Righteous Orbs: vendor 2g sourced, 2.85g net on 114, 16 sure sales a day; Scholomance; Blackrock Depths) and nobody
has checked rates for those. Unknown.

**Five-man run at 60 with disenchanting.** Sourced or measured parts: a 56-60 green disenchants to 1.36g at Dec 18-24
prices (Forever counts of 342 disenchants x 114 prices: Illusion Dust 0.16g, Greater Eternal Essence 3.03g, Large
Brilliant Shard 1.95g net); a 56-65 blue to one Large Brilliant Shard, 1.95g (table is Classic's, unchecked in Forever);
Righteous Orb 2.85g; Essence of Undeath 0.28g (vendor 10s); Golem Heart 0.52g; his share at 38-51 was 6.0g a run before
repairs (n = 8). Assumed: how many greens and blues he wins a run at 60, coin a run at 60, run length (85 minutes mid).
The file's 6.6g a run is in line with what he already gets at 47-51 and is still not a level 60 measurement.

## 4. Unknown until he measures one hour, and how to measure it

Unknown: his runs an hour and deaths on each route; boss coin; trash loot when soloing; whether the cap is per dungeon;
whether an alt on the same account can reset; DME book and Ace of Elementals rates; which shard a 47-54 blue gives.

**The one-hour test (at 60, Shadow; pick Maraudon first: he has the Scepter and the guide calls it the safest).**
1. Empty bags, repair, note the time. Run the bosses, reset, repeat for 60 minutes of clock time including resets, deaths
   and the walk. Loot every corpse he kills. Do not sell anything until the hour ends.
2. At the end type `/gl loot` (sorts the gear in bags into disenchant / auction / vendor with totals), then sell or
   disenchant as it says and repair.
3. What the sync then shows without him writing anything down: `ledger/runs` one row a run (start, end, kills, deaths,
   coin, merchant value); `ledger/loot` one row a corpse with the boss's NPC id and coin, so each boss kill counts even
   when the blue is missing (drop rates start to become ours: 5 runs = 15 boss kills); `ledger/money` the merchant and
   repair lines; Accountant's LOOT, MERCH and REPAIRS for that hour. Gold an hour = (coin + merchant sales + shards at
   114 prices - repairs) / clock hours. Five hours of this (25 runs) would put the boss drop rates within about +-10
   points and the hourly rate within about +-15%.
4. Same hour once for ZF (needs the Mallet for Gahz'rilla) and once for DME before any of the three goes into a plan as
   more than "sourced parts, assumed speed".

## 5. Only the owner can check (each under a minute)
- After a fifth reset inside an hour, what the game says on the sixth try, and whether a *different* dungeon still lets
  him in (settles "each dungeon").
- Does he own the Mallet of Zul'Farrak (not in bags or bank at the last sync)?
- Hover one Maraudon or ZF boss blue in his bags with Goblin Ledger on: does the "GL Disenchant" line name a Small
  Brilliant or a Large Radiant Shard? (Then disenchant one and see.)
- Party size of the Dec 20 ZF runs (five?), for the coin estimate.
- In Dungeon Journal's run list: does it show a run's coin for the whole party or his share?

## 6. `config/income60.yaml`, line by line: D grades and Classic tables

| line | now | evidence | proposed edit |
|---|---|---|---|
| 9-10 | "Nothing here is measured from his own play yet" | 8 runs and 12 questing stretches measured at 38-53 | -> "Measured so far, below 60 only: 8 dungeon runs at 38-51 (6.0g a run his share) and 12 questing stretches at 48-53 (8.3g an active hour); research/gaps-2026-12-25/farms.md. Nothing at 60 yet" |
| 25-26 | baskets "on the Classic table (assumed on Forever ...)" | green_56_60 already uses Forever counts; only blue_56_65 is Classic | -> "green_56_60 is Forever's observed odds; blue_56_65 is Classic's table, unchecked in Forever" |
| 36-38 | blue_56_65: Large Brilliant Shard 0.995, Nexus 0.005 | no Forever source read | keep; mark `# D: Classic table, no Forever count` |
| 50 | minutes [105, 85, 65], C | his 47-51 runs: 63, 56, 99, 29 min before forming (n = 4); foreverdb medians: ZF 48 min (20 group runs), Maraudon 99 min (5) (guide) | keep; add those figures to the comment |
| 55 | gold [1.5, 3.0, 5.0], D | his share at 38-51 was 3.4 / 6.0 / 13.4g a run (coin 0.9-3.9g, merchant value 1.7-11.9g), but that merchant value includes greens and blues the baskets below count again | keep the numbers; comment -> "D at 60. Measured below 60: coin alone 0.9 / 1.85 / 3.9g a run (n = 8), so the mid is not high" |
| 56 | costs [1.0, 0.7, 0.4], D | Accountant REPAIRS on the three run days (Dec 19, 20, 23; four runs plus questing the same days): 0, 1.09g, 1.20g | keep, still D: the log cannot split a run's repair from the day's questing |
| 58-60 | Runecloth, Righteous Orb, Essence of Undeath shares, no grade | Righteous Orb vendor 2g confirmed (tooltip 12811); no drop counts read | mark D |
| 62-63 | greens 0.7, blues 0.8 a run | unmeasured at 60 | keep D/C as is |
| 66 | lottery [0, 1, 3], D | books and patterns show 0 sure sales a day on 114 | keep; add "0 sure sales a day for every DM book, Dec 18-24" |
| 72-76 | note: "caps instances at 5 an hour (Nov 20 hotfix, A)... sell to a vendor for 80% less since Dec 9 (Golem Heart 2.5g to 50s, C)" | rows 1 and 2 above | -> "Blizzard, Nov 20: 'reset and enter each dungeon a maximum of 5 times per hour (was 10)' (A for the text; per dungeon, character or account is unknown). Six endgame boss materials (Golem Heart and five more) vendor for 50s (Wowhead tooltip, B); that they were 2g50s until about Dec 9 is a blog's datamining, no Blizzard post (C)." |
| 83 | in_demand gold [13, 19, 25], C | nothing new | keep |
| 120 | raid gold [1, 2, 4], D | nothing new | keep D |
| 130-131 | quests60 pool_hours [8, 15, 25] D; gold_per_hour [5, 9, 14] D | measured at 48-53: 8.3g an active hour pooled, quartiles 6.1-16.6 (n = 12, 12.2 h): quest gold 4.5 + coin 0.65 + loot at vendor 3.2. Per logged-in hour about 3.2g | gold_per_hour -> `[6, 8, 14]`, grade C, comment "his own 48-53 stretches, active time; 3.2g per logged-in hour; level 55-60 quests unmeasured". `grade: D` -> `grade: C` |
| 140 | enchant_services [0, 2, 6], D | nothing | keep D |
| 149 | open_world [5, 9, 14], C, "halved for a Holy priest" | he has Shadow on dual spec since Dec 24; his questing kills pay 3.8g an hour in coin and vendor loot at 39 kills an hour (48-53, not farming) | keep numbers; drop "halved for a Holy priest's kill speed" or say "Shadow since Dec 24, kill speed at 60 unmeasured" |
| 155-165 | maraudon [20, 35, 45], C, "9g a run, 5 runs an hour" | row 4 | gold -> `[23, 33, 45]`; comment "7.75g of boss blues a run at vendor (Wowhead Forever tooltips: drop % x Sell Price, B), +0.4g recipes (foreverdb counts, C); 3 / 4 / 5 runs an hour assumed; he holds the Scepter of Celebras (bank, Dec 23)"; add source https://conquestcapped.com/guides/wow-forever/maraudon-solo-farm/ |
| new | (no ZF source) | row 3 | add `id: zul_farrak`, kind hourly, fun false, gold `[34, 52, 65]`, grade C: "11.3g of boss blues a run at vendor (tooltips, B) + 1.7g greens/recipes (foreverdb, C); 3 / 4 / 5 runs assumed; needs the Mallet for Gahz'rilla (not in his bags)" |
| new | (no DME source) | row 5 | add `id: dire_maul_east`, gold `[21, 33, 60]`, grade C: "8.5g a run from boss blues (tooltips; Large Brilliant Shard 1.95g net on 114); high is the guide's 15g run, unchecked" |
| 211 | dungeon_zones | his log names the zone "Zul'Farrak", "Maraudon", "Alcaz Prison" as written | no change |

Also `research/studies/2026-12-14-income-at-60.md` L58-61: same two rewordings as L72-76 (cap text; the 80% claim).
`docs/FOREVER-SYSTEMS.md` L51 "reset cap 5 an hour": add "(Blizzard: 'each dungeon ... 5 times per hour'; scope unchecked)".
