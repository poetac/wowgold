# Where the live forecast's error comes from (v2 error anatomy, Dec 14, 2026)

Script: `research/studies/v2_error_anatomy.py`. It reads the step-engine study's stage-1 replay
(`research/studies/step_engine.py --work`: v2 with the live switches at one origin per market day, Nov 28 to Dec 12,
on the seven Normal houses) and the hourly archives of the releases `archive-2026-11` and `-12`. Building the rows takes
about 30 seconds; each later stage takes seconds. Derived numbers only. **Nothing in `src/` or `config/` changes.** None of
the three fixes passed its pre-registered rule. The owner's decision is in
`2026-12-14-v2-error-anatomy-external.yaml`.

## In plain words

**v2's remaining error is spread thin. No one kind of good, house or day carries it, and most of it is noise in the
price being forecast.** No fix on v2's output passed its test. The one lever that paid off is a band that follows
each good's own recent volatility. That is what the v3 engine already does, so the most valuable next step is to run
v3 as the live shadow (the settings key exists; it runs nothing today).

- **What the error is made of.** v2's log WIS (the repo's scorer) splits exactly into three parts. 47% is the
  median's miss, 29% is the band's width, and 24% is outcomes falling outside the band. The split is the same at every
  horizon and on every house.
- **No Pareto head.** Cross the kind of good, sales a day, recent volatility and whether a level shift came: the
  largest cell (liquid materials of ordinary volatility) holds 4.4% of the error. Half of the error needs 29 cells and
  80% needs 86. Each house holds 13-16% of the error, in proportion to its rows. v2 beats no change on every house
  (0.880-0.910). The error is concentrated in rows, not in slices: the worst 10% of forecasts carry 42% of the WIS. Those
  rows are spread over every slice.
- **Most of the median's miss cannot be forecast.** Take the 6-hour median price 3 to 9 hours before the target. A
  forecaster that knew the whole path up to then would still miss the target by 0.20 in log on average. v2 misses by
  0.29 at +1 day and by 0.41 at +7 days. So about 70% of v2's +1-day median error, and about half at +7 days, is the
  hour-to-hour noise of the price being forecast.
- **What a level shift costs.** In 25% of forecasts the good's level moved inside the horizon (by 0.15 in log and three
  noise units, a median move of 0.41). Those forecasts carry 35% of the error, and their band held 69% where 80% is
  wanted. The shift is read after the origin, so this measures the cost of steps; it does not show a way to see them
  coming. v2 still beats no change there (0.912).
- **Where v2 loses to no change.** Only in thin goods without a volatility estimate: fewer than 0.5 sales a day, or
  no 6-hour price history in the last week. That is 4.7% of forecasts, at 1.02-1.05 of no change's error. Over the
  whole forecast the excess is 0.2% of v2's WIS. Thin goods as a whole are at 0.974 of no change. Liquid goods (15+
  sales a day) hold 63% of the rows and 69% of v2's gain over no change.
- **The band is wrong by volatility more than by kind.** Ranked by the good's last-week volatility against its
  house's median, the 80% band held 89% (calm goods, under half the median volatility), 85%, 78% and 67% (over twice
  the median). By kind: gear 89%, materials 83%, event goods 72%, consumables 70%. Calendar and price tier do not
  sort it: forecasts with an event inside the horizon held 79%, calm ones 79%.
- **What a recalibration by slice could reach at most.** These limits are measured on the rows themselves, so they
  are upper bounds. The best band factor per tag group x volatility x horizon cell brings WIS to 0.977 of v2's. The
  best median blend toward no change brings it to 0.993. Both together bring it to 0.971. That 3% is all the
  post-processing of v2's output could win on these slices, even with perfect hindsight.
- **The three fixes** were chosen on the dev split and scored once on held-out rows.
  - A blend of the median toward no change (F1) was worse at +1 day.
  - A band scaled by each good's volatility (F2) won 0.9-1.3%. Coverage of the calm and the volatile goods moved toward
    80% (88% to 84%, and 66% to 73%).
  - A band factor by kind of good (F3) won 0.6-0.9%. Gear went from 89% to 77% inside, at 3.7% lower WIS.
  - F2 and F3 both met the WIS-ratio and coverage parts of their rule. Both failed the significance part: only +1
    day's interval was clear of zero, and the +3 and +7 day intervals rest on 2-3 effective blocks. Stacked (not
    judged) they reach 0.983-0.985.
