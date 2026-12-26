# 06 — Pre-raid healing set for Edgarr at 60, as an acquisition plan from level 53

> **Corrected Dec 25 (second pass):** `research/endgame/README.md` lists what in this note was wrong or guessed. Where they differ, that page wins.

Research agent 06, 2026-12-25. Builds on `notes-2026-12-25/05-healer-gear.md` (guide lists, house prices) and the README.
Scratch: `/tmp/mm/06/score.py` (the item table and both scores; edit the weights there and re-run to re-score).

## 0. How far the checking got (read first)

- The shared WebFetch budget was exhausted for most of the run. **18 fetches succeeded**: 13 Forever tooltips, the
  Warcraft Tavern T0.5 guide (both halves), Method's Reals page, and two Blackmaw Hold loot pages. About 25 more
  tooltips I wanted were refused (list in section 9).
- **The tooltip service returned stored copies, each with its own date** (Nov 18 to Dec 24). Copies older than the
  Dec 15 tuning patch could be stale. Dates are in the table below. Treat a pre-Dec-15 copy as "T, but re-hover in game".
- Grades: **T today** = Forever tooltip I read; **T-README** = tooltip read by the README session on Dec 25 (not
  re-read); **A-prior** = `config/gear.yaml`, read from Forever tooltips Dec 14/21 (not re-read); **B** = a Forever
  guide, unchecked (CC = ConquestCapped, the only guide that prints stats); **OWN** = his synced data.
- Not reached at all: Warcraft Tavern's and Wowhead's Forever holy gear pages, sixtyupgrades (whether it has Forever
  is unknown), the Alcaz Prison loot table, any PvP/honor reward page, the "DoubleZug" build sheets (a search finds
  `mobalytics.gg/wow-forever/profile/doublezug` and several Google Sheets; none opened).

### Tooltips read today (T)

