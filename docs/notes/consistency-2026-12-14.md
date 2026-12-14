# Consistency review of the Dec 13-14 plans (Dec 14, 2026)

About ten threads worked in parallel on Dec 13-14 (PRs 73 to 86). This note lists every fact that two parts of the
project stated differently, which value the data and the sources support, where that fact now lives, and how the
headline claims hold up against the project's own data. Data: the data branch as of Dec 14 08:29 UTC (house 114;
gold history to Dec 13; level history to Dec 13; full market days to Dec 12).

## One source for each fact

| fact | stated as | right value | one source | readers |
|---|---|---|---|---|
| Epic mount (Journeyman + first epic) | 1,100g (settings `riding60`, STATUS, DECISIONS Dec 13); 1,000g (coach ETA); 1,200 / 1,100g (research calendar.md); 900g (facts.md, PR 81) | **900g** for him (1,000g list; Honored with Undercity since Dec 2; the first epic mount is included, further ones 200g: timesaver.gg, guided.news) | `config/settings.yaml` `capital.reserve_goals[riding60].gold` (+ `list_gold`) | coach page, Discord coach, plan, dashboard, addon (all read the goal) |
| Gold saved before the Tailoring switch | 135g (coach.py, Discord); 95g (research profession plan, PR 81); ~73g cash / 32g net (PR 85); 40g (project file tailoring-plan-2026-12-14.md) | **40g** (owner approved PR 87's reading, Dec 14). All three route pricings agree on the cost (about 70g of materials bought, 21-32g net after vendoring and disenchanting); they differ only in how many batches he buys in (one: ~85g cash with ranks, recipes, pattern and Felcloth; four: ~40g). | `capital.goals.tailoring_switch.gold` (+ `to_skill: 230`) | coach page, Discord coach (and PR 81 should read it) |
| Tailoring target skill | "level it to 250 for the Mooncloth cooldown" (Discord callout) | **230** (Mooncloth is learned at 230 on Forever; 250 is the bag) | `tailoring_switch.to_skill` | coach page, Discord coach |
| Date of level 60 | Dec 30 - Jan 3 (coach page, main); Dec 30 (Discord card, STATUS); Dec 22-25 (PR 80's meter); Jan 7 - Jan 16 (PR 80's own coach page); Dec 23-25 (PR 81) | see the red team below: **Dec 23 to Dec 31** on his own record | PR 80's `xp.py` (once merged) | needs PR 80 to make the coach page read the meter's function |
| Raid kit, two nights | 23.3g core / 29.9g full (coach, Dec 12); 26g / 35g (baselines.md, W2 basket); ~36g core + ~10g extras (PR 78 note) | the coach page's live price; with PR 78's list: **29.6g core, 38.8g full on Dec 12's medians**, about 33-36g core on Dec 14's book (Major Mana Potion 1.46g Dec 12 median, 1.72-1.85g Dec 14) | `config/shopping.yaml` priced each run | coach page, PR 81's week |
| Mooncloth cooldown | 45.2g today (coach); 35.9g a cooldown, 63.5g a week, flat (PR 81 mid); 15-26g a cooldown by Feb 1 (baselines.md) | **45g a cooldown today** (0.95 x 49g - 2 x 0.66g, Dec 12; 51.5g listings Dec 14), -19% over 14 days. "64g a week" is PR 81's mid in weeks (1.77 casts), not a different price; the issue is that it stays flat. | coach page (live) | PR 81 |
| Truefaith Vestments | "disputed" (earlier); +73 healing BoP (facts.md, PR 84) | **+73 healing, BoP, Tailoring 295, Balnazzar pattern** (metaforge, foreverwiki: grade B). PR 81's note "rare BoE epics and patterns (Truefaith 170g ...)" can only mean the pattern. | research/coach-2026-12-14/facts.md section 2; PR 84's `config/gear.yaml` | |

## Red team of the headline claims

1. **"60 by Dec 22-25" (PR 80) holds only if both of its inputs hold.** It is 30-40 hours a week (his words, for this
   week) at a guide's XP an hour (40k in the 40s, 51k in the 50s). His own record: 2.25M XP from mid-46 to 60; Dec
   8-13 averaged about 128k XP a day (level 41 to 46), which gives **about Dec 31**; Dec 12-13 alone (44 to 46, 235k)
   gives **about Dec 23**. Every reading is before the Jan 12 raid week, so the plan stands; the date to show is a
   range, Dec 23 to 31, until the addon's XP samples replace the guide's rate.
2. **"Epic mount Jan 17-21" (PR 81) is a scenario, not a forecast.** The mid week is 214g net, of which 154g is 23
   hours of dungeons at 6.6g a run (grades C/D, no run of his measured yet) and 64g is Mooncloth held flat at 80% of
   today. His best measured week is 9.3g a day (65g a week, at 44-46). At 15 hours a week PR 81 itself says Feb 8; at
   the low case Apr 3. Read it as "late January if 30 hours a week at 60 pay what player reports say; spring if not".
3. **The mount at 1,100g was wrong everywhere it was shown**, including the coach's ETAs (they used 1,000g). At 900g
   every date moves earlier: Mar 18 instead of Mar 29 at his 7-day pace (coach page, Dec 14).
4. **"Tailoring trigger 135g" was the 1-250 route bought outright.** Mooncloth needs 230, and the three route
   pricings tonight put 1-230 at about 70g bought and 21-32g net. 95g covers buying it all at once; 40g, now the
   setting (owner approved, PR 87), needs four batches with each sold back before the next.
5. **Mooncloth at 36g a cooldown for months is optimistic.** Our archive: 64g plateau (Nov 27-Dec 7), 49g on Dec 12,
   listed units on 114 up threefold, sold_sure 4-10 a day. baselines.md's two trend cases put a cooldown at 15g or 26g
   on Feb 1. PR 81's mid should decay rather than stay at 0.8 x today.
6. **PR 78's "core about 36g" is a Dec 14 book price**, about 20% over the coach's Dec 12 median (29.6g with its own
   list). Both are real; the coach page is the number to quote.
7. **Truefaith**: no dispute left on the stats. Since it is BoP and needs Tailoring 295, it only matters if he takes
   Tailoring past 250 at 60.

## What each open PR should change (for their threads; not changed here)
- **PR 80 (leveling)**: the coach page and the Discord card still compute 60 from `coach.level_pace` (XP at his 7- and
  21-day pace: Jan 7 to Jan 16), while the meter and Nixxle say Dec 24 at 35 hours: three dates in one tree. Make the
  coach page read the same function as `plan.leveling_status` (hours a week, with his recent pace beside it), and show
  the measured-pace date as the range's late end.
- **PR 81 (income at 60, merged during this review)**: done here: the sim now gates the switch on
  `capital.goals.tailoring_switch.gold` and the mount on `riding60.gold` (via `coach.goal_numbers`), and deducts what
  the switch costs once its crafts are sold back (`cost_gold: 34`, PR 85's 32g net plus the pattern) rather than the
  whole 95g; the lottery note names the Truefaith pattern. Left for its thread: let the Mooncloth mid decay instead
  of holding 80% of today. Mid-case mount on Dec 14's data: Jan 18 (was Jan 21).
- **PR 78 (raid list)**: in the note, quote the coach page's price for the new list (29.6g core, 38.8g full on Dec
  12's medians) or name the window of the 36g.
- **PR 85 (profession tool)**: no conflict; its route agrees with the research route within a few gold. Its
  "(thin)" tag on Linen Cloth is correct (1,848 wanted against the units within 25% of the lowest).
- **PR 87 (Tailoring switch)**: changes `coach.TAILORING_TRIGGER_G` to 40g. Once this lands it sets
  merged with the owner's approval: `capital.goals.tailoring_switch.gold` is 40 here and its constant is the fallback.
- **PR 84, 83, 86**: nothing conflicting found.
