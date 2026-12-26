# goldplan: every number of the gold plan, re-derived (Dec 25, 2026)

Checked: `research/studies/2026-12-25-gold-to-raiding.md` (and `gold_to_raiding.py`), `2026-12-19-gold-order.md`,
`2026-12-18-post-hours.md`, `config/settings.yaml capital.*`, `config/shopping.yaml`, `config/income60.yaml`,
`docs/STATUS.md` lines 18-20.

Data: a copy of the data branch: `hourly/114` to Dec 25 23:15 UTC (608 snapshots of Mooncloth
since Nov 28), `daily/114` market days Nov 27 to Dec 24 (28 days), his ledger to Dec 25 3:42 pm Phoenix (3,049 auction
events, 336 sale mails, Accountant Classic Dec 14-25, XP samples). Scripts and outputs: `raw-goldplan/`
(`a1*.py` Mooncloth, `a2.py` goods, `a3.py` kit, `a4*.py` his gold, `a5.py` income at 60, `a6.py` cut and deposit).

Grades: **measured** (our data, with n and dates), **sourced** (Forever primary source), **estimate** (a projection or
a model input: not a fact), **unknown**.

## The corrections that matter

1. **He has 2g 88s, not about 6g** (bags, Dec 25 3:42 pm Phoenix). Measured.
2. **Class training is not 14g.** He buys every rank, not only the healing ranks: his bills were 11g 61s at 48
   (Dec 20), 16g 20s at 50 (Dec 22) and 19g 49s at 52 (Dec 24, plus 5g 26s at a second trainer the same day).
   That is 47g to 53g for three levels where `capital.goals.gold.budget` counts 9g 18s. The plan's own "about 50g for
   every rank" is the low end for 54-60; scaled by his bills it is about 74g. Measured bills, estimated remainder.
3. **All 375 of his logged posts are 8-hour posts** (the game's code 2; 39 of them ran to exactly 8.0 hours and none
   longer). The Dec 18 study tells him to list for 24 hours, and on Dec 18-25 a 24 h post sold 95% against 88% for
   8 h (certain-sales reading: 74% against 44%). Either he never saw the advice or Auctionator's default wins.
4. **Swarmtender's Footpads do not sell at 55g to 75g.** Listings leave the bottom of the book at a median 45g
   (25th to 75th percentile 41g to 60g), at most 3.8 a day market-wide, against about 20 new listings a day. After
   the cut and 15g of materials that is 24g to 28g a pair, not 30g to 50g, and only if every departure is a sale.
5. **The raid kit totals are not the shopping list's.** "21g / 49g / 99g" come from the study's own per-night list
   (4 tea, 2 Major Healing, 2 Nature, 2 Greater Intellect a night), which differs from `config/shopping.yaml` (6 tea,
   1 Major Healing, half a Nature, no Intellect). On the list he will actually be shown, two nights are 19g 54s core
   and 25g with extras at today's prices.
6. **"Income at 60, about 130g net" is 35g if every unmeasured input is at its low case** (19g if Mooncloth is low
   too). 55% of the mid week is one unmeasured line: 23 hours of dungeons at 5g an hour.
7. **The posting-hour rule half holds.** The price tide repeats out of sample (Dec 18-25). The gain for the 8 h posts
   he makes is about 1.3 points under the count reading and reversed under the certain-sales reading, so "worth 2-3%"
   is too strong; and the 2 h result (83-89% sold by day against 68-78% late) did not repeat (80% against 82%).

## Plan says / data says / grade

### 1. Mooncloth

