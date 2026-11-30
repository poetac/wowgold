# What did the people who reset a market make?

Study of Nov 30, 2026 (agenda tests F2 and F2b). Script: `research/studies/what_resetters_made.py`. The accounting
and the rule for the verdict were written into `research/AGENDA.md` before the script was run; this is the first
reading, on one market day of resets, and not a verdict.

## The idea
The owner, Nov 29: buy out a good's whole stock and list it again much higher. The plan already knows what a
*seller* meets after such a jump (`2026-11-29-relists-and-dumps.md`: mostly nothing sells at the new price). This
asks the other side: what did the buyer end up with, above all on thin goods, where nobody may be there to undercut.

## The short answer, after one market day
1. **His price does not hold.** After 98% of 867 resets somebody stood under 90% of the relist price within 24
   hours: within one hour after 53%, within two after 68%. Thin goods are no exception (98%; 45% within an hour,
   57% within two).
2. **Resetting thin goods did not pay.** 127 resets of goods that sold under 20 units a day, on 120 goods: at his
   price nothing sold in 24 hours after 84% of them (kind reading) to 87% (harsh). **One in eight ended ahead: 12%
   (7% to 17%) kind, 9% (5% to 13%) harsh.** The median reset ended 47% under what was paid (34% to 58%), harsh
   53% (43% to 60%). On each of the seven houses the median is under zero; on house 114, 1 of 32 ended ahead.
3. **Most of that median is the deposit, and the direction does not hang on it.** These goods are bought near
   what a merchant pays, so a day's deposit on the units is a median 42% of what they cost. With no deposit
   at all the median is -5% (the cut on what is left) and 13% end ahead.
4. **A quarter of the thin "resets" are not resets.** 32 of the 127 took units listed at or under 1.05 times
   the merchant's price (trousers at 31s 58c where a merchant pays 31s 67c, recipes a few copper under their
   merchant price). Whoever buys those sells them to the merchant, and a seller taking such a listing back looks
   the same. What is listed afterwards is what nobody wanted at that price.
5. **The typical reset and the average reset disagree.** The mean over the 127 is +1% (-40% to +59%), and 87% of
   all gains sit in the three best. Weighted by what each reset cost: -25% (-40% to -17%).
6. **Where it came out about even: books of a handful of listings.** With 3 to 5 listings in the book he bought
   from (109 resets, any speed) half ended ahead under the kind reading (51%, 44% to 59%; median +5%) and a third
   under the harsh (31%; median -15%). With 16 or more listings: 11% and 5%. Thin sales do not protect a reset;
   a nearly empty book does, sometimes.
7. **Followed down, it looks different, and that is not tested yet.** A resetter who posts again under whoever
   undercut him, for as long as a sale still pays (F2b), ended ahead in 30% to 25% of the thin resets (kind to
   harsh), in 58% to 49% on goods selling 20 to 200 a day and in 75% to 50% on goods selling more. Market day
   Nov 28 shaped that second test, so this is its fit, not its result.

## What was measured
- **Data.** Every item's hourly rows on the seven houses, 51 snapshots in a row a house (Nov 28, 07:26 UTC to
  Nov 30, 09:26 UTC). 1,688 resets by production's rule (`analytics.reset_events`), every one with the book of
  the hour before. 867 can be followed for 24 hours (those of market day Nov 28 and of the two hours before it),
  1,501 for six. How fast a good sold before is known for 1,544.
- **What he bought**: the units the hourly count says left the bottom of the book in the reset's hour (a median
  12 units and 75% of the book on thin goods; 158 units on goods selling 200 or more a day).
- **What it cost** is not in the hourly rows. `cost_bounds` brackets it from the book's own columns: the units
  within 10% of the lowest and the cheapest 15% are known outright, every further unit lies between the
  percentile prices around it, and nothing cost more than his relist price. The bracket is tight: the high cost
  is a median 0.3% over the low one on thin goods and 2% on goods selling 200 or more a day.
