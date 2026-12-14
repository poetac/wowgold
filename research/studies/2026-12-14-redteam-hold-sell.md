# Red team: sell-or-hold, the forecast scorer's bridge and the forecast-bias finding (Dec 14, 2026)

Targets, all merged Dec 14:
- `src/wowgold/hold_sell.py`, the coach's "Sell or hold" section, `research/studies/hold_or_sell.py` and
  `2026-12-14-hold-or-sell.md`;
- `forecast.bridge_actual` and its use in `score_forecasts`;
- `research.find_forecast_bias` (from `2026-12-14-forecast-calibration.md`).

Data: a copy of the data branch, with daily rows to market day Dec 12 and the hourly lows of Dec 13 so far.
Scripts: `research/studies/redteam_hold_sell.py` (a causal backtest of the live rule, plus thinness and steps). The
other numbers below came from short checks with the same functions (derived numbers only). The prediction-card
findings are in `research/predictions/REDTEAM-2026-12-14b.md`.

## Findings

| # | Severity | Finding | Status |
|---|----------|---------|--------|
| F1 | Medium | The gap bridge also runs when the item is missing from snapshots that were taken (sold out or unlisted), not only when no snapshot was taken. All 9 `hourly_bridge` rows scored so far are this case | **fixed** (`forecast._seen`, test) |
| H1 | Medium | "Pennies" hides the study's headline call: Thick Leather (SELL DAILY, high; the leather he sells most) appears only as "Pennies either way", with no direction, and is left out of the falling callout | proposal |
| H2 | Medium | No noise test: calls fire, at "high" confidence, on slopes within one standard error (Silversage, Plaguebloom, Oily Blackmouth, both salmon, Sagefish) | proposal |
| F2 | Medium | find_forecast_bias's t-range treats overlapping h-day forecasts of consecutive days as independent (lag-1 autocorrelation of the daily errors +0.47 to +0.65) | proposal |
| H3 | Medium | The rule follows momentum: right inside a trend, wrong at the turn. The exception patches the one turn seen (Dec 9 raids) and no other (hotfixes) | note; proposal |
| H4 | Low | "7 of 7 houses" is near-independent evidence for leather (cross-house daily correlation about 0.0 to 0.2), much less for raid herbs (0.3 to 0.8: one game-wide shock) | note |
| H5 | Low | The exception stays on until about Dec 23-24 (14 valid days after Dec 9). The write-up says the herb call is re-read Dec 20 | proposal (wording or date) |
| H6 | Low | The write-up's table (window endpoints, launch term) and the live rule (least-squares slope, no launch term) are different estimators. They agree in sign on every called good, not in size | note |
| F3 | Low | find_forecast_bias gates on the median of the daily errors but takes its range around the mean, and calls a CI of the mean "the 90% range of the daily errors" | proposal |
| H7 | Info | No thin goods drive calls. Relisting-like steps show only in fish, which are pennies | checked |
| F4 | Info | Market-day keys, the 12 h boundary (inclusive both sides), sold-out rows with blank prices, scored history: correct or unchanged | checked |

## Sell or hold

### Backtest: the live rule, run causally on earlier as-of days

`hold_sell.assess` keeps only days up to `as_of`, so it can be run as of earlier days with the coach's calendar and
raid tags. The forward truth is the median, over days +5 to +7, of the per-market-day median of 114's hourly lowest
listing. Fewer forward days exist late in the record: Dec 8 has only Dec 13, Dec 10 has Dec 12-13, and Dec 12 has
only the open Dec 13. Restricting Dec 13's hours to those it has moves full days by about 1%, so it is usable but
provisional.

| as of | valid days | raid opening in window | SELL DAILY: calls, fell | HOLD: calls, rose | SELL WEEKLY: calls, rose (a rise = wrong) | drift-forward corr. |
|---|---|---|---|---|---|---|
| Dec 4 | 7 | - | 7, 5 | 16, 11 | - | +0.47 |
| Dec 5 | 8 | - | 6, 6 | 13, 9 | - | +0.53 |
| Dec 6 | 9 | - | 5, 5 | 17, 9 | - | +0.38 |
| Dec 8 | 9 (Dec 7-8 short) | - | 5, 3 | 17, 10 | - | +0.38 |
| Dec 10 | 10 | the Dec 9 raids | 11, 2 | 2, 1 | 12, 2 | **-0.61** |
| Dec 12 | 12 | the Dec 9 raids | 11, 2 | 3, 1 | 10, 10 (one open day) | -0.10 |

