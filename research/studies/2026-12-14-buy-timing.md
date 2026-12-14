# When to buy the raid kit and the enchanting materials, and when to list (Dec 14, 2026)

Script: `research/studies/buy_timing.py` (prints derived tables only). Question (owner, Dec 14, "more and deeper and
better"): at which weekday and hour (Phoenix time) is each good he buys cheapest, and when should he list the herbs,
leather and fish he sells? A cycle counts only if it is learned on one part of the record and then predicts another
part better than a flat profile.

## The answer in plain words

1. **Do not buy Major Mana Potions in the evening.** From 6 to 10 pm Phoenix the lowest Major Mana Potion listing
   was **+6.8%** (90% range +3.5 to +10.5) above the rest of the same day, on all 7 houses and in every reset week.
   On the held-out half (Dec 6-14) it was +12.0% (+5.9 to +17.8). Before the raid opening it was a smaller +3.7%
   (+0.7 to +6.9). Greater Mageblood Elixir shows the same pattern, smaller: +2.9% (+0.8 to +4.9), 6 of 7 houses,
   and +2.2% before the raid opening. Since the raids opened, the evening premium has also shown on Lesser Mana Oil
   (+13.8% on the test half), Greater Fire Protection Potion (+7.4%, 7 of 7 houses), Elixir of the Sages (+10.0%)
   and Greater Cleric's Elixir (+7.2%). **The callout: buy the kit at any hour from about 1 am to 5 pm Phoenix, not
   from 6 to 10 pm.** The raiders on US servers shop then, just before their raids. That is when the kit sells
   fastest (the kit's sales peak from 4 to 7 pm, 8.2% of a day's sales in the 6 pm hour) and when the cheap
   listings run out.
2. **Within the cheap part of the day, the exact hour does not matter.** Learning a good's single cheapest 3-hour
   window on the first half and buying there on the second half saved only about 0.3% against a random hour (the
   median over the kit). The kit's floor is flat to within about 1% from 1 am to 5 pm. The rule that survives is
   "not 6-10 pm", not "at 4 am".
3. **Dark Rune and Sage's Tea have no hour effect** (evening +0.5% and +0.9%, both ranges well across zero). Buy
   them whenever.
4. **Enchanting materials: hardly any edge.** Large Brilliant Shard is +2.5% dearer from 6 to 10 pm (+1.1 to +3.9,
   6 of 7 houses, +2.8% before the raid opening). For Nexus Crystal the figure is +1.5% and for Greater Eternal
   Essence +1.0%. Illusion Dust is +6% since the raid opening but not before it. Each good's own "best hour" did
   not hold out: 2 of 6 top-tier goods and 10 of 18 lower-tier goods held, which is chance. So the same rule
   applies with less force: avoid the evening, ignore the clock otherwise.
5. **Day of the week cannot be measured yet.** Only 10 days have a centred weekly trend (Dec 1-10). Each weekday
   appears once or twice, and the raid opening (Wed Dec 9: kit +18%, herbs +22% against the week) swamps
   everything. The one clean week fits the neutral prior in sign (kit +3.3% and +4.3% on the two Tuesdays, -2.3%
   Saturday, -5.4% Sunday, -3.2% Monday). That is one week, so `weekly_cycle` is not changed and no proposal is
   written. That prior is also read by no code (below).
6. **Selling: the cycle is real for fish and leather.**
   - **Leather** was cheapest from 10 pm to 2 am and dearest from 9 am to 1 pm. Every one of 9 leathers kept its
     learned cheap and dear windows on the held-out half (sign test p = 0.002; 8 of 9 on the strictest test, p =
     0.02), with 75% of the learned swing kept: −7.2% cheap window against dear window.
   - **Fish** swings the most: the floor is 13.5% apart from noon to 8 pm, and the houses agree (r = 0.75).
     Learned on one half, 9 am-1 pm against 6-10 pm read −8.2% on the other half (range −12.0 to −4.1).
   - So list fish and leather **in the morning to early afternoon**, and do not undercut the evening's low floor.
     If he can only post in the evening, he should price at the day's usual level, not the 6-10 pm lowest.
   - **Herbs**: the evening (6-10 pm) was at or above the day in every week (+1.4, +0.6, +6.9). Herb sales peak
     from 4 to 7 pm, and the plan's "list between 4 and 8 pm" fits. The per-good herb profiles did not hold out
     (6 of 12), so this is weak.
   - Caveat: the posting simulation of P2 (research/AGENDA.md, Dec 12) found that the posting hour did not change
     the realized value per unit sold. Those posts were made at a normal price, not at the hour's floor. What this
     study shows is where the floor stands at the moment he would undercut it.

**In gold (assumptions):**

| Kit | Weekly cost | Saved by buying outside 6-10 pm |
|---|---|---|
| Two raid nights from `config/shopping.yaml` (8 Major Mana, 4 Mageblood, 4 Dark Rune, 4 Sage's Tea, 2 Lesser Mana Oil) | 27g 82s at house 114's floor of the last 72 hours | about **1g 18s** a week at the all-days effects; 1g 94s on the raid-era test half; 68s before the raid opening |
| The request's example (10 Major Mana, 6 Mageblood, 10 Dark Rune) | 42g 14s | 1g 52s (range 88s to 2g 41s) |

Over the 5 raid weeks to mid-February, that is about 5-10 gold for one habit: buy before 5 pm.

## Held-out results in numbers

Hour profiles are residuals against a centred 24-hour mean. "Temporal" learns on Nov 28-Dec 5 and tests on Dec
6-14. "Crossed" learns on 4 houses' first half and tests on the other 3 houses' second half (all 35 splits). Ranges
are 90%, resampling whole Phoenix days.

**A. The group profile, hour by hour** (skill = 1 - SSE(profile)/SSE(flat)). This test's bar was set before any
reading: skill above 0 on the temporal and the crossed test, and the temporal range for H-H' below 0.

| group | temporal skill | test H−H′ (learned cheapest hour − dearest) | crossed skill (median, >0) | crossed H−H′ <0 | bar |
|---|---|---|---|---|---|
| raid kit | +0.002 [−0.001, +0.007] | −2.4% [−4.6, −0.2] | −0.002 (13/35) | 30/35 | not met |
| enchanting top | +0.003 | +0.2% [−1.6, +2.1] | +0.000 (18/35) | 17/35 | not met |
| enchanting lower | +0.001 | −1.9% [−7.7, +2.2] | −0.001 (15/35) | 22/35 | not met |
| herb | −0.006 | −6.4% [−10.5, −1.8] | −0.009 (3/35) | 25/35 | not met |
| leather | +0.002 | −2.3% [−6.6, +3.6] | −0.000 (17/35) | 25/35 | not met |
| fish | +0.002 | −4.5% [−9.6, −0.0] | +0.001 (19/35) | 35/35 | not met (range touches 0) |

No group passes. The skill is near zero everywhere because an hour's floor is mostly noise. A single hour is too
fine a target: the hour-by-hour profile does not predict the next week's hour-by-hour floor.

**B. Each good's own cheapest and dearest 3-hour window** (learned, then read on the test):

| group | goods held (temporal) | sign p | held (crossed) | p | median test lo−hi | of the learned swing kept |
|---|---|---|---|---|---|---|
| raid kit | 10/13 | 0.046 | 8/13 | 0.29 | −1.0% | 19% |
| enchanting top | 2/6 | 0.89 | 1/6 | 0.98 | +0.5% | none |
| enchanting lower | 10/18 | 0.41 | 8/18 | 0.76 | −0.9% | 13% |
| herb | 6/12 | 0.61 | 9/12 | 0.07 | −0.6% | 9% |
| **leather** | **9/9** | **0.002** | **8/9** | **0.02** | **−7.2%** | **75%** |
| fish | 8/11 | 0.11 | 8/11 | 0.11 | −8.5% | 37% |

**C. Six blocks of the day** (2-5 am, 5-9 am, 9 am-1 pm, 1-6 pm, 6-10 pm, 10 pm-2 am). Each block is the mean
residual minus its house-day's mean; the cheapest and dearest blocks are learned on the first half and read on the
second:

| group | learned cheap / dear | test cheap − dear | 6-10 pm by week (W0 / W1 / W2) |
|---|---|---|---|
| raid kit | 5-9 am / 6-10 pm | −2.9% [−6.2, +0.1] | +3.0 / +0.4 / +3.7 |
| enchanting top | 2-5 am / 6-10 pm | −3.3% [−5.9, −1.6] | +0.3 / +0.5 / +2.4 |
| enchanting lower | 9 am-1 pm / 1-6 pm | −3.9% [−13.3, +1.4] | +1.2 / −0.5 / −0.1 |
| herb | 2-5 am / 1-6 pm | **+2.6%** [+1.1, +4.1] (reversed) | +1.4 / +0.6 / +6.9 |
| leather | 10 pm-2 am / 9 am-1 pm | −3.9% [−6.7, −1.6] | −2.5 / −1.3 / −1.3 |
| fish | 6-10 pm / 9 am-1 pm | −8.2% [−12.0, −4.1] | −8.4 / −5.4 / −4.0 |

**D. The evening rule for each good he buys**: 6-10 pm minus the rest of the same house-day. The block was chosen
as the raid kit's dearest on the learning half, so the "test" column is the clean one.

| good | all days | W0 | W1 | W2 | test (Dec 6-14) | before the raid opening | mkt column | houses dearer |
|---|---|---|---|---|---|---|---|---|
| **Major Mana Potion** | **+6.8% [+3.5, +10.5]** | +6.0 | +2.2 | +13.8 | +12.0 [+5.9, +17.8] | +3.7 [+0.7, +6.9] | +7.2 | 7/7 |
| **Greater Mageblood Elixir** | **+2.9% [+0.8, +4.9]** | +3.0 | +2.1 | +4.3 | +4.6 [−0.9, +8.5] | +2.2 [+0.8, +3.7] | +2.9 | 6/7 |
| Lesser Mana Oil | +7.0% [+2.4, +11.5] | +8.8 | −0.0 | +16.6 | +13.8 [+8.1, +19.6] | +3.0 [−1.5, +7.4] | +6.9 | 4/7 |
| Greater Fire Protection Potion | +3.1% [+0.7, +5.7] | +2.2 | −0.1 | +7.7 | +7.4 [+5.2, +11.1] | +1.0 [−1.7, +4.0] | +3.1 | 7/7 |
| Elixir of the Sages | +3.9% [−0.2, +8.3] | −1.5 | +0.3 | +13.1 | +10.0 [+3.8, +14.6] | −0.3 | +4.3 | 4/7 |
| Greater Cleric's Elixir | +3.0% [+0.3, +6.3] | −0.2 | +2.1 | +6.3 | +7.2 [+1.6, +12.9] | +1.4 | +3.0 | 4/7 |
| Flask of Distilled Wisdom | +0.9% [−1.2, +3.1] | −0.4 | −0.3 | +2.9 | +3.3 [−1.7, +7.1] | −0.3 | +1.0 | 4/7 |
| Dark Rune | +0.5% [−3.3, +4.7] | +1.9 | −0.6 | +1.4 | −0.3 | +0.2 | +0.6 | 3/7 |
| Sage's Tea | +0.9% [−1.3, +3.3] | +0.6 | +0.3 | +1.9 | +0.2 | +0.4 | +0.8 | 4/7 |
| Major Mender's Potion | −1.4% [−3.8, +1.6] | −2.8 | −1.4 | −0.3 | −2.3 | −1.8 | −2.3 | 1/7 |
| Large Brilliant Shard | +2.5% [+1.1, +3.9] | +1.3 | +3.5 | +1.9 | +1.9 [−0.4, +4.2] | +2.8 [+1.0, +4.4] | +2.6 | 6/7 |
| Nexus Crystal | +1.5% [+0.2, +2.9] | +2.7 | +0.4 | +2.4 | +2.4 | +1.1 | +1.4 | 6/7 |
| Greater Eternal Essence | +1.0% [+0.4, +1.7] | +2.9 | −0.1 | +1.3 | +1.2 | +0.9 | +1.0 | 6/7 |
| Illusion Dust | +1.2% [−2.1, +4.7] | −2.0 | −2.4 | +9.1 | +6.0 | −2.2 | +1.3 | 5/7 |

The `mkt` column (the mean of the cheapest 15% of units, roughly what an 8-unit buy pays) agrees with `min` on every
good. The premium is not confined to the single cheapest listing.

## Hour of day: the group profiles

The floor (`min`) relative to a centred 24-hour mean, in percent, by Phoenix hour (12a, 1a, ...), with each house
weighted equally. Null95 is what shuffling the hours within each house-good-day gives at the 95th percentile.

| group | cheapest | dearest | amplitude | null95 | houses agree (r) |
|---|---|---|---|---|---|
| raid kit (13 goods) | 3 am −1.3% | 9 pm +2.1% | 3.5% | 3.2% | 0.44 |
| enchanting top (6) | 2 am −1.3% | 5 pm +1.3% | 2.7% | 2.7% | 0.50 |
| enchanting lower (18) | 9 pm −1.2% | 5 pm +2.3% | 3.5% | 2.8% | 0.26 |
| herb (12) | 3 am −1.7% | 6 pm +3.8% | 5.6% | 3.6% | 0.46 |
| leather (9) | 10 pm −3.4% | 10 am +3.2% | 6.9% | 4.6% | 0.62 |
| fish (11) | 8 pm −7.0% | noon +5.5% | 13.5% | 7.0% | 0.75 |

Raid kit, hour by hour (12 am to 11 pm): +0.7 −1.0 −0.8 −1.3 −0.3 −0.6 −0.7 −0.6 −0.0 −0.2 −0.3 −0.4 −0.4 −0.7 −1.0
−1.1 −1.1 +0.0 **+1.7 +1.5 +1.7 +2.1** +0.8 +2.0. It is flat until 5 pm, then rises in the evening.

Fish: about +3 to +5 from 4 am to 1 pm, falling to **−4.5 to −7.2 from 6 to 10 pm**. Leather: +1 to +3 from 3 am to
1 pm, −1 to −3.5 from 5 pm to 1 am.

Week by week (reset weeks: W0 Nov 28-Dec 1, W1 Dec 1-8, W2 Dec 8-14 with the raid opening Wed Dec 9, 4 pm Phoenix),
as the correlation between weeks' hour profiles: fish +0.67, +0.81, +0.71; leather +0.65, +0.64, +0.62; raid kit
+0.40, +0.68, +0.17; enchanting top +0.32, +0.47, +0.37; herbs +0.49, +0.35, −0.09; enchanting lower 0.15-0.23.
In the raid week the kit's dearest hour moved to 6 pm and its swing doubled (3.5% to 6.9%). The evening premium
is a raid-era effect that was already present, smaller, before the raids.

**When buyers buy and sellers post** (the share of a day's counted sales `sold_lo` per measured hour, from market
day Dec 1, the new count; a flat day is 4.2% an hour):

| group | sales peak | quietest | new listings |
|---|---|---|---|
| raid kit | 4-7 pm (6.4-8.2%) | 7 am (2.1%) | flat 4-5.7% from 8 am to midnight |
| enchanting top | 5 pm (6.5%) | 5-6 am (2.1%) | rising into the evening |
| herb | 4-7 pm (6.1-7.7%) | 5 am (2.1%) | highest 6-9 pm (5.5-5.8%) |
| leather | 10 am (5.4%), flat otherwise | 4 am (2.5%) | highest 7-10 pm |
| fish | 7-10 pm (5.0-5.9%) | 3 am (2.8%) | highest 6-8 pm (5.3-5.9%) |

Fish and leather get their cheapest floor in the evening because the new listings arrive then (gatherers log off and
post). The kit gets its dearest floor in the evening because buyers clear the cheap listings before raids.

## Day of the week

Each day's value is its mean deseasonalised floor, taken against the centred 7-day mean (5 of 7 days needed).
Residual days are Dec 1-10 only, because a day needs three days on each side. Kit, by day: Tue 1 +3.3, Wed 2 +1.8,
Thu 3 −0.9, Fri 4 −1.6, Sat 5 −2.3, Sun 6 −5.4, Mon 7 −3.2, Tue 8 +4.3, **Wed 9 +18.1, Thu 10 +13.3** (the raid
opening). Herbs, enchanting materials and fish show the same Dec 9-10 jump (+13% to +22%). Leather does not move.
The weekday held-out test (learn Dec 1-6, test Dec 7-10) can only compare Tue/Wed/Thu, and its test days hold the
raid opening, so it measures that event and says nothing about a cycle (its skills, −0.21 to +0.30, are printed
and not read). The Auctionator scans of house 114 (14 full scans, Nov 8-27, taken at whatever hour he played)
place 0 to 2 scans on each weekday, and their weekday rows swing ±10-40%. That is noise, so no check is possible
there either.

**`config/priors.yaml: weekly_cycle` stays as it is.** Its note says it is learned from data once there are 14+ days
of data. We have 10 residual days, and three of them are the raid opening. The one clean week agrees with its signs
for raid consumables (Tuesday up, weekend down), but that is a single week. Method finding: **no code reads
`weekly_cycle`** (`grep -rn weekly_cycle src tests` finds nothing; `forecast.Priors` reads `event_types` and
`lifecycle_drift_per_week`). Changing its numbers today would change no forecast. Wiring it in would be a code
change for the owner to decide on.

## Method

- **Data**: the hourly rows of the seven Normal houses (111, 113, 114, 116, 117, 120, 124) from the data branch,
  plus the release archives `archive-2026-11/12` (every item, every house, market days Nov 27-Dec 12). Without the
  archives, houses 111/113/116/120/124 start Dec 2. The two sources are merged (one row per house, good and UTC
  hour). The data runs Nov 28 03:00 to Dec 14 07:00 UTC: 389 hours in the span, and 326-331 hours collected per
  house.
- **Goods**: 15 kit lines (Demonic Rune and Brilliant Mana Oil were never listed, so 13 have data), 6 top
  enchanting materials, 18 lower tiers, and the 12 herbs, 9 leathers and 11 fish of `hold_sell.GOODS`. Names are
  resolved through `static/items.jsonl`, taking the lowest id where two items share a name.
- **Floor**: `min` (the lowest unit buyout, the hourly value behind `min_med`) is the measure, and `mkt` (the mean
  of the cheapest 15% of units) is the check. Both are taken in logs, one value per house, good and hour.
- **Detrending**: hour-of-day residuals are taken against a centred 2×24 moving mean. The window is exactly one
  period, so it removes a straight-line drift exactly and carries no daily cycle of its own. It needs 17 of 25
  hours present. Two rounds of backfitting remove the hour profile before the mean is retaken, so hours the Mac
  slept through do not bias it. A first run that needed 21 of 25 hours gave the same groups and signs on fewer
  cells. The check against the task's centred 7-day mean (2×168 hours) is printed as `7day` rows. It is noisier
  (day-level swings stay in it, and the night hours, the thinnest, come from fewer days), and it agrees on the
  kit's evening rise and on fish and leather.
- **Clusters**: each house weighs the same. Every range resamples whole Phoenix days, because the seven houses of
  one day share one evening and one event. House splits are reported beside the temporal splits. A house split
  alone shares its days and so its events; only the temporal and crossed tests count.

## Caveats

- **Coverage**: house 114 has 9-11 snapshots at each Phoenix hour from 1 to 5 am and 13-16 at each daytime hour
  over 16.2 days (the Mac sleeps at night; docs/RUNBOOK.md "Scheduling"). Dec 7, 8 and 9 have 16, 12 and 16 hours.
  Night-hour estimates rest on about 8-10 days a house.
- **Short, eventful record**: 2.5 weeks with the Dec 1, 7-8 and 11 hotfixes and the Dec 9 raid opening inside. The
  kit's evening premium doubled in the raid week. It may shrink once the raid crowd settles, or grow on raid
  nights. The pre-raid +3.7% (Major Mana) is the conservative figure.
- **`min` is the first unit**. For a stack of 8-10, `mkt` is closer, and it agrees here.
- **Selling advice reads the floor, not realized sales.** P2's simulation (posting hour irrelevant per unit sold)
  stands. This study says where the undercut would land.
- **The weekday answer is "not measurable yet."** It can be read again after market day Jan 3 (four clean weeks
  after the raid opening) by re-running the script.

Run: `PYTHONPATH=src python research/studies/buy_timing.py /tmp/ds --archives /tmp/arch [--json out.json]` (a few
minutes; the archives are the `h<house>_<day>.csv.gz` assets of `archive-YYYY-MM`, in a directory outside the
repository).
