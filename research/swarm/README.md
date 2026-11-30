# The swarm: small models, built by agents, judged one way

The owner's idea (Nov 29, 2026): a swarm of separate models, each with its own theory of the market, tested on
history and then used on the live market; some trained with earlier WoW markets, some on Forever only, so that if
old markets turn out not to predict this one, a model that never leaned on them is still standing.

What he decided that day:
- **A model is small.** AI agents do the research: they write a model, train it and try to break it. What then runs
  on the market is a few lines of statistics that the pipeline can run every hour for nothing and replay at will.
- **Winners go on a shadow board from day one**, marked unproven: their live picks and their running score. Real
  gold still waits for riding and the Arena's 24-week test.
- **Old data, three ways**: his own old addon files, licences asked or paid for, and other live WoW versions
  collected from now on. Nothing outside those (the rule that outside price sites are references stands).
- **A locked exam**: on the first clean day his own house 114 and house 124 are locked. Models learn on the other
  five. Every later day is locked by nature for any model frozen before it.
- **Agents in two waves**: a first wave now on what one day can fairly show (hour-scale and cross-house ideas), the
  main wave from about Dec 5, when seven clean days exist, and again after the raids (Dec 16).

## Three schools, scored on the same days
| school | learns from | exists today |
|---|---|---|
| native | Forever only | yes: every wave 1 model |
| historian | earlier WoW markets, then applied to Forever | not yet: the project holds no price history of earlier versions |
| hybrid | starts from history and lets it fade as Forever data arrives | the forecasts' tag priors work this way, by hand |

The board reports by school, so "do old markets predict this one?" is measured, not assumed.

## One scorer
`research/swarm/harness.py` (its docstring is the contract). A model is one file with `score(past, static, state)`
and an optional `fit`. At each decision hour it sees every row up to that hour and nothing later, and returns a
score per item: higher means "will rise more than its house over the next N hours".
- `dev`: leave one house out among the five open houses. `exam`: learn on the five, score 114 and 124. The exam
  is run once per frozen model, by the orchestrating session only.
- **ic**: does the score rank the moves. **ic_resid**: what is left after the two known effects are taken out (the
  item's gap to the same item on the other houses, and its own move over the last six hours). A model that only
  repackages those shows about zero here.
- **top_net**: buy the top tenth at the market value, sell N hours later, after the 5% cut. Predictive and
  tradeable are different things: the known gap ranks moves at 0.31 over six hours on the open houses, and its top
  tenth still beats the cut in only 29% of cases (any row: 18%).

## Rules against fooling ourselves
1. Only the harness counts. A private backtest is a note, not a result.
2. Freeze before the exam. The board records the file's hash; a changed model is a new model with a new record.
3. Count the tries. Every variant a builder scored goes in its `tried.md`; at most two frozen models per family per
   wave. Thirty tries and one hit is luck until the forward days say otherwise.
4. One day is one day. Fitting on four houses and scoring the fifth on the same day tests "does this hold on
   another market", not "does this hold tomorrow". The forward days test that, one a day.
5. A red-team agent attacks every frozen model before it is listed: look-ahead, thin books, a result that lives
   in one house or one hour, a trade nobody could fill.
6. numpy and pandas only, and fast (a day of data in well under a minute): the pipeline has to run it.

## What gets built from a winner
A model that holds on the exam and on forward days (bars in `research/AGENDA.md`) becomes a family in the Arena,
judged against matched twins like every other strategy. Nothing reaches the plan or a wager card except through
the owner's decision.

## Data
- Forever: the hourly archives of seven houses (30 days of raw rows, by Blizzard's terms; derived numbers kept).
- His own old file: Auctionator scans of a Hardcore realm (Doomhowl, Alliance), 13 full scans from Aug 22 to Sep
  2026. Enough to check price levels in another market, not to train anything over time.
- Licences and other live versions: `research/swarm/data-sources.md` once the scout reports.

## Compute
Sessions run on a small cloud box (2 cores, 7 GB). His Windows desktop (96 GB, RTX 5070) is offered: its best
uses are the collection heartbeat while the Mac sleeps and heavy replays. Open item: a scheduled job there that
pulls and pushes on its own, since a self-hosted runner on a public repository is a risk.

## Where things are
- Here, in public: `harness.py` (the scorer), `board.py` (freeze, exam, later days) and these rules.
- In the private lab repository (owner, Nov 29: "public machine, private lab"): the frozen models, each family's
  report and list of tries, the board with every model's lines, and any old or licensed market data. A winning
  model and its live picks are the edge; publishing them would hand it to anyone trading the same houses.
  `board.py` writes wherever `SWARM_HOME` points.
