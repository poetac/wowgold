# The forecast scorecard: where the forecast beats "no change", and where it does not (Dec 15, 2026)

Script: `research/studies/forecast_scorecard.py` (the live log from a copy of the data branch; the replay from the
step-engine study's stage-1 cache, with v3 run at each origin, about 20 seconds; the report in about 30 seconds).
The scorer is the new `src/wowgold/forecast_scorecard.py`, the same code the pipeline now runs every hour. Derived
numbers only.

## In plain words

**The forecast is worth having for most goods one day ahead, and for raw materials and the "other" goods three
days ahead. It has never beaten "the price stays put" on cloth, and on the rest, three days ahead and further, its
record is too short to show an edge. From today those goods and horizons show today's price, and no "wait" or
"hold" rests on a forecast move there.**

- **Why the two readings disagreed.** Both were right about what they measured.
  1. **Pooled against one good.** The replays' 10-15% gain is pooled over about 1,000 goods on seven houses. The
     gain comes from noisy goods (event goods, consumables, gear, the "other" goods), where a single price swings
     20-50% and the forecast's pull back toward the recent level wins a lot. Cloth is the calmest kind of good on
     the house: "no change" misses it by about 2% at the median. There, nothing is left to win, and anything the
     forecast moves is error. The live log says the same as the Tailoring study once it is read by kind of good:
     on cloth, v2's score is 1.65x no change's at +1 day and 1.45x at +3 days (HARMS, interval clear of zero). The
     replay on seven houses finds cloth the only kind of good v2 does worse than no change at +1 day (1.08x).
  2. **An event prior on a calm good.** Runecloth carries the `raid_consumable` tag (bandages). v2 added the raid
     prior's +18-29% on it from Dec 3: it forecast Runecloth 12% higher a week out on average (8% at +3 days), the
     rise never came, and the forecast missed by 13% (mean) where no change missed by 1.4%. Now that the prior
     fades after the raid, the same prior draws the "dip" the Tailoring page saw. It is the same error both ways.
  3. **Mean against median, and a handful of days.** The Tailoring numbers are a mean % error over 5 to 11
     forecasts of one good (9 forecast days at +7 when the old era is counted, 5 in the v2 era). The replays report
     a median or the interval score pooled over tens of thousands of rows. Neither is wrong; the per-good number is
     what he buys by, and it is small and noisy.
  4. **Point against band.** The interval score rewards a band that fits. v2's band on cloth is far too wide (the
     actual fell inside 95-100% of the time, where 80% is wanted), so cloth loses on the band even where the median
     is level. v3 calibrates its band on its own misses; in the replay it turns cloth from HARMS to ADDS (0.86x
     no change at +1 and +3 days).
  5. **Live against replay.** No real conflict here: live and replay agree within a few points pooled (live v2
     0.85 / 0.89 of no change at +1 / +3 days, replay 0.89 / 0.88). The live record is one house and 11 forecast
     days, so its intervals are wider.
- **The dips that do not come.** Read every forecast as a predicted move from today's price. A predicted fall of
  more than 10% mostly comes (it is the forecast reading a spike that will settle: 70-80% go the predicted way,
  about two thirds of the size). **A predicted fall of 3-10% does not come**: on the live log the price after it
  moved -0.9% (mean) at +1 day and +2.2% at +3 days, the right way 53-62% of the time; in the replay +5.8% (mean)
  at +7 days. The Shopping page's "wait" sat on exactly these small dips. Small predicted rises go the predicted way
  57-62% of the time.
- **What the weekday pattern adds.** Nothing yet. A baseline of "no change moved by the kind of good's weekday
  step" scored within 1-2% of plain no change everywhere (worse on most cells). Two to three weeks of days are not
  enough to learn a weekday pattern; the scorecard keeps it as a second baseline so it can show one later.
- **v3 (the shadow)**, on the replay: better than v2 or level with it in nearly every cell (pooled 0.85 / 0.86 / 0.91
  of the better baseline at +1 / +3 / +7 days, v2 0.89 / 0.88 / 0.92), ADDS in 24 of 30 cells at +1/+3/+7 days,
  NO EDGE on event goods from +3 days and on gear, enchanting mats, "other" and all goods pooled at +7. Its live record
  starts with the forecasts of Dec 14; the Research page shows it as it fills. **Legacy** barely beats no change
  anywhere (0.95-0.98) and never on its median.

## What changed (on by code default, `forecast.scorecard_fallback`; settings.yaml unchanged)

- Every run scores the live engine's last 28 days of scored forecasts (`state/forecast_scorecard.json`) and the
  shadow's, by kind of good and horizon, against no change and the weekday baseline, with day-blocked 90% ranges.
