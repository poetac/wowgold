# suffixes: random-suffix greens in Forever (agent `suffixes`, 2026-12-25)

Scratch: `/home/user/gaps/work/suffixes/` (`build.py` -> `rows.json` every priest-usable suffix item x suffix with its
stats; `auc_decode.py`, `price.py` -> `prices.json` 7-day prices per item x suffix). Nothing was written to the
repositories. Web: 2 of 6 fetches used.

## 0. The three things that change

1. **Every suffix is now known exactly** (game data, confirmed by two Forever web pages and by his own three greens).
   "of Healing" is pure healing plus a third as spell damage. Channeler, Elder, Prophet are mixed-stat suffixes
   (table 1.2). Only Channeler and Defender are new to Forever; "of Restoration" and "of Sorcery" do not exist.
2. **Suffix greens CAN be priced, today, from his own data.** The Blizzard snapshots cannot tell suffixes apart, but
   his Auctionator price database (uploaded by the Mac sync to the `sync-auctionator` release) keeps one price series
   per item per suffix: 52,331 gear series. The importer throws the suffix away. I decoded it.
3. **"of Healing" at required level 50-55 is cheap (2.5-5g a piece for 40-57 healing) and beats the Earthenweave
   plan on healing; "of Shadow Wrath" is expensive (13-275g) and loses to Felcloth per gold.**

## 1. Findings table

### 1.1 The rule (SOURCED-GAME + SOURCED-SIM + MEASURED + SOURCED-WEB)

