# 15 — The simulator's item database: the healer (and Shadow) gear picture, checked

Research agent 15, 2026-12-25 (second wave). Source for everything graded **B-sim**: the open-source Forever simulator
`github.com/wowsims/forever`, commit `81ff9b7` of Dec 24, 2026: `assets/database/db.json` (7,900 items with stats, sources,
phase), `assets/database/tooltips.json` (binding, set bonuses, equip/use texts, recipe reagents and skill), `proto/common.proto`
(what each stat number means), `ui/specs/priest/*/gear_sets/` (presets), `sim/priest/item_sets.go`, `docs/evidence/EV-0332`.
The database is generated from the game's own tables, so it is the nearest thing to a tooltip that can be read in bulk, but it
is **not** a tooltip: every number here is B-sim unless marked. Where a first-wave tooltip (T) exists, the two agree in every
case I compared (all seven Virtuous pieces, Devout Robe, Stormcloth Vest, Serenity Field, Band of Mending, Royal Seal, Bad
Hat, Truefaith), except two small ones listed in section 8 (row 9).

How it was read: the two database files are 3.6 MB and 3.2 MB, too large to pass through the GitHub file tool, so I took a
read-only shallow copy of the public repository into `/tmp/mm/15/dl/repo` and ran scripts on it (`/tmp/mm/15/s/build.py`
builds the table; `report.py`, `sets.py`, `md.py` make the rankings). No WebFetch was used. Nothing was written to that repository.

**The full table**: `/mnt/project-files/analysis/priest-minmax/healer_items.csv` (4,205 rows: every cloth piece, neck, ring, trinket, cloak, one-hand mace or
dagger, staff, held off hand and wand that a Horde priest can use, that is open now ("phase 1"), wearable from level 40 to
60, with any healing, spell damage, Shadow damage, Intellect, Spirit or mp5; random-suffix greens appear once per useful suffix).
Columns: id, name, slot, required level, effective level, item level, quality, binding, the stats, the four scores, kind of
source, source, set and its bonuses, unique rules, equip/use text, and for crafted items the skill and reagents.
The database has **no drop chances** and no vendor prices; drop chances below come from note 06 (T or A-prior) where it had them.

## 1. How the database encodes things (needed to read the CSV)

| Thing | Encoding (B-sim, `proto/common.proto`) |
|---|---|
| Healing | stat 4 "HealingPower" = the full "healing done by up to" number. A "damage and healing" item has stat 4 = stat 5 |
| Spell damage | stat 5 "SpellDamage" (all schools). A healing item carries a third of its healing here (58/10 on Stormcloth Vest is the one odd ratio) |
| School damage | stats 6-11 (Arcane, Fire, Frost, Holy, Nature, **Shadow = 11**): "of Shadow Wrath", Felcloth, Robe of Winter Night |
| Hit, crit, haste | one rating each for melee, ranged and spells: **10 hit rating = 1%, 14 crit rating = 1%, 10 haste rating = 1%** (`base_stats_auto_gen.go`). "1% crit" on a tooltip is stored as 14 |
| Spell Piercing | stat 12, the game's name for spell penetration (Band of Crimson Light has 3; Don Rodrigo's Band 5) |
| Area stats | `areaStats`: extra stats that apply only in a kind of area; every zone lists its kinds. Forest/grassland 1, mountainous 2, snowy 3, desert 4, swamp 5, wasteland 6, haunted 7, **cavernous 8**, volcanic 9, strongholds/cities 10, day, night, water |
| Creature-type stats | `mobTypeStats` (extra against Undead, Beasts and so on) |
| Unique families | `limitCategory`: 707 = Undermine trinkets (one worn), 710 = Watchers signets, 722 = Don Rodrigo's Band |
| Phase | 1 = obtainable now (7,104 items); 2 = "unknown/later" (796: Ahn'Qiraj, Blackwing Lair, Naxxramas, Zul'Gurub). Molten Core has no items at all |
| Random suffix | the item lists its suffix options; value = round(item's random points x factor / 10000). Checked against his own three greens (OWN: boots "of the Channeler" 6 healing, scepter 5, wand "of the Elder" 3: all match) |
| Sources | drop (boss and zone), quest (name and zone), crafted (profession; skill and reagents in the tooltip file), vendor, reputation, PvP ("rank gear") |

**Which raids count as what** (B-sim, zone table): The Barrow Deeps = haunted + cavernous (its wings add snowy, wasteland,
swamp, forest, strongholds); Onyxia's Lair = cavernous + volcanic; **Hyjal Summit = forest/grassland + mountainous**
(the Undergrove wing adds swamp, haunted, cavernous; Southern Peaks adds snowy). Blackrock Depths and Spire = cavernous +
volcanic + strongholds. Blackmaw Hold = forest + mountainous + cavernous + strongholds. Stratholme, Scholomance and Dire Maul
are **not** cavernous. So:
- **Royal Seal of Eldre'Thalas** (+16 Spirit "in Cavernous or Underground areas"): on in The Barrow Deeps and Onyxia's Lair, **off in
  Hyjal Summit** except the Undergrove wing. This answers note 06's open check 6 (B-sim; watch the number at the door to make it OWN).
- **Second Wind** (63 mana a second for 10 s, "doubled in Mountainous areas", **15 min cooldown**): doubled in Hyjal Summit (matches Method's line in note 07) and in Blackmaw Hold.
- **Jewel of the Guard Captain** (he wears it: 8 damage and healing, **0.5% crit**, "tripled in Forest and Grassland"): 24 in Hyjal Summit, Dire Maul and Blackmaw Hold; 8 elsewhere.
- **Wisdom of Ursol** cloak: its 4 mp5 is on in Hyjal Summit.

## 2. The presets, decoded

**Healer priest "Pre-raid"** (`ui/specs/priest/healer/gear_sets/preraid.gear.json`, marked developer-only; 16 ids, no enchants; the
off hand slot is empty because the weapon is a staff). It is a "what a Tailor/Enchanter can make" test set, not a best list:

| Slot | Item (id) | Req | Stats | Source |
|---|---|---|---|---|
| Head | Mooncloth Circlet (14140) | 57 | 51/17, 15 Spi, 13 Sta | Tailoring 280 |
| Neck | Beads of Ogre Mojo (22149) | none | 13/13, 12 Int, 7 Sta | quest Falrin's Vendetta, Dire Maul |
| Shoulder | Mooncloth Shoulders (14139) | 56 | 37/13, 11 Spi, 9 Sta | Tailoring 275 |
| Back | Battle Healer's Cloak (19527) | 48 | 22/7, 6 Spi, 9 Sta | vendor Kelm Hargunth, the Barrens (Warsong Gulch) |
| Chest | **Stormcloth Vest (10020)** | 40 | 58/10, 8 Spi, 8 Sta | Tailoring 190 |
| Wrist | Nethergeld Cuffs (254061) | 45 | 20/7, 7 Int, 5 Spi, 7 Sta | Tailoring 205 |
| Hands | Gilded Gloves (254095) | 50 | 29/10, 10 Int, 8 Spi, 9 Sta | Tailoring 235 |
| Waist | Wisdom of the Timbermaw (19047) | 53 | 31/11, 14 Int, 9 Spi | Tailoring 255 (needs 3 Living Essence, 3 Essence of Earth) |
| Legs | Mooncloth Leggings (14137) | 53 | 31/11, 21 Spi, 12 Sta | Tailoring 245 (4 Mooncloth) |
| Feet | Swarmtender's Footpads (275609) | 53 | 43/14, 10 Sta | Tailoring 295 |
| Rings | Ring of Nature's Cycles (275740); Jereman's Bauble (275738) | none | 20/7, 14 Spi; 15/15, 11 Int, 7 Spi | Mount Hyjal quests |
| Trinkets | Shard of the Splithooves (10659); Serenity Field (272439) | none; 60 | 6 mp5; 21/7 + use | quest Heroes of Old (Blasted Lands); 125 Reals |
| Weapon | Dreamstaff (249454), staff | 45 | 105/35, 19 Spi, 19 Sta | Enchanting 220 (formula 249507, bind on pickup) |
| Wand | Brilliant Wand (249385) | 55 | 9/9, 7 Int | Enchanting 275 |

The same file's weights are the "(a)" set of this note (Holy raid healing: healing 1.0, Int 0.3, Spi 0.25, mp5 0.6, crit rating 0.23 = 3.2 per 1%, haste rating 0.48).

**Shadow priest "pre-raid"** (`ui/specs/priest/dps/gear_sets/pre_raid.gear.siml`), with ids and stats from the database:
Spellweaver's Turban (22267; 33/33, 13 Spi, 1% hit; Drakkisath) + Arcanum of Focus (+8); Nacreous Shell Necklace (22403; 9/9, 8 Int,
1% hit; Willey); Virtuous Epaulets (226955; 19/19, 12 Int, 1% hit: the damage version of the T0.5 shoulders); Arcanoweave Cloak
(272411; 16/16, 8 Int, 1% hit; 75 Reals); Robe of Winter Night (14136; **40 Shadow and Frost**, 12 Int; Tailoring, req 52); Tearfall
Bracers of Shadow Wrath (13409; 22 Shadow; The Unforgiven, Stratholme, req 52); Gloves of Spell Mastery (14146; 9/9, 10 Int, 2%
crit); Belt of the Archmage (18405; 20/20, 16 Int, 1% crit); Master's Leggings and Master's Boots "of Shadow Wrath" (40 and 30
Shadow); Songstone of Ironforge (Alliance quest ring: not his; the Horde twin is Eye of Orgrimmar, 12545: 18/18, 7 Int, quest The Princess Saved?); Don Rodrigo's Band (21563;
1% crit, 5 Spell Piercing; Alterac Valley vendor); Weakness Analyzer (272438; 18/18, use 5% crit; 125 Reals); Eye of the Beast (13968;
1% spell crit, use +7% spell hit 20 s; Horde quest For The Horde!, UBRS); Headmaster's Charge (13937; 90/90, 20 Spi, 30 Sta;
Gandling) + 2H Spellblasting (+65); Skul's Ghastly Touch (13396; 14 Shadow; Stratholme). Enchants: Mystic Rugged Armor Kit (+6
damage and healing, 40 armor; chest, hands, feet), Necklace Spell Power, Bracer Greater Spellpower (+16).

## 3. The four open items

