# Red team of rounds 7-9 (Dec 15, 2026): forecast v3 and its shadow, the event-study finder, the coach's call record, the record's rules v2

Scope: what was merged on Dec 14-15 (`forecast_v3.py` and its race, the shadow wiring in `pipeline.py` / `forecast.py`,
`event_study.py` and `research.find_event_studies`, `call_record.py`, `predictions.RECORD_RULES` v2 and its
simulation). Everything was checked against the code and a copy of the data branch (data to Dec 14 07:29 UTC, the
same end the race used). Scripts: `redteam_r79_v3check.py` (a reduced re-run of the race), `redteam_r79_calls.py`
(the call record under other rules, and its flag on a coin), `redteam_r79_record.py` (the record's clusters and how
long 16 take). Derived numbers only.

| id | severity | finding | status |
|---|---|---|---|
| R1 | low | The race lets a past forecast into v3's calibration once its target time has passed, but its actual is the median of snapshots up to 3 h 5 min after the target, so up to about 3 h past the origin. Measured: a strict guard moves the ratios by at most 0.0013. | noted; numbers stand |
| R2 | info | Headline reproduced with the race's own stage 1 on a fresh work directory: house 114 0.958 / 0.970 / 0.997, house 117 0.977 / 0.979 / 0.993 (table 2, to the third decimal). Same rows (0 unpaired), same actuals, same horizons for both engines. | checked |
| R3 | medium | The held-out guard is weak, as the author says: three rounds, with round 1's held-out numbers seen before round 2. The time-split guard reuses the same days, and no data after Dec 14 07:29 existed to test on. At +7 days v3 ties in WIS but covers 75-76%, under v2's 78-79% and the 80% target. | proposal P1 |
| R4 | medium | The live shadow logs +14 and +30 days, which the race never scored. `hbin_of` put them in the +7 days' calibration bin, so their wide residuals (scale extrapolated from the 7-day lag) would widen the +7 days' band. The shadow would then not be the engine that was raced. | **fixed** (`forecast_v3.hbin_of`, own bin over 10 days; `tests/test_forecast_v3.py::test_long_horizons_calibrate_apart_from_the_seven_day_bin`). The race is unchanged: it has only +1/+3/+7 |
| R5 | low | `persist` is proposed as the kept level divided by the runup, even when the proposed runup has the other sign. On Dec 14 data, pre_raid_bis went from -1.5 to +2.5 for about the same kept level. | **fixed** (not proposed across a sign change; `test_persist_is_not_proposed_across_a_sign_change_of_the_runup`) |
| R6 | medium | `lead_days` is proposed when the fitted run-up starts inside or before the base bins. Such a lead is censored: the base sits on the rise, and any longer lead fits about as well. raid_consumable (start -11 with base -12..-10) gave 14 to 13, and farm_herb (start -13.5, before the data) 10 to 12. The grid stops at 14, and hi90 ran past it. | **fixed** (not proposed, "not identified"; `test_a_lead_whose_run_up_starts_in_the_base_is_not_proposed`) |
| R7 | medium | The finder re-proposes paths that a pending session finding already patches. On Dec 14 data, 7 of its 9 findings land on paths of R20261214-0945-05..09 with other values. `apply_update` has no stale-`old` check, so whichever is accepted last wins silently. | **fixed** (`research._pending_paths`: a path, or a whole entry above it, held by a pending finding is left alone; `test_a_path_a_pending_finding_already_patches_is_left_alone`). After the fix: 2 findings, 3 ops |
| R8 | medium | The "once per (event, tag, parameter)" state is the committed `research/updates/*.yaml`, so it survives a fresh clone and the weekly CI run. A session run that discards its file leaves no trace. But the rule freezes the first and thinnest measurement. The finder first reads raids-dec9 with bins to day 3, so decay (prior 21 days) is measured on 3 days after the start, and that window includes the Dec 11 hotfix, which is not on the calendar and took a third of the rise. No later run with the full window can propose that parameter again. | proposal P2 |
| R9 | low | A timing parameter's point is the houses' median, but its interval is centred on their mean. For raid_consumable's lead the median is 12 and the interval 5.1-12.9 (centre 9). | proposal P3 |
| R10 | low | The control is chosen on listing presence in 85% of all bins, after the start included. That is selection on survival, not on price, but not strictly causal. | proposal P3 |
| R11 | info | Shrinkage: sd^2 / (2 sd^2 + se^2) is the right weight for one event's measurement of the type's mean when the between-event spread equals the prior's sd. It is at most a half. The gate (the houses' interval excludes the prior) asks whether this event differs, not whether the type does. With the cap that is conservative enough. | checked |
| R12 | medium | Call record: HOLD counts as right only if the price rose more than the 5% auction cut. The cut is paid whether he sells now or later, so it cancels. The rule's own HOLD threshold is +3% a week, so a hold whose trend runs exactly as called is scored wrong. Today this changes 1 call (20 to 21 of 28). | proposal P4 |
| R13 | medium | The sell-or-hold record is entirely in-sample: calls of Dec 5-7, scored on Dec 5-13, by a rule whose thresholds were set on data to Dec 12-13 (the Dec 14 red team's MIN_T and PENNIES included). Only the kit rule is labelled in-sample. | proposal P4 |
| R14 | medium | The "unreliable" flag (wrong more often than right, 12+ calls on 5+ days) is a majority vote on 5-14 effective observations, since one day's calls share one market. Simulated with all of a day's calls moving together: a no-skill call type is flagged in 39-51% of windows, a call right 60% of days in 16-29%, and the flag flips on 6-15% of days. Each flip is a callout. | proposal P5 |
| R15 | low | The kit rule's flag has nothing to drop. No code gives the evening advice (it lives in the study), yet the callout says "the page does not make that call". | proposal P5 |
| R16 | info | Demotion is complete: the page (`sell_lines`), the coach callouts (`call_record.falling`), the Discord card's "Sell on your next trip" and the hourly sell callouts (`held_goods`: a demoted row's call is not in `CALL_WORDS`). | checked |
| R17 | info | The call record is causal for prices: assess runs on rows of days before D, and forward prices start at D. Tags, goods and calendar are today's, as in the studies. | checked |
| R18 | info | RECORD_RULES v2 changes no per-card grade: 3,000 of 3,000 `score_record` outputs are byte-identical under v1 and v2 on random outcomes for the 15 frozen cards. | checked |
| R19 | **high** | The record's rules v2 as implemented are not the rule simulated. Simulated rule (e) counts one cluster per (house, freeze day). The code also keeps v1's link, so cards whose target windows overlap on a shared house merge, and every card is on 114. Today the 15 cards are 1 cluster under v2 (7 under v1). Forward from Jan 4, 2027, one card per freeze day on 114 with horizons drawn from the 15 cards': 16 scored clusters come about Mar 2028 under v1, and about Jul 2028 (2 freeze days a month) or May 2028 (4 a month) under v2. With one freeze day a month and two cards, v2 never gets there by 2031 in 18 of 40 runs, because random 7-day target windows chain together. | proposal P6 |
| R20 | low | Latent: for an `against: control` card, v2's standstill centre ignores the control's move between the base and the freeze. No frozen card is one; the write-up says so. | proposal P6 |
| R21 | low | The shadow's log size: `learn/forecasts_v3` comes to about 50 MiB a month (v3's six columns and `model`), past the 40 MiB health warning and GitHub's 50 MB one. The live log with `model` is about 36 MiB. | proposal P1 |
| R22 | low | `site/app.js` `shadowCard` says "The v2 model runs beside the live one" whatever the shadow is. With `forecast.shadow: v3` it says the wrong engine. | proposal (site not edited) |
| R23 | info | Shadow wiring: v3 beside v2 reuses the live (summary, points), and `forecast_v3.apply` copies both, so live output cannot change. A test checks that the live files are byte-identical. Calibration comes from `learn/scores_v3`, which is scored only after target + 3 h (causal). Every reader of forecasts and scores (arena, signals, research, cli, site) reads by key. The month-end gzip covers forecasts_v3 and _legacy. `shadow-report` pairs on (item, label, market day made), so if the shadow failed in the run that logged the live set and ran later that market day, a pair comes from two runs. | checked |