- **The verdict.** Most of what is left is noise in the target. The part that can be won is in the band, and it follows each good's own
  volatility. A per-good volatility band is v3's design. In its race v3 was at 0.974, 0.981 and 0.996 of v2 at +1, +3
  and +7 days, and it calibrates on its own misses, which F2 does not. So the single most valuable improvement is
  not a new patch to v2. It is to start v3's shadow (`forecast.shadow: v3`), so that its live record across Winter
  Veil and the Jan 12 raid week can decide the switch. Until the owner says yes, nothing changes.

## Pre-registration (from `PREREG` in the script, written after the dev anatomy and before any held-out row)

> Each fix is a post-processing of v2's own output (median and 10/90), with its parameters fitted on dev rows only
> (grid search on the mean WIS over +1, +3, +7 days), then frozen in fixes.json:
> F1 "liquidity blend": in the thin goods (sales a day below the dev-chosen cut), the median moves a share s toward the
> 12-hour median (no_change's): m' = m + s (r - m), the band moving with it. s and the cut from the dev grid.
> F2 "volatility band": each band side is multiplied by (vol / vol_med)^g, vol the good's realized 6-hour-bin
> volatility over the last 7 days, vol_med the house's median at the origin, clipped to 0.5-2. g from the dev grid.
> F3 "group band": each band side is multiplied by a factor per tag group (gear, consumable, event, the rest at 1),
> fitted on dev as the factor that minimizes the group's WIS.
> A fix PASSES on held-out rows when (a) the pooled WIS ratio fix / v2 is below 1.000 at each of +1, +3 and +7 days,
> (b) the per-target-day mean WIS difference fix - v2 (research.forecast_day_blocks: blocks of ceil(h) days, effective
> n, 90%) has its upper end below 0 at two of the three horizons at least, and (c) the 80% band's coverage on held-out
> rows is not further from 80% than v2's by more than 2 points at any of the three horizons. Only a passing fix goes
> into src, behind a settings key whose code default is off; the owner decides. +14 days is reported only.

Dev = houses 111, 113, 116, target market days to Dec 7 (56,125 rows; the step-engine study's dev split). Held out =
everything else (220,309 rows): houses 114, 117, 120, 124 on every day, and the dev houses' final week (Dec 8-14).

The record of what was looked at, and when:
1. The anatomy of the dev split was read first. It is where the three fixes came from: the thin goods' loss to no
   change gave F1, the coverage gradient by volatility gave F2, and gear and consumables gave F3.
2. The anatomy of all rows was printed in the same run. It includes held-out rows, but only as v2 against no change;
   no fix had been scored on them yet. The fixes and the rule above were not changed after it.
3. F1's grid included "every good" (a cut of 1e9) and a share of 0 before dev ran. Dev chose every good, at 0.25, so
   F1 as tested is a global blend, not a liquidity-dependent one.
4. The held-out stage ran once. It then crashed on printing the verdict (a numpy bool in `json.dumps`) after the table
   had printed. After the print was fixed it ran again on the same frozen `fixes.json` and gave the same numbers. Lines
   read beside the rule (F2+F3 stacked, by slice) were added after that run.

## Method

- **Rows.** These are the step-engine study's stage-1 replay: per house, one origin per market day (the first
  snapshot at or after 10:20 UTC), 16 origins from Nov 28 07:26 to Dec 12, and about 1,150 tracked goods. v2 runs with
  the live switches and today's calendar, priors and settings (`backtest.live_env`), at +1, +3, +7 and +14 days. The
  actual is the median mkt within 3 hours of the target, the live scorer's window. no_change is the 12-hour median with
  the house's pooled 10/90 lag-change band (`backtest.naive_bands`). Of 276,434 rows, 101,993 are at +1 day, 94,265 at
  +3, 60,221 at +7 and 19,955 at +14.
- **Score.** `backtest.wis` on log prices: (2/3)(pinball at 0.1 + 0.5 + 0.9), which equals (1/3)|y - m| + (1/15) width
  + (2/3) distance outside the band. The three parts in the tables are those terms, summed over rows. A "share of the
  WIS" is a slice's sum over the total. "v2/no_change" is the ratio of the sums.
- **Features at the origin (causal).** Listings is the mean `n` over the last 24 h. Sales a day are the certain sales
  (`sold_lo`) over the last 48 h, halved. The price tier comes from the 12-hour median. Volatility is the standard
  deviation of the 6-hour-bin log changes over the last 7 days, divided by the house's median at that origin ("no
  estimate": under two bins, mostly thin goods and the first origin). The tag group is `interval_widths_layer`'s, where
  the first match wins. Origin hour: the replay's origins are all at about 10:20 UTC unless a snapshot was missing (22%
  of rows fall outside 10-12 UTC for that reason). Hour of day cannot be studied from this replay.
