# Enchanting on WoW Forever: gaps closed (agent `enchanting`, Dec 25-26, 2026)

Grades: **measured** (his own synced data), **sourced** (Wowhead Forever page or tooltip, id given), **guide** (unchecked),
**unknown**. Raw readings: `raw-enchanting/` (`wowhead_forever_enchanting_spells.psv` = all 239 Enchanting spells with
skill colours, source and fee; `spell_tools.json` = the rod of every spell; `wowhead_pages_read.md` = each page read).
Machine-readable: `enchanting-sources.json`. Proposed file: `raw-enchanting/enchanting.proposed.yaml`; its edits:
`enchanting-edits.md` (48 edits, old line -> new line, by line number).

**A warning first.** Wowhead put up a "confirm you are human" wall on the owner's browser four times while I read pages
(first after I fetched four at a time; later after about ten pages at one every 4 seconds, with other agents reading
too). I did not answer it. It clears by itself after 5 to 15 minutes. Tooltips (`nether.wowhead.com`) were never
blocked. Because of it the disenchant sample is 12 new items with data (20 pages), not 25, and several pages are unread (listed at the end).

## 1. Audit of `config/professions/enchanting.yaml`

All 113 recipe rows were compared with Wowhead Forever's Enchanting spell list (colours, source code, trainer fee,
reagents) and each spell's tooltip (Tools). 71 rows are right as they stand. **Every `tool_guess` is confirmed** (11 rows:
the guessed rod was right in all eleven) and every `unknown` source is resolved. Wrong rows:

