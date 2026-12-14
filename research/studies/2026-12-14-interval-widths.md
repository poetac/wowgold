# How wide should the forecast bands be? (Dec 14, 2026)

Script: `research/studies/interval_widths.py`. To rerun it you need a copy of the data branch and the hourly archives
of the releases `archive-2026-11` and `-12`. Stage 1 replays the live engine at one origin per market day on the
seven Normal houses, about a minute a house with `--jobs 2`. Stage 2 prints every table below in seconds. The
calibration layer under test is `research/studies/interval_widths_layer.py`. **Nothing in `src/` or `config/`
changes.** The layer failed the rule that was written before the test week was read, so it ships as a study only.
Every number here is derived; no raw rows.

## What we found, in plain words

1. **On average the live engine's 80% band is about right. Its shape is wrong, and it is wrong by kind of good.**
   The study replays the engine on the seven houses: 223,451 forecasts from origins Nov 30 to Dec 12, all out of
   sample because each one sees only the hours before its origin. The 10-90 band held 82% at +1 and +3 days in the
   calm week (target days Dec 1-7) and 76-79% in the raid week (Dec 8-14). The bands the engine implies at its other
   levels miss in opposite directions. The 50% band held 54-63%, so the middle is too wide. The 95% band held
   88-92%, so the tails are too narrow. The misses are fat-tailed: a share of the goods jump.
2. **Across kinds of good the errors cancel out.** Some groups are too wide. Gear, epics and world drops landed
   inside the 80% band 86-92% of the time, low-level materials and ore 86-90%. Others are too narrow. Consumables
   landed inside 70-71% of the time and event-touched goods 68-76%, getting worse with the horizon. On 111, 113 and
   114, event goods held only 64-65% at +7 days. The live log of 114 says the same, as the Dec 14 calibration audit
   found. In the v2 era it held 77%, 73% and 74% at +1, +3 and +7 days, with event goods at 58-71% and gear at 90-93%.
3. **The calibration layer fixes the shape and the gear. It does not fix the raid week.** The layer rescales each
   band by the quantiles of the engine's own past misses. It does this per horizon and tag group, pooled over the
   seven houses and shrunk toward the horizon's factor, with an extra multiplier near major events. It is fitted
   only on forecasts that had already resolved. On the held-out week:
   - The 50% band went from 56% held to 47% at +1 day (54% to 44% at +3), and the 95% band from 88% to 94% (88% to
     92%). Both are now close to nominal.
   - Gear's 80% band went from 89-91% to 79-82%, with 3.2-5.2% lower WIS. Consumables went from 66-72% to 72-74%.
   - The log WIS (the repo's scorer) fell 0.7%, 0.4% and 0.6% at +1, +3 and +7 days. Pooled, the ratio is 0.995
     (90% interval 0.993-0.996). The three-band WIS (50/80/95 and the median) fell 1.8% (0.982, 0.978-0.985).
   - **The 80% band did not come closer to 80%.** It went 77% to 77% at +1 day, 76% to 74% at +3, and 79% to 76%
     at +7. The calm first week taught the layer that materials and gear needed less width (80% factors below 1),
     and then the raid week needed more. The event multiplier could learn only from the first raid-window targets,
     once they had resolved. By the data's end it reads 1.14-1.23: near the unlock the band needed 14-23% more width
     than on calm days, close to the audit's 1.22-1.33. That came too late for this event, and one event is not a
     rule.
4. **Verdict: NOT BETTER by the pre-registered rule.** The coverage part was not met; the WIS part was. The layer's
   small WIS win comes from narrowing the goods that were too wide, while pooled 80% coverage slipped 0-3 points in
   the week that mattered. Fitted on 114's own live log instead (one house, which is what a live step would read),
   it does worse: +7 days held 65% and WIS got 2.8% worse. So nothing is switched on. The owner can order a re-test
   (finding 1 of the external file): the same rule after Winter Veil, when one event's resolved rows will exist
   before the next event.
5. **For new cards, 17 days of daily rows (Nov 27 to Dec 13) back much wider bands than the cards carry.** Take a good's change from a
   3-day base window to a 3-day window two weeks later. Across the goods of a group it spreads 1.0-1.9 in log
   (10-90), with gear at 0.48. The spread grows with the horizon like H^0.1 to H^0.45. Carried out to a quarter ahead,
   all tracked goods together need about 2.4: gear 0.8, materials 1.7, event goods 4.7. That matches the lifecycle study's
   one-good band, whose median over the fifteen frozen cards is 2.47. The frozen cards' own 10-90 widths are 0.70 to
   1.45 (median 0.90) at 10 to 47 weeks: about what the archive shows at **two weeks**. A one-good card can
   be narrower: a good's own spread across houses and start days runs from 0.25 (gear) to 1.0 and looks
   flat from 3 to 12 days. The
   guidance table below gives the floor the archive backs. (Red team, `REDTEAM-2026-12-14c.md` F5-F6: the 12-day
   column rests on 2 start days and the 10-day one on 4, all with targets in the raid week, and a 10-90 width read
   on 14 values of 2 start days runs low, so "flat" is not shown and the one-good floor is a lower bound.)

## Pre-registration (written after the dev split, before the test split was read)

Dev = target market days Dec 1-7 (origins Nov 30 to Dec 6; the replay's first two origins, with under 30 hours of
archive behind them, are left out of fit and score). Test = target market days Dec 8-14, the last week, all seven
Normal houses. The test split is read once, with these options fixed on dev:

- the layer: `wowgold.widths` mode `conformal`; per horizon and tag group, factors at 50/80/95% from the side ratio
  of every resolved forecast of the seven houses, partially pooled toward the horizon's all-group factor with
  `k_clusters` 5 (the dev grid's best of 5 / 20 / 80), `window_days` 14 (7, 14 and 28 tied on dev, which is shorter
  than a week; the tie goes to the middle), the event-window multiplier on (near a major calendar event: from 4
  days after its start to 3 days before it), factor bounds 0.6-2.5;
- rolling origin: the factors used at an origin are fitted only on rows whose target passed at least 3 hours
  before it.

**"Better"** means both:
- (a) **coverage**: at each of +1, +3 and +7 days, the 80% band's coverage after is closer to 80% than before (or
  both are within 2 points of it); and pooled over the three horizons, the 50% and the 95% band are each closer
  to their nominal level after than before;
