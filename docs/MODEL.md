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
- Not yet a case for switching: the base rate still ties or beats every model on hits. The next step is fitting the
  hourly deviation's spread from the archives instead of the forecast band. Owner's decision either way.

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

- The live odds check (`wagers.odds_check`) grades every card when its paper trade is due, one vote per idea and
  week, and tests calibration with a z-score once there are 50 votes over 4 weeks.
- `calibrate.find_refit` turns a drift (|z| > 2 on enough votes) into a research finding: the owner decides whether
  to refit, and the refit reruns this whole procedure on the newest history (API era included) and replaces
  `config/model.yaml`.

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