## Fixes

- `src/wowgold/forecast_v3.py`, `hbin_of`: bins up to 2 / 5 / 10 days / longer. The +7 days' quantiles no longer read the
  +14/+30 rows (R4). The race's numbers are unchanged, since it scores only +1/+3/+7.
- `src/wowgold/research.py`, `event_study_proposals` and `find_event_studies`:
  - a lead whose fitted run-up starts before the base bins end is "not identified" (R6);
  - persist is not proposed across a sign change of the runup (R5);
  - `_pending_paths` reads every pending finding of every update, and a path it holds (or an entry above it) is not
    proposed again by the finder (R7).
- Tests: `tests/test_forecast_v3.py` (1 new), `tests/test_event_studies.py` (3 new). The R4, R5 and R6 tests fail on the code
  before the fixes. R7's needs the new function.

On a copy of the Dec 14 data the finder's update went from 9 findings with 22 ops to 2 with 3: pre_raid_bis runup
0.06 to -0.08 and decay 45 to 9, and farm_elemental decay 21 to 9. Every other path is held by a pending finding of
update 20261214-0945. pre_raid_bis's lead and farm_elemental's lead read "not identified". pre_raid_bis's persist
reads "the runup changes sign".

## Proposals (the owner decides)

- **P1 (R3, R21).**
  - Before the shadow starts, write down the rule that would switch it: for example +1 and +3 days, WIS ratio
    under 1 with the day-clustered range below 1, over 14+ forecast days that include the Jan 12 raid week, and +7 days
    coverage at least 77%.
  - Log only +1, +3 and +7 days in the shadow. That is what was raced, and it takes the file to about 30 MiB a month.
  - The shadow is the only clean held-out test v3 will get.
