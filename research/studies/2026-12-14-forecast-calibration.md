# Are the live forecasts calibrated? (audit of the logged and scored forecasts, Dec 14, 2026)

Script: `research/studies/forecast_calibration.py` (rerunnable on a copy of the data branch; it prints every table
below). Data: the data branch of Dec 14, 04:39 UTC: 32,689 scored forecasts of house 114 (1,024 goods), made on 15
market days (Nov 27 to Dec 12; market day Dec 2 has no set, the switch to market days skipped it), targets up to Dec
13. 17 forecasts expired unscored (no data), 29 are pending. No +30d target has passed yet.

## What we found, in plain words

1. **The live v2 bands are too narrow, and only in the raid window.** Since v2 went live (forecasts from market day
   Dec 3) the 10%-90% band held 77% of outcomes at +1 day (90% range 75-80%), 73% at +3 days (70-76%) and 74% at
   +7 days (72-76%), with the misses split evenly between the two tails (12-14% each). On the target days before the
   raid window (Dec 3-7) it held 81% at +1 and +3 days, right on target; on Dec 8-13 (the run-up to the Dec 9 unlock
   and the fall after it) 70-75%. To hold 80% in that window the band needed 1.22-1.33 times its width; before it,
   0.97. By price level, goods at 1-10g were inside only 65% of the time and goods over 10g 86%. By tag, the
   event-touched goods missed most (event_driven 58%, resist_fire 55%, dungeon_drop 59%, farm_elemental 60% at +3
   days), while gear, epics, world drops and bags were inside 90-96% (too wide).
2. **The median is not biased at 1-7 days; the "bias" is the market's move on a few days.** Over each horizon the
   median error is within a point and a half of zero, and every range includes zero (v2: -0.003, +0.012, -0.013 log).
   Day by day, the median error follows the market's own move since the forecast (correlation 0.93 over target
   days): +0.04 to +0.10 on Dec 8-10 (the raid run-up), -0.03 to -0.06 on Dec 11-13 (the fall after it), about
   zero before. **The "14-day forecasts run 9% low" finding (R20261213-1946-01) was three forecast days (made Nov 28,
   29, 30 UTC: market days Nov 27-29), all aimed at Dec 12-14**: median errors +0.071, +0.088, +0.030. That is one event seen three times, not a
   steady drift, as the priors retro found from the other side.
3. **v2 beats v1 out of sample on the median at +1 and +3 days, ties at +7, and pays for it with bands that are too
   narrow.** Both engines replayed causally at every live origin (the replay reproduces the logged forecasts within
   0.2-1.7% at the median) and scored on the same actuals: v2 is closer by 0.036-0.038 log at +1 day (every one of
   14 forecast days), 0.020-0.023 at +3 days (10 of 12 days), and level at +7 days (+0.005 and -0.005, ranges across
   zero). Its typical miss at +1 day is 12.7-13.8% against legacy's 15.5-16.6% and the stayed-put price's 16.0-16.4%.
   In the v2 era legacy's wider bands held 83%, 81% and 83%; v2's held 77%, 73% and 75%.
4. **Two flaws in the public instruments, fixed** (below): the scorer measured a target that fell in a snapshot gap
   on the next 24 hours' average, which turned two whole +3-day sets (targets Dec 8 and Dec 9, 10:04 UTC) into a
   raid-day reading (median error +0.098 and +0.145; +0.028 and +0.069 measured at the target); and the forecast-bias
   finding counted rows, not forecast days, so three days of one event read at confidence 0.8.
5. **What is fine:** no forecast is scored twice; survivor loss is small (17 expired); the scorecard keeps horizons
   apart. Horizons aimed at the same target day share its market (the target-day errors of +1 and +3 day forecasts
   correlate 0.67), so a reading that pools horizons has no more independent days than its target days. Every
   range here counts days, not rows.

The forecasts are logged for house 114 only, so there is no reading by house.

## Tables

All ranges are 90%, two-way (items and target days resampled together, `research_stats.day_cluster_ci`). "Median
err" is log(actual / forecast median): above zero, the forecast was low. "Miss" is the median absolute % error;
"skill" is 1 - miss / the stayed-put miss on the same rows. v1 = forecasts made up to market day Dec 1 (legacy
live); v2 = from Dec 3 (57d8ad1 merged Dec 2 09:01 UTC).

### 1. By model era and horizon

