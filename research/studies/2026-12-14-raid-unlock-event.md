# The raid unlock of Dec 9 and the hotfixes around it: an event study on seven houses (Dec 14, 2026)

Script: `research/studies/raid_unlock_event.py` (takes a copy of the data branch and the release archives; prints
every table below; about 4 minutes from scratch, identical output on a second run). Data: hourly lowest listings of
the seven Normal houses (111, 113, 114, 116, 117, 120, 124) from Nov 28 07:26 UTC to Dec 14 07:29 UTC, 326-327
snapshots a house: the release archives (every item) through market day Dec 12, the data branch's hourly tree
(tracked items) after it. Day 0 is the 24 hours after the unlock (Dec 9 23:00 UTC = 4 pm Phoenix).

## The answer in plain words

**For his raid week of Jan 12: buy the kit each week; do not stock it now.**

1. **Jan 12 is not an unlock, and nothing in this event says an ordinary raid week has a run-up.** The unlock's
   spike lasted about three and a half days (Dec 8 evening to Dec 11 evening) and is over. Since the Dec 11 hotfix
   the kit has sat flat: about **27-28g a week** at the median house (house 114: 26.8g on day 3; 28-35g if bought in
   the evening), against 22.9g (114: 18.6g) in late November. Its herbs now cost a third less to turn into potions,
   so the cost floor is lower than in November.
2. **Stocking four weeks now (about 107g on 114) wins nothing at the median.** The draft card below puts the kit for
   Jan 12-18 at -6% against Dec 16-20 (band -26% to +20%): waiting saves about 1.6g on that week at the median, and
   stocking would have saved about 5g a week only above q90. Against that, every economy hotfix since Dec 1 has cut
   costs (Dec 11 took about 10g a week off this kit in one evening), and the 100g would sit outside the reserve goal.
   The habit that does pay is known: buy before 5 pm Phoenix, not from 6 to 10 pm (`2026-12-14-buy-timing.md`,
   about 1g a week). Keep at most one week's kit ahead.
3. **The next unlock (the spring raids, guessed Apr 7) has a real buy-before window: buy 8-10 days ahead, never in
   the last three days.** On Dec 9 the kit cost 23.5-23.9g at day -10 to -8, 30.0g at day -3, 38.3g at day -2,
   45.2g the day before and 40-43g on the first two raid days (house medians; 114: 23.5g at day -8, 41.6g the day
   before). Buying the first raid week's kit on day -8 instead of day -1 saved about **21g a kit-week** (114: 18g).
   At the calendar's 0.8 scale for a content patch and with deeper supply, expect 10-15g a kit-week; for the first
   two raid weeks, 20-30g. There is no sell-into window for him (he is not an alchemist and no longer gathers herbs):
   as a new enchanter, **sell shards and Nexus Crystals before an unlock, not into it** (Large Brilliant Shard fell
   from -2% on day -1 to -32% by day 2, Nexus Crystal +5% to -16% on day 0: raid loot gets disenchanted), while the
   essences held (+2% to +19%).

**What the unlock did** (against trade goods with no raid tag, which stayed flat within 3% on every house):

4. **Raid consumables ran +42% (houses +17% to +67%) and peaked on the unlock night**, day 0 on 5 of 7 houses (the
   kit: 7 of 7), not the day before as the prior says. The rise began about day -7 (+23% for the kit) and most of it
   came in the last two days. The dearest hours were the morning of the unlock (6 am Phoenix, Dec 9, 52g for the kit)
   and the first two raid evenings (47-48g). Healer goods ran hardest (+68%; +26% or more on every
   house), hunter goods least (+24%).
5. **It faded within three days, but only half of that was the unlock.** The Dec 11 hotfix (fewer herbs in flasks,
   elixirs and mana potions) took about 24% off the goods it changed against the raid goods it did not name, and 43%
   off Dark Rune and Death Lotus (now from the Undermine crate); the drop started about 18:00 UTC, four hours before
   the post said "now live". With that step put back the kit would have cost about 36.5g on days 2-3, not 27g: the
   unlock alone kept about two thirds of its rise through day 4 (persist about 0.5), the hotfix took the rest.