| # | Claim as held (enchanting.yaml) | Answer | Grade, source | Fix |
|---|---|---|---|---|
| 1 | l.169 Enchant Cloak - Superior Defense: vendor, Lorelae Wintersong, 2g | **Drop only**: Gordok Mage-Lord (Dire Maul) 30/6158. No vendor. Tradeable; 26g on house 114 (Dec 24) | sourced, item=16224 | source `auction`, fee 0 |
| 2 | l.168 Enchant Chest - Major Stamina: vendor, Qia, 1g 60s | **Drop only**: Blackrock Sorcerer (Burning Steppes) 49/4392. Tradeable; 15g on the house | sourced, item=16221 | source `auction` |
| 3 | l.74 Enchant Chest - Lesser Intellect: vendor, Kithas / Lilly, 4s | **Drop only** (tooltip: Wrathtail Sea Witch 1.02%; list source = drop) | sourced, item 6346 tooltip, spell 7776 | source `drop` |
| 4 | l.64 Enchant Chest - Minor Intellect: Alliance vendors only | Sold by 12 vendors, **Horde too**: Thaddeus Webb (Undercity), Kithas, Nata Dawnstrider, about 3s | sourced, item=6342 | drop `faction: alliance` |
| 5 | l.101, l.131 Bracer - Lesser Agility / Lesser Healing Power: "Gorhak (Desolace)", fee 0 | Two quartermasters, paid in **Carved Centaur Totems** (item 254432) and gated by standing: **Molkar** (Gelkis Clan, 35.6 92.0) 15 Totems, "Honored with the Gelkis"; **Gorhak** (Magram Clan, 66.3 79.5) 60 Totems, "Exalted with the Magram". Or the quest **Mysterious Mysticism** (92755: 3 Greater Mystic Essence to Halea, Gelkis Village; pick ONE of the two). Both bind when picked up | sourced, items 249486/249489 pages and tooltips, quest 92755 | `where` rewritten |
| 6 | l.98, l.124, l.139, l.154, l.165 Arcane Salvager, Twisted Nether Wand, Dreambough Wand, Lesser Eternal Wand, Greater Eternal Wand: trainer | **None is a trainer recipe.** Arcane Salvager is taught by an item, Blueprint: Arcane Salvager (its source unread). The wands are drops (Formula: Dreambough Wand: Dustbelcher Ogre Mage, Badlands / Burning Steppes, 45/3028); the four wand formulas (249487, 249512, 249515, 249522) bind when picked up, so they are never on the house. The planner's "crafts that sell" table listed Dreambough and Lesser Eternal Wand as things he could learn: he can't unless the formula drops for him | sourced, spell list + tooltips | source `drop` |
| 7 | l.164 Smoking Heart of the Mountain: trainer | Drop; formula 11813 binds when picked up | sourced | source `drop` |
| 8 | l.76 Enchant Cloak - Minor Protection: unknown, learn 90 | Trainer, 2s, learned at **70** (70/110/130/150) | sourced, spell 7771 | fixed |
| 9 | l.92 Enchant Boots - Minor Stamina: unknown | Trainer, 14s | sourced, spell 7863 | fixed |
| 10 | l.77 Bracer - Minor Healing Power: unknown; l.72 Bracer - Minor Intellect: drop | Both drops; formulas 249475 / 249474 bind when picked up | sourced | fixed |
| 11 | l.170 Bracer - Mana Regeneration: "Argent Dawn quartermasters (Honored)", stop Eastern Plaguelands, 2g 82s 50c | Confirmed Honored (tooltip) and Runed Arcanite Rod. Nearest for him: **Argent Quartermaster Hasana at the Bulwark, Tirisfal 83.2 68.2**. Wowhead price 2g 85s to 3g 2s | sourced, item=19446 | stop Tirisfal Glades, fee 28500 |
| 12 | l.172 Runed Arcanite Rod: vendor Lorelae, price "not read" | Confirmed: Lorelae Wintersong, Nighthaven 48.4 40.0, binds when picked up. Wowhead 2g 8s 42c; wow-professions 2g 20s (guide). Green at 330, not 310. Reagents as listed | sourced, item=16243 | fee 22000 |
| 13 | l.163 Shield - Greater Stamina: "Daniel Bartlett (Tirisfal Glades, Undercity road)" | He is **inside Undercity**, 64.0 38.8 (General Trade Supplier). 1g 20s, binds when picked up | sourced, npc 4561 tooltip, item=16217 | `where` fixed |
| 14 | l.127 Lesser Wizard Oil: "Classic's vendors, unverified", fee null | Verified: Thaddeus Webb, Kithas, Nata Dawnstrider, 40s | sourced, item=20753 | fee 4000 |
| 15 | l.158, l.167 Lesser Mana Oil, Wizard Oil: Kania "unchecked" | Confirmed: **Kania, Enchanting Supplier, Cenarion Hold, Silithus 52.0 39.5**; neutral to Horde; no standing on either tooltip. 1g and 2g in Blizzard's table (Wowhead shows 90s / 1g 80s, a discounted reading) | sourced, items 20754/20755, npc 15419 tooltip | `where` updated |
| 16 | l.85 Cloak - Minor Agility fee 0; l.117 Bracer - Lesser Deflection fee 0 | Kulwia about 8s; Keena (Hammerfall) 27-30s. Both bind when picked up | sourced | fees set |
| 17 | l.134 Necklace - Healing Power: "120 Merchant's Favor (Beneris)" | Confirmed 120 Favor (currency 3402), **plus Friendly with his faction** (tooltip). Rod Truesilver confirmed. Reagents: Wowhead says 2 Large Radiant Shard, Blizzard's recipe table says 5 (README section 5 says 5 from the tooltip): the item-formula tooltip does not list them; left at 5 | sourced, item=249503 | `where` updated |
| 18 | Skill colours of 23 rows (green column of the oils, wands, Favor relics; Bracer - Inferior Stamina and Minor Deflect are learned at 1; Runed Arcanite Rod green 330) | per Wowhead's `colors` | sourced | in edits |
| 19 | Header: "Left out: Enchant Bracer - Agility ... the two disagree" | Settled: the 190 recipe is 1 Vision Dust, Runed Golden Rod (spell 1248497), formula 249488 a tradeable drop (35g on the house). The Nexus Crystal row in Blizzard's table is a different recipe of the same name | sourced | row added |
| 20 | Missing rows | Greater Mystic Wand (trainer 175, 30s) added. Boots - Greater Stamina, Bracer - Greater Intellect, Bracer - Greater Stamina are tradeable world drops: marked `auction` with their `pattern`, as tailoring.yaml does | sourced | in edits |

