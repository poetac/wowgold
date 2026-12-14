# Hold or sell what he gathers from level 45 to 60? (study, Dec 14, 2026)

Script: `research/studies/hold_or_sell.py <copy of the data branch>` prints every table below (derived numbers
only). Question (owner, through the coach): for the herbs, leathers and fish a level 45-60 Undead priest with
Herbalism, Skinning and Fishing brings home, should he sell each day or hold, and for how long? He saves for the epic
mount (tracked, not reserved), wants raid consumables later, and has about 10 minutes a day at the keyboard.

## The answer

Prices are house 114's `min_med` (the median of the day's hourly lowest listings) on market day Dec 12, the first
full day after the Dec 11 alchemy hotfix; "Dec 13" is the day still open (13 snapshots, 16:29-04:30 UTC, the
change from Dec 12, provisional). Drifts are per week: "launch" from the full Auctionator scans of Nov 8-13 to Dec
10-12 (114 only), "API" from Nov 28-30 to Dec 10-12. "7 houses" is the API drift's median over the seven Normal
houses and how many of them fell. "Past launches" is reference only (research/history), never data.

| good | 114 Dec 12 (Dec 13) | launch | API 114 | 7 houses (fell) | listed/wk | past launches, months 2-4 | call | conf |
|---|---|---|---|---|---|---|---|---|
| **Thick Leather** | 5s22 (+1%) | -4% | **-13%** | -8% (5/7) | +31% | none recorded | **SELL DAILY** | high |
| **Rugged Leather** | 14s (-0%) | +4% | **-16%** | -12% (7/7) | +32% | none recorded | **SELL DAILY** | medium |
| Heavy Scorpid Scale | 12s (-22%) | -28% | -13% | -13% (6/7) | +17% | none recorded | SELL DAILY | high |
| Turtle Scale | 5s75 (-17%) | -20% | -6% | -6% (5/7) | -12% | none recorded | SELL DAILY | high |
| Warbear Leather | 18s (+7%) | - | -22% | -12% (5/7) | +10% | none recorded | SELL DAILY | high |
| Thick Hide, Rugged Hide, Worn Dragonscale | 5s (~0%) | -3 to -34% | -2 to +1% | ~0% | | none recorded | no edge: sell when convenient | - |
| Devilsaur Leather | 85s (+5%) | +2% | -3% | -12% (6/7) | -3% | none recorded | no edge (the hotfix step, +73%, is already in) | - |
| **Dreamfoil** | 56s (+27%) | +27% | +72% | +68% (0/7) | +49% | Classic 2019: doubled within days of the BWL announcement (month 5) | **SELL WEEKLY** | low |
| Gromsblood | 61s (+10%) | +29% | +65% | +65% (0/7) | +47% | consumable herbs peak in a raid's first weeks, fade on farm | SELL WEEKLY | low |
| Golden Sansam | 22s (+11%) | +16% | +38% | +25% (0/7) | +24% | as above | SELL WEEKLY | low |
| Arthas' Tears | 28s (+26%) | +23% | +70% | +56% (0/7) | +51% | as above | SELL WEEKLY | low |
| Ghost Mushroom | 56s (+21%) | +19% | +34% | +29% (0/7) | +46% | as above | SELL WEEKLY | low |
| Blindweed | 37s (+22%) | +62% | +65% | +61% (0/7) | +22% | none recorded | SELL WEEKLY | low |
| Sungrass, Purple Lotus | 16s, 10s (+21%, +2%) | +5%, +19% | +33%, +34% | +31%, +22% (0/7) | +46%, +6% | none recorded | SELL WEEKLY | low |
| Mountain Silversage | 11s (+42%) | -7% | -4% | -2% (4/7) | +16% | as Gromsblood | no edge | - |
| Plaguebloom | 16s (+10%) | - | -4% | -4% (5/7) | +40% | as Gromsblood | SELL DAILY | high (but -4%/wk is small) |
| Icecap | 14s (+31%) | -0% | +16% | +17% (0/7) | +9% | as Gromsblood | no edge | - |
| Black Lotus | 11g (+34%) | +5% | +19% | +19% (1/7) | +91% | Classic 2019: 35-40g to 55-60g Sep-Nov, then x2 at the BWL news; Forever caps it at 50g | SELL WEEKLY | low |
| Raw Nightfin Snapper | 80c (+74%) | -32% | -43% | -34% (6/7) | -9% | none recorded | SELL DAILY | high |
| Raw Sunscale / Whitescale Salmon | 2s10 / 4s45 | -8% / - | -7% / -11% | -15% / -19% (7/7) | | none recorded | SELL DAILY | high |
| Stonescale Eel | 1s58 (+4%) | +1% | -4% | -2% (4/7) | +36% | none recorded | no edge | - |
| Oily Blackmouth | 1s06 (-21%) | +12% | +15% | +11% (1/7) | +58% | none recorded | hold allowed (worth pennies) | high by the rule |
| Other fish he has caught (Sagefish, Mithril Head Trout, Rockscale Cod, Redgill, Firefin, Yellowtail) | 5c to 1s72 | | -28% to +5% | | | none recorded | no edge | - |

