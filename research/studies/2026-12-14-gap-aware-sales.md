# Why a lost night makes sales per day read high, and a gap-aware rate (Dec 14, 2026)

Script: `research/studies/gap_aware_sales.py` (derived tables only; about 2 minutes for the seven houses). It reuses
`collection_gaps.py`'s knock-out machinery and its masks. Findings for the owner:
`2026-12-14-gap-aware-sales-external.yaml` (no patch).

The question: the collection-gaps study (finding 3) found that losing 11-14 night hours makes a day's sales rate read
9-14% high. What exactly causes that? Is there a rate that removes the bias without adding noise?

## The answer in plain words

1. **The mechanism is the flat ×24, not a counting error.** A gap over 6 hours is not diffed. The snapshot after it
   carries no sales and no hours (`gap_h` -1), so the numerator and the denominator lose the same hours together.
   Nothing is counted twice, and the day is never divided by hours it did not measure. The day's rate, sales over
   `hours_covered` × 24, is the rate of the measured hours stretched evenly over 24 hours. When the lost hours are
   quieter than the day's average, the rate reads high. When they are busier, it reads low. For a house's total this
   is an exact identity: the error is log(the measured hours' share of the day's sales / their share of the day's
   hours). It holds on every knock-out to 3e-16.
   - **The quiet hours are 3-9 am Phoenix, not the whole night.** The pooled hour profile of sales, with the average
     hour = 1.00, reads 0.62-0.81 from 3 to 9 am Phoenix. It reads 1.07-1.30 from 5 pm to 1 am, and about 1.0 by day.
     The 11 hours from 10 pm to 9 am hold 41% of a day's sales against 46% of its hours. The late evening is busy and
     the early morning is quiet. So which night hours a gap takes matters. The Dec 13 pattern (3-9 am Phoenix) read
     +11 to +12%. A block from 10 pm that ends the market day (10 pm-2 am) reads -5%.
   - The same applies to a day whose **last** snapshots are missing. No later snapshot of that day diffs across those
     hours, so they are lost too. In the collector the next day's first snapshot picks them up if it is within 6 hours.
2. **A gap-aware rate fixes the totals.** Let the lost hours count at their share of the day's sales instead of 1/24
   each: rate = flat rate × (1 - lost/24) / (1 - profile share of the lost hours). The profile is learned from other
   complete days and pooled over the seven houses. With no hour lost, this is exactly today's rate. On the held-out
   days (profile from the dev days only), the house total's mean error fell as follows:
   - real patterns: from 4.2% to 1.7%.
   - night blocks: from 7.5% to 3.6%.
   - afternoon blocks: from 14.0% to 5.0%.
   - Dec 13's pattern: from +11.3% to 0.0%.
   - Dec 1's pattern (as it falls on Dec 3): from +13.3% to +0.9%.
   - Dec 8's pattern: from +1.9% to -1.0%.

   Each liquidity tier's total lost its bias too. Busy goods went from -3.3% to +0.1% and fast goods from -3.9% to
   -0.5%.
3. **For a single good it is not better, so it fails the pre-registered test.** One good's daily sales count after
   a lost night is dominated by chance: which of its few sales fell in the missing hours. Its error is 39-50% on
   average whatever is done, and a single factor for the whole house cannot reduce that. On the losing masks the
   correction lowered the error of busy and fast goods (fast 28.5% to 27.2%). It raised the error of slow goods (38.6%
   to 39.8%) and mid goods (43.9% to 44.4%). That breaks H3, the no-added-noise rule. Slow goods mostly read low
   after a gap, because they lost the few sales they had. A night correction scales everything down and pushes them
   lower still. None of the five variants passed H3: per house, pooled, per tier, liquid goods only, and, tried after
   the held-out days, busy goods only. **Verdict: not added to `src/`.** No setting is proposed.
