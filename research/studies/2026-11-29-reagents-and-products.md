# Reagents and what they make: who moves whom?

Study of Nov 29, 2026. Script: `research/studies/reagents_and_products.py`. Open questions and the tests that are
still to come: `research/AGENDA.md`.

## The idea
The owner, Nov 29: a crafted good and its reagents are tied together, so the price and the listed quantity of herbs
should say where potions go, and the other way round, in every profession. If that holds, there are rules of thumb
that beat the market.

## The short answer, after one day of data
1. **The tie is there in the level, loosely.** Across the seven houses, a recipe that costs 10% more shows up as
   3.4% in the product's price (2.8% to 4.1%), and as 6.5% once the hour-to-hour noise in the cost is corrected
   (5.2% to 7.8%). Tailoring passes the most on (slope 0.54), Alchemy and Engineering the least (0.25 and 0.27).
   More than half of all crafted goods (53%) sell for less than their reagents: they are made for skill points.
2. **The other side of the recipe did not say where a price goes next.** Within 15 hours, reagents 10% dearer
   than elsewhere added 0.5% to the product (0.0% to 0.9%), and a product 10% dearer added 0.2% to its reagents
   (-0.1% to +0.4%). Fitted on six houses and scored on the seventh, knowing the reagents' cost did not improve the
   ranking of the products' moves at all (0.332 against 0.331).
3. **What did say where a price goes: the item's own gap to the other houses.** A price out of line with the same
   item elsewhere closed 28% of the gap in about 15 hours (25% to 32%), crafted or not. This ranked the moves on
   every one of the seven houses when that house was held out (0.33 on average, 0.30 on house 114).
4. **And its own listed quantity.** When the quantity listed grew 10% during the morning, the price was 0.8% lower
   by night (0.6% to 1.1%). When it grew 30% or more, the price rose in 35% of cases against 41% when the quantity
   held; when it fell 30% or more, in 51%.
5. **A fat crafting margin is closed by the product falling.** Where a margin was 10% fatter than on the other
   houses, the product lost 2.2% (1.8% to 2.5%) and the reagents gained 0.7% (0.3% to 1.0%). In the fattest tenth
   the product fell in 72% of cases, by 14% at the median. This is point 3 seen from the recipe: each side comes
   back to its own norm.

So the first reading is against the idea as a timing signal at the scale of a day, and for two neighbours of it:
compare each good with itself on the other houses, and watch its own supply. Whether reagents lead products over
days rather than hours is not answered yet: the clean data is two days old.