6. **Resistance potions split.** Fire protection was front-run: +29% a week before, +1% by day 2 (the Onyxia stock was
   built early). Frost, nature, shadow and arcane protection, which the prior gave +5%, ran **+100% to +200%** and
   still held +43% to +96% on day 4.5.
7. **Pre-raid BoE gear fell about a third** (-34% by day 3) instead of getting a last bump; it peaked a week before.
8. **Herbs ran far above their prior** (+69% against +8%); enchanting materials +33% at the peak with shards falling
   and essences holding; endgame crafting goods +12% and back to zero by day 3; elementals (Elemental Fire, Essence of
   Water) -30% to -48%; Mooncloth -22% (the Dec 8 cut in reputation recipes' Mooncloth, 12 to 4 in the Bottomless
   Reagent Bag); Runecloth and Bolts flat; Felcloth -13%.

**The hotfixes:** Dec 1 (food, drink, bandages, healing potions) moved nothing that matters to him: food -3%,
healing potions -10% (wide), mana potions +8%, raid consumables +2% (-4% to +7%) over the next 36 hours. Dec 8 (the
reputation recipes' reagents): Mooncloth -22% (-27% to -18%) against crafting goods it did not name, Thorium Bar -7%;
Golden Pearl and Magenta Dye rose about 20%, the wrong way for a cost cut (more of those recipes are now worth
crafting). Dec 11: above.

**Against the priors** (`config/priors.yaml event_types.raid_unlock`): the sizes of the role tags were about right;
the timing was wrong (lead 14 days, peak day -1, a 21-day fade: measured about 10 days by the prior's own ramp shape,
day 0, and 1-3 days). Fire resistance kept nothing (prior: 40% kept); the minor resistances, herbs and the healer
goods ran far above their prior; pre-raid gear and elementals went the other way. Five external findings
(`2026-12-14-raid-unlock-external.yaml`) propose the changes; none is applied.

## Tables

### 1. The tags of `raid_unlock`, as observed (median over goods; 7 houses)

"peak" is the mean over houses of each house's highest day from -7 to 3 (a maximum, so it carries some noise
upward; the fit below is the less biased size), with a 90% interval widened by the design effect; "bin" and "lead"
are medians over houses; day 4 holds only the evening hours of Dec 14 (UTC 00-07), so it reads high (the evening
premium). "prior" is the prior's peak, with the calendar's emphasis (resist_fire x1.3, hyjal_raid x1.5).

| tag | goods a house | rho | peak (90%) | peak day | lead | day 3 | prior peak |
|---|---|---|---|---|---|---|---|
| raid_consumable | 135 | 0.28 | +42% (+21..+67) | 0 | 6 | +10% | +35% |
| raid_melee | 24 | 0.02 | +45% (+26..+66) | 0 | 5 | +9% | +35% |
| raid_caster | 21 | -0.14 | +44% (+30..+60) | 0 | 6 | +7% | +35% |
| raid_healer | 19 | 0.01 | +68% (+46..+94) | 0 | 7 | +15% | +32% |
| raid_tank | 9 | -0.06 | +72% (+46..+103) | 1 | 4 | +6% | +28% |
| raid_hunter | 11 | -0.13 | +24% (+12..+37) | -1 | 2 | +3% | +28% |
| resist_fire | 20 | 0.27 | +62% (+44..+82) | -1 | 6 | -2% | +48% |
| resist_frost | 8 | 0.04 | +128% (+117..+139) | 0 | 4 | +49% | +5% |
| resist_nature | 8 | 0.17 | +102% (+61..+154) | 0 | 8 | +42% | +5% |
| resist_shadow | 8 | 0.29 | +193% (+148..+247) | 0 | 9 | +88% | +5% |
| resist_arcane | 3 | 0.20 | +161% (+116..+216) | 1 | 9 | +146% | +5% |
| hyjal_raid | 6 | 0.23 | +80% (+50..+117) | 0 | 5 | +30% | +57% (day 14) |
| enchanting_mat | 33 | -0.12 | +33% (+26..+41) | 0 | 3 | +17% | +16% (day 2) |
| endgame_crafting | 158 | -0.19 | +12% (+7..+17) | 0 | 4 | -1% | +8% |
| pre_raid_bis | 89 (gear) | -0.09 | -7% (-14..-1) | -7 | 1 | -34% | +6% |
| farm_herb | 39 | 0.32 | +69% (+53..+86) | 0 | 5 | +21% | +8% |
| farm_elemental | 18 | 0.09 | +15% (+10..+21) | -6 | 2 | -6% | +11% |
| crafted_tier_mat | 9 | 0.04 | +13% (+2..+25) | -3 | 1 | -10% | +22% (day 21) |

