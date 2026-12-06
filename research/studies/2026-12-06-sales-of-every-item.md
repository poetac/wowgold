# Sales of every item: how wrong was "30% of the listing sells a day"?

Study of Dec 6, 2026. Script: `research/studies/sales_of_every_item.py`. A measurement of the rule the tools used
until Dec 6, not a test of an idea: it was written after an earlier draft's first numbers had been seen, so nothing
in it was stated in advance. Read on a copy of the data branch of Dec 6, 00:40 UTC: seven houses, market days Nov 28
to Dec 4 (Nov 27 has two measured hours and is left out). Days counted the current way (Dec 1 on) carry the
reading; Nov 28 to 30 stand beside it.

## Why
Until Dec 6 the tools had a sales count only for the goods house 114 follows hour by hour: 1,104 of the 7,514 goods
in its market view. For the other 6,410 the tools guessed that 30% of what is listed sells a day (bet sizes and
the swing gate's confidence, a craft's and a gathered good's sales a day, a wager's trust), or knew nothing: the
spike model read them as thin, the plan gave no sales a day and sold in one piece, the market page left Sells/day
blank and the goods out of its liquid filter, and research saw no gold traded. Since Nov 27 the daily rows count
every good's sales on every house the way the hourly rows do. From Dec 6 the tools read that count
(`auctionator.daily_sales`). This is how far the guess was from it, and what the count rests on.

## The short answer
1. **For goods the guess was far too low: five times in total, twice for the typical good, and off by two times
   or more on three goods in four, either way.** On the seven houses, goods (everything but gear and recipes) sold
   153% of their listing a day (90%: 134% to 173% with goods and days resampled, 144% to 162% on the four days).
   The typical good sold 62%. The guess was twice the count or more on 24% of goods and half of it or less on 51%.
2. **For gear and recipes the guess was close, a little low.** Gear sold 38% of its listing a day (36% to 41%),
   recipes 36% (34% to 38%); the typical gear item 29%, the typical recipe 36%. Gear's count is an upper reading:
   every listing is one auction, and one that leaves with time on the clock counts as sold, cancelled or not.
3. **By price band, goods**: under 1s 122%, 1s to 10s 220%, 10s to 1g 185%, 1g to 10g 120%, 10g to 100g 129%. Only
   the 20 goods of 100g and over sit at the rule (35%, 24% to 44%). Trade Goods 242%, Consumables 115%. The reading
   holds day by day (goods 153%, 156%, 142%, 160% on Dec 1 to 4) and house by house (133% to 164%).
4. **How much of it is certain.** Units taken from a listing that is still there are certain sales: for goods 23%
   of the listing a day, under the guess. The rest are whole listings gone from the front of the book, sold or
   taken back. The true share lies between the two; 153% is the count the hourly view has always used for the
   goods it follows, so the fill adds no new kind of number.
5. **The count says the next day far better than the guess.** Every market day from Dec 1 on every house, read
   from the seven days before it as the tools would have: log error 0.54 for the count, 0.86 for the guess. In all,
   the next day sold 1.11 units for each unit the count said, and 5.12 for each unit the guess said. Of the days a
   good sold 20 or more, the count had put 87% at 20 or more a day and the guess 73%.
6. **On house 114 now**, the 6,410 goods described from daily rows, guess against count, a day in all: goods
   340,266 against 971,759 (ammunition carries most of it: Sharp Arrow 43,588 against 121,655); gear 30,733 against
   37,061; recipes 4,890 against 6,610. The middle guess and the middle count sit close for goods (16.8 and 16.1 a
   day) and apart for gear (4.2 and 2.5), but good by good the guess was off by two times or more on 68% of the
   goods, 61% of the gear and 33% of the recipes.

