# The Arena and the War Chest, audited (Dec 15, 2026)

_An independent audit of the public instruments behind the side game: the Gurubashi Arena (`src/wowgold/lab/`), the
paper record (`betting.paper_evaluate`), the War Chest's stakes (`wagers.size_stakes`) and the book of his real wagers
(`ledger.bet_book`). Data: a copy of the data branch as of Dec 14, 07:51 UTC. Script: `arena_audit.py` beside this
note (derived numbers only; the Arena's books are imaginary and no other player's data is read)._

## In plain words

**Is the side game working?** Not yet, and the reason is bookkeeping, not the market. The War Chest reopened on Dec 12
with 5g, and it has staked nothing since: the books say 5g 31s of it is already "in wagers", so every card today has a
stake of zero. 70% of that is the 20 Long Elegant Feathers you bought on Dec 13 (3g 70s). No card was placed for them.
They were linked to a feather card automatically because you bought within 72 hours of it, even though you paid 13% and
46% over the card's "buy at 14s 27c or less" and the two buys together are 3.7 times the 1g a wager may take. The rest
is 23 Mageweave Cloth from Dec 1 (1g 6s, also bought at twice the card's limit) and the 20 Craftsman's Writs the Dec 8
hotfix made worthless (55s).

**What has it shown?** Since riding: one realized result, +1s 98c on 7 Mageweave sold on Dec 13. The feathers are up
(+1g 14s at today's lowest listing after the cut), but that is not realized. Over the whole record your wagers
realized **+1g 13s 63c**: eggs +1g 92s, shells -87s 50c, Scroll of Intellect III +6s, and Mageweave +2s. The writs
(-55s) and the Filet of Redgill (40 gone, no sale logged) are not in that total. The paper record looks far
better: swing cards hit 71% at +66% a trade. It grades each card at its own limit on 15 units. Your linked buys paid 1.04
to 5.7 times those limits, so the paper record is the card's record, not yours. The Arena has no verdict yet. Its
first season (Dec 10) had no trial periods long enough to judge anyone. It says "Not yet" honestly: 14 of 295
challengers beat the luck line, about the 14.8 that luck alone gives.

**The one thing to change:** count only a card you placed as play money. That is your rule of Nov 28 ("a bet is a
purchase plus the card he placed"). Any other purchase is just a purchase: it shows with what you paid, and the plan
never tells you to sell it at a loss. That frees the chest at once, and the scoreboard then measures the wagers you
chose. Then put the reset's three guards into the stake code before any stake flows: no thin goods, nothing over
craft cost, nothing into a spike. Today none of them is in the code.

## Findings

| id | severity | finding | fixed or proposal |
|---|---|---|---|
| A1 | High | The War Chest has staked nothing since it reopened: 5g 31s of 5g counted "in wagers", 70% of it two feather purchases auto-linked with no card placed, above the card's limit and 3.7x the 1g cap | proposal P1 (his call; ledger files are his) |
| A2 | High | The Dec 11 reset's terms are not in the code: no guard against thin goods, craft cost or spikes on any card or stake. Long shots on thin books (`wild-reset`, 0 hits in 27 at their date) are still generated and staked like any card, and 7 of today's 20 cards enter after a 50%+ weekly rise | proposal P2 |
| A3 | Medium | A wager's realized profit counted the deposit refunded in each sale mail as proceeds (net = gross - cut + deposit). That is 15s 69c too high over his wagers, and Mageweave since Dec 12 read +5s 48c instead of +1s 98c | **fixed**: `ledger.bet_results`; test `tests/test_bets.py::test_a_sale_mails_deposit_refund_is_not_profit` |
| A4 | Medium | Paper and real are not scored by the same rules: the paper trade fills at the card's limit and up to depth, while the book links any purchase in the 72 hours after a card, at any price. Linked purchases paid 1.04x to 5.7x the card's limit (writs 2.2-5.7x, Mageweave 2.07x, feathers 1.13x and 1.46x) | proposal P3 |
| A5 | Medium | The weekly scoreboard of realized profit per bet "from the mail against doing nothing" (reset, Dec 11) does not exist. The gold scoreboard (`plan.gold_status`) is the change in gold on hand: +6g 9s Dec 12-13, questing and selling included | proposal P4 |
| A6 | Low | The Arena has no evidence yet. Season 1 (Dec 10) planned 0 trial cells: a house needs 7 warm-up days plus 7 trial days after its first API day, Nov 27. First judged season Dec 17, first forward test Dec 24; "yes" needs 6 forward seasons, so late January at the earliest; a Gladiator needs 21+ days and e of about 2,600 | none: by design, said here so nobody reads the live board as a result |
| A7 | Low | The paper record charges no relisting deposits and grades small sizes (median 15 units). It sets the War Chest's source weights (swing at 2, the most) | proposal P3 |
| A8 | Low | The 72-hour link also makes one card's repeated buys one wager each (20 writ rows for one card, 2 feather rows), so the 1g per-wager cap can't see them | part of P1 |
| A9 | Info | Arena fills and fees checked: orders fill on a later day, at the day's typical price and at most 10% of supply near the low. Every sale pays the house's cut, and an unsold listed day loses its deposit. 44 of 627 traded items have no vendor price and list without a deposit; deposits were 5.5% of what was bought. No look-ahead found in the parts read | none |
| A10 | Info | The Dec 13 direction says "the lab is a finished chapter". The Arena is still stepped in every collect run. Does that sentence cover it? | question for the owner |

## Proposals (the owner decides; nothing here was changed)

**P1. Only a placed card is play money.** In `ledger.autolink_purchases` (or `load_autobets`), link a purchase only
when a placed decision matches it: Place in the addon or ✅ on Discord, within the existing 72 hours. A purchase without
one becomes a recent purchase (`ledger.recent_purchases`): shown with what he paid, never told to sell at a loss.
Today that takes the feathers (3g 70s) and Mageweave (1g 6s) out of the chest, leaving the writs (55s): 4g 45s free.
The writs: an entry in `ledger/exits.yaml` would list them to sell. They still count until they leave his bags, so
vendoring or deleting them is what frees the 55s. That is his record to write. Lean: yes. It is his own Nov 28 rule,
and the reset's "limit orders only" can only be scored on orders he chose.

**P2. The reset's guards, in `wagers.size_stakes`** (stake 0 and say why; the card is still shown and paper-traded):
- thin: no stake on `wild-reset` cards, nor on a good with under `bets.min_daily_units_sold` (5) measured sales a day;
- into a spike: no stake when the entry is over 1.5 times the 7-day median of lowest listings (the rule event cards
  already use, `betting.generate`'s `chasing`), for every kind;
- above craft cost: no stake when the entry is over the materials' cost of a recipe the market prices (`ctx.craft`).
On today's cards that would have zeroed the event cards on Glowing Scorpid Blood (+66% in 7 days) and Evil Bat
Eye (+78%), the long shots on Pyrite (+344%) and Bauxite (+123%), the scout cards on Fel Leather (+431%), Small Egg
(+186%) and Dense Stone (+51%), and the thin Expert Ore crate. The thresholds are settings, so the change goes through
`config/settings.yaml` with his yes.

**P3. Grade what he did beside what the card said.** Stamp the card's limit on each linked purchase (`card_entry`, as
placed decisions already carry it) and show "paid N% over the card's limit" in the book. Once 10 real wagers have
settled, set a source's weight from its real results as well as the paper record (the paper record grades the card at
its limit, with no relisting deposits).

**P4. The weekly scoreboard the reset asked for.** On the existing Wagers screen, one row per week: realized profit
from the mail per wager (after the cut, deposits out: A3), units still held at today's lowest after the cut, and the
"doing nothing" line, which is 0 for play money left unspent. This changes an existing screen, as the Dec 13 refocus did,
so it fits the reset's pause on new modules.

## Evidence

### The War Chest on Dec 14 (`war_chest` in the script)

| wager | bought | paid each | card's limit | over the limit | over 1g | terms | paper result of the card |
|---|---|---|---|---|---|---|---|
| Small Egg x80 | Nov 28 | 1s 86c | 1s 94c | no | yes (1g 48s) | placed | hit, +319% |
| Thorium Shells x500 | Nov 28 | 46c | 47c | no | yes (2g 30s) | placed | expired, +1% |
| Mageweave Cloth x30 | Dec 1 | 4s 60c | 2s 22c | 2.07x | yes | linked | never filled |
| Craftsman's Writ x20 (one card) | Dec 1 | 1s 32c to 3s 48c | 61c | 2.2-5.7x | no (55s in all) | linked | expired, -61% |
| Scroll of Intellect III x10 | Dec 2 | 2s 91c | 2s 79c | 1.04x | no | linked | expired, +35% |
| Filet of Redgill x40 | Dec 2 | 14c | 15c | no | no | linked | expired, -40% |
| Long Elegant Feather x10 | Dec 13 18:40 | 16s 12c | 14s 27c | 1.13x | yes | linked | hit, +56% |
| Long Elegant Feather x10 | Dec 13 21:58 | 20s 87c | 14s 27c | 1.46x | yes | linked | hit, +56% |

The card's limits come from its paper trade (`learn/paper`); the first two come from the card he placed
(`ledger/placed_terms.yaml`). The second feather buy paid more than the card's target after the cut (21s 44c x 0.95
= 20s 37c). The card could not have paid on it, yet it is booked as that card's wager. Light Feathers were bought the
same minute, so the feathers may have been for use. Only he knows.

Exposure: 53,103c of the 50,000c chest (feathers 36,989, Mageweave 10,580, writs 5,534), so `available` is 0 and
all 20 of today's cards have qty 0 (`state/wagers.json`, regenerated on the copy).

### His realized results, from the mail (after the A3 fix)

| wager | sold | after the cut, deposits out | realized | before the fix |
|---|---|---|---|---|
| Small Egg | 80 of 80 | 3g 41s 24c | +1g 92s 78c | +1g 93s 42c |
| Thorium Shells | 500 of 500 | 1g 42s 50c | -87s 50c | -77s 50c |
| Scroll of Intellect III | 7 of 10 (3 gone, no sale logged) | 26s 74c | +6s 37c | +7s 92c |
| Mageweave Cloth (Dec 13) | 7 of 30 | 34s 18c | +1s 98c | +5s 48c |
| **total realized** | | | **+1g 13s 63c** | +1g 29s 32c |

Not in the total: the writs (55s 34c paid, held, worthless since the Dec 8 hotfix), the Filet of Redgill (5s 60c, 40
gone with no sale logged) and what is still held (feathers +1g 14s and Mageweave +8s at today's lowest after the cut,
unrealized). The mail's net matches gross - cut + deposit to the copper (Swiftness Potion: 4,730 - 236 + 50 =
4,544), so the 15s 69c of deposits in the 4 wagers' sale mails was his own gold coming back.

