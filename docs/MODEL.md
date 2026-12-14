# How the wager odds are made, and how honest they have been

Every wager card shows chances: that the price comes down to your entry (**fills**), that it then reaches the target
(**hits**; the card's headline chance is both together), of **any profit**, of the price **doubling** your entry at
some point, and of it **halving**. This page says where those numbers come from and how they scored against what
actually happened.

**If you already hold the item**, the buy is behind you, and every screen shows a different chance for it: that the
lowest listing reaches the target by the date from today's price (`p_reach`: the same simulated weeks, counted from
today whatever the card's entry is; 100% when today's lowest is already there). The card's own headline chance is
"a new buy at its entry fills and then hits", and that one falls as the price climbs past the entry toward the
target. Until Nov 29 the holder was shown it: his 80 Small Eggs, held for 4s 50c (the card's entry: 2s 40c), read
96% with the lowest listing at 2s, then 55% at 2s 54c, 37% at 3s 14c and 12% at 3s 94c. The odds check still grades
the card's own chance (`p_hit`); the holder's chance is not graded yet.

## The model (wagers.simulate, forecast.forecast_items)

- Prices are **lowest listings**: what you pay, and what you have to undercut to sell. The card starts from the usual
  lowest listing (a robust median, so one stray cheap auction doesn't move it) and follows the forecast's median path,
  scaled into lowest-listing terms.
- Around that path, 2,000 simulated weeks: a random walk (the part of the spread that grows with time), a passing
  deviation from today's lowest that fades each day, and daily noise. Shocks are fat-tailed (Student t).
- A limit under the market fills only on simulated days when the lowest listing comes down to it. A week that never
  fills makes and loses nothing.
- The shape of all this has six numbers, kept in `config/model.yaml`. The file ships the **Nov 28 shape**; the shape
  fitted on the scans is recorded here, **fitted on scans, held until API-era cases can be graded**:

| parameter | in use (config/model.yaml) | fitted on scans (held) | what it is |
|---|---|---|---|
| df | 4 | 3 | fat tails: lower = jumps more common |
| phi | 0.5 | 0.5 | share of a passing dip/spike left after a day |
| transient | 0.75 | 0.75 | passing noise as a share of the forecast's non-growing spread |
| max_daily_noise | 0.25 | 0.4 | cap on a day's passing noise (log) |
| band_scale | 1.35 | 1.35 | forecast band widening |
| vol_shrink | 0.5 | 0.75 | how much an item's own volatility is trusted vs the market's typical one |

  Why held: about a third of the scans' day-to-day variance looks like measurement (below), and df 3, a 0.4 noise cap
  and trusting an item's own (scan-measured) volatility more all partly fit that noise. Live paper trades are now
  graded on hourly API snapshots, where that noise is gone; the held shape would also make long shots look better
  (the long-horizon table below). It goes in only if it still wins on graded API-era cases.
- Then a **calibration map** per chance, only where one held up across time (below), and only on cards within the
  graded horizon (`graded_horizon_days: 5`).

## The hourly clock (settings `wagers.sim_clock`, Dec 2, 2026; off by default)

The daily simulation looks at the price once a day; the live odds check grades a card on every hour ("touched", below).
On the hourly archives the lowest listing often jumps 2-20x when a stack sells out and fades within hours, so a once a
day model cannot see what the grade counts. `wagers.sim_clock: hourly` (default `daily`: today's cards, byte for byte;
`tests/test_wagers_hourly.py` holds a golden copy) runs `wagers.simulate_hourly` instead:

- **The usual lowest listing**: the same median path, hour by hour, times the same random walk (each day's Student-t
  step spread over its 24 hours; the shared market walk too).
- **The passing deviation**: today's, fading at the daily rate, plus an hourly AR(1) whose spread equals the daily
  clock's daily noise and whose hourly persistence is fitted; one fat-tail scale per simulated day keeps the Student-t
  tails. At whole days the price has the daily clock's spread (tested).
- **Sell-out spikes and cheap-listing dips**: a jump starts in an hour with the fitted chance, its size drawn from the
  fitted distribution (at most its 99th percentile), fading with the fitted half-life.
- **The grade's own rule**: fills on the first hour at or under the entry; a hit needs the lowest listing at or over
  the target at the start and the end of an hour after the fill in which units sold (a sale's chance per hour is
  fitted, by how far the listing stands over its usual); the rest is sold at the date at 97% of the last four hours'
  median.
- **What `p_hit` is, and what it is not.** A card with a `stop` counts a hit only when it comes before the stop
  triggers (the stop exits the wager). The paper record (`betting.paper_evaluate`) has no stop rule: its "touched"
  counts a target reached at any hour, stop or not, and its "hit" also needs `sold_t >= units` (all the card's
  units sold). So `p_hit` is the chance of the paper's "touched" only on a card without a stop, and it is never the
  chance of the paper's "hit" for more than one unit. The daily clock counts the same way.
- Hourly cards carry `clock: hourly` and **skip the calibration maps** (they were fitted on the daily clock's
  chances). About 5 ms per simulated day per card (2,000 paths, float32, time-major).

`config/spike_model.yaml` holds the fitted parameters per liquidity bucket (sales a day: thin < 3, mid 3-30, liquid >=
30), with its fit date and data range. It is written by `research/forecast/fit_spikes.py` on the **development houses
only** (111 113 116 117 120): a spike starts when the lowest listing is 1.5x its 24-hour median and 1.5x the hour
before. Fitted Nov 28-Dec 1: a spike starts in 0.5% of thin hours, 1.0% of mid and 1.8% of liquid ones (median size
about 2.3-2.5x), half-lives 9, 7.6 and 3.7 hours; dips are rarer in liquid goods and fade in about 2 hours.

**Graded** (`research/forecast/wager_odds_clock.py`, the wager_odds replay, 35,337 cases, H = 1-2 days; the spike model
refitted per test house on the other four houses with data before Nov 30 07:00 UTC; "out of time" = the 7,141 cases
from that cut on). Brier, base-rate Brier in brackets:

| chance (grade) | daily, legacy band | hourly, legacy band | hourly, v2 band | happened |
|---|---|---|---|---|
| hit (touched), all | said 7.0%, .188 [.175] | said 28.9%, **.166** | said 40.6%, .201 | 22.7% |
| hit (touched), out of time | said 8.7%, **.164** [.161] | said 35.0%, .176 | said 37.1%, .184 | 20.1% |
| fill (limits), out of time | said 31.6%, .295 [.244] | said 64.4%, **.224** | said 78.4%, .275 | 58.0% |
| double, all | said 0.8%, .175 [.146] | said 17.4%, **.142** | said 23.9%, .148 | 17.8% |
| double, out of time | said 1.8%, .146 [.129] | said 18.7%, **.128** | said 20.7%, .132 | 15.2% |

- The hourly clock fixes the **level** of doubles (0.8% said vs 18% happened before) and of limit fills, and its hit
  log loss falls from 1.05 to 0.50 (base rate 0.54). Its hit chances are ranked well (deciles 1.7% -> 2.9% happened up
  to 76% -> 50%) but **too high near the money**: liquid goods at x1.05-1.1 targets, where the forecast band's daily
  noise is wider than the lowest listing's real hourly wobble. Out of time its hit Brier is worse than the daily
  clock's (difference CI [+.005, +.019]); doubles and fills are better on every cut.
- v2's wider band makes every hourly chance higher still: worse than the legacy band on hits, profits and doubles.
- With the wobble inherited from the band, the base rate still ties or beats every model on hits.

**The fitted wobble** (`wagers.hourly_noise: fitted`, default `inherited`): the hourly clock takes the ordinary
wobble's spread from `noise_sd_hour` in the spike model (calm hours' robust sd / 0.777, so that with the t(4) tails it
has the archives' width; thin 0.007, mid 0.043, liquid 0.095) instead of the forecast band. One try, same replay and
causal split (the wobble fitted with the spikes, on the other four houses before the cut). Brier (said):

| chance (grade) | base rate | daily, legacy | daily, v2 (live since Dec 2) | hourly fitted, legacy | hourly fitted, v2 | happened |
|---|---|---|---|---|---|---|
| hit, all | .175 | .188 (7.0%) | .191 (11.1%) | **.156** (27.6%) | .164 (26.6%) | 22.7% |
| hit, out of time | .161 | .164 (8.7%) | .176 (9.4%) | **.145** (25.4%) | .153 (24.4%) | 20.1% |
| limit fill, all | .239 | .346 (26.4%) | .264 (43.1%) | .274 (43.4%) | **.263** (53.2%) | 60.4% |
| limit fill, out of time | .244 | .295 (31.6%) | .260 (42.2%) | .274 (41.3%) | **.257** (53.0%) | 58.0% |
| double, all | .146 | .175 (0.8%) | .164 (4.2%) | **.140** (16.6%) | .142 (16.6%) | 17.8% |
| double, out of time | .129 | .146 (1.8%) | .144 (3.3%) | **.126** (14.8%) | .127 (14.9%) | 15.2% |
| profit, all | .235 | .279 (17.9%) | .291 (23.5%) | **.230** (43.4%) | .251 (41.3%) | 37.5% |
| profit, out of time | **.224** | .258 (20.9%) | .286 (20.6%) | .227 (41.4%) | .247 (38.8%) | 34.0% |

- **Daily clock, v2 band vs legacy band** (Brier difference, 95% CI): hits tie on all origins [-.015, +.008] and are
  worse out of time [+.009, +.015]; profit worse out of time [+.023, +.032]; limit fills better [-.043, -.029]; doubles
  slightly better [-.003, -.001]. Both stay far too low on every chance.
- **Hourly fitted vs daily**: better on every chance and cut (hit, v2 band: [-.028, -.018] out of time; double
  [-.020, -.014]; profit [-.045, -.033]); legacy band likewise. The fitted hourly clock is the first model that beats
  the base rate on hits (BSS about +0.10 out of time with the legacy band, +0.05 with v2) and on doubles. Hit
  reliability, v2 band: deciles 1.2 -> 3.0%, 13 -> 13%, 29 -> 28%, 52 -> 43%, 77 -> 49% (still too high at the top).
- v2's band costs the hourly clock a little on hits, doubles and profits ([+.005, +.011], [+.0005, +.003],
  [+.016, +.025] out of time) and helps limit fills. The case for `sim_clock: hourly` + `hourly_noise: fitted` is
  strong on these 1-2 day cases; past two days it is untested. Owner's decision.
- **Re-run Dec 3, 2026** on the archives to Dec 2 (84,499 cases, 56,138 out of time; same script, same cut, fitted
  wobble): the verdict holds. Out of time, the hourly clock beats the daily one on hits ([-.028, -.009] legacy band,
  [-.037, -.014] v2), doubles and profits, and beats the base rate on hits (BSS +0.09 legacy, +0.06 v2) and doubles
  (+0.04, +0.03). It now says too little on limit fills (48-57% said, 61% happened; BSS -0.09 / -0.04), and v2's band
  still costs it a little on hits and profits ([+.002, +.009], [+.008, +.020]).

## How it was fitted (wowgold.calibrate)

`python -m wowgold.calibrate fit --data <copy of the data branch> --shape shipped --write` made the current file
(keeps the shape, fits only the maps). Without `--shape` it searches the shape too (that's how the held shape was found).

- **Strictly causal replay.** For every day of history, the market view the live system would have had that evening
  is rebuilt from data up to that day only (partial-scan days dropped using only earlier quantities), the live
  forecast is run on it, and the live card code (`wagers.card_from_bet`) produces the chances. A test checks that
  changing the future never changes a past view.
- **Graded like the paper trades.** A case fills when the day's lowest listing is at or under the entry (the
  suggestion day counts: it was on offer), and hits when a later day's lowest listing stands at or above the target.
  Otherwise it's sold at 97% of the last lowest, after the 5% cut.
- **Only fully seen windows.** Auctionator scans don't see every item every day; a day without a price can't show a
  hit, so a case is graded only when every day of its window was a full scan that saw the item. That limits the
  horizons we can check to **1-5 days**.
- **Cases:** 31,967 graded (item, day, entry, target, horizon) cases from the Nov 6-27 scans: entries at today's
  lowest (60%) or a limit 10-20% under the usual lowest (40%), targets +5% to +100%, gear down-sampled.
- **Out of sample by time:** period A = suggestions before Nov 20 (23,667 cases), period B = Nov 20 onward (8,300;
  windows don't overlap). The held shape came from coordinate descent on 7,000 period-A cases. A map is accepted only
  if, fitted on one period, it lowers **both the log loss and the Brier score** of the other period, **in both
  directions**; then it's refitted on all days. (The first version checked log loss only; that let through a hit map
  that made the forward Brier worse, see below. The Brier gate changes nothing else, including the held shape's maps.)

## How honest the chances were: three versions side by side

(a) the Nov 28 shape, no maps; (b) the same shape plus maps fitted on it under the log-loss-only rule; (c) the held
shape plus its maps. Every number is out of sample for the maps: fitted on the other period. **A → B is the forward
direction** (fit before Nov 20, grade after). The held shape was searched on period A, so its B → A row is in sample
for the shape.

| chance | graded on | n | happened | (a) said | (a) Brier | (a) log loss | (b) said | (b) Brier | (b) log loss | (c) said | (c) Brier | (c) log loss |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| hits | B (maps from A) | 8,300 | 12.6% | 11.8% | 0.0925 | 0.3082 | 8.4% | 0.0950 | 0.3066 | 11.4% | 0.0903 | 0.2927 |
| hits | A (maps from B) | 23,667 | 11.0% | 16.1% | 0.0933 | 0.3042 | 16.1% | 0.0876 | 0.2899 | 15.8% | 0.0909 | 0.2952 |
| any profit | B | 8,300 | 13.5% | 15.7% | 0.0967 | 0.2947 | 15.7% | 0.0967 | 0.2947 | 14.7% | 0.0949 | 0.2888 |
| any profit | A | 23,667 | 11.6% | 19.7% | 0.0979 | 0.3074 | 19.7% | 0.0979 | 0.3074 | 18.6% | 0.0953 | 0.2984 |
| fills (limits under market) | B | 3,359 | 40.4% | 27.7% | 0.2581 | 0.7271 | 36.8% | 0.2364 | 0.6636 | 37.5% | 0.2305 | 0.6510 |
| fills | A | 9,446 | 40.5% | 32.3% | 0.2290 | 0.6538 | 43.0% | 0.2201 | 0.6268 | 42.8% | 0.2120 | 0.6086 |
| doubles | B | 8,300 | 4.8% | 0.4% | 0.0471 | 0.2357 | 3.9% | 0.0430 | 0.1626 | 4.1% | 0.0419 | 0.1542 |
| doubles | A | 23,667 | 5.3% | 0.7% | 0.0513 | 0.2483 | 6.3% | 0.0473 | 0.1809 | 5.4% | 0.0468 | 0.1776 |

**What ships: (b) with the Brier gate** = the Nov 28 shape, maps for fills and doubles, no map for hits or profits. It
beats (a) in every cell (hits and profits are (a)'s numbers; fills and doubles are (b)'s). (b)'s hit map lowered the
log loss both ways but made the forward Brier worse (0.0925 → 0.0950): its level flips between periods (intercept
-0.92 fitted on A, -0.40 on B; the slope, about 0.60, was stable), and it would have lifted every long shot (5% →
7%). (c) scores best on the scans, but those are the scans' own noise (above).

Reliability of the hit chance in use (period B, out of sample; said → happened, 90% interval):

| cards said | n | said | happened |
|---|---|---|---|
| 0-5% | 4,598 | 0.8% | 3.3% (2.9-3.8) |
| 5-10% | 683 | 7.3% | 12.0% (10.1-14.2) |
| 10-20% | 817 | 13.4% | 17.5% (15.4-19.8) |
| 20-30% | 919 | 25.6% | 22.0% (19.8-24.3) |
| 30-40% | 780 | 34.3% | 24.9% (22.4-27.5) |
| 40-50% | 205 | 46.5% | 45.9% (40.2-51.6) |
| 50-60% | 176 | 55.7% | 54.5% (48.3-60.6) |
| 60-70% | 86 | 64.7% | 64.0% (55.1-71.9) |
| 70-80% | 31 | 72.8% | 71.0% (56.3-82.3) |

Honest from 40% up; long shots hit more often on the scans than the cards say, and 30-40% cards less. The long-shot gap
is where one noisy scan above a far target counts as a hit, so part of it may not survive API-era grading: one more
reason no hit map ships yet.

## The maps that ship (config/model.yaml)

| chance | map | fitted on one period, scored on the other: log loss, Brier (before → after) | shipped |
|---|---|---|---|
| fills | slope: logit q = 0.49 logit p | A→B 0.727 → 0.664, 0.258 → 0.236; B→A 0.654 → 0.627, 0.229 → 0.220 | yes |
| doubles | Platt: logit q = 1.39 + 0.81 logit p | A→B 0.236 → 0.163, 0.0471 → 0.0430; B→A 0.248 → 0.181, 0.0513 → 0.0473 | yes |
| hits | Platt | A→B 0.308 → 0.307 but Brier 0.0925 → 0.0950; B→A 0.304 → 0.290, 0.0933 → 0.0876 | **no**: forward Brier worse |
| hits | slope | A→B 0.308 → 0.304, Brier unchanged; B→A 0.304 → 0.308 | **no** |
| any profit | Platt / slope | A→B 0.295 → 0.306 / 0.298 | **no** |

What they mean: the model was too sure about fills (the lowest listing bounces more than it thinks, both ways) and far
too timid about doubling (it said 0.4% where 4.8% happened). The held shape's maps (fills Platt 0.18 + 0.57 logit p,
doubles slope 0.60) pass the Brier gate too. Cards keep their raw chances in `model.raw` beside the calibrated ones.

**Maps stop at the graded horizon.** In the graded cases the raw chance of doubling never went past about 10% (3 cases
of 8,300 in period B were above 5%). Applied to a 60-day card, the doubles map turned 46% into 78%, more than that
card's chance of reaching a target only 10% higher. So cards past 5 days keep the model's own chances. Inside 5 days, each map stops lifting past the highest raw chance its fit saw (below).

## Long horizons: what the three versions say (cards of Nov 28, 2026)

Every card over 5 days today, computed under each version on the same market (a copy of the data branch). All are
bought at today's lowest, so each fills for sure (100% under all three); the doubles column shows why maps stop at 5
days. The cards now show these with "odds untested past 5 days"; the version in use shows (a)'s numbers for them.

| card | days | buy ≤ / sell (copper) | hits (a) | (b) | (c) | doubles (a) | (b) | (c) |
|---|---|---|---|---|---|---|---|---|
| Pyrite (Black Market cap) | 60 | 180 / 395 | 44% | 28% | 73% | 48% | 79% | 67% |
| Pristine Scale (Black Market cap) | 60 | 1912 / 4208 | 41% | 26% | 61% | 46% | 78% | 59% |
| Pristine Leather (Black Market cap) | 60 | 211 / 465 | 37% | 25% | 64% | 41% | 75% | 61% |
| Stranglevine (Black Market cap) | 60 | 1474 / 3243 | 27% | 20% | 33% | 30% | 67% | 42% |
| Pitchblende (Black Market cap) | 60 | 1243 / 2735 | 16% | 15% | 18% | 19% | 55% | 30% |
| Bauxite (Black Market cap) | 60 | 452 / 994 | 16% | 14% | 20% | 18% | 55% | 32% |
| Rosecap (Black Market cap) | 60 | 683 / 1503 | 11% | 11% | 10% | 13% | 46% | 23% |
| Pristine Hide (Black Market cap) | 60 | 258 / 568 | 6% | 8% | 4% | 8% | 35% | 15% |
| Runecloth (scout) | 45 | 501 / 700 | 80% | 50% | 81% | 40% | 74% | 44% |
| Fel Leather (scout) | 45 | 815 / 1300 | 72% | 43% | 74% | 44% | 77% | 49% |
| Small Egg (scout) | 25 | 194 / 450 | 88% | 59% | 88% | 92% | 97% | 82% |
| Dense Stone (scout) | 22 | 285 / 420 | 58% | 35% | 52% | 19% | 56% | 28% |
| Small Egg (event) | 20 | 194 / 624 | 15% | 14% | 16% | 33% | 69% | 40% |
| Icecap (event) | 14 | 1270 / 2205 | 25% | 19% | 25% | 14% | 48% | 24% |
| Torn Bear Pelt (scout) | 14 | 110 / 260 | 53% | 32% | 57% | 55% | 83% | 56% |
| Vibrant Plume (scout) | 14 | 840 / 1200 | 54% | 33% | 50% | 20% | 56% | 27% |
| Savory Turtle Stew (event) | 11 | 2099 / 3389 | 84% | 55% | 87% | 47% | 78% | 51% |
| Thorium Shells (event) | 11 | 47 / 82 | 71% | 43% | 65% | 34% | 70% | 36% |

Past 5 days the versions disagree by up to 30 points, and nothing graded says which is right: the held shape lifts the
Black Market long shots (Pyrite 44% → 73%), (b)'s hit map cuts the favorites (Small Egg 88% → 59%).

## What the data can't tell yet

- **Scan era vs API era.** All of this is graded on Auctionator scans (Nov 6-27). Scans measure the lowest listing once
  or twice a day, with measurement noise: the same items' lowest listing in the Nov 27 scan and the first API
  snapshot hours later differ by about 12.5% (robust sd), while true 3-hour moves in the API data are about 9%; day to
  day, scan lowest listings move about 20% (robust sd) with a strong bounce-back (lag-1 autocorrelation -0.38). Roughly
  a third of the scan-era day-to-day variance looks like measurement. The held shape's noise cap (0.4) and fat tails (df 3)
  partly fit that measurement noise, which is why it's held. Hourly API grading has less noise per look but 24 looks a
  day, so fills and touches may come out higher or lower than the scan-era maps assume: the live odds check will say.
- **Horizons over 5 days are extrapolated.** Gaps in the scans leave no fully seen window longer than 5 days, so the
  11-60 day cards (scouts, events, Black Market cap wagers) rest on the model's structure, not on graded evidence.
  They carry `"untested": true` and `"graded_horizon": 5`, and the dashboard, the Quest Log and Nixxle say "odds
  untested past 5 days". The API era grades them as paper trades come due (`graded_horizon_days` goes up with it).
- **Maps inside the graded range.** Each map is trusted only up to the highest raw chance its fit saw (99.9th
  percentile, `calibrate.cap_knots`): past it, it lifts no more than at that edge. For doubles the edge is 8% raw
  (→ 37%), so a 4-day card's raw 26% shows 37%, not the 64% an uncapped map gave. Still a guess above 8%.
- **Market regimes.** Two periods of a week each. Any one week's cards can be off by several points together because
  items move with the market; the War Chest's joint risk already simulates shared market moves for that reason.
- **Events.** The replay runs without event priors (the noise model is what's being fitted); event cards' chances
  also depend on how right the priors are, which the forecast scorecard and research updates judge.

## Keeping it honest

- The live odds check (`wagers.odds_check`) grades every card on its paper trade's date, one vote per idea and
  week, only the cards of the simulation in use (Dec 6, below), and tests calibration with a z-score once there are
  50 votes over 4 weeks; it calls the cards off only when the days agree.
- `calibrate.find_refit` turns such a drift (|z| > 2 on enough votes, and the day-by-day range on the same side of
  zero) into a research finding: the owner decides whether to refit, and the refit reruns this whole procedure on the
  newest history (API era included) and replaces `config/model.yaml`.

## 2026-11-28 (later): a simulated buy pays the listing it takes
`wagers.simulate` now books a filled buy at the listing it would take: today's lowest when that is already at or
under the entry, else the simulated lowest on the day the price comes down to the entry (never above the entry).
That matches how paper trades are booked since the same night. Profit, its spread, the chance of any profit and the
bad week change; the fill and hit chances don't. Doubles and halves stay relative to the entry, as calibrated, so
the maps in `config/model.yaml` still apply. A card whose limit sits above today's lowest at or under the merchant
floor (Vibrant Plume, Torn Bear Pelt on Nov 28) now shows its truth: nearly no way to lose.

## 2026-11-29: the paper record's second rules (what a trade could really buy and sell)
The first ten results on the training dummy were ten hits, +97% on average. Under the first rules a trade bought
its whole size at the single lowest listing, and "hit" when the lowest listing stood at the target for an hour in
which at least one unit sold: 377 Firefin Snapper counted as sold at 44c in an hour in which a handful sold.

`betting.paper_evaluate`, rules 2 (`PAPER_RULES`):
- **Buying.** A buy takes only what was listed within 10% of the lowest listing and at or under its limit
  (`book_fill`, from the hourly rows' `d10` and `cost10`), at that layer's price. The record keeps `filled_qty`.
  Asked for 264 Peacebloom with 15 on offer, it holds 15.
- **The price got there** (`touched`): the lowest listing stood at or above the target at the start and the end of an
  hour in which units sold. This is the claim a card's chance makes, and the odds check grades it, under both rules.
- **A hit** needs the units that sold in such hours to cover what the trade bought (`sold_at_target`). A listing at
  the target is the cheapest on the house in those hours, so those sales would have been ours first.
- **A partial sale** counts at the target; the rest closes at 97% of the lowest listing around the date, after the
  cut. An open trade is marked the same way.
- **The cut-over.** The hourly history is read fresh on every run, so every trade not yet settled is judged by rules
  2 for its whole life. The ten results settled before Nov 29 stay in `learn/paper_closed/` as scored, carry no
  `rules` stamp, and are **set aside**: they are not in the hit rates, averages or votes (a source's votes decide its
  stake when the War Chest opens). Rescored for information, eight of the ten would still be hits; the Firefin
  Snapper would not (8 of 377 sold at the target) and 264 Raw Mithril Head Trout would still be open (14 sold).
- **Still soft:** "units sold" is the conservative hourly estimate, which counts a whole listing gone from the bottom
  of the book as sold. Splitting it into certain and probable is the next step. The simulation behind a card's chance
  still knows nothing about size: it claims the price, and the screens now say which claim is which.

## 2026-11-29: certain sales (`sold_sure`)
The hourly sales estimate is a range. Inside its lower bound, `sold_sure` now counts the part no cancel can explain:
units taken from a commodity listing that is still there. The rest of `sold_lo` is whole listings that left the
bottom of the book with time left: sold, or cancelled by their seller (the shells' "19,474 sold in an hour" was one
wall leaving). Gear is one per auction, so nothing about a gear sale is ever certain.
- The hourly and daily rows keep the column from Nov 29; older rows say unknown, never zero.
- A paper trade's row keeps `sure_at_target` beside `sold_at_target`, and the record counts the hits that stand on
  certain sales alone. A hit still needs only `sold_lo` to cover its size: how much weight the uncertain part deserves
  is a question for data, not a guess.
- `wowgold sales-check` reads a market day's two raw snapshots and reports what an estimate rests on: the certain
  share, the whole listings by size, and those whose exact quantity came back the same hour at another price (a
  cancel and repost, the most likely overcount). The first pair is the market day that starts Nov 29, 10:00 UTC.

## 2026-12-06: a result counts on its date
A paper trade's hit is known the hour the price gets there, its miss only at its date. Counted as they settled, the
trades younger than their date showed only their winners: on Dec 6 the event cards read "34 closed, 100% hit, +64%"
with not one at its date, the swing cards 66% hit where those at their date had 53%, and the odds check "said 32%, 70%
happened" on 156 cards where the 90 at their date said 11% and 48% happened. Those numbers size a source's stake
(`wagers.source_weight` had event and swing both at its 2x cap), a card's trust and two research findings.
- **On its date.** `betting.paper_evaluate` marks every trade `matured` (its date has passed, worked out on every
  run, frozen results too). The record (`closed`, hit rate, returns, votes) counts filled trades at their date; a hit
  before it is an `early_hit` and counts on its date. A trade stays in the record until 60 days after its date (60
  days after its opening dropped a 60-day card the moment it would have counted). Same data after: swing 88 at their
  date, 53% hit, +60%; event, scout and slow-trend none yet (34, 4 and 1 early hits); event's weight 2x to 0.5x.
- **One simulation at a time.** Odds rows carry the `clock` that made the chance; older rows are told apart by the
  moment the setting changed (the commit of 2026-12-02 09:01:43 UTC). Swing cards said 8 to 20% per opening day on the
  daily clock, 44 to 64% on the hourly one, so a blend graded one model by the other's cards. The verdict counts the
  clock in use; the other is shown apart (`earlier_model`). Dec 6: 3 hourly cards at their date (83 to come, 26 of
  them already at the target); the daily clock's 87 said 12% and 49% happened.
- **Day by day.** One day's cards share its market (research/AGENDA.md, rule 7). Per opening date the gap is
  happened minus said over its votes; from 5 dates on, a 90% t-interval of the gaps (`research_stats.day_cluster_ci`).
  "Too optimistic" or "too cautious" needs |z| > 2 and that interval on the same side of zero; otherwise "honest so
  far" (|z| <= 2) or "too early". `calibrate.find_refit` uses the same gate.
- **Changed terms are a new claim.** One idea (kind and item) is one trade while it runs, unless a repeat's target is
  more than 25% above or below the target of every trade still running on it: then it is logged as a new trade under
  its day's id. The Black Market cap trades of Nov 28 aim at 3g to 30g by Jan 27; the cards now aim at about 2.2 times
  the price. A repeat whose card was already shown that day waits for the next day's id, so it is graded against its
  own card's chance.

## Forecast v2 (`forecast.model: v2`; off until the owner switches it)
Dec 2, 2026. The legacy forecast (`forecast.model: legacy`, the default) starts every horizon from the 12-hour median
and draws its band from the item's daily volatility. In the walk-forward backtest (`wowgold.backtest`, the hourly
archives of the five development houses 111 113 116 117 120, origins every 6 hours on market days Nov 28-30) it lost
to "the price stays at the last snapshot" at +6 h and +12 h, tied it at +1 d, and its 10-90% band held 53-67% of
outcomes instead of 80%. v2 (`src/wowgold/levelmodel.py`) replaces only the level and the band; events, drift and the
cost push are added on top exactly as before.

- **Level.** The last price relaxes toward the 48-hour median, at a speed fitted at every run from the house's own
  last week of hourly prices: per liquidity bucket (share of the last 24 hours with a sale) and per sign (spikes fade
  within a day, dips on thin items stay). Beyond the fitted lags (48 h) the gap keeps fading at a one-day pace, and from
  2 to 3 days on the level moves halfway to the 7-day median (the drift study: a multi-day median beats both the last
  price and the drift at 3-14 days). With under a day of history: the last price up to 12 hours, the 48-hour median
  beyond.
- **Band.** The 10th and 90th percentiles of the same model's own past misses, per horizon x liquidity (sales a day)
  x the item's recent hour-to-hour volatility, each cell shrunk toward the horizon's pooled percentiles; between
  fitted horizons interpolated, beyond them grown as a fitted power of time (at most the square root). The event part
  is added in quadrature and counts only the change of the effect from now to the target (sd x |effect(t) - effect(now)|):
  the part already in today's price has been seen. `band_scale` widens only that event part. Items without hourly
  prices (Auctionator scan rows) keep the legacy level and band.
- **Events in the level** (red team of Dec 2). The level model is fitted on event-adjusted prices (log price minus the
  calendar effect item_effect gives at each hour) and the effect at the target is added back whole. Fitted on raw
  prices it read a run-up already in the price as a spike over the 48-hour median and faded it, then blended it away
  toward the 7-day median: on a synthetic raid run-up it forecast 1.10 x the last price at the peak where the truth was
  1.22 (legacy 1.16); adjusted it is within 5% (`tests/test_forecast_v2_fixes.py`). The cross-house gap stays on raw
  prices (every house has the same calendar). The event's sd counts the largest change of the effect on the way from
  now to the target, not the change to the target, so points after a peak are not more certain than the peak.
- **What consumers read.** v2's points (the scored forecast, the item chart, the wager paths) carry the level model's
  move. Its summary keeps legacy's meaning: `level` is the 12-hour median, and the best point is chosen and priced on
  events + drift + cost push only, among the +Nd points up to 2 days (the horizons the backtest scores) and the event
  peaks. The level model's own move to that point is reported apart (`best_reversion_part`, log; `best_model_median`;
  the last price `level_last`). Otherwise a dip the model expects to recover became a "+10% by +30 d" opportunity with
  no event behind it (house 111 at its last snapshot: 184 items, legacy 7; 151 best points at +30 d) in the bets, the
  plan's holds, the farming notes and the addon's forecasts (|return| >= 5%: 796 items, legacy 405). After the change:
  7, 0 and 401.
- **Floors.** A band side is at least half the horizon's pooled 10/90 quantile (a cell of flat-priced items had zero
  width), at least one copper, and the 10th percentile is at least one copper (1-2c items rounded it to 0).
