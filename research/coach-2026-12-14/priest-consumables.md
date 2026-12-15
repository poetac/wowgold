# Consumables for a Holy priest on Forever: what stacks, what to buy (checked 2026-12-14)

Owner, Dec 14: "i want to understand what consumables i should be buying both now and at 60 ... not list anything i
wouldn't ever use (example stam and spirit consumes doesn't stack with my power words)". Grades as in `facts.md`:
A official Blizzard / B Forever-specific database or guide / C community post. Tooltips are Wowhead's Forever
tooltip endpoint (`nether.wowhead.com/forever/tooltip/item/{id}`, the source `item-stat-sources.md` trusts); a
cached copy from before Dec 11 that says "30 min" on a stat elixir is superseded by the hotfix in section 1.

## 1. Stacking rules on Forever
| Rule | Grade | Source |
| --- | --- | --- |
| An elixir (or Juju) adds nothing to a stat that a class buff already gives: Spirit elixirs under Divine Spirit, Intellect elixirs under Arcane Intellect, Stamina elixirs under Fortitude | B | Wowhead guide (updated Dec 9, patch 1.60.1) and news (in-game test published Dec 7); icy-veins, wowforever.be, epiccarry agree |
| Two elixirs of the same stat: both can be drunk, only the higher counts; a second 2% crit does nothing | B | same |
| One flask; one Well Fed food; one alcohol; one Blasted Lands buff; one oil per weapon | B | same |
| Well Fed food, alcohol and Blasted Lands buffs **do** stack with class buffs of the same stat (Spirit food with Divine Spirit, Intellect food with Arcane Intellect) | B | epiccarry (Dec 13), Wowhead's table (alcohol "stacks with raid buffs that give the same stat") |
| Scrolls stack with neither elixirs nor class buffs | B | icy-veins, epiccarry |
| Potions share one 2-minute cooldown; runes share another with Healthstones and mana gems | B (A for the 2 min on each tooltip) | Wowhead; tooltips |
| **All stat elixirs that lasted 30 minutes last 1 hour** (Dec 11 hotfix); flask recipes and several elixirs cheaper | **A** | Blizzard, "WoW: Forever Hotfixes - December 11, 2026" (us.forums.blizzard.com/en/wow/p/31293259) |
| Magic Resistance Potion does not stack with a paladin aura or shaman totem | B, one source | method.gg holy priest consumables |

No Blizzard post states the stacking rules; the evidence is Wowhead's own test and five guides that agree. Two
things nobody covers and are assumed here: whether Mark of the Wild counts as a "class buff with the same stat" for
an Intellect or Spirit elixir, and whether an mp5 elixir (Mageblood) and Wicked Regeneration's mp5 are one "stat".

His own buffs: Power Word: Fortitude (rank 5 at 48, 6 at 60) and Divine Spirit (trainer spell on Forever, ranks at
30, 40, 50, 60; method.gg). So a Stamina or Spirit **elixir** never helps him, solo or in a raid. Intellect elixirs
help only when no mage is in the group.

## 2. Tooltips (Forever)
| Item (id) | Req | Effect | Note |
| --- | --- | --- | --- |
| Greater Mageblood Elixir (250341) | 55 | 20 mp5, 1 h | |
| Mageblood Elixir (20007) | 40 | 12 mp5, 1 h | never on house 114 |
| Lesser Mageblood Elixir (250340) | 25 | 6 mp5, 1 h | |
| Greater Cleric's Elixir (250333) | 55 | +40 healing | 1 h after the hotfix |
| Cleric's Elixir (250332) | 45 | +30 healing | 1 h after the hotfix |
| Elixir of the Owl (250337) | 55 | +25 Int, +2% crit, 1 h | |
| Elixir of the Whale (250348) | 55 | +25 Spirit, +2% crit, 1 h | |
| Elixir of Sages (250338) | 55 | +25 Spirit, +2% crit | same effect as Whale |
| Elixir of Greater Spirit (250347) | 55 | +18 Spirit, 1 h | |
| Elixir of the Sages (13447) | 38 | +18 Int and Spirit, 1 h | |
| Elixir of Greater Intellect (9179) | 37 | +25 Int, 1 h | |
| Elixir of Wicked Regeneration (250336) | 55 | 9 health and 10 mana per 5 sec, 1 h | |
| Elixir of Holy Power (21546) | 40 | +40 Holy **damage** | no healing |
| Sage's Tea (249870) | 45 | 3,525 mana over 30 s; Well Fed +44 healing 15 min; +5% kill XP | |
| Sunny Tea (249869) | 35 | 2,394 mana; +33 healing; +5% kill XP | |
| Triage Tea (249868) | 25 | 1,679 mana; +22 healing; +5% kill XP | |
| Wicked Smoothie (249876) | 45 | 3,525 mana; +20 Spirit; +5% kill XP | |
| Prehistoric Pulled Raptor (250075), Bat Hachee (250067) | 45 | health; +20 Int | |
| Nightfin Soup (13931) | 35 | +22 Spell **Damage** on Forever (not mp5 as in Classic) | |
| Major Mana Potion (13444) | 49 | 1,350-2,250 mana, 2 min cd | |
| Superior Mana Potion (13443) | 41 | 900-1,500 mana, 2 min cd | |
| Major Mender's Potion (250949) | 55 | +88 healing for 30 s (potion cooldown) | |
| Greater Mender's Potion (250947) | 35 | +44 healing for 30 s | |
| Major / Superior Discolored Healing Potion (241650 / 247242) | 60 / 35 | big heal, then 75% of it back as a poison or disease | |
| Dark Rune (20520) | - | 900-1,500 mana for 600-1,000 health, 2 min cd (rune group) | |
| Lesser Mana Oil (20747) | 40 | 10 mp5, +20 healing, 30 min | Enchanting 250 |
| Minor Mana Oil (20745) | 20 | 5 mp5, +10 healing, 30 min | Enchanting 150 |
| Brilliant Mana Oil (20748) | 45 | 15 mp5, +30 healing, 30 min | Enchanting 300; never on house 114 |
| Flask of Distilled Wisdom (13511) | 50 | +2,000 max mana, 2 h | |
| Flask of Natural Swiftness (274276) | 55 | +30 Stamina, 2% haste in Hyjal and Barrow Deeps, 2 h | |