### The paper record, at each trade's date (rules 2, from Nov 29)

| kind | settled | hits (95% interval) | mean return a trade, capped at +200% (95%) | median units |
|---|---|---|---|---|
| swing | 207 | 147, 71% (64-77%) | +66% (+60 to +73%) | 15 |
| event | 31 | 25, 81% (64-91%) | +42% (+30 to +55%) | 6 |
| wild-reset | 27 | 0, 0% (0-12%) | -11% (-41 to +20%) | 5 |

The trades are not independent: a card is re-issued daily, and the record's own votes are one per item and week. The
intervals are therefore narrower than they should be. No card opened since Dec 12 had reached its date in this copy,
so the paper record since riding is empty. The odds check (`state/wagers.json`): 194 graded, the cards said 57% and
54.6% happened, Brier 0.227 against 0.248 for the base rate. Its top bin is overconfident: it said 87% and 68% happened
(54-79%). Verdict "too early" (2 weeks of 4).

### The Arena (`arena` in the script)

- **State**: opened Dec 3 (live from Dec 4), 10 market days stepped to Dec 12, one season (Dec 10), judged 0 ever,
  crowned 0, Gladiator candidates 0. The next season is Dec 17.
- **Why season 1 judged nobody**: `trials.plan_cells` starts a house's trial window 7 days after its first API day
  (Nov 27 + 7 = Dec 4). It needs at least 7 trial days (`trials.min_days`). On Dec 10 that left 6, so 0 cells were
  planned on any house, and the season had nothing to judge. On Dec 17 each house has a 13-day cell. A past period
  needs 21 more days of history first. This is the design working, not a bug, but it pushes the first evidence a week out.