4. **What to do instead: keep the night covered.** That is the collection-gaps study's fix, and it works on every
   good, not only on totals: one tick inside a 10-hour night keeps its sales measured. The consumers also blunt the
   bias by themselves. `analytics.market_view` (the liquidity caps, the sell-or-hold call, flips, anomalies) and
   `auctionator.daily_view` sum the sales and the hours over a 7-day window. One lost night's level bias (about +10%)
   becomes about 1.5% of a 7-day rate. That is well inside the per-good noise.
5. **Where a gap-aware rate would earn its keep:** house-level and tier-level sums of sales for one day. Examples are
   a "sales are down x%" signal across all goods, or a tier's daily total. If such a consumer is built, it should use
   the factor. It is in the script (`Day.rate`, 15 lines) and needs only a 24-value profile.

## Method

- **Days.** The six complete market days of `collection_gaps.py` (23-24 snapshots on all seven Normal houses). Dev:
  Nov 28, Nov 29 and Dec 3, with variants compared leave-one-day-out. Held out: Dec 4, Dec 5 and Dec 11, scored once
  with the profile from the three dev days.
- **Masks.** The 13 real patterns of house 114, night blocks of 1-14 hours from 10 pm Phoenix, afternoon blocks from
  noon Phoenix, and the split nights (`collection_gaps.masks()`). Only a mask that loses a measured hour can change the
  rate. That happens through a run over 6 hours, or through the day's last snapshots. The other masks were checked to
  be identical: the maximum difference was 0.
- **Sales across a dropped run** work as in `collection_gaps.py`. Within 6 hours, the kept snapshot gets the run's
  hourly counts. Beyond 6 hours they are lost.
