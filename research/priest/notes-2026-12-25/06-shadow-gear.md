# 06 — Shadow priest gear, WoW: Forever (levels 52-60 questing and pre-raid at 60)

Researched 2026-12-25 for Edgarr (Undead Priest 52, Shadow questing / Holy dungeons, Tailoring 231, Enchanting 225).

## READ THIS FIRST: how far the verification got

**The shared WebFetch budget ran out (100 calls/hour across all agents) after 13 successful fetches.** I got the guide
lists (Method, Icy Veins incl. its full "other options" tables, Timesaver BiS + leveling, RankedBoost, wowtbc.gg) and
one Method itemization article, but only **two** Wowhead Forever tooltips (Robe of Winter Night, Netherpearl Cuffs).
Every other stat line in this file is therefore **NOT tooltip-checked**. I did not fill gaps from Classic.

What I could check without the web, from our own data (grade "OWN"):
- `ds/static/items.jsonl` + `ds/static/client/items.jsonl` (Forever client/API item table): item id, item level,
  **required level**, **binding** (bd 1 = pickup, 2 = equip), quality. No stats in that table.
- `ds/static/recipes.jsonl` (Forever recipe table): reagents.
- `ds/daily/114/2026-12.csv`: house 114 median-of-minimum price and quantity on Dec 23.
- `ds/ledger`, `ds/sync`: suffix names on items he has owned.

Grades: A = Wowhead Forever tooltip / Blizzard; OWN = our Forever item/recipe/price tables or his synced data;
B = Forever guide/database; C = forum/video. "checked" = confirmed on A or OWN; "unchecked" = guide claim only.

Not read at all (budget): mobalytics (site error), warcrafttavern Forever shadow guide, wow.gg, Icy Veins shadow
leveling page, conquestcapped wand progression, timesaver "priest leveling weapons", destructoid "how does spell power
work in WoW Forever", metaforge wand database. A fetch queue is at the end.

---

## 1. Confirmed facts

### 1a. Tooltips read (grade A)
| Item | id | Slot | Req | Bind | Stats (Forever tooltip) | Source | House 114, Dec 23 |
|---|---|---|---|---|---|---|---|
| Robe of Winter Night | 14136 | chest (rare, il 57) | 52 | BoE | 81 armor, +12 Int, **+40 Shadow damage, +40 Frost damage** (school-specific lines, no healing) | Tailoring 285; pattern BoP drop | **44.95g**, 47 listed |
| Netherpearl Cuffs | 254067 | wrist (rare, il 50) | 45 | **BoP** | 31 armor, +7 Sta, +7 Int, +5 Spi, **+13 Shadow damage** | his own Tailoring 205; pattern 60 Merchant's Favor | not tradeable |

URLs: https://nether.wowhead.com/forever/tooltip/item/14136 (stored copy Dec 20), .../254067. The fetch tool paraphrased
the Equip lines ("increases Shadow spell and effect damage by up to 40"); exact wording still to be read in game.

Netherpearl Cuffs confirms our note "Netherpearl/Black = Shadow" for one piece, and confirms the Favor set is
**bind on pickup**: it cannot go on an Auctionator list; he crafts it.

### 1b. Required level, binding, price (grade OWN; stats NOT checked)
**The "Black"/Netherpearl Favor shadow set — all BoP, self-craft only**
| Item | id | Slot | Req | il | Tailoring (orange) | Pattern | Reagents (recipes.jsonl) |
|---|---|---|---|---|---|---|---|
| Black Slippers | 254007 | feet | 30 | 35 | ? (left out of our yaml) | ? | 8 Bolt of Mageweave, 4 Heavy Silken Thread, 2 Magenta Dye, 2 Cerulean Dye, 2 Black Pearl |
| Black Handwraps | 254027 | hands | 35 | 40 | 165 | 60 Merchant's Favor | 12 Bolt of Mageweave, 4 HST, 2 Magenta, 1 Cerulean, 4 Black Pearl |
| Black Cord | 254043 | waist | 40 | 45 | 190 | pattern item 254044 (rare), source unknown | 28 Bolt of Mageweave, 4 HST, 6 Magenta, 4 Cerulean, 12 Black Pearl |
| Netherpearl Shoulders | 254055 | shoulder | 42 | 47 | 195 | 60 Merchant's Favor | 16 Bolt of Mageweave, 3 HST, 4 Magenta, 3 Cerulean, 8 Black Pearl, 2 Greater Nether Essence |
| Netherpearl Cuffs | 254067 | wrist | 45 | 50 | 205 | 60 Merchant's Favor | 18 Bolt of Mageweave, 3 HST, 6 Magenta, 4 Cerulean, 10 Black Pearl, 4 Greater Nether Essence |
| Black Waistcord | 254087 | waist | 47 | 52 | 215 | 60 Merchant's Favor | 8 Bolt of Runecloth, 4 HST, 8 Magenta, 5 Cerulean, 12 Black Pearl |
| Black Gloves | 254101 | hands | 50 | 55 | 235 | pattern item 254102 (rare; drop per our gear.yaml note on the Gilded twin) | 8 Bolt of Runecloth, 4 HST, 4 Magenta, 4 Cerulean, 4 Black Pearl |
| Black Sandals | 254113 | feet | 50 | 55 | 235 | 90 Merchant's Favor (Honored, per the Gilded twin) | 10 Bolt of Runecloth, 4 HST, 10 Magenta, 6 Cerulean, 14 Black Pearl, 4 Pristine Leather |

Black Pearl was **0.12g each** (452-722 listed) on Dec 19-23, so the pearls are cheap; cloth and dyes are the cost.
Guides rate these well: Timesaver scores Netherpearl Cuffs 97%, Black Gloves 82%, Black Sandals 74%, Black Waistcord 66%
of its level-60 pre-raid BiS score (B, its own weights); Icy Veins puts Netherpearl Cuffs in "Affordable Pre-Raid BiS".
Stats of every piece except the Cuffs: **unchecked**.