| Gap | Answer | Grade | Evidence |
|---|---|---|---|
| How a suffix stat is computed | stat = round-to-nearest(allocation x item's random points / 10000). The suffix is a bonus list on the item; one name has several bonus ids with different allocations (armor, rings, blues, weapons) | SOURCED-SIM (reading of game files) | `/home/user/sim/sim/core/database.go:742-746`; `.github/skills/wowsims-consumables-items/references/item-data.md` ("Random enchantments are bonus lists"); `db.json` `randomSuffixes[]` (269 rows, 49 names), `items[].randomSuffixOptions`, `items[].scalingOptions.0.randPropPoints` |
| Does the rule hold on his items | Yes, 3 of 3: Abjurer's Boots of the Channeler 15 pts x 0.3725 = 5.6 -> 6 (addon h=6); Opulent Scepter of the Channeler 14 pts -> 5 (h=5); Glowstar Rod of the Elder 8 pts -> 3 (h=3) | MEASURED | `sync/acct-*/WowGold.lua` gear entries `i=9936 h=6`, `i=15984 h=5`, `i=15281 h=3` (Dec 25 sync) |
| Does the rule match Forever web pages | Yes. Wowhead's Forever suffix guide (patch 1.60.1, updated 2026-12-08) gives, for a level 60 rare chest (34 points): Healing +75/+25 (34 x 2.2 = 74.8), Shadow Wrath +49 (34 x 1.43 = 48.6), Prophet 25 Int / 24 healing / 8 damage / 14 Spi, Elder 25 Int / 14 Spi / 13 damage and healing, Channeler 25 Sta / 14 Spi / 13, Magic +40, Concentration +14 mp5. All equal the database allocations | SOURCED-WEB (two pages, same numbers) | https://www.wowhead.com/forever/guide/item-suffixes-in-wow-forever ; https://wowforever.be/guides/item-suffixes/ |
| Random points by slot and item level (green) | head/chest/legs: 21 at il50, 23 at 53, 24 at 55-56, 25 at 57-58, 26 at 59-60, 27 at 61-62, 28 at 63-64, 29 at 65. shoulder/hands/waist/feet: 16 at 50-51, 17 at 52-54, 18 at 55-57, 19 at 58-59, 20 at 60-62, 21 at 63. back/wrist/neck/ring/off hand: 12 at 50-52, 13 at 53-55, 14 at 56-59, 15 at 60-63, 16 at 64-65. wand: 7 at 51-53, 8 at 57-60, 9 at 64. staff: 22 at 52, 23 at 54, 25 at 58, 26 at 60. one-hand mace/dagger: 9 at 53, 10 at 55, 11 at 62, 12 at 64. Item level = required level + 5 on these greens. A blue has more points (chest il65: 34) but uses lower-allocation bonus ids | SOURCED-GAME | `db.json` items with `randomSuffixOptions`, `scalingOptions.0.{ilvl,randPropPoints}` (998 items) |

### 1.2 What each caster suffix gives (allocation per random point; armor row = green cloth, cloak, off hand, wand)

| Suffix | Armor / off hand / wand (bonus id) | Green ring, neck | One-hand weapon (id) | Staff (id) | New in Forever? |
|---|---|---|---|---|---|
| of Healing | healing 2.20, spell damage 0.733 (12735) | **cannot roll** | healing 8.93, damage 2.98, Int 1.0 (12920) | healing 3.76, damage 1.25, Int 1.0 (12919) | changed: now carries a third as damage |
| of Shadow Wrath | Shadow damage 1.43 (12761) | **cannot roll** | cannot roll | cannot roll | unchanged |
| of Magic | damage and healing 1.17 (12734) | cannot roll | d&h 4.75, Int 1.0 (12917) | d&h 2.0, Int 1.0 (12918) | from TBC |
| of the Prophet | Int 0.727, healing 0.702, damage 0.234, Spi 0.411 (12749) | same | Int 0.76, healing 8.93, damage 2.98, Spi 0.507 (12913) | Int 0.76, healing 3.76, Spi 0.507 (12914) | from TBC |
| of the Hierophant | Sta 0.727, healing 0.702, damage 0.234, Spi 0.411 (12750) | same | Sta, healing 8.93, Spi (12916) | (12915) | from TBC |
| of the Physician | Sta 0.727, Int 0.411, healing 0.702, damage 0.234 (12748) | same | (12912) | (12911) | from TBC |
| of the Elder | Int 0.727, Spi 0.411, damage and healing 0.3725 (12746) | same | Int 0.76, Spi 0.507, d&h 4.75 (12908) | d&h 2.0 (12907) | from TBC |
| of the Channeler | Sta 0.727, Spi 0.411, damage and healing 0.3725 (12747) | same | (12910) | (12909) | **new in Forever** |
| of the Sorcerer | Int 0.727, Sta 0.411, damage and healing 0.3725 (12745) | same | (12906) | (12905) | from TBC |
| of the Owl | Int 0.667, Spi 0.667 (12720) | same | same | same | unchanged |
| of Spirit / of Intellect | 1.0 (12730 / 12729) | same | same | same | unchanged |
| of the Whale / Eagle | Sta 0.667 + Spi or Int 0.667 | same | same | same | unchanged |
| of Concentration | not on cloth | **mp5 0.40 (12738): 5 mp5 at il53-55, 6 at il56-65** | - | - | unchanged |
| of Arcane / Fiery / Frozen / Holy Wrath | that school 1.43 | no | no | no | Holy Wrath now at every level |

Grade SOURCED-GAME (`db.json randomSuffixes`, ids in the table) + SOURCED-WEB for the "new" column (Wowhead guide:
17 suffixes are new to the game data, 15 of them carried over from The Burning Crusade, only "of the Channeler" and
"of the Defender" are Forever's own; "of Blocking, Marksmanship, Restoration, Sorcery, Striking" no longer roll).
No suffix gives mp5 on cloth. Weapon caster suffixes also cut the weapon's melee damage (EV-0110, an in-game
measurement of one axe plus a reading of game files): irrelevant for a priest.

### 1.3 Suffix x slot x level table (green cloth; healing / Shadow / Prophet heal-Int-Spi / Elder d&h-Int-Spi / Owl Int=Spi / Spirit)

| Slot | Req 48-51 | Req 52-53 | Req 54-55 | Req 56-57 | Req 58-60 |
|---|---|---|---|---|---|
| head, chest, legs (pts 23-24 / 25 / 26 / 27 / 28-29) | Heal 51-53 · SW 33-34 · Pro 16-17/17/9-10 · Eld 9/17/10 · Owl 15-16 · Spi 23-24 | **55** · 36 · 18/18/10 · 9/18/10 · 17 · 25 | 57 · 37 · 18/19/11 · 10/19/11 · 17 · 26 | 59 · 39 · 19/20/11 · 10/20/11 · 18 · 27 | 62 (chest at 60: 64) · 40 (41) · 20/20/11 · 10/20/11 · 19 · 28-29 |
| shoulder, hands, waist, feet (17-18 / 18-19 / 19-20 / 20 / 21) | 37-40 · 24-26 · 12-13/12-13/7 · 6-7 · 11-12 · 17-18 | 40-42 · 26-27 · 13/13-14/7-8 · 7 · 12-13 · 18-19 | 42-44 · 27-29 · 13-14/14-15/8 · 7 · 13 · 19-20 | 44 · 29 · 14/15/8 · 7/15/8 · 13 · 20 | 46 · 30 · 15/15/9 · 8/15/9 · 14 · 21 |
| back, wrist, off hand (13 / 14 / 14-15 / 15 / 15-16) | 29 · 19 · 9/9/5 · 5/9/5 · 9 · 13 | 31 · 20 · 10/10/6 · 5/10/6 · 9 · 14 | 31-33 · 20-21 · 10-11/10-11/6 · 5-6 · 9-10 · 14-15 | 33 · 21 · 11/11/6 · 6/11/6 · 10 · 15 | 33-35 · 21-23 · 11/12/7 · 6/12/7 · 11 · 16 (off hand only) |
| neck, ring (13 / 14 / 14-15 / 15 / 15-16) | no Healing, no SW · Pro 9/9/5 · Conc 5 mp5 | Pro 10/10/6 · Conc 6 | Pro 10-11/10-11/6 · Conc 6 | Pro 11/11/6 · Conc 6 | Pro 11/12/7 · Conc 6 |
| wand (7 / 8 / 8 / - / 9) | 15 · 10 · 5/5/3 | 18 · 11 · 6/6/3 · Eld 3/6/3 | 18 · 11 | - | 20 · 13 · 6/7/4 (Lunar Wand, req 59) |
| staff | Thaumaturgist (49): 86 healing + 23 Int | Magus Long Staff (53): 94 + 25 Int | Solstice Staff (55): 98 + 26 Int | - | - |
| one-hand | Smashing Star (48) 80 + 9 Int; Blesswind Hammer (50) 89 + 10 Int | - | - | Demon Blade (57) 98 + 11 Int | Bloodstrike Dagger (59) 107 + 12 Int |

Grade SOURCED-GAME (computed by `build.py` from `db.json`; the full list is `rows.json`).

### 1.4 Base items for a level 53-60 priest (all green, bind on equip, world drop; id, required level)

- **Head**: Mystical Headwrap 10175 (50), Arachnidian Circlet 14293 (50), Councillor's Circlet 10097 (52), Bonecaster's
  Crown 14307 (54), Elegant Circlet 10219 (55), Celestial Crown 14312 (56), High Councillor's Circlet 10139 (57),
  Resplendent Circlet 14322 (57), Master's Hat 10250 (58), Eternal Crown 14332 (59).
- **Shoulder**: Mystical Mantle 10172 (50), Bonecaster's Spaulders 14298 (51), Councillor's Shoulders 10100 (52), Celestial
  Pauldrons 14316 (54), Elegant Mantle 10210 (55), Resplendent Epaulets 14325 (56), High Councillor's Mantle 10142 (57),
  Master's Mantle 10253 (58), Eternal Spaulders 14335 (58).
- **Back** (cloaks of every armor family roll the caster suffixes): Magnificent Cloak 15671 (51), Elegant Cloak 10212 (52),
  Nightshade Cloak 10224 (52), Mighty Cloak 10148 (53), Eternal Cloak 14331 (53), Triumphant Cloak 15681 (53), High
  Councillor's Cloak 10138 (54), Mercurial Cloak 10159 (54), Adventurer's Cape 10258 (55), Master's Cloak 10249 (56),
  Masterwork Cape 10267 (56), Supreme Cape 15437 (56).
- **Chest**: Duskwoven Tunic/Robe 10057/10065 (50), Opulent Robes/Tunic 14284/14287 (51), Arachnidian Armor/Robes
  14288/14297 (52), Mystical Robe/Armor 10178/10181 (53), Councillor's Robes/Tunic 10102/10104 (54), Bonecaster's
  Shroud/Vest 14303/14306 (55), Celestial Tunic/Silk Robes 14308/14317 (56), Elegant Robes/Tunic 10215/10218 (57),
  Resplendent Tunic/Robes 14318/14326 (58), High Councillor's Tunic/Robe 10135/10143 (59), Master's Vest/Robe
  10246/10254 (60), Eternal Chestguard/Wraps 14328/14336 (60).
- **Wrist**: Celestial Bindings 14311 (50), Resplendent Bracelets 14320 (52), Elegant Bracers 10213 (53), High Councillor's
  Bracers 10136 (55), Eternal Bindings 14330 (56), Master's Bracers 10248 (57).
- **Hands**: Councillor's Gloves 10099 (50), Bonecaster's Gloves 14302 (51), Celestial Handwraps 14314 (53), Elegant Gloves
  10214 (54), Resplendent Gauntlets 14323 (55), High Councillor's Gloves 10140 (56), Master's Gloves 10251 (58), Eternal
  Gloves 14333 (58).
- **Waist**: Bonecaster's Belt 14304 (50), Celestial Belt 14309 (51), Elegant Belt 10216 (53), Resplendent Belt 14327 (53),
  High Councillor's Sash 10144 (55), Eternal Cord 14337 (56), Master's Belt 10255 (57).
- **Legs**: Arachnidian Legguards 14295 (50), Mystical Leggings 10177 (51), Bonecaster's Sarong 14305 (52), Councillor's
  Pants 10101 (53), Celestial Kilt 14315 (54), Resplendent Sarong 14324 (55), Elegant Leggings 10217 (56), High
  Councillor's Pants 10141 (58), Eternal Sarong 14334 (58), Master's Leggings 10252 (59).
- **Feet**: Councillor's Boots 10095 (51), Celestial Slippers 14310 (53), Elegant Boots 10211 (54), Resplendent Boots 14319
  (54), High Councillor's Boots 10137 (56), Eternal Boots 14329 (57), Master's Boots 10247 (58).
- **Neck** (no Healing / Shadow Wrath): Swamp Pendant 12045 (51), Obsidian Pendant 12035 (52), Quicksilver Pendant 12026
  (54), Jungle Necklace 12046 (55), Granite Necklace 12036 (57), Vermilion Necklace 12027 (58), Prismatic Pendant 12048 (60).
- **Ring** (no Healing / Shadow Wrath): Serpentine Loop 11977 (50), Selenium Loop 11990 (50), Swamp Ring 12015 (52), Jasper
  Link 11978 (53), Obsidian Band 12004 (53), Quicksilver Ring 11991 (54), Peridot Circle 11979 (56), Jungle Ring 12016 (56),
  Granite Ring 12005 (57), Vermilion Band 11992 (58), Opal Ring 11980 (59), Prismatic Band 12017 (60).
- **Off hand**: Duskwoven Branch 15936 (50), Opulent Scepter 15984 (51), Arachnidian Branch 15985 (52), Mystical Orb 15938
  (53), Councillor's Scepter 15939 (54), Bonecaster's Star 15986 (55), Astral Orb 15987 (56), Elegant Scepter 15940 (57),
  Resplendent Orb 15988 (58), High Councillor's Scepter 15941 (59), Master's Rod 15942 (60), Eternal Rod 15989 (60).
- **Wand**: Wizard's Hand 15280 (48), Glowstar Rod 15281 (52), Dragon Finger 15282 (55), Lunar Wand 15283 (59).
- **Staff**: Thaumaturgist Staff 15275 (49), Magus Long Staff 15276 (53), Solstice Staff 15278 (55).
- **One-hand**: Smashing Star 15228 (48), Blesswind Hammer 15229 (50), Demon Blade 15246 (57), Bloodstrike Dagger 15247 (59).
- **Dungeon blues that roll a suffix** (different, lower allocations; binding not in the database): Drakestone 10796 (49,
  Sunken Temple dragons; 32 healing or 21 Shadow), Dire Nail 10828 (51, Shade of Eranikus; 125 healing + 12 Int), Tearfall
  Bracers 13409 (52, npc 10516 Stratholme; 34 healing or 22 Shadow), Flameweave Cuffs 11766 (52, npc 9017 BRD; 29 healing
  or 19 Shadow), Emperor's Seal 11934 (55, npc 9019 BRD; 37 healing or 24 Shadow: the only ring with "of Healing"),
  Archivist Cape 13386 (56, npc 10811 Stratholme; 33 healing or 21 Shadow, + 4 mp5).

Grade SOURCED-GAME (`db.json items`, phase 1).

### 1.5 Prices on house 114

| Gap | Answer | Grade | Evidence |
|---|---|---|---|
| Do our snapshots record the suffix? | **No.** `hourly/`, `daily/` and the `raw-*` release files are keyed by item id only. `snapshot.parse_auctions` keeps `item.id` and drops everything else in the API's `item` object. Goblin Scout's browse rows are item id only too | SOURCED (code) | `/home/user/wowgold/src/wowgold/snapshot.py:54-92`; `docs/DATA.md` "hourly" and "Release assets" sections; `sync/acct-*/WowGoldScout.lua` `obs[].d` |
| Does the Blizzard API payload carry the suffix (bonus ids)? | STILL UNKNOWN: no stored payload on disk keeps the `item` object. Settle: one `probe` run that prints the keys of `item` for an auction of item 10101 | STILL UNKNOWN | - |
| Is there another source? | **Yes: his Auctionator price database.** Keys are `gr:<itemID>:<code>`, code 1-52 = the suffix; 52,331 gear series for "PvE Horde", each with a lowest buyout and a count for every day he scanned in the last 21 days. `auctionator.py` collapses these to the item id (`item_id_from_key`), and its docstring calls the third field "ilvl": wrong | MEASURED | release `sync-auctionator`, asset `Auctionator-acct-*.lua` (11.5 MB, updated 2026-12-25 21:37 UTC), `AUCTIONATOR_PRICE_DATABASE["PvE Horde"]`; `/home/user/wowgold/src/wowgold/auctionator.py:10,211-220` |
| Code -> suffix | 4 Owl, 5 Eagle, 6 Whale, 11 Wolf, 14 Intellect, 15 Spirit, 16 Stamina, 17 Strength, 19 Magic, **20 Healing**, 21 Defense, 22 Regeneration, 23 Concentration, 25-29 the five Protections, 30 Sorcerer, **31 Elder, 32 Channeler**, 33 Physician, 34 Hierophant, 35 Bandit, 36 Beast, 37 Champion, 38 Defender, 39 Knight, 40 Arcane Wrath, 41 Fiery, 42 Frozen, 43 Holy, 44 Nature's, **45 Shadow Wrath**, 46-50 Resistances, **52 Prophet** | 31, 32, 52, 30, 38, 4, 6, 11, 16, 17, 19, 39: MEASURED (his own purchases and posts match the series to the copper on the day: Glowstar Rod of the Elder 4.0000g, Opulent Scepter of the Channeler 1.5880g, Abjurer's Boots/Gloves/Mantle of the Channeler, Abjurer's Hood of the Elder, Potent Cape of the Prophet sold 1.90g). 20 and 45: inferred, three independent supports (below) | `WowGold.lua` mail events ("Auction won: ..."), `AUCTIONATOR_POSTING_HISTORY` keys, and which items carry each code against `db.json randomSuffixOptions` |
| Why 20 = Healing and 45 = Shadow Wrath | (1) from code 14 on, the codes run in the same order as the game's bonus ids 12729-12761, and all twelve measured anchors fit; (2) every item carrying code 20 can roll Healing and no other unassigned suffix fits; 40, 43, 44 are fixed as Arcane, Holy, Nature's by their item sets, leaving 45 = Shadow; (3) prices: code 20 on a +44 shoulder is 10-14g (a Reddit commenter paid "about 10g" for +44 "of Healing" shoulders, unchecked source), and code 45 on Master's Leggings/Boots is 250g against 17-40g for codes 41/42, the two pieces every Shadow guide lists | inferred, high confidence | as above; `price.py` |

**"of Healing", 7 days Dec 19-25 (median of each day's lowest buyout; days seen of 7; typical number listed). MEASURED
(Auctionator scans), suffix code inferred as above.**

| Slot | Best at req <= 53 | Price | At req 54-56 | Price | At req 57-60 | Price |
|---|---|---|---|---|---|---|
| Head | Councillor's Circlet (52) **55** | 2.77g (low 1.55g; 6/7; 2) | Elegant Circlet (55) 57 | 4.53g (6/7; 2) | Master's Hat (58) 62 | 25g (1/7; 1); High Councillor's Circlet (57) 59: 9.10g |
| Shoulder | Councillor's Shoulders (52) **40** | 4.01g (5/7; 2) | Elegant Mantle (55) 44 | 5.66g (7/7; 3) | Master's Mantle (58) 46 | 45g (3/7; 1); High Councillor's Mantle (57) 44: 13.7g |
| Back | Nightshade Cloak (52) 31 | 6.99g (5/7; 2) | Mercurial Cloak (54) 31 | 5.90g (3/7; 1) | Master's Cloak (56) 33 | 17.1g (3/7; 1) |
| Chest | Mystical Armor (53) **55** | 4.53g (5/7; 1); Arachnidian Armor (52) 55: 4.43g | Councillor's Tunic (54) 57 | 5.68g (6/7; 3) | Master's Robe (60) 64 | 50g (3/7; 1); High Councillor's Tunic (59) 62: 20g |
| Wrist | Resplendent Bracelets (52) 31 | 3.01g (3/7; 1); Elegant Bracers (53) 31: 4.99g (7/7; 4) | High Councillor's Bracers (55) 33 | 4.23g (7/7; 10) | Master's Bracers (57) 33 | 20.0g (7/7; 4) |
| Hands | Celestial Handwraps (53) **42** | 3.99g (3/7; 1) | Elegant Gloves (54) 42 | 3.00g (7/7; 2); High Councillor's Gloves (56) 44: 5.42g | Master's Gloves (58) 46 | 26.7g (5/7; 1) |
| Waist | Resplendent Belt (53) **42** | 2.45g (7/7; 2); Elegant Belt (53) 42: 3.00g (7/7; 3) | High Councillor's Sash (55) 44 | 5.06g (7/7; 3) | Master's Belt (57) 44 | 8.51g (2/7; 1) |
| Legs | Councillor's Pants (53) **55** | 3.65g (low 2.41g; 6/7; 3) | Celestial Kilt (54) 57 | 10.5g (3/7; 1); Elegant Leggings (56) 59: 9.40g | Master's Leggings (59) 62 | 46.9g (3/7; 1); High Councillor's Pants (58) 62: 18.2g |
| Feet | Celestial Slippers (53) **42** | 3.80g (5/7; 1) | Elegant Boots (54) 42 | 4.37g (6/7; 2.5); High Councillor's Boots (56) 44: 8.00g | Master's Boots (58) 46 | 35g (1/7; 1) |
| Off hand | Mystical Orb (53) 31 | 17.1g (1/7; 1) | Councillor's Scepter (54) 31 | 45.7g (1/7) | Elegant Scepter (57) 33 | 45.6g (4/7) |
| Wand | Glowstar Rod (52) 18 | 9.45g (7/7; 4) | Dragon Finger (55) 18 | 14.9g (7/7; 2) | Lunar Wand (59) 20 | not seen |
| Staff | Magus Long Staff (53) 94 + 25 Int | 4.79g (7/7; 5) | Solstice Staff (55) 98 + 26 Int | 8.10g (6/7; 2) | - | - |
| One-hand | Blesswind Hammer (50) 89 + 10 Int | 7.58g (low 3.20g; 7/7; 3) | - | - | Bloodstrike Dagger (59) 107 + 12 Int | 15.2g (1/7; 1) |

Nine armor slots at required level <= 53: **393 healing for about 35g** (9 silver a point). The same nine at 58-60:
about 440 healing for about 290g. The last 5-9 healing per slot costs five to ten times more.

**"of Shadow Wrath", same window and method.**

| Slot | Best at req <= 53 | Price | At req 54-56 | Price | At req 57-60 | Price |
|---|---|---|---|---|---|---|
| Head | Councillor's Circlet (52) 36 | 14.5g (6/7; 2.5) | Elegant Circlet (55) 37 | 20.4g (7/7; 7) | Master's Hat (58) 40 | 117g (7/7; 1) |
| Shoulder | Councillor's Shoulders (52) 26 | 19.5g (7/7; 3) | Elegant Mantle (55) 29 | 32.4g | Master's Mantle (58) 30 | 80g (7/7; 2) |
| Back | Nightshade Cloak (52) 20 | 9.79g (5/7); Mighty Cloak (53) 20: 11.0g | Mercurial Cloak (54) 20 | 9.34g (6/7; 3) | Master's Cloak (56) 21 | 45.2g; Masterwork Cape (56) 21: 24.0g |
| Chest | Mystical Armor (53) 36 | 13.0g (low 10.0g; 7/7; 4) | Councillor's Robes (54) 37 | 15.1g (7/7; 2) | Master's Robe (60) 41 | 61g (7/7; 2); High Councillor's Robe (59) 40: 36g |
| Wrist | Elegant Bracers (53) 20 | 58.5g (7/7; 3) | High Councillor's Bracers (55) 21 | 104g | Master's Bracers (57) 21 | 125g |
| Hands | Bonecaster's Gloves (51) 26 | 10.0g (3/7; 2) | Elegant Gloves (54) 27 | 14.6g (7/7; 3); High Councillor's Gloves (56) 29: 19.2g | Master's Gloves (58) 30 | 75g |
| Waist | Resplendent Belt (53) 27 | 32.5g (6/7; 2) | High Councillor's Sash (55) 29 | 62.5g | Master's Belt (57) 29 | 97.5g |
| Legs | Councillor's Pants (53) 36 | 40.4g (low 23.0g; 6/7; 4) | Elegant Leggings (56) 39 | 109g | Master's Leggings (59) 40 | **276g** (4/7; 1) |
| Feet | Councillor's Boots (51) 26 | 32.7g (6/7; 2.5) | Elegant Boots (54) 27 | 50g | Master's Boots (58) 30 | **248g** (4/7; 1) |
| Off hand | Mystical Orb (53) 20 | 34.6g (5/7; 1) | Councillor's Scepter (54) 20 | 34.8g | Elegant Scepter (57) 21 | 64g |
| Wand | Glowstar Rod (52) 11 | 15.4g (low 9.90g; 7/7; 6) | Dragon Finger (55) 11 | 14.6g (7/7; 3) | Lunar Wand (59) 13 | 120g |

**Other suffixes worth knowing (same method):** "of Concentration" rings and necks sit at the floor: Jasper Link /
Obsidian Band (53) **6 mp5 for 1.55g** (6-7 of 7 days), Quicksilver Pendant (54) 6 mp5 for 1.57g. "of the Prophet":
Councillor's Circlet 18 healing / 18 Int / 10 Spi 3.06g; Jasper Link 10 / 10 / 6 for 6.16g; Glowstar Rod 6 / 6 / 3 for
8.00g. "of the Elder" and "of the Hierophant" Councillor's pieces sell at the floor (1.55-1.60g). "of Magic"
Councillor's Circlet (29 damage and healing) 4.39g.

**Pooled figures from the Blizzard snapshots (MEASURED, `daily/114/2026-12.csv`, Dec 18-24), for comparison**: the
lowest buyout of any suffix is 1.1-1.2g for required level 48-50, 1.55-1.6g for 51-55, 2.5-2.9g for 56-59, with 15-60
listed per base item; so an "of Healing" piece costs 2-3 times the floor at 50-55 and 10-20 times at 58+.

**His own purchases (MEASURED, mail log)**: Abjurer's Boots of the Channeler 0.93g, Abjurer's Gloves of the Channeler
0.93g, Opulent Mantle of the Channeler 0.95g, Abjurer's Hood of the Elder 0.95g, Opulent Scepter of the Channeler
1.59g, Glowstar Rod of the Elder 4.00g. He sold Potent Cape of the Prophet for 1.90g.

### 1.6 Comparison with the notes' picks (healing from `db.json`; prices 7-day)

(a) = healing + 0.25 Spi + 0.07 Int (mana lasts); (b) = healing + 2.0 Spi + 1.6 Int + 5.7 mp5 (note 06's weights).

| Slot | He wears (healing, Int, Spi) | Notes' pick | Best "of Healing" he can wear at 53 | Verdict |
|---|---|---|---|---|
| Legs | Dalewind Trousers 0 / 9 / 25 | Earthenweave Leggings 37 + 16 Spi, 3.26g (req 53); Senior Designer's Pantaloons 37 / 7 / 18 (BRD) | Councillor's Pants of Healing **55**, 3.65g | **Changes** for (a): 55 against 41. (b): 55 against 69: Earthenweave or the BRD drop stay ahead when mana binds |
| Head | Dreamweave Circlet 21 / 10 / 12 | Earthenweave Crown 40 + 18 Spi (req 56), 2.60g; Bad Hat 37 / 17 / 17 | Councillor's Circlet of Healing **55**, 2.77g, three levels earlier | **Changes** now ((a) 55 against 25 worn). At 56 the Crown is (a) 44.5 / (b) 76 against 57 / 57: split by weighting |
| Chest | Dreamweave Vest 18 / 9 / 14 | Stormcloth Vest 58 + 8 Spi (req 40); Earthenweave Vest 40 + 17 Spi (req 54), 2.41g | Mystical Armor of Healing **55**, 4.53g | **Changes**: Stormcloth Vest had no listing on any of the 7 days (no daily row), so the 55-healing green is the one he can actually buy; +15 healing over Earthenweave Vest on (a), behind it on (b) |
| Feet | Abjurer's Boots of the Channeler 6 / 0 / 6 | Soot Encrusted Footwear 20 / 9 / 14 (BRD); Earthenweave Boots 26 + 11 Spi, 4.80g; Swarmtender's Footpads 43 (58.7g) | Celestial Slippers of Healing **42**, 3.80g | **Changes**: 42 healing for 3.80g replaces a 58.7g Footpads plan (43) outright, and beats Earthenweave Boots at a lower price |
| Waist | Briny Sash 26 / 9 / 0 | Devout Belt 11 / 20 / 9 (set); Whipvine Cord 29 + 6 mp5; Earthenweave Cord 26 + 11 Spi, 2.99g | Resplendent Belt of Healing **42**, 2.45g | **Changes** for (a): +16 over the sash. But the belt slot is one of the Devout trio (+18 at three pieces): see below |
| Hands | Dreamweave Gloves 18 / 4 / 7 | Devout Gloves 15 / 10 / 17 at 54 (set); Hands of the Exalted Herald 31 / 13 / 12 | Celestial Handwraps of Healing **42**, 3.99g (Elegant Gloves at 54: 3.00g) | Split: three Devout pieces = 37 + 18 = 55 healing, 38 Int, 36 Spi. Three "of Healing" greens (wrist 31, hands 42, waist 42) = **115 healing** for about 9.5g. (a) 115 against 67; (b) 115 against 188. Holds for raids, loses for dungeons |
| Wrist | Devout Bracers 11 / 8 / 10 | Devout trio; Verek's Loyal Wraps 20 + 14 Spi; Earthenweave Cuffs 22 + 10 (1.61g, req 55) | Resplendent Bracelets / Elegant Bracers of Healing 31, 3.0-5.0g | as hands |
| Shoulder | Rotgrip Mantle 13 / 18 / 0 | Mantle of Lost Hope 26 / 11 + 4 mp5 (BRD); Earthenweave Mantle 26 + 12 Spi, 2.00g | Councillor's Shoulders of Healing 40, 4.01g | Changes on (a) (+14 over either); (b) favours Lost Hope (66) |
| Back | Deep Woodlands Cloak 12 / 9 / 0 | Drape of Recovery (Reals, 60) | Nightshade Cloak of Healing 31, 6.99g | +19 healing; dearer per point than the armor slots |
| Off hand | Opulent Scepter of the Channeler 5 | - | Mystical Orb of Healing 31 | 17g for +26: poor value now |
| Wand | Glowstar Rod of the Elder 3 / 6 / 3 | Wand of Eternal Light 9 / 6 + 2 mp5 (BRD, free) | Glowstar Rod of Healing 18, 9.45g | No change: the BRD wand is free and has more dps |
| Ring, neck | - | - | cannot roll Healing | "of Concentration" 6 mp5 for 1.55g is the only cheap suffix play: (b) +34 for a ring slot |
| Weapon | Charstone Dirk 116 / 11 + 2 mp5 | - | Magus Long Staff of Healing 94 + 25 Int (4.79g); Blesswind Hammer 89 + 10 Int | No change: the Dirk beats both |

**Shadow.** His Shadow picks do **not** change to "of Shadow Wrath", because the fixed Shadow pieces are far cheaper per
point (7-day house prices, MEASURED; stats SOURCED-GAME):

| Slot | "of Shadow Wrath" green | Fixed piece | Verdict |
|---|---|---|---|
| Head | Councillor's Circlet 36, 14.5g | Felcloth Hood 14111 (req 53): 30 Shadow + 10 Int, **3.84g** | Felcloth |
| Legs | Councillor's Pants 36, 40.4g | Felcloth Pants 14107 (req 50): 26 Shadow + 12 Int, **6.21g** | Felcloth |
| Shoulder | Councillor's Shoulders 26, 19.5g | Felcloth Shoulders 14112 (req 57): 26 + 5 Spi, 6.50g; before 57 Shadoweave/Netherpearl 17 | Felcloth at 57 |
| Chest | Mystical Armor 36, **13.0g** (req 53) | Robe of Winter Night 14136 (req 52): 40 + 12 Int, 43.2g; Felcloth Robe 14106 (req 56): 36 + 7 Sta, 10.0g | **Changes at 53-55**: the green gives 36 for 13g against 40 for 43g. Felcloth Robe from 56 |
| Hands | Bonecaster's Gloves (51) 26, 10.0g; Elegant Gloves (54) 27, 14.6g | Felcloth Gloves 18407 (req 57): 33 + 9 Sta, 60g; Shadoweave Gloves 17 | **Changes**: the 10-15g green is the value pick |
| Wrist, waist, feet | 20-27 Shadow for 32-58g | nothing fixed with Shadow damage in these slots below 60 | Too dear for a 6g purse; a goal for later |

## 2. Wrong facts found

1. `src/wowgold/auctionator.py:10` says the gear key is `gr:<itemID>:<ilvl>`. In his file the third field is a suffix
   code (1-52), and line 13's `gr:<itemID>:<suffix>` (a name) survives only on one old posting-history key. The
   importer therefore merges every suffix into one price ("cheapest wins") and discards real per-suffix prices.
2. `notes-2026-12-25/05-healer-gear.md:395-396` and `06-shadow-gear.md:104-105`: "house data pools all suffixes ... cannot
   be priced". True of the API snapshots only; Auctionator's database prices each suffix.
3. `notes-2026-12-25-minmax/15-sim-items.md:215-217`: "of Shadow Wrath greens are far ahead of anything else before
   raids ... change his leveling speed more than any dungeon blue", and `01-build-sheets.md:377-378` "may be cheap". They
   are 13-276g each; Felcloth Hood and Pants give 30 and 26 Shadow damage plus Intellect for 3.84g and 6.21g.
4. `15-sim-items.md:218-220`: "anything under about 10 silver a point of healing beats the Earthenweave pieces". The
   measured price is 5-11 silver a point at required level 50-55, so this holds for that tier and fails from 57 up
   (40-100 silver a point).
5. `15-sim-items.md:207` (one-hand row, Prophet "-"): a one-hand weapon "of the Prophet" has the same healing as "of
   Healing" (8.93 a point) plus Spirit, with a quarter less Intellect (ids 12913 against 12920).
6. `05-healer-gear.md:617` asks him to search rings for "of Healing": green rings and necks cannot roll it (only the BRD
   blue Emperor's Seal can).
7. `05-healer-gear.md:391-392`: "of the Prophet ... stat mix UNKNOWN": it is Int 0.727 / healing 0.702 / Spi 0.411 a point.
8. `06-preraid-gear.md:350` "Search the house for Stormcloth Vest": no listing on any day Dec 18-24 (no daily row for
   10020), so it is not a plan he can execute from the house.

## 3. Changes to advice

1. Buy **Councillor's Pants of Healing** (55 healing, about 3.65g, lowest seen 2.41g) instead of Earthenweave Leggings
   (37 + 16 Spi, 3.26g) for the dungeon set: +18 healing, -16 Spirit. Grade: stats SOURCED-GAME, price MEASURED.
2. Buy **Councillor's Circlet of Healing** (55, about 2.77g) now rather than waiting for Earthenweave Crown at 56: +34
   healing over his Dreamweave Circlet, loses 10 Int / 12 Spi.
3. With his 6g: legs + head = about 6.4g for **+89 healing**. Next: Resplendent Belt of Healing (+16, 2.45g), Celestial
   Slippers of Healing (+36, 3.80g), Mystical Armor of Healing (+37, 4.53g), Celestial Handwraps (+24, 3.99g).
   Six slots: about +202 healing for about 21g, giving up about 41 Int and 64 Spi from the replaced pieces.
4. Drop Swarmtender's Footpads (58.7g for 43 healing) from any list: Celestial Slippers of Healing give 42 for 3.80g.
5. Stop at the required-level 53-56 tier. Master's / Eternal "of Healing" pieces cost 25-50g for 2-7 more healing.
6. For raids (mana-bound) keep the notes' picks: Devout trio, Earthenweave, BRD drops. The "of Healing" set is the
   dungeon and battleground set. Size of the split: three slots 115 against 55 healing, but 0 against 38 Int / 36 Spi.
7. A ring or neck "of Concentration" (6 mp5, about 1.55g) replaces Bloodmaster's Ring (9 healing, 6 Int) in the raid set:
   (b) +34 against 19. Under the README's Mending weights (mp5 2.7, Int 0.84) it is 16 against 14: marginal.
8. Shadow: buy **Felcloth Hood** (3.84g) and **Felcloth Pants** (6.21g), not Shadow Wrath greens. At 53-55 the chest is
   Mystical Armor of Shadow Wrath (36 for about 13g) instead of Robe of Winter Night (40 + 12 Int for 43g): saves 30g.
9. Master's Leggings / Boots of Shadow Wrath (the guides' pre-raid picks) cost about 276g and 248g on his house: not a
   pre-raid plan. If one drops for him, sell it.
10. Selling: any "of Shadow Wrath" cloth he loots at 50+ is worth 10-275g; "of Healing" 3-50g; Elder, Hierophant,
    Channeler sell at the 1.55g floor. Worth one line in the loot advice.

## 4. In-game checks only he can do

1. At the auction house, Auctionator search "Councillor's Pants of Healing": is the cheapest about 2.4-3.7g and does the
   tooltip read 55 healing / 18 damage? (Confirms code 20 and the stat in one look.)
2. Search "Master's Leggings of Shadow Wrath": is the cheapest about 220-280g, +40 Shadow damage? (Confirms code 45.)

## 5. TOOLTIPS WANTED

- Item 10101 with bonus 12735 (Councillor's Pants of Healing): expect "healing up to 55, damage up to 18".
- Item 10101 with bonus 12761 (of Shadow Wrath): expect +36 Shadow damage.
- Item 10101 with bonus 12749 (of the Prophet): expect 18 Int, 10 Spi, healing 18 / damage 6.
- Item 15276 with bonus 12919 (Magus Long Staff of Healing): expect 25 Int, healing 94 / damage 31.
- Item 11978 with bonus 12738 (Jasper Link of Concentration): expect 6 mana per 5 sec.
  (Wowhead's tooltip endpoint takes `?bonus=<id>` on retail; untested on the Forever endpoint.)

## 6. Config / code corrections (described, not applied)

| File | Field | Old | New | Grade |
|---|---|---|---|---|
| `src/wowgold/auctionator.py:10` | docstring | `"gr:<itemID>:<ilvl>"` | `"gr:<itemID>:<suffix code>"` (1-52; table in 1.5) | MEASURED |
| `src/wowgold/auctionator.py:211-220` + `daily_rows` | `item_id_from_key` drops the suffix | - | add a `suffix_prices(db)` reader that keeps (item, code) -> daily low and count, a code -> name table, and a `wowgold suffix "of Healing" --req 50-56` listing. Reads the repository's own synced file only | MEASURED |
| `research/priest/README.md:236-237` | check 5 | "Hover ... what does each suffix give?" | "Answered (game data + Wowhead Forever guide of Dec 8): of Healing = healing 2.2 a point + a third as damage; of Shadow Wrath = Shadow damage 1.43; Prophet = Int / healing / Spi; Elder = Int / Spi / damage and healing; Channeler = Sta / Spi / damage and healing (new in Forever)." | SOURCED-GAME |
| `research/priest/README.md:296` | gear bullet | "Random-suffix greens: "of Healing" up to 55 on hat, chest, legs at 53; "of Shadow Wrath" up to 36. Prices unknown." | "Random-suffix greens (prices from his Auctionator scans, Dec 19-25): "of Healing" 55 on hat, chest, legs at 52-53 for 2.8-4.5g each, 40-42 on shoulder, hands, waist, feet for 2.5-4g; nine slots 393 healing for about 35g. "of Shadow Wrath" 36 for 13-40g: Felcloth Hood (3.8g) and Pants (6.2g) are the Shadow buys. Green rings and necks cannot roll either; "of Concentration" gives them 6 mp5 for 1.55g." | SOURCED-GAME + MEASURED |
| `research/priest/README.md:310` | still open | ""of Healing" / "of Shadow Wrath" / Stormcloth prices;" | delete the first two; "Stormcloth Vest: none listed Dec 18-24" | MEASURED |
| `notes-2026-12-25-minmax/15-sim-items.md:187` | heading | "(B-sim; prices unknown)" | "(game data; prices measured Dec 19-25 from Auctionator, see gaps/suffixes.md)" | MEASURED |
| `notes-2026-12-25-minmax/15-sim-items.md:215-220` | Shadow bullet and the "Search Auctionator" bullet | as quoted in section 2 | "of Shadow Wrath greens cost 13-276g; Felcloth is the value Shadow gear. "of Healing" costs 5-11 silver a point at required level 50-55 and 40-100 from 57." | MEASURED |
| `notes-2026-12-25/05-healer-gear.md:385-396, 582, 617` | 3e, Unknown 1, test 1 | "Not established" | the rule and table 1.2; drop test 1 | SOURCED-GAME |
| `notes-2026-12-25/06-shadow-gear.md:102, 104-105, 111-115` | "Which suffix families each base rolls: UNKNOWN"; "amounts are unchecked"; "which one is an in-game read (test 2)" | - | "Every green cloth base at 44-60 rolls the same 24 suffixes (Eagle, Whale, Owl, Intellect, Spirit, Stamina, Magic, Healing, five Protections, Sorcerer, Elder, Channeler, Physician, Prophet, Hierophant, Arcane / Fiery / Frozen / Holy / Shadow Wrath). Channeler and Elder carry a "damage and healing" line (0.3725 a point)." | SOURCED-GAME |
| `notes-2026-12-25-minmax/06-preraid-gear.md:159` | Abjurer's Boots of the Channeler `? ? ?` | - | Dmg 6, Int 0, Spi 6 (and 11 Sta) | SOURCED-GAME (15 points) |
| `notes-2026-12-25-minmax/06-preraid-gear.md:205` | Opulent Scepter of the Channeler `? ? ?` | - | Dmg 5, Int 0, Spi 6 (and 10 Sta) | SOURCED-GAME (14 points) |
| `notes-2026-12-25-minmax/06-preraid-gear.md:225` | Glowstar Rod of the Elder `? ? ?` | - | Dmg 3, Int 6, Spi 3 | SOURCED-GAME (8 points) |
| `notes-2026-12-25-minmax/01-build-sheets.md:157-158, 377-378` | "Needs the suffix tooltip and our house prices" | - | "Master's Leggings / Boots of Shadow Wrath: 40 / 30 Shadow damage, about 276g / 248g on his house (Dec 19-25); Tearfall Bracers of Shadow Wrath 22." | SOURCED-GAME + MEASURED |
| `config/gear.yaml:43` | Swarmtender's Footpads, feet, healing 43, get: ah | - | add beside it: Celestial Slippers of Healing (base item 14310, req 53, healing 42, about 3.8g) and note the Footpads' 58.7g 7-day price; add rows for Councillor's Pants / Circlet of Healing (55, use_at 53 / 52) | SOURCED-GAME + MEASURED |
| `config/shopping.yaml` / the Auctionator list in `05-healer-gear.md:3f` | names | "of Healing", "of the Prophet" | exact names: "Councillor's Pants of Healing", "Councillor's Circlet of Healing", "Mystical Armor of Healing", "Arachnidian Armor of Healing", "Celestial Slippers of Healing", "Resplendent Belt of Healing", "Elegant Belt of Healing", "Celestial Handwraps of Healing", "Elegant Gloves of Healing", "Councillor's Shoulders of Healing", "Felcloth Hood", "Felcloth Pants", "Mystical Armor of Shadow Wrath", "Jasper Link of Concentration" | SOURCED-GAME + MEASURED |

## 7. Limits

- Auctionator prices are the lowest buyout it saw on the days he opened the auction house (all 7 window days had a scan:
  22,000-35,000 gear series each). One listing can set a day's price; "days seen" and the count show how thin each is.
- Codes 20 (Healing) and 45 (Shadow Wrath) are inferred, not read from a tooltip (section 4 settles both in a minute).
- The database has no drop weights: how often a base rolls a given suffix is unknown.
- Binding of the dungeon blues with suffixes is not in the database.
- The Auctionator file was downloaded read-only from the public repository's `sync-auctionator` release into
  `/home/user/gaps/work/suffixes/auc/` (11.5 MB, his own scan data; delete after use).
