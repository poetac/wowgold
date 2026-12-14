# Forecast v3 against v2: a rolling-origin race on the seven Normal houses (Dec 14, 2026)

Script: `research/studies/forecast_v3_race.py` (rerunnable: a copy of the data branch and the hourly archives of the
releases `archive-2026-11` and `archive-2026-12`; about 13 minutes on the small box with `--jobs 3`; it prints every
table below). Code: `src/wowgold/forecast_v3.py`, reached as `forecast_items(..., model="v3")`. Tests:
`tests/test_forecast_v3.py`. **Nothing is switched on**: `config/settings.yaml` and the live model are unchanged,
and the settings check still refuses `forecast.model: v3`.

## The verdict, in plain words

1. **v3 beats v2 on the four held-out houses at +1 and +3 days, and ties at +7 days.** Its mean WIS (log scale) is
   2.6% lower at +1 day (ratio 0.974, 90% range 0.963-0.984; better on 13 of 16 target days), 1.9% lower at +3
   days (0.981, 0.971-0.991; 13 of 15 days) and 0.4% lower at +7 days (0.996, 0.993-0.999; 6 of 9 days). It wins
   on every held-out house at +1 and +3 days (ratios 0.958-0.988), and again when the options are chosen on the
   first half of the days and scored on the second (0.966 and 0.980; +7 days 1.006, a tie).
2. **What it wins with is a sharper band at the same coverage, not a better median.** v3's band holds the same
   share as v2's (78% at +1 and +3 days, 76% against 78% at +7 days, split evenly between the tails) while being 17%,
   11% and 16% narrower. Its width follows each good's own realized volatility: ranked against the size of the miss,
   v3's band width correlates 0.37 / 0.37 / 0.28 with it at +1 / +3 / +7 days on the held-out houses, v2's 0.16 /
   0.18 / 0.18 (Spearman, origins from Dec 1; on the dev houses 0.43 / 0.39 / 0.31 against 0.19). The band part of
   WIS is 4.8%, 3.5% and 0.8% lower; the median is v2's.
3. **It fixes the too-wide goods, not the too-narrow ones.** Gear, epics, world drops and bags were inside 88% of the
   time with v2 and 82% with v3 (bands 22% narrower, WIS 4.1% lower); goods over 10g 83% -> 77%. But the goods the
   audit found most under-covered are not helped: the event-touched tags stay at 73%, and on the raid unlock's
   target days (Dec 9-12) both engines held 76-79% at +1 day. v3 is better there in WIS (0.953-0.961 a day), but
   from ranking which goods are volatile, not from wider bands.
4. **The event term did not earn its place.** An event cell in the calibration (calm / near a major calendar event /
   near and touched by its priors) plus the priors' own event sd changed held-out WIS by under 0.1% (0.975, 0.982,
   0.995 with them). Learned causally it can only learn from an event's days once they have resolved, and there was
   one event. The scale of an event has to come from an earlier event; this data has none.
5. **Shrinking the event and drift priors toward no-change does not help at 1-7 days.** Keeping all of v2's move
   was best on the dev houses, the online choice stayed there, and on the held-out houses keeping none of it costs
   0.0%, 0.3% and 0.4% (ranges 0.999-1.001, 1.000-1.004, 1.002-1.009). At these horizons the priors move few goods
   by little; the retro's finding (they tie or lose over weeks) is not contradicted, it just does not show here.

A small, clear win at the two shorter horizons, a tie at +7 days, and no fix for the raid window. The proposal
(last section) is a shadow, not a switch.

## What v3 does

v3 runs v2 unchanged and replaces its band:

- **Scale.** For each good, x(t) = the trailing 6-hour median of log mkt on the hour grid, from the rows up to the
  origin only. At lag L (6 h to 7 days), the changes x(t) - x(t - L) over the last 14 days give a scale (1.2533 x
  the mean absolute change). A horizon H uses the longest lag measured with 24+ changes, times (H / L) ** 0.2 if L <
  H. The log scale is shrunk toward the median of the goods at the same price level (<10s, 10s-1g, 1-10g, >10g)
  with the weight of 3 days of evidence. A good with no history at all in a house with no pool yet keeps v2's
  band (the first day of a house).