| Item (id) | Copy dated | What it says |
|---|---|---|
| Devout Robe (16690) | Nov 28 | rare, ilvl 63, **binds when picked up**, **requires level 58**; 13 Sta, 24 Int, 15 Spi; healing 20 / damage 7. UBRS Drakkisath 10.9%. **Set, Vestments of the Devout (8): 2 = +8 all resistances; 3 = +18 damage and healing; 4 = 2% when struck: 488 absorb shield; 5 = 5% on cast: 200 mana; 6 = 8 mp5** |
| Virtuous Bracers (226949) | Dec 20 | rare, ilvl 65, BoP, Priest; 8 Sta, 9 Int, 11 Spi; healing 18 / damage 6; no required level shown |
| Virtuous Mitts (226950) | Dec 24 | epic, ilvl 55, BoP; 10 Sta, 11 Int, 18 Spi; healing 24 / damage 8 |
| Virtuous Belt (226948) | Dec 24 | rare, ilvl 65, BoP; 12 Sta, 13 Int, 12 Spi, **2 mp5**; healing 20 / damage 7 (was unknown) |
| Virtuous Skirt (226946) | Dec 5 | rare, ilvl 66, BoP; 15 Sta, 16 Int, 18 Spi; healing 31 / damage 10 |
| Virtuous Sandals (226952) | Nov 20 | epic, ilvl 60, BoP; 11 Sta, 13 Int, 20 Spi, 2 mp5; healing 20 / damage 7 |
| Virtuous Mantle (226951) | Dec 20 | rare, ilvl 65, BoP; 12 Sta, 13 Int, 12 Spi; healing 22 / damage 7 |
| Virtuous Robe (226945) | Nov 25 | epic, ilvl 60, BoP; 16 Sta, 16 Int, 15 Spi; 1% crit; healing 37 / damage 12 |
| Virtuous set bonuses (on all seven) | - | 2 = +8 resistances; 3 = 8 mp5; 4 = 5% on cast: 200 mana; 5 = 2% when struck: 488 shield; 6 = +23 damage and healing (matches agent 05's Crown read) |
| Serenity Field (272439) | Dec 7 | rare, ilvl 65, BoP, requires 60, **Unique-Equipped: Undermine Trinkets (1)**; healing 21 / damage 7; Use: +72 Spirit for 15 s, 6 min cooldown |
| Stormcloth Vest (10020) | Nov 18 | green, ilvl 45, **binds when equipped, requires level 40**; 8 Sta, 8 Spi; **healing 58 / damage 10**. Set Stormcloth Regalia (6): 3 = +10 Spirit; 6 = healing 22 / damage 8 |
| Royal Seal of Eldre'Thalas (18469) | Dec 4 | rare, ilvl 62, BoP, unique, Priest; +15 nature resistance; healing 22 / damage 7; +16 Spirit **only in cavernous or underground areas**; no required level shown |
| Wand of Eternal Light (22254) | undated | rare, ilvl 57, BoP, **requires level 52**; 58-109 Holy, speed 1.5, **55.67 dps**; 6 Int, 2 mp5; healing 9 / damage 3 |
| Band of Mending (22334) | Dec 16 | rare, ilvl 62, BoP, unique-equipped, requires 57; 7 Sta, 7 Int, 6 Spi; healing 31 / damage 10; Dathrohan 2.00% |

URL pattern for every row: `https://nether.wowhead.com/forever/tooltip/item/<id>`.

ConquestCapped's printed numbers matched the tooltip on all seven Virtuous pieces I could compare and on Band of
Mending, so its other lines (marked B below) are probably right, but they stay unchecked.

## 1. The slot tables

Columns: Heal = "healing done by up to"; Dmg = the spell damage the same item gives ("?" = not read; a "healing"
item gives about a third, a "damage and healing" item the same number). **(a)** = mana lasts: Heal + 0.25 Spi +
0.07 Int + 3.9 per 1% crit. **(b)** = mana-limited raid: Heal + 2.0 Spi + 1.6 Int + 5.7 mp5 + 3.9 per 1% crit.
Set bonuses, "use" effects and zone-only lines are not in the scores (they are in the notes column). Rows are sorted
by (b). Worn pieces with "?" stats are under-scored on (b) because the sync does not carry their Int/Spirit.
Prices: house 114, from the README (Dec 25) or note 05 (Dec 23).

**head**

| Item (id) | Heal | Dmg | Int | Spi | mp5 | crit% | (a) | (b) | Req | Bind | Source | Grade | Cost / note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Bad Hat (260212) | 37 | 12 | 17 | 17 | 0 | 0 | 42 | 98 | quest 56 | BoP | quest Deadliest Catch, Azshara (fishing) | T-README | free |
| Virtuous Crown (226947) | 33 | 11 | 17 | 16 | 0 | 1 | 42 | 96 | T0.5 step 4 (58+) | BoP | T0.5 final step | T (agent 05) | part of 220g chain |
| Mooncloth Circlet (14140) | 51 | ? | 0 | 15 | 0 | 0 | 55 | 81 | 57 | BoE | Tailoring 280 | A-prior | 225g |
| Earthenweave Crown (254137) | 40 | 14 | 0 | 18 | 0 | 0 | 44 | 76 | 56 | BoE | Tailoring 260 | T-README | 2.5g |
| Cassandra's Grace (13102) | 44 | 15 | 0 | 9 | 0 | 0 | 46 | 62 | 42 | BoE | world drop | T-README | ~5g |
| Dreamweave Circlet (worn) (10041) | 21 | 21 | 10 | 12 | 0 | 0 | 25 | 61 | - | BoE | worn | T-README | - |

**neck**

| Item (id) | Heal | Dmg | Int | Spi | mp5 | crit% | (a) | (b) | Req | Bind | Source | Grade | Cost / note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Jeweled Amulet of Cainwyn (1443) | 18 | ? | 18 | 10 | 0 | 0 | 22 | 67 | 55 | BoE | world drop epic | A-prior | 170g |
| Animated Chain Necklace (18723) | 33 | ? | 0 | 7 | 0 | 0 | 35 | 47 | 57 | BoP | Strat UD, Ramstein ~11% | A-prior | free |
| Glowing Eye of Mordresh (worn) (10769) | 20 | ? | ? | ? | 0 | 0 | 20 | 20 | - | BoP | worn | OWN (addon h=20) | - |

**shoulder**

| Item (id) | Heal | Dmg | Int | Spi | mp5 | crit% | (a) | (b) | Req | Bind | Source | Grade | Cost / note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Pauldrons of Conviction (crafted) (273926) | 37 | ? | 13 | 15 | 0 | 0 | 42 | 88 | 60 | BoE | Tailoring 300 | B (CC) | 520g |
| Virtuous Mantle (226951) | 22 | 7 | 13 | 12 | 0 | 0 | 26 | 67 | T0.5 step 3 | BoP | T0.5 | T today | chain |
| Mantle of Lost Hope (22234) | 26 | 9 | 11 | 0 | 4 | 0 | 27 | 66 | 48 | BoP | BRD, Lord Roccor ~22% | T-README | free |
| Mantle of the Scarlet Crusade (22405) | 20 | ? | 12 | 12 | 0 | 0 | 24 | 63 | 56 | BoP | Strat Live, Willey ~17% | A-prior | free |
| Mooncloth Shoulders (14139) | 37 | ? | 0 | 11 | 0 | 0 | 40 | 59 | 56 | BoE | Tailoring 275 | A-prior | 251g |
| Earthenweave Mantle (254119) | 26 | 9 | 0 | 12 | 0 | 0 | 29 | 50 | 52 | BoE | Tailoring 240 | T-README | 1.9g |
| Rotgrip Mantle (worn) (17732) | 13 | 13 | 18 | 0 | 0 | 0 | 14 | 42 | - | BoP | worn | T-README | - |

**back**

| Item (id) | Heal | Dmg | Int | Spi | mp5 | crit% | (a) | (b) | Req | Bind | Source | Grade | Cost / note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Hide of the Wild (18510) | 42 | ? | 10 | 0 | 0 | 0 | 43 | 58 | 57 | BoE | Leatherworking | A-prior | 180g |
| Drape of Recovery (272413) | 31 | ? | 0 | 0 | 4 | 0 | 31 | 54 | 60 | BoP | Pix Xizzix, 75 Reals | A-prior | 75 Reals |
| Wisdom of Ursol (279892) | 14 | 5 | 10 | 0 | 0 | 0 | 15 | 30 | 47 | ? | Blackmaw Hold quest The Twin Bears | B (Timesaver) | free; +4 mp5 only in forest/grassland |
| Chimaera Wing Cape (275711) | 22 | ? | 0 | 0 | 0 | 0 | 22 | 22 | quest (Hyjal) | BoP | Hyjal quest Bait the Beast (group) | B (wiki) | free |
| Deep Woodlands Cloak (worn) (19121) | 12 | ? | ? | ? | 0 | 0 | 12 | 12 | - | BoP | worn | OWN (addon h=12) | - |

**chest**

| Item (id) | Heal | Dmg | Int | Spi | mp5 | crit% | (a) | (b) | Req | Bind | Source | Grade | Cost / note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Truefaith Vestments (14154) | 73 | 25 | 0 | 16 | 0 | 0 | 77 | 105 | 57 | BoP | Tailoring 295, self only | T-README | ~357g mats |
| Robes of the Exalted (13346) | 40 | ? | 8 | 25 | 0 | 0 | 47 | 103 | 58 | BoP | Strat UD, Baron ~14% | A-prior | free |
| Virtuous Robe (226945) | 37 | 12 | 16 | 15 | 0 | 1 | 46 | 96 | T0.5 step 4 | BoP | T0.5 | T today | chain |
| Devout Robe (16690) | 20 | 7 | 24 | 15 | 0 | 0 | 25 | 88 | 58 | BoP | UBRS, Drakkisath ~11% | T today | free |
| Stormcloth Vest (10020) | 58 | 10 | 0 | 8 | 0 | 0 | 60 | 74 | 40 | BoE | Tailoring 190 (pattern source unknown) | T today | not seen listed Dec 23 |
| Earthenweave Vest (254121) | 40 | 14 | 0 | 17 | 0 | 0 | 44 | 74 | 54 | BoE | Tailoring 250 | T-README | 2.4g |
| Dreamweave Vest (worn) (10021) | 18 | 18 | 9 | 14 | 0 | 0 | 22 | 60 | - | BoE | worn | T-README | - |

**wrist**

| Item (id) | Heal | Dmg | Int | Spi | mp5 | crit% | (a) | (b) | Req | Bind | Source | Grade | Cost / note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Virtuous Bracers (226949) | 18 | 6 | 9 | 11 | 0 | 0 | 21 | 54 | T0.5 step 1 (58+) | BoP | T0.5 | T today | 20g + turn in Devout Bracers |
| Verek's Loyal Wraps (276884) | 20 | ? | 0 | 14 | 0 | 0 | 24 | 48 | 51 | BoP | BRD, Verek | A-prior | free |
| Earthenweave Cuffs (254131) | 22 | ? | 0 | 10 | 0 | 0 | 24 | 42 | 55 | BoE | Tailoring 255 | A-prior | 1.6g |
| Nethergeld Cuffs (254061) | 20 | ? | 7 | 0 | 0 | 0 | 20 | 31 | 45 | BoP | Tailoring 205, self only (60 Favor, Friendly) | A-prior | mats |
| Devout Bracers (worn) (16697) | 11 | 4 | 8 | 10 | 0 | 0 | 14 | 44 | 52 | BoE | worn | T-README | - |

**hands**

| Item (id) | Heal | Dmg | Int | Spi | mp5 | crit% | (a) | (b) | Req | Bind | Source | Grade | Cost / note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Handguards of Conviction (crafted) (273925) | 26 | ? | 14 | 13 | 5 | 0 | 30 | 103 | 60 | BoE | Tailoring 300 | B (CC) | 400g |
| Virtuous Mitts (226950) | 24 | 8 | 11 | 18 | 0 | 0 | 29 | 78 | T0.5 step 2 | BoP | T0.5 | T today | chain |
| Hands of the Exalted Herald (12554) | 31 | 10 | 13 | 12 | 0 | 0 | 35 | 76 | 54 | BoP | BRD, Princess Moira (Royal Rescue chain) | T-README | free |
| Gilded Gloves (254095) | 29 | ? | 10 | 8 | 0 | 0 | 32 | 61 | 50 | BoP | Tailoring 235, self only | A-prior | mats |
| Devout Gloves (in his bank) (16692) | 15 | 5 | 10 | 17 | 0 | 0 | 20 | 65 | 54 | BoE | owned | A-prior | owned |
| Dreamweave Gloves (worn) (10019) | 18 | 18 | ? | ? | 0 | 0 | 18 | 18 | - | BoE | worn | T-README | - |

**waist**

| Item (id) | Heal | Dmg | Int | Spi | mp5 | crit% | (a) | (b) | Req | Bind | Source | Grade | Cost / note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Whipvine Cord (18327) | 29 | ? | 9 | 0 | 6 | 0 | 30 | 78 | 54 | BoP | DM East, Alzzin ~17% | A-prior | free |
| Virtuous Belt (226948) | 20 | 7 | 13 | 12 | 2 | 0 | 24 | 76 | T0.5 step 2 | BoP | T0.5 | T today | chain |
| Wisdom of the Timbermaw (19047) | 31 | ? | 14 | 9 | 0 | 0 | 34 | 71 | 53 | BoE | Tailoring 255 | A-prior | 33.5g |
| Penitent's Cinch (272394) | 23 | ? | 0 | 24 | 0 | 0 | 29 | 71 | 60 | BoP | Pix Xizzix, 100 Reals | A-prior | 100 Reals |
| Earthenweave Cord (254077) | 26 | ? | 0 | 11 | 0 | 0 | 29 | 48 | 47 | BoE | Tailoring 215 | A-prior | 2.4g |
| Devout Belt (worn) (16696) | 11 | 4 | 20 | 9 | 0 | 0 | 15 | 61 | 53 | BoE | worn | A-prior | - |

**legs**

| Item (id) | Heal | Dmg | Int | Spi | mp5 | crit% | (a) | (b) | Req | Bind | Source | Grade | Cost / note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Padre's Trousers (18386) | 37 | ? | 20 | 0 | 7 | 0 | 38 | 109 | 56 | BoP | DM West, Illyanna ~20% | A-prior | free |
| Virtuous Skirt (226946) | 31 | 10 | 16 | 18 | 0 | 0 | 37 | 93 | T0.5 step 3 | BoP | T0.5 | T today | chain |
| Senior Designer's Pantaloons (11841) | 37 | 12 | 7 | 18 | 0 | 0 | 42 | 84 | 50 | BoP | BRD, Fineous Darkvire ~21% | T-README | free |
| Earthenweave Leggings (254125) | 37 | 13 | 0 | 16 | 0 | 0 | 41 | 69 | 53 | BoE | Tailoring 245 | T-README | 3.0g |
| Dalewind Trousers (worn) (13008) | 0 | 0 | 9 | 25 | 0 | 0 | 7 | 64 | - | BoE | worn | T-README | - |

**feet**

| Item (id) | Heal | Dmg | Int | Spi | mp5 | crit% | (a) | (b) | Req | Bind | Source | Grade | Cost / note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Virtuous Sandals (226952) | 20 | 7 | 13 | 20 | 2 | 0 | 26 | 92 | T0.5 step 3 | BoP | T0.5 | T today | chain |
| Ogreseer Tower Boots (13282) | 26 | ? | 13 | 13 | 0 | 0 | 30 | 73 | ? | BoP | LBRS, Spirestone Lord Magus | B (CC) | free |
| Faith Healer's Boots (22247) | 24 | ? | 12 | 12 | 0 | 0 | 28 | 67 | 58 | BoP | UBRS, Rend ~16% | A-prior | free |
| Swarmtender's Footpads (275609) | 43 | ? | 0 | 0 | 0 | 0 | 43 | 43 | 53 | BoE | Tailoring 295 (Cenarion pattern) | A-prior | 70g |
| Ghostweave Boots (254129) | 16 | 16 | 0 | 13 | 0 | 0 | 19 | 42 | 55 | BoE | Tailoring 255 | T-README | 2.6g |
| Gilded Sandals (254107) | 31 | ? | 0 | 0 | 0 | 0 | 31 | 31 | 50 | BoP | Tailoring 235, self only (90 Favor, Honored) | A-prior | mats |
| Stormcloth Boots (10039) | 24 | ? | 0 | 0 | 0 | 0 | 24 | 24 | 45 | BoE | Tailoring 205 | A-prior | 3.5g |
| Abjurer's Boots of the Channeler (worn) (9936) | 6 | ? | ? | ? | 0 | 0 | 6 | 6 | - | BoE | worn | OWN (addon h=6) | - |

**ring**

| Item (id) | Heal | Dmg | Int | Spi | mp5 | crit% | (a) | (b) | Req | Bind | Source | Grade | Cost / note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Rosewine Circle (13178) | 24 | ? | 0 | 0 | 6 | 0 | 24 | 58 | ? | BoP | LBRS, Urok Doomhowl | B (CC) | free |
| Band of Mending (22334) | 31 | 10 | 7 | 6 | 0 | 0 | 33 | 54 | 57 | BoP | Strat Live, Dathrohan 2.0% | T today | free, rare |
| Ring of Nature's Cycles (275740) | 20 | 7 | 0 | 14 | 0 | 0 | 24 | 48 | quest (Hyjal) | BoP | Hyjal quest Work Well Done | T-README | free |
| Blessed Band of Light (272407) | 31 | ? | 0 | 8 | 0 | 0 | 33 | 47 | 60 | BoP | Pix Xizzix, 75 Reals | A-prior | 75 Reals |
| Fordring's Seal (16058) | 37 | ? | 6 | 0 | 0 | 0 | 37 | 47 | quest 60 | BoP | quest In Dreams (WPL chain) | A-prior | free |
| Jereman's Bauble (275738) | 15 | 15 | 11 | 7 | 0 | 0 | 18 | 47 | quest (Hyjal) | BoP | Hyjal quest Return to Jereman | T-README | free |
| Malefactor's End (260218) | 0 | 0 | 14 | 0 | 4 | 0 | 1 | 45 | 47 | ? | Blackmaw Hold quest Blackmaw Reclamation | B (Timesaver) | free |
| Eye of Orgrimmar (?) | 18 | 18 | 7 | 0 | 0 | 0 | 18 | 29 | quest 48+ | BoP | quest The Royal Rescue (BRD Emperor) | A-prior | free |
| Band of Crimson Light (worn) (274295) | 18 | ? | ? | ? | 0 | 0 | 18 | 18 | - | BoP | worn | OWN (addon h=18) | - |
| Bloodmaster's Ring (worn) (275043) | 9 | ? | ? | ? | 0 | 0 | 9 | 9 | - | BoP | worn | OWN (addon h=9) | - |

**trinket**

| Item (id) | Heal | Dmg | Int | Spi | mp5 | crit% | (a) | (b) | Req | Bind | Source | Grade | Cost / note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Royal Seal of Eldre'Thalas (18469) | 22 | 7 | 0 | 0 | 0 | 0 | 22 | 22 | none shown | BoP | quest Holy Bologna (Dire Maul library, priest book) | T today | book price unknown; +16 Spi only underground/cavernous |
| Serenity Field (272439) | 21 | 7 | 0 | 0 | 0 | 0 | 21 | 21 | 60 | BoP | Pix Xizzix, 125 Reals | T today | 125 Reals; use +72 Spi 15 s / 6 min |
| Second Wind (11819) | 15 | ? | 0 | 0 | 0 | 0 | 15 | 15 | 54 | BoP | BRD, Golem Lord Argelmach ~22% | T-README | free; use 630 mana over 10 s |
| Jewel of the Guard Captain (worn) (270225) | 8 | ? | 0 | 0 | 0 | 0 | 8 | 8 | 51 | BoP | worn | A-prior | tripled in forest/grassland |

**mainhand**

| Item (id) | Heal | Dmg | Int | Spi | mp5 | crit% | (a) | (b) | Req | Bind | Source | Grade | Cost / note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Resurgence Rod (?) | 112 | ? | 0 | 0 | 11 | 0 | 112 | 175 | quest 51 | BoP | quest Corruption of Earth and Seed (he turned it in at 51) | A-prior | did he take it? |
| Gift of the Elven Magi (13360) | 135 | ? | 10 | 7 | 0 | 0 | 137 | 165 | 58 | BoP | Strat Live, Balnazzar | A-prior | free |
| Lorespinner (18491) | 124 | 41 | 6 | 5 | 3 | 0 | 126 | 161 | quest 57 | BoP | quest Lethtendris's Web (DM East) | T-README | free |
| Hammer of Revitalization (22315) | 131 | ? | 0 | 0 | 5 | 0 | 131 | 160 | 56 | BoP | DM East, Isalien (summoned) | A-prior | free |
| Masterwork Crimson Hammer (276404) | 127 | ? | 0 | 10 | 0 | 0 | 130 | 147 | ? | ? | Strat Live, Crimson Hammersmith | B (CC) | free |
| Charstone Dirk (worn) (17710) | 116 | 38 | 11 | 0 | 2 | 0 | 117 | 145 | 49 | BoP | worn | T-README | - |

**offhand**

| Item (id) | Heal | Dmg | Int | Spi | mp5 | crit% | (a) | (b) | Req | Bind | Source | Grade | Cost / note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Penelope's Rose (15805) | 22 | 7 | 11 | 10 | 0 | 0 | 25 | 60 | quest 55 | BoP | quest Kirtonos the Herald (Scholomance) | T-README | free |
| Tome of Divine Right (22319) | 26 | ? | 6 | 0 | 4 | 0 | 26 | 58 | ? | BoP | UBRS, Mor Grayhoof (summoned) | B (CC) | free |
| Thaurissan's Royal Scepter (11928) | 22 | ? | 6 | 10 | 0 | 0 | 25 | 52 | ? | BoP | BRD, Emperor | B (CC) | free |
| Brightly Glowing Stone (?) | 29 | ? | 0 | 0 | 0 | 0 | 29 | 29 | 58 | BoP | DM North, King Gordok | A-prior | free |
| Spirit of Aquementas (11904) | 21 | ? | 0 | 0 | 0 | 0 | 21 | 21 | quest 56 | BoP | quest It's Dangerous to Go Alone (Un'Goro) | A-prior | free |
| Opulent Scepter of the Channeler (worn) (15984) | 5 | ? | ? | ? | 0 | 0 | 5 | 5 | - | BoE | worn | OWN (addon h=5) | - |