- **Features read after the origin (diagnosis only, never used by a fix).** A level shift is when the median of the
  6-hour bins inside (origin, target] differs from the 48 hours before the origin by more than 0.15 in log and 3 noise
  units (MAD of the bin changes). Calendar: "event in horizon" means a major event or a market rule (the Dec 1 hotfix,
  the Dec 9 raid unlock) started inside (origin, target]. "Near event" means a major event's start lies within 4 days
  before to 3 days after the target. The noise floor is the last 6-hour bin that ends 3 h or more before the target.
- **Significance.** `research.forecast_day_blocks` on the per-target-day mean of fix - v2, with blocks of ceil(h) days
  and the effective n from the lag-1 autocorrelation of the block means. The data hold 14 target days. A +7-day
  interval rests on two blocks.

## Tables (all rows, all seven houses, targets Nov 29 to Dec 14)

v2 WIS 0.2498, no_change 0.2789 (ratio 0.896). Parts: 47% median, 29% width, 24% misses. Columns: rows = share of
rows; WIS share = share of v2's total WIS; gain = share of v2's total gain over no change.

| slice | n | rows | WIS share | mean WIS | v2/no_change | gain | median, width, miss | inside 80% |
|---|---|---|---|---|---|---|---|---|
| **horizon** +1d | 101993 | 37% | 31% | 0.2093 | 0.884 | 35% | 46%, 29%, 26% | 79% |
| +3d | 94265 | 34% | 33% | 0.2445 | 0.891 | 35% | 47%, 29%, 24% | 79% |
| +7d | 60221 | 22% | 25% | 0.2915 | 0.923 | 18% | 47%, 30%, 23% | 79% |
| +14d | 19955 | 7% | 10% | 0.3557 | 0.878 | 12% | 47%, 30%, 24% | 78% |
| **tag group** material | 70333 | 25% | 22% | 0.2187 | 0.887 | 24% | 45%, 33%, 22% | 83% |
| event | 49242 | 18% | 22% | 0.3121 | 0.923 | 16% | 48%, 24%, 28% | 72% |
| consumable | 31070 | 11% | 15% | 0.3367 | 0.907 | 13% | 46%, 22%, 32% | 70% |
| raid_consumable | 41161 | 15% | 13% | 0.2248 | 0.898 | 13% | 49%, 31%, 20% | 78% |
| gear | 46968 | 17% | 12% | 0.1730 | 0.870 | 15% | 45%, 42%, 13% | 89% |
| other | 22658 | 8% | 10% | 0.2994 | 0.873 | 12% | 45%, 24%, 30% | 75% |
| recipe | 15002 | 5% | 5% | 0.2454 | 0.884 | 6% | 48%, 30%, 21% | 78% |
| **sales a day** >15 | 174735 | 63% | 58% | 0.2284 | 0.877 | 69% | 47%, 30%, 23% | 80% |
| 3-15 | 44368 | 16% | 17% | 0.2668 | 0.887 | 19% | 47%, 28%, 25% | 78% |
| 0.5-3 | 28895 | 10% | 11% | 0.2709 | 0.917 | 9% | 47%, 29%, 24% | 79% |
| under 0.5 | 28436 | 10% | 14% | 0.3334 | 0.974 | 3% | 46%, 24%, 30% | 72% |
| **listings** >40 | 104374 | 38% | 35% | 0.2334 | 0.897 | 35% | 45%, 28%, 27% | 79% |
| 11-40 | 85958 | 31% | 32% | 0.2575 | 0.885 | 36% | 47%, 28%, 25% | 77% |
| 4-10 | 60422 | 22% | 22% | 0.2498 | 0.901 | 21% | 48%, 31%, 21% | 80% |
| 3 or fewer | 25680 | 9% | 11% | 0.2907 | 0.911 | 9% | 47%, 30%, 23% | 79% |
| **price tier** <10s | 86467 | 31% | 35% | 0.2769 | 0.902 | 32% | 45%, 26%, 29% | 77% |
| 10s-1g | 82641 | 30% | 29% | 0.2398 | 0.874 | 36% | 48%, 30%, 23% | 79% |
| 1-10g | 50518 | 18% | 19% | 0.2629 | 0.924 | 14% | 47%, 28%, 25% | 77% |
| >10g | 56808 | 21% | 17% | 0.2115 | 0.888 | 19% | 47%, 35%, 17% | 84% |
| **volatility vs house** <0.5x | 52967 | 19% | 14% | 0.1832 | 0.911 | 12% | 44%, 40%, 16% | 89% |
| 0.5-1x | 70944 | 26% | 20% | 0.1986 | 0.919 | 15% | 47%, 36%, 17% | 85% |
| 1-2x | 78927 | 29% | 28% | 0.2453 | 0.888 | 30% | 48%, 30%, 22% | 78% |
| >2x | 45857 | 17% | 25% | 0.3791 | 0.845 | 40% | 46%, 21%, 33% | 67% |
| no estimate | 27739 | 10% | 12% | 0.3072 | 0.974 | 3% | 45%, 20%, 35% | 68% |
| **calendar** event in horizon | 127571 | 46% | 52% | 0.2789 | 0.906 | 46% | 47%, 30%, 23% | 79% |
| near event | 81790 | 30% | 28% | 0.2353 | 0.878 | 33% | 47%, 28%, 25% | 78% |
| calm | 67073 | 24% | 21% | 0.2121 | 0.895 | 21% | 46%, 28%, 26% | 79% |
| **level shift in horizon** yes | 70408 | 25% | 35% | 0.3396 | 0.912 | 28% | 49%, 23%, 28% | 69% |
| no | 206026 | 75% | 65% | 0.2191 | 0.887 | 72% | 45%, 32%, 23% | 82% |
| **house** 124 | 40460 | 15% | 16% | 0.2719 | 0.880 | 19% | 47%, 30%, 22% | 79% |
| 120 | 36916 | 13% | 15% | 0.2843 | 0.910 | 13% | 47%, 30%, 23% | 79% |
| 113 | 45285 | 16% | 15% | 0.2225 | 0.908 | 13% | 46%, 26%, 28% | 77% |
| 117 | 32212 | 12% | 14% | 0.3001 | 0.885 | 16% | 47%, 31%, 22% | 81% |
| 114 | 45029 | 16% | 14% | 0.2104 | 0.900 | 13% | 46%, 27%, 27% | 79% |
| 116 | 31770 | 11% | 13% | 0.2888 | 0.881 | 15% | 47%, 31%, 22% | 80% |
| 111 | 44762 | 16% | 13% | 0.2048 | 0.906 | 12% | 46%, 27%, 27% | 79% |
| **origin hour** 10-12 UTC | 215514 | 78% | 79% | 0.2526 | 0.902 | 73% | 47%, 29%, 24% | 79% |
| other (missed snapshot) | 60920 | 22% | 21% | 0.2398 | 0.872 | 27% | 47%, 28%, 25% | 78% |

