# Can a simple fix rescue the forecast on cloth, herbs and event goods? (Dec 21, 2026)

_Script: `research/studies/weak_forecast_fixes.py` (the live scored log of engine v2 from a copy of the data branch,
read with the scorecard's own code; about a minute). Scored forecasts made Dec 3-20 on house 114. Derived numbers
only. Nothing in this note changes the forecast, a prior or the fallback._

## In plain words

**No. On cloth and herbs nothing we tried beats "the price stays the same", so the strict fallback is right to show
today's price there. On event goods a wider band (twice as wide) looks better, but 14 forecast days cannot show it
yet. Read it again after Winter Veil ends.**

## What was tried
The scorecard (Dec 15) found three kinds of good where v2 does not beat the better of no change and the weekday
baseline: cloth (HARMS at +1 and +3 days), herbs (NO EDGE), event goods (NO EDGE from +3 days; its 80% band caught
56% of outcomes at +1 day and 49% at +3). Three fixes, each fitted per forecast day on rows already resolved before
that day (expanding window, the baselines' own rule), then scored on that day: every number below is out of sample.

- **shrink**: keep a share k of the forecast's move (0 = no change), scale its band by w.
- **wide no change**: no change, its band scaled by w.
- **revert**: move a share a toward the good's 7-day median, no change's band scaled by w.

## Results
Mean WIS against the better baseline (below 1.00 is better), with the scorecard's day-block verdict at 90%.

| kind | horizon | days | live v2 | shrink | wide no change | revert |
|---|---|---|---|---|---|---|
| cloth | +1 d | 14 | 1.57 worse | 1.29 worse | 1.01 no edge | 1.00 no edge |
| cloth | +3 d | 11 | 1.73 worse | 1.38 worse | 1.00 no edge | 1.07 no edge |
| herbs | +1 d | 14 | 0.98 no edge | 0.97 no edge | 1.04 no edge | 1.03 no edge |
| herbs | +3 d | 11 | 1.11 no edge | 1.05 no edge | 1.08 worse | 1.05 no edge |
| event goods | +1 d | 14 | 0.90 beats | 0.85 beats | 1.00 no edge | 0.91 beats |
| event goods | +3 d | 11 | 1.00 no edge | 0.95 no edge | 1.01 no edge | 0.95 no edge |

+7 days has two forecast days per kind: too little data.

- **Cloth is a no-change market.** Every fix that keeps any of the forecast's move loses; the fitted shrink drifts
  toward k = 0.25-0.5 and a narrower band. The best any fix does is tie no change. The fallback stays.
- **Herbs:** nothing moves the verdict. The last four of the fourteen days are the Dec 17 hotfix's crash, which no
  price rule could see coming. Read again once herbs have three quiet weeks.
- **Event goods:** the fit picks the live forecast's own median with its band doubled (k = 1, w = 2 at +1 day;
  k = 0.5, w = 2 at +3). That doubled band covers 82% of outcomes at +1 day (the live band 56%) and scores 0.85
  against 0.90. Against the live forecast itself the gain is not yet clear of zero (+1 day: -0.022, 90% interval
  -0.048 to +0.004). Widening the band, not moving the median, is the one fix worth testing again.

## What it decides
- The strict fallback keeps cloth and herbs on today's price.
- **Next reading**: the weekly research session of Jan 3 (Winter Veil ends Jan 2) and the scoring day of Jan 12 run
  this script again. If the doubled band for event goods beats the live forecast with its interval below zero, it
  goes to the owner as a research finding (a band multiplier for that kind of good), under the 24-hour veto.