**Tradeable (BoE) pieces a 52-58 can buy**
| Item | id | Slot | Req | il | Quality | Price Dec 23 (qty) | Stats | Note |
|---|---|---|---|---|---|---|---|---|
| Shadoweave Pants | 10002 | legs | 37 | 42 | green | 1.80g (20) | unchecked | trainer recipe, Tailoring 175 |
| Shadoweave Robe | 10004 | chest | 38 | 43 | green | 1.56g (28) | unchecked | trainer 180 |
| Shadoweave Gloves | 10023 | hands | 40 | 45 | green | 2.65g (19) | unchecked | trainer 190 |
| Shadoweave Shoulders | 10028 | shoulder | 42 | 47 | green | 3.01g (42) | unchecked | trainer 195 |
| Shadoweave Boots | 10031 | feet | 43 | 48 | green | 3.00g (21) | unchecked | trainer 200 |
| Shadoweave Mask | 10025 | head | 44 | 49 | green | 2.25g (63) | unchecked | pattern 10463 (BoE) |
| Felcloth Pants | 14107 | legs | 50 | 55 | green | 9.69g (47); 6.1-7.5g Dec 19-22 | unchecked | pattern vendor Moonglade (limited), Tailoring 230 |
| Felcloth Boots | 14108 | feet | 52 | 57 | green | 8.43g (36) | unchecked | pattern drop, 240 |
| Robe of Winter Night | 14136 | chest | 52 | 57 | rare | 44.95g (47) | **checked** (+40 Shadow, +12 Int) | 245/285 |
| Runecloth Cuffs | 254123 | wrist | 52 | 57 | green | 1.55g (247) | unchecked (Timesaver 76%) | pattern Pexmit, Mount Hyjal, 10g; Tailoring 250 |
| Felcloth Hood | 14111 | head | 53 | 58 | green | 3.80g (15) | unchecked (Timesaver 69%) | pattern drop, 245 |
| Maiden's Circle | 13001 | ring | 55 | 61 | rare | 67g (18) | unchecked | world drop; Method "alternative" |
| Felcloth Robe | 14106 | chest | 56 | 61 | green | 19g (12); 10g Dec 21-22 | unchecked (Timesaver 82%) | pattern drop, 260 |
| Mantle of the Timbermaw | 19050 | shoulder | 56 | 61 | rare | 316g (4) | unchecked (Timesaver 94%) | Timbermaw pattern, 290 |
| Felcloth Shoulders | 14112 | shoulder | 57 | 62 | green | 10.53g (47) | unchecked (Timesaver 80%) | pattern drop, 265 |
| Felcloth Gloves | 18407 | hands | 57 | 62 | rare | 60g (14) | unchecked | pattern drop, 280 |
| Gloves of Spell Mastery | 14146 | hands | 57 | 62 | epic | not priced here | unchecked | 295 |
| Belt of the Archmage | 18405 | waist | 57 | 62 | epic | not priced here | unchecked | 295; BiS waist on every list incl. raid |
| Compound Gloves | 287018 | hands | 47 | 52 | rare | 37.95g (7); 20-25g Dec 19-22 | unchecked | Alcaz Prison drop (Icy Veins) |
| Grove Subjugator's Blade | 287034 | 1H dagger | 55 | 60 | rare | 13.99g (12) | unchecked | Legashi demons, Blackmaw Hold (Icy Veins) |
| Umbral Crystal | 13029 | off-hand | 38 | 43 | rare | 3.00g (7) | unchecked | world drop; Icy Veins lists it as an off-hand option |
| Lady Maye's Pendant | 14558 | neck | 59 | 64 | epic | 335g (3) | unchecked | out of reach |
| Hand of Edward the Odd | 2243 | 1H mace | 57 | 62 | epic | 557g (7) | unchecked | out of reach |
| Fel Cape | 279269 | back | 60 | 65 | epic | 160g (4) | unchecked | Tailoring 300 (1 Malleable Essence of Nature, 1 Mooncloth, 5 Bolt of Runecloth); Timesaver's pre-raid BiS cloak |

**Random-suffix cloth greens that exist in Forever's item table, by required level (base item ids; all BoE)**
- Mystical (47-53): Belt 10180 r47, Cape 10174 r47, Bracers 10173 r48, Boots 10179 r49, Gloves 10176 r49, Headwrap 10175 r50,
  Mantle 10172 r50, Leggings 10177 r51, Armor 10181 r53, Robe 10178 r53, Orb 15938 r53.
- Councillor's (48-54): Cloak 10098 r48, Cuffs 10096 r49, Sash 10103 r49, Gloves 10099 r50, Boots 10095 r51, Circlet 10097 r52,
  Shoulders 10100 r52, Pants 10101 r53, Robes 10102 r54, Tunic 10104 r54, Scepter 15939 r54. **House price 1.1-1.6g each**
  (base item, any suffix; 19-58 listed).
- Elegant (52-57): Cloak 10212 r52, Belt 10216 r53, Bracers 10213 r53, Boots 10211 r54, Gloves 10214 r54, Circlet 10219 r55,
  Mantle 10210 r55, Leggings 10217 r56, Robes 10215 r57, Tunic 10218 r57, Scepter 15940 r57.
- High Councillor's (54-59): Cloak 10138 r54, Bracers 10136 r55, Sash 10144 r55, Boots 10137 r56, Gloves 10140 r56,
  Circlet 10139 r57, Mantle 10142 r57, Pants 10141 r58, Robe 10143 r59, Tunic 10135 r59, Scepter 15941 r59.
- Master's (56-60): Cloak 10249 r56, Belt 10255 r57, Bracers 10248 r57, Boots 10247 r58, Gloves 10251 r58, Hat 10250 r58,
  Mantle 10253 r58, Leggings 10252 r59, Robe 10254 r60, Vest 10246 r60, Rod 15942 r60. **House price 2.5-2.75g each**
  (base item, any suffix).
