# Long-horizon predictions and play calls: how to state, freeze and score them

Worker note for the wowgold reset (Dec 14, 2026). Method only: no prices, no baselines measured. It builds on what
already works here: AGENDA rule 1 (state before data), the LC1-LC4 pattern (frozen base file, fixed windows, against
the house's own level, goods resampled), `research_stats.day_cluster_ci` / `days_needed` / `sequential_verdict`,
and the pinball/CRPS arithmetic in `backtest._errors`. It also answers two known failures:
- **Grader drift.** The lab's frozen posting rule "passed", then a later grader showed the pass was a grading
  artifact (asks above the market credited as sales, no merchant floor for the alternative), and the two readings
  were never reconciled. Fix: the grader is frozen with the card, tested on cases with known answers before the
  freeze, and any later grader re-scores every card next to the original, never in its place.
- **Missing hours.** Four of seven early-December market days lost hours while the Mac slept. Fix: how much coverage
  a day needs, and what happens when a window falls short, are written in the card before the event.

## 1. The prediction card

One YAML file per card, `research/predictions/<id>.yaml`. It is committed through a PR before the freeze deadline,
and never edited after that. The git commit time is the timestamp, and the file's sha256 goes in
`research/predictions/freeze.sha256` (the lab's pattern). A correction is a new card with a new id, and the old card
is still scored.

```yaml
id: P2026-12-mooncloth-q1            # P<freeze yyyy-mm>-<slug>
stated: 2026-12-15                     # the date it was written and committed (the git time is the proof)
freeze_deadline: 2026-12-20T10:00Z     # PR merged before this time, or the card is void (never back-dated)
event: none (drift, quarter)           # calendar.yaml id when an event drives it, e.g. spring-2027
question: >
  Where will Mooncloth trade on house 114 in the first week of March, relative to mid-December?
target:
  goods: [Mooncloth]                   # in-game names; ids resolved and written by `predict freeze`
  houses: [114]                        # 114 primary; a list pools houses (section 2)
  column: min_med                      # a daily-row column (store.DAILY_COLUMNS); min_med = median hourly lowest
  base_window: [2026-12-11, 2026-12-13]    # market days (10:00 UTC start), already closed at freeze
  target_window: [2027-03-01, 2027-03-07]
  window_stat: median                  # median over the window's valid days
  measure: log_change                  # log(target/base); or `level` (copper) for absolute questions
  against: absolute                    # absolute | control (minus the median log change of the house's control
                                       #   commodities, as in server_lifecycle.rel_changes)
  valid_day: {house_snapshots_min: 18, item_obs_min: 12}   # of 24 snapshots in the day; item listed in >= 12
  min_valid_days: {base: 2, target: 4}
  if_short: extend_target_by_days 3, then VOID   # decided now; a void is counted, never re-targeted
  void_only_if: [item removed or renamed, house merged, column definition changed]   # never "the market surprised us"
horizon_days: 80                       # target window midpoint minus the freeze date
forecast:                              # quantiles of `measure` (log change here); at least 10/50/90
  q10: ~                               # the session writes these; numbers only once the baselines are frozen too
  q50: ~
  q90: ~
  p_up: ~                              # optional: P(measure > 0), scored with Brier
reasoning: >                           # the outside view first: reference class, then what this event adds
  Reference class: ... Inside view: ...
baselines:                             # frozen with the card, computed by the grader at freeze time
  - no_change                          # median 0, same quantile spread as the card (isolates location)
  - no_change_spread                   # median 0, spread from the reference class (section 2)
  - priors                             # what config/priors.yaml at the freeze commit implies for this window
  - analog: raids-dec9                 # optional: the measured response to a past event of the same type
grader: {script: research/predictions/grade.py, sha256: <64 hex>, commit: <sha>}
decision: >                            # what the owner would do differently, and its size in gold
  If q50 < -0.25: do not buy Mooncloth for the alt's gear before March; craft it from cooldowns and sell.
  Worth to him: about <n> cooldowns x <price> (filled in at freeze from the base window).
worth_10g: yes                         # the audit's bar; the card says why
score_on: 2027-03-08                   # first session date after the target window closes (+ if_short days)
```

Rules for the fields:
- **The target is computed from daily rows only**, so any copy of the data branch can recompute it. It has one
  column, one window statistic and one measure. No "or".
- **Freeze after the base window closes, and before the target window starts by at least half the horizon.** A
  card's lead time is recorded and reported. A card frozen inside its own target window is not a prediction.
- **Quantiles are on the log scale.** Log change keeps a 1s herb and a 40g flask comparable (scoringutils
  recommends logging multiplicative quantities before scoring). For `measure: level` the grader takes logs
  of the copper prices.
- **The decision line is required.** A card that changes no decision is research and goes to AGENDA, not here.
  This puts the Dec 11 reset rule ("every study names the decision it would change and the date it is read") into
  the card's fields.

## 2. Scoring

**The score for one good (lower is better): the weighted interval score (WIS) on log change.** With a median and
one 80% interval, WIS = (1/3)|y - m| + (1/15)·IS₀.₂, where IS₀.₂ = (q90 - q10) + 10(q10 - y)·1[y<q10] +
10(y - q90)·1[y>q90] (Bracher et al. 2021). That equals the mean of the doubled pinball losses at 0.1/0.5/0.9,
which is the CRPS approximation `backtest._errors` already uses, so the new code adds nothing new to the
arithmetic. WIS is proper, it rewards a sharp band that still covers the outcome, and it does not blow up the way a
log score does when the outcome falls outside the band.
A card with `p_up` also gets a Brier score, (p - 1[y>0])². This is reported, never the headline.

**The score for one card: median over its goods of log(WIS_card / WIS_baseline), per baseline.** Below 0 means
the card beat that baseline. A log ratio keeps one wild good from deciding the card. The headline baselines:
- `no_change` uses the card's own spread centred on zero. The two forecasts then differ only in the median, so the
  ratio measures whether the card knew the direction and size. It is the fairest "prices stay the same" test.
- `no_change_spread` is centred on zero with the 10/90 spread of the reference class: same-horizon log changes of
  the same goods in the archive, or of the Auctionator backfill scaled by sqrt(horizon) while the archive is short.
  The scaling is frozen. This baseline tests whether the card's band width was honest.
- `priors` is what the project already assumes (`lifecycle_drift_per_week` and event responses at the freeze
  commit). Beating no-change but not priors means the card added nothing to the config.
- `analog` is the measured response to the last event of the same type (for example, Dec 9's raid run-up scaled to
  the spring raids). This is the superforecasters' reference-class step, written as a forecast so that it is scored.

**Calibration across cards** (Murphy's reliability term, in a form usable on few cards): count where each outcome
fell (below q10, inside, above q90). Expected counts are 10/80/10%. Report the binomial 90% range. Do not fit a
Brier decomposition before about 50 binary cards, because Murphy's terms need hundreds of cases (Wilks: n > 1000
for rare events).

**Pooling goods and houses inside one card.** Goods in one window share the market's weather: B1 found that every
house moves together, and LC baskets move as one. So **the card is the unit of evidence, and goods are not.**
- Inside a card, the reported score is the median over goods, with `day_cluster_ci` over goods×days as a
  description only. It is never counted as n independent tests.
- Across cards, test the per-card scores: a t-interval on the card means with K-1 degrees of freedom, which is the
  Ibragimov-Müller cluster t-test. It stays valid with few clusters when the clusters are independent. Cards whose
  target windows overlap and whose goods or houses overlap are merged into one cluster first ("one window, one
  vote"). The panel Diebold-Mariano work (Qu/Timmermann) shows such group tests over-reject when clusters
  correlate.
- `sequential_verdict` on the per-card scores with a scale stated in advance (|log ratio| ≤ 1) is a reason to look,
  not a claim (AGENDA rule 7 unchanged).
- If the record is ever read as a series of score differences over time, use the Diebold-Mariano test with the
  Harvey-Leybourne-Newbold small-sample correction (t with T-1 df), not the normal approximation.

**Missing data**, decided before:
- A day is valid for a house when the house has ≥ 18 of 24 snapshots and the item is listed in ≥ 12 (`obs`).
- A window is scored when it has at least `min_valid_days` valid days. Otherwise it is extended once by the stated
  days, and after that the card is VOID.
- A good that has no valid window on a house drops out of that house. A card with under half of its goods scored is
  VOID.
- Voids are counted and printed with every summary (the void rate is part of the record and ties to the audit's 90%
  full days).
- Market surprises (a hotfix, a buff, a ban wave) never void a card. They are misses.

**Verdict vocabulary** (one line per card; the grader prints exactly one of these):
`BEAT` (score < -0.05 against no_change) · `TIE` (-0.05 to +0.05) · `LOST` (> +0.05) · `VOID (<reason>)`,
followed by the coverage word `inside | below q10 | above q90` and the scores against the other baselines.
For the whole record: `SKILL SHOWN` (cluster t-interval of card scores against no_change entirely below 0, and
below 0 against priors too) · `NOT YET` · `NO SKILL` (interval entirely above -0.05 after 16 clusters).

**Grader discipline** (the posting-rule lesson):
- `grade.py` ships with self-tests run in pytest. They check that the no-change card scores 0 against no_change
  exactly, that a perfect card scores WIS 0, that hand-worked WIS cases match, that a void window gives VOID, and
  that the result does not depend on the order of goods.
- The card records the grader's hash. A later grader version (v2) never overwrites anything: `grade.py --all`
  prints every card under the card's own grader and under the newest one, side by side. When they disagree, a
  dated line in `research/predictions/LOG.md` says which one stands and why. A demonstrated bug in the old grader
  is the only reason to switch.
- The grader also checks the reference itself: it recomputes the base window from today's data branch and flags
  any difference from the value frozen in the card (a rewritten daily row is a data incident, not a score).

## 3. Power: when "beats no-change" becomes a claim

The audit asks for 4 scored cards by Mar 1 that "beat no-change on most". That bar measures whether the process
runs. It is not a skill claim. With 4 cards and no skill at all (each a coin flip), the chance of beating no-change
on 3 or more is 5/16 = 31%, and on all 4 it is 1/16 = 6%.

How many cards a claim needs: let s = the per-card score (median log WIS ratio against no_change), with spread σ
across cards. With a 90% two-sided interval and 80% power, K ≈ ((1.645 + 0.84)·σ/δ)² + 2 (the +2 is a rough
small-K t correction).
- Strong skill, δ = 0.20, σ = 0.30: K ≈ 6.2·2.25 + 2 ≈ **16 independent cards**.
- Modest skill, δ = 0.10, σ = 0.30: K ≈ 56 + 2 ≈ **58 cards**, out of reach for a year of quarterly events.

Why pooling goods does not rescue this: with m goods in one card and an intra-card correlation ρ between their
scores, the effective count is m / (1 + (m-1)ρ). With 20 goods and ρ = 0.3 that is 20 / 6.7 ≈ **3 goods'
worth**, no matter whether the card holds 20 goods or 200. A common market move in the window (ρ → 1) makes
it 1.

What follows:
- Plan for **12-20 cards a year**. That is about 4 per quarter, spread over independent windows and kinds of good.
- Do not claim skill before about 16 clusters. Before that, report the running cluster t-interval and say "not yet".
- Get power from more independent windows, not more goods per window. Staggered windows (Mar, Apr, May, Jul) and
  different kinds (cloth, raid consumables, enchanting mats, leveling goods) are what add evidence.
- Measure σ honestly. Once the archive has a quarter of history, run `days_needed`-style arithmetic on the first
  8 cards' scores and print the cards needed in every summary.

## 4. Play calls (advice to the owner)

A play call is a card with an action, a default, and a value computed from the same daily rows.

```yaml
id: C2027-01-raid-kit-week
kind: play_call
call: Buy the first raid's kit (6 Greater Fire Protection, 10 Mongoose, 10 Giants...) in market days Jan 18-20.
default: Buy the same kit on the day before the raid night (the owner's stated habit, from his reply or his log).
decision_date: 2027-01-18
quantities: {Greater Fire Protection Potion: 6, Elixir of the Mongoose: 10, ...}   # fixed at the call
value_rule: sum_q q * (price_default_day - price_call_days)   # min_med, house 114, copper; 5% cut where he sells
ex_ante: {q10: ~, q50: ~, q90: ~}       # the call's own value forecast in gold, WIS-scored like any card
alternatives: [buy_on_call, buy_default, buy_split_half]       # the set regret is measured over
followed: from_addon_log                 # purchases in the window (mail Amount Paid), set by the grader
grader: {script: research/predictions/grade.py, sha256: ...}
```

The scores, all computed from market rows whether he followed the call or not:
- **Counterfactual value** = value(call) - value(default) at realized prices. This is the cost-loss idea from
  weather forecasting: advice is worth what it saves against the action taken anyway. A default that is a straw man
  ("never buy") is refused at review, because the default must be his stated habit.
- **Regret** = the best alternative's value in hindsight minus the call's value. Over many calls this shows whether
  the calls pick well among the options he really has.
- **Realized value** applies only when the addon log or mail shows he followed. It is reported separately, never
  mixed with the counterfactual (the Dec 11 accuracy gate: gold figures come from his client, a sale or the mail).
- **The ex-ante value forecast** is WIS-scored like any card. A call that said "+15g" and delivered +2g is
  miscalibrated even though it was positive.

Examples of the value rule:
- Mooncloth cooldowns: call "start by date X". Value = number of cooldowns between X and the default start ×
  (Mooncloth min_med on the sell days - 2 × Felcloth min_med on the buy days, or 0 when Felcloth is his own) ×
  0.95.
- Enchanting switch: call "level Enchanting in weeks A-B". Value = default-week mat cost - call-week mat cost of the
  frozen recipe path, priced on min_med.

Only calls whose ex_ante q50 is 10g or more are issued, which matches the owner's "callouts only for large things".
Smaller ones stay as plan lines and are not scored as calls.

## 5. Implementation in this codebase (small, reuse first)

Layout:
```
research/predictions/
  README.md              the rules above in 40 lines
  <id>.yaml              cards and calls (never edited after freeze)
  freeze.sha256          one line per card, appended at freeze
  grade.py               the frozen grader (thin script; logic lives in the package)
  LOG.md                 one dated line per freeze, score, void, or grader disagreement
  scores/<id>.json       the grader's output, written once
src/wowgold/predictions.py   load/validate a card, target values, baselines, WIS, verdicts, cluster t
tests/test_predictions.py    the grader self-tests (section 2)
```

Steps:
1. Move server_lifecycle's `daily`, `window_price` and `rel_changes` (the control) into
   `src/wowgold/predictions.py` as `window_value(store, house, items, days, column, stat, valid_day)` and
   `control_change(...)`. server_lifecycle.py keeps its frozen numbers: do not edit it, and add a test that the
   new function reproduces its M1 inputs on the test fixture.
2. Add `wis(q10, q50, q90, y)` and `pinball` next to `backtest._errors`. Import them there too, so the CRPS
   column and the cards share one formula. Add `card_score`, `verdict` and `cluster_t` (reuse
   `research_stats.t_ppf`).
3. Add the card schema with validation: required fields, dates in order, freeze deadline after base window,
   decision present. Reuse `configcheck`-style messages.
4. Add the CLI: `wowgold predict check <card>`, `predict freeze <card>` (resolves ids, computes the base values and
   the baselines' quantiles from the data branch, writes them into a `frozen:` block, appends the sha256, refuses
   after the deadline), and `predict score <id>` (refuses before `score_on`, writes `scores/<id>.json` once, never
   twice, like board.py).
5. Add the reference-class spreads: a function that returns the 10/90 quantiles of same-horizon log changes for a
   set of goods from the archive or the backfill, frozen into the card at `predict freeze`.
6. Add the play-call grader: value rule, alternatives, regret, and a followed flag from `ledger.bet_book` and the
   addon log purchases. It is the same `score` entry point.
7. Add `predict summary`: the record table (card, lead, verdict, coverage, against priors), the void rate, the
   cluster t-interval, and the cards needed. One line goes to STATUS.md and the weekly gold scoreboard; Discord
   gets only a scored card worth 10g or more.
8. Schedule: each card's `score_on` becomes one scheduled session (as LC1-LC4 have). The session scores, appends to
   LOG.md and opens nothing else.
9. Write the first four cards (section 6) by Dec 20, the Dec 11 research budget date, and score the first in
   March. Each card gets one red-team read before its PR merges.

## 6. Candidate first predictions (no numbers; baselines are being measured elsewhere)

1. **Mooncloth, 114, absolute:** median `min_med` in market days Mar 1-7 against Dec 11-13. This decides when to
   start cooldowns versus buying.
2. **Mooncloth margin:** Mooncloth minus 2 × Felcloth, 114, absolute, Mar 1-7 against Dec 11-13. The value of a
   cooldown, which sets the Tailoring-return play call.
3. **Raid consumables after the unlock:** the `raid_goods` basket against the control, 7 houses, Mar 1-7 against
   Dec 12-14. This continues LC4's question at a quarter horizon and decides when to stock the raid kit.
4. **Spring raid run-up (spring-2027, Apr 7):** the raid consumables and fire-resistance basket, 114 against the
   control, Mar 24-30 against Apr 8-14. This decides whether to buy the kit before or after the unlock.
5. **Enchanting mats:** Large Brilliant Shard, Illusion Dust, Greater Eternal Essence and the leveling dusts, 114,
   absolute, Feb 15-21 against Dec 11-13. This decides when the Enchanting switch is cheapest.
6. **Hardcore launch (no date yet; "winter") on Normal:** the leveling-route basket (`power_leveling_routes.csv`) against the
   control, 114 and pooled, the second week after launch against the week before it. This decides whether to sell his gathered leveling mats
   before or after.
7. **The server's price level (inflation):** the median log change of all control commodities, 114, Jun 1-7
   against Dec 11-13. This decides whether gold saved for the epic mount (~1,100g) loses value against goods.
8. **His gathering mats** (the herbs, skins and fish he farms at 60), 114, absolute, Apr 1-7 against Dec 11-13.
   This decides between selling as he goes and holding for the spring raid.
9. **Summer update (summer-2027, Jul 14):** Tailoring and Enchanting mats against the control, Jul 21-27 against
   Jun 30-Jul 6, a 7-month lead. This decides whether to sell profession stock before the update.
10. **Black Market cap:** P(Arcane Crystal's Mar 1-7 median is within 10% of its fixed 50g ceiling), a Brier-scored
    binary card. It tests whether capped goods are worth holding.

Sources: Gneiting & Raftery 2007, strictly proper scoring rules (apps.dtic.mil/sti/pdfs/ADA459827.pdf); Bracher,
Ray, Gneiting, Reich 2021, interval format and WIS (arxiv.org/abs/2005.12881); Bosse et al., scoringutils:
log-transform, pairwise relative skill (arxiv.org/pdf/2205.07090); statsmodels `diebold_mariano_test`, HLN
correction; Qu/Timmermann et al., panel Diebold-Mariano and cluster tests under cross-sectional dependence
(rady.ucsd.edu/_files/faculty-research/timmermann/Panel_DM.pdf); Brier score and Murphy decomposition, sample-size
notes (en.wikipedia.org/wiki/Brier_score); Metaculus scores FAQ, log/baseline/peer scores
(metaculus.com/help/scores-faq/); AI Impacts on Good Judgment Project practices, reference classes first
(aiimpacts.org/evidence-on-good-forecasting-practices-from-the-good-judgment-project/); NOAA EMC, cost-loss
economic value of forecasts (emc.ncep.noaa.gov/gmb/ens/target/econ.html).