| plan says (file, line) | data says | grade |
|---|---|---|
| Mooncloth 42g 40s, Felcloth 1g 34s, a cast nets 37g 60s (study l.20) | Last 24 snapshots to Dec 25 23:15 UTC: Mooncloth 42g 22s (40g 34s to 42g 84s), Felcloth 1g 39s (1g 22s to 2g 71s). Net 42.22 x 0.95 - 2 x 1.39 = **37g 32s** | measured, n=24 |
| His first cast sold for 40g 94s after the cut (l.23) | Posted Dec 24 9:08:48 am Phoenix at 43g 0s 98c, 8 h; sold 36 seconds later; cut 2g 15s 4c (5.00%); the 8s deposit came back, so the mail held 40g 93s 94c. After the cut alone: 40g 85s 94c. He paid 1g 49s 25c each for 4 Felcloth at 7:00 am that day, so the cast netted **37g 87s** | measured, n=1 sale, 1 purchase |
| Cooldown 3.958 days (Wowhead spell 18560) | His sync: next cast ready Dec 28 8:01 am Phoenix, 95 h after the first. He holds 2 Felcloth in the bank | sourced and measured |
| Slide 0.6% to 1.0% a day (l.21) | Least squares on the daily median lowest listing: -1.99% a day over 21 days (Dec 4-24, +/-0.20), -1.33% over 14 (+/-0.24), -1.29% over 10, -0.94% over 7 (+/-0.30). Dec 20-24: 44g 0s, 43g 4s, 42g 3s, 42g 23s, 42g 84s (flat) | measured; the plan's end-to-end slope understates the 14-day fall |
| Felcloth "held at today's" in the Jan 12 row | Felcloth rose 5.6% a day over 14 days (61s on Dec 13 to 1g 40s on Dec 24, +/-0.4) while units within 25% of the lowest fell from 1,117 to 413. Each 1g on Felcloth takes 2g off a cast | measured; the row hides the larger risk |
| 13 to 33 certain sales a day on Dec 22-24 (l.30) | Daily file: 12, 19, 32. Last 14 market days: 4 to 32, median 12, mean 15.4 | measured |
| "About 480 leave the bottom of the book a day" (l.122) | `sold_lo` 408 to 571 a day against 195 listed and 12 certain sales: mostly cancel and repost. Not a sales figure | measured; do not quote as demand |
| Mooncloth does not move with the hour, every block within 2% (l.27) | 12 full Phoenix days, Dec 12-25: noon to 3 pm +1.1%, 6 to 9 am -1.4%, 9 pm to midnight -1.3%; no block's range clears 1.5%. Certain sales by hour are too few to rank (210 in 14 days, 38% of them in three morning hours on a few days) | measured, holds. Best hour to post: **no measurable one**; his own sold in 36 seconds at 9 am |
| Felcloth 2% under from 9 pm to midnight, 14% over 9 am to noon; buy late (l.28) | Same 12 days, each hour against its day's median: 9 pm to midnight **-4.8%** (95% range -7.1 to -2.9, under the median on 11 of 12 days); 9 am to noon **+15.9%** (+6.7 to +26.3, 9 of 12 days). No other block is distinguishable from zero. The day's single lowest snapshot fell in 9 pm to midnight on 4 days, midnight to 3 am on 4, noon to 3 pm on 3 | measured, holds, stronger than stated. Worth about 13s a cast |
| Jan 12: 35g 22s to 37g 79s, net 30g 78s to 33g 22s (l.21) | Projection from 42g 23s (Dec 22-24 median), drift -2.0 / -1.0 / -0.3% a day: **Jan 5** 33g 22s / 37g 46s / 40g 74s; **Jan 12** 28g 88s / 34g 93s / 39g 89s; **Feb 1** 19g 36s / 28g 59s / 37g 57s. Net of a cast at the mid with Felcloth at 1g 40s: 32g 78s, 30g 38s, 24g 36s; with Felcloth at 2g: 1g 20s less | estimate. 28 days of history; carrying a 10-day trend 11 days ahead missed by 17% on average (n=7 origins, Dec 7-13), "no change" by 18%. No interval for Feb 1 can be checked against data |
| Four casts before Jan 12, about 135g (l.24); "about 150g" (l.113) | Casts due Dec 28, Jan 1, Jan 5, Jan 9 if none waits: 121g / 135g / 144g on the three drifts, Felcloth at 1g 40s | estimate; l.113's 150g contradicts l.24 |
| Mooncloth Bag sells about 3g over cloth and dyes (l.31) | Bag 53g 25s x 0.95 = 50g 59s against 45g 57s (Mooncloth, 4 bolts, thread, dyes at the merchant): 5g 2s. No certain sale exists for it (0 on all 28 days; it is not a stackable good) | measured prices; whether one sells is unknown |

### 2. Goods (house 114; price = median of the last 3 market days to Dec 24; trend = least squares over Dec 11-24; sales = certain sales a day over those 14 days, min / median / max)

