# Winter Veil 2026: a pre-registered test of the holiday priors (frozen Dec 14, 2026)

Script: `research/studies/winter_veil_test.py`. Frozen predictions: `research/studies/winter-veil-2026/frozen.yaml`
(derived numbers only), hashed in `research/studies/winter-veil-2026/freeze.sha256` (check it with
`cd research/studies && sha256sum -c winter-veil-2026/freeze.sha256`). The git commit time of this file is the
timestamp of the freeze. **Nothing in `src/` or `config/` changes.** This is a test of the assumptions as they
stand; the result becomes a research update only through the owner's accept/ignore.

## Why now

Winter Veil (`config/calendar.yaml` `winter-veil-2026`) opens 2026-12-15 14:00 UTC and ends 2027-01-02 14:00 UTC.
The gifts (`winter-veil-gifts-2026`) arrive Dec 25. At the freeze (Dec 14, about 14:30 UTC) nothing of the
holiday on Forever has been observed. The two studies of Dec 14 (`2026-12-14-interval-widths.md`,
`2026-12-14-step-engine.md`) both found that event goods' bands were too narrow, and that an event multiplier
learns only after its event. This is the cleanest out-of-sample test of an event prior the project will get this
year: the predictions, bands, windows, outcome and verdict rule are fixed here before any outcome exists.

## What the priors say (config/priors.yaml `event_types.holiday`, read, not changed)

| tag | runup | lead | peak | persist | decay | sd | goods in the universe |
|---|---|---|---|---|---|---|---|
| `holiday_winter_veil` | +0.30 | 2 d | day +3 | 0 | 18 d | 0.25 | Small Egg, Ice Cold Milk, Holiday Spices (group `winter_veil`) |
| `winter_veil_cooking` | 0.0 | 1 d | day +2 | 0 | 10 d | 0.60 | Small Egg |
| `raid_consumable` | +0.04 | 3 d | day +7 | 0 | 14 d | 0.10 | the raid consumables (169 on 114) |

The engine (`forecast.item_effect`) takes the strongest tag per event and sums over events. So:

- The ramp starts at day +1 (peak 3 minus lead 2) and reaches +0.30 on day +3 (Dec 18 14:00), then falls in a
  straight line to zero on day +21 (Jan 5 14:00). The priors predict **no run-up before the holiday**.
- Small Egg gets `holiday_winter_veil`'s +0.30, not `winter_veil_cooking`. That tag has runup 0, so it is never the
  strongest, and its sd of 0.6 never reaches a band. patterns.md (item 8) says "proposed a much larger run-up for
  Small Egg (`winter_veil_cooking`)", but the config holds 0.0. This is noted as found, and not changed (rule 5).
- Ice Cold Milk is a merchant good (25c in the item data) and gets the same +0.30.
- Holiday Spices are bought from the holiday merchant and were never listed on any of the seven houses in the
  freeze's days. The freeze has no base for them, so they are not scored.
- The gifts (`winter_veil_gifts`: four Bind on Use pets and six Special Gift recipes) carry no holiday tag, and
  the calendar says "no price assumption yet". They are described only, with no verdict.

Other events in play, which the engine sums in: the Dec 9 raid unlock's decay (raid_unlock: peak day -1, decay 21
days, persist 0.5). This moves the raid consumables far more than Winter Veil does. The January Darkmoon Faire
opens Jan 4, inside the after window. The forecast's other events are in `frozen.yaml: events_in_play`.

