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

## Round 2 (builders' findings, Dec 6)

Eleven builders replayed their traders on the dev data (market days Nov 27 to Dec 2) and reported ten flaws. Each is
fixed with a test on synthetic data (`tests/test_replay_*.py`, marked "round 2"). Numbers below are the baseline
(12 frozen models through the adapter, the two known effects, random nulls; HOLD 6, 10g an hour), method only.

### 1. The cap dropped the adapter's sells (high; fixed)
**What.** `engine.cap` kept the 20 best scores per house over both sides, and the adapter gave a sell its raw score
(the bottom tenth: the lowest). Sells survived only where a house had fewer than 20 buys.
**Measured.** v3: the known gap trader had 0 sells; the frozen models 2 to 140 each.
**Fix (engine.py `cap`, trader.py `_pick`).** Buys and held-stock decisions (sell, post, vendor) are capped apart, 20
of each per house, each side's best score first; a score is the decision's strength on its own side, and the
adapter gives a sell minus the model's score. Held-stock decisions get their own budget (qty x the market value at
the hour, 10g as the buys' capital; no value and no ask: dropped), so a trader cannot grade a sell on a holding it
claims without limit. Tests: `test_sells_use_their_own_held_stock_budget_not_the_buys_capital`,
`test_buys_and_sells_are_capped_apart_and_the_adapters_sells_survive`. v4: the known gap trader has 2,838 sells.