Goods named by the Dec 8 or Dec 11 hotfixes left out, the raid tags are smaller: raid_consumable +27% (103 goods),
raid_healer +31%, raid_caster +13%, raid_melee +22%; herbs +56% (29). The named goods (mana potions, Mageblood,
flasks, the raid herbs) were the ones that ran.

Against the broad control (every good with no raid_unlock tag, as `server_lifecycle`), every tag reads 15-25 points
lower, because that control itself rose +15% to +25% into the unlock and gave most of it back: it holds the
Faire's turn-ins (Dec 7-14), the low-level goods the Dec 8 reputation quests bought (Waylaid Crates +100% and more),
and sub-60 potions and elixirs bought in place of dear ones (Greater Mana Potion, Arcane Elixir: +140% and more).
**Method note for the public instruments:** a "house level" built from every untagged good moves with a raid unlock;
read around an event, it hides a fifth of the effect.

### 2. The prior's profile fitted to each house (the unlock alone: the Dec 11 step out of the goods it names)

Least squares of `forecast.profile_effect` (less its value over the base days) on each house's daily path, days -12
to 3. runup: mean of the 7 house fits, 90% t interval widened by the design effect (n_eff = 7 / (1 + 6 rho)); lead,
peak, decay, persist: medians; "@4.5": the fitted level on day 4.5 (the part the data pin down; decay and persist are
not separately identified 4 days after the peak). "persist if decay 21": the persist the fit needs with the prior's
decay held at 21 days: negative means a 21-day fade cannot reach the day-3 level at all.

| tag | runup (90%) | n_eff | lead | peak | decay | persist | @4.5 | persist if decay 21 | prior: runup lead peak persist decay |
|---|---|---|---|---|---|---|---|---|---|
| raid_consumable | +0.33 (+0.17..+0.49) | 2.6 | 12 | 0.5 | 2 | +0.37 | +14% | -3.3 | 0.30 14 -1 0.50 21 |
| raid_melee | +0.23 (-0.05..+0.51) | 6.1 | 12 | -0.5 | 2 | +0.57 | +14% | -2.4 | 0.30 14 -1 0.50 21 |
| raid_caster | +0.25 (-0.03..+0.52) | 7.0 | 12 | 0.5 | 1 | +0.51 | +18% | -1.5 | 0.30 14 -1 0.50 21 |
| raid_healer | +0.46 (+0.22..+0.70) | 6.4 | 5 | 0.5 | 2 | +0.61 | +44% | -2.1 | 0.28 14 -1 0.50 21 |
| raid_tank | +0.30 (-0.01..+0.61) | 7.0 | 6 | -3.0 | 3 | -0.14 | +30% | -2.5 | 0.25 14 -1 0.45 21 |
| raid_hunter | +0.15 (-0.03..+0.33) | 7.0 | 5 | -1.0 | 2 | +0.29 | -6% | -2.0 | 0.25 14 -1 0.45 21 |
| resist_fire | +0.45 (+0.37..+0.53) | 2.6 | 14 | 0.5 | 2 | +0.04 | -2% | -5.2 | 0.30 14 -1 0.40 21 (x1.3) |
| resist_frost | +0.70 (+0.60..+0.80) | 5.5 | 10 | 0.5 | 1 | +0.58 | +56% | -2.5 | 0.05 7 3 0.50 21 |
| resist_nature | +0.72 (+0.51..+0.93) | 3.4 | 14 | 1.0 | 1 | +0.54 | +43% | -2.2 | 0.05 7 3 0.50 21 |
| resist_shadow | +1.07 (+0.73..+1.41) | 2.6 | 14 | 1.0 | 2 | +0.56 | +96% | -2.1 | 0.05 7 3 0.50 21 |
| resist_arcane | +0.80 (+0.53..+1.07) | 3.1 | 14 | -2.0 | 1 | +1.42 | +185% | +0.5 | 0.05 7 3 0.50 21 |
| hyjal_raid | +0.59 (+0.29..+0.89) | 3.0 | 14 | 0.0 | 2 | +0.57 | +50% | -2.3 | 0.30 14 14 0.60 28 (x1.5) |
| enchanting_mat | +0.24 (+0.16..+0.33) | 7.0 | 6 | 0.0 | 7 | +0.58 | +17% | -2.4 | 0.15 10 2 0.70 28 |
| endgame_crafting | +0.11 (+0.06..+0.16) | 7.0 | 8 | 0.5 | 2 | -0.04 | -1% | -5.1 | 0.08 10 0 0.60 21 |
| pre_raid_bis | -0.34 (-0.52..-0.15) | 7.0 | 14 | -1.5 | 2 | +1.61 | -36% | +3.0 | 0.06 10 -2 -1.5 45 |
| farm_herb | +0.50 (+0.41..+0.59) | 2.4 | 14 | 0.5 | 2 | +0.43 | +22% | -3.3 | 0.08 10 -1 0.50 21 |
| farm_elemental | +0.01 (-0.14..+0.16) | 4.6 | 5 | 0.5 | 4 | -1.08 | -4% | -23 | 0.10 10 -1 0.50 21 |
| crafted_tier_mat | +0.10 (-0.09..+0.29) | 5.6 | 5 | -2.5 | 3 | -0.18 | -7% | -0.6 | 0.20 0 21 0.60 30 |

