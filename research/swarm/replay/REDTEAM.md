# Red team of the replay (Dec 6, 2026)

Method only: what was wrong, how it was measured, the fix. Measured on the dev replay (market days Nov 27 to Dec 2,
seven houses: 12 frozen models through the adapter, the two known effects, 40 random null traders; HOLD 6, 10g of
capital an hour) and on planted markets. Numbers are aggregates; no trader's picks and no goods are named.

## Findings

### 1. Unsold units were marked up to a thin book's low (critical; fixed)
**What.** Units left after the 12-hour selling window were booked at the lowest listing of the window's last
snapshot. After a sweep (someone buys every cheap unit) that low is often one or a few dear listings: units bought
at a few copper were booked at tens of thousands of copper each.
**Measured.** On the v1 ledger the known gap effect showed +1,345g over 115 hours; its 10 best trades summed to
+1,387g (more than all of it), every one of them `unsold`, nothing sold, booked at 100 to 20,000 times the buy price.
Unsold units booked above the ask the trader posted at: 10% of unsold rows, 809 rows above 10x. Booked value of
unsold units was larger than the cost of all buys for the two best traders (2,600-2,700g against 1,600g). The one
null trader that showed +549g owed it to a single trade (+683g: 67 unsold units booked at one 15g listing).
**Fix (fills.py `_exit`).** Unsold units are booked at the lower of the end low and his ask (they stood at the ask
and the market did not take them); for a buy whose last book is thin (under 10 listings or 50 units, as the
harness's liquid rows, or fewer units than he still holds) never above what he paid a unit. Then the cut, the 20%
haircut and the deposit, as before. Tests: `test_unsold_units_are_never_booked_above_the_ask_nor_above_cost_on_a_thin_book`.
A stricter rule (never above cost on any book) was tried: it also erased a planted 30% price rise on deep books,
so the cap applies to thin books only.

### 2. A buy could spend far more than its capital (high; fixed)
**What.** `engine.cap` charges a buy qty x the market value at the decision hour; the fill a snapshot later walked
the next hour's book with no budget. Where the cheap units were gone by then, the buy paid whatever the book asked.
**Measured.** Trader-hours over the 10g cap: 2,282 of 5,696; over 15g: 286; the 99.9th percentile spent 175g in an
hour, the worst 230g. 597 buys paid over 10x the market value the trader saw.
**Fix (fills.py `buy_fill`, `budget_units`).** A buy spends at most qty x its limit, or at the market qty x 1.10 x
the market value at the decision hour; it gets the units that budget pays for on the curve (bisection on the curve's
cost). No row at the decision hour and no limit: `nofill` (the engine charged it nothing). After the fix the worst
trader-hour spent 10.7g. Test: `test_a_buy_spends_no_more_than_the_capital_set_aside_at_the_decision_hour`.

### 3. The deposit was never charged (medium; fixed)
**What.** `engine.replay` called `fills.settle(dec, df)` with no deposit base, so no deposit was ever charged and
`vendor` decisions were always `unpriced`. SPEC named `static["vendor"]` as the base, but that is what a merchant
SELLS a good for; the deposit is a share of what a merchant PAYS (`static["meta"][item]["sell"]`).
**Fix.** `engine.deposit_base(static)` builds the base from `meta[...]["sell"]` and the default settlement passes it.
SPEC corrected. Tests: `test_deposit_base_is_the_merchants_buying_price`, `test_replay_charges_the_deposit_on_unsold_units`.
(The rate itself, 15% per 12 h on every house, was not re-checked; neutral houses may charge more.)

### 4. A trader could read every later row (critical; fixed)
**What.** The engine checks that a trader does not WRITE into its rows, but nothing stopped it from READING more:
the engine's own frames hold the whole table (`Rows.df`), and the archives are on disk.
**Measured.** A planted-market trader that climbs `inspect.currentframe().f_back` to the engine's rows and buys what
rises 18 hours later finished first by far (+46g against nulls of -85 to -94g), passed every engine check and was
graded as the best trader. Nothing in the grade flags it.
**Fix (trader.py `guard`, engine.py).** Every fit and decide call runs under an audit hook: opening a file outside
the Python installation (or any file for writing), listing a directory, `sys._getframe` / traceback or generator
frames / the garbage collector's object lists from the trader's own code, starting a process or opening a socket is
a breach; the trader is dropped (`TraderError`, or named in `ledger.attrs["failed"]` with `on_error="skip"`), even
when it caught the error itself. Library code is let through (pandas looks up its caller's frame to place a
warning). Checked: the 12 frozen models and the adapter traders run under it with no breach and no slowdown (54
hours: 54 s with the guard, 74 s without, noise). `guard=False` turns it off. Tests:
`test_a_trader_that_reaches_the_engines_frames_is_dropped`, `test_a_trader_that_reads_a_file_is_dropped_even_when_it_hides_the_error`,
`test_the_guard_lets_library_warnings_and_plain_traders_through`. Limits: a determined trader can still get around
an audit hook (ctypes is blocked, C extensions are not); a trader fitted beforehand on held-out days carries its
knowledge in its file, which only the holdout itself prevents.

### 5. A few huge trades hid the overlap (medium; fixed)
**What.** tau (integrated autocorrelation, Geyer) on a series with a few outsized hours reads about 1: their squares
swamp every lag. The effective readings (hours / tau) were then counted as if each hour were new.
**Measured.** v1: tau on the pnl 1.0 to 1.8 for the three best traders, 1.2 to 4.5 on the hours' ranks; nulls 1.3 against 4.6.
**Fix (stats.py `trader_summary`).** tau is read on the pnl and on its ranks and the larger counts; `tau_raw` keeps
the plain reading. Test: `test_a_few_huge_trades_do_not_hide_the_overlap`.

### 6. SR0 came from the candidates' real differences (medium; fixed)
**What.** The deflated score's SR0 (the expected best Sharpe of N traders that know nothing) took the variance of
the CANDIDATES' Sharpes. Candidates differ for real (one pays more friction than another), so that spread is not
luck: v1 read SR0 0.687 while the 40 nulls' best Sharpe was 0.075; v2 (after fixes 1-5 every candidate's level
moved apart) read 1.32, a bar nothing could pass. In the other direction, a swarm of near-copies would spread little
and make SR0 lenient.
**Fix (stats.py `null_sr_var`, `promotion_report`, `deflate_best(sr_var=)`).** With null traders, SR0's variance is
the nulls' (1.4826 x MAD, squared: one lucky null does not set it), never under one Sharpe estimate's own noise
(1 / effective readings, the candidates' median). Without nulls the old reading stays. v2: SR0 0.46. Test:
`test_sr0_comes_from_the_nulls_not_from_the_candidates_real_differences`.

## Checked and found sound
- **Look-ahead in the engine and the adapter.** `Rows.past` and `history` cut on t (asserted); the adapter's pool
  reads rows up to the hour only (sold_lo of a row counts the hour before it) and its cache is cleared at every new
  cut; `cap` reads the market value at the decision hour. stats reads no outcome column the ledger lacks (`ic` needs
  a `y` column; the ledger has none, so it is skipped). Fills read rows after the decision by design (the fill a
  snapshot later, the selling window), never to choose a decision.
- **The cost curve and the exit against the raw pairs** (house 114, Dec 1 and Dec 2): `fills.calibrate` reproduces
  the docstring's numbers exactly (cost error p5 -1.0%, p50 0, p95 +3.3%, p99 +17%; exit 0.93-1.01 of the
  listing-level sure + chain reading; units ahead 561,944 estimated against 538,600 exact). But the calibration is on
  liquid goods (10+ listings, 50+ units) only, and the tails of the v1 pnl came from thin books after sweeps, where
  nothing was ever calibrated: fixes 1 and 2 are the conservative answer there, not a calibration.
