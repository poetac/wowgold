# What follows a jump, and a dump: seven houses, one market day

Written 2026-11-29. Data: every item's hourly rows on all seven collected houses for market day 2026-11-28 (10:00 UTC
Nov 28 to 10:00 UTC Nov 29), 24 snapshots a house, about 990,000 item-hours, from the `archive-2026-11` release.
Script: `research/studies/relists_and_dumps.py`. Nothing raw is kept here: counts, shares and medians, and one
item's hourly lows that the data branch already carries.

This is the first study that uses the other six houses. It asks two things the plan acts on every day and had never
measured: what a seller can expect right after the lowest listing jumps, and whether a cheap listing is worth buying.

## What it found

1. **A just-jumped lowest listing is a price few buy at.** On items that sell steadily, a post at the jumped price
   sold nothing in the six hours after in 51% to 87% of 389 jumps (the range is what the hourly
   estimate cannot tell apart, see Method), and less than half a usual hour's units in at least 76%.
2. **Most of the jump is gone in six hours.** The median jump was 2.6x the level before. Three hours on the
   lowest listing was a median 1.48x that level, six hours on 1.32x. Jumps start a little under an item's
   usual price (a median 0.93x its median low of the day), and six hours on the lowest listing stood at 1.12x
   that usual price.
3. **Pricing under the jump did no better.** Posting at 1.3x the old level sold more often and earned less per unit
   than posting at the jumped price, on every house. Posting at the jumped price was worth about the same as not
   posting and matching the lowest listing six hours later: it mostly sits, and it wins when the price holds.
4. **Buyers thin out fast above the usual price.** With the lowest listing 1.1x to 1.3x an item's usual low for a
   whole hour, about half a usual hour's units sold; at 1.5x to 2x, a quarter; at 3x or more, almost nothing.
5. **A cheap listing is worth a trip only when it is deep.** Bought 20% to 35% under the last hour's low and sold
   three hours later, the median result after the cut was about nothing. From 35% under it paid. The dumps with the
   most money on the table were the worst: more than half made nothing.

## What it changes

- **The plan's posting price: nothing.** It stays "match the lowest listing" (`plan._post_price`). The evidence does
  not favour pricing under a jump.
- **The plan's sell lines: one sentence.** When the price to match is a fresh jump (`analytics.jumps`, the
  definition below, seen in the last six hourly snapshots and still 1.5x the old level or more), the line says
  what followed such jumps here, so that a post that mostly sits is not counted as gold in hand. First case, the
  morning this was written: "Small Egg x80 at 9s 45c, bet target hit", three hours after the lowest listing stood
  at 4s 15c. The sentence: "The lowest listing jumped from about 4s 15c 3 hours ago. After such a jump (seven houses,
  Nov 28) nothing sold at the new price in six hours half the time or more, and the price typically ended
  near 5s 40c. This may sit; a lower price did no better."
- **The bargain rule: nothing yet.** `betting.is_snipe` asks for a lowest listing under 70% of the usual lowest
  with few units at it, and `bargains` for 5s or more to make. Result 5 agrees with the floor and warns about the
  ranking (largest profit first). The study's dump is measured against the hour before, the rule against a week:
  the rule needs its own test, on its own definitions, once a week of archives exists.

## Method

**Jump.** The lowest listing is 1.8x or more the median lowest listing of the three hourly snapshots before, the
hour before was under 1.5x, and the item had 5 or more listings and 20 or more units listed then. A "steady seller"
sold 20 or more units in a usual hour: the median of the hourly sales estimate over up to six hours before the jump.

**Relist.** Production's stricter event (`analytics.reset_events`): the lowest listing at least doubles in an hour in
which a quarter of what was listed sold, and the book afterwards is mostly new listings at one price. It misses a
bottom layer bought over two hours (Small Eggs on house 114, three times in this day), which is why the looser jump
is the one followed here.