- (b) **log WIS** (the repo's scorer, `backtest.wis`: (1/3)|y - m| + (1/15) IS of the 10-90 band, log prices):
  the mean after / before is below 1.000 at each of +1, +3 and +7 days, and the 90% moving-block bootstrap
  interval (target days, blocks of 3, houses together) of the ratio pooled over the three horizons lies entirely
  below 1.000.

If both hold, the layer ships in code behind `forecast.widths` (mode `off` by default; the owner decides). If not,
the study ships alone. +14 days is reported, not judged: its only test rows come from origins Nov 30 and before,
when no 14-day forecast had resolved (the layer then borrows the shortest horizon's factor). The 3-band WIS (50, 80,
95 and the median, K = 3) and the live log of house 114 are read beside the rule, not in it.

Two things were done on dev before this section was written. One was the grid: `window_days` 7 / 14 / 28 by
`k_clusters` 5 / 20 / 80, scored by the three-band WIS over +1/+3/+7 days. The other was one cleaning, also decided on
dev: origins Nov 27 and 28 are left out. Their bands were built on under 30 hours of archive and held 66% at +1 day,
which taught the layer a factor of 1.6 that no live day needs.

## Method

- **Forecasts.** `backtest.live_env` supplies today's calendar, priors and settings. `forecast_items` runs with the
  live switches (`forecast.model` v2 and its v2 options) at the first snapshot at or after 10:20 UTC of each market
  day, for the tracked goods, at +1, +3, +7 and +14 days. The actual is the median `mkt` within 3 hours of the
  target, the live scorer's window. The study also reads the live engine's own logged forecasts: house 114,
  `learn/scores`, 32,711 rows made Nov 27 to Dec 12. There is no `learn/forecasts_v2` shadow to read. The shadow is
  v2 and so is the live model, so the shadow runs nothing (the pipeline: "the shadow naming the live engine runs
  nothing").
- **50% and 95% bands from an engine that prints only 10-90.** The engine builds its own p25 as median x
  exp(-(0.6745/1.2816) x the lower half-width). The 50% and 95% bands here are built the same way on each side, with
  z ratios 0.526 and 1.529.
- **The layer.** Take a resolved forecast and divide |y - m| by the band's half-width on y's side. This side ratio r
  is at most 1 exactly when y falls inside the 10-90 band. The factor at level a is the conformal a-quantile of r
  (rank ceil((n+1)a)) over the resolved rows of a cell, divided by z_a / z_0.8. A cell is a horizon and a tag group:
  event, raid consumable, gear, recipe, material, consumable or other, the first matching tag winning. Cells are
  pooled over the seven houses. The log factor is shrunk toward the horizon's all-group factor by n / (n + k), where
  n counts distinct (house, target day) clusters. Near a major calendar event there is an extra multiplier: the
  event rows' factor over the calm rows', shrunk the same way. "Near" means from 4 days after the event's start to 3
  days before it, and the major events are a raid unlock, content patch, holiday, Hardcore launch or launch. Factors
  are bounded to 0.6-2.5. The median never moves, and each side keeps the engine's asymmetry.
- **Rolling origin.** The layer is fitted once per origin market day, at the day's earliest origin minus 3 hours,
  from rows whose target had passed by then. No row's own target is read, and nothing after its origin. A horizon
  with no resolved rows takes the factor of the nearest shorter horizon.
- **Scores.** WIS is `backtest.wis` on log prices, the formula the cards and the backtest use. The 3-band WIS is
  Bracher et al. with K = 3. Ratios after / before are sums over rows. The 90% intervals come from a moving-block
  bootstrap over target market days (blocks of 3, the houses resampled together since they share the calendar).
  There are only seven test days: the intervals are narrow because there are many rows, not many days. Read the
  per-day table.

## Tables

### Dev and test, before -> after

| split | horizon | n | target days | 50% before -> after | 80% | 95% | WIS (80%, log) | WIS ratio (90%) | WIS 3-band ratio (90%) | median 10-90 width |
|---|---|---|---|---|---|---|---|---|---|---|
| dev | +1d | 47311 | 7 | 62% -> 52% | 82% -> 80% | 91% -> 94% | 0.1948 -> 0.1934 | 0.993 (0.991-0.994) | 0.980 (0.976-0.984) | 0.98 -> 0.81 |
| dev | +3d | 33587 | 5 | 63% -> 53% | 83% -> 81% | 92% -> 95% | 0.2220 -> 0.2199 | 0.990 (0.986-0.992) | 0.983 (0.976-0.987) | 1.12 -> 0.95 |
| dev | +7d | 6692 | 1 | 62% -> 62% | 82% -> 82% | 92% -> 92% | 0.2788 -> 0.2788 | 1.000 (nan-nan) | 1.000 (nan-nan) | 1.58 -> 1.58 |
| test | +1d | 41370 | 6 | 56% -> 47% | 77% -> 77% | 88% -> 94% | 0.2201 -> 0.2186 | 0.993 (0.992-0.994) | 0.977 (0.976-0.978) | 0.96 -> 0.86 |
| test | +3d | 47526 | 7 | 54% -> 44% | 76% -> 74% | 88% -> 92% | 0.2549 -> 0.2540 | 0.996 (0.994-1.000) | 0.983 (0.978-0.988) | 1.07 -> 0.91 |
| test | +7d | 40247 | 6 | 57% -> 44% | 79% -> 76% | 90% -> 93% | 0.2942 -> 0.2925 | 0.994 (0.994-0.995) | 0.984 (0.981-0.987) | 1.28 -> 1.09 |
| test | +14d | 6718 | 1 | 59% -> 59% | 79% -> 79% | 89% -> 89% | 0.3477 -> 0.3477 | 1.000 (nan-nan) | 1.000 (nan-nan) | 1.94 -> 1.94 |

Dev covers target days Dec 1-7; at +7 days it has only one target day. Test covers Dec 8-14. +14 days has only one target
day (Dec 14, from the Nov 30 origin), when no 14-day forecast had resolved, so it is unchanged.

**The rule, read once:**

```
VERDICT (pre-registered rule): NOT BETTER
  +1d: 80% 77% -> 77% (not closer); WIS ratio 0.993
  +3d: 80% 76% -> 74% (not closer); WIS ratio 0.996
  +7d: 80% 79% -> 76% (not closer); WIS ratio 0.994
  pooled 50%: 56% -> 45% (closer)
  pooled 95%: 89% -> 93% (closer)
  pooled WIS ratio 0.995 (90% 0.993-0.996)
  (a) coverage: NOT met; (b) log WIS: met
  pooled 3-band WIS ratio 0.982 (90% 0.978-0.985)
  ablation, event multiplier off: pooled WIS ratio 0.996 (0.995-0.997), 80% 74%, 50% 44%, 95% 92%
  ablation, no pooling across groups (k 0.001): pooled WIS ratio 0.994 (0.993-0.995), 80% 76%, 50% 46%, 95% 93%
  ablation, one factor per horizon (k 1e6): pooled WIS ratio 1.004 (1.003-1.005), 80% 74%, 50% 42%, 95% 92%
```

The ablations are read beside the rule, not in it. Without the event multiplier the 80% band held 74%. With no
pooling across groups the result is about the same as k = 5. With one factor per horizon and no groups the layer is
worse than the engine (WIS +0.4%). The whole gain comes from telling the too-wide goods from the too-narrow ones.

### Test by house x horizon

| house | h | n | days | 50% b | 80% b | 95% b | 50% a | 80% a | 95% a | WIS b | WIS a | ratio |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 111 | 1.0 | 6661 | 6 | 54% | 75% | 86% | 44% | 74% | 93% | 0.1814 | 0.1793 | 0.989 |
| 111 | 3.0 | 7679 | 7 | 52% | 74% | 85% | 43% | 71% | 90% | 0.2190 | 0.2182 | 0.996 |
| 111 | 7.0 | 6535 | 6 | 54% | 76% | 87% | 42% | 72% | 91% | 0.2581 | 0.2571 | 0.996 |
| 111 | 14.0 | 1083 | 1 | 55% | 75% | 87% | 55% | 75% | 87% | 0.2913 | 0.2913 | 1.000 |
| 113 | 1.0 | 6730 | 6 | 52% | 74% | 87% | 42% | 73% | 93% | 0.2010 | 0.1985 | 0.988 |
| 113 | 3.0 | 7766 | 7 | 49% | 71% | 84% | 40% | 69% | 89% | 0.2381 | 0.2371 | 0.996 |
| 113 | 7.0 | 6600 | 6 | 54% | 76% | 87% | 40% | 72% | 91% | 0.2782 | 0.2777 | 0.998 |
| 113 | 14.0 | 1102 | 1 | 42% | 65% | 78% | 42% | 65% | 78% | 0.3493 | 0.3493 | 1.000 |
| 114 | 1.0 | 6687 | 6 | 55% | 76% | 87% | 46% | 75% | 93% | 0.1865 | 0.1844 | 0.989 |
| 114 | 3.0 | 7697 | 7 | 53% | 74% | 85% | 43% | 72% | 90% | 0.2231 | 0.2222 | 0.996 |
| 114 | 7.0 | 6572 | 6 | 56% | 78% | 88% | 44% | 74% | 92% | 0.2580 | 0.2571 | 0.997 |
| 114 | 14.0 | 1090 | 1 | 51% | 72% | 83% | 51% | 72% | 83% | 0.3146 | 0.3146 | 1.000 |
| 116 | 1.0 | 4812 | 6 | 58% | 80% | 90% | 48% | 79% | 95% | 0.2526 | 0.2522 | 0.999 |
| 116 | 3.0 | 5492 | 7 | 56% | 79% | 91% | 47% | 77% | 95% | 0.2823 | 0.2825 | 1.001 |
| 116 | 7.0 | 4596 | 6 | 60% | 82% | 93% | 47% | 78% | 96% | 0.3283 | 0.3272 | 0.996 |
| 116 | 14.0 | 783 | 1 | 66% | 86% | 95% | 66% | 86% | 95% | 0.3900 | 0.3900 | 1.000 |
| 117 | 1.0 | 4892 | 6 | 59% | 80% | 90% | 49% | 79% | 95% | 0.2660 | 0.2655 | 0.998 |
| 117 | 3.0 | 5577 | 7 | 58% | 79% | 90% | 48% | 77% | 95% | 0.2962 | 0.2947 | 0.995 |
| 117 | 7.0 | 4698 | 6 | 61% | 83% | 93% | 47% | 80% | 95% | 0.3333 | 0.3302 | 0.991 |
| 117 | 14.0 | 785 | 1 | 70% | 88% | 96% | 70% | 88% | 96% | 0.3812 | 0.3812 | 1.000 |
| 120 | 1.0 | 5584 | 6 | 61% | 80% | 90% | 52% | 80% | 95% | 0.2404 | 0.2391 | 0.995 |
| 120 | 3.0 | 6396 | 7 | 58% | 80% | 91% | 48% | 78% | 94% | 0.2852 | 0.2841 | 0.996 |
| 120 | 7.0 | 5348 | 6 | 60% | 82% | 91% | 46% | 79% | 95% | 0.3271 | 0.3238 | 0.990 |
| 120 | 14.0 | 891 | 1 | 67% | 85% | 93% | 67% | 85% | 93% | 0.3897 | 0.3897 | 1.000 |
| 124 | 1.0 | 6004 | 6 | 57% | 78% | 90% | 48% | 78% | 95% | 0.2397 | 0.2384 | 0.995 |
| 124 | 3.0 | 6919 | 7 | 55% | 79% | 90% | 45% | 77% | 94% | 0.2663 | 0.2651 | 0.995 |
| 124 | 7.0 | 5898 | 6 | 60% | 82% | 92% | 45% | 78% | 96% | 0.3049 | 0.3025 | 0.992 |
| 124 | 14.0 | 984 | 1 | 70% | 87% | 96% | 70% | 87% | 96% | 0.3463 | 0.3463 | 1.000 |

### Test by tag group x horizon

| group | h | n | days | 50% b | 80% b | 95% b | 50% a | 80% a | 95% a | WIS b | WIS a | ratio |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| consumable | 1.0 | 4589 | 6 | 43% | 66% | 80% | 43% | 74% | 92% | 0.3248 | 0.3187 | 0.981 |
| consumable | 3.0 | 5309 | 7 | 45% | 67% | 81% | 42% | 72% | 90% | 0.3503 | 0.3468 | 0.990 |
| consumable | 7.0 | 4526 | 6 | 49% | 72% | 84% | 43% | 74% | 91% | 0.3862 | 0.3842 | 0.995 |
| consumable | 14.0 | 761 | 1 | 53% | 73% | 85% | 53% | 73% | 85% | 0.4328 | 0.4328 | 1.000 |
| event | 1.0 | 7494 | 6 | 50% | 73% | 86% | 44% | 76% | 94% | 0.2480 | 0.2474 | 0.998 |
| event | 3.0 | 8612 | 7 | 44% | 68% | 83% | 38% | 69% | 91% | 0.3239 | 0.3231 | 0.997 |
| event | 7.0 | 7198 | 6 | 45% | 71% | 84% | 34% | 69% | 91% | 0.3928 | 0.3946 | 1.005 |
| event | 14.0 | 1207 | 1 | 43% | 66% | 81% | 43% | 66% | 81% | 0.5159 | 0.5159 | 1.000 |
| gear | 1.0 | 7204 | 6 | 71% | 89% | 96% | 53% | 80% | 95% | 0.1472 | 0.1424 | 0.968 |
| gear | 3.0 | 8100 | 7 | 70% | 89% | 96% | 52% | 79% | 95% | 0.1716 | 0.1655 | 0.964 |
| gear | 7.0 | 6770 | 6 | 72% | 91% | 97% | 54% | 82% | 96% | 0.1978 | 0.1874 | 0.948 |
| gear | 14.0 | 1122 | 1 | 70% | 88% | 96% | 70% | 88% | 96% | 0.2269 | 0.2269 | 1.000 |
| material | 1.0 | 10334 | 6 | 59% | 80% | 90% | 44% | 75% | 94% | 0.2023 | 0.2031 | 1.004 |
| material | 3.0 | 11998 | 7 | 58% | 78% | 88% | 42% | 71% | 90% | 0.2277 | 0.2301 | 1.010 |
| material | 7.0 | 10281 | 6 | 63% | 83% | 91% | 46% | 75% | 92% | 0.2584 | 0.2581 | 0.999 |
| material | 14.0 | 1722 | 1 | 69% | 84% | 92% | 69% | 84% | 92% | 0.2893 | 0.2893 | 1.000 |
| other | 1.0 | 3343 | 6 | 55% | 73% | 84% | 51% | 78% | 94% | 0.2813 | 0.2791 | 0.992 |
| other | 3.0 | 3849 | 7 | 55% | 75% | 85% | 47% | 76% | 93% | 0.3036 | 0.3032 | 0.999 |
| other | 7.0 | 3306 | 6 | 58% | 77% | 87% | 48% | 77% | 93% | 0.3357 | 0.3355 | 0.999 |
| other | 14.0 | 542 | 1 | 59% | 77% | 86% | 59% | 77% | 86% | 0.3900 | 0.3900 | 1.000 |
| raid_consumable | 1.0 | 6147 | 6 | 52% | 76% | 88% | 47% | 78% | 94% | 0.1969 | 0.1973 | 1.002 |
| raid_consumable | 3.0 | 7085 | 7 | 50% | 75% | 88% | 46% | 77% | 93% | 0.2198 | 0.2205 | 1.003 |
| raid_consumable | 7.0 | 6006 | 6 | 51% | 78% | 92% | 41% | 77% | 96% | 0.2584 | 0.2590 | 1.002 |
| raid_consumable | 14.0 | 997 | 1 | 57% | 80% | 92% | 57% | 80% | 92% | 0.3087 | 0.3087 | 1.000 |
| recipe | 1.0 | 2259 | 6 | 55% | 79% | 91% | 48% | 80% | 95% | 0.2015 | 0.2018 | 1.002 |
| recipe | 3.0 | 2573 | 7 | 55% | 80% | 91% | 49% | 80% | 95% | 0.2406 | 0.2411 | 1.002 |
| recipe | 7.0 | 2160 | 6 | 56% | 80% | 91% | 46% | 78% | 94% | 0.2815 | 0.2814 | 1.000 |
| recipe | 14.0 | 367 | 1 | 54% | 76% | 90% | 54% | 76% | 90% | 0.3051 | 0.3051 | 1.000 |

Every test row is near an event (the Dec 9 unlock, then Winter Veil from Dec 15), so the test has no calm rows to
compare against.

### Test by target day (all horizons)

| tday | n | days | 50% b | 80% b | 95% b | 50% a | 80% a | 95% a | WIS b | WIS a | ratio |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-08 | 20003 | 1 | 59% | 80% | 90% | 46% | 77% | 94% | 0.2458 | 0.2442 | 0.994 |
| 2026-12-09 | 19991 | 1 | 56% | 78% | 88% | 43% | 74% | 93% | 0.2726 | 0.2715 | 0.996 |
| 2026-12-10 | 20293 | 1 | 53% | 76% | 89% | 42% | 73% | 93% | 0.2729 | 0.2726 | 0.999 |
| 2026-12-11 | 20533 | 1 | 56% | 78% | 89% | 45% | 76% | 93% | 0.2520 | 0.2503 | 0.993 |
| 2026-12-12 | 20719 | 1 | 54% | 75% | 87% | 44% | 74% | 92% | 0.2530 | 0.2513 | 0.993 |
| 2026-12-13 | 13737 | 1 | 57% | 78% | 89% | 50% | 78% | 94% | 0.2259 | 0.2245 | 0.994 |
| 2026-12-14 | 20585 | 1 | 58% | 78% | 89% | 51% | 77% | 92% | 0.2903 | 0.2891 | 0.996 |

### The engine as it is, every out-of-sample day (Dec 1-14): 80% coverage by single tag x horizon (50%, 95%)

A good counts under every tag it has. These are the 16 most common tags among the tracked goods.

| tag | +1d 80% (50%, 95%) | +3d 80% (50%, 95%) | +7d 80% (50%, 95%) | +14d 80% (50%, 95%) |
|---|---|---|---|---|
| leveling | 81% (61%, 91%) | 82% (61%, 92%) | 83% (61%, 93%) | 83% (62%, 92%) |
| profession_leveling | 85% (65%, 94%) | 86% (65%, 94%) | 87% (67%, 95%) | 89% (74%, 96%) |
| endgame_crafting | 83% (63%, 92%) | 80% (58%, 90%) | 80% (58%, 90%) | 78% (58%, 88%) |
| gear | 89% (71%, 96%) | 88% (70%, 96%) | 88% (68%, 96%) | 86% (66%, 95%) |
| raid_consumable | 81% (58%, 92%) | 80% (55%, 91%) | 82% (55%, 94%) | 83% (59%, 93%) |
| consumable | 71% (48%, 84%) | 70% (48%, 83%) | 71% (48%, 84%) | 71% (49%, 84%) |
| sticky_demand | 85% (65%, 94%) | 84% (63%, 94%) | 87% (62%, 96%) | 88% (68%, 96%) |
| bot_heavy | 89% (72%, 95%) | 88% (70%, 95%) | 90% (71%, 96%) | 89% (74%, 96%) |
| event_driven | 76% (53%, 87%) | 73% (49%, 86%) | 72% (46%, 85%) | 68% (46%, 81%) |
| lowlevel_mat | 86% (66%, 93%) | 86% (67%, 93%) | 88% (69%, 95%) | 90% (74%, 96%) |
| recipe | 79% (57%, 92%) | 80% (55%, 92%) | 79% (54%, 92%) | 72% (49%, 87%) |
| epic | 88% (71%, 96%) | 88% (68%, 96%) | 89% (68%, 96%) | 82% (62%, 92%) |
| pre_raid_bis | 87% (69%, 95%) | 83% (63%, 93%) | 81% (60%, 92%) | 75% (51%, 89%) |
| farm_ore | 88% (70%, 95%) | 88% (68%, 95%) | 89% (69%, 96%) | 89% (72%, 96%) |
| world_drop | 89% (71%, 96%) | 92% (72%, 97%) | 92% (74%, 98%) | 91% (70%, 99%) |
| early_premium | 85% (64%, 94%) | 83% (63%, 93%) | 84% (64%, 94%) | 85% (66%, 92%) |

### The engine as it is: 80% coverage by tag group x horizon x house

| group | h | 111 | 113 | 114 | 116 | 117 | 120 | 124 |
|---|---|---|---|---|---|---|---|---|
| consumable | +1d | 67% | 68% | 71% | 72% | 70% | 75% | 72% |
| consumable | +3d | 68% | 67% | 72% | 72% | 67% | 75% | 73% |
| consumable | +7d | 67% | 70% | 73% | 76% | 72% | 72% | 75% |
| consumable | +14d | 66% | 65% | 61% | 84% | 78% | 81% | 83% |
| event | +1d | 72% | 73% | 74% | 80% | 81% | 79% | 77% |
| event | +3d | 69% | 67% | 68% | 78% | 78% | 77% | 75% |
| event | +7d | 65% | 64% | 64% | 77% | 78% | 77% | 76% |
| event | +14d | 56% | 49% | 57% | 79% | 79% | 75% | 77% |
| gear | +1d | 90% | 91% | 91% | 88% | 88% | 89% | 89% |
| gear | +3d | 90% | 88% | 91% | 91% | 93% | 91% | 91% |
| gear | +7d | 90% | 89% | 91% | 91% | 94% | 93% | 92% |
| gear | +14d | 85% | 80% | 85% | 94% | 100% | 95% | 93% |
| material | +1d | 84% | 82% | 85% | 82% | 83% | 83% | 82% |
| material | +3d | 81% | 79% | 82% | 82% | 85% | 84% | 83% |
| material | +7d | 82% | 79% | 81% | 85% | 86% | 86% | 85% |
| material | +14d | 85% | 71% | 81% | 88% | 90% | 88% | 89% |
| other | +1d | 72% | 66% | 72% | 83% | 82% | 75% | 72% |
| other | +3d | 75% | 70% | 76% | 82% | 79% | 78% | 76% |
| other | +7d | 75% | 69% | 76% | 84% | 81% | 79% | 77% |
| other | +14d | 84% | 52% | 70% | 75% | 89% | 85% | 87% |
| raid_consumable | +1d | 74% | 74% | 75% | 82% | 83% | 79% | 81% |
| raid_consumable | +3d | 72% | 73% | 73% | 81% | 83% | 79% | 81% |
| raid_consumable | +7d | 73% | 74% | 74% | 84% | 87% | 80% | 84% |
| raid_consumable | +14d | 76% | 64% | 68% | 90% | 92% | 86% | 90% |
| recipe | +1d | 78% | 77% | 80% | 79% | 88% | 82% | 79% |
| recipe | +3d | 79% | 76% | 79% | 85% | 87% | 85% | 81% |
| recipe | +7d | 78% | 71% | 79% | 90% | 91% | 84% | 85% |
| recipe | +14d | 73% | 58% | 67% | 90% | 93% | 86% | 91% |

### The layer's factors at the data's end (what it would apply now): 50% / 80% / 95%

| group | +1d | +3d | +7d | +14d |
|---|---|---|---|---|
| all | 0.68 / 0.93 / 1.27 | 0.66 / 0.88 / 1.18 | 0.79 / 1.01 / 1.39 | 0.77 / 1.05 / 1.54 |
| event | 0.79 / 1.01 / 1.36 | 0.79 / 0.98 / 1.28 | 1.08 / 1.28 / 1.69 | 1.02 / 1.28 / 1.80 |
| raid_consumable | 0.81 / 1.00 / 1.29 | 0.84 / 0.99 / 1.19 | 0.95 / 1.02 / 1.19 | 0.79 / 1.03 / 1.37 |
| gear | 0.60 / 0.65 / 0.87 | 0.60 / 0.65 / 0.85 | 0.60 / 0.69 / 0.88 | 0.66 / 0.84 / 1.18 |
| recipe | 0.78 / 0.97 / 1.20 | 0.77 / 0.95 / 1.18 | 0.85 / 1.00 / 1.27 | 0.84 / 1.10 / 1.42 |
| material | 0.60 / 0.80 / 1.14 | 0.60 / 0.73 / 1.02 | 0.66 / 0.89 / 1.34 | 0.64 / 0.92 / 1.40 |
| consumable | 0.92 / 1.18 / 1.60 | 0.85 / 1.08 / 1.46 | 0.99 / 1.26 / 1.78 | 0.85 / 1.16 / 1.81 |
| other | 0.79 / 1.15 / 1.67 | 0.71 / 1.01 / 1.46 | 0.75 / 1.11 / 1.63 | 0.78 / 1.12 / 1.88 |

event multiplier: +1d 50% 1.17, +1d 80% 1.14, +1d 95% 1.14, +3d 50% 1.27, +3d 80% 1.23, +3d 95% 1.27

### The live log of house 114, before -> after

Fitted on the seven-house replay (the layer as tested):

| split | horizon | n | target days | 50% before -> after | 80% | 95% | WIS (80%, log) | WIS ratio (90%) | WIS 3-band ratio (90%) | median 10-90 width |
|---|---|---|---|---|---|---|---|---|---|---|
| v2, Dec 8-14 | +1d | 5841 | 6 | 53% -> 45% | 75% -> 75% | 86% -> 93% | 0.1898 -> 0.1875 | 0.988 (0.987-0.990) | 0.969 (0.966-0.970) | 0.67 -> 0.66 |
| v2, Dec 8-14 | +3d | 5820 | 6 | 49% -> 40% | 70% -> 68% | 83% -> 89% | 0.2322 -> 0.2319 | 0.999 (0.991-1.005) | 0.981 (0.972-0.989) | 0.76 -> 0.65 |
| v2, Dec 8-14 | +7d | 3763 | 4 | 52% -> 39% | 74% -> 70% | 86% -> 90% | 0.2619 -> 0.2624 | 1.002 (1.000-1.003) | 0.986 (0.986-0.988) | 0.89 -> 0.78 |
| v2, all | +1d | 9608 | 10 | 57% -> 47% | 77% -> 76% | 88% -> 93% | 0.1735 -> 0.1714 | 0.988 (0.987-0.989) | 0.970 (0.968-0.971) | 0.64 -> 0.59 |
| v2, all | +3d | 7649 | 8 | 52% -> 41% | 73% -> 71% | 85% -> 90% | 0.2173 -> 0.2167 | 0.997 (0.994-1.005) | 0.980 (0.975-0.990) | 0.76 -> 0.65 |
| v2, all | +7d | 3763 | 4 | 52% -> 39% | 74% -> 70% | 86% -> 90% | 0.2619 -> 0.2624 | 1.002 (1.000-1.003) | 0.986 (0.986-0.988) | 0.89 -> 0.78 |
| v1 (to Dec 1) | +1d | 3366 | 5 | 53% -> 50% | 75% -> 73% | 87% -> 88% | 0.1859 -> 0.1864 | 1.002 (1.000-1.002) | 0.999 (0.999-1.000) | 0.54 -> 0.53 |
| v1 (to Dec 1) | +3d | 3380 | 5 | 60% -> 56% | 81% -> 79% | 90% -> 91% | 0.2024 -> 0.2022 | 0.999 (0.999-1.000) | 0.996 (0.996-1.000) | 0.72 -> 0.69 |
| v1 (to Dec 1) | +7d | 3390 | 5 | 61% -> 56% | 83% -> 81% | 92% -> 93% | 0.2470 -> 0.2471 | 1.000 (1.000-1.000) | 0.998 (0.998-1.000) | 1.01 -> 0.97 |
| v1 (to Dec 1) | +14d | 1555 | 3 | 64% -> 64% | 82% -> 82% | 92% -> 92% | 0.3173 -> 0.3173 | 1.000 (1.000-1.000) | 1.000 (1.000-1.000) | 1.31 -> 1.31 |

Fitted on 114's own live log (what a live step reading `learn/scores` would have):

| split | horizon | n | target days | 50% before -> after | 80% | 95% | WIS (80%, log) | WIS ratio (90%) | WIS 3-band ratio (90%) | median 10-90 width |
|---|---|---|---|---|---|---|---|---|---|---|
| v2, Dec 8-14 | +1d | 5841 | 6 | 53% -> 47% | 75% -> 78% | 86% -> 94% | 0.1898 -> 0.1878 | 0.990 (0.988-0.992) | 0.971 (0.968-0.976) | 0.67 -> 0.73 |
| v2, Dec 8-14 | +3d | 5820 | 6 | 49% -> 41% | 70% -> 71% | 83% -> 91% | 0.2322 -> 0.2304 | 0.992 (0.991-0.994) | 0.973 (0.970-0.975) | 0.76 -> 0.73 |
| v2, Dec 8-14 | +7d | 3763 | 4 | 52% -> 38% | 74% -> 65% | 86% -> 84% | 0.2619 -> 0.2691 | 1.028 (1.015-1.028) | 1.027 (1.011-1.029) | 0.89 -> 0.65 |
| v2, all | +1d | 9608 | 10 | 57% -> 51% | 77% -> 81% | 88% -> 95% | 0.1735 -> 0.1723 | 0.993 (0.988-0.996) | 0.975 (0.969-0.980) | 0.64 -> 0.72 |
| v2, all | +3d | 7649 | 8 | 52% -> 43% | 73% -> 73% | 85% -> 92% | 0.2173 -> 0.2156 | 0.992 (0.991-0.994) | 0.974 (0.971-0.977) | 0.76 -> 0.72 |
| v2, all | +7d | 3763 | 4 | 52% -> 38% | 74% -> 65% | 86% -> 84% | 0.2619 -> 0.2691 | 1.028 (1.015-1.028) | 1.027 (1.011-1.029) | 0.89 -> 0.65 |
| v1 (to Dec 1) | +1d | 3366 | 5 | 53% -> 46% | 75% -> 72% | 87% -> 90% | 0.1859 -> 0.1888 | 1.015 (1.015-1.026) | 1.006 (1.006-1.017) | 0.54 -> 0.50 |
| v1 (to Dec 1) | +3d | 3380 | 5 | 60% -> 49% | 81% -> 73% | 90% -> 88% | 0.2024 -> 0.2060 | 1.018 (1.012-1.021) | 1.014 (1.003-1.015) | 0.72 -> 0.56 |
| v1 (to Dec 1) | +7d | 3390 | 5 | 61% -> 49% | 83% -> 74% | 92% -> 89% | 0.2470 -> 0.2520 | 1.020 (1.002-1.020) | 1.021 (0.999-1.021) | 1.01 -> 0.76 |
| v1 (to Dec 1) | +14d | 1555 | 3 | 64% -> 57% | 82% -> 77% | 92% -> 92% | 0.3173 -> 0.3217 | 1.014 (1.014-1.014) | 1.005 (1.005-1.005) | 1.31 -> 1.03 |

v2 era by tag group (after = fitted on the replay):

| group | h | n | days | 50% b | 80% b | 95% b | 50% a | 80% a | 95% a | WIS b | WIS a | ratio |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| consumable | 1.0 | 998 | 10 | 43% | 68% | 82% | 42% | 76% | 94% | 0.2085 | 0.2051 | 0.984 |
| consumable | 3.0 | 790 | 8 | 47% | 70% | 82% | 43% | 73% | 91% | 0.2374 | 0.2353 | 0.991 |
| consumable | 7.0 | 374 | 4 | 54% | 77% | 86% | 46% | 79% | 92% | 0.2420 | 0.2418 | 0.999 |
| event | 1.0 | 1958 | 10 | 49% | 71% | 84% | 42% | 72% | 92% | 0.2185 | 0.2177 | 0.996 |
| event | 3.0 | 1560 | 8 | 37% | 59% | 76% | 31% | 60% | 86% | 0.3199 | 0.3191 | 0.998 |
| event | 7.0 | 778 | 4 | 33% | 58% | 73% | 25% | 56% | 82% | 0.4270 | 0.4293 | 1.006 |
| gear | 1.0 | 1344 | 10 | 76% | 93% | 97% | 59% | 84% | 97% | 0.1089 | 0.1015 | 0.931 |
| gear | 3.0 | 1072 | 8 | 72% | 91% | 97% | 52% | 82% | 97% | 0.1265 | 0.1199 | 0.948 |
| gear | 7.0 | 534 | 4 | 69% | 90% | 97% | 48% | 81% | 96% | 0.1540 | 0.1471 | 0.955 |
| material | 1.0 | 2472 | 10 | 64% | 83% | 91% | 49% | 77% | 93% | 0.1431 | 0.1428 | 0.998 |
| material | 3.0 | 1974 | 8 | 58% | 77% | 87% | 43% | 71% | 88% | 0.1858 | 0.1887 | 1.015 |
| material | 7.0 | 978 | 4 | 60% | 77% | 86% | 42% | 70% | 88% | 0.2415 | 0.2455 | 1.016 |
| other | 1.0 | 820 | 10 | 50% | 70% | 81% | 45% | 74% | 93% | 0.2415 | 0.2371 | 0.982 |
| other | 3.0 | 653 | 8 | 53% | 72% | 82% | 46% | 72% | 91% | 0.2559 | 0.2555 | 0.998 |
| other | 7.0 | 315 | 4 | 50% | 70% | 84% | 40% | 70% | 92% | 0.2690 | 0.2688 | 0.999 |
| raid_consumable | 1.0 | 1517 | 10 | 51% | 72% | 85% | 43% | 73% | 92% | 0.1591 | 0.1586 | 0.997 |
| raid_consumable | 3.0 | 1201 | 8 | 45% | 69% | 85% | 40% | 70% | 91% | 0.1855 | 0.1850 | 0.997 |
| raid_consumable | 7.0 | 584 | 4 | 47% | 73% | 90% | 39% | 72% | 95% | 0.2016 | 0.2014 | 0.999 |
| recipe | 1.0 | 499 | 10 | 57% | 79% | 89% | 48% | 79% | 94% | 0.1841 | 0.1841 | 1.000 |
| recipe | 3.0 | 399 | 8 | 53% | 77% | 90% | 44% | 77% | 93% | 0.2085 | 0.2097 | 1.005 |
| recipe | 7.0 | 200 | 4 | 56% | 81% | 90% | 46% | 79% | 94% | 0.2095 | 0.2097 | 1.001 |

## Guidance for new cards

The measurements use the daily rows of the seven houses, Nov 27 to Dec 13, and liquid goods only: valid on 90% of
the days and 20 or more listed on the median day (892 goods, 4,995 house-goods). Each one is a good's change against
its house's level, from a 3-day base window to a 3-day target window H days later, in log.

- **Pooled** is the 10-90 width across the group's goods, houses and start days. It is what a card needs when one
  set of quantiles applies to several goods.
- **Own** is the median good's own 10-90 width across houses and start days. It is what a one-good card needs.
- **Past 12 days** the pooled width is the fit w = a H^beta on 3-12 days, carried out. The archive cannot show those
  horizons yet, because the daily rows are only 17 days long (Nov 27 to Dec 13): the 10-day column has 4 start
  days and the 12-day column 2, every one with its target in the raid week (Dec 10-13).

The cross-check is the lifecycle study's one-good band, which comes from curves fitted over six weeks: its median
is 2.47 across the fifteen frozen cards at 10-47 weeks, and 0.74 for Runecloth.

| group | goods | 3 d pooled / own | 5 d pooled / own | 7 d pooled / own | 10 d pooled / own | 12 d pooled / own | beta | 1 mo | 1 q | 2 q | 1 y |
|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 892 | 0.86 / 0.68 | 0.95 / 0.67 | 1.08 / 0.68 | 1.26 / 0.68 | 1.28 / 0.60 | 0.31 | 1.72 | 2.42 | 3.00 | 3.73 |
| event | 183 | 1.03 / 0.75 | 1.21 / 0.74 | 1.45 / 0.80 | 1.78 / 0.69 | 1.87 / 0.59 | 0.45 | 2.83 | 4.68 | 6.40 | 8.77 |
| raid_consumable | 157 | 0.82 / 0.71 | 0.87 / 0.67 | 0.98 / 0.68 | 1.16 / 0.68 | 1.16 / 0.58 | 0.28 | 1.51 | 2.06 | 2.50 | 3.04 |
| gear | 79 | 0.37 / 0.28 | 0.41 / 0.26 | 0.45 / 0.27 | 0.54 / 0.24 | 0.48 / 0.23 | 0.23 | 0.63 | 0.82 | 0.96 | 1.13 |
| recipe | 24 | 0.81 / 0.55 | 0.92 / 0.51 | 1.06 / 0.48 | 1.09 / 0.86 | - | 0.26 | 1.48 | 1.97 | 2.36 | 2.82 |
| material | 251 | 0.72 / 0.63 | 0.80 / 0.63 | 0.88 / 0.60 | 1.00 / 0.58 | 1.02 / 0.54 | 0.26 | 1.30 | 1.73 | 2.07 | 2.49 |
| consumable | 117 | 1.14 / 0.94 | 1.21 / 0.88 | 1.35 / 0.93 | 1.58 / 0.99 | 1.68 / 0.97 | 0.29 | 2.14 | 2.97 | 3.63 | 4.46 |
| other | 81 | 1.00 / 0.86 | 1.08 / 0.82 | 1.14 / 0.87 | 1.17 / 0.93 | 1.14 / 0.72 | 0.10 | 1.29 | 1.45 | 1.56 | 1.67 |

**The table to write cards with** (10-90 width in log). A card narrower than this claims more than the archive
backs. It may still do so on the strength of mechanics or analogs, but its thesis should say so.

| tag group | one-good card, any horizon | several goods, 1 month | 1 quarter | half a year | 1 year |
|---|---|---|---|---|---|
| gear, epics, pre-raid BoE | 0.25 | 0.6 | 0.8 | 1.0 | 1.1 |
| materials (cloth, herbs, ore, leather, crafting mats) | 0.6 | 1.3 | 1.7 | 2.1 | 2.5 |
| raid consumables (flasks, elixirs, potions) | 0.6 | 1.5 | 2.1 | 2.5 | 3.0 |
| recipes | 0.5-0.9 | 1.5 | 2.0 | 2.4 | 2.8 |
| consumables (food, bandages) | 0.95 | 2.1 | 3.0 | 3.6 | 4.5 |
| event-touched goods (fire resistance, dungeon drops, elemental) | 0.7 | 2.8 | 4.7 | 6.4 | 8.8 |
| all tracked goods | 0.6-0.7 | 1.7 | 2.4 | 3.0 | 3.7 |

How to read it:
- The one-good column is a floor, measured at 3-12 days, where a good's own spread did not grow with the horizon. A
  one-good card a quarter or more ahead should not go below it. The lifecycle band is the better reading there: 0.74
  for Runecloth, 1.5-2.5 for most single goods.
- The several-goods columns are extrapolated from two weeks of a post-launch market that includes the raid run-up.
  Treat them as an order of magnitude, and expect them to fall as the market settles.
- The event-touched row is mostly the raid week.
- Re-run the script before each monthly card run.

For reference, the frozen cards' 10-90 widths run from 0.70 (runecloth-q1, raid-kit-q1) to 1.45 (black-lotus-y1,
mooncloth-q3), with a median of 0.90, at horizons of 10 to 47 weeks. That is about the two-week pooled width of
their groups (materials 1.02, raid consumables 1.16, event goods 1.87).

## What this does not settle

- Seven test days, all from one event. A layer that learns from resolved rows cannot know an event's width until the
  event's first targets resolve. One event's multiplier (1.14-1.23) is a measurement, not yet a prior.
- The engine's 50% and 95% bands are implied by the way it builds p25. Nothing downstream prints them, so today
  their miscalibration costs nothing outside the wager odds' simulated tails (calibrate.py's paths), which were not
  tested here.
- +14 and +30 days: the replay has one target day at +14 and the live log three forecast days. There is nothing yet
  at +30.