- **P2 (R8).** Let the finder measure a tag only once its window has closed: data to min(prior peak + decay + 3,
  35 days, the next event). Or key "proposed once" by the window end, so a fuller window may propose again. Put the
  Dec 11 alchemy hotfix on the calendar with the goods it named, so its step is not read as the unlock's decay.
- **P3 (R9, R10).** Centre a timing interval on the same statistic as its point. Choose the control on presence in the
  base and pre-window bins only.
- **P4 (R12, R13).** Judge HOLD on the week's end above p0. If a margin is wanted, state it as a margin and not as the cut.
  Label the sell-or-hold record "in-sample" for calls made to Dec 14, as the kit line already is, with a fresh count
  from Dec 15.
- **P5 (R14, R15).**
  - Flag a call type only when its day-clustered hit range (`hit_range`, already computed) lies below 50%.
  - Give the flag hysteresis: it stays on until the range's lower end is back above 50%. Without it the flag flips and
    sends a callout each time.
  - For the kit rule, word the callout as "the evening rule has been wrong lately" (nothing is withheld).
- **P6 (R19, R20).**
  - Re-run `record_rules_sim.py` with the implemented clustering (overlap links kept under v2) before the owner chooses
    v1 or v2.
  - Put future cards' target windows on a fixed grid of non-overlapping weeks on 114. With random horizons the
    windows chain and the count stalls.
  - Give the honest date of a first verdict (2028 at the current pace) wherever "the first score Feb 25" is quoted.
  - Before the first control card, read the standstill against the control's change to the standstill day.

## Evidence

### Forecast v3 (R1-R4)

