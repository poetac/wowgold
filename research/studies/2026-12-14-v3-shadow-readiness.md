# Is v3 ready to run as the shadow? (Dec 14, 2026)

The question: the owner is asked whether to set `forecast.shadow: v3` (research update 20261214-1514, the first
finding). Before it goes on: does it cost the hourly run anything, what does it write, does anything he sees change,
is its live record free of the look-ahead the red team found in the race (REDTEAM-2026-12-14c F1), and how long
until `wowgold forecast shadow-report` can tell v3 from v2. Nothing in `config/` was changed for this. Every run
was on copies of the data branch, with the shadow set in a wrapper around the settings, never in the file.

## In plain words

**Ready.** v3 as the shadow costs about a third of a second a run. It writes two new monthly logs and two small
state files, and nothing he sees changes except the shadow card on the Research page. Its live calibration cannot
read the future: a scored row exists only once a run at least 3 hours after its target has scored it, so at each
origin the newest row it learns from is a day old. In the race the same row had been read 3 hours too early. With
the live lag, v3's ratio to v2 on house 114 is 0.959 / 0.970 / 0.996 at +1 / +3 / +7 days. Without it, the race
had 0.958 / 0.970 / 0.997. Two fixes came out of the audit. They are in this branch:

1. **The shadow report's ranges were too narrow.** It drew forecast days one at a time. But neighbouring days run
   together: in the race, a day's v3/v2 ratio had a lag-1 correlation of about 0.7, even at +1 day. A +7d forecast
   also shares six days of its path with the next day's. The report now draws moving blocks of consecutive days.
   Each block is at least 3 days, and as long as the horizon, up to half the days.
2. **A v3 shadow's scores were never gzipped.** At about 58 MB a month, a plain month of `learn/scores_v3` would
   stay on the data branch for good. Once its month is over, it is now gzipped like the shadow's forecasts.

A third fix is not about v3, but the audit needed it. Two runs on the same data named a different event "driver"
tag on 37 item pages whenever two tags tied. Python's hash order picked the winner. The tie now goes to the
alphabetically first tag, so a v2 run and a v3 run of the same hour give the same pages.

**When the report can say something.** It reads one house, 114, one forecast set per market day. These counts
assume the shadow behaves as it did in the race, cold start included. The race also started every house with no
resolved forecasts.

| horizon | v3/v2 in the race | forecast days until the 90% block range excludes 1 | add for the targets to resolve | if switched on for Dec 15 |
|---|---|---|---|---|
| +1d | 0.959 (114) to 0.974 (held-out pool) | 9 on 114's race record (8-11 on the other held-out houses); about 12 at the pooled effect | 1 day | about Dec 25-28 |
| +3d | 0.970 (114) to 0.981 | 9 on 114 (5-15 on the others); about 16 at the pooled effect | 3 days | about Dec 27 - Jan 3 |
| +7d | 0.996 | not reached in 9 days on 114 or 120; about 20-25 days even before the overlap is counted | 7 days | **reads a tie through the raid week of Jan 12**, and should be read as one |
| +14d, +30d | not in the race | no estimate: v3's band there is extrapolated from the 7-day lag (beta 0.2), and its calibration bin fills only after 14 and 30 days | 14 / 30 days | February at the earliest |