- **Calibration.** The band is median x exp(q10 x scale) to median x exp(q90 x scale). q10 and q90 are the 10% and
  90% quantiles of (log actual - log median) / scale over v3's own past forecasts whose target has passed, the
  last 10 days of targets, only those whose scale was measured on 24+ changes. They are pooled over horizons
  (shrunk toward the prior, +-1.2816, by 200 rows), then per horizon (+1 / +3 / +7 days, shrunk toward the pool by
  800 rows), then per price level (800 rows toward the horizon). The quantiles are asymmetric when the misses are.
- **Median.** v2's. The option `shrink` keeps a share of v2's event and drift move (`shrink_mode: online` picks it
  at each origin from the resolved forecasts); the chosen share is 1.

The options were chosen on the dev houses (below). `forecast_v3.DEFAULT_OPTS` holds the chosen values.

## Tables

WIS is the backtest's (`backtest.wis`: (2/3)(pinball 0.1 + 0.5 + 0.9) on log prices), the mean over rows. "v3/v2" is
the ratio of the sums, with a 90% moving-block bootstrap range over target market days (blocks of 3 days, 2,000
draws; the houses of a day are resampled together, since they share the calendar). "Band part" is WIS minus its
median term (|error| / 3). "Median only" is v2's band moved onto v3's median (1.000: the same median). "Inside" is
the 10-90 band's coverage, with the same bootstrap. Width: the median log(p90 / p10).

### 1. Held-out houses 114, 117, 120, 124 (pooled), options chosen on 111, 113, 116

| horizon | n | target days | WIS v2 | WIS v3 | v3/v2 (90%) | band part v3/v2 | median only | inside v2 | inside v3 | below/above v3 | width v2 | width v3 | days v3 better |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| +1d | 61012 | 16 | 0.2230 | 0.2171 | 0.974 (0.963-0.984) | 0.952 | 1.000 | 78% (76-82) | 78% (76-81) | 11% / 11% | 0.99 | 0.82 | 13/16 |
| +3d | 56555 | 15 | 0.2615 | 0.2567 | 0.981 (0.971-0.991) | 0.965 | 1.000 | 78% (75-82) | 78% (75-82) | 11% / 11% | 1.13 | 1.01 | 13/15 |
| +7d | 33623 | 9 | 0.3088 | 0.3077 | 0.996 (0.993-0.999) | 0.992 | 1.001 | 78% (76-82) | 76% (74-79) | 12% / 12% | 1.35 | 1.14 | 6/9 |

### 2. Each held-out house

| house | +1d v3/v2 | +3d | +7d | inside v2 / v3 at +1d | +3d | +7d |
|---|---|---|---|---|---|---|
| 114 | 0.958 (0.941-0.974) | 0.970 (0.956-0.984) | 0.997 (0.994-1.001) | 79% / 78% | 78% / 77% | 79% / 75% |
| 117 | 0.977 (0.969-0.986) | 0.979 (0.971-0.986) | 0.993 (0.986-0.997) | 79% / 78% | 79% / 78% | 79% / 76% |
| 120 | 0.979 (0.967-0.991) | 0.988 (0.975-0.999) | 1.000 (0.993-1.007) | 78% / 79% | 77% / 79% | 77% / 76% |
| 124 | 0.979 (0.969-0.988) | 0.987 (0.978-0.994) | 0.995 (0.990-1.000) | 78% / 78% | 77% / 78% | 78% / 76% |

House 114 (his) gains most: its bands narrow from 0.69 to 0.59 log at +1 day (0.82 -> 0.72 at +3).

### 3. Dev houses 111, 113, 116 (in sample, for reference)

| horizon | v3/v2 (90%) | inside v2 | inside v3 | width v2 | width v3 | days v3 better |
|---|---|---|---|---|---|---|
| +1d | 0.962 (0.948-0.976) | 78% | 78% | 0.74 | 0.66 | 14/16 |
| +3d | 0.975 (0.964-0.988) | 77% | 77% | 0.85 | 0.79 | 13/15 |
| +7d | 0.996 (0.993-1.001) | 78% | 75% | 1.02 | 0.92 | 6/9 |

The held-out gains are about two thirds of the in-sample ones at +1 and +3 days, the same at +7.

