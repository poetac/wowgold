# What Forever's first six weeks say about the long run (lifecycle curves, Dec 14, 2026)

Script: `research/studies/lifecycle_curves.py` (`--data <copy of the data branch>`, and `--exevent` for the reading
without the raid days; every number below is printed by it, the two runs take about ten seconds). Derived numbers
only. The 15 frozen cards were read, not touched: this is a note for the record, and no card changes because of it.

## In plain words

**The long run, as far as six weeks can see it, is mostly flat, with one fall and one rise.**

- Forever had a **launch shake-out in its first three weeks** (Nov 4 to about Nov 25): Mooncloth went up about
  fourfold against the house level, the endgame enchanting materials and level-60 raw goods rose 25-30%, and
  pre-raid gear started high and slid. The fitted decay shapes put the end of that phase at about three to five weeks
  after launch (their time constants are 3 to 5 weeks), and it is over now.
- **Since late November most goods have moved in steps, not in drifts.** The raid unlock (Dec 9) and the hotfixes
  (Dec 1, Dec 8, Dec 11) moved prices by 10-35% in a day or two; between those steps prices barely trended. Out of
  sample, **"no change" was the best or tied-best forecaster for 10 of 17 baskets**. No shape (exponential decay to a
  floor, a power law in weeks since launch, a straight-line drift, the last two weeks' slope, or that slope fading)
  beat no change in more than 15 of 34 tests on house 114. A straight-line drift extrapolated from these weeks is the
  worst choice: it beat no change in 10 of 34 tests, and carried a year ahead it gives prices from a thirtieth of today's to
  thousands of times them.
- **Two drifts are real.** Pre-raid BoE gear keeps falling, about 10% a week now and slowing; the best shape puts
  another 35-40% fall ahead of it (log -0.4 to -0.5), most of it by February, and then a floor. Low- and mid-level materials creep up,
  1-3% a week now and levelling off, about 10-15% higher in a year than today against the house level.
- **The general price level of a house (the control) is flat.** It drifted about 6% down from Nov 8-11 to Nov 28 and
  has not moved since, apart from the raid week's three-day bump of 8-14%. There is no inflation to forecast.
- **The analogs mostly fit, with one big difference in timing.** Forever's top band (endgame enchanting, leather,
  Mooncloth and the other cooldown goods, pre-raid gear) fell 16-26% against the house level on nearly every house
  between Nov 28-30 and Dec 11-13. That is the analogs' "the top band falls about 20% once level-60 supply builds".
  But on Forever it came as one step in the raid week, not as a slide, and after the step the curves go flat.
  Pattern 2 holds: low-level materials came back by about 18% from early November. The analogs' scarce-materials
  rise (Black Lotus 1.5x by month 3 in Classic) shows only as the raid run-up. Without those days Black Lotus and the
  scarce_material tag are flat.

**Which cards lean against this.** None of the 15 cards is outside the lifecycle band. Six lean low: they expect a
fall the curves do not support.

- **Mooncloth Q1 and Q3**: the cards' medians are 0.56 and 0.71 (in log) below the lifecycle median. The cards
  expect falls of about 36% and 45% where the curves say flat.
- **Endgame enchanting Q1 and Q3**: 0.29 and 0.51 below.
- **Flask of Distilled Wisdom Q2**: 0.38 below.
- **The disenchanting materials Q2**: 0.26 below.

In each of these the card's median sits at the 17th-32nd percentile of the lifecycle band. Each of them leans on
the fall of the last two weeks, or on a supply story the data has not yet shown as a trend. The "fading slope" shape
agrees with them, but that shape lost to no change out of sample for all four goods.

The other nine cards are consistent. Black Lotus, high herbs, leather, Runecloth and fire protection are near the
lifecycle median. Felcloth, the two raid kits and the spring run-up are consistent once the raid days are left out.
The raid kit Q1, raid kit Q3 and the run-up card read as leaning low only if the December run-up is taken for a
lifecycle rise, which it is not.

**The cards are narrower than six weeks can support.** The lifecycle band puts only 17-54% of its mass inside a
card's own 10-90% band (median 38%; Runecloth 77%), where an 80% band should hold 80%. Within the out-of-sample test
the lifecycle band itself was close to honest: 74% of test days fell inside its 10-90% band, or 79% with the raid days
left out, against the 80% expected. So the coach's cards claim two to three times more certainty than the archive can
back. A card is free to do that on the strength of analogs and mechanics, but it should know that it does.

**For the priors (findings, research/studies/2026-12-14-lifecycle-external.yaml; the owner decides):**
- pre_raid_bis -5% a week forever is too slow now and far too much later. Proposed: -6% a week until week 13, then 0.
- cooldown_product -3% a week is fine near-term, but compounded over a year it gives -75%, outside the band (4th-6th
  percentile at 52 weeks). Proposed: keep -3% until week 13, then 0.
- raid_consumable early -4% a week (to Dec 30) lost to no change in every test. Proposed: 0.

