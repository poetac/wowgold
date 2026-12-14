# A step-aware forecaster against no change, legacy, v2 and v3 (Dec 14, 2026)

Script: `research/studies/step_engine.py` (a copy of the data branch and the hourly archives of the releases
`archive-2026-11` and `archive-2026-12`; stage 1, every engine at every origin, takes about 4 minutes on the small
box with `--jobs 3`; the dev search about 8 minutes, the test and final stages 2 and 4 minutes; every table below is
printed by it). Derived numbers only. **Nothing is switched on and no engine is added**: the step engine did not
pass the rule set before the test, so this study ships alone. `config/settings.yaml` is unchanged.

## In plain words

**The step engine is a little better than no change and much worse than the forecasts already running.** It
failed the pre-registered rule, so it is not added as a shadow.

- **The question.** The lifecycle study found that prices on Forever move in steps (the raid unlock, the Dec 1, 8
  and 11 hotfixes) and barely drift between them, and that no change was the best forecaster for most baskets. So
  I built a forecaster that reads that literally. It finds each good's last level shift and forecasts the level
  since then, pulled halfway toward no change. Its band is the noise around that level plus the chance of a new
  step, from the step rate of the house's own goods, raised around scheduled events. Then it raced the engines on
  all seven Normal houses, one forecast a day for 16 days, 1, 3, 7 and 14 days ahead.
- **Against no change** it was 2-4% better on the held-out final week (Dec 8-13: the raid unlock and two hotfixes),
  on every house at +3 and +7 days. On the test split (four houses, targets to Dec 7) it was 2% worse at +1 day and
  1-2% better at +3 and +7. None of these is distinguishable from zero once the days are counted honestly (90%
  intervals all cross 0). Its band was too narrow before the raid week: 63% of outcomes inside at +1 day, 56% at
  +7, where 80% is the target. Two of the rule's three parts failed.
- **Against the engines that run today it is not close.** v2 (live) and v3 (shadow) beat no change by 11-15% at
  +1 and +3 days and by 7-13% at +7 days. That held on the test split and on the final week, for v3 on every
  house, and for both on every target day of the final week. The step engine's median is 0-2% better than no change
  (mean absolute log error). v2's median is 10-12% better at +1 and +3 days.
- **What this means for "no change was best".** That was about whole baskets' daily medians over weeks, against
  drift shapes like a decay or a power law. It does not carry over to the 1-14-day forecast of one good's market
  price. There, a single snapshot is noisy and comes back toward its recent level, and v2's level model (the last
  price relaxing toward the 48-hour and 7-day medians) captures that. No change, or the level since the last step,
  does not. On the price of one good a few days out, there is more to forecast than a step.
- **One thing worth keeping.** Around the scheduled raid, raising the step rate over the event's days (a fixed 3x,
  chosen before any test) took the step engine's +1-day band from 63% to 74% inside in the final week. It did that
  without costing WIS (0.979 against no change with it, 1.002 without). That is one event, so it is a lead, not a
  finding. v3's event cell, which tried the same thing through calibration, changed nothing in the race.

