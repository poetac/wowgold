# What the collection gaps do to the daily rows, the forecast scores and the valid-day rule (Dec 14, 2026)

Script: `research/studies/collection_gaps.py` (derived tables only; about 3 minutes for the seven houses).
Findings for the owner: `2026-12-14-collection-gaps-external.yaml` (no patch: the valid-day rule lives in the cards
and in `research/predictions/factory.yaml`, not in `config/`).

The question: collection runs only while the Mac is awake, so some market days miss hours. On house 114, Dec 8 had 11
snapshots, Dec 7 had 15, and Dec 9 and Dec 13 had 17 hours. How far off are the daily values of such a day? Is the
error a bias, given that the missed hours are mostly the quiet Phoenix night? What does it do to the forecast scores?
And is the cards' valid-day rule (`hours_min` 18, `item_obs_min` 12; the factory uses 12 / 8) set right?

## The answer in plain words

1. **A gappy day's prices are close to the full day's.** The 13 real gap patterns of house 114 (Nov 30 to Dec 13)
   were laid onto complete days. The day's `min_med` then moved by 3.2% on average (90th percentile 7.2%). The
   day-to-day change of the same goods between two full days is 25% on average (median 9.5%, 90th percentile 69%).
   So a gap adds about an eighth of a single day's mean change, or a third of its median change (the mean
   is pulled up by the few goods that jump; red team F12). At 15-17 hours the average error is 4.8%;
   at 12-14 hours it is 6.3%; at 9-11 hours it is 8.1%. It grows smoothly, with no cliff at 18 hours.
2. **There is almost no bias.** `min_med` reads +0.4% high on the real patterns, and +1.5% on the worst one (Dec 8,
   13 hours missed). `mkt_avg` reads -0.1%. Most missed hours sit at the two ends of the market day (10 pm-2 am and
   3-9 am Phoenix), and lows there are only slightly lower than the day's. Part of that is the within-day drift of
   these weeks (prices fell through the day), not a night effect. The exception is `min_low`, the day's single lowest
   price: losing hours can only raise it, so it reads +2.3% high (+7 to +10% with 9-12 night hours missed).
3. **Sales are where gaps really matter.** A gap longer than 6 hours loses its sales, because the collector cannot
   diff across it. The day's rate (sales over `hours_covered` x 24) then stands for the hours that were seen. Losing
   11-14 night hours made the house's total sales rate read 9-14% high, since the night is quiet. On the real Dec 13
   pattern it read +12%. One good's daily sales rate moves 20% on average at 15-17 hours and 33% at 12-14 hours.
   Five missed snapshots in a row already lose the hours: the gap is 6.0x hours, just over the 6-hour limit.
4. **The valid-day rule `hours_min` 18 is too strict. `item_obs_min` 12 is a hidden second hours rule.** On the
   record, 18 drops 4 of the 16 API market days on every house (Dec 7, 8, 9, 13; all seven houses share one
   collector), and 12 drops only Dec 8. Dropping a day costs a card more than keeping it. In a 3-day window with one
   gappy day, keeping that day moved the window's median by 0.9% on average. Dropping it moved the median by 15%
   (12% on the consecutive Dec 3-5 window). In a 5-day window the figures are 0.5% against 8%. `item_obs_min` 12
   drops every item on a day with fewer than 12 snapshots. On 12-17-hour days it also drops 7-13% of the goods that
   would have qualified on the full day. The factory's 12 / 8 is the better setting. Below 12 hours (Dec 8) the
   prices are still usable (8% average error), but such days are rare.
5. **Forecast scores barely notice.** 99.6% of the +1d scores of December found a snapshot within 3 hours of the
   target. Across a gap the scorer now bridges the two sides (since Dec 14). Across 7-12-hour gaps the bridge is off
   by a median of 2.0-4.0%, with no bias (-1% to +0.1%). The old fallback, the day's `mkt_avg`, was off by 4% and
   biased +3.5 to +4%. Both are small against the +1d forecast's own median error of 13.6%. The +3d set's 18% daily
   fallbacks (the Dec 5/6 targets) are the forecast-calibration study's subject, and the bridge has fixed them.
6. **The most robust column is `mkt_avg` for an unbiased level, and `min_med` for a typical error of zero.** With a
   real gap, half of all goods keep exactly the same `min_med` (lows are sticky), and its bias is +0.4%. `mkt_avg`
   has no bias, but almost every good moves a little (median 0.9%). The two tie on the 90th percentile (7.2%).
   `mkt_last` is robust unless the day's last hours are missing. The quantities (`qty_avg`, `d25_avg`, 5% average
   error, -1.2% bias) and sales are the least robust. Avoid `min_low` on gappy days.