- **What sold**: in each of the next 24 hours, the units counted as sold while the lowest listing stood at 90% of
  his relist price or more, up to the first snapshot with a lowest listing under that, never more than he bought.
  Each unit pays the lowest listing its hour began with, at most his price, less the cut (5%; 15% on the two
  neutral houses).
- **What was left** loses a 24-hour deposit (60% of the merchant's price a unit; five times that on the neutral
  houses) and counts at what he paid, or at the lowest listing 24 hours on when that is lower, less the cut.
- **Kind and harsh.** Kind: the low cost, every hour that began at his level, all of it his. Harsh: the high
  cost, only hours that began and ended at his level, and his share of what was listed right after the reset.
- A result is what the reset ended at as a share of what was paid. Ranges are 90%, resampling whole items.

## The numbers

### At his price, 24 hours (F2), resets of market day Nov 28
| the good sold, before | resets (goods) | median, kind | ended ahead, kind | median, harsh | ended ahead, harsh | nothing sold at his price | somebody under it in 24 h; median hours |
|---|---|---|---|---|---|---|---|
| under 20 a day | 127 (120) | -47% (-58% to -34%) | 12% (7% to 17%) | -53% (-60% to -43%) | 9% (5% to 13%) | 84% to 87% | 98%; 2 |
| 20 to 200 a day | 239 (220) | -26% (-30% to -20%) | 22% (18% to 27%) | -31% (-40% to -26%) | 13% (10% to 17%) | 70% to 78% | 97%; 2 |
| 200 or more a day | 357 (275) | -23% (-28% to -19%) | 18% (14% to 21%) | -36% (-43% to -31%) | 7% (5% to 9%) | 62% to 82% | 99%; 1 |
| not known (under six hours of history) | 144 (136) | -21% (-32% to -17%) | 27% (21% to 33%) | -40% (-48% to -33%) | 14% (10% to 18%) | 58% to 74% | 99%; 2 |

| listings in the book he bought from | resets (goods) | median, kind | ended ahead, kind | median, harsh | ended ahead, harsh | sold out at his price |
|---|---|---|---|---|---|---|
| 3 to 5 | 109 (99) | +5% (-6% to +27%) | 51% (44% to 59%) | -15% (-16% to -10%) | 31% (25% to 38%) | 23% to 16% |
| 6 to 15 | 232 (218) | -22% (-30% to -19%) | 23% (18% to 28%) | -31% (-37% to -23%) | 12% (8% to 15%) | 9% to 3% |
| 16 or more | 526 (409) | -32% (-37% to -29%) | 11% (9% to 14%) | -48% (-52% to -44%) | 5% (3% to 7%) | 2% to 1% |

Thin goods alone, by book: 3 to 5 listings 11 resets, 6 of them ahead (median +58%, range -6% to +89%: too few to
lean on); 6 to 15 listings 54 resets, 7% ahead; 16 or more 62 resets, 8% ahead.