Known questions:
- **Enchant Boots - Minor Speed** (225, 50s, Runed Truesilver Rod; Small Radiant Shard, Aquamarine, Lesser Nether
  Essence): taught by **Hgarth and the other Expert trainers, and by Annora** (spell=13890 taught-by-npc: Annora,
  Hgarth, Kitta Firewind, Melanie Sable, Vanessa Sellers). **Sourced and measured**: he knows it while his Enchanting
  is capped at 225, so he cannot have learned it from Annora's Artisan tier (`ledger/inventory.json`, 27 recipes).
  Same for Enchant Gloves - Strength (225). The planner's rule "a trainer teaches recipes whose learn skill is below
  `teaches_to`" sends both to Annora: wrong by one point (`profpath.trainer_for`, `r.learn < teaches_to` should be `<=`
  for the 225 pair; code, not config).
- **Artisan**: **Annora (npc 11073, Uldaman) is the only trainer** of spell 13920, both factions, 5g (sourced). Level
  35 and "she appears only after the room is cleared" are wow-professions (guide, unchecked). Expert for Horde: Hgarth
  (Sun Rock Retreat 49.2 57.2) or Annora (sourced, spell 7413).
- **Annora only**: Boots - Agility (235), Gloves - Minor Haste (250, 65s), Enchanted Leather (250) checked page by
  page; her list holds every trainer recipe from 230 to 250 with the fees the yaml has (sourced, npc=11073).
- **Enchant Gloves - Minor Haste**: trainer, Annora, 65s, Runed Truesilver Rod, 1 Large Radiant Shard + 1 Wildvine:
  the yaml row is right (sourced).
- **Kania's full list, Qia's and Lorelae's lists**: the NPC pages' sell lists did not load. What is known is by item
  (above). Formula: Cloak - Greater Fire / Nature Resistance carry "Cenarion Circle - Friendly / Honored" on their
  tooltips; who sells them is unread.
- **Rods**: Copper (known with the skill), Silver 10s, Golden 25s, Truesilver 40s are trainer recipes with the yaml's
  reagents (sourced, spell list). Arcanite: row 12. No rod recipe changed.

## 2. Disenchanting