The fitted lead (10-14 for the large tags) is longer than the descriptive one of table 1 (5-7 days) because the
prior's ramp is `frac^1.5`: it stays low for most of the lead and rises steeply at the end, which is what happened.
The measured levels include each tag's weekly drift: for raid_consumable (-4%/week) about -0.06 by day 0 and -0.08
by day 3, so the event part alone is about 0.39 at the peak and keeps about half (0.5) by day 4. For pre_raid_bis
(-5%/week) about -0.10 of the -0.34 is drift.

### 3. His goods, one by one (pooled median of the seven houses, against the control)

| good | day -7 | -3 | -1 | 0 | 1 | 2 | 3 | peak day | base (median house) |
|---|---|---|---|---|---|---|---|---|---|
| Major Mana Potion | +23% | +75% | +145% | +155% | +153% | +70% | +85% | 0 | 1.00g |
| Greater Mageblood Elixir | +22% | +63% | +144% | +150% | +115% | +19% | +15% | 0 | 1.22g |
| Dark Rune | +29% | +18% | +46% | +38% | +28% | -13% | -7% | -2 | 1.94g |
| Sage's Tea | -3% | +7% | +9% | +7% | +2% | -13% | -2% | -6 | 27s |
| Lesser Mana Oil | +1% | +1% | +67% | +133% | +121% | +51% | +46% | 0 | 12s |
| Greater Cleric's Elixir | +15% | +27% | +122% | +139% | +128% | +13% | +16% | 0 | 98s |
| Flask of Distilled Wisdom (5 houses) | +50% | +50% | +80% | +83% | +95% | +35% | +52% | 1 | 23.8g |
| Flask of the Titans (5) | +19% | +50% | +58% | +69% | +74% | +20% | +24% | 1 | 23.9g |
| Gromsblood | +34% | +77% | +135% | +163% | +192% | +121% | +123% | 1 | 27s |
| Dreamfoil | +53% | +74% | +135% | +148% | +152% | +132% | +177% | 3 | 22s |
| Black Lotus | +55% | +50% | +52% | +51% | +52% | +9% | +38% | -2 | 8.47g |
| Mountain Silversage | +6% | +24% | +15% | +19% | +3% | -15% | +9% | -2 | 14s |
| Greater Fire Protection Potion | +29% | +25% | +24% | +25% | +4% | +1% | +1% | -7 | 1.20g |
| Greater Shadow Protection Potion (5) | +19% | +17% | +62% | +63% | +54% | +40% | +65% | 3 | 90s |
| Large Brilliant Shard | +6% | -4% | -2% | -3% | -15% | -32% | -32% | -7 | 3.00g |
| Nexus Crystal (6) | +2% | +4% | +5% | -16% | -15% | -15% | -14% | -2 | 69.3g |
| Greater Eternal Essence | +11% | +14% | +19% | +19% | +17% | +8% | +2% | 0 | 3.71g |
| Illusion Dust | -18% | -20% | -1% | +11% | -3% | -25% | -23% | 0 | 22s |
| Mooncloth | -0% | +2% | -13% | -22% | -26% | -24% | -18% | -4 | 62.0g |
| Felcloth | +30% | +31% | -3% | -2% | -6% | -8% | -12% | -6 | 77s |
| Runecloth | -0% | -1% | -4% | -2% | -1% | -2% | -3% | -7 | 5s |

