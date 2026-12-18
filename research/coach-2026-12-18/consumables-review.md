# Consumables review, Dec 18, 2026: the priest's kit retuned, and a kit for the mage alt

Owner, Dec 18: "do some analysis on the current consumable suggestion aspect of the addon and tune as necessary. I also
want to add a similar section for my mage alt ... always rank by value from 'need this' to 'probably dont need this'".

Sources: his own records on the data branch (`ledger/events/`: every auction house purchase; `ledger/inventory.json`:
bags and bank at the Dec 18 17:30 UTC sync), house 114's daily file (`daily/114/2026-12.csv`, Dec 17, the first day
after the Dec 17 hotfix), and Wowhead's Forever tooltips (`nether.wowhead.com/forever/tooltip/item/{id}`, the source
`item-stat-sources.md` trusts). Stacking rules are those of `research/coach-2026-12-14/priest-consumables.md` §1.

## 1. What he actually uses (bought minus sold minus still held, Nov 30 to Dec 18)
| Character | Good | Bought | Held | Used (about) | Paid each |
| --- | --- | --- | --- | --- | --- |
| Priest | Greater Mana Potion | 38 | 10 | 28 | 3.5s |
| Priest | Superior Healing Potion | 24 | 10 | 13 | 3.0s |
| Priest | Lesser + Minor Mageblood | 20 | 5 | 15 | 4-12s |
| Priest | Sage's Tea / Bat Hachee / Wicked Smoothie | 20 each | 10 each | 10 each | 26s / 9s / 15s |
| Priest | Superior Mana Potion | 11 | 7 | 4 | 67s |
| Priest | Cleric's Elixir | 6 | 3 | 3 | 94s |
| Mage | Minor Arcane Elixir | 52 | 5 | 47 | under 1s |
| Mage | Minor Troll's Blood Elixir | 20 | 3 | 17 | under 1s |
| Mage | Minor Mageblood Elixir | 16 | 0 | 16 | 3s |
| Mage | Roast Raptor | 12 | 5 | 7 | 4.5s |

"Used" also counts anything vendored or mailed, so it is an upper bound. The mage was already buying a kit by hand.

## 2. The priest's kit: what changed and why
- **Ranked in tiers** (1 Need, 2 Worth it, 3 Nice to have, 4 Probably don't need). The panel, the Restock button and
  the Auctionator list work down from tier 1; tier 4 is the old "optional": shown, never restocked.
- **Need** is what keeps him alive and casting for a few silver: Superior Healing Potion (2.8s), Greater Mana Potion
  (5.4s, his most-used good), Morning Glory Dew (4.3s; he holds 48).
- **Bat Hachee drops to "probably don't need".** It buys +5% *kill* XP, but at 45-47 quests were 62-88% of his XP
  (edges research, Dec 17), so it adds about 1% XP for about 35s an hour: roughly 27g over the ~78 hours to 60 to save
  under one hour. Wicked Smoothie stays at "nice to have" because it replaces water he drinks anyway (about 9s more a
  drink).
- **Superior Mana Potion drops to "nice to have", 2 not 3.** 67s for 900-1,500 mana when a Greater gives 700-900 for
  5s and both share the 2-minute cooldown; only a long boss fight uses the difference.
- **Major Mana Potion (1g 77s) and both Cleric's Elixirs move to "probably don't need"** for leveling; the raid kit at
  60 still carries Major Mana.
- **Greater Mageblood (from 55) is "nice to have", 3 not 5**: 1g 29s each.
- **Cooking them yourself doesn't pay.** The Dec 17 recipe cut makes the recipes cheap, but the materials don't:
  Bat Hachee 9.4s of mats against 8.9s to buy, Sage's Tea about 32s against 26s, Wicked Smoothie about 16s against 13s.

## 3. The mage's kit (Fire; Glas, 16 on Dec 18)
A mage conjures water and food, and Arcane Intellect covers Intellect, so no drink and no Intellect elixir or scroll is
on the list. Every line hands over to its upgrade by level, so the kit follows him to 60.

| Tier | Goods (levels) | Why |
| --- | --- | --- |
| Need | Healing Potion (12-20), Greater (21-34), Superior (35-54), Major (55+) | A mage has no heal: the potion is the way out of a bad pull |
| Need | Lesser Mana (14-21), Mana (22-30), Greater Mana (31+) | Mana mid-fight |
| Need | Scroll of Imbue Lesser Flame (5-24), Imbue Flame (25-45), Imbue Greater Flame (46+) | Mage-only staff imbues: +4 / +12 / +20 Fire damage for an hour at 75c / 75c / 17s, the most spell power for each gold on the house |
| Worth it | Elixir of Fire Power (18+), Minor Arcane Elixir (to 24) | +10 Fire for 1s an hour; +5 spell damage under 1s (he drank about 47) |
| Worth it | Curiously Tasty Omelet (15-24), Barbecued Buzzard Wing (25-34), Spider Sausage (35-44) | Well Fed: +5% kill XP (every Forever cooked food) plus a stat, 1.5-4s. A grinding mage's XP is mostly kills |
| Worth it | Rune of Teleportation (20+), Scroll of Minor Evocation (to 39) | Teleport home keeps the hearth where he quests; 300 mana in 4 s for under 1s |
| Nice to have | Bat Hachee (45+), Minor / Lesser Mageblood, Lesser Arcane Elixir (25-46), Scroll of Cryoblast / Greater, Light Feather, Arcane Powder (56+) | Good, but each does less for its price |
| Probably don't need | Scroll of Frog Familiar, Minor Troll's Blood, Rune of Portals, Major Mana Potion, Greater Arcane Elixir | Untested stacking, eating does the same, others' portals, or gold better kept |

Left out: Spellblasting potions (+11 spell damage for 30 sec on the potion cooldown), Elixir of Frost Power and the
frost imbues (he plays Fire), Intellect elixirs and scrolls (Arcane Intellect), bought water (Conjure Water), Swim
Speed Potions.

## 4. Assumptions to check in the game
- A staff imbue and a weapon oil take the same weapon slot (the imbues say "imbue a staff"; not tested).
- Elixir of Fire Power and an Arcane Elixir both count (a Fire-only and an all-schools spell damage bonus; Forever's
  "same stat" rule is not written down for this pair).
- Whether a familiar's Intellect adds to Arcane Intellect.
- Stale tooltips: Wowhead's cached Minor Arcane / Minor Mageblood copies still say 30 minutes; the Dec 11 hotfix made
  stat elixirs last an hour.