a. **Skill needed to disenchant**: **unknown** as a primary fact. Wowhead Forever item pages carry no "requires
   Enchanting (N)" line, and the UI source (Gethe/wow-ui-source, branch forever, build 1.60.1.71619) holds no
   error strings at all (they live in the client's data). wow-professions' Forever guide says "you can disenchant
   everything from Enchanting skill 1" (guide; the addon's Loot.lua line 280 already cites it and two more). It
   matters only above item level 60: under Classic's rule item level 61-65 needs 250 and 66-70 needs 275, and he is
   at 225. Check: see "only the owner".
b. **Malleable Essence of Nature (274030)**: tooltip "Acquired from disenchanting items from Hyjal Summit or Barrow
   Deeps." Wowhead lists 48 items that disenchant into it, **all epic, item level 65-70, from the bosses of the two
   raids** (zones 16597 and 16871); it came from 434 of 474 recorded disenchants (92%), one a time. It also buys 72
   patterns (6 each, with a Seal of Armorcrafting) and is a reagent in 97 recipes. Sourced, item=274030. 69g on house
   114 (Dec 24, measured).
c. **Tables.** New readings (Wowhead Forever `disenchanting` lists, count/outof):

| item | quality, type, item level | result |
|---|---|---|
| Big Black Mace 7945 | green weapon 46 | Greater Nether Essence 20/25, Dream Dust 5/25, Large Radiant Shard 3/37 |
| Runed Mithril Hammer 7946 | green weapon 49 | Greater Nether Essence 6/7, Dream Dust 1/7 |
| Thorium Rifle 15995 | green weapon 52 | Lesser Eternal Essence 3/5, Dream Dust 2/5 (4-5 each) |
| Huge Thorium Battleaxe 12775 | green weapon 56 | Greater Eternal Essence 14/17, Illusion Dust 3/17 |
| Runecloth Shoulders 13867 | green armor 61 | Illusion Dust 600/806 (2-6 each), Greater Eternal Essence 178/806 (2-4 each), Large Brilliant Shard 27/806 |
| Ghostweave Pants 14144 | green armor 58 | Illusion Dust 7/9, Greater Eternal Essence 2/9 |
| Devout Bracers 16697 | blue armor 57 | Large Brilliant Shard 73/73; Nexus Crystal 1/322 |
| Devout Belt 16696 | blue armor 58 | Large Brilliant Shard 144/144 |
| Devout Sandals 16691 | blue armor 59 | Large Brilliant Shard 86/86 |
| Devout Gloves 16692 | blue armor 59 | Large Brilliant Shard 16/16; Nexus Crystal 1/484 |
| Devout Robe 16690 | blue armor 63 | Large Brilliant Shard 6/6 |
| Dal'Rend's Sacred Charge 12940 | blue weapon 63 | Large Brilliant Shard 15/15 |
| Dreambough Wand, Lesser / Greater Eternal Wand, Volcanic Hammer, Imperial Plate Leggings and Chest, Mooncloth Robe (blue 61), Masterwork Stormhammer (blue 63), The Shatterer (blue 47) | | no disenchant data on Wowhead yet |

   With the 31 cloth items already in `research/tailoring-2026-12-14/data/forever_disenchant_observed.json`:
   - Forever's bands follow **item level** as Classic's did (46-50 Dream Dust 1-2 / Greater Nether; 51-55 Dream Dust
     2-5 / Lesser Eternal / Small Brilliant; 56-60 Illusion 1-2 / Greater Eternal / Large Brilliant; 61+ Illusion 2-6).
     Weapons give mostly essence (about 80%), as the addon assumes. Sourced.
   - **Where the repo is off**: the addon's green rows 51-55, 56-60 and 61-65 (`addon/WowGold/Loot.lua` lines 56-58)
     still use Classic's 75 / 20 / 5. Observed armor: 51-55 Dream Dust 73% x3.6, Lesser Eternal 24% x1.67, **Small
     Brilliant 3%** (n = 1,561 over 6 items); 56-60 Illusion 74% x1.55, Greater Eternal 23% x1.6, **Large Brilliant
     3%** (n = 342); 61-65 Illusion 74.4%, Greater Eternal 22.1%, **Large Brilliant 3.3%** (n = 806). So the addon
     overstates the shard chance (5% against 3%) on every green from 51 up and understates the essence a little.
     `config/income60.yaml` `green_56_60` already uses the observed odds: right. Its `blue_56_65` (one Large
     Brilliant Shard, 0.5% Nexus) is **confirmed for item level 57-63**: 340 of 340 gave a Large Brilliant Shard over
     six blues; a Nexus Crystal showed in 2 of 806 on the two pages that list it (about 0.25%, not 0.5%: small
     sample). Blues at 25, 45 and 50 match Classic (n = 154, 94, 32). Blues of item level 51-55 are unread.
   - Proposed Loot.lua rows (addon code: waits for his in-game test): `{ 55, 175, { DREAM, 0.73, 3.6 }, { LETERNAL,
     0.24, 1.65 }, { SBRIL, 0.03, 1 } }`, `{ 60, 200, { ILLUSION, 0.74, 1.55 }, { GETERNAL, 0.23, 1.6 }, { LBRIL,
     0.03, 1 } }`, `{ 65, 225, { ILLUSION, 0.74, 3.5 }, { GETERNAL, 0.22, 2.5 }, { LBRIL, 0.03, 1 } }` (the 61-65
     counts per roll are not on Wowhead as averages, only as ranges).

## 3. Enchant id 8489

**8489 = "Spell Power +5 and Armor +32" = Mystic Thick Armor Kit (item 252462).** Sourced: Wowhead Forever renders
Dreamweave Vest with `?ench=8489` as "Spell Power +5 and Armor +32", the kit's own tooltip text ("increase the Spell
Power value by 5 and armor value by 32 ... chest, legs, hands, or feet. Only usable on items level 25 and above";
use spell 1254767). Measured: he won 7 kits on Dec 19, 2026 UTC (`ledger/events/2026-12.jsonl`, item 252462, 3g 78s) and
8489 sits on **Dreamweave Vest, Dalewind Trousers and Dreamweave Gloves** (WowGold.lua, gear). **Not on his boots**:
those carry 911 = "Minor Speed Increase". Bracers 907 = Spirit +7, cloak 903 = +3 All Resistances. The mage's 8485 =
"Spell Power +4 and Armor +24". The README's guess (line 107) was right; boots were wrongly included in the question.

