# Profession plan, re-priced on house 114 (Dec 14, 2026)

Prices: median of the daily `min_med` (median of the hourly lowest listings) for market days **Dec 11-12** (24 h and
22 h covered). Dec 13 is not closed (11 h measured, under the 12 h rule): shown only where it moved a line.
"W0" = Nov 28-30. Vendor price used when it is lower than the AH. Gold = g, silver = s. Scripts: /tmp/prof/scripts.
Inventory: ledger/inventory.json (priest bags Dec 14 01:08 UTC, bank Dec 13; alt bags Dec 9).

## 1. Tailoring to 230 (Mooncloth)

Route: the project's own (config/routes/tailoring.yaml, Wowhead "fastest" route, read Nov 28). **Craft counts are
guide averages**, not measured. The step that straddles 230 is prorated (Runecloth Belt 214-234: 17 of 21 crafts).
"Vendor back" = the crafted pieces sold to a vendor (static item sell prices); they sell for little or nothing on the AH.

| skill | crafts | materials bought (g) | vendor back (g) | main lines |
|---|---|---|---|---|
| 1-75 | Linen bolts, vest, belts, capes | 0.3 | 0.2 | 108 Linen |
| 75-126 | Woolen bolts/capes/shoulders, silk bolts | 6.0 | 1.6 | 252 Wool, 66 Fine Thread |
| 126-140 | Azure Silk Hood, Lesser Wizard's Robe | 4.3 | 1.9 | ~100 Silk, 16 Spider's Silk |
| 140-160 | Mageweave bolts, Earthen Vest x11 | 8.6 | 3.0 | 11 Elemental Earth |
| **160-170** | **Robe of Power x10** | **34.3** | 4.7 | 20 each Elemental Air/Earth/Fire/Water, ~100 Mageweave |
| 170-205 | BM Vest, Orange MW Shirt, BM Gloves | 26.2 | 11.3 | 303 Mageweave, 45 Heavy Silken Thread |
| 205-230 | Runecloth bolts, Runecloth Belt x17 | 19.9 | 8.6 | 252 Runecloth, 17 Rune Thread |
| **1-230 total** | | **99.2** (100.8 less held cloth 1.6) | **31.2** | net of vendor back **68g** |
| 230-250 (for comparison) | 4 belts, 18 Runecloth Cloaks | 42.3 | 17.9 | 423 Runecloth, 18 Ironweb Silk, 22 Rune Thread |
| 1-250 | | 141.4 | 49.1 | the old 135g target |

- **His cloth covers little:** the priest holds 25 Silk and 22 Mageweave (worth 1.6g); the alt holds no cloth.
  Mageweave he loots at 45-50 lowers the 170-205 stage (5.2s a cloth); Runecloth only drops at 50+.
- **Robe of Power is a third of the cost for 10 points**, and Elemental Air read 1.15g on Dec 13 (0.74g Dec 11-12):
  that step is now ~42g. Before buying it, ask the trainer for a cheaper orange recipe at 160. timesaver.gg's route
  (silk: Azure Silk Cloak 147-174, Crimson Silk Pantaloons 174-193) prices at **57g for 126-230 on 114**, but its
  cloak pattern is sold by an Alliance vendor and has never been listed on 114: not usable as written.
- **Fees** (timesaver.gg, Forever): Apprentice 10c, Journeyman 5s, Expert 50s, **Artisan 5g** (skill 200, level 35).
  Recipe fees: timesaver lists 50c to 1g each (Bolt of Runecloth 1g, Runecloth Belt 1g, BM Gloves 50s); the
  route's ~18 recipes come to **about 4g (estimate)**. Pattern: Mooncloth **2g** (Qia, Everlook, BoP: buy in person).
- **Trip:** Everlook (Winterspring, 53-60 zone) and a moonwell each cooldown (Cenarion Hold under the Horde flight
  master is the safest). Flight fares about 1g in all (estimate). At 45-50 the road through Felwood/Winterspring is
  dangerous: go at ~50, or right after 55. Felcloth 0.65g (Dec 13: 0.61g), 2 per Mooncloth.

**Which character.** The alt (level 16, Tailoring 126/150) cannot get Mooncloth: training past 150 needs level 20,
past 225 (Artisan) needs **level 35**, Qia sells only to the tailor in person, and Everlook and every Horde moonwell
sit in 48-60 zones. **A level 16 alt cannot reach Everlook or a moonwell alive in practice; it would need ~19 levels
first.** Its 126 skill saves only ~6g (the 1-126 stage). **The priest is the right tailor**, as the plan says.

