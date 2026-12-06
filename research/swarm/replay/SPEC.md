# The replay: every trader through every past hour, settled as trades (spec, Dec 5, 2026)

The owner's ask (Dec 5): grade the swarm on the trades it could have made, every hour, and reanalyze the past far
more thoroughly than one day of fitting. This directory is the **method** (public). Traders, ledgers and scores are
the edge and live in the private lab (`SWARM_HOME`), never here.

## Pieces and who owns them
| file | what | contract |
|---|---|---|
| `trader.py` | the trader contract, the adapter that turns a harness score model into a trader | below |
| `engine.py` | the replay: hour by hour, every trader sees rows up to the hour only, refits on the past only, decides; decisions go to the ledger; settled by `fills.py` | `replay(traders, df, static, hours, ...) -> ledger DataFrame` |
| `fills.py` | the fill simulator: what a decision would really have got, from the hourly aggregates; calibrated on the raw pairs | `settle(decisions, df) -> settled DataFrame` |
| `stats.py` | honest grading: effective readings, block bootstrap over days, purged combinatorial cross-validation (CPCV), probability of backtest overfitting (PBO), deflated score | functions on the ledger |
| `planted.py` | synthetic markets in the archive format with a known edge (or none), and ablation (replay a trader with one input taken away) | writes `h<house>_<day>.csv.gz` |
| `cli.py` | `python research/swarm/replay/cli.py replay|grade|cpcv|planted ...` | |
| `tests/test_replay_*.py` (repo root `tests/`) | synthetic data only, never real rows | |

numpy and pandas only in everything that runs hourly (rule 6 of `research/swarm/README.md`). A trader family may use
another library only if it is in `requirements/` and the owner allowed it (Dec 5: gradient-boosted learners allowed
as one family, on the desktop).

## Data
The archive format of `harness.load` (one row per house, item, hour; columns in `harness.COLS`; `t` = hours since
2026-11-01 UTC). A market day starts 10:00 UTC. Houses: 111, 113, 114, 116, 117, 120, 124; neutral 116, 117 (cut 15%,
`harness.NEUTRAL`), others 5%. Deposit: charged on unsold units when the good has a merchant buying price
(`static["meta"][item]["sell"]`, `engine.deposit_base`; `static["vendor"]` is what a merchant sells for and is not
it): 15% of it per unit per 12 h; see fills.py docstring for the reading it adopts. (Red team, Dec 6: the replay
passed no deposit base at all, so no deposit was ever charged.)

Raw listing-level pairs of house 114 (`raw114_<day>.csv.gz` and `rawb114_<day>.csv.gz`, an hour apart) exist for
Dec 1 to 4 in the public releases (`raw-2026-12`). They are the only listing-level truth and are used to calibrate
and check `fills.py`, nothing else.

**Holdout (owner, Dec 5).** Builders and every check this week replay only market days up to **Dec 2** (rows with
ts < 2026-12-03 10:00 UTC). Dec 3 onward is opened once, for the final ranking, by the orchestrating session.

## The trader contract
A trader is one Python file:

```python
NAME = "gap-fill-aware-6h"      # unique
FAMILY = "gap"                  # the theory it belongs to
HOLD = 6                        # hours from the fill to the exit decision (1..24)
REFIT = "day"                   # "hour", "day" (at 10:00 UTC) or None (never: fit once on the first window)
WINDOW = 72                     # hours of history fit() is handed (rolling; at most 30 days)

def fit(history, static):       # optional; history = rows strictly before the decision hour, within WINDOW
    return state

def decide(past, static, state):  # past = every row up to and including the decision hour t (read-only)
    return DataFrame(columns=["house", "item", "side", "qty", "limit", "score"])
```

- `side`: `"buy"` (buy now, resell after HOLD hours), `"sell"` (he holds the good: post it now rather than later;
  graded against posting at the market's usual exit), `"post"` (a posting price for a good he holds: `limit` is the
  ask), `"vendor"` (sell to a merchant). This week the floor grades `buy` and `sell`; `post` and `vendor` are
  recorded and settled where `fills.py` can.
- `qty`: units (for buy: wanted; the fill decides how many he got). `limit`: copper per unit, the highest he pays
  (buy) or his ask (post); NaN = at the market.
- `score`: the trader's own ranking (optional), kept for the ranking grade (ic): the decision's strength on its own
  side (a buy: higher = a rise more likely; a sell: higher = a fall more likely). The adapter gives a sell minus the
  model's score.
