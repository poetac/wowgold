# Decisions

Append-only. Newest last. Each entry: date, decision, why, alternatives considered. Assumption changes that come
from research updates are logged in `research/decisions.jsonl` instead.

## 2026-11-27: project scope (owner answers)
- **Bet types first:** event holds, swing trades, crafting & cooldowns. Cross-house arbitrage is detected (anomalies)
  but not a focus.
- **Inventory:** custom addon + automatic Mac sync (launchd). Owner approved installing it for him.
- **Audience:** owner's edge first (Horde Normal US); public but not promoted; generalize later.
- **Time budget:** ~10 minutes a day: the plan is a short checklist.
- **Alerts:** Discord webhook.
- **Mount first:** bets never touch the riding reserve.
- **Play money:** 5g carve-out (owner asked for 1-5g; we chose 5g so 6-10 small bets can run at once), ≤1g per bet,
  ≤25% wild. Every suggestion is paper-traded.
- **Research updates** with accept/ignore are the only way assumptions change; triggered weekly, on demand, or in a
  Claude session.

## 2026-11-27: data source = Blizzard's Forever web API
Undocumented but stable since ~Nov 6: `dynamic-forever-us`, `/data/wow/ruleset/2/auctions/114` (+`/commodities`).
House map from Erorus (Blizzard API forum). Alternatives: third-party sites (no bulk export, unstable, terms),
TSM (no Forever build at launch).

## 2026-11-27: storage = git `data` branch + Actions cache + release archives
Append-only text in git keeps history small via deltas and makes data readable by anyone (and any future session).
Hourly rows only for tracked items on the primary house (1,500) and Blackwater (300); daily rollups for all items on
seven houses; the full hourly book of every item goes to monthly releases. Previous snapshot and the day's
accumulator live in the Actions cache (losing it only costs one hour of sales estimates).
Alternatives: SQLite in releases (whole-file rewrites), external DB (accounts, cost).

## 2026-11-27: sales inference rules
Forever's AH is retail-style. Commodities fill from the cheapest unit up (newest first at equal price), so consumption
from the bottom is a sale and anything vanishing above a surviving cheaper listing is a cancel. Listings with SHORT or
MEDIUM time left that vanish count only toward the upper bound (they may have expired between hourly snapshots).
Relist detection requires the same quantity *and* price (stacks of 20 are too common to match on quantity).
Validated on the simulated market: true sales fall inside [lo, hi] for most items.

## 2026-11-27: forecasting = calendar × tag priors, not ML (yet)
Forever is three weeks old; there is no history to train on. Priors from past launches are explicit, editable and
scoreable. Every forecast is logged and graded; the research loop revises priors from evidence. An ML layer can come
later as a challenger once there are a few months of scored forecasts.