| good | price | 14-day trend a day | certain sales a day | days of history |
|---|---|---|---|---|
| Malleable Essence of Nature (274030) | 73g 0s (Dec 24: 80g 75s) | -3.4% +/-0.9 (all of it Dec 12-17; Dec 17-24 flat, 66g to 81g) | 1 / 10 / 35 | 16 (first listed Dec 9) |
| Nexus Crystal | 42g 78s | -1.2% +/-0.5 | 1 / 20 / 39 | 28 |
| Large Brilliant Shard | 1g 90s | -0.2% +/-0.4 | 48 / 106 / 176 | 28 |
| Illusion Dust | 21s | +2.9% +/-0.8 | 515 / 1,117 / 1,717 | 28 |
| Greater Eternal Essence | 3g 4s | -0.9% +/-0.2 | 67 / 197 / 359 | 28 |
| Large Radiant Shard | 98s | -2.7% +/-0.5 | 53 / 93 / 190 | 28 |
| Runecloth | 5s | 0.0% +/-0.1 | 474 / 1,342 / 2,659 | 28 |
| Bolt of Runecloth | 27s | -0.1% +/-0.1 | 483 / 922 / 1,580 | 28 |
| Rune Thread | 44s (a merchant sells it for 50s) | -0.1% +/-0.1 | 812 / 2,344 / 3,200 | 28 |
| Felcloth | 1g 18s (last 24 snapshots 1g 39s) | +5.6% +/-0.4 | 30 / 105 / 239 | 28 |
| Mooncloth | 42g 23s | -1.3% +/-0.2 | 4 / 12 / 32 | 28 |
| Arcanite Bar | 25g 78s | -0.6% +/-0.2 | 12 / 24 / 70 | 28 |
| Essence of Water | 3g 56s | -0.8% +/-0.7 | 9 / 40 / 133 | 28 |
| Essence of Earth | 1g 42s | -1.0% +/-1.1 | 10 / 27 / 99 | 28 |
| Essence of Air | 30s (1g 45s on Dec 11) | -8.7% +/-1.2 | 12 / 46 / 390 | 28 |
| Earthenweave Cuffs / Crown / Mantle / Leggings / Vest / Boots / Cord / Gloves | 1g 59s / 2g 59s / 2g 0s / 3g 26s / 2g 1s / 4g 80s / 2g 50s / 4g 71s | -0.9% (Cuffs, +/-0.3); the rest inside their noise | none recorded (gear has no certain-sale count); 41 Cuffs and 16 Crowns a day leave the bottom of 123 and 91 listed | 28 |
| Patterns: Earthenweave Cuffs / Crown / Vest / Gloves / Mantle / Leggings / Boots / Cord | 1g 51s / 1g 40s / 2g 15s / 1g 20s / 1g 0s / 95s / 82s / 31s | all inside their noise | none recorded; 3 to 9 a day leave the bottom | 28 |
| Swarmtender's Footpads (275609) | hourly lowest: median 60g, swings 40g to 82g inside a day | +1.4% +/-1.5 | none recorded; 3.8 a day leave the bottom, 4 listed, 20 new a day | 20 (first Dec 5) |
| Venomspew Footpads (275606) | hourly lowest: median 40g, 27g to 75g | -0.3% +/-1.8 | none recorded; 4.4 a day leave the bottom, 4 listed | 20 |
| Swarmtender's Gloves (275607) / Venomspew Gloves (275604) | 15g 0s / 2g 20s | -4.1% / -5.6% | none recorded; 1.4 / 4.2 a day leave the bottom | 27 |
| Swarmtender's Cord (275608) | 22g 38s when listed | n/a | listed on 4 days only (Dec 10-13) | 4 |
| Venomspew Cord (275605), the Swarmtender's and Venomspew patterns | never listed on 114 (no item row, no daily row) | | | 0 |

All measured (`a2.py`). The Silithus patterns have no auction data at all: their price and source stay as the
study's Wowhead tooltip reading.

**Footpads test** (hourly rows Dec 12-25, 297 snapshots, `a2`/inline script):