## Data
- Hourly snapshots of every item on seven houses for market day Nov 28 (10:00 UTC Nov 28 to 10:00 UTC Nov 29, a
  Saturday): Horde Normal (114, the owner's), Alliance Normal (111), the neutral house of his realm (117), Horde
  PvP (113), RP (120), RP-PvP (124) and the neutral PvP house (116).
- Recipes: Forever's own recipe list (every profession). Reagents a merchant sells count at his price.
- 4,320 crafted goods priced with their recipe (house by good; 1,127 goods). The comparisons need a good on at
  least four houses: 3,070 rows, 569 goods. All liquid items (10+ listings, 50+ units): 3,862 rows, 690 items.
- House 114's daily history since Nov 6 (Auctionator scans, then the API) for the day-scale test.

## Design
State in the day's first six hours (3 to 9 am Phoenix), base price in the next three (9 am to noon), outcome in the
day's last four (11 pm to 3 am). A window's price is the median of its hourly market values (the mean of the
cheapest 15% of units), so one odd hour cannot sit on both sides of a comparison. Everything is measured against
the same item on the other houses at the same time, and each house's own level is taken out. Ranges are 90%, from
resampling whole items. Held out means fitted on six houses and scored on the seventh.

## The numbers

### Level (L1)
| goods | slope of product price on reagent cost | 90% range | goods |
|---|---|---|---|
| all | 0.35 | 0.29 to 0.42 | 576 |
| all, cost noise corrected | 0.66 | 0.53 to 0.79 | 574 |
| Tailoring | 0.54 | 0.30 to 0.80 | 92 |
| Leatherworking | 0.37 | 0.26 to 0.51 | 113 |
| Cooking | 0.35 | 0.22 to 0.51 | 55 |
| Blacksmithing | 0.34 | 0.16 to 0.51 | 86 |
| First Aid | 0.28 | 0.00 to 0.39 | 21 |
| Engineering | 0.27 | 0.15 to 0.41 | 69 |
| Alchemy | 0.25 | 0.11 to 0.38 | 109 |

The correction uses the cost measured 15 hours later in place of the morning's (a second look at the same thing),
which removes the pull toward zero that noisy hours cause.

### Who closes the gap (L2), about 15 hours
| what was out of line in the morning | product's move | reagents' move |
|---|---|---|
| the product, per unit of its own gap | -0.28 (-0.32 to -0.25) | +0.02 (-0.01 to +0.04) |
| the reagents, per unit of their gap | +0.05 (0.00 to +0.10) | -0.23 (-0.30 to -0.14) |

### Quantities (L3)
| what was known in the morning | product's move per unit (logs) | 90% range |
|---|---|---|
| more of the product listed than elsewhere | -0.039 | -0.057 to -0.022 |
| the product's listed quantity growing | -0.112 | -0.139 to -0.084 |
| more of its main reagent listed than elsewhere | -0.020 | -0.039 to 0.000 |
| the reagent's listed quantity growing | -0.013 | -0.035 to +0.009 |
| the product selling faster than elsewhere | +0.005 | -0.008 to +0.018 |
| the reagent selling faster than elsewhere | -0.008 | -0.021 to +0.003 |

For a reagent (1,089 rows, 179 reagents): its own gap -0.27 (-0.36 to -0.16), its own listed quantity -0.05
(-0.09 to -0.01); the state of the goods it goes into (how dear they are, how fast they sell, how much is listed)
added nothing, and held out it made the ranking worse (0.24 fell to 0.20).

### Held out (L4): rank correlation of the predicted and the real move on the house left out
| model | crafted goods | all liquid items |
|---|---|---|
| own price gap only | 0.332 (7 of 7 houses above zero) | 0.333 (7 of 7) |
| plus the reagents' cost | 0.331 | |
| quantities only | | 0.181 (7 of 7) |
| price gap and quantities | 0.349 | 0.340 (house 114: 0.297 becomes 0.328) |

### Could the gap be traded? (X1)
Buying at the base price what was cheap against the other houses and selling 15 hours later, after the 5% cut
(deposits and unsold listings not counted):

| bought | cases | beat the cut | median | best quarter above |
|---|---|---|---|---|
| any liquid item | 6,682 | 25% | -6.8% | -0.4% |
| 10%+ below the other houses | 1,053 | 41% | -5.0% | +19% |
| 20%+ below | 744 | 44% | -5.0% | +27% |
| 40%+ below | 419 | 45% | -5.0% | +32% |

The median is exactly the cut: for most cheap items the price had not moved 15 hours later. The gap nearly doubles
the odds, and it is not yet a rule to buy on.

### Day scale, house 114 (D1)
The existing study in `costpush.py`, rerun on 15 comparable days and 1,207 crafted goods: still no verdict. Cost
to product over 3 days: -0.18 (-0.44 to +0.09); over 7 days +0.24 (-0.06 to +0.54). Product to reagents after a 15%
jump, 3 days: +1.4% (-0.1% to +3.3%), down from the +2.0% of the first reading (docs/STRATEGY.md). The scans are the limit: about half of a
3-day move in them is noise. Changes in listed quantity added nothing consistent.

## Three connections found on the way
- **Goods named by a Craftsman's Writ are the busy goods.** The 135 named goods sell twice as much as the other
  809 goods of their professions (1.7 to 2.5 times) at margins 10% fatter (4% to 17%). On houses where the writ is
  listed more, the good sells more and is cheaper, which points to busy professions as much as to writs creating
  demand. The cause is open.
- **Supply has a daily tide.** Listed quantity is lowest near 7 am Phoenix (14:00 UTC) and highest near 10 pm
  (05:00 UTC), 43% apart, and the seven houses agree (0.93). An hour sees about 3% of the day's sales from 4 to 8 am
  Phoenix and about 5% in the evening. Prices looked about 5.5% higher from 9 am to noon than at 10 pm once the
  day's drift is taken out, but the houses agree only loosely on that (0.47) and it is one Saturday.

- **The Alliance house of his realm leads his own, a little.** For 1,259 items liquid on both, 5% of the Alliance
  house's move over the last six hours showed up on the Horde house over the next six (2% to 10%). A house of
  another realm said nothing (-1%, range -5% to +2%), and the Horde house did not lead the Alliance one (-1%,
  range -4% to +2%). Small, one day, and the kind of link the neutral house would explain.

## What this does not show
- Anything beyond 15 hours on clean data. One day cannot tell a habit of the market from that Saturday.
- That the house gap can be traded after costs. Under half of the cheap cases beat the cut.
- That reagents never lead products. A cost push over days, the raid unlock on Dec 9 included, is exactly what the
  next two weeks of archives can show. The test is written down in the agenda before the data exists.

## Rerun
```
PYTHONPATH=src python research/studies/reagents_and_products.py --archives <dir of h*_*.csv.gz> --data <data copy>
```
The script picks up every full market day in the directory and reports the 1, 2, 4 and 7 day outcomes as soon as
the days exist.