The dev split alone (56,125 rows; the table the fixes came from) reads the same. Its parts are 46/30/24%. Under 0.5
sales a day it is at 0.974 of no change. Volatility runs from 92% inside (calm) to 70% (volatile). Gear is at 90%,
consumables 72%. The script prints it in full.

### Pareto: tag group x sales a day x volatility x level shift (171 cells with 200+ rows)

| cell | rows | WIS share | cumulative | v2/no_change |
|---|---|---|---|---|
| material, >15/d, 1-2x, no shift | 5.4% | 4.4% | 4% | 0.861 |
| consumable, >15/d, >2x, no shift | 2.2% | 3.8% | 8% | 0.876 |
| material, >15/d, >2x, no shift | 2.8% | 3.2% | 11% | 0.823 |
| material, >15/d, 0.5-1x, no shift | 5.1% | 3.2% | 15% | 0.871 |
| consumable, >15/d, 1-2x, no shift | 2.5% | 2.4% | 17% | 0.908 |
| raid_consumable, >15/d, 1-2x, no shift | 3.0% | 2.3% | 19% | 0.859 |
| material, >15/d, <0.5x, no shift | 4.0% | 2.0% | 21% | 0.855 |
| other, >15/d, >2x, no shift | 1.4% | 1.9% | 23% | 0.825 |

