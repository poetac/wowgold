# When can the prediction record honestly say something? (simulation study, Dec 15, 2026)

Script: `research/studies/record_grid_sim.py` (synthetic markets only; the 15 frozen cards enter with their real
windows, goods and score dates, read only). It prints every table below:
`PYTHONPATH=src python research/studies/record_grid_sim.py --records 1000` (about 4 minutes), `--detail` (the weekly
factory in detail, about 4 minutes) and `--frozen 46e720d` (the 15 cards' grades against the grader before this
change). It answers the Dec 15 red team's R19 and P6 (`2026-12-15-redteam-rounds-7-9.md`). The choice is the owner's.

## The decision, in plain words

**Recommendation: design (d), a weekly card factory beside the hand-written cards, read under
`RECORD_RULES = "v3"`.** Every week the factory writes one small card for each good the coach's sell-or-hold rule
calls (about 14 of his 32 gathered goods), from a rule fixed in `research/predictions/factory.yaml` before any data,
and freezes it; the record counts one vote per week, and the quarter-to-year cards stay what they are, his
decisions, each graded once.

What it changes:
1. **Two cards are one vote when a market day lies in both.** Not only when their target windows overlap: a card's
   outcome is the sum of every day's move from its base to its target, and every house and good moves with the game
   (patches, the calendar). Today's rule (v1) counts cards on 114 with long, overlapping spans as separate votes; in
   the simulation that makes its interval too narrow (3-5% false positives where 2.5% is promised) and it says SKILL
   SHOWN for a forecaster with no skill in 1-2% of records.
2. **The factory is a record of its own.** Its weeks never share a day, so 16 scored weeks are 16 votes: about the
   end of May 2027 if it starts Jan 11. One record over both would join every factory week to the long hand cards
   that span it and say nothing.
3. **The hand-written cards' record becomes honest, and therefore slow.** At a quarter to a year ahead, the coach's
   cards always overlap the next ones, so under v3 they stay one vote for years (the 15 frozen cards are 1 cluster,
   as under v2). Each card still gets its own grade, and the play calls their gold.

What it costs, said plainly:
- **It measures week-ahead calls, not quarter-to-year ones.** The owner's Dec 13 direction puts the coach's long
  calls first. No honest rule measures those before about 2030 at two cards a month: a year-ahead call gives about
  one independent vote a year. What can be measured by spring is whether the calls the coach already makes each week
  (sell each day, or hold) beat standing still. The factory does not trade and adds no advice.
- **It needs a run each week inside a 36-hour window** (Tuesday 10:00 to Wednesday 22:00 UTC), a commit of about
  14 small files, and the data branch must hold the Monday. A missed week costs a week and biases nothing: the rule
  and its data, not the outcome, decide what is frozen. The study assumed 15% of weeks missed.
- **Power is modest.** At 16 weeks a real but small edge (r2 0.10: he knows a tenth of the week's move) reads SKILL
  SHOWN in 19-29% of records, a clear one (r2 0.20) in 40-54%; by 52 weeks 54-73% and 89-97%. A rule with no skill
  reads NO SKILL at 16 weeks in 72-81% of records: the factory can also say early that the calls are noise.
- **It is a new module** while new modules are paused until about Jan 11 (Dec 11 reset). It reads nothing until the
  owner says yes, and its first week would be Jan 11 at the earliest.

## The design table

Each record is read on the first day its clusters of scored cards reach 16 (`MIN_CLUSTERS`). "False positive at
the null's edge": the share of records whose 95% interval lies wholly below the true mean vote (nominal 2.5%, one
side of the interval; a SKILL SHOWN at a true mean of 0), for a no-skill forecaster with opinions of his own and
for a forecaster with a sliver of skill (r2 0.05). Power: SKILL SHOWN at that first reading. Two markets: "base" and
"harsh" (below). 1,000 records a cell (Monte Carlo error about 0.5 points at 2.5%).

