# The Gurubashi Arena (the lab), v2

_The owner's idea (2026-11-28): instead of learning only from the few wagers made with real gold, run a large
population of simulated traders, each with its own strategy, let them trade every day on the real market data,
score them over time, and breed better strategies from the ones that keep winning._

Nothing in the arena spends gold or touches the game. It reads the same auction data as the rest of the toolkit.
A strategy only ever reaches a wager when the owner hires it (rule 5), and wagers stay paused until riding.

**What v2 changed, in one line each:**
- Every house: one population trades seven auction houses at once and is judged on the pooled evidence.
- Many periods: every strategy is replayed from flat books over recent and past periods.
- Matched twins replace the shared luck line: random strategies that copy each challenger's timing, size and exits.
- Statistics that know how many strategies were tried.
- Gladiators are certified by anytime-valid e-values.
- One honest scoreboard answers "can it see the future yet?"

Code: `src/wowgold/lab/` (module map below). Config, with the reason for every number: `config/lab.yaml`.

## Can it see the future yet?

The Arena page opens with a plain answer, decided by fixed rules written down before any data came in:
- **Yes, a little** needs all four of these:
  - last season's ranking predicts the next week: a pooled IC of at least 0.03 with t of at least 2, over 6+ seasons
    and 4+ houses;
  - last season's elites beat their twins over the next week (t of at least 2);
  - the chance the ranking is overfit (PBO) is at most 0.3;
  - the share of strategies with a real edge sits above its placebo band.
- **Some signs** means the first or second of those holds.
- **Not yet** is the default otherwise.

**Expect 6-8 seasons (weeks) of API data before any honest yes; the page says so.** A real but small edge (an IC of
0.03-0.05) needs that many independent weeks, even pooled over seven houses, to stand out from the week-to-week
noise of about 0.05.

The eight numbers behind the verdict, each shown with what luck alone would give:

| # | Number | What it is | Luck line |
|---|---|---|---|
| 1 | Prediction test | Spearman IC of last season's ranking against the next 7 days' excess over twins, per house, pooled with DerSimonian-Laird | the placebo IC (a twin ranked against its twins) |
| 2 | Elites against twins | the next week's daily excess of last season's elites over their twins, Newey-West t | placebo t |
| 3 | Share with an edge | pi+ and pi- (Barras, Scaillet and Wermers), Storey's pi0 | the placebo's 95th percentile |
| 4 | Overfitting | PBO by combinatorially symmetric cross-validation, over days and over markets | 0.5 = no information |
| 5 | Best against the hoard | Hansen's SPA p-value (stationary bootstrap) | p |
| 6 | The champion | deflated Sharpe at the effective and total number of trials, the Harvey-Liu haircut, MinTRL ("days to know") | 0.95 |
| 7 | Replication | houses where the IC is positive, I² | binomial(7, 0.5) |
| 8 | Gladiators | candidates' e-values, e-BH decisions | e of 1/alpha |

## What it trades on

**API prices only.**
- Auctionator scans measure prices differently from the API (lowest prices seen vs the cheapest units listed), so a
  switch between them would look like a market move.
- Scans stay as lookback history only. The scan warm-up (v1) is archived untouched at `arena/v1/` (nothing deleted).
- The arena opens once 7 API days exist (`min_api_days`) with enough tradable items. Until then the page says it is
  waiting and why.

**Seven houses**, each with its own price panel and cut:
- 114 Horde Normal (home: the only house wagers are ever on)
- 117 Blackwater Normal (15% cut)
- 111 Alliance Normal
- 113, 120 and 124 (Horde PvP, RP and RP-PvP)
- 116 Blackwater PvP

The other houses add evidence: an edge that is real should show on most of them. A house joins once it has 8 API
days.

**A causal panel.** Every day's tradable set and every price is decided from that day and the days before it only.
- An item is admitted once it has been seen at 5c or more on 3 days.
- Sales count only when the day was watched for 12+ hours (`hours_covered`; older rows: 12+ snapshots). A day without
  them has unknown sales, not zero.
- Supply is the units near the lowest price (`d25_avg`), not total listings, because totals include parked 99g
  listings.