`redteam_r79_v3check.py /tmp/ds --archives /tmp/arch_v3 --houses 114 117`: stage 1 is the race's own (`stage1_house`),
then v3 with `forecast_v3.DEFAULT_OPTS`, as raced and with the strict guard (a past row enters the calibration only
once target + 3 h 5 min <= origin).

| house | horizon | rows | v3/v2 as raced (90%) | strict guard | inside v2 / v3 |
|---|---|---|---|---|---|
| 114 | +1d | 17,698 | 0.958 (0.941-0.974) | 0.959 | 79% / 78% |
| 114 | +3d | 16,498 | 0.970 (0.956-0.983) | 0.970 | 78% / 77% |
| 114 | +7d | 9,860 | 0.997 (0.994-1.001) | 0.996 | 79% / 75% |
| 117 | +1d | 12,731 | 0.977 (0.969-0.985) | 0.977 | 79% / 78% |
| 117 | +3d | 11,724 | 0.979 (0.971-0.985) | 0.979 | 79% / 78% |
| 117 | +7d | 6,934 | 0.993 (0.986-0.997) | 0.993 | 79% / 76% |

v2 rows with an actual: 44,056 (114) and 31,389 (117). Both have 0 without a v3 row, so the comparison is on
identical rows. The pooled four-house ratios (0.974 / 0.981 / 0.996) were not recomputed here: two of the four
houses match the write-up to the third decimal, and the pooling code is the same.

Causality otherwise holds:
- `realized_scale` drops rows after the origin, and its smoothing is a trailing median.
- `fit_calibration` drops targets after the origin.
- The price-level pools use v2's level at the origin.
- The live calibration reads only scored rows, and `score_forecasts` scores only targets before now - 3 h.

### The event-study finder (R5-R11)

`wowgold research run --trigger session --no-news` on a copy of the data (before the fixes; the update file was
moved out of the repository), its nine event_study findings for the Dec 9 raids (window bins -12 to 3, base -12 to
-10, 7 houses, 42 control goods a house):

| tag | ops proposed | what is wrong with them |
|---|---|---|
| raid_consumable | lead 14 to 13, peak -1 to 0, decay 21 to 5 | lead censored (R6); decay on 3 days incl. the Dec 11 hotfix (R8); all held by pending -05 (R7) |
| raid_melee | lead 14 to 12, peak -1 to 0, decay 21 to 6 | held by pending -05 |
| raid_healer | peak -1 to 0, decay 21 to 8 | held by pending -05 |
| raid_tank | lead 14 to 10, decay 21 to 10 | held by pending -05 |
| resist_fire | peak -1 to 0, decay 21 to 5, persist 0.4 to 0.23 | held by pending -07 |
| endgame_crafting | decay 21 to 7 | held by pending -09 |
| pre_raid_bis | runup 0.06 to -0.08, decay 45 to 9, persist -1.5 to **2.5** | persist across a sign change (R5); the whole entry is replaced by pending -08 |
| farm_herb | runup 0.08 to 0.28, lead 10 to 12, peak -1 to -0.5, decay 21 to 8 | lead censored, start -13.5 (R6); held by pending -09 |
| farm_elemental | decay 21 to 9 | remains |