**The callout.** Leather is the one clear call: Thick and Rugged Leather fall 13-16% a week on house 114 and on
five and seven of the seven Normal houses, steadily, day after day (Rugged: -4% Dec 1, -13% Dec 3, -16% Dec 6,
-27% Dec 12 against Nov 28-30), while the units listed grow about 30% a week as more skinners reach 50-60. Every
week a skin sits in his bags costs about a seventh of its price: **sell leather, scales and level-50+ fish each
day he logs in**. Herbs are where his gold is, and they stand near their highest since the API began (Dreamfoil 56s,
Gromsblood 61s, double or more their Nov 28-30 price), but **that rise was the raid run-up, already in the price, not a return he
can earn by holding**: the measure straddles the Dec 9 unlock, the days after it are three (the hotfix inside one),
listed supply grows 40-50% a week, and every economy hotfix so far has cut herb demand. **Sell herbs within the
week** (one batch a week is enough; there is no measured reason to stockpile for a later spike). Fish are worth
pennies at his volume; timing them is not worth his minutes.

**What would change each call.**
- Leather (SELL DAILY): two closed weeks in which Thick and Rugged Leather are flat or up on five or more houses
  with listed units no longer growing (for example, the crafted Tier 1 recipes, 36 of them Leatherworking, turning
  out to use Rugged Leather in bulk; phases.md). Until then, holding loses.
- Raid herbs and Black Lotus (SELL WEEKLY): the first full week after the unlock and the hotfix (market days Dec 13
  to 19, read Dec 20). If the flask herbs keep rising on five or more houses while listed supply stops growing,
  holding a week or two pays and the call becomes HOLD to the next reset; if they fall, SELL DAILY. A new hotfix
  that cuts herb counts again is a reason to sell what he holds at once. Black Lotus can never pass 50g (Mister
  Graphed sells it without limit), and a spawn change took it -87% in Classic 2019.
- Mountain Silversage, Plaguebloom, Icecap (no edge or a small fall): they ran up less and fell back after the
  unlock (Silversage -21%, Plaguebloom -15% from Dec 4-6 to Dec 10-12); same reading on Dec 20.
- Fish: none worth a session's time; the level-50+ salmon and snapper are falling on all seven houses.

## Method

- **Data**: the daily rows of the seven Normal houses (111, 113, 114, 116, 117, 120, 124), API market days Nov 28 to
  Dec 12 (Dec 13 not closed), and the owner's Auctionator scans on 114 for Nov 8-13 (`auctionator.as_daily`,
  rescaled per item to the API where days overlap; full scans only, 4,000 items or more: Nov 8, 11, 13).
- **Valid days** (`predictions.valid_house_days`, the prediction cards' rule): the house was seen 18 hours or more
  (`coverage`), and the good was listed in 12 snapshots or more. On 114 that keeps 12 days: Nov 28 to Dec 6 and Dec
  10 to 12 (Dec 7-9 had 11 to 17 hours). A window's price is the median of its valid days; it needs two.
- **Drift**: log change from Nov 28-30 to Dec 10-12 over 12/7 weeks, shown as a percentage a week. Absolute (the
  gold he gets) and against the house's own price level (`predictions.control_change`, the control of
  server_lifecycle and the cards: every commodity with 20+ listed; it rose 1% to 6% a week across houses, +2% on
  114, so "against the house" moves each good only 1-3 points). Checks: a least-squares slope on every valid day on
  114 (agrees in sign with the window drift on every good the table calls); the drift on each of the seven houses;
  the launch drift on 114 from the Nov 8-13 scans.