Which goods matter in Classic's Winter Veil, for context only (the predictions come from the priors). The
"Treats for Greatfather Winter" quest takes 5 Gingerbread Cookies and 1 Ice Cold Milk, and each cookie is cooked
from a Small Egg and Holiday Spices ([warcraft.wiki.gg: Treats for Greatfather Winter](https://warcraft.wiki.gg/wiki/Treats_for_Greatfather_Winter),
[Gingerbread Cookie](https://warcraft.wiki.gg/wiki/Gingerbread_Cookie), [Warcraft Tavern guide](https://www.warcrafttavern.com/wow-classic/guides/winter-veil/)).
The calendar's notes say the same for Forever.

## Design

**Houses.** The seven Normal houses, 111, 113, 114 (the owner's), 116, 117, 120 and 124, are replications of
one event, each scored by itself. Common shocks do not average out (one patch schedule, one holiday clock). So
the across-house interval is widened by the design effect 1 + (n - 1) rho. Rho is frozen: the median pairwise
correlation across houses of the group's daily path changes on Dec 1-13: winter_veil 0.10, raid_consumable 0.31,
control -0.14 (used as 0).

**Prices.** The data branch's daily rows (kept for good, unlike the 30-day hourly tree). A good is priced on a
market day when it was listed in 6 or more snapshots, and when the house had 12 or more snapshots that day. The
price is `min_med`, the median of the day's hourly lowest buyouts. Nothing is collected while the owner's Mac
sleeps, and over the holidays that may happen. A day without coverage is left out, and a window needs 2 priced
days.

**Windows** (market days start 10:00 UTC; days counted from the holiday's start):

| window | market days | event days | the prior's mean effect on its tag |
|---|---|---|---|
| base | Dec 10-13 | -5.2 to -1.2 | 0 |
| alt base (sensitivity) | Dec 3-6 | -12 to -8 | 0 |
| R1 (headline) | Dec 16-19 | +0.8 to +4.8 | +0.19 |
| R2 (headline) | Dec 22-26 | +6.8 to +11.8 | +0.19 |
| R3 | Dec 30-Jan 1 | +14.8 to +17.8 | +0.08 |
| after | Jan 3-6 | +18.8 to +22.8 | +0.01 |

The base is the four closed market days after the Dec 9 unlock night (market day Dec 9 holds the unlock at 23:00
UTC, the raid_unlock prior's peak). Dec 14 was not closed at the freeze, so it is not in the base. The alt base
(Dec 3-6) comes after the Dec 1 hotfix and before the Faire (Dec 7) and the raid week. It is a sensitivity
reading only.

**Outcome.** y = log(window median / base median) of the good, less the house control's median move. The control
is trade goods of level 35+ that carry no tag of any event in play (`event_study.control_good`; `frozen.yaml:
control_excluded_tags`). Each has 20+ units listed in the base and is priced on every base day: 23 to 34 goods a
house, with members and base values frozen.

**Forecasts** (all frozen per house, good and window):

- **priors**: the live engine's event effect averaged over the window's hours, less its average over the base's
  hours, plus the tags' weekly drift (`Priors.weekly_drift`) between the midpoints, less the same for the
  control. The 80% band uses the legacy engine formula, `band_scale * sqrt(rw^2 h + noise^2 + eff_sd^2) * 1.2816`.
  Here band_scale is 1.35. Rw and noise come from the good's own day-to-day volatility against the control on
  Dec 1-13, shrunk halfway to the house median (`VOL_SHRINK`). H is measured from Dec 14 10:00. Eff_sd is
  `forecast.effect_change_sd` from the base midpoint to the window midpoint.
- **no_veil**: the same engine with both Winter Veil events removed. Priors against no_veil isolates the Winter
  Veil part (it matters for the raid basket, where the unlock's decay dominates).
- **no_change**: 0, with the same band minus its event term.
- **analyst**: *the analyst's own call (not the repo's priors; never fed into config)*. It is shown in a separate
  column below.

## The frozen predictions (log move against the house control; 80% band)

The point is the same on every house (the tags are the same). The band varies with each house's volatility, so
the range over the seven houses is shown. `frozen.yaml` holds each house's numbers.

**Small Egg** (base 233c to 1,102c by house; on 114 it is 565c)

| window | priors | priors 80% band (lo / hi range) | no_veil | no_change band | analyst's own call |
|---|---|---|---|---|---|
| R1 | **+0.22** | -0.57..-0.31 / +0.74..+1.00 | +0.03 | ±0.37..0.69 | +0.30 (-0.25, +0.90) |
| R2 | **+0.25** | -0.64..-0.42 / +0.92..+1.14 | +0.05 | ±0.51..0.78 | +0.10 (-0.50, +0.70) |
| R3 | +0.16 | -0.80..-0.60 / +0.92..+1.12 | +0.08 | ±0.63..0.86 | -0.30 (-1.00, +0.30) |
| after | +0.11 | -0.89..-0.70 / +0.93..+1.12 | +0.10 | ±0.69..0.91 | -0.50 (-1.20, +0.10) |

(Small Egg carries `lowlevel_mat`, whose early drift is +3% a week. That drift is the no_veil column.)

**Ice Cold Milk** (base 26c to 145c; on 114 it is 39c; the merchant price is 25c)

| window | priors | priors 80% band (lo / hi range) | no_veil | analyst's own call |
|---|---|---|---|---|
| R1 | **+0.19** | -0.97..-0.41 / +0.79..+1.35 | 0 | 0.00 (-0.45, +0.45) |
| R2 | **+0.19** | -1.04..-0.53 / +0.92..+1.42 | 0 | 0.00 (-0.45, +0.45) |
| R3 | +0.08 | -1.21..-0.73 / +0.89..+1.36 | 0 | -0.10 (-0.55, +0.35) |
| after | +0.01 | -1.31..-0.85 / +0.87..+1.33 | 0 | -0.10 (-0.55, +0.35) |

**Raid consumable basket** (the median of 142-170 liquid raid consumables a house; band from the basket's own
day-to-day sd)

| window | priors | no_veil (unlock decay + drift only) | the Winter Veil part | analyst's own call |
|---|---|---|---|---|
| R1 | -0.08 | -0.08 | +0.00 | -0.04 (-0.15, +0.07) |
| R2 | -0.13 | -0.16 | +0.03 | -0.07 (-0.20, +0.06) |
| R3 | -0.22 | -0.23 | +0.01 | -0.08 (-0.22, +0.06) |
| after | -0.24 | -0.24 | 0 | -0.08 (-0.24, +0.08) |

**House control** (its own raw move): the priors predict 0, the same as no_change, so this is no test of them. It
measures the holiday's house-wide play-time effect. Analyst's call: +0.02, +0.04, +0.03 and 0.00 in R1, R2, R3
and after.

### The analyst's own call, and why (frozen with the rest; not the priors)

- **Small Egg: the move came early, and it reverses after the holiday.** In the freeze's own base days, Small Egg
  already stood 13-83% above Dec 3-6 on six of seven houses (116 flat; on 114 it went from 4s on Dec 10 to 7s 24c on Dec 13). Players
  front-run the holiday, which the priors' ramp (from day +1) does not allow. So the call is less extra rise than
  the prior's against this base in R2, and a fall below the base once the quests are done (patterns.md item 8:
  holiday goods price up from nothing and then go back).
- **Ice Cold Milk: no move.** Anyone can buy it from a merchant for 25c. The AH price sits above that for
  convenience, and demand for one per character cannot lift it the way it lifts a gathered good.
- **Raid basket: a smaller fade than the unlock prior's.** The raid unlock study (`2026-12-14-raid-unlock-event.md`)
  found the unlock's spike over by Dec 11 evening, with the kit flat since the Dec 11 hotfix. The prior keeps
  decaying for 21 days, so the call has less fade left than the prior does.
- **Gifts** (descriptive, no prior and no verdict): by the after window, each listed gift sits at least 30% under
  its first two listed days from Dec 25.

## What counts as right or wrong (the frozen rule; `winter_veil_test.verdict` / `headline`)

Every forecast is scored on the log scale with the repo's WIS (`backtest.wis`: the median and one 80% interval,
the mean of the doubled pinball losses at 0.1, 0.5 and 0.9). Per group (winter_veil goods; the raid basket; the
control) and window:

- **log WIS ratio**: on each house, log(mean WIS of priors / mean WIS of no_change). The houses are replicates:
  their mean, with a 90% t interval widened by the design effect (frozen rho).
- **coverage**: the share of outcomes inside the priors' 80% band, pooled over houses and goods.
- **sign**: for forecasts of |0.05| or more, a house counts as right when most of its signs match.

Verdict for one group and window:
- **NO TEST** if the priors predict under |0.02| (they are then no_change), or if fewer than 4 houses are scored;
- **WRONG** if the interval lies entirely above 0 (worse than no change), or if coverage is under 50%;
- **RIGHT** if the interval lies entirely below 0, coverage is 65% or more, and the sign is right on more houses
  than it is wrong;
- **UNDECIDED** otherwise.

**Headline: the Winter Veil priors are RIGHT** if the winter_veil group is RIGHT in both R1 and R2. They are
**WRONG** if it is WRONG in either window, and **UNDECIDED** otherwise. R3 and after are reported with their
verdicts but do not decide the headline. The prior puts little there, so those windows test whether the effect
was gone when the prior says it would be.

Reported beside the headline, with no change to it:
- priors against no_veil for the raid basket (is the +0.04 holiday term worth anything?);
- the analyst's call against no_change, by the same rule (a lead for a research update, never a substitute);
- per-good readings (Small Egg and Ice Cold Milk separately);
- the alt base (Dec 3-6): the same scoring with the alt base values. Here the pre-holiday front-run counts as part
  of the move. It is a sensitivity reading that does not change the headline;
- a check that each frozen base value equals the data's (the daily rows do not change once a day has closed).

What a result would mean. A RIGHT headline keeps the prior as is. A WRONG one goes into the next research update
as a finding (with this file as the evidence): a smaller or larger runup, an earlier peak (the front-run), a
Small Egg run-up through `winter_veil_cooking`, or a band too narrow. The owner decides. With two goods on seven
houses, this test is sharp only on a move well away from +0.2. An outcome inside the wide bands will read
UNDECIDED, and that is an honest result.

## Known limits, written before the outcome

- The bands are the **legacy** engine formula, not the v2 level model's empirical quantiles. Rebuilding those for
  a window median was not possible in the time before the holiday. The test is of the priors' point and of their
  event sd on top of a fixed noise band. The same noise band is in no_change, so the comparison is fair.
- Only two goods carry the holiday tag and have a base. Holiday Spices never list, and the gifts have no base.
- The collector sleeps with the owner's Mac. A house-day with under 12 snapshots is left out on every house's own
  terms, and a window needs 2 priced days. Coverage is reported in the scored file.
- The January Faire (from Jan 4) sits in the after window. Its tags are out of the control, and its goods are not
  in the groups.
- The sales count changed on Dec 1 (the buyer's order). Nothing here reads sales.

## How to score (on or after Jan 7, 2027 10:00 UTC, once market day Jan 6 has closed)

```
git fetch origin data && git worktree add datastore origin/data   # or update it
cp -r datastore /tmp/ds_veil
(cd research/studies && sha256sum -c winter-veil-2026/freeze.sha256)   # both OK, or stop
WOWGOLD_DATA=/tmp/ds_veil PYTHONPATH=src python research/studies/winter_veil_test.py --data /tmp/ds_veil --score
```

It writes `research/studies/winter-veil-2026/scored.yaml` and prints the headline and the summary. It refuses to
run before Jan 7 10:00 UTC; `--force-early` makes a dry run into `dry_run.yaml`, which is not the test. Score
once. The freeze refuses to overwrite `frozen.yaml`. A new idea is a new file with a new hash.