7. **The cheapest fix: never leave a gap longer than 5 snapshots. Do not adjust the prices.**
   - A gap-aware price adjustment was tested: an hour-of-day profile per house, depth class and Phoenix hour,
     learned leave-one-day-out. It made `min_med` worse (average error 3.2% to 3.8%). It is not worth adding.
   - What helps is covering the night. One collection in the middle of a 10-hour night is enough to keep its sales
     measured: the house sales total moved from +14% to -4% when two ticks fell inside 14 missed hours, and a
     good's sales error fell from 53% to 20%. The night watch (`watch.yml`) and the outside tick (docs/ALWAYS-ON.md)
     do exactly that. For prices, which hours are missed matters little: each single hour costs about 1% average
     error on `min_med`.
   - For cards: new cards should use `hours_min` 12 and `item_obs_min` 8, as the factory does. The frozen cards are
     not touched.

No code was changed. The adjustment failed, and the rule's numbers belong to the cards, which are not edited after
they are frozen. Sales-per-day consumers already read `hours_covered`. A correction of the night bias in the sales
rate would need an hourly sales profile, which `learn/intraday/` holds. With the night watch in place, that is not
worth its complexity yet (listed under "Open" below).

## Method

**Reference days.** These are the market days on which all seven Normal houses have 23 or 24 snapshots in the release
archives (`h<house>_<day>.csv.gz`, every item): Nov 28, Nov 29, Dec 3, Dec 4, Dec 5 and Dec 11. That makes 42
house-days, with 6,000-7,300 goods per house-day listed in 12 or more snapshots. The full day is the truth.
The daily values are recomputed from item x snapshot matrices. On a full day they equal `store.daily_from_archive`
exactly: every column matches for every item, and hours_covered matches too.

**Masks** (UTC hours whose snapshots are dropped):

| kind | what |
|---|---|
| real | the missing UTC hours of house 114 on each market day from Nov 30 to Dec 13 (13 patterns; Dec 3 and Dec 11 are both just {12}) |
| night | a block of 1-14 hours from 22:00 Phoenix (05:00 UTC) |
| day | the same block from 12:00 Phoenix (19:00 UTC), as a control |
| split | the night block of 10 and of 14 hours with one or two snapshots kept inside it |
| single | each UTC hour alone |

Sales across a dropped run work as in the collector. Within 6 hours, the next kept snapshot gets the run's hourly
sales summed: an upper bound, because a real diff over a long gap misses goods listed and sold inside it. Beyond 6
hours the sales are unknown. Coverage is computed as `predictions.coverage` computes it: min(snapshots,
hours_covered, 24).

**Errors** are log(knocked / full) per good for prices, log((1 + knocked) / (1 + full)) for quantities and the
sales rate. "Average" is the mean absolute log error, about a percentage. "Bias" is the mean signed error. The goods
counted are those listed in 12 or more of the full day's snapshots.

## Tables

### Every daily column, the 13 real patterns on 42 house-days (3.05 million good-days)

| column | average abs | 90th pct | bias | share off by >5% |
|---|---|---|---|---|
| min_med | 0.032 | 0.072 | +0.004 | 12.5% |
| min_low | 0.023 | 0.006 | +0.023 | 6.8% |
| mkt_avg | 0.030 | 0.072 | -0.001 | 15.1% |
| mkt_last | 0.029 | 0.034 | -0.001 | 8.6% |
| p50_avg | 0.033 | 0.079 | -0.002 | 17.1% |
| qty_avg | 0.051 | 0.154 | -0.012 | 32.6% |
| d25_avg | 0.056 | 0.182 | -0.012 | 34.4% |
| sales rate | 0.073 | 0.193 | -0.013 | 30.4% |

For scale, the day-to-day change between two consecutive full days of the same good and house (119k pairs):
`min_med` averages 0.248 (median 0.095, 90th percentile 0.688), and `mkt_avg` 0.259.

### min_med by real pattern (applied to the complete days)