Not touched: scarce_material, lowlevel_mat (consistent), raid_consumable late (pending R20261214-0320-13), collectible
(pending R20261213-1946-10) and endgame_crafting (pending R20261214-0320-15). The evidence on those three pending
findings is in the last section.

## The cards against the lifecycle band

Absolute log change on house 114, base window to target window as each card defines them; "weeks" counts from the
last day seen (Dec 13). Lifecycle q50 and band: the median good (the basket's own curve), without the raid days
(the main reading). "One good" is the band widened by a single good's own wander around its basket, which is what a
card's q10-q90 must hold, since its quantiles apply to every good. "pct" is the percentile of the card's q50 in the
lifecycle band. "In band" is the share of the one-good band that falls inside the card's q10-q90; 80% would mean the
widths agree. Black Lotus is capped at the Black Market's 50g (log 1.39 above its base).

Verdicts were set before the numbers were read: **consistent** unless the card's q50 is below the 33rd percentile and
0.25 or more below the lifecycle median ("leans low"), or above the 67th and 0.25 or more above it ("leans high");
**against** below the 10th or above the 90th percentile.

| card | target | weeks | card q10 / q50 / q90 | lifecycle q50 (q10 to q90) | one good | pct | card minus lifecycle | in band | verdict | with the raid days | shapes (none, damped, expfloor, power) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| black-lotus-y1 | Nov 7-13 | 47 | -0.40 / +0.30 / +1.05 | -0.02 (-2.09 to +1.39) | -2.07 to +1.39 | 58 | +0.32 | 34% | consistent | +0.21, p52, consistent | -0.13, +0.25, +0.07, -0.11 |
| disenchant-q2 | May 3-9 | 21 | -0.55 / -0.10 / +0.35 | +0.16 (-0.35 to +0.67) | -1.22 to +1.52 | 26 | -0.26 | 32% | **leans low** | +0.20, p23, leans low | -0.01, +0.17, +0.27, +0.13 |
| enchanting-endgame-q1 | Feb 15-21 | 10 | -0.70 / -0.25 / +0.10 | +0.04 (-0.35 to +0.46) | -0.69 to +0.79 | 17 | -0.29 | 44% | **leans low** | +0.04, p20, leans low | +0.04, -0.17, +0.16, +0.26 |
| enchanting-endgame-q3 | Sep 6-12 | 39 | -1.10 / -0.45 / +0.15 | +0.06 (-0.65 to +0.76) | -1.39 to +1.49 | 18 | -0.51 | 38% | **leans low** | +0.05, p18, leans low | +0.04, -0.18, +0.16, +0.36 |
| felcloth-q3 | Jul 5-11 | 30 | -0.50 / +0.00 / +0.55 | -0.07 (-2.41 to +2.25) | -2.40 to +2.26 | 52 | +0.07 | 23% | consistent | -0.03, p51, consistent | -0.01, -0.28, +0.01, -0.11 |
| fire-protection-q3 | Aug 16-22 | 36 | -0.55 / +0.05 / +0.85 | -0.12 (-1.32 to +1.06) | -1.33 to +1.05 | 57 | +0.17 | 53% | consistent | -0.18, p61, consistent | +0.06, +0.20, -0.26, -1.28 |
| flask-q2 | Jun 1-7 | 25 | -0.55 / -0.10 / +0.35 | +0.28 (-0.74 to +1.27) | -0.76 to +1.26 | 32 | -0.38 | 39% | **leans low** | +0.56, p22, leans low | -0.10, +0.32, +0.58, +0.39 |
| high-herbs-q1 | Mar 15-21 | 14 | -0.50 / -0.05 / +0.55 | -0.06 (-0.71 to +0.59) | -1.10 to +0.99 | 51 | +0.01 | 48% | consistent | -0.10, p54, consistent | +0.07, +0.07, -0.12, -0.25 |
| leather-q2 | Apr 19-25 | 19 | -0.55 / -0.15 / +0.25 | -0.08 (-0.47 to +0.31) | -1.05 to +0.88 | 40 | -0.07 | 41% | consistent | -0.14, p49, consistent | -0.00, -0.32, -0.02, +0.00 |
| mooncloth-q1 | Mar 1-7 | 12 | -1.10 / -0.45 / +0.00 | +0.11 (-0.88 to +1.12) | -0.88 to +1.11 | 23 | -0.56 | 39% | **leans low** | +0.07, p24, leans low | +0.10, -0.20, +0.31, +1.46 |
| mooncloth-q3 | Sep 6-12 | 39 | -1.40 / -0.60 / +0.05 | +0.11 (-1.42 to +1.69) | -1.44 to +1.67 | 28 | -0.71 | 37% | **leans low** | +0.13, p27, leans low | +0.10, -0.20, +0.31, +2.22 |
| raid-kit-q1 | Mar 1-7 | 12 | -0.45 / -0.10 / +0.25 | +0.04 (-0.85 to +0.95) | -1.39 to +1.45 | 42 | -0.14 | 24% | consistent | +0.46, p23, leans low | -0.01, +0.09, +0.08, +0.07 |
| raid-kit-q3 | Sep 6-12 | 39 | -0.60 / -0.15 / +0.30 | +0.05 (-1.55 to +1.68) | -2.48 to +2.65 | 44 | -0.20 | 17% | consistent | +0.58, p29, leans low | -0.01, +0.10, +0.09, +0.18 |
| raid-runup-q2 | Mar 31-Apr 6 | 16 | -0.35 / +0.10 / +0.55 | +0.04 (-0.99 to +1.07) | -1.19 to +1.28 | 53 | +0.06 | 36% | consistent | +0.52, p31, leans low | -0.14, +0.19, +0.23, -0.00 |
| runecloth-q1 | Mar 1-7 | 12 | -0.45 / -0.10 / +0.25 | -0.05 (-0.39 to +0.29) | -0.42 to +0.32 | 43 | -0.05 | 77% | consistent | -0.11, p51, consistent | +0.00, -0.04, -0.21, -0.09 |

Reading:
- **Mooncloth**: no change was by far the best shape out of sample (0.08-0.19 mean absolute error against 0.26-0.79
  for every other). The 25% raid-week fall reads as a step, and Dec 13's 54g (after 46-49g on Dec 10-12) is the first
  sign of that. The card's case for a further fall (supply tripled, the Dec 8 bag recipe cut) is a story about supply
  the curves cannot see yet. If it is right, the shape that would show it is the fading recent slope (-0.20), still
  0.25 above the card's median. The Q3 card's q10 of -1.40 (about 12g) is inside the band. Its q90 of +0.05 cuts off
  the whole upper half of the lifecycle band.
- **Endgame enchanting**: these goods fell 16% against the house level on all seven houses in two weeks, but the
  curve fitted to the six weeks is flat after that step. The card's -0.25 by February and -0.45 by September lean on
  the step continuing, which has not happened in any test.
- **Flask of Distilled Wisdom**: the curves read the flask's rise since launch (+49% since late November) as a
  trend. Without the raid days the median is +0.28; the card's -0.10 rests on the Dec 11 flask herb cut and the 50g
  Black Lotus cap, both real mechanics outside the curves. This lean is the weakest of the six: no change alone gives
  -0.10, the card's own number.
- **Raid kit and run-up**: with the raid days in the fit, the curves take the December run-up for a lifecycle rise
  (+0.46 to +0.58). That is not a lifecycle, so the main reading leaves those days out, and there the cards are
  consistent. The run-up card is an event card: the lifecycle curve has nothing to say about an April run-up.
- **Black Lotus**: the card's +0.30 sits above the flat lifecycle median, but inside the band (58th percentile). The
  cap binds: at least a tenth of the lifecycle band lies at the cap. The card's q90 (+1.05, about 36g) leaves room below it.

## The long run by basket

Against the house level, from the median of Dec 11-13, without the raid days. The weights are the mixture's (1/MSE out
of sample). "Drift now" is each bounded shape's weekly drift at week 5.6, in log.