By group:
- **The leathers carry the rule.** Thick Leather, Rugged Leather and Heavy Scorpid Scale were called SELL DAILY at
  every as-of day. They fell over the next week 15 times of 18 (-3% to -17%), were flat twice and rose once.
  Warbear Leather and Turtle Scale were mixed.
- **Before the unlock, HOLD on raid herbs was right.** As of Dec 4 to 8 the rule said HOLD and the exception was not
  on yet. 32 of 45 herb calls rose over the next week, most by 40% to 110%. The misses were Mountain Silversage,
  Plaguebloom and Black Lotus.
- **Just after the unlock, the exception was right.** As of Dec 10, 10 of the 12 herbs fell over Dec 12-13
  (-2% to -48%). As of Dec 12, all 10 SELL WEEKLY herbs rose on Dec 13 (+0% to +33%). That is one open day, so the
  question is open, and it is the reading the write-up defers to Dec 20.
- **Fish calls are noise.** Sign agreement was about 50%, and the calls flip from day to day. They are pennies, so
  the coach hides them.

### H3 (Medium): a momentum rule with one patched turn

The drift predicts the next week well inside a trend (correlation +0.4 to +0.5, Dec 4 to 8) and backwards at the
turn (-0.61 as of Dec 10). The exception fixes exactly the turn the author had seen. It covers only `raid_unlock`
openings, and it only demotes a HOLD:
- Economy hotfixes moved these goods as much as the unlock did (Dec 1, Dec 7-8, Dec 11). No calendar type tells the
  rule about them.
- A SELL DAILY across an opening stands. As of Dec 10, Devilsaur Leather was SELL DAILY (medium) and then rose +63%
  in the Dec 11 hotfix step.
The rule is not overfit in its numbers (±3%, 5 of 7 were stated before the table). Its exception is fitted to one
event, and the write-up says so.
Proposal: score the live calls forward, as a paper record kept in this repository's learn files or a weekly run of
`redteam_hold_sell.py`. Then the exception keeps its place on its record, not on the one window that suggested it.
Until there are 4 to 6 weeks of calls, keep the coach's "low confidence" wording on every herb call.

### H1 (Medium, proposal): "pennies" hides direction, including the headline call

`lines()` moves every good with less than 1s a unit a week at stake into one line, "Pennies either way". As of Dec
12 that line holds Thick Leather (SELL DAILY, high, -10% a week, falling on 6 of 7 houses). Thick Leather is the
study's "one clear call" and the leather he sells most (67 sold). The line also holds Mountain Silversage and
Plaguebloom (SELL DAILY), Oily Blackmouth (HOLD) and seven fish, with no word on which way any of them goes.
`falling()` uses the same cut, so the coach's callout names only Rugged Leather and Heavy Scorpid Scale. The study
said the call "matters by volume (a skinning session yields dozens)". At 54c a unit a week, 50 Thick Leather lose
about 27s a week, and he has about 1g.
Proposal: keep the pennies line, but split it by call ("small per unit, sell daily: …; hold: …"). Or measure the
stake per stack of 20, a haul's size, instead of per unit. Either is a coach wording change, left to the owner.

### H2 (Medium, proposal): no noise test

Confidence counts sign agreement (the 7-house median and the window check), not size against noise. As of Dec 12,
the slope's t-statistic (least squares on 12 valid days):

