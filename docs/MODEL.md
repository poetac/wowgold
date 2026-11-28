# How the wager odds are made, and how honest they have been

Every wager card shows chances: that the price comes down to your entry (**fills**), that it then reaches the target
(**hits**; the card's headline chance is both together), of **any profit**, of the price **doubling** your entry at
some point, and of it **halving**. This page says where those numbers come from and how they scored against what
actually happened.

## The model (wagers.simulate, forecast.forecast_items)

- Prices are **lowest listings**: what you pay, and what you have to undercut to sell. The card starts from the usual
  lowest listing (a robust median, so one stray cheap auction doesn't move it) and follows the forecast's median path,
  scaled into lowest-listing terms.
- Around that path, 2,000 simulated weeks: a random walk (the part of the spread that grows with time), a passing
  deviation from today's lowest that fades each day, and daily noise. Shocks are fat-tailed (Student t).
- A limit under the market fills only on simulated days when the lowest listing comes down to it. A week that never
  fills makes and loses nothing.
- The shape of all this has six numbers, fitted on our history and kept in `config/model.yaml`:

| parameter | shipped Nov 28 | fitted | what it is |
|---|---|---|---|
| df | 4 | **3** | fat tails: lower = jumps more common |
| phi | 0.5 | 0.5 | share of a passing dip/spike left after a day |
| transient | 0.75 | 0.75 | passing noise as a share of the forecast's non-growing spread |
| max_daily_noise | 0.25 | **0.4** | cap on a day's passing noise (log) |
| band_scale | 1.35 | 1.35 | forecast band widening |
| vol_shrink | 0.5 | **0.75** | how much an item's own volatility is trusted vs the market's typical one |

- Then a **calibration map** per chance, only where one held up across time (below).

## How it was fitted (wowgold.calibrate, `python -m wowgold.calibrate fit --data <copy of the data branch>`)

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
- **Cases:** 31,999 (item, day, entry, target, horizon) cases from the Nov 6-27 scans: entries at today's lowest
  (60%) or a limit 10-20% under the usual lowest (40%), targets +5% to +100%, gear down-sampled (wagers are about
  trade goods and consumables).
- **Out of sample by time:** fitted on suggestions before Nov 20 (23,667 cases), scored on Nov 20 onward (8,300;
  windows don't overlap). The shape parameters came from coordinate descent on 7,000 training cases (log loss of
  hits and profits, plus fills for limits); maps were accepted only if, fitted on one period, they improved the other
  period's log loss **in both directions**.

## How honest the chances were (test period, Nov 20-27, out of sample)

| chance | cards said | happened | Brier, shipped → fitted (+map) | log loss, shipped → fitted (+map) | base rate Brier |
|---|---|---|---|---|---|
| hits (fill and target) | 11.4% | 12.6% | 0.0925 → **0.0903** | 0.309 → **0.293** | 0.110 |
| any profit | 14.7% | 13.5% | 0.0968 → **0.0949** | 0.295 → **0.289** | 0.117 |
| fills (limits under market) | 38.3% (map) | 40.4% | 0.258 → 0.255 → **0.230** | 0.728 → 0.729 → **0.649** | 0.241 |
| doubles at some point | 4.0% (map) | 4.8% | 0.0471 → 0.0455 → **0.0420** | 0.234 → 0.193 → **0.154** | 0.046 |

The headline chance (hits) beats always saying the average rate by about 18% (Brier 0.090 vs 0.110).

Reliability of the hit chance, test period, fitted model (said → happened, 90% interval):

| cards said | n | said | happened |
|---|---|---|---|
| 0-5% | 4,610 | 0.8% | 2.5% (2.2-2.9) |
| 5-10% | 758 | 7.4% | 13.6% (11.7-15.8) |
| 10-20% | 968 | 15.0% | 18.8% (16.8-21.0) |
| 20-30% | 680 | 24.8% | 20.4% (18.0-23.1) |
| 30-40% | 815 | 34.6% | 30.4% (27.8-33.1) |
| 40-50% | 167 | 44.2% | 46.1% (39.9-52.5) |
| 50-60% | 147 | 53.9% | 53.1% (46.3-59.7) |
| 60-70% | 101 | 63.8% | 58.4% (50.2-66.2) |
| 70-80% | 45 | 74.3% | 77.8% (66.2-86.2) |

The fitted model is fairly honest from 20% up; small chances are still a little low (a 1-in-10 card happens about
1 time in 7). No map for hits held up across time, so none is applied (see below).

## The maps that ship (config/model.yaml)

| chance | map | fitted on one period, log loss on the other (before → after) | shipped |
|---|---|---|---|
| fills | Platt: logit q = 0.18 + 0.57 logit p | A→B 0.729 → 0.651; B→A 0.648 → 0.609 | yes |
| doubles | slope: logit q = 0.60 logit p | A→B 0.193 → 0.154; B→A 0.216 → 0.178 | yes |
| hits | Platt / slope | A→B 0.293 → 0.297 / 0.290; B→A 0.295 → 0.287 / 0.298 | **no**: doesn't hold both ways |
| any profit | Platt / slope | A→B 0.289 → 0.302 / 0.293; B→A 0.298 → 0.293 / 0.294 | **no** |

What they mean: the model was too sure about fills (it said 15% where 40% filled, and 65% where 44% filled: the
lowest listing bounces more than it thinks, both ways), and far too timid about doubling (it said 0.4% where 4.8%
happened). For hits and profits, the miscalibration changed sign between the two periods (cards said 16% vs 11% in
Nov 14-19, then 11% vs 13% in Nov 20-27): that's the whole market moving together, which a fixed map can't fix.

Cards keep their raw chances in `model.raw` beside the calibrated ones.

## What the data can't tell yet

- **Scan era vs API era.** All of this is graded on Auctionator scans (Nov 6-27). Scans measure the lowest listing once
  or twice a day, with measurement noise: the same items' lowest listing in the Nov 27 scan and the first API
  snapshot hours later differ by about 12.5% (robust sd), while true 3-hour moves in the API data are about 9%; day to
  day, scan lowest listings move about 20% (robust sd) with a strong bounce-back (lag-1 autocorrelation -0.38). Roughly
  a third of the scan-era day-to-day variance looks like measurement. The fitted noise cap (0.4) and fat tails (df 3)
  partly fit that measurement noise: in the API era the volatility inputs will be lower and the cap will rarely bind,
  but fills and touches graded on hourly API data may come out lower than the scan-era maps assume.
- **Horizons over 5 days are extrapolated.** Gaps in the scans leave no fully seen window longer than 5 days, so the
  30-60 day long shots (Black Market cap wagers) rest on the model's structure, not on graded evidence. Treat their
  chances as optimistic until the API era grades them.
- **Market regimes.** Two periods of a week each. Any one week's cards can be off by several points together because
  items move with the market; the War Chest's joint risk already simulates shared market moves for that reason.
- **Events.** The replay runs without event priors (the noise model is what's being fitted); event cards' chances
  also depend on how right the priors are, which the forecast scorecard and research updates judge.

## Keeping it honest

- The live odds check (`wagers.odds_check`) grades every card when its paper trade is due, one vote per idea and
  week, and tests calibration with a z-score once there are 50 votes over 4 weeks.
- `calibrate.find_refit` turns a drift (|z| > 2 on enough votes) into a research finding: the owner decides whether
  to refit, and the refit reruns this whole procedure on the newest history (API era included) and replaces
  `config/model.yaml`.