## 4. Enchanting 225-300 repriced (house 114, Dec 25 23:15 UTC prices, `wowgold profession`, data copy)

| plan | before | after the corrections |
|---|---|---|
| 225-300, no detour | 62g 73s (Gloves - Agility, Boots - Stamina, Gloves - Minor Haste, Shield - Greater Stamina) | **60g 62s**: Gloves - Agility to 266, **Bracer - Greater Stamina** 267-286 (formula 48s on the house), Shield - Greater Stamina to 300. Minor Haste is no longer on the route, so **one Uldaman visit** is enough |
| 225-300 with the oils (Silithus) | 42g 17s | **42g 17s**, unchanged: Gloves - Agility to 256, Lesser Mana Oil to 275, Wizard Oil to 300; Kania is now a checked fact. Both formulas are also on the house (1g 86s and 2g 59s on Dec 24), so the trip to Silithus can be skipped for about 1g 45s more |
| 225-250 | 7g 64s | 7g 64s (Artisan 5g + 33 Gloves - Agility) |

Memory's "225-300 = 43g" is the oil route and still holds (42g); "to 250: 9.6g" is now 7.6g because Vision Dust fell
to 8s 20c. What changed is not the total but the facts under it: the Moonglade detour for Superior Defense is gone
(not sold there), the wand crafts are gone from the "sells" table, and no second trip to Annora is needed.

**Enchants for a healing priest and his raid, 250-300** (rod from the spell tooltip, source from the pages; prices
house 114, Dec 24):

| enchant | skill | rod | formula source | grade |
|---|---|---|---|---|
| Necklace - Healing Power (+11 healing / +4) | 210 | Truesilver | Beneris, The Barrens: 120 Merchant's Favor and Friendly. **He can learn it now** | sourced |
| Gloves - Minor Haste | 250 | Truesilver | Annora, 65s | sourced |
| Lesser Mana Oil / Wizard Oil | 250 / 275 | Truesilver | Kania, Silithus, 1g / 2g, or the house | sourced |
| Bracer - Greater Intellect | 255 | Truesilver | world drop, 28g on the house | sourced |
| Bracer - Superior Spirit | 270 | Truesilver | world drop (358 sources), 1g on the house | sourced |
| Boots - Spirit | 275 | Truesilver | world drop (350 sources), 1g on the house | sourced |
| Boots - Speed | 280 | Truesilver | Formula: Enchant Boots - Speed, a vendor formula (Wowhead source = vendor); which vendor: unread | part |
| Chest - Major Intellect | 290 | Truesilver | Scarlet Enchanter (Eastern Plaguelands) 12/1391; 86g on the house | sourced |
| Bracer - Mana Regeneration (4 mana per 5 s) | 290 | **Arcanite** | Argent Dawn Honored, about 2g 85s | sourced |
| Bracer - Healing Power | 300 | Arcanite | Argent Dawn **Revered**, about 5g 70s | sourced |
| Chest - Greater Stats | 300 | Arcanite | Blackrock Spire trash; 359g on the house | sourced |
| Weapon - Healing Power | 300 | Arcanite | binds when picked up; trash of the two Forever raids (31 creatures, e.g. Frost Elemental 9/28184) | sourced |
| 2H Weapon - Mighty Healing Power | 300 | Arcanite | Beneris: 240 Favor and Honored | sourced |
| Bracer - Superior Intellect, Bracer - Greater Spellpower, Off-Hand - Wisdom | 300 | Arcanite | vendor formulas ("Honored with this faction" on 249538); vendor unread | part |
| Off-Hand - Excellent Spirit / Superior Intellect | 300 | Arcanite | quest rewards; which quests: unread | part |
| Gloves - Healing Power | 300 | Arcanite | Ahn'Qiraj bosses only (about 1.2% each): not obtainable until that raid opens | sourced |
| Brilliant Mana Oil / Wizard Oil | 300 | Arcanite | Zandalar Tribe Friendly / Honored on the tooltips; no seller listed yet | sourced (tooltip) |

