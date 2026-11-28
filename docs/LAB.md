# The Gurubashi Arena (the lab)

_The owner's idea (2026-11-28): instead of learning only from the few wagers made with real gold, run a large
population of simulated traders, each with its own strategy, let them trade every day on the real market data,
score them over time, and breed better strategies from the ones that keep winning._

Nothing in the arena spends gold or touches the game. It reads the same auction data as the rest of the toolkit.
Code: `src/wowgold/lab/` (panel, genome, signals, engine, evolve, arena). Config: `config/lab.yaml`.

## The cast
- **Challengers** (720, constant): a strategy family plus its settings (what it buys, how much, when it sells), and
  100g of imaginary gold.
- **Murlocs** (96): the same kinds of orders with random entries. They are the luck line: a challenger that can't
  beat them is just lucky. Never retired.
- **Hoard Keepers** (8): buy the 20 biggest markets of a group on day one and hold. What doing nothing made.
- **Trade Princes** (3): buy what at least 2, 3 or 5 of today's top 10% bought, with the median of their exits.
- **Gladiators**: challengers whose record since they were first crowned beats the murlocs on days they hadn't seen
  when they were picked. A scout report asks whether to hire one; a hired Gladiator's picks become wagers with a
  stake of the War Chest, and it is never retired while hired.

| Family | Buys when | |
|---|---|---|
| Bargain Hunter `dip` | the price sits k robust deviations under its n-day median | dips revert |
| Vulture `drop` | the price fell d in 1-3 days | crashes bounce |
| Bottom Feeder `laggard` | it's the worst q of its group over n days | cross-section reversal |
| Windrider `trend` | the price rose m over n days | trends continue |
| Frontrunner `leader` | it's the best q of its group over n days | cross-section momentum |
| Gatecrasher `breakout` | the price clears its n-day high by b | new highs run |
| Prospector `scarce` | listings fell under s of their median, price hasn't moved | scarcity shows later |
| Tidecaller `flood` | listings jumped f x and the price fell d | floods overshoot |
| Rumormonger `demand` | sales jumped r x (API days), price hasn't moved | demand shows later |
| Quartermaster `event` | an event that lifts its tags (priors) is d1-d2 days away | run-ups |
| Timekeeper `weekday` | it's weekday wb; sells on weekday ws | the weekly cycle |
| Darkmoon Seer `forecast` | the Ledger's own logged forecast promises f in h days | does our model pay? |
| Pawnbroker `floor` | the price is within f of what a merchant pays (under it when f < 0) | capped downside |

Every challenger also carries an item group, a price band, a minimum of listings, take profit (or "back at the
median"), stop, longest hold, buy-limit premium, size, most open bets, decision cadence, patience and a pick order.

## Market and fills (no peeking, no free lunches)
- One bar per market day per item: the typical price (API: the day's average market value; scan days: the
  midpoint of the day's lowest prices), listings, sales when the API measured them. Days run without gaps.
- Tradable on a day: seen that day and on 4 of the last 7, at 5c or more.
- An order placed at the close of day t fills on a later day d (until it expires) when d's typical price is at or
  under its limit, at that price (+3% on scan days), taking at most 10% of what's listed.
- A position bought on day d sells from d+1: at its target when the price reaches it; at 97% of the price once its
  stop or last day comes (then it keeps selling); at most a quarter of the day's sales per day.
- The merchant floor: a vendor always pays the item's sell price, no cut, no deposit, any quantity. Forced sales and
  marks never go under it; something bought under it is sold to a merchant the next day. Floors from the game client
  or Blizzard's API are trusted; floors from the Classic-era dataset only while the market hasn't sat under them on
  more than a quarter of the days seen so far (Forever changed many vendor prices).
- Deposits (15% of the vendor price) are lost only on days a listing is up and doesn't sell: near the target, or
  while selling out. Every AH sale pays the 5% cut.
- Tested: stepping one day at a time (saving and reloading in between) gives exactly the same arena as stepping the
  whole history at once. The only hindsight is cleaning: Auctionator scan days that caught only a few expensive
  listings are blanked using the days around them (API days need no cleaning).

## Scoring and seasons
- Equity is marked every day. **Steadiness** (fitness) = mean daily log return / its deviation (at least 0.2% a
  day) x sqrt(days), over the last 28 days: steady gains score high, one lucky jump doesn't.
- **The murloc line**: the murlocs' 95th percentile. Judged challengers (a week old and have traded) above it beat
  luck; about 5% would by chance alone, so the share above it is what to watch, per family.
- **Seasons** every 7 days: the top fifth are crowned elites (their record from then on is the honest one); the
  bottom half of those old enough to judge retire (idle ones first; every family keeps 12); replacements are
  mutations (60%), crossovers of elites of one family (25%) and fresh explorers (15%). Seeded by the season number.
- **Can it see the future?** Each season compares how last season's elites did since then with the murlocs, and the
  rank correlation between last season's steadiness and the next week's return.

## Storage (data branch, `arena/`)
`meta.json`, `population.jsonl` (rewritten at seasons), `books.csv` and `open.jsonl` (daily), append-only
`equity/YYYY-MM.csv`, `trades/YYYY-MM.csv`, `retired.jsonl`, `seasons.jsonl`, `days.csv`, and `last_season.json`.
Everything is a function of the daily data and the seed, so a lost state can be rebuilt by replaying.

## Where it shows
- Dashboard: Arena page (`lab.json`): the murloc line, the yardsticks, leaderboard, Gladiators, families, Trade
  Princes, today's picks, seasons.
- Scout reports: `lab_promote` (hire) and `lab_release` findings; accepting edits `config/lab.yaml: promoted`.
- Wagers: hired Gladiators' orders at the latest close become wager cards (kind `arena`).