Thin goods by house (resets; median kind; ended ahead kind): 111: 19, -61%, 16%. 113: 31, -47%, 6%. **114: 32,
-59%, 3%.** 116: 8, -134%, 13%. 117: 12, -69%, 17%. 120: 8, -57%, 0%. 124: 17, -5%, 35%. (A result under -100% is a
neutral house: its deposit alone is three times the merchant's price.)

### Six hours, by market day (the same accounting cut off after six hours)
| | Nov 28 | Nov 29 |
|---|---|---|
| thin goods: resets | 127 | 99 |
| ended ahead, kind | 8% (4% to 12%) | 8% (3% to 12%) |
| median, kind | -47% (-55% to -34%) | -36% (-43% to -24%) |
| nothing sold at his price | 89% to 91% | 87% to 89% |
| all resets | 817 | 634 |
| ended ahead, kind | 17% (15% to 20%) | 19% (16% to 22%) |
| median, kind | -23% (-26% to -20%) | -22% (-25% to -18%) |

The second day repeats the first at six hours. Its resets get their 24 hours when the archive of Nov 30 is up.

### Following the market down, 24 hours (F2b), resets of Nov 28: the day that shaped the test
Bought above 1.05 times the merchant's price only (64 of the 867 left out as merchant-floor sweeps, 32 of them thin).
| the good sold, before | resets (goods) | median, kind | ended ahead, kind | median, harsh | ended ahead, harsh | nothing sold above break-even | share of the units sold |
|---|---|---|---|---|---|---|---|
| under 20 a day | 95 (90) | -15% (-22% to -5%) | 30% (22% to 38%) | -17% (-30% to -13%) | 25% (18% to 33%) | 47% to 52% | 28% to 25% |
| 20 to 200 a day | 219 (203) | +11% (+2% to +21%) | 58% (52% to 63%) | -1% (-9% to +6%) | 49% (43% to 54%) | 21% to 31% | 50% to 41% |
| 200 or more a day | 351 (271) | +29% (+22% to +38%) | 75% (71% to 79%) | 0% (-7% to +6%) | 50% (45% to 55%) | 10% to 25% | 74% to 50% |

Read with care. The kind reading gives him every unit that sold above his break-even in 24 hours, on goods where
he is one seller among many; the harsh one gives him his share of the book and pays the lower end of each hour.
The truth is between them, and for goods that sell the two are 30 points apart. It also needs someone who is at
the auction house to post again every time he is undercut, which is within the hour on such goods, and each new
post costs a deposit that is not counted. Part of what it shows is not the reset at all: buying the cheap bottom
of a book and selling at the usual level.

### The check on the cost
Each market day keeps two raw snapshots of house 114; only Nov 29's are an hour apart (10:26 and 11:26 UTC). Seven
resets fell between them, most of them plain buyouts by the look of their listings: the cheap listings of many
sellers gone at once and a block of new ones at one price. (One was a single listing of 174 units gone and 187 back
at 2.4 times the price, which a seller can do alone.) The cost of the listings counted as bought lay inside the
bracket for 4 and above it for 3
(by 1%, 7% and 18%); at the median it was 2% over the low cost. The reason: the count leaves out listings with
under two hours left, which may have been bought too and were among the cheapest, so the units it does count are
a little dearer than "the cheapest units of the book". Both readings are that much kinder than stated.

## What this cannot say
- **One market day.** Resets of Saturday Nov 28 on seven houses. The verdict rule asks for two days of 30 or more
  thin resets each; Nov 29's are followed for 24 hours tomorrow.
- **Who a reset is.** Production's rule sees the bottom of a book vanish and a block of new listings at one price.
  A seller who cancels his own cheap listings and posts them again at double looks the same; for him the cost is
  what he passed up. And a buyer who wanted the goods (to use, or for a merchant) is no resetter: the merchant's
  floor explains a quarter of the thin cases; nothing here finds the others.
- **Sales are estimates.** The count takes a cancelled listing for a sale. Both readings lean the resetter's way
  on what sold, the kind one most.
- **Beyond 24 hours.** What is left counts at what he paid, never more. On thin goods the lowest listing a day
  later stood a median 1.4 times what he paid: if those units sell there over the following days, a reset that
  looks like a loss here is not one. That needs more days than the archives hold.
- **Which deposit.** A 24-hour listing is assumed, as the agenda said. On goods near their merchant price a
  resetter would list for two hours (a twelfth of the deposit) and repost.

## Rerun
```
python research/studies/what_resetters_made.py --archives <dir of h*_*.csv.gz> --data <data copy> [--raw <dir of raw pairs>]
```
It joins every day it finds for a house and follows each reset for as long as the archives reach. The verdict of
F2 speaks once two market days have 30 thin resets followed in full; F2b's is read on market days after Nov 28.