**What a post could sell.** The hourly estimate counts units gone from the book the hour started with. A post at
price P sells before anything dearer, so:
- at least: what the estimate counts in hours in which no listing stood under P at the hour's start and at its end;
- at most: what it counts in hours that started with no listing under P (those units were all listed at P or more).

The estimate counts a cancelled listing as sold, and sellers who are undercut cancel and repost. So "at most" is
generous, and a zero is a zero either way.

**Three ways to post**, for a seller who is at the house in the hour of the jump and has one chance: match the jumped
lowest listing; "near", 1.3x the level before; or wait and match the lowest listing six hours later. Per unit, after
the 5% cut, in units of the level before the jump. A post sells the "at least" amount; what is left after six hours
is valued at the lowest listing then. Lots are sized in usual hours of the item's sales.

**Demand curve.** Steady sellers only (20+ units sold in the item's median hour of the day, 12+ measured hours). Each
hour is filed by where the lowest listing stood against the item's median low of the day, and counts only when it
stood in the same band at the hour's start and end.

**Dump.** The lowest listing falls 20% or more below the hour before, on an item with 5+ listings and 20+ units that
was at its usual level (within 25% of its median low over up to six earlier hours), and the cheap layer is thin: the
units within 5% of the new low are at most 5% of what is listed. Bought 2.5% over the dump's lowest, sold by matching
the lowest listing three hours later, after the cut.

## Numbers

### The houses

| house | snapshots | items | relists | jumps | dumps | nothing sold at the new level in the hour after a jump | jumps back within 20% in 6 h | dumps back within 5% in 3 h |
|---|---|---|---|---|---|---|---|---|
| 111 | 24 | 7,407 | 131 | 424 | 1,025 | 82% | 52% | 33% |
| 113 | 24 | 7,287 | 172 | 597 | 873 | 82% | 47% | 30% |
| 114 (his) | 24 | 7,342 | 149 | 508 | 1,009 | 82% | 49% | 32% |
| 116 | 24 | 5,737 | 71 | 144 | 203 | 84% | 30% | 31% |
| 117 | 24 | 5,942 | 91 | 167 | 265 | 84% | 34% | 34% |
| 120 | 24 | 6,086 | 66 | 145 | 281 | 79% | 37% | 36% |
| 124 | 24 | 6,459 | 112 | 250 | 449 | 70% | 43% | 32% |

"Nothing sold at the new level": in the hour after the jump the estimate counted no sale made while the lowest
listing stood at 1.5x the old level or more (it fell back within the hour, or it stood and nothing sold). All
items, steady or not.

### After a jump

| | events | items | median jump | still 1.5x or more an hour later | nothing sold at the new level in that hour | back within 20%: in 3 h | in 6 h | median price after 1 h | after 3 h |
|---|---|---|---|---|---|---|---|---|---|
| all jumps | 2,235 | 1,139 | 2.7x | 81% | 81% | 26% | 45% | 2.15x | 1.85x |
| jumps on steady sellers | 558 | 296 | 2.6x | 68% | 67% | 44% | 66% | 1.82x | 1.48x |
| relists (production's definition) | 792 | 592 | 3.8x | 89% | 82% | 17% | 32% | 2.86x | 2.17x |
| relists on steady sellers | 122 | 101 | 3.2x | 77% | 65% | 36% | 56% | 2.03x | 1.53x |

### A post at the jumped price, six hours on (steady sellers)

| house | jumps followed 6 h | nothing sold at the jumped price in 6 h: at least | at most | under half a usual hour's units sold, at least | lowest listing 6 h on, against the level before (median) | against the day's median low | match minus near, lot of one usual hour |
|---|---|---|---|---|---|---|---|
| 111 | 76 | 63% | 88% | 84% | 1.27x | 1.14x | +0.20 ± 0.07 |
| 113 | 121 | 56% | 88% | 81% | 1.33x | 1.14x | +0.71 ± 0.33 |
| 114 (his) | 112 | 41% | 86% | 68% | 1.23x | 1.12x | +0.18 ± 0.04 |
| 116 | 10 | 50% | 70% | 70% | 1.37x | 1.02x | +0.39 ± 0.18 |
| 117 | 19 | 32% | 84% | 63% | 1.67x | 1.09x | +1.36 ± 0.78 |
| 120 | 21 | 62% | 95% | 86% | 1.38x | 1.06x | +0.27 ± 0.12 |
| 124 | 30 | 47% | 80% | 73% | 1.50x | 1.04x | +0.66 ± 0.29 |
| all seven | 389 | 51% | 87% | 76% | 1.32x | 1.12x | +0.45 ± 0.11 |

In the first hour alone nothing left the book at all after 55% of these jumps, on items that usually sell 20 or
more units an hour.

### Three ways to post (steady sellers, 389 jumps followed for six hours)

Per unit, in units of the level before the jump, after the cut.

| lot, in usual hours of the item's sales | match: mean | median | sold out | near (1.3x the old level): mean | median | sold out | wait: mean | median | match minus near (mean, with its standard error) | match better | near better |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.5 | 1.65x | 1.27x | 10% | 1.19x | 1.24x | 55% | 1.60x | 1.25x | +0.47 ± 0.11 | 46% | 17% |
| 1.0 | 1.65x | 1.27x | 9% | 1.19x | 1.24x | 45% | 1.60x | 1.25x | +0.45 ± 0.11 | 46% | 16% |
| 2.0 | 1.63x | 1.27x | 6% | 1.21x | 1.24x | 36% | 1.60x | 1.25x | +0.42 ± 0.11 | 45% | 14% |

"Match better" and "near better": by more than 0.02 of the old level; the rest came out the same. The means are
carried by the jumps that held; the medians are within a few percent of each other. The same over three hours
(474 jumps):

| lot, in usual hours of the item's sales | match: mean | median | sold out | near (1.3x the old level): mean | median | sold out | wait: mean | median | match minus near (mean, with its standard error) | match better | near better |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.5 | 2.04x | 1.45x | 9% | 1.62x | 1.24x | 42% | 2.06x | 1.41x | +0.43 ± 0.05 | 49% | 9% |
| 1.0 | 2.05x | 1.45x | 8% | 1.65x | 1.24x | 32% | 2.06x | 1.41x | +0.39 ± 0.05 | 47% | 8% |
| 2.0 | 2.05x | 1.44x | 5% | 1.72x | 1.24x | 23% | 2.06x | 1.41x | +0.33 ± 0.04 | 44% | 7% |

### Units sold by where the lowest listing stood

| lowest listing against the item's usual low, all hour | item-hours | items | units sold, as a share of a usual hour (median) | hours with no sale |
|---|---|---|---|---|
| under 0.9x | 2,475 | 318 | 116% | 13% |
| 0.9x to 1.1x | 12,191 | 419 | 100% | 14% |
| 1.1x to 1.3x | 1,472 | 313 | 54% | 23% |
| 1.3x to 1.5x | 286 | 131 | 38% | 27% |
| 1.5x to 2.0x | 340 | 126 | 26% | 34% |
| 2.0x to 3.0x | 141 | 66 | 40% | 26% |
| 3.0x or more | 97 | 49 | 2% | 48% |

The 2x to 3x row is thin (141 hours on 66 items) and out of line with its neighbours: noise until more days say
otherwise.

### Dumps

| dump | events | units at the dump (median) | cheap layer gone an hour later | an even lower listing an hour later | back within 5% of the old low in 3 h | lowest listing 3 h later, against the old low | bought at the dump, sold at the lowest listing 3 h later, after the cut (median) | share that made anything |
|---|---|---|---|---|---|---|---|---|
| all | 4,105 | 3 | 55% | 23% | 32% | 0.80x | +8% | 56% |
| 20 to 35% under | 2,578 | 3 | 52% | 24% | 31% | 0.81x | +2% | 52% |
| 35 to 50% under | 806 | 3 | 60% | 22% | 30% | 0.79x | +22% | 62% |
| 50% or more under | 517 | 2 | 58% | 16% | 33% | 0.77x | +78% | 68% |
| 50s or more on the table | 625 | 3 | 45% | 32% | 21% | 0.73x | -7% | 44% |

"On the table": the old low after the cut, less the dump's price, times the units at the dump. Those 625 are mostly
dear items (a median 37s 63c of margin a unit on 3 units), where the lowest listing moves 30% from one seller to the
next: the old low was one seller's price, not a level.

### Small Eggs on house 114, the day's three jumps

| jump seen (UTC) | lowest listing before | jumped to | gone from the book in the jump's hour | sold in the hour after | lowest listing 1 h on | 3 h on |
|---|---|---|---|---|---|---|
| Nov 28, 16:26 | 2s 17c | 4s 12c | 167 | 0 | 2s 99c | 2s 30c |
| Nov 29, 02:26 | 4s 49c | 11s 50c | 54 | 0 | 6s | 4s 25c |
| Nov 29, 07:26 | 4s 15c | 8s | 830 | 0 | 7s 50c | (day ended) |

"Lowest listing before": the median of the three hours before, as in the definition. The units gone in the jump's
own hour are the buyout, not buyers at the new price; before the second jump the bottom of the book was bought over
two hours (631 and 966 units) and 3,275 units were listed new in the jump's hour. In the second hour after the third
jump the estimate counted 51 sold, 2 of them certain. An earlier note in `docs/STATUS.md` said "54 and 0 units sold"
in the first hour after two of these; the 54 were the buyout hour. Corrected there.

## What this cannot say

- **One day.** A Saturday, 24 days after launch, with no event. Hour-of-day and day-of-week effects are in here
  unseparated. The seven houses agree on the direction of the jump results and on the first step of the demand
  curve (22% to 59% of a usual hour at 1.1x to 1.3x); above 1.3x a single house is too thin to read. Seven houses
  do not make a second day.
- **Sales are estimates.** In the first production hours that measured it, 7% to 17% of the estimate's sales were
  certain (units taken from a listing still there); the rest are listings gone from the bottom, sold or cancelled.
  The ranges above are what that leaves open. The second raw snapshot kept since Nov 29 will show how much is real.
- **The baselines look ahead or look short.** The demand curve's "usual low" is the whole day's median, which no one
  knows in the morning: fine to describe, not to act on. A jump's "level before" is three hours, and jumps start
  from slightly cheap hours, so part of the way back is the baseline correcting.
- **The three-way comparison assumes he can repost.** What is left of a post is valued at the lowest listing six
  hours later. The owner is at the house about once a day: for him a post that sits is sold a day later at a price
  this day's data does not reach. An expired post also loses its deposit.
- **The ± is too small.** It is a plain standard error over events. The same item jumps several times and the same
  sellers move several items, so the events are not independent.
- **Which items are "steady" rests on the same estimate.**

## Nov 30: the same on a second day

Market day 2026-11-29 (a Sunday) closed at 10:00 UTC on Nov 30 and its seven archives went through the same script,
alone and pooled with Nov 28. Nothing was tuned between the two days. The second day repeats the first nearly number
for number; the one figure that moved is how far the lowest listing has come back six hours after a jump.

| steady sellers, jumps followed for six hours | Nov 28 | Nov 29 | both days |
|---|---|---|---|
| jumps (items) | 389 (245) | 369 (236) | 758 (354) |
| nothing sold at the jumped price in six hours | 51% to 87% | 55% to 90% | 53% to 88% |
| under half a usual hour's units sold, at least | 76% | 79% | 78% |
| lowest listing six hours on, against the level before (median) | 1.32x | 1.21x | 1.26x |
| the same against the day's median low | 1.12x | 1.06x | 1.09x |
| match minus near, lot of one usual hour (mean, standard error) | +0.45 ± 0.11 | +0.27 ± 0.05 | +0.37 ± 0.06 |
| houses where match minus near is above zero | 7 of 7 | 7 of 7 | 7 of 7 |
| match better / near better / the same | 46% / 16% / 38% | 38% / 21% / 40% | 43% / 18% / 39% |
| per unit, median: match, near, wait | 1.27x, 1.24x, 1.25x | 1.17x, 1.24x, 1.15x | 1.23x, 1.24x, 1.19x |

House 114 alone, both days (207 jumps): nothing sold in 46% to 85%, the lowest listing six hours on a median 1.20x the
level before, match minus near +0.18 ± 0.03.

What holds, so the plan's sentence stays as it is (`plan.JUMP_STUDY`): after a jump on a steady seller nothing sells
at the new price in six hours half the time or more; the price ends near 1.3x the old level (1.26x over both days:
the constant is refreshed with the full week, as planned); and a post at 1.3x the old level earned less on average
than a post at the jumped price on every house, on both days.

What the second day adds: **the average and the typical case do not agree.** The mean favours matching because
of the jumps that hold: fewer than one matched post in ten sells out, at a median 2.6x the old level. The medians
are level across the seven houses (matched against near: 1.27x and 1.24x on Nov 28, 1.17x and 1.24x on Nov 29). On
house 114 the post at 1.3x the old level had the better median on both days (1.24x against 1.17x and 1.12x): it sold
out within six hours 45% and 40% of the time, where the matched post mostly sat and what was left of it was worth
the faded price. A seller who posts many small lots and can wait takes the mean; a seller who is at the house once a
day and wants the gold this week is closer to the median. The plan keeps "match the lowest listing" for now. The
posting rule frozen on Nov 30 in the private lab (five rows, one of them for a fresh jump) gets its first clean test
on market day Nov 30, and that test, not this table, decides whether the plan's posting price changes.

The other tables, same definitions:

| | Nov 28 | Nov 29 | both days |
|---|---|---|---|
| all jumps: events, median size | 2,235, 2.7x | 2,056, 2.7x | 4,291, 2.7x |
| steady sellers: back within 20% in three hours, in six | 44%, 66% | 43%, 67% | 43%, 67% |
| relists (production's definition): events, back within 20% in three hours | 792, 17% | 805, 16% | 1,597, 17% |
| units sold against a usual hour with the lowest listing at 1.1x to 1.3x the usual low (median) | 0.54 | 0.64 | 0.58 |
| at 1.5x to 2x | 0.26 | 0.29 | 0.28 |
| at 3x or more | 0.02 | 0.00 | 0.00 |
| dumps 20% to 35% under the last hour's low: events, sold three hours on, median net per unit | 2,578, +0.02 | 2,574, +0.04 | 5,152, +0.03 |
| dumps 35% to 50% under | 806, +0.22 | 792, +0.21 | 1,598, +0.21 |
| dumps 50% or more under | 517, +0.78 | 570, +0.82 | 1,087, +0.79 |

Two days of one weekend are still one kind of day. The week (Nov 28 to Dec 4) and the split by hour remain the next
step, and the caveats above stand: the sales are estimates (the first sales check on a raw pair, Nov 29 10:26 to
11:26 UTC on house 114: 21% of the units counted as sold were certain, 9% by value; see `docs/STATUS.md`), and the
± is too small.

## Rerun

Download the archives for the days wanted (release `archive-YYYY-MM`, assets `h<house>_<day>.csv.gz`, kept 30 days)
into an empty directory outside the repo, then:

    PYTHONPATH=src python research/studies/relists_and_dumps.py --dir <that directory> --names <data worktree>/static/items.jsonl > out.json

The script pools every day it finds. Next: the same over a full week (seven houses, Nov 28 to Dec 4), split by hour
of day, and the bargain rule tested on its own definitions.