| model | horizon | n | items | fc days | inside 10-90 | below p10 | above p90 | median err (log) | miss | skill | band width (log) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v1 | +1d | 3366 | 918 | 5 | 75% (71%-79%) | 10% (8%-12%) | 15% (12%-18%) | +0.005 (-0.010 to +0.026) | 16.3% | +0.03 | 0.54 |
| v1 | +3d | 3380 | 928 | 5 | 81% (77%-85%) | 8% (5%-9%) | 12% (9%-14%) | +0.017 (-0.012 to +0.053) | 17.1% | +0.03 | 0.72 |
| v1 | +7d | 3390 | 936 | 5 | 83% (80%-88%) | 6% (4%-8%) | 11% (8%-13%) | +0.034 (+0.011 to +0.067) | 23.9% | +0.04 | 1.01 |
| v1 | +14d | 1550 | 920 | 3 | 82% (77%-93%) | 7% (2%-10%) | 11% (4%-15%) | +0.051 (+0.022 to +0.119) | 31.0% | +0.06 | 1.31 |
| v2 | +1d | 9604 | 1001 | 10 | 77% (75%-80%) | 12% (9%-16%) | 10% (9%-12%) | -0.003 (-0.020 to +0.012) | 13.9% | +0.15 | 0.64 |
| v2 | +3d | 7642 | 988 | 8 | 73% (70%-76%) | 13% (9%-17%) | 14% (11%-18%) | +0.012 (-0.015 to +0.051) | 19.6% | +0.11 | 0.76 |
| v2 | +7d | 3757 | 968 | 4 | 74% (72%-76%) | 13% (10%-15%) | 13% (11%-16%) | -0.013 (-0.039 to +0.022) | 24.8% | +0.01 | 0.89 |

### 2. v2 bands before and in the raid window (target market days Dec 8-13)

| window | horizon | n | target days | inside | below | above | band factor for 80% |
|---|---|---|---|---|---|---|---|
| Dec 3-7 | +1d | 3767 | 4 | 81% | 9% | 10% | 0.97 |
| Dec 3-7 | +3d | 1829 | 2 | 81% | 8% | 11% | 0.97 |
| Dec 8-13 | +1d | 5837 | 6 | 75% | 14% | 11% | 1.22 |
| Dec 8-13 | +3d | 5813 | 6 | 70% | 14% | 16% | 1.33 |
| Dec 8-13 | +7d | 3757 | 4 | 74% | 13% | 13% | 1.23 |

The factor over the whole v2 era (both half-widths, in log; range over target days): +1d 1.11 (1.02-1.21), +3d 1.26
(1.13-1.38), +7d 1.23 (1.15-1.32). v1: 1.18, 0.99, 0.92, 0.92 (+14d), each with a range that includes 1.

### 3. By target week (+1d to +7d, both eras)

| horizon | week | n | fc days | inside | below | above | median err | skill |
|---|---|---|---|---|---|---|---|---|
| +1d | W48 (Nov 28) | 275 | 1 | 89% | 4% | 7% | +0.062 | +0.06 |
| +1d | W49 (Nov 30-Dec 6) | 5888 | 7 | 77% (74-81) | 10% | 13% | -0.002 | +0.12 |
| +1d | W50 (Dec 7-13) | 6807 | 7 | 75% (72-78) | 13% | 11% | +0.000 | +0.13 |
| +3d | W49 | 4295 | 6 | 81% (78-84) | 8% | 11% | +0.011 | +0.06 |
| +3d | W50 | 6727 | 7 | 72% (69-75) | 13% | 15% | +0.016 | +0.11 |
| +7d | W49 | 640 | 2 | 93% | 1% | 5% | +0.079 | -0.06 |
| +7d | W50 | 6507 | 7 | 76% (74-79) | 10% | 13% | +0.001 | +0.03 |

### 4. By price level of the forecast median (+1d to +7d pooled)

| model | level | n | items | inside | below | above | median err |
|---|---|---|---|---|---|---|---|
| v1 | <1s | 598 | 72 | 79% (72-85) | 4% | 17% | +0.068 |
| v1 | 1-10s | 2955 | 309 | 81% (78-84) | 5% | 14% | +0.037 |
| v1 | 10s-1g | 2996 | 314 | 81% (78-85) | 7% | 12% | +0.025 |
| v1 | 1-10g | 1643 | 201 | 77% (72-81) | 10% | 13% | +0.007 |
| v1 | >10g | 1944 | 220 | 77% (72-82) | 13% | 10% | -0.033 |
| v2 | <1s | 1099 | 80 | 69% (63-74) | 15% | 16% | +0.000 |
| v2 | 1-10s | 5831 | 334 | 75% (73-79) | 12% | 13% | +0.003 |
| v2 | 10s-1g | 5966 | 344 | 74% (71-77) | 13% | 13% | +0.012 |
| v2 | 1-10g | 3882 | 230 | 65% (60-71) | 17% | 18% | -0.002 |
| v2 | >10g | 4225 | 227 | 86% (83-89) | 8% | 6% | -0.019 |

