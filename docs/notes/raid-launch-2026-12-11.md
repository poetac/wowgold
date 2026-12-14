# The raids opened: what moved and what the plan does now (Dec 11, 2026)

_Owner, Dec 11: "raids have launched. the market moved in extreme ways. update our plans accordingly". Numbers from
`research/studies/raid_launch_reading.py` on house 114 (Horde Normal), run at 16:30 UTC Dec 11. A reading for the
plan, not a test: E1, C1, C2 and LC4 (research/AGENDA.md) keep their own dates and rules, and no prior changes here._

## Data
The hourly snapshots are current (last one 16:29 UTC Dec 11), with holes where no heartbeat ran: Dec 10 is missing
05:00 to 08:59 and 10:00 to 12:59 UTC, Dec 11 is missing 12:00 UTC. Enough for a price reading; the full-day tests
(P2, X7, the board) still lack full market days. "Before" is the median hourly lowest listing from Dec 6, 10:00 UTC
to the unlock (Dec 9, 23:00 UTC); "now" is the last 24 hours.

## What moved
| Good | Before | Now | Peak since unlock | Change |
|---|---|---|---|---|
| Greater Cleric's Elixir | 1g 43s | 2g 49s | 3g 70s | +74% |
| Greater Mageblood Elixir | 1g 87s | 2g 91s | 4g 00s | +56% |
| Major Mana Potion | 1g 70s | 2g 38s | 3g 09s | +40% |
| Superior Mana Potion | 87s | 1g 15s | 2g 35s | +33% |
| Dark Rune | 2g 05s | 2g 01s | 2g 90s | -2% |
| Sage's Tea | 32s | 28s | 50s | -11% |
| Greater Fire Protection Potion | 1g 10s | 1g 01s | 1g 39s | -8% |
| Flask of the Titans | 31g | 41g 94s | 46g 49s | +35% |
| Flask of Distilled Wisdom | 32g 40s | 38g 99s | 46g | +20% |
| Arthas' Tears / Gromsblood / Sungrass / Dreamfoil | 35s / 49s / 21s / 45s | 62s / 81s / 33s / 64s | | +79% / +65% / +55% / +44% |
| Kingsblood | 2s 60c | 4s 90c | 7s | +90% |
| Black Lotus | 12g 99s | 12g 88s | 16g 98s | flat (capped by the vendor) |
| Mooncloth | 60g 25s | 46g 50s | 57g | -23% |
| Arcanite Bar | 34g 50s | 27g 44s | 30g 20s | -20% |
| Cured Rugged Hide | 20g 08s | 11g 56s | 16g 24s | -42% |
| Essence of Water / Elemental Fire | 6g 15s / 44s | 4g 05s / 27s | | -34% / -38% |
| Rugged Leather / Runecloth | 17s / 5s | 14s / 5s | | -13% / flat |
| Oily Blackmouth / Stonescale Eel / Firefin Snapper | about 1s / 1s 70c / 25c | the same or lower | | -14% / -4% / -19% |
| Craftsman's Writ: Golden Scale Gauntlets | | 1c, nothing sold since the unlock | | |