**staff**

| Item (id) | Heal | Dmg | Int | Spi | mp5 | crit% | (a) | (b) | Req | Bind | Source | Grade | Cost / note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Glowing Brightwood Staff (812) | 150 | ? | 29 | 9 | 0 | 0 | 154 | 214 | 49 | BoE | world drop epic | A-prior | 220g |
| Argent Crusader (13249) | 135 | ? | 30 | 10 | 0 | 0 | 140 | 203 | quest 60 | BoP | quest The Argent Hold (Stratholme) | A-prior | free |
| Staff of Metanoia (22394) | 135 | ? | 15 | 22 | 0 | 0 | 142 | 203 | ? | BoP | Scholomance, Jandice Barov | B (CC) | free |
| Staff of Sorrow (280082) | 66 | 66 | 15 | 21 | 0 | 0 | 72 | 132 | 52 | ? | Blackmaw Hold, Mopes | B (Timesaver) | free; +1.5% hit, damage and healing |

**wand**

| Item (id) | Heal | Dmg | Int | Spi | mp5 | crit% | (a) | (b) | Req | Bind | Source | Grade | Cost / note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Torch of Light (279246) | 17 | ? | 0 | 11 | 0 | 0 | 20 | 39 | 60 | BoE | Enchanting 300 | B (CC) | 294g |
| Wand of Eternal Light (22254) | 9 | 3 | 6 | 0 | 2 | 0 | 9 | 30 | 52 | BoP | BRD, The Secret Safe (per guides) | T today | free; 55.7 dps |
| Bonecreeper Stylus (13938) | 11 | ? | 5 | 0 | 0 | 0 | 11 | 19 | 57 | BoP | Scholomance, Gandling ~12% | A-prior | free |
| Ritssyn's Wand of Bad Mojo (?) | 11 | ? | 0 | 0 | 0 | 0 | 11 | 11 | 58 | BoP | Strat UD, Baron ~17% | A-prior | free |
| Lesser Eternal Wand (249232) | 8 | ? | 0 | 0 | 0 | 0 | 8 | 8 | 49 | BoE | Enchanting 245 | A-prior | 2.8g |
| Glowstar Rod of the Elder (worn) (15281) | 3 | ? | ? | ? | 0 | 0 | 3 | 3 | - | BoE | worn | OWN (addon h=3) | 50.0 dps |