| Item | What the database says (B-sim) | Verdict |
|---|---|---|
| **Stormcloth Vest (10020)** | Green, item level 45, **req 40, bind on equip**, 58 healing / 10 damage, 8 Spi, 8 Sta, 59 armor. Crafted: **Tailoring 190: 5 Bolt of Mageweave, 3 Globe of Water, 2 Heavy Silken Thread**. Set Stormcloth Regalia: 3 pieces +10 Spirit, 6 pieces +22 healing / 8 damage. **The pattern is an item: "Pattern: Stormcloth Vest" (254683), Tailoring 190, not marked as binding** (so tradeable); the database does not say who sells or drops it. The simulator's own healer preset wears this vest | Confirms the T read. Best chest he can wear now on both healing weightings: (a) 60, (b) 68 against Dreamweave Vest 24 / 43. At 60 it still beats everything but Truefaith when mana lasts, and loses to Robes of the Exalted ((b) 79) when it does not. **Search the house for the vest and for "Pattern: Stormcloth Vest"**; with the pattern he makes it from cloth he already has (90 Mageweave = 18 bolts) |
| **Wand of Eternal Light (22254)** | Rare, item level 57, **req 52**, bind on pickup; 58-109 Holy, speed 1.5, **55.96 dps**; 6 Int, 9 healing / 3 damage, 2 mp5. **Drops from the "Dark Coffer" in the vault (the Secret Safe) and from Watchman Doomgrip**, Blackrock Depths | Confirms T. Best pre-raid wand on (b) except the 294g Torch of Light (17/6, 11 Spi). On (a) a green **Glowstar Rod "of Healing"** (req 52, 18 healing; his own wand's base item) beats it, 18 against 12 |
| **Reals vendor** (Pix Xizzix, all req 60, bind on pickup) | **Drape of Recovery** (272413): 31/10, 4 mp5, 8 Sta. **Blessed Band of Light** (272407): 31/10, 8 Spi, 10 Sta, unique. **Penitent's Cinch** (272394): epic, item level 60, 23/8, **24 Spi**, 14 Sta. **Serenity Field** (272439): 21/7; use +72 Spirit 15 s, 6 min; one Undermine trinket worn. Shadow side: Arcanoweave Cloak (16/16, 8 Int, 1% hit), Channeler's Ring (9/9, 14 Int, 1% hit), Magician's Cord (19/19, 24 Int, 12 Sta), Weakness Analyzer | All four A-prior rows of note 06 are right (and gain their Stamina). On the new weights: Drape (a) 33 / (b) 41 is the best cloak he can get before raids; Blessed Band 33 / 41 ties Fordring's Seal on (b); **the Cinch (29 / 54) is the best pre-raid belt on (b)** by 2 over Whipvine Cord, so it is no longer "last or never" once the Devout trio goes (section 6). Order stays Drape, Band, then Cinch or Serenity Field |
| **Bad Hat v Virtuous Crown v Mooncloth Circlet** | Bad Hat (260212): 37/12, 17 Int, 17 Spi, no Stamina, quest Deadliest Catch (Azshara; Horde quest id 91611). Virtuous Crown (226947): 33/11, 17 Int, 16 Spi, 16 Sta, 1% crit. Mooncloth Circlet (14140): 51/17, 15 Spi, 13 Sta | (a): Circlet 55, Bad Hat 46, Crown 45. (b): Bad Hat 73, Crown 72, Circlet 70. **Bad Hat is right for him**: free, top on (b), 9 behind the 225g Circlet only when mana lasts. The Crown is the PvP pick (16 Sta, crit). A green "of Healing" hat (Councillor's Circlet, req 52: 55 healing; Master's Hat, req 58: 62) beats all three on (a) if one is cheap on the house |

## 4. Best per slot at each level (non-random items he could realistically get; scores in brackets)

Weights. **(a)** mana lasts = the simulator's Holy raid weights: healing 1.0, Spi 0.25, Int 0.3, mp5 0.6, 1% crit 3.2. **(b)** mana-bound
raid with Prayer of Mending: healing 1.0, Spi 1.3, Int 0.8, mp5 2.6, 1% crit 5. **(c)** Shadow: spell + Shadow damage 1.0, Int 0.26,
1% crit 9.9, and 1% hit 12 only in the level 60 and raid rows. Use effects, area bonuses and set bonuses are **not** in the item scores.
Left out of this table (they are in the slot tables and the CSV): PvP and reputation rewards, epics from the house, Mooncloth
pieces, drops under 5% or behind the T0.5 summons, and random-suffix greens (section 5). "Lvl" with "~" = the item has no required
level (a quest or vendor reward) and the level shown is its item level capped at 60, or 58 for T0.5.

| Slot | Tier | best (a) | best (b) | best Shadow (c) |
|---|---|---|---|---|
| head | 53 | Cassandra's Grace (46) | Cassandra's Grace (56) | Felcloth Hood (33) |
| head | 55 | Cassandra's Grace (46) | Cassandra's Grace (56) | Crimson Felt Hat (33) |
| head | 58 | Bad Hat (46) | Bad Hat (73) | Virtuous Cowl (41) |
| head | 60 | Bad Hat (46) | Bad Hat (73) | Spellweaver's Turban (45) |
| head | raid | Circlet of Preserved Moments (94) | Circlet of Preserved Moments (107) | Shawl of the Seventh Vision (49) |
| neck | 53 | Gemshard Heart (18) | Dragon's Eye (32) | Tempest Talisman (14) |
| neck | 55 | Gemshard Heart (18) | Dragon's Eye (32) | Demon Worshipper's Necklace (14) |
| neck | 58 | Animated Chain Necklace (35) | Animated Chain Necklace (42) | Dark Advisor's Pendant (22) |
| neck | 60 | Animated Chain Necklace (35) | Animated Chain Necklace (42) | Nacreous Shell Necklace (23) |
| neck | raid | Umbrinoth's Heart (46) | Umbrinoth's Heart (62) | King's Covenant (42) |
| shoulder | 53 | Mantle of Lost Hope (32) | Mantle of Lost Hope (45) | Netherpearl Shoulders (19) |
| shoulder | 55 | Mantle of Lost Hope (32) | Mantle of Lost Hope (45) | Netherpearl Shoulders (19) |
| shoulder | 58 | Mantle of Lost Hope (32) | Virtuous Mantle (48) | Mantle of the Timbermaw (30) |
| shoulder | 60 | Mantle of Lost Hope (32) | Virtuous Mantle (48) | Virtuous Epaulets (34) |
| shoulder | raid | Legion Commander Mantle (54) | Shoulders of the First Priestess (74) | Deepburn Mantle (54) |
| back | 53 | Battle Healer's Cloak (24) | Battle Healer's Cloak (30) | Spritecaster Cape (16) |
| back | 55 | Battle Healer's Cloak (24) | Battle Healer's Cloak (30) | Spritecaster Cape (16) |
| back | 58 | Battle Healer's Cloak (28) | Battle Healer's Cloak (36) | Spritecaster Cape (16) |
| back | 60 | Drape of Recovery (33) | Drape of Recovery (41) | Arcanoweave Cloak (30) |
| back | raid | Shroud of Vitality (43) | Shroud of Vitality (62) | Astral Veil (35) |
| chest | 53 | Stormcloth Vest (60) | Stormcloth Vest (68) | Robe of Winter Night (43) |
| chest | 55 | Stormcloth Vest (60) | Stormcloth Vest (68) | Robe of Winter Night (43) |
| chest | 58 | Stormcloth Vest (60) | Robes of the Exalted (79) | Robe of Winter Night (43) |
| chest | 60 | Stormcloth Vest (60) | Robes of the Exalted (79) | Robe of Winter Night (43) |
| chest | raid | Robe of Unseen Whispers (61) | Robe of Unseen Whispers (90) | Robe of Withered Boughs (57) |
| wrist | 53 | Verek's Loyal Wraps (24) | Verek's Loyal Wraps (38) | Dryad's Wrist Bindings (22) |
| wrist | 55 | Earthenweave Cuffs (24) | Verek's Loyal Wraps (38) | Dryad's Wrist Bindings (22) |
| wrist | 58 | Earthenweave Cuffs (24) | Virtuous Bracers (40) | Dryad's Wrist Bindings (22) |
| wrist | 60 | Dryad's Wrist Bindings (26) | Wyrmthalak's Shackles (40) | Dryad's Wrist Bindings (24) |
| wrist | raid | Shackles of Lost Sisters (45) | Shackles of Lost Sisters (59) | Moonwake Bands (27) |
| hands | 53 | Gilded Gloves (34) | Gilded Gloves (47) | Black Gloves (22) |
| hands | 55 | Hands of the Exalted Herald (38) | Hands of the Exalted Herald (57) | Hands of Power (25) |
| hands | 58 | Hands of the Exalted Herald (38) | Hands of the Exalted Herald (57) | Felcloth Gloves (33) |
| hands | 60 | Hands of the Exalted Herald (38) | Hands of the Exalted Herald (57) | Felcloth Gloves (33) |
| hands | raid | Last Seer's Handwraps (42) | Handguards of Conviction (67) | Gloves of Distant Self (44) |
| waist | 53 | Gilded Waistcord (32) | Earthenweave Cord (40) | Black Waistcord (21) |
| waist | 55 | Whipvine Cord (35) | Whipvine Cord (52) | Black Waistcord (21) |
| waist | 58 | Whipvine Cord (35) | Whipvine Cord (52) | Black Waistcord (21) |
| waist | 60 | Whipvine Cord (35) | Penitent's Cinch (54) | Ban'thok Sash (27) |
| waist | raid | Belt of Restorative Gales (67) | Belt of Restorative Gales (90) | Webwoven Sash (29) |
| legs | 53 | Senior Designer's Pantaloons (44) | Senior Designer's Pantaloons (66) | Felcloth Pants (29) |
| legs | 55 | Senior Designer's Pantaloons (44) | Senior Designer's Pantaloons (66) | Skyshroud Leggings (33) |
| legs | 58 | Padre's Trousers (47) | Padre's Trousers (71) | Leggings of Torment (38) |
| legs | 60 | Padre's Trousers (47) | Padre's Trousers (71) | Leggings of Torment (38) |
| legs | raid | Lucid Slumber Leggings (74) | Lucid Slumber Leggings (103) | Leggings of Overwhelming Power (71) |
| feet | 53 | Gilded Sandals (34) | Mooncloth Boots (52) | Black Sandals (22) |
| feet | 55 | Gilded Sandals (34) | Ogreseer Tower Boots (53) | Omnicast Boots (23) |
| feet | 58 | Gilded Sandals (34) | Virtuous Sandals (62) | Virtuous Slippers (26) |
| feet | 60 | Gilded Sandals (34) | Virtuous Sandals (62) | Virtuous Slippers (26) |
| feet | raid | Sayaadstep Sandals (47) | Sayaadstep Sandals (71) | Shriekstep Slippers (56) |
| ring | 53 | Band of Bossman (23) | Bloodclot Band (29) | Brainlash (14) |
| ring | 55 | Rosewine Circle (28) | Rosewine Circle (40) | Maiden's Circle (20) |
| ring | 58 | Rosewine Circle (28) | Rosewine Circle (40) | Don Mauricio's Band of Domination (21) |
| ring | 60 | Fordring's Seal (39) | Fordring's Seal (42) | Rune Band of Wizardry (25) |
| ring | raid | Astraea's Promise (47) | Astraea's Promise (67) | Signet of Darkhallow (33) |
| trinket | 53 | Uther's Strength (18) | Burst of Knowledge (21) | Jewel of the Guard Captain (13) |
| trinket | 55 | Uther's Strength (18) | Burst of Knowledge (21) | Briarwood Reed (15) |
| trinket | 58 | Uther's Strength (18) | Burst of Knowledge (21) | Briarwood Reed (15) |
| trinket | 60 | Royal Seal of Eldre'Thalas (22) | Royal Seal of Eldre'Thalas (22) | Weakness Analyzer (18) |
| trinket | raid | Inverted Stopwatch (7) | Shard of the Scale (21) | Prism of Duality (14) |
| mainhand | 53 | The Hammer of Grace (124) | Charstone Dirk (130) | Blood-Etched Blade (66) |
| mainhand | 55 | Masterwork Crimson Hammer (130) | Masterwork Crimson Hammer (140) | Grove Subjugator's Blade (78) |
| mainhand | 58 | Gift of the Elven Magi (140) | Gift of the Elven Magi (152) | Scepter of the Unholy (88) |
| mainhand | 60 | Gift of the Elven Magi (140) | Gift of the Elven Magi (152) | Scepter of the Unholy (88) |
| mainhand | raid | Matron's Call (188) | Matron's Call (202) | Dream's Divide (104) |
| offhand | 53 | Barkskin Baubles (24) | Barkskin Baubles (35) | Obsidian Bauble (22) |
| offhand | 55 | Thaurissan's Royal Scepter (26) | Thaurissan's Royal Scepter (40) | Obsidian Bauble (22) |
| offhand | 58 | Brightly Glowing Stone (29) | Thaurissan's Royal Scepter (40) | Obsidian Bauble (22) |
| offhand | 60 | Brightly Glowing Stone (29) | Penelope's Rose (44) | Obsidian Bauble (22) |
| offhand | raid | Despair's End (37) | Despair's End (43) | Ancient Cornerstone Grimoire (25) |
| staff | 53 | Quel'dorai Channeling Rod (136) | Quel'dorai Channeling Rod (170) | Kindling Stave (73) |
| staff | 55 | Quel'dorai Channeling Rod (136) | Quel'dorai Channeling Rod (170) | Kindling Stave (73) |
| staff | 58 | Staff of Metanoia (145) | Redemption (178) | Headmaster's Charge (90) |
| staff | 60 | Argent Crusader (146) | Redemption (178) | Headmaster's Charge (90) |
| staff | raid | Gallowsbough (198) | Twisted Bough of the World Tree (226) | Soulrip Staff (123) |
| wand | 53 | Wand of Eternal Light (12) | Wand of Eternal Light (19) | Woestave (11) |
| wand | 55 | Wand of Eternal Light (12) | Wand of Eternal Light (19) | Skul's Ghastly Touch (14) |
| wand | 58 | Bonecreeper Stylus (12) | Wand of Eternal Light (19) | Skul's Ghastly Touch (14) |
| wand | 60 | Bonecreeper Stylus (12) | Wand of Eternal Light (19) | Skul's Ghastly Touch (14) |
| wand | raid | Sorrow's Reflection (26) | Sorrow's Reflection (26) | Wand of Forgotten Wails (16) |

## 5. Random-suffix greens: the cheap route nobody listed (B-sim; prices unknown)

Every cloth "Councillor's / Elegant / High Councillor's / Master's / Celestial / Resplendent / Eternal / Mystical / Bonecaster's"
green, and the matching orbs, wands, staves and one-hand weapons, can roll **"of Healing"** (pure healing, a third as damage),
**"of the Prophet"** (healing + Int + Spi), **"of Shadow Wrath"** (pure Shadow damage), "of Magic", "of the Elder" and others.
They are bind on equip world drops, so they are on the auction house or nowhere. Largest values per slot:

| Slot | "of Healing" at 53 / at 60 (healing) | "of the Prophet" at 60 (healing, Int, Spi) | "of Shadow Wrath" at 53 / at 60 (Shadow damage) |
|---|---|---|---|
| head | Councillor's Circlet (10097, req 52): 55 / Master's Hat (10250, req 58): 62 | Master's Hat: 20, 20, 11 | Councillor's Circlet: 36 / Master's Hat: 40 |
| shoulder | Councillor's Shoulders (10100, req 52): 40 / Master's Mantle (10253, req 58): 46 | Master's Mantle: 15, 15, 9 | 26 / 30 |
| back | Mighty Cloak (10148, req 53): 31 / Master's Cloak (10249, req 56): 33 | Master's Cloak: 11, 11, 6 | 20 / 21 |
| chest | Mystical Robe (10178, req 53): 55 / Master's Vest (10246, req 60): 64 | Master's Vest: 20, 21, 12 | 36 / 41 |
| wrist | Elegant Bracers (10213, req 53): 31 / High Councillor's Bracers (10136, req 55): 33 | 11, 11, 6 | 20 / 21 |
| hands | Celestial Handwraps (14314, req 53): 42 / Master's Gloves (10251, req 58): 46 | 15, 15, 9 | 27 / 30 |
| waist | Elegant Belt (10216, req 53): 42 / High Councillor's Sash (10144, req 55): 44 | 14, 15, 8 | 27 / 29 |
| legs | Councillor's Pants (10101, req 53): 55 / High Councillor's Pants (10141, req 58): 62 | 20, 20, 11 | 36 / 40 |
| feet | Celestial Slippers (14310, req 53): 42 / Master's Boots (10247, req 58): 46 | 15, 15, 9 | 27 / 30 |
| off hand | Mystical Orb (15938, req 53): 31 / High Councillor's Scepter (15941, req 59): 35 | 11, 12, 7 | 20 / 23 |
| wand | Glowstar Rod (15281, req 52): 18 / Lunar Wand (15283, req 59): 20 | 6, 7, 4 | 11 / 13 |
| one-hand | Blesswind Hammer (15229, req 50): 89 / Bloodstrike Dagger (15247, req 59): 107 | - | - |

What it means:
- **When mana lasts, a green "of Healing" beats the best blue in most armor slots** (hat 62 against Bad Hat's (a) 46; legs 62
  against Padre's 47; gloves 46 against Herald 38; belt 44 against Whipvine 35; boots 46 against Ogreseer 33). A full "of Healing"
  set at 60 totals **762 healing** but only 16 Int and 30 Spi: (a) 774 against 674 for the best drop set, (b) 814 against 886. It is a
  10-player and dungeon set, not a set for long raid fights.
- **For Shadow the "of Shadow Wrath" greens are far ahead of anything else before raids**: at 53 the eleven slots above add up to
  about 290 Shadow damage against the 172 spell damage of everything he wears now. Even two or three pieces (hat or legs or chest:
  36 each at 53) change his leveling speed more than any dungeon blue.
- The simulator lists the suffix as an option; it does not say how often it rolls or what it costs. **Search Auctionator for
  "of Healing" and "of Shadow Wrath"** (README open check 5) and buy by gold per point: at his 6g, anything under about 10 silver a
  point of healing beats the Earthenweave pieces (about 8 silver a point).
- Dungeon blues that roll a suffix (the suffix is luck on top of the drop): Tearfall Bracers (The Unforgiven, Stratholme, req 52;
  34 healing or 22 Shadow), Archivist Cape (Galford, Stratholme, req 56; 33 healing + 4 mp5), Emperor's Seal (Emperor Thaurissan, req
  55; 37 healing or 24 Shadow), Dire Nail (Shade of Eranikus, Sunken Temple, req 51; 125 healing fixed + a suffix), Drakestone (the
  Sunken Temple dragons, req 49; 32 healing or 21 Shadow), Atal'ai Gloves (Sunken Temple balcony bosses, req 47; 41 healing or 27
  Shadow), Flameweave Cuffs (Incendius, BRD, req 52; 29 healing).