Nothing for the owner to switch. The note in `2026-12-14-step-engine-external.yaml` records the reading (keep v2
live and v3 as the shadow; do not read the lifecycle study's "no change" as a forecast to adopt).

**Red team, Dec 14 (`REDTEAM-2026-12-14c.md`).** Two corrections, neither changes the verdict. (1) The calibrations
(v3's, and the step engine's own) read resolved rows with `target <= origin`, but an actual is the median of the
snapshots up to 3 h 05 min after its target, so the newest rows read up to 3 hours past the origin. The script now
waits that long (`CAL_LAG`). The tables below were made before the fix; re-run on houses 114 and 117, v3's ratios
moved by 0.002 or less, and the step engine with calibration (an ablation, not the chosen engine) by up to 0.07 on
one house and horizon. (2) `verdict()` also requires the mean difference below 0 at all three horizons, which the
rule above does not say. It is stricter than the rule and (a) fails either way.

## The rule, set before the test split was scored

From `PREREG` in the script, written before any number was computed:

> The step engine is BETTER than no_change when, on the test split (houses 114, 117, 120, 124, targets to Dec 7):
> (a) at +1, +3 and +7 days the per-target-day mean WIS difference step - no_change, blocked by ceil(h) days with
> the effective n (research.forecast_day_blocks, 90% interval), is below 0 with its interval's upper end below 0
> at two of the three horizons at least, and the pooled WIS ratio step / no_change is no worse than 1.01 at any of
> them; and (b) its 80% band covers 72% to 88% of the test rows at each of +1, +3 and +7 days; and (c) on the final
> week (all seven houses, targets Dec 8 to 14, scored once at the end) the pooled ratio step / no_change is below
> 1.00 at two of +1, +3, +7 days and no worse than 1.02 at any of them. +14 days is reported (final week only: no
> test row has a +14-day target before Dec 8) but does not vote. Only then does the engine go in as a shadow.

**Result: (a) fails** (no horizon's interval is below 0; +1 day's ratio is 1.023), **(b) fails** (63%, 72%, 56%),
**(c) passes** (0.979, 0.963, 0.966). Not better.

**What I looked at, and when (for the record).**
1. The rule and the first search grid were written first.
2. A smoke check of the code ran the untuned engine on house 114 once, before the dev search. 114 is a test house,
   so this was a look at test rows: the step engine near no change (1.01, 1.09 and 1.06 of it at +1, +3 and +7
   days), v2 and v3 well ahead. The rule and the first grid were not changed after it.
3. Round 1 of the dev search ran.
4. A second dev round (`--stage dev2`) was added after round 1's dev table showed the band too narrow and the
   calibration making WIS worse. It tried a shrinkage of each good's scale toward its price level, a minimum
   history for the calibration rows, calibration cells by price level and a calibration window. Every option was
   chosen on dev rows only, and none of them was taken.
5. The minimum history for the calibration rows was tried while calibration was off, so that step of the search
   tested nothing.
6. The final week was scored once, at the end. Its numbers changed nothing in the engine.

## The step engine

Per house, at each origin, from rows at or before it:

1. **Bins.** Log mkt, binned to 6-hour medians (bins ending 04:30, 10:30, 16:30, 22:30 UTC). It reads the last 14
   days.
2. **The last level shift.** Binary segmentation, three levels deep, at least 4 bins on each side. A split is kept
   when the two sides' medians differ by `tau` robust standard errors (noise from the MAD of bin-to-bin
   differences, which a step does not inflate) and by `min_shift` in log. The regime is the bins after the last
   split kept.