- The merchant floor (what a vendor pays) is trusted only from verified sources (`metadata.vendor_trust`: the addon,
  the game client's tables, the API). It is taken as it stood on each day (`static/vendor_changes.jsonl`). The
  Classic-era dataset is never a floor.
- Whatever is built over the whole item set (the market's move behind the moods, recipes and their costs, matched
  pairs, the goblin house's prices) reads only the items admitted by that day. Trials, the forward test and the
  Gladiators replay past days on a panel that also holds items admitted since; those never change a past day.
- Tested: rebuilding the arena one day at a time from `daily[day <= D]` gives exactly the same arena as one replay of
  the whole history, and replaying cells that end on D on a world that also holds later days (other prices, new
  items, items admitted only later, a vendor price change seen later) gives the same books, trial evidence and
  Gladiator scores.

## The cast
- **Challengers** (720): a strategy family plus its settings: what it buys, how much, when it sells, and in which
  market mood. Each starts with 100g of imaginary gold per house.
- **Murlocs** (96): random entries, kept for the population's luck line.
- **Hoard Keepers** (8): buy the 20 biggest markets of a group on day one and hold. What doing nothing made.
- **Trade Princes**:
  - the council buys what at least 2, 3 or 5 of last season's top 10% bought;
  - the Trade Prince of the Scales follows the elites that keep earning, with fixed-share AdaHedge weights updated
    daily.
- **Gladiators**: challengers certified against their twins on days they hadn't seen when they were picked (below).

| Family | Buys when |
|---|---|
| Bargain Hunter `dip` | the price sits k robust deviations under its n-day median |
| Vulture `drop` | the price fell d in 1-3 days |
| Bottom Feeder `laggard` / Frontrunner `leader` | it is the worst / best q of its group over n days |
| Windrider `trend` / Gatecrasher `breakout` | the price rose m over n days / clears its n-day high |
| Prospector `scarce` / Tidecaller `flood` | supply near the lowest price dried up / flooded while the price lagged |
| Rumormonger `demand` | sales jumped r times while the price hasn't moved |
| Quartermaster `event` | an event that lifts its tags (priors) is d1-d2 days away |
| Timekeeper `weekday` / Provisioner `reset` | the weekly cycle / the raid reset, when supply runs short |
| Darkmoon Seer `forecast` | the Ledger's own logged forecast promises f in h days |
| Pawnbroker `floor` | the price is within f of what a merchant pays |
| Smuggler `arb` | it sells for more at home (after the cut) than it costs on the source house; delivered in 2 days |
| Haggler `pairs` | the cheap side of a matched pair (ore and bar, same-tier herbs) is z deviations off |
| Tinker `undercost` / Supplier `mats` | a crafted good sells under its materials / the materials of goods that sell far above them |
| Alchemist `costpush` | its materials got r dearer in k days while it stayed flat: crafting stops paying (the Reagent watch's cost push) |
| Herbalist `pull` | a crafted good it goes into jumped j while it hasn't followed (demand pull) |
| Stormcaller `squeeze` / Soothsayer `rsi` | the first move after a quiet spell / oversold |
| Gnomish Engineer `ridge` | a ridge regression on 17 signals, refitted every Monday, predicts j over the market |

Every challenger also carries:
- an item group, a price band and a minimum of supply;
- take profit (or "back at the median"), a stop and the longest hold;
- the buy-limit premium, size, most open bets, decision cadence, patience and pick order;
- a market mood: any, rising, falling or calm.

## Market and fills (no peeking, no free lunches)
- **One bar per market day per item:** the day's typical API price, supply near the lowest price, and sales when they
  were measured.
- **Buying:** an order placed at the close of day t fills on a later day (until it expires) when that day's price is
  at or under its limit. It takes at most 10% of the supply near the lowest price.
- **Arbitrage:** an arbitrage order fills on the source house and is ready to sell at home two days later. It takes at
  most 10% of the supply near the lowest price there, like any buy.
- **Selling:**
  - a position sells from the next day: at its target when the price reaches it, at 97% of the price once its stop or
    last day comes;
  - at most a quarter of the day's measured sales;
  - a day with sales measured at zero sells nothing;
  - when sales are unknown, a quarter of the item's recent measured median, or 10% of supply if there is none.
- **Costs:** every AH sale pays its house's cut (5%; Blackwater 15%). Deposits are lost on days a listing is up and
  doesn't sell: 60% of the vendor price for the day (Forever keeps Classic's 5% / 20% / 60% for 2 / 8 / 24 h,
  `plan.DEPOSIT_RATE`, matched to the owner's deposit mails), five times that on Blackwater.
- **The merchant floor:** marks never go under the floor, and anything bought under it goes to a merchant the next
  day.

## Trials: many periods, every house, matched twins
Each season, every strategy is replayed from flat books (fresh gold, no positions) in **cells**: a house times a
period.
- The cells are the last 21 days on every house with API data, plus one earlier period when there is one.
- A strategy's record is the evidence pooled over its cells, not one lucky stretch.
- Every trial is written once to `arena/trials/sNNNN.csv.gz`, the trial log the statistics count.

**Twins (Murloc twins).** In every cell, each challenger trades beside three twins. A twin places orders:
- on the same days as the challenger, the same number of them;
- with the same limit premium, exits and money at risk (no more than the challenger's own order could have filled);
- on items picked at random among the 8 nearest to the challenger's item by price, recent sales, supply, distance
  to the merchant floor and recent wobble, among those whose supply can take the challenger's money;
- a "back at the median" exit is copied as the same share of the twin's own price (the median of an item that just
  fell sits far above its price, while a look-alike that didn't fall would sell at once).

So a twin has everything except the challenger's choice of item. The excess compared is drift-neutral: each book's
daily log return minus its exposure times its group's equal-weight index.

Matching the money at risk matters. Before it, twins sized by equity bought more than a challenger whose cheap picks
hit the 10%-of-supply cap, paid more fees, and so made the challenger look skilled on null markets. Twins still hold
less: a twin's buy is capped twice, by what its parent's order could fill and by a tenth of its own item's supply.
So twins are drawn only from look-alikes whose supply near the lowest price can take the parent's money (every
look-alike when fewer than 8 can; arbitrage keeps them all, as its supply is on the other house). On the
production-size null stand-in that brought the challenger's exposure from 1.51 to 1.37 times its twins'
(Timekeepers still about 1.8 times), the challengers' mean t from -1.42 to -1.25 against a placebo near 0, and
the share beating the calibrated luck line from 0.5% to 1.1% (about 5% would be luck). With fees, holding more
loses more when there is no edge, so what is left keeps the test conservative, and costs it power.

The paired excess is d = challenger - mean(twins 1-2). The placebo is d' = twin 3 - mean(twins 1-2), built exactly
the same way. Under "no edge" the two have the same distribution.

**Per strategy and cell:**
1. The per-day Sharpe of d is computed with a moderated variance (Smyth) and Newey-West errors.
2. The cells are pooled with DerSimonian-Laird random effects.
3. Also kept: I², the share of houses where it beat its twins, trades, exposure and the worst drawdown of its excess.

## Judging a season (every 7 days)
- **Judged:**
  - at least a week old;
  - at least 8 closed trades;
  - at least 2% of its gold at risk on average.
- **Shrunk scores:** empirical Bayes by family. A family's strategies borrow strength from each other, and a lucky
  outlier is pulled back toward its family. This also gives each strategy's probability of a real edge.
- **Beats luck:** the challenger's raw score is above the 95th percentile of the placebo scores, with p < 0.05.
  - The p-values use the placebo's shape, centred and spread like the bulk of the challengers (Efron's empirical
    null). Most challengers have no edge, so whatever spreads all of them is luck. The spread is never narrower than
    the placebo's.
  - The price of that choice: when most challengers share a real edge, the bulk moves with them and fewer stand out.
    The forward test needs no such null and still sees the edge.
  - The generalized Pareto tail is fitted only on 30+ exceedances. With fewer, the plain share stands, with a floor
    of 1/(N+1).
  - **About 5% beat luck by chance; the page shows the share against that.**
- **Watch list:** Benjamini-Hochberg at q = 0.1 over those p-values. Watching changes nothing; it is a list.
- **Overfitting:** PBO over days and over markets. Deflated Sharpe, MinTRL and the haircut for the champion.
  - These are computed with the effective number of trials (the participation ratio of the strategies' correlation
    matrix) and the total ever judged (`judged_ever`).
- **The forward test** (number 1 above): last season's ranked strategies, with their genomes stored in
  `last_season.json`, are replayed over the week that followed, from flat books, with twins, on every house.

## Selection and breeding
**Age layers:** under 2 weeks, 2-6 weeks, 6+ weeks. Each layer keeps its own elites, so young strategies are not
crowded out by lucky old ones (Hornby's ALPS).

**Culling** removes at most a third of the population per season, in this order:
1. idle strategies two weeks old or more;
2. probationers whose probability of an edge is under 5%;
3. the NSGA-II worst within the two younger layers (score, consistency across houses, drawdown, exposure).

Protected from culling: hired Gladiators, archive members and candidates still testing. Every family keeps a floor.

**Breeding.** A Thompson-sampling bandit splits the births among the operators by what their children earned
(10-50% each):
- self-adaptive mutation: each genome carries its own mutation strength;
- crossover within a family;
- TPE proposals (Bergstra; Watanabe);
- an EDA (cross-entropy) over the hall of record;
- fresh explorers;
- parents from the archive;
- surrogate proposals: Bayesian linear regression on genes, by expected improvement, used only while its
  cross-validated rank correlation is at least 0.05.

**The archive** is MAP-Elites with a deep grid: 99 cells (item group x hold length x trade frequency), 4 deep, fading
10% a season. It keeps good strategies of every kind alive, not only the current winners.

**Not used now** (from the research memo): CMA-ES, genetic-programming rules, GANs and population-based training.
Too little data, and too easy to overfit.

## Gladiators (anytime-valid certificates)
**Candidates.** Each season, the top 5 new elites by shrunk score become candidates (`promote.per_season`).

**The test.** From its crowning day, each candidate is replayed as a ghost on every house, with 19 twins.
1. Each day it scores u = 2 x (share of twins it beat) - 1, averaged over houses.
2. A bettor stakes against "no edge" with a stake chosen from past days only (at most 0.5).
3. The bettor's wealth is an e-value. By Ville's inequality, without an edge it reaches 1/alpha with chance at most
   alpha, however often anyone looks (Shafer; Waudby-Smith and Ramdas). That holds for one path watched as it grows,
   so a day's score is recorded once (`u` in `gladiators.json`); the weekly replay only adds the days after it, and
   later revisions (item data, vendor prices, the calendar, logged forecasts) never redraw days already scored.
4. e-BH is applied across each season's list (Wang and Ramdas) at a level spent from a yearly budget for false hires
   (`year_alpha` 0.1): a season's share of it, 0.1 x 7/365, raised by that share again for each Gladiator passed in
   the last year (LOND's reward; Javanmard and Montanari; e-LOND, Xu and Ramdas). With no edge anywhere, the chance
   of any false Gladiator in a year stays under 10% however many seasons run (a per-season alpha of 0.1 alone would
   allow about five a year). The price: one candidate of five passes at e of about 2,600 (50 at a per-season 0.1),
   about twice the log-evidence, so the test runs 24 weeks instead of 12 (owner, Nov 28; `expire_days` 168).
   Lists drawn before the budget keep the season's alpha.
5. A strategy is listed once: every id ever listed is kept (`tested` in `gladiators.json`) and never listed again.

**To pass**, a candidate also needs at least 21 days, at least 10 closed trades, and a positive record on more than
half the houses.

**Expiry and survivorship.** Candidates are tested for up to 24 weeks (`expire_days` 168 since Nov 28; it was 12). A
longer test costs time, never validity. Evidence grows roughly evenly in log terms, so 24 weeks at the yearly budget's
bar of about 2,600 asks the same daily evidence as 12 weeks did at the old bar of 50; raising the budget to 0.5
instead would have shortened the wait only about 20%. Culled candidates keep being tested, so there is no
survivorship.

**The memo's plan, and what changed.** The memo planned 10 candidates per season and 6 weeks. On a market with a
planted edge, nothing passed that way: with 10 on a list, a lone pass needs e of 100.

**Hiring.** A passed Gladiator becomes a `lab_promote` scout-report finding, and only the owner hires it (rule 5).
The finding states the evidence it reached and the e-BH bar it cleared that week (K / (alpha k) for k passes in a
list of K: 50 for a lone pass of five), not 1/alpha.
Its orders at the latest close become wager cards (kind `arena`), carrying the order's own exits and the Gladiator's
own trade record: a mean shrunk toward zero, the chance of a win, and the 10th and 90th percentiles.

## The stress lab (flags only)
The top 40 strategies are run on 6 synthetic houses, made by block-bootstrapping real days with regimes, crashes and
floods. A strategy that loses more than its limits there is flagged fragile on the page. Nothing is selected on it.

## Honesty checks (in `tests/test_arena.py`, or measured)
- **Causal:** rebuilding day by day equals one replay.
- **Deterministic:** the same data and seed give the same arena. Random draws (a twin's item, a random pick) are keyed
  by the house and the calendar day, never by a position in the panel, so a replay draws the same items after the
  panel's window has moved on (history_days + 35 days).
- **Parallel:** trials across houses in a fork pool equal sequential ones.
- **Null markets** (random walks, the same item paths on every house, 3 houses, 56 days, production config):

  | Drift | Beat luck (share of judged; ~5% by chance) | Watch list (BH q = 0.1) | Pooled forward IC (t) | Verdict | Gladiators |
  |---|---|---|---|---|---|
  | 0 | 3.3% (60 of 1,809) | 1 strategy, in 1 of 6 seasons | 0.012 (0.18) | not yet | 0 |
  | -1%/day | 2.6% (46 of 1,791) | none | 0.051 (0.75) | not yet | 0 |
  | +1%/day | 4.4% (76 of 1,721) | 1 strategy, in 1 of 6 seasons | -0.047 (-0.79) | not yet | 0 |

- **A planted edge** (a fifth of the items mean-revert; same market otherwise):
  - The forward IC was 0.37-0.80 from season 3, with elites beating their twins at t of 4.6-7.8.
  - The verdict was "some signs": "yes" also needs 4+ houses and 6+ seasons.
  - 11 Gladiators passed by season 7. With the memo's 10-a-season, 6-week setup, none did.
- **A production-size null stand-in** (review, Nov 28): the real Nov 27 rollups of all seven houses (about 1,200
  commodities each, real metadata, recipes and vendor prices) evolved as random walks for a year, production config:
  - unselected genomes of every family replayed as ghosts for 84 days with 19 twins: mean daily score -0.053, none
    reached e = 10;
  - the arena itself, with one price level per item on every house, vendor prices that never bind and arbitrage
    off: one false Gladiator by season 15, a Vulture buying 18% three-day drops with the "back at the median" exit
    (e = 56 after 56 days). Median-exit candidates made 26 of the first 60. Replayed on two fresh null worlds, the
    38 median-exit candidates averaged daily scores of +0.03 and +0.13 (13 and 33 of them above e = 3 within 42
    days), the others -0.05. The leak was the twins' exit: each recomputed the median on its own item, so it listed at
    once and every day and sold sooner. With twins matched on the floor and the wobble and copying the exit as a
    share of price, the same 38 averaged -0.072 (max e 3.3) on the fresh world where they had averaged +0.132
    (max e 56);
  - with arbitrage on, Smugglers passed (two by season 10, e 84 and 98): a gap between houses that wanders like a
    random walk is a real arbitrage, so that was an edge, not luck;
  - with the real vendor prices under random walks, twelve passed by season 10, nine of them Pawnbrokers, by buying
    under what a merchant pays and selling to one the next day. The real market does not do that (3 of 1,086 items
    traded under their vendor price on Nov 27), but it shows the test certifies whatever the simulator lets a
    strategy earn: unrealistic fills become Gladiators.
- **Fixed on the way:**
  - Twins sized by equity leaked a fake edge (above).
  - The luck line once compared shrunk scores against raw ones.
  - A generalized Pareto tail fitted on 4 points gave season-2 "discoveries" on every null market.

## Open questions
- **Timekeepers on null markets** (parked, not a finding). Before the twins matched money at risk, the weekday
  family beat its twins on random-walk markets (median t of 1.3-1.8 a season). That drove the forward IC to 0.3-0.4
  by season 5.
  - The leak sat in "cheap" picks with big sizes: their twins invested more (exposure 0.038 vs 0.028), paid more fees
    and lost more.
  - With the money-at-risk cap, 60 forced cheap, size-0.2 Timekeepers scored a t of 0.23 against a placebo of 0.19.
    In full null runs, the family's median t fell to about 0.1.
  - What is left is the twins' slightly lower exposure (above). It makes the test conservative, not generous.
  - Nothing is promoted on trial scores: Gladiators need e-values from forward ghosts, and none passed on any null
    market.
- **Rescaling twins to equal exposure: tried and dropped.** Fees are not linear in what is held: a listing's deposit
  is the same for 1 unit as for 20. Scaling a thin twin up therefore made it look worse than it was. On null markets,
  21-23% of judged strategies "beat luck" with the rescale, against about 4% without it.
- **Power of the per-strategy luck line.** On a market with a planted edge, the forward test saw it at once (IC
  0.42-0.71, elites beating twins with t of 4-7). The share beating luck, though, peaked at about 10% and then fell
  to 0, because the empirical null moved with a population that had learned the edge.
  - A null estimated from known-null books (time-shuffled challengers) would fix that, at the cost of more replays.
- **Sell price.** Fills use the day's typical API price. `min_med` (the median of the day's lowest buyouts) may be
  the more honest sell price; it is not used yet.

## Cost and storage
- **Runtime:**
  - On the owner's real Auctionator prices relabelled as API days (21 days; seven houses made from them; about
    1,185 tradable items per house; 720 challengers; 2 workers), the first season took 5.5 s and the 12 days 7.1 s.
  - A season with the whole population trading, the forward test and Gladiator ghosts took 12-22 s on 3 houses x
    300 items on one core in the null runs.
  - At seven houses, expect well under 2 minutes a season on a GitHub runner. `max_seconds` (900) is the guard.
  - Days between seasons cost about a second each.
- **Measured at production size** (review, Nov 28; the stand-in above, 7 houses x about 1,200 commodities, 2
  workers): seasons 2-4 took 11, 21 and 24 s; seasons 6-10, with the forward test and up to 45 Gladiator candidates,
  50-120 s; a day between seasons 2-4 s. The main process peaked at about 0.9 GB and a worker at 0.6 GB. With every
  listed item forced into the panel (4,500-7,200 per house), season 2 took 86 s, season 3 106 s, a day 9-12 s, and
  memory 1.5 GB plus 1.4 GB: a full season there would approach `max_seconds` (which is only checked between days)
  and the collect job's 25 minutes.
- **Data branch:** at production size, the arena's commits for the first ten seasons packed to 5.2 MiB (about
  0.5 MiB a season, 27 MiB a year), mostly `books.csv` and `open.csv` rewritten daily and `population.jsonl` weekly.
- **Storage:** 688 KB after 12 days at that scale.
  - Most of it is state rewritten in place: `population.jsonl` 332 KB, `open.csv`, `books.csv`.
  - What grows: equity about 14 KB a day, trades 2-5 KB a day, the trial log about 19 KB a season. That is about
    8-10 MB a year.
- **State and files:**
  - `meta.json` (with the numpy and pandas versions it ran on); `population.jsonl`; `books.csv`; `open.jsonl`;
    `last_season.json`; `gladiators.json`; `archive.json`; `hall.json`;
  - append-only `equity/YYYY-MM.csv` (day, id, equity, exposure in permille);
  - `trades/YYYY-MM.csv`, `trials/sNNNN.csv.gz`, `retired/sNNNN.jsonl.gz`, `seasons.jsonl`, `days.csv`.
- **Rebuilding:** everything is a function of the daily data, the config and the seed, so a lost state can be rebuilt
  by replaying. A rebuild under other library versions can differ in the last digits; the versions are recorded.

## Where it shows
- **Dashboard:** the Arena page (`lab.json`).
  - It leads with the plain verdict and the eight numbers.
  - Then: IC against twins, the luck-line histogram, houses, Gladiators with their e-values, and the leaderboard. The
    leaderboard hides strategies with under 5 trial trades and folds clones.
  - Families, Trade Princes, today's picks, breeding, seasons and the stress lab are folded away.
- **Discord and the addon** read `leaders`, `luck`, `gladiators` and `season` from `lab.json`. The field names are
  unchanged from v1.
- **Scout reports:** `lab_promote` (hire) and `lab_release` findings. Accepting one edits
  `config/lab.yaml: promoted`.

## Module map (`src/wowgold/lab/`)

| Module | What it does |
|---|---|
| `world` | houses, their cuts, arbitrage sources, pairs and recipes |
| `panel` | causal panels, by source |
| `signals` | the families' daily signals, causal |
| `genome` | genes, mutation, descriptions |
| `decide` | orders and twins |
| `engine` | books and fills |
| `trials` | cells, runs, pairing, evidence, the trial log |
| `stats` | all the statistics |
| `evolve` | layers, culling, breeding |
| `hall` | operators, TPE, EDA, the bandit |
| `qd` | the MAP-Elites archive |
| `surrogate` | the gene model |
| `stress` | synthetic houses |
| `arena` | state, seasons, Gladiators, the scoreboard, `lab.json` |

## Sources
- Lo, A. (2002). The statistics of Sharpe ratios. *Financial Analysts Journal* 58(4).
- Smyth, G. (2004). Linear models and empirical Bayes methods for assessing differential expression (moderated t).
  *Stat. Appl. Genet. Mol. Biol.* 3(1).
- Newey, W. and West, K. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent
  covariance matrix. *Econometrica* 55(3).
- DerSimonian, R. and Laird, N. (1986). Meta-analysis in clinical trials. *Controlled Clinical Trials* 7(3).
- Higgins, J. and Thompson, S. (2002). Quantifying heterogeneity in a meta-analysis (I²). *Stat. Med.* 21(11).
- Efron, B. (2004). Large-scale simultaneous hypothesis testing: the choice of a null hypothesis. *JASA* 99(465).
- Benjamini, Y. and Hochberg, Y. (1995). Controlling the false discovery rate. *JRSS B* 57(1).
- Storey, J. (2002). A direct approach to false discovery rates. *JRSS B* 64(3).
- Barras, L., Scaillet, O. and Wermers, R. (2010). False discoveries in mutual fund performance. *J. Finance* 65(1).
- Knijnenburg, T. et al. (2009). Fewer permutations, more accurate P-values. *Bioinformatics* 25(12).
- Bailey, D. and López de Prado, M. (2014). The deflated Sharpe ratio. *J. Portfolio Management* 40(5).
- Bailey, D., Borwein, J., López de Prado, M. and Zhu, Q. (2017). The probability of backtest overfitting.
  *J. Computational Finance* 20(4).
- Harvey, C. and Liu, Y. (2015). Backtesting. *J. Portfolio Management* 42(1).
- Hansen, P. (2005). A test for superior predictive ability. *J. Business and Economic Statistics* 23(4).
- Politis, D. and Romano, J. (1994). The stationary bootstrap. *JASA* 89(428).
- Shafer, G. (2021). Testing by betting. *JRSS A* 184(2).
- Waudby-Smith, I. and Ramdas, A. (2024). Estimating means of bounded random variables by betting. *JRSS B* 86(1).
- Wang, R. and Ramdas, A. (2022). False discovery rate control with e-values (e-BH). *JRSS B* 84(3).
- Mouret, J.-B. and Clune, J. (2015). Illuminating search spaces by mapping elites. arXiv:1504.04909.
- Flageat, M. and Cully, A. (2020). Fast and stable MAP-Elites in noisy domains using deep grids. *ALIFE 2020*.
- Deb, K. et al. (2002). A fast and elitist multiobjective genetic algorithm: NSGA-II. *IEEE TEC* 6(2).
- Hornby, G. (2006). ALPS: the age-layered population structure. *GECCO 2006*.
- Bergstra, J. et al. (2011). Algorithms for hyper-parameter optimization (TPE). *NeurIPS 2011*.
- Watanabe, S. (2023). Tree-structured Parzen estimator: understanding its algorithm components. arXiv:2304.11127.
- de Boer, P.-T. et al. (2005). A tutorial on the cross-entropy method. *Annals of Operations Research* 134.
- Fialho, Á. et al. (2010). Analyzing bandit-based adaptive operator selection. *Annals of Math. and AI* 60.
- Herbster, M. and Warmuth, M. (1998). Tracking the best expert (fixed share). *Machine Learning* 32.
- de Rooij, S. et al. (2014). Follow the leader if you can, hedge if you must (AdaHedge). *JMLR* 15.
- Bishop, C. (2006). *Pattern Recognition and Machine Learning*, ch. 3 (Bayesian linear regression, evidence).
- Jones, D., Schonlau, M. and Welch, W. (1998). Efficient global optimization (expected improvement). *J. Global
  Optimization* 13.
- Snoek, J., Larochelle, H. and Adams, R. (2012). Practical Bayesian optimization of machine learning algorithms.
  *NeurIPS 2012*.
- This build follows the arena research memo (its ranked plan and weekly report) and the quant red team's review
  (both Nov 28, 2026).
