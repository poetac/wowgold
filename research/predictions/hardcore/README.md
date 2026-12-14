# The Hardcore launch pack: prediction card templates, ready to freeze

Forever's Hardcore ruleset is announced for "winter" with no date (roadmap, checked Dec 14, 2026;
`research/coach-2026-12-14/calendar.md`). Its three auction houses open with no history: **115 Horde, 112 Alliance,
118 Blackwater** (`config/settings.yaml: game.houses.watch`; docs/DATA.md "The Hardcore watch" starts collecting them
on the first snapshot with 100+ auctions). A new economy opening is the biggest event this project can predict, and
the reference class is one nobody else recorded: Forever Normal's own first five weeks on house 114.

This directory holds **templates, not cards**. `instantiate.py` turns them into cards in `research/predictions/` once
the opening day is known; they are then checked, frozen and scored like any card (`research/predictions/README.md`).

| file | what |
|---|---|
| `TEMPLATE-*.yaml` | five Hardcore cards and one Normal (114) card, dates written relative to L |
| `instantiate.py` | fills the dates for a given L, validates each card with the grader's own `validate`, writes it |
| `groups.csv` | the groups and bands of the analysis and the card baskets (group, band, item, id, item level) |
| `scripts/` | the analysis: `groups.py` (writes groups.csv), `launch_path.py` (the table below), `first_seen.py` (when each tier appeared), `normal_null.py` (the Normal card's spread) |

**L** is the market day (10:00 UTC start) that holds the opening. Normal opened Nov 4, 2026 at 23:00 UTC, so Normal's L
is market day Nov 4.

## 1. The reference class: Forever Normal's first five weeks on house 114

Log change of each good's price from the first full scan (L+4 = Nov 8) to later windows; a band's value is the
median over its goods. Nov 6-27: the owner's Auctionator scans (`backfill/auctionator/pve-horde`, a day's price = the
midpoint of that day's lowest and highest minimum); from Nov 28: the API's daily `min_med`. +0.69 is a doubling,
-0.69 a halving. Enchanting rows give the range of the tier's dust, essence and shard medians.

| group | band | goods at base | L+7 | L+13..15 | L+19..21 | L+28..30 | L+35..37 |
|---|---|---|---|---|---|---|---|
| cloth | Linen | 1/1 | +0.09 | +0.09 | +0.04 | +0.09 | +0.01 |
| cloth | Wool | 1/1 | +0.21 | +0.50 | +0.50 | +0.74 | +0.82 |
| cloth | Silk (at its merchant floor) | 1/1 | +0.01 | +0.01 | +0.00 | +0.02 | +0.00 |
| cloth | Mageweave | 1/1 | -0.56 | -0.52 | -0.48 | -0.39 | -0.37 |
| cloth | Runecloth (66 listed at L+4) | 1/1 | -2.54 | -3.18 | -3.38 | -3.54 | -3.56 |
| ore | Copper | 1/1 | +0.17 | +0.32 | +0.25 | +0.46 | +0.65 |
| ore | Tin | 1/1 | -0.01 | -0.28 | +0.03 | -0.06 | +0.04 |
| ore | Iron | 1/1 | -0.49 | -0.58 | -0.54 | -0.38 | -0.16 |
| ore | Mithril | 1/1 | +0.15 | +0.39 | +0.39 | +0.35 | +0.42 |
| ore | Thorium (4 listed at L+4) | 1/1 | -1.24 | -1.38 | -1.39 | -1.73 | -1.68 |
| bar | Copper | 1/1 | +0.13 | +0.56 | +0.40 | +0.58 | +0.80 |
| bar | Tin, Bronze | 2/2 | -0.07 | -0.11 | +0.14 | -0.02 | +0.15 |
| bar | Iron, Steel | 2/2 | -0.37 | -0.31 | -0.35 | -0.26 | -0.10 |
| bar | Mithril | 1/1 | -0.16 | +0.12 | +0.10 | +0.06 | +0.17 |
| bar | Thorium | 1/1 | -0.76 | -0.98 | -1.00 | -1.32 | -1.26 |
| herb | skill 1-70 | 4/4 | -0.27 | +0.41 | +0.70 | +0.48 | +0.09 |
| herb | skill 70-150 | 6/6 | -0.32 | -0.56 | -0.36 | +0.11 | -0.08 |
| herb | skill 150-205 | 6/6 | -0.49 | -0.45 | -0.22 | +0.01 | +0.35 |
| herb | skill 205-250 | 6/6 | -1.05 | -1.30 | -0.94 | -0.86 | -0.19 |
| herb | skill 250-300 | 2/5 | -1.95 | -2.24 | -2.09 | -1.66 | -1.16 |
| leather | Light | 1/1 | +0.25 | +0.20 | +0.81 | +0.56 | +0.53 |
| leather | Medium | 1/1 | +0.02 | -0.04 | -0.01 | +0.09 | +0.13 |
| leather | Heavy | 1/1 | -0.07 | -0.25 | -0.15 | -0.00 | +0.13 |
| leather | Thick | 1/1 | +0.23 | +0.20 | +0.29 | +0.14 | +0.09 |
| leather | Rugged | 1/1 | +0.06 | +0.80 | +0.75 | +0.64 | +0.52 |
| low-level gathering (pattern 2) | 14 goods | 14/14 | +0.01 | +0.17 | +0.32 | +0.38 | +0.14 |
| bags | 6- to 14-slot | 8/9 | -0.22 | -0.05 | -0.09 | -0.10 | -0.10 |
| healing and mana potions | minor to superior | 10/12 | -0.43 | -0.74 | -0.73 | -0.87 | -0.68 |
| bandages (at their merchant floor) | Linen to Mageweave | 7/10 | +0.00 | +0.00 | +0.00 | +0.01 | +0.01 |
| enchanting | tier 1 (dust, essences, shards) | 5/5 | | +0.14..+0.45 | +0.27..+0.66 | +0.20..+0.61 | +0.31..+0.61 |
| enchanting | tier 2 | 5/5 | | -0.07..+0.33 | -0.24..-0.06 | -0.43..+0.20 | -0.01..+0.49 |
| enchanting | tier 3 | 5/5 | | -0.65..+0.11 | -0.59..+0.01 | -0.63..-0.00 | -0.73..+0.07 |
| enchanting | tier 4 | 3/5 | | -0.77..-0.40 | -1.01..-0.38 | -1.17..-0.23 | -0.90..+0.07 |
| **whole house** | every good with 20+ listed in both windows (about 1,600) | | 0.00 | -0.06 | -0.03 | -0.04 | -0.00 |

From the second full scan (L+7 = Nov 11), when the top tier first had real listings: **endgame** (Arcane Crystal,
Black Lotus, Mooncloth, Arcanite Bar, the elemental essences, 11 of 13 listed) -0.81 at L+13..15, -0.67 at
L+19..21, -0.51 at L+28..30, -0.39 at L+35..37; Runecloth -0.64 / -0.84 / -1.01 / -1.03; Thorium Ore -0.14 / -0.15 /
-0.49 / -0.44; herbs of skill 250-300 about -1.4 throughout; Illusion Dust -1.95 / -2.01 / -2.51 / -2.44; Greater and
Lesser Eternal Essence -0.86 / -0.49 / -0.36 / -0.24.

The card baskets on the same path (L+4 base): starter +0.46 at L+28..34; band 2 -0.28 at L+13..15, -0.05 at
L+14..20; crafted -0.81 at L+28..34; low enchanting +0.22 at L+28..34; the Normal card's leveling basket +0.18 at
L+28..34.

### What the path says
1. **The frontier tier crashes.** Whatever the leaders are gathering when the house opens is listed in tens of units
   at many times its later price: Runecloth (66 units at L+4) fell 3.5 in log (to 3% of its first price), Thorium
   Ore 1.7, the top herbs 1.7, Illusion Dust 2.4 from L+7, the endgame group 0.8 in its first week. The crowd on
   Normal was in its 50s by L+4 (`scripts/first_seen.py`: Runecloth, Thorium, Dreamfoil, Rugged Leather already
   listed; Mountain Silversage, Icecap, Black Lotus and Arcane Crystal from L+7).
2. **The tiers the crowd has just left fall for about two weeks** (herbs of skill 70-205, Mageweave, Iron), then
   flatten or recover a little.
3. **The starter tier comes back** (pattern 2): the low-level gathering goods rose +0.38 (median of 14) by L+28..30;
   Wool Cloth doubled, Copper Bar +0.58, Light Leather +0.56, starter herbs +0.48. Exceptions: Mageroyal (a launch
   premium, -0.62) and the goods already at their merchant floor (Silk Cloth, Linen Cloth near it).
4. **Crafted leveling goods fall to their merchant sell price within two to three weeks**: potions -0.87 at
   L+28..30; from L+24 on, Lesser Healing Potion sat at 25c (its sell price) on 114, 111 and 113, Small Silk Pack at
   2,000-2,100c (sell 2,000c), Healing Potion at 80-99c (sell 75c), bandages and the small bags already at theirs.
5. **Low enchanting materials rise; mid and high ones fall** (tier 1 +0.2 to +0.6, tiers 3-5 down).
6. **The whole house is flat** (median good 0 to -6%): the launch moves goods against each other, not the level.
7. **The neutral house is thin and erratic** (117, Normal's Blackwater: Lesser Healing Potion 25c to 96c, Minor
   Mana Potion up to 14g on a day, bags at two to four times the faction houses). The Hardcore cards leave 118 out
   by default (`instantiate.py --with-blackwater` puts it back).

### How noisy this is (read before trusting a number)
- **The first three days are not observed.** The first full scan is Nov 8 (L+4). Nov 6 (L+2) has 31 goods, all gear;
  Nov 9, 10, 12, 14, 21, 24, 26 are quick searches and are not used (2,166 rows dropped). 14 full scans
  (4,000-7,200 goods each) cover L+4 to L+23; the API's daily rows cover L+23 on. The Hardcore cards' base is
  L+1..L+3, earlier than anything measured on Normal: the band of every template is widened for it.
- **The base is one scan.** A good's L+4 value is one day's Auctionator minimum (the midpoint of the day's lowest and
  highest minimum), not a three-day median: a single cheap or dear listing moves it.
- **Two instruments.** Auctionator's minimum against the API's `min_med` (median of the day's hourly lowest
  listings). On the day they meet (Nov 27 scan against API Nov 28, 3,705 goods with 20+ listed) the median ratio is
  -0.005 (log), the middle half -0.14 to +0.03: no bias in the middle, about 0.1 of noise per good. The API
  windows are shifted by the median (-0.005); the per-good noise stays.
- **Events inside the windows.** L+35..37 (Dec 9-11) holds the raid opening (the whole house +14% against itself on
  Dec 9) and the Dec 11 alchemy hotfix (a third less herb per craft): the low herbs fell by about half from Dec 8
  to Dec 11 (Peacebloom 69c to 32c). Read L+28..30 as the clean month mark. Dec 8 (in L+28..34) has 15.3 hours.
- **One house, one launch, one good per band** for cloth, ore and leather. The bands are directions; the baskets of
  6 to 14 goods are what the cards use.
- **Selection.** The baskets were chosen after looking at Normal's path. That is allowed (the cards test Hardcore,
  which no one has seen), but Normal's per-good spread is a lower bound on Hardcore's, and every band is wider.

