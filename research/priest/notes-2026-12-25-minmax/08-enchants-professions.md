# 08 - Enchants and his crafting professions, now to endgame (WoW: Forever)

Agent 08, written 2026-12-25 (about 08:30 UTC). Character: Edgarr, Undead Priest 53, 6.07g. Enchanting 225/225 (Artisan not
trained), Tailoring 231/300 (knows Mooncloth), First Aid 210/225, Fishing 300, Cooking 289. Merchant's Favor 90; Durotar
Supply and Logistics Neutral 2000/3000.

**Read this caveat first.** The shared WebFetch budget ran out after 8 pages; wait-and-retry rounds got 3 more through (11 pages in all).
Tooltips I planned and did NOT get: Bracer Greater Spirit (13846), Cloak Resistance (13794), Bracer Healing Power (23802),
Weapon Healing Power (22750), Chest Stats (13941), Boots Spirit (20024), Gloves Healing Power (25079), Chromatic Mantle of the
Dawn (18182), Brilliant Mana Oil, and the Tailoring / First Aid / Cooking / Legacy-perk guide pages. Those rows say "not read".
Nothing is filled in from Classic; the one place I mention Classic's enchant-id table says so.

**Grades.** T = Forever tooltip I read today (`nether.wowhead.com/forever/tooltip/...`). T* = Forever tooltip read by the Dec 25
README/notes-04 pass (not re-read). A = Blizzard post or Blizzard's own client/recipe tables in our data branch
(`static/recipes.jsonl`, `static/client/cooldowns.json`). B = a Forever guide, unchecked. C = one site/comment.
OWN = his addon records or our house-114 price file. Prices: house 114 daily minimum of Dec 23 (`daily/114/2026-12.csv`),
the `wowgold profession` tool priced Dec 25 07:15 UTC.

---

## 0. The findings that change what he does

1. **Mooncloth is the only profession line that pays, and it pays a lot.** Cooldown 95 h (T: "3.958 days", at a moonwell,
   2 Felcloth; A: client table 95 h; OWN: his next one is ready Dec 28 15:01 UTC). His first sold Dec 24 for 43.01g gross,
   **40.94g net** (OWN log); 4 Felcloth cost him 5.97g. He has 2 Felcloth banked for Dec 28. At Dec 23 prices one cooldown nets
   about 35.9g (40g x 0.95 - 2 x 1.07g) = **about 63g a week** if no cooldown is missed (1.77 cooldowns a week).
2. **Do not build Truefaith Vestments now.** 8 Mooncloth = 320g of sales given up, plus about 150-215g to take Tailoring 231 to
   295. It beats a 2.0g Earthenweave Vest by 33 healing: about 14g per point of healing. Sell every Mooncloth.
3. **Never buy the Mystic Rugged Armor Kit.** T: +6 spell power and +40 armor for 7.5g; the Thick kit he already uses is +5 and
   +32 for 0.6g. One more spell power for 6.9g. Kits go on chest, legs, hands, feet only (not head).
4. **A kit and an enchant cannot share an item** (OWN: his chest, legs and gloves carry the kit as their one enchant id, 8489;
   T: Arcanum of Focus "does not stack with other enchantments for the selected equipment slot").
5. **Disenchanting needs no skill in Forever** (B, wow-professions): "you can disenchant everything from Enchanting skill 1".
   He can shard dungeon blues today: required level 51-60 gives a Large Brilliant Shard (1.80g), 46-50 a Small Brilliant
   Shard (0.61g), 41-45 a Large Radiant Shard (0.95g). There is no reason to level Enchanting "to disenchant".
6. **His three Waylaid Crates are worth filling this week**: they finish the one-time quest "You're Hired!" (+3,000
   reputation, so Friendly; +25 Favor) and pay 55 Favor; cost about 1.3g of Mountain Silversage plus 40 Mageweave he owns.
   That takes him from 90 to about 170 Favor at Friendly, which buys **Weapon - Insight (45 Favor, no reputation) and
   Necklace - Healing Power (120 Favor, Friendly)**, both castable by him today (skills 140 and 210; rods owned).
   (Crate and quest rules: `config/trade_factions.yaml`, grades A/B; costs of the two formulas: timesaver.gg, B.)
7. **Enchanting 225 to 300 costs about 20-30g net (58g cash out) and gives him almost nothing he would use before 60.**
   Oils are cheaper bought than made. Wait until Mooncloth has paid for the mount and gear; then it is a Legacy point and
   the 300 formulas.
8. **Lesser Mana Oil and Wizard Oil are vendor formulas, not trainer recipes** (B, wow-professions: Kania, Silithus; our house
   lists both formulas at 2.01g and 3.03g, OWN). `config/professions/enchanting.yaml` has them as "trainer": wrong.
9. **Bracer Superior Spirit is +9 Spirit** (T), Runed Truesilver Rod, 2 Lesser Eternal Essence + 7 Dream Dust (3.75g):
   not worth replacing his Greater Spirit for.