| basket | weights none / damped / expfloor / power | drift now (damped, expfloor, power) | +9 weeks | +13 weeks | +26 weeks | +52 weeks | weekly noise |
|---|---|---|---|---|---|---|---|
| raid_consumable (162 goods) | 0.53/0.18/0.11/0.18 | +0.020, -0.000, +0.002 | +0.00 (-0.20 to +0.22) | +0.01 (-0.23 to +0.25) | +0.01 (-0.31 to +0.33) | +0.01 (-0.42 to +0.44) | 0.045 |
| flask herbs (6) | 0.27/0.22/0.30/0.21 | +0.056, +0.080, +0.050 | +0.25 (-0.15 to +0.61) | +0.29 (-0.16 to +0.70) | +0.36 (-0.20 to +0.87) | +0.40 (-0.31 to +1.07) | 0.060 |
| enchanting, endgame (4) | 0.67/0.11/0.07/0.14 | -0.036, +0.001, +0.022 | +0.02 (-0.33 to +0.38) | +0.02 (-0.38 to +0.45) | +0.03 (-0.48 to +0.56) | +0.04 (-0.66 to +0.75) | 0.070 |
| enchanting, leveling (14) | 0.26/0.27/0.27/0.20 | +0.038, +0.000, +0.013 | +0.03 (-0.24 to +0.31) | +0.04 (-0.27 to +0.35) | +0.05 (-0.35 to +0.45) | +0.06 (-0.47 to +0.59) | 0.054 |
| Runecloth + bolt | 0.45/0.38/0.10/0.08 | -0.007, -0.036, -0.017 | -0.04 (-0.30 to +0.23) | -0.04 (-0.34 to +0.26) | -0.05 (-0.45 to +0.34) | -0.06 (-0.59 to +0.47) | 0.054 |
| Mooncloth | 0.95/0.02/0.01/0.02 | -0.050, +0.009, +0.151 | +0.01 (-0.90 to +0.94) | +0.01 (-0.98 to +1.04) | +0.03 (-1.25 to +1.34) | +0.02 (-1.67 to +1.77) | 0.171 |
| Felcloth | 0.29/0.17/0.39/0.15 | -0.046, -0.000, -0.006 | -0.03 (-1.34 to +1.27) | -0.05 (-1.60 to +1.53) | -0.05 (-2.26 to +2.15) | -0.03 (-3.11 to +2.98) | 0.329 |
| leather (5) | 0.45/0.19/0.14/0.21 | -0.050, -0.016, -0.007 | -0.02 (-0.35 to +0.28) | -0.02 (-0.39 to +0.32) | -0.04 (-0.49 to +0.40) | -0.04 (-0.64 to +0.55) | 0.061 |
| pre_raid_bis (139) | 0.02/0.09/0.73/0.16 | -0.048, -0.103, -0.104 | -0.40 (-0.65 to -0.14) | -0.43 (-0.77 to -0.13) | -0.47 (-1.02 to -0.03) | -0.50 (-1.31 to +0.10) | 0.058 |
| Black Lotus | 0.37/0.19/0.18/0.26 | +0.062, +0.033, +0.016 | +0.09 (-0.84 to +1.01) | +0.10 (-1.00 to +1.20) | +0.12 (-1.41 to +1.66) | +0.12 (-2.01 to +2.28) | 0.229 |
| lowlevel_mat (116) | 0.05/0.32/0.43/0.20 | +0.011, +0.027, +0.021 | +0.09 (-0.06 to +0.24) | +0.11 (-0.07 to +0.28) | +0.12 (-0.12 to +0.37) | +0.13 (-0.21 to +0.48) | 0.035 |
| level-60 raw (6) | 0.82/0.06/0.09/0.02 | +0.005, +0.000, +0.014 | +0.01 (-0.32 to +0.34) | +0.01 (-0.37 to +0.39) | +0.02 (-0.50 to +0.52) | +0.01 (-0.72 to +0.73) | 0.077 |
| mid-level (8) | 0.13/0.35/0.21/0.31 | +0.010, +0.022, +0.026 | +0.08 (-0.13 to +0.30) | +0.09 (-0.17 to +0.34) | +0.11 (-0.25 to +0.47) | +0.14 (-0.35 to +0.66) | 0.050 |
| cooldown_product (5) | 0.43/0.08/0.44/0.05 | -0.051, +0.000, +0.019 | +0.10 (-0.50 to +0.70) | +0.10 (-0.59 to +0.77) | +0.11 (-0.81 to +1.01) | +0.10 (-1.13 to +1.35) | 0.130 |
| scarce_material (14) | 0.46/0.02/0.50/0.02 | -0.006, -0.000, -0.035 | -0.01 (-0.33 to +0.32) | -0.01 (-0.39 to +0.37) | -0.00 (-0.53 to +0.51) | -0.00 (-0.74 to +0.71) | 0.077 |
| collectible (46) | 0.24/0.08/0.17/0.52 | -0.001, -0.008, -0.010 | -0.04 (-0.19 to +0.10) | -0.05 (-0.22 to +0.12) | -0.06 (-0.28 to +0.16) | -0.08 (-0.37 to +0.21) | 0.029 |
| endgame_crafting (190) | 0.16/0.31/0.29/0.24 | -0.004, -0.007, -0.005 | -0.03 (-0.16 to +0.10) | -0.03 (-0.18 to +0.11) | -0.04 (-0.25 to +0.17) | -0.05 (-0.34 to +0.24) | 0.031 |
| the control (house level, absolute) | equal | | | -0.01 (-0.20 to +0.18) | -0.02 (-0.28 to +0.25) | -0.02 (-0.40 to +0.36) | 0.041 |