## The guess against the count, by kind and price band
Share of the listing counted sold a day, Dec 1 to 4, seven houses; ranges 90% (rule 7 of `research/AGENDA.md`: goods
and days resampled together, and a t-interval on the four per-day readings). "Typical" is the median over a house's
goods of their own share. "Guess 2x high": goods whose share is 15% or less, where the guess said twice the count or
more; "2x low": 60% or more. The verdict says the rule is off only when both day-level ranges leave 30% outside.

| kind | price band | goods | share | goods and days | t on the days | certain | typical | guess 2x high | guess 2x low | Nov 28 to 30 | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| goods | all | 2,095 | 153% | 134% to 173% | 144% to 162% | 23% | 62% | 24% | 51% | 136% | rule too low |
| goods | under 1s | 300 | 122% | 100% to 146% | 113% to 132% | 24% | 60% | 26% | 50% | 102% | rule too low |
| goods | 1s to 10s | 738 | 220% | 201% to 239% | 212% to 227% | 18% | 70% | 27% | 53% | 209% | rule too low |
| goods | 10s to 1g | 631 | 185% | 171% to 198% | 175% to 195% | 21% | 71% | 21% | 54% | 177% | rule too low |
| goods | 1g to 10g | 314 | 120% | 103% to 133% | 115% to 124% | 17% | 49% | 19% | 42% | 117% | rule too low |
| goods | 10g to 100g | 92 | 129% | 103% to 150% | 120% to 137% | 11% | 42% | 27% | 37% | 139% | rule too low |
| goods | 100g and over | 20 | 35% | 24% to 44% | 25% to 45% | 0% | 0% | 56% | 9% | 39% | not shown |
| gear | all | 4,970 | 38% | 36% to 41% | 38% to 38% | 0% | 29% | 34% | 25% | 41% | rule too low |
| gear | under 1s | 52 | 37% | 27% to 48% | 34% to 41% | 0% | 23% | 39% | 14% | 39% | not shown |
| gear | 1s to 10s | 674 | 47% | 42% to 53% | 46% to 49% | 0% | 31% | 32% | 25% | 53% | rule too low |
| gear | 10s to 1g | 2,071 | 35% | 31% to 38% | 34% to 36% | 0% | 24% | 38% | 22% | 38% | rule too low |
| gear | 1g to 10g | 1,775 | 36% | 33% to 40% | 34% to 38% | 0% | 31% | 32% | 26% | 37% | rule too low |
| gear | 10g to 100g | 336 | 51% | 48% to 54% | 49% to 52% | 0% | 47% | 20% | 39% | 60% | rule too low |
| gear | 100g and over | 62 | 47% | 40% to 53% | 44% to 50% | 0% | 36% | 26% | 31% | 57% | rule too low |
| recipes | all | 737 | 36% | 34% to 38% | 34% to 39% | 0% | 36% | 19% | 26% | 43% | rule too low |
| recipes | 1s to 10s | 56 | 37% | 31% to 43% | 32% to 42% | 0% | 34% | 18% | 19% | 44% | rule too low |
| recipes | 10s to 1g | 299 | 33% | 31% to 35% | 30% to 36% | 0% | 32% | 20% | 21% | 41% | not shown |
| recipes | 1g to 10g | 256 | 39% | 36% to 42% | 38% to 40% | 0% | 39% | 17% | 31% | 44% | rule too low |
| recipes | 10g to 100g | 105 | 48% | 44% to 52% | 45% to 51% | 0% | 45% | 20% | 33% | 54% | rule too low |
| recipes | 100g and over | 19 | 53% | 43% to 64% | 44% to 63% | 0% | 45% | 17% | 36% | 57% | rule too low |
| Trade Goods | all | 407 | 242% | 227% to 256% | 229% to 254% | 18% | 150% | 5% | 82% | 224% | rule too low |
| Consumables | all | 809 | 115% | 108% to 122% | 110% to 121% | 21% | 75% | 15% | 57% | 107% | rule too low |

(The two recipes under 1s are left out of the table.) The high count (`sold_hi`) reads 216% for goods and about
250% for gear and recipes; the tools read the low count.