Evening hours only (UTC 00-08, 5 pm to 1 am Phoenix), like for like, the last day included: Major Mana Potion +64%
(day -3), +181% (0), +76% (2), +94% (3), +106% (4); Greater Mageblood +60%, +174%, +37%, +6%, +38%; the kit 29.1g,
46.1g, 29.8g, 31.6g, 30.6g. So since the hotfix the kit is flat, not still falling.

### 4. The hotfixes

| hotfix | group | goods a house | change against the control | less the raid goods it did not name (houses) | last 24 h |
|---|---|---|---|---|---|
| Dec 11 (06-18 UTC Dec 11 to 12-36 h after the post) | herbs it cuts | 11 | -23% | **-16%** (-23% to -7%) | -8% |
| | products it changes (flasks, mana potions, Mageblood, ~25) | 25 | -30% | **-24%** (-35% to -6%) | -25% |
| | crate adds (Dark Rune, Death Lotus) | 2 | -48% | **-43%** (-50% to -15%) | -44% |
| | raid goods it did not name (the reference) | 277 | -8% | 0 | 0 |
| | other herbs | 29 | -15% | -8% (-13% to -3%) | -6% |
| Dec 1 (24 h before to 12-36 h after) | food and drink | 138 | -3% (-4 to -1) | | |
| | bandages / healing potions | 12 / 11 | +1% / -10% (-21 to +2) | | |
| | mana potions (not named) / raid consumables | 6 / 135 | +8% / +2% (-4 to +7) | | |
| Dec 8 (days -4..-3 to -1..0, against crafting goods not named) | Mooncloth | | **-22%** (-27 to -18) | | |
| | Thorium Bar / Bolt of Runecloth / Cerulean Dye | | -7% / -2% / +4% | | |
| | Golden Pearl / Magenta Dye | | +20% / +21% | | |