With the raid days in, the medians at 13 weeks move by about 0.1: raid_consumable +0.10, flask herbs +0.40, Black
Lotus +0.20, Runecloth -0.13, leather -0.12, cooldown_product 0.00. The other baskets are within 0.05 of the table,
and the bands are about the same width.

Goods (names as in the game): flask herbs = Dreamfoil, Icecap, Mountain Silversage, Gromsblood, Plaguebloom, Golden
Sansam. Endgame enchanting = Large Brilliant Shard, Greater Eternal Essence, Illusion Dust, Nexus Crystal. Leveling
enchanting = Strange, Soul, Vision and Dream Dust, Lesser/Greater Mystic and Nether Essence, Small/Large Glimmering,
Glowing and Radiant Shard. Leather = Heavy, Thick, Rugged and Devilsaur Leather, Cured Rugged Hide. Level-60 raw =
Thorium Ore and Bar, Arcane Crystal, Dense Stone, Runecloth, Rugged Leather. Mid-level = Mageweave and Silk Cloth, Iron
and Mithril Ore and Bar, Goldthorn, Heavy Leather. Tag baskets take every good the universe or the auto tags give
that tag.

## The out-of-sample test

Fold 1 fits market days up to Dec 2 (weeks 1-4) and predicts Dec 3-13 (weeks 5-6). Fold 2 fits up to Nov 25 (weeks
1-3) and predicts Nov 27-Dec 13. The table gives the mean absolute error, in log, of the rel index over the test days:
no change, then the best of the other five shapes. On the six other houses, 114's fitted shape is shifted to the
house's own level over its fitted API days, and compared with that house's own no change. Fold 2 has no API days
before Nov 28, so it runs on 114 only. "Without the raid days" leaves Dec 2-11 out of both the fit and the test.