| plan says (l.68-69) | data says | grade |
|---|---|---|
| Swarmtender's Footpads sell 55g to 75g, reagents 17g 37s, 3 listed, 2 to 6 leave a day | Reagents **15g 43s** (3 Essence of Water 10g 68s, 6 Rune Thread 2g 64s, 5 bolts 1g 37s, a Small Brilliant Shard 74s). A listing left the bottom of the book in 41 of 297 hours, 52 listings in 13.5 days. The lowest listing just before each: median **45g** (41g to 60g). The lowest was 45g or less in 19% of hours, 60g or less in 61%. At 45g: 42g 75s after the cut, **27g over reagents**; at 41g, 23g 50s | measured prices; an actual sale is unknown (a departure is a sale or a cancel, and 8 h listings churn: 20 new a day against 4 standing) |
| Venomspew Footpads sell 35g to 45g, reagents 5g 90s | Reagents 5g 64s. 59 departures, lowest just before: median **35g** (28g to 39g): about 27g over reagents at the median | same |
| Needs Tailoring 295 and Cenarion Circle Honored | He is at 231 and Neutral (study l.106-108, Wowhead tooltips). Not rechecked here | sourced by the study |

### 3. The raid kit

| plan says | data says | grade |
|---|---|---|
| Core night 10g 46s, with extras 16g 29s, flask 16g 62s (l.43) | Same list, last 24 snapshots to Dec 25 23:15 UTC: core **9g 58s**, with extras 14g 81s, flask 15g 0s. Market day Dec 24: 10g 35s / 16g 17s / 16g 28s | measured |
| A week: lean 21g, full 49g, with flasks 99g (l.45) | Same list now: **19g 16s / 44g 42s / 89g 42s**. On `config/shopping.yaml`'s quantities (what the page shows): core for two nights **19g 54s**, with extras **25g 0s** | measured; two different lists (correction 5) |
| Dark Rune 1g 38s, flat, 40% of the core | 1g 33s; -1.5% a day over the last 7 days; 42% of the core | measured |
| "Halved in nine days and still falling" | Core night by market day: Dec 10 26g 36s, Dec 12 15g 27s, Dec 13-17 17g 57s to 18g 50s, Dec 18 12g 33s, Dec 19-23 11g 32s to 11g 87s, Dec 24 10g 35s. It falls in steps on hotfix days (Dec 11, Dec 17) and is flat between. Last 7 market days: -1.5% a day +/-0.9 | measured |
| Buy the week he raids, not early | Still right. Nothing in 14 days shows a rebound; waiting costs nothing while the trend is flat or down, and the whole core is under 20g, so even a 30% rebound is 6g. He already bought 5 Major Mana Potion (78s 88c each) and 5 Major Healing Potion (24s 97c each) on Dec 25 | measured trend; the call is a judgment |

### 4. His gold in and out

Accountant Classic, priest, by Phoenix day (gold in / out). Logged-in minutes: Dec 14: 84, 15: 1, 16: 76, 17: 103,
18: 49, 19: 127, 20: 393, 21: 64, 22: 195, 23: 628, 24: 692, 25: 368 (to 3:42 pm). Total 46.3 hours; Dec 19-25
41.1 hours.

| | Dec 14-18 (5.2 h) | Dec 19-25 (41.1 h) | per logged-in hour, Dec 19-25 |
|---|---|---|---|
| quests | 1g 60s | 69g 63s | 1g 69s |
| loot (coin) | 0 | 19g 87s | 48s |
| merchants in / out | 2g 60s / 50s | 127g 22s / 11g 71s | (Dec 23-24 are Tailoring crafts sold back: 94g 50s of it) |
| auction house in / out (Accountant) | 10g 0s / 10g 40s | 54g 29s / 190g 43s | |
| training (class and professions) | 90s | 63g 6s | |
| repairs and flights | 1g 0s | 6g 65s | 16s |