Nothing out of range otherwise. Lead is clamped at 0 or more and decay at 1 or more. Peak stays on the grid (-6 to the
window's end). Persist outside 0-1 is allowed by the profile (the prior itself has -1.5), but its ratio is unstable when
the runup is near the 0.05 floor.

### The call record (R12-R16)

`redteam_r79_calls.py /tmp/ds --as-of 2026-12-14`: 41 calls on 3 decision days (Dec 5-7). As built: sell each day
10 of 13 and hold 20 of 28, the STATUS numbers. Re-scored:

| rule | sell each day | hold |
|---|---|---|
| as built (hold: +5% "cut") | 10 of 13 | 20 of 28 |
| hold above p0 (no cut) | 10 of 13 | 21 of 28 |
| a +-3% dead zone, both | 9 of 10 | 20 of 26 |
| judged at two weeks | none closed yet | none closed yet |

Of the 28 holds, 21 rose, and 1 of them by under 5%. A median of 4 sell-each-day calls and 9 hold calls fall on one day.

The flag on a coin: all of a day's calls are right or wrong together (the extreme of shared weather), and the flag is
read on 10 sliding windows.

| right per day | days in the window | share of windows flagged | days the flag flips |
|---|---|---|---|
| 50% | 7 / 14 | 51% / 39% | 15% / 10% |
| 55% | 7 / 14 | 40% / 26% | 15% / 8% |
| 60% | 7 / 14 | 29% / 16% | 13% / 6% |

### The record's rules (R18-R20)

`redteam_r79_record.py`: the 15 frozen cards, all on 114, all frozen in market day Dec 13.

- Score files are identical under v1 and v2 (3,000 of 3,000).
- Clusters: v1 7 (sizes 9, 1, 1, 1, 1, 1, 1), v2 1 (15). The median horizon is 145 days.
- The future, 40 runs a scenario: from Jan 4, 2027, cards on 114 at each freeze day, with horizons drawn from the 15
  and a 7-day target window. The first month in which the scored cards make 16 clusters, as `cluster_groups`
  implements them:

| freeze days a month, cards each | v1 | v2 |
|---|---|---|
| 1, 2 cards (one monthly coach run) | about Mar 2028 | never by 2031 in 18 of 40 runs |
| 2, 1 card | about Mar 2028 | about Jul 2028 |
| 4, 1 card | about Jan 2028 | about May 2028 |

The record_rules write-up's "16 separate (house, freeze day) groups" is a lower bound. On one house the overlap link
binds first.

## Done (Dec 15, later): P2 to P5, the method parts

**P2 (R8): a tag is read once, when its window has closed** (`event_study.tag_window_close`, `study_event`). Not
before the prior's peak + decay + 3 days, or the houses' fitted peak + decay + 3 when the fit runs later (the window
is then read once more on the longer span), at most `MAX_WINDOW` and before the next event that moves the tag. A decay
the fit puts past the window's end is "not identified" and not proposed. Chosen over letting a later, fuller run
supersede the first: one event is one draw of its type, so it is measured once; a second proposal for the same event
after the first was accepted would move the prior twice on the same evidence. `MAX_WINDOW` falls from 35 to 21 days:
the hourly tree keeps 30, and a window read up to a week after it closes still needs the hours of bins -2 to 0
(daily rows fill only the base). A study whose hours around the start have left the tree says so and reads nothing.
On a copy of the Dec 14 data the finder proposes nothing (before: farm_elemental decay 21 to 9 on bins -12 to 3).
Every raids-dec9 tag waits for full bins to day 21 (data to Dec 31 23:00 UTC); crafted_tier_mat (prior peak day 21)
is never read. A research run between Jan 1 and about Jan 7 reads the raids; after that the start's hours are gone.
Still open: the Dec 11 hotfix is not on the calendar, so the Jan 1 reading will fold its step into the raids' decay.

**P3 (R9, R10).** Every parameter's point is the mean of the house fits, the statistic its interval is centred on
(persist: the mean kept level over the mean runup); the median stays beside it. A bootstrap of the median over seven
houses was the other choice: on grid-valued fits it is lumpy and often of zero width, which the design effect cannot
widen. The control goods are chosen on their listings before the start only, in the finder and the study.

**P4 (R12).** HOLD is right when the week's end is above p0. Its gold is now a 7-day hold sold at the week's end,
against selling on a random day of that week (it was a 14-day hold, while the call was judged on 7 days). On Dec 14
data: hold 21 of 28 (was 20), sell each day 10 of 13; the hold's gold, -98c a unit on 28 calls over 3 days, is the
first figure it has had (the 14-day one had none closed).

**P5 (R14, R15).** The flag reads a day-clustered 90% range of the recent hit rate: the 21 days cut into three 7-day
blocks, a t interval over the blocks' shares (`call_record.block_range`). It goes on when the range's upper end is
under 50% and off only when its lower end is over 50%. It needs 12+ calls (the kit: 10 days) in two blocks or more.
The state is replayed day by day, so nothing is stored. The moving-block `hit_range` was not used: on two or three
weeks its blocks overlap so much that, for a coin, its upper end fell under 50% in 16% (independent days, 21) to 28%
(overlapping weeks, 14) of windows, against 5% nominal. Batch means: 5% to 11%. The kit rule's callout now says the
evening rule has been wrong lately and that nothing on the page changes; a sell-or-hold callout says its goods read
"not called" until the range's lower end is back above 50%.

`redteam_r79_calls.py --flag-sim`: 3 calls a decision day, all alike; 300 series of 120 decision days; one reading a
day. "coin": independent decision days, the window the last d of them. "weeks": one decision day a calendar day,
each judged on the next 7 days of one market, so consecutive days share 6 of 7. Share of days flagged / share of
days the flag flips:

| model, window | right a day | old (majority) | new (blocks, hysteresis) |
|---|---|---|---|
| coin, 7 days | 50% / 60% | 50% / 15%, 29% / 13% | 0 / 0, 0 / 0 (one block: no reading) |
| coin, 14 days | 50% / 60% | 38% / 11%, 14% / 6% | 46% / 4.5%, 20% / 2.9% |
| coin, 21 days | 50% / 55% / 60% | 47% / 9%, 29% / 8%, 16% / 5% | 40% / 1.8%, 22% / 1.4%, 11% / 0.9% |
| weeks, 21 days | 50% / 55% / 60% | 50% / 4.1%, 41% / 4.1%, 32% / 3.7% | 41% / 1.4%, 31% / 1.3%, 21% / 1.1% |
| coin, 21 days | 35% (a bad call) | 92% / 3.4% | 88% / 0.9% |
| weeks, 21 days | 35% | 76% / 3.0% | 73% / 1.2% |

Flips (each one a callout) fall 3 to 6 times. The share of days a call with no edge is flagged falls little, from
about half to about 40%. With both thresholds at 50%, a call that is no better than a coin seldom shows a lower end
above 50%, so once flagged it stays flagged: the flag now means "shown worse than a coin, and not shown better
since". The two other rules, on the same series, for the owner to choose from (coin / weeks, 21 days):

| rule | 50% a day | 60% a day | 35% a day |
|---|---|---|---|
| blocks, no hysteresis (on while the upper end < 50%) | 5% / 7%, 10% / 4% | 1% / 2%, 4% / 2% | 24% / 19%, 24% / 6% |
| blocks, off when the point is back over 50% | 25% / 3%, 26% / 2% | 6% / 1%, 14% / 2% | 77% / 2%, 54% / 2% |

Read as flagged / flips, coin first. Still open: the record's displayed 90% ranges (`range`, `hit_range`) use the
same moving-block bootstrap. They are too narrow on a few weeks of days, are display only, and are unchanged here.

**The Dec 9 study re-run** (`raid_unlock_event.py`, data to Dec 14, archives `arch_v3`): P3's control rule changes it.
P3's intervals do not, because the study prints no timing interval. The main control grows from 37-43 to 44-56 goods
a house, and its path moves by a point or two. The tag tables move by 0 to 2 points (the raid kit's peak +102% to
+101%, flask herbs +98% to +97%). The 4-day fits wobble on the grid, as before (not identified at 4 days). The broad
control (every good with no raid_unlock tag) changes most. It grows from 300-500 to 590-3,400 goods a house, and its
day -1 rise falls from +15-24% to +6-15%. So the variant read against it rises: raid consumable +21% to +29%, the
other raid tags by 6 to 8 points. The study's conclusion stands: the broad level hides part of the effect, now
less of it.