| good | call | drift/wk | t | | good | call | drift/wk | t |
|---|---|---|---|---|---|---|---|---|
| Rugged Leather | SELL DAILY high | -16% | -14.0 | | Mountain Silversage | SELL DAILY high | -5% | **-1.1** |
| Thick Leather | SELL DAILY high | -10% | -5.7 | | Plaguebloom | SELL DAILY high | -5% | **-0.9** |
| Heavy Scorpid Scale | SELL DAILY high | -10% | -2.6 | | Oily Blackmouth | HOLD high | +7% | **+0.9** |
| Warbear Leather | SELL DAILY high | -16% | -2.4 | | Raw Sunscale Salmon | SELL DAILY high | -16% | **-1.4** |
| Dreamfoil | (HOLD) | +61% | +11.6 | | Raw Whitescale Salmon | SELL DAILY high | -13% | **-1.1** |
| Black Lotus | (HOLD) | +15% | +2.3 | | Raw Greater Sagefish | HOLD medium | +4% | **+1.0** |

The residuals are autocorrelated, so even these standard errors are too small. Proposal: a call needs |t| ≥ 2 as
well as the ±3% cut. On Dec 12 that keeps every leather and herb call and drops the six in bold. All six are under
the pennies cut today (Silversage and Plaguebloom about 0.6s and 0.9s a unit a week), so the coach shows none of them
as a call, but the high label is still wrong. As of Dec 12, Silversage and Plaguebloom
then rose +41% and +14% on Dec 13 (provisional).

### H4 (Low): what "7 of 7 houses" is worth

Median pairwise correlation across the seven houses of daily log changes in `min_med` over the window:
- Sungrass 0.83, Dreamfoil 0.71, Arthas' Tears 0.62, Gromsblood 0.52, Ghost Mushroom 0.49, Blindweed 0.48.
- Thick and Rugged Leather 0.20, Heavy Scorpid Scale 0.04, Warbear Leather -0.03.

The houses move apart on leather, so 7 of 7 there is seven fairly separate readings. On herbs they move together
(one raid, one hotfix), so 7 of 7 is closer to one. The rule's MIN_AGREE treats both alike. This favours the
study's conclusion (leather is the clear call) and is a reason to discount herb confidence.

### H5 (Low): the exception outlasts the write-up's date

The opening stays in the window until the primary house has 14 valid days after Dec 9, which is about Dec 23-24 if
every day is valid, later after sleeps. The coach will still print SELL WEEKLY (low) on Dec 20, the date the
write-up gives for re-reading the herb call, and the 14-day slope will still blend 9 run-up days with the days after.
For example, Black Lotus's slope on the first 9 days is +51% a week and +15% on all 12, while it has fallen since
Dec 10. Proposal: say "re-read once the window has passed the opening (about Dec 24)" in the write-up, or let the
coach measure post-opening days alone once there are MIN_DAYS of them.

### H6 (Low): two estimators

The write-up's table uses window endpoints (Nov 28-30 to Dec 10-12, divided by 12/7 weeks) and a launch term. The
live rule fits a least-squares slope over the last 14 valid days and has no launch term. On Dec 12 they agree in sign
on every called good. In size they differ: Thick Leather -13% against -10% a week, Black Lotus +19% against +15%,
Dreamfoil +72% against +61%. The coach's numbers are the slope's. The write-up says the rule is shared and the
exception is tied to the calendar, but not that the drift is measured differently.

### H7 (Info): thin goods and relisting artefacts

On 114, every good has 12 of 12 valid days, 22 snapshots a day at the median, and 367 (Black Lotus) to 8,714 units
listed. No call rests on a thin good. The largest one-day steps in `min_med` that reverted the next day are in fish:
Raw Redgill +760%, Raw Whitescale Salmon +128%, Raw Greater Sagefish +28%. Redgill's call flips from HOLD (Dec 4 to
8) to SELL DAILY (Dec 10) on them, but it is pennies and the coach does not show it. Among the herbs, Sungrass +68%
and Ghost Mushroom +47% reverted once. Neither changes a call.

### The drift estimate itself

A least-squares slope on log `min_med` against calendar days handles the Dec 7-9 hole correctly, because x is the
true date. The window holds 12 valid days today (14 are not yet available), and MIN_DAYS = 7 first allows a call on
Dec 4, at low confidence (LOW_DAYS = 8). Two limits: the slope weights the window's ends most, and a window that
spans a regime change (H5) mixes two drifts into one number.