- Where a cell is NO EDGE or HARMS, the forecast he sees there (item pages, wager odds, the Shopping path, the
  summary that drives buys, holds and the addon's forecast line) is the better baseline: today's price and its
  band. A horizon with no score of its own reads the next shorter one (+30 days reads +14, then +7, ...). The raw
  forecast is still logged and scored, so a cell earns its way back as soon as its interval clears zero.
- Where the interval score says ADDS but the median alone does not (herbs at +3 days today), the forecast is shown
  but no call acts on its move.
- Shopping: a line with no trusted forecast day says **"No edge: today's price"** and is a buy (mount first still
  applies), not a "wait". Sell lines: a hold the raw forecast would have called on a rise that has no edge becomes
  a sell with one sentence saying so. The plan and the Shopping page carry one line, today:

  > The forecast beats 'no change' for gear +1d; enchanting mats +1d; raw materials +1d, +3d, +7d; raid
  > consumables +1d; consumables +1d; event goods +1d; other +1d, +3d, +7d; herbs +3d, +7d; it adds nothing for
  > cloth +1d, +3d, +7d; herbs +1d; gear +3d, +7d; enchanting mats +3d, +7d; raid consumables +3d, +7d;
  > consumables +3d, +7d; event goods +3d, +7d, so those show today's price (scored on 11 forecast days).

- `forecast.scorecard_fallback: harms` would fall back only where the forecast is worse past doubt (cloth, today);
  `off` keeps the scorecard and changes nothing he sees.
- **Cost:** about 1.5 s a run (the scorecard 1.0-1.5 s in the learn step over about 24,000 scored v2 forecasts, the fallback
  0.3 s in the forecast step), on a 70-75 s run. On the run of Dec 15, 51,000 of 69,000 forecast points (74%)
  showed the baseline: most are +3, +7, +14 and +30 day points, where the live record has 9, 5 and 0 forecast days.

**The cost of being strict.** The replay says v2 beats no change at +3 days on gear, enchanting mats, raid
consumables and consumables too (0.79-0.91). The live record of one house has 9 forecast days there, 3 blocks once
neighbouring days are counted together, so its intervals still cross zero. Until they clear (at the replay's
effect, about two to four more weeks of forecast days), those goods show today's price three days out. That is the
rule as asked: nothing acts on a move the live record has not shown it can call. The `harms` setting is the
owner's lever if he would rather keep the forecast until it is shown to be worse.

## Method

- **Rows.** Live: every scored forecast of house 114 whose engine was v2 (rows without a `model` field: made from
  Dec 2 09:01 UTC, when v2 went live), +1, +3, +7 and +14 days (no v2-era +14 day target has passed). Every
  forecast is out of sample by construction. Replay: legacy and v2 with today's settings at one origin per market
  day on the seven Normal houses (step-engine study, stage 1), v3 (DEFAULT_OPTS) calibrated on its own earlier
  resolved rows only (CAL_LAG); actual = median within 3 h of the target; base = the 12-hour median at the origin
  (live: the 3-hour median before the forecast, the scorer's `naive_err`).
- **Baselines, fitted per house and forecast day on rows resolved (target + 3 h 05 min) before that day's first
  forecast.** No change: the base; its band the 10th/90th percentile of the earlier resolved log changes at that
  horizon for that kind of good (60 rows at least), else all goods (200), else a shorter horizon widened by
  sqrt(h/h'). Weekday: no change moved by the kind of good's mean +1 day change by weekday made (forecast days
  averaged first, shrunk toward all goods and that toward 0 by 2 days), summed over the days ahead; +7 and +14 days
  are whole weeks, so there it is no change. Every engine's rows feed the baselines; only the engine's own are scored.
  The first forecast days, before 200 changes had resolved, are the warm-up and are not scored.
- **Score.** WIS on log prices (`backtest.wis`: median and 10-90 band), the point error |log(actual/median)| as a
  median and a mean, 10-90 coverage. The better baseline of a cell is the one with the lower mean WIS (its choice
  reads the cell itself; the two baselines are within 1-2% of each other, so this hardly matters).
- **Verdict.** The per-forecast-day mean of (forecast WIS - better baseline WIS), through
  `research.forecast_day_blocks` (blocks of ceil(h) days, effective n from the blocks' lag-1 autocorrelation, 90%
  t-interval). ADDS: upper end below 0. HARMS: lower end above 0. NO EDGE: across 0. Too little data: under 40
  rows, 5 forecast days or 2 blocks. The same for the point error alone ("pt" in the tables).
- **Kinds of good** (first match wins: what a good is before what drives its demand): gear (gear, epic, world_drop,
  bag, pre_raid_bis); cloth (farm_cloth); herbs (farm_herb); enchanting mats; raw materials (ore, leather, fish,
  elemental, low-level, trade goods, scarce, crafted tier, endgame crafting, cooldown products); raid consumables
  (raid_consumable, flasks, elixirs, potions, pvp); consumables (consumable, food, bandage); event goods
  (event_driven, Winter Veil, Darkmoon turn-ins, resistances, Hyjal, dungeon drops); other.

## Tables (printed by the script)

Matrix cells: verdict on WIS, the WIS ratio forecast / better baseline, and the verdict on the median alone
(`pt`). "thin": too little data. Gaps are x100 in log (negative: the forecast is better).


#### Live v2, house 114 (learn/scores) (23931 rows, forecast days 2026-12-03 to 2026-12-13)

| kind of good | +1d | +3d | +7d | +14d |
|---|---|---|---|---|
| all | ADDS 0.85 / pt ADDS | ADDS 0.89 / pt ADDS | thin 0.96 / pt thin | - |
| gear | ADDS 0.85 / pt ADDS | no edge 0.96 / pt ADDS | thin 0.98 / pt thin | - |
| cloth | HARMS 1.65 / pt no edge | HARMS 1.45 / pt no edge | thin 1.38 / pt thin | - |
| herbs | no edge 0.93 / pt no edge | ADDS 0.88 / pt no edge | thin 1.01 / pt thin | - |
| enchanting mats | ADDS 0.87 / pt ADDS | no edge 0.92 / pt ADDS | thin 0.97 / pt thin | - |
| raw materials | ADDS 0.82 / pt ADDS | ADDS 0.87 / pt ADDS | thin 0.95 / pt thin | - |
| raid consumables | ADDS 0.89 / pt ADDS | no edge 0.83 / pt no edge | thin 0.92 / pt thin | - |
| consumables | ADDS 0.88 / pt ADDS | no edge 0.88 / pt no edge | thin 0.83 / pt thin | - |
| event goods | ADDS 0.92 / pt ADDS | no edge 1.18 / pt no edge | thin 1.25 / pt thin | - |
| other | ADDS 0.76 / pt ADDS | ADDS 0.78 / pt ADDS | thin 0.81 / pt thin | - |

#### Live v2: errors and intervals

| kind | h | n | days | blocks | median abs log err fc / nc | mean abs log err fc / nc | WIS fc / nc / weekday | inside fc / nc | WIS gap x100 (90%) | point gap x100 (90%) |
|---|---|---|---|---|---|---|---|---|---|---|
| all | +1d | 10582 | 11 | 11 | 0.131 / 0.153 | 0.238 / 0.281 | 0.173 / 0.204 / 0.207 | 78% / 79% | -3.1 (-3.8 to -2.4) | -4.3 (-4.9 to -3.6) |
| all | +3d | 8621 | 9 | 3 | 0.176 / 0.198 | 0.300 / 0.335 | 0.216 / 0.242 / 0.246 | 73% / 74% | -2.6 (-3.5 to -1.7) | -3.5 (-5.3 to -1.7) |
| all | +7d | 4728 | 5 | 1 | 0.217 / 0.224 | 0.359 / 0.372 | 0.258 / 0.270 / 0.270 | 74% / 82% | - | - |
| gear | +1d | 2025 | 11 | 11 | 0.093 / 0.110 | 0.166 / 0.198 | 0.125 / 0.146 / 0.148 | 89% / 82% | -2.2 (-3.1 to -1.2) | -3.3 (-4.4 to -2.1) |
| cloth | +1d | 187 | 11 | 11 | 0.028 / 0.021 | 0.046 / 0.044 | 0.055 / 0.033 / 0.039 | 100% / 85% | +2.2 (+1.7 to +2.6) | +0.2 (-0.2 to +0.6) |
| herbs | +1d | 405 | 11 | 11 | 0.155 / 0.156 | 0.211 / 0.230 | 0.145 / 0.161 / 0.156 | 79% / 77% | -1.2 (-5.6 to +3.3) | -1.2 (-2.9 to +0.5) |
| enchanting mats | +1d | 308 | 11 | 11 | 0.087 / 0.103 | 0.144 / 0.167 | 0.104 / 0.119 / 0.124 | 88% / 73% | -1.5 (-2.6 to -0.4) | -2.2 (-4.0 to -0.5) |
| raw materials | +1d | 2811 | 11 | 11 | 0.107 / 0.123 | 0.207 / 0.247 | 0.154 / 0.188 / 0.193 | 81% / 77% | -3.4 (-4.7 to -2.2) | -4.0 (-4.7 to -3.3) |
| raid consumables | +1d | 1779 | 11 | 11 | 0.159 / 0.170 | 0.231 / 0.253 | 0.158 / 0.177 / 0.180 | 72% / 82% | -1.9 (-3.1 to -0.7) | -2.3 (-3.8 to -0.7) |
| consumables | +1d | 1160 | 11 | 11 | 0.192 / 0.223 | 0.308 / 0.349 | 0.219 / 0.249 / 0.258 | 68% / 76% | -2.9 (-5.7 to -0.2) | -4.0 (-7.5 to -0.5) |
| event goods | +1d | 482 | 11 | 11 | 0.392 / 0.531 | 0.580 / 0.694 | 0.426 / 0.465 / 0.469 | 54% / 80% | -3.9 (-7.5 to -0.2) | -11.3 (-15.4 to -7.2) |
| other | +1d | 1425 | 11 | 11 | 0.159 / 0.205 | 0.292 / 0.373 | 0.212 / 0.278 / 0.279 | 75% / 80% | -6.6 (-8.3 to -5.0) | -8.1 (-10.1 to -6.1) |
| gear | +3d | 1650 | 9 | 3 | 0.141 / 0.149 | 0.227 / 0.238 | 0.165 / 0.171 / 0.171 | 84% / 82% | -0.6 (-1.8 to +0.6) | -1.1 (-1.8 to -0.5) |
| cloth | +3d | 153 | 9 | 3 | 0.033 / 0.035 | 0.068 / 0.060 | 0.069 / 0.048 / 0.056 | 95% / 81% | +2.1 (+0.4 to +3.9) | +0.8 (-0.5 to +2.1) |
| herbs | +3d | 331 | 9 | 3 | 0.218 / 0.255 | 0.291 / 0.327 | 0.194 / 0.232 / 0.219 | 67% / 60% | -2.6 (-3.9 to -1.2) | -2.6 (-6.5 to +1.4) |
| enchanting mats | +3d | 252 | 9 | 3 | 0.124 / 0.123 | 0.184 / 0.196 | 0.131 / 0.144 / 0.142 | 88% / 69% | -1.1 (-3.7 to +1.4) | -1.2 (-2.1 to -0.4) |
| raw materials | +3d | 2296 | 9 | 3 | 0.150 / 0.167 | 0.275 / 0.309 | 0.203 / 0.234 / 0.248 | 74% / 71% | -3.1 (-4.4 to -1.7) | -3.4 (-5.2 to -1.5) |
| raid consumables | +3d | 1442 | 9 | 3 | 0.209 / 0.255 | 0.274 / 0.332 | 0.182 / 0.225 / 0.220 | 68% / 71% | -3.9 (-9.9 to +2.1) | -5.6 (-15.0 to +3.8) |
| consumables | +3d | 941 | 9 | 3 | 0.215 / 0.262 | 0.361 / 0.415 | 0.264 / 0.300 / 0.301 | 68% / 75% | -3.4 (-8.3 to +1.5) | -5.1 (-12.2 to +1.9) |
| event goods | +3d | 394 | 9 | 3 | 0.667 / 0.533 | 0.807 / 0.729 | 0.607 / 0.515 / 0.533 | 39% / 77% | +9.1 (-12.2 to +30.4) | +7.7 (-15.5 to +30.9) |
| other | +3d | 1162 | 9 | 3 | 0.189 / 0.223 | 0.319 / 0.397 | 0.229 / 0.293 / 0.297 | 74% / 76% | -6.4 (-8.7 to -4.2) | -7.8 (-11.5 to -4.1) |
| gear | +7d | 913 | 5 | 1 | 0.210 / 0.207 | 0.301 / 0.300 | 0.211 / 0.215 / 0.215 | 82% / 89% | - | - |
| cloth | +7d | 85 | 5 | 1 | 0.053 / 0.026 | 0.085 / 0.072 | 0.081 / 0.059 / 0.059 | 95% / 89% | - | - |
| herbs | +7d | 183 | 5 | 1 | 0.273 / 0.264 | 0.359 / 0.351 | 0.234 / 0.231 / 0.231 | 69% / 73% | - | - |
| enchanting mats | +7d | 140 | 5 | 1 | 0.135 / 0.160 | 0.229 / 0.249 | 0.168 / 0.173 / 0.173 | 89% / 82% | - | - |
| raw materials | +7d | 1264 | 5 | 1 | 0.189 / 0.213 | 0.345 / 0.361 | 0.256 / 0.269 / 0.269 | 73% / 73% | - | - |
| raid consumables | +7d | 783 | 5 | 1 | 0.227 / 0.229 | 0.303 / 0.312 | 0.192 / 0.208 / 0.208 | 76% / 88% | - | - |
| consumables | +7d | 501 | 5 | 1 | 0.207 / 0.245 | 0.359 / 0.405 | 0.265 / 0.317 / 0.317 | 75% / 84% | - | - |
| event goods | +7d | 218 | 5 | 1 | 0.966 / 0.877 | 1.116 / 1.014 | 0.883 / 0.706 / 0.706 | 26% / 79% | - | - |
| other | +7d | 641 | 5 | 1 | 0.218 / 0.236 | 0.348 / 0.399 | 0.244 / 0.302 / 0.302 | 75% / 85% | - | - |

#### Live v2: does a predicted move come?

| h | predicted | n | forecast days | mean predicted | mean came | median came | same direction |
|---|---|---|---|---|---|---|---|
| +1d | down >10% | 2275 | 11 | -0.421 | -0.319 | -0.243 | 81% |
| +1d | down 3-10% | 954 | 11 | -0.061 | -0.009 | -0.045 | 62% |
| +1d | flat | 3852 | 11 | +0.003 | +0.057 | +0.000 | 51% |
| +1d | up 3-10% | 2126 | 11 | +0.059 | +0.122 | +0.041 | 58% |
| +1d | up >10% | 1375 | 11 | +0.200 | +0.216 | +0.116 | 65% |
| +3d | down >10% | 2284 | 9 | -0.442 | -0.272 | -0.232 | 73% |
| +3d | down 3-10% | 902 | 9 | -0.061 | +0.022 | -0.012 | 53% |
| +3d | flat | 1652 | 9 | +0.004 | +0.066 | +0.003 | 53% |
| +3d | up 3-10% | 1587 | 9 | +0.061 | +0.099 | +0.044 | 62% |
| +3d | up >10% | 2196 | 9 | +0.251 | +0.227 | +0.131 | 69% |
| +7d | down >10% | 990 | 5 | -0.432 | -0.218 | -0.194 | 67% |
| +7d | down 3-10% | 457 | 5 | -0.062 | +0.018 | -0.039 | 58% |
| +7d | flat | 871 | 5 | +0.004 | +0.044 | +0.000 | 52% |
| +7d | up 3-10% | 923 | 5 | +0.064 | +0.087 | +0.040 | 58% |
| +7d | up >10% | 1487 | 5 | +0.243 | +0.141 | +0.093 | 61% |

#### Replay v2, seven houses (223451 rows, forecast days 2026-11-30 to 2026-12-12)

| kind of good | +1d | +3d | +7d | +14d |
|---|---|---|---|---|
| all | ADDS 0.89 / pt ADDS | ADDS 0.88 / pt ADDS | no edge 0.92 / pt ADDS | thin 0.80 / pt thin |
| gear | ADDS 0.88 / pt ADDS | ADDS 0.91 / pt ADDS | no edge 0.95 / pt no edge | thin 0.84 / pt thin |
| cloth | HARMS 1.08 / pt ADDS | no edge 1.04 / pt ADDS | no edge 0.97 / pt no edge | thin 0.52 / pt thin |
| herbs | ADDS 0.86 / pt ADDS | ADDS 0.86 / pt no edge | ADDS 0.90 / pt no edge | thin 0.79 / pt thin |
| enchanting mats | ADDS 0.84 / pt ADDS | ADDS 0.79 / pt ADDS | no edge 0.79 / pt ADDS | thin 0.58 / pt thin |
| raw materials | ADDS 0.90 / pt ADDS | ADDS 0.90 / pt ADDS | ADDS 0.92 / pt ADDS | thin 0.79 / pt thin |
| raid consumables | ADDS 0.89 / pt ADDS | ADDS 0.84 / pt no edge | ADDS 0.91 / pt ADDS | thin 0.78 / pt thin |
| consumables | ADDS 0.90 / pt ADDS | ADDS 0.86 / pt ADDS | ADDS 0.89 / pt no edge | thin 0.74 / pt thin |
| event goods | ADDS 0.91 / pt ADDS | no edge 1.00 / pt no edge | no edge 1.04 / pt no edge | thin 1.07 / pt thin |
| other | ADDS 0.86 / pt ADDS | ADDS 0.84 / pt ADDS | no edge 0.87 / pt ADDS | thin 0.75 / pt thin |

#### Replay v2: errors and intervals

| kind | h | n | days | blocks | median abs log err fc / nc | mean abs log err fc / nc | WIS fc / nc / weekday | inside fc / nc | WIS gap x100 (90%) | point gap x100 (90%) |
|---|---|---|---|---|---|---|---|---|---|---|
| all | +1d | 88681 | 13 | 13 | 0.158 / 0.183 | 0.285 / 0.324 | 0.207 / 0.233 / 0.234 | 80% / 79% | -2.6 (-3.0 to -2.2) | -3.9 (-4.5 to -3.3) |
| all | +3d | 81113 | 12 | 4 | 0.204 / 0.230 | 0.341 / 0.385 | 0.241 / 0.273 / 0.276 | 79% / 78% | -3.2 (-4.2 to -2.1) | -4.4 (-6.0 to -2.7) |
| all | +7d | 46939 | 7 | 2 | 0.260 / 0.278 | 0.419 / 0.443 | 0.292 / 0.319 / 0.319 | 80% / 84% | -2.2 (-5.9 to +1.4) | -2.5 (-2.9 to -2.1) |
| all | +14d | 6718 | 1 | 1 | 0.300 / 0.324 | 0.486 / 0.508 | 0.348 / 0.437 / 0.437 | 79% / 96% | - | - |
| gear | +1d | 19265 | 13 | 13 | 0.118 / 0.143 | 0.209 / 0.244 | 0.154 / 0.175 / 0.175 | 88% / 79% | -2.1 (-2.4 to -1.8) | -3.5 (-3.9 to -3.0) |
| cloth | +1d | 1713 | 13 | 13 | 0.045 / 0.047 | 0.107 / 0.120 | 0.101 / 0.094 / 0.094 | 96% / 79% | +0.8 (+0.3 to +1.2) | -1.3 (-1.7 to -0.9) |
| herbs | +1d | 3360 | 13 | 13 | 0.174 / 0.197 | 0.262 / 0.298 | 0.178 / 0.206 / 0.207 | 83% / 74% | -2.8 (-3.7 to -1.9) | -3.5 (-4.8 to -2.3) |
| enchanting mats | +1d | 2522 | 13 | 13 | 0.126 / 0.148 | 0.217 / 0.254 | 0.153 / 0.182 / 0.182 | 87% / 77% | -2.8 (-3.9 to -1.7) | -3.6 (-5.0 to -2.2) |
| raw materials | +1d | 22745 | 13 | 13 | 0.146 / 0.163 | 0.270 / 0.301 | 0.197 / 0.220 / 0.220 | 81% / 79% | -2.3 (-2.6 to -2.0) | -3.1 (-3.5 to -2.7) |
| raid consumables | +1d | 13489 | 13 | 13 | 0.178 / 0.202 | 0.273 / 0.306 | 0.190 / 0.215 / 0.215 | 77% / 79% | -2.5 (-3.1 to -1.8) | -3.2 (-4.2 to -2.3) |
| consumables | +1d | 10232 | 13 | 13 | 0.227 / 0.252 | 0.396 / 0.441 | 0.289 / 0.323 / 0.324 | 70% / 78% | -3.4 (-4.1 to -2.7) | -4.6 (-5.6 to -3.6) |
| event goods | +1d | 3277 | 13 | 13 | 0.347 / 0.419 | 0.539 / 0.616 | 0.393 / 0.430 / 0.432 | 62% / 79% | -3.7 (-5.6 to -1.9) | -7.7 (-9.4 to -6.1) |
| other | +1d | 12078 | 13 | 13 | 0.182 / 0.226 | 0.331 / 0.384 | 0.240 / 0.279 / 0.279 | 76% / 79% | -3.9 (-4.4 to -3.3) | -5.3 (-6.3 to -4.4) |
| gear | +3d | 17423 | 12 | 4 | 0.164 / 0.182 | 0.264 / 0.296 | 0.190 / 0.208 / 0.210 | 87% / 80% | -1.9 (-2.2 to -1.5) | -3.2 (-4.0 to -2.3) |
| cloth | +3d | 1580 | 12 | 4 | 0.057 / 0.052 | 0.120 / 0.130 | 0.112 / 0.108 / 0.112 | 96% / 79% | +0.4 (-0.4 to +1.2) | -1.1 (-1.4 to -0.8) |
| herbs | +3d | 3100 | 12 | 4 | 0.219 / 0.244 | 0.309 / 0.347 | 0.211 / 0.244 / 0.249 | 80% / 70% | -3.3 (-5.8 to -0.8) | -3.7 (-9.0 to +1.6) |
| enchanting mats | +3d | 2323 | 12 | 4 | 0.160 / 0.188 | 0.244 / 0.296 | 0.167 / 0.211 / 0.215 | 87% / 74% | -4.4 (-5.6 to -3.1) | -5.1 (-7.2 to -3.1) |
| raw materials | +3d | 20928 | 12 | 4 | 0.183 / 0.197 | 0.315 / 0.346 | 0.227 / 0.251 / 0.254 | 80% / 79% | -2.4 (-4.2 to -0.6) | -3.1 (-3.5 to -2.7) |
| raid consumables | +3d | 12366 | 12 | 4 | 0.231 / 0.270 | 0.328 / 0.380 | 0.219 / 0.260 / 0.262 | 77% / 77% | -4.0 (-7.9 to -0.1) | -5.1 (-10.5 to +0.3) |
| consumables | +3d | 9389 | 12 | 4 | 0.276 / 0.328 | 0.457 / 0.527 | 0.325 / 0.378 / 0.382 | 70% / 78% | -5.3 (-6.4 to -4.2) | -7.1 (-10.7 to -3.4) |
| event goods | +3d | 2999 | 12 | 4 | 0.541 / 0.553 | 0.740 / 0.767 | 0.526 / 0.528 / 0.529 | 55% / 77% | -0.2 (-23.1 to +22.7) | -2.8 (-27.6 to +22.0) |
| other | +3d | 11005 | 12 | 4 | 0.223 / 0.274 | 0.379 / 0.444 | 0.269 / 0.319 / 0.320 | 78% / 80% | -5.0 (-6.5 to -3.5) | -6.5 (-8.5 to -4.5) |
| gear | +7d | 9995 | 7 | 2 | 0.214 / 0.223 | 0.330 / 0.345 | 0.232 / 0.244 / 0.244 | 87% / 85% | -1.0 (-3.3 to +1.3) | -1.8 (-4.0 to +0.4) |
| cloth | +7d | 920 | 7 | 2 | 0.080 / 0.064 | 0.145 / 0.150 | 0.134 / 0.139 / 0.139 | 96% / 88% | -0.2 (-2.4 to +2.0) | -0.9 (-4.7 to +2.8) |
| herbs | +7d | 1808 | 7 | 2 | 0.314 / 0.346 | 0.410 / 0.438 | 0.269 / 0.300 / 0.300 | 80% / 78% | -3.0 (-3.1 to -2.9) | -2.2 (-6.9 to +2.5) |
| enchanting mats | +7d | 1358 | 7 | 2 | 0.184 / 0.204 | 0.275 / 0.315 | 0.190 / 0.239 / 0.239 | 92% / 84% | -4.1 (-11.8 to +3.6) | -4.2 (-6.3 to -2.1) |
| raw materials | +7d | 12192 | 7 | 2 | 0.231 / 0.244 | 0.387 / 0.408 | 0.276 / 0.301 / 0.301 | 81% / 83% | -2.4 (-3.5 to -1.3) | -2.2 (-3.7 to -0.7) |
| raid consumables | +7d | 7109 | 7 | 2 | 0.307 / 0.316 | 0.410 / 0.430 | 0.265 / 0.290 / 0.290 | 80% / 86% | -2.5 (-3.2 to -1.6) | -2.0 (-2.7 to -1.4) |
| consumables | +7d | 5445 | 7 | 2 | 0.349 / 0.381 | 0.551 / 0.588 | 0.383 / 0.431 / 0.431 | 72% / 84% | -4.3 (-8.0 to -0.7) | -4.4 (-10.8 to +2.1) |
| event goods | +7d | 1721 | 7 | 2 | 0.771 / 0.743 | 0.957 / 0.964 | 0.696 / 0.667 / 0.667 | 48% / 81% | +6.6 (-27.3 to +40.5) | +2.1 (-23.2 to +27.3) |
| other | +7d | 6391 | 7 | 2 | 0.265 / 0.297 | 0.441 / 0.484 | 0.312 / 0.358 / 0.358 | 78% / 85% | -3.9 (-10.2 to +2.3) | -4.0 (-6.4 to -1.6) |
| gear | +14d | 1424 | 1 | 1 | 0.274 / 0.288 | 0.402 / 0.423 | 0.284 / 0.338 / 0.338 | 83% / 96% | - | - |
| cloth | +14d | 132 | 1 | 1 | 0.105 / 0.064 | 0.145 / 0.144 | 0.154 / 0.299 / 0.299 | 96% / 100% | - | - |
| herbs | +14d | 258 | 1 | 1 | 0.369 / 0.427 | 0.500 / 0.557 | 0.344 / 0.438 / 0.438 | 79% / 88% | - | - |
| enchanting mats | +14d | 194 | 1 | 1 | 0.177 / 0.250 | 0.263 / 0.323 | 0.208 / 0.359 / 0.359 | 91% / 100% | - | - |
| raw materials | +14d | 1747 | 1 | 1 | 0.248 / 0.278 | 0.435 / 0.458 | 0.320 / 0.404 / 0.404 | 81% / 95% | - | - |
| raid consumables | +14d | 1013 | 1 | 1 | 0.346 / 0.379 | 0.468 / 0.486 | 0.310 / 0.400 / 0.400 | 82% / 98% | - | - |
| consumables | +14d | 785 | 1 | 1 | 0.387 / 0.390 | 0.603 / 0.633 | 0.431 / 0.583 / 0.583 | 73% / 96% | - | - |
| event goods | +14d | 256 | 1 | 1 | 1.139 / 1.098 | 1.300 / 1.263 | 0.965 / 0.903 / 0.903 | 36% / 90% | - | - |
| other | +14d | 909 | 1 | 1 | 0.316 / 0.335 | 0.500 / 0.523 | 0.356 / 0.474 / 0.474 | 77% / 98% | - | - |

#### Replay v2: does a predicted move come?

| h | predicted | n | forecast days | mean predicted | mean came | median came | same direction |
|---|---|---|---|---|---|---|---|
| +1d | down >10% | 20015 | 13 | -0.370 | -0.294 | -0.268 | 79% |
| +1d | down 3-10% | 11401 | 13 | -0.060 | -0.034 | -0.072 | 66% |
| +1d | flat | 33265 | 13 | +0.000 | +0.049 | -0.004 | 50% |
| +1d | up 3-10% | 12782 | 13 | +0.058 | +0.135 | +0.036 | 57% |
| +1d | up >10% | 11218 | 13 | +0.270 | +0.286 | +0.167 | 69% |
| +3d | down >10% | 21172 | 12 | -0.431 | -0.319 | -0.271 | 75% |
| +3d | down 3-10% | 8634 | 12 | -0.061 | -0.010 | -0.039 | 57% |
| +3d | flat | 17463 | 12 | +0.002 | +0.056 | +0.003 | 50% |
| +3d | up 3-10% | 14167 | 12 | +0.062 | +0.111 | +0.047 | 59% |
| +3d | up >10% | 19677 | 12 | +0.256 | +0.254 | +0.154 | 66% |
| +7d | down >10% | 10048 | 7 | -0.448 | -0.253 | -0.215 | 68% |
| +7d | down 3-10% | 4270 | 7 | -0.061 | +0.058 | +0.002 | 49% |
| +7d | flat | 9572 | 7 | +0.002 | +0.096 | +0.030 | 48% |
| +7d | up 3-10% | 8190 | 7 | +0.063 | +0.118 | +0.064 | 59% |
| +7d | up >10% | 14859 | 7 | +0.268 | +0.247 | +0.170 | 65% |
| +14d | down >10% | 1223 | 1 | -0.480 | -0.278 | -0.244 | 66% |
| +14d | down 3-10% | 571 | 1 | -0.062 | -0.081 | -0.078 | 59% |
| +14d | flat | 1551 | 1 | +0.002 | +0.095 | +0.027 | 44% |
| +14d | up 3-10% | 1099 | 1 | +0.064 | +0.090 | +0.078 | 59% |
| +14d | up >10% | 2274 | 1 | +0.256 | +0.219 | +0.180 | 65% |

#### Replay v3, seven houses (223451 rows, forecast days 2026-11-30 to 2026-12-12)

| kind of good | +1d | +3d | +7d | +14d |
|---|---|---|---|---|
| all | ADDS 0.85 / pt ADDS | ADDS 0.86 / pt ADDS | no edge 0.91 / pt ADDS | thin 0.79 / pt thin |
| gear | ADDS 0.84 / pt ADDS | ADDS 0.88 / pt ADDS | no edge 0.94 / pt ADDS | thin 0.81 / pt thin |
| cloth | ADDS 0.86 / pt ADDS | ADDS 0.86 / pt ADDS | ADDS 0.83 / pt no edge | thin 0.38 / pt thin |
| herbs | ADDS 0.86 / pt ADDS | ADDS 0.87 / pt no edge | ADDS 0.91 / pt ADDS | thin 0.78 / pt thin |
| enchanting mats | ADDS 0.82 / pt ADDS | ADDS 0.79 / pt ADDS | no edge 0.79 / pt ADDS | thin 0.52 / pt thin |
| raw materials | ADDS 0.86 / pt ADDS | ADDS 0.88 / pt ADDS | ADDS 0.91 / pt ADDS | thin 0.78 / pt thin |
| raid consumables | ADDS 0.87 / pt ADDS | ADDS 0.84 / pt no edge | ADDS 0.92 / pt ADDS | thin 0.78 / pt thin |
| consumables | ADDS 0.85 / pt ADDS | ADDS 0.83 / pt ADDS | ADDS 0.89 / pt no edge | thin 0.74 / pt thin |
| event goods | ADDS 0.86 / pt ADDS | no edge 0.94 / pt no edge | no edge 1.01 / pt no edge | thin 1.13 / pt thin |
| other | ADDS 0.84 / pt ADDS | ADDS 0.82 / pt ADDS | no edge 0.86 / pt ADDS | thin 0.74 / pt thin |

#### Replay v3: errors and intervals

| kind | h | n | days | blocks | median abs log err fc / nc | mean abs log err fc / nc | WIS fc / nc / weekday | inside fc / nc | WIS gap x100 (90%) | point gap x100 (90%) |
|---|---|---|---|---|---|---|---|---|---|---|
| all | +1d | 88681 | 13 | 13 | 0.158 / 0.183 | 0.285 / 0.324 | 0.199 / 0.233 / 0.234 | 80% / 79% | -3.5 (-3.9 to -3.0) | -3.9 (-4.5 to -3.3) |
| all | +3d | 81113 | 12 | 4 | 0.204 / 0.230 | 0.341 / 0.385 | 0.235 / 0.273 / 0.276 | 79% / 78% | -3.9 (-4.9 to -2.8) | -4.4 (-6.0 to -2.8) |
| all | +7d | 46939 | 7 | 2 | 0.260 / 0.278 | 0.419 / 0.443 | 0.290 / 0.319 / 0.319 | 76% / 84% | -2.5 (-5.6 to +0.5) | -2.4 (-2.8 to -2.0) |
| all | +14d | 6718 | 1 | 1 | 0.300 / 0.324 | 0.486 / 0.508 | 0.345 / 0.437 / 0.437 | 73% / 96% | - | - |
| gear | +1d | 19265 | 13 | 13 | 0.118 / 0.143 | 0.209 / 0.244 | 0.147 / 0.175 / 0.175 | 81% / 79% | -2.8 (-3.1 to -2.5) | -3.5 (-3.9 to -3.0) |
| cloth | +1d | 1713 | 13 | 13 | 0.044 / 0.047 | 0.107 / 0.120 | 0.081 / 0.094 / 0.094 | 92% / 79% | -1.3 (-1.7 to -0.9) | -1.3 (-1.7 to -0.9) |
| herbs | +1d | 3360 | 13 | 13 | 0.174 / 0.197 | 0.263 / 0.298 | 0.177 / 0.206 / 0.207 | 80% / 74% | -2.9 (-3.8 to -1.9) | -3.5 (-4.7 to -2.3) |
| enchanting mats | +1d | 2522 | 13 | 13 | 0.126 / 0.148 | 0.217 / 0.254 | 0.149 / 0.182 / 0.182 | 82% / 77% | -3.2 (-4.3 to -2.1) | -3.6 (-5.1 to -2.2) |
| raw materials | +1d | 22745 | 13 | 13 | 0.146 / 0.163 | 0.270 / 0.301 | 0.189 / 0.220 / 0.220 | 81% / 79% | -3.1 (-3.4 to -2.8) | -3.1 (-3.6 to -2.7) |
| raid consumables | +1d | 13489 | 13 | 13 | 0.179 / 0.202 | 0.273 / 0.306 | 0.187 / 0.215 / 0.215 | 79% / 79% | -2.8 (-3.5 to -2.2) | -3.3 (-4.2 to -2.3) |
| consumables | +1d | 10232 | 13 | 13 | 0.227 / 0.252 | 0.396 / 0.441 | 0.275 / 0.323 / 0.324 | 76% / 78% | -4.8 (-5.5 to -4.0) | -4.6 (-5.6 to -3.5) |
| event goods | +1d | 3277 | 13 | 13 | 0.346 / 0.419 | 0.538 / 0.616 | 0.371 / 0.430 / 0.432 | 71% / 79% | -5.9 (-7.2 to -4.5) | -7.8 (-9.3 to -6.3) |
| other | +1d | 12078 | 13 | 13 | 0.182 / 0.226 | 0.331 / 0.384 | 0.233 / 0.279 / 0.279 | 79% / 79% | -4.6 (-5.1 to -4.0) | -5.3 (-6.3 to -4.4) |
| gear | +3d | 17423 | 12 | 4 | 0.164 / 0.182 | 0.265 / 0.296 | 0.183 / 0.208 / 0.210 | 80% / 80% | -2.5 (-3.0 to -2.0) | -3.1 (-4.0 to -2.3) |
| cloth | +3d | 1580 | 12 | 4 | 0.058 / 0.052 | 0.119 / 0.130 | 0.093 / 0.108 / 0.112 | 89% / 79% | -1.5 (-2.3 to -0.8) | -1.1 (-1.4 to -0.8) |
| herbs | +3d | 3100 | 12 | 4 | 0.221 / 0.244 | 0.311 / 0.347 | 0.211 / 0.244 / 0.249 | 78% / 70% | -3.2 (-5.9 to -0.6) | -3.6 (-8.9 to +1.7) |
| enchanting mats | +3d | 2323 | 12 | 4 | 0.159 / 0.188 | 0.246 / 0.296 | 0.166 / 0.211 / 0.215 | 84% / 74% | -4.4 (-5.7 to -3.1) | -5.0 (-7.2 to -2.8) |
| raw materials | +3d | 20928 | 12 | 4 | 0.182 / 0.197 | 0.315 / 0.346 | 0.221 / 0.251 / 0.254 | 80% / 79% | -3.0 (-4.9 to -1.1) | -3.1 (-3.5 to -2.6) |
| raid consumables | +3d | 12366 | 12 | 4 | 0.231 / 0.270 | 0.328 / 0.380 | 0.218 / 0.260 / 0.262 | 80% / 77% | -4.1 (-7.9 to -0.3) | -5.1 (-10.4 to +0.2) |
| consumables | +3d | 9389 | 12 | 4 | 0.275 / 0.328 | 0.456 / 0.527 | 0.314 / 0.378 / 0.382 | 77% / 78% | -6.4 (-11.2 to -1.6) | -7.1 (-10.8 to -3.4) |
| event goods | +3d | 2999 | 12 | 4 | 0.541 / 0.553 | 0.738 / 0.767 | 0.496 / 0.528 / 0.529 | 65% / 77% | -3.2 (-7.5 to +1.1) | -3.0 (-27.2 to +21.3) |
| other | +3d | 11005 | 12 | 4 | 0.223 / 0.274 | 0.379 / 0.444 | 0.263 / 0.319 / 0.320 | 79% / 80% | -5.7 (-7.3 to -4.1) | -6.5 (-8.5 to -4.5) |
| gear | +7d | 9995 | 7 | 2 | 0.214 / 0.223 | 0.331 / 0.345 | 0.230 / 0.244 / 0.244 | 76% / 85% | -1.1 (-3.6 to +1.3) | -1.6 (-2.8 to -0.4) |
| cloth | +7d | 920 | 7 | 2 | 0.078 / 0.064 | 0.143 / 0.150 | 0.115 / 0.139 / 0.139 | 91% / 88% | -2.2 (-3.6 to -0.8) | -1.0 (-4.0 to +2.0) |
| herbs | +7d | 1808 | 7 | 2 | 0.318 / 0.346 | 0.415 / 0.438 | 0.273 / 0.300 / 0.300 | 76% / 78% | -2.6 (-2.8 to -2.5) | -2.1 (-3.9 to -0.3) |
| enchanting mats | +7d | 1358 | 7 | 2 | 0.183 / 0.204 | 0.279 / 0.315 | 0.188 / 0.239 / 0.239 | 86% / 84% | -4.2 (-12.4 to +4.1) | -3.9 (-7.0 to -0.9) |
| raw materials | +7d | 12192 | 7 | 2 | 0.229 / 0.244 | 0.387 / 0.408 | 0.274 / 0.301 / 0.301 | 77% / 83% | -2.6 (-3.6 to -1.7) | -2.3 (-3.2 to -1.4) |
| raid consumables | +7d | 7109 | 7 | 2 | 0.307 / 0.316 | 0.411 / 0.430 | 0.266 / 0.290 / 0.290 | 77% / 86% | -2.4 (-2.6 to -2.2) | -2.1 (-3.7 to -0.4) |
| consumables | +7d | 5445 | 7 | 2 | 0.349 / 0.381 | 0.551 / 0.588 | 0.383 / 0.431 / 0.431 | 72% / 84% | -4.6 (-6.6 to -2.6) | -4.4 (-11.0 to +2.2) |
| event goods | +7d | 1721 | 7 | 2 | 0.773 / 0.743 | 0.957 / 0.964 | 0.677 / 0.667 / 0.667 | 51% / 81% | +4.2 (-24.6 to +33.0) | +1.9 (-22.1 to +25.8) |
| other | +7d | 6391 | 7 | 2 | 0.265 / 0.297 | 0.441 / 0.484 | 0.307 / 0.358 / 0.358 | 75% / 85% | -4.5 (-9.7 to +0.7) | -4.0 (-6.3 to -1.8) |
| gear | +14d | 1424 | 1 | 1 | 0.274 / 0.288 | 0.402 / 0.423 | 0.272 / 0.338 / 0.338 | 75% / 96% | - | - |
| cloth | +14d | 132 | 1 | 1 | 0.105 / 0.064 | 0.145 / 0.144 | 0.115 / 0.299 / 0.299 | 98% / 100% | - | - |
| herbs | +14d | 258 | 1 | 1 | 0.369 / 0.427 | 0.500 / 0.557 | 0.341 / 0.438 / 0.438 | 70% / 88% | - | - |
| enchanting mats | +14d | 194 | 1 | 1 | 0.177 / 0.250 | 0.263 / 0.323 | 0.188 / 0.359 / 0.359 | 87% / 100% | - | - |
| raw materials | +14d | 1747 | 1 | 1 | 0.248 / 0.278 | 0.435 / 0.458 | 0.315 / 0.404 / 0.404 | 76% / 95% | - | - |
| raid consumables | +14d | 1013 | 1 | 1 | 0.346 / 0.379 | 0.468 / 0.486 | 0.314 / 0.400 / 0.400 | 70% / 98% | - | - |
| consumables | +14d | 785 | 1 | 1 | 0.387 / 0.390 | 0.603 / 0.633 | 0.433 / 0.583 / 0.583 | 70% / 96% | - | - |
| event goods | +14d | 256 | 1 | 1 | 1.139 / 1.098 | 1.300 / 1.263 | 1.019 / 0.903 / 0.903 | 32% / 90% | - | - |
| other | +14d | 909 | 1 | 1 | 0.316 / 0.335 | 0.500 / 0.523 | 0.352 / 0.474 / 0.474 | 74% / 98% | - | - |

#### Replay legacy, seven houses (223451 rows, forecast days 2026-11-30 to 2026-12-12)

| kind of good | +1d | +3d | +7d | +14d |
|---|---|---|---|---|
| all | ADDS 0.98 / pt no edge | ADDS 0.97 / pt no edge | no edge 0.95 / pt no edge | thin 0.81 / pt thin |
| gear | ADDS 0.98 / pt no edge | ADDS 0.97 / pt no edge | no edge 0.95 / pt no edge | thin 0.83 / pt thin |
| cloth | HARMS 1.09 / pt HARMS | no edge 1.04 / pt HARMS | no edge 0.96 / pt no edge | thin 0.46 / pt thin |
| herbs | no edge 0.98 / pt no edge | no edge 0.93 / pt no edge | no edge 0.91 / pt no edge | thin 0.80 / pt thin |
| enchanting mats | no edge 0.98 / pt HARMS | ADDS 0.94 / pt no edge | no edge 0.86 / pt no edge | thin 0.57 / pt thin |
| raw materials | ADDS 0.97 / pt no edge | ADDS 0.96 / pt no edge | no edge 0.95 / pt HARMS | thin 0.81 / pt thin |
| raid consumables | no edge 0.99 / pt no edge | no edge 0.96 / pt no edge | no edge 0.95 / pt no edge | thin 0.78 / pt thin |
| consumables | ADDS 0.96 / pt no edge | ADDS 0.97 / pt no edge | ADDS 0.95 / pt no edge | thin 0.78 / pt thin |
| event goods | no edge 1.00 / pt no edge | no edge 1.02 / pt no edge | no edge 1.03 / pt no edge | thin 1.09 / pt thin |
| other | ADDS 0.97 / pt no edge | ADDS 0.97 / pt no edge | no edge 0.94 / pt no edge | thin 0.78 / pt thin |

#### Live v2, cloth goods one by one

| good | h | forecast days | mean abs % err fc / nc | median abs log err fc / nc | mean signed log err | mean predicted move |
|---|---|---|---|---|---|---|
| Runecloth | +1d | 11 | 3.9% / 1.5% | 0.037 / 0.008 | -0.008 | +0.016 |
| Runecloth | +3d | 9 | 7.8% / 1.8% | 0.027 / 0.010 | -0.069 | +0.081 |
| Runecloth | +7d | 5 | 13.2% / 1.4% | 0.143 / 0.010 | -0.121 | +0.123 |
| Mageweave Cloth | +1d | 11 | 3.9% / 2.7% | 0.031 / 0.011 | +0.013 | +0.009 |
| Mageweave Cloth | +3d | 9 | 2.7% / 3.8% | 0.013 / 0.033 | +0.021 | +0.014 |
| Mageweave Cloth | +7d | 5 | 3.1% / 3.1% | 0.019 / 0.016 | +0.016 | +0.014 |
| Silk Cloth | +1d | 11 | 1.8% / 1.2% | 0.015 / 0.005 | +0.004 | +0.004 |
| Silk Cloth | +3d | 9 | 1.7% / 1.7% | 0.015 / 0.020 | -0.012 | +0.017 |
| Silk Cloth | +7d | 5 | 4.4% / 0.7% | 0.054 / 0.007 | -0.043 | +0.037 |
| Wool Cloth | +1d | 11 | 5.3% / 4.2% | 0.057 / 0.049 | -0.007 | +0.014 |
| Wool Cloth | +3d | 9 | 8.8% / 10.8% | 0.047 / 0.087 | +0.011 | +0.006 |
| Wool Cloth | +7d | 5 | 5.6% / 9.4% | 0.039 / 0.064 | +0.003 | +0.057 |
| Felcloth | +1d | 11 | 13.2% / 15.2% | 0.101 / 0.118 | +0.018 | -0.002 |
| Felcloth | +3d | 9 | 26.0% / 16.2% | 0.233 / 0.111 | -0.193 | +0.076 |
| Felcloth | +7d | 5 | 30.3% / 32.1% | 0.325 / 0.308 | -0.254 | +0.018 |
| Rune Thread | +1d | 11 | 1.6% / 2.2% | 0.010 / 0.012 | +0.007 | -0.008 |
| Rune Thread | +3d | 9 | 1.7% / 1.9% | 0.012 / 0.006 | +0.005 | -0.007 |
| Rune Thread | +7d | 5 | 2.9% / 2.3% | 0.024 / 0.020 | -0.003 | +0.007 |