- **Live record, Dec 3-12** (house 114 only, display, not the test): challengers' median return 0.0% (59% never
  moved), 10% up, best +13.0%. Murlocs (random entries): median 0.0%, 15.6% up, best +6.8%. Hoard Keepers: median
  -1.6%. **Multiple testing**: 30 of 720 challengers beat the murlocs' 95th percentile, against 36 expected by luck
  (one-sided binomial p = 0.87). The dashboard says the same in its own terms: 14 of 295 judged beat the live luck
  line, 14.8 expected, verdict "Not yet". Its leaderboard marks one challenger (Smuggler #427) as beating luck. With
  295 judged, that is what luck gives, and the page puts the 14.8 beside it.
- **Trades**: 892 closed, 51% won, mean +4.1% a trade (95%: -3.0 to +11.1%). Targets 429 at +29%, stops 211 at
  -36%, time exits 223 at -4%, merchant 29 at -18%. All books together: -3.09M copper net on 46.4M bought (-6.7%),
  deposits 2.55M (5.5% of what was bought). After fees the population as a whole loses, as it should with no edge.
- **Is any edge real?** Nothing can be said yet. No trial has been judged, so there is no twin comparison, no
  e-value path, no forward IC. The live board is pure display, and its spread is what luck gives (above).
- **Honesty checks read**: orders fill on a later day than placed, and forecasts count at the close of the market
  day they were made (`signals.forecast_matrix`). Sales references read only earlier days (`world.sold_ref`), and
  group and market indexes use only items admitted by the day before. The house cut is on every AH sale, the deposit
  on every unsold listed day, buys are capped at 10% of supply near the low and sells at a quarter of measured
  sales. Gladiator ids are listed once, and culled candidates keep being tested (no survivorship). The Arena's own
  tests (`tests/test_arena.py`: causal replay, determinism, null markets) passed in the full suite here. Not
  re-derived: the e-BH budget and the empirical-null p-values. They first matter at the first candidate list (Dec 17
  at the earliest).

## How to run it again

    cp -r <data branch worktree> /tmp/ds_arena        # a copy: the script reads only, but work on a copy anyway
    PYTHONPATH=src python research/studies/arena_audit.py --data /tmp/ds_arena --cache /tmp/ds_arena_c \
        --now 2026-12-14T11:35:00+00:00

`state/wagers.json` and the dashboard files quoted above came from `wowgold run --no-collect --no-alerts --force` on
a second copy (`WOWGOLD_DATA`, `WOWGOLD_CACHE`, `WOWGOLD_SITE_OUT` pointed at scratch directories).

## Ready for a yes (Dec 14, evening)

P1 to P4 are built. Each is one settings line away, and each is off until he adds that line. With none of the lines
the code does exactly what it did before. The proof is a run of `wowgold run --no-collect --no-alerts --force` on a
copy of the data branch (Dec 14, 12:21 UTC), with the clock fixed at 12:30 UTC and `PYTHONHASHSEED=0`, by the code
before and after the change. Every file of the data copy and of the dashboard came out byte for byte the same. The
only exceptions are the fields that are wall clock in any run: the inventory's `updated` stamp and the step timings
in `state/health.json` and `summary.json`. Two runs of the old code differ in those same fields. `wowgold selftest`
passes the same test: its 111 files are equal, and the gzip files match once unpacked (a gzip header carries the time
it was written). Tests: `tests/test_audit_switches.py`.

The numbers below come from the same copy and clock, with one line added at a time (in memory; `config/settings.yaml`
was not touched). Today, with none of them: 5g 63s of the 5g chest is counted "in wagers" (the data has moved since the
morning: all 30 Mageweave read held again), so 0 is free and none of the 19 cards has a stake.

**P1. Only a placed card is play money.** Add under `capital:`

    link: placed_only            # default: window (any purchase a card named in the 72 hours before it)

A purchase is a wager only when a Place decision matches it (`ledger/wager_decisions.jsonl`). Both the addon's
Place and the ✅ on Discord write there, through the inbox. The match uses the existing window: the click from 72
hours before the purchase to a day after it. The first two cards' terms come from `ledger/placed_terms.yaml`. Any
other purchase is a plain purchase (`ledger.recent_purchases`): it is shown with what he paid and never sold below it.
The buys of one placed card are one wager (`wager_id`). Each row carries the wager's total and what it took over
`max_per_bet_gold`, and the plain words say "One wager of N buys, X in all: Y over the 1g a wager may take."
What it changes today:
- The book goes from 28 rows to 2, the two cards he placed on Nov 28 (eggs and shells, both settled; history now
  reads them 48s 46c and 1g 30s over the 1g cap). The feathers (20, 3g 69s), the Mageweave (30, 1g 38s), the 20 writs
  (55s 34c), the Scroll of Intellect III and the Filet of Redgill become plain purchases.
- In wagers: 5g 63s becomes 0, and free goes from 0 to 5g. This is more than the 4g 45s the proposal above
  estimated: the writs had no placed card either, so they leave the chest too.
- Today's cards take 2g 50s 13c on 5 cards: Fermenter x9 (82s 53c), Goldthorn Tea x50 (85s 50c), Torn Bear Pelt x17
  (42s 50c), Pyrite x4 (20s 40c), Stranglevine x6 (19s 20c).
- The sell list stops saying "target reached, list at 23s" for the feathers, because no card of his has a target on
  them. They show as bought on Dec 13 for 18s 50c each, with posting today netting 21s 85c each. The writs stop
  reading "a merchant pays 1c"; they show at what he paid (2s 64c each).

**P2. The reset's guards in the stake code.** Add under `capital: play_money:` any of these lines. Each one is its
own switch, and an absent one is no guard:

    guards:
      no_kinds: [wild-reset]     # no stake on a long shot on a thin book
      min_daily_sold: 5          # no stake on a good with fewer measured sales a day (an estimate counts as none)
      max_entry_over_median: 1.5 # no stake when the entry is over 1.5x the 7-day median lowest listing
      max_entry_over_craft: 1.0  # no stake when the entry is over what its materials cost (cheapest priced recipe)

A guarded card keeps its odds and its paper trade. Its stake is 0 and it says why: "no stake: buying at 9s 17c is
over the 9s 2c its materials cost to make" (`card.guard`, `headline`). On today's 19 cards:
- `no_kinds: [wild-reset]`: Waylaid Crate: Expert Ingots.
- `max_entry_over_craft: 1.0`: Fermenter (9s 17c against 9s 2c to make) and Goldthorn Tea (1s 71c against 1s 48c).
- `min_daily_sold: 5`: none. Every card's good has at least 5 measured sales a day.
- `max_entry_over_median: 1.5`: none. The highest ratio is Pyrite at 1.1x (5s 10c against a median of 4s 64c). The
  cards that rose 50%+ in a week (Small Egg, Fel Leather, Dense Stone, Bauxite) enter at or under their median:
  the scout cards wait for their "buy below" price, and Bauxite's 7s 4c entry is 1.01x. The guard reads the card's
  entry, not the week's rise. If he wants the weekly rise itself ruled out, that is a different rule; say so and it
  is a fifth line.
- With the chest spent today, no stake changes. With P1 as well, the 2g 50s moves: Fermenter and Goldthorn Tea drop
  out, and 2g 53s 92c goes to 8 cards (Torn Bear Pelt x20 50s, Small Furry Paw x40 49s 20c, Vibrant Plume x5 47s 20c,
  Stranglevine x7 22s 40c, Rosecap x4 21s 84c, Pitchblende x2 21s 76c, Bauxite x3 21s 12c, Pyrite x4 20s 40c).

**P3. What he paid beside the card's limit.** Add under `capital: play_money:`

    show_limit: true

Every linked purchase gets the card's "buy at X or less" (`card_limit`). That is the terms at his click for a card he
placed, else the card's paper trade. The book shows `limit` and `over_limit` (a percentage), and the plain words say
", N% over the card's limit of X". Today: feathers 13% and 46% over 14s 27c, Mageweave 107% over 2s 22c, the 20 writs
116% to 470% over 61c, and Scroll of Intellect III 4% over 2s 79c. The eggs, shells and Filet were bought within
their limits. With P1 on, only the eggs and shells remain, both within.

**P4. The weekly scoreboard.** Add under `capital: play_money:`

    scoreboard: true             # or {since: 2026-11-28}; default since the day play money reopened (riding, Dec 12)

`plan.json` gets `wager_scoreboard`: one row per wager and week (weeks start at 10:00 UTC from `since`). Each row has
what was put in, the units sold, the realized result from the mail (after the cut, deposits out), and "doing
nothing" (0: unspent play money keeps its gold) beside it. Below it, apart, is what is still held at today's lowest
listing after the cut. `ledger.scoreboard_words` gives the plain lines. Today: "Week of Dec 12: realized +0c, 3g 69s
put in; doing nothing: +0c." Still held: +15s 19c, not realized. From Nov 28 the weeks read +1g 5s (eggs +1g 92s,
shells -87s 50c), then +6s 37c (scroll), then 0. In all that is +1g 11s 65c, the same as the book's realized results.
Mageweave's +1s 98c from this morning is gone. He holds 30 or more Mageweave again (he gathers it too), and held
units go to an item's oldest wager first, so the book reads the wager as all held. That is the book's existing rule,
unchanged here. With P1 on, the week since riding is empty: no card was placed.

**What the dashboard and Discord still need** (not changed here: `site/` and the Discord files are another
session's):
- `site/app.js`, `wagerCard`: "No stake today." should read `c.guard.why` when a card has one.
- `myWagerCard` should show `over_limit`/`limit` and `over_cap`/`wager_cost` (the same words as `ledger.limit_words`
  and `cap_words`).
- `viewBets` should render `plan.wager_scoreboard`: a table of weeks by wager, with a "doing nothing" column.
- `discord_bot.cmd_wagers` should append `ledger.scoreboard_words(plan["wager_scoreboard"], fmt, signed)` under
  "Your wagers". Its card lines could carry the guard's reason the same way.
- The addon (`site.addon_mine` and `addon_wagers`) carries none of the new fields yet.