| pattern of | hours missed | coverage | average abs | 90th pct | bias | >5% |
|---|---|---|---|---|---|---|
| Nov 30 | 2 | 21 | 0.021 | 0.039 | +0.005 | 8.7% |
| Dec 1 | 6 | 18 | 0.051 | 0.132 | -0.002 | 19.2% |
| Dec 2 | 3 | 20 | 0.030 | 0.066 | +0.006 | 12.0% |
| Dec 6 | 3 | 20 | 0.025 | 0.051 | +0.005 | 10.2% |
| Dec 7 | 9 | 14 | 0.040 | 0.096 | +0.009 | 15.3% |
| Dec 8 | 13 | 11 | 0.055 | 0.146 | +0.015 | 19.6% |
| Dec 9 | 7 | 17 | 0.032 | 0.072 | +0.008 | 12.5% |
| Dec 10 | 3 | 21 | 0.026 | 0.054 | -0.000 | 10.5% |
| Dec 12 | 4 | 19 | 0.039 | 0.095 | +0.008 | 14.9% |
| Dec 13 | 5 | 17 | 0.051 | 0.132 | -0.002 | 19.4% |

A single missing hour (Dec 3, 5, 11) costs 1%. The Dec 1 and Dec 13 patterns cost more than their hour counts
suggest, because they miss 3-9 am Phoenix, the start of the market day.

### By coverage (real, night and day masks pooled)

| coverage (h) | min_med avg / p90 / bias | mkt_avg avg / p90 / bias | sales rate avg / bias | goods falling under 12 obs |
|---|---|---|---|---|
| 21-24 | 0.018 / 0.031 / +0.001 | 0.014 / 0.032 / 0.000 | 0.013 / -0.003 | 0.7% |
| 18-20 | 0.040 / 0.095 / +0.003 | 0.032 / 0.076 / 0.000 | 0.055 / -0.015 | 3.4% |
| 15-17 | 0.048 / 0.121 / +0.005 | 0.043 / 0.104 / -0.002 | 0.198 / -0.059 | 6.8% |
| 12-14 | 0.063 / 0.174 / +0.009 | 0.056 / 0.139 / -0.002 | 0.329 / -0.128 | 12.8% |
| 9-11 | 0.081 / 0.223 / +0.013 | 0.078 / 0.199 / -0.004 | 0.464 / -0.205 | 100% |

(The sales rate's negative mean is mostly goods with a few sales a day losing them in the gap. The house total,
below, is the honest bias.)

### Price tier and depth (real patterns, min_med: average abs / bias)

| tier | | depth | |
|---|---|---|---|
| under 1s | 0.041 / +0.009 | thin (<5 listed) | 0.038 / +0.000 |
| 1s-1g | 0.030 / +0.005 | mid (5-50) | 0.028 / +0.005 |
| 1g-10g | 0.034 / +0.003 | deep (>50) | 0.035 / +0.008 |
| 10g and up | 0.036 / -0.003 | | |

No tier or depth stands out. The cheapest goods are a little noisier, and the deep goods carry most of the small
upward bias.

### Night against day blocks (min_med average / bias; house sales total)

| hours missed | night min_med | day min_med | night sales total | day sales total |
|---|---|---|---|---|
| 2 | 0.021 / +0.004 | 0.019 / -0.003 | 0 | 0 |
| 4 | 0.040 / +0.008 | 0.036 / -0.007 | 0 | 0 |
| 6 | 0.046 / +0.011 | 0.051 / -0.006 | -0.04 | -0.03 |
| 9 | 0.039 / +0.011 | 0.077 / +0.005 | -0.03 | -0.10 |
| 12 | 0.051 / +0.010 | 0.106 / +0.013 | +0.12 | -0.21 |
| 14 | 0.066 / +0.009 | 0.126 / +0.019 | +0.14 | -0.24 |

Missing night hours costs prices less than missing the same number of day hours, because the night book moves
less. In sales the two run in opposite directions: a lost night makes the rate read high, and a lost afternoon makes
it read low. The day's lows profile (log min against the day's median, mean over goods) reads deep goods +3.1%
from 9 am to 9 pm and +1.2% from 10 pm to 8 am. Mid-depth goods read +1.3% and +0.0%, and thin goods show no
difference. The profile jumps at 3 am Phoenix, where the market day turns over. That shows part of it is the
within-day drift, not a night market. For the detrended daily cycle by good (the kit's 6-10 pm premium, leather
cheapest at night) see 2026-12-14-buy-timing.md.

### Covering the night (the cheapest fix)

