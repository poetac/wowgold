# The lab: a tournament of simulated betters

_The owner's idea (2026-11-28): instead of learning only from the few bets made with real gold, run a large
population of simulated "betters", each with its own strategy, let them bet every day on the real market data,
score them over time, and breed better strategies from the ones that keep winning._

Nothing in the lab spends gold or touches the game. It reads the same auction data as the rest of the toolkit.

## Betters
A better is a **genome** (a strategy family plus its parameters), a **bankroll** (100g of imaginary gold) and a
**book** (open positions, closed trades, daily equity). Families:

| Family | Buys when | Idea |
|---|---|---|
| `meanrev` | the price sits k robust deviations under its N-day median | dips revert |
| `momentum` | the price rose more than m over N days | trends continue |
| `breakout` | the price clears its N-day high by b | new highs run |
| `supply` | listings fell under q of their N-day median while the price hasn't moved | scarcity shows in price later |
| `glut` | listings jumped and the price fell hard | floods overshoot |
| `event` | an event that moves the item's tags is d1-d2 days away | run-ups before raids and holidays |
| `weekday` | it's a given weekday (buy) for items in a group, selling on another weekday | the weekly cycle |
| `forecast` | the toolkit's own forecast promises more than f (live only) | does our model pay? |
| `random` | a coin flip says so, on a random item of its group | **control**: what luck looks like |
| `index` | always: holds an equal-weight basket of the busiest goods | **control**: the market's own drift |
| `council` | at least v of the current top 10% agree on an item | the crowd of winners |

Every non-control genome also carries an item **group** (herbs, leather, cloth, ore/bars, fish, raid
consumables, leveling materials, enchanting, everything), a **price band**, a minimum number of listings, an
**exit** (take profit, stop loss, longest hold) and **sizing** (share of equity per bet, most open bets).

## Market and fills (no peeking, no free lunches)
- One bar per market day per item: lowest listing (`low`), typical price (`typ`: the day's average market
  value; for Auctionator scan days the midpoint of the day's lowest prices), listings (`qty`), sales when known.
  Scan days that only caught expensive listings (see `auctionator.scan_outliers`) are blanked, so no strategy can
  "sell" into a price that wasn't there.
- A decision at the close of day t uses data up to t only. Orders fill on day t+1 or later.
- Buy: a limit at `typ_t x (1 + premium)`; fills if the next day's lowest listing reaches it, at the limit (never
  cheaper). Size: at most 10% of what's listed, and at most the better's share of equity.
- Sell: at the take-profit price on the first day the typical price reaches it; at the typical price when the stop
  is hit; at 97% of the typical price when the hold runs out. The AH keeps 5%.
- A day without data for an item fills nothing for it; positions wait.

## Scoring
- Equity is marked to market every day (open positions at 97% of the typical price, after the cut).
- **Fitness** = mean daily log-return / its standard deviation x sqrt(days): a t-statistic that rewards steady
  gains over lucky ones; an idle better scores 0.
- **Luck band**: the same statistic for the `random` controls. A better counts as skilled only above the 95th
  percentile of the controls, with at least 10 closed trades. With hundreds of betters, some always look good by
  chance; the controls say how good chance looks.
- Results are split into **backtest** (days before the better existed, used only to seed it) and **live** (after
  it was born). Promotion uses live results only.

## Evolution
Every 7 market days: rank the non-control betters by live fitness (backtest fitness for generation 0);
keep the top 20% as elites; replace the bottom half with mutated copies and crossovers of elites (same family);
add 10% fresh random genomes so new ideas keep entering; retire the rest with their record kept. Controls are not
evolved. All randomness is seeded by the generation number, so a generation can be rebuilt exactly.

## What comes out
- A leaderboard, the luck band, equity curves, family x group results ("what works where") and the council's picks
  on the dashboard's Lab page.
- A research finding when a strategy has beaten the 95th percentile of luck on live data for two straight
  generations: "promote it". If the owner accepts, its picks appear among the bets (still paper-traded, still
  inside the play-money rules).

## Storage (data branch, `lab/`)
`population.json` (genomes, lineage, status), `state.json` (cash, open positions, pending orders, last day),
`trades/YYYY-MM.csv` (closed trades), `equity.csv` (daily equity of living betters), `generations.jsonl`
(one line per generation: luck band, elites, champion).