### 5. By demand tag, v2 era (the script prints every tag with 8+ items; the ends here)

| tag | horizon | items | inside | below | above | median err (log) |
|---|---|---|---|---|---|---|
| resist_fire | +3d | 21 | 55% (42-69) | 30% | 15% | -0.143 (-0.253 to +0.061) |
| device | +3d | 20 | 56% (44-70) | 25% | 19% | +0.003 |
| event_driven | +3d | 118 | 58% (49-67) | 7% | 35% | +0.216 (+0.097 to +0.366) |
| dungeon_drop | +3d | 47 | 59% (47-70) | 32% | 9% | -0.123 (-0.301 to -0.065) |
| farm_elemental | +3d | 18 | 60% (45-76) | 28% | 12% | -0.131 (-0.228 to -0.037) |
| food | +1d | 53 | 66% (59-73) | 21% | 13% | -0.022 |
| elixir | +3d | 55 | 69% (58-80) | 8% | 23% | +0.138 (+0.027 to +0.305) |
| endgame_crafting | +3d | 181 | 72% (66-78) | 19% | 10% | -0.045 (-0.078 to -0.017) |
| pre_raid_bis | +3d | 78 | 80% (73-87) | 16% | 4% | -0.076 (-0.131 to -0.037) |
| bot_heavy | +1d | 102 | 89% (85-92) | 6% | 5% | -0.001 |
| gear | +1d | 116 | 91% (88-94) | 5% | 4% | -0.011 |
| epic | +1d | 91 | 93% (90-95) | 4% | 4% | -0.001 |
| world_drop | +3d | 72 | 93% (90-96) | 3% | 4% | +0.021 |
| bag | +1d | 23 | 96% (91-99) | 4% | 1% | +0.001 |

Tags that carry a bias at +3 days with a range clear of zero: event_driven and elixir low (the goods rose more than
forecast: the raid), dungeon_drop, farm_elemental, endgame_crafting and pre_raid_bis high (they fell more). Each tag
is a handful of goods moving together in one fortnight: close to one observation each.

### 6. By target market day (+1d to +7d pooled)

| target day | horizons | n | median err | market's move since the forecast | inside | below | above |
|---|---|---|---|---|---|---|---|
| Nov 28 | +1d | 275 | +0.062 | -0.193 | 89% | 4% | 7% |
| Nov 29 | +1d | 352 | +0.017 | +0.001 | 81% | 6% | 13% |
| Nov 30 | +1d,+3d | 1188 | +0.038 | +0.005 | 76% | 10% | 15% |
| Dec 1 | +1d,+3d | 1263 | +0.031 | +0.003 | 75% | 8% | 17% |
| Dec 2 | +1d,+3d | 1834 | +0.000 | +0.000 | 76% | 10% | 14% |
| Dec 3 | +3d | 916 | +0.013 | +0.011 | 79% | 9% | 13% |
| Dec 4 | all | 2120 | -0.003 | -0.003 | 84% | 8% | 8% |
| Dec 5 | +1d,+7d | 1267 | +0.000 | +0.000 | 83% | 7% | 9% |
| Dec 6 | all | 2799 | +0.000 | +0.015 | 81% | 9% | 10% |
| Dec 7 | all | 2800 | +0.021 | +0.026 | 80% | 8% | 13% |
| Dec 8 | all | 2859 | +0.041 | +0.050 | 77% | 9% | 15% |
| Dec 9 | +1d,+3d | 1936 | +0.102 | +0.075 | 70% | 8% | 22% |
| Dec 10 | all | 2854 | +0.045 | +0.031 | 73% | 10% | 17% |
| Dec 11 | all | 2855 | -0.027 | -0.035 | 73% | 16% | 11% |
| Dec 12 | all | 2917 | -0.057 | -0.060 | 70% | 21% | 9% |
| Dec 13 | all | 2904 | -0.021 | -0.028 | 76% | 15% | 9% |