10. **Head and legs at 60: Arcanum of Focus is +8 healing and spell damage** (T; binds on pickup; head or leg). It is the only
    head enhancement found; on legs it beats a Thick kit by 3.

---

## 1. Enchants by slot

### 1a. What is on him now (OWN, sync of Dec 25 07:35 UTC)
| Slot | Item | Enchant id | What it is | How sure |
|---|---|---|---|---|
| Chest, legs, gloves | Dreamweave Vest, Dalewind Trousers, Dreamweave Gloves | 8489 | Mystic Thick Armor Kit: +5 spell power, +32 armor | T* for the kit (README), OWN that 8489 is what the three kitted items share |
| Boots | Abjurer's Boots of the Channeler | 911 | Enchant Boots - Minor Speed | OWN: the only boot enchant he knows that the README says is on. The effect amount is not in any tooltip read. Classic's enchant-id table also has 911 as Minor Speed (Classic, not a Forever source) |
| Bracers | Devout Bracers | 907 | Enchant Bracer - Greater Spirit | OWN, same reasoning. Spirit amount **not read** (fetch refused three times). Classic's table has 907 as +7 Spirit (Classic, unconfirmed) |
| Cloak | Deep Woodlands Cloak | 903 | One of his two cloak formulas: Cloak - Resistance or Cloak - Minor Protection | OWN (he knows only those two). Classic's table has 903 as +3 all resistances = Cloak - Resistance (Classic, unconfirmed). Hover the cloak to settle it |
| Weapon, off-hand, head, shoulders, neck | | none | | OWN |

A spare Mystic Thick Armor Kit is in his bank. It can only go on boots (losing Minor Speed): keep it for the next chest, leg
or glove upgrade (Hands of the Exalted Herald at 54, Earthenweave Leggings/Vest).