## 6. Sets, totals, and the Devout question

Totals from `/tmp/mm/15/s/sets.py` (item stats only; no enchants; use effects and area bonuses not counted):

| Set | Healing | Spell dmg | Int | Spi | mp5 | Sta | (a) | (b) |
|---|---|---|---|---|---|---|---|---|
| Tonight, as worn (database values) | **289** | 172 | 118 | 92 | 2 | 50 | 350 | 511 |
| Tonight + Theka's Last Breath (in his bank) for the Rune | 289 | 172 | 118 | 92 | 8 | 50 | 354 | 526 |
| 54: + Devout Gloves (3-piece on) | 304 | 177 | 124 | 102 | 8 | 58 | 373 | 559 |
| 55: BRD drops + Earthenweave Vest and Boots | 411 | 178 | 112 | 104 | 22 | 52 | 484 | 693 |
| 60 floor: quests + house under 5g + 150 Reals, Devout trio kept | 517 | 185 | 92 | 132 | 15 | 47 | 587 | 801 |
| **60 realistic, mana-bound (b)** | 544 | 180 | 124 | 113 | **37** | 42 | 632 | **886** |
| **60 realistic, mana lasts (a)** | **605** | 191 | 103 | 114 | 16 | 58 | **674** | 877 |
| (b) set but with the Devout trio kept | 519 | 184 | 140 | 123 | 31 | 61 | 610 | 872 |
| (b) set with Truefaith Vestments | 577 | 192 | 116 | 104 | 37 | 56 | 660 | 901 |
| Full T0.5 Virtuous 8/8 + the same jewellery and weapons | 526 | 189 | 141 | 154 | 32 | 137 | 632 | 932 |
| All "of Healing" greens + Stormcloth Vest | 762 | 244 | 16 | 30 | 0 | 37 | 774 | 814 |
| PvP-leaning: (b) set with Premier Silken Hood + Tunic | 595 | 199 | 119 | 95 | 19 | 95 | 666 | 863 |
| PvP: Champion's Investiture 6/6 (rare, req 55) | 547 | 183 | 103 | 88 | 8 | 193 | 605 | 765 |
| PvP: Warlord's Investiture epics + High Warlord's mace and tome | 650 | 214 | 137 | 97 | 6 | 316 | 719 | 901 |

**The realistic pre-raid set at 60, mana-bound (b)**: Bad Hat; Animated Chain Necklace (Ramstein, about 11%; until then Heart of
the Fiend from Kirtonos, 22/7, 10 Spi, 10 Sta); Mantle of Lost Hope (Roccor); Drape of Recovery (75 Reals); Robes of the Exalted
(Baron, about 14%; Stormcloth or Earthenweave Vest until then); Verek's Loyal Wraps (BRD); Hands of the Exalted Herald (Royal Rescue
chain); Whipvine Cord (Alzzin) or Penitent's Cinch (100 Reals); Padre's Trousers (Illyanna, about 20%; Senior Designer's until
then); Ogreseer Tower Boots (Spirestone Lord Magus, LBRS; Soot Encrusted Footwear from BRD until then); Fordring's Seal + Blessed
Band of Light; **Mindtap Talisman + Burst of Knowledge**; Gift of the Elven Magi (or Lorespinner) + Penelope's Rose; Wand of Eternal Light.
**The (a) version** swaps: chest Stormcloth Vest, legs Senior Designer's Pantaloons, trinkets Royal Seal + Serenity Field, and
any "of Healing" green that turns up cheaply.

**Trinkets by what their use is worth** (my arithmetic on B-sim numbers; (b) values a mana point at 2.6 per mp5):
Mindtap Talisman 6 mp5 + 1,250 mana every 7 min (about 15 mp5 if used on cooldown; -60 Int for 2 min) = about (b) 50;
Burst of Knowledge **8 mp5** + 150 mana off every spell for 10 s every 6 min (4 to 6 casts = 600-900 mana = 8-12 mp5) = about (b) 45;
Royal Seal 22 healing = (b) 22, **43 in The Barrow Deeps and Onyxia's Lair** (16 Spirit); Second Wind 15 healing + 630 mana per 15 min =
(b) 24, 33 in Hyjal Summit; Serenity Field 21 healing + 72 Spirit for 15 s per 6 min (3 Spirit averaged) = (b) 25; Shard of the
Splithooves and **Theka's Last Breath** 6 mp5 = (b) 16. On (a) the order is Royal Seal 22, Serenity Field 22, Second Wind 15.
So for long fights the two BRD and Dire Maul mana trinkets beat both guide picks; for short fights Royal Seal + Serenity Field.

**The Devout trio (wrist, hands, waist) under these weights.** Three Devout: 37 healing, 38 Int, 36 Spi + the 18 bonus = (a) 75, (b) 132
(and +18 spell damage for Shadow). Verek's Loyal Wraps + Hands of the Exalted Herald + Whipvine Cord: 80 healing, 22 Int, 26 Spi,
6 mp5 = (a) 97, (b) 147. One swap alone still loses (Herald for Devout Gloves: +16 healing -18 bonus). **Two swaps together win**
((a) +14, (b) +7) and three win by (a) +22, (b) +15. With the Cinch instead of Whipvine: (b) 149. So: wear the trio from 54, keep it
until he holds two of the three replacements, then change all at once and keep the Devout pieces as the Shadow set (bonus +18 damage).

**Weapon: staff or main hand + off hand?** Without enchants: Gift of the Elven Magi + Penelope's Rose = (a) 168, (b) 196; Lorespinner
+ Rose = 157 / 187; best staves Redemption (Willey, req 56: 131/43, 12 Spi, **12 mp5**) 141 / 178, Staff of Metanoia (Jandice, req 57)
145 / 176, Argent Crusader 146 / 172, **Quel'dorai Channeling Rod (Lethtendris, Dire Maul East, req 53: 124/41, 18 Int, 8 Spi, 8 mp5)
136 / 170**, Guiding Stave of Wisdom (Emperor Thaurissan, req 54: 127/42, 10 Spi, 6 mp5) 133 / 156. The enchants tip it the other way:
2H Mighty Healing Power is **+100 healing / 34 damage** against +55 / 19 on a one-hander (both B-sim; the +100 is about 256g of
materials per note 04, formula 240 Favor at Honored). With both enchanted a staff is ahead by about 25 (b). Without gold: main hand +
off hand. The Weapon - Healing Power formula (18260) is listed as a drop in The Barrow Deeps and Hyjal Summit.

**PvP (B-sim; how the pieces are bought is not in the database).** EV-0332 (B-measured, 100,686 public logs of Dec 14-21):
nobody wears the original rank gear; the "Premier" versions were worn 442,096 times, so the Premier sets are the live ones. Horde
healing priest: **Champion's Investiture** (rare, req 55: Premier Silken Hood 20/7, 10 Int, 10 Spi, 25 Sta; Mantle 15/5, 8, 8, 19;
Tunic 26/9, 10, 6, 25; Handwraps 18/6, 9 Int, 20 Sta; Legguards 24/8, 14 Int, 25 Sta; Walkers 15/5, 10, 10, 19; plus Premier Silken
Sash and Cuffs outside the set). Its bonuses run the opposite way from the epic set: **2 pieces = +44 healing / 15 damage**, 4 pieces
= Psychic Scream +1 s, 6 pieces = +20 Stamina. Two pieces (Hood + Tunic: 46 healing + 44 = 90, 50 Sta) match Bad Hat + Robes of the
Exalted on (a) (100 against 95) and lose on (b) (127 against 152): the cheapest way to add 50 Stamina to a healing set. The Shadow
twin Champion's Raiment (Premier Satin) gives **+23 damage and healing at 2 pieces**. The epic **Warlord's Investiture** (req 60):
2 = +20 Sta, 3 = Psychic Scream, 6 = +44 healing; 35 Sta on head, chest, legs. Battleground vendors: Battle Healer's Cloak (19527
req 48: 22/7, 6 Spi, 9 Sta; 19526 req 58: 26/9, 8 Spi, 11 Sta) and **Dryad's Wrist Bindings** (19596 req 50: 20/20, 6 Int, 6 Spi, 7 Sta;
19595 req 60: 22/22, 8, 7, 8) from Kelm Hargunth (Warsong Gulch, the Barrens); Lei of the Lifegiver (req 55: 37/12, 5 mp5, 11 Sta),
Therazane's Touch (29/29), Tome of Shadow Force (31 Shadow) from the Alterac Valley quartermaster; Darkspear Raiders (a new
battleground faction; vendor Creeg Bothunk, the Barrens): Raider Handwraps (req 50 version 22/7, 23 Int, 12 Sta; Exalted). What
standing or currency each needs is not in the database except where the tooltip file carries it (Watchers signets: Friendly 22/7,
10 Spi; Honored 26/9, 11 Spi; Revered 33/11, 13 Spi; Exalted 39/13, 15 Spi; all 10 Sta, one worn).

## 7. Upgrade order by level, from what he wears tonight

Gain = change in (a) / (b) against the piece in that slot now. Free first.