Half of the error needs 29 cells and 80% needs 86. v2 loses to no change in 15 cells, which hold 4.7% of rows and 7.5%
of the error. Its excess there is 0.21% of the total WIS. The largest are thin goods with no volatility estimate:
event goods under 0.5 sales a day 1.032, materials 1.042, consumables 1.043, raid consumables 1.045. Over rows, the
worst 5% of forecasts carry 29% of the WIS, the worst 10% carry 42% and the worst 20% carry 57%.

### Headroom (in sample: upper bounds)

| | +1d | +3d | +7d | +14d | all |
|---|---|---|---|---|---|
| mean abs log error, v2 median | 0.287 | 0.342 | 0.414 | 0.499 | 0.348 |
| no_change | 0.322 | 0.381 | 0.435 | 0.512 | 0.381 |
| the 6-hour bin 3-9 h before the target | 0.199 | 0.203 | 0.210 | 0.177 | 0.201 |

Taking the best factor per tag group x volatility x horizon cell on the rows themselves brings the WIS to 0.977 of
v2's for the band, 0.993 for the median blend toward no change, and 0.971 for both.

### The fixes: dev fit, then held out

Dev (mean WIS over +1/+3/+7 days; v2 as is 0.21780):
- F1: every good (cut 1e9) at s 0.25 gave 0.21697.
- F2: g 0.3 gave 0.21632. The grid: -0.25 0.22061, 0 0.21780, 0.1 0.21708, 0.2 0.21658, 0.3 0.21632, 0.5 0.21655,
  0.75 0.21831.
- F3: gear 0.65, consumable 1.20, event 1.15 gave 0.21622.

Held out (220,309 rows):

| fix | horizon | n | WIS fix / v2 | fix - v2 a day (90%, n_eff) | inside 80%: v2 -> fix |
|---|---|---|---|---|---|
| F1 | +1d | 75303 | 1.0036 | +0.00085 (-0.00000 to +0.00171, 15.0) | 79% -> 78% |
| F1 | +3d | 73652 | 0.9974 | -0.00046 (-0.00274 to +0.00182, 5.0) | 78% -> 78% |
| F1 | +7d | 51399 | 0.9886 | -0.00332 (-0.00372 to -0.00292, 2.0) | 79% -> 79% |
| F1 | +14d | 19955 | 0.9935 | -0.00231 (one block) | 78% -> 78% |
| F1 | **FAIL** | | (a) not met | (b) 1 of 3 | (c) met |
| F2 | +1d | 75303 | 0.9874 | -0.00252 (-0.00414 to -0.00090, 3.7) | 79% -> 79% |
| F2 | +3d | 73652 | 0.9899 | -0.00230 (-0.00779 to +0.00319, 2.7) | 78% -> 78% |
| F2 | +7d | 51399 | 0.9915 | -0.00260 (-0.00776 to +0.00257, 2.0) | 79% -> 80% |
| F2 | +14d | 19955 | 1.0007 | +0.00027 (one block) | 78% -> 79% |
| F2 | **FAIL** | | (a) met | (b) 1 of 3 | (c) met |
| F3 | +1d | 75303 | 0.9939 | -0.00120 (-0.00160 to -0.00081, 6.9) | 79% -> 78% |
| F3 | +3d | 73652 | 0.9921 | -0.00186 (-0.00466 to +0.00094, 2.6) | 78% -> 77% |
| F3 | +7d | 51399 | 0.9911 | -0.00275 (-0.00614 to +0.00064, 2.0) | 79% -> 79% |
| F3 | +14d | 19955 | 0.9919 | -0.00287 (one block) | 78% -> 78% |
| F3 | **FAIL** | | (a) met | (b) 1 of 3 | (c) met |

