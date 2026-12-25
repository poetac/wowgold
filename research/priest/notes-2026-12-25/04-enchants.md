# 04 — Gear enchants and permanent item enhancements, WoW: Forever (priest, healer + shadow)

Written 2026-12-25. **Read this caveat first:** the shared WebFetch budget ran out early in this run (100/hour across
all agents). I got 9 pages through. Most Wowhead tooltip checks I planned did NOT happen. Every row says what it rests on.
Nothing here is filled in from Classic memory; where a Forever source was not read the cell says UNKNOWN or "not read".

Source keys used in the tables
- **BZ** = Blizzard's Forever recipe/item tables in our own data branch (`ds/static/recipes.jsonl`, `items.jsonl`,
  `client/items.jsonl`, build 1.60.1.70840). Grade A for reagents, item existence, binding, vendor price. It has NO effect text, rod or skill.
- **AH** = our own house-114 daily file, last day 2026-12-23 (`ds/daily/114/2026-12.csv`), minimum listing. Grade A (own data).
- **WH** = Wowhead Forever tooltip read this run (`nether.wowhead.com/forever/tooltip/...`). Grade A.
- **M-list** = Method "List of all Consumables and Enchants in WoW Forever", Tayder, 2026-11-02, written from the BETA
  (https://www.method.gg/wow-forever/list-of-all-consumables-and-enchants-in-wow-forever). Grade B, **unchecked** unless WH agrees.
- **M-shadow** = Method Shadow Priest enchants page, patch 1.60.1, updated 2026-12-04, self-described "work in progress, based on beta
  and datamining" (https://www.method.gg/wow-forever/class-guides/shadow-priest/enchants-and-consumables). Grade B, unchecked.
- **Wiki** = warcraft.wiki.gg "Forever enchanting formulas" (stored copy 2026-12-24): name, skill, new?, source type only. Grade B.
- **YAML** = our `config/professions/enchanting.yaml` (timesaver.gg skills/sources, Wowhead rods read 2026-12-14 by an earlier session). Grade B; rods grade A when not `tool_guess`.
- **SYNC** = his own addon file (`ds/sync/acct-*/WowGold.lua`): professions and known recipes. Grade A.

---

## 1. Confirmed facts

### 1a. Tooltips read this run (grade A, checked)
| Enchant | Spell id | Exact effect (Wowhead Forever) | Rod | Reagents (WH) | Note |
|---|---|---|---|---|---|
| Enchant Gloves - Minor Haste | 13948 | "Permanently enchant gloves to grant a +1% attack and casting speed bonus." | Runed Truesilver Rod | Large Radiant Shard, Wildvine (BZ: 1 + 1) | Confirms our note; it is attack AND cast speed. Copy dated 2026-11-25. |
| Enchant Weapon - Insight | 1248757 | "…enchant a Melee Weapon to have a chance to grant Insight": +100% Spirit for 10 s when you cast a spell | **Runed Silver Rod** | 10 Strange Dust, 4 Large Glimmering Shard, 4 Greater Astral Essence, 4 Pyrite, 4 Frilled Lichen (matches BZ) | Proc chance and internal cooldown NOT in the tooltip summary. Copy 2026-12-16. |
| Enchant Necklace - Healing Power | 1249058 | "…increase healing by up to 11 and spell damage by up to 4." | Runed Truesilver Rod | 3 Greater Nether Essence, **5** Large Radiant Shard, 4 Dream Dust, 4 Pyrite, 4 Rosecap (matches BZ) | `config/gear.yaml` says 2 Large Radiant Shard: stale, should be 5. Copy 2026-11-29. |
| Enchant Necklace - Spell Power | 1249057 | "…increase spell damage and healing by up to 6." | Runed Truesilver Rod | WH: 5 GNE, **2** LRS, 8 Dream Dust, **2** Cerulean Dye, **2** Magenta Dye | BZ table says 3 LRS, 4 + 4 dye: see Contradictions. |
| Enchant 2H Weapon - Greater Impact | 13937 | "+7 damage" to a two-handed melee weapon | Runed Truesilver Rod | Large Radiant Shard, Dream Dust | Not a priest enchant; proves the tooltip endpoint works. |

### 1b. Enchant scrolls exist in the client but are not traded (grade A, own data)
- The client item table holds **177 scroll-style items, ids 273458 to 273635**, one per enchant, named exactly like the enchant
  (e.g. 273525 "Enchant Bracer - Greater Spirit", 273571 "Enchant Weapon - Healing Power", 273632 "Enchant Necklace - Healing Power"),
  class Consumable/Item Enhancement, stack 20, plus **273455 "Template Vellum [DNT]"** (a developer placeholder).
- **None of those ids has ever appeared on any of our 7 houses (111, 113, 114, 116, 117, 120, 124) from Nov 6 to Dec 23**: 0 rows.
- So today he **cannot sell enchants on the auction house**. Enchants go through the trade window ("Enchants require an Enchanter to
  apply them through the trade window", M-list, Nov 2, B). timesaver.gg (Nov 1, updated Nov 20; a boosting site, grade C) found the same
  scroll ids and no vellum reagent, and no Blizzard reply in eight vellum forum threads. A Blizzard forum thread asks for vellums
  (https://us.forums.blizzard.com/en/wow/t/2375983, not read). The scroll items mean the system is built and could be switched on: worth a patch-watch line.
- What he CAN sell on the house: oils (Lesser/Brilliant Mana and Wizard Oil), wands, the new crafted staves/off-hands/relics, and formulas that do not bind.

### 1c. What he knows and has (grade A, SYNC, Dec 24-25)
- Enchanting **225 / 225 (cap is Expert)**. He has **not trained Artisan**: nothing above 225 is castable until he pays Annora in Uldaman (YAML: 5g, level 35).
- Rods crafted: Copper, Silver, Golden, **Truesilver**. No Arcanite Rod.
- Known enchants are few (he levelled on a narrow path): Chest Minor Intellect; Bracer Greater Spirit, Lesser Stamina, Minor Spirit, Minor Stamina,
  Minor Deflect, Inferior Stamina; Gloves Agility; Boots Minor Speed, Stamina, Lesser Agility, Minor Agility; 2H Lesser Spirit; Weapon Minor Beastslayer;
  Cloak Resistance, Minor Protection; Lesser Wizard Oil; wands.
- **He does NOT know** these trainer recipes that are at or under 225: Bracer Intellect (210), Chest Greater Intellect (185), Chest Lesser Stats (200),
  Chest Superior Stamina (220), Cloak Greater Defense (205), Shield Spirit (180), Bracer Spirit (165), Weapon Striking. Each costs a trainer fee (38s to 48s, YAML).

### 1d. Reagents and today's material cost, house 114, Dec 23 minimums (BZ + AH, grade A)
Effects in this table are from M-list (B, unchecked) unless marked WH. Skill and rod from YAML/Wiki (B) unless WH.

| Slot | Enchant | Recipe id (BZ) / spell id | Effect | Skill | Rod | Reagents | Mats cost | Formula |
|---|---|---|---|---|---|---|---|---|
| Bracer | Minor Healing Power (NEW) | 54402 / ? | UNKNOWN | 90 | Copper (guess) | 2 Lesser Magic Essence | 0.03g | drop (Wiki) |
| Bracer | Lesser Healing Power (NEW) | 54451 / ? | "+16 healing" (our gear.yaml, source not recorded; unchecked) | 205 | Truesilver (guess) | 2 Lesser Mystic Essence | 0.16g | Quest (Wiki); "Gorhak, Desolace; a quest reward on some sources" (YAML); "Exalted Magram or Honored Gelkis" (gear.yaml). Three stories: see Contradictions |
| Bracer | Greater Spirit | 7664 / 13846 | amount not read | 220 | Truesilver (YAML, WH by earlier session) | 1 Lesser Nether Essence, 1 Vision Dust | 0.58g | Formula 11204, drop, AH 0.35g. **He knows it and has it on.** |
| Bracer | Intellect | 7661 / 13822 | amount not read | 210 | Truesilver | 1 Lesser Nether Essence | 0.51g | trainer 44s |
| Bracer | Greater Intellect | 11373 / 20008 | not read | 255 | Truesilver (guess) | 2 Lesser Eternal Essence | 2.00g | Formula 16214, drop, **AH 25g** |
| Bracer | Superior Spirit | 11377 / 20009 | not read (name implies the top Spirit bracer) | not read | not read | 2 Lesser Eternal Essence, 7 Dream Dust | 3.78g | Formula 16218, AH 1.50g |
| Bracer | Mana Regeneration | 12719 / 23801 | 4 mana per 5 s (M-list) | 290 | Arcanite (YAML guess) | 16 Illusion Dust, 4 Greater Eternal Essence, 2 Essence of Water | 21.2g | Formula 19446, binds on pickup, vendor 2g 82s 50c (BZ); "Argent Dawn quartermasters (Honored)" (YAML, B) |
| Bracer | Healing Power | 12720 / 23802 | up to 24 healing and 8 damage (M-list) | 300 | not read | 2 Large Brilliant Shard, 20 Illusion Dust, 4 Greater Eternal Essence, 6 Living Essence | 58.5g | Formula 19447, binds on pickup, vendor 5g 65s (BZ); Argent Dawn, standing not read |
| Bracer | Greater Spellpower (NEW) | 51807 / 1220624 | +16 spell power (M-list) | 300 | not read | 3 Greater Eternal Essence, 9 Illusion Dust, 12 Essence of Undeath, 2 Purple Lotus | 13.0g | vendor (Wiki); which vendor not read |
| Bracer | Superior Intellect (NEW) | 54448 / 1248661 | +9 Intellect (M-list) | 300 | not read | 10 Greater Eternal Essence | 29.5g | vendor (Wiki) |
| Bracer | Spell Power (NEW) | 51762 / ? | UNKNOWN | **320** (Wiki) | ? | 2 LBS, 20 Illusion Dust, 4 GEE, 2 each Essence of Water/Fire/Air | 26.8g | "?" (Wiki). Skill 320 is above the 300 cap: not available yet, or needs a skill bonus. UNKNOWN |
| Chest | Greater Intellect | 7523 / 13663? | UNKNOWN in Forever (the Classic "Mana" chest line is named "Intellect" in Forever's table; do not assume the Classic number) | 185 | Golden | 1 Lesser Mystic Essence | 0.08g | trainer 38s |
| Chest | Lesser Stats | 7532 / 13700 | not read | 200 | Golden | 1 Greater Mystic Essence, 1 Vision Dust, 1 Large Glowing Shard | 0.55g | trainer 40s |
| Chest | Superior Intellect | 7673 / 13917? | UNKNOWN in Forever | 230 | Truesilver | 1 Greater Nether Essence | 1.67g | trainer 54s (Annora) |
| Chest | Stats | 7681 / 13941 | not read | 245 | Truesilver | 1 Large Radiant Shard, 1 Dream Dust, 1 Greater Nether Essence | 2.87g | trainer 62s (Annora) |
| Chest | Major Intellect | 11384 / 20028 | +10 Intellect (M-list) | not read | not read | 3 Greater Eternal Essence, 1 Small Brilliant Shard | 9.5g | Formula 16242, **AH 80g** |
| Chest | Greater Stats | 11395 / 20025 | +4 all stats (M-list) | not read | not read | 4 LBS, 15 Illusion Dust, 10 GEE | 39.7g | Formula 16253, **AH 390g** |
| Chest | Absorption (NEW) | 54428 / 1249071 | 25% chance to absorb 50 damage (M-list) | 220 | not read | 10 Dream Dust, 4 Greater Nether Essence, 2 Large Radiant Shard | 11.1g | vendor (Wiki) |
| Cloak | Resistance | 7658 / 13794 | not read | 205 | Truesilver | 1 Lesser Nether Essence | 0.51g | **known** |
| Cloak | Greater Defense | 7657 / 13746 | not read (armor; owner says it works) | 205 | Truesilver | 1 Vision Dust | 0.07g | trainer 42s; not known |
| Cloak | Superior Defense | 11383 / 20015 | +70 armor (M-list) | 285 | Truesilver (guess) | 8 Illusion Dust | 1.62g | Formula 16224, vendor 2g (Lorelae Wintersong, Moonglade, YAML B); AH 26.8g |
| Cloak | Greater Resistance | 11375 / 20014 | +5 all resistances (M-list) | not read | not read | 1 Lesser Eternal Essence + Heart of Fire, Core of Earth, Globe of Water, Breath of Wind, Ichor of Undeath | 1.96g | Formula 16216, AH 11.9g |
| Cloak | Subtlety | 13130 / 25084 | -2% threat (M-list) | 300 | not read | 4 Nexus Crystal, 6 LBS, 2 Black Diamond | ~167g | Formula 20735 / 33150 (vendor 9g, binds on pickup; which faction not read) |
| Gloves | Minor Haste | 7685 / 13948 | **+1% attack and casting speed (WH)** | 250 | **Truesilver (WH)** | 1 Large Radiant Shard, 1 Wildvine | 0.95g | trainer 65s (Annora) |
| Gloves | Healing Power | 13125 / 25079 | up to 35 healing and 12 damage (M-list) | 300 | not read | 3 Nexus Crystal, 8 LBS, 1 Righteous Orb | ~134g | Formula 20730, rare, binds on pickup, no vendor price (BZ): a drop or reward, source not read |
| Gloves | Shadow Power | 13122 / 25073 | up to 20 shadow damage (M-list) | 300 | not read | 3 Nexus Crystal, 10 LBS, 6 Essence of Undeath | ~136g | Formula 20727, rare, binds on pickup |
| Gloves | Holy Power (NEW) | 51696 / 1213622 | up to 20 Holy **damage** (M-list): not healing | 300 | not read | 2 Nexus Crystal, 5 LBS, 5 Stratholme Holy Water, 2 Frayed Abomination Stitching | ~87g + | vendor (Wiki) |
| Boots | Lesser Spirit | 7524 / 13687 | not read | 190 | Golden | 2 Lesser Mystic Essence | 0.16g | Formula 11167, drop, AH 0.30g |
| Boots | Minor Speed | 7669 / 13890 | "slight movement speed" (M-list) | 225 | Truesilver | 1 Small Radiant Shard, 1 Aquamarine, 1 Lesser Nether Essence | 1.37g | **known and on** |
| Boots | Spirit | 11379 / 20024 | +5 Spirit (M-list) | not read | not read | 2 GEE, 1 Lesser Eternal Essence | 6.9g | Formula 16220, AH 0.81g |
| Boots | Speed (NEW) | 59890 / 1328948 | UNKNOWN (M-shadow lists it as best boots; no effect given) | not read | not read | 2 Large Radiant Shard, 8 Dream Dust, 2 Greater Nether Essence, 1 Blue Sapphire | 13.9g | not read |
| Weapon 1H | Insight (NEW) | 54406 / 1248757 | **chance on spell cast: +100% Spirit for 10 s (WH)** | 140 | **Silver (WH)** | see 1a | **5.1g** | vendor, 45 Merchant's Favor (YAML/gear.yaml, B) |
| Weapon 1H | Revelation (NEW) | 54408 / 1248805 | after a spell fails to crit, chance for +100% crit on the next non-periodic spell (M-list wording; unchecked) | 140 | not read | 8 Soul Dust, 6 Large Glimmering Shard, 2 Greater Astral Essence, 4 Cerulean Dye, 4 Sulfuric Acid | 8.1g | vendor (Wiki) |
| Weapon 1H | Healing Power | 12301 / 22750 | up to 55 healing and 19 damage (M-list) | 300 | not read | 4 LBS, 8 GEE, 6 Living Essence, 6 Essence of Water, 1 Righteous Orb | 90.4g | Formula 18260, rare, does not bind, drop (source not read) |
| Weapon 1H | Spell Power | 12300 / 22749 | up to 30 spell damage (M-list) | 300 | not read | 4 LBS, 12 GEE, 4 each Essence of Fire/Water/Air, 2 Golden Pearl | 59.4g | Formula 18259, rare, drop |
| Weapon 1H | Mighty Spirit | 12721 / 23803 | +22 Spirit (M-list) | 300 | not read | 10 LBS, 8 GEE, 15 Illusion Dust | 44.6g | Formula 19448, binds on pickup |
| Weapon 1H | Mighty Intellect | 12722 / 23804 | +22 Intellect (M-list) | 300 | not read | 15 LBS, 12 GEE, 20 Illusion Dust | 66.5g | Formula 19449, binds on pickup |
| Weapon 1H | Grand Sorcerer (NEW) | 52727 / ? | UNKNOWN | 280 (Wiki) | ? | 6 LBS, 3 Righteous Orb, 2 Nexus Crystal, 1 Blood of Heroes | 95g + | "?" |
| 2H / staff | Lesser Intellect | 4369 / 7793 | "+5" per our notes; not re-read this run | 100 | Copper | 4 Lesser Magic Essence | 0.07g | Formula 6349, vendor 5s, AH 0.10g |
| 2H / staff | Lesser Spirit | 7357 / 13380 | not read | 110 | Copper | 1 Lesser Astral Essence, 3 Strange Dust | 0.13g | **known** |
| 2H / staff | Major Spirit | 11397 / 20035 | +9 Spirit (M-list) | not read | not read | 12 GEE, 2 LBS | 39g | Formula 16255, AH 0.90g |
| 2H / staff | Major Intellect | 11391 / 20036 | +9 Intellect (M-list) | not read | not read | 12 GEE, 2 LBS | 39g | Formula 16249, AH 15g |
| 2H / staff | Mighty Healing Power (NEW) | 54442 / 1248636 | up to 100 healing and 34 damage (M-list) | 300 | not read | 4 Fel Crystal, 6 GEE, 4 Azerothium Bar, 4 Stranglevine, 4 Nexus Crystal, 4 Torbernite | **~256g** | vendor (Wiki) |
| 2H / staff | Mighty Spell Power (NEW) | 54441 / 1248607 | up to 55 damage and healing (M-list) | 300 | not read | 4 Fel Crystal, 6 GEE, 4 Essence of Earth, 4 Essence of Undeath, 4 Nexus Crystal, 2 Torbernite | **~257g** | vendor (Wiki) |
| 2H / staff | Spellblasting (NEW) | 51804 / 1219580 | "+65 Spell Power" (M-list) | 300 | not read | 3 Nexus Crystal, 24 Illusion Dust, 1 Blood of Heroes, 6 Purple Lotus | ~122g + Blood of Heroes | vendor (Wiki) |
| 2H / staff | Grand Arcanist / Grand Inquisitor (NEW) | 52726, 52730 | UNKNOWN | 280 (Wiki) | ? | 10 LBS, 4 or 6 Righteous Orb, 4 Nexus Crystal, 1 Blood of Heroes | ~183-187g + | "?" |
| Off-hand (held) | Wisdom (NEW) | 51803 / 1219579 | +6 Intellect and +5 Spirit (M-list) | 300 | not read | 6 LBS, 18 Illusion Dust, 1 Essence of Air, 1 Essence of Water | 17.8g | vendor (Wiki) |
| Off-hand (held) | Excellent Spirit (NEW) | 51802 / 1219578 | +12 Spirit (M-list) | 300 | not read | 2 Nexus Crystal, 18 Illusion Dust, 2 Essence of Water | 87.8g | "?" (Wiki) |
| Off-hand (held) | Superior Intellect (NEW) | 51801 / 1219577 | +9 Intellect (M-list) | 300 | not read | 2 Nexus Crystal, 18 Illusion Dust, 2 Essence of Air | 82.1g | "?" (Wiki) |
| Shield only | Spirit / Greater Spirit / Superior Spirit | 7521, 7671, 11381 / 13659, 13905, 20016 | Superior = +9 Spirit (M-list); others not read | 180 / 230 / not read | Golden / Truesilver / ? | see BZ | 0.15g / 1.27g / 6.7g | trainer / trainer / Formula 16222 AH 25g. Priests cannot use shields: listed only so nobody tries them on his off-hand. |
| Neck | Healing Power (NEW) | 54420 / 1249058 | **+11 healing, +4 spell damage (WH)** | 210 | **Truesilver (WH)** | see 1a | **11.1g** | vendor: "Friendly with Durotar Supply and Logistics" (gear.yaml) or "120 Merchant's Favor, Beneris, The Barrens" (YAML). Both B; probably the same vendor described two ways |
| Neck | Spell Power (NEW) | 54419 / 1249057 | **+6 spell damage and healing (WH)** | 210 | **Truesilver (WH)** | see 1a | 17.6g on BZ counts; about 13.5g on WH counts | vendor (Wiki) |
| Ring | none | | No ring enchant is in Forever's recipe table. The "Formula: Enchant Ring - ..." items in the item table are item level 72+ leftovers with no recipe. | | | | | |

Abbreviations: LBS Large Brilliant Shard (1.80g), GEE Greater Eternal Essence (2.95g), LRS Large Radiant Shard (0.95g), GNE Greater Nether Essence (1.67g).
Other Dec 23 minimums: Nexus Crystal 39.0g, Fel Crystal 18.7g, Living Essence 6.5g, Essence of Water 3.07g, Illusion Dust 0.20g, Dream Dust 0.25g,
Vision Dust 0.07g, Lesser Nether Essence 0.51g, Lesser Eternal Essence 1.00g, Cerulean Dye 1.00g, Torbernite 1.50g, Blue Sapphire 6.67g.
**Runed Arcanite Rod** (recipe 11385, item 16207): Arcanite Rod 82.4g + 1 Golden Pearl + 10 Illusion Dust + 4 GEE + 4 Small Brilliant Shard + 2 LBS = **about 103g**; skill 290 (YAML).

### 1e. Non-enchanting permanent enhancements that exist in Forever's item table (BZ, grade A for existence only)
| Item | Id | What we know | AH 114, Dec 23 | Status |
|---|---|---|---|---|
| Mystic Medium Armor Kit | 252436 | Leatherworking kit; requires level 15 | 0.10g | effect amount UNKNOWN (tooltip fetch failed) |
| Mystic Heavy Armor Kit | 252452 | requires level 30 | 0.08g | effect UNKNOWN |
| **Mystic Thick Armor Kit** | 252462 | requires level 40; made from 1 Thick Armor Kit, 2 Vision Dust, 2 Mana Potion (our universe.yaml) | **0.59g**, 544 listed | effect UNKNOWN |
| **Mystic Rugged Armor Kit** | 252487 | requires level 50; "+Spell Power and Armor", usable on Head, Legs, Hands, Boots (M-list, B); Fel Hide, Pristine Scale, 2 Major Mana Potion | **7.5g**, 133 listed | amount UNKNOWN |
| Arcanum of Focus | 18330 | item exists; M-shadow lists it for head and legs. Libram of Focus (18333) AH 8.5g | not on AH (quest reward item) | effect in Forever not read |
| Arcanum of Rapidity / Protection | 18329 / 18331 | exist; Libram of Rapidity (18332) AH 1.5g min, 11g median | | effect not read |
| Lesser Arcanum of Rumination / Constitution / Tenacity / Resilience / Voracity | 11622, 11642-11649 | exist; Libram of Rumination (11732) AH under 1s to 2s | | effect not read |
| Zandalar Signet of Serenity / Mojo / Might | 20078 / 20076 / 20077 | exist | not on AH | effect and whether Zul'Gurub is open: not read |
| Prophetic Aura (priest), other ZG class enchants | 19789 (19782-19790) | exist, require level 60, bind on pickup | | effect not read |
| Chromatic Mantle of the Dawn; Flame/Frost/Arcane/Nature/Shadow Mantle | 18182; 18169-18173 | exist; M-shadow lists Chromatic for shoulders | | resistance enchants; effect not read |
| Power / Resilience / Might / Fortitude of the Scourge | 23545, 23547-23549 | exist, require 60 | | Naxxramas-era; not read |
| Insignia of the Dawn / of the Crusade | 22523 / 22524 | Argent Dawn turn-in tokens, not enchants | | |
| Savage Guard / Ice Guard / Shadow Guard | 22635 / 22636 / 22638 | exist, require 55 | | not read |
| Spellthreads, inscriptions | | No spellthread or shoulder inscription item exists in the client item table | | absent in Forever |

---

## 2. Guide claims, unchecked (grade B)

### 2a. Method Shadow Priest, patch 1.60.1, updated Dec 4 ("work in progress, beta and datamining")
| Slot | Pick | Id | Alternative |
|---|---|---|---|
| 2H weapon | Enchant 2H Weapon - Mighty Spell Power | spell 1248607 | none |
| 1H weapon | Enchant Weapon - Revelation | spell 1248805 | none |
| Head | Arcanum of Focus | item 18330 | none |
| Shoulders | Chromatic Mantle of the Dawn | item 18182 | none |
| Back | Enchant Cloak - Greater Resistance | spell 20014 | Enchant Cloak - Subtlety (25084) |
| Chest | Mystic Rugged Armor Kit | item 252487 | Enchant Chest - Greater Stats (20025) |
| Wrists | Enchant Bracer - Greater Spellpower | spell 1220624 | none |
| Gloves | Mystic Rugged Armor Kit | item 252487 | none |
| Legs | Arcanum of Focus | item 18330 | Mystic Rugged Armor Kit |
| Feet | Enchant Boots - Speed | spell 1328948 | Mystic Rugged Armor Kit |
| Neck | Enchant Necklace - Spell Power | spell 1249057 | none |
| Oil | Wizard Oil | item 20750 | |
Off-hand and rings: not listed. Note it picks the kit over Shadow Power for gloves, and Revelation (a 140-skill enchant) over Spell Power +30 for one-handers.

### 2b. Method Holy Priest enchants page
https://www.method.gg/wow-forever/class-guides/holy-priest/enchants-and-consumables **could not be read** (client error, then the budget).
Also not read: Icy Veins Forever holy/discipline priest pages, conquestcapped holy/shadow enchant pages, Blizzard Watch "Every new enchant" (Sep 21; the fetch
returned no rows), wow-professions Forever enchanting guide, Wowhead's Forever enchanting guide.

### 2c. New in Forever (Wiki list, B; names only)
Enchants a priest could care about: Bracer Minor Healing Power (90, drop), Bracer Lesser Healing Power (205, quest), Weapon Insight / Recovery / Revelation
(140, vendor), Necklace Healing Power / Spell Power / Agility / Strength / Deflection (210, vendor), Chest Absorption (220, vendor), 2H Grand Arcanist /
Grand Inquisitor and 1H Grand Sorcerer / Grand Crusader (280, source "?"), Boots Speed (not in the Wiki list I read, but in BZ recipe 59890 and M-shadow),
Bracer Greater Spellpower / Superior Intellect / Superior Deflection (300, vendor), 2H Mighty Healing Power / Mighty Spell Power / Spellblasting (300, vendor),
Off-Hand Wisdom (300, vendor), Off-Hand Excellent Spirit / Superior Intellect (300, "?"), Gloves Holy / Arcane / Natural Power (300, vendor),
Chest Living Stats, Bracer Spell Power, Enchanted Prayer Tome (all **320**).
Crafted items for a priest: Novice's Practice Wand (1), Twisted Nether Wand (185), Dreambough Wand (215), Lesser Eternal Wand (245), Greater Eternal Wand (275),
Brilliant Wand (275, vendor); Glimmering Staff, Soulstaff (140); Radiant Staff, Dreamstaff (220); Orb of Mystic Insight, Orb of Souls (140, off-hands);
Truesilver Conduit, Twisting Essence Jar (220, off-hands); Enchanted Prayer Tome (320). Camp items: Enchanted Lute, Arcane Salvager, Arcane Forge.
Warcraft Tavern (Sep 15, modified Oct 5): about 40 new enchanting items, tied to the Azeroth Commerce Authority / Durotar Supply and Logistics and Merchant's Favor;
a certification item gives a title at 300.

---

## 3. Contradictions
| Topic | Version A | Version B | Better supported |
|---|---|---|---|
| Necklace Healing Power reagents | `config/gear.yaml`: 2 Large Radiant Shard | BZ table and WH tooltip: **5** | 5. Fix gear.yaml. |
| Necklace Spell Power reagents | WH tooltip: 2 LRS, 2 Cerulean, 2 Magenta | BZ recipe table: 3 LRS, 4 Cerulean, 4 Magenta | Open. The WH copy has no date; one of them is a pre- or post-hotfix value. Read the in-game recipe. |
| Bracer Lesser Healing Power formula | Wiki: quest | YAML: vendor Gorhak (Desolace) or quest; gear.yaml: Magram Exalted / Gelkis Honored | Open. Likely one thing (a centaur-reputation reward in Desolace) described three ways. |
| Necklace Healing Power formula | gear.yaml: Friendly with Durotar Supply and Logistics | YAML: 120 Merchant's Favor, Beneris (Barrens) | Open; check the vendor in game. |
| Arcane Salvager | Wiki: drop, 140 | YAML: trainer, 140 | Open; not a gear enchant. |
| "Enchant Bracer - Agility" | BZ recipe 54414: 1 Vision Dust (skill 190, Wiki "Forever") | BZ recipe 51763: 2 Nexus Crystal + ... (skill 320) | Both exist: two different enchants share one name. Formula 249488 sells for about 40g. Not a priest item. |
| Best shadow 2H | M-shadow picks Mighty Spell Power ("+55 damage and healing", M-list) | M-list's own table gives Spellblasting "+65 Spell Power", fewer Nexus Crystals | Unresolved: either Spellblasting has a drawback not in the list, or the guide is stale. Read both tooltips (spells 1248607, 1219580). |
| Chest pick | M-shadow: Mystic Rugged Armor Kit on **chest** | M-list: kits go on Head, Legs, Hands, Boots | Unresolved; the kit's tooltip settles it (item 252487). |
| "Gloves Minor Haste is +1% cast speed" (BRIEF) | | WH: +1% **attack and casting** speed | Same, and confirmed. |
| "Bracer Greater Spirit needs Runed Truesilver Rod" (BRIEF) | | YAML lists Truesilver from an earlier Wowhead read; he owns the rod and the enchant is on his bracers | Consistent; not re-read this run. |
| "2H Lesser Intellect is +5" (BRIEF) | | | Not re-read this run (fetch refused). Still a held claim. |

---

## 4. Unknown in Forever (not found or not read; do not fill from Classic)
- Exact effect amounts for: every "Intellect" chest enchant below Major (Forever renamed the old chest "Mana" line; unknown whether it gives mana or Intellect and how much),
  Chest Lesser Stats / Stats, Bracer Intellect / Greater Intellect / Greater Spirit / Superior Spirit, Boots Lesser Spirit, Cloak Greater Defense, Boots Speed,
  Mystic Thick and Mystic Rugged Armor Kit, Arcanum of Focus, Zandalar Signet of Serenity, Prophetic Aura, the "Grand" weapon enchants.
- Skill required for the old 265-300 formulas (Bracer Superior Spirit, Boots Spirit, Chest Major Intellect, Chest Greater Stats, 2H Major Spirit/Intellect, Shield Superior Spirit):
  the Wiki table has them but I only extracted its NEW rows before the budget ran out.
- Which rod each 290-300 enchant needs (only Bracer Mana Regeneration has a guess: Arcanite).
- The vendor, currency and standing for each new 300 "vendor" formula (Azeroth Commerce Authority / Durotar Supply and Logistics / Argent Dawn / other).
- Whether held off-hands (his Opulent Scepter) accept any enchant below the three "Enchant Off-Hand" formulas at 300. Forever has a separate Off-Hand family, which suggests shield enchants still do not apply to held items. Test in game.
- Whether Zul'Gurub (head/leg/shoulder enchants) and the Argent Dawn shoulder mantles are obtainable now (raids opened Dec 9; which raids was not read here).
- Whether the armor kits can go on an item that already has an enchant (they share the one enchant slot per item in every source I could read; M-shadow treats kit and enchant as alternatives).
- Insight's proc chance and cooldown; Revelation's exact wording.
- Whether enchant scrolls / vellums will be switched on (items exist in the client; no Blizzard statement found).

---

## 5. Recommendations (math on what is checked; unchecked inputs are marked)

Stat weights used: `/mnt/project-files/analysis/priest-stat-weights.py`, 300 s fight. Throughput-limited (A): Heal 1, Spirit 0.25, Int 0.07, mp5 0.
Mana-limited (B): Heal 1, Spirit 2.02, Int 1.62, mp5 5.66. Shadow: spell damage is the only thing scored (no shadow weights file exists).

### 5a. Now, level 52, Enchanting 225, Runed Truesilver Rod, under 1g
| Slot (item) | Healer | Shadow | Cost | Can he do it today? |
|---|---|---|---|---|
| Bracer (Devout Bracers) | Keep Greater Spirit | same | 0 | Done. Lesser Healing Power (+16 healing unchecked, 16s mats) only beats it in short fights, and he lacks the formula. |
| Boots (Abjurer's) | Keep Minor Speed | same | 0 | Done. Best leveling value in the game for a quester. |
| Head, Legs, Gloves | **Mystic Thick Armor Kit** (item 252462) | same | **59s each** on the house (544 listed) | Yes, no Enchanting needed. **Read the tooltip at the house before buying**: amount of spell power and allowed slots are unverified. One kit serves both specs. |
| Chest (Dreamweave Vest) | Lesser Stats (200) or Greater Intellect (185) | same | 40s fee + 55s mats, or 38s fee + 8s mats | **Not known.** Needs a trainer visit (Hgarth, Sun Rock Retreat, or Annora). Effect unverified: read the trainer's tooltip first; buy whichever shows more Intellect/Spirit per silver. |
| Cloak | nothing worth silver | | | Greater Defense (armor) is 42s to learn + 7s; survivability only. His known Cloak Resistance costs 51s; skip. |
| Weapon (Charstone Dirk) | **Insight** | Revelation | 5.1g / 8.1g mats + formula (Merchant's Favor) | Skill and rod are fine (140, Silver rod). **Lacks the formula and the gold.** First real purchase once he has 5g and the favor. |
| Off-hand (Opulent Scepter) | none | | | No held-off-hand enchant exists below 300. |
| Neck (Glowing Eye of Mordresh) | Necklace Healing Power, +11 heal / +4 dmg | Necklace Spell Power, +6 | 11.1g / 13.5-17.6g | Skill 210 and Truesilver rod are fine. **Lacks formula and gold.** Poor value per gold while leveling; do it on a level-60 neck. |
| Rings, trinkets, wand | none exist | | | |

Things he can self-cast right now from recipes he already knows: Bracer Greater Spirit, Boots Minor Speed, Cloak Resistance, Boots Stamina, Gloves Agility,
2H Lesser Spirit, Chest Minor Intellect. Only the first two are worth having, and both are already on.

### 5b. What each skill step opens (after Artisan: Annora, inside Uldaman, 5g, which he has not paid)
| Skill | Opens (priest-relevant) | Source | Needs he lacks |
|---|---|---|---|
| 230 | Chest Superior Intellect; Shield Greater Spirit (no use) | trainer 54s | Artisan rank |
| 245 | Chest Stats (2.9g mats) | trainer 62s | Artisan |
| **250** | **Gloves Minor Haste** (+1% cast speed, 0.95g mats, Truesilver rod), Lesser Mana Oil (0.33g each; he can sell these), Enchanted Leather / Thorium | trainer 65s; oil trainer | Artisan |
| 255 | Bracer Greater Intellect | drop formula, AH 25g: skip | Artisan |
| 265 | Shield Greater Stamina only; nothing for him | | |
| 275 | Wizard Oil (0.81g each, +24 spell damage/healing per BRIEF), Greater Eternal Wand (sells 7g), Chest Major Stamina | trainer; vendor | Artisan |
| 280 | Grand Sorcerer / Arcanist / Inquisitor | source "?" | Blood of Heroes, Nexus Crystals |
| 285 | Cloak Superior Defense | vendor 2g, Moonglade | |
| 290 | Bracer Mana Regeneration (4 mp5), Runed Arcanite Rod | Argent Dawn vendor; trainer | **Arcanite Rod (about 103g)**, Argent Dawn standing |
| 300 | Bracer Healing Power, Weapon Healing Power / Spell Power / Mighty Spirit, Gloves Healing / Shadow Power, Off-Hand Wisdom / Excellent Spirit, Bracer Greater Spellpower, 2H Mighty Healing / Spell Power, Spellblasting, Brilliant oils | vendors, reputation, drops | Arcanite Rod probably; each formula; Nexus Crystals at 39g |
| not read | Bracer Superior Spirit, Boots Spirit, Chest Major Intellect, Chest Greater Stats, 2H Major Spirit | drop formulas on the house | skill number not read |

### 5c. Level 60 raid, healer (effects B/unchecked unless marked)
| Slot | Best | Best value | Why |
|---|---|---|---|
| Weapon 1H | Healing Power, +55 (90g) | **Insight (5g, WH-confirmed effect)** until proc data says otherwise | Insight doubles Spirit for 10 s: with Spiritual Guidance (+25% of Spirit as healing) and Meditation that is healing and regen at once. Uptime unknown: test. |
| Staff | Mighty Healing Power, +100 (256g) | 2H Major Spirit +9 (39g mats, formula 0.9g) | 256g for +100 healing is 2.6g per point; the 1H enchant is 1.6g per point. |
| Off-hand | Excellent Spirit +12 (88g) | **Wisdom +6 Int +5 Spi (17.8g)** | Mana-limited score: Wisdom 19.8, Excellent Spirit 24.2; five times the price for 22% more. |
| Bracer | Healing Power +24 (58g) | **Superior Spirit (3.8g mats, formula 1.5g)** or Mana Regeneration 4 mp5 (21g, score 22.6 mana-limited) | If Superior Spirit is +9 (name pattern, unverified) it scores 18 mana-limited for 3.8g. |
| Gloves | Healing Power +35 (134g) | **Minor Haste (0.95g)** or Mystic Rugged Armor Kit (7.5g) | 134g is the worst price per point on the list. |
| Chest | Greater Stats +4 (40g; formula 390g) | Major Intellect +10 Int (9.5g; formula 80g): pay another enchanter | Mana-limited: Greater Stats 14.6 vs Major Intellect 16.2. Buy the cast, not the formula. |
| Head / Legs | UNKNOWN: Mystic Rugged Armor Kit (7.5g) vs Arcanum of Focus (Libram 8.5g + quest) vs Prophetic Aura (ZG) | Mystic Rugged Armor Kit | Needs the three tooltips. |
| Shoulders | Zandalar Signet of Serenity if ZG is open (unverified) | none | |
| Cloak | no healing enchant found | Greater Resistance (2g) or nothing | Subtlety (-2% threat, 167g) is not needed by a healer. |
| Boots | Speed (NEW, 13.9g, effect unknown) | keep Minor Speed (1.4g) or Spirit +5 (6.9g) | |
| Neck | Healing Power +11 / +4 (11.1g, WH) | same | He can cast it himself at 210 with the formula. |

### 5d. Level 60 raid, shadow
| Slot | Best (M-shadow / M-list, unchecked) | Value pick |
|---|---|---|
| Weapon 1H | Revelation (8.1g) per Method; Spell Power +30 (59g) is the plain alternative | Revelation |
| Staff | Mighty Spell Power +55 (257g) or Spellblasting +65 (122g + Blood of Heroes): unresolved | neither until tooltips are read |
| Off-hand | Superior Intellect +9 (82g) or Wisdom (17.8g) | Wisdom, shared with the healing set |
| Bracer | Greater Spellpower +16 (13g) | same |
| Gloves | Mystic Rugged Armor Kit (7.5g) per Method; Shadow Power +20 (136g) | kit |
| Chest | Mystic Rugged Armor Kit or Greater Stats | kit if it is allowed on chest |
| Head / Legs | Arcanum of Focus; kit as alternative | kit |
| Shoulders | Chromatic Mantle of the Dawn (resistance only) | none |
| Cloak | Greater Resistance (2g); Subtlety (167g) if threat is a problem | Greater Resistance |
| Boots | Speed (13.9g) | Minor Speed |
| Neck | Spell Power +6 (WH) | same |
Since he plans two healing specs at 60, only the leveling column of the shadow list matters much.

---

## 6. Tricks and min-max details
- **One Mystic kit serves both specs** (spell power, per M-list) and needs no profession: at 59s the Thick kit is the cheapest caster "enchant" for head, legs and gloves at 40-49; the Rugged kit (level 50, 7.5g) is 13 times the price, so stay on Thick until 60 unless the tooltip shows a big jump.
- **Buy the cast, not the formula**: Greater Stats' formula is 390g and Major Intellect's is 80g on our house; the mats are 40g and 9.5g. Tip another enchanter.
- **Cheap formulas worth owning for his own gear and tips** (AH minimums, Dec 23): Boots Spirit 0.81g, 2H Major Spirit 0.90g, Bracer Superior Spirit 1.50g, Bracer Greater Spirit 0.35g (has), Boots Lesser Spirit 0.30g.
- **Sellable Enchanting output** (the only way to earn from it on the house today): Lesser Mana Oil at 250 (0.33g mats), Wizard Oil at 275 (0.81g mats), Greater Eternal Wand at 275 (sells about 7g; mats 2 GEE + 1 Illusion Dust + Star Wood is about 6.1g, thin), Lesser Eternal Wand (1.5g min, mats about 1.3g).
- Insight needs only a **Runed Silver Rod** and skill 140, so any low enchanter with the formula can cast it: easy to find someone if he does not want to spend Merchant's Favor.
- Minor Haste is both attack and cast speed, 0.95g: good on any gloves that will not get a kit. A kit and an enchant on the same gloves is unverified (assume one or the other).
- Nexus Crystal is 39g: every 300-level "Power" glove, off-hand Spirit/Intellect and Mighty weapon enchant is priced by it. Those prices fall as raids are farmed; none is urgent.

## 7. In-game tests for Andrew
1. At the auction house, hover **Mystic Thick Armor Kit** and **Mystic Rugged Armor Kit**: write down the exact Use text (amount, slots, level limits).
2. Apply a Mystic Thick kit to gloves that have no enchant, then try an enchant on top (or the reverse on the bracers is not possible; use any spare item): does one replace the other?
3. At any enchanting trainer, read the tooltips for Chest - Greater Intellect, Chest - Lesser Stats, Bracer - Intellect, Cloak - Greater Defense (trainers show the effect before you pay).
4. Open the Enchanting window on Bracer - Greater Spirit and Boots - Minor Speed: confirm rod and effect lines (the +Spirit amount is still unrecorded).
5. Try any known enchant on the Opulent Scepter (the cast fails without using mats if the item is not valid): does a held off-hand accept anything?
6. At the Merchant's Favor / Durotar Supply and Logistics vendor: note the cost and standing for Formula: Weapon - Insight, Revelation, Necklace - Healing Power, Necklace - Spell Power, and read the recipe reagent counts for Necklace - Spell Power (2/2/2 or 3/4/4).
7. In Desolace or from the quest log: where Formula: Bracer - Lesser Healing Power really comes from.
8. Shift-click an enchant in the Enchanting window with no target and with an empty trade window: is there any "create scroll" option? (Scroll items exist in the client.)
9. With Insight on a weapon (his or a friend's): count procs over 5 minutes of casting to get uptime.