| design | first verdict (median) | false positive at the null's edge, no skill / r2 0.05: base; harsh | SKILL SHOWN without skill | SKILL SHOWN at r2 0.05 / 0.10 / 0.20 (base; harsh) |
|---|---|---|---|---|
| today: v1 as coded (2 cards a month, windows as they fall) | **Feb 2028** | 4.4 / 4.8%; 3.4 / 5.1% | 1-2% | 7 / 9 / 12%; 10 / 13 / 23% |
| today: v2 as coded | **Apr 2030** (13% never by 2031) | 3.0 / 2.6%; 2.1 / 3.0% | 0% | 4 / 6 / 8%; 9 / 14 / 23% |
| v3 on the hand cards alone | never by 2031 | - | 0% | - |
| (a) target weeks on a fixed grid, v1 | Nov 2027 | 5.1 / 3.6%; 3.1 / 4.1% | 1-2% | 5 / 7 / 9%; 9 / 13 / 19% |
| (a) target weeks on a fixed grid, v2 | Jul 2028 | 2.8 / 2.8%; 2.2 / 2.6% | 0% | 4 / 7 / 11%; 8 / 13 / 19% |
| (b) (a) on all 7 houses, a house-week a cluster | Jul 2027 | **12.1 / 9.6%; 20.3 / 17.8%** | 3-11% | 7 / 7 / 6%; 20 / 24 / 26% |
| (b) (a) on all 7 houses, one cluster per round (the design effect taken whole) | Jul 2028 | 4.4 / 3.5%; 4.2 / 3.0% | 0% | 1 / 2 / 2%; 6 / 10 / 16% |
| (c) factory, weekly, 114 (recommended) | **May 2027** | 3.8 / 3.0%; 3.3 / 2.7% | 0% | 15 / 19 / 40%; 18 / 29 / 54% |
| (c) factory, fortnightly, 114 | Sep 2027 | 3.5 / 2.6%; 2.4 / 2.9% | 0% | 10 / 17 / 33%; 17 / 29 / 55% |
| (c) factory, monthly, 114 | Jul 2028 | 2.8 / 2.9%; 2.1 / 2.7% | 0% | 12 / 22 / 41%; 24 / 40 / 70% |
| (c) factory, weekly, 7 houses, a week a cluster | May 2027 | 4.0 / 3.2%; 3.6 / 2.3% | 0% | 30 / 47 / 72%; 26 / 44 / 67% |
| (c) factory, weekly, 7 houses, a house-week a cluster | Jan 2027 | **13.9 / 11.9%; 19.9 / 19.9%** | 1-6% | 30 / 44 / 59%; 41 / 50 / 64% |
| (d) the mix: (c) weekly beside the hand cards, v3 | factory **May 2027**; hand cards never by 2031 | as (c) weekly | 0% | as (c) weekly |

The weekly factory's false positive, measured again on 4,000 records a cell: 3.2% (base) and 3.3% (harsh) for the
no-skill forecaster, 2.1% and 2.6% at r2 0.05 (each about +-0.3). The small excess for the no-skill forecaster comes
from the skew of his votes (a forecaster with opinions and no skill loses big more often than he wins big, so a run
of quiet weeks narrows the interval). It is reached before the record's guard (the pooled WIS below no_change_spread),
which SKILL SHOWN also needs. Interval on 4-week batch means instead of weeks: 2.5% and 2.8%, for about a third less
power; not proposed.

Readings of the table:
- **(a) helps only under v1, and v1's speed is borrowed.** A grid stops target windows chaining, so v1's count rises
  (Nov 2027), but the cards' spans still overlap for months and the interval is too narrow (3-5%). Under v2 a round
  is one vote anyway (Jul 2028).
- **(b) houses are not replicates.** The same good on two houses correlates 0.3, and every house moves with the game:
  counting a house-week as a cluster gives 10-20% false positives. Taking the correlation whole (one cluster per
  round) is honest-ish but adds no votes. The 7-house factory with one cluster per week is a little too narrow too
  (3.2-4.0%): averaging seven houses leaves the week-to-week regime as the larger part of the noise.
- **(c) the factory's speed is real only because its weeks do not overlap.** Its votes are as independent as weeks
  are. A monthly factory is honest too but speaks in mid-2028.
