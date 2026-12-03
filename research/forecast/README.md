# Forecast research

How good the price forecast is, measured by a causal replay; method and numbers on public data only.

- `backtest.py`: the walk-forward backtest (`wowgold.backtest`). Origins every 6 hours; each forecaster sees only rows
  up to its origin; scored against the median `mkt` within an hour of the target. Development houses 111 113 116 117
  120; houses 114 and 124 are held out and scored once per frozen model with `--exam`.
- `variants/`: the candidates of Dec 2, 2026 (`level`, `bands`, `crosshouse`, `panel`). What survived went into
  `forecast.model: v2` (`src/wowgold/levelmodel.py`, docs/MODEL.md "Forecast v2").
- `longer_horizons.py`: drift and event effects at 3, 7 and 14 days on house 114's Auctionator scans of Nov 6-27
  (in-sample period: the priors were written while those weeks were watched).
- `wager_odds.py`: the wager cards' chances replayed and graded on the hourly archives (development houses).
- `exam-2026-12-02.md`: the single held-out run of v2 as frozen at commit a1ec8319 (houses 114 and 124, tracked
  items, market days Nov 28-30).
- `weekly.py`: the backtest re-run every week on the archive releases (workflow `forecast-backtest`). Dev mode: houses
  111 113 116 117 120, engine / engine_v2 / engine_v2_x / naive_last / naive_med24 at +0.25 to +7 days (a horizon
  only from origins whose target the data has reached), each origin seeing the live run's 21 days of history; writes
  `weekly/<date>.md|json` and a line in `weekly/LOG.md`. `--forward`: houses 114 and 124 on the market days AFTER each
  frozen model's freeze date (`frozen.json`: name, commit, date), with the code and config of its freeze commit;
  every (model, house, day, horizon) scored once, when all the day's origins have their targets, and kept in
  `weekly/forward.json` (per-day sums, so every forward day so far pools exactly). The exam stays a separate run.
  On a bigger machine (the owner's Windows PC, Dec 3, 2026): `--step-h 1` takes an origin every hour instead of every
  6 (dev mode only; the forward test keeps 6), `--processes 5 --reps 4000 --row-budget 60000000` walks the five houses
  at once with every tracked item, and `WOWGOLD_BOOT_DEVICE=cuda` (with PyTorch and a CUDA GPU) runs the bootstrap's
  weighted sums on the GPU: the same draws in the same order, the same intervals as numpy, 13-26 times faster at
  300-800 thousand rows. Without that variable, or without torch, nothing changes.

## Dec 2, 2026: what was found
- **The legacy forecast is the 12-hour median with a band.** Events and drift move it by under 1% at these horizons.
  It loses to "the last price" at 6 and 12 hours and ties it at a day. Its 10-90% band held 53-67% of outcomes:
  with under three days of history every item's volatility falls back to a flat 0.08.
- **v2** (fitted pull from the 48-hour median toward the last price, by liquidity and by sign; bands from its own
  past misses; event effects taken out before the fit and added back). Held out (114 and 124, run once):

  | horizon | legacy miss / coverage | last price | v2 miss / coverage |
  |---|---|---|---|
  | 6h | 10.7% / 68% | 6.6% / 82% | 6.6% / 82% |
  | 12h | 14.9% / 63% | 12.7% / 82% | 11.2% / 81% |
  | 1d | 20.0% / 58% | 19.7% / 80% | 16.1% / 83% |
  | 2d | 19.0% / 59% | 20.9% / 84% | 16.8% / 89% |

  House 114 alone at 1d: legacy 16.9%, last price 17.1%, v2 13.7%. Three origin days only, two at 2d (mostly one);
  nothing past 2d is tested; the 2d band is too wide.
- **Cross-house offset** (`forecast.cross_house: offset`): at most a tenth of a point; not worth switching on until
  every house's tracked items are kept hourly.
- **Drift** (3-14 days, scans): no measurable gain from the lifecycle drift; extrapolating recent family drift is
  worse; reversion toward a multi-day median helps at 3-7 days. Two priors look off (leveling herbs rose ~7%/wk
  against a prior of -4%; raid goods fell far faster than their priors): findings for a research update.
- **Wager odds** on API data: chances far too low (hit said 5.6%, happened 22.7% on the hourly rule); the cards
  inherit the narrow legacy band, and they simulate one price a day while the check looks every hour.