**New savings target for the switch: about 95g** (was 135g). Built as: buy in three stages and vendor each stage's
crafts before the next, so the most cash out at once is 77g of materials, plus 5.6g rank fees, ~4g recipes, 2g
pattern, 1.3g for the first 2 Felcloth, ~1g flights, ~4g margin (Elemental Air's Dec 13 jump). Buying everything at
once without vendoring: ~113g.

**Payback in Mooncloth cooldowns** (profit a cooldown = 0.95 x price - 2 Felcloth; cooldown 95 h, the first one on
day 0; recovered cost = 80g, the cash left in after vendor back; second column: the gross 113g).

| Mooncloth price | profit per cooldown | cooldowns to recover 80g (day) | to recover 113g (day) | 30 days of cooldowns |
|---|---|---|---|---|
| 45g (today: 47.5g Dec 11-12, 53.5g Dec 13 provisional) | 41.5g | 2 (day 4) | 3 (day 8) | ~315g |
| 30g | 27.2g | 3 (day 8) | 5 (day 16) | ~207g |
| 15g | 13.0g | 7 (day 24) | 9 (day 32) | ~99g |

Mooncloth fell 26% from W0 (64g) to Dec 11-12 while listed units on 114 tripled; certain sales are only 4-10 a day,
so post one at a time. Even at 15g the switch pays back in about a month. 230 to 250 adds ~24g net for nothing
Mooncloth needs (the 18-slot bag is 255): leave it for the "last 50" decision at 60.

## 2. Enchanting 1 to 250

Four Forever routes priced on 114 (per-craft reagents from our Forever recipe table, static/recipes.jsonl; **craft
counts are the guides' averages**): timesaver.gg **13.8g**, Warcraft Tavern 15.3g, Icy Veins 1-225 + Wowhead
225-250 15.5g, Wowhead 17.6g. Cheapest: **timesaver.gg's route**:

| skill | recipe x crafts | reagents |
|---|---|---|
| 1-25 | Runed Copper Rod x7, Minor Wizard Oil x1, Novice's Practice Wand x7, Lesser Magic Wand x1, Chest Inferior Stamina x5, Bracer Inferior Stamina x12 | motes, wood, a little dust |
| 25-85 | Chest Inferior Stamina x64 | 1 Strange Dust |
| 85-116 | Chest Minor Absorption x47 | 1 Lesser Magic Essence |
| 116-130 | Chest Lesser Stamina x26 | 1 Strange Dust + 1 LME |
| 130-199 | Runed Silver Rod, Bracer Lesser Stamina x34, Runed Golden Rod, Boots Lesser Agility x43 | 1 Soul Dust |
| 199-250 | Runed Truesilver Rod, Bracer Strength x10, Cloak Greater Defense x51, Gloves Agility x6 | 1 Vision Dust |

**Shopping list** (buy in this order: rising first). Change = W0 to Dec 11-12.

| buy | qty | unit | gold | change | note |
|---|---|---|---|---|---|
| Soul Dust | 78 | 5.1s | 3.96 | **+21%** | rising; 3,300 listed |
| Strange Dust | 99 | 1.2s | 1.18 | **+20%** | rising |
| Lesser Magic Essence | 78 | 1.8s | 1.40 | **+19%** | rising |
| Silver / Golden / Truesilver Rod | 1 each | 9s / 24s / 39s | 0.72 | **+41% / +39% / +12%** | from blacksmiths, ~100-200 listed, no certain sales |
| Greater Mystic Ess., Greater Astral Ess., Black Pearl, Iridescent Pearl, Shadowgem | 1 each | | 0.75 | +15-23% (pearls flat) | rod reagents |
| Mote of Magic 26, Copper Rod 7, Simple Wood 8, Maple Seed, Empty Vial | | | 0.09 | | vendor or AH |
| Vision Dust | 68 | 8.4s | 5.71 | -3% (flat) | buy last; 2,800 listed |
| **materials** | | | **13.8** | | |
| rank fees | | | 5.55 | | Apprentice 10c, Journeyman 5s, Expert 50s (Sun Rock Retreat, at 125), Artisan 5g (Annora, Uldaman, at 200) |
| recipe fees | | | ~2.2 | | 1.7g listed by timesaver + ~0.5g unlisted (estimate) |
| **total** | | | **~21.5g** | | |

- **Disenchanting:** he holds no greens worth disenchanting (the alt's Greater Adept's Robe sells for more than its
  dust). His log shows about one green a week posted. Greens looted at 45-50 (item level ~41-50) need ~100-150
  skill to disenchant and yield Vision Dust (2-5) / Dream Dust and Nether essences: each one replaces ~2-3 of the 68
  Vision Dust, so they cut step 199-250 by at most a gold or two this month. Disenchant vs vendor is about even
  (research/coach-2026-12-14/baselines.md); the Classic disenchant table is assumed, not verified on Forever.
- The rising leveling mats the brief flags (Nether essences +36-40%, Large Glimmering +29%, Glowing shards +27-36%,
  Dream Dust +18%) are **not on the cheapest route to 250**; they matter later (Necklace Healing Power at 210: 3
  Greater Nether + 5 Large Radiant + 4 Dream Dust ~ **13.4g a cast**). Bracer Lesser Healing Power (205, quest,
  +16 healing) costs **2 Lesser Mystic Essence = 19s**: the best healing value on the list.
- **Lesser Mana Oil:** buy it, don't craft it. It sells at 15s on 114 (~600 listed); its reagents cost ~36s.

## 3. What he can sell now (lines worth 50s+, at the Dec 11-12 lowest listing)

**No herbs** are in the priest's bags or bank (Dec 13-14): nothing left from Herbalism to sell.

| item | qty | lowest listing | value (after 5% cut) | certain sales/day on 114 | note |
|---|---|---|---|---|---|
| Long Elegant Feather | 20 | 13.9s (Dec 13: 19.6s) | 2.65g | 250 | fell 52% from W0; sell now (vendor 5.3s) |
| Thick Leather | 20 | 5.2s | 0.99g | 1,860 | -21% from W0; no use without Leatherworking |
| Heavy Leather | 22 | 2.4s | 0.50g | 1,570 | vendor pays 1.5s |
| Greater Adept's Robe (alt) | 1 | 52s | 0.50g | 0 | thin: one sold Dec 3 at 34s; vendor 8.8s |
| **total** | | | **~4.6g** | | |

Kept on purpose: 22 Mageweave + 25 Silk (Tailoring, 1.6g), 47 Morning Glory Dew (his drink at 45, 1.9g), 20 Light
Feather (Levitate), mana/healing potions. Below 50s a line: Stranglethorn pages, crates, writs (~1.2g together).

## 4. This month

Start: 13.4g (Dec 13). Saving 5g or 8g a day from Dec 14; the stock sale (+4.6g) lands about Dec 15.

| step | what | gold | cumulative | can afford at 5g/day | at 8g/day |
|---|---|---|---|---|---|
| 1 | Sell the stock above | +4.6 | | Dec 14-15 | Dec 14-15 |
| 2 | Enchanting 1-199: Soul Dust, Strange Dust, LME, rods, rod reagents; Apprentice/Journeyman in Undercity, Expert at Sun Rock Retreat | 9.2 | 9.2 | now | now |
| 3 | Enchanting 199-250: 68 Vision Dust, Artisan 5g (Uldaman, at 200), recipes | 11.9 | 21.1 | Dec 15 | Dec 14 |
| 4 | Save for Tailoring; meanwhile disenchant looted greens, keep Skinning | 95 | 116 | **Jan 2** | **Dec 26** |
| 5 | Drop Skinning; Tailoring 1-160 (~13g), vendor the crafts | | | | |
| 6 | 160-205 (Robe of Power, Mageweave gear, ~60g), vendor; 205-230 (~20g) | | | | |
| 7 | Pattern at Qia (2g), 2 Felcloth, first Mooncloth at Cenarion Hold; then every 95 h | | | | |
| 8 | At 60 (Jan 3-12): decide the last 50 of each (Tailoring 300 for Truefaith/Conviction; Enchanting 300) | | | | |

At 5g/day the Tailoring fund is complete about the day he reaches 60; at 8g/day a week earlier. The only time
limit on Enchanting is the ~290 crafts and the two trainer trips (Sun Rock Retreat, inside Uldaman).

## Assumptions
- Craft counts are guide averages (Wowhead for Tailoring; timesaver.gg, Icy Veins, Wowhead and Warcraft Tavern for
  Enchanting, read Dec 13-14 from stored copies); bad luck adds crafts. Reagents per craft are from our Forever
  recipe table where the names match; Wowhead's 235-250 chest step uses its own count (3 Vision Dust).
- Prices are the cheapest units; 99g of buying climbs the book a little. Rank fees: timesaver.gg (Forever); recipe
  fees are estimates where no Forever source lists them. Flight costs are a guess.
- Mooncloth at 230 and the 95 h cooldown: facts.md (grade B, matches our client table). Level 35 for Artisan:
  Forever guides (Icy Veins/Wowhead). The Azure Silk Cloak vendor being Alliance-only is Classic knowledge, consistent
  with no listing on 114.
- Mount first still applies: if riding is not bought yet, it comes before every step here.

Sources: [timesaver.gg Enchanting](https://timesaver.gg/tools/wow-forever/professions/enchanting),
[timesaver.gg Tailoring](https://timesaver.gg/tools/wow-forever/professions/tailoring),
[Icy Veins](https://www.icy-veins.com/wow-forever/enchanting-leveling-guide),
[Wowhead](https://www.wowhead.com/forever/mx/profession-leveling-guides/enchanting),
[Warcraft Tavern](https://www.warcrafttavern.com/forever/guides/enchanting-leveling/).
