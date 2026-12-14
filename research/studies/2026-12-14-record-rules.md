# Which rules should the prediction record use? (simulation study, Dec 14, 2026)

**Not ready to decide (Dec 15 red team, research/studies/2026-12-15-redteam-rounds-7-9.md R19):** the simulation counted one cluster per house and freeze day, but the code also joins cards whose target windows overlap on a shared house, and every card is on 114: today the 15 cards are 1 cluster under v2 (7 under v1). At the current pace of card writing the first verdict is about 2028 under either rule, not soon after Feb 25. The simulation is to be re-run with the clustering as coded, and new cards put on a grid of non-overlapping target weeks, before the owner chooses. **Re-run Dec 15** (`2026-12-15-record-grid.md`): with the clustering as coded the first verdict is about Feb-Mar 2028 under v1 and about 2030 under v2; a grid of target weeks speeds v1 only by counting overlapping cards as separate votes; the recommendation there is v3 with a weekly card factory.

Script: `research/studies/record_rules_sim.py` (synthetic market only; it prints every table below:
`PYTHONPATH=src python research/studies/record_rules_sim.py --records 2000 --frozen`, about a minute). It answers the
second red team's S2, S3 and S8 (`research/predictions/REDTEAM-2026-12-14b.md`). The record's rules have to be
settled before the first card is scored on Feb 25, 2027. The choice is the owner's.

## The decision, in plain words

**Recommendation: switch the record to rule set (e), which is `RECORD_RULES = "v2"` in `src/wowgold/predictions.py`.
It is a one-line change, and it changes no card's grade.**

What it changes:
1. **A move you had already seen earns nothing, up or down.** Today a card that wins only because the price had
   already moved before the freeze counts as a tie, while the same card's loss counts in full. So the record leans
   against the forecaster, and a forecaster with real skill rarely shows it when his bases sit on moving days. Under
   v2 every card is compared with "the price stays where I last saw it", in both directions.
2. **Cards frozen on one day on one house are one vote.** They share one forecaster, one day and one price level.
   Today the 15 frozen cards count as 7 votes. Under v2 they count as 1.
3. **The record's three words cannot overlap.** SKILL SHOWN means the whole 95% interval is below 0, and the cards'
   bands also beat the fixed-width band around the seen price, with each vote weighted once. NO SKILL means the
   interval sits above -0.05 and reaches 0. Anything else is NOT YET.

What it costs: the first verdict needs 16 separate (house, freeze day) groups of scored cards, not 16 overlapping
windows. That is about twice the freeze rounds today's rules need for the same count (8 rounds give today's rules
16 clusters). Spread future freezes over different days, as rule 7 already asks.

Why not the others:
- **(a) today's rules** almost never give a false SKILL SHOWN. But they hide real skill: a good forecaster whose bases
  sit on moving days shows SKILL in 11-35% of records, against 24-63% under v2. Their interval also misses its true
  value up to 25% of the time near the null (the zeroed votes pile up at 0).
- **(b)** fixes the vote but still counts same-day cards as separate votes.
- **(c)** is v2's vote and clusters with today's words, so S8's overlap is still there. Its numbers equal (e)'s.
- **(d), one pooled headline with a bootstrap,** has the most power. It also says SKILL SHOWN for a forecaster with
  **no skill** in 45-72% of records when the baseline band on his cards is written too wide (x1.5). The forecaster
  writes that band himself, and auto spreads ran ±1.2 to ±1.9. It says NO SKILL for a skilled but overconfident
  forecaster in 51-89% of records, and its interval under-covers (9-19% misses at 16 clusters). Too easy to game.

## The key table

Share of 2,000 simulated records that read **SKILL SHOWN**, read when the rule's own cluster count reaches 16 / 30 /
50. "False positive" is the forecaster with no skill. "Power" is real skill: r2 is the share of the future move he
knows; r2 0.20 is a modest edge (mean vote about -0.08) and 0.35 a clear one (about -0.16). "Lucky" means every base
was read on a moving day, he centred on that move, and he knows nothing more.