## What the guess did to the tools, and what the count does now
The pipeline on the same data copy, the clock pinned at Dec 6, 01:00 UTC: origin/main against this change.
- **Market view**: a count for 1,104 of 7,514 goods, now all 7,514 (6,410 from daily rows). The 1,104 hourly rows
  did not change in any figure: count, gold traded, prices.
- **Market page** (2,998 rows): Sells/day on 960, now on all; the liquid filter (20 or more a day) shows 871 goods
  where it showed 619 (materials 557 to 662, gear 55 to 185, recipes 7 to 24); gold traded above 0 on 2,848 rows
  where it was on 952.
- **Best bets** (ten): the guess held every uncounted good's swing confidence at 0.52 and said "estimated from
  listings". Waylaid Crate: Flowering Expert Herbs, guessed at 558 a day, counts 2,132: confidence 0.77, score 0.32
  to 0.47. Three swings on counted goods come in: Rough Blasting Powder (8,208 a day, guessed 878), Windstone (463,
  guessed 170), Crocolisk Meat (1,704, guessed 205). Three go: Cat Carrier (Corrupted Kitten) and Seed Hybridizer
  (hourly goods, unchanged, now ranked below), and Mechanical Squirrel Box (guessed 20 a day, counts 29: by the
  scoring rule its confidence becomes 0.60 and its score 0.373, just under the last swing kept, 0.374). The four
  event bets keep their seats.
- **Wager cards** (20): the same three swing cards in and out. The crate's card: trust 62 to 70, chance to hit 5% to
  48%, risk high to medium. The spike model read every good without a count as thin; the crate is a liquid good.
- **Crafting**: sales a day changed on 1,481 of 2,173 recipe rows; of the 1,105 profitable ones, up on 464 and down
  on 202. The craft lists keep their recipes and order: Longjaw Mud Snapper 2,312 a day guessed, 13,208 counted;
  Linen Reagent Bag 76 and 161.
- **Gathering**: Raw Loch Frenzy, guessed at 158 a day, counts 56, and falls from second to fifth on the fishing
  list. Robes of Arcana (on Tailoring's next list): 23.7 and 27.2.
- **Plan**: the headline (21 to sell, 0 to buy), the sell list and the alerts are the same. Cook or sell: Mithril
  Head Trout 675 a day guessed, 4,167 counted. A quiet alert on Surgical Tourniquet said "no sales measured yet";
  it says "~38 sell per day". One more bargain (Waylaid Crate: Journeyman Ore).
- **Research**: goods trading 20g a day or more and not on the list: none before (a good without a count traded no
  gold), now four findings with 37 goods (23 consumables, 1 bag, 9 crafting materials, 4 other goods). Forever-only
  goods: 18 before, 19 now and one unnamed item. They wait for the next research update; the owner decides.

So the guess **deflated** the liquid goods the tools never followed (ammunition, meat and fish, blasting powder,
the Waylaid Crates): their sales, their bets' confidence and chance to hit, and every research list that needs gold
traded. It **inflated** thin goods with large listings (Heavy Linen Bandage guessed at 2,300 a day, 113 counted;
Wool Bandage 1,575 and 250; Light Shot 21,610 and 6,628) and most gear (the middle gear item 4.2 a day guessed,
2.5 counted): their crafts' gold a day, their place on the gathering lists and the size of a bet on them.

## What the count rests on
- **One count.** On the goods house 114 follows hour by hour, Nov 28 to Dec 4: 7,745 good-days have both a daily
  row and hourly rows. On the 6,218 where the good was in every snapshot of the day, the daily row is the hourly
  rows' sum every time. Over all 7,745 the daily row is larger on 13.1% (the hour that sold the good out leaves no
  hourly row) and never smaller; in total 1.003 times the hourly rows'.
