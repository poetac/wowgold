# A market read two days after the Dec 17 hotfix (Dec 19, 2026)

_House 114, tracked hourly rows through Dec 19 07:32 UTC. Script: `research/studies/market_read.py` (reads a copy of
the data branch; derived numbers only). Asked for by the owner ("deep market analysis"); the longer report with his
own holdings is in the project's files, not here. Nothing in this note changes a prior, the calendar or the plan._

## What it decides
- Whether the raid kit should wait (it may, a little), and for which weekday.
- Whether the profession planner should keep sending every craft to a merchant (no: `profpath.auction_crafts`).
- Whether tonight's tripled prices are an event (no).

## 1. The hotfix moved herbs and what is brewed from them, and nothing else
Lowest listing against each good's median of the 48 hours before the hotfix hour (Dec 18 01:00 UTC), median over the
goods of a kind with 50g or more of counted sales a day, six hours at a time; units listed the same way.

| kind | goods | 6-12 h after | 18-24 h | 24-30 h | units listed, 24-30 h |
|---|---|---|---|---|---|
| herbs | 35 | 0.66 | 0.54 | 0.55 | 1.83 |
| potions and elixirs | 75 | 0.83 | 0.68 | 0.67 | 1.54 |
| flasks | 9 | 0.80 | 0.65 | 0.68 | 1.14 |
| leather | 78 | 1.00 | 1.00 | 0.98 | 1.33 |
| cloth | 57 | 0.98 | 1.00 | 0.99 | 1.22 |
| enchanting materials | 42 | 0.99 | 1.04 | 1.03 | 1.01 |
| metal and stone | 39 | 1.00 | 1.02 | 1.00 | 1.28 |

Herbs settled at half within a day and were flat for the last twelve hours: twice the herbs a node is a permanent
change in what an hour of gathering yields, unlike the spawn buffs in `research/history/`, which won back about half.
This is two days of one house: the Jan 2 research update reads the event properly. Herb supply crates rose as their
bundles got cheaper (crate plus bundle stayed near 3.5s a Favor point, the level `wowgold favor` reports).

## 2. The raid kit
Core kit (config/shopping.yaml's core lines) by market day: 23g Nov 27, 57g Dec 9, 34-36g Dec 13-17, 25g Dec 18, 23g
in the last six hours. Dark Rune is the one line rising (1g 31s on Dec 12 to 1g 53s, every day up); it has no herb.

Before the hotfix, the kit's hourly cost against its own 7-day centred median, by Phoenix weekday (hours counted):
Sunday -6.8% (62), Saturday -4.1% (69), Monday -1.1% (63), Wednesday -0.1% (63), Friday +4.1% (49), Thursday +4.6%
(58), Tuesday +4.9% (51). By time of day: midnight to 6 am -5.5%, 6 am to noon -0.9%, noon to 6 pm +2.7%, evening
+4.0%. Three weeks with the raid unlock inside them: three of each weekday, so a lean, not a rule. No range is given
because the hours of one day are not independent draws.

## 3. An evening of tripled prices is an ordinary evening
Goods (20 or more units listed) whose lowest listing reached three times its 10-hour base within the next 16 hours,
and those still at double ten hours on: Dec 10 50 / 18, Dec 12 91 / 45, Dec 14 91 / 37, Dec 15 86 / 29, Dec 16 101 /
36, Dec 17 103 / 33, Dec 18 80 / 35, of about 900 goods. Silithid Chitin, Superior Poultice and Truesilver Skeleton
Key on the evening of Dec 18 are that: bought out near the merchant price, relisted at 5 to 30 times, undercut within
hours while the units listed tripled. Blizzard's Dec 18 hotfix post has no line about the economy.

## 4. Crafts that sell for more than their materials
The planner priced a craft at what a merchant pays. On Dec 19 Enchanting's wands sold on the house for 60s to 1g 26s
over their materials after the cut (Twisted Nether 185, Dreambough 215, Lesser Eternal 245; 7 to 12 counted sales a
day each, 5 to 60 listed), while the path 200 to 219 was Lesser Wizard Oil at a loss of 6s a craft. `wowgold
profession` now prints these under "Crafts that sell on the auction house" (gain of 10% or more of the materials and
2 or more counted sales a day over the last 3 full days). The search itself still counts merchant prices: a few
sales a day cannot take a step's worth of crafts.

## 5. Crafted wands against Classic's disenchant table: an in-game test, not a finding
Classic's table for a green weapon (essence 75%, dust 20%) prices a Greater Magic Wand (item level 23) at about 10s
of Lesser Astral Essence and dust; it lists at 2s 32c, about 440 units, 160 counted sales a day. A Dreambough Wand
reads 1g 81s against 1g 60s of materials. Weapons were never observed on Forever (the addon's table is armor), and a
gap this wide that nobody closes argues that Forever's wands do not disenchant this way. Twenty wands (46s) settle
it; the result belongs in `research/tailoring-2026-12-14/data/forever_disenchant_observed.json`.

## What was not found
Three lesser essences against one greater are within the 5% cut for all five pairs. Potions sell under the listed
recipe's herb cost before and after the hotfix, so brewing does not set their price. Nothing in leather, cloth or
enchanting materials moved with the hotfix.