3. **The median.** r = no change (the 12-hour median, the engine's own level), L = the regime's median. If |r - L|
   is within `c_new` noise scales, m = L + (1 - w)(r - L). Beyond that, the last hours are read as a new step the
   test cannot see yet, and m = r.
4. **The band.** Within-regime noise (the MAD of the regime's bins around L), plus the level's error. On top of
   that, a step of a size drawn from the house's detected steps (100 quantiles) arrives within h days with
   probability 1 - exp(-lambda (h + (k_event - 1) e)). lambda is the house's detected steps per good-day in the
   window. e is the number of days of the horizon that fall within 3 days after the start of a scheduled major
   calendar event (forecast_v3's major types; the hotfixes are not scheduled, so the calendar's market rules do not
   count). The band is the 10 and 90% quantiles of that mixture, found by bisection on its CDF. Optionally (`cal`)
   they are recalibrated on the engine's own resolved rows of the house, like v3's calibration.

Chosen on dev (houses 111, 113, 116, targets to Dec 7) by coordinate search on the mean over +1, +3 and +7 days of
mean WIS: `tau` 3, `w` 0.5, `c_new` 5, `min_shift` 0.03, 14 days, no calibration (`k_sig` 0, `k_event` 3 fixed in
advance: no dev row has an event in its horizon).

| round | step | value | objective by value |
|---|---|---|---|
| 1 | start | | 0.26616 |
| 1 | tau | 3 | 3: 0.26555, 4: 0.26616, 5: 0.26606, 6: 0.26559 |
| 1 | w | 0.5 | 0: 0.2655, 0.25: 0.26287, 0.5: 0.26195, 0.75: 0.26259, 1: 0.26555 |
| 1 | c_new | 5 | 2: 0.26136, 3: 0.26195, 5: 0.26049 |
| 1 | min_shift | 0.03 | 0.03: 0.25989, 0.05: 0.26049, 0.1: 0.26222 |
| 1 | win_days | 14 | 7: 0.25992, 14: 0.25989 |
| 1 | cal | off | off: 0.23649, on: 0.25989 |
| 2 | k_sig | 0 | 0: 0.23649, 8: 0.2422, 24: 0.24465 |
| 2 | cal_min_bins | 0 | (calibration off: no effect) |
| 2 | cal | off | off: 0.23649, on: 0.24825 |
| 2 | cal_cells, cal_days | off, 5 | (calibration off: no effect) |

The calibration lost on dev because the resolved rows it learns from come from the volatile first days (Nov 28-Dec
1). It widened later bands to 85-95% inside, and WIS paid for the width.

## The race

Per house: one origin per market day (the first snapshot at or after 10:20 UTC; forecast_v3_race's walk), 16
origins from Nov 28 07:26 to Dec 12 10:29 (Dec 13 has no origin with a target inside the data). Goods: the data
branch's tracked goods priced in the view (about 1,150 a house). Horizons +1, +3, +7, +14 days. The actual is the
median mkt within 3 hours of the target (the live scorer's window). Rows: those every engine forecast and that
resolved.

The engines, on identical rows:
- **no_change**: the 12-hour median mkt, with the house's pooled 10th/90th percentiles of past lag changes as its
  band (`backtest.naive_bands`).
- **no_change_spread**: the same median, plus or minus the symmetric half-width of that band (predictions'
  definition).
- **legacy** and **v2**: `forecast_items` with today's calendar, priors and settings.
- **v3**: `forecast_v3.apply` on v2 with its DEFAULT_OPTS, calibrated causally on its own earlier resolved rows.
- **step**: as above.

Score: WIS on log prices (`backtest.wis`: (1/3)|y - m| + (1/15) x the interval score); ratios are sums over rows. The
interval on "step - no_change" is `research.forecast_day_blocks` on the per-target-day mean difference (the houses
of a day pooled), with blocks of ceil(h) days and the effective n from the lag-1 autocorrelation of the block means.
"No interval" means one block. "Inside" is the share of outcomes in the 10-90 band.

Caveats: 16 days of data. The +7-day test rows have 2 target days and the +14-day rows (final week only) have 2;
read those as indications. Today's calendar and priors are used at every origin, as in the v3 race (the Dec 9
raid's date was announced Dec 3). The tracked list is today's.

### Test: houses 114, 117, 120, 124, targets to Dec 7 (the verdict's split)

| horizon | n | target days | WIS no_change | no_change_spread | legacy | v2 | v3 | step | step - no_change a day (90%, n_eff) | inside: no_change, legacy, v2, v3, step |
|---|---|---|---|---|---|---|---|---|---|---|
| +1d | 30226 | 8 | 0.2390 | 1.001 | 0.998 | 0.872 | 0.854 | **1.023** | +0.0056 (-0.0167 to +0.0280, 3.9) | 82%, 78%, 82%, 82%, **63%** |
| +3d | 22488 | 6 | 0.2750 | 1.000 | 0.987 | 0.880 | 0.871 | **0.991** | -0.0024 (-0.0524 to +0.0475, 2) | 84%, 75%, 84%, 82%, **72%** |
| +7d | 7447 | 2 | 0.3389 | 1.001 | 0.918 | 0.871 | 0.872 | **0.981** | -0.0065 (one block) | 94%, 69%, 84%, 81%, **56%** |

Engine columns: WIS / no_change's WIS (below 1: better than no change).

| horizon | mean abs log error: no_change, legacy, v2, v3, step | median band width (log): no_change, legacy, v2, v3, step |
|---|---|---|
| +1d | 0.329, 0.330, 0.289, 0.288, 0.327 | 1.15, 0.93, 1.04, 0.88, 0.54 |
| +3d | 0.383, 0.383, 0.342, 0.342, 0.375 | 1.45, 0.94, 1.25, 1.10, 1.02 |
| +7d | 0.431, 0.430, 0.416, 0.416, 0.428 | 2.58, 0.89, 1.70, 1.33, 0.98 |

By house (step / no_change, v3 / no_change in brackets, step's coverage):

| house | +1d | +3d | +7d |
|---|---|---|---|
| 114 | 0.961 (0.809), 66% | 0.949 (0.861), 77% | 0.926 (0.849), 64% |
| 117 | 1.034 (0.866), 62% | 0.983 (0.852), 71% | 0.968 (0.865), 56% |
| 120 | 1.055 (0.877), 62% | 1.027 (0.911), 68% | 1.044 (0.938), 50% |
| 124 | 1.033 (0.858), 62% | 0.995 (0.860), 70% | 0.979 (0.836), 53% |

Ablation on test: w = 0 (no change's median, the step engine's band) gives 1.037, 1.008, 0.988. So the regime
median earned 1.4%, 1.7% and 0.7% over no change's median. The band alone loses at +1 day.

### Dev (in sample, for reference): houses 111, 113, 116, targets to Dec 7

| horizon | n | target days | no_change WIS | legacy | v2 | v3 | step | inside: no_change, v2, v3, step |
|---|---|---|---|---|---|---|---|---|
| +1d | 23740 | 8 | 0.2093 | 0.971 | 0.862 | 0.829 | 0.977 | 83%, 82%, 82%, 64% |
| +3d | 17719 | 6 | 0.2326 | 0.973 | 0.881 | 0.867 | 0.970 | 84%, 83%, 82%, 73% |
| +7d | 5881 | 2 | 0.2852 | 0.919 | 0.878 | 0.881 | 0.979 | 92%, 84%, 82%, 58% |

### Final week: all seven houses, targets Dec 8 to 13 (held out to the end, scored once)

| horizon | n | target days | WIS no_change | no_change_spread | legacy | v2 | v3 | step | step - no_change a day (90%, n_eff) | inside: no_change, legacy, v2, v3, step |
|---|---|---|---|---|---|---|---|---|---|---|
| +1d | 41343 | 6 | 0.2484 | 1.000 | 0.966 | 0.886 | 0.845 | **0.979** | -0.0052 (-0.0120 to +0.0016, 6) | 79%, 84%, 77%, 77%, 74% |
| +3d | 47504 | 7 | 0.2884 | 0.998 | 0.961 | 0.884 | 0.853 | **0.963** | -0.0090 (-0.0201 to +0.0022, 3) | 78%, 81%, 76%, 77%, 79% |
| +7d | 40244 | 6 | 0.3158 | 1.002 | 0.966 | 0.931 | 0.923 | **0.966** | -0.0108 (one block) | 81%, 80%, 79%, 76%, 78% |
| +14d | 13284 | 2 | 0.4115 | 0.998 | 0.864 | 0.843 | 0.840 | 0.956 | -0.0177 (one block) | 94%, 72%, 82%, 79%, 52% |

| horizon | mean abs log error: no_change, legacy, v2, v3, step | median band width: no_change, legacy, v2, v3, step |
|---|---|---|
| +1d | 0.343, 0.342, 0.304, 0.304, 0.342 | 1.14, 1.14, 0.96, 0.84, 0.82 |
| +3d | 0.406, 0.404, 0.360, 0.360, 0.399 | 1.39, 1.18, 1.07, 0.99, 1.15 |
| +7d | 0.447, 0.444, 0.422, 0.423, 0.439 | 1.51, 1.23, 1.28, 1.09, 1.30 |
| +14d | 0.505, 0.501, 0.487, 0.487, 0.500 | 3.52, 1.14, 1.82, 1.48, 0.94 |

By house (step / no_change, v3 / no_change in brackets, step's coverage), 114 first:

| house | +1d | +3d | +7d | +14d |
|---|---|---|---|---|
| 114 | 0.953 (0.814), 74% | 0.955 (0.883), 79% | 0.973 (0.969), 79% | 0.944 (0.850), 56% |
| 111 | 0.967 (0.837), 72% | 0.952 (0.868), 79% | 0.977 (0.956), 77% | 0.983 (0.873), 54% |
| 113 | 0.965 (0.842), 70% | 0.953 (0.879), 77% | 0.955 (0.951), 76% | 1.013 (0.898), 52% |
| 116 | 0.979 (0.854), 76% | 0.965 (0.819), 80% | 0.963 (0.901), 79% | 0.951 (0.818), 48% |
| 117 | 0.985 (0.854), 76% | 0.962 (0.818), 80% | 0.964 (0.882), 78% | 0.916 (0.796), 51% |
| 120 | 1.000 (0.860), 77% | 0.978 (0.864), 80% | 0.970 (0.904), 77% | 0.992 (0.876), 48% |
| 124 | 1.001 (0.853), 75% | 0.970 (0.839), 80% | 0.961 (0.899), 79% | 0.902 (0.774), 50% |

+1 day, by target day (WIS / no_change; inside):

| target day | n | step | v3 | v2 | inside step | inside no_change | inside v3 |
|---|---|---|---|---|---|---|---|
| Dec 8 | 6698 | 0.992 | 0.851 | 0.891 | 65% | 80% | 79% |
| Dec 9 | 6830 | 1.000 | 0.854 | 0.898 | 63% | 77% | 75% |
| Dec 10 | 6772 | 0.973 | 0.869 | 0.909 | 77% | 79% | 75% |
| Dec 11 | 6937 | 0.927 | 0.774 | 0.811 | 81% | 76% | 75% |
| Dec 12 | 7060 | 1.018 | 0.887 | 0.923 | 79% | 80% | 73% |
| Dec 13 | 7046 | 0.968 | 0.843 | 0.889 | 80% | 83% | 83% |

By the engine's own reading: where it read the gap to the regime as a new step (m = no change; 7% of rows), it lost
to no change (1.041, 1.005, 1.009, 1.137) and its band held 37-65%. Where it forecast the regime level, it won
(0.973, 0.958, 0.963, 0.929).

Ablations on the final week (step / no_change at +1, +3, +7, +14 days; +1-day coverage):

| variant | +1d | +3d | +7d | +14d | inside +1d |
|---|---|---|---|---|---|
| as chosen | 0.979 | 0.963 | 0.966 | 0.956 | 74% |
| no event bump (k_event 1) | 1.002 | 0.965 | 0.966 | 0.957 | 63% |
| with calibration | 0.998 | 0.978 | 1.003 | 0.956 | 84% |
| w = 0 (no change's median, step band) | 0.989 | 0.979 | 0.982 | 0.965 | 74% |

## Reading

- **Steps are real, but on one good's price over a few days they are not the main thing to forecast.** The
  engine's median (the level since the last detected shift, half way to no change) earned 1-2% of WIS over no
  change. v2's level model earned 11-15%. Most of what v2 forecasts is the short-run return of a noisy snapshot to
  its recent level. A regime median over up to 14 days reacts to that too slowly, and the 12-hour median not at
  all.
- **The step mixture cannot get its width right from this little history.** Before the raid week it was too narrow
  (56-72% inside). On dev house 111 the segmentation finds about one shift per good every 3-4 days (tau 3 on
  6-hour bins), with a median size of 0.22 in log (quartiles 0.13 and 0.39). So "steps" at this resolution are
  mostly the ordinary wander of a thin market, not hotfix-sized events. The mixture also allows one step per
  horizon where a week holds two, and a regime's noise is read on a few bins. The calibration that would fix the
  width learns from the launch's volatile first days and over-widens. v3 solves the same problem with each good's realized volatility, and it does better.
- **The event bump is the one new piece that did something.** It raised coverage around a scheduled event without
  costing WIS. One event, so this is not evidence enough to change v3. If the next scheduled event (Winter Veil
  from Dec 15) shows the same, it is worth a v3 option.
- **No change is not a forecast to adopt.** no_change and no_change_spread are within 0.4% of each other everywhere,
  and both lose to legacy, v2 and v3 at every horizon and in every split. The lifecycle study's reading (flat
  between steps) is about weeks to months of baskets, and the coach's cards and the priors should keep reading it
  that way.