The first target day's stayed-put price is an Auctionator scan day's (the first API day), so it is left out of the
correlation (0.93 without it, 0.20 with it). These are the stored scores: the Dec 8 and Dec 9 rows hold the two +3d
sets measured on the daily fallback (section 9).

### 7. The +14d forecasts

| made (market day) | target | n | median err | market's move | inside |
|---|---|---|---|---|---|
| Nov 27 | Dec 12 00:25 | 287 | +0.071 | +0.031 | 98% |
| Nov 28 | Dec 13 00:01 | 353 | +0.088 | +0.077 | 83% |
| Nov 29 | Dec 14 00:13 | 910 | +0.030 | +0.060 | 76% |

### 8. Both engines replayed at every live origin, scored on the live actuals

| era | horizon | n | fc days | miss legacy | miss v2 | stayed put | inside legacy | inside v2 | width legacy | width v2 | v2 gain (log) | days v2 closer |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| v1 | +1d | 2785 | 4 | 15.5% | 12.7% | 16.0% | 71% | 82% | 0.54 | 0.66 | +0.036 (+0.026 to +0.046) | 4/4 |
| v1 | +3d | 2786 | 4 | 16.2% | 15.5% | 16.9% | 78% | 88% | 0.70 | 0.97 | +0.020 (+0.009 to +0.029) | 3/4 |
| v1 | +7d | 2786 | 4 | 23.5% | 23.8% | 24.8% | 81% | 90% | 0.95 | 1.45 | +0.005 (-0.006 to +0.017) | 3/4 |
| v2 | +1d | 9526 | 10 | 16.6% | 13.8% | 16.4% | 83% | 77% | 0.80 | 0.64 | +0.038 (+0.029 to +0.048) | 10/10 |
| v2 | +3d | 7578 | 8 | 21.5% | 19.5% | 22.1% | 81% | 73% | 0.89 | 0.76 | +0.023 (+0.008 to +0.039) | 7/8 |
| v2 | +7d | 3732 | 4 | 24.1% | 24.5% | 25.2% | 83% | 75% | 1.03 | 0.92 | -0.005 (-0.015 to +0.005) | 1/4 |

"Gain" is the mean of |legacy error| - |v2 error| (above zero: v2 closer). Replay fidelity, the replayed live engine
against the logged forecasts: median |log gap| of the medians 0.003 / 0.009 / 0.017 (legacy, +1/+3/+7d) and 0.002 /
0.004 / 0.013 (v2); coverage logged against replayed 74/71%, 80/78%, 82/81% (legacy) and 77/77%, 73/73%, 74/75% (v2).
The first origin (Nov 28 00:25) had no hourly history and is not replayed.

### 9. The scorer's daily fallback

2,061 rows were scored on a market day's average (`actual_from: daily`); 1,956 of them were goods with hourly
snapshots whose target fell in a gap (the heartbeat slept), with snapshots on both sides within 12 hours. Bridged,
the actual moves by 10% at the median.

| horizon | made | target | n | median err, daily | bridged | inside, daily | bridged |
|---|---|---|---|---|---|---|---|
| +3d | Dec 5 | Dec 8 10:04 | 967 | +0.098 | +0.028 | 76% | 77% |
| +3d | Dec 6 | Dec 9 10:05 | 964 | +0.145 | +0.069 | 66% | 75% |

### 10. Overlapping horizons

Correlation over target days of the median errors of forecasts aimed at the same day: +1d with +3d 0.67 (12 days),
+1d with +7d 0.54 (9), +3d with +7d 0.20 (8).

## Flaws found in the public instruments, and the fixes

1. **The scorer's daily fallback measured another quantity** (`forecast.score_forecasts`). The fallback to the
   target's market-day row is meant for goods without hourly data. It also caught every target that fell in a gap of
   the snapshots. A market day starts at 10:00 UTC and since Dec 3 the forecasts are made just after it, so a target
   in a morning gap was scored on the average of the 24 hours *after* the target. On Dec 8 and 9 those 24 hours
   were the raid unlock. The snapshot before the Dec 8 gap was at 07:04:00, 26 seconds outside the 3-hour window.
   **Fix:** when no snapshot at all falls within 3 hours of the target but the item has snapshots, the last priced
   one before and the first after, each within 12 hours (`BRIDGE_HOURS`), are interpolated in log
   (`forecast.bridge_actual`, `actual_from: hourly_bridge`). A sold-out target (rows without a price) and a gap wider
   than 12 hours keep the daily fallback. Tests: `tests/test_forecast_calibration.py`
   (`test_a_gap_in_the_snapshots_is_bridged_not_scored_on_the_next_day_average`,
   `test_a_sold_out_target_or_a_gap_too_wide_keeps_the_daily_fallback`, `test_bridge_actual_*`). The stored
   scores are not rescored (the data branch is append-only); section 9 shows what the fix changes.