## 2. What Hardcore changes against Normal (and how each template moves for it)

Rules from `research/coach-2026-12-14/calendar.md` and `research/history/forever.md`:
- **Permadeath** (a dead character stays dead on Hardcore): players level slower and more carefully, so the crowd
  reaches each band later. The frontier at L+1..L+3 is lower than Normal's (Normal had level 50 goods at L+4).
  Templates: the level 15-30 band is still the frontier at the base and should fall (band2: median -0.30, where
  Normal's same goods were at -0.05 over the same span from a later base).
- **Rerolls**: every death starts a new character at level 1, so the starter zones keep gatherers and low greens
  keep being disenchanted. Starter goods and low enchanting materials should rise less than on Normal (starter:
  +0.15 against Normal's +0.46; low enchanting: +0.05 against +0.22).
- **Fewer level 60s, later**: the endgame tier will be thin and dear for longer; no card on it (it would not have a
  base on L+1..L+3).
- **Higher consumption of survival goods** (healing potions, bandages): may hold crafted potions above their merchant
  floor (crafted: -0.60 against Normal's -0.81; Lesser Healing Potion level card 28c, floor 25c).
- **Smaller houses**: a fraction of Normal's population (no number published); thinner books, larger day-to-day
  noise. Blackwater left out; every band wider than Normal's spread.
- **Dead characters can move to another ruleset** (only dead Hardcore characters can change ruleset; PvP named,
  calendar.md reads "any", Normal not confirmed): the inflow to Normal is mostly low-level characters, each a new
  leveling buyer there. With players trying Hardcore and leaving Normal for a while (pattern 9, prior
  `hardcore_launch`: leveling -5%), the Normal card's median is -3%.
- **Legacy rewards are separate on Hardcore** (forever.md, Warcraft Tavern Sep 21): no head start from Normal's.
- **The heartbeat**: nothing is collected while the owner's Mac sleeps (docs/RUNBOOK.md "Scheduling"), so the
  Hardcore cards use `hours_min: 12` and `item_obs_min: 6` per day, two of three base days and four of seven target
  days (plus a three-day extension).

## 3. The templates

All Hardcore cards: houses [115, 112], column `min_med`, `log_change` against `absolute` (except the level card),
base L+1..L+3, freeze between L+4 10:00 and L+6 10:00 UTC (lead 22 to 24 days for the L+28 cards, 8 to 10 for band2;
both at least half the horizon), `baseline_spread` 0.5. Quantiles are per good (the grader scores each good against
the same q10/q50/q90), so they cover the spread between goods as well as the uncertainty of the centre.

| template | goods | target | q10 / q50 / q90 | Normal's path (same span) | decision |
|---|---|---|---|---|---|
| `hc-starter` | Peacebloom, Silverleaf, Earthroot, Mageroyal, Light Leather, Copper Ore, Copper Bar, Rough Stone, Linen Cloth | L+28..34 | -0.50 / +0.15 / +0.80 (p_up 0.60) | +0.46 (8 of 9 up) | whether pattern 2 (`lowlevel_mat` drift) is the default for every new economy or a Normal fact that rerolls undo |
| `hc-band2` | Wool Cloth, Briarthorn, Bruiseweed, Wild Steelbloom, Kingsblood, Medium Leather, Tin Ore, Bronze Bar, Coarse Stone | L+14..20 | -1.00 / -0.30 / +0.35 (p_up 0.30) | -0.05 (from L+4; -0.28 at L+13..15) | whether the leveling wave runs on the crowd's level: `switch_weeks_after_launch` per ruleset or one number |
| `hc-crafted` | Lesser Healing Potion, Healing Potion, Minor Mana Potion, Lesser Mana Potion, Woolen Bag, Small Silk Pack | L+28..34 | -1.30 / -0.60 / 0.00 (p_up 0.08) | -0.81 | a vendor-floor rule for crafted leveling goods; on Normal, it sends the Tailoring alt's bags to the merchant instead of the auction house |
| `hc-ench-low` | Strange Dust, Lesser Magic Essence, Greater Magic Essence, Small Glimmering Shard, Lesser Astral Essence | L+28..34 | -0.55 / +0.05 / +0.60 (p_up 0.55) | +0.22 | whether the enchanting_mat launch rise is kept for every economy or scoped to rulesets without rerolls |
| `hc-lhp-level` | Lesser Healing Potion, `level` in copper | L+28..34 | 25c / 28c / 45c (p_up 0.15) | 25c from L+24 (sell price 25c) | whether the merchant sell price is a hard lower bound for crafted consumables in the forecaster and the Arena |
| `normal-hc-pull` | 12 Normal leveling goods (Wool, Mageweave, Iron Ore, Mithril Ore, Light/Heavy/Thick Leather, Briarthorn, Kingsblood, Goldthorn, Fadeleaf, Copper Bar), house 114, `against: control` | base L-5..L-3, target L+7..L+13 | -0.30 / -0.03 / +0.22 (p_up 0.45), spread 0.25 | no launch: -0.24..+0.21 per good (q10..q90) over the same span, Nov 28-30 to Dec 10-12 | whether he sells his gathered leveling herbs and leather before the launch; keep, drop or enlarge the `hardcore_launch` prior |

The Normal card is the one to watch for his own gold: it must be **frozen before the launch** (freeze window
L-2 10:00 to L 10:00 UTC), so it is instantiated as soon as Blizzard gives a date.

**The record.** All Hardcore cards on L+28..34 share houses and a window, so the grader counts them as **one
cluster** ("one window, one vote"); band2 (L+14..20) is a second, and the Normal card joins any other 114 card whose
window overlaps. The pack adds two or three votes to the record, not six. A good with no base on L+1..L+3 (nobody
listed it yet) drops out of that house; a card with fewer than half its goods scored is VOID, and the band2 and
crafted baskets carry that risk (counted in the void rate, never hidden).

## 4. How to use it
1. When Blizzard announces the date, or when the Hardcore watch reports the opening (`state/hardcore.json:
   first_seen`), run from the repository root:
   ```
   python research/predictions/hardcore/instantiate.py --launch 2027-01-26T23:00Z --dry-run   # check the dates
   python research/predictions/hardcore/instantiate.py --launch 2027-01-26T23:00Z
   ```
   It writes `research/predictions/P<yyyy-mm>-hc-*.yaml` (stated = today, UTC), validated by the grader's own
   `validate`, never over an existing card, and skips a card whose freeze deadline has passed (if Hardcore opens with
   no notice, the Normal card cannot be made: its base must close before the launch).
2. `wowgold predict check <card>` (before the opening the Hardcore houses have no rows: every base reads "short",
   and the card still checks ok). The Normal card: `wowgold predict freeze` in its window before the launch.
   The Hardcore cards: freeze between L+4 10:00 and L+6 10:00 UTC, once the three base days are in the data branch.
3. Commit the cards and their freezes through a PR, as research/predictions/README.md says. Never freeze a template.

A dress rehearsal (Dec 14, on the data branch): every template filled with L = 2026-11-27 and Normal's faction houses
(114, 111) in place of 115 and 112 froze with every base value present (18/18, 18/18, 12/12, 10/10, 2/2), and the
Normal card with L = 2026-12-10 froze with all 12 base values; nothing was written to the repository.

## 5. Reproduce
```
cp -r <data worktree> /tmp/ds_hc            # read a copy, never the worktree
python3 research/predictions/hardcore/scripts/groups.py --src src --data /tmp/ds_hc --out /tmp/hc/groups.csv
python3 research/predictions/hardcore/scripts/launch_path.py --src src --data /tmp/ds_hc --groups /tmp/hc/groups.csv --out /tmp/hc --base L+4
python3 research/predictions/hardcore/scripts/launch_path.py --src src --data /tmp/ds_hc --groups /tmp/hc/groups.csv --out /tmp/hc --base L+7
python3 research/predictions/hardcore/scripts/first_seen.py --src src --data /tmp/ds_hc --groups /tmp/hc/groups.csv
python3 research/predictions/hardcore/scripts/normal_null.py --src src --data /tmp/ds_hc --groups /tmp/hc/groups.csv
```
The scripts print and write derived numbers only (medians per band and basket, never rows).