| plan says | data says | grade |
|---|---|---|
| Dec 19-25, 35.6 hours: quests 58g, loot 17g, 2g 12s an hour (l.49) | With the rest of Dec 25: 41.1 hours, quests 69g 63s, loot 19g 87s, **2g 18s an hour**. Per XP it is steadier: 9g 67s per 100,000 XP over Dec 19-25 (926,000 XP), 10g 60s over Dec 23-25 at levels 51-53 | measured |
| Auction house 153g out, 48g in | His auction log, Dec 19-25: 128 purchases, **184g 30s**; 93 sales, **82g 35s** after the cut (40g 86s of it the Mooncloth). Dec 12-25: 215 purchases 259g 89s, 205 sales 129g 86s. Of the week's buying: cloth 62g, elixirs, potions, food and drink 50g, a bag 11g, gear 13g, enchanting 9g | measured |
| "The week's low gold is two professions and a spec bought at once, not low income" | Holds, with one addition: consumables. 49g 60s of elixirs, potions and food in 41 hours is 1g 21s an hour, more than half of what questing and loot bring | measured |
| His dungeon runs at 47-51 paid 10g 20s an hour (l.136) | Dungeon Journal, Dec 19-23, four runs (Zul'Farrak twice, Maraudon, Alcaz Prison), 247 minutes first pull to last: coin 9g 73s, merchant value of loot 23g 96s. **8g 18s per focused hour**, 8g 42s a run; forming and travel not counted | measured, n=4 |
| About 56 logged-in hours of XP left at his 23k an hour (l.51) | XP left at Dec 25 3:42 pm: **1,203,134** (level 53, 68%). His rate: 22,500 an hour over Dec 19-25 (41.1 h); 32,800 on Dec 19-22 (13 h); 17,800 on Dec 23-25 (28 h, two profession days). Hours left: 37 / **53** / 68. At the week's 41 hours, 60 falls on Jan 1 / **Jan 3-4** / Jan 6 | measured rate; the date is a projection |
| Class training 14g for the healing ranks 54-60; about 50g for every rank (l.53); STATUS l.19 "about 14g" | Correction 2. His bills: 11g 61s, 16g 20s, 19g 49s (+5g 26s). `wowgold training` has no trainer reading yet | measured bills; 54-60 is an estimate until the trainer window syncs |
| Training and the kit are paid by questing, dungeons and Mooncloth | See the band below: true at the mid; at the low it holds only because of the casts due Jan 5 and Jan 9 | estimate |

**Gold on the day he reaches 60** (a projection; every input named):

| input | low | mid | high | basis |
|---|---|---|---|---|
| gold now | 2g 88s | 2g 88s | 2g 88s | measured |
| quests and coin on 1,203,000 XP | 93g | 116g | 128g | measured per XP (9g 67s to 10g 60s per 100k); low is 80% of it for a dungeon-led route with fewer quests |
| merchant sales from play | 0 | 42g | 84g | estimate: 7g per 100k XP on three days without crafting (Dec 21, 22, 25); may hold crafted goods |
| auction sales of drops | 0 | 20g | 40g | estimate: 41g in the week, part of it leather he no longer farms |
| repairs and flights | -9g | -9g | -9g | measured, 16s an hour |
| Mooncloth casts of Dec 28 and Jan 1 | 63g | 71g | 74g | estimate (section 1) |
| class training 54 to 60 | -74g | -53g | -14g | high: healing ranks only; mid: the plan's "every rank"; low: scaled by his three bills |
| consumables | -64g | -32g | -15g | low: the week's 5g 40s per 100k XP carried on; he said he had stocked up for several levels |
| **gold at 60** | **about 12g** | **about 160g** | **about 290g** | |

Not counted: Tailoring 231-254 (about 9g), gear, anything he buys for the mage. The core kit for the first raid
week is 19g 54s; the casts of Jan 5 and Jan 9 add about 60g before Jan 12 in every case. So "no farming is needed to
raid" holds for the core kit in all three cases, for the full kit with flasks (89g) only from the mid case up.

### 5. Income at 60 ("about 130g net after a 49g kit")

Where the figure comes from: the coach page's mid week at Feb 1's Mooncloth price, 178g 80s, less the study's 49g
full week. On today's data the page says 209g 60s before the kit and 182g 30s after the shopping list's 27g 30s kit.

| line of the mid week (30 h) | gold | measured inputs | assumed inputs (`config/income60.yaml`) |
|---|---|---|---|
| Dungeons, 23.2 h | 116g 40s | prices of Runecloth, shards, dust, essences, Righteous Orb, Essence of Undeath (house 114); the disenchant basket of a level 56-60 green (Wowhead Forever counts, 305 and 37) | coin and greys 3g a run; repairs 70s; 85 minutes a run; Runecloth, orbs, essences, greens and blues he wins a run; the 1g "lottery"; the blue basket (Classic's table) |
| Mooncloth, 1.77 casts | 67g 0s | Mooncloth and Felcloth prices; the 95 h cooldown (his own sync) | 15 minutes a cast; the price path (-10% a week to a 15g floor) |
| "In Demand" weekly | 20g 20s | prices of the three materials | 19g of gold; 15% of satchels hold a material; the odds (guides, no primary source) |
| Raid nights, 6 h | 4g 0s | none | 2g a night |
| Enchanting tips | 2g 0s | none | 2g a week |

Nothing in it is measured from level-60 play (`measured: {}` on the page). With every assumed input at its low case
(dungeons 1g 39s an hour, In Demand 13g 77s, raids 1g a night, no tips) and Mooncloth left at the model's mid:
114g 60s a week today, **66g after a 49g kit**; at Feb 1's Mooncloth, **35g**. With Mooncloth at its low case too
(80% of today's price, -15% a week): 100g 20s today, 51g after the kit, **about 19g at Feb 1**. His own four runs
at 47-52 paid 8g 42s a run, above the model's mid of 7g 10s a run and far above its low of 2g 43s, so the low case
looks too dark on gold per run; minutes per run with forming are still unmeasured.

### 6. Auction house mechanics

| claim | answer | grade |
|---|---|---|
| The Horde house keeps 5% | 314 of 336 sale mails (Nov 28 to Dec 25): cut = floor(5% of the price), to the copper. The other 22 are rows the reader repairs (gross recorded as the stack size), not a different rate | measured, n=314 |
| Deposit 20% of the merchant price for 8 h | Deposit / (merchant price x quantity) = 0.20 on 243 of 286 sale mails with a known merchant price; the rest are 1 to 20 copper deposits where rounding moves the ratio. Mooncloth: 8s on a 40s merchant price. Money in the mail = price - cut + deposit on 315 of 336 | measured for 8 h, n=243 |
| Lengths 12 / 24 / 48 h (as the task put it) | **Forever's lengths are 2, 8 and 24 hours.** Code 2 ran exactly 8.0 hours on 39 expiries; his one code 3 post (Dec 6) was back as expired within 25.7 hours. The client source (Gethe/wow-ui-source, branch `forever`, 1.60.1.71619, `Blizzard_AuctionHouseSellFrame.lua` l.166) offers three lengths and asks the server for the deposit (`C_AuctionHouse.CalculateItemDeposit`): no rate is in the client | measured (8 h, 24 h), sourced (three lengths) |
| Deposit 5% for 2 h, 60% for 24 h (`plan.DEPOSIT_RATE`, settings l.44) | Never measured: he has no sale mail from a 2 h or 24 h post. Classic's rule, repeated by a guide | **unknown**; one look at the sell window settles it |
| The neutral (Blackwater) house keeps 15%, deposit five times | conquestcapped.com's Forever auction house guide says so and says "Blizzard has not published the formula." No Blizzard post found; he has never sold there | guide, unchecked |
| A sale's gold arrives after an hour | Mooncloth: sold 9:09:24 am, mail read 10:09:44 am | measured, n=1 exact pair; the same guide says 60 minutes |
| The minimum deposit is 1c | Deposits of 1c and 2c appear on his mails (fish, Vision Dust); the client rounds the shown deposit up to a silver only when copper is off (`SupportsCopperValues`) | measured |

### 7. The posting-hour rule (rerun: `post_timing.py` on Dec 18-25 only, 192 hours, 133 goods, 13,164 made-up posts per length; output `raw-goldplan/post_timing_dec18_25.json`)

| plan says (2026-12-18-post-hours.md) | Dec 18-25 says | holds? |
|---|---|---|
| Lowest listing +1.2% to +3.1% from 6 am to 2 pm, -3.0% to -4.4% from 8 pm to midnight | +0.8% to +2.5% from 5 am to 2 pm (peak 7 am), 0 from 3 to 5 pm, -2.7% to -3.7% from 8 pm to midnight (trough 9 pm) | yes |
| 24 h sells 97.5% / 69%, 8 h 91% / 42%, 2 h 82% / 18% (count / certain) | 95.3% / 73.8%, 87.9% / 43.9%, 80.2% / 17.1% | yes |
| 8 h posts, day against night: 94.5% against 91.8% of the median price per unit sold | 8 am to 4 pm 93.6% (90% sold) against 8 pm to 1 am 92.3% (86% sold): 1.3 points. Certain-sales reading: 82.4% against 83.8%, reversed. The worst window is 5 to 9 pm (91.3%, 79% sold) | weaker: about 1 point, not 2 to 3 |
| 2 h posts made 8 am to 4 pm sold 83-89% against 68-78% from 9 pm to 1 am | 80.3% against 82.2% | **no** |
| 24 h posts: the start hour barely matters | 93.5% against 93.5% (count); late posts do better under the certain reading | yes |
| No single best hour | Held-out day: the hour picked was 8 am, 9 am or 2 pm; gain +0.3% to +3.3% on 6 of 7 days, -3.4% on one | yes |
| Evening against other hours | -0.7% to -3.7% per unit on five days, -11.8% on one (count); across zero on 5 of 6 days (certain) | yes for the count reading |

What to tell him: list for 24 hours (the larger effect, and he is not doing it), match the lowest listing, and if
he can choose, post before mid-afternoon rather than 5 pm to midnight. The hour is worth about 1%.

## Proposed edits (exact)

`research/studies/2026-12-25-gold-to-raiding.md`
- l.3: "(level 53, 6g 7s, ..." add after the header a dated note: "Rechecked Dec 25 23:15 UTC: 2g 88s in his bags."
- l.21: replace the row with "| Jan 12, three drifts of the daily price (-2.0%, -1.0%, -0.3% a day: the 21-day,
  10-to-14-day and last-5-day slopes) | 28g 88s / 34g 93s / 39g 89s | 1g 40s (it rose 5.6% a day for 14 days: each
  1g more takes 2g off a cast) | 24g 64s / 30g 38s / 35g 10s |" and add rows for Jan 5 and Feb 1 from section 1.
- l.23: "sold Dec 24 for 40g 94s after the cut" -> "sold Dec 24, 36 seconds after he posted it, for 43g 0s 98c:
  40g 86s after the 5% cut (the mail's 40g 94s includes his 8s deposit back); he paid 1g 49s each for the Felcloth,
  so it netted 37g 87s".
- l.24: keep "about 135g"; l.113: "about 150g" -> "about 135g (121g to 144g)".
- l.27-29: "2% under from 9 pm to midnight" -> "4.8% under from 9 pm to midnight (under the day's middle on 11 of 12
  days, Dec 12-25; about 13s a cast)"; "14% over" -> "16% over (9 of 12 days)".
- l.30: add "(4 to 32 a day over 14 days, median 12)".
- l.31: "about 3g" -> "about 5g (no certain sale recorded)".
- l.43: add a row "| last 24 hourly snapshots (to Dec 25 23:15 UTC) | 9g 58s | 14g 81s | 15g 0s |".
- l.45: "two core nights 21g, three full nights 49g, three full nights with a flask each 99g" -> "two core nights
  19g, three full nights 44g, with a flask each 89g, on this study's per-night list. The shopping list
  (`config/shopping.yaml`: 6 tea, 1 Major Healing Potion a night, no Greater Intellect) is 19g 54s for two core
  nights and 25g with its extras."
- l.49-53: "Quests 58g and loot 17g in (2g 12s a logged-in hour)" -> "Quests 70g and loot 20g in over 41.1 hours
  (2g 18s a logged-in hour; 9g 67s per 100,000 XP)"; "153g out and 48g in" -> "184g out and 82g in after the cut
  (his auction log), 50g of the buying elixirs, potions and food"; "About 56 logged-in hours" -> "About 53 (37 to
  68)"; replace "(14g for the healing ranks 54-60 ...; about 50g for every rank ...)" with "(he buys every rank: his
  bills were 11g 61s at 48, 16g 20s at 50 and 19g 49s at 52, so 50g to 75g for 54-60 until his trainer window syncs;
  14g only if he trains the healing ranks alone)". Add the band table of section 4.
- l.68: "55g to 75g | 17g 37s | 3 | 2 to 6" -> "41g to 60g where listings leave the book (median 45g) | 15g 43s | 4
  | at most 3.8 leave the bottom, 20 new a day". l.69: "35g to 45g | 5g 90s | 3 | 4 to 6" -> "28g to 39g (median
  35g) | 5g 64s | 4 | at most 4.4".
- l.71: "falling 3% to 5% a day" -> "fell 3.4% a day Dec 11-24, all of it before Dec 17; flat since".
- l.77: add "Dec 24: 80g 75s; 1 to 35 certain sales a day, median 10, 16 days of history".
- l.122: "About 480 Mooncloth leave the bottom of the book a day (8 to 32 of them certain sales)" -> "4 to 32
  Mooncloth a day are certainly bought (median 12); the 480 that leave the bottom of the book are mostly cancels and
  reposts against 195 listed".
- l.136: "10g 20s an hour" -> "8g 18s per focused hour (four runs, Dec 19-23, forming not counted)".

`config/settings.yaml` l.240 (his gold goals: his word needed): the `training` line's
`levels: {48: 1.62, 50: 5.4, 52: 2.16, ...}` counts healing ranks only. His bills say he buys every rank. Either
replace 48/50/52 with what he paid (11.61, 16.2, 19.49) and mark 54-60 as unknown until `wowgold training` has his
trainer window, or ask him which he intends. Comment l.214-222 should say the same.

`docs/STATUS.md` l.18-20: "nets about 37g 60s" -> "about 37g 30s"; "class training to 60 is about 14g" -> "class
training to 60 is 50g to 75g at the ranks he has been buying (14g for healing ranks only)".

`research/studies/2026-12-18-post-hours.md` l.7-8 and `src/wowgold/plan.py` l.39-43 (comment only): add "Rerun on
Dec 18-25: the tide holds; the 8 h gain is about 1 point (count) and reversed under the certain reading; the 2 h
contrast did not repeat (80% against 82%). His own posts are all 8 h."

`research/studies/gold_to_raiding.py` l.35-38: `NIGHT_CORE` / `NIGHT_EXTRA` should be read from
`config/shopping.yaml` (quantities over two nights) so the study and the page price one list.

`config/settings.yaml` l.44-45 and `src/wowgold/plan.py` l.36-38: "Forever keeps Classic's rule" -> "the 8 h rate
(20%) is measured on 243 of his sale mails to Dec 25; the 2 h (5%) and 24 h (60%) rates and Blackwater's 15% and 5x
are Classic's, unchecked in Forever".

`docs/API_NOTES.md` l.19: mark "Blackwater 15% with 5x deposit" as "guide (conquestcapped), unchecked".

## Only the owner can check (each under a minute)

1. At an auctioneer, put one Mooncloth in the sell window and read the Deposit line at 2, 8 and 24 hours (we expect
   2s, 8s, 24s). That settles the two unmeasured deposit rates.
2. In Auctionator's settings, what is the default auction length? His posts all go up for 8 hours.
3. Open the priest trainer once with "Unavailable" ticked (addon 0.10.0 or later), then sync: `wowgold training`
   then prices 54-60 from the game instead of a table.
4. Say whether he means to keep buying every rank (Shadow ranks too) or only the healing ones from 54.
5. What were the 6g 30s at a trainer in Tarren Mill and the 5g 26s at the Pools of Vision on Dec 24? (Accountant
   logs the place, not the trainer.)
6. If he ever passes Gadgetzan, Booty Bay or Everlook: the deposit the neutral auctioneer asks for the same
   Mooncloth (we expect five times the city's).

## For the lead session's memory

- Bags 2g 88s on Dec 25 3:42 pm Phoenix; next Mooncloth cast Dec 28 8:01 am Phoenix; 2 Felcloth in the bank (his
  sync, `ledger/inventory.json`).
- `sold_lo` on a thin or churning good (Mooncloth, the Footpads) is not demand; quote `sold_sure` or say "leave the
  book".
- Outside claim seen and contradicted by our data: conquestcapped's auction guide says prices are lowest in the
  morning; on house 114 the lowest listing is highest in the morning and lowest from 8 pm to midnight. The same site
  sells gold: nothing from it beyond the fee table was used.