### Notes on the tables

- **Main hand + off hand beats every staff he can get.** Gift of the Elven Magi + Penelope's Rose = 157 healing,
  21 Int, 17 Spi: (a) 163, (b) 225. Glowing Brightwood Staff (220g): (a) 154, (b) 214. Argent Crusader: (a) 140,
  (b) 203. And a one-hand weapon takes the +55 healing enchant (gear.yaml; the two-hand healing enchant is not read).
- **Trinkets.** Serenity Field's use is 72 Spirit for 15 s every 6 min: worth +18 healing for those 15 s through
  Spiritual Guidance, or about 3 Spirit averaged, so its (b) is about 27, not 21. Royal Seal's Spirit works only
  "in cavernous or underground areas" (T): which raids count is an in-game check (The Barrow Deeps sounds
  underground; Hyjal Summit does not). Second Wind's cooldown was not read. Guide picks with no Forever tooltip read:
  Mindtap Talisman 18371 (CC: 6 mp5 → (b) about 34 if true), Burst of Knowledge 11832, Darkmoon Card: Blue Dragon.
- **Blackmaw Hold has almost nothing for a healer** (B: Timesaver's loot page, Dec 24 copy,
  https://timesaver.gg/tools/wow-forever/dungeon-loot/blackmaw-hold; boss list from
  https://wowtbc.gg/warcraftforever/loot-tables/dungeons/blackmaw-hold/). Cowl of Dark Ambition 280072 is "magical
  damage" only (21; 16 Int): nothing for Holy. Robes of Dark Summons 280057: 21 damage and healing, 1.8% hit (Shadow).
  Staff of Sorrow 280082 (r52, boss "Mopes"): 66 damage and healing, 15 Int, 21 Spi, 1.5% hit: worse than his Dirk for
  healing (116) but more spell damage than the Dirk's 38, so a Shadow weapon. Quest rewards, all item level/req 47:
  **Malefactor's End** ring 260218 (6 Sta, 14 Int, 4 mp5; quest Blackmaw Reclamation), **Wisdom of Ursol** cloak 279892
  (10 Int, healing 14 / damage 5, 4 mp5 only in forest and grassland; quest The Twin Bears), Staff of Wild Beasts
  260214 (52 damage and healing, 19 Spi, 1% crit; quest Claws That Rend, Tusks That Gore). Not on that page (stats
  unknown): Trousers of the Ebon Giant, Demon Worshipper's Necklace, Tormented Cuffs, Behemoth Bones. The dungeon
  matters for him as **7 Reals a day** (Method), not for loot.
- **Alcaz Prison**: he cleared it once on Dec 24 (OWN). Its loot table was not read (fetch refused): unknown.
  Method's Reals page does not list it among the dungeons that drop Reals.
- **PvP / honor / battleground reputation rewards**: Lei of the Lifegiver 19312 (CC: 37 healing, 5 mp5; Alterac
  Valley Exalted), Dryad's Wrist Bindings 19595 (Method's wrist; Warsong Gulch Exalted), Warden's Signet of Resolve
  275983 (CC: 39 healing, 15 Spi; "The Watchers" Exalted): no Forever tooltip read, all B. He has 23 honor and none
  of these reputations: not part of a plan to Jan 12. Whether Forever has an honor-point vendor with healer gear below
  Exalted is unknown.

