# Prediction cards

A card is one question about prices a quarter to a year ahead, written before the event, frozen, and scored once.
The grader is `src/wowgold/predictions.py`; its self-tests are `tests/test_predictions.py`.

## The rules
1. **One YAML file per card**, `research/predictions/<id>.yaml` (`P<yyyy-mm>-<slug>`), committed through a PR
   before its `freeze_deadline`. The fields and their meaning are in the module's docstring and in
   `wowgold predict check`'s messages. Play calls (`kind: play_call`) are rule 14.
2. **The target is computed from daily rows only**: one column, a base window and a target window of market days
   (10:00 UTC start), the median over valid days, one measure (`log_change`, or `level` for one good), read
   `absolute` or against the house's own price level (`control`, as LC1 to LC4). Several houses pool as the mean.
3. **A valid day** is decided in the card: the house was seen for `hours_min` hours or more (its snapshots that day,
   never more than `hours_covered` or 24) and the item was listed in `item_obs_min` snapshots or more. A window needs
   `min_valid_days`; a short target window is extended once by `extend_days`, then the good drops out of that house.
   A card with under half of its goods scored is VOID. Voids are counted in every summary.
4. **Market surprises never void a card.** A hotfix, a buff or a ban wave is a miss.
5. **The forecast** is q10, q50 and q90 on the log scale (copper for `level` cards; the grader takes logs), and
   optionally `p_up`, scored with Brier and never the headline.
6. **The decision line is required.** A card that changes no decision is research and goes to AGENDA.
7. **Freeze**: `wowgold predict freeze <card>` after the base window closes, before the deadline, and with a lead of
   at least half the horizon. It appends a `frozen:` block (item ids, base values per good and house, the grader's
   sha256, the git commit, the lead) and the card's sha256 to `freeze.sha256`. It refuses while the data branch ends
   before the base window's last day, and a good with no base value on any house (Dec 14 red team). Commit both through a PR. The card is
   never edited after that; a correction is a new card, and the old one is still scored.
   **The base window of a new card** (from Dec 14, 2026; this wins over any older instruction, the monthly coach's
   "last two closed full market days" included): five or more valid market days, or the last day seen, and never a
   window that crosses an event or a price move the forecaster has already watched: a base read on a moving day
   hands the card a BEAT it did not earn (REDTEAM-2026-12-14.md R8). Prefer goods and houses the frozen cards do
   not cover: cards sharing a good, a house and a base window are one vote in the record (rule 12).
8. **Score once**: `wowgold predict score <id>` on or after `score_on`. It refuses a card whose file no longer
   matches the one line `freeze.sha256` has for it (line ends read as LF), a card already in `scores/`, and a card
   whose houses' daily rows end before the target window (and its extension) ends: a stale data checkout or a day
   not closed yet waits, it never VOIDs. A rule added to `validate` after a card's freeze is a note in the score, not
   a refusal. There is no `--force`. It recomputes the base window and
   reports any difference from the frozen values as a data incident; the frozen values are the ones scored.
   It also records when the commit that first added the card's hash line was made (`hash_first_committed`), and
   LOG.md says so when that is after the freeze deadline (a back-dated `frozen.at` shows).
9. **The score** for a good is the weighted interval score (WIS, Bracher et al. 2021) on the log scale:
   (1/3)|y - q50| + (1/15)·IS, IS = (q90 - q10) + 10(q10 - y)⁺ + 10(y - q90)⁺, the backtest's CRPS formula. A card's
   score against a baseline is the median over its goods of log(WIS_card / WIS_baseline): below 0 beats it.
10. **Baselines**: `no_change` (no change, the card's own spread), `no_change_spread` (no change, ±
    `baseline_spread`, frozen; `baseline_spread: auto` is resolved at freeze to the 10/90 half-width of same-horizon
    daily log changes of the card's goods up to the base window, a shorter horizon h scaled by √(horizon/h) while the
    archive is short, h stated in `frozen.baseline_spread_ref`) and `priors` (the tag drift of `config/priors.yaml`
    plus the change of the calendar's event effects from the base window's midpoint to the target's, ± the spread
    widened by the forecast's event-effect sd; frozen as `frozen.priors`, never recomputed when scoring; the market's
    own drift is left out). `analog` is not implemented yet.
    Caution (Dec 14): while the archive holds only weeks, `auto` scales 7-day changes of daily medians by
    √(horizon/7), which gave ±1.2 to ±1.9 in log for quarter-to-year cards: a band so wide that beating it says
    nothing. Until the archive covers the horizon, write the spread by hand (0.4 to 0.6 so far).