| basket | goods | fold 1, 114: none / best other | fold 1, six other houses | fold 2, 114 | fold 2 without the raid days | lowest summed error |
|---|---|---|---|---|---|---|
| raid_consumable | 162 | 0.085 / 0.067 damped | 0.075 / 0.095 recent | 0.165 / 0.254 damped | 0.094 / 0.164 damped | none |
| flask herbs | 6 | 0.114 / 0.052 recent | 0.175 / 0.109 recent | 0.386 / 0.367 expfloor | 0.294 / 0.275 expfloor | none |
| enchanting, endgame | 4 | 0.103 / 0.125 expfloor | 0.111 / 0.130 expfloor | 0.081 / 0.218 power | 0.082 / 0.193 power | none |
| enchanting, leveling | 14 | 0.110 / 0.066 expfloor | 0.104 / 0.101 power | 0.067 / 0.064 expfloor | 0.077 / 0.073 damped | expfloor |
| Runecloth + bolt | 2 | 0.054 / 0.046 damped | 0.075 / 0.040 expfloor | 0.120 / 0.130 damped | 0.093 / 0.101 damped | none |
| Mooncloth | 1 | 0.171 / 0.264 damped | 0.188 / 0.271 expfloor | 0.103 / 0.786 damped | 0.079 / 0.604 damped | none |
| Felcloth | 1 | 0.191 / 0.186 expfloor | 0.280 / 0.243 expfloor | 0.252 / 0.220 expfloor | 0.203 / 0.172 expfloor | expfloor |
| leather | 5 | 0.174 / 0.155 recent | 0.140 / 0.131 recent | 0.174 / 0.260 power | 0.132 / 0.201 power | none |
| pre_raid_bis | 139 | 0.131 / 0.027 damped | 0.232 / 0.088 recent | 0.274 / 0.028 expfloor | 0.252 / 0.033 expfloor | expfloor |
| Black Lotus | 1 | 0.167 / 0.136 damped | 0.171 / 0.185 recent | 0.365 / 0.422 power | 0.248 / 0.287 power | none |
| lowlevel_mat | 116 | 0.026 / 0.033 power | 0.032 / 0.039 power | 0.086 / 0.032 expfloor | 0.071 / 0.022 expfloor | expfloor |
| level-60 raw | 6 | 0.079 / 0.060 damped | 0.105 / 0.054 recent | 0.094 / 0.185 expfloor | 0.037 / 0.126 expfloor | none |
| mid-level | 8 | 0.059 / 0.038 linear | 0.050 / 0.048 recent | 0.090 / 0.033 damped | 0.061 / 0.029 damped | damped |
| cooldown_product | 5 | 0.151 / 0.095 recent | 0.180 / 0.105 recent | 0.233 / 0.232 expfloor | 0.194 / 0.192 expfloor | none |
| scarce_material | 14 | 0.058 / 0.059 damped | 0.062 / 0.065 expfloor | 0.063 / 0.061 expfloor | 0.021 / 0.020 expfloor | none |
| collectible | 46 | 0.042 / 0.034 linear | 0.070 / 0.047 recent | 0.033 / 0.030 power | 0.038 / 0.025 power | power |
| endgame_crafting | 190 | 0.041 / 0.032 linear | 0.036 / 0.030 linear | 0.027 / 0.024 linear | 0.016 / 0.011 expfloor | linear |

How often each shape beat no change:

| shape | 114, both folds, with the raid days (34 tests) | six other houses, fold 1 (17) | 114, fold 2, without the raid days (17) |
|---|---|---|---|
| linear (constant drift since launch) | 10 | 6 | 3 |
| recent (the last 14 days' slope, kept) | 12 | 8 | 3 |
| damped (that slope, fading 30% a week) | 15 | 9 | 5 |
| expfloor (decay or rise to a floor) | 15 | 7 | 9 |
| power (a + b ln weeks) | 11 | 7 | 5 |

The mixture band's coverage on 114's test days: 325 of 442 inside its 10-90% band (74%; 63 below, 54 above); 94 of
119 (79%) without the raid days. The 80% band is roughly honest at one to three weeks, and a little narrow when an
event falls in the window.

Where a shape wins, it wins in an understandable place. Pre-raid gear has a decay that slows (expfloor 0.03 against
no change 0.25-0.27, and better on all six other houses). Low and mid-level materials have a slow rise (expfloor and
damped about half of no change's error in fold 2). Elsewhere the winning margins are small, and change sign between
folds and between houses.

## The analogs, checked

Rel = against the house level; log; house 114 unless it says seven houses.

| basket | Nov 8-13 to Nov 28-30 | Nov 22-25 to Nov 28-30 | Nov 28-30 to Dec 11-13 | same, median of 7 houses | houses down | scan-to-API step (Nov 27 to 28) |
|---|---|---|---|---|---|---|
| raid_consumable | -0.03 | +0.06 | +0.14 | +0.14 | 2 of 7 | +0.07 |
| flask herbs | -0.09 | +0.19 | +0.35 | +0.23 | 0 of 7 | +0.07 |
| enchanting, endgame | +0.28 | -0.05 | -0.18 | -0.18 | 7 of 7 | -0.06 |
| enchanting, leveling | +0.06 | -0.07 | +0.17 | +0.13 | 0 of 7 | -0.04 |
| Runecloth + bolt | -0.08 | -0.07 | -0.05 | -0.04 | 6 of 7 | +0.02 |
| Mooncloth | +1.44 | +0.07 | -0.27 | -0.27 | 6 of 7 | +0.01 |
| Felcloth | -0.28 | +0.16 | -0.13 | -0.19 | 6 of 7 | -0.18 |
| leather | +0.12 | -0.04 | -0.24 | -0.21 | 7 of 7 | +0.12 |
| pre_raid_bis | - | -0.20 | -0.23 | -0.29 | 7 of 7 | -0.08 |
| Black Lotus | -0.10 | +0.15 | +0.27 | +0.13 | 2 of 7 | +0.11 |
| lowlevel_mat | +0.17 | +0.04 | +0.05 | +0.03 | 1 of 7 | -0.01 |
| level-60 raw | +0.22 | -0.03 | +0.00 | -0.09 | 6 of 7 | +0.03 |
| mid-level | +0.21 | +0.03 | +0.08 | +0.06 | 0 of 7 | +0.07 |
| cooldown_product | +0.88 | -0.10 | -0.27 | -0.30 | 7 of 7 | +0.10 |
| scarce_material | -0.29 | +0.00 | -0.01 | -0.04 | 6 of 7 | -0.01 |

Each analog pattern, checked against Forever:

1. **"The top band falls ~20% once level-60 supply builds"** (analogs.md pattern 4, phases.md). **Matches in size,
   departs in shape.** Between Nov 28-30 and Dec 11-13 these fell against the house level (seven-house medians): endgame
   enchanting -16% (7 of 7 houses), leather -19% (7 of 7), Mooncloth and the cooldown goods -24 to -26% (6-7 of 7),
   pre-raid gear -25% (7 of 7), level-60 raw -9% (6 of 7). Runecloth fell 4%, already low. In every case most of the fall came in the raid
   week (Dec 9-11), the week the new raids added drops and the Dec 8 hotfix cut recipe needs. It was a step, and the
   curves fitted after it are flat. The analogs describe a slide over months (SoD Arcanite -90% in three months). On
   Forever's six weeks only pre-raid gear slides.
2. **"The leveling wave: each band's goods fall 35-65% within two weeks of the crowd passing"** (pattern 1).
   **Matches, but it was over before our first full scan.** forever.md's falls ran from Nov 6-8. From Nov 8-13 on,
   mid-level goods rose 23% against the house level by Nov 28-30 and kept rising slowly (6% more since, 0 of 7 houses
   down). The wave hit bottom inside week 1 for mid-level goods.
3. **"The lowest-level materials come back"** (pattern 2). **Matches**: +18% from Nov 8-13 to Nov 28-30, +3 to +5%
   since, levelling off (expfloor floor about +0.14 over the late-November level, time constant 3 weeks).
4. **"Raid consumables decay until raiders arrive, then peak in the run-up and drift flat between tiers"** (patterns 3
   and analogs 3). **Matches.** From Nov 15 to Nov 27 the tag fell about 5% a week against the level. Then came the
   run-up and the spike, with the peak on the unlock day (the raid unlock study). Since then, without the raid days,
   no change is the best forecast: flat. The analogs' flasks at 4-10x by month 7 are not in sight. Forever's
   hotfixes cut costs instead (Dec 1, Dec 11).
5. **"Scarce inputs that only raiders use rise for 6-9 months"** (analogs 2; Black Lotus 1.5x by month 3 in Classic).
   **Not shown yet.** Black Lotus is +31% against the level on 114 since Nov 28 (+14% across seven houses), all of it
   from the run-up on. Without those days its curve is flat, and so is the scarce_material tag (14 goods, -1% to
   -4%). The 50g cap (log +1.39 from its Dec 2-6 base) bounds the Classic path anyway.
6. **"A cooldown craft keeps its price"** (analogs 5; Classic Mooncloth 0.65-0.9x over 11 months). **Mixed.** Mooncloth
   rose fourfold in weeks 1-3 (crafted Tier 1 demand, as analogs.md section 4 says), then fell 24% in the raid week,
   and no change is by far its best forecast. That fits a cooldown good that keeps its level between shocks, not one
   that decays 3% a week.
7. **"Essences and shards hold or rise, dusts fall"** (analogs 12). **Departs for the endgame tier**: Large Brilliant
   Shard, Greater Eternal Essence and Nexus Crystal fell with Illusion Dust in the raid week. The leveling tier rose
   (+14 to +18%, 0 of 7 houses down), as the leveling wave moves up through the enchanters' tiers.
8. **"Gold loses value fast, but the auction house's level is not a gold index"** (analogs 1, patterns.md 7).
   **Matches**: the house level fell about 6% from Nov 8-11 to Nov 28, and is flat since. The control's weekly noise is
   0.04, and the raid week was its one move.

## Method

- **Prices**: column `min_med` (the median of the day's hourly lowest listings). API market days with 12+ hours seen
  (`predictions.valid_house_days`; Dec 8 falls out, Dec 13 has 17 hours and counts). The Auctionator backfill on 114
  covers the 13 days whose scan saw 3,000+ goods (Nov 8, 11, 13, 15-20, 22, 23, 25, 27), read with
  `auctionator.as_daily` (the midpoint of the day's lowest and highest minimum), with `scan_outliers` dropped.
- **Index**: each good's log price against its own Nov 28-30 median on that house. A basket on a day is the median
  of its goods present, with at least half of them there. The control is every commodity with 20+ units listed in
  Nov 28-30, its median the same way (as `server_lifecycle.py`). Rel = basket minus control.
- **Shapes**: none (the median of the last three fitted days); linear (OLS on every fitted day); recent (OLS on the
  last 14 days); damped (that slope, kept 70% a week: +2.3 weeks of it in all); expfloor (f + A·exp(-t/tau), tau on a
  grid of 0.25-8 weeks, f and A by least squares); power (a + b·ln t). t is weeks since Nov 4, 22:00 UTC, at each
  market day's midpoint.
- **The band**: a mixture of none, damped, expfloor and power. Each weight is 1/MSE of that shape over every test
  day of both folds and every house. Linear and recent are scored but left out of the mixture, because they are
  unbounded over a year and lost to no change in about two thirds of the tests or more. Each shape is a normal around its own path, with
  sd² = (weekly noise)² × weeks ahead + its fit residual² (damped adds its slope's standard error × 2.33). The weekly
  noise is the random-walk part of the basket's daily index: var(7-day change) = 7s² + 2e² and var(1-day change) =
  s² + 2e², so the day-to-day noise e, which does not grow, drops out. It is the median over the seven houses. A
  card's one-good band adds a good's own wander around its basket, scaled the same way. The absolute forecast adds
  the control's mixture (equal weights). Black Lotus is clipped at its Black Market cap (`universe.yaml caps`).
- **The cards**: each card's goods are a basket of their own, fitted the same way. The card's own base window is read
  on every day (with the raid days too), and its target is the mean week of its target window. The card's measure is
  absolute on house 114.
- **Without the raid days (`--exevent`, the main reading)**: Dec 2-11 are left out of fits and tests (the run-up
  from about day -7, the peak on Dec 9, and the Dec 11 hotfix, per the raid unlock study). The noise is still read on
  every day.
- **Priors as shapes**: each `lifecycle_drift_per_week` entry of the tags with one (and the pending proposals on the
  same entries) is scored like a shape (no change plus the drift, early/late with its switch), and its path from now
  is placed in the band.

## Caveats

- **Six weeks for a year.** At 26-52 weeks every band here is an extrapolation of a random walk fitted on two weeks
  of API data (seven houses) and a month of scans (one house). If prices revert to a level, the true bands are
  narrower. If a new tier or recipe adds a sink, as analogs.md patterns 6 and 7 say happens, they are wider and one-sided.
  Nothing in six weeks can tell those apart. The lifecycle curves have no events in them: the spring raids, the
  summer update and any hotfix come on top.
- **One event dominates the test window.** Fold 1's test days hold the raid unlock, and fold 2's hold its run-up.
  Leaving those days out leaves only Dec 12-13 after the step, so fold 1 has no test without the raid days, and fold
  2's test shrinks to 7 days.
- **Two sources.** Before Nov 28 the 114 series is Auctionator's scan midpoint, after it the API's median of hourly
  lows. The step from Nov 27 to Nov 28 by basket runs -0.18 (Felcloth) to +0.12 (leather), median about +0.02. That
  is a real day's move and the source change together, inside each basket's daily noise. The early weeks are noisier
  for it.
- **Few goods.** Mooncloth, Felcloth and Black Lotus are single goods, and Runecloth two. Their bands are wide
  because a single good is noisy (Felcloth's weekly random-walk part is 0.33). Tag baskets of 100+ goods are smooth
  but mix very different goods: their medians are a typical good, not any one.
- **The cards' comparison is house 114 only.** The six other houses inform the out-of-sample weights and the noise.
- **The weights are fit on short horizons** (1 to 2.5 weeks) and applied at 10 to 47 weeks. The bounded shapes were
  chosen because a shape that wins at two weeks can be absurd at a year; that is a judgment, said here.
- **Monte Carlo**: 20,000 draws, a fixed seed. Repeat runs are byte-identical; a change in the code shifts the medians
  by up to about 0.03.

## The drifts in config/priors.yaml, tested

Each entry is scored as a shape. MAE is the mean absolute error of the rel index, the entry against no change; houses
is where the entry beat no change on the six other houses (fold 1). "Path" is the entry's change from now, with its
percentile in the lifecycle band (without the raid days).

| entry | value | fold 1, 114 | houses | fold 2, 114 (without the raid days) | path +13 wk | +26 wk | +52 wk | reading |
|---|---|---|---|---|---|---|---|---|
| raid_consumable (config) | early -0.04, late -0.01, switch 8 | 0.117 vs 0.085 | 2 of 6 | 0.137 vs 0.094 | -0.20 (p13) | -0.33 (p8) | -0.59 (p4) | early drift lost everywhere; late too low at a year |
| raid_consumable (pending R20261214-0320-13) | late -0.005 | same | same | same | -0.15 (p20) | -0.22 (p18) | -0.35 (p15) | inside the band, low side |
| pre_raid_bis (config) | -0.05 | 0.088 vs 0.131 | 6 of 6 | 0.196 vs 0.252 | -0.65 (p20) | -1.30 (p3) | -2.60 (p0) | right sign, beats no change; impossible at a year |
| lowlevel_mat (config) | early +0.03, late 0, switch 12 | 0.037 vs 0.026 | 2 of 6 | 0.037 vs 0.071 | +0.19 (p74) | +0.19 (p64) | +0.19 (p59) | consistent |
| cooldown_product (config) | -0.03 | 0.131 vs 0.151 | 6 of 6 | 0.160 vs 0.194 | -0.39 (p18) | -0.78 (p11) | -1.56 (p4) | fine near-term; outside the band at a year |
| scarce_material (config) | early -0.02, late +0.01, switch 8 | 0.051 vs 0.058 | 5 of 6 | 0.038 vs 0.021 | +0.06 (p58) | +0.19 (p69) | +0.45 (p79) | consistent |
| collectible (config) | +0.01 | 0.049 vs 0.042 | 1 of 6 | 0.027 vs 0.038 | +0.13 (p92) | +0.26 (p97) | +0.52 (p100) | too high at a year |
| collectible (pending R20261213-1946-10) | -0.06 | 0.043 vs 0.042 | 3 of 6 | 0.105 vs 0.038 | -0.78 (p0) | -1.56 (p0) | -3.12 (p0) | far too low; the lifecycle reads about -0.5% a week |
| endgame_crafting (pending R20261214-0320-15) | early -0.03, late -0.005, switch 12 | 0.028 vs 0.041 | 6 of 6 | 0.025 vs 0.016 | -0.23 (p5) | -0.29 (p6) | -0.42 (p5) | right sign in December; too steep: the lifecycle reads -3% to -5% over the year |

Findings proposed (research/studies/2026-12-14-lifecycle-external.yaml):

1. **pre_raid_bis**: -0.05 to `{early: -0.06, late: 0.0, switch_weeks_after_launch: 13}`. The path is -0.44 to week 13
   (Feb 3), then flat, which is what the winning shape says: an exponential decay to a floor, time constant about 4-5
   weeks, floor -0.65 to -0.76 against Nov 28-30, today -0.22. -0.06 is the drift clamp (`forecast.DRIFT_MIN`), so a
   steeper early drift would be cut to it anyway.
2. **cooldown_product**: -0.03 to `{early: -0.03, late: 0.0, switch_weeks_after_launch: 13}`. Near-term unchanged. The
   year-long compounding (-1.56, 4th percentile) is what is contradicted. With the change the path is -0.22 at a year.
3. **raid_consumable.early**: -0.04 to 0.0, which changes only Dec 14-30 (week 8 is the switch). It lost to no change
   in all three tests on 114 and on 4 of 6 houses.

Not proposed:
- The late drift of raid_consumable: R20261214-0320-13 covers it, and its -0.005 sits inside the band.
- collectible and endgame_crafting: pending findings already set those paths. The numbers above are evidence for the
  owner's decision on them. Both pending values sit at or below the 7th percentile of the lifecycle band at a year;
  -0.005 to -0.01 a week (collectible) and about -0.01 then 0 (endgame_crafting) would fit it.