- **The factory's band must follow the market's volatility.** With a fixed band (the whole archive's spread), the
  vote depends on whether the weeks were calm or wild, and a season of weeks misleads: 4.0-6.2% at 16 weeks and
  5.4-8.4% at 52 (`--detail`). With a band from the last 28 days (factory.yaml `band_days`), 1.6-3.0% at 16, 26 and
  52 weeks.

### The weekly factory in detail (`--detail`, 1,000 records a cell)

| band | interval on | read at | first verdict | false positive, no skill / r2 0.05: base; harsh | SKILL SHOWN at r2 0.05 / 0.10 / 0.20: base; harsh |
|---|---|---|---|---|---|
| fixed | weeks | 16 weeks | May 2027 | 4.0 / 5.0%; 4.2 / 6.2% | 12 / 21 / 36%; 14 / 24 / 36% |
| fixed | weeks | 52 weeks | Mar 2028 | 6.2 / 5.4%; 6.2 / 8.4% | 23 / 37 / 62%; 25 / 40 / 58% |
| follows the regime | weeks | 16 weeks | May 2027 | 2.6 / 1.6%; 2.0 / 2.4% | 12 / 21 / 40%; 16 / 30 / 52% |
| follows the regime | weeks | 26 weeks | Aug 2027 | 2.3 / 2.1%; 2.5 / 2.3% | 17 / 29 / 59%; 22 / 46 / 73% |
| follows the regime | weeks | 52 weeks | Mar 2028 | 2.5 / 2.5%; 3.0 / 2.6% | 29 / 54 / 89%; 39 / 73 / 97% |
| follows the regime | 4-week batches | 16 weeks | May 2027 | 2.6 / 1.7%; 2.2 / 2.1% | 9 / 13 / 23%; 10 / 17 / 29% |

## What v3 is (`RECORD_RULES = "v3"`, src/wowgold/predictions.py)

- **Vote and words: v2's.** Every card votes against no_change re-centred at what was seen at the freeze; SKILL SHOWN
  needs the 95% t-interval on the cluster means below 0 and the cluster-pooled WIS below no_change_spread at the same
  level; NO SKILL an interval above -0.05 that reaches 0; anything else NOT YET; 16 clusters at least.
- **Clusters: spans.** A card's span runs from its base window's first day to its target window's last, extension
  included (`card_span`; score files now carry `span` and `source`; one written before has its target's end plus 7
  days). Cards whose spans share a market day are one cluster, whatever their goods and houses. v3 links everything v2
  links (a shared freeze day lies inside both spans).
- **Two records.** Cards with `source: factory` cluster only among themselves and make `tracks.factory`; the
  hand-written cards make the top-level record, as before, and `tracks.hand`. Under v1 and v2 factory cards are not
  read at all, so nothing changes until the owner says yes.
- **No card's grade changes.** On the 15 frozen cards, 2,000 simulated outcome sets each (30,000, some goods left out
  to exercise VOID): `grade()` is identical to the committed grader at 46e720d under v1, v2 and v3; every score row
  (`score_record`) is identical apart from the two new fields; the v1 and v2 records on one simulated future are
  identical to 46e720d's. The test `test_no_frozen_card_grade_changes_under_either_rule_set` pins the digest under all
  three settings. Clusters on the 15: v1 7, v2 1, v3 1.

## The card factory (src/wowgold/factory.py, research/predictions/factory.yaml)