- Also present: Arachnidian (44-52), Bonecaster's (47-55), Highborne (46-54), Opulent (43-51), Celestial (49-56),
  Resplendent (50-58), Eternal (53-60). Which suffix families each base rolls in Forever: UNKNOWN.

Our house data does **not** record the suffix, so the prices above are "cheapest of any suffix", not the price of a
Shadow Wrath piece.

### 1c. Suffixes that exist in Forever (grade OWN: names on items in his own mail/bags/gear)
"of the Channeler" (Opulent Scepter, Abjurer's Boots/Gloves, Opulent Mantle), "of the Elder" (Glowstar Rod, Abjurer's Hood),
"of the Sorcerer" (Twilight Gloves, Furious Falchion), "of the Prophet" (Potent Cape), "of the Owl", "of the Defender",
"of the Knight", "of the Wolf", "of the Whale", "of Stamina".
"of Shadow Wrath" exists in Forever per Icy Veins (Dec 21) and Method (Dec 4): Master's Leggings/Boots/Mantle/Cloak of
Shadow Wrath, Tearfall Bracers of Shadow Wrath (grade B; the amounts are unchecked).
His addon reads a "healing" number from the tooltip (it also matches "damage and healing ... up to N" lines): Opulent
Scepter of the Channeler 5, Abjurer's Boots of the Channeler 6, Glowstar Rod of the Elder 3. So "of the Channeler" and
"of the Elder" each carry a healing or damage-and-healing line in Forever; which one is an in-game read (test 2).

### 1d. Wands: required level, binding, price (grade OWN; **DPS not checked for any wand**)
| Wand | id | Req | il | Bind | Source | House 114 Dec 23 |
|---|---|---|---|---|---|---|
| Wand of Allistarj | 13065 | 45 | 50 | BoE rare | world drop | 3.00g (5) |
| Ivory Wand | 15279 | 46 | 51 | BoE green (suffix) | world drop | 1.99g (40) |
| Stonegaze Wand | 282020 | 46 | 51 | BoE green | Forever item | 4.01g (2) |
| Wizard's Hand | 15280 | 48 | 53 | BoE green (suffix) | world drop | 2.20g (41) |
| Lesser Eternal Wand | 249232 | 49 | 54 | BoE green | Enchanting 245: 1 Lesser Eternal Essence, 1 Dream Dust, 1 Star Wood | 2.81g (37) |
| **Glowstar Rod (his, "of the Elder")** | 15281 | 52 | 57 | BoE green (suffix) | world drop | 4.46g (80) |
| Torch of Austen | 13004 | 53 | 58 | BoE rare | world drop | 3.40g (13) |
| Wand of Arcane Potency | 18338 | 54 | 59 | BoE rare | Dire Maul | 4.00g (11) |
| Satyr's Touch | 287036 | 54 | 59 | BoE rare | Forever item | 4.00g (28) |
| Dragon Finger | 15282 | 55 | 60 | BoE green (suffix) | world drop | 4.48g (83) |
| **Greater Eternal Wand** | 249237 | 55 | 60 | BoE green | Enchanting 275: 2 Greater Eternal Essence, 1 Illusion Dust, 1 Star Wood | **7.00g (27)**, down from 11g on Dec 19-21 |
| Dreadwhisper's Touch | 284070 | 55 | 60 | BoE green | Forever item | 11.00g (2) |
| Brilliant Wand | 249385 | 55 | 60 | **BoP** rare | Enchanting 275 (formula from rep, facts.md) : 1 Greater Eternal Essence, 3 Illusion Dust, 2 Large Brilliant Shard, 1 Star Wood | self-craft only |
| Wail of Death | 281600 | 56 | 61 | BoE green | Forever item | 7.00g (5) |
| Lunar Wand | 15283 | 59 | 64 | BoE green (suffix) | world drop | 7.30g (11) |
| Torch of Light | 279246 | 60 | 65 | BoE epic | Enchanting 300: 2 Malleable Essence of Nature, 1 Nexus Crystal, 6 Large Brilliant Shard, 5 Lesser Eternal Essence | 294g (6) |
| Felflick's Fire Flicker | 275837 | quest | 58 | BoP green | Mount Hyjal quest reward | n/a |
Not tradeable drops/quests named by guides (ids from Icy Veins/Timesaver): Woestave 20082 (Sunken Temple quest "Blood of
Morphaz"; RankedBoost: worn by 26% of level-60 shadow priests, small sample Dec 19), Lethtendris's Wand 18301 (Dire Maul
East), Oblivion's Touch 18761 (Scholomance, Death Knight Darkreaver), Bonecreeper Stylus 13938 (Gandling), Ritssyn's Wand
of Bad Mojo 22408 (Baron), Skul's Ghastly Touch 13396 (Skul, Stratholme live).

Because a wand's required level tracks its item level, the only wand step up from his Glowstar Rod (il 57) that he can
buy before 58 is the il 58-61 group at level 53-56. Whether any of them out-damages the Glowstar Rod is unchecked.

### 1e. Forever itemization rules (grade B, Method, Jurdi, Sept 15 2026, reporting Kris Zierhut's presentation)
https://www.method.gg/wow-forever/itemization-updates-in-world-of-warcraft-forever-expertise-spell-damage-more
- "Bonus Healing gear will now also have Spell Power on it, making it easier for healers to level up in the open world."
- "Stats such as Hit and Critical Strike Chance will now be applied to Melee Ranged and Spell Hit, instead of being separated."
- Pre-launch article; not re-checked against a live tooltip by me.

---

## 2. Answer to (6): is spell power unified? What works for both specs?

Not unified into one stat. Evidence, best first:
1. School-specific lines exist (A): Robe of Winter Night gives Shadow and Frost damage only; Netherpearl Cuffs Shadow only.
   These give **nothing** to healing.
