# gear: can gear and weapon listings be tracked? (Dec 25, 2026)

**Short answer.** They already are. A market day on house 114 lists about 7,650 items and about 4,950 of them are gear
or weapons; every one has a daily row for all 28 days since Nov 27, and his Auctionator scan holds them per random
suffix on the 22 December days he scanned. What was missing is a command that reads them. It is written
(`src/wowgold/gearsearch.py`, applied with this pass). "Not in our scans, search in game" was wrong for fixed-stat gear
and half wrong for suffix gear.

Grades: **measured** = from our files (file, dates, n given); **sourced** = Forever primary source; **unknown** = says
what settles it. Scripts and outputs: `raw-gear/`.

## 1. Gaps, one row each

| # | Claim as we held it | Answer | Grade | Source | Correction |
|---|---|---|---|---|---|
| 1 | Gear outside the ~1,470 tracked items is "not in our scans" (advice to the owner; `docs/DATA.md:59-60` says the tracked list is "~1,200 items") | `daily/114/2026-12.csv` holds **every** listed item per market day: 7,623-7,681 items a day on Dec 18-24, of which 4,942-4,988 are gear or weapons (4,022-4,063 green or better). 5,092 distinct gear items were listed in the 7 days; 278 of them are tracked hourly. The tracked list is 1,438 (cap 1,500), 281 of them gear | measured | `daily/114/2026-12.csv` joined to `static/items.jsonl` (13,916 ids, 5,187 classified as gear); `state/tracked.json`; `raw-gear/measure-output.txt` | Stop saying gear is not collected. `docs/DATA.md:60`: "~1,200 items" -> "1,438 on Dec 25, cap 1,500". Add the paragraph the patch adds under the daily section |
| 2 | What the daily row holds and how fresh it is | Columns `day, item, obs, min_low, mkt_avg, mkt_last, p50_avg, qty_avg, qty_max, n_avg, sold_lo, sold_hi, new_qty, min_med, d25_avg, hours_covered, sold_sure`. One row per item per market day, written when the day closes at 10:00 UTC (the Dec 24 archive was uploaded 10:08 UTC Dec 25 = 3:08 am Phoenix). So the newest daily price is 0 to 24 hours old at the close and up to 48 hours old just before the next one. Gear sales: `sold_lo` > 0 on 71% of gear rows, median `sold_lo` 2 and `sold_hi` 32 a day, `sold_sure` 0 on all of them (it only counts commodity fills) | measured | same file, 34,733 gear rows Dec 18-24; release asset timestamps | Advice gives the day with every gear price. Treat gear `sold_hi` as an upper bound only |
| 3 | Do the release archives hold hourly rows of every item? | Yes. `archive-2026-12` has 168 assets (7 houses x 24 days). `h114_2026-12-24.csv.gz` (3.7 MB) downloaded and read: 179,013 rows, 24 snapshots, 7,674 items, the full hourly schema. Kept 30 days. `raw-2026-12/raw114_2026-12-24.csv.gz`: 267,876 auctions of the day's first snapshot, columns `id,item,qty,unit,tl,kind,ts`: **no suffix column**. `gh release download` is refused in a session (GraphQL); `gh api -H "Accept: application/octet-stream" repos/poetac/wowgold/releases/assets/<id>` works | measured | downloaded to a scratch folder | A session can read any gear item hour by hour for the last 30 days from the archive; say so in `docs/DATA.md` "Release assets" (the download command) |
| 4 | His Auctionator scan: "~7,500 items a day" | 7,262-7,608 items on full scan days, 4,674-4,925 of them gear. He scanned on 22 of the 25 December days (not Dec 4, 10, 11; Dec 17 was a partial look, 139 items). Last scan Dec 25 20:31 UTC, uploaded 21:37 UTC. Same-day agreement with our own rows on gear: median difference 0.6%, 91% within 25% (n 20,350 item-days, Dec 16-24) | measured | `backfill/auctionator/pve-horde/*.csv`, `state/auctionator.json`, release `sync-auctionator` | On a day he has scanned, his scan is the freshest all-items price we hold (hours old, not a day) |
| 5 | Random suffixes: "Blizzard's API and Auctionator key differently" | **Our files cannot tell "of the Monkey" from "of the Whale"**: `snapshot._item_id` keeps only `item.id`, so hourly, daily, archive and raw rows are per base item. **Auctionator can**: its price database keys a suffix piece `gr:<item>:<n>` and also keeps a plain key. The Dec 25 upload holds 60,238 keys: 7,907 plain, 52,331 `gr:` over 1,621 base items and 52 values of `<n>`; 22,500-34,800 suffix rows on a full scan day. Our import folds them into the base item (`auctionator.item_id_from_key`) | measured | `Auctionator-acct-<alias>.lua` (release asset) decoded with `wowgold.auctionator`; `raw-gear/suffix-output.txt` | `src/wowgold/auctionator.py:10`: the docstring calls the third part `<ilvl>`; it is a suffix index. `:182` comment "gear item levels" -> "gear suffixes" |
| 6 | What `<n>` means | An index of the suffix **name**. From his own posts matched to his mail: 4 = of the Owl, 6 = of the Whale, 11 = of the Wolf, 16 = of Stamina, 17 = of Strength, 38 = of the Defender (one pairing each), 30 = of the Sorcerer (an older key of the same item spells the name). The other 45 are **unknown**, "of the Monkey" among them (by which armor types carry each index it is one of 7, 8, 9, 10, 12, 13: an inference, not a reading) | measured for 7, unknown for 45 | `AUCTIONATOR_POSTING_HISTORY` keys x `WowGold.lua` mail names; `raw-gear/sig-output.txt` | See "only the owner can check" 1 |
| 7 | How Forever builds a suffix | Not Classic's tables: `ItemRandomSuffix` and `ItemRandomProperties` do not exist in Forever's client build 1.60.1.71619. A suffix is an **item bonus list** (`ItemBonus`: 345 named lists; "of the Monkey" = Agility + Stamina, six lists with different shares). New names Classic never had: of the Sorcerer, Elder, Channeler, Physician, Prophet, Hierophant, Bandit, Beast, Champion, Defender, Knight | sourced | wago.tools `ItemBonus`, `ItemNameDescription`, build 1.60.1.71619; `raw-gear/client-tables-and-tooltips.md` | Add a row to `docs/FOREVER-SYSTEMS.md`: suffixes are bonus lists; 11 three-stat suffixes are new |
| 8 | Does Blizzard's auction API carry the suffix? | **Unknown.** `docs/API_NOTES.md:14` records the shape as `{id, item{id}, quantity, unit_price, time_left}` from community probing; no raw payload is kept anywhere. Since suffixes are bonus lists, the item object may carry `bonus_lists` as retail's does | unknown | - | Settle it with the `probe` workflow: print the set of keys of `auctions[0]` and of its `item` for house 114 (about 5 lines in `probe.py`; needs the owner's API secrets, so Actions only) |
| 9 | Can Nightscape Headband (8176) be priced today? | Yes, and it is even on the tracked list (hourly rows). Fixed stats: +12 Agility, +11 Stamina, leather head, requires 36. Daily `min_med` Dec 18-24: 38s 59c, 39s 4c, 40s 25c, 40s 18c, 42s, 40s 42c, 41s 30c; 156-253 units within 25% of the lowest; his scan Dec 25: 40s, 235 listed | measured (price), sourced (stats: Wowhead Forever tooltip item 8176) | `daily/114/2026-12.csv`, `backfill/.../2026-12-25.csv` | - |
| 10 | Can a suffix weapon be priced? | Per base item yes, per suffix only from his scan. Knightly Longsword (864), Murphstar (1207), Giant Club (15226): our daily row is one price a day (97s, 98s 88c, 87s 49c on Dec 24), which is the **vendor sell price** (97s 16c, 98s 92c, 87s 55c). Auctionator lists 30-35 suffixes of each a day: most sit on that floor, some at 1.5 to 10 times it (tables in `raw-gear/suffix-output.txt`) | measured | daily rows, Auctionator db, `static/items.jsonl` `sell` | The base price is a floor, not the price of the suffix you want |
| 11 | How far is "cheapest of any suffix" from a given suffix? | On item-days with 3+ suffixes listed (n 12,801, Dec 18-25): median 18 suffixes listed; the median suffix costs 1.56x the cheapest, the dearest 9.1x (90th percentile 30x). The plain key equals the cheapest suffix on 93.5% of 27,524 item-days. One suffix's lowest price moves a median 19% day to day (55% within 25%; n 152,587), and a given suffix is listed on a median 5 of 8 scan days | measured | `raw-gear/suffix-output.txt` | Suffix prices need the same-day scan; yesterday's is a rough guide only |
| 12 | Is yesterday's gear price a usable guide (base item)? | Yes for most. Green-or-better gear requiring 30-60, all December day pairs (n 57,988): `min_med` moves a median 5.3% (62% within 10%, 80% within 25%, 3.0% more than double); `min_low` 4.6% (68% / 86% / 1.7%). 99% of pieces listed one day are listed the next. Pieces with under 3 units near the lowest: median 10.9%, 70% within 25% | measured | `daily/114/2026-12.csv` | Quote yesterday's price with "within 25% four times in five"; say less for thin pieces |
| 13 | How much of the gear market is at the vendor floor? | Green gear requiring 30+ on Dec 24 (n 1,958): median price 1.44x vendor sell; 17% at or under 1.05x, 5% under vendor. Blues (n 457): median 8.3x | measured | daily row x `sell` | Cheap greens are near-free: the cost is finding the right stats, not gold |
| 14 | Backfill units of suffix pieces | A bug: `auctionator.daily_rows` adds the plain key's units to the suffix keys' units. Dec 24: backfill `qty` is 2.20x our `qty_max` on 1,618 suffix bases and 0.90x on 5,990 other items | measured | `backfill/.../2026-12-24.csv` vs `daily/114/2026-12.csv` | `src/wowgold/auctionator.py:176-186`: when an item has a plain key, take quantity from it and skip the `gr:` keys' quantities (prices: keep the minimum). Affects only `qty` of backfill days |
| 15 | Item stats | Not in `static/items.jsonl` (no stat fields) and not as amounts in the client table either: `ItemSparse` has which stats and their budget share (`StatModifier_bonusStat_N`, `StatPercentEditor_N`); amounts come from item level, and "Equip:" lines are spells. Wowhead's Forever tooltips give the finished numbers (409 read for section 4, no failures) | sourced | wago.tools `ItemSparse` header; nether.wowhead.com tooltips | To add stats: a `static/item_stats.jsonl` filled from tooltips (the container cannot reach Wowhead or wago.tools; the browser and Actions can), or by the addon from `GetItemStats` in game (addon change: proposal only) |

## 2. Coverage, house 114, Dec 18-24 (green or better; distinct items listed per day)

All measured from `daily/114/2026-12.csv`. Every cell's items have a median 28 days of daily history (all there is)
and were listed on a median 7 of the 7 days. Median price = median over items of their median `min_med`.

| Bracket (required level) | Items a day | Median price |
|---|---|---|
| 30-39 | 757 | 64s |
| 40-49 | 912 | 1g 17s |
| 50-60 | 920 | 3g |

Armor, items a day / median price:

| Type | 30-39 | 40-49 | 50-60 |
|---|---|---|---|
| Cloth | 232 / 44s | 220 / 1g 10s | 228 / 2g 50s |
| Leather | 167 / 55s | 142 / 1g 11s | 181 / 2g 60s |
| Mail | 157 / 69s | 145 / 1g 26s | 159 / 2g 75s |
| Plate | none | 204 / 1g | 142 / 2g 70s |
| Rings, necks, trinkets, off-hands | 52 / 65s | 55 / 1g 16s | 68 / 3g 2s |
| Shields | 26 / 76s | 29 / 1g 76s | 32 / 3g 66s |

Each armor slot of each type has 15 to 35 items a day in every bracket (cloaks 42-51); the slot table is in
`raw-gear/measure-output.txt`.

Weapons, items a day (30-39 / 40-49 / 50-60) and median price: swords 28 / 21 / 23 (2g 14s, 4g, 8g 82s); maces
23 / 23 / 17 (1g 82s, 4g 25s, 23g); axes 19 / 17 / 16 (3g, 5g, 10g); daggers 13 / 12 / 10 (1g 83s, 7g 30s, 9g);
staves 8 / 12 / 6 (3g 23s, 7g 38s, 29g 75s); wands 8 / 8 / 10 (3g, 2g 85s, 6g 9s); bows 7 / 9 / 6; guns 7 / 6 / 6;
polearms 7 / 4 / 3; crossbows, fist weapons, thrown 1-2 each.

Of the 2,641 green-or-better pieces requiring 30-60 listed that week, 1,106 are random-suffix bases (1,015 armor, 91
weapons) and 1,535 have fixed stats.

## 3. Design and cost

**(a) `wowgold gear-search`: recommended, written.** Reads the daily all-items file, his scans and the item table.
No new data, no collection change, no addon change. `--slot`, `--type`, `--kind`, `--min-level`, `--max-level`,
`--quality`, `--name`, `--max-price`, `--sort level|price|discount`, `--house`, `--json`. Each row: newest price and
its day (his scan when newer than the last closed market day), the median of the 7 market days before, days listed,
units, cheap / dear (0.80 / 1.25 of usual, the constants `gear.py` uses). The footer says prices change hourly, that
a suffix piece is priced at its cheapest suffix, and that stats are not in the table.
The patch (applied Dec 26; 5 files: new `src/wowgold/gearsearch.py`, `tests/test_gearsearch.py`
with 5 tests, the command in `cli.py`, one line in `__init__.py`, a paragraph in `docs/DATA.md`). In a scratch copy: its 5 tests pass, 110 tests of `test_core`, `test_ops`, `test_auctionator`, `test_site` and
`test_gearsearch` pass, `ruff check src tests` is clean, `git apply --check` against the repository passes. The
full `pytest -q` was not run. Run on the real data it answered sections 4 and 9 above in under 2 seconds.

**(a2) Suffix prices from his scan: small follow-up, not written.** In `auctionator.import_file`, also write
`backfill/auctionator/pve-horde/suffix/<day>.csv` (`item, suffix, min_low, min_high, qty`): about 23,000-35,000 rows
a scan day, roughly 0.6 MB as CSV, and `static/suffix_items.json` (the 1,621 bases; the command already reads it
when present and then marks them "any suffix"). His data, so it is not under the 30-day rule. With the suffix names
(check 1 below) `gear-search --suffix monkey` becomes possible. It changes what the collect job writes to the data
branch: the owner's call.

**(b) Adding gear families to the tracked list: not recommended.** Measured cost at 89 bytes a row on 114 and about
17 gzipped on each other house, 24 snapshots a day, 30 days kept:

| Added | Items | Rows a day (114) | 114, 30 days | Six other houses, 30 days |
|---|---|---|---|---|
| Crafted fixed-stat gear, 30-60 (Nightscape, Earthenweave, ...) | 394 | 9,456 | 25 MB | 29 MB |
| All fixed-stat green+ gear, 30-60 | 1,279 | 30,696 | 82 MB | 94 MB |
| All gear listed | 4,814 | 115,536 | 308 MB | 354 MB |

The list is at 1,438 of its cap of 1,500, so any of these needs the cap raised, and each tracked item also gets
forecasts, anomaly checks and Arena exposure it was not chosen for. It buys hourly instead of daily prices for goods
whose daily price moves 5% a day, and does nothing for suffixes. The hourly rows of every item already exist for 30
days in the release archive (row 3).

**(c) In the game, through Auctionator (PROPOSAL only; needs the owner's approval and an in-game test).**
Auctionator already prices a piece by its exact link, suffix included (`addon/WowGold/Loot.lua:180` uses this for
loot). Two uses that rebuild nothing: (1) a "gear" shopping list made through `Auctionator.API.v1` from names the
dashboard picks, searched in Auctionator's own window with one click, which is the only way to see live suffix
listings; (2) Goblin Scout keeps suffix pieces instead of dropping them (`addon/WowGoldScout/Scout.lua:236`),
recording the suffix name with the sighting, which would also give us the suffix names for free. Both are in-game
code: nothing merges before he tries it (standing decision, Dec 15).

**Recommendation: (a) now, (a2) if he says yes, (c1) as the proposal for live suffix shopping. Not (b).**

## 4. Used once: listings on house 114

Prices are his Auctionator scan of **Dec 25, 2026 20:31 UTC (1:31 pm Phoenix)** unless marked "Dec 24" (the market
day that closed 10:00 UTC Dec 25). **Listings change every hour: check in the game before buying.** "Usual" is the
median of the 7 market days before. Stats are **sourced** from Wowhead's Forever tooltips (item ids in
`raw-gear/shortlists-2026-12-25.txt`); prices are **measured**. Only fixed-stat pieces can be ranked by stats.

### (i) Level 38 rogue: leather, Agility and Stamina

Ranked by Agility + Stamina per slot (a plain sum, not a stat weight: we hold no checked rogue weights).

| Slot | Piece (required level) | Stats | Price | Usual |
|---|---|---|---|---|
| Head | Nightscape Headband (36) | 12 Agi, 11 Sta | 40s | 40s |
| Chest | Nightscape Tunic (36) | 15 Agi, 6 Sta | 55s | 51s |
| Legs | Hawkeye's Breeches (33) | 14 Agi, 3 Sta | 1g (Dec 24) | 1g |
| Legs, dearer | Basilisk Hide Pants (38, blue) | 21 Agi, 8 Sta, 3 Spi | 6g 50s | 7g 54s |
| Shoulder | Nightscape Shoulders (37) | 11 Agi, 5 Sta | 1g 5s | 1g |
| Feet | Dusky Boots (35) | 11 Agi, 3 Sta | 52s (cheap) | 1g 8s |
| Hands | Hawkeye's Gloves (32) | 8 Agi, 7 Sta | 51s | 48s |
| Waist | Dusky Belt (34) | 8 Agi, 8 Sta | 54s (dear) | 38s |
| Waist, cheaper | Glyphed Belt (33) | 6 Agi, 6 Sta | 24s | 24s |
| Wrist | Imperial Leather Bracers (37) | 8 Agi, 4 Sta | 43s | 45s |
| Back | Imperial Cloak (36) | 8 Agi, 3 Sta | 49s | 44s |
| Ring | Ring of the Underwood (31) | 10 Agi, 3 Sta, 2 Str | 6g 65s | 7g 36s |

Nine armor slots (first choice each, no ring): about 5g 50s. Dear and not worth it at 38: Deathcrawler's Chest 25g
79s, Flintrock Shoulders 20g 49s, Quillward Harness 50g, Dark Hooded Cape 40g.

Weapons (one-hand, by damage per second). Which weapon types a Forever rogue can train is **unknown** here (Classic's
list is daggers, swords, maces, fist weapons: unchecked for Forever; his friend's weapon skill window shows it).

| Weapon (required level) | DPS, speed | Stats | Price | Usual |
|---|---|---|---|---|
| Speedsteel Rapier, sword (36) | 28.1, 1.8 | 8 Agi, 3 Sta | 9g 90s (dear) | 7g 45s |
| The Ziggler, dagger (34) | 26.5, 1.7 | proc: 10-20 Nature | 4g 55s | 4g 49s |
| Scorpion Sting, sword (34) | 26.5, 2.4 | proc: poison | 4g 56s (dear) | 3g 40s |
| Midnight Mace (33) | 25.8, 2.5 | none | 2g 55s (dear) | 1g 75s |
| Ardent Custodian, main-hand mace (38) | 32.9, 2.1 | +5 Defense | 20g 25s (dear) | 15g 95s |
| Swiftwind, crossbow (35) | 21.3, 2.0 | 7 Agi | 2g 80s | 3g 13s |

"Of the Monkey" greens: the leather bases requiring 36-38 (Ranger, Huntsman's, Wolf Rider's, Imposing, Nocturnal,
Trickster's: 22 pieces) cost 43s to 1g 20s for their cheapest suffix; on the same scan the Agility-family suffixes of
those pieces (indices 7-10, 12, 13, one of which is Monkey) ran 43s to 8g 76s. Which is Monkey: check 1. The matching
fixed-stat pieces above cost the same or less.

### (ii) The priest at 53-56, healing

Scores are the project's own (`gear.WEIGHTS`): "dungeon" = healing + 0.25 Spirit + 0.14 Intellect (ranks below 55),
"raid" = healing + 1.34 Spirit + 0.84 Intellect (from 55). His worn piece is from the addon sync of Dec 25 23:33 UTC
(`ledger/inventory.json`), scored the same way. He had 2g 88s on him at that sync.

| Slot | Piece (required level) | Healing, stats | Dungeon / raid | Price | Usual | He wears (dungeon / raid) |
|---|---|---|---|---|---|---|
| Legs | Earthenweave Leggings (53) | 37, 16 Spi | 41.0 / 58.4 | 2g 75s | 3g 26s | Dalewind Trousers 7.5 / 41.1 |
| Shoulder | Earthenweave Mantle (52) | 26, 12 Spi | 29.0 / 42.1 | 1g 98s | 1g 99s | Rotgrip Mantle 15.5 / 28.1 |
| Feet | Earthenweave Boots (49) | 26, 11 Spi | 28.8 / 40.7 | 3g 79s (cheap) | 4g 80s | Abjurer's Boots of the Channeler (addon: healing 6) |
| Hands | Earthenweave Gloves (47) | 26, 11 Spi | 28.8 / 40.7 | 3g 20s | 3g 70s | Dreamweave Gloves 20.3 / 30.7 |
| Hands, at 54 | Devout Gloves (54) | 15, 10 Int, 17 Spi | 20.6 / 46.2 | 2g 38s (cheap) | 3g 84s | same; a third Devout piece adds the set's +18 damage and healing |
| Chest, at 54 | Earthenweave Vest (54) | 40, 17 Spi | 44.2 / 62.8 | 2g 44s | 2g 40s | Dreamweave Vest 22.8 / 44.3 |
| Wrist, at 55 | Earthenweave Cuffs (55) | 22, 10 Spi | 24.5 / 35.4 | 1g 55s | 1g 60s | Devout Bracers (keep: set piece) |
| Head, at 56 | Earthenweave Crown (56) | 40, 18 Spi | 44.5 / 64.1 | 2g 49s | 2g 59s | Dreamweave Circlet 25.4 / 45.5 |
| Waist | Wisdom of the Timbermaw (53) | 31, 14 Int, 9 Spi | 35.2 / 54.8 | 39g 37s | 33g 99s | Devout Belt (set piece) |
| Feet, dearer | Swarmtender's Footpads (53) | 43, 10 Sta | 43.0 / 43.0 | 72g 6s | 58g 69s | |
| Ring | Calm Air Band (55, unique) | 19, 11 Spi | 21.8 / 33.7 | 37g 99s | 34g | Bloodmaster's Ring 9.8 / 14.0 |
| Neck | Jeweled Amulet of Cainwyn (55) | 18, 18 Int, 10 Spi | 23.0 / 46.5 | 149g | 157g | Glowing Eye of Mordresh 21.1 / 26.7 |

Wearable at 53 today: leggings, mantle, boots and gloves for 11g 72s, about +78 on the dungeon score (legs +33.5, mantle +13.5, boots about +23, gloves +8.5). This agrees
with `research/priest/README.md:126-127` and `config/gear.yaml:35-42`, which already list the Earthenweave set; the
search adds the day's prices, Devout Gloves and the dearer alternatives. Not upgrades for healing: Grove Subjugator's
Blade (68 damage and healing, -10 Spirit, 10g 87s) and the staves (Enchantresses' Spire 62 healing, 24g) against his
Charstone Dirk (116 healing). Mooncloth pieces are 165-250g. He is a tailor: whether crafting an Earthenweave piece
beats 2-4g on the auction house is `wowgold profession`'s question, not answered here.

## 5. Only the owner can check (each under a minute in the game)

1. **Suffix numbers.** At the auctioneer, Auctionator's Shopping tab, search "Knightly Longsword". On Dec 25 its
   suffixes 12, 19 and 38 were listed at 2g 70s, 7g and 2g 93s (most others at 97s) (38 should read "of the Defender"). The names beside
   those prices give two more numbers; a screenshot of the whole result list would give about 30.
2. **Rogue weapons.** His friend opens the Skills window (K): the weapon skills listed are what a Forever rogue can
   use at 38.
3. **Is it still there.** Any price above before buying: Shift-click the item into Auctionator's search.

Needs the owner's secrets, not the game: the `probe` run of row 8 (does the auction API carry `bonus_lists`).

## 6. Not done, and limits

- When this was written the patch was not applied and the full test suite had not been run on it (five test files
  were). It was applied on Dec 26 with the full suite green (README.md here).
- The full `ItemBonus` dump and the 409 raw tooltips were read in the browser and not saved; the parsed stats of the
  pieces used and the snippets to read them again are in `raw-gear/`.
- Auctionator's source could not be read from here (GitHub refused the clone), so the meaning of `<n>` rests on his
  own seven pairings, not on its code.
- Set pieces print their set bonuses in the tooltip; the first parse counted them (Devout, Dreadmist, Magister's).
  Devout Gloves was corrected by hand from its tooltip; his worn Devout Belt and Bracers are not scored for that reason.
- Nothing was read from memory for this report.