`wowgold predict factory --month YYYY-MM` reads the rule, and for each week of the month whose freeze window is open
(the Monday has closed, Wednesday 22:00 UTC has not passed, the data branch holds the Monday):
- runs `hold_sell.assess` on the Monday (the coach's reading: 14 valid days, seven houses, the raid exception);
- writes one card per good it calls SELL DAILY or HOLD to `research/predictions/factory/<YYYY-MM>/F<Monday>-<good>.yaml`:
  the Monday's median against the Saturday-Sunday median on 114, q50 = the drift carried 5 days (within +-0.3), the
  band +- the 10/90 half-width of 5-day changes of that good on the seven houses in the 28 days to the Monday, scored
  against no_change with the same band; the rule's hash, the call and its numbers are in the card;
- runs `predictions.freeze` on it (the month's own freeze.sha256 and LOG.md), and logs the week's reading, including
  the goods it made no card for.
Every number comes from daily rows up to the Monday, so anyone can rebuild a card from the data branch and check it
(`factory.build`): the same data and rule give the same bytes. The rule is copied into the month's directory with its
first card; a different factory.yaml is refused while that month has cards (a new rule starts with a new month).
A week whose window closed with no run is logged once as missed. Scoring: `wowgold predict --dir
research/predictions/factory/<YYYY-MM> score <id>`; `wowgold predict summary` counts the factory's cards and, under
v3, prints its record.

The valid day is looser than the hand cards' (12 hours and 8 listings, not 18 and 12), because a one-day base on a
day the Mac slept (Dec 7: 15 hours) would otherwise lose the week.

Run on a copy (not committed; no factory card exists in this branch): on Dec 14 the command reports December's
weeks (Dec 7 missed, Dec 14 waiting for its Monday to close at 10:00 UTC Dec 15, Dec 21 and 28 waiting) and writes
nothing. With the clock set to Dec 8 12:00 UTC on a copy of the data branch, it froze 14 cards for the week of Dec 7
(9 HOLD, 5 SELL DAILY of 32 goods; 18 NO EDGE made none), and refused a run after factory.yaml changed.

## Honest first-verdict dates

| rules | cards | first verdict |
|---|---|---|
| today, v1 (the default) | the hand cards at 2 a month | about **Feb-Mar 2028**, with a too-narrow interval |
| v2 as coded | the same | about **2030**; 13% of futures not by 2031 |
| v3 | the hand cards | **not by 2031**: at a quarter to a year ahead their spans always overlap |
| **v3 with the weekly factory (recommended)** | the factory's own record | about **end of May 2027** if it starts Jan 11 (mid-May from Jan 4); 16 weeks |

"The first score Feb 25, 2027" is the first card's grade, not the record's first word.

## Method

- **Market.** Daily log prices of 40 goods (8 categories of 5) on 7 houses, Dec 2026 to Mar 2032, one random walk
  per good and house whose daily move mixes a game-wide shock, a house shock, a category shock on every house, a good
  shock on every house and its own: shares 0.10 / 0.20 / 0.10 / 0.10 / 0.50 ("base": the same good on two houses
  correlates 0.3, two goods on one house 0.3, as measured, REDTEAM-2026-12-14b S3), daily sd 0.025-0.045 (a card's
  band of 0.4-0.6 at 3-9 months, as the frozen cards'). Volatility moves together for every good: log volatility
  AR(1), 0.98 a day, sd 0.4. "Harsh": shares 0.25 / 0.10 / 0.15 / 0.05 / 0.45, volatility sd 0.6, the game-wide shock
  trending (AR(1) 0.3 a day) and a category jump of sd 0.15 on every house about every 60 days. A window's value is
  the mean of its days' log levels.
- **Hand cards.** The 15 frozen cards, then from Jan 4, 2027 one freeze day a month with 2 cards of 1 to 4 goods on
  114, horizons drawn from the 15's, a 7-day target window; (a) puts each on the nearest free Monday-Sunday week.
  Clusters are counted by the code itself (`predictions.cluster_groups`, checked on the first 50 records of each
  design) or, for (b), from (a)'s clusters per house or per round.
- **Factory.** From Jan 4, 2027, one card per good called (32 goods, each called with probability 0.45) per period; a
  period missed with 0.15, a card void with 0.05. Weekly: base Monday, target Saturday-Sunday. Fortnightly: base
  Monday, target the next week. Monthly: base the 1st, target the 22nd-28th.
- **Forecaster.** He knows a share r2 of each card's outcome variance; his band is honest for the rest at his
  long-run volatility (the factory's: at the volatility of the 28 days before the base, where named); half of his
  errors are shared by every card frozen the same day. The no-skill forecaster has opinions of his own (sd 0.3 of the
  outcome's, half shared). A card votes the median over its goods of log(WIS_card / WIS of no_change with its band).
  Nothing was seen before the freeze (the vote's symmetry was the Dec 14 study's question), so v1's vote is v2's.
- **Reading.** On the first day the scored cards make 16 clusters: the 95% Ibragimov-Mueller t-interval on the
  cluster means (`research_stats.t_ppf`), the pooled guard, v2/v3's words. The truth for the interval is the mean of
  the records' mean cluster votes. Seed 20261215.

## Caveats

- The market is a model. Its volatility regime is the largest effect on honesty found here; real regimes (raid
  unlocks, hotfixes) may last longer than 0.98 a day, which a 28-day band follows less well.
- The factory's skill is unknown. The sell-or-hold rule's own call record (Dec 5-13, in-sample) is not evidence of
  r2; the table gives the power at each r2.
- 16 weeks are one season. A SKILL SHOWN in May 2027 says the calls beat standing still from January to May; the
  record keeps reading after that, and the 52-week line is the stronger one.
- `against: control` cards: v3's span rule does not read the control; no frozen card is one (R20 still stands for
  v2 and v3's standstill).
- The hand cards' record under v3 will read NOT YET for years. That is the honest reading of a quarter-to-year
  record at this pace, not a fault of v3: the alternative rules give a verdict by counting correlated cards as
  separate votes.