2. Healing items carry a smaller damage part (B, three agreeing sources): Method's Sept 15 article above; our
   `research/coach-2026-12-14/facts.md` (Truefaith Vestments "+73 healing (and +25 spell damage/healing)"; necklace
   Healing Power "+11 heal/+4 dmg", from metaforge/warcraft.wiki.gg); and the addon's tooltip parser comment in
   `addon/WowGold/Character.lua` ("Increases healing done by up to 44 and damage done by up to 15"). The ratio in those
   three examples is about one third (25/73, 4/11, 15/44). Not read on a Wowhead tooltip by me this session.
3. Generic "damage and healing" items/consumables exist (A per BRIEF; B Timesaver): Wizard Oil +24 spell damage/healing;
   Brilliant Wizard Oil "spell damage and healing up to 36"; enchants named "Spell Power"/"Greater Spellpower (+16)".
4. Damage-only lines also exist (B, Timesaver quoting the tooltip): Flask of Supreme Power "Increases damage done by
   magical spells and effects by up to 150".

So, for one set of bags serving both specs:
| Kind of bonus | Shadow | Holy |
|---|---|---|
| "damage and healing ... up to X" (generic spell power; "of the Sorcerer"-type, Spell Power enchants, Wizard Oil) | full X | full X |
| "healing ... up to X (and damage up to ~X/3)" (his current gear) | about a third | full X |
| "Shadow spell damage up to X" (Winter Night, Netherpearl/Black, Shadow Wrath, Shadoweave if so worded) | full X | **zero** |
| Int, Spi, Sta, crit, hit | both (Spiritual Guidance: 25% of Spirit as healing and damage, BRIEF) | both |