## The forecast scorer

### F1 (Medium, fixed): the bridge ran for items that were sold out, not only for gaps

The docstring says a target is bridged "when no snapshot at all fell within 3 hours of the target (a gap: no
heartbeat ran)". The code tested the item's own rows (`sub.empty` for that item). The archive writes no row for an
item while it is unlisted (`hourly_rows` adds a blank-priced row only in the hour it sold out). So an item that was
unlisted near its target, while the house was being collected, was bridged across its sold-out spell and labelled
`hourly_bridge`. Before the merge it would have waited for the market day's row, as the code's own sold-out comment
intends.
- **Scored history**: the data branch has 9 `hourly_bridge` rows (of 32,071 December scores). All 9 are this case.
  They are items 12218, 252603 and 260792, with targets Dec 13 10:02-10:18 UTC, while the house had a snapshot at
  07:30 (2.6 h before) in which those items were not listed.
- **Replayed** over every logged forecast whose target lies in the hourly archive: 1,935 targets fell in a true house
  gap (1,931 bridgeable), and 81 had the item missing while the house was seen (35 bridged by the merged code).
- **Fix**: `forecast._seen(snaps, t, 3)`, from the house's sorted snapshot times. Bridge only when no snapshot of any
  item was taken within 3 h. Test: `test_an_item_missing_from_snapshots_that_were_taken_is_not_a_gap`. The other
  calibration tests pass unchanged.
- The 9 rows already scored stay as they are (scores are append-only). Their effect on any reading is nil.

### F4 (Info): edge cases checked

- **Market days**: the bridge interpolates in time and ignores market days. The fallback reads `mday(t)` (10:00 UTC
  start). find_forecast_bias keys forecast days as `made − 10 h`. All correct.
- **12 h exactly**: both ends are inclusive (`>= t − 12h`, `<= t + 12h`), so a gap of up to 24 h is bridged. The
  13 h case is covered by the existing test.
- **Blank prices**: a sold-out row near the target (blank `mkt`) gives no hourly actual and no bridge, which is
  correct. Zero or blank rows on either side are skipped by `bridge_actual`.
- **Scored history**: `score_forecasts` appends and never rescores, so the merge changed only rows scored after it
  (F1's 9).

### F2 (Medium, proposal): forecast days are not independent at h > 1

The finding now counts forecast days, not rows, which is the right unit at +1d. At +3d, +7d and +14d, forecasts made
on consecutive days share 2 to 13 days of the same market path. Per-day median errors on the data branch:

| horizon | forecast days | median | mean | t-range (df = days − 1) | lag-1 autocorrelation |
|---|---|---|---|---|---|
| +1d | 15 | +0.008 | +0.004 | -0.012 to +0.021 | +0.47 |
| +3d | 13 | +0.013 | +0.030 | -0.001 to +0.061 | +0.65 |
| +7d | 9 | +0.029 | +0.023 | -0.007 to +0.052 | +0.50 |
| +14d | 3 | +0.071 | +0.063 | (under min_days) | - |

With ρ ≈ 0.65 the +3d series is worth about n(1 − ρ)/(1 + ρ) ≈ 2.8 independent days, not 13. A 7-day minimum at
+14d is seven views of about the same fortnight, the case the change set out to stop (Nov 28-30 all landing in the
raid fortnight). No finding fires today, so nothing in history changes.
Proposal: block the forecast days into runs of ceil(h) consecutive days (mean per block), take the t-range on the
blocks with df = blocks − 1, and require `min_days` blocks. At +14d that means months before a finding can fire,
which is the honest wait. A Newey-West standard error with lag ceil(h) would also do.

### F3 (Low, proposal): which centre

The size gate is the median of per-day medians (|bias| ≥ 0.08), the patch value is built from that median, and the
interval is the mean ± t·sd/√n. The finding's text calls that interval "the 90% range of the daily errors". It is a
90% interval for the mean daily error. Today the mean and median sit within 0.02 of each other at every horizon, so
nothing turns on it. Proposal: use one centre for gate, interval and patch (the mean, with F2's blocks), and say
"90% interval of the mean daily error".