Everything from 290 that matters needs the **Runed Arcanite Rod**: formula 2g 20s in Moonglade, Arcanite Rod 85g and
Golden Pearl 1g on the house, plus 10 Illusion Dust, 4 Greater Eternal Essence, 4 Small and 2 Large Brilliant Shards.

## 5. Other corrections to advice and docs
- `research/priest/README.md` l.107: 8489 confirmed as the kit (now sourced). L.164-165 "Artisan is Annora in Uldaman
  (5g)": confirmed and she is the only one.
- `research/priest/notes-2026-12-25-minmax/08-enchants-professions.md` l.114: Minor Haste confirmed (Annora, 65s).
- `addon/WowGold/Loot.lua` l.12, l.280: "Forever has no skill gate" rests on guides only: label it unchecked.
- `profpath.trainer_for`: 225 recipes belong to the Expert trainers too (Minor Speed, Gloves - Strength).
- The yaml names "Mote of Magic" what his client calls **"Dust to Motes"** (his known-recipe list, measured; Wowhead
  spell 1245320), and "Enchanted Thorium Bar" what Wowhead calls "Enchanted Thorium": the planner matches known
  recipes by name, so Dust to Motes is never seen as known. Not changed in the edits (tests compare names).

## Only the owner can check (each under a minute)
1. **Disenchant gate**: buy any green that requires level 56 or more (item level 61+) and cast Disenchant on it at
   225. If it works, Forever has no gate up to there; a red "requires Enchanting" error means Classic's gate stands
   (250 for 61-65).
2. At Hgarth (or any trainer window he opens): is **Enchant Gloves - Strength** offered at 225? (Confirms Expert
   trainers teach the 225 pair; Minor Speed he already has.)
3. Beneris in The Barrens: does **Formula: Enchant Necklace - Healing Power** show 120 Favor and is it buyable at
   his standing? Its recipe tooltip will also settle 2 or 5 Large Radiant Shards.
4. Next time he is at Cenarion Hold: Kania's whole list (a screenshot).
5. Desolace: his standing with the Gelkis and Magram (reputation pane), and how many Carved Centaur Totems he holds.

## Unread because of the wall
Disenchant lists of blues item level 51-55 and of more weapons; who drops the other bind-on-pickup wand formulas and
the Arcane Salvager blueprint; the vendors of Boots - Speed, Bracer - Greater Spellpower / Superior Intellect, Off-Hand - Wisdom and the
quests for the off-hand enchants; Kania's, Qia's and Lorelae's full sell lists; Zixil and the Alliance vendors.

## Proposed edits to `config/professions/enchanting.yaml`
See `enchanting-edits.md` (48 edits with line numbers, old -> new; the same as `raw-enchanting/edits.md` and
`edits.json`) and the whole file as `raw-enchanting/enchanting.proposed.yaml` (it loads; `wowgold profession` runs on
it: section 4). `tests/test_profpath.py` on a temp copy of the repo with the proposed file: 19 pass, **1 fails**: the
reagent check, on the two inserted rows only (Greater Mystic Wand, Enchant Bracer - Agility). Each has a second row of
the same name in Blizzard's table under the category SEASON OF DISCOVERY, and the test keeps the last row by name.
Either leave the two inserts out, or have the test skip `category == "SEASON OF DISCOVERY"` rows (the proposed
reagents match the Forever rows, recipe ids 8002 and 54414, and Wowhead).