His current healing set (ledger sync of Dec 25: the addon's per-item "healing" numbers sum to 322) would be worth
roughly 107 spell damage in Shadow **if** the one-third rule holds on every piece. That is what a shadow piece has to
beat per slot: e.g. Charstone Dirk 116 healing ≈ 39 damage. Wrist: the ledger reads 29 "healing" on his Devout Bracers
(enchant id 907) while gear.yaml lists the bare item at 11, so the bracer is worth about 4-10 damage in Shadow against
Netherpearl Cuffs' 13 Shadow; read the bracer tooltip before crafting for that slot.

---

## 3. Guide lists (grade B; item stats unchecked unless marked)

### 3a. Pre-raid BiS at 60, per slot, as each guide gives it
| Slot | Method (Amaxagon, updated Dec 4, patch 1.60.1) | Icy Veins "Complete" (Anshlun, Dec 21) | Icy Veins "Affordable" | Timesaver (Dec 21, own weights) | RankedBoost (Dec 15-19; % = share worn) |
|---|---|---|---|---|---|
| Head | Virtuous Cowl 226957 (T0.5 part 4); alt Spellweaver's Turban | Spellweaver's Turban 22267 (Drakkisath, UBRS) | same | Spellweaver's Turban (22%) | Spellweaver's Turban 29% |
| Neck | Nacreous Shell Necklace 22403 (Cannon Master Willey); alt Orb of the Darkmoon 19426 | Nacreous Shell Necklace | same | Orb of the Darkmoon (1200 tickets); Nacreous 94% | Nacreous 21% |
| Shoulder | Virtuous Mantle 22082 (T0.5 part 3); alt Master's Mantle of Shadow Wrath 10253 | Virtuous Epaulets 226955 | Mantle of the Timbermaw 19050 | Mantle of Conviction 273922 (crafted); Timbermaw 94% | Virtuous Epaulets 13% |
| Back | Arcanoweave Cloak 272411 (75 Reals); alt Master's Cloak of Shadow Wrath 10249 | Arcanoweave Cloak | same | Fel Cape 279269 (Tailoring) | Arcanoweave Cloak 31% |
| Chest | Robe of Winter Night 14136; alt Robes of Dark Summons 280057 (Blackmaw Hold, Impaan) | Robe of Winter Night | same | Robes of Dark Summons (31%); Winter Night 98% | Robe of Winter Night 24% |
| Wrist | Virtuous Wraps 226953 (T0.5 part 1); alt Sublime Wristguards 18497 | Tearfall Bracers of Shadow Wrath 13409 (The Unforgiven) | Netherpearl Cuffs 254067 | Sublime Wristguards; Netherpearl Cuffs 97% | Virtuous Wraps 22% |
| Hands | Virtuous Hands 226958 (part 2); alt Felcloth Gloves 18407 | Gloves of Spell Mastery 14146 | Felcloth Gloves | Felcloth Gloves; Spell Mastery 95% | Felcloth Gloves 19% |
| Waist | Belt of the Archmage 18405; alt Ban'thok Sash 11662 | Belt of the Archmage | Ban'thok Sash | Belt of the Archmage; Ban'thok 78% | Ban'thok Sash 6% |
| Legs | Virtuous Leggings 226956; alt Skyshroud Leggings 13170 (Omokk) | Master's Leggings of Shadow Wrath 10252 | Leggings of Torment 22342 (Lord Valthalak) | Leggings of Torment; Pants of Conviction 273920 93% | Leggings of Torment 12% |
| Feet | Virtuous Sandals 22084; alt Omnicast Boots 11822 (Argelmach) | Master's Boots of Shadow Wrath 10247 | Omnicast Boots | Treads of Conviction 273923 (crafted); Omnicast 74%, Black Sandals 74% | (cut off) |
| Ring 1 | Eye of Orgrimmar 12545 (quest); alt Maiden's Circle 13001 | (Alliance ring) → Horde: Eye of Orgrimmar in its options | Rune Band of Wizardry 22339 (Valthalak) | Rune Band of Wizardry | Channeler's Ring 272406 11% |
| Ring 2 | Don Mauricio's Band of Domination 22433 (Gandling); alt Channeler's Ring 272406 (75 Reals) | Don Rodrigo's Band 21563 (Alterac Valley vendor) | Don Mauricio's Band | Don Mauricio's Band (13%) | — |
| Trinket 1 | Weakness Analyzer 272438 (125 Reals) | Weakness Analyzer | same | Horde: Jewel of the Guard Captain 270225 (he has it) | Eye of the Beast 36% |
| Trinket 2 | Eye of the Beast 13968 (quest For The Horde!); alts Briarwood Reed 12930, Draconic Infused Emblem 22268 | Eye of the Beast | same | Smolderweb's Eye 13213 | Weakness Analyzer 24% |
| Main hand | Mindfang 20214 (Arathi Basin Exalted); alts Scepter of the Unholy 13349 (Baron), Blade of the New Moon 18372 (Immol'thar) | Headmaster's Charge 13937 (staff, Gandling) | Scepter of the Unholy | Blade of the New Moon (17%); Scepter of the Unholy 97% | Blade of the New Moon 8% |
| Off hand | Tome of Shadow Force 19309 (Alterac Valley Exalted); alt Spirit of Aquementas 11904 | — | Obsidian Bauble 18316 (Pusillin, DM East) | Book of the Dead 13353 (1.7%); Obsidian Bauble 84% | Book of the Dead 3% |
| Wand | — | Skul's Ghastly Touch 13396 | same | Torch of Light 279246 (Enchanting); Ritssyn's 87%, Bonecreeper 86%, Oblivion's Touch 85% | Woestave 26% |

Reals vendor (Pix Xizzix, Booty Bay; Icy Veins): Arcanoweave Cloak 272411 (75), Channeler's Ring 272406 (75),
Magician's Cord 272393 (100), Weakness Analyzer 272438 (125). Our table confirms Channeler's Ring and Weakness
Analyzer are req 60, BoP (OWN).

Enchants named for shadow (B): weapon Spell Power (Timesaver "+30"), 2H Spellblasting, off-hand Wisdom (+6 Int +5 Spi),
head/legs Arcanum of Focus 18330, neck Spell Power, bracer Greater Spellpower (+16), gloves **Shadow Power (+20 Shadow)**,
chest Major Intellect (+10 Int), Mystic Rugged Armor Kit 252487 on chest/gloves/boots, boots Speed/Spirit.
Our recipe table (OWN) has the reagents: Gloves - Shadow Power = 3 Nexus Crystal, 10 Large Brilliant Shard, 6 Essence
of Undeath; Bracer - Greater Spellpower = 3 Greater Eternal Essence, 9 Illusion Dust, 12 Essence of Undeath, 2 Purple
Lotus; Necklace - Spell Power = 5 Greater Nether Essence, 3 Large Radiant Shard, 8 Dream Dust, 4 Cerulean Dye, 4 Magenta
Dye (skill 210, vendor per facts.md: **he can learn this one now at 225**).

### 3b. Leveling gear 45-60 (Timesaver leveling page, "data checked 13 November 2026": stale, no stats shown)
| Slot | Level 50 | Level 55 |
|---|---|---|
| Head | Bad Mojo Mask 9470 (Zul'Farrak) | Crimson Felt Hat 18727 (Stratholme, Barthilas) |
| Neck | Jarkal's Enhancing Necklace 7888 (Horde quest, Uldaman) | Courier's Clasp 279833 (quest "Thrall Needs to Know", Alcaz Prison) |
| Shoulder | Kentic Amice 11624 (BRD, Gerstahn) | same |
| Back | Spritecaster Cape 11623 (BRD, Houndmaster Grebmar) | same |
| Chest | Singed Cloth Robe 270113 (quest WANTED: Overseer Maltorius, Searing Gorge; BoP, il 50 OWN) | Robes of Dark Summons 280057 (Blackmaw Hold, Impaan) |
| Wrist | Bloodband Bracers 11469 (Horde quest, STV) | Manacle Cuffs 11962 (quest The Love Potion, BRD) |
| Hands | Prisoner Handwraps 275021 (quest, Riverglades) / Ephemeral Grips 273034 | Gloves of Shadowy Mist 18306 (DM East, Zevrim) |
| Waist | Ban'thok Sash 11662 (BRD) | same |
| Legs | Shadecaster's Leggings 274999 (Krol'dok Stronghold, Zarmok) | Haunting Specter Leggings 11929 (BRD, Hate'rel) |
| Feet | Southsea Mojo Boots 20641 (quest Southsea Shakedown, Tanaris) | Omnicast Boots 11822 (BRD, Argelmach) |
| Rings | Cyclopean Band 11824 (BRD), Brainlash 6440; Horde 45: Bloodmaster's Ring 275043 (he has it) | Ring of Demonic Guile 18314 (DM East, Alzzin), Cyclopean Band |
| Trinkets | Jewel of the Guard Captain 270225 (he has it), Zarla's Snack Pouch 276744 (Alcaz Prison, Blazeroar) | same |
| Main hand | Blade of Eternal Darkness 17780 (Maraudon, Princess Theradras) | Energetic Rod 18321 (DM East, Alzzin) |
| Off hand | Mordresh's Lifeless Skull 10770 (Razorfen Downs) | Obsidian Bauble 18316 (DM East, Pusillin) |
| Wand | Woestave 20082 (quest Blood of Morphaz) | Lethtendris's Wand 18301 (DM East) |

### 3c. Published stat priorities / weights (7)
| Source | Text | Note |
|---|---|---|
| Method (Dec 4) | "Hit Chance (to Cap) > Spell Damage > Crit Chance > Intellect > Spirit"; "we get 5% hit chance from Shadow Focus"; DoTs can crit; Shadowform "buffs our Critical Strike Damage bonus by 100%" | no cap number given |
| Timesaver (Dec 21) | "Hit (17%) > Spell Crit > Spell Damage (Shadow) > Intellect > Spirit > Stamina"; "The weights are our own" | numeric weights not published; scores only as % of BiS |
| RankedBoost (Dec 15) | "Hit, Haste, Shadow Damage, Spell Damage, Spell Power, Critical Strike" | lists Haste, which no other Forever source mentions for level 60 gear: reads machine-made, discount |
| Icy Veins | none on the gear page (separate stat page not read) | |
No source publishes numeric stat weights (points of damage per stat). These are raid orderings; for solo questing
against same-level mobs hit matters far less (no source states Forever's miss table).

---

## 4. Deliverables

### (1) Auctionator shopping list, level 52-58 (names exactly as the house lists them)
Search terms (Auctionator matches by name; suffixes are part of the name):
```
Robe of Winter Night
Felcloth Pants
Felcloth Boots
Felcloth Hood
Felcloth Robe
Felcloth Shoulders
Runecloth Cuffs
Shadoweave Mask
Shadoweave Shoulders
Shadoweave Boots
Shadoweave Gloves
of Shadow Wrath
of the Sorcerer
Umbral Crystal
Greater Eternal Wand
Torch of Austen
Satyr's Touch
Wand of Arcane Potency
Grove Subjugator's Blade
```
"of Shadow Wrath" and "of the Sorcerer" as bare search terms list every such green; filter to Cloth / level 48-58
(Councillor's 48-54, Mystical 47-53, Elegant 52-57, High Councillor's 54-59, Master's 56-60 are the bases in the
level range). What "of the Sorcerer" gives in Forever is not checked (test 2); if it is Sta/Int + generic spell
damage-and-healing it is the one green family that serves both specs.

With under 1g, nothing here is buyable today except by selling first. Order of value per gold **cannot be computed
yet** because only the Robe's stats are checked: the Robe (+40 Shadow, 45g) is far out of reach; Felcloth and
Shadoweave stats must be read first (fetch queue). Do not buy from this list on guide rank alone.

### (4) What he can craft himself (Tailoring 231 now)
- **Now, patterns from Merchant's Favor (Durotar Supply and Logistics):** Netherpearl Shoulders (195; req 42), Netherpearl
  Cuffs (205; req 45; **+13 Shadow, 7/7/5 checked**), Black Waistcord (215; req 47). Black Pearl 0.12g each. Each costs
  60 Favor: he must hold the Favor and the standing (gear.yaml lists the Nethergeld/Gilded twins at Friendly, 60 Favor).
- **At 235:** Black Gloves (pattern is a drop, item 254102) and Black Sandals (90 Favor; needs 4 Pristine Leather; he
  skins). Both req 50.
- Shadoweave (trainer, 175-200): Shadow Silk was 0.10g each (858 listed); Pants 3 bolts + 2 silk; Robe 3 + 2; Gloves
  5 + 5; Shoulders 5 + 4; Boots 6 + 6 + 2 Thick Leather. Cheaper to make than buy (1.5-3.5g) if the stats are worth it
  (unchecked; req 37-44, likely behind his level-45-57 blues).
- 230-300 shadow recipes and where the pattern comes from (our tailoring.yaml, from Timesaver's profession page):
  Felcloth Pants 230 (vendor Lorelae Wintersong, Moonglade, 1g60s, limited): 5 Bolt of Runecloth, 4 Felcloth;
  Felcloth Boots 240 (drop): 6 bolts, 4 Felcloth, 4 Rugged Leather; Felcloth Hood 245 (drop): 5 bolts, 4 Felcloth;
  Robe of Winter Night 245 (drop, BoP pattern 14493): 10 bolts, 12 Felcloth, 4 Essence of Undeath, 4 Essence of Water;
  Runecloth Cuffs 250 (Pexmit, Mount Hyjal, 10g); Felcloth Robe 260 (drop): 8 bolts, 8 Felcloth, 4 Demonic Rune;
  Felcloth Shoulders 265 (drop): 7 bolts, 6 Felcloth, 4 Demonic Rune, 4 Rugged Leather; Felcloth Gloves 280 (drop, BoP
  pattern 18415): 12 bolts, 20 Felcloth, 6 Demonic Rune, 8 Essence of Undeath; Mantle of the Timbermaw 290 (Meilosh,
  Felwood, 4g, Timbermaw rep): 5 Mooncloth, 5 Essence of Earth, 5 Living Essence, 2 Ironweb Spider Silk; Belt of the
  Archmage 295 (drop): 16 bolts, 8 Ghost Dye, 8 Mooncloth, 10 Essence of Water, 10 Essence of Fire, 4 Large Brilliant
  Shard, 6 Rune Thread, 10 Viridian Dye; Gloves of Spell Mastery 295 (drop): 10 bolts, 8 Mooncloth, 8 Ghost Dye,
  4 Golden Pearl, 4 Huge Emerald, 6 Enchanted Leather, 10 Viridian Dye; Robe of the Void 295 (drop; 40 Felcloth,
  20 Demonic Rune...); Fel Cape 300 (1 Malleable Essence of Nature, 1 Mooncloth, 5 bolts); Mantle/Treads of Conviction
  300 (Aisarra Nightmeadow, Mount Hyjal: 3 Malleable Essence of Nature, 2 Mooncloth, 16 bolts, 8 Rune Thread),
  Pants of Conviction 300 (5 / 3 / 22 / 8). Felcloth was 1.18g each on Dec 23.
- Note the Conviction pieces: Timesaver lists Mantle/Treads/Pants of Conviction as "Crafted, Tailoring" pre-raid shadow
  pieces, while Icy Veins lists the same ids (273922, 273923, 273920) as raid token pieces (Kathris, Tracker Stillwind,
  Sonya Darkhallow). Our facts.md has Pauldrons of Conviction as a crafted BoE Priest Tier 1 **healing** piece. See
  Contradictions.

### (2) Wands: see table 1d. Decision-relevant points
- His Glowstar Rod is il 57 (req 52). Tradeable candidates above it: Torch of Austen (req 53, 3.40g), Satyr's Touch and
  Wand of Arcane Potency (req 54, 4g), Dragon Finger / Greater Eternal Wand (req 55, 4.5g / 7g), Lunar Wand (59, 7.3g).
- Greater Eternal Wand is his own Enchanting recipe at 275 (trainer). He is at 225/225 until he trains Artisan in
  Uldaman, so today it is a buy, not a craft. Price fell from 11g to 7g Dec 21-23.
- Brilliant Wand (req 55) is BoP: only an enchanter gets one. That makes it a reason to push Enchanting to 275.
- DPS, school and any spell-damage/healing line on each: unchecked. Schools matter: a Shadow-damage wand gains from
  Shadow talents/Shadowform only if Forever applies them to wands (UNKNOWN in Forever).

### (3) Quests and drops 52-60 worth getting for shadow (grade B lists; stats unchecked)
Solo/quest: Eye of Orgrimmar 12545 (Royal Rescue chain; also in gear.yaml as a healing ring: +18 healing, +7 Int),
Courier's Clasp 279833 (Thrall Needs to Know), Woestave 20082 (Blood of Morphaz, Sunken Temple), Spirit of Aquementas
11904 (Un'Goro; gear.yaml: +21 healing), Felflick's Fire Flicker 275837 (Mount Hyjal quest wand), Jereman's Bauble
275738 (Mount Hyjal; Timesaver 85%; gear.yaml: +15 healing, 11 Int, 7 Spi), Eye of the Beast 13968 (For The Horde!,
UBRS), Manacle Cuffs 11962 (The Love Potion, BRD), Shroud of the Exile (In Dreams; Timesaver 73%), Cap of the Scarlet
Savant 12752 (Blackrock Spire quest), Infernal Lasso 219345, Royal Seal of Eldre'Thalas (priest DM quest).
Dungeons (he runs these as Holy anyway): BRD — Ban'thok Sash, Omnicast Boots, Kentic Amice, Spritecaster Cape,
Cyclopean Band, Haunting Specter Leggings, Burst of Knowledge; DM East — Gloves of Shadowy Mist, Ring of Demonic
Guile, Energetic Rod, Obsidian Bauble, Lethtendris's Wand; Alcaz Prison — Zarla's Snack Pouch, Compound Gloves (BoE);
Blackmaw Hold — Robes of Dark Summons, Grove Subjugator's Blade (BoE); Stratholme — Crimson Felt Hat, Nacreous Shell
Necklace, Scepter of the Unholy, Tearfall Bracers, Skul's Ghastly Touch, Book of the Dead, Thuzadin Sash,
The Postmaster's Seal; Scholomance — Don Mauricio's Band, Dark Advisor's Pendant 18691, Witchblade 13964, Burial Shawl
18681, Necropile Cuffs, Band of the Damned, Headmaster's Charge, Alanna's Embrace 13314; LBRS/UBRS — Skyshroud
Leggings, Hands of Power 13253, Smolderweb's Eye, Spellweaver's Turban, Leggings of Torment, Rune Band of Wizardry,
Briarwood Reed, Tome of the Lost 22253, Mastersmith's Hammer 18048; DM North/West — Sublime Wristguards, Blade of the
New Moon, Rod of the Ogre Magi, Robe of Everlasting Night, Amplifying Cloak.

### (5) Pre-raid BiS at 60: see 3a. Where the lists agree (3 or more of 5)
Head Spellweaver's Turban; neck Nacreous Shell Necklace; chest Robe of Winter Night (or Robes of Dark Summons); waist
Belt of the Archmage (cheap alt Ban'thok Sash); hands Felcloth Gloves; back Arcanoweave Cloak (75 Reals); trinkets
Weakness Analyzer (125 Reals) + Eye of the Beast; ring Don Mauricio's Band; legs Leggings of Torment. Weapon, wand,
shoulders, wrists and feet differ by guide. He plans to raid as a healer, so most of this is optional.

---

## 5. Contradictions
| Topic | Source A | Source B | Better supported |
|---|---|---|---|
| Ban'thok Sash drops from | Method, Timesaver, RankedBoost: Ok'thor the Breaker (BRD arena) | Icy Veins: High Justice Grimstone | 3 vs 1; unresolved (arena event either way) |
| Book of the Dead drops from | Timesaver: Grand Crusader Dathrohan 1.7%; RankedBoost: Balnazzar | Icy Veins: "Defias Knuckleduster, Stratholme Living" | unresolved |
| T0.5 shadow set names/ids | Method: Virtuous Cowl 226957, Wraps 226953, Hands 226958, Leggings 226956, but Mantle 22082 and Sandals 22084 (old ids) | Icy Veins: Virtuous Epaulets 226955, Slippers 226959, Gown 226960 | Icy Veins is newer (Dec 21) and consistent; our client table only has placeholder names for 2269xx. Unresolved |
| Ironbark Staff id | Method 20069 | Icy Veins 20220 | unresolved; PvP item, irrelevant to him |
| Conviction pieces | Timesaver: "Crafted, Tailoring" (pre-raid) | Icy Veins: raid token drops | Our recipe table has Mantle/Treads/Pants of Conviction as Tailoring 300 crafts with Malleable Essence of Nature (a raid material): both can be true (crafted from raid mats). Whether the crafted and token items are the same id: unresolved |
| Best pre-raid wand | Timesaver: Torch of Light | Icy Veins: Skul's Ghastly Touch; RankedBoost wear data: Woestave | no DPS checked; unresolved |
| Stat order | Method: hit > spell damage > crit | Timesaver: hit > crit > spell damage | Method names an author and a Forever mechanic (DoT crits, Shadowform crit damage); neither gives numbers |
| Netherpearl Cuffs reagents | `ds/static/recipes.jsonl` and tailoring.yaml: 18 Bolt of Mageweave, 10 Black Pearl, 4 Greater Nether Essence | `research/tailoring-2026-12-14/data/forever_tailoring_recipes.txt`: 10 bolts, 6 Black Pearl | tailoring.yaml says ours (recipes.jsonl) wins after the Dec 8 patch; read the recipe in game |
| Timesaver leveling page | dated Nov 13 | BiS page Dec 21 | leveling page predates the Dec 11/15 hotfixes and item buffs |

## 6. Unknown in Forever (not found in a Forever source this session; not filled from Classic)
- Stats of every item except Robe of Winter Night and Netherpearl Cuffs (incl. all Shadoweave, Felcloth, Black pieces,
  every wand's DPS, Arcanoweave Cloak, Weakness Analyzer, Virtuous set).
- What each suffix gives: of Shadow Wrath amounts by item level; of the Sorcerer / Channeler / Elder / Prophet stat mix;
  whether "of Sorcery"-style generic spell damage greens exist.
- Spell hit cap vs level 60 mobs and raid bosses; whether Timesaver's "17%" is a cap.
- Whether Shadow talents/Shadowform affect wand damage; whether hit/crit merging (Method, Sept 15) shipped as described.
- Exact wording/ratio of the damage part on healing items (the three examples suggest one third).
- Merchant's Favor/standing he currently holds; Black Slippers and Black Cord pattern sources.
- Numeric shadow stat weights: none published in the sources read.

## 7. Tricks and min-max details
- **Shadow-school gear is dead weight in Holy; generic and healing gear is not dead in Shadow.** For a broke dual-spec
  leveler the cheapest shadow gain is slots where his healing piece is weak in healing anyway (wrist is the first candidate: Netherpearl Cuffs, 13 Shadow + 7 Sta/7 Int/5 Spi, self-crafted; see the bracer
  caveat in section 2).
- Necklace - Spell Power (Enchanting 210, vendor formula) is within his 225 skill and, if worded "damage and healing",
  serves both specs on one neck piece; compare with Necklace - Healing Power (+11 healing / +4 damage) already in gear.yaml.
- Gloves - Shadow Power (+20 Shadow) needs Nexus Crystals: a level-60 raid-material enchant, not for now.
- The crafted BoP wand (Brilliant Wand) and the Favor shadow set are both locked to crafters: his two professions are
  exactly the two that make them.
- Greater Eternal Wand is trending down (11g → 7g in three days); wait for the level, not the price.
- Black Pearl at 0.12g makes the whole Black set's "special" reagent nearly free; the bolts (8-28 per piece) are the cost,
  and he farms cloth while questing.

## 8. In-game tests for Andrew (each takes under a minute)
1. Mouse over Charstone Dirk and Dreamweave Vest: copy the Equip line word for word. Does it read "healing done by up
   to X **and damage done by up to Y**"? That settles the one-third rule and what his healing set is worth in Shadow.
2. Mouse over Opulent Scepter of the Channeler, Abjurer's Boots of the Channeler and Glowstar Rod of the Elder: copy the
   green lines. That tells us what "Channeler" and "Elder" give. On the auction house, search "of the Sorcerer" and
   "of Shadow Wrath", filter Cloth 48-58, and read one tooltip of each.
3. Open Tailoring: is Netherpearl Cuffs / Netherpearl Shoulders / Black Waistcord learned or buyable (Favor held)? Read
   the reagent list of Netherpearl Cuffs (18 or 10 bolts?). Read the crafted item tooltips for Black Waistcord, Black
   Gloves, Black Sandals, Netherpearl Shoulders.
4. At the house, read the tooltips (DPS and Equip lines) of Greater Eternal Wand, Torch of Austen, Satyr's Touch, Wand of
   Arcane Potency, Dragon Finger; compare DPS with Glowstar Rod.
5. Read Felcloth Pants/Boots/Hood and Shadoweave Mask/Shoulders tooltips at the house (Shadow damage amount, Int/Sta).
6. Character sheet in Shadowform: note spell hit and crit before and after equipping any melee "+hit" item, to confirm
   the merged hit stat.

## 9. Fetch queue for the next session (in value order)
Tooltips `https://nether.wowhead.com/forever/tooltip/item/<id>`: 249237, 249385, 13004, 287036, 18338, 15282, 15281,
254087, 254101, 254113, 254055, 14107, 14108, 14111, 14106, 14112, 18407, 10025, 10028, 10031, 10023, 254123, 13029,
10252 (does the tooltip list the random enchant?), 272411, 272438, 272406, 272393, 280057, 11662, 11822, 20082, 18301,
17710 (healing wording), 279833, 275837.
Pages: conquestcapped.com/guides/wow-forever/wand-progression/ ; timesaver.gg/blog/wow-forever-priest-leveling-weapons ;
destructoid.com/how-does-spell-power-work-in-wow-forever/ ; icy-veins.com/wow-forever/shadow-priest-leveling ;
warcrafttavern.com/forever/guides/shadow-priest/ ; metaforge.app/wow-forever/database/weapons?sub=Wands ;
method.gg/wow-forever/list-of-all-consumables-and-enchants-in-wow-forever ; Icy Veins shadow stat priority page.

## Sources read
- https://www.method.gg/wow-forever/class-guides/shadow-priest/bis-gear-and-stats (Amaxagon, updated Dec 4 2026) B
- https://www.icy-veins.com/wow-forever/shadow-priest-ranged-dps-pve-gear-best-in-slot (Anshlun, Dec 21 2026) B
- https://timesaver.gg/tools/wow-forever/bis/priest/shadow (Dec 21 2026) B
- https://timesaver.gg/tools/wow-forever/leveling-gear/priest/shadow (data checked Nov 13 2026) B, stale
- https://rankedboost.com/world-of-warcraft/forever/bis-list/priest/shadow/ (Dec 15-19 2026) B, partly machine-made
- https://wowtbc.gg/warcraftforever/bis-list/shadow-priest/ (undated; raid tier only) B
- https://www.method.gg/wow-forever/itemization-updates-in-world-of-warcraft-forever-expertise-spell-damage-more (Sept 15 2026) B
- https://nether.wowhead.com/forever/tooltip/item/14136 and /254067 A
- Own data: ds/static/items.jsonl, ds/static/client/items.jsonl, ds/static/recipes.jsonl, ds/daily/114/2026-12.csv,
  ds/ledger/inventory.json, ds/sync/acct-*/WowGold.lua, wowgold/config/professions/tailoring.yaml,
  wowgold/research/coach-2026-12-14/facts.md