- **Phases** (the script's second table): the run-up from Nov 28-30 to Dec 4-6 (the last valid days before the
  unlock), then Dec 4-6 to Dec 10-12 (the unlock and the hotfix), then the hotfix step alone (Dec 10 to Dec 12, against
  the -8% of every good with 20+ listed). Dreamfoil, Gromsblood and Golden Sansam rose 24-63% a week before the unlock and
  again 44-68% across it (Silversage, Plaguebloom and Icecap rose less and fell back); leather fell in both phases (Thick -12%/wk then -11%, Rugged -17%/wk then -12%).
- **The rule** (stated in the script's docstring before the numbers were read): SELL DAILY when 114's absolute drift
  is -3% a week or worse and five or more houses fell; HOLD when it is +3% or better, five or more houses rose and the
  launch drift is not negative; otherwise no edge. Confidence: high when the seven houses, the slope and the launch
  drift agree in sign with the call; medium when two do; low with under 8 valid days.
- **The exception, added after the first reading**: the rule called HOLD (high) on every raid herb and Black Lotus.
  Their window straddles the Dec 9 unlock, so their drift is the run-up into it, which pattern 4 of
  `research/history/patterns.md` says is front-run and peaks at or near the unlock. A HOLD on a good tagged
  `raid_consumable` or `farm_herb` became SELL WEEKLY, confidence low. The rule's own verdict is printed beside the
  call. This is the reading a forecaster who had watched the run-up would give; it is not a measured drift.
- **Past launches**: research/history only (launches.md, phases.md, analogs.yaml). Nothing in it measures a herb,
  leather or fish series for months 2 to 4 of a launch except Black Lotus (Classic 2019, one realm) and the BWL
  announcement's doubling of Dreamfoil; the phases synthesis ("consumables and their herbs peak in launch week and
  week 2 and fade once bosses are on farm") is the closest general reading. Forever's own November: level 50+
  leather fell 9% a week with listed supply doubling (forever.md), the same direction as now.
- **His log**: 19 catches (Riverglades and Undercity; Sagefish, Rockscale Cod, Mud Snapper, Mithril Head Trout) and
  his sales of these goods (Thick Leather 67, Spotted Yellowtail 41, Oily Blackmouth 32, Firefin 26, a few others):
  none of the level 50+ fish yet, so the fish rows are what he will meet, not what he has caught.

## Caveats

- **Two weeks and one event.** The API record is 15 market days with a raid unlock and an alchemy hotfix inside; no
  herb drift after the unlock can be measured yet. The leather call rests on the same two weeks, but it is a steady
  fall in both halves, on every check and on nearly every house.
- **The lowest listing, not his sale price.** `min_med` is where he would have to list to sell first. On a falling
  good he undercuts a falling floor; on herbs a wall of cheap listings can sit under the median.
- **Units sold a day** (the script's phase table) count a listing that leaves the book whether it sold or was
  cancelled; they say the goods are liquid (thousands a day for every herb and leather here), not how many sold.
- **114 against the other houses**: the salmon and Nightfin Snapper sit 35-62% below the other six houses on 114 and Warbear
  Leather 49% below; that is a fact about his house, not a reason to hold (he cannot sell on another house).
- **Dec 13 is provisional**: 13 snapshots of US daytime and evening. Herbs read 10-42% above Dec 12 on it, which is
  one reason the herb call waits for Dec 20.
- **Gold at stake is small per unit**: a week's hold of leather loses under 1s a Thick Leather and about 2s a
  Rugged Leather; the call matters by volume (a skinning session yields dozens).

## Draft prediction cards (not frozen)

Two drafts, for the coach to freeze through a PR if the owner wants them scored. Both use base windows that open
after this study was written (market days Dec 14 to 18), so they cross no move seen here; the weekly reset (Dec 15)
and Winter Veil's start (Dec 15, a cooking holiday) fall inside, neither an event for these goods.

```yaml
id: P2026-12-leather-q1
stated: 2026-12-14
freeze_deadline: 2026-12-22T10:00Z
event: none (the leveling wave passing level 50-60; Hardcore's estimated Jan 20 launch falls inside)
question: Will Thick and Rugged Leather keep falling on the seven Normal houses into early February?
target:
  goods: ["Thick Leather", "Rugged Leather"]
  houses: [111, 113, 114, 116, 117, 120, 124]
  column: min_med
  base_window: [2026-12-14, 2026-12-18]
  target_window: [2027-02-01, 2027-02-07]
  window_stat: median
  measure: log_change
  against: absolute
  valid_day: {hours_min: 18, item_obs_min: 12}
  min_valid_days: {base: 4, target: 4}
  extend_days: 3
horizon_days: 48
forecast: {q10: -0.75, q50: -0.30, q90: 0.10}
baseline_spread: 0.5
reasoning: >
  Measured Nov 28-30 to Dec 10-12: Thick Leather -13% a week on 114 (5 of 7 houses fell), Rugged Leather -16% (7 of
  7), listed units +31% a week, launch drift on 114 -4% and +4% (Nov 8-13 scans). Pattern 1 (patterns.md): a band's
  materials fall fastest in the first weeks after the crowd passes, then slowly, so the -14% a week is not carried
  for seven weeks (that would be -0.9); half of it, -0.30. Up side: crafted Tier 1 (36 Leatherworking pieces) might
  use Rugged Leather in bulk, and Hardcore may draw sellers away from Normal; q90 +10%.
baselines: [no_change, no_change_spread]
decision: >
  Sell leather each day he logs in (the call of 2026-12-14-hold-or-sell.md) or hold it for later demand. At the
  median, a skin held seven weeks loses a quarter of its price; above q90 holding would have paid.
worth_10g: yes (a few hundred Thick and Rugged Leather over seven weeks at 5s-14s, a quarter of it lost at the median)
score_on: 2027-02-11
```

```yaml
id: P2026-12-raid-herbs-q1
stated: 2026-12-14
freeze_deadline: 2026-12-22T10:00Z
event: none (after the Dec 9 unlock and the Dec 11 hotfix; between tiers, spring raids guessed for early April)
question: Do the level 50-60 raid herbs fade from their post-unlock level by early February?
target:
  goods: ["Dreamfoil", "Gromsblood", "Golden Sansam", "Mountain Silversage", "Plaguebloom", "Icecap"]
  houses: [111, 113, 114, 116, 117, 120, 124]
  column: min_med
  base_window: [2026-12-14, 2026-12-18]
  target_window: [2027-02-01, 2027-02-07]
  window_stat: median
  measure: log_change
  against: absolute
  valid_day: {hours_min: 18, item_obs_min: 12}
  min_valid_days: {base: 4, target: 4}
  extend_days: 3
horizon_days: 48
forecast: {q10: -0.60, q50: -0.20, q90: 0.25}
baseline_spread: 0.5
reasoning: >
  Dreamfoil, Gromsblood and Golden Sansam rose 24-63% a week into the unlock on 114, rose on all seven houses from
  Nov 28-30 to Dec 10-12, and stayed up after the hotfix (Dreamfoil 56s on Dec 12, more than double Nov 28-30). Outside view (phases.md, patterns 3 and 4): consumables and their herbs
  peak in a raid's first weeks and fade once bosses are on farm; supply builds faster than demand; every Forever
  economy hotfix so far cut herb demand (Dec 11: a third fewer herbs in flasks). Listed units grow 40-50% a week.
  Against: more raiders reach 60 through January, and Classic 2019's scarce herbs rose through months 2-4. Median
  -20%, wide band.
baselines: [no_change, no_change_spread]
decision: >
  Sell herbs within the week (the call of 2026-12-14-hold-or-sell.md) or stockpile them for later. At the median,
  herbs held seven weeks lose a fifth; above q90 (+28%) stockpiling would have paid. Herbs are most of his gathering
  gold at level 50-60.
worth_10g: yes (a herbalist's flask herbs over seven weeks run to tens of gold)
score_on: 2027-02-11
```