| rule set | false positive: no skill | false positive: no skill, baseline band x1.5 | power r2 0.20 | power r2 0.35 | power r2 0.35, bases on moving days | lucky: SKILL SHOWN | lucky: NO SKILL at 16 | rounds behind 16 / 30 / 50 |
|---|---|---|---|---|---|---|---|---|
| a (today, v1) | 0 / 0 / 0% | 0 / 0 / 0% | 10 / 16 / 27% | 23 / 44 / 65% | 11 / 22 / 35% | 0 / 0 / 0% | 85% | 8 / 15 / 25 |
| b | 0 / 0 / 0% | 0 / 0 / 0% | 12 / 21 / 34% | 26 / 47 / 68% | 15 / 27 / 41% | 0 / 0 / 0% | 61% | 8 / 15 / 25 |
| c | 0 / 0 / 0% | 0 / 0 / 0% | 20 / 33 / 52% | 40 / 67 / 88% | 24 / 41 / 63% | 0 / 0 / 0% | 80% | 16 / 30 / 50 |
| d | 1 / 0 / 0% | **45 / 56 / 72%** | 38 / 51 / 69% | 65 / 84 / 96% | 42 / 58 / 77% | 0 / 0 / 0% | 95% | 16 / 30 / 50 |
| **e (recommended, v2)** | 0 / 0 / 0% | 0 / 0 / 0% | 20 / 33 / 52% | 40 / 67 / 88% | 24 / 41 / 63% | 0 / 0 / 0% | 80% | 16 / 30 / 50 |

How to read power: at equal data (the same number of rounds), (a) at 30 clusters is about (e) at 16 (r2 0.35: 44%
against 40%). Today's rules reach their gate sooner because they count correlated clusters as separate votes. Where
bases sit on moving days, (a) loses about half its power at any count (S2).

## Rule sets compared