- **Hours.** Label k is the hour ending at the snapshot of UTC hour k. A diff reaching back into the previous market
  day (Dec 3's first snapshot covers 3 hours) does not count those hours as this day's. A first version of the
  profile counted them, which doubled 1-2 am Phoenix and made that hour look busy.
- **Truth.** The full day's flat rate. **Error:** log((1 + knocked) / (1 + full)) per good, for goods listed in 12+
  of the full day's snapshots. House total: log(Σ knocked / Σ full). Tier total: the same within a tier.
- **Tiers** by the full day's rate: none (0), slow (under 3 a day), mid (3-24), busy (24-240), fast (240+).
- **Variants.**
  - `house`: each house's own profile.
  - `pool`: the seven houses pooled.
  - `pool_tier`: one pooled profile per tier, with the tier read from the knocked day's flat rate.
  - `pool_liquid`: the factor applied only to goods with a flat rate of 3 or more a day.
  - `pool_busy`: the same at 24 a day. This one was tried after the held-out days were scored and is described
    only.

  A profile hour never falls under a fifth of flat.
- **Pre-registration** (the `PREREG` constant, before the held-out days). The candidate is the variant with the lowest
  house-total error on the dev days among those that pass H3-H5 on dev. If none passes, the lowest of all. It is
  better than flat when all five hold:
  - H1: on the real patterns, the house total's mean |error| is at most half of flat's.
  - H2: the same for the night and afternoon blocks.
  - H3: in every tier from slow to fast, the per-good mean absolute error is no more than flat's + 0.005, and busy
    and fast are lower than flat.
  - H4: in every tier, |mean error| is no more than flat's + 0.005.
  - H5: masks that lose no hour are unchanged.

  The criteria were revised once after the dev days, as the constant says. The factor was changed so that a day with
  no lost hour stays exactly flat, and `pool_liquid` was added. Both changes came before the held-out scoring.

## Tables

### Hour profile of sales (pooled, dev days; average hour = 1.00; Phoenix hour)

| 17 | 18 | 19 | 20 | 21 | 22 | 23 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1.09 | 1.19 | 1.25 | 1.22 | 1.30 | 1.27 | 1.24 | 1.07 | 1.16 | 0.88 | 0.72 | 0.69 | 0.65 | 0.62 | 0.73 | 0.76 | 0.81 | 0.90 | 1.00 | 1.04 | 1.09 | 1.08 | 1.18 | 1.08 |

### House totals on the losing masks (mean |error| / mean error)

| | dev flat | dev pool | held flat | held pool |
|---|---|---|---|---|
| real patterns (133 house-day-masks) | 0.042 / +0.026 | 0.026 / +0.003 | 0.042 / +0.024 | 0.017 / -0.003 |
| night blocks | 0.081 / +0.044 | 0.045 / +0.003 | 0.075 / +0.013 | 0.036 / -0.021 |
| afternoon blocks | 0.157 / -0.157 | 0.064 / -0.004 | 0.140 / -0.138 | 0.050 / +0.012 |

By pattern, held out (flat → pool): Dec 1 +0.133 → +0.009, Dec 8 +0.019 → -0.010, Dec 13 +0.113 → +0.000. Night
11 h +0.086 → -0.025; night 14 h +0.133 → -0.018; afternoon 10 h -0.132 → +0.015; afternoon 14 h -0.279 → -0.009.

### Per good, held out, real + night + afternoon masks that lose hours (mean |error| / mean error)

| tier | flat | pool | pool_tier | pool_liquid | pool_busy (post hoc) |
|---|---|---|---|---|---|
| slow | 0.386 / -0.119 | 0.398 / -0.106 | 0.392 / -0.112 | 0.388 / -0.117 | 0.386 / -0.119 |
| mid | 0.439 / -0.180 | 0.444 / -0.156 | 0.441 / -0.168 | 0.448 / -0.161 | 0.440 / -0.179 |
| busy | 0.502 / -0.251 | 0.498 / -0.221 | 0.498 / -0.232 | 0.498 / -0.222 | 0.504 / -0.228 |
| fast | 0.285 / -0.119 | 0.272 / -0.086 | 0.274 / -0.087 | 0.272 / -0.086 | 0.272 / -0.086 |

H3 fails for every variant. `pool` adds 0.011 on slow goods and 0.005 on mid goods. `pool_liquid` adds 0.009 on mid
goods. `pool_busy` adds 0.002 on busy goods. On the real patterns alone, `pool` lowers the per-good error in every
tier (held: slow 0.191 → 0.182, mid 0.215 → 0.208, busy 0.215 → 0.207, fast 0.127 → 0.118). It pushes their log
bias further negative, though (fast +0.006 → -0.022). The negative per-good means are the log(1 + x) of goods that
lost their few sales, not a level bias. The tier totals show the level.

### Tier totals, held out (mean |error| / mean error)

| tier | flat | pool | pool_tier |
|---|---|---|---|
| slow | 0.080 / -0.031 | 0.069 / +0.004 | 0.070 / -0.013 |
| mid | 0.064 / -0.026 | 0.045 / +0.008 | 0.041 / -0.007 |
| busy | 0.087 / -0.033 | 0.033 / +0.001 | 0.033 / -0.009 |
| fast | 0.090 / -0.039 | 0.037 / -0.005 | 0.038 / -0.004 |

Verdicts (held out): every variant passes H1, H2, H4 and H5, and fails H3. Candidate `pool`: **fail**.

## Limits

- Six complete days, all calm (red team F18). The raid week's real gaps fell on busier days. The profile's shape (a
  quiet early morning) is the same on all 42 house-days (the 11 night hours hold 41% of sales, 90th percentile 45%),
  but a raid night may differ.
- The counts are `sold_lo` from the buyer's-order rule of Dec 1 for the Dec days and the older rule for Nov 28-29.
  The profile was learned across both rules. The shape held on the held-out Dec days.
- Sales across a dropped run within 6 hours are the sum of hourly counts, an upper bound. A real diff over 5 hours
  misses goods listed and sold inside the gap. That is a separate bias, and a long gap would make it low, not high.

## Open

- If a house-level sales signal is built, use the factor and a profile refreshed from the window itself.
- If the night watch fails again, test a per-good estimate that borrows the same good's other days (shrinkage). That
  is what a single good's noise would need. A per-house factor cannot do it.