## 2. Tier 0 (Devout) and Tier 0.5 (Virtuous): what the chain really costs

Source for the chain: Warcraft Tavern, "Tier 0.5 Quests Guide", Forever section, undated (images uploaded Nov 2026),
https://www.warcrafttavern.com/forever/guides/dungeon-set-2-quests/ (B, unchecked; read in two parts).

| Step | What it needs (Horde priest) | Gives |
|---|---|---|
| Gate | **Level 58, Honored with the Argent Dawn**, Devout Bracers in hand. Mokvar, Grommash Hold, Orgrimmar. "220 gold total for turn-ins and vendor items" | - |
| 1 An Earnest Proposition | 15 Silithus Venom Samples, Devout Bracers, **20g** | Virtuous Bracers |
| 2-7 | Ectoplasmic Distiller: Delicate Arcanite Converter, 4 Greater Eternal Essence, 10 Stonescale Oil, 25 Volcanic Ash, **40g**; 12 each of three ectoplasms (Silithus, Winterspring, Eastern Plaguelands); kill Magma Lord Bokk; Fel Elemental Rod from Vi'el, **40g** | Ghost Revealer |
| 8 Just Compensation | Devout Belt + Devout Gloves | Virtuous Belt + Mitts (3 of 8) |
| 9-16 | Stratholme: reach the Baron within 45 minutes; 3 Dark Iron Bar, 20 Enchanted Leather, **3 Mooncloth**, 4 Cured Rugged Hide; 25 Ogre Warbeads; Jeering Spectre's Essence, 4 Dark Rune, 8 Large Brilliant Shard; Theldren's team in the BRD arena | - |
| 17 Anthion's Parting Words | Devout Sandals, Skirt, Mantle (dungeon drops; the Robe is bind on pickup (T), so plan on these being so too) | Virtuous Sandals, Skirt, Mantle (6 of 8) |
| 18-end | Incendius (BRD), Emberseer (UBRS), a summoned boss needing a full group, Hallowed Brazier **120g at Argent Dawn Honored**; Jarien and Sothos summoned in Balnazzar's room; 20 Bloodkelp from level 59-62 elite naga at Alcaz Island; Brilliant Sword of Zealotry (Tyr's Hand); **1 Flask of Supreme Power** (15g on our house), 40 Blackrock Bracers; Lord Valthalak in UBRS | Virtuous Crown + Robe for Devout Crown + Robe (8 of 8) |

What follows from it:

1. **T0.5 is not the "no gold" route** (the README says it is). It costs about 220g in fees plus a flask, three
   Mooncloth, an Arcanite Converter and shards, needs 8,450 more Argent Dawn reputation (he is Neutral 550/3000, OWN),
   and cannot start before 58. Nothing of it fits before Jan 12 on 6g.
2. **Step 1 alone is a loss for him.** He owns Devout Bracers, Belt (both worn) and Gloves (bank). Three Devout
   pieces give **+18 damage and healing** (T). Handing in the bracers for Virtuous Bracers is +7 healing, +1 Int,
   +1 Spi and **-18 from the broken set**: net -11 healing for 20g. Only steps 1 and 8 together make sense (three
   Virtuous: 62 healing, 33 Int, 41 Spi, 2 mp5, plus the 3-piece 8 mp5, against three Devout: 37 + 18 = 55 healing,
   38 Int, 36 Spi). That is +7 healing, +10 mp5, +5 Spi, -5 Int for about 100g and the materials: (a) +8, (b) +66.
   A fair buy later, when 100g is small; poor now.
3. **The Devout 3-piece is his best free upgrade and it is already in his bank.** At 54 he can wear the gloves:
   healing -18 (Dreamweave Gloves) +15 +18 = **+15**, spell damage -18 +5 +18 = **+5**, plus 10 Int and 17 Spi. It
   helps both specs. While it is on, a single replacement for wrist, hands or waist has to beat the piece **plus 18**.
   Checked against the best free singles: Hands of the Exalted Herald (31/13/12) for Devout Gloves (15/10/17) is
   +16 healing -18 = a loss; Whipvine Cord for Devout Belt: (b) +17 -18 = even. Replace all three at once or none.
   Three-for-three, the best pre-raid trio is Earthenweave Cuffs + Herald + Penitent's Cinch: 76 healing, 13 Int,
   46 Spi = (a) 88, (b) 189, against Devout x3 with the bonus: (a) 67, (b) 188. So the Devout trio holds its place into
   the first raids on the mana-limited weights and costs him nothing.
4. The addon over-reads set pieces: the sync shows "h=29" for both Devout Bracers and Devout Belt. Each has 11
   healing on the tooltip; 29 = 11 + the 18 of the (inactive) 3-piece line. Note 05's open contradiction ("bracer 13 or
   enchant +18?") is this; enchant 907 on the bracers is his own Greater Spirit. His true healing from gear tonight is
   about **300**, not 322-358 (OWN inference; settle by reading the character sheet).
5. Virtuous pieces show no required level, but the chain is gated at 58 (B).

## 3. Reals (Tarnished Undermine Real)

