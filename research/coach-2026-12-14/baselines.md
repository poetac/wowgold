# Coach baselines: month-scale facts from the archive (measured Dec 14, 2026)

Source: the data branch copy at /tmp/datastore (read only). Scripts: /tmp/coach/scripts/ (common.py, summ.py, t1*.py,
t2*.py, t3*.py, t4*.py, t5.py, tailor.py, health.py, addon.py). Prices are gold (g) unless marked; "price" is the
daily `min_med` (median of the day's hourly lowest listings) unless it says p50.

Windows used throughout:
- **W0** = market days Nov 28-30 (the API's first full days); **W1** = Dec 4-6; **W2** = Dec 11-12 (the last two
  closed, full days). **Dec 13** is not closed: a provisional row rebuilt from the hourly files covers only 8 measured
  hours on every house, so by the 12-hour rule it is **dropped** from every baseline and only shown as "Dec 13 prov.".
- Dropped days: Nov 27 on all seven houses (2 hours covered) and Dec 13 (8 hours, provisional). Kept: 15 market days
  per house (Nov 28 to Dec 12), of which 13 have 20+ hours (Dec 1: 18.6 h, Dec 8: 15.3 h).
- Weekly slopes: log-linear fit of price on day over Nov 28 to Dec 12 ("14-day") or Dec 6 to 12 ("last 7"), given as
  % per week; "med 7h" = median of the seven houses' slopes.
- "Against the house's own level" = the good's log change minus the median log change of every commodity with 20+
  units listed on that house (the control of research/studies/server_lifecycle.py), base Nov 28-29.
- Sales: `sold_sure` (certain sales, a lower bound) and `sold_lo` (whole listings gone from the bottom of the book:
  an upper bound that also counts cancels), both per 24 measured hours. `sold_lo` is a new series from market day
  Dec 1 (the buyer's order change in docs/DATA.md); Nov 28-30 values are the old count and are not comparable.

---

## 1. Mooncloth and Felcloth

Price path on house 114 (min_med, g):

| | Nov 11* | Nov 20* | Nov 27* | Nov 28 | Dec 1 | Dec 5 | Dec 8 | Dec 9 | Dec 10 | Dec 11 | Dec 12 | Dec 13 prov. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Mooncloth | 18.0 | 49.9 | 57.4 | 60.0 | 63.1 | 64.4 | 56.9 | 51.9 | 48.6 | 46.0 | 49.0 | 54.0 |
| Felcloth | 0.93 | 0.48 | 0.65 | 0.68 | 0.88 | 0.87 | 0.79 | 0.70 | 0.69 | 0.63 | 0.66 | 0.61 |

\* Auctionator backfill (the day's lowest seen, house 114 only; scan days, not API days).

Summary, seven houses:

| | Mooncloth | Felcloth |
|---|---|---|
| 114 price W0 / W1 / W2 | 64.05 / 63.00 / 47.49 | 0.70 / 0.91 / 0.65 |
| 114 p50 W0 / W2 | 65.05 / 49.41 | 0.79 / 0.72 |
| change W0 to W2, 114 | -26% | -8% |
| weekly slope, 14-day, med 7h (114) | -13.8%/wk (-13.6%) | -10.0%/wk (-7.2%) |
| weekly slope, last 7 days, med 7h | -33%/wk | -43%/wk |
| W2 range over the 7 houses | 41.9 to 49.0 | 0.46 to 0.81 |
| listed units, 114: wk Nov 29-Dec 5 / wk Dec 6-12 | 84 / 244 | 671 / 1,163 |
| sold_sure per day, 114 (Dec 6-12 median) | 4.4 | 267 |
| sold_sure per day, sum of 7 houses | 22 | 709 |
| sold_lo per day, 114 (Dec 6-12 median) | 361 | 2,346 |

Weekly mean sales per day (Dec 6-12), Mooncloth: 111: 7.2 sure / 330 lo; 113: 4.9 / 309; 114: 5.0 / 305; 116: 1.3 /
22; 117: 0.4 / 19; 120: 2.1 / 41; 124: 3.6 / 65. The three big houses (111, 113, 114) carry about 85% of both counts.

**One cooldown's profit** (Forever's cooldown 95 h, static/client/cooldowns.json; recipe 2 Felcloth -> 1 Mooncloth as
config/routes/tailoring.yaml; profit = 0.95 x Mooncloth - 2 x Felcloth, the 5% cut taken, deposit ignored). Today
(114, W2): **43.8g per cooldown, about 332g per 30 days** (7.6 cooldowns) if every one sells. Projections from Dec 12:

| assumption | Feb 1: Mooncloth / profit per cd / per 30 days | Apr 1: Mooncloth / profit per cd / per 30 days |
|---|---|---|
| A: the 14-day pace holds (Mooncloth -13.8%/wk, Felcloth -10%/wk) | 16.1g / 14.7g / ~111g | 4.6g / 4.1g / ~31g |
| B: half that pace (-7%/wk, -5%/wk) | 28.0g / 25.7g / ~195g | 15.2g / 13.8g / ~105g |
| C: the level holds after the raid-week drop (-2%/wk, Felcloth flat) | 41.0g / 37.6g / ~285g | 34.6g / 31.6g / ~239g |

Reading: Mooncloth rose from 14-18g (Nov 11-13) to a 60-65g plateau (Nov 27-Dec 7), then fell about a quarter in the
raid-opening week on all seven houses (-24% against each house's own level, 6 of 7 houses down), while its listed
supply tripled on 114. Felcloth stays under 1g, so the input never matters: the cooldown's value is Mooncloth's price.
Even under assumption A a cooldown is still worth ~15g on Feb 1; under B, ~26g. The plan's own scenario prices (20g and
10g in config/routes/tailoring.yaml) sit between A and B for February.

Caveats: (1) 14 days is a short series with a structural break in the middle (raids Dec 9); a log-linear slope over it
mixes the plateau and the drop, and the last-7 slope (-33%) is the drop itself, not a pace to extrapolate (Dec 13's
provisional rows already read 47-54g, up from W2). (2) Real Mooncloth sales are not pinned down: it is listed about 1.2
units a listing, so a sale takes a whole listing and falls into `sold_lo`, which on 114 is mostly cancel-and-repost
churn (about 1,000 new units listed a day against ~200 standing). Certain sales are 4-5 a day on 114; the truth is
somewhere between 5 and ~300 a day, most likely tens. One player's 7-8 a month is small against either bound.
(3) The supply build-up (84 -> 244 listed) is the strongest sign that the fall continues; it is not in the slopes.

## 2. Enchanting materials

House 114, min_med (g); slopes are the median of 7 houses; sales are per day, Dec 6-12 median.

| good | W0 | W1 | W2 | Dec 13 prov. | W0->W2 | slope 14d | slope last 7 | W2 range 7h | sure/day 114 | lo/day 114 | listed 114 | reading |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Strange Dust | 0.010 | 0.011 | 0.012 | 0.011 | +20% | +9% | -1% | 0.011-0.022 | 692 | 19,052 | 7,816 | leveling, cheap |
| Soul Dust | 0.042 | 0.043 | 0.051 | 0.053 | +21% | +16% | +13% | 0.049-0.082 | 524 | 7,757 | 3,326 | leveling, rising |
| Vision Dust | 0.086 | 0.085 | 0.084 | 0.083 | -3% | +2% | +6% | 0.076-0.148 | 922 | 9,447 | 2,771 | flat |
| Dream Dust | 0.186 | 0.192 | 0.219 | 0.214 | +18% | +11% | +38% | 0.203-0.322 | 784 | 10,382 | 5,136 | leveling, rising |
| Illusion Dust | 0.192 | 0.159 | 0.151 | 0.150 | -21% | 0% | +14% | 0.149-0.268 | 380 | 7,665 | 4,600 | endgame, fell from 1.97g (Nov 11*) |
| Lesser Mystic Ess. | 0.085 | 0.088 | 0.096 | 0.089 | +13% | +4% | +14% | 0.090-0.189 | 134 | 1,035 | 835 | leveling |
| Greater Mystic Ess. | 0.242 | 0.252 | 0.278 | 0.262 | +15% | +6% | +5% | 0.260-0.437 | 85 | 1,032 | 693 | leveling |
| Lesser Nether Ess. | 0.415 | 0.494 | 0.564 | 0.544 | +36% | +25% | +33% | 0.564-0.878 | 93 | 1,030 | 654 | leveling, rising fast |
| Greater Nether Ess. | 1.266 | 1.539 | 1.774 | 1.799 | +40% | +26% | +8% | 1.774-2.547 | 178 | 1,332 | 1,028 | leveling, rising fast |
| Lesser Eternal Ess. | 1.150 | 1.296 | 1.254 | 1.235 | +9% | +8% | -4% | 1.254-2.185 | 224 | 2,343 | 1,479 | mixed |
| Greater Eternal Ess. | 3.275 | 3.719 | 3.477 | 3.366 | +6% | +8% | -10% | 3.477-4.527 | 230 | 2,253 | 1,640 | endgame, turning down |
| Small Glimmering Sh. | 0.040 | 0.039 | 0.044 | 0.042 | +12% | +5% | +4% | 0.044-0.122 | 95 | 1,308 | 782 | leveling |
| Large Glimmering Sh. | 0.361 | 0.370 | 0.464 | 0.450 | +29% | +24% | +16% | 0.457-0.904 | 177 | 1,339 | 1,177 | leveling, rising |
| Small Glowing Sh. | 0.100 | 0.097 | 0.136 | 0.140 | +36% | +21% | +71% | 0.095-0.224 | 22 | 539 | 437 | leveling, thin |
| Large Glowing Sh. | 0.283 | 0.280 | 0.360 | 0.426 | +27% | +28% | +63% | 0.282-0.875 | 20 | 377 | 190 | leveling, thin |
| Small Radiant Sh. | 0.756 | 0.690 | 0.790 | 1.044 | +4% | +16% | +15% | 0.766-1.550 | 172 | 1,202 | 820 | leveling |
| Large Radiant Sh. | 1.959 | 1.902 | 1.372 | 1.160 | -30% | -23% | -40% | 1.141-2.786 | 103 | 1,209 | 918 | falling |
| Small Brilliant Sh. | 0.679 | 0.690 | 0.747 | 1.270 | +10% | +18% | +42% | 0.697-1.905 | 19 | 322 | 312 | thin |
| Large Brilliant Sh. | 2.945 | 3.000 | 2.045 | 2.100 | -31% | -12% | -34% | 1.894-2.928 | 99 | 2,073 | 1,692 | endgame, falling |
| Nexus Crystal | 55.0 | 61.7 | 49.4 | 50.1 | -10% | -5% | -30% | 46.7-76.0 | 14 | 118 | 99 | endgame, falling |

\* Auctionator backfill, house 114.

As groups against each house's own level (W2 against Nov 28-29): endgame enchanting mats (Large Brilliant, Greater
Eternal, Illusion Dust, Nexus) **-17% on 114, -17% median of 7 houses, 6 of 7 houses down**; the mid tier (Vision,
Dream, Lesser/Greater Nether, Large Radiant, Small Brilliant, Lesser Eternal) **+10% on 114 and +10% median, no house
down**.

**Disenchanting a green vs vendoring it** (house 114, W2 prices less the 5% cut; vendor = median sell price of
uncommon armor or weapons in that item-level band in static/items.jsonl). The yields are the **standard Classic (1.12)
disenchant table, from memory; Forever's own table is not verified**: armor 75% dust / 20% essence / 5% shard,
weapons 20% dust / 75% essence / 5% shard; "1-2" counted as 1.5, "2-5" as 3.5, "2-3" as 2.5.

| item level | yields | DE armor | vendor armor | DE weapon | vendor weapon |
|---|---|---|---|---|---|
| 36-40 | Vision 1-2, Greater Mystic, Large Glowing | 19s | 33s | 34s | 97s |
| 41-45 | Vision 2-5, Lesser Nether, Small Radiant | 41s | 48s | 70s | 145s |
| 46-50 | Dream 1-2, Greater Nether, Large Radiant | 81s | 70s | 202s | 189s |
| 51-55 | Dream 2-5, Lesser Eternal, Small Brilliant | 94s | 94s | 152s | 259s |
| 56-60 | Illusion 1-2, Greater Eternal, Large Brilliant | 125s | 122s | 386s | 371s |
| 61-65 | Illusion 2-5, Greater Eternal 2-3, Large Brilliant | 213s | 173s | 639s | 475s |

Reading: no enchanting material is at a scarce endgame level. The endgame mats are **falling** (supply from level-60
dungeons is outrunning demand: Large Brilliant -31%, Large Radiant -30%, Nexus -10% since W0, Illusion Dust a tenth
of its Nov 11 price), while the mats enchanters level on (Nether essences, Dream and Soul Dust, Glimmering/Glowing
shards) are **rising** 15-40%, the leveling wave moving up through the tiers. At today's prices disenchanting a green
is about break-even with the vendor: better for item level 46-50 and 61-65 armor (+15-25%), worse below 46 and for
most weapons below 56. The case for Enchanting is the skill and the endgame enchants, not the dust income.

Caveats: the DE table is Classic's, not measured on Forever; the vendor figure is a band median, not his actual
items; a green that sells on the auction house above its vendor price beats both. Essences and shards are often
listed in small lots, so their `sold_sure` undercounts like Mooncloth's.

## 3. The raid consumable basket (config/shopping.yaml, "First raid week", Holy priest, two nights)

Core: 8 Major Mana Potion, 4 Greater Mageblood Elixir, 4 Dark Rune, 4 Sage's Tea, 2 Lesser Mana Oil. Extra: 4 Greater
Cleric's Elixir, 2 Major Mender's Potion, 2 Elixir of the Sages. Cost = qty x the day's min_med (the median of the
day's lowest listings: what the first units cost, not a deep buy).

House 114, gold per raid week:

| | Nov 28 | Nov 30 | Dec 2 | Dec 4 | Dec 6 | Dec 8 | Dec 9 | Dec 10 | Dec 11 | Dec 12 | Dec 13 prov. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| core | 18.5 | 20.8 | 23.4 | 26.4 | 27.5 | 36.7 | **43.6** | 40.3 | 29.3 | 23.3 | 27.5 |
| core + extra | 25.0 | 29.7 | 31.1 | 37.1 | 37.7 | 48.2 | **57.7** | 53.3 | 39.9 | 29.9 | 34.6 |
| later (3 Gr. Fire Prot.) | 2.2 | 2.5 | 3.3 | 3.5 | 2.9 | 3.3 | 3.8 | 3.0 | 2.9 | 2.9 | 3.5 |

Cross-house, W2 (Dec 11-12 median), core / core+extra: 111 25.5 / 34.5; 113 31.0 / 40.4; **114 26.3 / 34.9**; 116 43.5 /
58.8; 117 38.2 / 69.1; 120 25.2 / 36.0; 124 30.3 / 43.6. The 14-day slope is +18% to +35% a week on every house (the
run-up), but on 114 the last 7 days fell -11%/wk (core) and -13%/wk (core+extra).

Individual goods, house 114:

| good | W0 | W1 | W2 | Dec 9 peak | Dec 13 prov. | W0->W2 | slope last 7 (med 7h) | W2 range 7h | sure/day 114 | listed 114 |
|---|---|---|---|---|---|---|---|---|---|---|
| Major Mana Potion | 0.95 | 1.45 | 1.65 | 2.60 | 1.80 | +74% | +16% | 1.57-2.48 | 42 | 1,918 |
| Greater Mageblood Elixir | 1.10 | 1.50 | 1.43 | 2.99 | 1.33 | +30% | -14% | 1.37-2.81 | 108 | 1,534 |
| Flask of Distilled Wisdom | 20.0 | 27.4 | 29.7 | 36.97 | 31.0 | +49% | -12% | 28.8-46.0 | 20 | 251 |
| Greater Cleric's Elixir | 0.89 | 1.10 | 1.17 | 2.07 | 0.99 | +32% | +1% | 1.09-2.99 | 123 | 1,436 |
| Dark Rune | 1.42 | 1.93 | 1.52 | | 1.58 | +7% | -31% | 1.01-2.41 | 44 | 1,088 |
| Sage's Tea | 0.26 | 0.29 | 0.24 | | 0.30 | -8% | -30% | 0.22-0.45 | 536 | 5,010 |

"Mageblood Elixir" (20007) and Brilliant Mana Oil have no rows on any house: in Forever the raid version is Greater
Mageblood Elixir (250341).

Reading: the basket doubled into the raid opening (25g Nov 28 -> 58g Dec 9 for core+extra) and gave most of it back
by Dec 12 (30g), after the Dec 11 alchemy hotfix cut herb needs. A raid week today costs **about 26g core, 35g with
extras** on 114, one of the cheapest of the seven houses (116 and 117 are 60-70% dearer). Major Mana Potion is the
exception: it is still +74% over W0 and the biggest line (13g of the 26g core). One Flask of Distilled Wisdom per night
would add about 60g a week, almost double the rest of the basket.

Caveats: min_med prices the cheapest units; buying 8 Major Mana at once can climb the book a little. Dec 9 to 12 is a
peak and a hotfix in four days: the "trend" here is two events, not a drift.

## 4. Month-scale group trends

Index = median over the group's goods of the log change from the Nov 28-29 base, shown as %. "abs" is the price
itself; "rel" takes off the house's own level (control). House 114 and the median of the seven houses.

The control itself (all commodities, 20+ listed) on 114: Dec 1 +0.2%, Dec 5 +0.5%, Dec 8 +5.2%, **Dec 9 +13.7%**, Dec 10
+8.4%, Dec 11 +3.0%, Dec 12 +0.3% (other houses peak +9% to +19% on Dec 9). The raid opening lifted the whole house
for three days, then it came back.

| group | 114 rel Dec 5 | 114 rel Dec 9 | 114 rel Dec 12 | 114 abs W2 | 114 rel W2 | 7h median rel W2 | houses down (rel) Dec 12 |
|---|---|---|---|---|---|---|---|
| leveling_metal (LC basket) | +2 | -5 | +1 | 0 | -1 | -3 | 5 of 7 |
| scarce_endgame (LC basket) | +1 | -10 | -19 | -14 | -16 | -20 | **7 of 7** |
| raid_goods (LC basket) | +16 | +44 | +25 | +28 | +26 | +13 | 1 of 7 |
| high_end_recipes (LC basket, thin) | +13 | +7 | -18 | -8 | -10 | -10 | 6 of 7 |
| Runecloth + bolt | -4 | -17 | -4 | -4 | -5 | -4 | 6 of 7 |
| Mageweave + bolt | +9 | +1 | +17 | +15 | +13 | +7 | 2 of 7 |
| Thorium ore + bar | -17 | -22 | +1 | -6 | -8 | -11 | 6 of 7 |
| Arcane Crystal | +13 | -9 | -21 | -15 | -16 | -23 | **7 of 7** |
| Black Lotus | +47 | +30 | +30 | +36 | +34 | +15 | 3 of 7 |
| herbs 150-250 (Liferoot to Gromsblood) | +18 | **+74** | +35 | +44 | +42 | +30 | **0 of 7** |
| herbs 260-290 (Sansam to Icecap) | +18 | **+51** | -3 | +16 | +14 | +14 | 2 of 7 |
| Mooncloth | +3 | -27 | -22 | -24 | -25 | -25 | 6 of 7 |
| enchanting endgame | +7 | -8 | -13 | -16 | -17 | -17 | 6 of 7 |
| enchanting mid | -1 | +18 | +5 | +11 | +10 | +10 | 0 of 7 |

Backfill (house 114, Auctionator, against the same API base; noisy): the scarce and raid groups were far above today's
level in the first week (Nov 11: top herbs +361%, Black Lotus +267%, raid_goods +167%, high-end recipes +366%,
Mooncloth -71%) and had converged to the API base by Nov 20-27; leveling metal and Mageweave were within +-15% the whole
time.

Reading: two weeks after the base, the lifecycle video's calls are **mixed and mostly against "scarce rises"**:
the scarce_endgame basket is down 16-20% against the house level on every house (Arcane Crystal -16% to -23%,
Large Brilliant Shard and Nexus down), leveling metal is flat (Thorium recovered from -22% to about -8%), and raid goods
are up (+13% to +26%) but well off their Dec 9 peak. Structural breaks: **Dec 9 (raids open)** lifted herbs 150-250 by
three quarters and top herbs by half against the house level for two days; **Dec 11 (alchemy hotfix, about a third
less herb per craft)** took top herbs from +52% to -3% and mid herbs from +76% to +35% on 114 in two days. Any herb or
potion prediction should be based on Dec 11-12 or later, never on Dec 8-10.

Caveats: groups of 1-17 goods; the high_end_recipes basket is a handful of thin recipe listings (read as direction
only). The control moves too (+14% Dec 9), which is why "rel" and "abs" differ around the raid.

## 5. His own pace

From state/gold_history.json, state/level_history.json and the addon's mail log (sync):

| day | Nov 27 | Dec 1 | Dec 3 | Dec 5 | Dec 7 | Dec 8 | Dec 9 | Dec 10 | Dec 11 | Dec 12 | Dec 13 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gold | 10.2 | 8.8 | 14.5 | 18.6 | 31.7 | 44.7 | 50.8 | 59.5 | 66.1 | 7.7 | 13.4 |
| level | | 38 | 39 | 40 | 40 | 40 | 41 | 41 | 42 | 44 | 45 |

- Saving pace: **4.0g/day** Nov 27-Dec 11 (14 days), **5.7g/day** Dec 1-11, **9.5g/day** Dec 6-11 (his best week, while at
  level 40-42). Dec 11 -> 12: -58.4g in one reading, consistent with buying riding (90g) that day; the shopping log and
  settings still mark riding40 as not done, so this is inferred. Dec 12 -> 13: +5.7g.
- Where it came from (mail log, auction sales net of the cut): 45.3g of sales and 13.4g of purchases Nov 27-Dec 11, so
  about **32g of the 56g saved came from the auction house** (57%) and ~24g (about 1.7g/day) from quests, loot and
  vendor. Dec 12-13: 30.4g sold, 22.0g bought. Biggest sellers overall: a world-drop epic/blue (9.2g), Silk Cloth
  (7.0g), Mageweave Cloth (6.7g), Cerulean Dye (6.7g), Heavy and Thick Leather (7.9g together): skinning and looted
  cloth, not trading.
- Levels: 38 -> 45 in 12 days (0.58 a day), 42 -> 45 in the last two days.
- Professions at the Dec 13 sync: main Enchanting 1/75 (Herbalism already dropped), Skinning 273, Fishing 300, Cooking
  289, First Aid 210; the alt (level 16) has Tailoring 126/150.

Days to 1,100g after reaching 60 (counted from Jan 12; "raid" = a raid week of consumables at today's core+extra, 35g):
_(Dec 14 consistency review: the mount is 900g for him, config/settings.yaml `riding60`; the dates below are for
1,100g and so run late. The coach page prices the 900g goal live.)_

| start on Jan 12 | income at 60 | no raid spend | with raid spend (35g/wk) |
|---|---|---|---|
| 50g | 5g/day (today's 3-week pace) | Aug 10, 2027 | never (5g/day = 35g/wk) |
| 50g | 10g/day (his best week so far) | Apr 27, 2027 | Aug 10, 2027 |
| 50g | 20g/day (60 farming plus a cooldown or enchanting income) | Mar 5, 2027 | Mar 23, 2027 |
| 150g | 10g/day | Apr 17, 2027 | Jul 21, 2027 |
| 150g | 20g/day | Feb 28, 2027 | Mar 16, 2027 |

A raid week's consumables (26g core / 35g with extras at 114's W2 prices) are **74% / 100% of a week's income at 5g a
day, 37% / 50% at 10g, 19% / 25% at 20g**. At the Dec 9 peak (44g / 58g) they would have been more than a week of today's
pace. Mooncloth at assumption B (about 26g a cooldown in February, ~6g/day) alone would pay for the core basket.

Caveats: 17 daily readings, one character; the mail log only sees auction mail (no quest or vendor detail); income at
60 is an assumption, not a measurement. The Tailoring 1-250 route (config/routes/tailoring.yaml) priced at 114's W2
prices comes to about **143g** if every material is bought (Runecloth 33g, Mageweave 22g, Rune Thread 17g, elementals
34g; less with looted cloth), close to the plan's 135g threshold.

## 6. Data health

| | house 114 (all seven houses identical) |
|---|---|
| market days in the daily rows | Nov 27 - Dec 12 (16) |
| days with 12+ hours (kept) | 15 (Nov 27 dropped: 2 h) |
| days with 20+ hours | 13 |
| partial but kept | Dec 1 (18.6 h), Dec 8 (15.3 h) |
| Dec 13 (not closed) | 8 measured hours by 00:30 UTC Dec 14: provisional, dropped |
| Auctionator backfill, house 114 | 21 scan days Nov 6-27, 14 of them full scans (4,000-7,200 goods), 7 partial (25-590 goods) |

Every house shares the same heartbeat, so a gap hits all seven at once. Reliable windows for freezing: Nov 28-30,
Dec 2-7, Dec 9-12. Sales counts are comparable only from Dec 1; `sold_sure` exists from Nov 29.

---

## Frozen baselines (W2 = market days Dec 11-12, the median of the two; Dec 13 not closed, shown for reference)

| good or basket | measure | value (W2) | Dec 13 prov. | house |
|---|---|---|---|---|
| Mooncloth | min_med | 47.49g | 54.0g | 114 |
| Mooncloth | p50 | 49.41g | 54.8g | 114 |
| Mooncloth | min_med, range of 7 houses | 41.9-49.0g | | all |
| Mooncloth | sold_sure per day (Dec 6-12 median) | 4.4 | | 114 |
| Mooncloth | sold_sure per day, sum of 7 (Dec 6-12) | 22 | | all |
| Mooncloth | listed units (qty_avg) | 194 | 130 | 114 |
| Mooncloth | against own level since Nov 28-29 | -25% (7h median -25%) | | 114 |
| Felcloth | min_med | 0.646g | 0.61g | 114 |
| Mooncloth cooldown | 0.95 M - 2 F per cooldown | 43.8g | | 114 |
| Large Brilliant Shard | min_med | 2.045g | 2.10g | 114 |
| Greater Eternal Essence | min_med | 3.477g | 3.37g | 114 |
| Illusion Dust | min_med | 0.151g | 0.150g | 114 |
| Nexus Crystal | min_med | 49.44g | 50.1g | 114 |
| Large Radiant Shard | min_med | 1.372g | 1.16g | 114 |
| Greater Nether Essence | min_med | 1.774g | 1.80g | 114 |
| Lesser Nether Essence | min_med | 0.564g | 0.544g | 114 |
| Lesser Eternal Essence | min_med | 1.254g | 1.235g | 114 |
| Dream Dust | min_med | 0.219g | 0.214g | 114 |
| Vision Dust | min_med | 0.084g | 0.083g | 114 |
| Soul Dust | min_med | 0.051g | 0.053g | 114 |
| Small Brilliant Shard | min_med | 0.747g | 1.27g | 114 |
| enchanting endgame group | against own level since Nov 28-29 | -17% (7h median -17%) | | 114 |
| enchanting mid group | against own level since Nov 28-29 | +10% (7h median +10%) | | 114 |
| raid basket, core | sum of qty x min_med | 26.3g | 27.5g | 114 |
| raid basket, core + extra | sum of qty x min_med | 34.9g | 34.6g | 114 |
| raid basket, core + extra | range of 7 houses | 34.5-69.1g | | all |
| Major Mana Potion | min_med | 1.653g | 1.80g | 114 |
| Greater Mageblood Elixir | min_med | 1.428g | 1.33g | 114 |
| Flask of Distilled Wisdom | min_med | 29.71g | 30.96g | 114 |
| Greater Cleric's Elixir | min_med | 1.170g | 0.99g | 114 |
| control (all commodities) | change since Nov 28-29 | +1.7% (7h median +4.1%) | | 114 |
| leveling_metal | against own level | -1.4% (7h median -2.5%) | | 114 |
| scarce_endgame | against own level | -15.5% (7h median -19.6%) | | 114 |
| raid_goods | against own level | +26.0% (7h median +12.8%) | | 114 |
| high_end_recipes (thin) | against own level | -9.9% (7h median -10.0%) | | 114 |
| Runecloth + bolt | against own level | -5.4% (7h median -3.9%) | | 114 |
| Runecloth | min_med | 0.049g | 0.050g | 114 |
| Mageweave + bolt | against own level | +12.7% (7h median +6.7%) | | 114 |
| Thorium ore + bar | against own level | -7.6% (7h median -10.6%) | | 114 |
| Arcane Crystal | against own level | -16.3% (7h median -22.9%) | | 114 |
| Black Lotus | against own level | +33.9% (7h median +15.1%) | | 114 |
| herbs 150-250 | against own level | +41.5% (7h median +29.8%) | | 114 |
| herbs 260-290 | against own level | +13.7% (7h median +13.7%) | | 114 |
| his gold | balance | 13.42g (Dec 13 reading) | | |
| his saving pace | g per day, Nov 27-Dec 11 / Dec 6-11 | 4.0 / 9.5 | | |
| his level | level | 45 (Dec 13) | | |
| data health | full days (12+ h) since Nov 27 | 15 of 16 (13 with 20+ h) | | 114 |
