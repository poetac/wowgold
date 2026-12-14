# Would our own price assumptions have beaten "no change"? (retro test, Dec 14, 2026)

Script: `research/studies/priors_retro.py` (rerunnable on a copy of the data branch; it prints every table below).
Question: does `config/priors.yaml` (the tag drift `lifecycle_drift_per_week` plus the event responses laid on
`config/calendar.yaml`), as it stood at each forecast origin, forecast changes over two to five weeks better than
"prices stay the same"? The forecast is `predictions.priors_quantiles` (the prediction cards' `priors` baseline)
pointed at the config of that date, recovered from git.

## Design (written before any number was computed)

| | origin (base window) | target | houses | config used | in or out of sample |
|---|---|---|---|---|---|
| A | API market days Nov 28-29 | Dec 11-12 (13 days) | all 7 | `59a614d`, Nov 29 22:23 UTC, the last before the origin closed (Nov 30 10:00) | **out of sample** |
| A' | same | same | all 7 | `e2a9f6c` (Nov 27, before any research update); `98164e6` (Nov 30, had seen Nov 30); today's | Nov 27: out; Nov 30: nearly out; today: **in-sample** |
| B | Auctionator scans of 114, Nov 8-10 (Nov 8 is the one full scan) | API Dec 11-12 (~5 weeks) | 114 | `e2a9f6c`, the earliest there is; today's | Nov 27 config was written **after** the window: in-sample for Nov 8-27, out for Nov 28-Dec 12. Today's: in-sample |
| C | API Dec 4-5 | Dec 11-12 (1 week) | all 7 | `87ca8e0`, Dec 6 07:28 UTC; today's (same priors) | out of sample |

- Goods: every item priced in both windows with 20+ units listed (the control set of `server_lifecycle`): API days
  with 12+ hours, both days of an API window priced; one scan day for the scan window. A: 4,137 goods (13,840
  good-house rows); B: 1,501; C: 4,192. The priors move only about 11% of them (A: 472 goods, 2,784 rows); for the
  rest the priors forecast is "no change".
- Truth: y = log(target / base). Read two ways: **against the house level** (y minus the median y of that house's
  goods; this is what a tag assumption is about) and **absolute**.
- Forecasts: no change (band +-0.5); priors (band +-sqrt(0.5^2 + the event sd term), the cards' baseline with the
  hand spread 0.5); its drift part alone and its event part alone; on today's config the pending R20261214-0320-15
  (endgame_crafting drift) and -13 (raid_consumable late drift), and a flat +2.05% a week (what R20261213-1946-01
  means to add).
- Scores: median absolute log error (MdAE); "diff" is MdAE(priors) - MdAE(no change) in log points (negative =
  priors better); the share of moved goods where the prior was closer; mean WIS. 90% ranges by resampling items
  (an item keeps all its houses), 2,000 draws.
- Effective sample size: goods in one tag move together (one raid, one market), so each tag in each design is close
  to one observation, whatever its item count. Tags with 5-10 items have ranges that say little.

## Results

### Overall

| design, config | reading | MdAE no change | diff, all goods | diff, goods the priors move (90% range) | houses better |
|---|---|---|---|---|---|
| A, origin (out) | vs house level | 0.157 | +0.2 | **+0.1** (-1.1 to +1.1) | 0/7 |
| A, origin (out) | absolute | 0.165 | -0.2 | **-2.6** (-3.7 to -1.5) | 6/7 |
| A, Nov 27 | vs house level | 0.157 | +0.1 | -0.5 (-1.7 to +1.3) | 1/7 |
| A, today (in) | vs house level | 0.157 | +0.2 | -0.1 (-1.4 to +0.9) | 0/7 |
| A, today (in) | absolute | 0.165 | -0.2 | -2.8 (-4.2 to -1.7) | 6/7 |
| B, Nov 27 (partly in) | vs house level | 0.271 | +0.5 | **+3.9** (-2.0 to +8.6) | 0/1 |
| B, Nov 27 | absolute | 0.265 | +0.7 | +3.9 (-2.7 to +9.2) | 0/1 |
| B, today (in) | vs house level | 0.271 | +0.0 | -0.4 (-7.1 to +3.5) | - |
| C, Dec 6 (out) | vs house level | 0.131 | -0.0 | +0.7 (-0.1 to +1.6) | 3/7 |
| C, Dec 6 (out) | absolute | 0.132 | -0.1 | +0.6 (-0.3 to +1.2) | 5/7 |

Split of A (origin config, vs house level, all goods): drift part alone -0.1 (-0.2 to +0.1), event part alone +0.2
(+0.0 to +0.6). In B (Nov 27 config) the drift part hurt: +0.3 (+0.0 to +1.1); the events +0.1.

### By tag, design A, origin config (out of sample), against the house level

Sorted from helped to hurt. "prior" is the median forecast (drift + event), y the median outcome, both in log.

| tag | items | y | prior (drift / event) | diff | 90% range | closer |
|---|---|---|---|---|---|---|
| resist_arcane | 5 | +0.84 | +0.20 (-0.07 / +0.27) | -19.5 | -19.5 to +19.5 | 88% |
| resist_shadow | 9 | +0.68 | +0.14 (-0.07 / +0.21) | -15.5 | -19.5 to -6.8 | 94% |
| resist_frost | 10 | +0.26 | +0.14 | -6.7 | -19.5 to +5.9 | 69% |
| resist_nature | 9 | +0.20 | +0.14 | -5.5 | -19.5 to +8.9 | 57% |
| raid_healer | 23 | +0.21 | +0.14 | -4.6 | -10.3 to +3.1 | 59% |
| enchanting_mat | 34 | +0.12 | +0.15 (0 / +0.15) | -3.8 | -7.1 to +1.0 | 57% |
| scarce_material | 14 | -0.02 | +0.04 | -3.1 | -7.0 to +3.7 | 45% |
| raid_melee | 25 | -0.02 | +0.14 | -1.5 | -6.5 to +7.5 | 45% |
| raid_consumable | 157 | +0.05 | +0.14 (-0.07 / +0.21) | -0.8 | -3.1 to +1.1 | 48% |
| farm_herb | 40 | +0.12 | +0.13 | -0.6 | -7.4 to +2.3 | 57% |
| early_premium | 52 | +0.08 | +0.09 | -0.5 | -3.6 to +1.8 | 54% |
| profession_leveling | 176 | +0.03 | +0.06 | -0.2 | -1.5 to +1.2 | 53% |
| lowlevel_mat | 116 | +0.04 | +0.06 (+0.06 / 0) | +0.2 | -1.1 to +1.7 | 49% |
| farm_elemental | 18 | -0.12 | +0.14 | +0.6 | -7.9 to +22.2 | 27% |
| bot_heavy | 102 | -0.03 | +0.06 | +0.8 | -1.1 to +2.8 | 47% |
| endgame_crafting | 170 | -0.03 | +0.08 (0 / +0.08) | +1.9 | -0.2 to +3.7 | 41% |
| cooldown_product | 5 | -0.31 | +0.02 | +2.0 | +2.0 to +2.0 | 0% |
| pre_raid_bis | 32 | -0.50 | +0.02 (-0.02 / +0.04) | +2.1 | +2.1 to +2.1 | 3% |
| crafted_tier_mat | 10 | -0.15 | +0.08 | +3.0 | -0.7 to +9.3 | 17% |
| raid_hunter | 12 | -0.11 | +0.14 | +5.9 | -2.5 to +13.4 | 30% |
| resist_fire | 20 | +0.00 | +0.20 (-0.07 / +0.27) | +10.9 | -9.3 to +17.9 | 47% |

Absolute, the same config: raid_consumable -4.4 (-6.3 to -1.1), enchanting_mat -7.8 (-11.0 to -3.7), early_premium
-3.9 (-5.4 to -1.0), farm_herb -3.5, profession_leveling -1.8 (-3.0 to -0.2) helped; resist_fire +14.5,
farm_elemental +4.0, pre_raid_bis +2.1, cooldown_product +2.0 hurt.

### By tag, design B (114, five weeks), Nov 27 config, against the house level

| tag | items | y | prior (drift / event) | diff | 90% range |
|---|---|---|---|---|---|
| farm_herb | 21 | +0.01 | -0.18 (-0.26 / +0.07) | -16.1 | -18.3 to +18.1 |
| scarce_material | 6 | -0.20 | -0.20 (-0.28 / +0.08) | -9.1 | -20.3 to +20.3 |
| endgame_crafting | 37 | +0.09 | +0.08 (0 / +0.08) | -2.3 | -12.2 to +7.6 |
| bot_heavy | 47 | -0.01 | -0.07 | -0.6 | -3.8 to +8.8 |
| enchanting_mat | 18 | +0.19 | +0.08 | -0.1 | -12.9 to +10.7 |
| profession_leveling | 61 | +0.03 | -0.07 (drift -1.5%/wk) | +5.1 | +0.9 to +12.0 |
| early_premium | 36 | +0.17 | -0.20 (-0.26 / +0.07) | +6.8 | -8.6 to +18.8 |
| raid_consumable | 7 | -0.49 | +0.27 (0 / +0.27) | +27.3 | +23.4 to +27.3 |

House 114 cut at Nov 27 (today's tags, against the house level; the scan-to-API step itself is +0.0% at the median,
so the absolute reading of B is not a source artefact): the house level fell 4.8% Nov 8-27 and rose 2.8% Nov 28-Dec 12
(-0.9% over the five weeks). endgame_crafting +5.7% then -2.7%; raid_consumable +0.4% then +9.2%; farm_herb -9.0% then
+17.6%; scarce_material -23.3% then -2.7%; early_premium +16.1% then +7.9%; lowlevel_mat +11.1% then +5.9%;
profession_leveling +5.2% then +5.1%; enchanting_mat +19.0% then +13.1%.

### Design C (one week, Dec 4-5 to Dec 11-12, out of sample)

A tie overall (vs house level -0.0, goods it moves +0.7, -0.1 to +1.6). pre_raid_bis helped (-4.1, -4.4 to -3.3:
the -5%/wk drift pointed the right way; the goods fell about 30%), resist_arcane/shadow helped; dmf_drop hurt (+11.1: the
Faire bump of +0.22 the prior still expected on Dec 11-12 was not there), endgame_crafting +1.2 (+0.0 to +2.0),
resist_fire +1.8, farm_elemental +2.1.

## Verdict in plain words

1. **Out of sample, the priors did not beat "no change" at ranking goods.** Against each house's own level, the
   origin config tied at two weeks (+0.1 log points on the goods it moves, range -1.1 to +1.1; better on none of
   the 7 houses), tied at one week, and the earliest config lost at five weeks on 114 (+3.9,
   range -2.0 to +8.6). They only "won" in absolute terms at two weeks (-2.6, -3.7 to -1.5, 6 of 7 houses), and only
   because their event effects lean upward while every house's level rose 3-10% into the raid: a flat +2.05% a week
   did better on all goods (-0.5 against -0.2).
2. **Which event priors helped:** the raid run-up for the minor resistances (frost, nature, shadow, arcane: they rose
   +0.20 to +0.84 in log, +22% to +130%, the prior said +0.14 to +0.20; right sign, far too small; 5-10 items each), raid_healer, enchanting_mat, and in
   absolute terms raid_consumable. **Which hurt:** resist_fire (+0.20 expected, flat: the Onyxia fire run-up did not
   happen in this window), raid_hunter, farm_elemental, crafted_tier_mat (+0.08 expected, -0.15), endgame_crafting
   (the raid_unlock bump +0.08, the goods fell 3% against the level), pre_raid_bis (the raid_unlock profile still
   had a small run-up at the origin; the goods fell about 40%), dmf_drop at one week.
3. **Which drifts helped or hurt:** at two weeks the drift part was neutral (-0.1). At five weeks (Nov 27 config) it
   hurt: profession_leveling -1.5%/wk (+5.1, +0.9 to +12.0) and early_premium -4%/wk were wrong (both later set to 0
   by accepted findings, which these data support, but in-sample: they were measured on the same weeks);
   farm_herb/scarce_material -2%/wk helped. The current lowlevel_mat +3%/wk and early_premium 0 score well on B, but
   that is in-sample. pre_raid_bis -5%/wk (Dec 2) helped at one week and was still a tenth of the real fall.
4. **Today's config does no better out of sample than the one at the origin** (A: -0.1 vs +0.1 against the level),
   and the improvements it does show (B, the Nov 28 drifts) were measured on those same weeks.

### "14-day forecasts run 9% low" (R20261213-1946-01) at five weeks

At two weeks the general level rose (median good +4.0%, houses +2.6% to +10.0%), the same sign as the finding. At
five weeks it did not: on 114 the level was -0.9% from Nov 8-10 to Dec 11-12 (down 4.8% to Nov 27, up 2.8% after),
and a flat +2.05%/wk would have been worse than no change (absolute +1.2 to +1.4 log points). The bias is a feature
of the raid fortnight, not a steady drift. **Method flaw found:** the finding's patch sets
`lifecycle_drift_per_week.default`, but `Priors.weekly_drift` only sums the tags an item carries and no item carries
a tag named `default` (`tag_drift` skips it too): accepting it would change no forecast. Checked with the code:
`Priors({"lifecycle_drift_per_week": {"default": 0.0205}}).weekly_drift({"curated", "leveling"}, 5)` returns 0.0.

### The pending proposals of research/updates/20261214-0320.yaml

- **-13, raid_consumable late drift -1% to -0.5%:** not testable. The late phase starts in week 8 (Dec 30); no
  window here reaches it, and the variant's forecasts are identical to today's. Neither supports nor contradicts.
- **-15, endgame_crafting -3%/wk until week 12, then -0.5%:** mixed, and weak. On A the variant is in-sample (the
  proposal was measured on Nov 29-Dec 12): it improves the tag's row from +2.2 to +0.6 against the level, mainly by
  cancelling the raid_unlock endgame bump (+0.08) that did not happen; the drift alone is still worse than no change
  (+1.2). Endpoint to endpoint the tag moved -3.1% in 13 days against the level (about -1.7% a week, 7 houses), so the
  sign holds for December and -3%/wk is on the large side. On B (114, five weeks, partly independent of the
  proposal's data) it contradicts: endgame goods rose 5.7% against the level Nov 8-27 before falling 2.7%, and the
  variant scores +6.2 where today's config scores -3.7. If the owner wants the December fall in the forecast, a
  smaller drift (-1.5%/wk) or a zero raid_unlock run-up for endgame_crafting fits these data at least as well.
- **-14, phase_announcement:** not testable here. Forever's raid date was announced on Sep 12 (patterns.md 4), before
  any data; nothing of that type is on the calendar. One weak note: with the date long known, raid herbs fell 9% and
  raid consumables were flat against the level on 114 from Nov 8 to Nov 27, so no slow pre-unlock bid showed weeks
  ahead; the run-up came in the last fortnight (raid_unlock's own window).

## Caveats

- One market, one raid, three overlapping windows. Each tag is close to one observation per design; the 90% ranges
  resample goods and so understate the uncertainty of a tag's verdict. Small tags (5-10 items) are anecdotes.
- Out of sample is A (origin config), A (Nov 27 config) and C. B is in-sample for Nov 8-27 for any config (the
  earliest was written on Nov 27 with those scans in view). "Today" is in-sample everywhere; the endgame proposal is
  in-sample on A and C.
- B mixes sources: scan midpoints (Auctionator, one full scan in the base window) against API medians of hourly lows.
  The median step is 0.0% (scan Nov 27 against API Nov 28-29) but the scatter is wide (MdAE 0.27 against 0.16 for A).
- The code is today's (tags from `auto_tags`, the forecast functions); only the config files are historical. The
  scored forecast is the cards' `priors` baseline (tag drift + event change, no market drift, no level model), not
  the live forecast: the 9%-low finding is about the live forecast.
- The band (+-0.5) is the cards' hand spread; WIS differences are therefore tiny and are not the headline.