Source: Method, "Tarnished Undermine Reals ... all items", Dec 16,
https://www.method.gg/wow-forever/tarnished-undermine-reals-in-wow-forever-how-to-farm-them-and-all-items (B).

- From non-rare dungeon bosses, "usually level 55+"; each boss once a day; also a weekly quest from Pix Xizzix and
  the Undermine Satchel. Cap 165. Reals per full clear: **Scholomance 13, Shaper's Terrace 10, Stratholme Live 8,
  Stratholme Undead 7, Blackmaw Hold 7, Sunken Temple 6**; Blackrock Spire and Dire Maul wings drop them (counts not
  given); Blackrock Depths "unconfirmed". Best rate about 11 an hour (Scholomance, Shaper's Terrace, Strat Live).
- **Sunken Temple gives 6** and he can heal it comfortably at 53. Whether a character below 60 (or below 55) loots
  Reals, and whether the unlock quest "Show Me the Money!" (gear.yaml) has a level, is not in any source: in-game check 1.
- Every vendor item needs level 60 (Method; Serenity Field T). Full list: 13 class belts (100), 4 cloaks (75), 4 rings
  (75), 4 trinkets (125; **one Undermine trinket worn at a time**, T), relics (50). No neck, wand, weapon or off hand.
  Magician's Cord (belt; mage, priest, warlock) was not read.
- **Order to spend** (gain over what the free route gives in that slot, per Real):

| Buy | Reals | Replaces at 60 | Gain (a) / (b) | per 100 Reals |
|---|---|---|---|---|
| Drape of Recovery | 75 | Deep Woodlands Cloak (12) | +19 / +42 | 25 / 56 |
| Blessed Band of Light | 75 | second ring (Ring of Nature's Cycles or Band of Crimson Light) | +9 to +15 / about 0 to +29 | 12-20 / 0-39 |
| Serenity Field | 125 | Jewel of the Guard Captain (8) or Second Wind (15) | +6 to +13 / +12 to +19 | 5-10 / 10-15 |
| Penitent's Cinch | 100 | Devout Belt, and breaks the 3-piece | (a) -4, (b) -8 alone | negative until the Devout trio goes |

  So: **Drape first, Blessed Band second, then save 125 for Serenity Field; the Cinch last or never** (only with
  Earthenweave Cuffs and Herald gloves, and then it is a sidegrade on (b)). Bank to 150+ before 60 and buy the cloak
  and ring on the day he dings.

## 4. The guides against the tooltips

Lists read by agent 05 (all B; URLs in note 05, section "Sources"): Method (Dec 16), Icy Veins full and affordable
(Dec 14), ConquestCapped (Dec 23), Timesaver (Dec 21), RankedBoost (Dec 15-19). Their picks per slot are in note 05,
table 2b. I did not reach Warcraft Tavern's or Wowhead's Forever gear page, or sixtyupgrades.

| Slot | Disagreement | Tooltips say |
|---|---|---|
| Head | Icy Veins, CC, RankedBoost: Virtuous Crown. Method, Timesaver: Mooncloth Circlet | **Bad Hat (free quest) equals or beats Virtuous Crown on both weightings** ((a) 42 v 42, (b) 98 v 96) and beats the 225g Circlet on (b) (98 v 81). Only Timesaver even lists it (at 90%). All five are wrong to leave it off the top line |
| Chest | Method, Timesaver: Truefaith. Icy Veins, CC: Virtuous Robe. RankedBoost: Robes of the Exalted | Truefaith wins both ((a) 77, (b) 105). Robes of the Exalted (b) 103 is level with it for free. Virtuous Robe (b) 96 needs the whole 220g chain. **No guide lists Stormcloth Vest: 58 healing at level 40** ((a) 60: second only to Truefaith when mana lasts) |
| Wrist | Method: Dryad's (PvP, unread). Timesaver: Nethergeld Cuffs. Others: Virtuous Bracers | Nethergeld Cuffs (20 healing, 7 Int) lose to the 1.6g Earthenweave Cuffs on both weightings: Timesaver is wrong here. Virtuous Bracers win on (b) only, and cost him the Devout bonus |
| Hands | Method, IV affordable: Exalted Herald. IV, CC, RB: Virtuous Mitts. Timesaver: Mooncloth Gloves (unread) | Herald (a) 35 / (b) 76; Mitts 29 / 78: equal, and Herald is a free quest reward |
| Waist | Method, IV, CC: Penitent's Cinch. Timesaver, IV affordable: Wisdom of the Timbermaw. RB: Virtuous Belt | Whipvine Cord (free, DM East) has the best (b) at 78; Virtuous Belt 76 (now read: 2 mp5); Cinch and Timbermaw 71. The Cinch is the worst use of Reals |
| Legs | Padre's (Method, Timesaver, IV affordable) v Virtuous Skirt | Padre's (b) 109 v 93; on (a) Senior Designer's Pantaloons (42) beats both. Method and Timesaver are right |
| Feet | Method, Timesaver: Swarmtender's Footpads (43 healing, nothing else). Others: Virtuous Sandals | Depends on the weighting: Footpads (a) 43 / (b) 43; Sandals 26 / 92; Ogreseer Tower Boots (B) 30 / 73 |
| Ring | all: Fordring's Seal; Band of Mending in three lists | Band of Mending is a **2.00% drop** from Dathrohan (T). CC says the T0.5 summoned-boss chest drops it about 1 in 5 (B). Do not plan on it. Blessed Band of Light has the same 31 healing |
| Trinket | Royal Seal in five lists; Serenity Field in four | Both read. Neither has Int/Spi/mp5 that always counts. Fine picks; cheap ones |
| Wand | IV, CC, RB: Wand of Eternal Light. Method: Bonecreeper Stylus. Timesaver: Torch of Light (294g) | Wand of Eternal Light (9 healing, 6 Int, 2 mp5; (b) 30) beats Bonecreeper ((b) 19, A-prior) and **is wearable at 52**: Icy Veins, CC and RankedBoost are right, and he can have it now |
| Set | Icy Veins, CC, RankedBoost build on T0.5 | None of them prices the chain (section 2). For a new 60 without gold the dungeon-drop lists (Icy Veins "affordable", CC "realistic") are the usable ones |

## 5. The plan by level

Gold: 6g tonight. "Gain" is healing on (a) unless said. Free pieces first; buys are ordered by healing per gold.

| Level | Do | Cost | Gain |
|---|---|---|---|
| **53 (now)** | **Earthenweave Leggings** (254125) from the house. His trousers have 0 healing | about 3.0g | +37 healing, +13 spell damage (Shadow too); loses 9 Int, 9 Spi |
| 53 | Search the house for **Stormcloth Vest** (exact name). If one is listed under about 5g, buy it instead of waiting for the Earthenweave Vest | ? | +40 healing over Dreamweave Vest (Holy only: 8 less damage, so keep the Dreamweave Vest for Shadow) |
| 53 | **Blackrock Depths** runs (none in his dungeon log, OWN): **Wand of Eternal Light** (the vault's Secret Safe, per the guides; req 52): +6 healing, 6 Int, 2 mp5 and 55.7 dps against his 50.0, so +11% wand damage for Shadow as well. Fineous Darkvire: Senior Designer's Pantaloons (about 21%). Lord Roccor: Mantle of Lost Hope (about 22%, +13 healing). Start Thrall's **Royal Rescue** chain (Eye of Orgrimmar ring; Hands of the Exalted Herald later) | free | wand +6 (a) / +27 (b); shoulders +13 / +24 |
| 53 | Earthenweave Mantle (254119) only if Roccor does not pay after two or three runs | 1.9g | +13 healing, -18 Int: Holy set only |
| **54** | **Put on the Devout Gloves from the bank**: the 3-piece bonus turns on | 0 | +15 healing, +5 damage, +10 Int, +17 Spi |
| 54 | Earthenweave Vest (254121), unless a Stormcloth Vest turned up | 2.4g | +22 healing |
| 54 | BRD again: Second Wind (Golem Lord Argelmach, about 22%) for the empty-value trinket slot | free | +15 healing and a mana use |
| **55** | Reals start to matter: run Scholomance / Shaper's Terrace / Strat Live / Blackmaw Hold / Sunken Temple daily for the first clear of each. Scholomance quest **Kirtonos the Herald → Penelope's Rose** | free | off hand +17 healing, 11 Int, 10 Spi |
| 55 | Ghostweave Boots (254129): 16 damage and healing, 13 Spi, for both specs (re-apply Minor Speed, his own enchant) | 2.6g | +10 healing, +10 damage |
| 55 | Blackmaw Hold quests (rewards need 47): Malefactor's End ring for the mana-limited set ((b) 45 against Bloodmaster's Ring) | free | (b) about +30 |
| **56** | **Bad Hat** (quest Deadliest Catch, Azshara; he has Fishing 300). Do not buy Cassandra's Grace or the Earthenweave Crown | free | +16 healing, +7 Int, +5 Spi |
| 56 | Dire Maul West: Padre's Trousers (Illyanna, about 20%). East: Whipvine Cord is not worth taking while the Devout trio is on | free | (b) +40 over Earthenweave Leggings |
| **57** | **Lorespinner** (quest Lethtendris's Web, Camp Mojache; DM East) | free | +8 healing, 5 Spi, 1 more mp5 |
| 57 | Stratholme Undead: Animated Chain Necklace (Ramstein, about 11%) | free | +13 healing |
| **58** | Strat Live: Gift of the Elven Magi (Balnazzar). Strat Undead: Robes of the Exalted (Baron, about 14%). UBRS: Faith Healer's Boots (Rend, about 16%). Start the Western Plaguelands chain for Fordring's Seal | free | +11; +3 (a) / +29 (b) over the Earthenweave Vest; +9 over Ghostweave Boots |
| 58 | **Do not start T0.5** (section 2) | - | - |
| **60** | Spend Reals: **Drape of Recovery, then Blessed Band of Light**. Finish In Dreams (Fordring's Seal). Royal Seal of Eldre'Thalas (the priest book + a Dire Maul library trip; the book's price on our house is unknown). Hyjal quests: Ring of Nature's Cycles | 150 Reals | +19; +13 to +22; +28 over Bloodmaster's Ring; +14 over the Jewel |

**To craft himself.** Nothing before 60 is worth his cloth. Gilded Gloves (235, bind on pickup; 29 healing) would
break the Devout trio. Gilded Sandals need Honored with Durotar Supply and Logistics (he is Neutral 2000/3000) even
though he has the 90 Favor. Nethergeld / Gilded Friendly patterns: same reputation wall, and each loses to a 2g
Earthenweave piece. Every Earthenweave piece is cheaper bought than made (note 05). **Stormcloth Vest** is the one
exception worth chasing: Tailoring 190 (green at his 231, so no skill point), 5 Bolt of Mageweave + 3 Globe of Water + 2 Heavy
Silken Thread, and he holds 90 Mageweave Cloth (OWN). Where the pattern comes from is unknown (Timesaver's table
says "unknown"; the wiki's pattern page is about the 2004 beta, not Forever). **Truefaith Vestments** (295; 8
Mooncloth, 2 Righteous Orb, 2 Golden Pearl; about 357g of materials) is the long-term chest and the reason to keep
Tailoring; with one Mooncloth per cooldown it is a February piece, not a January one. The best use of 45 Merchant's
Favor for a healer is not cloth: the Weapon - Insight formula (gear.yaml; whether it needs Friendly is not recorded).

**Which pieces serve what.**
- Any healing spec (deep Holy 16/35/0 or the Penance hybrid 21/30/0, README section 6): everything above. Both keep
  Spiritual Guidance and Meditation, so one set does both. For the 10-player dungeon-style healing favour (a); for
  long 20/40-player fights favour (b): the swap pieces are legs (Senior Designer's ↔ Padre's), ring (Fordring's ↔
  Malefactor's End / Rosewine), feet (Swarmtender's ↔ Faith Healer's).
- Still good in Shadow ("damage and healing" or a set line): the Devout 3-piece (+18 damage), Ghostweave Boots (16),
  Dreamweave Circlet/Vest (keep both in the bag for Shadow after Bad Hat and the vest), Jereman's Bauble (15), Eye of
  Orgrimmar (18), Wand of Eternal Light (wand dps), Staff of Sorrow from Blackmaw Hold (66, 1.5% hit; B).
- A third only in Shadow: every "healing N / damage N/3" piece (Earthenweave, Lorespinner 41, Leggings 13).

**Where it lands** (sums of the Heal column, set bonus included):

| Set | Healing | Int | Spi | mp5 | What it takes |
|---|---|---|---|---|---|
| Tonight (true tooltip values) | about 300 | - | - | 2 | - |
| Floor at 60, no drop luck | about 509 | - | - | 5 | about 10g, 150 Reals, the quests (Bad Hat, Lorespinner, Rose, Fordring's, Royal Seal); Earthenweave shoulders/chest/legs, Ghostweave Boots, Devout trio |
| Likely at 60, average luck | about 554 | 139 | 122 | 17 | the same plus Robes of the Exalted, Padre's, Mantle of Lost Hope, Animated Chain, Gift of the Elven Magi, Faith Healer's, Second Wind, Wand of Eternal Light |
| ConquestCapped's full T0.5 set (B) | 547 + 23 | 126 | 171 | 18 | 220g+, Argent Dawn Honored, the whole chain |

## 6. The gap list going into The Barrow Deeps (10) and Hyjal Summit (20)

| Slot | Why it stays weak | Cheapest fix |
|---|---|---|
| Neck | One drop at about 11% (Animated Chain); otherwise the level-41 Glowing Eye (20) | Neck - Healing Power, +11 healing (README: 5 Large Radiant Shards; he has the skill; the formula is the Friendly vendor of Durotar Supply and Logistics, so 1,000 more reputation). The 170g amulet is not worth it |
| Trinkets | Nothing pre-raid has stats that always count; one is likely still the Jewel (8) | Second Wind from BRD now; Royal Seal quest at 60; Serenity Field at 125 Reals in the second week |
| Wand | 3 healing today | Wand of Eternal Light from BRD, wearable now |
| Feet | 6 healing today; all good boots are level 58 drops | Ghostweave Boots 2.6g at 55; then Faith Healer's / Ogreseer |
| Wrist / hands / waist | Held at Devout values by the 3-piece bonus | Leave them; replace all three together later (T0.5 steps 1+8 at about 100g, or raid drops) |
| Cloak | 12 healing until 60 | Drape of Recovery, first 75 Reals |
| Second ring | Fordring's Seal is a long chain ending in Scholomance | Blessed Band (75 Reals) and the Hyjal quest ring cover it meanwhile |
| Chest | Truefaith is 357g away | Stormcloth Vest if it can be had; Robes of the Exalted from the Baron; Earthenweave Vest at 2.4g as the floor |
| Regeneration (mp5) | The free set has about 17 mp5 and 122 Spirit; no 8 mp5 set bonus | Padre's Trousers, Mantle of Lost Hope, Malefactor's End, Wand of Eternal Light; consumables do the rest (README section 3) |

## 7. Corrections to the README

1. Section 4, "Without gold the T0.5 route is his": **wrong**. The chain needs level 58, Argent Dawn Honored and
   about 220g plus a Flask of Supreme Power, 3 Mooncloth and more (B, Warcraft Tavern). The no-gold route is dungeon
   drops + quests + Reals + the Devout 3-piece.
2. Section 4 lists "set bonuses T: 8 mp5 at 3, 5% chance of 200 mana at 4, +23 at 6" for Virtuous: right. Add
   **Devout** (T): +18 damage and healing at 3, the shield at 4, 200 mana proc at 5, 8 mp5 at 6. He already owns three.
3. "What he wears": the belt is now Devout Belt (16696), not Briny Sash (OWN, tonight's sync). Devout Bracers and
   Belt are 11 healing each; the synced "29" includes the inactive set line.
4. "Holy pieces to buy" should add **Stormcloth Vest (10020): healing 58 / damage 10, level 40, bind on equip** (T,
   copy of Nov 18; gear.yaml read the same on Dec 14), above the Earthenweave Vest, if it exists on the house.
5. "Free upgrades by level" should add **Wand of Eternal Light (22254), level 52** (T), and move Cassandra's Grace
   and Earthenweave Crown to "skip: Bad Hat at 56 is better and free".
6. Virtuous Belt (226948) is no longer unknown: 20 / 7, 13 Int, 12 Spi, 12 Sta, 2 mp5 (T).
7. Serenity Field is "Unique-Equipped: Undermine Trinkets (1)" (T): he cannot pair it with another Reals trinket
   (Weakness Analyzer for Shadow is a swap, not a second slot).
8. Royal Seal's Spirit applies only in cavernous or underground areas (T; gear.yaml says "underground").
9. Band of Mending: 2.00% from Dathrohan on the tooltip page (T), so no list should call it pre-raid "best" without
   saying so.
10. Devout Robe is bind on pickup and needs level 58 (T): note 05 had the binding of the dropped Devout pieces as unknown.

## 8. Open in-game checks

1. **Reals below 60**: does a level 53-55 character loot a Tarnished Undermine Real from a Sunken Temple or Blackmaw
   Hold boss, and does "Show Me the Money!" show for him in Booty Bay? (Decides whether to start banking now.)
2. **Stormcloth Vest**: search the house for the item and for "Pattern: Stormcloth Vest"; ask the Tailoring trainer
   in Tarren Mill whether it is trainer-taught; hover it: is it still 58 healing?
3. Put on the Devout Gloves at 54 and read "bonus healing" on the character sheet before and after: +15?
4. Did he take **Resurgence Rod** from Corruption of Earth and Seed (turned in at 51, OWN)? If it is in the bank,
   it is his best main hand on (b) (112 healing, 11 mp5: 175 against the Dirk's 145) for long fights.
5. Mokvar in Orgrimmar at 58: what does An Earnest Proposition ask for, and is Argent Dawn Honored really a gate?
6. Royal Seal: which raids are "cavernous or underground"? (Watch the Spirit number change at the door.)
7. Blackmaw Hold quests: at what level can he pick up The Twin Bears and Blackmaw Reclamation, and do the rewards
   bind on pickup?
8. The price of the priest book "Holy Bologna: What the Light Won't Tell You" on our house.
9. Pix Xizzix's weekly quest: how many Reals does it pay?

## 9. Not verified (fetch refused): read these next

Tooltips: 272394, 272407, 272413 (the other three Reals pieces; A-prior only), 13178 Rosewine Circle, 13282 Ogreseer
Tower Boots, 18507, 22319 Tome of Divine Right, 11928, 18371 Mindtap Talisman, 11832 Burst of Knowledge, 11819 Second
Wind (cooldown), 22394 Staff of Metanoia, 276404, 18409 Mooncloth Gloves, 254095 Gilded Gloves, 254075 / 254093
Earthenweave Gloves / Boots, 13958, 12626, 19312, 19595, 275983, 16691-16695 (other Devout pieces), 10769 and 19121
and 274295 and 275043 (his neck, cloak, rings: Int/Spi unknown), 280072-280082 and 260214-260219 and 279891-279893
(Blackmaw Hold, to raise Timesaver's B to T). Pages: https://wowtbc.gg/warcraftforever/loot-tables/dungeons/alcaz-prison/ ,
https://www.warcrafttavern.com/forever/guides/holy-priest/ , Wowhead's Forever holy priest gear guide,
sixtyupgrades, https://warcraft.wiki.gg/wiki/Pix_Xizzix , https://mobalytics.gg/wow-forever/profile/doublezug/tier-lists .

## 10. Recommendations for Edgarr, by value

1. **At 54, wear the Devout Gloves from the bank** (free: +15 healing, +5 damage, 10 Int, 17 Spi; T for the bonus).
2. **Buy Earthenweave Leggings tonight** (about 3g, +37 healing; T-README).
3. **Run Blackrock Depths**: Wand of Eternal Light (level 52, T), Senior Designer's Pantaloons, Mantle of Lost Hope,
   Second Wind at 54, and the Royal Rescue chain. His dungeon log has no BRD run yet.
4. **Look for a Stormcloth Vest or its pattern** (58 healing at level 40, T): if it can be had, it is his chest until
   Truefaith or the Baron's robe, and a thing to sell to other healers.
5. **Do not buy Cassandra's Grace, the Earthenweave Crown or the Mantle yet**: Bad Hat (56) and Roccor's mantle are free.
6. **Bank Reals to 150+ and buy Drape of Recovery, then Blessed Band of Light, at 60**; Serenity Field third; skip the Cinch.
7. **Skip Tier 0.5 until gold is easy**, and never do step 1 alone (it breaks the Devout bonus).
8. Keep the Devout trio on wrist, hands and waist through the first raids; do not pick single replacements for those slots.
9. Quests in level order: Penelope's Rose (55), Bad Hat (56), Lorespinner (57), Fordring's Seal and Royal Seal (60).
10. Keep Dreamweave Circlet and Vest in the bag as the Shadow pieces once the Holy ones replace them.