2. **The forecast-bias finding counted rows** (`research.find_forecast_bias`). It needed 30 rows and took its
   confidence from them (0.3 + rows/300), so 1,550 rows of three forecast days aimed at one fortnight read "14-day
   forecasts run 9% low" at confidence 0.8. **Fix:** the unit is the forecast day: the median error of each day, at
   least `min_days` (7) of them, their median at least 0.08 from zero and their 90% t-range clear of zero;
   confidence 0.3 + days/30 (at most 0.8). On today's scores it finds nothing. Tests:
   `test_forecast_bias_counts_forecast_days_not_rows`, `test_forecast_bias_needs_a_steady_bias_over_enough_days`.

Checked and not flaws: no score key appears twice; pending targets are retried and expire into `unscored` (17); the
scorecard and the by-tag card keep horizons apart and the by-tag card already uses day-clustered ranges; `cap_band`
keeps p10 below the median; the scorecard counts forecast days by UTC date, which gives the same count as market
days on this log. Not audited: the drift and its clamp separately (the logs do not carry the drift); at 1-7 days the
medians are unbiased, so they cost nothing measurable there, and +30d has no score yet.

## Method

- Forecasts and scores from `learn/forecasts/` and `learn/scores/` of the data branch (only house 114 is
  forecast). The model era is set by the forecast's time against the v2 switch (57d8ad1, Dec 2 09:01 UTC); the logs
  carry no model field.
- Inside: p10 <= actual <= p90, the scorer's `covered`. Below and above: actual < p10, actual > p90.
- Ranges: `research_stats.day_cluster_ci` (two-way, 500 draws), the day being the target's market day: the
  forecasts of one day share one market move, so the days are the sample (v2: 10 forecast days at +1d, 8 at +3d, 4
  at +7d; v1: 5, 5, 5 and 3 at +14d). A weighted median gives the range of the median error.
- Band factor: the 80th percentile of |error| / half-width on the error's side, in log around the median.
- Replay: `backtest.live_env(114)` with today's calendar, priors and settings for both engines (so it compares
  engines, not assumptions), the view and market drift built from the data branch's hourly rows up to each live
  origin (21 days), `forecast_items` with model legacy and v2, paired with the live scored rows by item, horizon and
  origin, so both share the live actual. v2's level model is fitted at each origin on 114's past only; its own
  settings were tuned on the dev houses (114 is a holdout), so this is out of sample for both.

## Caveats

- Two and a half weeks, one big event. Every reading about the raid window is one event: the next test is the
  Jan 12 raid week and the calm weeks before it.
- v2's +7d reading has four forecast days, all aimed into the raid window.
- The v1 era starts on the first API days (the first forecast's volatility came from Auctionator scans: bands of
  1.1 to 4.1 log wide, inside 89-98%), so v1's live numbers mix a start-up with the model. The replay removes that.
- Bridged actuals are an interpolation over up to 12 hours; the alternative they replace is worse, not perfect.

## Proposals (assumptions: the owner decides; nothing here is applied)

1. **Do not accept R20261213-1946-01** (a default drift of +2.05% a week). The evidence is three forecast days of one
   event; at 1-7 days the medians are unbiased, and the fixed finding no longer fires on these scores.
2. **v2's band width: wait, then widen for events, not everywhere.** The bands held 81% on the calm days and needed
   1.22-1.33 times their width in the raid window. A global factor (1.11 at +1d, 1.26 at +3d, 1.23 at +7d from
   these numbers) would make the calm-day bands too wide. The candidate is an event term: widen v2's band on targets
   within a few days of a major calendar event (the raid unlock) by about 1.25. Measure it again on the Jan 12 raid
   week before any change; it would go through a research update (`config/model.yaml` or the priors' `sd`).
3. **Keep a legacy shadow while v2 is live** (a pipeline change: `forecast.shadow` runs only while the live model is
   legacy, so since Dec 2 nothing scores v1 beside v2), and log the model's name with each forecast. The replay
   here stands in for it; a live shadow would keep the comparison going without a study.
4. **Watch the price levels:** 1-10g goods sat inside 65% of the time and goods over 10g 86%. A per-level band
   would be a new assumption; ten days of one fortnight do not carry it yet.