| | vote per card | clusters | SKILL SHOWN | NO SKILL |
|---|---|---|---|---|
| a | score against no_change; 0 for a BEAT that standing still also earns | overlapping target windows sharing a good or a house; a good, a house and a base window shared | 95% t-interval < 0, and card-weighted pooled WIS < no_change_spread | interval > -0.05 (overlaps SKILL SHOWN) |
| b | against no_change re-centred at the standstill level (the card's band moved to the seen price) | as a | as a | as a |
| c | as b | as a, plus a shared house and freeze day (market day of `frozen.at`) | as a | as a |
| d | none: one headline, log(Σ clusters WIS / Σ clusters WIS of no_change_spread around the seen price), 95% percentile bootstrap over clusters | as c | interval < 0 | interval > -0.05 and reaching 0 |
| e | as b | as c | t-interval < 0, and cluster-weighted pooled WIS < no_change_spread around the seen price | t-interval > -0.05 and reaching 0 |

## The other tables

Mean vote per card (a's vote against the symmetric one), and the share of a's BEATs that standing still also earns.

| forecaster | free BEATs | mean vote, today's | mean vote, symmetric |
|---|---|---|---|
| no skill (centres on what he saw) | 16% | +0.032 | +0.010 |
| no skill, opinions of his own (sd 0.1) | 12% | +0.045 | +0.031 |
| lucky: every base on a moving day | 42% | +0.087 | +0.038 |
| overconfident, no skill (band x0.5) | 17% | +0.053 | +0.014 |
| no skill, baseline spread too wide (x1.5) | 16% | +0.031 | +0.010 |
| skill r2 0.05 | 12% | +0.006 | -0.011 |
| skill r2 0.10 | 11% | -0.017 | -0.031 |
| skill r2 0.20 | 9% | -0.070 | -0.078 |
| skill r2 0.35 | 8% | -0.161 | -0.164 |
| skill r2 0.50 | 7% | -0.275 | -0.276 |
| skill r2 0.10, every base on a moving day | 32% | +0.033 | -0.003 |
| skill r2 0.35, every base on a moving day | 24% | -0.112 | -0.120 |
| skill r2 0.10, overconfident (band x0.5) | 12% | -0.016 | -0.043 |

SKILL SHOWN, every forecaster (16 / 30 / 50 clusters):

| forecaster | a | b | c | d | e |
|---|---|---|---|---|---|
| no skill (centres on what he saw) | 0% / 0% / 0% | 0% / 0% / 0% | 0% / 0% / 0% | 1% / 0% / 0% | 0% / 0% / 0% |
| no skill, opinions of his own (sd 0.1) | 0% / 0% / 0% | 0% / 0% / 0% | 0% / 0% / 0% | 0% / 0% / 0% | 0% / 0% / 0% |
| lucky: every base on a moving day | 0% / 0% / 0% | 0% / 0% / 0% | 0% / 0% / 0% | 0% / 0% / 0% | 0% / 0% / 0% |
| overconfident, no skill (band x0.5) | 0% / 0% / 0% | 0% / 0% / 0% | 0% / 0% / 0% | 0% / 0% / 0% | 0% / 0% / 0% |
| no skill, baseline spread too wide (x1.5) | 0% / 0% / 0% | 0% / 0% / 0% | 0% / 0% / 0% | 45% / 56% / 72% | 0% / 0% / 0% |
| skill r2 0.05 | 2% / 2% / 2% | 4% / 5% / 6% | 5% / 5% / 8% | 10% / 10% / 12% | 5% / 5% / 8% |
| skill r2 0.10 | 4% / 5% / 7% | 7% / 9% / 13% | 8% / 13% / 19% | 18% / 22% / 30% | 8% / 13% / 19% |
| skill r2 0.20 | 10% / 16% / 27% | 12% / 21% / 34% | 20% / 33% / 52% | 38% / 51% / 69% | 20% / 33% / 52% |
| skill r2 0.35 | 23% / 44% / 65% | 26% / 47% / 68% | 40% / 67% / 88% | 65% / 84% / 96% | 40% / 67% / 88% |
| skill r2 0.50 | 43% / 70% / 91% | 44% / 73% / 92% | 66% / 90% / 99% | 88% / 97% / 100% | 66% / 90% / 99% |
| skill r2 0.10, every base on a moving day | 1% / 0% / 0% | 2% / 3% / 2% | 3% / 3% / 3% | 4% / 4% / 4% | 3% / 3% / 3% |
| skill r2 0.35, every base on a moving day | 11% / 22% / 35% | 15% / 27% / 41% | 24% / 41% / 63% | 42% / 58% / 77% | 24% / 41% / 63% |
| skill r2 0.10, overconfident (band x0.5) | 4% / 3% / 3% | 5% / 6% / 6% | 5% / 6% / 5% | 0% / 0% / 0% | 4% / 3% / 2% |

NO SKILL, every forecaster (16 / 30 / 50 clusters):

| forecaster | a | b | c | d | e |
|---|---|---|---|---|---|
| no skill (centres on what he saw) | 92% / 99% / 100% | 85% / 96% / 99% | 93% / 99% / 100% | 96% / 99% / 100% | 93% / 99% / 100% |
| no skill, opinions of his own (sd 0.1) | 42% / 69% / 88% | 35% / 58% / 80% | 50% / 78% / 95% | 70% / 88% / 98% | 50% / 78% / 95% |
| lucky: every base on a moving day | 85% / 99% / 100% | 61% / 86% / 97% | 80% / 97% / 100% | 95% / 99% / 100% | 80% / 97% / 100% |
| overconfident, no skill (band x0.5) | 81% / 98% / 100% | 63% / 79% / 91% | 76% / 89% / 98% | 94% / 100% / 100% | 76% / 89% / 98% |
| no skill, baseline spread too wide (x1.5) | 93% / 99% / 100% | 83% / 96% / 99% | 92% / 99% / 100% | 1% / 1% / 1% | 92% / 99% / 100% |
| skill r2 0.05 | 19% / 32% / 48% | 12% / 19% / 29% | 18% / 29% / 45% | 25% / 32% / 44% | 18% / 29% / 45% |
| skill r2 0.10 | 7% / 10% / 15% | 4% / 6% / 8% | 6% / 7% / 10% | 7% / 7% / 8% | 6% / 7% / 10% |
| skill r2 0.20 | 2% / 2% / 1% | 2% / 1% / 1% | 1% / 1% / 0% | 1% / 0% / 0% | 1% / 1% / 0% |
| skill r2 0.35 | 0% / 0% / 0% | 0% / 0% / 0% | 0% / 0% / 0% | 0% / 0% / 0% | 0% / 0% / 0% |
| skill r2 0.50 | 0% / 0% / 0% | 0% / 0% / 0% | 0% / 0% / 0% | 0% / 0% / 0% | 0% / 0% / 0% |
| skill r2 0.10, every base on a moving day | 22% / 34% / 52% | 8% / 13% / 22% | 12% / 22% / 35% | 19% / 26% / 36% | 12% / 22% / 35% |
| skill r2 0.35, every base on a moving day | 1% / 0% / 0% | 1% / 1% / 0% | 0% / 0% / 0% | 0% / 0% / 0% | 0% / 0% / 0% |
| skill r2 0.10, overconfident (band x0.5) | 5% / 7% / 9% | 3% / 3% / 4% | 3% / 3% / 4% | 51% / 73% / 89% | 3% / 3% / 4% |

How often the 95% interval misses the true value: it should miss 5%. The true value is the mean cluster vote (a, b,
c, e) or the pooled ratio (d) over every record.

| forecaster | a | b | c | d | e |
|---|---|---|---|---|---|
| no skill (centres on what he saw) | 25% / 19% / 14% | 18% / 11% / 7% | 10% / 7% / 6% | 19% / 12% / 10% | 10% / 7% / 6% |
| no skill, opinions of his own (sd 0.1) | 6% / 6% / 6% | 5% / 5% / 5% | 5% / 5% / 5% | 10% / 8% / 7% | 5% / 5% / 5% |
| lucky: every base on a moving day | 11% / 9% / 9% | 6% / 6% / 5% | 6% / 4% / 5% | 10% / 7% / 8% | 6% / 4% / 5% |
| overconfident, no skill (band x0.5) | 26% / 18% / 15% | 16% / 9% / 7% | 9% / 7% / 6% | 9% / 7% / 7% | 9% / 7% / 6% |
| no skill, baseline spread too wide (x1.5) | 26% / 16% / 13% | 17% / 11% / 8% | 11% / 7% / 6% | 11% / 10% / 8% | 11% / 7% / 6% |
| skill r2 0.20 | 5% / 4% / 5% | 4% / 5% / 5% | 6% / 5% / 5% | 10% / 8% / 8% | 6% / 5% / 5% |
| skill r2 0.35 | 6% / 5% / 6% | 6% / 6% / 6% | 5% / 6% / 6% | 10% / 9% / 8% | 5% / 6% / 6% |
| skill r2 0.35, every base on a moving day | 6% / 6% / 5% | 6% / 6% / 6% | 5% / 5% / 6% | 9% / 7% / 7% | 5% / 5% / 6% |

(The script prints every row; the skilled rows not shown here run 4-6% for a, b, c and e, and 7-10% for d.)

## The 15 frozen cards

- **Grades.** The grade of every frozen card is unchanged. On 2,000 simulated outcome sets per card (30,000 in all,
  some goods left out to exercise VOID), `grade()` gives identical output under v1 and v2, and identical to the
  committed grader at 80878d1 (ffdacc82). The largest score difference is 0. The test
  `test_no_frozen_card_grade_changes_under_either_rule_set` pins a digest of 3,000 of these grades.
- **The record on them**, on one simulated future: v1 counts 7 clusters, and its output equals the committed
  grader's `record()`. v2 counts **1**: all 15 were frozen on 114 in market day Dec 13 (01:43 to 04:47 UTC Dec 14).
- **Votes that change under v2.** Today four cards' BEATs would vote 0: flask-q2, raid-kit-q1, raid-kit-q3 and
  high-herbs-q1, whose standstill reads BEAT. Under v2 these four, like every other card, vote their score against
  the seen price, in both directions.
- **What the score file gains (both settings):** `frozen_at`, and `standstill.per_good` (per good: the standstill
  outcome `y`, the WIS of no_change re-centred there and, where the card carries it, of no_change_spread around it).
  v1 never reads them, so a card scored before the owner decides can still be read under either setting.

## Method

- **Market.** Each record has 50 rounds. A round is one house and one freeze day, with 1, 2, 3, 4 or 6 cards (25,
  25, 20, 15, 15%) of 1 to 4 goods (40, 20, 20, 20%). Each card lands in one of four target-window slots: cards of a
  round in the same slot overlap, which is today's cluster rule. The unseen move of each good is y - s = a + e, with
  sd sigma per card drawn from 0.30 to 0.55. That is the round-5 bands' range: 80% bands of 0.8 to 1.45 in log. The
  noise e shares a round factor, so outcomes correlate +0.3 within a round, as S3 measured on 114. In 40% of rounds
  the base was read on a moving day: each good had already moved by s ~ N(0, 0.2), also correlated +0.3, before the
  freeze. In the "every base on a moving day" rows it is 100% and sd 0.25.
- **Forecasters.** The card median is the card's mean seen move, plus what he knows (a, the share r2 of the unseen
  variance), plus his own opinion noise (where named). One median serves all of a card's goods, as on the real cards.
  The honest band is ±1.2816 times the sd of what he does not know. Overconfident means half that. The card's
  `baseline_spread` is the no-skill forecaster's honest half-width, or 1.5 times it in the "too wide" row.
- **Scores.** The scoring follows `predictions.grade`. WIS is backtest's formula. A card's score is the median over its
  goods of log(WIS_card / WIS_baseline). Today's vote zeroes a BEAT when the card graded at the standstill outcome
  is also a BEAT. The symmetric vote uses no_change with the card's own band moved so that its median is each good's
  seen level s.
- **Reading.** A record is read when the rule's own cluster count reaches 16, 30 and 50: what a rule gates on. The
  95% Ibragimov-Müller t-interval uses K - 1 degrees of freedom (`research_stats.t_ppf`). (d) uses a 400-draw
  percentile bootstrap over clusters. 2,000 records per forecaster, seed 20261214.

## Caveats

- **Power is low at realistic skill.** A modest edge (r2 0.20, a mean vote of about -0.08) reads SKILL SHOWN in 20%
  of records at 16 clusters and 52% at 50, even under v2. The record is a slow instrument: expect NOT YET for most of
  2027 unless the edge is large.
- **The lucky forecaster's symmetric vote is slightly positive (+0.04), not 0.** A card has one median for all its
  goods, while the re-centred baseline moves each good to its own seen level. A multi-good card whose goods moved
  apart before the freeze is handicapped. Rule 7's base (the last day seen, never across a watched move) makes s
  about 0 for new cards, and then v1 and v2 give the same vote.
- **Under v2, houses are still separate on one day.** Cards frozen on one day on two houses are two clusters. The
  houses move together (scoring.md, B1), so a round spread over seven houses on one day is fewer votes than seven.
  The model has no cross-house factor. A stricter v3 could count one cluster per freeze day. Not proposed: today
  every card is on 114.
- **Cross-round correlation is left out.** Rounds on one house with overlapping target windows share later weather.
  The simulation treats rounds as independent, which flatters every rule alike.
- **Control cards.** The standstill outcome is read with a control of 0 (what `score` already did), so for an
  `against: control` card the seen level ignores the house's own move between the base and the freeze. No frozen
  card reads `control`.
- **The interval-miss table** is worst near the null for (a). The no-skill forecaster who centres exactly on what he
  saw votes exactly 0 on single-good cards, so the votes pile up at 0, which a t-interval handles badly. Forecasters
  with opinions of their own (the realistic case) give 5-6% under every t-based rule.
- A synthetic market is a model. The numbers rank the rule sets; they do not forecast the record.