- **Cross-house offset** (`forecast.cross_house: offset`, v2 only, default off): the item's 24-hour median minus the
  other houses' median of theirs, minus its usual gap, fitted by least absolute deviations on v2's misses. The live
  pipeline has hourly rows of the tracked items for 114 and 117 only, so the daily-only houses enter with their market
  day's average, known at the day's close (up to a day old). The full version needs the collector to write the tracked
  items' hourly rows for all seven houses to the data branch (about 1 MB a day gzipped).

Backtest, tracked items (the live forecast's set), +-1 h target window; miss = median |log error|, skill vs the last
price on the same rows, CRPS from the 10/50/90 pinball losses (lower is better):

| h | forecaster | miss % | MAE | skill | coverage 10-90 | CRPS |
|---|---|---|---|---|---|---|
| 6 h | legacy | 10.9 | 0.230 | -0.60 | 0.67 | 0.186 |
| 6 h | last price | 6.7 | 0.184 | | 0.81 | 0.150 |
| 6 h | **v2** | 6.7 | 0.170 | -0.005 | 0.82 | **0.135** |
| 12 h | legacy | 15.0 | 0.282 | -0.15 | 0.61 | 0.225 |
| 12 h | last price | 13.0 | 0.267 | | 0.81 | 0.207 |
| 12 h | **v2** | 11.5 | 0.235 | 0.11 | 0.82 | **0.178** |
| 1 d | legacy | 20.1 | 0.335 | -0.004 | 0.55 | 0.266 |
| 1 d | 24 h median | 20.0 | 0.330 | 0.004 | 0.81 | 0.242 |
| 1 d | **v2** | 16.7 | 0.296 | 0.15 | 0.83 | **0.216** |
| 2 d | legacy | 21.8 | 0.362 | 0.12 | 0.53 | 0.292 |
| 2 d | 24 h median | 20.8 | 0.351 | 0.15 | 0.88 | 0.263 |
| 2 d | **v2** | 19.7 | 0.340 | 0.19 | 0.89 | **0.258** |

- Against legacy (two-way bootstrap over origin days and items, 95%): skill +0.37 / +0.22 / +0.16 / +0.09 at
  6 h / 12 h / 1 d / 2 d, CRPS -0.051 / -0.047 / -0.051 / -0.034; every interval excludes 0. Against the last price:
  a tie on the median miss at 6 h (-0.005, [-0.14, +0.03]) and better MAE and CRPS there; skill +0.11 / +0.15 / +0.19
  at 12 h-2 d, intervals above 0. It matches or beats the research variants it was built from (level, the calibrated
  bands, the cross-house blend): CRPS lower at 6 h-1 d, intervals below 0 except against the cross-house blend at
  1 d (-0.005, [-0.011, +0.001]); a tie with all of them at 2 d.
- Coverage per liquidity bucket at 6 h / 12 h / 1 d: under 1 sale a day 0.81 / 0.80 / 0.77, 1-10 0.82 / 0.82 / 0.81,
  10-50 0.80 / 0.79 / 0.81, 50+ 0.82 / 0.82 / 0.85. At 2 d 0.74-0.93: no 2-day miss had matured at those origins, so
  the band is grown from the longest lag that had.
- Items with at least 3 sales in the first day (`--min-sold 3`): the same order; v2 skill vs the last price +0.01 /
  0.13 / 0.18 / 0.19, coverage 0.82 / 0.82 / 0.83 / 0.90.
- The cross-house offset adds next to nothing here (1 d miss 16.7 -> 16.6, MAE -0.0002): its usual gap needs 36 hours
  of history, so it acted on the last origins only. With the raw gap standing in until then it hurt at 12 h-1 d (miss
  17.7), so v2 waits for the usual gap. The other houses' daily rows did as well as their hourly rows.
- Per house and per day the pooled tie at 6 h is wins on the big houses and losses on the small ones: skill vs the last
  price +0.05 / +0.05 on 111 / 113, -0.09 / -0.11 / -0.12 on 116 / 117 / 120 (`--min-sold 3`: -0.07 to -0.38 on every
  house), and -0.15 on the origin day Nov 28. At 6 h on small houses the last price is as good or better. From 12 h on
  v2 beats it on every house and every origin day.
- +2 d is essentially one origin day: 4,368 of its 5,047 rows start on Nov 28 (679 on Nov 29). With 2-3 origin days the
  bootstrap's day dimension has 3 or 10 possible draws, so its interval is about the range of the per-day results,
  not a 95% interval. Nothing here scores the 3-day blend or the band past the last fitted lag: say nothing past 2 d.
- After the red team's fixes (event-adjusted level, path event sd, floors, the holdout out of the references) the dev
  numbers moved by at most 0.1 point of miss and 0.002 of coverage (the events' effects changed by about 1% over these
  days): tracked items v2 6.7 / 11.5 / 16.7 / 19.8 % miss, coverage 0.82 / 0.82 / 0.83 / 0.89.
- Only three origin market days (two at +2 d), no +3 d target yet, and the structure was chosen on the same five houses.
  The holdout houses (114, 124) are scored once, separately (`--exam`); a dev run reads neither as a cross-house
  reference (`--holdout`, default 114 124; before Dec 2 they were references in engine_v2_x). The 3-day blend toward the 7-day median rests on the
  Auctionator-scan study, not on this backtest.
- Cost: about 4 seconds a run on 1,100 items x 21 days of hourly rows (legacy: 0.7 s); the fit is reported in the
  run's health as `forecast_v2`.

**The weekly re-run and the forward test** (Dec 2, 2026; `research/forecast/weekly.py`, workflow
`forecast-backtest`). The backtest above re-runs every week on the archive releases as they grow, so +3, +5 and +7 d
get targets as soon as the data allows (`research/forecast/weekly/<date>.md`, one line per run in `LOG.md`). Each
origin sees the hourly history the live run loads (21 days); when a month of archives would not fit the runner's
memory, a fixed random sample of tracked items per house keeps the scored rows under 5 million. The frozen v2
(commit a1ec8319, `research/forecast/frozen.json`) is scored forward on houses 114 and 124 for the market days after
Dec 2 only, with its own commit's code and config, each (house, day, horizon) once (`weekly/forward.json`): a later
day is held out by nature, so this is the honest test of the switch, where the exam above had three days.
### Forecast v2.1: v2's own switches (`forecast.v2`, Dec 2, 2026; every default is v2 as switched on)
Three known weaknesses of v2, each tried behind its own switch (`levelmodel.DEFAULT_OPTS`; the defaults reproduce
v2's output exactly, `tests/test_forecast_v21.py` against `tests/data/forecast_v2_golden.json`, written by v2 before
the switches existed). Backtest variants: `research/forecast/variants/v21.py`. Dev houses 111 113 116 117 120 only,
tracked items, +-1 h window, two-way bootstrap against v2 on the same rows (95%).

- **`band_growth: tail`** (recommended). Past the longest lag whose misses have matured, v2 grew its band as
  (k/k_max)^beta with beta the slope of log width over every fitted lag, capped at 0.5. Widths grow fastest in the first
  hours, so that slope sits at the cap at every origin (0.42-0.66 uncapped at the last dev origin), while the slope
  over the lags past 24 h is 0.14-0.30 (111 0.14, 113 0.15, 116 0.20, 117 0.17, 120 0.30). "tail" takes the slope over
  the lags from half the longest one, at most 0.25; when only one fitted lag is that long (no slope to fit) beta is the
  cap, 0.25. Below the first fitted lag (sub-hour horizons only) the band keeps the legacy beta. At +2 d (where the backtest's origins had 12-30 h of matured lags)
  coverage 0.891 -> 0.821 (target 0.80; Nov 28 origins 0.894 -> 0.818, Nov 29 0.870 -> 0.844), width 1.58 -> 1.12,
  CRPS -0.0085 [-0.0102, -0.0026]; +1 d 0.829 -> 0.818, CRPS -0.0003 [-0.0018, 0]; 6-12 h unchanged (fitted lags).
  `--min-sold 3`: +2 d 0.899 -> 0.833, CRPS -0.0105 [-0.0125, -0.0021]. ±3 h window: 0.893 -> 0.827, CRPS -0.0091.
  The medians do not move. Live (four-plus days of history) +2 d is a fitted lag, so what this changes there is +3 d
  to +30 d: grown as t^0.15-0.25 instead of t^0.5 (a 30-day band from a 7-day lag: x1.3-1.4 instead of x2.1).
  Nothing scores past 2 d yet, and the cap 0.25 was chosen after seeing the early-origin runs (the tail slopes above
  are its causal support).
- **`short_shrink: on`** (mixed; not recommended yet). At 6 h v2 lost to the last price on the small houses by the
  median miss (skill -0.09 / -0.11 / -0.12 on 116 / 117 / 120) while beating it there on MAE (+3-5%) and CRPS: many
  thin-market prices do not move in 6 hours and the last price hits them exactly. "on" fits, per house and per lag
  up to 12 h, the share of the way from v2's median to the last price that minimises the median miss on the house's
  own past pairs (0..1; it falls to 0 at 24 h). Fitted on the summed error instead (the tau fit's loss) it chose ~0 and
  changed nothing (MAE -0.0001). On the median: 6 h skill vs the last price -0.002 -> +0.044 (vs v2 +0.046
  [+0.024, +0.081]); 116 / 117 / 120 -0.00 / +0.01 / +0.00; but MAE +0.0026 [-0.0012, +0.0053] and CRPS +0.0038
  [+0.0009, +0.0065] (worse); 12 h a wash. It buys the scorecard's number with a worse distribution.
- **`liquidity: sold_sure | mix`** (rejected for now). Liquidity buckets from the certain-sale count (or the geometric
  mean of it and `sold_lo`) where 12 of the last 24 hours have it, else `sold_lo`. CRPS worse at 6 h-1 d (+0.0013 /
  +0.0024 / +0.0032, intervals at or above 0), the median miss a hair better at 12 h (+0.009 [0, +0.018]); `mix` the
  same to three decimals. `sold_sure` exists from Nov 29 only, so the early origins fell back to `sold_lo`, and per
  good `sold_lo` is about 2.3-3x `sold_sure`: a scale difference, so the buckets barely move. Worth a re-run with a
  week of certain counts.
- **Scorer window.** With the live scorer's ±3 h target window v2's ranking holds: skill vs the last price -0.017
  [-0.097, +0.019] / +0.103 / +0.167 / +0.190 at 6 h / 12 h / 1 d / 2 d, CRPS lower at every horizon (intervals below 0).

**Forecast v2 in the shadow** (`forecast.shadow`, Dec 2, 2026; default `v2`). The backtest above rests on three
origin days, so the switch waits for live scores. While `forecast.model` is `legacy`, every run also runs v2 on the
same inputs (same view, hourly rows, calendar, drift, cost push and cross-house setting). Its points are only logged
(`learn/forecasts_v2/`, once per market day, the same items and +Nd horizons as the live log) and scored with the
live scorer (`learn/scores_v2/`, its own `state/scored_until_v2.json`); nothing the owner sees or acts on reads them.
A failure in v2 is recorded in the run's health (`forecast_shadow.error`) and never stops the run. The dashboard's
"How good are the forecasts?" card adds a "v2 (shadow)" table: per horizon, on paired rows only (the same item,
label and market day of the forecast, both scored), each model's median miss and 10-90% coverage and the shadow's
skill over the live model (1 - v2 median |log error| / legacy's; above 0 v2 missed by less). Cost: one more forecast
pass, about 8 s a run on the real store (82,000 points). **How the owner switches:** after a week of paired +1d rows
(7 market days), if v2's skill is above 0 and its coverage nearer 80%, set `forecast.model: v2` in
`config/settings.yaml` (a research update or a hand edit logged in `research/decisions.jsonl`). With `model: v2` the
shadow stops by itself; `forecast.shadow: off` stops it any time.

**Any engine in the shadow** (Dec 14, 2026; off until the owner sets it). `forecast.shadow` may name `legacy`, `v2`
or `v3`; a shadow naming the live engine runs nothing, so the setting as it stands (`v2` beside a live `v2`) changes
no byte of a run. `forecast.shadow: v3` runs forecast v3 (research/studies/2026-12-14-forecast-v3-race.md) beside the
live v2: it takes the live call's v2 points and replaces their bands (about 1 s a run on the real store), logs to
`learn/forecasts_v3/` with its own columns and scores into `learn/scores_v3/`. Its calibration is fitted at each run
on its own scored rows of the last 10 days (`forecast_v3.resolved_from_scores` + `fit_calibration`); before any has
resolved it uses its prior band, as in the race. `forecast.shadow: legacy` keeps a legacy shadow beside v2 (the
calibration audit's proposal). `wowgold forecast shadow-report [--model v3] [--days 28] [--json]` prints live
against shadow on paired rows by horizon: each model's weighted interval score and their ratio (below 1: the shadow
is better), each one's 10-90 coverage, with 90% ranges from resampling whole forecast days.

**The legacy volatility.** The Dec 2 audit moved `vol_daily` to closed market days (house 114: median 0.158 -> 0.121).
A volatility needs three closed market days, so in the backtest it never existed and every legacy band fell back to
0.08: coverage 0.45 / 0.44 / 0.44 / 0.52 instead of 0.67 / 0.61 / 0.55 / 0.53 with the old one, CRPS +0.018 / +0.019 /
+0.016 / +0.002 worse (`--min-sold 3`: the same). Once it exists it is lower, which narrows bands that already held too
few outcomes. So the legacy forecast keeps the old volatility (`vol_daily_legacy`: UTC days, the open day included);
the market-day `vol_daily` serves everything else, and v2 does not use it for items with hourly prices. This is on
purpose and keeps the legacy output equal to main's: `tests/test_forecast_v2_fixes.py` compares legacy on the view as
the pipeline builds it (both volatility columns) with main's output on the same market (`main_pipeline_view` in
`tests/data/forecast_legacy_golden.json`, written by main's code).