- **Placeholder rows.** `cli.load_archives` drops rows with a low of 1,000,000g or more. Other spikes remain (10,213
  rows with a market value over 20x the pair's median, 9,335 with a low over 20x, of 4.56 million); after fixes 1 and
  2 they can no longer price unsold units or blow a buy past its capital.
- **CPCV purge.** Blocks within one day of a test block are dropped from training on every house (a decision's
  outcome ends at most 19 hours later: one day covers it). With six market days, 147 of the 595 two-block splits
  have no training block left and are skipped, so the rebuilt paths are not produced (`paths` None); PBO is read on
  the 448 that remain.
- **Planted markets** (5 days, 500 goods, 20 nulls, settled by the fixed fills):
  - null market (no edge, no known effect): the known effects and a signal trader land inside the nulls (-87 to
    -125g against nulls -95 +/- 19g, sales read generously): no false edge;
  - with the known effects: the gap effect +44g against nulls -147 +/- 17g (11 sd): found;
  - a planted +30% 6-hour rise after bursts of new listings: the trader that reads the burst lands -104g against
    nulls -146 +/- 27g (1.6 sd). The rise is real (the exit ask is 23% over the buy price on event trades), but the
    burst floods the book, only a third of the units sell inside the window, and the rest are booked at cost or
    the low. The replay's power to see a price edge on goods that do not sell is low, by design;
  - a look-ahead column (the coming 12-hour move plus noise): the trader that reads it lands -29g against nulls
    -147g: top of the field, beating the null bar, but not a genius, and nothing in the grade flags it.
    `planted.leak_screen` flags the column; the real archives' reader keeps only the harness's columns, so such a
    column cannot reach a trader on real data, and reading anything else is fix 4.

## v1 against v2 (the same decisions, 159,260 of them; the grade with --tries 54)
| | v1 | v2 |
|---|---|---|
| null traders' pnl, mean (sd; min to max) | -103g (126; -198 to +549) | -193g (16; -215 to -135) |
| best candidate's pnl | +1,503g | +147g |
| known gap effect | +1,345g | +70g |
| known rev effect | +1g | -210g |
| best candidate excluding its top 1% of trades | | -82g (nulls -193g) |
| median candidate tau / independent readings | 1.1 h / 79 | 4.6 h / 20 |
| SR0 / best hourly Sharpe / deflated score | 0.687 / 0.183 / 0.000 | 0.460 / 0.229 / 0.028 |
| null bar (best of 14 drawn from the 40 nulls, 95th percentile) | 47,718 c/h | -11,710 c/h |
| purged CPCV PBO / CSCV PBO | 0.21 / 0.00 | 0.20 / 0.00 |
| promoted | none | none |

Every trader now loses money in absolute terms (cut, spread, the haircut and unsold units): the floor's zero is the
nulls' level, about -1.7g an hour at 10g an hour of capital, not 0. Promotion still asks for positive pnl
(the deflated score and the day-bootstrap's lower end), so a trader must beat that friction outright.

## Not resolved
- **Sales at a thin book's ask.** Sold units at asks 2x to 5x and over 5x the buy price still carry about +60g of
  the gap traders' v2 pnl (+10g for an average null). The exit reading sells his units whenever the market's units
  bought exceed the newer units ahead; on a book left thin by a sweep that may overstate what buyers would take at
  that ask. Not capped: no listing-level truth for thin books (the raw pairs are liquid goods, one house, two days).
- **Mispriced listings.** What remains of the best traders' tails is buying listings far under the going price
  (still there a snapshot later) and holding them into a deep book. The replay assumes he could buy at the
  snapshot; a sniper may take such a listing within minutes. Untested.
- **Planted markets write no `sold_sure`,** so they settle under the cruder fallback (0.25 x sold_lo); the planted
  checks above with `sold_sure = sold_lo` (generous) move every trader up by about the same, ranking unchanged. A
  fitted sold_sure in texture.json would exercise the real path.
- **The deposit rate** (15% per 12 h of the merchant price, the same on neutral houses) was not re-measured.
- **Gear (one unit a listing)** never has a certain fill; its sales reading (0.5 x sold_lo) was not re-checked here.