So by **the end of December** the report should separate v3 from v2 at +1 and +3 days, if v3 keeps the race's
edge. If it does not, the ranges will then sit across 1. +7 days will read a tie (the race's edge there is 0.4%).
The first week tells little. On a replay of Dec 8-12 the +1d ratio read 1.004 (0.967-1.046) over 5 days while the
calibration was still filling. That is the same cold start the race went through.

What the shadow will not show: whether v3 fixes the goods it did not fix in the race (the event-touched tags, about
73% inside both engines). Winter Veil falls inside the shadow's first weeks, so its days will be in the record, but
the race had only one event and the event cell earned nothing there.

## Evidence

### 1. Cost per run

`wowgold run --no-collect` on two copies of the data branch, at the same frozen hour (Dec 14 11:40 UTC). The
settings were wrapped to name the shadow: v2, which runs nothing beside a live v2, then v3.

| | shadow v2 (runs nothing) | shadow v3 |
|---|---|---|
| whole run | 45.6 s | 45.2 s |
| forecast step | 9.57 s | 9.32 s |
| the shadow itself (`pipeline.shadow_forecast`, timed on a replay of 13 runs) | - | 0.29-0.53 s |
| learn step | 4.24 s | 4.18 s |

The two runs are within noise of each other. The shadow is cheap because it reuses the live v2 call's summary and
points and only applies v3's band (`forecast_v3.apply`). The realized scale is computed once on the 21+1 days of
hourly rows the run has already loaded. Reading the scores costs more as the month fills. On a synthetic full month
of `learn/scores_v3` (153,655 rows, 60 MB), `read_monthly` + `resolved_from_scores` + `fit_calibration` take 1.3 s.
`learn_shadow` reads the same month again (0.7 s). So late in a month the shadow adds about 2-4 s a run.

The collect workflow's job has `timeout-minutes: 25` (`.github/workflows/collect.yml`, the analysis job), with 10,
10 and 5 minutes on its push, upload and deploy steps. A few seconds a run does not move it.

The shadow runs every run, but its points are logged only at the first run of a market day. The other runs
compute them and drop them. That is a third of a second, so it was left as it is.

### 2. What it writes on the data branch

| file | rows | size |
|---|---|---|
| `learn/forecasts_v3/YYYY-MM.jsonl` | 4,895 a market day (about 980 goods x +1/+3/+7/+14/+30 days; universe and the day's picks, as the live log) | 1.64 MB a day, about 50 MB for a 31-day month, gzipped from the 3rd of the next month |
| `learn/scores_v3/YYYY-MM.jsonl` | the same rows once scored, about 390 bytes each with v3's columns | about 1.9 MB a day once all five horizons resolve, about 58 MB a month; **gzipped once its month is over (this branch)** |
| `state/forecast_log_day_v3.json`, `state/scored_until_v3.json` | - | well under 1 KB, plus the pending list |

Together that is about 3.5 MB a day, which roughly doubles the forecast logs the live model writes. Both monthly
files will pass GitHub's 50 MB warning near the end of a long month. That is a warning, not a refusal (the hard
limit is 100 MB). Nothing else on the data branch changed: `diff -r` of the two copies after the run shows only
those four paths, plus `state/health.json` and the `updated` stamp of `ledger/inventory.json` (wall clock).

### 3. Nothing he sees changes

Both runs wrote the site to their own directories. After the tie fix (above), `diff -rq` of the two sites leaves
two files:

- `data/research.json`: `forecast_card.shadow`, the Research page's shadow card ("v3 (shadow): no paired scores
  yet", then its paired table). This is the change the update proposes.
- `data/summary.json`: `health.forecast_shadow` (model, points, calibration rows, scored) and the data size line
  (160 MB to 161 MB).

The plan, the cards, the item pages, the addon's file and the coach's inputs are byte for byte the same. Before the
tie fix, 37 item pages differed in the `drivers` text only (for example `raids-dec9:raid_melee` against
`raids-dec9:raid_consumable` for one effect). That came from `forecast.item_effect` iterating a set. It differed
between any two processes, v2 against v2 too.

### 4. Scores are produced and the report reads them

A replay on a third copy ran the whole pipeline at 10:40 and 14:00 UTC on each of Dec 8-13, then at Dec 14 11:40.
`now` and the hourly loader were cut at the run's hour. In order:

- v3's points were logged once per market day (`learn/forecasts_v3`).
- The 14:00 runs scored the targets that had come due (969, 976, 1951, ... rows in `learn/scores_v3`, with v3's
  columns).
- The next origin's calibration read them: 0 rows at Dec 8 and 9, 966 at Dec 10, 1,933 at Dec 11, 3,865 at
  Dec 12, 5,801 at Dec 13 and 7,743 at Dec 14. The +1d rows made the day before an origin are never among them,
  because they are scored 3 hours after that origin.
- `wowgold forecast shadow-report --model v3` paired them with the live scores: 7,758 pairs over 5 forecast days.

This replay is a mechanics check, not a score. Its live side is the real live log, made at a slightly different
minute. The daily rows on the copy run past the replayed hour, which only the daily fallback of the scorer could
read.

### 5. Look-ahead in the live path

F1 of the red team: the race calibrated with `target <= now`, but an actual is the median of the snapshots within 3
hours of the target, so the newest row of each horizon was read up to 3 hours past the origin.

The live path cannot do this. `shadow_forecast` calibrates on `learn/scores_v3`, and a row is in that log only
once `score_forecasts` has scored it. Scoring takes targets up to `now - 3h` of the scoring run, and their windows
end at the scoring run's `now`. Scoring runs in the learn step, after the forecast step, so the rows a calibration
reads were all scored by an earlier run. The bridge across a gap reads snapshots up to 12 hours after the target,
and the daily fallback reads a closed market day. Both are read at that earlier run, so neither can see past the
origin. `fit_calibration`'s own `target <= now` is therefore never the binding guard live.

*Effect, measured.* The race's stage-1 caches were rerun with the calibration cut at `now - 3 h 05 min`
(`forecast_v3.DEFAULT_OPTS`, `forecast_v3_race.run_v3` and `scored`):

| house | +1d | +3d | +7d | the race (F1 present) |
|---|---|---|---|---|
| 114 | 0.959 | 0.970 | 0.996 | 0.958 / 0.970 / 0.997 |
| 117 | 0.977 | 0.979 | 0.993 | 0.977 / 0.979 / 0.993 |
| 120 | 0.980 | 0.988 | 1.000 | |
| 124 | 0.980 | 0.988 | 0.995 | |

This agrees with the red team's re-run: the third decimal.

Other ways the live record could differ from the race, checked:

- **The realized scale** reads `ctx.hourly`, loaded up to the run's `now` (21 + 1 days). That is at least the race's
  history, and enough for 14 days of the 168-hour lag. No rows after `now`.
- **The event cells** read the calendar and priors only. They are not used in the chosen options anyway
  (`cells: ("level",)`).
- **The online shrink** reads the same resolved rows as the calibration. It is at 1 (v2's median) with no rows.
- **The live log** holds about 980 goods (the universe and the day's picks), against about 950 a house and origin in
  the race. That is a similar population.
- **Horizons.** The live log adds +14 and +30 days, which the race never scored. They have their own calibration bin
  (`hbin_of`, bin 3), which is empty for 14 / 30 days and falls back to the pooled quantiles until then.
- **Actuals.** Live has the bridge and the daily fallback. The race had the hourly window only. This differs in
  quantity, not in timing.

None of these is leakage. The look-ahead is absent from the live path, so no change to `forecast_v3` was needed.

### 6. Days to a verdict

The race's per-day WIS sums (v2 and v3, live calibration lag) give a daily log ratio per house and horizon. On house
114: +1d mean -0.044, sd across days 0.029, lag-1 correlation 0.79. +3d: -0.030, 0.022, 0.78. +7d: -0.004, 0.010.
The day-to-day sd pooled over the seven houses is 0.025 / 0.019 / 0.010.

The days needed for a 90% interval to exclude 1 are `deff x (1.645 sd / |mean|)^2`:

| horizon | effect | i.i.d. days | AR(1) design effect (rho 0.67-0.69) | horizon-overlap bound |
|---|---|---|---|---|
| +1d | 114: 0.957 | 1 | 5 | - |
| +1d | pooled: 0.974 | 3 | 12 | - |
| +3d | 114: 0.971 | 2 | 7 | 4 |
| +3d | pooled: 0.981 | 3 | 16 | 9 |
| +7d | 0.996 | 17-21 | 20-24 | 119-147 |

The sequential check (`seq.py` on the same sums) uses the report's own `block_weights`. It finds the first number
of forecast days after which the 90% range stays below 1:

| house | +1d (blocks / i.i.d.) | +3d | +7d (9 days) |
|---|---|---|---|
| 114 | 9 / 7 | 9 / 7 | never / never |
| 117 | 8 / 6 | 5 / 5 | 5 / 5 |
| 120 | 11 / 11 | 15 / 12 | never / never |
| 124 | 9 / 7 | 10 / 9 | never / 9 |

The i.i.d. column is what the report would have printed before the fix: a day or two earlier, and on 124 at +7d a
"win" the blocks do not support. The table in the plain words takes the block column and the pooled-effect formula
as the range.

## Reproduce

The scripts are in a scratch directory and are not part of the repository. Each step:

- **Cost and diff.** Two copies of the data branch, and a wrapper that sets `forecast.shadow` and freezes `now`
  (`config.now_utc`, `pipeline.now_utc`; `Store.load_hourly` cut at `now`). Then `pipeline.run(force=True,
  collect=False, alerts=False)` with `WOWGOLD_DATA`, `WOWGOLD_CACHE` and `WOWGOLD_SITE_OUT` per copy, and `diff -rq`
  on the copies and the sites.
- **Replay.** The same wrapper at 10:40 and 14:00 UTC, Dec 8-13, and Dec 14 11:40, on a third copy. Then
  `wowgold forecast shadow-report --model v3`.
- **Live lag in the race.** `forecast_v3_race.run_v3` / `scored` on the stage-1 caches of
  `research/studies/forecast_v3_race.py`, with `forecast_v3.fit_calibration` called at `now - 3h05m`. Per day: the
  sums of `wis_2` and `wis_3` by origin day.