11. **Verdict** against no_change: BEAT (< -0.05), TIE, LOST (> +0.05) or VOID (reason), with the coverage word
    (below q10, inside, above q90) and the score against the other baselines. Beside it, `standstill`: the verdict
    the card would get had every good stayed at its last valid day up to the last market day closed at the freeze
    (what the forecaster saw; before Dec 14 it read the base window's last day, REDTEAM-2026-12-14b.md S1); a
    BEAT that standing still also earns is said so in LOG.md (Dec 14 red team: a two-day base on a falling day).
12. **The record** (`wowgold predict summary`): cards whose target windows overlap and that share a good or a house
    are one cluster ("one window, one vote"), and so are cards that share a good on a house and the same base window
    (a base read on a moving day moves them all the same way). A card votes its score against no_change, except that
    a BEAT that standing still also earns votes 0 (a TIE: the forecaster had already seen that move). The 95%
    t-interval on the cluster votes (K - 1 degrees of freedom, Ibragimov-Müller) reads NO SKILL (entirely above
    -0.05), SKILL SHOWN (entirely below 0, and `pooled` against `no_change_spread` below 0 where the cards carry
    that baseline) or NOT YET; below 16 clusters it is always NOT YET. `pooled`: log(sum of the cards' mean WIS / the
    same for each baseline), the reading that is proper in the band's width (a median of per-card log ratios rewards
    a band narrower than the forecaster believes). Coverage counts are printed beside their expected 90% ranges
    (10/80/10%). These four changes (Dec 14 red team, R3, R6, R8, R10) were made before any card was scored; by the
    new cluster rule the nine first cards are one vote.
    **Pending, the owner's decision (Dec 15, research/studies/2026-12-15-record-grid.md, which answers the red team's
    R19 and P6):** `RECORD_RULES` in `predictions.py` is `"v1"`, the rule above. Re-simulated with the clustering as
    coded, at two hand cards a month on 114: the first verdict is about Feb-Mar 2028 under v1, with an interval too
    narrow for cards whose spans overlap (3-5% false positives where 2.5% is promised), and about 2030 under `"v2"`
    (research/studies/2026-12-14-record-rules.md: the vote re-centred at the price seen at the freeze, one cluster
    per house and freeze day, exclusive words; 13% of simulated futures not by 2031). The recommendation is `"v3"`:
    v2's vote and words; cards whose spans (the base window's first day to the target window's last, its extension
    included) share a market day are one cluster, whatever their goods and houses; and the card factory's cards
    (rule 16) are a record of their own, which first speaks about late May 2027 if the factory starts Jan 11. Under
    v3 the hand-written cards' record reads NOT YET for years (at a quarter to a year ahead their spans always
    overlap); each card is still graded. No card's grade changes under any setting. Saying yes is the one line
    `RECORD_RULES = "v3"`; `record(scores, rules=...)` reads v1, v2 or v3 at any time. Score files carry `frozen_at`,
    `standstill.per_good`, `span` and `source` under every setting, so a card scored before the decision is read the
    same way after it.
13. **A new grader never overwrites a score.** A change to `predictions.py` changes its hash; a score records both
    the frozen and the current hash. When they disagree on a card, a dated line in `LOG.md` says which stands and why.
14. **Play calls** (`kind: play_call`, scoring.md section 4): `call` and `default` (his stated habit), one `house`,
    `quantities` {good: qty}, `value_rule` `buy_timing` or `sell_timing`, `base_window`, `decision_date`,
    `call_window`, `default_window`, optional `alternatives` {name: window}, `ex_ante` q10/q50/q90 in gold (q50 of
    10g or more), and the card's dates. A window's price is a card's window value. Freeze (base prices) and
    score-once are a card's. The score, in gold: value against the default (buy: Σq(p_default - p_call); sell:
    0.95·Σq(p_call - p_default)), regret against the best window in hindsight, WIS of the ex-ante forecast, and
    GOOD (> +1g), NEUTRAL or BAD (< -1g). `followed` stays `unknown` until a later version reads his purchases.
15. **`wowgold predict summary`** adds the play calls' gold and the next five score dates; `--line` prints the one
    line for STATUS.md.
16. **The card factory** (`wowgold predict factory --month YYYY-MM`, `src/wowgold/factory.py`; read by the record
    only under `RECORD_RULES = "v3"`, so not run before the owner says yes). Each week (base Monday, target Saturday
    and Sunday, frozen from Tuesday 10:00 to Wednesday 22:00 UTC) it writes one card for each good of
    `research/predictions/factory.yaml` that the coach's sell-or-hold rule calls on the Monday, from daily rows up to
    the Monday only, and runs `freeze` on it: `research/predictions/factory/<YYYY-MM>/`, with the month's own
    freeze.sha256, LOG.md and scores. The rule is pre-registered: copied into the month's directory with its first
    card, it cannot change while that month has cards (a new rule starts with a new month). The same data and rule
    give the same cards byte for byte, so any card can be rebuilt from the data branch and checked. A week with no
    run inside its window is logged as missed; the goods without a call are logged with the week. Run it at least
    once inside each week's window; commit the month's directory through a PR. Score with `wowgold predict --dir
    research/predictions/factory/<YYYY-MM> score <id>`.