### 4. The second guard: options chosen on the first half of the target days (all seven houses, targets to Dec 5), scored on the second (Dec 6 on)

| horizon | n | target days | v3/v2 (90%) | inside v2 | inside v3 | width v2 | width v3 | days v3 better |
|---|---|---|---|---|---|---|---|---|
| +1d | 55210 | 8 | 0.966 (0.965-0.969) | 79% | 78% | 0.96 | 0.82 | 8/8 |
| +3d | 61138 | 9 | 0.980 (0.970-0.988) | 78% | 80% | 1.08 | 1.06 | 7/9 |
| +7d | 46884 | 7 | 1.006 (0.996-1.016) | 81% | 76% | 1.35 | 1.10 | 4/7 |

The first half chose almost the same options (vol_days 4, which ties every longer window when no longer history
exists; beta 0; the event sd on; c0 1.25; cal_days 5). Its second half is the raid window.

### 5. Held out, by target window

| window | horizon | inside v2 | inside v3 | WIS v3/v2 | width v2 | width v3 |
|---|---|---|---|---|---|---|
| targets to Dec 7 | +1d | 78% | 78% | 0.984 | 0.98 | 0.77 |
| | +3d | 78% | 77% | 0.994 | 1.10 | 0.95 |
| | +7d | 75% | 73% | 1.000 | 1.00 | 1.00 |
| raid window (targets Dec 8 on) | +1d | 79% | 78% | 0.958 | 1.04 | 0.92 |
| | +3d | 78% | 79% | 0.968 | 1.15 | 1.11 |
| | +7d | 81% | 77% | 0.993 | 1.42 | 1.28 |