Beside the rule (not judged), WIS fix / v2 at +1/+3/+7 days:

| | every held-out row | held-out houses only | final week only |
|---|---|---|---|
| F1 | 1.004, 0.997, 0.989 | 1.004, 0.997, 0.990 | 1.002, 0.998, 0.988 |
| F2 | 0.987, 0.990, 0.992 | 0.989, 0.991, 0.994 | 0.984, 0.987, 0.989 |
| F3 | 0.994, 0.992, 0.991 | 0.995, 0.992, 0.992 | 0.992, 0.991, 0.990 |
| F2+F3 stacked | 0.983, 0.984, 0.985 | 0.985, 0.986, 0.988 | 0.979, 0.980, 0.981 |

Held out, by slice (all horizons):

| slice | n | inside 80%: v2, F2, F3 | WIS F2 / v2 | WIS F3 / v2 |
|---|---|---|---|---|
| vol <0.5x | 42047 | 88%, 84%, 87% | 0.976 | 0.981 |
| vol 0.5-1x | 58377 | 84%, 81%, 83% | 0.993 | 0.994 |
| vol 1-2x | 65054 | 77%, 81%, 77% | 1.000 | 0.996 |
| vol >2x | 36106 | 66%, 73%, 68% | 0.983 | 0.992 |
| vol no estimate | 18725 | 66%, 66%, 66% | 1.000 | 0.996 |
| consumable | 24783 | 70%, 72%, 76% | 0.989 | 0.989 |
| event | 39566 | 71%, 72%, 76% | 0.992 | 0.992 |
| gear | 36882 | 89%, 88%, 77% | 0.983 | 0.963 |
| material | 56270 | 82%, 82%, 82% | 0.993 | 1.000 |

## Reading

- **The median is close to its floor at short horizons.** The noise floor (0.20 in log) is most of v2's +1-day miss
  (0.29). It comes from the actual itself: a 3-hour median of a market value that moves 20% from one 6-hour bin to
  the next. A better level model can win little at +1 day. At +7 and +14 days the gap is larger (0.41 and 0.50
  against 0.20), and that is where the level shifts sit. They are 25% of forecasts and 35% of the error, and nothing
  available at the origin predicted them here. The calendar did not separate them: forecasts with an event in the
  horizon score like calm ones.
- **The band is where the reachable gain is, and it follows volatility.** Coverage falls steadily with the good's
  recent volatility (89% to 67%), more than with its tag. Gear is the exception, too wide at every volatility, which is
  why F3 helped gear. F2 alone took the volatile goods from 66% to 73% and the calm goods from 88% to 84%. The sum of
  F2 and F3 (1.5-2%) is about half of the in-sample ceiling (3%), and about what v3 won in its race.
- **The thin goods.** v2's level model buys nothing for goods that sell under once every two days (0.974 of no change),
  and it loses a little where it has no volatility estimate. The cost is 0.2% of the total, too small to be the next
  fix. A blend toward no change did not help out of sample.
- **Why nothing passed.** With 14 target days the +3 and +7 day intervals rest on 2-3 effective blocks. A 1% gain
  cannot clear zero there, however many rows there are. F2 and F3 point the right way on every split and every
  horizon to +7 days. The same rule after Winter Veil, with twice the days, would tell. Running v3's shadow gets that
  evidence for the more complete version of the same idea, from the live log.