## 2026-11-27: addon design
Read-only (posting/buying stay manual and ToS-safe). Writes everything each session and lets the server merge, because
the Forever beta failed to read SavedVariables back (the bug appears fixed at launch: Auctionator's 4 MB database
persists, but the design doesn't depend on it). Data flows back in via a generated `WowGold_Data.lua` the game loads at
login.

## 2026-11-27: Mac sync = launchd + GitHub contents API + Keychain token
macOS built-ins only (no Python on the Mac). The folder-access approval for `~/Library/LaunchAgents` was refused by
the session's safety classifier, so the agent ships in `_forever_/WowGoldSync/` with `install-agent.sh` for the owner
to run once.

## 2026-11-27: dashboard
Static GitHub Pages, no build step. Night-indigo surfaces, parchment ink, coin-colored money units (the one bold
element), Atkinson Hyperlegible for reading on a phone outdoors. Charts follow the dataviz method; series colors
validated (blue/orange, both modes). See docs/DESIGN.md.

## 2026-11-28: use Auctionator, don't rebuild it (owner's request)
Auctionator already scans, keeps prices, searches, sells and runs shopping lists. WowGold keeps only what
Auctionator doesn't do: the ledger (sales, purchases, cancels from hooks and mail), cross-character holdings,
forecasts, bets and the plan. Integration points: (1) its price database and posting history are imported as a
backfill (`wowgold auctionator import`, `src/wowgold/auctionator.py`); (2) the addon uses only Auctionator's public
`Auctionator.API.v1` (prices, exact searches, shopping lists with max price and quantity), never its internals;
(3) the Mac sync uploads Auctionator.lua to a replaced release asset at most every 6 hours, because it is ~4 MB,
changes on every scan, and would bloat git history. Auctionator prunes prices after 21 days, so these imports are
the only record of the weeks before the API collector runs. Auctionator's "min" sits a little below our cheapest-15%
"mkt"; overlapping days rescale the backfill per item (clipped 0.8-1.5).

## 2026-11-28: names without the Blizzard API
Old items: the open `wow-classic-items` dataset (npm, MIT, Nakroma 2019-22) for names, classes, vendor prices and
Classic recipes. Forever's new items (ids 200000+): the addon asks the game client (`GetItemInfo`, read-only) for
the ids the toolkit lists as unnamed. Precedence in `static/items.jsonl` (newest line wins): Blizzard API > client >
dataset. The dataset's vendor price only exists for NPC-sold items, so it doubles as "an NPC sells this": such items
are never bets and never inherit demand tags (vials, threads, dyes).

## 2026-11-28: bets and alerts on daily backfill data
Swing trades now need a real range (b75/b15 <= 2.5), 3+ days of data, 20+ listed (50+ when sales are only
estimated), no gear or recipes, and no falling knife (7-day change > -25% and model drift > -6%/wk). Event holds keep
4 of the 10 best-bet seats (they lost every tie to short swings because of the horizon penalty). Spikes alert only
for held or curated items; supply alerts need a real market. Elixirs are no longer auto-tagged raid consumables
(most are utility); raid use comes from the curated universe.

## 2026-11-28: history knowledge base and the news watcher
`research/history/` records every fresh WoW economy since 2004 with sources, the cross-launch patterns, Forever's
facts and its first three weeks measured from the backfill. Assumption changes from it went into research update
20261128-0042 for the owner to decide (rule 5), not into config directly. Research updates now include new posts from
four news feeds that mention Forever and an economy word (prompts only, no patches). Config files were normalized
once to the round-trip format (indent 2/4/2, no wrapping) so accepted findings change only their own lines.
Gold-seller prices are recorded only as a historical measure of gold scarcity; nothing tracks or recommends them.

## 2026-11-28: scheduled research sessions; no manual bets yet
The owner asked for a weekly research session. A scheduled Claude session (Sundays) runs the full market research
update unattended: data findings, web research the CI job can't do, event studies once an event is 5+ days old, a
scratch-copy validation of every patch, one decision issue. Findings still wait for the owner (rule 5). The Actions
weekly job became a Monday fallback so there is one issue a week. The three bets seeded from earlier chats were
removed: the owner has made no bets, so the ledger starts empty and only paper trades exist.

## 2026-11-28: AH Ledger is a reference, not a data source
ahledger.com has the deepest shared Forever price history, but its terms (from Dec 10, 2026) forbid keeping API
responses past their cache time and require a paid Data licence for archives, datasets or models built from the
data. The toolkit is a public archive plus forecasting models, so it never imports or stores AH Ledger data. The owner
can use AH Ledger directly; docs may quote a few figures with the credit "Prices from AHledger (ahledger.com)".
Its population CSVs come from Blizzard guild rosters: we can build our own from the official API instead.

## 2026-11-28: farm and craft advice only for what the owner can reach
The first farm lists were all endgame (Black Lotus, Devilsaur Leather) for a character saving for the level-40
mount. Each profession now has a reach: the synced skill rank and that character's level (settings `owner.reach`
until the addon syncs). Things beyond it are left out of the farm, cook-or-sell and craft lists and of craft bets;
without a reach every row says what it needs instead of guessing. Requirements come from Classic 1.12 (herb skill
table; skinning skill from mob level; fishing skill from the fish's zone level with lure slack); Forever may move a
few, and the synced rank decides. A "Worth leveling toward" block shows what +50 skill would open, so the owner
can judge whether leveling a profession pays. Mob-drop scales and feathers are no longer called skinning, and junk
fish are valued at what a vendor pays until real AH sales are seen.

## 2026-11-28: cooldown crafts at Forever's cooldowns
Profit per day for cooldown recipes is one craft per cooldown (Mooncloth 95 h, Arcanite 47 h, Salt Shaker 71 h,
essence transmutes 23 h; Forever trimmed an hour from Classic's), not up to 20 a day. Source: Wowhead's Forever
data as reported by timesaver.gg on Nov 12 (research/history/forever.md).

## 2026-11-28: no failing runs while Pages is off
With Pages off, every collect run (every 20 minutes) ended "failed" on the deploy step alone and could email the
owner. The workflow now checks Pages first and skips the deploy with a notice; a run fails only for real pipeline
errors.

## 2026-11-28: market index from scans; drift from scans only if the owner accepts
The market index needed hourly days, so with only Auctionator data it was empty and the dashboard had no market
context. Scan days now count when the scan covered at least half the usual basket (partial scans of a few items
moved the index on composition alone). The index covers trade goods, consumables, reagents and gems only (a
40,000g War Hammer that never sells was its heaviest member) and moves scan days by the day's lowest price, which
partial scans can't inflate. Using that index for the forecasts' market drift would change every
forecast, so it stays a choice: `forecast.drift_from_backfill` is false, and the research loop proposes turning it
on with the index as evidence (rule 5: assumptions change through research updates).

## 2026-11-28: partial Auctionator scans are outliers, but only upward and never today
Auctionator's daily minimum comes from whatever the owner scanned that day; a quick search that missed the cheap
listings records a minimum several times the real one (Icecap: 44s on a 12s day). Those days stretched the 7-day
range, so ordinary prices looked like "the bottom of the range" and produced swing bets, and they made volatility
and forecast bands huge. A scan day is now ignored for the range, volatility and changes when it sits more than
3 robust deviations (and more than 42%) above a centered 5-day median of that item. Only upward: a cheap price
that was seen was really listed. The latest day is never dropped, so a real spike today still raises an alert.

## 2026-11-28: first research update decided (issue #1)
The owner decided in a session: accept the raid-consumable decay, the smaller fire-resistance run-up, the
leveling-material rise, the scarce-material path, the respawn-change profile, Small Eggs at Winter Veil and demand
tags for endgame materials; ignore confirming Winter Veil (no official Forever date) and moving the 2027 dates. On
the 37 derived raid tags he asked for all of them unless there was a real downside; there was one for 16 leveling
materials (a Dec 9 run-up and the raid decay on herbs that follow leveling), so those were split out and ignored.
Market drift from the scans: "not yet". Two rules came with it: a tag the owner turned down for an item is never
proposed again, and an ignored data finding rests 14 days before it can come back.

## 2026-11-28: an event bet needs the event
After #04, leveling herbs forecast a slow rise to February, and the event-bet logic called that "driven by the
Dec 9 raids" because a raid tag touched them. Forecasts now split the move to the best target into an event part
and a trend part; event bets need the event to do at least half of it. Trend rises become at most two wild-trend
bets that name the trend.

## 2026-11-28: profession routes are data, priced live
The owner chose "a plan for the Mage's Tailoring to Mooncloth" as the next build. A static guide would be stale in
a week (cloth and Mooncloth prices move 10% a week), so the route is data (`config/routes/tailoring.yaml`, taken
from Wowhead's Forever guide because Forever moved recipe colours and Classic routes don't fit) and the pipeline
prices it every run from the character's synced skill. Bolt steps count their cloth once, in the steps that use
the bolts. The payoff shows today's price and two lower prices, because Mooncloth will fall as tailors reach 250.
Other routes (Cooking for the main, say) are one more YAML file.


## 2026-11-28: the Gurubashi Arena (the owner's "betters" idea)
Hundreds of simulated strategies trading the real data teach faster than a few real wagers, if luck is controlled.
So: a fixed population of 720 challengers in 13 families, judged against 96 murlocs (random entries under the same
rules) rather than against zero; steadiness (a t-statistic of daily returns) rather than total return, so one
lucky jump doesn't win; weekly seasons that crown elites and retire the bottom half, with every family keeping a
floor so a bad week can't wipe out an idea; and the honest record is what an elite does after it was crowned.
Fills are pessimistic (the day's typical price, 10% of listings, the cut, deposits when listed) and nobody sees a
later day: the tests step the arena day by day with saves in between and require the same result as one replay.
Idle challengers aren't judged and retire first: a strategy that never trades teaches nothing. Hired Gladiators
need the owner's yes (rule 5), and their picks still live inside the play-money caps (rule 2).

## 2026-11-28: the merchant floor, and which vendor prices to trust
A vendor always pays an item's sell price, so that price caps losses and any AH listing under it is free gold. But
Forever changed vendor prices of many crafted items at a reset (Iron Grenade), and the Classic-era dataset showed
fake "flips" (901 Glowing Scorpid Blood at 12s against a stale 20s 80c). Trust order: the game client (the addon
records `GetItemInfo` sell prices) > Blizzard's item API (re-read after each weekly reset, changes logged and
alerted) > the dataset, which counts only while the market isn't persistently under it. A flip is a few listings
under the price; when most of an item's units sit "under" it, the price is suspect, not the market.

## 2026-11-28: wager cards say chance, upside, bad week, expected gold and trust
The owner wants to know confidence and upside/downside for each bet. Heuristic confidences (0.3 for every wild bet)
were replaced by simulation: 2,000 paths following the forecast's median path, a random walk for the spread that
grows with time and one draw per path for the level spread (treating that spread as daily noise made every long
horizon look like both a double and a halving). Event priors are believed only as much as their confidence (a
mixture with "the event does nothing"), so an untested prior can't make a wager look riskless. Trust /100 adds what
the chance can't: price history, liquidity, how tested the idea is, the source's record. Long shots aim at
doubling; the Black Market cap is context, said once. Stakes: edge x source weight from the training dummy (shrunk
by 10 imaginary break-even trades), 1g per wager, long shots at most a quarter, tryouts for new sources.

## 2026-11-28: Goblin Ledger
The owner asked for WoW-flavoured names. User-facing only: Goblin Ledger, Quest Log, wagers, War Chest, training
dummy, scout reports, Alarm-o-Bot, the Gurubashi Arena (challengers, murlocs, Trade Princes, Hoard Keepers,
Gladiators, seasons), Nixxle the bookkeeper. Code, data paths, the addon folder, SavedVariables and `/wowgold` keep
their names, because the Mac sync and the data branch depend on them.

## 2026-11-28: steering from the phone and the game goes through one inbox
Discord (Nixxle) and the addon's Quest Log both write decisions to `inbox/decisions.jsonl` on the data branch;
one processor applies them (research accept/ignore through the normal research path, wager place/skip to
`ledger/wager_decisions.jsonl`, three whitelisted settings). Only `DISCORD_OWNER_ID` can change anything. The bot
polls by REST from Actions (no hosting to run); `.jsonl` files merge by union so two workflows can append.

## 2026-11-28: a heartbeat from the Mac
GitHub never fired a scheduled run on this repository (all workflows active; new repositories get the lowest
priority in its cron queue). The Mac sync already holds a repo token, so it sends `collect-tick` (~15 min, a full
collection) and `nixxle-tick` while the Mac is awake, and collect wakes Nixxle after each run. The GitHub schedule
stays as a backup.

## 2026-11-28 (night): red team, and what changed because of it
Three fresh-eyed reviews (quant, engineering/security, product) and four research memos (storage and alts, launch
history into wagers, every data source, state-of-the-art strategy selection) ran overnight; their reports live in
the session's scratch space and their findings are folded into the decisions below. The rule we hold ourselves to:
a number shown to the owner must be the one a real order would have produced.

## 2026-11-28: the training dummy only counts what a real order would have done
Paper trades assumed every entry filled and called a target "hit" the first hour the lowest listing touched it; half
the trades "bought" below the market and crafts the owner can't make "hit" at a lone 60g Mooncloth listing, giving
crafts a +1963% record that would have earned them the biggest stakes. Now: a trade fills only when the lowest
listing reaches its entry after the suggestion; a hit needs the lowest listing at the target in consecutive snapshots
and units sold (someone paid that much); expiries close at the lowest listing around their date and are frozen
(`learn/paper_closed/`); one paper trade per idea until it resolves; crafts outside the synced skills are void;
averages cap one trade at +200%. A source's record counts independent results (one per item and week).

## 2026-11-28: wagers live in lowest listings, with calibrated, fat-tailed odds
The cards simulated the typical price (the cheapest 15% of units) while the owner buys at the single lowest listing,
so the gap was booked as instant profit ("100% any profit, 100% doubles" on Thorium Shells, 35c real vs 90c
typical). Now entries, targets and exits are all lowest listings: a robust anchor (median of today's lowest, the
week's median lowest and the typical price), forecast targets scaled into that space, one-off cheap listings routed
to a "bargains" list (never multi-day wagers). The path is a random walk plus a passing deviation that halves daily
plus daily noise, with Student-t shocks, a Black Market cap, a market move and event outcomes shared by all cards;
the parameters were fitted on the Nov 6-27 history (touch chances' Brier 0.229 -> 0.213), forecast bands are 1.35x
wider (they held 61-70% of outcomes, not 80%), and event uncertainty is no longer counted twice. Stakes: quarter
Kelly on the simulated edge x source weight, 40% of the chest per event at most, tryouts until 10 independent
results with a confidently positive average, nothing under 20s expected (not worth his minutes). The odds check
grades every due card (an unfilled one is a miss) with a calibration z-test, after 50 votes over 4+ weeks.

## 2026-11-28: owner decisions
Riding goal 90g (Forever: 100g with the first mount included, 90g at Honored with Undercity). The War Chest waits
for riding (`capital.play_money.paused_until: riding40`): no real stakes, every card still paper-traded, so the
record builds and the War Chest opens with `mount done`. The repo stays public, game data and play times included;
laptop and personal identifiers (the owner's name and email on Mac sync commits, the reversible account alias, Mac
paths) are removed. The research update of Nov 28 06:30 was accepted in full: the Darkmoon Faire (+55% on days 2-3,
dates = the Monday after the first Friday, turn-in list fixed), Winter Veil eggs peak on day 2, crafted tier
materials rise slowly after the Dec 9 raids, six scout wagers (paper-traded for now), the scans' market drift, 13
raid reagents tagged, and the Blackmaw gold faucet and dungeon cap recorded as market events.

## 2026-11-28: Forever's own client tables are the merchant floor's second source
wago.tools publishes Forever's client tables (product `wowf`) per build, and its robots/llms.txt allow the `/api/`
and `/db2/{table}/csv` paths. They reproduced every known vendor-price change with its date (Iron Grenade Nov 13,
the rogue poisons going to 0 on Nov 25), name 1,210 of 1,213 commodities seen on Horde Normal, and lifted trusted
merchant floors from ~1.7k to 12,141 items. Trust order: the owner's client (addon) > client tables by build >
Blizzard API > the Classic dataset as a soft floor only; a price of 0 means no floor.

## 2026-11-28 (overnight): wave-2 red team, and what changed because of it
Four fresh reviewers (money paths, the owner's seat, ops/security/terms, the research findings) found real bugs and
most were fixed before morning:
- **Money:**
  - forecasts are moves from their own (12-hour) level, never prices beside today's;
  - each purchase counted once (the AH buy and its "Auction won" mail are twins within the mail's 30 days);
  - auto-linked bets close when their units are sold, so the War Chest's exposure is what's still held;
  - paper trades cost the listing they take, not their limit;
  - a bare number is copper everywhere;
  - daily-row fills only on days after the suggestion;
  - the wagers step really excludes what he gathers (an argument-order bug had disabled it silently).
- **The plan:**
  - an open wager is held until its target or date, and says so when today's forecast falls well short;
  - one wager card per item;
  - Bags values at the lowest listing;
  - farm values are capped at 1.5x the 7-day median (a one-hour buyout priced the farm step).
- **Security:**
  - the Mac sync's inert() check rejects CR/NUL and `--[` comment lines (Lua runs code hidden there);
  - `set capital` can't replace the owner's rules;
  - findings apply all or nothing;
  - Discord decisions say "owner";
  - deliver() failures can't make every run repeat itself;
  - test fixtures use made-up account folders.
- **Not done, owner's call:** scrubbing his account folder names from git history (needs a force-push), and the
  weekly history squash (an automated force-push of the data branch: the session's attempt to ship it was blocked as
  destructive automation, so it waits on branch `weekly-squash` for an explicit yes).

## 2026-11-28 (overnight): the wager model keeps its shipped shape until API-era cases are gradable
The calibration harness (docs/MODEL.md) fitted df 3, a 0.4 daily-noise cap and more volatility shrink on Auctionator
scans, and they scored better out of sample on scan-graded cases. About a third of scan variance is measurement
noise, though, and the fitted shape lifted 60-day long shots by 20-30 points (Pyrite 44% -> 73%). So the shipped
shape stays. Fill and doubles maps ship; they lower both log loss and Brier in both periods and apply only up to the
5 days the backtest graded, with knots capped at the fitted range. The hit chance gets no map: its miscalibration
flipped sign between the two weeks. Cards past 5 days say "odds untested". A refit finding appears when the live odds
check drifts (|z| > 2, 50+ votes, 4+ weeks).

## 2026-11-28 (overnight): Arena v2 opens on API prices only
The v1 Arena ran on scans as a warm-up; scans and the API measure prices differently, so v1 is archived in
`arena/v1/` and v2 opens after 7 full API days (about Dec 5). Every challenger trades beside three twins that copy
its order days, count, exits and money at risk on random look-alike items. "Beats luck" means beating the twins'
placebo 95th percentile with p < 0.05 (Efron's empirical null). Gladiators must pass a forward test on e-values
(evidence of 10 to 1). On null markets nothing passed (2.6-4.4% "beat luck", 5% expected by chance); on planted
edges 11 did.

## 2026-11-28 (overnight): a session can leave the owner a note
`docs/notes/YYYY-MM-DD-*.md` is posted once by Nixxle (split under Discord's cap, remembered in state/discord.json,
only notes from the last 3 days). It is public like the rest of the repo, so notes carry no personal identifiers.

## 2026-11-28: raw rows on a rolling 30 days, everything derived kept
Blizzard's API terms ask that API data be refreshed or deleted within 30 days. The owner asked whether the raw data
could be hashed or encoded to keep it longer; it can't (it is the same data in another form), so the owner chose:
raw rows on a rolling 30 days, everything computed from them kept for good. Hourly rows leave the tree after 30 days,
release-archive assets (every item's hourly rows, the daily auction lists) are deleted after 30, API item and recipe
facts are refreshed after 25 days and expire after 30, and the data branch's history is squashed once a week by the
collect job (owner, Nov 28 04:40 Phoenix: "yes squash"), so a raw row lives at most ~37 days in the repository;
backups hold only the tree without `hourly/`. Kept: daily rows, the tracked items' daily order-book shape, the weekly
intraday profile, forecasts and scores, the paper record and odds log, the Arena, research findings, decisions,
state, and the owner's own addon and Auctionator data. The value of a long raw history is kept the other way:
anything a future study needs from raw rows becomes a derived column or aggregate while the rows still exist.

## 2026-11-28: the account-name scrub (owner: "yes scrub")
His two WoW account folder names had reached main's history (a STATUS/ROADMAP note and test fixtures) and the old
account alias (a truncated sha1 of one of them) the data branch's. Main was rewritten with git filter-repo
(`--replace-text` and `--replace-message`: the names became ACCOUNT_ONE / ACCOUNT_TWO, the alias 0retired), checked
to have the identical final tree and zero hits in every commit, and force-pushed with a lease on the old head. The
data branch went through the newly approved weekly squash (one commit, derived-only backup first). Refs this
session could not move (the proxy and the auto-mode classifier refused ref deletions and tag rewrites): branch
`weekly-squash`, tags `archive-2026-11` / `raw-2026-11`, and Dependabot's PR refs; they are listed in STATUS.md for
the owner, with GitHub Support for the PR refs and cached views. New fixtures use made-up account folders.

## 2026-11-28: a buyout-and-relist is one seller's price, not a market move
The first night of hourly API snapshots showed ten resets on the tracked items: the bottom of a book bought
(Stonescale Eel: 2,329 units from 1s 74c up), then a book of almost only new listings at a single much higher price
(1,174 at 14s 80c), undercut within the hour (7s 22c). The old spike alert called these "spiked to 4.3x" and, on
items he gathers, made a headline of "farm more while the price lasts". A reset is not a reason to buy or to farm:
the liquid ones were back within one to three hours. So `analytics.resets` names them (detection rules in its
docstring, chosen so a ban wave, which leaves old listings behind, is not one), the alert says what happened and that
others usually undercut within hours, the farm planner counts a reset item at its usual price (no 1.5x spike
allowance), and every reset with its unwinding is kept in `learn/resets/` so the rules can be checked against weeks
of data. No prior or calendar changed; this is reading the data, not an assumption.

## 2026-11-28: Arena v2 after an independent review: fair twins and a yearly budget for false hires
A second agent replayed the Arena on production-size null markets (the real Nov 27 cross-sections of all seven
houses evolved as random walks: no edge anywhere) and found Gladiators passing: about 3.5 a year on a clean null,
about 60 a year with real vendor prices. Fixed: look-ahead through the item set in replays; draws keyed by panel
position (twins would have been redrawn every week from June 2027); daily scores recomputed at every weekly look
(now written once: one e-value path, as Ville's bound needs); deposits at 15% instead of the game's 60% a day (5x on
Blackwater); arbitrage capped by all listings instead of supply near the lowest; twins now matched on distance to
the vendor floor and on 7-day volatility, and copying a "back at the median" exit as a share of their own price
(the main cause of the median-exit false passes: a twin recomputing its own median listed at once and paid
deposits every day). Each season's list is now tested at a level spent from a yearly budget (year_alpha 0.10,
LOND-style), and a strategy id is tested only once. Trade-off: a lone pass of five now needs e of about 2,600
instead of 50, so only strong edges clear it inside the twelve-week test; the owner can trade some of that
guarantee back for power (a larger year_alpha, or a longer expire_days). Not changed: the Arena still buys at the
day's typical price when that is under the vendor price (real data: 3 of 1,086 items on Nov 27); on random walks
that is a real merchant arbitrage, so Pawnbrokers pass there, and on the real market it is the vendor-flip alert.

## 2026-11-28: a 24-week Arena trial, and the deposit setting drives the Arena (owner)
The yearly false-hire budget roughly doubled the log-evidence a Gladiator needs (e of about 2,600, was 50). The owner
chose the reviewer's suggestion: test candidates for 24 weeks instead of 12 (`arena.promote.expire_days` 168), which
asks the same daily evidence as the old bar did in 12 weeks, rather than loosening the budget. He also asked for the
Arena's deposit to be updated: `game.fees.deposit_fraction_24h` was an unused 0.15 guess; it is now the game rule,
0.60 of the vendor price for an unsold day (five times on Blackwater), and the Arena reads it from settings
(`arena.deposit_rate`, falling back to plan.DEPOSIT_RATE[24]) instead of a code constant. Both went through research
update 20261128-1613 so the decision is logged.

## 2026-11-28: rule 3 allows buttons he clicks; flips he takes himself (owner)
He asked for a way to take merchant flips from his phone over the remote desktop he already uses for fishing, "within
the rules": no automation, but as much as the rules allow. Rule 3 now reads: the addon may show buttons he clicks;
every game action is one click of his and it never acts on its own. Searching and buying stay in Auctionator's
windows (the game itself refuses a purchase without a hardware click). The addon's one action of its own is "Sell
flips" at a merchant, on his click, selling only stacks he bought as flips (his choice over right-clicking each, like
the junk seller he already uses). His idea shaped the search: rather than a full scan for the odd big win, search
only the items often listed under value and take every small win. The watch list is ranked by gold per look from
every hourly snapshot (`learn/flips/`); the threshold starts at 1s a flip as an experiment (`flips.min_profit`), to
be raised once the trial's results (bought, sold, profit, per item) show what pays. Phone pings stay at 20s+.
Not done: anything that searches or buys without his click, and polling the AH from the addon.


## 2026-11-28: the reevaluation (docs/REVIEW-2026-11-28.md)
The owner asked for a full reevaluation and showed the mail of his first two wagers. What was decided in code, and
why:

- **A bet is a purchase plus the card he placed.** The purchase gives the cost (its total, the mail's Amount Paid);
  the placed card gives the terms, as that card showed them at the click. Linking a purchase to "the latest
  suggestion for the item" recorded targets he never agreed to, and cards change every run. Terms travel with the
  click (addon) or are stamped from the card on file (Discord); the first two come from `ledger/placed_terms.yaml`.
- **The plan holds for the nearest credible target, and says the others.** For a purchase with an event or scout
  thesis, today's event and scout cards are estimates of the same thesis. The nearest one that pays back what he
  paid after the cut is the exit; the placed card and the other estimates are named with their chances.
- **A listing at the target, when it is cheap.** A card counts its target as reached when the lowest listing stands
  there for an hour and something sells. That describes a listing waiting at the price, not someone who logs in
  ten minutes a day. The rule: say so when a day's deposit is under 1% of what the sale would bring.
- **The plan never tells him to sell what he just bought.** It cannot know whether gear is for a character or for
  resale, so a purchase of the last three weeks that is neither a wager nor a flip is shown with what he paid and
  what posting would net, and left alone.
- **Fishing waters are assumptions, valued by what their casts hold.** They change through findings (two new patch
  ops). His own catch log outranks any table once it has the casts.
- **Not shipped: entry guards for cards.** A craft-cost guard would have stopped the shells (bought at 1.7 times
  their materials), but on Nov 28's 81 cards it blocked five with no pattern in the results, and a longer chase
  guard blocked the day's two best trades. One day is not evidence; revisit after the raid study.
- **Not changed: the sales estimator and the paper record.** Both have known soft spots (a cancelled wall reads as
  a sale; a paper trade fills its whole size at one listing), neither can be checked without more raw data, and the
  War Chest is paused. Proposals are in the review.
- **Focus.** Until riding, effort goes to what he gathers, fishes and sells, and to measuring it. The Arena and the
  card models are left to collect data. _(Rejected by the owner the same afternoon: see the next entry.)_


## 2026-11-28: the owner's calls after the reevaluation (15:48 Phoenix)
Asked which open issues could be settled at once, he settled eight. His words are quoted; the consequences are ours.

- **"Long term edge is THE POINT."** The session had proposed freezing new wager and Arena work until riding and
  spending two weeks on income. He took the other side: the compounding edge is why the project exists, and
  saving for riding does not freeze it. This replaces "Focus" in the entry above. Consequence: the learning loop's
  known soft spots (paper fills and hits, sales that can't be told from cancels) are the next work, since
  everything the Arena and the odds check conclude rests on them.
- **"From now on mount is top priority."** Asked whether the plan should soften its "you're saving for riding"
  pressure, given the day's spending on wagers and gear. It should not: his gold goes to riding.
- **The War Chest reopens when riding is bought ("Riding").** The session wanted a second condition (the paper
  record fixed and 50 graded trades). He kept the single one. The fixes are still due before then, as work.
- **A wager he decides to close is a record, not a config change.** "Ok I'll sell asap" (the shells) goes in
  `ledger/exits.yaml`, beside the bets. The bet stays in the books until its units sell; the plan stops holding it
  and says what selling now nets. The posting price is the ordinary rule (match the lowest listing); the line adds
  what waiting out a dip is worth, because the hour is his choice and the shells' low moved between 30c and 50c in
  a day.
- **"Apply your picks" covers the picks, nothing more.** The review named picks for 15 of the 18 findings and
  called #05, #13 and #16 judgment calls. Those three stay pending with the session's lean beside them.
- **His answer on fishing was two facts, not an accept.** "I have gadgetzan. I typically walk for an hour." came
  in reply to "accept the finding and fish the Barrens oases". The session first took it as a yes, applied the
  waters, then undid that: rule 5 says he decides, and an answer that can be read either way is not a decision.
  The facts became findings of their own (`owner.flight_paths`, `owner.walk_minutes`).
- **A flight path is a fact about him, not about the water.** The first draft rewrote the Steamwheedle water
  without its "long run" note, which would have depended on the order two findings were accepted in. The water
  keeps its note; `owner.flight_paths` waives the far-water handicap for a water whose base he can fly to.
- **The first two raw snapshots of a day are kept** (he: "I assume yes"). The sales estimate compares two
  snapshots in a row and only one was kept, so no estimate could ever be re-derived. About 2 MB more a day, on
  the same 30-day window as the rest of the raw data.


## 2026-11-29: a holder's chance is not a buyer's chance
- The card's headline chance answers "if I place this wager now, how often does it fill and then hit". For someone
  who already holds the item the first half is done, and showing him that number was wrong in the worst way: it
  fell as the price rose toward his target, because a price above the card's entry rarely comes back down to it.
  What looked like a jumpy model was a number answering somebody else's question.
- Cards carry both. `p_hit` stays the card's own claim, which is what the paper trade under the same id tests and
  what the odds check grades. `p_reach` is the holder's: the same simulated weeks counted from today whatever the
  entry, and 100% when today's lowest listing is already at the target. Estimates passed to the plan, and a held
  card on every screen, use `p_reach`.
- A held card no longer shows a new buy's milestones and outcomes (any profit, doubles, a bad week): they are worked
  out from the card's entry, not from what he paid. His own numbers are under "Your wagers".
- The model-fitting backtest (`calibrate`) skips the extra simulation: it grades the card's own chance only.
- Lesson for the review's "found, not fixed" list: before blaming the model for noise, check which question each
  screen's number answers.


## 2026-11-29: the paper record restarts under rules that a real order could meet
- **Two claims, two grades.** A card's chance says the price gets to the target. Whether a trade's whole size sold
  there is a different claim, and the first rules graded the second with the first: one unit sold at the target
  counted as 377 sold. The row now keeps both (`touched`, and `hit` only when the sold units cover the size). The
  odds check grades the price claim; returns, hit rates and a source's votes use the size-sold result.
- **Depth caps the buy.** A paper buy takes what was listed within 10% of the lowest listing under its limit, at
  that layer's average price, read from `d10` and `cost10` in the hourly rows with prices taken to rise evenly
  through the layer. It is an approximation: the hourly rows don't keep the book, and the raw books are kept for two
  snapshots a day. A limit exactly at the lowest listing gets one unit, the only one that is certain.
- **The first ten results are set aside, not rewritten.** The data branch is appended to, never edited; rewriting
  results after the fact is how a record becomes a story. They stay as scored and out of the numbers. This matters
  more since the owner chose riding as the War Chest's only condition: a source's votes decide its stake the day it
  reopens, and those votes must come from rules a real order could meet.
- **What it did to the ten:** eight would still be hits, one would not, one would still be open. The first rules
  flattered, but less than the review feared for small sizes: the two that fail are the two largest.


## 2026-11-29: certain sales are kept beside the estimate, and nothing is thrown away on a guess
- **`sold_sure` is a third number, not a new lower bound.** A commodity listing that is still there with fewer units
  was bought from; a whole listing gone from the bottom was sold or cancelled, and the API will never say which.
  The estimate keeps both, and every consumer stays on `sold_lo` until pairs of raw snapshots show how much of it is
  certain. Changing what a "sale" is before measuring would only swap one unexamined number for another.
- **Reprices are measured, not removed.** A vanished listing whose exact quantity returns the same hour as the item's
  only new listing of that size, at another price, is probably a cancel and repost. `pair_report` counts those by
  size; whether they leave `sold_lo` waits for what the counts say.
- **Rows go under their file's own header.** The per-day archive is appended to without re-reading it, and its
  reader skips lines with a field too many, so a schema change deployed mid-day would have silently dropped the rest
  of that day's snapshots from the daily rows. Appends now use the header the file was started with.
- **The seven-house hourly record needed no change.** The archive releases already hold it for 30 days. The work is
  in deriving and keeping what a study learns before the raw rows age out.


## 2026-11-29: a market day ends by the clock
- A day's daily rows are made from its archive file in the run cache. Two steps touched that file on different
  clocks: closing waited for the house's next snapshot, uploading (and deleting) went by the time of day. The first
  run after 10:00 UTC that found no new snapshot on a house uploaded its finished day before anything had closed
  it. Houses whose snapshots arrive at :26 lost the day's rows; the others did not, which is why it looked fine.
- The close now happens where the upload happens, in that order, for every house. It appends, and replaces a
  day's rows only when the file already has that day (`Store.put_daily`), so closing twice changes nothing and an
  ordinary close leaves the file's other lines alone. The upload refuses a file whose day is not recorded as
  closed. A day uploaded too early is repaired by the pipeline itself from the release: the data branch is still
  written only by the collector, never by a session.
- Found only because the night's work ended with "check that the day closed". A schema change is a reason to look
  at the next day boundary even when its own tests pass.


## 2026-11-29: after a jump the plan keeps its price and says what followed
- The first study on all seven houses (`research/studies/2026-11-29-relists-and-dumps.md`) asked what a seller can
  expect when the lowest listing has just jumped. The night's note had already drawn a conclusion from Small Eggs
  ("price where units were selling, or split the lot"). The study did not support it: a post at 1.3x the old level
  earned less per unit than a post at the jumped price on every house, because six hours on the lowest listing
  was still a median 1.32x the level before, not back at it. So `plan._post_price` is unchanged.
- What the study does support is that the post mostly sits: nothing sold at the jumped price in the six hours
  after in 51% to 87% of 389 jumps on steady sellers. The plan counted such a line as gold on the way (80 eggs at
  9s 45c is 7g 18s, nearly what he owns). A sentence on the line says what followed such jumps and that a lower
  price did no better. It informs; it moves no price, size or forecast, so it is not a research finding to
  accept. Its numbers live in one place (`plan.JUMP_STUDY`) with the study's name beside them.
- The range 51% to 87% is the result, not a hedge. The hourly estimate counts units gone from the book an hour
  started with, and counts a cancelled listing as sold; "the price stood all hour and something sold" and "the hour
  started with nothing cheaper and something left the book" bracket what a post can have sold. The sentence uses
  the floor ("half the time or more").
- One Saturday is thin. The study is to be rerun on a week by hour of day (STATUS, Next); if the numbers do not
  hold, the sentence goes.
- The addon's rows hold 480 characters and used to cut mid-word; they now end at a whole sentence
  (`site.whole_sentences`).

## 2026-11-29: AH Ledger stays out (a slip corrected)
- Asked what better methods exist than simulating trades on our short history, the session offered AH Ledger's 22
  Forever markets with a free key. That contradicted the Nov 28 decision above ("AH Ledger is a reference, not a
  data source": its terms need a paid licence for datasets and models built from its data). Withdrawn the same
  morning; no key was asked for or stored. The extra markets are the six other houses the collector already keeps.
- Before proposing an outside source, read `research/history/sources.md` to the end of its entry: the terms are
  there.


## 2026-11-29: "the API has no such item" is not "nobody knows the item"
- `static/items.jsonl` keeps one line per source and the newest wins, so that Forever's own facts replace the
  Classic dataset's. A lookup that finds nothing writes a line too, so the item is not asked for again every run.
  That line also won, and hid the dataset's and the game client's rows for every item the item API does not serve:
  2,932 of them, nearly all armor and weapons, 1,266 on the Market page.
- The loader now treats a "missing" line as a note on the row beneath it (`api_missing`: the day asked) when that
  row has a name. Nothing in the file changes; the daily compaction already kept both lines. The lookup skips an
  item the API said it lacks until the 25-day refresh, and the weekly merchant-price check skips it.
- Seen only because a morning report quoted the plan's own lines and two of six read "item N". The dashboard's
  count of unresolved names had been read as "waiting for the Mac sync" since Nov 28.

## 2026-11-29: the weekly research update proposes nothing it cannot support (research update 20261129-2001)
- The scheduled Sunday session found no hotfix after Nov 25 and no new date for Hardcore, the raid hour or Winter
  Veil, and measured November's market events (the first Faire, the Blackmaw Hold faucet, the 1-copper deposit, the
  dungeon cap). None of it supports changing an assumption, so its external findings file is empty on purpose
  (`research/history/findings-2026-11-29.yaml` says why) and the update holds only the automatic findings. The
  studies are kept in `research/history/` (analogs.yaml `event_studies_2026_11`, forever.md, patterns.md #4, #7, #8,
  #13) with their script, `research/history/scripts/november_events.py`.
- A run-up measured across the switch from the owner's Auctionator scans to the API compares the lowest listing
  with the lowest listing. The daily rows' market price (the cheapest 15% of units) is the scan's lowest listing
  rescaled by one overlap day, clipped at 1.5x, and on deep books it overstated the raid run-up several times over
  (raid consumables +11% that way, +2% like for like; fire resistance +27% against -3%). The automatic run-up check
  never judges this run-up for raid consumables, the raid roles or fire resistance: their 14-day ramps start Nov
  24, and the check's base window (the three days before) predates the hourly rows. Measured by hand instead.
- The update's 15 "Track ..." findings are the first from hourly sales estimates. Two rest on a just-relisted price
  (`analytics.market_view` multiplies the estimated sales by the latest snapshot's price): Fused Wiring reads 3,792g
  a day at a 9g 99s relist against a 13s median (about 49g a day), Golem Heart 2,658g at 7g 70c against 2g 65c (about
  915g a day, at its merchant price). For single-item listings a sale and a cancel look alike. Said so in the issue
  rather than editing the generated file; the turnover price is a code fix for a session (STATUS, Next).

## 2026-11-29: the curated list is swept in one go, and the scouting report stops asking item by item
- The owner was getting one "Track X" card per item from the weekly update and asked for everything that belongs
  on the list to be found and added at once. Done as one research update with a finding per group, so he decided
  fifteen things, not five hundred (`research/history/findings-2026-11-29-curated.yaml`, update 20261129-2144).
  He took all of them, gear and recipes too, which the session advised against: their sales figures count
  relistings, and being on the list raises forecast confidence by 0.05. That is his call; the Next list says what
  to check first.
- What goes on the list: goods that trade (20g a day at the median of the seven houses, or 30g on his house with
  8g at the median), sets in whole, and names with a known driver. Being on the list does not need a raid tag: the
  e'ko, the IV scrolls and the camp buff objects are on it without one, because nothing confirms them for
  Forever's raids. A note says so where an effect was not checked or comes from Classic.
- Recipes on the lines come from Forever's own recipe list only. The Classic database rows carry professions
  Forever does not have (Inscription, Jewelcrafting) and recipes it dropped: the first draft said the IV scrolls
  were made by Inscription.
- The scouting report (`research.find_new_movers`) now proposes goods only, grouped by kind, and remembers a name
  it asked about: while the finding waits, and for good once the owner turned it down (the decisions log, the way
  declined tags already work). Before, the memory keyed on the proposed line, which carried the day's figure, so
  every run asked again. A family can be kept off by name (`research.scout_skip_prefixes`, set through a
  finding): the 150 named Craftsman's Writs, whose three sealed forms are on the list.
- "Gold traded a day" is the sales at the window's median price, or at the latest price when that is lower.
- The owner's idea that goods several professions are leveled on are the resilient ones was measured before
  anything was assumed: three weeks agree on resilience (half the day-to-day swing, also against goods just as
  deep) and say nothing yet on a rise. So no drift was added; the goods got a study tag (`multi_profession`) and
  the script that scores it is in `research/studies/`. His other idea, cornering a quest-set page, has no page
  to corner today: every page turns over in about a day. The pieces are on the list so the day one runs thin shows.
- An unticked box was not read as a no where it made no sense beside the other answers (camp objects and new
  materials, left unticked while gear was ticked): asked once more, and he added both.

## 2026-11-29: the reagent idea is tested before it is built, and the agenda holds the bars
- The owner's idea (reagent prices and quantities predict the crafted goods, and the other way round) is in the
  Arena as paper strategies already (cost push, demand pull, undercost, mats) and in costpush.py as a study. What
  it lacked was clean data: the first full day of hourly snapshots on seven houses gave the first fair test.
- The first reading is against it at the scale of a day (the reagents' cost improved nothing held out), so
  **nothing in the forecasts or the plan was changed**. One day cannot carry a model change in either direction;
  the 1 to 7 day horizons are open and the test for them is written down before the data exists.
- **An item is compared with the same item on the other houses**, not with its own history: the API history is
  two days old, and the other houses give seven looks at the same good at the same hour. Each house's level is
  taken out, so a neutral house's 15% does not count as a gap.
- **State, base and outcome come from different hours** (medians of the day's first six hours, the next three,
  and its last four), so one odd hour cannot make a price look dear and then make it "come back".
- **research/AGENDA.md holds every idea with its bar** (5 full days pooled, the range off zero, held out on 6 of
  7 houses and on 114; tradeable only if the median beats the cut on days not used to choose the threshold). A
  session may build what clears its bar when it only measures or shows something; anything the forecasts or the
  plan would assume goes to the owner as a finding.
- **Daily sessions until Dec 16**, his choice ("Daily"): through the raid unlock and a week after it, which is
  when a cost push should show if there is one. Each run is a fresh session with a prompt that stands on its own.
- The hour-of-day shape is read only after the day's own drift is taken out (measured from the same clock hours a
  day apart): on one day a falling market looks exactly like "cheap in the evening".
- Spike alerts skip a good when a merchant sells it for no more than the listing, recipes excepted: many recipes
  are sold by one merchant in one place and do trade above his price.


## 2026-11-29: the swarm is small models built by agents, with a locked exam (owner's decisions)
- **A model is a few lines of statistics, not an AI agent trading every day** (his pick): agents do the research,
  the pipeline runs the survivors for nothing, and every result can be replayed.
- **Old data by three routes he approved**: his own old addon files, licences asked or paid for, other live WoW
  versions from now on. Until a licence exists the rule stands: outside price sites are references, AH Ledger's
  data is not imported.
- **Winners go on a shadow board from day one, marked unproven** (his pick); gold after riding and the 24-week test.
- **Houses 114 and 124 are locked on the first clean day** (his pick: "your house plus one"). 124 was chosen as the
  second because it is another realm; house 111, the other faction of his own realm, stays open so the models have
  two large houses to learn on. Exam results are reported for 114 and 124 apart: a model much better on 114 than on
  124 would point at the shared realm, not at skill.
- **Both timings** (his words: "plan for Dec 5 but also start a swarm now"): wave 1 is limited to what one day can
  fairly show (hours, and one market against another); day-scale families wait for seven clean days.
- **One scorer for everyone.** A private backtest is a note. A model must add to the two known effects (the gap to
  other houses, its own last move) or it is those effects again; and ranking moves is reported apart from beating
  the cut, because the known gap does the first and mostly not the second.
- **Tries are counted and at most two models per family are frozen**, because six agents searching one day will
  find luck. The forward days are the real test; the exam is the first filter.
- **Specialists have to earn their split**: one builder tests his question directly (pooled, kind as an input, one
  model per kind, specialists pulled toward the pooled model, split by liquidity).
- **Compute**: the desktop is for the heartbeat and heavy replays, not for local language models; a 12 GB card
  runs models far weaker than the agents, and the limit is days of data.

## 2026-11-29: public machine, private lab; the PC as heartbeat (owner's decisions)
- He offered to make everything private. What that would cost was measured first: the collector and Nixxle use
  about 51 billed minutes an hour of GitHub's machines, free in a public repository and about $200 a month in a
  private one unless every run moves to his PC, which would then be the one machine everything depends on; and the
  dashboard needs a paid plan to be served from a private repository and stays reachable by its link anyway.
- **He chose the split**: collection and the dashboard stay public and free; the swarm's models, their board and
  live picks, his old addon data and anything licensed live in a private repository. The scorer and the rules stay
  public: they are method, not edge.
- **Rule 4 ("public by design") now has that exception.** Nothing a model picks is published. His wagers and plan
  on the public dashboard are unchanged for now.
- **The PC sends the heartbeat by itself** (a scheduled loop that pokes GitHub), instead of being attached to the
  public repository as a runner: a stranger's pull request must never be able to run code on his machine. A runner
  is acceptable only for the private lab.
- A session cannot create the private repository (its GitHub access refuses) and does not look for another way:
  he creates it and grants access.

## 2026-11-29: a flip board, on paper until riding (owner's decisions)
- He proposed quick flips as the way to grow the bankroll: buy out a good's stock and relist it much higher, in a
  fast session at the desktop. The session, the board and the measurement are his idea and are being built. The
  buyout itself was answered with what the houses already showed: lifted prices on goods that sell do not hold.
- **Paper now, real after riding** (his pick): the War Chest pause of Nov 28 stands. Merchant-floor flips stay
  real because they cannot lose.
- **In game, in the addon** (his pick): the competition is won on a live Auctionator scan, not on hourly API data.
  The toolkit precomputes; the addon compares and lists; Auctionator's own windows buy and post.
- **Every action is his click.** A session does not operate the game: Blizzard's terms and rule 3.
- Which flips first was left to the evidence. Resets of thin goods are measured before anything is built for
  them (agenda F2).

## 2026-11-29: what the red team changed, and how the exam was run
- **Every model sat the exam, kept or rejected, with the red team's verdict written on the board first.** Listing
  only the ones that did well on the exam would have been choosing by the exam.
- **The scorer was changed before the exam, not after**: the red team showed that a bent copy of a known effect
  passed the "beyond known" test, that the neutral houses were charged the wrong cut, and that the buy test traded
  at prices nobody gets. The frozen model files were not touched; the instrument was.
- **Buying, selling and ranking are scored apart.** The first wave ranked moves well and produced nothing a
  player could buy and resell above the cut on hourly data; what held was the sell side.
- **Model results stay out of this repository** (the private lab): this entry and STATUS carry the method only.
- Two builders could not write their report files (the session refuses report files from subagents) and sent the
  text in their final messages. The orchestrating session did not write those files for them; it wrote the lab's
  summary itself.

## 2026-11-29, evening: no outside data; the second wave digs into what we hold (owner's decisions)
- **No data requests go out.** His words: "we aren't getting any of that data. lets just stick with what is
  actually available." The rule that outside price sites are references, never data sources, stands without the
  licence exception he had opened earlier in the day. The school of models trained on earlier markets is closed.
- **A second, larger wave the same night**, at his word, aimed differently from the first. The first wave asked
  "which prices will move" and found a sell signal and no purchase that pays. He has 8 gold, so the second asks
  "what earns gold with his labour and without his capital": what to gather and craft, when and how to sell,
  flips with a merchant floor, the calendar. His own flip idea (buy out and relist) is measured on the people who
  already do it.
- **Wave 1's locked houses are open to wave 2**: their exam is done. What stays locked is every later day; rules
  are chosen on data up to Nov 28 and checked once on Nov 29.


## 2026-11-30: the first day closed by the clock
- **A row without a price is kept in the daily file and never used as a price.** The close writes a row for a good
  whose last listing sold at the day's first snapshot (a sale and no observation). That is information, so the row
  stays; the readers that need a price take the newest priced day (`auctionator.daily_view`), and the market view
  drops and counts unpriced rows instead of letting one stop a run.
- **A run that closes a day saves its cache**, new snapshot or not. The alternative, making every write path
  format numbers alike so a repeated close costs nothing, would have rewritten 14,715 lines of November's file for
  a difference that ends with the month. A repeated close is still harmless (same numbers, same bytes for the
  order-book file); it just no longer happens every morning.
- **The plan's jump sentence stays, unchanged, after a second day.** Its three claims held on Nov 29. The level six
  hours on moved from 1.32x to 1.21x; the constant waits for the full week, as written in STATUS on Nov 29, rather
  than following each day.
- **The sales check changes no scoring.** It was run to learn how much of `sold_lo` is beyond doubt (a fifth by
  units, a tenth by value, in one hour on one house). What follows from that is a question for the owner and for
  more pairs, not a quiet change to how hits are graded.
- **A heartbeat is the owner's choice of machine, not a session's scheduled task.** When the ticks thinned out at
  10:33 UTC the session started one collect run itself and tried to leave four one-time stand-in tasks for the
  morning. The session's permission check refused them; the session did not look for another way. No snapshot
  was lost. What keeps the hourly snapshots safe at night is a machine that stays on (the PC, or cron-job.org).
- **What he gathers is valued at the lower of the latest low and the day's usual low.** A reading rule in code, not
  an assumption in `config/`, so it went in as code with a test and this note rather than as a finding: it changes
  no prior, no calendar entry and no list. It only lowers numbers (a lifted price no longer reads as income), and
  the 7-day cap and the relist rule stay on top of it. Not extended to the portfolio or the wager cards: those are
  graded on the market value, and changing what they are graded on is a separate question.
- **A fix that changes what the forecast assumes waits for the owner, behind a switch.** The forecast skipped
  recurring events, so the Faire's accepted profile was never applied. Turning that on is not neutral: with the
  tags as they are it would put the profile on crafted hand-ins that did not move. So the code went in switched
  off (`forecast.recurring_events`), and one finding carries the switch together with the tag split; he accepts or
  ignores both at once. The alternative, fixing the code and filing the tags separately, would have published
  overstated cards a week before the Faire.

## 2026-11-30, morning: the owner's decisions
- **All nine findings of research update 20261130-1530 accepted** (he ticked all four groups at 9:35 am). The
  Faire's profile now reaches the forecast for the six drops; the crafted hand-ins carry no price assumption until
  December's Faire is measured.
- **Three diggers now** (his pick among: three diggers, wait for Dec 5, no more agents). The session had advised
  against repeating the first two rounds and named three questions that could change what he does this month.
  The larger wave still waits for seven clean days (about Dec 5).
- **`poetac/wowgold-lab` exists and is private.** He created it and gave the session access. The public
  repository keeps the scorer, the rules and the decisions; models, the board, leads and picks live there.
- The session's answer on the morning's two real-gold tests was to leave them to him: his pause allows only
  purchases that cannot lose, and an exception is his to make, not the plan's.
- **The sales count is corrected at a day boundary, not mid-day, and not retroactively.** The old order was a bug
  against the project's own rule (cheapest first, newest first), so the fix did not wait for a second raw pair;
  what waits for one is any weight on the uncertain part. The stored hours before Dec 1 are left as counted: the
  raw snapshots behind them are gone except for one pair a day, and a recount of part of the history would be a
  third series. `sold_sure` keeps its strict meaning (units taken from a listing still there); the larger,
  near-certain part (gone ahead of a certain fill) is reported beside it and never folded into it.
- **His listings are read from his own post log when the addon's list misses them.** The alternative, fixing only
  the addon, would have left every plan between a post and the next `/reload` wrong, and needs him at the keyboard.
  The log is his own record and the rule is conservative: listed until the listing's time is up, then "on its way
  back" only until a mail scan newer than that says what came back.
- **A derived tag is one step, not a tree.** Each accepted reagent tag would otherwise have produced the next
  level's proposal the day after, with the same sentence and less truth in it each time.
- **A total counts what is likely, a line says what to match.** The plan's posting price stays "match the lowest
  listing" until the frozen posting rule has had its clean test; changing it on one morning's trousers would be
  the kind of hand edit the rule's test exists to prevent. What could not wait was the sum: a total that counts a
  reseller's relist at face value promises gold that the project's own study says does not come.
- **No fix for the forecast's run-up flaw without its test.** A gate that counted any rise from a good's lowest
  week against its lift would have cut the lift of one raid good in three on Nov 30. Measured like for like
  (lowest listings, against goods with no raid tag) the raid goods have not run ahead as a group, and the lows the
  gate would have used are the Blackmaw farm's. The eggs get their own finding because their prior is a level
  that has been reached; everything else waits for E1, whose rule was written before Dec 8.

## 2026-11-30, midday: the owner's decisions (question card, asked 11:46 am, answered by 12:23 pm)
- **The Winter Veil egg lift goes to zero** (R20261130-1753-01, accepted). His 80 eggs had sold an hour after he
  listed them (4s 49c, +1g 92s); the decision is about the forecast and its cards, not about a position.
- **The daily study session also runs the lab's daily scoring** ("Yes, add it"): the frozen models' forward day,
  the frozen posting rule's test day and the check of the sales count, pushed to the private repository. Nothing
  from it goes into this repository except method.
- **The two small real-gold tests are left alone** ("Leave both"): merchant goods and campfires stay in the lab's
  notes until riding is bought.

## 2026-11-30, afternoon: the first daily study session (nobody watching; decided by the session)
- **A test whose accounting turns out to answer a narrower question is kept, and a second test is stated beside
  it.** F2 credits a resetter only with what sold at his relist price. Its first reading showed that this price
  almost never holds, so F2 answers "does the new price stick" more than "did he make money". The accounting was
  not changed after its numbers were seen: F2 stands as written and gets its verdict from its own rule, and F2b
  (he follows the market down) was written into the agenda before it was run, with the day that shaped it marked
  as in the fit. F2b's harsh reading was tightened once the same day, before any later day existed, and the
  agenda says so.
- **A lean is not a verdict.** One market day of resets says "does not pay" for thin goods on every house. The
  rule written beforehand asks for two days, so the table says "leans" and nothing in the plan or its words moves.
- **No finding was raised.** Nothing measured today changes what a forecast or the plan assumes.
- **The lab's daily block was not run.** The session had no tool to attach the private repository. The task says
  not to look for another way in, and none was looked for.

## 2026-12-02: friends' sightings and bug reports (owner's ask, Dec 1)
He asked to prepare for friends running the addon and sending what they scan, and for a bug button that files an
issue. What was decided in building it (his to overrule in the pull request):
- **A separate addon for friends, Goblin Scout**, with its own SavedVariables, instead of Goblin Ledger's file. His
  file holds his characters, bags, gold and ledger; a friend's upload should hold prices and nothing else, and
  `ledger.ingest_sync` would merge any `WowGold.lua` into his own inventory and wagers.
- **Uploads through Discord webhooks, one per friend.** A WoW addon can't reach the internet, and every way into the
  repository needs a token that could write `main`. A webhook can only post into one channel, names its sender by
  id, and is revoked by deleting it. Nixxle already polls Discord from Actions with the repository's own token.
  Considered: friends' own GitHub tokens and gists (most friends have no GitHub account), a hosted relay holding a
  token (a server to run), the issue form with an attachment (a manual step every time).
- **Sightings are stored, not used.** The API's hourly snapshot stays the price source; sightings get their own
  files, attribution and an agreement check, and enter a model only through a study (rule 5).
- **Bug reports become public issues** named by alias, quoted, mentions defused, rate-limited (5 a sender a day, 25
  in all). Anyone in Nixxle's channel may file one.

## 2026-12-02: the forecast rebuilt and measured (owner's ask: improve the forecasting engine, autonomously)
- **New behaviour ships off.** Forecast v2, the cross-house offset, the drift clamp and the risk-adjusted best target
  are switches whose defaults reproduce main byte for byte (a golden test). Only the shadow is on: it logs and scores
  and changes nothing shown.
- **Legacy keeps its old volatility.** The audit's market-day volatility is right but lower; under legacy it cut the
  band's coverage from 55% to 44% at a day. Legacy reads `vol_daily_legacy`; the new column serves the rest.
- **One exam.** Every design choice was made on the five open houses; 114 and 124 were scored once, after the red
  team's fixes (`research/forecast/exam-2026-12-02.md`).
- **v2's reversion never reaches a bet or plan line.** Its summary keeps the legacy level and builds the best target
  from events and drift only, within the horizons the backtest scores (2 days and event peaks).
## 2026-12-02: the security pass (owner's ask, Dec 1 evening; decided by the session, his to overrule in the PR)
Four reviews ran side by side (friends' uploads, bug issues, Actions and tokens, history/dependencies/dashboard).
- **Bug reports are scrubbed before they are queued, and nothing a reporter typed renders.** The queue on the data
  branch is public too, so the scrub runs in `bugs.add`, not at filing. The words go in a fence under an
  untrusted-input line (a blockquote still rendered links, images, HTML and cross-references). Only the bot's own
  issues count as already filed. Strangers are capped one by one; the owner's reports never wait behind friends'.
- **A friend's file can't wedge Nixxle.** An unfinished `[[` made the Lua reader quadratic (1 MB would outlast the
  job, and the same message would be read again every run); huge numbers raised errors nothing caught; and nothing
  bounded rows (three 9 MB uploads made a 105 MB day file, past what GitHub accepts). Now: long brackets found
  linearly, numbers bounded, 100,000 rows per contributor per house per day, a 40 MB day file cap, a 150-second
  budget for the scans channel that leaves the cursor before what it didn't read, and one bad file is logged and
  skipped. A contributor counts only on their own ruleset's houses; refusal reasons carry no text from the file.
- **The PC heartbeat needs only Actions write.** It now starts the workflows with `workflow_dispatch`. A token that
  can write contents can push code that runs with every secret; the Mac's still must (it uploads to `data` and a
  release), so it gets a 90-day expiry and no Workflows permission. **The private sync repository**
  (docs/SYNC_REPO.md, built on his "keep pushing" of Dec 1 evening, opt-in): uploads to `poetac/wowgold-sync`, a
  second Mac token that can only start workflows, a read-only token for collect. A stolen Mac token then means a bad
  upload at worst, and his SavedVariables and Auctionator history stop being public. Nothing changes until he sets
  the variable `SYNC_REPO`; creating the repository and the tokens is his.
- **research-apply acts only on the owner's close**; a research issue counts only the first box of each finding.
- **Left to him** (settings no session can change): a ruleset on `main` and `data`, Actions defaults, secret
  scanning and push protection, email privacy, the old refs the history scrub couldn't reach (see STATUS).

## 2026-12-02: the robustness pass (owner's ask: "improve robustness ... work autonomously")
- **Unknown stays unknown.** Wherever a failure touches sales (a stale cached baseline, a forced re-collect, a gap
  past six hours, a sold-out item's forecast), the hour is marked -1 and left out of `hours_covered`, never zero
  and never counted twice.
- **One bad value costs that value, not the run.** A bad listing costs its entry, a bad log row its row, a torn
  archive line its line; a damaged state file starts afresh with a warning. Core failures still stop the run and
  go red; what was degraded is written into `health.warnings` and shown on the Status page.
- **The always-on trigger starts a workflow that writes nothing** (`tick.yml`): the outside scheduler's token
  needs only Actions: write (workflow_dispatch), not Contents: write (repository_dispatch, which could push code).
  The tick starts collect only when Blizzard can have a new snapshot and none is waiting. Signing up for the
  scheduler is the owner's step (docs/ALWAYS-ON.md).
- **Health alerts go to Discord once per episode**: stale data at `alerts.stale_hours` (4 hours, owner Dec 2: kept),
  "collection is back", three failures in a row of any workflow.
- **The Windows tasks start PowerShell through `conhost --headless`**, with a JScript fallback (Microsoft is
  removing VBScript) and the old way last; chosen at install by a probe. Not yet seen on a real PC.
- **Merged onto the security pass** (its design wins): the uploaders' robustness (stable-file wait, deadlines, run
  lock, private temp folder, staged Auctionator replace, said-once refusals) is re-ported onto its workflow_dispatch
  heartbeat and private sync repository. The Mac's and PC's workflow_dispatch ticks carry `source` `mac` / `pc`, so
  their runs are titled "... from the Mac/PC" and the health check still counts them as the owner's ticks.
- **The PC gets the Mac sync as its own scheduled task** (Dec 3, owner: "can't you make it?"), separate from the
  heartbeat: a PC can play, stay on, or both. Its uploads use a random alias of its own; the pipeline already merges
  several uploads of one account by their timestamps. With the heartbeat's token (Actions only) present, the sync
  starts the analysis with it, as the Mac does with its dispatch token.

## 2026-12-03: every change reaches main through a pull request
Owner, Dec 3: "merge all open work; clean up the repo for ongoing development". Sessions on the Mac, the PC and in
the cloud had worked in parallel, and one on the PC committed straight to main with a lint error, so main's CI stayed
red until #23. From now on: a branch from origin/main, a draft pull request, squash-merge when CI is green, the
branch deleted (docs/DEVELOPING.md). The guard is client-side (`.githooks/pre-push`) because the server-side rule
that would enforce it ("require a pull request") would also stop the workflows that push results to main with the
Actions token (research-apply, discord, research, forecast-backtest), and a personal repository cannot exempt them.
The rulesets recommended instead only forbid deleting or force-pushing main (and deleting data). The lab repository
keeps its own rule: its daily block commits to its main.

## 2026-12-04: market alerts must be worth his time (alert floor)
- **The owner's floor (Dec 4, decision card): an alert must be worth at least 1g to him while leveling, 10g at 60**
  (`alerts.floor_gold`). Below it, an alert is a quiet line on the dashboard and never reaches Discord. Why: every
  AH action is manual and competes with questing, which pays a few gold an hour at 39. A five-part analysis
  (thread "Make market alerts worth acting on") found that of the 58 anomaly alerts sent Nov 20 - Dec 4 one was
  worth more than 1g (a 2.5g Runecloth vendor flip).
- **Worth is counted honestly before the floor applies.** A floor on the old worth would have backfired: at 5g it
  passed nine alerts, all worth nothing. So: a spike counts only the units buyers take a day at that price (none
  measured, none: Magefist Gloves "41g", Skinning Knives "1.9g"); supply drops and surges are worth 0 (hold/wait is
  information); his supplies and tools (the plan's `kept`) are worth 0 to a spike or supply alert; items already
  posted are not "held"; market moves, vendor price changes and spikes on gathered goods no longer skip the value
  test.
- Still open, waiting on the owner: a leveling mode (Discord nearly silent until 60), thumbs up/down on each alert
  (suppress-only), and the floor applied to a town trip rather than each item.
- **Dec 5: soulbound goods are not his to sell.** A Sage's Stave alert (bind on equip, worn: soulbound) told him to
  sell into a spike. The addon now reports soulbound units per item (`bags.bound`, `bank.bound`, the client's
  `isBound`); what he can sell leaves out those, bind-on-pickup and quest items. Until his addon reports binding,
  bind-on-equip gear in his bags or bank is left out of alerts (it may be worn) but stays in the sell list. Goods he
  bought lately to resell (Craftsman's Writs) are no longer counted as supplies: their spikes are his to sell into
  (the owner, Dec 5: the Writ alert was "a great alert").
- **Dec 5: selling what he holds has a lower floor** (owner, decision card): a spike on stock he already holds alerts
  from 50s (`alerts.floor_held_gold`; 5g at 60, half the main floor, the session's reading). It is one post with
  nothing to buy. Everything else keeps the 1g floor.

## 2026-12-05: cleanup (owner: "clean up everything and suggest what the next sprint should focus on")
- **STATUS.md is the current state, not the whole history.** It had grown to 943 lines of dated entries, with three
  "Waiting on the owner" lists, two of them from before the API secrets existed. The entries up to Dec 2 moved word
  for word to `docs/notes/status-log-2026-11-27-to-12-02.md`; STATUS.md keeps "Where things stand", one owner list
  and the log from Dec 3. ROADMAP.md is re-ordered for leveling first, with the sprint's candidates under "Now".
- **Research-update issues #2, #9 and #10 closed**: every finding in them was already decided and logged (none
  pending in their update files), so the apply step had nothing to do.
- **Merged branches go through a workflow** (`prune-branches.yml`, started by hand, dry run by default): a session's
  token cannot delete refs, and a branch is deleted only when a merged pull request ends at its current commit, so a
  branch still being worked on, or one without a pull request (`weekly-squash`), is never touched.

## 2026-12-05: the scheduled studies publish through pull requests, and a quiet study is said
Owner's pick (Dec 5, decision card): fix the scheduled studies first. The daily study's scheduled task delivered no
run from Dec 1 (when the tasks moved into this project) to Dec 5, and nothing said so for four days. Two changes:
- **Every scheduled prompt publishes through a branch and a pull request**, squash-merged by the session when CI is
  green, as docs/DEVELOPING.md asks of every change (they said "push to main", written before Dec 3). The private
  lab's daily block still commits to the lab's main (its own rule), with a branch and pull request if that is refused.
- **Nixxle's health check says once when the daily study has not written to research/AGENDA.md for 36 hours**, while
  the study runs (to Dec 17 UTC). Every run writes a dated line there, even on a day with nothing new, so silence
  means it did not run or could not publish. One message per silence, like the other health alerts.

## 2026-12-05: leveling mode for alerts (owner: "keep pushing forward" on the Dec 4 plan)
- **Until 60 Discord stays nearly silent** (`alerts.mode: auto`, leveling below `alerts.gold_level` 60). Buy-side
  ideas (crash, cross_house, cap_arb) are quiet lines even once the War Chest opens at riding: buying to relist ties
  up gold and AH time that questing beats at his level. Merchant flips and selling what he holds still reach him when
  they clear the floor; the morning brief leaves out the wagers. Wager cards themselves are unchanged: play money
  reopens at riding with no second condition (owner, Nov 28), and the cards are how he places one.
- **A target hit reaches his phone only when selling makes the held-stock floor over what he paid** (all modes): the
  plan's target line carries `gain` (units x (price after the cut - cost each); without a known cost, what it nets).
  Dec 4's "Sell target hit: Mageweave Cloth" was 4 units at about half a silver under cost.
- Not done, from the Dec 4 plan: a separate "your town batch is worth Xg" message (the morning brief already leads
  with the batch) and event-hold messages (the brief's next-event note carries them). The Discord alert for those
  waits until the brief proves not enough.

## 2026-12-05: thumbs on market alerts, suppress-only (owner: "keep pushing forward" on the Dec 4 plan)
- **One message per alert, named in its footer** (`ref <type>:<item>:<day>`): a reaction on a message of ten alerts
  could not say which one. Nixxle adopts the webhook's alert messages from the channel itself (no message ids passed
  between workflows), puts 👍 👎 🕒 on them when it speaks (deliver), and reads his reactions when it decides (poll).
- **A tap is a label, not a decision** (learn/alerts/feedback.jsonl): nothing reaches the inbox or the config.
- **The labels only quiet**: per type, Beta(3, 2) updated by his taps with a 30-day half-life (🕒 counts as useful:
  right alert, wrong moment); demoted when P(useful < 0.35) >= 0.65 with at least 4 👎 on 3 market days (five 👎 on
  one evening never quiets a kind); restored under 0.40; one in four of a demoted kind still sent, as a check, so it
  can come back; a 👎 mutes that item's alerts of that type for 72 hours. On by default (his go); `alerts.feedback.
  enabled: false` turns it off. Floors move only by research finding (rule 5): the finding that proposes one from
  the reasons ("too small" piling up for a type) is not built yet: it waits for labels to exist.
- Not built yet, from the Dec 4 design: implicit labels (did the price hold, did he act on it per the addon log) and
  the reply-reason finding.


## 2026-12-05: one floor per town trip, not per line (owner: "keep pushing forward" on the sprint)
- **The auction house trip is suggested only when it is worth making**: everything it sells, after the cut, at
  least the floor for selling what he holds (`alerts.floor_held_gold`: 50s below 60, 5g at 60; his merchant flips
  on the same visit count toward it). Under it the sells stay on the dashboard and in the Quest Log in game, the
  batch line says "Not worth a trip yet: about 26s 79c in all; a trip is worth it from 50s", and his next 10 minutes,
  the morning brief and Nixxle's `quests` don't send him there (the headline reads "2 small sells (not worth a trip
  yet)"). Why: the floor is the owner's standard for anything worth his time (Dec 4); a trip worth 4s could still
  lead his ten minutes.
- **Every line from 3s up rides along**: until Dec 5 the plan listed the six biggest lines and dropped the rest
  without a word. On Dec 5 that was 14 lines worth 3g 47s, among them 109 Silk Cloth a merchant pays 1g 64s for
  (vendor lines sorted last, so they were the first dropped). Lines are now in order of what they bring, a target
  hit or a wager he is closing first; the brief and the next 10 minutes name six and say how many more. The plan's
  minutes count the trip only when it is worth making.
- Unchanged: a line under 3s is "Too small to post" (about 20 seconds a post, which questing pays more for at 39),
  and a merchant flip joins the next 10 minutes from 20s. Both are the same at every level for now: they rise with
  his own gold an hour (the sprint's last item, once the addon update syncs).
- Not done, from the Dec 4 design: a "clears the floor" flag on paper trades. War Chest wagers are 1g at most while
  his gold is this small, so every one would read under the floor; the useful question (would the idea, sized to
  what the market absorbs, clear the floor at 60?) needs its own measure.
## 2026-12-05: the Forever watch (owner: the list must not miss what Classic never had or what Forever changed)
- **What Forever adds or changes is looked for every research run, from our own data**, not left to a session to
  remember: Forever-only goods trading 5g a day or more and not on the list, first listings, items a new client build
  adds, curated names whose Classic item Forever renamed, and Forever test builds on wago.tools
  (`src/wowgold/forever_watch.py`). They are findings like the rest: nothing changes the list unless the owner
  accepts it (rule 5). The audit behind it: `docs/notes/forever-gap-audit-2026-12-05.md`.
- **"Forever-only" is an id with no line in the Classic dataset** (the id range above 24283 when the dataset is
  missing). Ids Forever took from Season of Discovery count as Forever-only: Classic never had them.
- **Its gold a day comes from the daily rows**, which cover every item, not from the market view's hourly sales,
  which only cover items in hourly tracking and read 0 for an item that dropped out of it. The general scouting
  report (`new_mover`) still reads the view; changing it is a separate decision.
- **The bar is 5g a day**, a quarter of the scouting report's 20g: a new good starts small, and the owner said the
  list matters more than the noise of a few extra lines to decline.
- **The addon's names win over the API's "missing" line** (a bug, fixed): 219 Forever items had stayed "item N".

## 2026-12-05 (daily study, evening): H7 built as a number shown, its call left to the owner
- **The other houses' price is shown, not acted on.** H7 cleared Supported (AGENDA): the market and item pages and
  the sell lines show the gap to the other houses (`crosshouse.py`). What it would change in the advice (wait a day
  when cheap, sell when dear) is `selling.cross_house`, false, and finding `R20261205-2159-01` asks him (rule 5).
- **It never waits while he saves for riding.** A day's few percent are worth less than the plan's saving rule
  asks of a hold (25% within 14 days), and mount first stands.
- **The gap is measured the study's way**: the median hourly market value over 6 hours, liquid goods only (10
  listings, 50 units), three other houses at least, the house's own level taken out; the line is 0.20 in logs.
- **One finding, not the run's whole list**: the research run's own data findings (run-up checks, Forever goods,
  derived tags) were dropped from this session's update file; the weekly research update raises them (the daily
  session is held to three findings a day).
- **More of the same** (owner, Dec 5, after the report): "i like it - keep adding more things like that". Every
  result that clears a bar becomes something on his pages in the session that finds it (research/AGENDA.md, "What
  gets built when a bar is met").

## 2026-12-06: gaps, round 3 (owner: "keep going", then "push forward and expand or improve as much as possible")
- **A result counts on its date.** A hit settles the hour it happens and a miss only at the date, so a group read
  before its date was counted by its winners alone (event cards: "100% hit" with none at its date). The paper
  record, the War Chest's source weights and the odds check count a wager once its date has passed and report the
  early hits beside it. A trade stays in the record until 60 days after its date.
- **One simulation clock at a time.** The odds check grades the cards of the clock the run uses (hourly since
  2026-12-02T09:01:43Z) and reports the earlier clock apart: the two are different models and pooled they say
  neither. A verdict and a refit need |z| > 2 and the per-day gaps' 90% range on the same side (AGENDA rule 7).
- **A repeated idea whose target moved more than 25% is a new paper trade**, graded beside the old one: otherwise the
  first card's target is all the record ever sees of the idea.
- **Every good's sales count comes from the market's own rows** (hourly where kept, else the daily rows), with the
  best day counted at most twice the next-best. 30% of the listing stays only for days known from an Auctionator scan
  alone. No threshold or rule was changed with it: what reads the count reads a measured number now.
- **His selling record is counted per auction**, from the addon's post to its end (mail, the game's events, the
  house's rows of his own auction ids), since the first post the addon logged; what it cannot place is named, not
  guessed. A share by price or duration is shown with its counts, never as a rule.
- **Shopping lists are bought to use, never a wager**: no stake, no paper trade, nothing from the War Chest, nothing
  to Discord. Mount first: a list waits for riding (`after`), so nothing on it says buy before then, not even on its
  date. The lines due together are one trip, priced on the day their sum is forecast cheapest; the calls are logged
  and scored by what the goods cost on the day a wait pointed at.
- **The Hardcore houses are watched, not pooled.** Collected from the run that sees 100 auctions, they never enter
  the cross-house prices, the forecast or the Arena: a new economy says nothing about a month-old one. The owner is
  told once; the calendar's launch hour is a finding he accepts or not (rule 5).
- **The War Chest's stakes are sized once**, the placed cards among the rest, so a tap moves no other card. A card on
  what he holds takes no new stake; the long shots he holds count against their quarter; a skipped card stakes
  nothing anywhere. Seven choices were found and left to him (`docs/notes/war-chest-rehearsal-2026-12-06.md`).
- **A wager's units are goods even when he could use the item**; only what he holds beyond the wager is a supply.
- **A curated line's tag field holds tags only** (lowercase words with underscores); anything else is read as the
  note and named by `wowgold config check`.

## 2026-12-07: a merchant flip counts only at his own client's price (owner: "the last few market alerts were completely wrong")
- **What happened.** Five flip alerts on Dec 7 (2:07 to 3:11 pm Phoenix) on camping reagents new in Forever (Lich's
  Index Finger, Golem Heart, Maker's Spark, Essence of Anarchy, Bottled Screams) claimed about 53g, 36g of it on the
  finger. Forever's client tables (build 71309) and Blizzard's item API both say a merchant pays 2g 50s; his game
  client, hovered at 3:24 to 3:31 pm, says 50s. A price changed on the server (a hotfix) reaches neither the data
  files nor the API, only the client. The market had said so for hours (hundreds of units listed under 2g 50s), and
  the market-view path didn't read the snapshot's suspect list.
- **How good each source is, against his client** (every item both price): the client tables 740 of 750 (98.7%), the
  item API 679 of 687 (98.8%), the Classic dataset 87 of 101 (86%). Since Nov 28 only seven items were ever flips of
  1g or more: these five (wrong) and Runecloth and Document Box (his client's price, real). The tables lack about
  1,300 of the ~7,500 items on the market (mostly gear), priced by the Classic dataset alone.
- **A flip is money only at his client's price** (`metadata.client_priced`, `anomalies.merchant_check`): any other
  is a quiet line worth nothing, marked *unconfirmed*, on the dashboard, in Nixxle's `flips` and in the snapshot's
  `state/flips.json` (`confirmed` per row); his ten minutes count only confirmed flips. An item most of whose listings
  sit under the price is unconfirmed even when his client gave it (a change since he last looked).
- **The addon prices every item on the market after login** (`WowGoldData.vc`, `WG:CheckVendorPrices`): flips and
  suspect items first, then his bags, then the market (unpriced first), 8 every quarter second with `GetItemInfo`
  (read-only, nothing clicked), skipping one priced in the last 20 hours. Its record keeps 10,000 items (was 5,000).
  Options weighed: the item API (same data files, about half of Forever's new items missing, Actions-only), the client
  tables (the good default, but never a hotfix), the Classic dataset (soft), the market as a lie detector (it can only
  doubt a price). Only his client knows what a merchant pays today.
- **A newer build beats his client's price only where it changed that item** (`metadata.table_changes`). Before, any
  newer build that differed won: a hotfixed price would have come back with each build for up to a week (the sync
  refreshes an unchanged price weekly).
- **The flip watch list drops an item a merchant now pays less for** than the price that listed it (`flipwatch.recheck`).


## 2026-12-08: accuracy first; an alert is sent only on verified inputs and carries its evidence (owner: "focusing solely on improving our data analytics for ensuring that we actually have accuracy")
- **Measured** (`docs/notes/accuracy-audit-2026-12-07.md`): of 34 spike alerts sent Nov 28 to Dec 7, 2 kept 90% of
  their price three hours on; the median kept 40%. Over every spike hour on house 114 (1,423 first hours) the lowest
  listing three hours on was half the alert's (median 0.51). A spike alert counted at its own lowest overstated its
  worth about twice, and said spikes "rarely hold more than a few days".
- **A spike is counted at half its lowest listing** (`anomalies.SPIKE_KEEP_3H`), what is left by the time he can act.
  The four spike alerts of Dec 6 and 7 (74s to 97s each) would each have been 18s to 41s: quiet lines. The Dec 5
  Craftsman's Writ alert he liked would be one too (about 22s); that is his to revisit.
- **An alert reaches his phone only on verified inputs** (`anomalies.attach_evidence`): a snapshot under 90 minutes
  old, a merchant price his client gave, a day of hourly history and measured sales for a spike or crash. Otherwise
  it is a quiet line that says what is missing. Sell targets need the fresh snapshot too.
- **Every alert shows its evidence and confidence** on Discord and the dashboard: each number's source and age.

## 2026-12-11: the reset after two weeks (owner adopted the proposal as written)
- **Why.** A retrospective of the project (the owner's Claude Doc "wowgold: two-week retrospective and proposed
  reset", Dec 11) found the gold since Nov 28 (10g 18s to about 65g 40s) came from selling stock he held, questing
  past 40, and stopping auction house buys for use; every wager and trade together netted about +40s (eggs +1g 93s,
  shells -77s, writs about -99s after the Dec 8 hotfix, Mageweave about even). The edge work is limited by clean
  market days and a bankroll, not by ideas: the heartbeat lost hours on Dec 1 and Dec 7 to 9, the addon in game is
  still 0.3.0 (the income log, soulbound counts and merchant scan never ran), and owner steps pile up faster than ten
  minutes a day clears them.
- **The goals, in order** (owner's tap, Dec 11, "Adopt as written"):
  1. **Riding**, target Dec 18: sell what he gathers in one town trip around 2 pm Phoenix; no auction house buys
     for use until then. Measured by the gold history crossing 90g.
  2. **Level to 60 at a pace he enjoys**; gold work never costs play time. The raid date is set from his measured
     pace once he reaches 45 (Dec 1 to 11: 0.4 levels a day against the plan's 0.75; Jan 12 looks unlikely).
  3. **The two blockers, this week**: the addon update (`git pull`, `bash mac/install.sh`, `/reload`) and a heartbeat
     on the PC. Measured by the synced addon version matching the repository and 7 market days in a row with 24 of
     24 snapshots.
  4. **After riding, small real stakes scored on real gold**: play money (5g, 1g a bet) reopens under the existing
     rules plus limit orders only, never a thin good, never above craft cost or into a spike. A weekly scoreboard of
     realized profit per bet from the mail against doing nothing; reviewed 30 days after riding (keep, grow, stop).
  5. **Research on a budget**: every running study names the decision it would change and the date it is read, or
     it is closed (by Dec 20).
- **Stop**: new modules, swarm waves, dashboards and Discord features until riding plus 30 days of real results;
  building anything that needs a step from him while earlier steps are undone (at most three asks open at a time);
  daily write-ups when nothing changed (H3 to H6 and B1 close with their readings or move to the Sunday run);
  holding goods for an event spike (sell into the run-up); a daily step that only logs "skipped".
- **Keep**: hourly collection, copper-exact books, tests stated before the data, red teams; the other houses' price
  beside every item, the afternoon selling window, match the lowest; the one-trip sell list; mount first; no
  automation; the raid unlock study (Dec 16), the lifecycle scorings and X7 until its five weeks.
- **Start**: a weekly gold scoreboard (gold on hand, questing, gathering sales, AH spending, realized profit of each
  bet and followed advice) as the headline number; an accuracy gate (no gold figure reaches him unless it comes from
  his client, a sale or the mail; PR #60 does most of it); a patch-risk check on Forever-only goods against the
  hotfix page before any alert or bet; the raid kit plan tied to the new raid date.
- **This replaces** the ROADMAP's "Now" ordering; the Nov 28 decisions (long-term edge is the point, mount first)
  stand, with the edge work now gated on clean days and a scored bankroll rather than more builds.

## 2026-12-13: the direction after the audit: a long-term coach and play caller (owner's tap, then his words)
- **Why.** The audit of Dec 13 (the owner's Claude Doc "wowgold audit: on track, or time to pivot?") weighed about
  three weeks of building against what it earned: wagers and trades net about +40s, and the gold came from questing
  and selling held stock (DECISIONS.md, Dec 11). Moves over hours are where an hourly snapshot is always behind; what
  only this project has is a long hourly archive of seven houses, his own log and an event calendar.
- **The direction** (his tap, option A, then: "a general coach and long term play caller to help make longer term
  wins"; "long term ... 1/4 year at minimum and more like 3/4-1 year between goal setting and achieved outcome"; "I
  want this project to continue being a fun side game"): big calls, each written down before the event and scored
  once after, and a coach for goals a quarter to a year out.
- **His long goals** (Dec 13): an epic mount, without a rush; raid consumables bought "without any thought about
  cost"; two crafting professions in place of Skinning and Herbalism, chosen for healing in dungeons and raids
  (under discussion: Enchanting first in the Herbalism slot, Tailoring later in the Skinning slot, each paused near
  250 until the last 50 points pay); casual raiding and dungeons, maybe battlegrounds at 60.
- **Discord**: he likes "the daily callouts for large things", but most notifications have not been actionable. A
  callout is something that changes a decision for weeks; small market alerts are not the goal.
- **Stop**: the search for short-horizon (1 to 24 hour) trading signals: no new swarm waves or trader families; the
  lab is a finished chapter and its daily block is retired. The daily study ends Dec 16 as scheduled.
- **Keep**: hourly collection (a heartbeat that runs without the Mac comes first), the scoring and the frozen exams,
  the scheduled event studies, X7 to its five weeks in the Sunday run, the cross-house price beside every item.
- **Measured by Mar 1**: 90% or more full market days; calls written before and scored after, better than "prices
  stay the same" on most; at least one call worth 10g or more to him; three or fewer open asks of him at a time.

## 2026-12-13: after riding, the goals are fast leveling and gold making (owner's ask)
- **Why.** Riding is bought. His gold history fell from 66g 8s (Dec 11) to 1g 12s (Dec 12) and his level history
  reads 44 on Dec 12 (38 on Dec 1, 40 on Dec 5, 42 on Dec 11), so the reset's first goal was met on Dec 12, six days
  before its Dec 18 target. Mount first did its job: every screen pressed for riding until it was bought. On Dec 13
  the owner asked: "lets update goblin ledger to focus on the new goal of overall gold making and fast leveling".
  The Dec 12 analysis put his pace at about 0.36 levels a day at that point; 60 by Jan 12 from 44 needs about 0.5 a
  day, and Dec 9 to 12 ran faster than that. Herbs now beat fish (Kingsblood pays at Herbalism 163; Goldthorn opens
  at 170).
- **The goals, in order** (owner, Dec 13):
  1. **Level to 60 fast**, with the raid week of Tue Jan 12 as the target (`capital.goals.leveling`). Measured by the
     pace from his level history (levels a day over the last 10 days), the date at that pace, and what Jan 12 needs.
     Gold work never costs leveling time: the owner's Dec 4 rule stands (gold work only where it beats what normal
     play pays an hour).
  2. **Make gold overall.** The weekly gold scoreboard (the reset's "Start") is the headline number: gold now, gold
     made this week counted from the riding purchase, gold a day. Herbs gathered while questing are sold on one town
     trip; the alert floor stays as it is (1g, 10g at 60; 50s to sell stock he holds).
  3. **The two blockers stay**: the addon update in game (the synced copy is still 0.3.0) and the PC heartbeat.
  4. **Small real stakes reopen** (the reset's goal 4): riding was play money's only gate (`paused_until: riding40`,
     owner Nov 28, "with no second condition"), so the War Chest opens with 5g, 1g a bet, limit orders only, never a
     thin good, never above craft cost or into a spike, and a weekly scoreboard of realized profit. The seven War
     Chest choices that were due "before riding is bought" are due now.
  5. **Research on a budget** stands as the reset wrote it.
- **The epic mount** (riding60, 1100g) is tracked but not reserved (`reserve: false`), so the plan does not go back to
  a saving mode for it. The owner chose this on Dec 13 ("Track it, don't save for it").
- **Stop**: the riding meter and the riding row while no reserve goal is open (they come back when one is); the
  reset's "Stop" list stands, and its clock ("riding plus 30 days") started on Dec 12, so it runs to about Jan 11,
  the same day the War Chest is reviewed.
- **Keep**: mount first as a rule (bets never use gold reserved for an open reserve goal); no automation; the alert
  floor; the one-trip sell list; hourly collection and the scored books.
- **Start**: the plan ("Your next 10 minutes"), the dashboard, Nixxle's morning brief and the addon lead with a
  leveling step (level against 60, levels a day over 10 days, the date at that pace, what Jan 12 needs, on track or
  not) and the gold scoreboard. This is a refocus of screens that already exist, not a new module, so it fits the
  reset's pause. The addon shows it once the update is installed in game.
- **With the direction of the same day** (the entry above): the leveling meter and the gold scoreboard are his
  short goals on the existing screens; the coach and its calls a quarter to a year out (the epic mount among them)
  sit above them.
- **This replaces** the reset's goal 1 (riding, met Dec 12) and its goal 2's "at a pace he enjoys": leveling is now
  the first goal with a date. The Nov 28 decisions stand (long-term edge is the point; mount first, met for riding).

## 2026-12-14: the coach on Discord, judged by value per message (owner: "as active as it can be useful")
- **His words**: "I want discord as active as it can be useful. I'd be happy with hourly updates if they were
  actually valuable." The bar is value per message, not quiet.
- **What goes out**: one coach card a day (8 am Phoenix) and callouts checked hourly, each sent once when its state
  changes, each with a **Do:** line and the gold or healing rank at stake. No message repeats a state; an hour with
  no change sends nothing. Market alerts keep their floors (Dec 4-5) and are unchanged.
- **Two tables the coach page did not carry**: the priest's trainer ranks 46 to 60 (method.gg, Forever prices; the
  ranks a Holy priest uses against the ones that can wait) and the Enchanting route by stage (Warcraft Tavern's
  Forever guide), priced live. The last 50 points of Enchanting are called out only from 60, as the plan says.

## 2026-12-14: the coach lives in the dashboard, as its first tab
- **Why one place**: he plays 30 to 40 hours this week, reads the project from his phone and a second screen, and was
  losing track of what it does. The coach page existed only as `wowgold coach` (markdown) and a Discord card.
- **Inside the dashboard, not beside it**: the dashboard already is a phone app (installable, offline copies, bottom
  bar) published on every run; a second site would mean a second deploy, a second offline cache and a second link.
  So the coach is a tab (`#coach`) and the landing page; the Quest Log ("your next 10 minutes") stays as a tab.
- **One way of doing it**: the tab reads the same build as the markdown and the Discord coach, cut at the markdown's
  headings, so a new coach section needs no site work. It is a screen on the existing dashboard, not a new module.

## 2026-12-14: a patch watch for the facts the plans rest on (owner: "keep adding to your scope for the night")
- **Why.** Forever changed under the plans four times in a week (Dec 8 crates, Dec 10 raid nerfs, Dec 11 herb cut,
  Dec 15 healer tuning announced); the weekly research update read them days late.
- **What.** A list of the game facts each plan rests on (`config/patch_watch.yaml`), checked against Blizzard's own
  posts in every collect run (at most hourly) and by a daily session. Blizzard is the only source of truth; a fact
  from a guide is marked unconfirmed until a Blizzard line names it.
- **What it may change.** The session edits the fact list and writes notes; anything the plan assumes elsewhere in
  config/ goes to the owner as a research finding (rule 5). Discord gets a callout only when a Blizzard post names a
  fact (the Dec 14 rule: value per message).
- **The reset's pause.** This is a new module and Discord message during the Dec 11 pause (to about Jan 11); it
  waits on the owner's merge, which is the decision.

## Dec 14, 2026: one source for the goal numbers (consistency review)
- **Why**: the night's threads stated the same facts differently: the epic mount at 1,100g (settings), 1,000g (the
  coach's ETAs) and 900g (facts.md); the Tailoring switch at 135g, 95g, ~73g and 40g; Mooncloth at 230 on the page
  and 250 in a Discord callout. docs/notes/consistency-2026-12-14.md has the table and a red team of the headlines.
- **What**: `config/settings.yaml` holds them once: `riding60.gold: 900` (`list_gold: 1000`; Honored with Undercity,
  the first epic mount included; timesaver.gg, guided.news) and `capital.goals.tailoring_switch` (`gold: 40`,
  `to_skill: 230`). `coach.goal_numbers` reads them for the coach page and the Discord coach; the constants are only
  fallbacks, and `tests/test_one_source.py` keeps the readers free of literal prices. The research calendar.md line
  (1,200 / 1,100g) and the baselines table (1,100g) carry a correction note; the frozen prediction card keeps its text.
- **The switch gold** is 40g: the owner approved PR 87's four-batch reading (research/tailoring-2026-12-14); the key
  holds it and `coach.TAILORING_TRIGGER_G` is only the fallback.
## 2026-12-14: the record reads v3 and the card factory runs weekly from Jan 11; only placed cards are wagers
- **Weekly factory cards (decision card, Dec 14; his first tap was a mis-click he corrected in words).** Yes:
  `RECORD_RULES = "v3"` (research/predictions/README.md rule 12) and `wowgold predict factory` each week from the
  period of Jan 11, 2027, run by a scheduled session every Tuesday. The factory's record could give a first verdict
  around late May 2027; the hand-written cards are still graded one by one and their own record reads NOT YET for
  years. Before any factory card, the herbs left factory.yaml's goods (he dropped Herbalism for Enchanting, Dec 14).
- **Only the cards he placed are play-money wagers (decision card, Dec 14).** `capital.link: placed_only`: a buy is
  a wager only when he placed a card for it (Place in the addon or ✅ on Discord); any other buy, like the Dec 13
  feathers, is a plain purchase. That frees about 4g 45s of the 5g to be staked again. His own Nov 28 rule: a wager is
  a purchase plus the card he placed.

## 2026-12-14: the coach reads his character instead of asking
- **Why**: the gear, talent, reputation and profession plans of Dec 14 each had to ask him for facts the client
  knows. The addon now records them (0.4.0), read only, and the coach's Character section reads them.
- **Read only, as rule 3 says**: the sheet only asks the client questions; `test_never_acts_in_the_game` now also
  forbids equipping, learning talents and repairing.
- **Recipes are only his own**: a profession window that isn't his writes nothing (it had written 78 Enchanting
  recipes onto his alt).
- **Updating is one run**: `install-sync.ps1` pulls the clone (fast-forward only) before it copies the addons.

## 2026-12-14: the owner accepted every pending finding of this thread's five research updates (41)
- **His words**: "accept the findings" (project chat), confirmed on a decision card: "Apply all 41 findings".
  Updates 20261214-0320, -0945, -1257, -1454 and -1514, applied with `wowgold research apply` and logged in
  research/decisions.jsonl. Dec 13's update 20261213-1946 (another session's) and 20261214-1711 (phase unlocks, made
  after his answer) stay pending.
- **What changed**: the raid unlock's timing and sizes (run-up 10 days out, peak on the night, 3-day decay; healers
  +37%; the four unannounced resistances +35%; pre-raid gear down a fifth), herbs at the unlock, a
  `phase_announcement` event type, lifecycle drifts (pre_raid_bis -6% a week to week 13 then 0; cooldown_product -3%
  to week 13 then 0; raid_consumable 0 then -0.5%; endgame_crafting -3% to week 12 then -0.5%), cost push on (beta
  0.107), the calendar's hotfixes, market shocks, class tuning and 2027 holidays and tiers, new goods tracked, and
  `forecast.shadow: v3`. The two drift findings that turn a number into an {early, late} mapping were refused by
  apply's type guard and written by hand with the same values (logged).

## Dec 14, 2026: the level date is counted in XP and the hours he plays
- **Why**: the meter of Dec 13 read levels a day over 10 days, so every level counted the same; levels in the 50s
  take up to 2.3x the XP of level 40 (Forever keeps Classic's table), and the straight line promised dates the last
  levels can't keep (Jan 15 on his old pace; Feb 4 counted in XP). The owner, Dec 14, at 46: "im leveling much
  faster now ... im expecting to play about 30-40 hours this week".
- **What**: the date is the hours left (XP left at an XP-an-hour rate) at the hours a week he plays
  (`goals.leveling.hours_week`, his words), with his last 5 days' pace beside it. The rate is a stated prior from a
  guide (40k an hour in the 40s, 51k in the 50s) until the addon's XP samples sync; then his own replaces it.
- **Result**: about 45 hours of play from late 46; 60 about Dec 22-25 at 30-40 hours a week, before the raid week of
  Jan 12. The route and the chains to start on the way are in docs/notes/leveling-46-60-2026-12-14.md.
- **Within the pause**: it changes the existing meter; `xp.py` is its table and arithmetic, not a new screen.

## 2026-12-14: reputations and Merchant's Favor are priced from the data (owner: "tool buildout, scope expansion")
- **Why**: his healer recipes (Enchant Necklace - Healing Power, the 300 enchants, Gilded Sandals, Wicked Smoothie)
  cost Merchant's Favor and a standing with Durotar Supply and Logistics, and the epic mount is 100g cheaper at
  Honored with Undercity. The project had only touched these in passing.
- **What the research found** (`research/coach-2026-12-14/reputation-plan.md`): since Blizzard's Dec 8 hotfix crates
  pay Favor and no reputation; three one-time quests (4 crates, 3 writs) take Neutral to Honored; writs are one-time
  per writ, and writs and their items both trade on the AH, so rep costs about 20-30 copper a point bought that way,
  against about 110 by receipts. With the crates and leather he holds, Honored costs about 1.6g cash.
- **Built**: `config/trade_factions.yaml` (facts with sources and grades, hand-edited when Blizzard changes them;
  not a prior, so no research update is needed), `src/wowgold/favor.py` (`wowgold favor`: every crate's cheapest
  bundle and Favor price, writs by cost per rep, the Honored road, Revered/Exalted, the Favor wish list priced,
  Undercity's cloth donations), a section of the coach page; Merchant's Favor is read from the addon 0.4.0 character sheet (currency 3402).
  The Dec 11 reset paused new modules until about Jan 11; the owner's go tonight ("spend the rest of the night ...
  tool buildout, scope expansion") is read as lifting that for this work, as the coach itself was on Dec 14.
- **Assumed, to be measured**: a writ's tier (from its item's level), the coin pouch (a quarter of its maximum, until
  his own quest log shows it), Artisan crate Favor 20/40 and the silver back (one guide each).


## 2026-12-14: the callouts replayed before more are added (owner: "as active as it can be useful")
- **Asked**: would the coach's callouts have been worth his time, and which new ones earn a message? Answered by
  replaying them hour by hour over Nov 28 to Dec 14 (`wowgold replay`, `research/studies/2026-12-14-callout-replay.md`),
  each claim scored as strictly as the spike audit.
- **Found**: the shipped rules would have sent 2 callouts in 16 days, both right, one worth 7s: their conditions
  only came true on Dec 13-14. The 21 market alerts that went out Dec 6-12 scored 0 right, 9 wrong (five vendor
  flips priced at 2g 50s where his merchant paid 50s; spikes that fell within 3 hours), 12 unscorable. The hindsight
  ceiling of better sell timing on what he held is about 35s a day; no buy of his was beaten by 50s.
- **Not shipped**: a sell window on spikes (57 sent, 4 right, 38s) and a buy dip on the plan's goods (17 sent, 4
  right, 3g 89s): noise at every threshold tried.
- **Changed**: a held good is called out only when a week of waiting puts 50s at stake (not when the stock is worth
  50s); the cheap raid kit once a raid week; a new callout for a profession rank to train (Enchanting or Tailoring
  at 50, 125, 200), a step he can act on within the hour.
- **Rule from now on**: a new Discord callout ships only after `wowgold replay --with` shows it right more often than
  not and worth the 50s floor on the history we have, or, when the history cannot test it, only if it is a fact (a
  rank, a goal reached) rather than a market call.


## 2026-12-14: the consumables list in the addon, from one file (owner: "incorporate the consumables purchasing list into the addon")
- **Asked**: the consumables list he reads in his Claude Doc, in the game at the auction house.
- **Built**: `config/consumables.yaml` (kits by class and level; a kit may name a shopping list, so the raid list has
  one source), read by the run (`consumables.py`, plan `consumables`, data file `cons`) and shown by the addon
  (`Consumables.lua`, 0.5.0) and the Shopping page. The addon picks the lines for the level it sees in the game, so
  the list changes at 49, 55 and 60 without a sync.
- **Not a wager and not a shopping call**: a kit says what to carry and what is missing; the raid list's buy-or-wait
  stays on the Shopping page. The Auctionator list caps each line at 25% over its usual price, the raid list's spike
  rule. The Dec 11 reset paused new modules until about Jan 11; the owner's ask is read as lifting that for this work.

## 2026-12-14: a bigger play-money pot (owner: "I want to lean into the play of wagers")
- **His words**: with riding bought and no spending expected before 60, gold is to play with; bigger wagers, more
  often. His tap: 15g pot, up to 3g a wager.
- **With it**: the Dec 11 reset's guards become stake rules (`capital.play_money.guards`: no stake on wild-reset long
  shots, on goods under 5 measured sales a day, above 1.5x the 7-day median, or above craft cost). Bigger lots move
  thin prices against him, and the paper record (about two-thirds of the cards past their date reached their target; research/studies/2026-12-14-card-odds.md) grades small lots at the card's limit; his own
  realized record is about +1g 14s.
- **Then larger**: minutes later he wrote he is "comfortable wagering even more", that his spells are covered, and
  that this is "a fun way for me to play like I'm a stock market trader ... without any real consequences". So the
  pot is **25g, up to 5g a wager, up to 20 open** (his card's larger option, about all he had on hand). Trainer ranks
  46 to 60 (about 50-70g, research/coach-2026-12-14/priest-talents.md) he says he will cover as he levels.

## 2026-12-14: a trading record in real gold, apart from the paper record
- **Why**: with a 25g pot "to play stock market trader", he needs his own scoreline: the paper record grades the
  cards at their limits, not the trades he made, and under `capital.link: placed_only` the buys he made without Place
  were counted nowhere.
- **What**: `ledger.trading_record` scores every buy on a card's tip, placed or not, in real gold (paid against the
  card's limit, sold after the cut, banked and on the shelf, wins and losses), on the Wagers page and Nixxle's
  `record`. It is a view: the War Chest, the stakes and the link rule are unchanged.

## 2026-12-14: the night watch runs around the clock (coordinator, for the owner's "pump more tokens" ask)
- **Why**: market day Dec 13 lost six hours (18 of 24 on all seven houses) because no watch existed yet while the Mac
  slept. The watch as merged stood down while the Mac ticked and could only come back with GitHub's schedule (about
  four runs a day), so nights between scheduled runs were still lost (12 hours of Nov 28 to Dec 13 in a replay).
- **Changed**: one watch is always alive. It rests while the owner's computer ticks (starts nothing), takes over
  within the hour when it goes quiet, hands over to one successor every 5 h 30 min, and is restarted by the Mac's
  collect ticks and by scheduled runs when none is running or waiting. Bounded to one running and one waiting; off
  switch: repository variable `WATCH_RELAY=off`. Free on a public repository.
- **X7's sale days** (later the same evening): a sale day needs only its outcome window (hours 20-23) in full; base
  days stay full days. Decided by the project's coordinator on the owner's behalf after he saw the question and
  replied "keep pushing for more"; reversible (AGENDA X7 amendment). Dec 13 kept its outcome window, so base day
  Dec 6 gets its week back.


## 2026-12-15: the War Chest waits for the Tailoring switch (owner: "lets pause the wager pot and push for tailoring faster")
- **Why**: the switch (about 45g over two trips) earns about 11g a day of Mooncloth once done; the War Chest's 25g and
  new wagers delay it. He cleared his wager stock at the auction house the same evening.
- **Changed**: `capital.play_money.paused_until: tailoring230`, a new tracked goal (`reserve: false`, so the plan keeps
  its leveling and gold meters). The pause texts name the goal; a paused budget is not set aside. The plan keeps what
  an open shopping list still buys instead of selling it (`shopping.keeps`).
- **Resume**: `goal done tailoring230` on Discord, or `done: true` with `done_on` in settings.

## 2026-12-15: the Tailoring materials are bought on the day, in two trips (research/tailoring-2026-12-14/BUYING.md)
- **Why**: the route's cloth has been flat for three weeks and thousands deep, and the forecast's dips on it have
  been worse than "no change"; buying early only ties up gold he does not have. The disenchanted Runecloth Belts pay
  back in dust, not gold, so one sitting needs about 44g cash; two trips need about 21g and 24g.
- **Changed**: a second shopping list (`tailoring-230`) on the dashboard's Shopping page, with a 10% spike line.
  The owner said yes (Dec 15).

## 2026-12-14: buying a wager through the panel places it (coordinator, for the owner's "keep pushing for more")
- **Why**: the real-wager scoreboard (PR 109) found 13 of 15 real trades bought without Place, so the War Chest never
  counted them under `capital.link: placed_only`, and 5 trades paid 3g 14s over their cards' limits.
- **Built**: `WagerBuy.lua` (0.7.0), the Restock button's twin: one button down today's War Chest cards, each searched
  in Auctionator capped at the card's limit; a buy of a card searched from the panel writes the Place (with the card's
  terms, `via: "buy"`, kept by the inbox and the wager log).
- **Kept from placed_only**: only a buy through the panel's search places a card. Buying the same item any other way
  (cloth for tailoring) stays a plain purchase; the row offers Place (`via: "ask"`) instead of assuming. Rule 3 holds:
  the search is his click and the buying is Auctionator's window.

## 2026-12-15: dungeons against questing from his own addons (owner: "see if you can access its data"; "remember ive played a lot of afk hours")
- Dungeon runs are read from Dungeon Journal and questing history from RestedXP rather than tracked anew: both already
  hold weeks of his play. Goblin Ledger copies their numbers only; party members, loot winners, the journal's export
  key and RestedXP's comms data are never copied (the repository is public).
- RestedXP's /played includes AFK time (owner, Dec 14), so its questing pace is shown as a range: a floor (every
  minute counted) and a focused figure (the best quarter of the recent questing-only levels). Dungeon runs are taken as
  timed (nearly always full effort). Levels with a dungeon run inside them are left out of the questing side.
- Gold an hour is coin plus merchant value on both sides, so they compare; disenchant or auction value is extra on both.

## 2026-12-14: the level meter uses his own /played rate, not the guide's (coordinator's pick; owner decides at merge)
- **Why**: RestedXP's per-level /played shows 22.5k XP an hour at levels 42-46 (24.8 hours for 559,800 XP), not the
  guide's 40k, per logged-in hour (AFK with the baby included, owner Dec 14; his full-effort dungeon runs made
  about 2x that). His XP a calendar day since Dec 9 (137k) agrees: about Dec 30, where the meter said Dec 24.
- **Built**: `goals.leveling.xp_hour: {40: 22500, 50: 28700}` (the 50s rate scaled by the guide's 51/40) and
  `xp_hour_from`; the meter labels it his own (`rate: "played"`). The addon's own XP samples still win after two hours.
- **Alternatives**: keep the guide's rate until the addon's samples sync (only hours away, but a 15-minute sampler
  over one session swings with a dungeon or an AH stop); a flat 22.5k into the 50s (Jan 3 at 35 hours a week).
  Notes: docs/notes/leveling-forecast-played-2026-12-14.md.

## 2026-12-15: one data line before the numbers (owner: "keep pushing to ensure our data analytics is top notch")
- **Why**: the audit (docs/notes/data-audit-2026-12-15.md) found inputs that went stale or thin with nothing on the
  screen that used them: his save's age, overnight holes in the snapshots, a weekly job failing for two weeks.
- **Built**: `datahealth.build`, one line on the screens he already reads (Coach tab banner only when something is
  off; the coach page and the morning card always), and first-failure alerts for weekly workflows. No new page, no
  addon change.
- **Alternatives**: a data-health dashboard tab (one more page to open, the Status tab already exists); alerting a
  stale save on Discord (a day without play is not a fault, so it stays a line, not an alert).

## 2026-12-15: the forecast shows today's price wherever it has not proven an edge (owner: "top notch" analytics)
- **His tap**: "Merge, strict fallback" (decision card, Dec 15). `forecast.scorecard_fallback` stays on (code
  default): a kind of good and horizon whose last 28 days of scored forecasts are NO EDGE or HARMS against "no change"
  (block-aware interval) shows today's price and band, and its "wait" / "hold for a rise" calls say "no edge". The raw
  forecast is still logged and scored, so a cell earns its way back. research/studies/2026-12-15-forecast-scorecard.md.

## 2026-12-15: gold an hour by activity, measured, and the dates it gives (after the owner's "keep going")
- **Why**: the first Tailoring trip's date and the epic mount forecast rested on a guess for questing gold (the Dec 15
  play plan: "a rough estimate"). His records already held enough to measure it.
- **Built**: `rates.py` and the coach page's "Gold and XP an hour, by activity" section: questing (gold history +
  auction log + RestedXP: 1.9g a logged-in hour, 1.3-2.3g, net of training, repairs and flights; 22.5k XP), dungeons by
  name (Dungeon Journal), merchant sales, auction sales, disenchanting the blues he wins; and the dates at 30-40 hours a
  week (first Tailoring trip `first_trip_gold: 21`, the switch, level 60 with the XP range, the epic mount with the
  income plan from that level-60 date, also a row in the epic mount table). Accountant Classic is wired in: the Mac and
  PC syncs upload it without its GUID lines, the pipeline keeps its transactions and days (`ledger.ingest_accountant`),
  and its questing days replace the history line at 8 logged-in hours over 3 days. No addon change.
  research/studies/2026-12-15-activity-rates.md; numbers in `config/measured_rates.yaml` (measurements, not priors).
- **Alternatives**: Goblin Ledger's own money log (its `why` is a guess from the open window; Accountant files a
  purchase at a mailbox as AH, the log as mail) and its XP samples for logged-in time (they stop while no XP comes in;
  Accountant counts minutes online by hour); per-day questing rates from RestedXP (its /played is known only at
  level-ups, so a day's hours would be invented: the window's hours are bounded instead).

## 2026-12-15: a missed hour is said at once; the alarm for "GitHub stopped" lives outside GitHub
- **Why**: the monthly coach found 12 of 17 market days full, weeks after the misses. The cause (no heartbeat while
  the Mac slept) was fixed Dec 14 by the watch around the clock; what was missing was hearing about a miss when it
  happens, and an alarm that does not share GitHub with the collector.
- **Built**: stale alert at 2 hours (was 4); a closed hole said once; the existing `HEALTHCHECK_URL` ping only while
  the newest snapshot is under 75 minutes old; the watch relays after a failed loop. Auctionator's chunked database
  read again (silently empty since Nov 28).
- **Alternatives**: a second always-on watch on GitHub (shares GitHub's fate, adds job slots); alerting at 1.5 hours
  (Blizzard moved its minute by 1.5 h once); backfilling the lost hours from Auctionator (it keeps days, not hours,
  and the daily rows exist already).

## 2026-12-14: a healing gear list on the coach page (owner's ask, Dec 14 night)
- **Ask**: the owner, Dec 14 night: spend the night on "research and analysis, tool buildout, scope expansion"; he
  wants the most healing from his priest in dungeons and raids. The thread's brief: the best healing gear per slot
  before raiding, the enchants, what to pick up from 46 to 60, a short "get these first" list with costs, and add it
  to the coach where it fits.
- **Decision**: the list lives in `config/gear.yaml` (data, with its sources in the header) and the coach page reads
  it through `gear.py`. It only reads: prices on the primary house, his synced level and Enchanting rank. Nothing is
  bought, posted or sent to Discord, and no wager comes from it.
- **Why the coach and not the plan**: gear is a call weeks out (what to buy at which level), the coach's horizon; the
  daily plan keeps leading with leveling and gold.
- **The reset's pause on new modules** (Dec 11, to about Jan 11) is lifted for this by the owner's ask the same
  night; `gear.py` is a section of an existing page, not a new screen or Discord feature.
- **Stats**: Wowhead's Forever tooltips are the source (the Nov 28 calibration); his own tooltip wins, and a line that
  reads differently in game is fixed in the file.

## 2026-12-15: no new addon buttons until tried in game; orientation in one place
- **Rule (owner, Dec 15, relayed by the project's coordinator)**: a new addon button or in-game feature does not
  merge until it has been tried in the real client. Reading saved data or the repository is not held by this. PRs
  114 (0.8.0) and 118 (0.9.0) stay open for that test.
- **Orientation**: CLAUDE.md holds the standing decisions of Dec 15 (data analytics first, the strict forecast
  fallback, the War Chest paused until `tailoring230`, the addon rule), where his character data comes from, and
  the list of scheduled workflows and sessions, so a new session reads one file. STATUS points to it instead of
  keeping its own copy of the schedule.


## 2026-12-15, evening: research updates of Dec 6-15 decided; PRs 114 and 118 merge before the in-game test
- **Owner, Dec 15**: "go with your suggestions on these and merge the add-on changes now before I try them. We can
  always fix anything that breaks." This lifts the in-game-test hold for PRs 114 and 118 only; the rule stands for
  later addon buttons.
- **Applied** (issues 56, 70, 127, 130): every new good to track, the reagent tags, the Dec 1, Dec 10 and Dec 11 hotfix
  markers, the Dec 8 shock's cause (the camp-workstation reagents' merchant price 2g 50s -> 50s, and their universe
  notes), the 14-day default drift (+2.05% a week), collectible drift -6%, cost push beta 0.121, the faire drop run-up
  0.4, and the notes-only findings.
- **Ignored**: the Dec 6 7-day default drift (+4.03%; superseded by Dec 13's 14-day reading on the same key) and
  "confirm Winter Veil" (only the client tables and sites quoting them give Dec 15; stays `estimated` until his own
  client or a Blizzard post shows it). The merchant floor the pipeline uses was already 50s for all six reagents
  (his client's prices, synced by the addon); only the notes still said 2g 50s.

## 2026-12-16: research update of Dec 16 decided (issue 138): the Dec 16 raid nerfs on the calendar
- **Owner**: "go with your suggestions" (Dec 15) and, relayed Dec 16, keep pushing the recommended work while he is
  away. All ten findings applied: the Dec 16 raid nerfs as a `market_rule` marker (`raid-nerfs-dec16`, 18:00 UTC
  estimated; no hotfix numbers yet), so forecasts and the raid shopping list read raid consumables against it; nine
  goods tracked; the notes-only findings recorded.
- **Tags given by hand**: Gingerbread Cookie (Winter Veil cooking) and Preserved Holly moved from the automatic
  promotions into the `winter_veil` group, so the Winter Veil prior and decay read them instead of the default drift.
- **Alternatives**: waiting for Blizzard's hotfix post with the numbers (the marker's date matters more than its
  size, since a `market_rule` carries no prior); leaving the holiday goods untagged until after Winter Veil.

## 2026-12-16: raid readiness on the coach page
- **Built** (ROADMAP Now 1, left since Dec 13): a "Raid readiness" section of the coach page from his sync and
  `config/raid_ready.yaml`: the level gate, The Watchers' standing and the raid weeks from the trash's Friendly to
  Honored (770 a boss, first five bosses), and the Drakefire Amulet chain's next step from the quest ids in his
  turn-in log. A section of an existing page that only reads (the Dec 14 gear precedent); no addon change.
- **Alternatives**: asking the addon for `IsQuestFlaggedCompleted` on the chain's ids (an addon change, held by the
  Dec 15 rule; the turn-in log suffices because the chain starts at 55, after the log began); a Discord line (the
  pause on new Discord features to about Jan 11).

## 2026-12-18: consumable kits ranked by tier, and a kit for the mage alt
- **Owner**: "do some analysis on the current consumable suggestion aspect of the addon and tune as necessary. I also
  want to add a similar section for my mage alt ... always rank by value from 'need this' to 'probably dont need this'".
- **Built**: a `tier` per kit line (1 Need, 2 Worth it, 3 Nice to have, 4 Probably don't need = optional), lines kept
  in tier order; the priest's kit retuned from what he bought and used and the Dec 17 prices; a `mage` kit for the Fire
  alt from level 1 to 60; the Shopping page shows each line's rank and marks each class's kit at that character's
  level. Why each line sits where it does: `research/coach-2026-12-18/consumables-review.md`.
- **Alternatives**: a value score computed from prices each run (rejected for now: the effects that make a good worth
  its price, such as the kill-XP share or a shared potion cooldown, are judgments, not prices); cooking the Well Fed
  food and teas on the priest (the materials cost more than buying since the Dec 17 hotfix left them alone); the tier
  word in the in-game panel (an addon change, held by the Dec 15 rule until he tries it).

## 2026-12-18: his rested bar in the leveling step
- **Ask**: the owner, Dec 18: "spend another session figuring out how to provide more value to me".
- **Finding** (his synced XP samples, Dec 14-18): the priest's rested bar grew from 1.6k to 62.8k (half of level 47)
  at about 22k a day away, 17% of the level a day, a little over Classic's 15% in an inn. His Dec 16-17 session
  spent 5.6k of it in about 37k XP, because most of his XP is quest turn-ins, which rested XP does not double.
  Spent each day on kills, the refill is about 600k XP by Jan 12, over a quarter of the 2.1M that 60 still needs.
- **Built**: `xp.rested_use` measures the refill and the spend from his samples (time away and play told apart as
  `measured_rate` does); `plan.leveling_status` carries `rested`, and the leveling step adds one line (the bar, the
  refill, what his last week spent, and "start a session with a dungeon or a hub of kill quests" when he spent under
  half of it). The line rides `next10`, so the dashboard, the brief, Nixxle and the addon show it with no addon
  change. Nothing is bought or posted.
- **Alternatives**: a separate coach-page section (another screen while he levels); assuming Classic's 5% per 8
  hours (his own refill is measured, and Forever's may differ).

## 2026-12-18: a 24-hour veto instead of a yes for each finding and fix
- **Owner's tap, Dec 18** ("Yes, with a 24-hour veto"): recommended research findings and fixes that don't touch the
  addon, bets or gold are applied or merged 24 hours after a session tells him, unless he says no. Rule 5 still
  holds: he decides, by vetoing within the day instead of ticking each issue. In-game addon features keep the Dec 15
  rule (tried in the client first).
- **Why**: research issues 143, 146 and 149 and PR 147 waited 1-2 days after he had twice said "go with your
  suggestions".

## 2026-12-18: the level-60 date at the hours he actually logs in
- **Ask**: the coordinator, on the owner's "keep pushing forward" (Dec 18): base the level-60 date on the hours he
  plays, not the 30-40 a week he expected on Dec 14.
- **Finding** (Accountant Classic and his XP samples, Dec 14-18): 4.4 logged-in hours on the priest from Accountant's
  install (Dec 14, 7 pm) to the end of Dec 17, about 9.6 a week; about 2.5 of them earned XP (46k XP). His XP
  samples have no XP gained off the record (each login starts where the last session's samples ended, but for the
  last minutes of a session), so no play is missing from the count.
- **Built**: `plan.played_week` measures his logged-in hours a week on the leveling character (the last 7 local days,
  from 3 days of records, the install day from its first hour). It replaces `hours_week` in the leveling step, the
  coach page (Level line, "What these rates say", the income plan's 60 date) and the coach's Discord card
  (`capital.goals.leveling.hours_from: played`; `stated` brings back the 30-40). The step says the hours a week the
  raid date needs at his rate. On the data of Dec 18: 60 about **Feb 13** at 9.6 hours a week (was Jan 2 at 35);
  Jan 12 needs about 21.7 logged-in hours a week from now. The gold dates on the coach page move with it (first
  Tailoring trip Dec 23, the switch Dec 31).
- **Alternatives**: his XP a day straight from the samples (Apr 16 at the last 5 days' level pace: one slow week
  decides it); XP-earning hours only (a different unit from the /played rate the date uses).

## Dec 19, 2026: the order of the buys before the raid date (owner, Dec 19: "Ok")
- **Why**: the Dec 18 budget added every buy to one sum due Jan 12 (138g against a 21g pace). His records say the
  gap is buying (75.7g at the auction house in the week since riding, against 47.6g of sales and about 50g of play),
  that he holds 20g of supplies beyond his kits, and that at his measured hours he is 53 on Jan 12, not 60.
- **Proposed**: the Tailoring switch first (a Mooncloth nets 43g against 37g all in; a day of delay costs 10.9g),
  class training by level and healing ranks only, Enchanting to 225 for the Legacy point after the first Mooncloth,
  the raid kit's core once his pace reaches 58. Deferred: Enchanting 225-250. Dropped: the raid extras, Tailoring
  150 on the mage (the priest's switch passes 150 and 225).
- **Owner, Dec 19**: "I'm not immediately concerned with gold - that's a longer term goal. Right now I tooled up
  for the next several levels of dungeons and questing". So the supplies he holds are leveling stock, never a sell
  line (`spare: false`), and the gold step gives the order with no verdict on his pace (`pressing: false`).
- **In the code**: budget lines by level (`levels`, `from_level`), the auction house's two sides on the gold step,
  the raid list after `tailoring230`. Study:
  `research/studies/2026-12-19-gold-order.md`.


## 2026-12-19: research updates of Dec 16-18 applied under the 24-hour veto (issues 143, 146, 149)
- **Owner's tap, Dec 18** ("Yes, with a 24-hour veto"); no veto by Dec 19 18:30 UTC. Applied with the CLI, logged in
  `research/decisions.jsonl` as his, as the Dec 15-16 updates were.
- **Applied**: Winter Veil and Forever-only first listings, the six renamed curated goods, fire resistance's persist
  0.05 to 0.20 and decay 3 to 2 days, the Dec 9 raid profiles (raid consumable, raid tank, farm herb, raid melee),
  the goods traded daily, the Dec 16 raid-nerf numbers and the Dec 17 herb hotfix on the calendar, 3.6 herbs a node,
  build 1.60.1's two items, and cost push off (reagent costs no longer lead crafted items).
- **Ignored**: the Dec 16 and Dec 17 drift readings for pre_raid_bis and collectible, superseded by Dec 18's readings
  of the same keys (the Dec 15 precedent).

## Dec 19, 2026: the profession planner lists crafts that sell on the auction house, and does not route by them
- **Why**: the path priced every craft at a merchant's price, so Enchanting 200-219 read "Lesser Wizard Oil, sell to
  a merchant" while Twisted Nether Wands sold on the house for 62s over their materials (`research/studies/2026-12-19-market-read.md`).
- **Built**: `profpath.auction_crafts` and a section of the printed plan: recipes up to the target whose product
  lists for 10% or more over its materials after the 5% cut, with 2 or more counted sales a day over the last 3 full
  market days. An untracked product's price is the median of those days, so one lone listing sets nothing.
- **Alternatives**: crediting auction prices inside the search (a market that sells 8 a day cannot take 25 crafts,
  and the path would chase one high listing); a lower gain floor (5% let bolts in at 8c a craft, inside the noise).
## 2026-12-19: a route for the main reads the main's skill; unknown recipe skills are guessed from the product
- **Ask**: the owner, Dec 19: "keep rolling with the research - fixes - updates - analysis"; a quality pass.
- **Decided in code** (display only; no price, prior, bet or goal changed):
  `leveling.build` takes the main's own rank for a route with `character: main` (not the best rank on any character);
  `farming.training_prompts` quotes what a rank opens only for the character the list was built for;
  `farming.recipes_to_learn` leaves out a recipe with no listed skill when its product's level puts it more than 25
  points over his skill (`skill_guess`: 5 a level); `forever_watch.find_classic_name_shifts` skips a line whose note
  names its Forever item.
- **Alternatives**: per-character reach everywhere (`farming.owner_reach` keeps the best rank, which is right for
  "can anyone of mine make this"; only the three places that speak about one character were wrong); dropping
  unknown-skill recipes altogether (most of Forever's new recipes have no listed skill, and the cheap ones are the
  useful part of the list); a `checked` list in settings for the renamed goods (the note on the line keeps the
  reason next to the line).

## Dec 21, 2026: outside claims are labelled; veto PRs are listed until merged; plans use measured hours
- **Why**: the review of Dec 21 (owner: "re evaluate all of our work so far and lets work to improve our weak areas and
  lean into our strengths"). Three repeat failures: a commenter's figure was passed on as fact in the shoulder
  comparison (he caught it); PRs under the 24-hour veto were left open after the window (164 since Dec 20), because
  the session that opened them had ended; and dates built on the hours he expected (30-40) where he logged 10-15.
- **Decided** (working rules, CLAUDE.md "How to work"; no code, price, prior, bet or goal changed): an outside figure
  names its source and reads "unchecked" until checked; STATUS.md's "Open pull requests" lists every open PR and what it
  waits on; CLAUDE.md states the measured hours beside his estimate.
- **Alternatives**: a scheduled job that merges veto PRs on its own (left out: merging stays a session's step, in the
  open, and a session was blocked from doing it unasked today); dropping the owner's estimate from CLAUDE.md (it is
  still what he expects, and the gap is the useful part).

## 2026-12-20: the level date counts XP and hours in one unit; one level-60 date on every screen
- **Ask**: the owner, Dec 20: "a full refresh of the project... catch errors... improve the plan".
- **Decided in code** (display only; no price, prior, bet or goal changed): `xp.sample_level` reads a level-up sample
  that carries the old level's XP bar as the old level; the level bar's rate is `xp.logged_rate` (XP over the hours
  Accountant logged in the same window) when the hours a week are measured (`hours_from: played`), with the active
  rate beside it; the coach page, raid readiness, the income section and the gold cases take the bar's date; the coach
  reads the played hours at the run's clock; the kit median starts after the last `respawn_change` on the calendar;
  the Enchanting callout holds back the Tailoring switch's gold until Tailoring is trained.
- **Alternatives**: fixing the level-up sample in the addon (in-game code waits for his test; the Python fix also
  reads the samples already synced); keeping the active rate and shrinking the hours by an AFK share (two estimates
  multiplied; the logged-in rate is one measurement in the date's own unit); dropping the kit call outright (it is
  right once the median reflects the new normal).


## 2026-12-22: class training in the gold budget is WhatsTraining's Forever table, not two guides
- **Ask**: the owner, Dec 21: "If there are areas we could simply pull data from other addons I'd rather not remake
  the wheel."
- **Decided** (a gold-budget number: merges on his word): `capital.goals.gold.budget`'s class-training line takes the
  healing ranks' costs from WhatsTraining 12.1.1's Forever priest table (`Classes/Camelot/Priest.lua`, updated by its
  author from Forever's trainers), less the 10% Forever's trainers give at Honored (he is Honored with all three Horde
  cities that train priests). 48-60 heals: 23.6g, was 57.7g; the line is no longer marked a guess. Every rank but the
  race and talent ones comes to 87.5g.
- **Alternatives**: waiting for his trainer bill (`/gl train`, PR 161, waits on his in-game test; it still wins when it
  syncs); keeping the guides (they carry Classic Era's prices, about 1.5x Forever's at 50-60).

## Dec 24, 2026: the priest's consumables kit retuned for 52-60
Owner, at 51 nearly 52: "reconfigure my AH buy list in game for me at level 52". The in-game list is the leveling kit
(`config/consumables.yaml`), so the kit was retuned on his own record (auction buys Nov 28-Dec 24 less what he holds at
the Dec 24 sync): about 28 Greater Mana Potions, 12 Sage's Tea, 10 Bat Hachee, 7 Lesser Mageblood, 5 Superior Healing
used. Greater Mana 10 -> 15; Superior Healing and Lesser Mageblood carry on to 60 (questing), Major Healing joins at
55 for dungeons only (3, tier 2: 23s against 3s); Bat Hachee to 60 and tier 3 (he eats it). His second talent spec
(bought Dec 24) is not in the sync yet; spec-specific lines wait for his word on it.
- Dec 25: his second spec is Shadow, for questing (owner). Added Lobster Stew (20, tier 2: Well Fed +28 spell damage
  and +5% kill XP for ~5s, Wowhead Forever tooltip checked) and Lesser Wizard Oil (5, tier 3); Elixir of Shadow Power
  and Arcane Elixir shown as optional (tier 4, ~90s and ~58s an hour); Bat Hachee optional (Lobster Stew does its job).
  Same day (owner: consumables for both Holy and Shadow until 60): one Well Fed at a time, so Sage's Tea is the Holy
  food and Lobster Stew the Shadow one; Wicked Smoothie and Bat Hachee made optional; Wizard Oil added as optional.
  Tooltips from Wowhead's Forever tooltip endpoint, Dec 25: Shadow Power and Arcane Elixir last an hour.
- Dec 25 (owner: "spend a bunch more tokens ingesting endgame minmaxing guide content ... dont rely on classic - forever
  is the game ... ensure future conversations have the true real picture"): priest advice now starts from one checked
  page, `research/priest/README.md`; a fact not on it is unknown in Forever until a Forever tooltip or his client shows
  it. The leveling kit was rebuilt from it for both specs, ranked by effect per silver at house 114 prices.

## 2026-12-21: Goblin Scout works a slice per frame (0.3.1)
- **Ask**: the owner, Dec 21: the addons must do nothing that gets them blocked or disabled; Scout kept being
  disabled and warnings kept coming.
- **Decided in code** (addon, waits on his in-game test): no Scout handler does unbounded work in one frame; work is
  cut by a clock (`debugprofilestop`, `FRAME_MS` 3) and a row cap (`CHUNK` 500), and browse events only ask for one
  read. The client's own addon meter is the measure (`/scout` prints it).
- **Alternatives**: a smaller saved-file cap (it would lose sightings and the cost was the parsing in one frame, not
  the size); dropping tooltip lines (they cost a table lookup once the index exists).

## 2026-12-25: the 53 to 60 route is dungeon-led and its numbers are ForeverDB's
- **Ask**: the owner, Dec 25: the best level for Blackrock Depths and the other dungeons, without derailing questing.
- **Decided** (research page only, no code): one clear of each dungeon with all its quests, in the order the zones
  beside them come up; quest XP and minimum levels are taken from ForeverDB's player records, names and rewards from
  Forever tooltips, and prerequisite links stay "unchecked" because every source for them is Classic's.
- **Alternatives**: questing only (his measured 20k to 36k an hour against 46k to 61k for a first clear with quests);
  guide totals for dungeon XP (ConquestCapped's were within a few percent but name no source).


## Dec 25, 2026 (night): the priest's kit by "the best I can use"; the reference gets a second pass
- **Context**: owner, Dec 25: "fully investigate min maxing this character for the remaining leveling and into the end
  game", then "avoid lower level consumes and stick to the best i can use (besides where gold really pushes us towards
  alternative)" and "free up bag space". Eighteen research passes (notes in
  `research/priest/notes-2026-12-25-minmax/`) found the open-source Forever simulator (wowsims/forever: the game's
  per-rank spell text, every item, consumable groups, measured evidence notes) and built two models on it.
- **Decided** (his rule; he said tonight's work may merge without waiting):
  - `config/consumables.yaml` leveling kit: Lobster Stew is the Shadow food and Sage's Tea the Holy one; Greater
    Mageblood and Greater Cleric's replace the Lesser ones at 55; Cleric's Elixir stays off (64s against the Greater's
    27s two levels later); Superior Mana Potion is the Holy potion; Wizard Oil, Shadow Power and Greater Arcane are
    optional (about 1% XP an hour each); Elixir of the Mongoose is one bottle, as a test. Off the list: Lesser Arcane,
    Arcane, Wicked Smoothie, Bat Hachee.
  - `research/priest/README.md` section 9 carries the second pass and corrects sections 1 to 6 where they were wrong
    (wand finishing, Improved Mind Flay 35%, Litany 5/10%, low-rank formula, Dark Sacrifice rank 4, T0.5's cost).
- **Not changed, for a later session**: `gear.py`'s two weight profiles (new weights are in README section 9),
  `config/gear.yaml` (suffix greens, Stormcloth Vest, the Blackrock Depths pieces), `config/professions/enchanting.yaml`
  (Lesser Mana Oil, Wizard Oil and Runed Arcanite Rod are vendor formulas, not trainer recipes), `raid_ready.yaml`
  (the Brooch is one per group; the door hides four bosses), and the addon's `levelLog` (broken for levels 50-52 and an
  hour ahead of the XP samples, found by the records pass).
- **Alternatives**: keeping the per-silver kit (Spotted Yellowtail, Lesser Arcane): cheaper by about 17s an hour of
  questing, but more kinds in his bags, which he asked to end.

## Dec 25, 2026: the Tailoring switch is done; the War Chest waits for his word, the raid list for level 60
- **Context**: his sync of Dec 24 shows Tailoring 230 and Mooncloth learned (the first one sold for 40g 94s), and his
  gold log the 50g second talent spec. `tailoring230` was still open in settings, so the coach page dated a "First
  Tailoring trip" for a tailor at 231, and by rule 2 as written, marking it done would have set the 25g War Chest
  aside again while he held 6g.
- **Decided** (owner, Dec 25: tonight's new work may merge; the choice between reopening and staying paused was made
  by the project's coordinator, not by him, as the one that stakes no gold and is undone in one line):
  `tailoring230` and `dualspec40` are done on Dec 24; `play_money.paused_until` names `warchest_go`, which only his
  `goal done warchest_go` (or `done: true`) closes; the raid shopping list waits for `level60` in the same way, so it
  never says "buy now" below 60 (the kit halved Dec 16-25; `research/studies/2026-12-25-gold-to-raiding.md`).
- **Alternatives**: reopening the War Chest as rule 2 read (25g set aside from 6g); leaving the goal open (the plan
  keeps listing a buy he has made).


## Dec 25, 2026 (night): camping joins the priest's auction buy list
- **Context**: owner, Dec 25, 2:13 am: "Based on all recent findings update the auction buy recommendations (in addon)
  so I know what to grab next time im there". The kit of the entry above already carried the night's consumable
  findings; the camping findings (`research/priest/notes-2026-12-25/10-camping.md`) had reached no buy list.
- **Decided** (his ask; tonight's work may merge without waiting): `config/consumables.yaml` leveling kit gains Basic
  Campfire Kit 20 and Fish Bowl 20 at tier 1 (+8% to every stat for an hour for about 3s, more than any elixir on the
  list) and Camp Tent 10 at tier 3 (he cannot place one; a leatherworker in his group can, and each is 2.5% of a
  level). Three notes over the addon's 120 characters were shortened. Counted against his 12:35 am sync (6g 7s): at
  53 the list is about 2g (13 Lobster Stew, 5 Lesser Cleric's, 1 Mongoose, the camp lines); at 55 the Greater elixirs,
  Major Healing and Sweetpaw Jam add about 5.4g.
- **Alternatives**: a Runecloth Reagent Bag (2.25g) and the gear buys are not kit lines: the addon counts bags, bank
  and mail, not what is equipped, so a bought bag or robe would show as missing for good.

## Dec 25, 2026 (afternoon): only the strongest Cleric's elixir on the priest's buy list
- **Context**: owner, Dec 25, 3:14 pm: "for the priest i only want the highest clerics elixer in my buy list - if im
  healing i want the best items not something thats a half measure". The kit carried Lesser Cleric's Elixir (+20, 8s)
  to 54 because Cleric's (+30, about 60s) cost eight times as much. He had already bought 8 Cleric's by the 3 pm sync.
- **Decided** (his word): `config/consumables.yaml` carries Cleric's Elixir (level 45) for 45-54 and Greater Cleric's
  (level 55, +40) from 55; the Lesser is off. Levels are the item table's and the tooltips of README section 3.
- **Also changed, the coordinator's call on the same words** (easy to turn back; the card put to him was withdrawn):
  Major Healing Potion (level 45, 1,313-2,188, about 22s) is the healing potion from 45 and Major Mana Potion (level
  49, 1,350-2,250, about 75s) the mana potion from 49. Superior Healing and Superior Mana stay as "drink what you
  hold, do not restock". Mageblood, the mana oil and Sage's Tea have nothing stronger he can use at 53.

## Dec 25, 2026: camp objects are also advice, not only goods
- **Context**: owner, Dec 25: "the camping is a big part of the game and you managed not to know about it?" The camp
  objects were in `config/universe.yaml` since Nov 29 with their buffs, but no advice for the priest ever read them.
- **Decided** (a session's fix under his Dec 25 permission for that night's work): the priest reference carries a
  camping section (7a) from the items' Forever tooltips and his records; advice about leveling pace or raid buffs
  checks it. Nothing in settings, the universe or the addon changed.
- **Alternatives**: a plan line or addon reminder for the hourly camp (an addon change, so it waits for his word).

## Dec 25, 2026: the waiting addon PRs merge before their in-game test, on his word
- **Ask**: the owner, Dec 25: "feel free to merge any open work now rather than wait".
- **Decided**: PRs 152, 158, 161 and 170 merged without the in-game test the Dec 15 rule asks for; the test stays on
  his list (STATUS, "Waiting on the owner"), and what it finds is fixed forward. 158 is Goblin Ledger 0.9.2 (Legacy
  points, achievements, explored zones, read only); 161 is 0.10.0 (trainer bill, reward pick, `/gl xp`, town check:
  chat lines only, nothing acts in the game); 152 the consumable ranks; 170 Goblin Scout 0.3.1 (a slice per frame).
- **Alternatives**: keep waiting for the test (the four had waited 4 to 7 days and kept colliding with main); a combined
  test build first (built Dec 21, not tried).

## Dec 25, 2026: the screens follow the Dec 25 plan; two settings say what he dropped and what waits for 60
- **Ask**: the owner, Dec 25: "review and update any out of date data within the project so we stay aligned with our
  current assumptions and goals".
- **Decided** (a session's fix under his Dec 25 permission for that night's work):
  `owner.leaving: [Skinning]` takes a profession he is dropping out of the farm lists, the rank prompts and
  sell-or-hold, even while a character still has it in the sync (the mage's Skinning 75). His words: Skinning dropped
  on the priest (Dec 23), the mage drops it for Engineering once the priest is 60 (Dec 25).
  `capital.goals.professions_wait: {until_level: 60, names: [Enchanting]}` holds the coach's Enchanting stage and
  rank prompt until 60, as the gold study of Dec 25 found (section 4). Tailoring is not in the list: his climb to
  300 is staged by the same study (belts to 254 any time, the rest after the first raid week). `owner.professions` now names what he has. No bet, War Chest or addon change.
- **Undo**: empty `owner.leaving`, or delete `professions_wait`: the screens read as before.
- **Alternatives**: change nothing in code and only fix the documents (the plan page would keep telling him to skin
  and to train Artisan Enchanting); gate by gold instead of level (his gold swings by 40g with each Mooncloth).
- **Not changed**: the frozen prediction cards whose questions he has since answered (Skinning, Herbalism, Tailoring
  before 60); they are scored as written.



## Dec 25, 2026: the active quest log and more of the character sync; the game's own calls are the source
- **Ask**: the owner, Dec 25: sync the quest log, and "whatever other data you can find that you aren't already
  syncing from the game or other addons".
- **Decided in code** (addon 0.11.0, merged that night under his permission for the night's work; untested in the
  real client): the quest log comes from the client's `C_QuestLog`, read only, one reading 5 seconds after the last
  change. RestedXP does cache quest names and objectives, but without level, zone or "ready", so the client is the
  source. Talents and Legacy perks come from the trait trees the way the
  client's own windows read them. From other addons only what they already keep and we would otherwise rebuild:
  RestedXP's guide step and flight points, Dungeon Journal's flight points and flight times.
- **Left out**: other players' names (party lists, RestedXP comms), guild, chat, macros, RareScanner (its file holds
  other players' data), spellbook (the trainer's bill of 0.10.0 covers what is left to train), anything that asks the
  server (/played and raid info are read only when the client announces them).
- **Alternatives**: copying RestedXP's quest cache (partial); a flight master scan with `C_TaxiMap` (two addons he
  runs already keep the list).

## Dec 25, 2026: a systems checklist, so a Forever feature is never filed only as goods again
- **Context**: owner, Dec 25: "the camping is a big part of the game and you managed not to know about it?" Camping was
  in the research update of Nov 29 as auction items, and the Dec 25 leveling notes listed its guide as not fetched;
  neither reached him as advice. A pass over Forever's systems that night found eight more of the same kind (library
  books unturned in his bags, First Aid potions, ready-made camp objects, the reagent bag slot, battleground rank).
- **Decided**: `docs/FOREVER-SYSTEMS.md` holds one row per system (what it does for his characters, told or not, what
  is unchecked), and CLAUDE.md's "How to work" sends every session there before it advises. A row is `told` only with
  a date and a place.
- **Alternatives**: a memory note only (the Dec 25 one exists, but a scheduled session reads the repository first);
  a check in code (nothing to compute: the gap was a question nobody asked).

## Dec 25, 2026: Tailoring goes to 300 on the priest; the mage stops at Mooncloth
- **Context**: the gold study said to leave Tailoring at 231 until 60 (about 250g for no use before raid essences).
  The owner, on the coordinator's note that Mooncloth needs only 230: "ill go to 300 on the priest and just to
  mooncloth on the mage".
- **Decided** (owner): the priest climbs to 300 (the raid healing crafts, Truefaith, a Legacy point); the mage takes
  Tailoring to 230 once he is 35, for a second cooldown. The plan stages it: Runecloth Belts to 254 any time (9g
  net when disenchanted), the remaining 240g or so after the first raid week is paid for
  (`research/studies/2026-12-25-gold-to-raiding.md`, section 7).
- **Alternatives**: all of it before Jan 12 (it would take every Mooncloth and the training money); stopping at 295
  (enough for Truefaith; the Conviction pieces need 300).

## Dec 25, 2026 (night): the min-max pass's config corrections are applied
- **Context**: the min-max entry above left corrections "for a later session"; the owner's ask that night was to
  bring out-of-date data in line with the current assumptions.
- **Decided** (a session's fix under his Dec 25 permission for that night's work): the healing gear weights follow
  the model with Prayer of Mending (Spirit 1.34, Intellect 0.84, mp5 2.70; mana lasts: 0.25 / 0.14); the necklace
  enchant's 5 shards; Stormcloth Vest listed; three Enchanting formulas marked as vendor formulas; the Barrow Deeps
  gate reads as guides now describe it, labelled unchecked; Sage's Tea 12 on the raid list (about 80s more a week);
  Insight among the Favor targets.
- **Undo**: `WEIGHTS` in `src/wowgold/gear.py` (the old numbers are in its comment); `qty` of Sage's Tea in
  `config/shopping.yaml`.
- **Alternatives**: weights for a build without Prayer of Mending (Spirit 2.5, Intellect 1.45, mp5 5.5 on long
  dungeon bosses): his talents are still not synced, so if his Holy spec has no Mending, the old order is nearer.
- **Not decided here**: the other raid-list suggestions (Sacred Candles, Greater Arcane Protection, Fire Protection
  2 a kill) and the addon's `levelLog` fix wait for him.

### Dec 25, 2026 (night): the level log is repaired, and one Arcane potion joins the raid list
- **Why**: the two items the last alignment pass left for him; the coordinator passed on that both are easy to undo,
  and his word for that night covers addon changes made that night.
- **Level log**: RestedXP is the source, and it had lost the boundaries of his levels 50 to 52 (no end for 50, neither
  for 51, no start for 52). `sessions._level_spans` now reads a run of levels with lost inner boundaries as one span
  (its hours and XP are whole; a run with a dungeon in it is still left out). No addon change is needed for that.
- **The hour**: RestedXP's dates are the realm's clock, an hour ahead of Phoenix, and the addon read them as local
  time. Goblin Ledger 0.11.1 takes the realm's lead off each stamp (`C_DateAndTime.GetCurrentCalendarTime` against
  the computer's clock, to the half hour; nothing changes where that call is missing). Not tried in his client: it
  joins the in-game check of 0.10.0 and 0.11.0. Check: level 48's start in the sync reads Dec 19 23:16 Phoenix.
- **Raid list**: Greater Arcane Protection Potion, 1, among the extras (Amethrax; boss guides, unchecked in a raid).
  Sacred Candles and a second Fire potion a kill stay off: he asked for a short list (Dec 14).
- **Undo**: the line in `config/shopping.yaml`; `ahead` in `WG:CopyLevelLog`.

### Dec 25, 2026 (evening): the gear players look for gets its own hourly watch, by random suffix
- **Why**: owner, for every class, level and slot: "I also want the top 10 items any player might want for that slot
  per level tracked. We need our eyes on that data more than any other gear".
- **Decided**: a separate `gear/` tree for house 114, not a longer `state/tracked.json`. The tracked list feeds the
  forecast, the alerts and the wagers, and 3,600 slow-moving greens would crowd them; its rows are also keyed by the
  base item, which mixes a 20-copper "of Spirit" with a 12-gold "of Shadow Wrath". Rows are written only when a piece
  changed: about 1.3 MB a day gzipped, against about 7 MB a day plain for the same pieces as tracked items.
- **Suffixes**: read from `item.bonus_lists` of the item auctions (probe run of Dec 26, 04:29 UTC: 52,828 of 176,564
  listings carry one, all of them known suffix ids).
- **The list** is made outside the repository (Forever's item data and the open-source Forever simulator); only item
  ids, how many lists a piece is in and its best place are committed. The rankings themselves are not published here.
- **Undo**: delete `config/gear_watch.csv`: the watch writes nothing without it.
- **Alternatives**: raising `tracking.max_hourly_items` to 5,000 (above); his Auctionator scans by suffix (only when he
  scans, no sales count).

## 2026-12-26: the route from 56 puts Mount Hyjal ahead of Lower Blackrock Spire and Blackmaw Hold (owner)
- **Owner**: "it would make sense to take a few diversions and knock out these high reward quests rather than waiting
  until I hit 60 to do them"; he agreed to the order: RestedXP to 56, then Sunken Temple, Blackrock Depths and Dire Maul
  East, Mount Hyjal alone between runs, Lower Blackrock Spire and Blackmaw Hold last.
- **Why**: a quest handed in at 60 pays no XP; Hyjal's quests are solo and carry rewards he wears into raids. The three
  dungeons give about 476,000 of the 795,000 XP from 56 to 60, Hyjal the rest (`research/priest/route-53-60.md`).
- **Cost**: Lower Blackrock Spire's and Blackmaw Hold's quest XP (about 195,000) is lost if they wait until 60.
- **Undo**: run them at 59 when a group forms and skip the same amount of Hyjal.

### Dec 25, 2026 (evening): the endgame gaps are closed or named
- **Why**: the owner, Dec 25: "keep pushing to fill gaps in your knowledge ... fill ALL GAPS". This pass took life at
  60: raid entry, the boss cards, Reals and Favor, Tier 0.5, reputations, level 60 dungeons, PvP, the Forever systems
  nobody had read, and the guild scene. Nine notes in `research/endgame/notes-2026-12-25/`, summary in
  `research/endgame/README.md` (what was wrong, what changes in the advice, what is still unknown, his checks).
- **Corrected in the repository** (a session's fix under the 24-hour veto; no addon, bet or gold setting touched):
  `config/raid_ready.yaml` (the Onyxia chain is 15 quests, Blood and Thunder first; Upper Spire's Seal; the Guardians
  and Watchers lines), `config/gear.yaml` (where the Devout pieces drop, the Tier 0.5 cost, the Reals rule, the
  bracer formula's Revered), `config/calendar.yaml` (the Wild King's -40%), `docs/FOREVER-SYSTEMS.md` (rewritten),
  `research/priest/README.md` (debuff types regraded to tooltips, Tier 0.5, Reals, world buffs).
- **Advice that changed**: no Tier 0.5 before raid tier (about 496g, not 220g); no plan to bank Reals until one drops
  for him below 60 (cap 250); trinkets by raid (Royal Seal in The Barrow Deeps and Onyxia, Second Wind in Hyjal
  Summit); Onyxia's chain starts at 55 in Kargath and costs no gold.
- **Left for others**: `config/income60.yaml`'s In Demand satchel odds and the Essence income line (gold settings:
  his word, and the gold thread's subject); adding Mount Hyjal's quests to the 53-60 route (the route thread's).
- **Undo**: revert the PR; nothing here changes a number a screen computes except the raid readiness chain's count.

## Dec 25, 2026 (evening): the priest's guesses replaced by checked answers
Owner: "keep pushing to fill gaps in your knowledge ... fill ALL GAPS". Nine research passes over the simulator's game
data, Forever's interface code, his synced data and 90 Forever tooltips. The summary is `research/priest/README.md`
section 12 (renumbered Dec 27); the reports are `research/priest/notes-2026-12-26-gaps/`.
- **His sheet**: the healing of 400 was 304 of his own (289 on item lines, 15 from three armor kits), 16 from Jewel of
  the Guard Captain's forest bonus and 80 from the world buff Rallying Cry of the Dragonslayer. Raid plans use 304
  and about 6% crit. Both models are rerun on his own stats and his synced talents (no Wand Specialization,
  Meditation 3/3, Dark Inspiration 3/5): Holy weights fall about 6%, cast to the kill gains 5.2% over a light wand
  finish, Shadow consumables are worth half the earlier figures.
- **Talents**: 51 points is the cap and he has them all at 58. Inner Focus for the free Holy point. End builds
  16/35/0 and 17/0/34, no reset.
- **Consumables**: Elixir of the Mongoose is the crit elixir (same aura as the Owl; game data). The kit asks for 2 and
  the raid list swaps the Whale for it. The mage's Major Healing Potion line starts at 45 (tooltip).
- **Suffix greens**: every suffix is known and priced from his Auctionator database; "of Healing" head and legs are
  55 healing each for about 6.4g together.
- **Not changed, waiting for his word (addon)**: the stats scan at logout stores zeros; the per-item healing reading
  over-reads Devout pieces; `WowGold.lua:776` errors on system messages. `wowgold quests` now treats an all-zero
  sheet as no reading.
- **Not changed, another thread's call**: `gear.py` weights and `config/gear.yaml` picks (the gear-goals thread was
  sent the findings).
- **Undo**: revert the pull request; the Mongoose lines are in `config/consumables.yaml` and `config/shopping.yaml`.
- **Addon 0.11.2, on his word** ("fix the bugs", Dec 25, 6:13 pm): the sheet scan keeps the last reading when the
  client answers zeros at logout, and the per-item healing reading skips set-bonus lines (each Devout piece read 29
  for a true 11). The third fault reported, the error at `WowGold.lua:776` on system messages, was already fixed in
  0.9.1 on Dec 10: the twelve errors in his sync are all from Dec 10 and none is newer. Not tried in his client; it
  joins the in-game check of 0.10.0 and 0.11.0. The armor kits' +5 is still not counted per item (its tooltip line was
  not read); the sheet's own healing number is the one to trust.

## Dec 26, 2026: checked facts replace guesses in the profession files, the gold study and the income plan
- **Context**: the owner had been told a pattern was a vendor's that is a rare drop, and found in game that no city
  trainer teaches Bolt of Runecloth. His word: fill every gap, label what is not checked. Seven write-ups
  (`research/gaps-2026-12-25/`) grade each claim measured, sourced, guide or unknown.
- **Decided** (a session's fixes under the 24-hour veto; no bet, War Chest, gold goal or addon code is touched):
  - `config/professions/tailoring.yaml` and `enchanting.yaml` follow Wowhead Forever's pages and tooltips. Two new
    source kinds: `quest`, and `reputation` with the standing in `requires`. The planner treats them as it treats
    `drop` and `favor`: left out unless he knows the recipe or `--sources` names the kind, never offered as a detour
    or in the "crafts that sell" table, because it cannot see his standing.
  - `profpath.trainer_for` reads `teaches_to` as the highest learn skill a trainer teaches (`<=`). Checked at 225 in
    Enchanting (Wowhead spell 13890 and his own known recipes). Where a boundary is unchecked the files keep the old
    behaviour: Enchanting's Journeyman trainers read 149, Josef Gregorian reads 199 (the Tailoring write-up asked
    for 200 under the old rule: the same boundary), with `ranks_to` naming the rank cap so the coach still sends an
    Expert to the city trainer.
  - The disenchant table gains Earthenweave Cuffs (62 disenchants) and Runecloth Belt's 1,395. Tailoring 231 to 300
    is about 180g with disenchanting (125g to 227g), not 252g; the Silithus route (191g) is not open to a Neutral.
  - `config/income60.yaml`: Maraudon `[23, 33, 45]` from boss tooltips, `quests60` `[6, 8, 14]` (grade C) from his
    own 48-53 stretches, two new farm sources (Zul'Farrak, Dire Maul East) marked `fun: false` so his fun-only week
    does not rise; the reset cap and the "80% less" note reworded to what Blizzard and the tooltips say.
  - The gold study and the post-hours study carry dated rechecks in place of the numbers that were wrong.
  - `wowgold gear-search` (reads data we already hold) and the Auctionator backfill's units fix (a suffix piece's
    plain key already holds every suffix).
- **Undo**: `git revert` of the PR restores every file; singly: `teaches_to` / `ranks_to` in the two profession
  files and the `<=` in `trainer_for`; the two rows in `forever_disenchant_observed.json`; the `gold` lines of
  `maraudon` and `quests60` and the two new sources in `income60.yaml`; `plain` in `auctionator.daily_rows`.
- **Alternatives**: keeping `<` and Josef at 200 (then Minor Speed and Gloves - Strength stay a trip to Uldaman,
  against a sourced and measured fact); adding the two left-out Enchanting rows and loosening the reagent test
  (safer left out: neither is on his route); Zul'Farrak's mid without the Mallet (45g an hour instead of 52g).
- **Not decided here** (his word): the addon's disenchant rows for item level 51 and up; the class-training lines of
  `capital.goals`; the deposit-rate wording in settings; keeping per-suffix Auctionator rows on the data branch.

## Dec 26, 2026: three proposals of the gap pass have his word (disenchant odds, prices by suffix, healing ranks only)
- **Context**: the gap pass left what touches the addon's in-game code, the data branch and his gold goals as
  proposals (`research/gaps-2026-12-25/PROPOSALS.md`). The owner answered three of them on Dec 25, 6:35 pm Phoenix:
  "yea" to A1 and to C ("start saving auction prices by suffix, such as 'of Healing'"), and to B1 "I'll stick to
  healing ranks only now". They ride in PR 200; the other proposals stay open.
- **Decided** (his word; applied by a session):
  - **A1, addon 0.11.3**: `Loot.lua`'s disenchant rows for greens of item level 51 and up use Forever's observed
    odds: 51-55 Dream Dust 73% x3.6, Lesser Eternal 24% x1.65, Small Brilliant 3%; 56-60 Illusion Dust 74% x1.55,
    Greater Eternal 23% x1.6, Large Brilliant 3%; 61-65 Illusion Dust 74% x3.5, Greater Eternal 22% x2.5, Large
    Brilliant 3% (Wowhead Forever disenchant lists, n = 1,561 / 404 / 806, Dec 25-26). Numbers only: no button,
    text or behaviour changes, so the Dec 15 hold on untested in-game features is not the question; it still shows
    in his game only after `bash mac/install.sh` and a reload. The version is 0.11.3 because PR 199 (another
    thread, open) takes 0.11.2: whichever merges second keeps the higher number on the same lines.
  - **C, prices by suffix**: `auctionator.import_file` also writes `backfill/auctionator/pve-horde/suffix/<day>.csv`
    (`item, suffix, min_low, min_high, qty`) and `static/suffix_items.json`; the per-base day files are as they
    were. `wowgold gear-search --suffix <number, measured name or all>` lists one row a suffix. Seven of
    Auctionator's suffix numbers have names (`auctionator.SUFFIX_NAMES`, measured from his own posts); the other 45
    print as "suffix 12". Measured on the upload of Dec 25 against a copy of the data: 484,998 rows in 30 day files,
    10.5 MB once (the days Auctionator still held), then 0.49 to 0.75 MB a full scan day; 1,621 bases.
  - **B1, healing ranks only from 54**: the healing-ranks table of `capital.goals.gold.budget` stays the budget
    (14g 40s for 54-60); its comment records his word and the bills he paid when he bought every rank (11g 61s at
    48, 16g 20s at 50, 19g 49s at 52). Filed as `owner.class_training: healing_ranks` (finding R20261226-0142-18,
    `research/decisions.jsonl`). The gold study's training line goes from "50g to 75g" back to 14g 40s and its
    gold-at-60 band from 12g / 160g / 290g to 71g / 196g / 290g: the same rows summed with the one row changed, the
    others not rerun.
- **Undo**: A1: the three rows and the version lines (`Loot.lua`, both TOCs, `WowGold.lua`, three test pins). C: the
  two writes in `import_file` (`_write_suffix_days`, the bases); the files on the data branch can be deleted, nothing
  else reads them but `gear-search --suffix`. B1: `owner.class_training` and the comment; no budget value changed.
- **Alternatives**: for A1, waiting for his in-game test (it adds nothing he can see beyond the numbers); for C,
  tracking gear families hourly (25 MB to 308 MB a month and nothing for suffixes: gear.md 3b); for B1, replacing
  48-52 with what he paid (they are spent; the line budgets what is ahead).
- **Notes**: the research update file of this session (`20261226-0142.yaml`) keeps only the owner finding; the run's
  17 data findings were taken out by hand so they are not posted to him as cards, and the weekly run makes them
  again. The `probe` run for `bonus_lists` (proposal C, "Related") is not part of his yes.

### Dec 26, 2026: flips get their own tab on the auction house panel (addon 0.12.0)
- **Why**: owner, Dec 26: "Clean up the in game addon ui", then "Remove flips from ah page or move to their own tab".
- **What**: the panel beside the auction house has two tabs, remembered between visits. *Buy & sell* (opens first):
  today's wager buys, the consumables kits, *Sell today*, the Wager and Restock buttons. *Flips* (its tab shows the
  count waiting): the flip trial line, *Bargains*, *Merchant flips* and the Search flips button. Search all searches
  the open tab only. The flip toast stays (setting `toast`); a click on it opens the panel's Flips tab instead of the
  ledger. The ledger's own Flips page is unchanged.
- **The rest of the cleanup** (same PR; the coordinator passed on that he wanted the whole UI gone through, read on
  his own synced data in the mocked client): the Arena and Scout tabs show only while something waits there
  (Gladiators to hire, findings to decide; `/gl arena`, `/gl scout` still open them); the Wagers page's *Watching*
  section opens folded (a dozen dense lines with nothing to do while the War Chest is paused); the minimap tooltip
  drops "Bought without Place" while the War Chest is paused; the panel's Buy & sell tab no longer repeats the
  paused line its header already shows.
- **The plan's town step names both** (the coordinator's call; wording only, no gold setting changed): it read
  "Vendor your Lesser Wizard Oil ... ~4g 47s" when 4g 37s of that was merchant flips. Now the title names the sell
  and the flips, the larger first ("Merchant flips and vendor your Lesser Wizard Oil"); it reaches the Quests page,
  the login line and Discord with the next synced data, no addon change (`plan.next10`).
- **Not tried in his client**: it waits for his in-game check (Dec 15 rule: no new in-game feature merges before it).
- **Undo**: revert the PR; nothing is saved but `WowGoldDB.ui.ahTab` (and a fold he clicks).

## Dec 27, 2026: items a merchant refuses have no merchant floor (the Blinding Powder flip alerts)
- **What he saw**: alerts kept saying Blinding Powder was listed under its vendor price; he bought one (90c) and the
  merchant would not take it. 17 `vendor_arb` alerts in December, claiming 1g 16s to 4g 24s each.
- **Cause**: every source we trust priced it at 1s 25c: Forever's client tables (ItemSparse `SellPrice`), and his own
  client (`GetItemInfo` sell price, so `vendor_sell_client.json` marked it confirmed). The tables also carry
  `Flags_1` bit 0x1000 (`ITEM_FLAG2_NO_VENDOR_VALUE`): a merchant refuses the item whatever `SellPrice` says. Flash
  Powder and the other reagents merchants do buy have `0x6004`, Blinding Powder `0x7004`.
- **Wider than one item**: 312 items in build 1.60.1.71619 carry the bit with a price above 0: Instant Toxin, the
  Creeping Pain/Anguish/Torment poisons, every enchanting dust, essence and shard, Nexus Crystal, Elementium Bar,
  the Bloated fish. Blinding Powder is the only one that ever alerted (the others are 1c or not traded).
- **Fix**: `wago.parse_itemsparse` reads the flag (`nv` on the client rows, row format 2; a store at the old format
  re-reads its current build once, with no "price changed" news); `metadata.apply_no_vendor` runs last in
  `apply_client_vendor` and sets the merchant price to 0 for those items over every source, his client included
  (the old price kept as `sell_was`). No flip, alert, watch list or plan line counts a floor for them.
- **Left for his word (addon)**: in game, the auction house panel's flip check asks the client (`Merchant.VendorPrice`),
  which still says 1s 25c; with the item gone from the synced flip list it is no longer put in front of him, but a
  bag item he holds could still be checked. Teaching the addon the refused list is an addon change.

## Dec 27, 2026: gold at 60, the open gaps rechecked (overnight research)
- **Dungeon cap**: planned as five entries an hour per account, all dungeons together (player reports on Wowhead's
  Forever forum; Blizzard's "each dungeon" wording is the only hint otherwise). Alternating dungeons no longer counts
  as a way past it; his one test settles it.
- **Seal of Armorcrafting**: one per Guardians of Hyjal reputation step (Friendly, Honored, Revered, Exalted) from
  Aisarra Nightmeadow's quests 96344, 96366-96368; no gold line for it.
- **Repriced**: Mooncloth 34.6g a cast, Tailoring 231-300 213g with disenchanting, Enchanting 225-300 55g, satchel
  about 19g. The plan's order holds. Research text only: `research/gaps-2026-12-25/gold60-recheck-2026-12-27.md`.

## Dec 27, 2026: the mage's Alchemy 225 -> 275 priced (`research/studies/2026-12-27-mage-arcanite.md`)
- **Found**: 225 to the first Arcanite cast costs about 20g in cash and 14g to 17.5g after the crafts sell back (5g
  Artisan at Rogvar, Stonard, or Shurome, Felwood; 5g recipe, also on the AH; about 21 Greater Mana Potions then about
  42 Elixirs of Greater Agility, from Forever's own skill colours, read from the client table SkillLineAbility through
  wago.tools, and the trainer windows recorded by EG Link). It pays back in two or three casts at Dec 27's 7.5g a cast, but
  the margin fell 0.53g a day over 14 market days (Arcane Crystal up). Alchemy 300 after that is a cheap Legacy point
  (about 4g net). Arcanite and Legionite share one 47-hour cooldown (client spell category 310), so Legionite is an
  alternative, not a second income. The old pair-test "Alchemy 4.9g a day" is about 1.9g a day at one cast per
  Mooncloth login. Artisan needs level 35 (trainer record; the client gives rank spells no level).
- **Proposed (nothing spent before then)**: decide at Alchemy 225 with the study's script: go to 275 if the 7-day
  margin of the better transmute is 4g a cast or more. His call when Glas gets there.

## Dec 27, 2026: one answer per fact (consistency pass)
- **Decision (session, under the Dec 18 veto rule)**: where project notes and repository pages disagreed, the answer
  in `research/consistency-2026-12-27.md` section 1 is the one to use; each row names its grade and source. Pages are
  corrected in place only where no open PR touches them; settled questions are marked answered rather than deleted.
- **Not decided here**: the class-training table at 60 (two spells counted, the trainers list four healing ranks; his
  gold goal), `gear.py`'s Holy weights (a later code PR), the settings comment on Tailoring (PR 212's list waits for him).

## Dec 27, 2026: every approved finding and update applied
- **His word** (thread "Apply all approved findings and updates", answering the coordinator's list of open items): "I
  say yes to all the ones besides the ones I need to confirm in game, which I'll do later".
- **Applied**: all findings of research updates 20261220-1942 and 20261227-1951 (31) and R20261214-1827-03 (the wager
  odds setting); the Dec 27 gold repricing (gold study section 9; training at 60 10g 8s in `capital.goals.gold.budget`);
  the unchecked labels B2 and A2 of `research/gaps-2026-12-25/PROPOSALS.md`; D's one raid list (the gold study reads
  `config/shopping.yaml`).
- **Not changed**: the War Chest stays paused (`warchest_go`); RECORD_RULES v3 and the weekly factory run were already
  his since Dec 14; A3 was not on the list; the in-game checks stay his.
- **Undo**: revert the PR; `research/decisions.jsonl` keeps the record either way.

## Dec 27, 2026: the market clock (buy time, sell time, neutral) in the addon
- **His ask**: buy consumables and gear at the low times of the day and week, sell what he gathers at the peaks, and
  an indicator of whether he is playing in a buy time, a sell time or a neutral time.
- **Measured** (research/studies/2026-12-27-buy-sell-clock.md): all five kinds he trades held in each of four left-out
  weeks. Raid consumables run about 10% dearer Tuesday to Thursday evenings than Friday to Sunday middays; cloth, fish
  and enchanting mats fetch 2 to 4% more at their best hours; gear is about 2% cheaper late at night. On his own month
  of trades it would have been worth about 3g (1% of 466g traded): he already buys under-market listings, which beats
  the clock. The weekday side rests on four weeks.
- **Built**: `clock.py` rebuilds the pattern once a day from the last four weeks and re-tests it out of sample
  (`learn/clock/114.json`, settings `market_clock`, `wowgold clock`); a kind that fails is "unknown", never a guess.
  Addon 0.13.0 `Clock.lua`: a line at the top of the auction house panel, the minimap tooltip, `/gl clock`.
- **Split** (Dec 27 evening, his "update everything before my next session"): the pipeline half (clock.py, the
  `clock` field in the data file, `wowgold clock`) merged in PR 222 so the test build installed on his Mac has data to
  show; older addons ignore the field. The addon half (Clock.lua, addon 0.13.0) waits for his in-game check (Dec 15
  rule) in its own PR, combined in one test build with the flip removal (PR 223).
- **Undo**: revert the PR.

### Dec 27, 2026: merchant flips and bargains removed (addon 0.13.0)
- **Why**: owner, Dec 27: "I've never actually seen a flip that I can execute in the time that it's active. It
  usually just research the normal value by the time I see it." Measured on a month of hourly snapshots
  (`research/studies/2026-12-27-flip-speed.md`): 1-3% of real merchant flips were still listed one hour later, none
  worth 1g; the only ones that lasted were false (wrong merchant prices, Blinding Powder). Every real flip worth 20s+
  bought at the snapshot would have made about 0.9g a day; his own flips netted about nothing. Bargains that last an
  hour lose 8% at the median when resold. He chose "Remove flips entirely" on the decision card.
- **What**: gone from the toolkit: the `vendor_arb` alerts (market view and snapshot), `plan.flips`, `plan.flip_watch`,
  `plan.bargains`, the town step's flips, Nixxle's `flips`, the dashboard's Merchant flips and Bargains, the settings
  `flips.min_profit`, `watch_days`, `watch_max` and `anomalies.min_flip_gold`. Gone from the addon (0.13.0): the
  panel's Flips tab and Search flips (the panel is one list again), the flip toast and its setting, the ledger's Flips
  page, its key binding and `/gl flips`, Flips.lua (flip lots and the Sell flips button), the flip tag on purchases.
- **Kept**: the hourly record `learn/flips/` (`flipwatch.record`, `flips.margin`), `state/flips.json` (its suspect list
  still tells the addon which merchant prices to ask the client for), the merchant floor on tooltips and "vendor your
  N, don't post them" for what he holds.
- **Tried in his client**: Dec 27, the 0.13.0 build with the market clock ("i reloaded - i like the changes").
- **Undo**: revert the PR.


## Dec 27, 2026: no sell alerts for the consumables he keeps for himself
- **Owner, Dec 27 (6:35 pm Phoenix)**: "i dont want market alerts to sell consumables im holding for my own use".
- **What changed**: every good any kit in `config/consumables.yaml` names (any level, optional lines too) is left out
  of the holdings the market alerts read (spike, supply drop and surge: no "you hold N: list some now"; Wizard Oil
  drew one at 01:32 UTC Dec 28), and is never "spare" on the gold step, however much he keeps (he stocks extra in the
  bank on purpose). Goods no kit names are unchanged. Split out of the storeroom PR so it needn't wait for the addon test.
- **Undo**: revert the PR.
## Dec 27, 2026: consumables restock like a storeroom (min and restock levels, addon 0.14.0)
- **Owner, Dec 27 (5:34 pm Phoenix)**: "update the 'refill now' to be more of a min qty on hand and a restock value
  similar to how a storeroom manages inventory otherwise every time i use a consume i get an alert to buy more - im
  happy to stock a bunch extra in the bank to make this easier to manage".
- **What changed**: each kit line has `min` (the least on hand, bags + bank + mail) and `qty` (the restock level). A
  line asks for nothing while he holds the min; under it, it asks for enough to get back to `qty`. The town line,
  `/gl kit`, the Restock button and the Auctionator list follow. `/gl kit set <min> <restock> <item>` sets his own
  numbers per character (saved in the character record, so they sync back); `/gl kit reset` undoes. The town line and
  `/gl kit` add the market clock's word on consumables when something is under its min.
- **Starting numbers**: from his use (AH buys minus holdings over Accountant hours, Dec 14-27; inventory Dec 26-28):
  min about one long day or one dungeon, restock about three. Dear elixirs restock to a few only (small purse).
  Without a `min` a line uses half its qty.
- **Bank**: the bank snapshot is rescanned whenever the bank window is open, so deposits count at once; between visits
  it is the last seen.
- **Tried in his client**: not yet (held for his in-game check, standing decision of Dec 15).
- **Undo**: revert the PR; old data files without `m` fall back to half of `q`.

## Dec 28, 2026: the kit check, consumables by spec and cooldown (addon 0.15.0)
- **Owner, Dec 27 (8:30 pm Phoenix)**: "i want to build in consumable tracking into our app so that going forward i can
  use our app UI to remind me which consumes to take on which cooldown (sepearae for holy vs shadow)", right after
  learning that every potion shares one 2-minute cooldown.
- **What changed**: kit lines may carry `slot` (food, oil, camp, potion, elixir-<kind>) and `spec` (holy, shadow, ...);
  the priest's leveling kit is tagged. Goblin Ledger's new kit check window shows one row a slot for the spec in the
  active talent group: running (minutes left), running out, take one now, or the shared potion / camp timer. One buff
  of a slot counts at a time (the stacking rules of research/priest/notes-2026-12-25-minmax/16, section 4.1).
- **Read only**: buffs, the weapon's oil, item cooldowns and bags; it never uses an item. In combat it keeps the last
  reading (the client hides buff numbers from addons there, notes 11, section 1.4).
- **Built on PR 227's branch** so one test build carries both; 227 merges first.
- **Tried in his client**: not yet (held for his in-game check, standing decision of Dec 15).
- **Undo**: revert the PR; a data file without `s` / `sp` shows no window.

## Dec 28, 2026: PvP kills tracked (addon 0.16.0)
- **Owner, Dec 28 (1:34 am Phoenix)**: "i want to track pvp kills", after asking whether we could see them (we could
  not: the sync carried only his Honor Points).
- **What changed**: `Pvp.lua` records the client's kill counters (today, yesterday, in all, highest rank), Forever's PvP
  rank (renown track 2800) and Honor Points, a day list, and his own killing blows on players (class, race, zone; no
  names, CLAUDE.md). `/gl pvp` prints it; `wowgold quests` reads it back.
- **Read only**: questions to the client and the `PARTY_KILL` event's payload; nothing is requested or clicked.
- **Built on PR 228's branch** so one test build (0.16.0) carries 227, 228 and this.
- **Tried in his client**: not yet (held for his in-game check, standing decision of Dec 15).
- **Undo**: revert the PR; the `pvp` reading is simply absent.


## 2026-12-28: Goblin Scout stops tainting SlashCmdList (0.3.2)
- **Why**: the owner got the game's popup "WowGoldScout has been blocked from an action only available to the Blizzard
  UI" in the Hinterlands, and it kept turning Goblin Scout off (the popup's Disable button). Scout 0.3.1 assigned the
  game's global (`SlashCmdList = SlashCmdList or {}`). Assigning a Blizzard global from addon code taints it even when
  the value is the same table, and the game's own code that reads it afterwards (typed slash commands, macros) is
  blocked and blamed on the addon. It was the only such line in either addon. This is likely also why Scout was found
  disabled on Dec 21, when the performance warnings got the blame.
- **What changed**: the line is gone (only the `GOBLINSCOUT` key is written); version 0.3.2; a test scans both
  addons for any assignment to a game global.
- **Undo**: revert the PR.


## Dec 28, 2026: a rum on the regular kit (Rumsey Rum Black Label)
- **Owner, Dec 28 (11:39 am Phoenix)**: "rumsy rum stacks with my oher stam buffs - we should add that to our consumable list"
  (after the same test for Elixir of Fortitude). Rums are their own group (notes 2026-12-25-minmax/16, 4.1 rule 6).
- **What changed**: Rumsey Rum Black Label (+15 Stamina, 15 min, about 17-19s on house 114 Dec 28) is a tier 2 line for
  both specs, restock 10, min 4; Rumsey Rum Dark and the bind-on-pickup Rumsey Rum (+10 each) are tier 4 "drink what you
  hold". New kit slot `rum`, so the kit check has a Rum row. In a slot with a Need / Worth it line, a tier 3-4 stand-in
  you carry is now asked for (red) rather than offered grey.
- **Tried in his client**: the stacking, yes (his test); the row, not yet (held for his in-game check).

## Dec 28, 2026: spell buffs, the camp buff and a smaller kit check (addon 0.16.1)
- **Asked** (owner, after Sunken Temple): "reminders for inner fire touch of weakness along with fear ward - it seems
  like the fish bowl and campfire reminders are just about my stock not about cooldowns or buff being on? ... make the
  ui smaller so it doesn't get in the way during dungeons".
- **What changed**: Inner Fire, Touch of Weakness and Fear Ward rows (ranks from Forever's SpellName table, durations
  from Wowhead Forever tooltips); the camp row reads the Fish Bowl / Cozy Fire buff before the cooldown; the window is
  smaller and compact by default (`/gl buffs full` for every row). Same unreleased build as the rum row, so one install.
- **Unchecked**: the Fish Bowl's buff id (1255254 assumed, name matched too); the window records the buffs it sees so
  the next sync settles it. Held for his in-game test like every addon change.

## Dec 28, 2026: the kit at 55 (Greater Fortitude; outgrown elixirs kept as "drink what you hold")
- **Asked** (owner, at 55): "update my ah refill list and buff timer with my level 55 bis buffs".
- **What changed**: Elixir of Greater Fortitude (250335, +400 health, level 55, about 35s Dec 28) replaces Elixir of
  Fortitude from 55; Cleric's Elixir, Lesser Mageblood and Elixir of Fortitude stay from 55 as tier 4 lines (never
  bought, still shown in the kit check while he holds some). Greater Cleric's and Greater Mageblood already took over
  at 55. Crit stays the Mongoose (the level 55 Sages/Owl/Whale give the same crit aura for about 1.2g). Checked in game
  by the owner the same day: the Greater stacks with Power Word: Fortitude ("i tested that greater fortitude works").

## 2026-12-28: one healing gear set, judged on boss fights
- **Asked** (Andrew, Dec 28 2:40 am Phoenix): "i don't want to be swapping gear between 'this is good for bosses' and
  'this is good for trash'. i just want the best overall gear (which will be the one based on boss fights)", start from
  the published lists, and "i thought bad hat was pre raid BiS".
- **Found**: ten Forever pre-raid lists agree slot for slot with our boss-fight math once cost is set aside; Bad Hat ties
  the best heads; the night's "judge dungeon gear on healing first, mana lasts" rule was wrong (a 45-second all-out pull
  empties his pool), and it produced two bad picks (Duskwoven Branch of Magic, Councillor's Pants of Healing).
- **Changed**: `gear.py` has one profile, `boss` (Spirit 1.06, Intellect 0.63, mp5 2.00), at every level; the
  `dungeon` profile (Spirit 0.25, Intellect 0.14) is gone. Path and evidence: `research/priest/preraid-path.md`.
- **Undo**: revert the PR.

## 2026-12-28: dungeon plan from 54 to pre-raid (research/priest/dungeon-plan-preraid.md)
- **Why**: owner, Dec 28: "i only care about healing dungeons and getting pre raid". The pre-raid gear plan (PR 236)
  said what to wear; this says which dungeon to run for it, how many runs each piece costs and when to stop.
- **What changed**: a new research page and its scripts (`notes-2026-12-28-dungeon-plan/`), and the route's dungeon
  order (`route-53-60.md`, Dec 28 section): Sunken Temple once (Embrace of the Wind Serpent is a 1.93% drop, not a
  target), Blackrock Depths' deep half repeated, Lower Spire at 57-59, Blackmaw optional, Stratholme and Scholomance
  added at 58-60. Reals needed: 200 (Serenity Field, Blessed Band), not 375.
- **Sources**: Forever tooltips (drop chances), EG Link players' loot and the server's quest records, wowsims/forever.
- **Undo**: revert the PR; no code or settings change.

## Dec 29, 2026: protection potions on the leveling kit
- **Asked** (owner): "We should add the protection pots to our list now since we can use them in dungeons".
- **What changed**: Greater Fire (2), Nature, Frost and Arcane (1 each) Protection Potions are tier 3 lines from 48 in
  both specs, so the refill list asks for them; the raid list's 3 Fire for Onyxia stay as they were. No `slot`: they
  share the potion cooldown, which the kit check's potion row already reads from any potion. Prices house 114, Dec 28
  23:16 UTC.

## Dec 29, 2026: the raid list stops waiting for level 60
- **Asked** (owner, at 55): "Let's keep an eye on raid potions early".
- **What changed**: `raid-week-1` in config/shopping.yaml no longer waits for `level60` (its `after` is the done
  Tailoring switch, the gate it had before Dec 25). The Shopping page now says "buy now" on a line on a day it is at
  the cheapest the forecast sees before the list's date, instead of "Level 60 first". The same night (owner: "No rush to
  first raid") the date moved from Jan 12 to Feb 9 (Onyxia's Fire line from Jan 26 to Feb 23): a far horizon for
  watching prices, not a raid night. Flasks (owner, Dec 29): not part of a night's kit unless a guild requires one, but
  "a couple flasks on hand eventually but low priority": two Flasks of Distilled Wisdom on their own far date (Mar 31,
  group `someday`), about 17-20g each on Dec 28. Every line is usable at 55. The in-game
  raid kit (config/consumables.yaml `raid`) still starts at 60, so his bag panel does not ask for the raid kit yet.

## Dec 29, 2026: no date for the first raid
- **Asked** (owner, Dec 28 5:45 pm Phoenix): "No rush to first raid". Raiding at 60 stays the goal; Jan 12 is no longer
  a deadline.
- **What changed**: `capital.goals.leveling.by` is empty (the level bar shows the date his pace reaches 60 and no
  on-track verdict); the gold budget's `by` is a Feb 9 horizon, the same as the raid shopping list's (PR 245), not a
  deadline; `config/raid_ready.yaml` `raid_start` is empty and the readiness lines name no raid week. The two
  `scout_wagers.yaml` entries dated Jan 12 are left as they are (bets wait for his word). Set real dates once he has a
  raid night.
- **Also decided that evening** (his card answers, thread "Prioritize my WoW to-do list"): relaxed raid guild; Enchanting
  to 300 before 60 if it fits, paid by the Jan 1 and Jan 5 Mooncloth; then 8 Mooncloth saved for Truefaith Vestments;
  flasks only if a guild requires them; second spec decided at 60; PvP after raiding settles; on Glas no Leatherworking
  or Blacksmithing (Engineering, then Alchemy kept with Tailoring); epic mount low priority; play plans only when he asks.

## 2026-12-29: stock enchant and profession mats ahead of time
- **Asked** (owner, Dec 28 5:14 pm Phoenix): collect the mats for the enchants on the gear he keeps mid/long term, so an
  item gets its enchant the day it drops, and begin collecting the Tailoring and Enchanting mats and recipes to 300.
  Also: the buddy's gear is checked on demand only (the daily scheduled task is off).
- **Advice given** (a Claude Doc, his to edit): first the Insight formula (45 Favor, he has 90; about +48 Spirit
  averaged on a boss, the best weapon enchant in reach) and one set of its mats, four Mystic Thick Armor Kits, the
  bracer and cloak mats, and the Truefaith Vestments pattern (about 2g, listed daily). Then Runecloth Belts in batches
  of 10, keeping the Dream Dust: the belts' disenchants (about 220 Dream Dust) cover Enchanting 267-300. Mooncloth keeps
  selling now (it loses about 1.5% a day); the last 8 casts before Tailoring 295 are banked for Truefaith. Enchanting
  still waits for 60 and the Tailoring Cuffs leg still waits for the first raid week (the gold plan); only the
  stockpile starts now.
- **Found**: Necklace - Healing Power takes 2 Large Radiant Shards on its Forever tooltip (README corrected);
  Bracer - Lesser Healing Power's formula needs Gelkis Clan Honored (tooltip), so it is not a cheap pick.
- **Undo**: revert the PR; no code or settings change.

## 2026-12-29: Enchanting 225-300 now, paid by the Jan 1 and Jan 5 Mooncloth
- **Asked** (owner, Dec 28 5:38 pm Phoenix): "Enchanting to 300 is super attainable if we plan around next weeks
  mooncloth". `capital.goals.professions_wait` no longer holds Enchanting until 60.
- **Plan**: the Jan 1 cast (ready 10:15 am Phoenix) pays Artisan (Annora, Uldaman, 5g), the two formulas and 132 Vision
  Dust (225-267); the Jan 5 cast (ready 9:15 am) pays the 218 Dream Dust (267-300). About 70g against about 62g
  net from the two casts plus his free gold; the 56 and 58 training (7g 11s) stays kept. Dream Dust is bought, not made
  from Runecloth Belts: the belts need about 97g of cash first and stay on the Tailoring budget.
- **Then** (owner's pick on a card, Dec 28 5:47 pm Phoenix, "Save 8 for Truefaith"; and "No rush to first raid"): the
  next eight casts (Jan 9 to Feb 6) are banked for Truefaith Vestments, not sold. Without Mooncloth sales that month,
  questing and dungeon gold pays 16 Felcloth (about 26g), level 60 training (10g 08s), Tailoring 232-295 (about 150g net)
  and the robe's other mats (about 16g 60s). The Dec 29 advice to keep selling and bank only near 295 is replaced.
- **Then** (owner's pick, Dec 28 5:58 pm, "Make 4, buy 4"; replaces banking all eight): casts Jan 9-21 are kept,
  four Mooncloth are bought at Tailoring 285 (the price falls about 1.5% a day), and the casts from Jan 25 are sold to
  pay for Tailoring 232-295. Truefaith binds on pickup and is priest-only (Forever tooltip, Dec 29).
- **Then** (owner, Dec 28 6:08 pm; replaces "make 4, buy 4"): sell every cast and keep a Truefaith fund from each sale
  (20g from Jan 9-25, 15g from Jan 29-Feb 10: 160g), then buy all 8 at Tailoring 285. At -1.5% a day from 40g, eight cost
  about 155g in mid-February. Safeguard: if Mooncloth is dearer than a week earlier on two weekly checks running, buy
  from the fund at once. The casts leave about 37g for Tailoring through Feb 10; the rest comes from play gold.
- **Undo**: put `names: [Enchanting]` back.

## 2026-12-30: Enchanting 300 by the oil route, on the Jan 1 and Jan 5 Mooncloth
- **Asked** (owner, Dec 29): research and update what can be updated while he is away.
- **Found**: the oil route to Enchanting 300 costs about 57g net against 61g (47g against 58g a day earlier, before Illusion
  Dust jumped). The profession tool hid it because it counted the two oil formulas as a Silithus trip; both are sold on our
  house. His Dec 28 late save (43g 88s) would have paid 225-275 before Jan 1, but by Dec 30 he held 12g 48s (armor kits,
  consumables, a ring), so the timing goes back to both casts.
- **What changed**: Lesser Mana Oil and Wizard Oil are `auction` recipes in `config/professions/enchanting.yaml`, so the
  default plan uses them. The gold study's section 10 has the dated steps. His rules hold: 5g cushion on top of training money.
- **Undo**: revert the PR.

## 2026-12-29: three gear sets, Holy, Shadow and PvP (research only)
- **Asked** (Dec 28, 5:12 pm Phoenix): "maybe 3 sets: holy, shadow dps, PvP (not sure if I'll go shadow or disc or holy
  for PvP but the gear will need stam)". Answer in `research/priest/three-sets.md`.
- **Holy**: unchanged (`preraid-path.md`). **Shadow**: a free pre-raid set from the dungeons on his route (7 Forever
  guides agree on 7 pieces); buy nothing for Shadow; keep questing in the healing set until 60. **PvP**: gear as a healer
  (Holy and Discipline wear the same pieces): his Holy set plus 8 Silken honor pieces, Battle Healer's Cloak, Greater
  Insignia and Defiler's Talisman, about +3,100 health for -13% healing. Silken Mantle + Walkers first after the
  Insignia: their 2-piece is also a raid upgrade.
- **Found**: ConquestCapped's healer PvP weapon (Hammer of Divine Might) is a two-hand mace, which the game data does
  not allow a priest. Jewel of the Guard Captain is gone from his records since the Prayer Beads went on.
- **Sources**: Forever tooltips (29 items), wowsims/forever game data, guides named in the note.
- **Undo**: revert the PR; no code or settings change.

## 2026-12-29: outside healing priest material read (research only)
- **Asked** (owner, Dec 29): "please take time to research and update anything you can within the project". Written up in
  `research/priest/notes-2026-12-29-guides/README.md`; the priest reference has it as section 14.
- **Found**: on-use mana trinkets beat Serenity Field and the Royal Seal (an independent run of the trinket scores in the
  gear path); his free path is close to what 5,305 raiding Holy priests wear; three top healing ranks our model used are
  not learnable yet (weights unchanged); Inner Focus should be pressed right before the heal, never held.
- **Unchanged**: talents, stat weights, consumable kit, gold plan.
- **Undo**: revert the PR; no code or settings change.

## 2026-12-29: open gear facts settled; Mindtap and Burst of Knowledge are the pre-raid trinkets
- **Asked** (owner, Dec 29): research and update anything in the project while he is not playing.
- **Found** (Forever tooltips, the server's quest records, players' loot records, his own synced records): the Reals cap is
  165, not the 250 we told him, and Reals drop below 60. The Royal Seal quest takes only the book. The Dormant Heart
  formula drops from Mother Smolderweb (16.4%) at Enchanting 265. Torch of Light needs Enchanting 300, drop place still
  unknown. Desert Bloom Gloves are obtainable, but one step is a raid quest.
- **Advice changed**: trinkets are scored with their effects on boss fights (`research/priest/preraid-path.md` section 6).
  Dire Maul West becomes a wanted dungeon for Mindtap Talisman; Serenity Field and the Royal Seal book drop out of the
  buys; the first 75 Reals go to Blessed Band of Light.
- **Undo**: revert the PR; no forecasts, bets or gold goals change.

## 2026-12-29: old plans brought in line with his Dec 28 answers
- **Asked** (owner, Dec 29): "research and update anything you can within the project". This pass looked for everything
  that still said what he had since changed.
- **Corrects** the Dec 29 entry above on Glas ("no Leatherworking or Blacksmithing ... Engineering, then Alchemy kept with
  Tailoring"): his later word, Dec 28 6:28 pm Phoenix, is "I'm not going to get glas to 35 any time soon. Assume we only
  have him at 20". So no Mooncloth, Arcanite or Artisan rank on Glas; trades stop at 225. Which trades is still open.
- **Screens**: Nixxle no longer names Jan 12 or an open War Chest. The coach page's "First raid week, Feb 9" tile (a
  pricing horizon, not a raid night) reads "Raid kit" until `config/raid_ready.yaml` `raid_start` holds a date, and
  "buy two weeks of the raid kit" needs that date too. The Enchanting steps to 250 and 300 no
  longer pause until 60; the cheaper oil route is PR 252 and waits for his word.
- **Gear**: the coach's "upgrades you can wear" ranked by healing alone and put a costly auction staff first. It now uses the
  boss-fight score of `gear.py` and leaves auction pieces to the section that prices them.
- **Docs**: CLAUDE.md's plan section, STATUS, ROADMAP, FOREVER-SYSTEMS, the priest README and the Arcanite study's banner.
  Gold numbers were left to the gold plan.
- **Undo**: revert the PR.

## 2026-12-30: PvP this season is the Field of Honor chain only (owner's tap)
Battleground queues and matchups rechecked (`research/endgame/notes-2026-12-30-pvp-queues.md`): Horde solo Arathi
and Darkspear at 60 wait about an hour, the premade split is not working per players, and no fix is announced. Rank
14 would be about 300-385 games before the season's end (about March, estimate) and rank resets then. Owner chose
"Field of Honor chain only": at 60 the chain (three Legacy points, Greater Insignia at rank 2, about rank 6-7), solo
Warsong and Alterac, Arathi/Darkspear weeks queued while doing other things or in a group. A real rank push is
decided at the spring season refresh, if the queues are fixed by then.

### Dec 30: Stratholme and Scholomance quests are part of the dungeon plan
The sweep of forums and guides (`research/priest/tricks-2026-12-30.md`) found the dungeon plan sent him to both for gear
and never counted their quest XP (about 167,000, players' recordings), which pays nothing at 60. Added to the plan; under
the 24-hour veto.

## 2026-12-30: priest forum pass; the Insight weapon enchant is on hold
- **Asked** (owner, Dec 30): keep reading forums for the newest tips.
- **Advice changed**: do not buy Weapon - Insight (45 Favor, about 5.4g of materials; first in the Dec 29 buy order). About
  8 players report heals no longer trigger it since about Dec 8-10. Unconfirmed by Blizzard; November logs show it working.
- **Considered, not planned**: one Holy talent reset at 56 for 18/31/0, then 18/33/0 (Soul Warding with Prayer of Mending). The model
  gives 6-8% in dungeons with two people shielded, 2-4% with one. He has heard shields matter less than managing Prayer of Mending well, and cast for cast the
  model agrees, so the no-reset order stands.
- **Unchanged**: stat weights, trinket order, Shadow rotation.
- **Source**: `research/priest/notes-2026-12-30-forums/README.md`. **Undo**: revert the PR; no settings change.

## 2026-12-31: the Dec 28 research update decided (issue 239)
- **Owner's cards**: lower both Winter Veil run-ups (holiday goods +9% to +2.7%, raid consumables +4% to +1.2%); mark the
  Dec 27 raid-consumable shock on the calendar; keep the 12 "unmatched" goods (they sell daily).
- **Why the 12 looked unmatched**: the API's "not found" mark outlived the name Forever's client tables gave. Fixed in
  `metadata.apply_client_db` (the API's answer is kept as `api_missing`, as `Store.load_items_meta` already did for older
  rows). The other 18 findings changed nothing; the ten news posts change nothing for his characters
  (`research/news/2026-12-31-dec28-update-news.md`).
- **Undo**: revert the PR; `research/decisions.jsonl` keeps the decisions.

## 2027-01-02: v3 is the live forecast, fallback only on HARMS (his card)
- **Asked** (owner, Jan 2): "push to further improve our research and analysis" (this thread: price forecasts).
- **Found** (`research/studies/2027-01-02-forecast-v3-live.md`, 47,460 forecasts Dec 15-31): the v3 shadow (v2's median,
  each good's own band) beats v2 in both halves of the period; cloth goes from HARMS to a tie because v2's cloth band held
  100%; event goods' band holds 76-80% (v2 57-62%). Under v3 the strict fallback costs accuracy: what he sees would score
  0.78 / 0.83 / 0.90 of no change at +1 / +3 / +7 days with HARMS-only, against 0.87 / 0.92 / 0.96 today.
- **Not shipped**: a band per kind of good and a median moved by the recent miss (both lose where markets turn).
- **His card** (Jan 2, 11:07 pm Phoenix Jan 1): "v3, fallback only on HARMS".
- **Changed**: `forecast.model: v3`, `forecast.shadow: v2`, `forecast.scorecard_fallback: harms`. A live v3 is calibrated
  on the shadow's and its own scored rows, and its scorecard reads the shadow's days.
- **Check**: the Jan 12 scoring day reruns `forecast_v3_live.py`; if v3 + HARMS is not below v2's strict setup at +1 and
  +3 days on the days after the switch, switch back.
- **Undo**: `forecast.model: v2`, `forecast.shadow: v3`, `forecast.scorecard_fallback: true`.

## 2027-01-02: spike alerts need buyers at the spike price
- **Asked** (owner, Jan 1): make sure the auction house tracking provides value, and find how to make it better.
- **Found**: 29 spike alerts in December, one saw a sale at half the spike price or more within a day; 15 were two
  Craftsman's Writs he holds, whose whole market trades under 10s a day. The alert counted sales at the usual price as
  sales at the spike.
- **Changed**: `anomalies.spike_units` caps the units he could sell into a spike by the gold buyers spend on the good a
  day. Replayed on December, the 13 loud writ alerts go quiet and nothing else changes. Under the 24-hour veto.
- **Source**: `research/studies/2027-01-02-ah-value.md`. **Undo**: revert the PR.

## 2027-01-02: a slow-buy list for Tailoring 300; the value check runs monthly
- **Asked** (owner, Jan 2: "keep pushing forward"), the next items of the AH value check's ranked list.
- **Added**: the `tailoring-300` shopping list (Runecloth, Rune Thread, Essence of Earth, Ironweb Spider Silk, Ghost Dye,
  quantities from `wowgold profession tailoring --to 300 --disenchant`), gated on `level60` with a far date, so it
  only watches and scores its wait calls until then. His card, Jan 2, 1:52 am Phoenix: "Yes, add it".
- **Added**: the monthly coach reruns `research/studies/ah_value.py --since <first of last month>` and reports one line;
  a part with no value two months running is named as a candidate to switch off (his decision).
- **Undo**: delete the list from config/shopping.yaml; drop the README section.

## 2027-01-02: priest gap pass (owner: "push to further improve our research and analysis")
- **Settled**: Greater Mageblood lasts 1 hour; Necklace - Healing Power takes 2 Large Radiant Shards (client table and live
  hotfix; `config/professions/enchanting.yaml` said 5); crafted Conviction is Unique-Equipped (1); Torch of Light's formula
  is raid trash loot (Hyjal Summit, Barrow Deeps), BoP, about 1 in 1,400 kills. No Forever hotfix since Dec 18: Weapon -
  Insight stays on hold.
- **Legacy order at 60**: Permanence dropped until fixed (players to Jan 2: it lengthens no class buff); reset budget 10g
  (players), with spare gold in case both talent groups must be reset first.
- **Unchanged**: stat weights, trinket order, talent order, the kit.
- **Source**: `research/priest/notes-2027-01-02-gaps/README.md`. **Undo**: revert the PR.

## 2027-01-02: a gear library of our own, every class, spec and level
- **Asked** (owner, Jan 2): "ensure we have BiS fully accurate for each class/spec/level so we can use it at any point going
  forward without having to scrape other databases".
- **Built**: `library/gear/` (items with every source, stats, suffixes, sets, effects; rankings and whole loadouts for 25 builds
  at levels 1-60; stat worths) and `wowgold bis`. Method and rebuild: `research/gear-library/README.md`.
- **Fixed on the way**: the Dec 26 rankings gave bind-on-pickup effect pieces (Heart of Wyrmthalak, Blackhand's Breadth, Eye of
  the Beast) no value; they are now simulated. Percent bonuses and plain-stat set bonuses count.
- **Checked**: 7,230 of 7,242 ranked items match Wowhead's Forever tooltips in every number; 1,486 weapons match the live
  game's tooltips; 76% of the Forever simulator's published set pieces are in our top 10 (`research/gear-library/verify-2027-01-02.md`).
- **Not claimed**: healer and tank effects, non-stat set bonuses and raid-specific biome bonuses are listed, not scored.
- **Undo**: revert the PR; nothing else reads the library yet.
- **Second pass, same night** (owner: "keep pushing forward"): set bonuses the simulator implements are simulated for damage
  builds (88 sets), caster weapon procs are simulated, healer mana and heal effects and tank absorbs are estimated by
  formula, and every other effect is sorted into "no boss value", creature type, zone type or still open. Picks carry
  flags (effect not scored, rare or unmeasured drop, battleground vendor, recipe source not recorded, Tier 0.5 chain).
  What moved for the priest: Burst of Knowledge and Mindtap Talisman lead the Holy trinkets at 53-60 (as trinkets.md),
  and at 55-59 the Tier 0 Devout set and Robes of Insight win places on estimated mana; estimates, not simulations.