- **One figure.** `daily_sales` is the hourly view's figure (sales over measured hours, times 24) read from the
  daily rows: a day with under 12 measured hours left out, a measured day without a row 0 from the good's first
  count on, and with three days or more the best day cut to twice the next-best. Against the hourly view on the
  same seven market days, on the 1,108 goods above 0 in both: median ratio 1.000, half between 0.98 and 1.05, 90%
  between 0.90 and 1.30, within 20% on 90%, rank correlation 0.998. Goods under one sale a day in the view read
  higher from the daily rows (median 1.41, 19 goods): their sales are often the last units, sold in an hour that
  leaves no hourly row.
- **Forward, as the tools use it.** 194,666 cases: a good on a house on a market day of Dec 1 to 4, against what the
  daily view said the day before. Log errors with one unit of slack; "per unit said" is what the day sold for each
  unit the figure said.

  | figure | error | bias | sold per unit said | at 20+: reached 20 | days at 20+ it put there |
  |---|---|---|---|---|---|
  | the count (the fill) | 0.538 | +0.109 | 1.11 | 86% | 87% |
  | the same without the cut | 0.561 | +0.200 | 1.11 | 85% | 88% |
  | the median day | 0.539 | +0.041 | 1.14 | 87% | 86% |
  | the 30% guess | 0.859 | +0.084 | 5.12 | 85% | 73% |

  By kind, the count against the guess: goods error 0.61 against 1.26, sold per unit said 1.12 against 5.33; gear
  0.50 against 0.73, 0.93 against 1.21; recipes 0.59 against 0.63, 0.90 against 1.23. Day by day the count's per
  unit said is 1.18, 1.09, 1.05, 1.13 (the guess 5.23, 4.98, 4.93, 5.36): the count runs about a tenth low, the
  same each day. The windows of Dec 1 to 4 still hold days of the older count (Nov 28 to 30).
- **The cut.** It sets to 0 a good that sold on one day of three or more (23,661 cases): the day after, 68% of those
  sold nothing, and the cut lowers their error from 0.51 to 0.36; but in all they sold 37,849 where the uncut
  figure said 21,028. It lowers 32,792 more (a best day over twice the next-best): 1.80 million a day said against
  2.13 million uncut, 2.48 million sold, error 0.72 against 0.76. It is the careful side: the typical good reads
  closer, the goods it touches sell more than either figure says. Wool Bandage on house 114, the case it was made
  for: 3,445 sold on Dec 4, 283 on its next-best day; 680 a day averaged, 250 cut.
- **One more day.** On house 114's goods from daily rows (6,460 with a figure both days), with Dec 4 and without:
  the count crossed 20 a day on 54 goods and 5 a day on 160; the median day on 71 and 212. The count reads 0 on 10%
  of them, the median day on 25%.

The earlier draft took the median day. It says the next day as well (error 0.539 against 0.538) with less bias,
but it is further from the hourly view the tools already trust (within 20% on 76% of goods, 90% between 0.63 and
1.29), moves more with one day, and reads 0 for a good that sold on three days of seven. The count now in the tools
is the hourly view's own figure, so a good reads the same whichever rows describe it.

## Limits
- Four days of the current count. The forward reading is the same days the cut was chosen on: its fit, not a
  held-out result.
- Whole listings gone from the front of the book count as sold. For gear and recipes, one auction a listing, none
  of the count is certain, and relisting counts as sales (`research.find_new_movers` leaves gear and recipes out
  for that reason).
- The one count and the one figure are read on house 114 only, the one house with the whole tracked list.
- The share is of the mean listed quantity on the days a good was listed; a day sold out at its first snapshot
  has no listing and is left out.

## Run it
`PYTHONPATH=src python research/studies/sales_of_every_item.py --data <data copy>` (or `WOWGOLD_DATA`; add
`--no-ranges` for a quick look, `--out file.json` for the numbers). It reads the daily rows of every house and the
hourly rows of house 114, and writes nothing into the data directory. Tested on a planted store
(`tests/test_study_sales.py`). Derived numbers only; no outside prices.