| Level | Do | Cost | Gain (a) / (b) |
|---|---|---|---|
| **53 now** | **Equip Theka's Last Breath from the bank** (6 mp5) in place of Rune of the Guard Captain when healing. The Rune is attack power + 0.7% hit: nothing for Holy; keep it for Shadow only if the hit matters | 0 | +4 / +16 |
| 53 | Search the house: "of Shadow Wrath" (any slot, req up to 53) for Shadow; "of Healing" hat, legs, chest, gloves, belt, boots; Stormcloth Vest and its pattern | by price | Vest +36 / +25; "of Healing" legs +46 / +15 |
| 53 | **Blackrock Depths**: Senior Designer's Pantaloons (Fineous Darkvire or General Angerforge; 37/12, 7 Int, 18 Spi) | free | +35 / +26 |
| 53 | BRD: **Soot Encrusted Footwear** (Panzor the Invincible, req 51: 20/7, 9 Int, 14 Spi, 8 Sta). Or Earthenweave Boots from the house (req 49: 26/9, 11 Spi) | free / about 2g | +19 / +31; +22 / +26 |
| 53 | BRD: Mantle of Lost Hope (Roccor); **Burst of Knowledge** (Ambassador Flamelash, req 53: 8 mp5 + use); Wand of Eternal Light (vault coffer, Doomgrip); Verek's Loyal Wraps (req 51) | free | +14 / +18; mana; +7 / +8; +8 / +8 |
| 53 | Earthenweave Leggings only if the Pantaloons do not drop in two runs | 3g | +32 / +18 |
| 53 | Dire Maul East, if a group goes: **Quel'dorai Channeling Rod** (Lethtendris, req 53) replaces Dirk + scepter | free | +10 / +27 |
| **54** | **Devout Gloves from the bank** (3-piece: +18 damage and healing) | 0 | +19 / +33; Shadow +7 |
| 54 | BRD again: Hands of the Exalted Herald (keep in the bag until a second replacement, section 6), Second Wind (Argelmach), Guiding Stave of Wisdom (Emperor) | free | - |
| 54 | Earthenweave Vest if no Stormcloth Vest | 2.4g | +20 / +19 |
| **55** | Thaurissan's Royal Scepter (Emperor, off hand: 22/7, 6 Int, 10 Spi, 7 Sta); Rosewine Circle (Urok Doomhowl, LBRS: 24/8, 6 mp5); Masterwork Crimson Hammer (Stratholme Live: 127/42, 10 Spi, 10 Sta) | free | +20 / +27; +17 / +26; +10 / +10 |
| **56** | **Bad Hat**; Padre's Trousers (Dire Maul West); Heart of the Fiend (Kirtonos); Mindtap Talisman (Kalendris, DM West); Soulwoven Drape (Vectus: 20/7, 12 Spi, 8 Sta) or Amplifying Cloak (Kalendris: 15/15, 14 Spi) | free | hat +19 / +28; cloak +8 / +17 |
| **57** | Lorespinner (quest; Lethtendris again); Animated Chain Necklace (Ramstein) | free | +9 / +13; +13 / +16 |
| **58** | Gift of the Elven Magi; Robes of the Exalted; Battle Healer's Cloak (58 version) if he has the Warsong standing | free | - |
| **60** | Drape of Recovery, Blessed Band of Light, then Cinch or Serenity Field (Reals); Fordring's Seal; Royal Seal; Wyrmthalak's Shackles (quest Warlord's Command, LBRS: 20/7, 15 Spi); Hyjal quest rings; Watchers signet as the standing rises | 250 Reals | see section 6 |

## 8. Where this table disagrees with note 06, and which is right

| # | Note 06 | The database (B-sim) | Which |
|---|---|---|---|
| 1 | Resurgence Rod listed as a main hand ("112 healing, 11 mp5, his best main hand on (b)") | It is a **two-hand staff** (17743; 112/37, 11 mp5, 11 hp5). Against Dirk + scepter it is (a) 119 v 127, (b) 141 v 143: not an upgrade | database |
| 2 | "Pauldrons of Conviction (crafted) 37 healing, 13 Int, 15 Spi" and "Handguards (crafted) 26, 14, 13, 5 mp5" | Those are the raid token pieces. The crafted twins are 273926: 32/11, 11 Int, 13 Spi, 15 Sta and 273925: 20/6, 12 Int, 11 Spi, 5 mp5, 14 Sta (as note 07 has them) | database |
| 3 | "Keep the Devout trio through the first raids; do not pick single replacements" | True for one swap; false for two or three together (section 6). The difference is the weights: note 06 used Spi 2.0 and Int 1.6, this note Spi 1.3 and Int 0.8 | this note, on the second wave's weights |
| 4 | "All good boots are level 58 drops"; Ghostweave Boots at 55 for 2.6g | Soot Encrusted Footwear (BRD, req 51), Earthenweave Boots (req 49: 26/9, 11 Spi), Mooncloth Boots (req 51: 24/8, 14 Int, 13 Spi), Ogreseer Tower Boots (**req 54**), Naturopathy Footpads (bind on equip, Shaper's Terrace trash, req 54: 22/7, 17 Spi). Ghostweave (16/16, 13 Spi) is the Shadow boot only | database |
| 5 | "Main hand + off hand beats every staff he can get" | Right without enchants, by about 20 (b). It missed Redemption, Quel'dorai Channeling Rod (req 53) and Guiding Stave, and the +100 two-hand enchant reverses it once both are enchanted | both, see section 6 |
| 6 | Trinket gap: "nothing pre-raid has stats that always count"; Burst of Knowledge unread; Second Wind cooldown unread | Burst of Knowledge is **8 mp5** + use; Mindtap 6 mp5 + 1,250 mana per 7 min; Second Wind's cooldown is **15 min**; Shard of the Splithooves 6 mp5 (quest); and he already owns Theka's Last Breath (6 mp5) | database |
| 7 | Penitent's Cinch "last or never" | Best pre-raid belt on (b) once the Devout trio is retired (54 against Whipvine 52, Timbermaw 54 at 33g) | this note |
| 8 | Malefactor's End "req 47" (Timesaver) | No required level in the database, item level 62, same quest; Wisdom of Ursol has required level 1 and item level 57 (14/5, 10 Int) | unknown: read it in game |
| 9 | Wand of Eternal Light 55.67 dps; Wand of Pale Light (note 07, stored tooltip of Dec 10) item level 65, 22 healing | 55.96 dps; Wand of Pale Light is item level 70, 24/8, 11 Sta in the Dec 24 database | database is newer |
| 10 | A-prior rows (gear.yaml) | All confirmed to the number: Animated Chain, Hide of the Wild, Robes of the Exalted, Verek's, Gilded Gloves, Whipvine, Timbermaw belt, Cinch, Drape, Blessed Band, Padre's, Faith Healer's, Swarmtender's, Gift of the Elven Magi, Hammer of Revitalization, Fordring's Seal, Brightly Glowing Stone, Glowing Brightwood, Argent Crusader, Bonecreeper, Mooncloth Circlet and Shoulders. Ritssyn's Wand is 22408 (11/11, 5 Sta); Eye of Orgrimmar is 12545 | agree |
| 11 | His worn pieces with "?" stats | Glowing Eye of Mordresh 20/7, **8 Int**; Deep Woodlands Cloak 12/12, 9 Int, 6 Sta; Band of Crimson Light 18/6, 3 Spell Piercing; Bloodmaster's Ring 9/9, 6 Int, 7 Sta; boots "of the Channeler" 6/6, 6 Spi, 11 Sta; scepter 5/5, 6 Spi, 10 Sta; wand "of the Elder" 3/3, 6 Int, 3 Spi; Jewel 8/8 + 0.5% crit. **True healing from gear tonight: 289** (note 06 estimated about 300) | database |
| 12 | Blackmaw Hold and Alcaz Prison loot unread | Blackmaw: Trousers of the Ebon Giant 21/21, 16 Spi, 20 Sta (req 56); Cloak of the Fleshborer 6 Int, 6 Spi; Lucky Shovelnose Tuft 11 Spi trinket; Behemoth Bones (use: heals). Alcaz: Chaplain's Mitre (bind on equip, req 48: 26 healing, 10 Spi, 22 Sta), Beastbond Robe (16 Int, 16 Spi, 5 Spell Piercing), Enchantresses' Spire (staff 62/62, 21 Int, 21 Sta; faster Disenchant), Tidesong Wand. Nothing that changes the plan | database |

## 9. Corrections to the README

1. Add: **random-suffix greens** have these values (section 5); "of Shadow Wrath" is the largest cheap Shadow upgrade and "of Healing"
   the largest cheap healing-when-mana-lasts upgrade (B-sim; README open check 5 can now be a price check).
2. Add: **Theka's Last Breath (274641) in his bank is a 6 mp5 trinket**; Rune of the Guard Captain is 14 attack power + 0.7% hit.
3. Royal Seal's Spirit: on in The Barrow Deeps and Onyxia's Lair, off in Hyjal Summit (B-sim). Second Wind doubled in Hyjal Summit, 15 min cooldown.
4. Trinkets for mana-bound fights: Mindtap Talisman and Burst of Knowledge (8 mp5) rank above Royal Seal and Serenity Field.
5. Stormcloth Vest: recipe Tailoring 190, 5 Bolt of Mageweave + 3 Globe of Water + 2 Heavy Silken Thread; the pattern is item 254683.
6. Devout trio: keep until two of Verek's Wraps / Herald gloves / Whipvine Cord or Cinch are in the bag, then swap together.
7. PvP: Champion's Investiture 2-piece is +44 healing; Champion's Raiment 2-piece +23 damage and healing (B-sim).
8. Hit and crit: 10 hit rating and 14 crit rating per 1%, shared by spells and melee (B-sim).
9. Gear healing tonight is 289 from items.

## 10. Open in-game checks

1. Auction house: prices of "of Healing" and "of Shadow Wrath" greens (req 53 or less), of Stormcloth Vest and "Pattern: Stormcloth Vest", of Earthenweave Boots.
2. Hover one "of Healing" and one "of Shadow Wrath" green: do the numbers match section 5? (His three greens match the same formula.)
3. Royal Seal / Jewel of the Guard Captain: watch the character sheet at a raid or dungeon door (Jewel should read 24 in Dire Maul).
4. PvP quartermaster: what do Premier Silken Hood and Tunic cost, and is a rank needed? Kelm Hargunth: standing for Dryad's Wrist Bindings (req 50) and Battle Healer's Cloak (req 48).
5. Malefactor's End and Wisdom of Ursol: required level and binding on the quest reward window.
6. Burst of Knowledge: read the tooltip (8 mp5 and "150" are B-sim).
7. Drop chances for Quel'dorai Channeling Rod, Soot Encrusted Footwear, Ogreseer Tower Boots, Mindtap Talisman, Heart of the Fiend (not in the database; Wowhead's Forever pages have them).
8. Whether Mantle of Lost Hope, Wand of Eternal Light and Burst of Knowledge still drop where the database says (it is generated from game data of Dec 24).

## 11. Recommendations for Edgarr (best value first)

1. **Tonight, free**: put Theka's Last Breath (bank) in the second trinket slot for healing: +6 mp5. (B-sim for the stat; OWN that he has it.)
2. **Search the house for "of Shadow Wrath"** cloth and off hands he can wear (req 53 or less): up to 36 Shadow damage a piece on head, chest, legs; and for "of Healing" pieces for the Holy set. Buy by price per point. (B-sim)
3. **Search for Stormcloth Vest or its pattern**: 58 healing at level 40, and he has the cloth. (T + B-sim)
4. **Run Blackrock Depths at 53-54** for six pieces: Senior Designer's Pantaloons, Soot Encrusted Footwear, Mantle of Lost Hope, Burst of Knowledge, Wand of Eternal Light, Verek's Loyal Wraps; then Herald gloves, Second Wind, Guiding Stave or Thaurissan's Royal Scepter from the Emperor. One dungeon covers legs, feet, shoulders, wand, a trinket and the off hand. (B-sim stats; sources B-sim)
5. **At 54 wear the Devout Gloves** (+18 bonus). Keep the trio until two replacements are in the bag, then swap all at once; keep Devout for Shadow. (T bonus; math here)
6. **Bad Hat at 56**, not the Mooncloth Circlet or the T0.5 Crown. (B-sim, agrees with T)
7. **Trinkets for raids**: Mindtap Talisman (Dire Maul West) + Burst of Knowledge for long fights; Royal Seal for The Barrow Deeps and Onyxia, not Hyjal. (B-sim)
8. **Reals at 60**: Drape of Recovery, Blessed Band of Light, then Penitent's Cinch (now worth it) or Serenity Field. (B-sim)
9. **PvP at 60**: two Premier Silken pieces (Hood + Tunic) give +44 healing and 50 Stamina; find out what they cost before spending honor elsewhere. (B-sim)
10. Weapon: main hand + off hand until he can pay for the +100 two-hand enchant; if a Dire Maul East group forms at 53-55, Quel'dorai Channeling Rod is a real upgrade now.

## 12. Per-slot tables (top non-random pre-raid items by (b), (a) and Shadow, then the top raid drops)

Raid rows are for the three open raids (The Barrow Deeps, Hyjal Summit, Onyxia's Lair). Item level 75 raid pieces are the "chase"
drops of about 3% (note 07): Shackles of Lost Sisters, Blackthorne Boots, Astraea's Promise. Circlet of Preserved Moments (Barrow
Deeps, Del'lynar Songwood: 86/29, 26 Int) is the largest healing hat in the game by a wide margin: check it in game before believing it.

**head**

| Item (id) | Lvl | ilvl | Bind | Healing/damage and stats | (a) | (b) | (c) at 60 | Source |
|---|---|---|---|---|---|---|---|---|
| Bad Hat (260212) | 56~ | 56 | BoP | 37/12, 17 Int, 17 Spi | 46 | 73 | 16 | quest Deadliest Catch, Azshara |
| Virtuous Crown (226947) | 58~ | 60 | BoP | 33/11, 17 Int, 16 Spi, 16 Sta, 1.0% crit | 45 | 72 | 25 | vendor Mokvar, Orgrimmar {Vestments of the Virtuous} |
| Mooncloth Circlet (14140) | 57 | 62 | BoE | 51/17, 15 Spi, 13 Sta | 55 | 70 | 17 | Tailoring 280 [Bolt of Runecloth (4), Mooncloth (6), Azerothian Diamon |
| Earthenweave Crown (254137) | 56 | 61 | BoE | 40/14, 18 Spi | 44 | 63 | 14 | Tailoring 260 [Bolt of Runecloth (6), Essence of Earth (3), Rune Threa |
| Premier Warlord's Silken Cowl (273434) | 60 | 68 | BoP | 34/11, 14 Int, 13 Spi, 35 Sta | 42 | 62 | 15 | pvp rank gear {Warlord's Investiture} |
| Virtuous Cowl (226957) | 58~ | 60 | BoP | 26/26, 18 Int, 12 Spi, 15 Sta, 1.0% crit | 38 | 61 | 41 | vendor Mokvar, Orgrimmar {Vestments of the Virtuous} |
| Devout Crown (16693) | 57 | 62 | BoP | 20/7, 24 Int, 15 Spi, 13 Sta | 31 | 59 | 13 | Darkmaster Gandling, Scholomance {Vestments of the Devout} |
| Cassandra's Grace (13102) | 42 | 47 | BoE | 44/15, 9 Spi, 7 Sta | 46 | 56 | 15 | World Drop |
| Crimson Felt Hat (18727) | 54 | 59 | BoP | 30/30, 10 Int, 10 Spi, 8 Sta | 36 | 51 | 33 | Magistrate Barthilas, Stratholme |
| Spellweaver's Turban (22267) | 60 | 63 | BoP | 33/33, 13 Spi, 1.0% hit | 36 | 50 | 45 | General Drakkisath, Blackrock Spire |
| *raid:* Circlet of Preserved Moments (278940) | 60 | 70 | BoP | 86/29, 26 Int | 94 | 107 | 36 | Del'lynar Songwood, The Barrow Deeps |
| *raid:* Headdress of Enduring Faith (278318) | 60 | 68 | BoP | 31/10, 22 Int, 30 Spi, 15 Sta | 45 | 88 | 16 | Elder Minderel, Hyjal Summit |
| *raid:* Hood of Twisted Renewal (278247) | 60 | 65 | BoP | 29/10, 22 Int, 16 Spi, 2.0% crit | 46 | 77 | 36 | Ancient of Decay, Hyjal Summit |
| *raid:* Halo of Conviction (280918) | 60 | 70 | BoP | 41/14, 21 Int, 15 Spi, 22 Sta | 51 | 77 | 20 | Onyxia, Onyxia's Lair {Vestments of Conviction} |
| *raid:* Tempestwing Circlet (278280) | 60 | 70 | BoP | 20/20, 28 Int, 9 Spi, 15 Sta, 1.5% crit | 36 | 62 | 42 | Sylvestris Dusksong, Hyjal Summit |

**neck**

| Item (id) | Lvl | ilvl | Bind | Healing/damage and stats | (a) | (b) | (c) at 60 | Source |
|---|---|---|---|---|---|---|---|---|
| Jeweled Amulet of Cainwyn (1443) | 55 | 60 | BoE | 18/6, 18 Int, 10 Spi | 26 | 45 | 11 | World Drop |
| Animated Chain Necklace (18723) | 57 | 62 | BoP | 33/11, 7 Spi, 8 Sta | 35 | 42 | 11 | Ramstein the Gorger, Stratholme |
| Heart of the Fiend (13960) | 56 | 61 | BoP | 22/7, 10 Spi, 10 Sta | 24 | 35 | 7 | Kirtonos the Herald, Scholomance |
| Amulet of the Redeemed (22327) | 58 | 63 | BoP | 15/5, 10 Int, 8 Spi, 9 Sta | 20 | 33 | 8 | Sothos and Jarien's Heirlooms, Stratholme |
| Dragon's Eye (10829) | 51 | 56 | BoP | 13/4, 15 Spi | 17 | 32 | 4 | Shade of Eranikus, The Temple of Atal'Hakkar |
| Orb of the Darkmoon (19426) | 60 | 65 | BoP | 22/22, 8 Spi, 11 Sta | 24 | 32 | 22 | quest 1200 Tickets - Orb of the Darkmoon |
| Tooth of Gnarr (13141) | 58 | 63 | BoP | 15/5, 11 Int, 3 mp5, 7 Sta | 20 | 32 | 8 | General Drakkisath, Blackrock Spire |
| Nacreous Shell Necklace (22403) | 56 | 61 | BoP | 9/9, 8 Int, 7 Sta, 1.0% hit | 11 | 15 | 23 | Cannon Master Willey, Stratholme |
| Dark Advisor's Pendant (18691) | 56 | 61 | BoP | Shadow 20, 8 Int, 9 Sta | 2 | 6 | 22 | Vectus, Scholomance |
| *raid:* Umbrinoth's Heart (278913) | 60 | 72 | BoP | 40/13, 10 Int, 11 Spi, 12 Sta | 46 | 62 | 16 | Umbrinoth, The Barrow Deeps |
| *raid:* King's Covenant (278495) | 60 | 72 | BoP | 27/27, 6 Int, 1.1% hit | 29 | 32 | 42 | Valdrus Blackthorne, Hyjal Summit |
| *raid:* Whisperchain Amulet (278453) | 60 | 70 | BoP | 24/8, 13 Sta, 1.0% crit | 27 | 29 | 18 | Kathris, Hyjal Summit |
| *raid:* Shockseed Amulet (278546) | 60 | 70 | BoP | 15/15, 13 Sta, 1.0% crit | 18 | 20 | 25 | Sylvestris Dusksong, Hyjal Summit |
| *raid:* Seed of Unreason (278271) | 60 | 65 | BoP | 9 Int, 1.0% crit | 6 | 12 | 12 | Ancient of Decay, Hyjal Summit |

**shoulder**

| Item (id) | Lvl | ilvl | Bind | Healing/damage and stats | (a) | (b) | (c) at 60 | Source |
|---|---|---|---|---|---|---|---|---|
| Pauldrons of Conviction (273926) | 60 | 60 | BoE | 32/11, 11 Int, 13 Spi, 15 Sta | 38 | 58 | 14 | Tailoring 300 [Malleable Essence of Nature (3), Mooncloth (2), Bolt of {Vestments of Conviction} |
| Mooncloth Shoulders (14139) | 56 | 61 | BoE | 37/13, 11 Spi, 9 Sta | 40 | 51 | 13 | Tailoring 275 [Bolt of Runecloth (5), Mooncloth (5), Rune Thread] |
| Virtuous Mantle (226951) | 58~ | 65 | BoP | 22/7, 13 Int, 12 Spi, 12 Sta | 29 | 48 | 10 | vendor Mokvar, Orgrimmar {Vestments of the Virtuous} |
| Premier General's Silken Mantle (273433) | 60 | 68 | BoP | 27/9, 10 Int, 10 Spi, 27 Sta | 32 | 48 | 12 | pvp rank gear {Warlord's Investiture} |
| Mantle of Lost Hope (22234) | 48 | 53 | BoP | 26/9, 11 Int, 4 mp5, 5 Sta | 32 | 45 | 12 | Lord Roccor, Blackrock Depths |
| Mantle of the Scarlet Crusade (22405) | 56 | 61 | BoP | 20/7, 12 Int, 12 Spi, 11 Sta | 27 | 45 | 10 | Cannon Master Willey, Stratholme |
| Earthenweave Mantle (254119) | 52 | 57 | BoE | 26/9, 12 Spi | 29 | 42 | 9 | Tailoring 240 [Bolt of Runecloth (6), Essence of Earth, Rune Thread] |
| Mantle of the Timbermaw (19050) | 56 | 61 | BoE | 17/17, 13 Int, 1.0% crit | 24 | 32 | 30 | Tailoring 290 [Mooncloth (5), Essence of Earth (5), Living Essence (5) |
| Virtuous Epaulets (226955) | 58~ | 65 | BoP | 19/19, 12 Int, 11 Sta, 1.0% hit | 23 | 29 | 34 | vendor Mokvar, Orgrimmar {Vestments of the Virtuous} |
| Mantle of Conviction (273922) | 60 | 60 | BoE | 13/13, 17 Int, 14 Sta, 0.9% hit | 18 | 27 | 28 | Tailoring 300 [Malleable Essence of Nature (3), Mooncloth (2), Bolt of {Raiments of Conviction} |
| *raid:* Shoulders of the First Priestess (279487) | 60 | 65 | BoP | 35/12, 10 Int, 24 Spi, 11 Sta | 44 | 74 | 15 | Anara Chillwind, Hyjal Summit |
| *raid:* Pauldrons of Conviction (280917) | 60 | 70 | BoP | 37/12, 13 Int, 15 Spi, 17 Sta | 45 | 67 | 15 | Kathris, Hyjal Summit {Vestments of Conviction} |
| *raid:* Legion Commander Mantle (278922) | 60 | 72 | BoP | 48/16, 19 Int, 15 Sta | 54 | 63 | 21 | Umbrinoth, The Barrow Deeps |
| *raid:* Spritewing Mantle (278263) | 60 | 68 | BoP | 31/10, 26 Int, 11 Sta, 1.0% crit | 42 | 57 | 27 | Vaelorian, Hyjal Summit |
| *raid:* Dreamless Sky Epaulets (278441) | 60 | 72 | BoP | 21/21, 19 Int, 11 Sta, 1.4% hit | 27 | 36 | 43 | Nythus the Dreambound, Hyjal Summit |

**back**

| Item (id) | Lvl | ilvl | Bind | Healing/damage and stats | (a) | (b) | (c) at 60 | Source |
|---|---|---|---|---|---|---|---|---|
| Hide of the Wild (18510) | 57 | 62 | BoE | 42/14, 10 Int, 8 Sta | 45 | 50 | 17 | Leatherworking 300 [Rugged Leather (30), Living Essence (12), Essence  |
| Drape of Recovery (272413) | 60 | 65 | BoP | 31/10, 4 mp5, 8 Sta | 33 | 41 | 10 | vendor Pix Xizzix, Stranglethorn Vale |
| Battle Healer's Cloak (19526) | 58 | 63 | BoP | 26/9, 8 Spi, 11 Sta | 28 | 36 | 9 | vendor Kelm Hargunth, The Barrens |
| Soulwoven Drape (276072) | 56 | 61 | BoP | 20/7, 12 Spi, 8 Sta | 23 | 36 | 7 | Vectus, Scholomance |
| Amplifying Cloak (18350) | 56 | 61 | BoP | 15/15, 14 Spi | 18 | 33 | 15 | Magister Kalendris, Dire Maul |
| Cloak of the Cosmos (18389) | 57 | 62 | BoP | 20/7, 14 Int, 7 Sta | 24 | 31 | 11 | Immol'thar, Dire Maul |
| Battle Healer's Cloak (19527) | 48 | 53 | BoP | 22/7, 6 Spi, 9 Sta | 24 | 30 | 7 | vendor Kelm Hargunth, The Barrens |
| Arcanoweave Cloak (272411) | 60 | 65 | BoP | 16/16, 8 Int, 1.0% hit | 18 | 22 | 30 | vendor Pix Xizzix, Stranglethorn Vale |
| Fel Cape (279269) | 60 | 65 | BoE | Shadow 15, 16 Sta, 1.0% crit | 3 | 5 | 25 | Tailoring 300 [Malleable Essence of Nature, Mooncloth, Bolt of Runeclo |
| *raid:* Shroud of Vitality (278317) | 60 | 68 | BoP | 37/12, 7 Int, 15 Spi, 8 Sta | 43 | 62 | 14 | Elder Minderel, Hyjal Summit |
| *raid:* Cloak of Wild Majesty (280205) | 60 | 72 | BoP | 33/11, 11 Int, 6 Spi, 11 Sta, 1.0% haste | 43 | 54 | 14 | Valdrus Blackthorne, Hyjal Summit |
| *raid:* Drape of the Black March (278917) | 60 | 72 | BoP | 26/9, 6 Int, 8 Sta, 1.5% crit | 33 | 38 | 25 | Umbrinoth, The Barrow Deeps |
| *raid:* Sapphiron Drape (17078) | 60 | 68 | BoP | 18/18, 11 Int, 9 Sta, 0.5% crit | 23 | 29 | 26 | Onyxia, Onyxia's Lair |
| *raid:* Astral Veil (278539) | 60 | 68 | BoP | 19/19, 10 Int, 10 Sta, 1.1% hit | 22 | 27 | 35 | Vaelorian, Hyjal Summit |

**chest**

| Item (id) | Lvl | ilvl | Bind | Healing/damage and stats | (a) | (b) | (c) at 60 | Source |
|---|---|---|---|---|---|---|---|---|
| Truefaith Vestments (14154) | 57 | 62 | BoP | 73/25, 16 Spi, 14 Sta | 77 | 94 | 25 | Tailoring 295 [Bolt of Runecloth (12), Mooncloth (8), Righteous Orb (2 |
| Embrace of the Wind Serpent (12462) | 50 | 55 | BoP | 33/11, 10 Int, 30 Spi | 44 | 80 | 14 | Avatar of Hakkar, The Temple of Atal'Hakkar |
| Robes of the Exalted (13346) | 58 | 63 | BoP | 40/13, 8 Int, 25 Spi | 49 | 79 | 15 | Baron Rivendare, Stratholme |
| Virtuous Robe (226945) | 58~ | 60 | BoP | 37/12, 16 Int, 15 Spi, 16 Sta, 1.0% crit | 49 | 74 | 26 | vendor Mokvar, Orgrimmar {Vestments of the Virtuous} |
| Stormcloth Vest (10020) | 40 | 45 | BoE | 58/10, 8 Spi, 8 Sta | 60 | 68 | 10 | Tailoring 190 [Bolt of Mageweave (5), Globe of Water (3), Heavy Silken {Stormcloth Regalia} |
| Mooncloth Vest (14138) | 55 | 60 | BoE | 26/9, 20 Int, 19 Spi | 37 | 67 | 14 | Tailoring 270 [Bolt of Runecloth (6), Mooncloth (4), Rune Thread] |
| Premier Warlord's Silken Robes (273435) | 60 | 70 | BoP | 42/14, 15 Int, 9 Spi, 35 Sta | 49 | 66 | 18 | pvp rank gear {Warlord's Investiture} |
| Robes of Dark Summons (280057) | 54 | 59 | BoP | 21/21, 14 Sta, 1.8% hit | 21 | 21 | 43 | Impaan the Imprisoner, Blackmaw Hold |
| Robe of Winter Night (14136) | 52 | 57 | BoE | Shadow 40, 12 Int | 4 | 10 | 43 | Tailoring 245 [Bolt of Runecloth (10), Felcloth (12), Essence of Undea |
| Felcloth Robe (14106) | 56 | 61 | BoE | Shadow 36, 7 Sta | 0 | 0 | 36 | Tailoring 260 [Bolt of Runecloth (8), Felcloth (8), Demonic Rune (4),  |
| *raid:* Robe of Unseen Whispers (278420) | 60 | 65 | BoP | 51/17, 18 Int, 19 Spi, 18 Sta | 61 | 90 | 22 | Old Gloomlurker, Hyjal Summit |
| *raid:* Robes of Conviction (280912) | 60 | 72 | BoP | 39/13, 16 Int, 16 Spi, 22 Sta, 1.1% crit | 51 | 78 | 28 | Valdrus Blackthorne, Hyjal Summit {Vestments of Conviction} |
| *raid:* Vest of Unshackled Beasts (278541) | 60 | 68 | BoP | 30/30, 23 Int, 13 Sta | 37 | 48 | 36 | Elder Minderel, Hyjal Summit |
| *raid:* Robe of Veiled Stars (278299) | 60 | 65 | BoP | 37/12, 13 Int, 21 Sta | 41 | 47 | 15 | Anara Chillwind, Hyjal Summit |
| *raid:* Garb of Endless Gleam (278662) | 60 | 65 | BoP | 29/10, 12 Int, 26 Sta, 1.0% crit | 36 | 44 | 23 | Amethrax, The Barrow Deeps |

**wrist**

| Item (id) | Lvl | ilvl | Bind | Healing/damage and stats | (a) | (b) | (c) at 60 | Source |
|---|---|---|---|---|---|---|---|---|
| Wyrmthalak's Shackles (13958) | 60~ | 60 | BoP | 20/7, 15 Spi | 24 | 40 | 7 | quest Warlord's Command, Blackrock Spire |
| Virtuous Bracers (226949) | 58~ | 65 | BoP | 18/6, 9 Int, 11 Spi, 8 Sta | 23 | 40 | 8 | vendor Mokvar, Orgrimmar {Vestments of the Virtuous} |
| Verek's Loyal Wraps (276884) | 51 | 56 | BoP | 20/7, 14 Spi | 24 | 38 | 7 | Verek, Blackrock Depths |
| Dryad's Wrist Bindings (19595) | 60 | 65 | BoP | 22/22, 8 Int, 7 Spi, 8 Sta | 26 | 38 | 24 | vendor Kelm Hargunth, The Barrens |
| Earthenweave Cuffs (254131) | 55 | 60 | BoE | 22/8, 10 Spi | 24 | 35 | 8 | Tailoring 255 [Bolt of Runecloth (5), Essence of Earth, Rune Thread] |
| Dryad's Wrist Bindings (19596) | 50 | 55 | BoP | 20/20, 6 Int, 6 Spi, 7 Sta | 23 | 33 | 22 | vendor Kelm Hargunth, The Barrens |
| Nethergeld Cuffs (254061) | 45 | 50 | BoP | 20/7, 7 Int, 5 Spi, 7 Sta | 23 | 32 | 9 | Tailoring 205 [Bolt of Mageweave (10), Heavy Silken Thread (3), Magent |
| Dryad's Wrist Bindings (19597) | 40 | 45 | BoP | 16/16, 6 Int, 5 Spi, 6 Sta | 19 | 27 | 18 | vendor Kelm Hargunth, The Barrens |
| *raid:* Shackles of Lost Sisters (278505) | 60 | 75 | BoP | 42/14, 13 Spi, 15 Sta | 45 | 59 | 14 | Kathris, Hyjal Summit |
| *raid:* Specterskin Bracers (278434) | 60 | 68 | BoP | 26/9, 10 Int, 6 Spi, 10 Sta | 30 | 42 | 12 | Gharalis the Abyssal, Hyjal Summit |
| *raid:* Rootsilk Cuffs (279511) | 60 | 65 | BoP | 22/7, 12 Int, 13 Sta | 26 | 32 | 10 | Trash, The Barrow Deeps |
| *raid:* Moonwake Bands (278210) | 60 | 65 | BoP | 15/15, 12 Spi, 10 Sta, 1.0% hit | 18 | 31 | 27 | Bandalar, Summit Guardian, Hyjal Summit |
| *raid:* Bracers of the Unmade King (280208) | 60 | 72 | BoP | 18/18, 12 Int, 13 Sta | 22 | 28 | 21 | Valdrus Blackthorne, Hyjal Summit |

**hands**

| Item (id) | Lvl | ilvl | Bind | Healing/damage and stats | (a) | (b) | (c) at 60 | Source |
|---|---|---|---|---|---|---|---|---|
| Desert Bloom Gloves (20717) | 60~ | 63 | BoP | 51/17, 5 Int, 5 Spi, 5 Sta | 54 | 62 | 18 | quest Armaments of War, Silithus |
| Hands of the Exalted Herald (12554) | 54 | 59 | BoP | 31/10, 13 Int, 12 Spi | 38 | 57 | 13 | Princess Moira Bronzebeard , Blackrock Depths |
| Handguards of Conviction (273925) | 60 | 60 | BoE | 20/6, 12 Int, 11 Spi, 5 mp5, 14 Sta | 29 | 57 | 9 | Tailoring 300 [Malleable Essence of Nature (3), Mooncloth (2), Bolt of {Vestments of Conviction} |
| Virtuous Mitts (226950) | 58~ | 55 | BoP | 24/8, 11 Int, 18 Spi, 10 Sta | 32 | 56 | 11 | vendor Mokvar, Orgrimmar {Vestments of the Virtuous} |
| Gilded Gloves (254095) | 50 | 55 | BoP | 29/10, 10 Int, 8 Spi, 9 Sta | 34 | 47 | 13 | Tailoring 235 [Bolt of Runecloth (8), Heavy Silken Thread (4), Magenta |
| Mooncloth Gloves (18409) | 57 | 62 | BoE | 33/11, 16 Int, 9 Sta | 38 | 46 | 15 | Tailoring 280 [Bolt of Runecloth (12), Mooncloth (6), Golden Pearl (2) |
| Raider Handwraps (272097) | 60 | 65 | BoP | 24/8, 27 Int, 15 Sta | 32 | 46 | 15 | rep: Darkspear Raiders Exalted |
| Hands of Power (13253) | 55 | 60 | BoP | 23/23, 9 Int, 8 Spi | 28 | 41 | 25 | Quartermaster Zigris, Blackrock Spire |
| Gloves of Spell Mastery (14146) | 57 | 62 | BoE | 9/9, 10 Int, 2.0% crit | 18 | 27 | 31 | Tailoring 295 [Bolt of Runecloth (10), Mooncloth (8), Ghost Dye (8), G |
| Felcloth Gloves (18407) | 57 | 62 | BoE | Shadow 33, 9 Sta | 0 | 0 | 33 | Tailoring 280 [Bolt of Runecloth (12), Felcloth (20), Demonic Rune (6) |
| *raid:* Handguards of Conviction (280913) | 60 | 70 | BoP | 26/9, 14 Int, 13 Spi, 5 mp5, 16 Sta | 36 | 67 | 13 | Ravus, The Barrow Deeps {Vestments of Conviction} |
| *raid:* Last Seer's Handwraps (278508) | 60 | 65 | BoP | 33/11, 21 Int, 10 Spi, 15 Sta | 42 | 63 | 16 | Old Gloomlurker, Hyjal Summit |
| *raid:* Gloves of Flourishing Grace (278407) | 60 | 70 | BoP | 31/10, 14 Int, 24 Sta, 1.0% crit | 38 | 47 | 24 | Council of Thorns, Hyjal Summit |
| *raid:* Gloves of Distant Self (278971) | 60 | 70 | BoP | 25/25, 16 Int, 1.5% crit | 35 | 45 | 44 | Del'lynar's Effects, The Barrow Deeps |
| *raid:* Grips of Tortured Worlds (278923) | 60 | 72 | BoP | 33/11, 23 Int, -15 Spi, 15 Sta, 1.5% crit | 41 | 39 | 32 | Umbrinoth, The Barrow Deeps |

**waist**

| Item (id) | Lvl | ilvl | Bind | Healing/damage and stats | (a) | (b) | (c) at 60 | Source |
|---|---|---|---|---|---|---|---|---|
| Penitent's Cinch (272394) | 60 | 60 | BoP | 23/8, 24 Spi, 14 Sta | 29 | 54 | 8 | vendor Pix Xizzix, Stranglethorn Vale |
| Wisdom of the Timbermaw (19047) | 53 | 58 | BoE | 31/11, 14 Int, 9 Spi | 38 | 54 | 15 | Tailoring 255 [Bolt of Runecloth (8), Essence of Earth (3), Living Ess |
| Whipvine Cord (18327) | 54 | 59 | BoP | 29/10, 9 Int, 6 mp5 | 35 | 52 | 12 | Alzzin the Wildshaper, Dire Maul |
| Virtuous Belt (226948) | 58~ | 65 | BoP | 20/7, 13 Int, 12 Spi, 2 mp5, 12 Sta | 28 | 51 | 10 | vendor Mokvar, Orgrimmar {Vestments of the Virtuous} |
| Premier Legionnaire's Silken Cinch (273432) | 60 | 68 | BoP | 23/7, 12 Int, 11 Spi, 27 Sta | 29 | 47 | 10 | pvp rank gear |
| Virtuous Cord (226954) | 58~ | 65 | BoP | 11/11, 14 Int, 14 Spi, 10 Sta | 19 | 40 | 15 | vendor Mokvar, Orgrimmar {Vestments of the Virtuous} |
| Earthenweave Cord (254077) | 47 | 52 | BoE | 26/9, 11 Spi | 29 | 40 | 9 | Tailoring 215 [Bolt of Runecloth (4), Essence of Earth (2), Rune Threa |
| Belt of the Archmage (18405) | 57 | 62 | BoE | 20/20, 16 Int, 10 Sta, 1.0% crit | 28 | 38 | 34 | Tailoring 295 [Bolt of Runecloth (16), Ghost Dye (8), Mooncloth (8), E |
| Gilded Waistcord (254081) | 47 | 52 | BoP | 29/10, 9 Int, 12 Sta | 32 | 36 | 12 | Tailoring 215 [Bolt of Runecloth (4), Heavy Silken Thread (4), Magenta |
| Defiler's Cloth Girdle (20163) | 58 | 63 | BoP | 14/14, 6 Int, 7 Sta, 1.0% crit | 19 | 24 | 26 | rep: The Defilers Honored {The Defiler's Intent} |
| Ban'thok Sash (11662) | 49 | 54 | BoP | 12/12, 10 Int, 10 Sta, 1.0% hit | 15 | 20 | 27 | Ok'thor the Breaker, Blackrock Depths |
| *raid:* Belt of Restorative Gales (278272) | 60 | 70 | BoP | 59/20, 15 Int, 15 Spi | 67 | 90 | 24 | Sylvestris Dusksong, Hyjal Summit |
| *raid:* Defiance Waistcord (278986) | 60 | 72 | BoP | 33/11, 12 Int, 19 Spi, 11 Sta, 1.0% crit | 45 | 72 | 24 | Umbrinoth, The Barrow Deeps |
| *raid:* Stagspeaker Sash (279491) | 60 | 68 | BoP | 29/10, 12 Int, 22 Spi, 15 Sta | 38 | 67 | 13 | Gharalis the Abyssal, Hyjal Summit |
| *raid:* Sash of the Broodmother (278548) | 60 | 68 | BoP | 44/15, 10 Int, 10 Spi, 16 Sta | 50 | 65 | 18 | Onyxia, Onyxia's Lair |
| *raid:* Cincture of Possession (278428) | 60 | 68 | BoP | 15/15, 16 Int, 6 Sta | 20 | 28 | 19 | Gharalis the Abyssal, Hyjal Summit |

**legs**

| Item (id) | Lvl | ilvl | Bind | Healing/damage and stats | (a) | (b) | (c) at 60 | Source |
|---|---|---|---|---|---|---|---|---|
| Leggings of Conviction (273924) | 60 | 60 | BoE | 33/11, 16 Int, 20 Spi, 19 Sta | 43 | 72 | 15 | Tailoring 300 [Malleable Essence of Nature (5), Mooncloth (3), Bolt of {Vestments of Conviction} |
| Padre's Trousers (18386) | 56 | 61 | BoP | 37/12, 20 Int, 7 mp5 | 47 | 71 | 17 | Illyanna Ravenoak, Dire Maul |
| Virtuous Skirt (226946) | 58~ | 66 | BoP | 31/10, 16 Int, 18 Spi, 15 Sta | 40 | 67 | 14 | vendor Mokvar, Orgrimmar {Vestments of the Virtuous} |
| Senior Designer's Pantaloons (11841) | 50 | 55 | BoP | 37/12, 7 Int, 18 Spi, 8 Sta | 44 | 66 | 14 | Fineous Darkvire, Blackrock Depths |
| Devout Skirt (16694) | 56 | 61 | BoP | 24/8, 15 Int, 23 Spi, 12 Sta | 34 | 66 | 12 | Baron Rivendare, Stratholme {Vestments of the Devout} |
| Premier General's Silken Leggings (273436) | 60 | 70 | BoP | 34/11, 18 Int, 8 Spi, 35 Sta | 41 | 59 | 16 | pvp rank gear {Warlord's Investiture} |
| Wolfshear Leggings (13206) | 56 | 61 | BoP | 26/9, 25 Spi, 10 Sta | 32 | 58 | 9 | Gizrul the Slavener, Blackrock Spire |
| Outrider's Silk Leggings (22747) | 60 | 65 | BoP | 28/28, 19 Int, 10 Spi, 23 Sta | 36 | 56 | 33 | vendor Kelm Hargunth, The Barrens |
| Skyshroud Leggings (13170) | 55 | 60 | BoP | 30/30, 12 Int, 11 Sta | 34 | 40 | 33 | Highlord Omokk, Blackrock Spire |
| Leggings of Torment (22342) | 58 | 63 | BoP | Shadow 34, 16 Int, 16 Sta | 5 | 13 | 38 | Lord Valthalak, Blackrock Spire |
| *raid:* Lucid Slumber Leggings (278448) | 60 | 72 | BoP | 64/21, 18 Int, 19 Spi, 17 Sta | 74 | 103 | 26 | Nythus the Dreambound, Hyjal Summit |
| *raid:* Leggings of Conviction (280915) | 60 | 72 | BoP | 37/12, 18 Int, 22 Spi, 21 Sta | 48 | 80 | 17 | Cache of the Warden, The Barrow Deeps {Vestments of Conviction} |
| *raid:* Moonwoven Leggings (278203) | 60 | 65 | BoP | 22/7, 15 Int, 12 mp5, 22 Sta | 34 | 65 | 11 | Bandalar, Summit Guardian, Hyjal Summit |
| *raid:* Legwraps of Gathering Flame (278970) | 60 | 72 | BoP | 44/15, 17 Int, 25 Sta, 1.0% crit | 52 | 63 | 29 | Umbrinoth, The Barrow Deeps |
| *raid:* Pants of Conviction (280922) | 60 | 72 | BoP | 19/19, 22 Int, 12 Spi, 23 Sta, 1.0% crit | 32 | 57 | 35 | Cache of the Warden, The Barrow Deeps {Raiments of Conviction} |

**feet**

| Item (id) | Lvl | ilvl | Bind | Healing/damage and stats | (a) | (b) | (c) at 60 | Source |
|---|---|---|---|---|---|---|---|---|
| Virtuous Sandals (226952) | 58~ | 60 | BoP | 20/7, 13 Int, 20 Spi, 2 mp5, 11 Sta | 30 | 62 | 10 | vendor Mokvar, Orgrimmar {Vestments of the Virtuous} |
| Ogreseer Tower Boots (13282) | 54 | 59 | BoP | 26/9, 13 Int, 13 Spi | 33 | 53 | 12 | Spirestone Lord Magus, Blackrock Spire |
| Mooncloth Boots (15802) | 51 | 56 | BoE | 24/8, 14 Int, 13 Spi | 31 | 52 | 12 | Tailoring  [Bolt of Runecloth (6), Mooncloth (4), Black Pearl (2), Run |
| Boots of the Full Moon (18507) | 57 | 62 | BoP | 26/9, 12 Int, 11 Spi, 12 Sta | 32 | 50 | 12 | Captain Kromcrush, Dire Maul |
| Faith Healer's Boots (22247) | 58 | 63 | BoP | 24/8, 12 Int, 12 Spi, 10 Sta | 31 | 49 | 11 | Warchief Rend Blackhand, Blackrock Spire |
| Virtuous Slippers (226959) | 58~ | 60 | BoP | 22/22, 16 Int, 10 Spi, 11 Sta | 29 | 48 | 26 | vendor Mokvar, Orgrimmar {Vestments of the Virtuous} |
| Premier Centurion's Silken Boots (273429) | 60 | 68 | BoP | 23/7, 12 Int, 11 Spi, 27 Sta | 29 | 47 | 10 | pvp rank gear {Warlord's Investiture} |
| Swarmtender's Footpads (275609) | 53 | 58 | BoE | 43/14, 10 Sta | 43 | 43 | 14 | Tailoring 295 [Bolt of Runecloth (5), Small Brilliant Shard, Essence o |
| Gilded Sandals (254107) | 50 | 55 | BoP | 31/11, 9 Int, 13 Sta | 34 | 38 | 13 | Tailoring 235 [Bolt of Runecloth (6), Heavy Silken Thread (4), Magenta |
| Treads of Conviction (273923) | 60 | 60 | BoE | 13/13, 12 Int, 11 Spi, 14 Sta, 0.9% hit | 19 | 37 | 27 | Tailoring 300 [Malleable Essence of Nature (3), Mooncloth (2), Bolt of {Raiments of Conviction} |
| Premier Centurion's Satin Boots (272570) | 60 | 68 | BoP | 20/20, 13 Int, 27 Sta | 24 | 30 | 23 | pvp rank gear {Warlord's Raiment} |
| *raid:* Sayaadstep Sandals (278556) | 60 | 70 | BoP | 37/13, 25 Int, 11 Spi, 12 Sta | 47 | 71 | 20 | Darlissa, The Barrow Deeps |
| *raid:* Footwraps of Serenity (278455) | 60 | 70 | BoP | 29/10, 11 Int, 18 Spi, 18 Sta, 1.0% crit | 40 | 66 | 23 | Council of Thorns, Hyjal Summit |
| *raid:* Blackthorne Boots (278501) | 60 | 75 | BoP | 37/12, 12 Int, 11 Spi, 12 Sta | 43 | 61 | 15 | Elder Minderel, Hyjal Summit |
| *raid:* Moonstep Slippers (278306) | 60 | 65 | BoP | 31/10, 14 Int, 7 mp5, 17 Sta | 39 | 60 | 14 | Anara Chillwind, Hyjal Summit |
| *raid:* Boots of Conviction (280914) | 60 | 70 | BoP | 29/10, 24 Int, 16 Sta | 36 | 48 | 16 | Tracker Stillwind, Hyjal Summit {Vestments of Conviction} |

**ring**

| Item (id) | Lvl | ilvl | Bind | Healing/damage and stats | (a) | (b) | (c) at 60 | Source |
|---|---|---|---|---|---|---|---|---|
| Warden's Signet of Resolve (275983) | 60 | 70 | BoP | 39/13, 15 Spi, 10 Sta | 43 | 58 | 13 | rep: The Watchers Exalted |
| Watcher's Signet of Resolve (275979) | 60 | 60 | BoP | 33/11, 13 Spi, 10 Sta | 36 | 50 | 11 | rep: The Watchers Revered |
| Band of Mending (22334) | 57 | 62 | BoP | 31/10, 7 Int, 6 Spi, 7 Sta | 35 | 44 | 12 | Balnazzar, Stratholme |
| Fordring's Seal (16058) | 60~ | 63 | BoP | 37/12, 6 Int, 5 Sta | 39 | 42 | 14 | quest In Dreams, Western Plaguelands |
| Blessed Band of Light (272407) | 60 | 65 | BoP | 31/10, 8 Spi, 10 Sta | 33 | 41 | 10 | vendor Pix Xizzix, Stranglethorn Vale |
| Tracker's Signet of Resolve (275974) | 60 | 68 | BoP | 26/9, 11 Spi, 10 Sta | 29 | 40 | 9 | rep: The Watchers Honored |
| Rosewine Circle (13178) | 55 | 60 | BoP | 24/8, 6 mp5 | 28 | 40 | 8 | Urok Doomhowl, Blackrock Spire |
| Warden's Signet of Brilliance (275982) | 60 | 70 | BoP | 18/18, 13 Sta, 1.0% crit | 21 | 23 | 28 | rep: The Watchers Exalted |
| Watcher's Signet of Brilliance (275977) | 60 | 60 | BoP | 15/15, 10 Sta, 1.0% crit | 18 | 20 | 25 | rep: The Watchers Revered |
| Rune Band of Wizardry (22339) | 58 | 63 | BoP | 13/13, 7 Sta, 1.0% hit | 13 | 13 | 25 | Lord Valthalak, Blackrock Spire |
| *raid:* Astraea's Promise (278498) | 60 | 75 | BoP | 40/13, 11 Int, 14 Spi, 10 Sta | 47 | 67 | 16 | Vaelorian, Hyjal Summit |
| *raid:* Votive Ring (278519) | 60 | 65 | BoP | 33/11, 10 Int, 11 Spi, 10 Sta | 39 | 55 | 14 | Bandalar, Summit Guardian, Hyjal Summit |
| *raid:* Darkened Apotheosis Signet (280213) | 60 | 72 | BoP | 40/13, 9 Int, 10 Sta | 43 | 47 | 15 | Valdrus Blackthorne, Hyjal Summit |
| *raid:* Ring of Violet Diamonds (278921) | 60 | 65 | BoP | 19/19, 10 Int | 22 | 27 | 22 | Amethrax, The Barrow Deeps |
| *raid:* Signet of Darkhallow (278981) | 60 | 72 | BoP | 16/16, 9 Int, 9 Sta, 1.2% hit | 19 | 23 | 33 | Cache of the Warden, The Barrow Deeps |

**trinket**

| Item (id) | Lvl | ilvl | Bind | Healing/damage and stats | (a) | (b) | (c) at 60 | Source |
|---|---|---|---|---|---|---|---|---|
| Royal Seal of Eldre'Thalas (18469) | 60~ | 62 | BoP | 22/7 | 22 | 22 | 7 | quest Holy Bologna: What the Light Won't Tell You, Dire Maul |
| Serenity Field (272439) | 60 | 65 | BoP | 21/7 | 21 | 21 | 7 | vendor Pix Xizzix, Stranglethorn Vale |
| Burst of Knowledge (11832) | 53 | 58 | BoP | 8 mp5 | 5 | 21 | 0 | Ambassador Flamelash, Blackrock Depths |
| Uther's Strength (11302) | 47 | 52 | BoE | 18/6 | 18 | 18 | 6 | World Drop |
| Weakness Analyzer (272438) | 60 | 65 | BoP | 18/18 | 18 | 18 | 18 | vendor Pix Xizzix, Stranglethorn Vale |
| Ankh of Life (1713) | 40 | 45 | BoE | 12 Spi | 3 | 16 | 0 | World Drop |
| Shard of the Splithooves (10659) | 57~ | 57 | BoP | 6 mp5 | 4 | 16 | 0 | quest Heroes of Old, Blasted Lands |
| Briarwood Reed (12930) | 55 | 60 | BoP | 15/15 | 15 | 15 | 15 | Jed Runewatcher, Blackrock Spire |
| Jewel of the Guard Captain (270225) | 51~ | 51 | BoP | 8/8, 0.5% crit | 10 | 10 | 13 | quest Job Opening: Guard Captain of Revantusk Village, The Hinterlands |
| *raid:* Shard of the Scale (17064) | 60 | 68 | BoP | 8 mp5 | 5 | 21 | 0 | Onyxia, Onyxia's Lair {Scale of the Gods} |
| *raid:* Inverted Stopwatch (278975) | 60 | 70 | BoP | 1.5% haste | 7 | 7 | 0 | Del'lynar's Effects, The Barrow Deeps |
| *raid:* Seed of Eternity (278208) | 60 | 65 | BoP | 10 Sta | 0 | 0 | 0 | Bandalar, Summit Guardian, Hyjal Summit |
| *raid:* Prism of Duality (278304) | 60 | 65 | BoP | 1.2% hit | 0 | 0 | 14 | Anara Chillwind, Hyjal Summit |
| *raid:* Old Gloomlurker Eye (278419) | 60 | 65 | BoP |  | 0 | 0 | 0 | Old Gloomlurker, Hyjal Summit |

**mainhand**

| Item (id) | Lvl | ilvl | Bind | Healing/damage and stats | (a) | (b) | (c) at 60 | Source |
|---|---|---|---|---|---|---|---|---|
| Premier High Warlord's Battle Mace (272681) | 60 | 68 | BoP | 180/60, 7 Int, 4 mp5, 14 Sta | 184 | 196 | 62 | pvp rank gear |
| Gift of the Elven Magi (13360) | 58 | 63 | BoP | 135/45, 10 Int, 7 Spi, 6 Sta | 140 | 152 | 48 | Balnazzar, Stratholme |
| Hammer of Revitalization (22315) | 56 | 61 | BoP | 131/43, 5 mp5, 5 Sta | 134 | 144 | 43 | Isalien, Dire Maul |
| Lorespinner (18491) | 57~ | 57 | BoP | 124/41, 6 Int, 5 Spi, 3 mp5, 5 Sta | 129 | 143 | 43 | quest Lethtendris's Web, Dire Maul |
| Masterwork Crimson Hammer (276404) | 55 | 60 | BoP | 127/42, 10 Spi, 10 Sta | 130 | 140 | 42 | Crimson Hammersmith, Stratholme |
| Charstone Dirk (17710) | 49 | 54 | BoP | 116/38, 11 Int, 2 mp5 | 120 | 130 | 41 | Princess Theradras, Maraudon |
| The Hammer of Grace (11923) | 52 | 57 | BoP | 124/41 | 124 | 124 | 41 | Dark Coffer [Secret Safe], Blackrock Depths |
| Hand of Edward the Odd (2243) | 57 | 62 | BoE | 90/90, 13 Int, 10 Spi | 96 | 113 | 93 | World Drop |
| Premier High Warlord's Spellblade (272683) | 60 | 68 | BoP | 96/96, 11 Int, 14 Sta, 0.5% crit | 101 | 107 | 104 | pvp rank gear |
| Mindfang (20214) | 55 | 60 | BoP | 88/88, 8 Sta, 1.0% crit | 91 | 93 | 98 | rep: The Defilers Exalted |
| *raid:* Matron's Call (278551) | 60 | 70 | BoP | 184/61, 5 Int, 11 Spi, 9 Sta | 188 | 202 | 62 | Onyxia, Onyxia's Lair |
| *raid:* Fang of the Forlorn (278223) | 60 | 70 | BoP | 184/61, 13 Spi, 14 Sta | 187 | 201 | 61 | Elder Minderel, Hyjal Summit |
| *raid:* Astralthorn Dagger (278454) | 60 | 70 | BoP | 98/98, 6 Sta | 98 | 98 | 98 | Council of Thorns, Hyjal Summit |
| *raid:* Dream's Divide (279513) | 60 | 62 | BoE | 90/90, 7 Int, 11 Sta, 1.0% hit | 92 | 96 | 104 | Trash, Hyjal Summit |

**offhand**

| Item (id) | Lvl | ilvl | Bind | Healing/damage and stats | (a) | (b) | (c) at 60 | Source |
|---|---|---|---|---|---|---|---|---|
| Lei of the Lifegiver (19312) | 55 | 60 | BoP | 37/12, 5 mp5, 11 Sta | 40 | 50 | 12 | vendor Grunnda Wolfheart, Alterac Valley |
| Penelope's Rose (15805) | 60~ | 61 | BoP | 22/7, 11 Int, 10 Spi | 28 | 44 | 10 | quest Kirtonos the Herald, Scholomance |
| Premier High Warlord's Tome of Mending (272686) | 60 | 68 | BoP | 18/6, 12 Int, 12 Spi, 12 Sta | 25 | 43 | 9 | pvp rank gear |
| Tome of Divine Right (22319) | 56 | 61 | BoP | 26/9, 6 Int, 4 mp5, 6 Sta | 30 | 41 | 11 | Mor Grayhoof, Blackrock Spire |
| Thaurissan's Royal Scepter (11928) | 55 | 60 | BoP | 22/7, 6 Int, 10 Spi, 7 Sta | 26 | 40 | 9 | Emperor Dagran Thaurissan, Blackrock Depths |
| Barkskin Baubles (274417) | 53 | 58 | BoP | 22/7, 10 Spi, 10 Sta | 24 | 35 | 7 | vendor Dala Fairmaw, Mount Hyjal |
| Yashiro's Spirit Bead (276336) | 60~ | 60 | BoP | 15/5, 12 Spi | 18 | 31 | 5 | quest Yashiro's Windwalk, Mount Hyjal |
| Brightly Glowing Stone (18523) | 58 | 63 | BoP | 29/10, 14 Sta | 29 | 29 | 10 | King Gordok, Dire Maul |
| Therazane's Touch (19315) | 55 | 60 | BoP | 29/29 | 29 | 29 | 29 | vendor Grunnda Wolfheart, Alterac Valley |
| Obsidian Bauble (18316) | 53 | 58 | BoP | 15/15, 9 Int, 0.5% crit | 19 | 25 | 22 | Pusillin, Dire Maul |
| Tome of Shadow Force (19309) | 55 | 60 | BoP | Shadow 31, 7 Sta | 0 | 0 | 31 | vendor Grunnda Wolfheart, Alterac Valley |
| *raid:* Despair's End (278405) | 60 | 70 | BoP | 33/11, 13 Int, 15 Sta | 37 | 43 | 14 | Nythus the Dreambound, Hyjal Summit |
| *raid:* Ancient Cornerstone Grimoire (17067) | 60 | 70 | BoP | 21/21, 14 Int, 7 Spi, 8 Sta | 27 | 41 | 25 | Onyxia, Onyxia's Lair |

**staff**

| Item (id) | Lvl | ilvl | Bind | Healing/damage and stats | (a) | (b) | (c) at 60 | Source |
|---|---|---|---|---|---|---|---|---|
| Taldramir, the Whispering Wood (266153) | 60 | 72 | BoP | 188/62, 40 Int, 16 Spi, 11 Sta | 204 | 241 | 72 |  |
| Bough of the World Tree (266152) | 60 | 70 | BoP | 184/61, 39 Int, 16 Spi, 11 Sta | 200 | 236 | 71 |  |
| Glowing Brightwood Staff (812) | 49 | 54 | BoE | 150/50, 29 Int, 9 Spi, 15 Sta | 161 | 185 | 58 | World Drop |
| Redemption (22406) | 56 | 61 | BoP | 131/43, 12 Spi, 12 mp5 | 141 | 178 | 43 | Cannon Master Willey, Stratholme |
| Staff of Metanoia (22394) | 57 | 62 | BoP | 135/45, 15 Int, 22 Spi, 15 Sta | 145 | 176 | 49 | Jandice Barov, Scholomance |
| Argent Crusader (13249) | 60~ | 62 | BoP | 135/45, 30 Int, 10 Spi, 6 Sta | 146 | 172 | 53 | quest The Argent Hold, Eastern Plaguelands |
| Quel'dorai Channeling Rod (18311) | 53 | 58 | BoP | 124/41, 18 Int, 8 Spi, 8 mp5, 8 Sta | 136 | 170 | 46 | Lethtendris, Dire Maul |
| Headmaster's Charge (13937) | 57 | 62 | BoP | 90/90, 20 Spi, 30 Sta | 95 | 116 | 90 | Darkmaster Gandling, Scholomance |
| Premier High Warlord's War Staff (272603) | 60 | 68 | BoP | 96/96, 18 Int, 37 Sta | 101 | 110 | 101 | pvp rank gear |
| Ironbark Staff (20220) | 55 | 60 | BoP | 88/88, 15 Int, 18 Sta, 2.0% crit | 99 | 110 | 112 | rep: The Defilers Exalted |
| *raid:* Twisted Bough of the World Tree (266151) | 60 | 65 | BoP | 176/58, 38 Int, 15 Spi, 10 Sta | 191 | 226 | 68 | Nythus the Dreambound, Hyjal Summit |
| *raid:* Gallowsbough (278664) | 60 | 70 | BoP | 184/61, 32 Int, 24 Sta, 1.5% crit | 198 | 217 | 84 | Khalith the Dreadspinner, The Barrow Deeps |
| *raid:* Key to the Kingdom (228166) | 60 | 70 | BoP | 98/98, 23 Int, 18 Spi, 22 Sta, 1.0% crit | 113 | 145 | 114 | Onyxia, Onyxia's Lair |
| *raid:* Parallax (278671) | 60 | 70 | BoP | 98/98, 25 Int, 4 mp5, 27 Sta, 2.0% haste | 118 | 138 | 104 | Del'lynar's Effects, The Barrow Deeps |
| *raid:* Soulrip Staff (278229) | 60 | 70 | BoP | 98/98, 19 Int, 28 Sta, 2.0% crit | 110 | 123 | 123 | Kathris, Hyjal Summit |

**wand**

| Item (id) | Lvl | ilvl | Bind | Healing/damage and stats | (a) | (b) | (c) at 60 | Source |
|---|---|---|---|---|---|---|---|---|
| Torch of Light (279246) | 60 | 65 | BoE | 17/6, 11 Spi | 20 | 31 | 6 | Enchanting 300 [Malleable Essence of Nature (2), Nexus Crystal, Large  |
| Wand of Eternal Light (22254) | 52 | 57 | BoP | 9/3, 6 Int, 2 mp5 | 12 | 19 | 5 | Dark Coffer [Secret Safe], Blackrock Depths |
| Bonecreeper Stylus (13938) | 57 | 62 | BoP | 11/11, 5 Int | 12 | 15 | 12 | Darkmaster Gandling, Scholomance |
| Oblivion's Touch (18761) | 57 | 62 | BoP | 9/9, 7 Int | 11 | 15 | 11 | Death Knight Darkreaver, Scholomance |
| Brilliant Wand (249385) | 55 | 60 | BoP | 9/9, 7 Int | 11 | 15 | 11 | Enchanting 275 [Greater Eternal Essence, Illusion Dust (3), Large Bril |
| Peacekeeper Wand (274655) | 43 | 48 | BoP | 4/4, 3 mp5 | 6 | 12 | 4 | Ruuzlu, Zul'Farrak |
| Ritssyn's Wand of Bad Mojo (22408) | 58 | 63 | BoP | 11/11, 5 Sta | 11 | 11 | 11 | Baron Rivendare, Stratholme |
| Skul's Ghastly Touch (13396) | 55 | 60 | BoP | Shadow 14 | 0 | 0 | 14 | Skul, Stratholme |
| *raid:* Sorrow's Reflection (278667) | 60 | 70 | BoP | 24/8, 4 Sta, 0.5% crit | 26 | 26 | 13 | Well of Sorrow, The Barrow Deeps |
| *raid:* Wand of Pale Light (278305) | 60 | 70 | BoP | 24/8, 11 Sta | 24 | 24 | 8 | Anara Chillwind, Hyjal Summit |
| *raid:* Wand of Forgotten Wails (278226) | 60 | 70 | BoP | 14/14, 7 Int, 5 Sta | 16 | 20 | 16 | Old Gloomlurker, Hyjal Summit |