### 1b. Tooltips read today (T)
| Thing | Id | Exact effect | Tool / slots | Reagents |
|---|---|---|---|---|
| Mystic Rugged Armor Kit | item 252487 (use spell 1254770) | "Permanently increases the Spell Power of a chest, legs, hands, or feet item by 6 and its armor value by 40. The target item must be item level 35 or higher." Requires level 50 | no profession | - |
| Arcanum of Focus | item 18330 (spell 22844) | "Permanently adds +8 to your healing and damage from spells to a leg or head slot item. Does not stack with other enchantments for the selected equipment slot." Binds when picked up | head or legs | (quest reward; Libram of Focus 18333 is 8.49g on our house, OWN; the turn-in's other materials in Forever: not read) |
| Enchant Chest - Living Stats | spell 1213616 | all stats +4 and Nature Resistance +15 | **Runed Arcanite Rod** | 2 Nexus Crystal, 8 Illusion Dust, 5 Greater Eternal Essence, 10 Greater Nature Protection Potion, 2 x item 234011, 2 x item 234010 (matches our recipe 51695, A). Wiki lists it at skill **320**, above the cap (B): not castable by a 300 enchanter as far as any source says |
| Enchant Bracer - Superior Spirit | spell 20009 | "+9 Spirit" | Runed Truesilver Rod | 2 Lesser Eternal Essence, 7 Dream Dust (3.75g) |
| Mooncloth | spell 18560 | makes 1 Mooncloth from 2 Felcloth at a moonwell; cooldown "3.958 days"; 1 minute cast | moonwell | 2 Felcloth |
Source URLs: `https://nether.wowhead.com/forever/tooltip/item/252487`, `.../item/18330`, `.../spell/1213616`,
`.../spell/20009`, `.../spell/18560`.

Already read by the README / notes 04 (T*): Weapon - Insight 1248757 (chance on cast, +100% Spirit 10 s; Runed Silver Rod),
Necklace - Healing Power 1249058 (+11 healing / +4 damage; Truesilver rod), Necklace - Spell Power 1249057 (+6), Gloves -
Minor Haste 13948 (+1% attack and casting speed; Truesilver rod), Boots - Speed 1328948 (8%), Bracer - Greater Spellpower
(+16) and 2H - Mighty Spell Power (+55) (Runed Arcanite Rod), Mystic Thick Armor Kit (+5 / +32).

### 1c. Method's Holy Priest enchant list (B; patch 1.60.1, updated Dec 16, 2026)
https://www.method.gg/wow-forever/class-guides/holy-priest/enchants-and-consumables (notes 04 could not read this page).
| Slot | Method's pick (id) | Method's alternatives |
|---|---|---|
| 1H weapon | Weapon - Healing Power (22750) | Weapon - Insight (1248757), Weapon - Mighty Spirit (23803) |
| 2H weapon | 2H - Mighty Healing Power (1248636) | 2H - Major Intellect (20036), 2H - Major Spirit (20035) |
| Off-hand | Off-Hand - Excellent Spirit (1219578) | Off-Hand - Superior Intellect (1219577) |
| Neck | Necklace - Healing Power (1249058) | Necklace - Spell Power (1249057) |
| Head | Arcanum of Focus (18330) | Lesser Arcanum of Resilience (11644, fire resistance) |
| Shoulders | Chromatic Mantle of the Dawn (18182) | Flame Mantle of the Dawn (18169, fire resistance) |
| Back | Cloak - Subtlety (25084) | Greater Nature Resistance (25082), Greater Fire Resistance (25081), Greater Resistance (20014) |
| Chest | Chest - Living Stats (1213616) | Greater Stats (20025), Mystic Rugged Armor Kit, Major Intellect (20028) |
| Wrists | Bracer - Healing Power (23802) | Mana Regeneration (23801), Superior Spirit (20009) |
| Gloves | Gloves - Healing Power (25079) | Minor Haste (13948), Mystic Rugged Armor Kit |
| Legs | Arcanum of Focus | Lesser Arcanum of Resilience |
| Feet | Boots - Speed (1328948) | Boots - Spirit (20024), Mystic Rugged Armor Kit |
No ring enchant, no Zul'Gurub enchant, no libram other than the two arcanums, no spellthread: consistent with notes 04's
finding that those do not exist (or are not reachable) in Forever now. The shoulder "enchants" are the Argent Dawn mantles
(resistance; effect not read).

### 1d. Best per slot: at 60, and cheap while leveling
Cost = materials on house 114 (Dec 23). "Self" = can he cast it himself.
| Slot | Best at 60 (grade of the effect) | Cost | Rod / skill | Formula source | Self? | Cheap pick now (53-59) |
|---|---|---|---|---|---|---|
| Weapon 1H | Healing Power, "+55 healing / +19 damage" (B, Method list; tooltip not read) | 90g | skill 300; rod not read | Formula 18260, a drop, does not bind; **not on our house in December** (OWN) | no | **Insight** (T*): 5.1g (10 Strange Dust, 4 Large Glimmering Shard, 4 Greater Astral Essence, 4 Pyrite, 4 Frilled Lichen), skill 140, Runed Silver Rod (in his bank), formula 45 Favor, no reputation (B, timesaver). **Self: yes, after buying the formula.** Put it on Lorespinner at 57 (quest), not on the Charstone Dirk |
| Off-hand (held) | Excellent Spirit +12 Spi (B) 88g, or Wisdom +6 Int +5 Spi (B) 17.8g | | 300 | Wisdom: 240 Favor, Honored (B) | no | nothing exists below 300 |
| Head | Arcanum of Focus +8 healing and damage (T) | Libram 8.49g + turn-in materials (not read) | none | quest | n/a | nothing (kits do not go on heads, T) |
| Shoulders | nothing with healing; Argent Dawn mantles are resistance (B) | | | | | nothing |
| Cloak | Subtlety (threat, B) not needed by a healer; resistances by fight | | | | | leave it |
| Chest | Greater Stats +4 all (B) 39.7g, or Major Intellect (B) 9.5g; pay an enchanter, the formulas are 390g and 80g (OWN) | | not read | drops | no | **Mystic Thick Armor Kit** 0.6g, +5 (T*): already on |
| Bracers | Healing Power "+24 / +8" (B) 58.5g; Mana Regeneration 4 mp5 (B) 21.2g; Superior Spirit +9 (T) 3.75g | | Healing Power 300; Mana Regen 290 Arcanite (guess); Superior Spirit Truesilver (T), skill not read | Healing Power and Mana Regen: bind on pickup, vendor 5g 65s and 2g 82s 50c, "Argent Dawn" (B; he is Neutral 550/3000). Superior Spirit: formula 1.50g on the house | Superior Spirit: yes once Artisan and the formula | keep Greater Spirit |
| Gloves | Healing Power "+35 / +12" (B) about 134g; **Minor Haste +1% cast speed (T*) 0.95g** | | Minor Haste: 250, Truesilver | trainer 65s (Annora) | Minor Haste: yes after Artisan and 25 points | Thick kit +5 (on) |
| Legs | Arcanum of Focus +8 (T) | as head | | | | Thick kit +5 (on) |
| Boots | Boots - Speed 8% (T*) 13.9g; or Thick kit +5; or Boots - Spirit "+5" (B) 6.9g | | Speed: 280 | 180 Favor, Honored, marked "Unconfirmed" by timesaver (B) | later | keep Minor Speed while questing; kit on raid boots |
| Neck | Necklace - Healing Power +11 / +4 (T*) 11.1g | | 210, Truesilver | 120 Favor, Friendly (B, timesaver; Horde vendor Beneris, Barrens 49.6 29.8) | **yes after the formula** | same enchant, but only on a neck he keeps (level 60) |
| Rings, trinkets, wand | none exist | | | | | |

Working for the two value calls:
- **Gloves, Minor Haste against a kit.** 1% cast speed is 1% more healing per second while chain-casting. +5 healing power adds
  about 4.3 to a Greater Heal (coefficient about 0.86 on the community formula, C) of roughly 2,000: 0.2%. So where throughput
  is the limit Minor Haste is worth four to five kits; where mana is the limit it is worth nothing (it spends mana 1% faster).
  0.95g of materials, but it needs Artisan (5g) and skill 250: a level-60 decision.
- **Rugged kit against Thick kit.** +1 spell power and +8 armor for 6.9g more: no.
- **Truesilver-rod enchants he can add at 60 without the Arcanite Rod**: Necklace Healing Power, Minor Haste, Superior Spirit,
  Chest Stats (245, effect not read), Insight (Silver rod). Everything Method ranks first needs skill 300 and usually the
  Arcanite Rod, and those he should buy as casts from guild enchanters with his own materials.

### 1e. What no source settles
Insight's proc chance; Greater Spirit's amount; the rod and skill for Bracer/Weapon/Gloves Healing Power in Forever; what the
Libram of Focus turn-in costs in Forever; whether Zul'Gurub head/leg/shoulder enchants are obtainable (no guide lists them).

---

## 2. Enchanting 225 to 300

### 2a. Artisan
- **Annora, in Uldaman (Badlands), "use the back entrance"; level 35 and skill 200; costs 5g** (B:
  https://www.wow-professions.com/forever/enchanting-leveling-guide ; our YAML has 5g and level 35 from timesaver.gg: two
  guides agree). Confirmed for Forever as far as guides go.
- She "only spawns once you kill every mob in the area she is in"; the page says you "can't solo it at level 35" (B). **Whether
  a level 53 Shadow priest can clear her room alone is not stated by any Forever source**: unknown; test it or go with a
  dungeon group. The page says about 12g buys everything she teaches.
- Legacy perk **"Working Overtime"** "changes how many crafts you need after 225" (B, same page; exact effect not read).
  Check the Legacy pane before buying materials.

### 2b. Cheapest path (two versions)
| Step | wow-professions (B) | `wowgold profession enchanting` on Dec 25 prices (OWN) |
|---|---|---|
| 225-250 | 37 x Gloves - Agility (37 Vision Dust); he knows it | 225-257: 49 crafts (57 with bad luck), 3.97g |
| 250-270 | 26 x Lesser Mana Oil (1 Dream Dust, 1 Purple Lotus, 1 Crystal Vial each, A) | 257-275: 30 crafts, 9.92g |
| 270-275 | 5 x Shield - Greater Stamina (30 Dream Dust; formula 1g 20s, Daniel Bartlett, Undercity; binds) | (oils instead) |
| 275-295 | 26 x Wizard Oil (3 Illusion Dust, 2 Firebloom, 1 Crystal Vial each) | 275-300: 37 crafts, 30.59g |
| 295-299 | 8 x Shield - Greater Stamina, or about 15 oils | |
| 299-300 | Runed Arcanite Rod (optional for the point) | |

Cost, by my arithmetic on the tool's quantities:
| Line | Gold |
|---|---|
| Artisan rank | 5.00 |
| Formulas: Lesser Mana Oil and Wizard Oil | 3.00 from the vendor (1g + 2g, A for the prices in our item table; Kania, Silithus, B) or 5.04 on the house (OWN) |
| Materials 225-300 | 44.5 (4.0 + 9.9 + 30.6) |
| Oils sold on the house after the 5% cut: 30 Lesser Mana Oil at 0.15-0.27g, 37 Wizard Oil at 0.55-0.79g | back 23.6 to 35.5 |
| **Net** | **about 17 to 29g**; cash needed up front about 58g (bad-luck quantities) |
| If the oils go to a merchant instead | about 46g |
The house clears 500-2,000 of each oil a day (OWN), so 67 oils sell, but at the low end of the range.

**Runed Arcanite Rod**: Arcanite Rod 82.41g + Golden Pearl 1.06 + 10 Illusion Dust 2.0 + 4 Greater Eternal Essence 11.8 + 4 Small
Brilliant Shard 2.44 + 2 Large Brilliant Shard 3.6 = **about 103g** (A for the recipe, OWN prices); skill 290; formula from
Lorelae Wintersong, Moonglade, "2 20" (B, wow-professions; the wiki says "vendor"; our YAML says trainer: the YAML is wrong).

### 2c. What each step gives him
| Skill | Opens | Worth to him |
|---|---|---|
| 245 | Chest - Stats (trainer 62s; 2.87g; effect not read) | small; a kit is +5 healing for 0.6g |
| 250 | Gloves - Minor Haste; Lesser Mana Oil | Minor Haste at 60. The oil costs 0.33g to make and 0.15-0.27g to buy: **buy it** |
| (formula) | Bracer - Superior Spirit +9 (T) | +2 or so over what he has for 3.75g + 1.5g: no |
| 275 | Wizard Oil (0.81g to make, 0.55g to buy: **buy it**); Greater Eternal Wand (6.7g mats, sells 7-8g, 4 a day); Brilliant Wand | Brilliant Wand: 59.6 dps (T*), binds on pickup, level 55; formula **180 Favor at Honored** (B); mats 1 Greater Eternal Essence, 3 Illusion Dust, 2 Large Brilliant Shard, 1 Star Wood = 7.6g (A recipe, OWN prices). Torch of Austen is 56.8 dps for 3.4g with no skill: the Brilliant Wand is +5% wand damage for 7.6g, 180 Favor and 50 skill points. Low |
| 280 | Boots - Speed (180 Favor, Honored, "Unconfirmed") | 8% (T*) against Minor Speed: small |
| 290 | Runed Arcanite Rod; Bracer - Mana Regeneration | needs 103g and Argent Dawn |
| 300 | Brilliant oils ("vendor", B; formulas bind on pickup, 4g vendor price in our item table; which vendor in Forever: not read; never listed on any of our houses, OWN); the Healing Power family; Torch of Light (epic wand, 2 Malleable Essence of Nature at 64g each); **one Legacy point** (B, notes 07) | the real prize is the Legacy point and casting his own 300 enchants |

### 2d. Now or later
**Later.** Reasons: (1) disenchanting already works at any skill (B); (2) nothing between 225 and 300 improves his healing
before 60 except Minor Haste; (3) oils are cheaper bought; (4) the 17-29g is three times his purse and less than one
Mooncloth. Do it in the week after two or three Mooncloth sales, in one sitting beside Annora (the tool's cheapest plan is
two visits: 225/250 and 275).

### 2e. Selling enchants
Still trade-window only (OWN: no scroll item has ever been listed on our seven houses; notes 04). The only formulas worth owning
to sell casts are ones raiders ask for and few have; none is cheap (Greater Stats 390g, Major Intellect 80g, Bracer Greater
Intellect 25g on the house). The cheap ones (2H Major Spirit 0.90g, Boots Spirit 0.81g, Bracer Superior Spirit 1.50g) are
common, so tips will be small. No gold-per-week figure can be supported: nothing in his log or our data measures enchant tips.

### 2f. Oils: who can make what
| Oil | Skill | Formula | Reagents (A, Forever table) | Make | Buy (house) | He can make? |
|---|---|---|---|---|---|---|
| Lesser Wizard Oil (+16, T*) | 200 | known | 1 Vision Dust, 2 Stranglethorn Seed, 1 Leaded Vial | about 0.15g | 0.10g | **yes** (no saving) |
| Lesser Mana Oil (10 mp5, +20 healing, T*) | 250 | vendor 1g (Kania, Silithus, B) / house 2.01g | 1 Dream Dust, 1 Purple Lotus, 1 Crystal Vial | 0.33g | 0.15-0.27g | no (Artisan) |
| Wizard Oil (+24, T*) | 275 | vendor 2g / house 3.03g | 3 Illusion Dust, 2 Firebloom, 1 Crystal Vial | 0.81g | 0.55-0.79g | no |
| Brilliant Mana Oil (15 mp5, +30 healing, T*) / Brilliant Wizard Oil (+36, 1% crit, T*) | 300 | "vendor" (wiki, B); binds on pickup; source in Forever not read | 2 Large Brilliant Shard, 3 Purple Lotus or Firebloom, 1 Imbued Vial = about 4.1g | 4.1g for 5 charges | never listed | no |
Each oil is 5 charges of 30 minutes (T*), so a Lesser Mana Oil at 0.2g is 4s per half hour. Brilliant Mana Oil would be 82s per
half hour for 5 mp5 and 10 healing more: poor value even when it exists.

---

## 3. Tailoring 231 to 300

### 3a. Mooncloth
- Cooldown **95 hours** (T, A, OWN as above). Our STATUS.md already carried 95 h; this confirms it against the tooltip.
- Best use: **sell**. 40g a cloth against 2.14g of Felcloth. The Mooncloth Bag makes about 1.4g more than the cloth it eats
  (materials 47.2g, sells 51.2g, 48.6g after the cut) and the pattern is 5.7g: not worth it. Mooncloth Robe/Vest list at
  151-157g with 0-8 sales a day against 160g+ of cloth: no.
- Risk: the price fell 25% in the raid week of Dec 9 (STATUS.md) and will fall again as more tailors pass 230. Every missed
  cooldown is about 36g. Buy Felcloth two cooldowns ahead (1.07g each on Dec 23).

### 3b. Path and cost (OWN: `wowgold profession tailoring --from 231 --to 300`, Dec 25 prices; guide pages not read)
| Plan | Crafts | Net cost | Cash up front |
|---|---|---|---|
| Any recipe (drop patterns from the house): Brightcloth Cloak 231-259 (33), Wizardweave Robe 259-293 (54), Wizardweave Turban 293-298 (16), Inferno Gloves 298-300 (3) | 103 (123 with bad luck) | **143.7g** after selling crafts to a merchant, **plus patterns**: Brightcloth Cloak 1.90g, Wizardweave Robe 18g, Wizardweave Turban 30g (house), Inferno Gloves not priced: about **195g** | 347g |
| Trainer and vendor recipes only: Runecloth Belt (known) to 240, Runecloth Gloves (Qia, Winterspring) to 257, Earthenweave Cuffs to 290, Venomspew Cord/Footpads (Silithus) to 299 | 91 | **216g** | 311g |
Roughly 4,000 Runecloth (4.9s each) is most of it. A cheaper route may exist in a guide I could not read; treat 150-215g as
the range.

### 3c. What it makes for him
| Skill | Piece | Stats (grade) | Materials today | Verdict |
|---|---|---|---|---|
| 235 | Gilded Gloves (254095), binds on pickup | 29 healing, 10 Int, 8 Spi, 9 Sta (T*, notes 05) | 8 Bolt of Runecloth 2.16 + 4 Heavy Silken Thread 0.68 + 4 Magenta 0.40 + 4 Cerulean 4.00 + 4 Gold Bar 0.40 = **7.6g**; pattern 0.40g on the house | +11 healing over his gloves, but Hands of the Exalted Herald (31 healing, 13 Int, 12 Spi) is free in BRD at 54 and Devout Gloves are in his bank for 54. **Skip** |
| 235 | Gilded Sandals (254107), binds on pickup | 31 healing, 13 Sta, 9 Int (B, facts.md) | about 11.8g (10 bolts 2.70, 4 Heavy Silken Thread 0.68, 10 Magenta 1.00, 6 Cerulean 6.00, 14 Gold Bar 1.40, 4 Pristine Leather 0.04) | pattern 90 Favor at **Honored** (B, timesaver: the six Sandals are the only Honored tailoring patterns). Ghostweave Boots (16 damage and healing, 13 Spi) are 2.6g on the house. Skip unless Favor is spare |
| 215 / 205 / 195 | Gilded Waistcord, Nethergeld Cuffs, Nethergeld Shoulders | 29 / 20 +7 Int / 26 healing (T*, B) | | 60 Favor each at Friendly (B). He wears Devout Belt and Bracers (29 each): **no gain** |
| 295 | Truefaith Vestments (14154), priest only, binds on pickup | 73 healing / 25 damage, 16 Spi, 14 Sta (T*) | 12 bolts 3.24 + **8 Mooncloth 320** + 2 Righteous Orb 4.36 + 2 Golden Pearl 2.12 + 8 Ghost Dye 2.72 + 2 Rune Thread 0.86 + 10 Viridian Dye 1.50 = **about 335g** | **Pattern 14512 is on our house at 1.50-2.00g, 27 listed** (OWN): it trades in Forever even though the Classic-derived item table says it binds. See 3d |
| 280-300 | Mooncloth Circlet / Gloves / Boots / Leggings / Shoulders / Vest / Robe | Forever stats not read | 4-6 Mooncloth each | not while a Mooncloth is 40g |
| 300 | "of Conviction" tier pieces (Guardians of Hyjal reputation and a slot choice, B, facts.md) | 5-piece set bonuses in facts.md | 3-5 Malleable Essence of Nature (**64g each**, OWN) + 2-3 Mooncloth | 270-440g a piece: a spring problem |
| 300 | one **Legacy point** (B) | | | the one sure thing 300 gives |
Bags: Runecloth Bag costs about 4.4g to make and sells for 1.5g (OWN). No bag is profitable for him.

### 3d. Truefaith: the sum
- Robe materials 335g (or 8 cooldowns = 32 days of his own cloth: the same 320g not earned) + 150-215g to reach 295 + 1.5g
  pattern = **about 490-550g**.
- Against the chest he can wear at 54 for 2.0g (Earthenweave Vest, 40 healing, 17 Spi): +33 healing, -1 Spi. **About 15g per
  point of healing.** Against the T0.5 Virtuous Robe (37 healing, set bonuses) it is +36 and loses the set.
- When it becomes right: Mooncloth under about 15g (then the robe is about 135g + leveling), or once the mount and the rest of
  the gear are done and gold has nowhere better to go. Until then every Mooncloth is 36g toward those.

### 3e. Specialisation and perks
No tailoring specialisation exists in Forever (B, Warcraft Tavern via facts.md: only Blacksmithing, Engineering and
Leatherworking have them); the Hyjal tier patterns need a "slot choice" (B). Camp items: Faction Banner (known), Spinning
Wheel 140, Loom 300 (B). Profession-bonus and Legacy-perk pages were not read this run (budget).

---

## 4. Merchant's Favor: the cheap win (config/trade_factions.yaml, A for the Dec 8 rules, B for the tiers)
He holds 90 Favor, Neutral 2000/3000 (so "Shipping Label", 2,000 reputation, looks done: an inference from the number), and three crates in his bags. Favor per crate: 15 for an Expert raw crate (B), 20 for an Artisan raw crate (C, timesaver only).
| Crate in his bags | Fill with | Cost | Favor |
|---|---|---|---|
| Waylaid Crate: Expert Textiles | 40 Mageweave Cloth (he has 90) or 20 Heavy Leather | 0 | 15 |
| Waylaid Crate: Flowering Artisan Herbs x2 | 20 Mountain Silversage each (3s each on the house) | about 1.3g | 20 each |
Handing in three crates also completes **"You're Hired!"**: +3,000 reputation (to 5,000 = Friendly) and +25 Favor.
Total after the trip: **about 170 Favor, Friendly.** The crates also pay about 50c of silver per Favor (C).
| Buy | Favor | Needs | Then |
|---|---|---|---|
| Formula: Enchant Weapon - Insight | 45 | none | 5.1g of materials on the weapon he keeps (Lorespinner at 57) |
| Formula: Enchant Necklace - Healing Power | 120 | Friendly | 11.1g of materials on his level-60 neck: +11 healing for good |
Left: about 5 Favor. Honored (9,000) needs "Special Deliveries" (3 Craftsman's Writs, +4,000): that opens Brilliant Wand,
Boots - Speed, Gilded Sandals, the 240-Favor formulas. Not needed before 60.
Vendors (B, timesaver.gg): enchanting formulas Beneris, tailoring patterns Jim'bek, both at the camp outside the Crossroads
(Barrens 49.6, 29.4-29.8). "Favor and reputation are earned and spent per character."
Check in game before spending: the vendor's own Favor prices and standings (two sources disagreed on Nethergeld Cuffs).

---

## 5. First Aid, Cooking, Fishing
| Profession | Fact (grade) | For a raider |
|---|---|---|
| First Aid 210/225 | Forever moved healing potions to First Aid (B, Icy Veins via facts.md); recipes in Blizzard's table (A): Superior Healing Potion = 1 Crystal Vial, 1 Soothing Spices, 1 Sungrass; Major Healing Potion = 1 Crystal Vial, 3 Soothing Spices, 1 Golden Sansam; Surgical Tourniquet = 2 Rugged Leather, 2 Runecloth, 2 Heavy Silken Thread; Powerful Anti-Venom = 1 Huge Venom Sac; Dense Runecloth Bandage = 2 Heavy Runecloth Bandage. He knows up to Mageweave Bandage and Greater Healing Potion | House prices (OWN): Surgical Tourniquet 0.16g, Powerful Anti-Venom 0.07g, Heavy Runecloth Bandage 0.10g, Major Healing Potion 0.22g. Anyone can use the tourniquet and anti-venom (B). **Nothing here is worth leveling for; buy them.** |
| | Artisan (225+): a "Triage" quest exists in Forever (C: a Destructoid guide title, "How to finish the Triage quest in WoW Forever (300 First Aid)"); level and skill needed **not read** | open |
| Cooking 289/300 | Sage's Tea (249870, +44 healing Well Fed, T*) = 1 Morning Glory Dew + 2 Mountain Silversage (A): about 9-10s to make, 10s to buy. He has 55 Morning Glory Dew and does not know the recipe; its source in Forever was **not read** | no saving in cooking it. Nightfin Soup is 1s on the house. The 11 points to 300 give no Legacy point (Legacy counts Alchemy, Blacksmithing, Enchanting, Engineering, Leatherworking, Tailoring: B, notes 07). **Leave Cooking.** |
| | Wicked Smoothie recipe: 90 Favor at Honored (B, trade_factions.yaml) | the README already ranks Sage's Tea above it |
| Fishing 300 | done | Raw Nightfin Snapper 1s, Nightfin Soup 1s on the house: fishing for raid food pays nothing; fish for the gold lines the coach already tracks |

---

## 6. Corrections to the README and config
1. README section 5: "Artisan is Annora in Uldaman (5g)": **confirmed** by a second guide (B), with the detail that she spawns
   only after her room is cleared and that it is the back entrance.
2. README section 3 lists the Mystic Thick kit as going on "chest, legs, hands or feet"; the **Rugged kit's** slots and numbers
   are now read (T): +6 spell power, +40 armor, same four slots, target item level 35+. Notes 04 had "Head, Legs, Hands,
   Boots" from Method's list: wrong, chest not head. Notes 04 section 6 said "stay on Thick unless the tooltip shows a big
   jump": it does not; never buy Rugged.
3. Notes 04 "whether a kit can go on an item that already has an enchant: unverified": settled as far as his own data goes
   (the kit is stored as the item's enchant id, 8489), and the Arcanum's tooltip states the no-stacking rule.
4. Notes 04 "Bracer Superior Spirit: not read (name implies the top Spirit bracer)": **+9 Spirit, Runed Truesilver Rod** (T).
5. `config/professions/enchanting.yaml`: Lesser Mana Oil and Wizard Oil are listed as trainer recipes; they are **vendor
   formulas** (items 20754 and 20755, vendor prices 1g and 2g in Blizzard's item table, on the house at 2.01g and 3.03g;
   wow-professions names Kania in Silithus). Runed Arcanite Rod is listed as a trainer recipe; it is a **vendor formula**
   (Lorelae Wintersong, Moonglade; item 16243 binds on pickup). The path tool therefore under-counts three recipe fees and a
   trip.
6. `config/trade_factions.yaml` favor_targets: Insight (45 Favor, no reputation, skill 140) is missing and is his cheapest
   useful buy. "Enchant Gloves - Holy Power ... healer glove enchant at 300" is wrong per notes 04: Holy **damage**, not healing.
7. README/CLAUDE "Enchants cannot be sold": unchanged.
8. Notes 04 could not read Method's Holy enchant page; it is in 1c above. New against notes 04: Chest - Living Stats is
   Method's first chest pick but needs the Arcanite Rod, raid materials and (wiki) skill 320.
9. Truefaith pattern: the README says "pattern source: drop"; add that it is **tradeable and 1.5-2.0g on house 114** (OWN).
10. New fact for the README's rules table: **disenchanting has no skill requirement** (B, one guide: wow-professions); the
    bracket is the item's required level; blues always give a shard, about 0.5% a crystal.

## 7. Open in-game checks
1. Hover his bracers, boots and cloak: the three enchant lines (settles 907, 911, 903 and the Spirit amount).
2. At the Durotar Supply camp: Favor price and standing for Insight, Necklace - Healing Power, Brilliant Wand, Gilded Sandals;
   confirm "You're Hired!" is in his log and counts the three crates.
3. Legacy pane: is "Working Overtime" taken, and what does it say? Points spent of 16?
4. Disenchant one soulbound blue he would vendor: does it work at 225 on a level 50+ item, and what drops?
5. Uldaman back entrance at 53: can he clear Annora's room alone? (If a group is going anyway, train then.)
6. Any enchanting trainer's list: tooltips of Chest - Stats and Chest - Lesser Stats before paying.
7. Insight on a weapon: procs in 5 minutes of casting (uptime decides whether it beats nothing by a little or a lot).
8. Cooking trainer or vendor: where Recipe: Sage's Tea comes from (he is carrying 55 Morning Glory Dew).
9. First Aid trainer at 225: what the Artisan step asks for in Forever.
10. Libram of Focus: read the quest it starts (materials) before buying one.

## 8. Recommendations for Edgarr, by value per silver
| # | Do | Costs | Gives | Grade |
|---|---|---|---|---|
| 1 | Use every Mooncloth cooldown and **sell it**; keep 4 Felcloth ahead. Next: Dec 28 15:01 UTC | 2.14g a cloth | about 36g a cooldown, **about 63g a week** | T, OWN |
| 2 | Disenchant soulbound dungeon blues instead of vendoring when the shard beats the merchant price (51+: 1.80g; 46-50: 0.61g; 41-45: 0.95g) | 0 | 0.6-1.8g a blue | B, OWN prices; test once |
| 3 | Fill the three crates at the Durotar Supply camp; hand in "You're Hired!" | about 1.3g + 40 Mageweave | +80 Favor, Friendly | A/B |
| 4 | Buy the Insight formula (45 Favor) and the Necklace - Healing Power formula (120 Favor) | Favor only | unlocks #5 and #6 | B |
| 5 | Keep Thick kits on every new chest, leg and glove piece (one spare in the bank); never the Rugged kit | 0.6g each | +5 healing and damage each | T |
| 6 | At 57 (Lorespinner): cast Insight himself | 5.1g | Spirit doubled for 10 s on a proc; uptime unknown | T*, untested |
| 7 | At 60, on the neck he keeps: Necklace - Healing Power | 11.1g | +11 healing, +4 damage | T* |
| 8 | At 60: Arcanum of Focus on the head (and legs if gold allows) | 8.5g+ each | +8 healing and damage each (+3 over a kit on legs) | T; quest cost unread |
| 9 | After two or three Mooncloth sales: Artisan + Enchanting to 300 in one sitting, selling the oils | 17-29g net, 58g cash | Minor Haste (1% cast speed, 0.95g), own 300 casts later, a Legacy point | B, OWN |
| 10 | Pay guild enchanters for the 300 enchants with his own materials, in this order of healing per gold: Bracer Mana Regeneration or Healing Power, Weapon Healing Power, then Gloves | 21-134g each | +24 to +55 healing each (B) | B, tooltips unread |
| - | **Do not**: Truefaith now (about 500g for +33), Rugged kits, Gilded Gloves/Waistcord/Nethergeld (no gain over Devout and BRD pieces), Tailoring past 231 before 60, Cooking to 300, First Aid for raiding, making his own oils, Brilliant Wand before Honored is free | | | |

## 9. Sources
Read today: Method Holy Priest enchants (Dec 16); warcraft.wiki.gg Forever enchanting formulas (summary only);
wow-professions Forever enchanting leveling guide and disenchanting guide; timesaver.gg Merchant's Favor tailoring and
enchanting tools; five Wowhead Forever tooltips (1b). Own data: `/tmp/mm/WowGold.json` (sync Dec 25), data-branch
`static/recipes.jsonl`, `static/client/cooldowns.json`, `daily/114/2026-12.csv`, `config/trade_factions.yaml`,
`research/coach-2026-12-14/facts.md`. Not read (budget): Wowhead / wow-professions tailoring leveling guides, Method and
Wowhead First Aid guides, rankedboost profession bonuses, Legacy perk pages, cooking recipe pages.