## 3. Out, and why
- **Every Spirit and Stamina elixir** (Minor to Greater Spirit, Lesser to Greater Fortitude): Divine Spirit and Fortitude.
- **Elixir of the Sages** (13447): both stats covered by Divine Spirit and, in a raid, Arcane Intellect.
- **Intellect elixirs at 60**: a raid always has a mage. While leveling they work (no mage in a quest group).
- **Scrolls** (Intellect III, Spirit): stack with nothing.
- **Major Mender's Potion**: uses the mana potion's cooldown for about 88 healing x 30 s; Wowhead: "weaker than a
  Mana Potion for most healers"; 64 sold a day on 114 against 2,400 Major Mana.
- **Elixir of Wicked Regeneration**: 10 mp5 against Greater Mageblood's 20, assumed to be the same slot.
- **Discolored healing potions**: 75% comes back as a poison (which a priest cannot remove) or a disease.
- **Spell damage goods** (Nightfin Soup and Baked Salmon on Forever, Greater Arcane, Holy Power, Shadow Power,
  Spellblasting potions, Flask of Supreme Power): no healing.
- **Magic Resistance Potion**: does not stack with a shaman's resistance totem (one guide); a Horde raid has them.
- **Flask of Distilled Wisdom** (about 34g) and **Flask of Natural Swiftness** (about 33g; Stamina and haste):
  left out on price (owner's Dec 5 document).
- **Bandages, Thistle Tea, Healthstone**: a priest heals himself; Thistle Tea is for rogues; Healthstones are free
  from a warlock.
- **Not for sale** (bind on pickup): Demonic Rune, Kreeg's Stout Beatdown (+25 Spirit, alcohol: stacks with Divine
  Spirit), Gizzard Gum and Cerebral Cortex Compound (Blasted Lands: stack with class buffs), Juju Guile.

## 4. Prices (house 114; "now" = 16:29 UTC Dec 14; "usual" = median of the daily median-of-hourly-lows, Dec 8-13)
| Item | Now | Usual | Sold a day |
| --- | --- | --- | --- |
| Major Mana Potion | 1g 83s | 1g 97s | 2,400 |
| Superior Mana Potion | 75s | 92s | 1,100 |
| Greater Mana Potion | 6s | 9s | 3,500 |
| Dark Rune | 1g 30s | 1g 85s | 980 |
| Greater Mageblood Elixir | 1g 46s | 1g 94s | 1,070 |
| Lesser Mageblood Elixir | 14s | 17s | 1,370 |
| Greater Cleric's Elixir | 1g 00s | 1g 48s | 730 |
| Cleric's Elixir | 94s | 1g 06s | 260 |
| Elixir of the Whale | 2g 30s | 2g 58s | 300 |
| Elixir of the Owl | 2g 70s | 3g 05s | 500 |
| Elixir of Greater Intellect | 42s | 33s | 840 |
| Sage's Tea | 29s | 29s | 2,700 |
| Sunny Tea | 30s | 46s | 280 |
| Lesser Mana Oil | 18s | 22s | 390 |
| Minor Mana Oil | (none listed) | 5s | 65 |
| Major Healing Potion | 38s | 37s | 3,100 |
| Superior Healing Potion | 3s | 3s | 2,000 |
| Greater Fire / Frost / Nature Protection Potion | 99s / 99s / 1g 38s | 1g 06s / 89s / 1g 24s | 940 / 510 / 590 |