By target day (+1d, held out): inside v2 / v3 on Dec 8 80/79%, Dec 9 77/76%, Dec 10 77/76%, Dec 11 79/79%, Dec 12
77/76%, Dec 13 82/83%; WIS ratio 0.953-0.961 on each of those days. The first two target days (Nov 28-29) are
identical (no history: v3 keeps v2's band) and held 62-63% for both.

### 6. Held out, by price level, tag class and event cell

| group | n | items | inside v2 | inside v3 | WIS v3/v2 | width v2 | width v3 |
|---|---|---|---|---|---|---|---|
| <10s | 48498 | 434 | 76% | 78% | 0.974 | 1.08 | 1.04 |
| 10s-1g | 43958 | 529 | 78% | 78% | 0.991 | 1.07 | 0.99 |
| 1-10g | 28140 | 390 | 77% | 75% | 0.985 | 1.07 | 0.96 |
| >10g | 30594 | 433 | 83% | 77% | 0.985 | 1.05 | 0.87 |
| event-touched tags (event_driven, resist_fire, dungeon_drop, farm_elemental, elixir) | 30349 | 220 | 73% | 73% | 0.997 | 1.07 | 1.03 |
| gear, epic, world drop, bag | 24400 | 263 | 88% | 82% | 0.959 | 1.04 | 0.81 |
| other | 96441 | 676 | 77% | 78% | 0.982 | 1.07 | 0.99 |
| calm (no major event near) | 71167 | 1119 | 77% | 76% | 0.992 | 0.98 | 0.90 |
| near a major event | 48825 | 693 | 79% | 80% | 0.966 | 1.14 | 1.12 |
| near and touched by its priors | 31198 | 468 | 81% | 78% | 0.991 | 1.11 | 1.03 |

Pooled over +1, +3 and +7 days. The audit's 1-10g reading (65% inside, live) is 77% in this replay: the replay's
actual is the median within 3 hours of the target on every snapshot, the live scorer's was partly the next day's
average (the flaw the audit fixed).

### 7. Ablations (held out)

| variant | +1d v3/v2 | +3d | +7d | inside +1d / +3d / +7d |
|---|---|---|---|---|
| chosen (table 1) | 0.974 (0.963-0.984) | 0.981 (0.971-0.991) | 0.996 (0.993-0.999) | 78 / 78 / 76% |
| + the event cell and the priors' event sd | 0.975 (0.965-0.985) | 0.982 (0.972-0.991) | 0.995 (0.992-0.999) | 78 / 78 / 76% |
| prior band only (no calibration on its own forecasts: a new shadow's first days) | 0.982 (0.972-0.992) | 0.984 (0.974-0.994) | 0.998 (0.996-1.002) | 79 / 78 / 74% |
| untuned (the search's starting point) | 1.001 (0.987-1.019) | 1.025 (0.996-1.070) | 1.089 (1.056-1.160) | 80 / 81 / 85% |
| median: keep half of v2's event + drift move (v2's band moved onto it) | 1.000 (0.999-1.000) | 1.001 (0.999-1.002) | 1.001 (0.999-1.003) | |
| median: keep none of it | 1.000 (0.999-1.001) | 1.003 (1.000-1.004) | 1.004 (1.002-1.009) | |

Untuned, v3 loses: its calibration learned from a house's first days, whose scales were measured on a few hours of
history, and widened every later band (85% inside at +7 days). The one change that matters most in the search
(below) is to calibrate only on forecasts whose scale was measured on 24+ changes.

## Method

- **Data.** Houses 111, 113, 114, 116, 117, 120, 124 (the seven Normal houses). Hourly rows: the archives (every item,
  market days Nov 27 to Dec 12) extended by the data branch's hourly rows to Dec 14 07:29 UTC, restricted to the
  data branch's tracked goods (`state/tracked.json`, 1,097-1,163 goods a house). The tracked list was chosen on house
  114 later than the first origins, so the goods are not chosen causally; the forecasts are, and both engines get
  the same goods.
- **Origins.** One per market day, the first snapshot at or after 10:20 UTC (the live forecasts are made just after
  10:00), 16 a house: market day Nov 27 (its last snapshot, Nov 28 07:26, the API's first hours) to Dec 12. Every
  horizon whose target has an actual: +1d to Dec 13, +3d to Dec 14, +7d from origins up to Dec 6.
- **Both engines at each origin.** `backtest.live_env(house)`: today's calendar, priors and settings (forecast.model
  v2 with its live switches `forecast.v2`, recurring events on, band_scale), the view built the way the live run
  builds it, the market drift from the daily rows closed by the origin; `forecast_items(model="v2")` on the hourly
  rows up to the origin (all of them since Nov 28: less than the live run's 21 days). v3 is `forecast_v3.apply` on
  those points with the scale from the same rows and a calibration fitted on that house's earlier origins whose
  targets had passed (`fit_calibration` drops any other row; a test checks it).
- **Actual.** The median mkt within 3 hours of the target (the live scorer's window), from the archive and data
  branch rows; rows without one are not scored. Both engines are scored on the same rows.
- **Scores and ranges.** As in the tables' header. Coverage counts p10 <= actual <= p90.

### The overfitting guard

The options were chosen by a coordinate search (`choose`: each option in turn, the others at the best so far) on
the dev houses 111, 113 and 116, minimizing v3's mean WIS averaged over the three horizons, then scored once on the
held-out houses with v2 beside it. The second guard repeats the search on the first half of the target days (to Dec
5) of all seven houses and scores the second half (table 4). The search on dev (mean WIS over the horizons):

| option | values tried (dev objective) | chosen |
|---|---|---|
| vol_days | 4: 0.2346, 7: 0.2341, 10: 0.2340, 14: 0.2340, 21: 0.2340 | 14 |
| estimator | mad 0.2340, mean_abs 0.2332 | mean_abs |
| k_items | 1: 0.2344, 3: 0.2332, 10: 0.2350 | 3 |
| beta | 0: 0.2311, 0.1: 0.2307, 0.2: 0.2307, 0.35: 0.2314, 0.5: 0.2332 | 0.2 |
| mix_v2 (v2's band in the scale) | 0: 0.2307, 0.25: 0.2315, 0.5: 0.2329, 0.75: 0.2349 | 0 |
| event_sd | 0: 0.2307, 1: 0.2308 | 0 |
| cells | none 0.2308, event 0.2307, level 0.2305, slow 0.2307, event+level 0.2306, ... | level |
| min_cal_n | 0: 0.2305, 24: 0.2280, 72: 0.2292 | 24 |
| cal_days, k_cell, k0 | within 0.0003 of each other | 10, 800, 200 |
| c0 | 1: 0.2280, 1.25: 0.2282, 1.5: 0.2296 | 1 |
| shrink | 1: 0.2280, 0.75: 0.2282, 0.5: 0.2286, 0.25: 0.2291, 0: 0.2298 | 1 |
| shrink_mode | fixed 0.2280, online 0.2280 | online (same) |

v2's objective on the dev houses is 0.2327; the chosen v3 0.2280.

**What was seen before the final choice (for the record).** The candidate went through three rounds on the same
data. Round 1 had no `min_cal_n`, a narrower grid (vol_days to 10, beta 0.35-0.5, k_cell and k0 to 800), and
scored on the held-out houses 0.988 (0.972-1.009), 1.009 (0.989-1.038) and 1.039 (1.025-1.071): too wide, 83-84%
inside, losing at +7 days. The cause was found on the dev houses (the calibration's quantiles 1.6-1.8 scales where
the dev rows' best was 1.2-1.5, from the first days' thinly measured scales); round 2 added `min_cal_n` and widened
the grid where the dev search sat on its edge (beta, vol_days, k_cell, k0); round 3 widened beta and vol_days again
for the same reason and chose the same options as round 2 (identical held-out numbers); the final run adds tables,
not choices. The held-out
houses' round-1 numbers were seen before round 2, so the guard is not pristine: the change it led to was diagnosed
and chosen on dev rows only, and the time-split guard agrees.

## Caveats

- **Two and a half weeks and one event.** 16 origins a house; +7 days has 9 target days (Dec 4-12), 5 of them in the
  raid window. The houses share the calendar and the patch, so seven houses are not seven independent tests of the
  raid: the bootstrap resamples days, not houses, for that reason.
- **The raid window is not fixed.** Neither engine holds 80% on the unlock's target days; a causal event scale needs
  an earlier event to learn from. The Jan 12 raid week (and Winter Veil from Dec 15, already in `major_types`) is
  the next test of the event cell.
- **Coverage here is 78% for v2, the audit's live reading 73-77%.** The replay measures every actual on the
  snapshots around the target, without the daily fallback the audit found and fixed, and covers all seven houses;
  the ranking of the engines is what this race measures, not the live scorecard's level.
- **The calibration needs v3's own resolved forecasts.** In the race it has them from the second day on. A live
  shadow would start on the prior band (table 7: 0.982 / 0.984 / 0.998, still ahead at +1 and +3 days) until its own
  scores accumulate.
- Today's calendar and priors are used at every origin, for both engines (as in the audit's replay): the entry
  raids-dec9 dates from Dec 2 (57d8ad1), so earlier origins see a calendar written after them.
- The tracked goods were chosen on house 114 on a later day (selection not causal; the forecasts are).

## Proposal (the owner decides; nothing here is applied)

v3 wins clearly at +1 and +3 days on every held-out house and in the time split, by 2-3% of WIS, with the same
coverage and narrower bands; it ties at +7 days and does not fix the raid window. That is enough for a **shadow**,
not for the live model. What a research update would switch, in order:

1. **`forecast.shadow: v3`** in `config/settings.yaml`. This needs code first: `configcheck` accepts only off / v2
   for `forecast.shadow`, and `pipeline.shadow_forecast` runs the shadow only while the live model is legacy. The
   change: let the shadow run beside a v2 live model when it is `v3`, log its points with `log_forecasts(...,
   ns="_v3")` (learn/forecasts_v3/, scored into learn/scores_v3/ by `score_forecasts(..., ns="_v3")`), and keep
   v3's columns `scale`, `scale_n`, `move`, `event`, `slow` and `median_v2` in its logged rows.
2. **The calibration from its own scores.** At each run, the scored rows of learn/scores_v3/ of the last 10 days,
   joined to their logged columns, go to `forecast_v3.fit_calibration(rows, now)` and the result to
   `forecast_items(..., model="v3", v3_calib=...)`. Until then the shadow runs on the prior band.
3. **The live switch** (`forecast.model: v3`, which the settings check refuses today) only after the shadow's own
   scorecard (`forecast.shadow_scorecard`) has two weeks across the Jan 12 raid week, and only if it still wins there.

Do not use the event cell or the median shrink: both are in the code as options and neither earned a place.