The kit's goods across Dec 11 (against the control; the reference fell 8%): Major Mana Potion -36% then -25% in the
last 24 hours, Greater Mageblood -49% / -46%, Dark Rune -33% / -22%, Sage's Tea -13% / +4%. In the 2-hour medians the
kit went from 41g (12-18 UTC Dec 11) to 30g by 00 UTC Dec 12: one evening. The herbs bounced back half of their step
within two days (Dreamfoil and Mountain Silversage back above their pre-hotfix level against the control by
Dec 13's evening); the products
and the crate goods did not.

### 5. The kit in gold (assumption: 8 Major Mana Potion, 4 Greater Mageblood Elixir, 4 Dark Rune, 4 Sage's Tea a week)

The median hourly lowest listing of each good over the day, summed. Day 4 is evening hours only.

| day | 111 | 113 | 114 | 116 | 117 | 120 | 124 | median |
|---|---|---|---|---|---|---|---|---|
| -11 to -10 (Nov 29-30) | 18.0-18.5 | 22.1-22.9 | 18.6-19.0 | 31.6-40.6 | 24.8-30.3 | 19.3-22.6 | 22.9-23.0 | 22.6-22.9 |
| -8 | 23.8 | 30.2 | 23.5 | 40.8 | 29.0 | 18.6 | 23.9 | 23.9 |
| -7 | 22.6 | 30.7 | 23.5 | 44.7 | 35.0 | 19.0 | 27.3 | 27.3 |
| -5 | 25.3 | 30.6 | 27.1 | 37.7 | 41.2 | 26.9 | 29.4 | 29.4 |
| -3 | 27.8 | 34.9 | 29.7 | | 45.4 | 23.0 | 30.2 | 30.0 |
| -2 | 33.1 | 43.5 | 35.7 | 52.6 | 43.1 | 21.9 | 38.3 | 38.3 |
| -1 | 38.6 | 49.3 | 41.6 | 58.8 | 51.1 | 26.4 | 45.2 | 45.2 |
| 0 | 37.6 | 49.1 | 39.9 | 59.8 | 62.7 | 36.8 | 43.0 | 43.0 |
| 1 | 38.4 | 46.9 | 40.2 | 58.5 | 44.2 | 28.6 | 39.4 | 40.2 |
| 2 | 22.1 | 27.6 | 22.8 | 38.4 | 34.1 | 25.8 | 26.5 | 26.5 |
| 3 | 24.8 | 31.5 | 26.8 | 36.7 | 34.8 | 21.4 | 27.9 | 27.9 |
| 4 (evening) | 28.5 | 36.9 | 29.6 | | 44.3 | 21.8 | 30.1 | 29.9 |

Without the Dec 11 step (each good's own step per house put back): 36.8g on day 2 and 36.3g on day 3. Every 6 hours
(median of houses): 26-28g Dec 5-6, 30-33g Dec 7 to Dec 8 morning, 39-41g from Dec 8 noon UTC, 47.3g the morning of Dec 9,
42.6-47.4g through Dec 11 noon, 36.6g Dec 11 18h, 24-30g from Dec 12, 27-35g since (the higher figures are evenings).

What is at stake, per kit-week:
- **Buying before an unlock**: day -8 instead of day -1, 21.3g (114: 18.1g); day -3 instead of day -1, 15g.
- **The Dec 11 hotfix**: about 9-10g off every kit-week since.
- **Stocking for Jan 12 now**: four weeks at today's 26.8g (114) is 107g. At the draft card's median (-6%) waiting
  saves 1.6g on the Jan 12 week; at its q90 (+20%) stocking would have saved 5.4g; a cost-cutting hotfix like Dec 11
  would cost the stock about 35% (9-10g a week).

## Prediction card drafts (not frozen)

Both follow research/predictions/README.md: a decision line (rule 6), a base window of five market days that crosses
no event, a freeze with a lead of at least half the horizon (rule 7), and windows chosen not to cluster with the
frozen cards (rule 12): no frozen card has a target window in January, and the spring card's target (Apr 7-9) does
not overlap P2026-12-raid-runup-q2's (Mar 31-Apr 6). Freezing is a separate step (`wowgold predict freeze`), for the
owner to take or leave.

### Draft A: the kit in the raid week of Jan 12

```yaml
id: P2026-12-raid-week-kit
stated: 2026-12-14
freeze_deadline: 2026-12-28T10:00Z
event: none (his first raid week; for the market the fifth week of the Dec 9 raids, Winter Veil Dec 15 - Jan 2)
question: What will a Holy priest's weekly raid kit cost on the seven Normal houses in the raid week of Jan 12, against Dec 16-20?
target:
  goods: ["Major Mana Potion", "Greater Mageblood Elixir", "Dark Rune", "Sage's Tea"]
  houses: [111, 113, 114, 116, 117, 120, 124]
  column: min_med
  base_window: [2026-12-16, 2026-12-20]
  target_window: [2027-01-12, 2027-01-18]
  window_stat: median
  measure: log_change
  against: absolute
  valid_day: {hours_min: 18, item_obs_min: 12}
  min_valid_days: {base: 4, target: 4}
  extend_days: 2
horizon_days: 27
forecast: {q10: -0.30, q50: -0.06, q90: 0.18}
baseline_spread: 0.3
reasoning: >
  Dec 9 event study (research/studies/2026-12-14-raid-unlock-event.md): the unlock spike lasted three and a half
  days and was over by Dec 12; since the Dec 11 hotfix the kit has been flat (27-28g at the median house, evening
  hours 30-32g). An ordinary raid week showed no run-up in this record. The tag drift (raid_consumable -4% a week to
  Dec 30, then -1%) gives about -9% over the horizon; more raiders reach 60 and Winter Veil adds play time (both up);
  every economy hotfix so far cut costs (down, fat tail). Median -6%, band -26% to +20%.
baselines: [no_change, no_change_spread, priors]
decision: >
  Whether to stock the kit for Jan 12 during Dec 16-20 or buy it that week. At the median buying that week saves
  about 1.6g on 114 (27g kit) and keeps about 100g of four weeks' stock in the reserve goal; only above q90 (+20%)
  would stocking have saved about 5g a week. The call is to buy weekly, outside 6-10 pm Phoenix.
worth_10g: no (about 2-5g a week; a card for the record of the weekly-versus-stock rule)
score_on: 2027-01-22
```

Note: worth_10g is honest at "no": the gold is small. Freeze it only if the owner wants the weekly-buy rule on the
record; it changes the decision only at an outcome above +20%.

### Draft B: the next unlock's buy-before window

```yaml
id: P2026-12-spring-unlock-kit
stated: 2026-12-14
freeze_deadline: 2027-03-26T10:00Z
event: spring-2027 (the spring raids; the day is a guess, Apr 7; move both windows by the same days to Blizzard's date before freezing)
question: Will the healer raid kit on the seven Normal houses cost more on the unlock day and the two after it than three weeks before?
target:
  goods: ["Major Mana Potion", "Greater Mageblood Elixir", "Dark Rune", "Sage's Tea"]
  houses: [111, 113, 114, 116, 117, 120, 124]
  column: min_med
  base_window: [2027-03-15, 2027-03-19]
  target_window: [2027-04-07, 2027-04-09]
  window_stat: median
  measure: log_change
  against: absolute
  valid_day: {hours_min: 18, item_obs_min: 12}
  min_valid_days: {base: 4, target: 2}
  extend_days: 0
horizon_days: 22
forecast: {q10: 0.00, q50: 0.35, q90: 0.75}
baseline_spread: 0.35
reasoning: >
  Dec 9 on seven houses: the kit went from 22.9g (late November) and 23.9g (day -8) to 45.2g (day -1) and 43.0g
  (day 0), +0.68 in log from late November to the peak, nearly all of it in the last 8 days. The calendar scales a
  content patch to 0.8 of an unlock (+0.54); the spring raids are 10 and 20 players (no 40), supply is deeper and the
  Dec 11 hotfix made the kit cheaper to craft: median +0.35 (+42%), band 0 to +112%. The date is a guess; a slip
  moves both windows.
baselines: [no_change, no_change_spread, priors]
decision: >
  When to buy the first two weeks of the spring raids' kit. At the median, buying by day -8 (about Mar 30) instead
  of on the unlock day saves about 30% of a kit-week, 8-10g each, 16-20g for two weeks; at q90 about 15g a week. If
  the outcome is below q10 (no run-up), buying early cost nothing but gold tied up for a week.
worth_10g: yes
score_on: 2027-04-12
```

## Method

- **Event time.** 24-hour bins anchored at the unlock (bin k: k <= days since Dec 9 23:00 UTC < k + 1), not market
  days: the unlock falls 13 hours into market day Dec 9, so market days would split the unlock night. A good is
  priced in a bin with 6 or more snapshots; its price is the median of its hourly lowest listing (`min`).
- **Base**: days -12 to -10 (Nov 27 23:00 to Nov 30 23:00 UTC), before the Dec 1 hotfix; the prior's 14-day ramp had
  begun by then, so each fitted profile is taken less its own value over the base days.
- **Control**: trade goods of item level 35+ with no raid_unlock, Faire or holiday tag, not named by a hotfix here,
  20+ units listed, priced in every bin (37-43 a house). Flat within 3% on every house through the unlock. The broad
  control (`server_lifecycle`'s) is shown beside it (table 1, last paragraph).
- **Tags** are today's (`Universe.tags_for`); a tag's path is the median over its goods (20+ listed in the base for a
  stackable good, 1+ for gear). The forecast applies only the strongest tag of each item (`forecast.item_effect`);
  the tag paths here are of every good carrying the tag, so a herb is in farm_herb, raid_consumable and, for
  Dreamfoil, in all five resistance tags.
- **Fit**: a grid on lead (1-14), peak (-6 to +4, half days) and decay (1-28) days; runup and runup x persist by least
  squares; days -12 to 3 (day 4 is evening hours only).
- **Dec 11 step**: per good and house, the change from 06:00-18:00 UTC Dec 11 to 12-36 hours after the post, less the
  same change of the unnamed raid goods (277 a house), which share the unlock's fade; the step of the last 24 hours is
  taken off days 3-4. Prices began falling about 18:00 UTC, four hours before the post's 22:06, so the window before
  ends at 18:00. The raid nerfs of Dec 10-11 (enemy melee -25% in two raids, a Hyjal boss's spells -35%) fall in the
  same days and would lower consumable use; they cannot be told apart from the fade.
- **Hourly cover**: the collector runs only while the owner's Mac is awake. Snapshots per bin (median house): 24 on
  most days, 12-14 on days -2 and -1 (Dec 8 10-14 UTC and Dec 9 02-13 UTC missing), 14 on day 3 (Dec 13 08-16 UTC
  missing), 9 on day 4. Days with the morning hours missing read a little high (the evening premium of buy_timing).

## How independent are seven houses?

- They are seven markets with their own players and sellers, but one event, one patch schedule, one raid time (US
  evenings) and the same news. The design effect uses rho, the median pairwise correlation across houses of each
  tag's daily path changes before the event (days -12 to -3): 0.0-0.3 for most tags, 0.32 for herbs (the herb study
  found 0.3-0.8 on single herbs; a tag median averages that down), giving 2.4 to 7 effective houses. The intervals
  above use it.
- Houses replicate the market's noise around this one unlock, not the unlock itself. The next unlock is another
  draw: a different raid size, different bosses and resistances, a supply that is deeper by then, maybe a hotfix in
  the window. The between-event spread is not measured by anything here; the proposals shrink toward the priors for
  that reason, and none should be read as more than one observation of an unlock.
- The hotfixes are common to all houses at the same hour: they do not average out across houses. That is why the
  Dec 11 step is taken out per good before the fit, and why the "unlock alone" figures carry its uncertainty too.
- Each tag's goods move together (one raid, one market): a tag with 100 goods on a house is closer to one observation
  than to a hundred. Tags with 3-9 goods (resist_arcane, raid_tank, hyjal_raid, crafted_tier_mat) are anecdotes.

## What this left for the code (done Dec 14: `src/wowgold/event_study.py`)

`research.find_event_studies` measures this event from Dec 16 (seven days after its start; hyjal_raid from Dec 26)
with: one house (house 114's daily rows, Auctionator's backfill before Nov 27); a pre window of [start - lead - 7,
start - lead] = Nov 18-25 for a 14-day lead, which is Auctionator scan days, another source; the 75th
percentile of `mkt_avg` over days -3 to +1 as the peak; a control of every untagged good (the broad control, which
rose 15-25% here); a runup-only proposal, halfway to the measurement whatever the evidence. None of that is a bug,
but the timing parameters it never proposes were the ones most wrong here. A finder that reads seven houses, a
narrow control and the profile fit above would be the upgrade; it is left for a session that owns `research.py`.

**Done the same night.** The method above now lives in `src/wowgold/event_study.py`, which this script and
`research.find_event_studies` share (the script's tables and JSON came out identical before and after the move).
The finder reads every dated calendar event that started in the last 45 days, on the seven Normal houses, from the
hourly API rows (the API's daily rows fill a house's pre-window where the hourly tree does not reach: five houses
keep it only from Dec 2, and it is kept 30 days; Auctionator scans are never read), against this study's control
built causally from item metadata and tags (trade goods of level 35+, none of the event's tags nor those of any
other event whose window overlaps, no quest turn-ins, 20+ listed in the base, priced in 85% of the bins). A tag is
read once the data hold full bins up to its prior peak + 2 days. It fits size and timing per house, widens the
intervals by the design effect, proposes a parameter only when its interval excludes the prior, and moves it at
most halfway (the event's spread around its type is taken equal to the prior's sd, so one event never weighs more
than the prior); a parameter proposed for an event is not proposed again for it. It reads the paths as observed:
a hotfix inside the window (Dec 11 here) is not taken out, which this study did by hand.