### 2. Sell traders were graded against nulls that only bought (high; fixed)
**What.** The null traders' rows were mostly buys (their sells fell to the cap too), and the grade pooled the sides:
a buy pays the cut and the spread (its nulls sit far below 0), a sell is graded against posting later (near 0). A
sell trader with no edge cleared the buy nulls' bar by that friction alone.
**Fix (trader.py `random_trader(side=)`, stats.py `promotion_report` / `promotion_side`, cli.py).** Random nulls of
one side (`null-buy-<seed>-<hold>h`, `null-sell-...`: the same pool, one unit a sell, the same hold); `cli replay
--nulls N` makes N of each. The grade is side by side: a trader's buy rows against the buy nulls, its sell rows
against the sell nulls (the outcome's sign flipped for the ic, so a sell that sees a fall coming reads positive);
`post` and `vendor` against nulls of their own side, and without any (now) reported but never promoted. Tests:
`test_each_side_is_graded_against_nulls_of_its_own_side`, `test_the_sell_sides_ic_reads_a_fall_coming_as_positive`,
`test_random_nulls_of_one_side_draw_that_side_only`.

### 3. The merchant floor was missing from the sell, post and vendor sides (medium; fixed)
**What.** v3 floored unsold units at the merchant's price for buys only; the market alternative of the other sides
(and the post made now) ignored it, so `vendor` was credited against a market alternative worth less than the
merchant's price. **Fix (fills.py `_settle_chunk`).** `floor_unit` goes to both `_exit` calls of those sides. Test:
`test_the_merchant_floor_holds_for_the_sell_post_and_vendor_sides_market_alternative`.

### 4. Unsold units of a sell or post were booked at a thin book's low (medium; fixed)
**What.** The thin-book cap of round 1 applied to buys only. **Fix (fills.py `usual_low`, `_exit(unit_cap=)`).** On a
thin last book a sell's or post's unsold units are booked at most at the usual low (the median low of the 24 hours
up to the decision), and never above the value a unit of the market alternative (posting later for a sell, posting at
the low for a post). Test: `test_a_sell_or_post_on_a_thin_last_book_is_booked_no_higher_than_the_usual_low`.

### 5. Posts above the low were credited with sales they could not get (critical for `post`; fixed)
**What.** Units ahead of a dearer ask were read from the end-of-hour book only (the cheaper units bought during the
hour were gone from it, so the hour's sales were credited to his ask), and `curve_units` stops at the curve's last
knot (above p50 only about half the book counted as ahead). **Measured** (builder): 18,018 posts on liquid goods, an
ask at 10x the low scored +16,653g with 20% of units sold. Re-measured here on 18,000 liquid (house, good, hour) rows
of the dev data, 5 units posted: v3 2x +1,682g, 3x +4,305g, 10x +19,572g against posting at the low (13%, 11%, 9% of
units sold); v4 -2,373g, -2,385g, -2,436g (2%, 1%, 0% sold).
**Fix (fills.py `_exit`, `_units_upto`).** Ahead of an ask above the low: every unit at or under it in the book at
the START of the hour (the post's book, then each later snapshot's) plus the hour's new units at or under it; the
whole book when the ask is at or past the curve's last knot. A fresh post above the low sells only after everything
cheaper is gone. Test: `test_posting_above_the_low_loses_against_posting_at_the_low` (1.2x, 2x, 3x, 10x).

### 6. The same cheap units were bought every hour (high; fixed)
**What.** His purchases never leave the data's books, so a trader that liked a good bought the same front units hour
after hour. **Measured.** v3: 71% of the known gap trader's filled buys repeat a (house, good) it bought in the 6
hours before; they carry +47.8g of its +87.7g.
**Fix (fills.py `_buy_fills`, `buy_fill(taken=)`, `budget_units(offset=)`).** In settle, per trader and (house,
good), the units it bought in the 24 hours before (earlier decisions, the same hour's earlier rows included) are
taken off the front of the book it buys from: it gets only the units behind them, at their price, within the same
budget. Vectorized as one pass per rank inside the (trader, good) groups, in time order (300,000 decisions of 10
traders on 100 goods settle in about 9 s; the whole v4 baseline replay, 408,554 decisions, ran in 3 minutes on 3
processes). Tests: `test_a_trader_does_not_buy_the_same_units_twice`, `test_repeat_buys_stay_fast_on_many_decisions`.

### 7. Unsold units booked at a jumped low on deep books (critical; fixed)
**What.** Round 1 capped unsold units at cost on THIN last books only; penny goods (10c-100c) whose low jumped 20x to
200x by the window's end on a deep book were still booked far above cost. **Measured.** v3: the known gap trader's
1,520 buys that sold nothing carried +97.7g, more than its whole total (+87.7g); its unsold units were booked at
522g against 985g of cost of all its buys.
**Fix (fills.py `_exit`).** Unsold units are booked at the lowest of the ask, the end low and the MEDIAN low over the
selling window (the post's snapshot and every later one), and a buy's never above twice what he paid a unit
(`BASIS_MAX`). Test: `test_unsold_units_after_a_jump_are_booked_at_the_median_low_and_at_most_twice_their_cost`.
v4: those buys (1,077 after fix 6) carry -70.8g.

### 8. A missing 10:00 UTC snapshot skipped the day's refit (low; fixed)
**What.** REFIT "day" refitted at `t % 24 == 10` only; dev has no rows at t = 728-733, so Nov 30's refit never ran
and those traders kept Nov 29's fit through Nov 30. **Fix (engine.py `_run_share`).** Refit at the first decision hour
at or after 10:00 of each market day. Test: `test_a_missing_10_utc_snapshot_does_not_skip_the_days_refit`.

### 9. The guard dropped LightGBM (medium; fixed)
**What.** LightGBM hands its numpy buffers to its C library with ctypes (`ctypes.addressof`); the guard blocked every
ctypes call, so the gradient-boosted family the owner allowed could not run (wave 4 wrote its own learner in numpy).
Also: `_library_frame` skipped every file under the standard library's folder, and site-packages sits inside it on
this install, so a library frame was never recognised as one (the walk went on to the trader).
**Fix (trader.py `_audit`, `_library_frame`).** ctypes events are let through when the nearest caller outside the
standard library is in site-packages (library internals), and so are a library's folder listings (its import
machinery scans sys.path: names only; reading a file outside the Python installation stays a breach for everyone).
ctypes called from the trader's own code is still a breach, and so is dressing code up as a library's: `compile` or
a code object under a site-packages file name, swapping a function's `__code__`, or `marshal.loads`, from trader
code. Tests: `test_the_guard_lets_lightgbm_through_but_not_a_traders_own_ctypes` (a LightGBM trader passes; own
ctypes, a disguised compile and a swapped `__code__` are dropped). Limit (unchanged in kind): numpy can read any
address through a hand-made `__array_interface__` without ctypes; the guard cannot see that, only the holdout does.

### 10. The grade printed no trader names in its JSON and no ic (low; fixed)
**Fix (cli.py `cmd_grade`, `add_outcome`).** The `--out` table carries `side` and `trader`; `--archives DIR` reads
the harness's 6-hour outcome `y` (harness.outcomes) and merges it on (house, good, hour), so `trader_summary`'s ic is
read. Test: `test_grade_names_each_trader_and_reads_the_outcome_from_the_archives`.

### v3 against v4 (baseline; both graded side by side with the v4 grader, --tries = candidates)
v3 had 40 null traders drawing both sides; v4 has 40 buy and 40 sell nulls (hence 408,554 decisions against
159,260). The buy decisions are the same in both (the buy cap did not change).
| | v3 | v4 |
|---|---|---|
| known gap trader's sells | 0 | 2,838 |
| buy nulls' pnl, mean (sd; min to max) | -164g (15; -187 to -109) | -175g (14; -193 to -120) |
| best buy candidate / known gap / known rev (buy rows) | +186g / +88g / -197g | -81g / -110g / -225g |
| the same v4 buy decisions settled by v3 fills, then + fix 7, then + fix 6: best / known gap / nulls | +186 / +88 / -164g | -60 / -94 / -175g, then -81 / -110 / -175g |
| known gap: buys that sold nothing | 1,520, +97.7g | 1,077, -70.8g |
| buy units filled / buys with no fill | 6.74M / 3.3% | 6.01M / 6.7% |
| buy side: SR0 / best hourly Sharpe / deflated score | 0.331 / 0.287 / 0.350 | 0.410 / -0.705 / 0.000 |
| buy null bar; purged PBO / CSCV | -9,457 c/h; 0.17 / 0.00 | -10,468 c/h; 0.27 / 0.17 |
| sell rows: nulls' pnl mean (sd) | +0.1g (0.2) (the both-sided nulls' few sells) | -1.4g (6.9; -21.5 to +9.2) |
| sell candidates / best / known gap / known rev | 6 / +35g / none / +0.3g | 14 / +38g / +27g / +30g |
| sell side: SR0 / best Sharpe / deflated score; null bar; PBO | 0.144 / 0.266 / 0.816; 75 c/h; 0.29 | 0.356 / 0.971 / 0.997; 1,495 c/h; 0.33 |
| promoted | none | none |

Every buy candidate now loses money (the best -81g over 115 hours against nulls at -175g); the buy side's v3
winners were the repeat buys (fix 6) and unsold units booked at jumped lows (fix 7).

## Not resolved (round 2)
- **The sell side reads strong for everything that knows the gap or reversion.** With sells kept and graded against
  sell nulls, ten of the fourteen baseline candidates, both known effects among them, beat the sell nulls' bar (+18g
  to +38g against nulls at -1.4g +/- 6.9g; day-bootstrap lower ends above 0; deflated scores up to 0.997 at 14
  tries). With the builders' 1,700
  tries nothing passes, and at either count only PBO (0.33-0.34) stops promotion. The known reversion effect is
  among the leaders, so the sell side's floor should be the known effects, not random draws; and the sell reading
  credits a post made now with the hour's sales at a low that may be a thin moment of the book (round 1's "sales at
  a thin book's ask", now on the sell side), which no listing-level truth checks.
- **A few trades still carry the buy side's best new family.** Its top 1% of trades carry about 60% of its pnl
  (sold share 30-40%, exit/fill median 1.14-1.23): the round-1 limits (mispriced listings a sniper may take first,
  sales at a thin book's ask) are where it lives.
- **Score direction for sells is a convention.** A trader that scores its strongest sells lowest (the adapter's old
  way) now has its weakest kept first when a house holds more than 20 of its sells, or when the held-stock budget
  binds. Wave 4's traders that emit sells score them high = strong, except one whose 40 sells an hour never reach
  20 in a house.
- **Post and vendor have no nulls of their own** (reported, never promoted).
- **The guard's ctypes allowance trusts site-packages.** A library that reads arbitrary memory on a trader's request
  (numpy's `__array_interface__`, or a ctypes-based helper in site-packages) is still a way around it; the holdout
  is the real defence.
- **No wave-4 trader uses LightGBM yet**: fix 9 is exercised by its test only.

## Round 3 (two red teams and two studies, Dec 6)

A buy-side and a sell-side red team, a power study on planted markets and a check against the owner's own posts
reported six things about the instruments. Fixes 1-4 change the replay or the grade, 5 and 6 are documented and
reported, the promotion rule is unchanged. Tests on synthetic data, marked "round 3". Numbers: the baseline (12
frozen models through the adapter, the two known effects, random nulls; HOLD 6, 10g an hour, dev market days Nov 27
to Dec 2), method only.

### 1. A sweep of cheaper units was credited to a post at the low (critical; fixed)
**What.** Round 2 read the units ahead of an ask ABOVE the low from the book at the start of each hour. A post AT the
low still read them from the end-of-hour book: when the market's low later fell under his ask and a buyer swept
the cheaper units during the hour, they were gone from the end book and the sweep was credited to his dearer ask.
Example (a buy's exit): bought at 99c, posted at a thin book's 660c right after a sweep, the book refilled at 103c,
and a buyer took 676 units at 103c: the simulator sold him 311 units at 660c (+5.3g on a 1g buy). The calibration's
exit test could not see it: it covers one hour from a post at the low, where nothing is cheaper at the start.
**Fix (fills.py `_exit`, `_units_upto(strict=)`).** Units ahead of a post at the low in each hour are at least the
units STRICTLY under his ask in the book at the start of the hour (the previous snapshot; the whole book when his
ask is past its last knot) plus the hour's new units at or under it. Test:
`test_a_sweep_of_cheaper_units_is_not_credited_to_his_dearer_ask` (and a sweep that clears every cheaper unit still
reaches him). **Measured** (the v4 baseline decisions re-settled, v4 fills reproduced to 3e-14g): buy nulls -175g
(sd 13.5; -193 to -120) -> -197g (sd 5.4; -208 to -187); known gap (buys) -110g -> -132g, known rev -225g -> -251g;
the best buy candidate -81g -> -114g. The nulls' spread more than halves: their best ones had owed it to this.

### 2. A sell was credited for units it did not sell (critical; fixed)
**What.** A sell's post-now leg booked its unsold units at the window's median low. After a sweep the low stays at a
spiked level for the whole window on books that pass the liquid test (round 2's thin-book cap never touched them),
so a sell into a spike that sold nothing was credited with the spike. The sell side's whole graded pnl was this: for
the leading sell traders 100-210% of it was the booked value of units the post made now did not sell; the units it
did sell earned less than waiting. On the raw pairs of house 114 the first hour's sales at spiked lows match the
listing level (no invented sales): the flaw is the valuation, not the sales reading.
**Fix (fills.py `_settle_chunk`).** The post-now leg's unsold units are worth what waiting is worth, the later leg's
value a unit, less the deposit they lost: an unsold auction comes back and joins the later post (exactly so at HOLD
12). The later leg books its own unsold units without the haircut (the haircut is a penalty on the graded leg; on
the alternative it would favour "now"). pnl = units sold now x (his net ask now - the later value a unit) - units
unsold now x the deposit. Test: `test_a_sells_unsold_units_are_worth_what_waiting_is_worth`; round 2's thin-book
test now reads the sell at the later leg's value.

### 3. The thin-book cap on sells was one-sided (high; fixed)
**What.** `_exit(unit_cap=ref_unit)` capped the post-now leg's unsold units at the later leg's value a unit on thin
last books; the later leg was never capped. Every sell, random or not, was tilted toward "later": random one-unit
sells over every liquid good-hour, sell now against later, total -222g without the cap and -1,556g with it at HOLD
12 (-55g against -440g at HOLD 1). **Fix.** `unit_cap` is gone: both legs follow the same rules (the thin-book cap at
the usual low, the merchant floor; the post-now leg's unsold units take the later leg's value, fix 2); the post
side's legs too. Test: `test_a_sell_that_sells_nothing_either_way_is_graded_even` (low rising or falling, thin or
deep: pnl 0 when neither leg sells). **Measured** on the baseline's sells (v4 fills + fix 1, then without the cap):
sell nulls -0.5g -> +1.8g, known gap +24.8g -> +33.1g, known rev +28.6g (unchanged); then fix 2 (v5): nulls -20.1g
(sd 3.9; -30.0 to -11.3), known gap -0.9g, known rev +1.9g.

### 4. The sell nulls held 6 hours only (medium; fixed)
**What.** `cli replay --nulls N` made N buy and N sell nulls at HOLD 6, and HOLD 12 and 24 traders were graded
against them; pnl grows with the hold (buy nulls: -197g at 6 h, -177g at 12 h, -144g at 24 h on the dev replay).
**Fix (cli.py `--null-holds`, default "6,12,24"; stats.py `_null_groups`, `_nearest_hold`).** Nulls at every hold,
the same seeds at each (they draw the same goods and differ by the hold alone). The grade reads each trader's HOLD
from its rows (t_exit - t_fill; else its name's "-<h>h"), and each candidate's SR0 and null bar come from the nulls
of its own hold (the nearest when its own has fewer than two; the table shows `hold` and `null_hold`). Tests:
`test_each_candidate_is_graded_against_the_nulls_of_its_own_hold`, `test_replay_makes_nulls_of_each_side_at_every_null_hold`.
Not done: the sell red team's sharper floors (random sells matched on the spike level and the price band, the known
effects' sell sides at the same counts and sizing) stay lab work; the board's nulls sell one unit.

### 5. Posts at the live low: a known conservative bias (documented, not corrected)
The only exit truth for whole posts is the owner's own record on house 114 (Nov 28 to Dec 2): 20 posts with an
outcome and data, 14 sold in reality, 6 in the simulator over the same 8 hours (8 over 12 hours). It never sold one
that did not sell and missed 8 of the 14 real sales; 9 of the 14 went within 15 minutes of posting, while the
simulator sells from the next snapshot on, behind every newer listing at or under the ask. Too few readings to fit a
correction. Written into the fills.py docstring and SPEC: sell and post grades are probably understated for goods
posted at the live low. Not loosened this round.

### 6. What the hourly grade does not show (reported, rule unchanged)
A power study on planted markets (`planted.py`, seven houses, an oracle with a known edge, 40 buy nulls) found:
- the hourly deflated score's luck spread is the nulls' hourly Sharpes, whose hours overlap more than a candidate's
  (null tau 2.4-3.1 h against 1.2-1.7 h), so its hurdle measured about 6.3 standard errors at 1,700 tries against the
  textbook 3.4; on daily bars both overlap alike and the hurdle was about 3.7 (the same trades: dsr 0.98 on days,
  0.52 on hours at 21 days);
- the null bar (copper an hour) and PBO do not filter a trader that simply spends less of its capital: a no-edge
  trader spending half the nulls' capital beat the bar in every run and read PBO 0; only the day bootstrap and the
  deflated score stopped it.
**Added (stats.py `trader_summary`, `promotion_side`).** `dsr_daily` (market-day pnl sums, n_obs = days, SR0 from
the nulls' daily Sharpes of the same hold, floored at 1/days) printed beside the hourly score with its own line, and
`capital_hour` (copper deployed, units filled x copper a unit, per hour with a decision) beside `null_capital_hour`,
with a line naming candidates that deploy under half their nulls'. Neither enters `passes`. Test:
`test_the_report_shows_a_daily_deflated_score_and_capital_use`. On the dev replay's five settled days the daily SR0 is
set by its floor (1/days), and `dsr_daily` reads looser than the hourly score for most candidates (not all: the v4
sell leader read 0.997 on hours, 0.842 on days); it is a second view, not a bar. The median baseline sell candidate deploys about half its nulls' capital (36,080 against 74,040 copper an
active hour), so part of any sell lead over the nulls is spending less.

### v4 against v5 (the baseline; v4 fills and decisions, v5 fills and nulls at 6, 12 and 24 h; graded by the v5 grader, --tries 14)
The 6-hour nulls and every candidate decide the same in both (the engine did not change): the differences are the
fills. v5 has 1,000,434 decisions (240 nulls) against 408,554.
| | v4 | v5 |
|---|---|---|
| buy nulls 6 h, mean (sd; min to max) | -175.2g (13.5; -192.9 to -120.4) | -196.6g (5.4; -208.2 to -187.3) |
| buy nulls 12 h / 24 h | | -176.5g (6.6) / -143.5g (6.8) |
| known gap / known rev (buy rows) | -109.9g / -224.8g | -131.7g / -251.0g |
| best / median buy candidate | -80.8g / -118.8g | -113.9g / -155.4g |
| sell nulls 6 h, mean (sd; min to max) | -1.4g (6.9; -21.5 to +9.2) | -20.1g (3.9; -30.0 to -11.3) |
| sell nulls 12 h / 24 h | | -22.7g (3.6) / -20.5g (3.5) |
| known gap / known rev (sell rows) | +27.1g / +30.2g | -0.9g / +1.9g |
| best / median sell candidate; candidates above 0 | +38.4g / +26.7g; 13 of 14 | +1.9g / -2.9g; 3 of 14 |
| sell side: SR0 / best hourly Sharpe / deflated score / best dsr_daily | 0.356 / 0.971 / 0.997 / 0.988 | 0.281 / 0.143 / 0.068 / 0.454 |
| sell candidates with dsr >= 0.95 / day-bootstrap low above 0 | 8 / 12 | 0 / 1 |
| buy side: SR0 / best hourly Sharpe / deflated score | 0.410 / -0.705 / 0.000 | 0.450 / -1.068 / 0.000 |
| purged PBO buy / sell | 0.27 / 0.33 | 0.27 / 0.21 |
| promoted | none | none |

Every sell candidate's v4 lead was the valuation of unsold units (fix 2); under v5 the sell side of the baseline sits near 0 and the sell nulls at -20g (a random sell
pays the deposit on what it does not sell, and selling a unit now earns no more than waiting). Sell candidates still
clear the null bar by that: the bar is the nulls' loss, and half of it is capital they deploy.

## Not resolved (round 3)
- **Thin moments on the sales side.** Fix 2 values unsold units; units really sold at a spiked low (2.7x the usual
  low and over) are checked at listing level on two goods only; hours 2 to 12 of a window cannot be checked at all.
- **Posts at the live low sell faster than the replay says** (finding 5); no correction until there are more
  readings than 20 posts.
- **The hourly hurdle** (finding 6): scaling SR0 to the candidate's own readings (the nulls' spread x sqrt(n_eff_null /
  n_eff_candidate)) would roughly halve the days a real edge needs; it is a change to the promotion rule, the
  owner's decision.
- **Capital-matched nulls.** The nulls deploy about twice a typical candidate's capital; a null bar per copper
  deployed, or nulls sized like each candidate, is not built.