- A trader with nothing to do returns an empty frame. Decisions are capped by `engine.py`, buys and held-stock sides
  (sell, post, vendor) apart: at most 20 of each per house per hour (each side's best scores), buys within capital
  per trader per hour (default 10g = 100000 copper, a setting), held-stock decisions within a budget of the same
  size (qty x the market value at the hour). The fill a snapshot later spends no more than that capital (a buy at
  the market: at most 10% over the market value at the hour). A trader's own buys of a good in the 24 hours before
  are taken off the front of the book it buys from (the data's books never lose them).
- `REFIT = "day"` refits at the first decision hour at or after 10:00 UTC of each market day.
- A trader knows the market only from the rows it is handed: every fit and decide call runs under `trader.guard`,
  and a trader that reads or lists files, reaches the engine's frames or the garbage collector's lists, or starts a
  process is dropped.

The adapter `trader.from_score_model(model, top=0.1, hold=h)` turns a harness model (`score(past, static, state)`)
into a trader: buy the top tenth where `fill` conditions hold, sell-signal the bottom tenth. The 12 frozen models and
the known effects join the replay this way, unchanged. `trader.random_trader(seed, side="buy"|"sell")` draws one
side from the same pool (the luck baseline of that side; `cli replay --nulls N` adds N of each at every hold of
`--null-holds`, default 6, 12 and 24 hours, the same seeds at each hold).

## The ledger
One row per decision: `trader, house, item, t` (decision hour), `side, qty, limit, score`, then from `fills.py`:
`t_fill` (t + 1: a snapshot late, as the harness), `qty_filled, px_fill` (copper per unit paid), `t_exit`
(t_fill + HOLD), `qty_sold, px_exit` (net of the cut), `pnl` (copper), `ret` (pnl / cost), `status`
(`filled`, `partial`, `nofill`, `open` when t_exit is past the data, `unsold` part valued at the lowest of the
window's end low, its median low and his ask, never above twice what he paid nor, on a thin last book, above what he
paid (a sell or post: the usual low), less the cut and a haircut stated in fills.py; a sell's post-now leg books its
unsold units at the later leg's value a unit less the deposit lost, so a sell is credited only for what it sold).
Settled rows never change; a replay writes a new ledger file with its code hash.

**Known conservative bias (round 3, not corrected).** On the only exit truth for whole posts, the owner's own record
on house 114 (20 posts with an outcome and data, Nov 28 to Dec 2), 14 sold in reality and 6 in the simulator over the
same 8 hours (8 over 12 hours); it never sold one that did not sell and missed 8 of the 14 real sales, 9 of which went
within 15 minutes of posting (the simulator sells from the next snapshot on, behind every newer listing at or under
the ask). Sell and post grades are probably understated for goods posted at the live low.

## Grading (stats.py)
Per trader and window: total pnl, pnl per hour of capital, hit rate, median ret, worst drawdown, number of trades,
**effective independent readings** (hours with a decision divided by the overlap, measured as the integrated
autocorrelation of the trader's hourly pnl), a block-bootstrap range over market days, and the plain ranking ic of
`score` against the 6-hour outcome (the harness's `y`), so the board's old reading continues.

Across traders: CPCV over blocks of (market day x house group) with a one-day purge on each side of every test
block; PBO (Bailey, Borwein, Lopez de Prado, Zhu 2015) over the paths; the deflated score of the best trader given
the number tried (Bailey and Lopez de Prado 2014). These two decide promotion, not the best backtest.

Each side is graded alone (red team, round 2): a trader's buy rows against the null traders' buy rows, its sell rows
against their sell rows (the outcome's sign flipped, so a sell that sees a fall coming reads a positive ic); `post`
and `vendor` rows against nulls of their own side, and without them reported but never promoted. `cli grade
--archives DIR` reads the 6-hour outcome `y` from the archives for the ic.

Each candidate is graded against the nulls of its own HOLD (round 3; the nearest hold when its own has fewer than
two): their Sharpes set its SR0 and their scores its null bar. Beside the four tests, never part of them: `dsr_daily`,
the deflated score on daily bars (market-day pnl sums, n_obs = days, SR0 from the nulls' daily Sharpes; a power study
on planted markets measured the hourly hurdle at about twice the textbook one, because the nulls' hours overlap more
than a candidate's), and `capital_hour` beside `null_capital_hour` (copper deployed per hour with a decision; a trader
that spends less of its capital loses less to friction, which the null bar and PBO do not see).
