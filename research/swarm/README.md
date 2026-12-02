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
| historian | earlier WoW markets, then applied to Forever | no: closed by the owner on Nov 29 (see Data) |
| hybrid | starts from history and lets it fade as Forever data arrives | the forecasts' tag priors work this way, by hand |

The board reports by school, so "do old markets predict this one?" is measured, not assumed.

## One scorer
`research/swarm/harness.py` (its docstring is the contract). A model is one file with `score(past, static, state)`
and an optional `fit`. At each decision hour it sees every row up to that hour and nothing later, and returns a
score per item: higher means "will rise more than its house over the next N hours".
- `dev`: leave one house out among the five open houses. `exam`: learn on the five, score 114 and 124. The exam
  is run once per frozen model, by the orchestrating session only, after the red team's verdict is written down.
- **ic**: does the score rank the moves. **Beyond known** (`ic_binned`): what is left inside fifths of the three
  known effects (the item's gap to the same item on the other houses, its own move over the last six hours, its
  price against its own earlier hours). A model that only repackages those shows about zero here.
- **Buy** (`top_hard`): the top tenth bought the way a player can: one snapshot late, sold at the lowest listing,
  only where five or more units sat near the low and the good sold about one an hour, after the house's cut (15%
  on the neutral houses).
- **Sell** (`bottom_fell`): how often the lowest listing of the bottom tenth fell 5% or more over the horizon.
- **Checked on a planted market** (Dec 2, 2026; `tests/test_harness_planted.py`, synthetic rows only): each outcome
  is the right hours' move, no score sees a later row, and a planted ic of 0.29 comes back to the third decimal. Two
  limits measured there, both method: a known effect scored as a model keeps a few hundredths beyond known (the
  6-hour move about +0.02, up to +0.04 with a t near 3), so a beyond-known reading that small is nothing; and the t
  across hours counts overlapping, slow-moving hours as new, so a score that stays put and knows nothing passes the
  beyond-known |t| > 2 about one time in three (the plain ic's t one time in seven). `harness.py --ranges` adds,
  without changing any number the board keeps, the t's with the overlap counted, the ic and beyond-known reading
  against the same scores handed to other items (`ic_item_swap`, `ic_binned_item_swap`: the honest null for a score
  that stays put) and one ic per market day.
- Predicting, buying and selling are three different things, and the board shows all three. The first wave's
  red team is why: a score can rank moves well and still give no purchase that beats the cut.

## Rules against fooling ourselves
1. Only the harness counts. A private backtest is a note, not a result.
2. Freeze before the exam. The board records the file's hash; a changed model is a new model with a new record.
3. Count the tries. Every variant a builder scored goes in its `tried.md`; at most two frozen models per family per
   wave. Thirty tries and one hit is luck until the forward days say otherwise.
4. One day is one day. Fitting on four houses and scoring the fifth on the same day tests "does this hold on
   another market", not "does this hold tomorrow"; a fitted model even learns from that day's later hours. The
   forward days test that, one a day, and a fitted model is refitted on earlier days only.
5. A red-team agent attacks every frozen model before its exam: look-ahead, thin books, a result that lives in
   one house or one hour, a trade nobody could fill. Its verdict goes on the board first; every model then sits the
   exam, kept or rejected, so nothing is chosen by its exam result.
6. numpy and pandas only, and fast (a day of data in well under a minute): the pipeline has to run it.

## What gets built from a winner
A model that holds on the exam and on forward days (bars in `research/AGENDA.md`) becomes a family in the Arena,
judged against matched twins like every other strategy. Nothing reaches the plan or a wager card except through
the owner's decision.

## Data
- Forever: the hourly archives of seven houses (30 days of raw rows, by Blizzard's terms; derived numbers kept),
  the 22 days of his own scans of house 114, and the project's own records. **This is all there is, by the owner's
  decision** (Nov 29, evening: "we aren't getting any of that data. lets just stick with what is actually
  available"). A scout found that Blizzard's API serves no auctions for Classic Era, Hardcore, Season of Discovery
  or Anniversary, that the one published licence costs $499 a month and covers Forever only, and that everything
  else would need a stranger's permission. No request was sent. The historian school is closed.
- His own old file: Auctionator scans of a Hardcore realm, seven usable days. Good for one level check, used once.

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

## The later days, cheaper (Dec 2, 2026)
`board.py forward` used to call `harness.run` once per model and horizon, and each call worked out again what does
not depend on the model (the outcomes, the known effects, the usual table, the rows up to each hour), and asked the
model again for scores that do not depend on the horizon. Now each market day is cut once (`harness.Block`), every
model is asked once per hour (`harness.run_cached_many`), a frozen model is fitted once per run, and the scorer's
numbers come from plain arrays (`metrics` through `_per_hour_fast`; `_per_hour` stays the definition). On two days
of seven houses the step went from about 4.7 minutes to 1 (`--jobs 2`: 44 s; `--jobs 4`: 33 s) on a 4-core box, and
the board it wrote was the same file, byte for byte, as the old code's. Nothing a model could see changed: it still
gets its own copy of the rows up to the hour. A model that keeps something between calls (its first hour answered
differently after the later ones), writes into the rows it is handed, or fails on the shared path is scored the old
way, and says so. `--old-path` scores everything the old way, for checks; `--jobs N` deals the models out to N forked
workers (default 1: the small box has 2 cores and 7 GB). `tests/test_swarm_cache.py` holds the two paths to the same
answer on a synthetic market with dummy models.