| 10 h or 14 h from 10 pm Phoenix | coverage | min_med avg | sales rate avg / bias | house sales total |
|---|---|---|---|---|
| 10 h missed in one block | 14 | 0.038 | 0.228 / -0.071 | -0.033 |
| the same with one tick at 3 am | 14 | 0.036 | 0.197 / -0.068 | -0.038 |
| 14 h missed in one block | 9 | 0.062 | 0.529 / -0.195 | +0.138 |
| the same with two ticks | 10 | 0.054 | 0.197 / -0.068 | -0.038 |

### Cards: a window's median with a gappy day kept or dropped (min_med, against the all-full window)

| window | kept: avg / p90 / bias | dropped: avg / p90 / bias |
|---|---|---|
| 3 days, 1 gappy | 0.009 / 0.004 / +0.001 | 0.153 / 0.380 / +0.068 |
| 3 consecutive days (Dec 3-5), 1 gappy | 0.008 / 0.002 / +0.001 | 0.118 / 0.296 / +0.049 |
| 5 days, 1 gappy | 0.005 / 0.000 / +0.000 | 0.080 / 0.207 / +0.022 |
| 5 days, 2 gappy | 0.010 / 0.013 / +0.001 | 0.091 / 0.274 / +0.009 |

The gappy day is one of the 13 real patterns, drawn at random. Windows are drawn from the six reference days of
each house; most of them are not consecutive, which makes the "dropped" column larger than in a real window, and
the consecutive row is the fair one.

### item_obs_min: min_med error by the good's snapshots on the gappy day (every good listed, real and night masks)

| snapshots listed | average abs | 90th pct | bias |
|---|---|---|---|
| 1-3 | 0.110 | 0.314 | -0.041 |
| 4-7 | 0.074 | 0.191 | -0.009 |
| 8-11 | 0.056 | 0.146 | +0.013 |
| 12-15 | 0.039 | 0.098 | +0.011 |
| 16-24 | 0.037 | 0.095 | +0.003 |

From 8 snapshots up the error is close to that of a well-listed good. Below 8 it climbs, so 8 is the sensible floor.

### Forecast scores (house 114, gaps centred on a target, goods listed 20+ times)

| gap | actual from | median abs | 90th pct | bias |
|---|---|---|---|---|
| 2 h | window (a snapshot within 3 h) | 0.002 | 0.097 | +0.006 |
| 4 h | window | 0.010 | 0.164 | +0.015 |
| 7 h | bridge | 0.020 | 0.221 | +0.001 |
| 9 h | bridge | 0.027 | 0.266 | -0.002 |
| 12 h | bridge | 0.040 | 0.337 | -0.011 |
| 7-12 h | the day's mkt_avg (the fallback before Dec 14) | 0.037-0.041 | 0.27-0.29 | +0.035 to +0.040 |

The live log of December (`learn/scores`): +1d median absolute error 0.136 (12,347 scores, 0.4% from the daily
fallback, 0.02% bridged); +3d 0.173 (17.9% daily: the Dec 5/6 targets); +7d 0.219; +14d 0.270.

### Single hours and the adjustment

Each UTC hour dropped alone costs `min_med` 0.7-1.1% on average. The bias runs from +0.2% for 10 pm-2 am Phoenix
(the end of the market day) to -0.2% for the afternoon. The hour-profile adjustment (leave-one-day-out, house x
depth x Phoenix hour) gave, on the real patterns: average 0.032 raw against 0.038 adjusted, 90th percentile 0.072
against 0.071, and bias +0.004 against +0.006. It is worse for deep and mid goods and level for thin ones. Rejected.

## Limits

- Six reference days, three of them in the raid run-up or reset week (Dec 3-5, Dec 11). The gap error is measured
  on days like these. A day with a big intraday move (a hotfix at 3 am) would cost more when its hours are missed.
- The sales of a dropped run within 6 hours are an upper bound (the sum of hourly counts).
- One collector serves all seven houses, so every house has the same gaps. Cross-house pooling does not cancel
  them.
- Only house 114 was used for the forecast-score bridge test (it is the scored house).

## Open

- A night-aware sales rate: scale the measured hours by `learn/intraday/`'s hourly share of sales instead of the
  flat x 24. This would be worth it only if the night watch and the outside tick fail to keep gaps under 6 hours.
- The 6-hour sales limit (`gap_h` over 6 is not diffed) is met by five missed snapshots in a row (6.0x h). A limit
  of 6.5 h would keep that case. It is a collector change, and a separate question (do diffs over 6 hours still
  count well?) that this study did not test.