Healer elixirs, mana potions, flasks and the flask herbs rose and are selling more than before; the potions peaked
on the unlock day (Major Mana 2g 60s on Dec 9) and eased a little, the flasks are still climbing. The cooldown
products fell, as `docs/STRATEGY.md` expected (early premium decays). Fire resistance, raid fish and leather did not
lift. The Forever-only camping reagents fell 78% after a merchant price hotfix (DECISIONS.md, Dec 7). Blizzard's
Dec 8 hotfix made Craftsman's Writs one-time quests instead of dailies
(https://worldofwarcraft.blizzard.com/en-us/news/24315281/): writ prices and sales collapsed.

## What the plan does now
Mount first still holds: Edgarr has about 59g of the 90g for riding, so nothing is bought before riding.

**Sell now (what he holds or gathers)**
- Kingsblood: doubled since Dec 3 and sells about 16,000 a day. Sell what he has and what he picks.
- Raid fish (Oily Blackmouth, Firefin Snapper, Stonescale Eel): the sell window before the raids never came. Sell
  or vendor them as caught; keep fishing for its own value only.
- Leather (Heavy, Thick, Rugged) and Frilled Lichen: sell as you go. Leather fell 9-13% since the unlock.

**Wagers and plans that no longer hold**
- The 21 Golden Scale Gauntlets writs (Dec 1, play money, about 55s paid, target 2g 37s 50c): lost. The Dec 8 hotfix
  removed the daily demand. Turn one in if its quest still pays something useful; vendor the rest, and the 12
  Chromatic Resistance writs with them.
- "Keep Rugged Leather and Runecloth" (phases.md): no sign of crafted Tier 1 pulling them, and Cured Rugged Hide
  fell 42%. C1 still reads it on Jan 12, but the owner should not hold skins for it while saving for riding.
- "Raid fish kept for the sell window" and "sell fire resistance inputs into the run-up" (STRATEGY.md): neither
  moved. Greater Fire Protection Potion is 1g, so the Onyxia line of the shopping list is cheap now; it is bought
  after riding like the rest.
- The Mooncloth road's "52g a craft" (docs/plans/mooncloth.md): Mooncloth is 46g 50s and falling about 2g a day.
  Nothing to do until the Mage is 35; recheck the price then (the plan's own rule: 20g or more).

**Buy later (the raid shopping list, need by Jan 12, after riding)**
- The two-night kit's core cost about 27g at Dec 5 prices and about 38-41g now. The pipeline's forecast says Jan 8 to
  11 is the cheapest window, around 32g, with a wide range; Classic raid tiers settled above the old level because
  raiding is weekly. Plan for 35-40g, not 27g.
- Superior Mana Potion (1g 15s) gives two-thirds of a Major's mana for under half the price: on a tight budget it is
  the cheaper mana. A line for it goes into `config/shopping.yaml` only if the owner says so.
- Flasks stay off the list (about 39g each).

**Gathering while leveling**
- Herbalism is 160. The herbs that rose most and grow in level 40-50 zones need 220-230 (Arthas' Tears 220,
  Sungrass 230): worth keeping the skill up while questing there, not a detour.

## When to read again
The Dec 16 raid study scores E1 and H10; C2's weekly readings (Sundays) say how fast the lift fades, which sets
whether Jan 8 to 11 really is the buying window.

## Dec 14: what raiders use, and the shopping list
_Owner, Dec 14: "add whatever potions people are actually using in the raids - there are plenty of reports online
now"._

**What the reports say** (Blizzard's Forever forums, Dec 10 to 13): healers run out of mana on Barrow Deeps and
Hyjal even "slamming mana pots and runes on CD"; "full consumes" are called the norm, and one guild put Chillhowl at
about 200g a player. Blizzard cut boss health and damage 10-30% across both raids on Dec 10 ("many of the early
bosses ... simply do too much damage"). Guides updated Dec 13 (Wowhead, conquestcapped, talentsforever) give the
same healer bag as the list: Greater Mageblood, Greater Cleric's, Sage's Tea, Lesser Mana Oil, Major Mana Potion,
Dark Rune, with Flask of Distilled Wisdom optional; protection potions for a boss's damage school. Market sales a day
on house 114 (24 h to 07:29 UTC Dec 14) agree: Major Healing Potion 4,800, Major Mana 3,100, Greater Mageblood 2,600,
Superior Mana 2,600, Dark Rune 1,900; Major Mender's Potion only 80 (Wowhead: weaker than a mana potion for most
healers). One site says a Dec 11 hotfix made 30-minute elixirs last an hour; Blizzard's hotfix posts don't say so,
so the list doesn't count on it.

**Added to `config/shopping.yaml`** (two nights): Superior Mana Potion 6 (core), Dark Rune 4 to 6 (core), Major
Healing Potion 2, Greater Nature Protection Potion 1 and Greater Frost Protection Potion 1 (extras), Magic Resistance
Potion 2 for Onyxia. Demonic Rune stays watched (it binds when picked up).

**Prices have already come down** since Dec 11: Major Mana 1g 88s (was 2g 38s), Greater Mageblood 1g 46s (2g 91s),
Greater Cleric's 95s (2g 49s), Dark Rune 1g 50s (2g 01s). What the kit costs is the dashboard's number (the Shopping
page and the Coach page price every line each run): this note gives none of its own, so the two cannot drift.
