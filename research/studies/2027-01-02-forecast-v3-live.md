# Should v3 become the live forecast? (Jan 2, 2027)

_Script: `research/studies/forecast_v3_live.py` (the scored logs on a copy of the data branch, about 15 seconds).
House 114; every forecast scored against a price that came after it was made. v2 (live) and v3 (the shadow since
Dec 14, 2026) are compared on the same 47,460 forecasts, made Dec 15-31. Asked for by the owner on Jan 2 ("push to
further improve our research and analysis"). Derived numbers only._

## In plain words

**v3 is the better forecast, and the strict fallback now costs more than it saves.** v3 keeps v2's median and gives
each good a band from its own recent swings. On what he would see, v3 with the fallback only on HARMS scores 0.78 /
0.83 / 0.90 of "no change" at +1 / +3 / +7 days. Today's setup (v2, strict fallback) scores 0.87 / 0.92 / 0.96. So
the typical miss, band included, is about 10% smaller.

- **Cloth was the worst cell and is fixed by the band alone.** v2's band held 100% of cloth outcomes, so it was far
  too wide for a calm good. That is why the scorecard said HARMS at every horizon. v3's cloth band holds 90% and
  scores 0.81-0.89 of no change. v3's median is still v2's, and on cloth v2's median ties no change.
- **Event goods get the band the Dec 21 note asked for.** v2's band held 57-62% of event goods; v3's holds 76-80%.
  The "band x2" test planned for Jan 3 is not needed if v3 goes live.
- **Herbs and raid consumables: nothing beats no change at +3 and +7 days over the whole period.** The losses are
  all from forecasts made before Dec 24, during the Dec 17 hotfix's slide. From Dec 24 both engines beat no change by
  20-30% at +3 days (herbs 0.72 / 0.71, raid consumables 0.79 / 0.77). The strict fallback still shows today's price
  there because its 28 days include the slide, and that costs accuracy now (section 3).
- **On his own goods** (271 items he bought, posted or sold): v3 scores 0.73 / 0.81 / 0.86 of no change, v2 0.81 /
  0.88 / 0.91. v3 beats v2 clearly at +1 day; at +3 and +7 days it is lower but the interval still crosses zero.

## 1. v2 and v3 against the better baseline

Mean WIS against the better of no change and the weekday baseline (below 1 is better). The verdict is the
scorecard's day-block test at 90%.

| kind | h | days | v2 | v3 | v3 vs v2 | band held, v2 / v3 (target 80%) |
|---|---|---|---|---|---|---|
| cloth | +1 | 17 | 1.61 worse | 0.81 tie | **beats** | 100% / 91% |
| cloth | +3 | 15 | 1.61 worse | 0.83 tie | **beats** | 99% / 90% |
| cloth | +7 | 11 | 1.67 tie | 0.89 tie | **beats** | 96% / 88% |
| consumables | +1 / +3 / +7 | 17 / 15 / 11 | 0.83 / 0.85 / 0.90 | 0.79 / 0.81 / 0.86 | beats, beats, tie | 74% / 76-78% |
| enchanting mats | +1 / +3 / +7 | | 0.85 / 0.88 / 1.02 | 0.75 / 0.74 / 0.85 | beats, beats, tie | 91-94% / 88-96% |
| event goods | +1 / +3 / +7 | | 0.87 / 0.86 / 0.96 | 0.79 / 0.79 / 0.89 | beats, tie, tie | 57-62% / 76-80% |
| gear | +1 / +3 / +7 | | 0.83 / 0.85 / 0.91 | 0.75 / 0.77 / 0.83 | beats at all three | 89-90% / 84-88% |
| herbs | +1 / +3 / +7 | | 0.90 / 1.06 / 1.07 | 0.87 / 1.07 / 1.15 | tie, tie, **worse** | 63-81% / 62-78% |
| raid consumables | +1 / +3 / +7 | | 0.87 / 0.93 / 0.96 | 0.86 / 0.93 / 0.98 | tie at all three | 68-77% / 69-77% |
| raw materials | +1 / +3 / +7 | | 0.83 / 0.85 / 0.89 | 0.77 / 0.78 / 0.83 | beats, beats, tie | 88% / 85-89% |
| other | +1 / +3 / +7 | | 0.75 / 0.76 / 0.77 | 0.71 / 0.72 / 0.74 | beats at all three | 77-83% / 82-85% |

v3 is worse than v2 in one cell, herbs at +7 days. That cell's days are almost all from the hotfix slide (below).
v3 beats v2 in both halves of the period: its WIS is 0.95 / 0.96 / 0.96 of v2's on Dec 15-22, and 0.92 / 0.92 / 0.93
on Dec 23-31.

## 2. Why v2 loses where it loses

v2's band is about the same width for every kind of good: its median 10-90 width at +1 day is 0.59-0.78 in log for
all of them. No change's own band runs from 0.13 (cloth) to 1.93 (event goods). So v2 is too wide on calm goods and
too narrow on wild ones. The Dec 14 race found the same (v3: "a sharper band at the same coverage"). v3 scales each
good's band by its own recent swings.

## 3. What he sees under the fallback

The fallback is re-run day by day the way the scorecard runs it (28 days of resolved rows before each day, the same
test). WIS of the forecast he would see, against no change:

| engine | fallback | +1 d | +3 d | +7 d | +3 d cloth | +3 d herbs | +3 d raid consumables |
|---|---|---|---|---|---|---|---|
| v2 | strict (today) | 0.87 | 0.92 | 0.96 | 1.30 | 1.09 | 0.99 |
| v2 | HARMS only | 0.84 | 0.88 | 0.96 | 1.35 | 1.03 | 0.92 |
| v3 | strict | 0.81 | 0.87 | 0.90 | 0.92 | 1.11 | 0.99 |
| **v3** | **HARMS only** | **0.78** | **0.83** | **0.90** | 0.83 | 1.04 | 0.92 |
| v3 | off | 0.78 | 0.82 | 0.90 | 0.83 | 1.02 | 0.91 |

Under v3 the strict fallback loses everywhere: each time it switches a cell to no change, the forecast does better
the next days than the no change it shows. This happens because the cells it switches (herbs, raid consumables,
cloth's band) were judged on the hotfix slide or on v2's band, and neither holds any more. HARMS-only keeps the guard
for a real failure. With v3, HARMS never fired in this period, so HARMS-only gives the same numbers as off.

## 4. Two fixes on top of v3 (fitted before each day they score)

| fix | where it helps | where it hurts |
|---|---|---|
| band calibrated per kind of good (14 days) | cloth 0.97-0.98, event goods 0.98-0.99, raw materials 0.95-0.99 (beats) | herbs 1.06-1.16, raid consumables 1.03-1.12 (worse) |
| median moved by the kind's recent miss | nowhere (raw materials +3 d 0.99) | cloth (worse), herbs and raid consumables up to 1.2 |

Neither is worth shipping. The per-kind band gains 1-5% where markets are steady and loses more where they turn.
Moving the median by the recent miss is momentum, and momentum does not hold here: the Dec 27 check found last
week's move had a correlation of +0.08 with next week's. **The median stays v2's. No rule we tried beats no change
for cloth's median, or for herbs' over a whole period that includes a shock.**

## What it proposes (waits for the owner's word: it changes the forecast he sees)

- `forecast.model: v3` (v3's band, v2's median), with `forecast.shadow: v2`, so v2 keeps being scored next to it and
  the switch can be undone on the same record.
- `forecast.scorecard_fallback: harms`: a kind of good and horizon falls back to no change only where the forecast
  HARMS, not where it merely ties.
- The code that lets v3 run live changes nothing until the setting does, so it merges under the 24-hour veto; the
  three settings lines follow only on his word. v3 is
  calibrated on its own scored rows: the shadow's since Dec 14, then the live ones. Its scorecard reads the shadow's
  days, so its record does not restart at the switch.

## When to read it again

The Jan 12 scoring day runs this script again. If v3 with HARMS-only is not below v2's strict setup at +1 and +3
days on the days after the switch, switch back (`forecast.model: v2`, `forecast.scorecard_fallback: true`).
