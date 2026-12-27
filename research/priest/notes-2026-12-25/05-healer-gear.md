# 05 — Healing priest gear, WoW: Forever (levels 52-60 and pre-raid at 60)

> **Corrected Dec 25 (second pass):** `research/endgame/README.md` lists what in this note was wrong or guessed. Where they differ, that page wins.

Researched 2026-12-25 for Edgarr (Undead Priest 52, Holy for dungeons; Tailoring 231, Enchanting 225; under 1g).

## READ THIS FIRST: how far the verification got

**The shared WebFetch budget (100 calls an hour across all agents) ran out after 12 successful fetches.** Two later
attempts, 8 and 12 minutes apart, were refused as well, so I stopped fetching as the refusal message asks.
What that means for this file:

- **Guide lists were read** (10 fetches): Method (Dec 16, patch 1.60.1), Icy Veins BiS (Dec 14) incl. its full "other
  options by slot", Icy Veins stat priority (Nov 4), Timesaver (Dec 21; prices scanned Dec 25), RankedBoost (Dec 15-19),
  ConquestCapped (Dec 23, both halves), wowtbc.gg (undated). Not read: warcrafttavern, wow.gg, Wowhead's own Forever
  priest guide, the Wowhead item-suffix guide, any T0.5 questline guide, the Reals vendor page, any Tailoring page.
- **Only ONE Wowhead Forever tooltip was read today: Virtuous Crown (226947).** The plan to read ~100 tooltips did not happen.
- I did not fill gaps from Classic. A stat I could not source to Forever is "?" or "UNKNOWN in Forever".

Stat-check grades used in every table:

| Grade | Meaning |
|---|---|
| **A today** | Wowhead Forever tooltip read by me on Dec 25 (one item) |
| **A-prior** | `config/gear.yaml`: read from Wowhead Forever tooltips by earlier sessions on Dec 14 and Dec 21. Not re-read today. Where a guide read today gives the same numbers I say "+ CC" |
| **OWN** | our own tables: `ds/static/items.jsonl` + `ds/static/client/items.jsonl` (Forever item table: id, item level, required level, binding), `config/professions/tailoring.yaml` / `enchanting.yaml` (recipes, from Timesaver + our recipe table), `ds/ledger/inventory.json` (his synced gear, Dec 25), house 114 prices (median of the daily minimum, Dec 23, from `ds/daily/114`; "latest low" Dec 24 from `/home/user/research-out/gear-prices.csv`) |
| **B unchecked** | a Forever guide's number, not confirmed on a tooltip. CC = ConquestCapped, the only guide that prints stats |
| **wiki (B)** | warcraft.wiki.gg Forever item pages, read Dec 21 by an earlier session (gear.yaml) |

Sources (all B unless said): 
[Method](https://www.method.gg/wow-forever/class-guides/holy-priest/bis-gear-and-stats) ·
[Icy Veins BiS](https://www.icy-veins.com/wow-forever/holy-priest-healer-pve-gear-best-in-slot) ·
[Icy Veins stats](https://www.icy-veins.com/wow-forever/holy-priest-healer-pve-stat-priority) ·
[Timesaver](https://timesaver.gg/tools/wow-forever/bis/priest/holy) ·
[RankedBoost](https://rankedboost.com/world-of-warcraft/forever/bis-list/priest/holy/) ·
[ConquestCapped](https://conquestcapped.com/guides/wow-forever/wow-forever-holy-priest-bis/) ·
[wowtbc.gg](https://wowtbc.gg/warcraftforever/bis-list/holy-priest/) ·
[Wowhead tooltip, Virtuous Crown](https://nether.wowhead.com/forever/tooltip/item/226947) (A).

All seven guides are Forever-specific (they name Reals, Virtuous via quests, Hyjal Summit / Barrow Deeps, Conviction).
None looks like recycled Classic text. ConquestCapped and Timesaver sell boosts/tools; their item picks are still usable.

---

## 1. Confirmed facts

### 1a. Tooltip read today (A)
**Virtuous Crown, 226947** — epic, item level 60, binds when picked up, cloth head, 75 armor, +16 Sta, +17 Int, +16 Spi,
+1% crit, healing up to 33 / damage up to 11, Priest only. The tooltip shows no required level (I asked for it and none
was listed). Set **Vestments of the Virtuous (8 pieces)**:

| Pieces | Bonus (Forever tooltip, A) |
|---|---|
| 2 | +8 all resistances |
| 3 | 8 mana per 5 sec |
| 4 | 5% chance on spellcast to gain 200 mana |
| 5 | 2% chance to gain a 488-damage shield, once per 60 sec |
| 6 | +23 magical damage and healing |

ConquestCapped's Crown numbers (33 heal, 17 Int, 16 Spi, 1% crit) match the tooltip exactly, which raises my trust in
its other stat lines, but they stay "B unchecked".

### 1b. What he wears now (OWN: addon sync of Dec 25, the addon's per-item "healing" number, enchants included)

| Slot | Item (id) | Healing | Note |
|---|---|---|---|
| Head | Dreamweave Circlet (10041) | 21 | |
| Neck | Glowing Eye of Mordresh (10769) | 20 | |
| Shoulder | Rotgrip Mantle (17732) | 13 | |
| Back | Deep Woodlands Cloak (19121) | 12 | enchant 903 |
| Chest | Dreamweave Vest (10021) | 18 | enchant 8489 |
| Wrist | Devout Bracers (16697) | 29 | enchant 907; gear.yaml has the bare item at 11 (see Contradictions) |
| Hands | Dreamweave Gloves (10019) | 18 | |
| Waist | Briny Sash (274605) | 26 | |
| **Legs** | Dalewind Trousers (13008) | **0** | biggest hole |
| **Feet** | Abjurer's Boots of the Channeler (9936) | **6** | Minor Speed |
| Ring 1 / 2 | Bloodmaster's Ring (275043) / Band of Crimson Light (274295) | 9 / 18 | |
| Trinket 1 / 2 | Jewel of the Guard Captain (270225) / Rune of the Guard Captain (19120) | 8 / 0 | |
| Main hand | Charstone Dirk (17710) | 116 | |
| Off hand | Opulent Scepter of the Channeler (15984) | 5 | |
| Wand | Glowstar Rod of the Elder (15281) | 3 | |
| **Total** | | **322** | Int/Spi per piece are not in the sync |

### 1c. Binding and required level from our Forever item table (OWN, checked)
- **Bind on equip (so they can be on the auction house):** Devout Bracers 16697 (req 52), Devout Belt 16696 (53), Devout
  Gloves 16692 (54); all Earthenweave (Cord 254077 r47, Gloves 254075 r47, Boots 254093 r49, Mantle 254119 r52, Leggings
  254125 r53, Vest 254121 r54, Cuffs 254131 r55, Crown 254137 r56); all Stormcloth; Cassandra's Grace 13102 (r42);
  Wisdom of the Timbermaw 19047 (r53); Swarmtender's Footpads 275609 / Gloves 275607 / Cord 275608 (r53);
  Naturopathy Footpads 287038 (r54); Maiden's Circle 13001 (r55); Jeweled Amulet of Cainwyn 1443 (r55); Mooncloth
  Leggings 14137 (r53), Boots 15802 (r51), Vest 14138 (r55), Robe 18486 (r56), Shoulders 14139 (r56), Circlet 14140 (r57),
  Gloves 18409 (r57); Hide of the Wild 18510 (r57); Belt of the Archmage 18405 (r57); Hand of Edward the Odd 2243 (r57);
  Glowing Brightwood Staff 812 (r49); Lesser / Greater Eternal Wand 249232 (r49) / 249237 (r55); Lunar Wand 15283 (r59);
  Torch of Light 279246 (r60); **crafted Conviction pieces** Pauldrons 273926, Handguards 273925, Leggings 273924,
  Pants 273920 (all r60, epic); Fel Cape / Cloak of Earth and Sky 279270 / Rime-encrusted Boots 279268 / Mana-infused
  Cord 279267 (r60 epics, Tailoring 300).
- **Bind on pickup:** Truefaith Vestments 14154 (r57: **self-craft only, a reason to keep Tailoring**); Gilded Gloves
  254095 / Sandals 254107 (r50), Gilded Waistcord 254081 (r47), Nethergeld Cuffs 254061 (r45), Nethergeld Shoulders
  254049 (r42) (all tailor-only); Brilliant Wand 249385 (r55, enchanter-only); Dormant Heart of the Mountain 249473
  (r50, enchanter-only trinket); all four Reals pieces (r60); Dryad's Wrist Bindings 19595 (r60; also 19596 r50 and
  19597 r40 versions exist); Lei of the Lifegiver 19312 (r55); Warden's Signet of Resolve 275983 (r60); Orb of the
  Darkmoon 19426 (r60); Bad Hat 260212; the Hyjal quest pieces.
- **Conviction has two id families.** Crafted, bind on equip: 2739xx (on our house). Token/raid versions: 2809xx (Method,
  Icy Veins: Pauldrons 280917, Handguards 280913, Leggings 280915, Boots 280914, Halo 280918, Robes 280912).
  ConquestCapped gives Boots of Conviction as 273927 "Tailoring, binds when equipped, uses your one crafted tier slot"
  and its text cuts off at "only one crafted tier piece at a time" (B unchecked: **one crafted tier piece worn at once**).

### 1d. Reals vendor: Pix Xizzix, Booty Bay (currency Tarnished Undermine Real, 226404)
Healer pieces, all level 60, bind on pickup (binding/level OWN checked; stats A-prior; costs agree in ConquestCapped,
Method and gear.yaml):

| Item | id | Slot | Stats | Cost |
|---|---|---|---|---|
| Penitent's Cinch | 272394 | waist (epic, ilvl 60) | 23 heal, 24 Spi | 100 Reals |
| Blessed Band of Light | 272407 | ring (rare, ilvl 65) | 31 heal, 8 Spi | 75 |
| Drape of Recovery | 272413 | back (rare, ilvl 65) | 31 heal, 4 mp5 | 75 |
| Serenity Field | 272439 | trinket (rare, ilvl 65) | 21 heal; use +72 Spi 15 s (6 min, per the Dec 21 digest) | 125 |

Total 375. Shadow-side pieces on the same vendor (from `06-shadow-gear.md`): Arcanoweave Cloak 272411 (75), Channeler's
Ring 272406 (75), Weakness Analyzer 272438 (125). **The vendor's full list was not read** (no fetch left), so other
priest-usable items and anything below level 60 are UNKNOWN. Earlier digest (Dec 21): one Real per level-55+ dungeon
boss per day, cap 165; Shaper's Terrace drops them since Dec 16 (our patch note). A blue post title seen in search
("Tier 1 tokens and 4 of 8 Tier 2 tokens to be added to the Real vendor", warcrafttavern blue tracker) looks like
Season of Discovery, not Forever: ignore unless confirmed.

### 1e. Tailoring recipes relevant to a healer (OWN: `config/professions/tailoring.yaml`, from Timesaver + our recipe table)
See section 5.

---

## 2. Per-slot ranking of pre-raid options at 60

**Score** = Heal + 1.62·Int + 2.02·Spi + 5.66·mp5 + 3.91·crit% : the "mana-limited 5-minute fight" weights printed by
our own `/mnt/project-files/analysis/priest-stat-weights.py` (scenario B, 300 s). In a short fight where mana does not
run out, only Heal (+0.25 per Spirit from Spiritual Guidance) counts: read the Heal column. The regen formula inside
those weights is Icy Veins' (Nov 4, "preliminary") and is **not verified for Forever**, so the score orders items; it
is not a measured value. Set bonuses and "use" effects are not scored. Prices: house 114, Dec 23.

**head**

| # | Item | id | Heal | Int | Spi | mp5 | crit% | Score | Req lvl | Bind | Source | Stat check | House 114 price |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Bad Hat | 260212 | 37 | 17 | 17 | 0 | 0 | 99 | quest 56 | BoP | quest Deadliest Catch, Azshara | A-prior | - |
| 2 | Virtuous Crown | 226947 | 33 | 17 | 16 | 0 | 1 | 97 | 60 (quest) | BoP | T0.5 chain step 4 | A today | - |
| 3 | Mooncloth Circlet | 14140 | 51 | 0 | 15 | 0 | 0 | 81 | 57 | BoE | Tailoring 280 (pattern drop) | A-prior | 225g |
| 4 | Cassandra's Grace | 13102 | 44 | 0 | 9 | 0 | 0 | 62 | 42 | BoE | world drop | A-prior | 5.0g |
| 5 | Stormcloth Headband | 10032 | 24 | 10 | 10 | 0 | 0 | 60 | 43 | BoE | Tailoring 200 | A-prior | 1.0g |
| 6 | Earthenweave Crown | 254137 | ? | ? | ? | ? | ? | ? | 56 | BoE | Tailoring 260 | not read | 4.2g |
| 7 | Devout Crown | 16693 | ? | ? | ? | 0 | 0 | ? | ? | BoP? | Scholomance, Gandling | not read | - |

**neck**

| # | Item | id | Heal | Int | Spi | mp5 | crit% | Score | Req lvl | Bind | Source | Stat check | House 114 price |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Jeweled Amulet of Cainwyn | 1443 | 18 | 18 | 10 | 0 | 0 | 67 | 55 | BoE | world drop epic | A-prior | 170g |
| 2 | Animated Chain Necklace | 18723 | 33 | 0 | 7 | 0 | 0 | 47 | 57 | BoP | Strat UD, Ramstein 11% | A-prior | - |

**shoulder**

| # | Item | id | Heal | Int | Spi | mp5 | crit% | Score | Req lvl | Bind | Source | Stat check | House 114 price |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Pauldrons of Conviction (crafted) | 273926 | 37 | 13 | 15 | 0 | 0 | 88 | 60 | BoE | Tailoring 300, Hyjal vendor pattern | B unchecked (CC lists 280917) | 520g |
| 2 | Virtuous Mantle | 226951 | 22 | 13 | 12 | 0 | 0 | 67 | 60 (quest) | BoP | T0.5 step 3 | B unchecked | - |
| 3 | Mantle of Lost Hope | 22234 | 26 | 11 | 0 | 4 | 0 | 66 | 48 | BoP | BRD, Lord Roccor 22% | A-prior | - |
| 4 | Mantle of the Scarlet Crusade | 22405 | 20 | 12 | 12 | 0 | 0 | 64 | 56 | BoP | Strat Live, Willey 17% | A-prior | - |
| 5 | Mooncloth Shoulders | 14139 | 37 | 0 | 11 | 0 | 0 | 59 | 56 | BoE | Tailoring 275 (pattern drop) | A-prior | 251g |
| 6 | Earthenweave Mantle | 254119 | 26 | 0 | 12 | 0 | 0 | 50 | 52 | BoE | Tailoring 240 | A-prior | 2.0g |
| 7 | Stormcloth Shoulders | 10038 | 22 | 0 | 0 | 0 | 0 | 22 | 44 | BoE | Tailoring 200 | A-prior | 2.0g |

**back**

| # | Item | id | Heal | Int | Spi | mp5 | crit% | Score | Req lvl | Bind | Source | Stat check | House 114 price |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Hide of the Wild | 18510 | 42 | 10 | 0 | 0 | 0 | 58 | 57 | BoE | Leatherworking (Tribal) | A-prior | 180g |
| 2 | Drape of Recovery | 272413 | 31 | 0 | 0 | 4 | 0 | 54 | 60 | BoP | Pix Xizzix 75 Reals | A-prior | - |
| 3 | Chimaera Wing Cape | 275711 | 22 | 0 | 0 | 0 | 0 | 22 | quest 60 | BoP | Hyjal quest Bait the Beast (group) | wiki (B) | - |

**chest**

| # | Item | id | Heal | Int | Spi | mp5 | crit% | Score | Req lvl | Bind | Source | Stat check | House 114 price |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Truefaith Vestments | 14154 | 73 | 0 | 16 | 0 | 0 | 105 | 57 | BoP | Tailoring 295 self-craft | A-prior | ~356g mats |
| 2 | Robes of the Exalted | 13346 | 40 | 8 | 25 | 0 | 0 | 103 | 58 | BoP | Strat UD, Baron 14% | A-prior | - |
| 3 | Virtuous Robe | 226945 | 37 | 16 | 15 | 0 | 1 | 97 | 60 (quest) | BoP | T0.5 step 4 | B unchecked | - |
| 4 | Embrace of the Wind Serpent | 12462 | 33 | 0 | 30 | 0 | 0 | 94 | 50 | BoP | Sunken Temple, Shade of Hakkar ~2% | A-prior | - |
| 5 | Earthenweave Vest | 254121 | 40 | 0 | 17 | 0 | 0 | 74 | 54 | BoE | Tailoring 250 | A-prior | 2.0g |

**wrist**

| # | Item | id | Heal | Int | Spi | mp5 | crit% | Score | Req lvl | Bind | Source | Stat check | House 114 price |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Virtuous Bracers | 226949 | 18 | 9 | 11 | 0 | 0 | 55 | 60 (quest) | BoP | T0.5 step 1 | B unchecked | - |
| 2 | Verek's Loyal Wraps | 276884 | 20 | 0 | 14 | 0 | 0 | 48 | 51 | BoP | BRD, Verek | A-prior | - |
| 3 | Devout Bracers (worn) | 16697 | 11 | 8 | 10 | 0 | 0 | 44 | 52 | BoE | Scholomance trash / AH | A-prior | 1.8g |
| 4 | Earthenweave Cuffs | 254131 | 22 | 0 | 10 | 0 | 0 | 42 | 55 | BoE | Tailoring 255 | A-prior | 1.6g |
| 5 | Nethergeld Cuffs | 254061 | 20 | 7 | 0 | 0 | 0 | 31 | 45 | BoP | Tailoring 205 self-craft (60 Favor) | A-prior | - |

**hands**

| # | Item | id | Heal | Int | Spi | mp5 | crit% | Score | Req lvl | Bind | Source | Stat check | House 114 price |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Handguards of Conviction (crafted) | 273925 | 26 | 14 | 13 | 5 | 0 | 103 | 60 | BoE | Tailoring 300 | B unchecked | 400g |
| 2 | Virtuous Mitts | 226950 | 24 | 11 | 18 | 0 | 0 | 78 | 60 (quest) | BoP | T0.5 step 2 | B unchecked | - |
| 3 | Hands of the Exalted Herald | 12554 | 31 | 13 | 12 | 0 | 0 | 76 | 54 | BoP | BRD, Princess Moira | A-prior | - |
| 4 | Devout Gloves | 16692 | 15 | 10 | 17 | 0 | 0 | 66 | 54 | BoE | Scholo / AH | A-prior | 1.9g |
| 5 | Gilded Gloves | 254095 | 29 | 10 | 8 | 0 | 0 | 61 | 50 | BoP | Tailoring 235 self-craft (pattern drop) | A-prior | - |

**waist**

| # | Item | id | Heal | Int | Spi | mp5 | crit% | Score | Req lvl | Bind | Source | Stat check | House 114 price |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Whipvine Cord | 18327 | 29 | 9 | 0 | 6 | 0 | 78 | 54 | BoP | DM East, Alzzin 17% | A-prior + CC | - |
| 2 | Wisdom of the Timbermaw | 19047 | 31 | 14 | 9 | 0 | 0 | 72 | 53 | BoE | Tailoring 255 (Timbermaw vendor) | A-prior | 33.5g |
| 3 | Penitent's Cinch | 272394 | 23 | 0 | 24 | 0 | 0 | 71 | 60 | BoP | Pix Xizzix 100 Reals | A-prior | - |
| 4 | Devout Belt | 16696 | 11 | 20 | 9 | 0 | 0 | 62 | 53 | BoE | Strat / AH | A-prior | 1.9g |
| 5 | Earthenweave Cord | 254077 | 26 | 0 | 11 | 0 | 0 | 48 | 47 | BoE | Tailoring 215 | A-prior | 2.4g |
| 6 | Gilded Waistcord | 254081 | 29 | 0 | 0 | 0 | 0 | 29 | 47 | BoP | Tailoring 215 self-craft (60 Favor) | A-prior | - |

**legs**

| # | Item | id | Heal | Int | Spi | mp5 | crit% | Score | Req lvl | Bind | Source | Stat check | House 114 price |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Padre's Trousers | 18386 | 37 | 20 | 0 | 7 | 0 | 109 | 56 | BoP | DM West, Illyanna ~20% | A-prior | - |
| 2 | Virtuous Skirt | 226946 | 31 | 16 | 18 | 0 | 0 | 93 | 60 (quest) | BoP | T0.5 step 3 | B unchecked | - |
| 3 | Senior Designer's Pantaloons | 11841 | 37 | 7 | 18 | 0 | 0 | 85 | 50 | BoP | BRD, Fineous Darkvire 21% | A-prior | - |
| 4 | Earthenweave Leggings | 254125 | 37 | 0 | 16 | 0 | 0 | 69 | 53 | BoE | Tailoring 245 | A-prior | 3.3g |
| 5 | Stormcloth Pants | 10010 | 15 | 0 | 15 | 0 | 0 | 45 | 39 | BoE | Tailoring 185 | A-prior | 3.3g |

**feet**

| # | Item | id | Heal | Int | Spi | mp5 | crit% | Score | Req lvl | Bind | Source | Stat check | House 114 price |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Virtuous Sandals | 226952 | 20 | 13 | 20 | 2 | 0 | 93 | 60 (quest) | BoP | T0.5 step 3 | B unchecked | - |
| 2 | Ogreseer Tower Boots | 13282 | 26 | 13 | 13 | 0 | 0 | 73 | ? | BoP | LBRS, Spirestone Lord Magus | B unchecked | - |
| 3 | Faith Healer's Boots | 22247 | 24 | 12 | 12 | 0 | 0 | 68 | 58 | BoP | UBRS, Rend 16% | A-prior | - |
| 4 | Boots of the Full Moon | 18507 | 26 | 12 | 11 | 0 | 0 | 68 | ? | BoP | DM North, Kromcrush 23% | B unchecked | - |
| 5 | Naturopathy Footpads | 287038 | 22 | 0 | 17 | 0 | 0 | 56 | 54 | BoE | unknown source | B unchecked | 26g |
| 6 | Swarmtender's Footpads | 275609 | 43 | 0 | 0 | 0 | 0 | 43 | 53 | BoE | Tailoring 295 (Cenarion vendor) | A-prior | 70g |
| 7 | Gilded Sandals | 254107 | 31 | 0 | 0 | 0 | 0 | 31 | 50 | BoP | Tailoring 235 self-craft (90 Favor, Honored) | A-prior | - |
| 8 | Stormcloth Boots | 10039 | 24 | 0 | 0 | 0 | 0 | 24 | 45 | BoE | Tailoring 205 | A-prior | 3.5g |

**ring**

| # | Item | id | Heal | Int | Spi | mp5 | crit% | Score | Req lvl | Bind | Source | Stat check | House 114 price |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Rosewine Circle | 13178 | 24 | 0 | 0 | 6 | 0 | 58 | ? | BoP | LBRS, Urok Doomhowl | B unchecked | - |
| 2 | Band of Mending | 22334 | 31 | 7 | 6 | 0 | 0 | 54 | ? | BoP | Strat Live, Dathrohan ~2% / Sothos+Jarien chest ~20% | B unchecked | - |
| 3 | Ring of Nature's Cycles | 275740 | 20 | 0 | 14 | 0 | 0 | 48 | quest 60 | BoP | Hyjal quest Work Well Done | wiki (B) | - |
| 4 | Blessed Band of Light | 272407 | 31 | 0 | 8 | 0 | 0 | 47 | 60 | BoP | Pix Xizzix 75 Reals | A-prior | - |
| 5 | Jereman's Bauble | 275738 | 15 | 11 | 7 | 0 | 0 | 47 | quest 60 | BoP | Hyjal quest Return to Jereman | wiki (B) | - |
| 6 | Fordring's Seal | 16058 | 37 | 6 | 0 | 0 | 0 | 47 | quest 60 | BoP | quest In Dreams (WPL chain) | A-prior | - |
| 7 | Maiden's Circle | 13001 | 18 | 7 | 6 | 0 | 0 | 41 | 55 | BoE | world drop | B unchecked | 67g |
| 8 | Eye of Orgrimmar | ? | 18 | 7 | 0 | 0 | 0 | 29 | quest 48+ | BoP | quest The Royal Rescue (BRD) | A-prior | - |

**mainhand**

| # | Item | id | Heal | Int | Spi | mp5 | crit% | Score | Req lvl | Bind | Source | Stat check | House 114 price |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Resurgence Rod | ? | 112 | 0 | 0 | 11 | 0 | 174 | quest 51 | BoP | quest Corruption of Earth and Seed | A-prior | - |
| 2 | Gift of the Elven Magi | 13360 | 135 | 10 | 7 | 0 | 0 | 165 | 58 | BoP | Strat Live, Balnazzar | A-prior | - |
| 3 | Lorespinner | 18491 | 124 | 6 | 5 | 3 | 0 | 161 | quest 57 | BoP | quest Lethtendris's Web (DM East) | A-prior | - |
| 4 | Hammer of Revitalization | 22315 | 131 | 0 | 0 | 5 | 0 | 159 | 56 | BoP | DM East, Isalien (summoned) | A-prior | - |
| 5 | Masterwork Crimson Hammer | 276404 | 127 | 0 | 10 | 0 | 0 | 147 | ? | BoP? | Strat Live, Crimson Hammersmith 34% | B unchecked | - |
| 6 | Charstone Dirk (worn) | 17710 | 116 | 11 | 0 | 0 | 0 | 134 | 49 | BoP | Maraudon, Theradras | A-prior | - |
| 7 | The Hammer of Grace | 11923 | 124 | 0 | 0 | 0 | 0 | 124 | ? | BoP | BRD, Chest of the Seven | B unchecked | - |

**offhand**

| # | Item | id | Heal | Int | Spi | mp5 | crit% | Score | Req lvl | Bind | Source | Stat check | House 114 price |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Penelope's Rose | 15805 | 22 | 11 | 10 | 0 | 0 | 60 | quest 55 | BoP | quest Kirtonos the Herald (Scholo) | A-prior | - |
| 2 | Tome of Divine Right | 22319 | 26 | 6 | 0 | 4 | 0 | 58 | ? | BoP | UBRS, Mor Grayhoof (summoned) | B unchecked | - |
| 3 | Thaurissan's Royal Scepter | 11928 | 22 | 6 | 10 | 0 | 0 | 52 | ? | BoP | BRD, Emperor | B unchecked | - |
| 4 | Yashiro's Spirit Bead | 276336 | 15 | 0 | 12 | 0 | 0 | 39 | quest 60 | BoP | Hyjal quest (elite) | wiki (B) | - |
| 5 | Brightly Glowing Stone | ? | 29 | 0 | 0 | 0 | 0 | 29 | 58 | BoP | DM North, King Gordok | A-prior | - |
| 6 | Spirit of Aquementas | 11904 | 21 | 0 | 0 | 0 | 0 | 21 | quest 56 | BoP | quest It's Dangerous to Go Alone (Un'Goro) | A-prior | - |

**2H**

| # | Item | id | Heal | Int | Spi | mp5 | crit% | Score | Req lvl | Bind | Source | Stat check | House 114 price |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Glowing Brightwood Staff | 812 | 150 | 29 | 9 | 0 | 0 | 215 | 49 | BoE | world drop epic | A-prior | 220g |
| 2 | Argent Crusader | 13249 | 135 | 30 | 10 | 0 | 0 | 204 | quest 60 | BoP | quest The Argent Hold (Strat) | A-prior | - |
| 3 | Staff of Metanoia | 22394 | 135 | 15 | 22 | 0 | 0 | 204 | ? | BoP | Scholomance, Jandice Barov | B unchecked | - |
| 4 | Staff of the Deeproar | 275291 | 94 | 12 | 14 | 0 | 0 | 142 | quest 58 | BoP | Hyjal quest Deeproar Down | wiki (B) | - |

**wand**

| # | Item | id | Heal | Int | Spi | mp5 | crit% | Score | Req lvl | Bind | Source | Stat check | House 114 price |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Torch of Light | 279246 | 17 | 0 | 11 | 0 | 0 | 39 | 60 | BoE | Enchanting 300 | B unchecked | 294g |
| 2 | Wand of Eternal Light | 22254 | 9 | 6 | 0 | 2 | 0 | 30 | ? | BoP | BRD, Secret Safe | B unchecked | - |
| 3 | Bonecreeper Stylus | 13938 | 11 | 5 | 0 | 0 | 0 | 19 | 57 | BoP | Scholo, Gandling 12% | A-prior + CC | - |
| 4 | Ritssyn's Wand of Bad Mojo | ? | 11 | 0 | 0 | 0 | 0 | 11 | 58 | BoP | Strat UD, Baron 17% | A-prior | - |
| 5 | Lesser Eternal Wand | 249232 | 8 | 0 | 0 | 0 | 0 | 8 | 49 | BoE | Enchanting 245 | A-prior | 2.8g |
| 6 | Dreambough Wand | 249234 | 7 | 0 | 0 | 0 | 0 | 7 | 43 | BoE | Enchanting 215 | A-prior | 2.7g |

Notes on the tables above:
- Trinkets are not scored (use/proc effects). Guide picks: **Royal Seal of Eldre'Thalas 18469** (22 heal, +16 Spi
  underground per gear.yaml; quest Holy Bologna 7504, needs the priest class book from the house, Dire Maul) is in
  Method, Icy Veins, Timesaver, RankedBoost; **Serenity Field 272439** (125 Reals); **Second Wind 11819** (15 heal, use:
  mana over 10 s; BRD Argelmach 22%); **Mindtap Talisman 18371** (6 mp5; CC adds "1,250 mana use", unchecked; DM West,
  Magister Kalendris); **Burst of Knowledge 11832** (8 mp5, use: spells cost 150 less; BRD Flamelash 24%; B unchecked);
  **Darkmoon Card: Blue Dragon 19288** (BoP, r60; Method's and CC's raid pick); Briarwood Reed 12930 (LBRS Jed);
  free ones: Blessed Prayer Beads (Sunken Temple priest quest "Blood of Morphaz"), Cleansed Vilebranch Icon 270276
  (Hinterlands, quest "Saving Sharpbeak"), Dormant Heart of the Mountain 249473 (Enchanting, BoP, r50; stats UNKNOWN).
- Items guides rank that I have **no Forever stats for** (so unranked): Mooncloth Gloves 18409 (Timesaver's best hands),
  Mooncloth Leggings/Boots/Vest/Robe, Belt of the Archmage 18405 (448g), Wyrmthalak's Shackles 13958 (LBRS quest
  Warlord's Command) and Funeral Cuffs 12626 (LBRS Vosh'gajin 13%) (Timesaver scores both 93-95% of its best wrist),
  Dryad's Wrist Bindings 19595 (Method's pre-raid wrist; Warsong Gulch Exalted), Lei of the Lifegiver 19312 (CC: 37
  heal, 5 mp5; Alterac Valley Exalted), Warden's Signet of Resolve 275983 (CC: 39 heal, 15 Spi; The Watchers Exalted),
  Soulwoven Drape 276072, Cloak of the Cosmos 18389, Amplifying Cloak 18350, Heart of the Fiend 13960, Tooth of Gnarr
  13141, Emerald Flame Ring 18395, High Clerist's Seal 284079 (rare spawn, WPL), The Postmaster's Band 13390, Crown of
  Caer Darrow 13986, Gemburst Circlet 10751, Spiritshroud Leggings 12965, Gordok's Handwraps 18369, Devout Crown/Robe/
  Skirt/Mantle, Earthenweave Crown/Gloves/Boots, Lost Researcher's Hood (quest "Digestible Research"), Hand of Edward
  the Odd 2243 (557g; RankedBoost's main hand), Oblivion's Touch 18761, Brilliant Wand 249385, Greater Eternal Wand.

### 2b. What each guide calls pre-raid best (B)

| Slot | Method (Dec 16) | Icy Veins "full" (Dec 14) | Icy Veins "affordable" | ConquestCapped (Dec 23) | Timesaver (Dec 21, own weights) | RankedBoost (Dec 15-19) |
|---|---|---|---|---|---|---|
| Head | Mooncloth Circlet | Virtuous Crown | Devout Crown | Virtuous Crown | Mooncloth Circlet (Bad Hat 90%) | Virtuous Crown |
| Neck | Animated Chain Necklace | Jeweled Amulet of Cainwyn | Animated Chain Necklace | Animated Chain Necklace | Animated Chain Necklace | Jeweled Amulet of Cainwyn |
| Shoulder | Mooncloth Shoulders | Mooncloth Shoulders | Mantle of the Scarlet Crusade | Mooncloth Shoulders (realistic: Virtuous Mantle) | Pauldrons of Conviction (crafted); Mooncloth 92% | Virtuous Mantle |
| Back | Hide of the Wild | Hide of the Wild | Drape of Recovery | Hide of the Wild (realistic: Drape) | Hide of the Wild | Hide of the Wild |
| Chest | Truefaith Vestments | Virtuous Robe | Robes of the Exalted | Virtuous Robe | Truefaith Vestments | Robes of the Exalted |
| Wrist | Dryad's Wrist Bindings | Virtuous Bracers | Verek's Loyal Wraps | Virtuous Bracers | Nethergeld Cuffs | Virtuous Bracers |
| Hands | Hands of the Exalted Herald | Virtuous Mitts | Hands of the Exalted Herald | Virtuous Mitts | Mooncloth Gloves (Herald 97%) | Virtuous Mitts |
| Waist | Penitent's Cinch | Penitent's Cinch | Wisdom of the Timbermaw | Penitent's Cinch (realistic: Whipvine Cord) | Wisdom of the Timbermaw | Virtuous Belt |
| Legs | Padre's Trousers | Virtuous Skirt | Padre's Trousers | Virtuous Skirt | Padre's Trousers | Virtuous Skirt |
| Feet | Swarmtender's Footpads | Virtuous Sandals | Ogreseer Tower Boots | Virtuous Sandals | Swarmtender's Footpads | Virtuous Sandals |
| Rings | Warden's Signet + Fordring's Seal | Band of Mending + Fordring's Seal | Blessed Band of Light + Fordring's Seal | Band of Mending + Blessed Band (realistic: Fordring's + Rosewine) | Fordring's Seal + Band of Mending | Fordring's Seal + Blessed Band of Light |
| Trinkets | Blue Dragon + Royal Seal | Royal Seal + Serenity Field | Second Wind + Serenity Field | Mindtap Talisman / Blue Dragon + Serenity Field | Royal Seal + Second Wind | Serenity Field + Royal Seal |
| Weapon | Gift of the Elven Magi + Lei of the Lifegiver; or Glowing Brightwood Staff | Glowing Brightwood Staff | Gift of the Elven Magi + Penelope's Rose | Gift of the Elven Magi + Penelope's Rose | Gift of the Elven Magi + Tome of Divine Right | Hand of Edward the Odd + Penelope's Rose; Brightwood |
| Wand | Bonecreeper Stylus | Wand of Eternal Light | Bonecreeper Stylus | Wand of Eternal Light | Torch of Light | Wand of Eternal Light |

Agreement across guides (most to least): Fordring's Seal (6 of 6), Hide of the Wild (5), Royal Seal (5), Gift of the Elven
Magi (4), Animated Chain Necklace (4), Serenity Field (4), Padre's Trousers (3), Penitent's Cinch (3). The real split is
**T0.5 Virtuous set (Icy Veins, CC, RankedBoost) versus crafted Mooncloth/Truefaith (Method, Timesaver)**.

---

## 3. Buyable on the auction house (BoE or crafted) — the Auctionator list

House 114 prices: median of the daily minimum on Dec 23 (OWN); "low" = cheapest listing Dec 24. Healing delta is against
what he wears now (section 1b).

### 3a. Cheap and worth it while leveling (all bind on equip, OWN checked; stats A-prior)

| Wear at | Item (id) | Slot | Stats | Price | vs worn | Healing per gold |
|---|---|---|---|---|---|---|
| now (42) | **Cassandra's Grace** (13102) | head | 44 heal, 9 Spi | 5.0g (13 listed) | +23 heal | 4.6 |
| now (43) | Stormcloth Headband (10032) | head | 24 heal, 10 Int, 10 Spi | 1.0g | +3 heal (plus Int/Spi) | cheap stopgap if 5g is too much |
| now (52) | **Earthenweave Mantle** (254119) | shoulder | 26 heal, 12 Spi | 2.0g (17) | +13 | 6.5 |
| now (45) | Stormcloth Boots (10039) | feet | 24 heal | 3.5g (9) | +18 (loses his Minor Speed until re-enchanted) | 5.1 |
| now (39) | Stormcloth Pants (10010) | legs | 15 heal, 15 Spi | 3.3g | +15 | skip: one level from the next row |
| **53** | **Earthenweave Leggings** (254125) | legs | 37 heal, 16 Spi | 3.3g (4) | **+37** | 11.2 |
| **54** | **Earthenweave Vest** (254121) | chest | 40 heal, 17 Spi | 2.0g (7); low 2.4g | **+22** | 11.0 |
| 55 | Earthenweave Cuffs (254131) | wrist | 22 heal, 10 Spi | 1.6g (53) | +11 before enchant; keep the Devout Bracers in the bank for T0.5 | 6.9 |
| now (49) | Lesser Eternal Wand (249232) | wand | 8 heal | 2.8g (37) | +5 | 1.8 |
| now (47) | Earthenweave Cord (254077) | waist | 26 heal, 11 Spi | 2.4g | 0 heal, +11 Spi | low |

**Four pieces (Mantle now, Leggings at 53, Vest at 54, Cassandra's Grace whenever 5g is spare) = about 12.3g for +95
healing: 322 → 417.** At his gold (under 1g, 10-20g a week) buy in this order: Mantle (2.0g), Leggings at 53 (3.3g),
Vest at 54 (2.0g), then Cassandra's Grace. Senior Designer's Pantaloons (BRD, 21%) is the free alternative for legs.

Not priced as upgrades because the Forever stats were not read: Earthenweave Crown 254137 (r56, 4.2g, 62 listed;
Timesaver scores it 78% of Mooncloth Circlet, below Bad Hat 90%), Earthenweave Gloves 254075 (r47, 4.7g), Earthenweave
Boots 254093 (r49, 4.8g), Greater Eternal Wand 249237 (r55, 7.0g), Swarmtender's Gloves 275607 (15g) / Cord 275608.

### 3b. T0 Devout pieces for the T0.5 chain (BoE, OWN checked)
Devout Bracers 16697 — he wears them. Devout Belt 16696 (r53; 11 heal, 20 Int, 9 Spi) **1.9g**, low 3.0g (124 listed).
Devout Gloves 16692 (r54; 15 heal, 10 Int, 17 Spi) **1.9g**, low 5.1g (89 listed). Buy at the 7-day median, not the Dec 24 low.

### 3c. At 60, mid price
Wisdom of the Timbermaw 19047 (31 heal, 14 Int, 9 Spi; 33.5g, Timesaver US Horde 33g) · Naturopathy Footpads 287038
(CC: 22 heal, 17 Spi; 26g; source UNKNOWN) · Maiden's Circle 13001 (CC: 18 heal, 7 Int, 6 Spi; 67g: poor value against
free Fordring's Seal / 75-Real Blessed Band) · Swarmtender's Footpads 275609 (43 heal; 70g, 2-3 listed; Timesaver 95g).

### 3d. At 60, expensive (not for now)
Hide of the Wild 18510 (42 heal, 10 Int) 180g · Jeweled Amulet of Cainwyn 1443 (18 heal, 18 Int, 10 Spi) 170g ·
Glowing Brightwood Staff 812 (150 heal, 29 Int, 9 Spi; r49!) 220g · Mooncloth Shoulders 14139 251g · Mooncloth Circlet
14140 225g · Mooncloth Leggings 14137 196g · Mooncloth Boots 15802 271g · Mooncloth Vest 14138 214g · Mooncloth Robe
18486 151g · Torch of Light 279246 (CC: 17 heal, 11 Spi) 294g · Handguards of Conviction 273925 400g · Pauldrons of
Conviction 273926 520g · Leggings of Conviction 273924 698g · Belt of the Archmage 18405 448g · Hand of Edward the Odd
2243 557g. Against the free route (T0.5 + Reals + dungeon drops) none of these is needed before the first raid.

### 3e. Random-suffix greens: what gives +healing in Forever
- **Not established.** The one page that would settle it (Wowhead "Item Suffixes Guide in WoW: Forever",
  https://www.wowhead.com/forever/guide/item-suffixes-in-wow-forever) and foreverchanges.pro's per-item suffix tables
  (e.g. https://foreverchanges.pro/item/10247/masters-boots : "24 random suffixes") and wowforever.be ("all 49, the 17 new
  ones") were found by search but could not be fetched.
- Evidence a healing suffix exists (C): a commenter on the Reddit pre-BiS guide bought green shoulders "of Healing" with
  +44 healing for about 10g (Dec 21 digest). Icy Veins lists "Lunar Wand (of the Prophet)" 15283 as a healer wand (B), so
  **"of the Prophet" is a healer suffix in Forever** (stat mix UNKNOWN). Suffix names seen on his own items (OWN): of the
  Channeler, of the Owl, of Intellect, of the Elder, of the Sorcerer, of the Prophet (a Potent Cape), of Spirit. "of
  Healing" has never passed through his bags or mail.
- Our house data pools all suffixes under the base item id, so a "+44 of Healing" green cannot be priced from it; in
  Auctionator the suffix is part of the name, so searching "of Healing" / "of the Prophet" works in game.
- Base green cloth families at 52-60 (OWN ids, from `06-shadow-gear.md`): Councillor's (r48-54, 1.1-1.6g), Elegant
  (r52-57), High Councillor's (r54-59), Master's (r56-60, 2.5-2.75g), Eternal, Resplendent, Celestial.

### 3f. Auctionator shopping list (names only; exact-match the quoted ones)
```
Earthenweave Mantle
Earthenweave Leggings
Earthenweave Vest
Earthenweave Cuffs
Earthenweave Crown
Cassandra's Grace
Devout Belt
Devout Gloves
Lesser Eternal Wand
Greater Eternal Wand
Stormcloth Boots
Wisdom of the Timbermaw
Naturopathy Footpads
Swarmtender's Footpads
of Healing
of the Prophet
Holy Bologna: What the Light Won't Tell You
```

---

## 4. Wearable at 52-58: real upgrades over what he wears (non-AH)

Stats A-prior (gear.yaml) unless marked. "+N" is healing against his current slot.

| Level | Item (id) | Slot | Stats | Where | Gain |
|---|---|---|---|---|---|
| 50 | Senior Designer's Pantaloons (11841) | legs | 37 heal, 7 Int, 18 Spi | BRD, Fineous Darkvire 21% | +37 |
| 50 | Embrace of the Wind Serpent (12462) | chest | 33 heal, 30 Spi | Sunken Temple, Shade of Hakkar ~2% | +15, long shot |
| 48 | Mantle of Lost Hope (22234) | shoulder | 26 heal, 11 Int, 4 mp5 | BRD, Lord Roccor 22% | +13 |
| 51 | Verek's Loyal Wraps (276884) | wrist | 20 heal, 14 Spi | BRD, Verek | +9 bare |
| 51 | Resurgence Rod | main hand | 112 heal, 11 mp5 | quest Corruption of Earth and Seed (Maraudon) | -4 heal, +11 mp5: sidegrade |
| 48+ | Eye of Orgrimmar | ring | 18 heal, 7 Int | quest The Royal Rescue (Thrall; ends at the BRD Emperor) | +9 over Bloodmaster's Ring |
| 54 | Hands of the Exalted Herald (12554) | hands | 31 heal, 13 Int, 12 Spi | BRD, Princess Moira (same chain) | +13 |
| 54 | Second Wind (11819) | trinket | 15 heal, use: mana | BRD, Golem Lord Argelmach 22% | +15 over Rune of the Guard Captain |
| 54 | Whipvine Cord (18327) | waist | 29 heal, 9 Int (CC), 6 mp5 | DM East, Alzzin 17% | +3 heal, +6 mp5 |
| 55 | Penelope's Rose (15805) | off hand | 22 heal, 11 Int, 10 Spi | quest Kirtonos the Herald (Scholomance) | +17 |
| 56 | Bad Hat (260212) | head | 37 heal, 17 Int, 17 Spi | quest Deadliest Catch (Azshara; one Mammoth Shark Steak; he has Fishing) | +16 over Dreamweave; -7 heal but +17 Int +8 Spi against Cassandra's Grace |
| 56 | Spirit of Aquementas (11904) | off hand | 21 heal | quest It's Dangerous to Go Alone (Un'Goro) | +16 |
| 56 | Hammer of Revitalization (22315) | main hand | 131 heal, 5 mp5 | DM East, Isalien (summoned boss) | +15 |
| 56 | Padre's Trousers (18386) | legs | 37 heal, 20 Int, 7 mp5 | DM West, Illyanna ~20% | +37 |
| 56 | Mantle of the Scarlet Crusade (22405) | shoulder | 20 heal, 12 Int, 12 Spi | Strat Live, Willey 17% | +7 |
| 57 | Lorespinner (18491) | main hand | 124 heal, 6 Int, 5 Spi, 3 mp5 | quest Lethtendris's Web (DM East; Camp Mojache) | +8 |
| 57 | Animated Chain Necklace (18723) | neck | 33 heal, 7 Spi | Strat UD, Ramstein 11% | +13 |
| 57 | Bonecreeper Stylus (13938) | wand | 11 heal, 5 Int (CC) | Scholomance, Gandling 12% | +8 |
| 58 | Robes of the Exalted (13346) | chest | 40 heal, 8 Int, 25 Spi | Strat UD, Baron 14% | +22 |
| 58 | Gift of the Elven Magi (13360) | main hand | 135 heal, 10 Int, 7 Spi | Strat Live, Balnazzar | +19 |
| 58 | Faith Healer's Boots (22247) | feet | 24 heal, 12 Int, 12 Spi | UBRS, Rend 16% | +18 |
| 58 | Brightly Glowing Stone | off hand | 29 heal | DM North, King Gordok | +24 |
| 58 | Staff of the Deeproar (275291) | staff | 94 heal, 12 Int, 14 Spi | Mount Hyjal quest Deeproar Down (wiki, B) | worse than dirk + off hand |

Mount Hyjal (Forever's 55-60 zone): the other healer rewards in gear.yaml (Ring of Nature's Cycles 275740: 20 heal, 14
Spi; Jereman's Bauble 275738: 15 heal, 11 Int, 7 Spi; Chimaera Wing Cape 275711: 22 heal; Yashiro's Spirit Bead 276336:
15 heal, 12 Spi; Yaely's Mending Tool; Elderwild Construction Hammer) are listed there as "use at 60" (quest level;
our item table shows **no required level** on them, OWN) — so they may be wearable when the quest is done, before 60.
Both rings would replace Bloodmaster's Ring (9) and Band of Crimson Light (18). Icy Veins lists Ring of Nature's Cycles
as an option at 60; Timesaver scores it 61% of Fordring's Seal.

**Best free route by level:** BRD from now (legs, shoulders, ring chain, later hands + trinket) → Penelope's Rose at 55
→ Bad Hat at 56 → Lorespinner at 57 → Stratholme/Scholomance/UBRS at 57-58 while banking Reals.

---

## 5. His own Tailoring, 231 → 300 (OWN recipe table; reagent prices house 114, Dec 24)

| Skill | Item (id) | Bind | Stats | Reagents | Pattern | Verdict |
|---|---|---|---|---|---|---|
| 225 | Earthenweave Boots (254093) | BoE | UNKNOWN | 4 Bolt of Runecloth, 2 Essence of Earth, 2 Rugged Leather, 1 Rune Thread | source unknown in our table | read the tooltip |
| 235 | **Gilded Gloves (254095)** | **BoP** | 29 heal, 10 Int, 8 Spi (r50) | 8 Bolt of Runecloth, 4 Heavy Silken Thread, 4 Magenta Dye, 4 Cerulean Dye, 4 Gold Bar | drop (gear.yaml: sells ~0.4g) | **+11 over Dreamweave Gloves; 4 skill points away; best self-craft now** |
| 235 | **Gilded Sandals (254107)** | **BoP** | 31 heal (r50) | 10 Bolt of Runecloth, 4 Heavy Silken Thread, 10 Magenta Dye, 6 Cerulean Dye, 14 Gold Bar, 4 Pristine Leather | 90 Merchant's Favor, Honored with Durotar Supply and Logistics | **+25 over his boots**; gated by the reputation |
| 215 | Gilded Waistcord (254081) | BoP | 29 heal (r47) | 8 Bolt of Runecloth, 4 HST, 8 Magenta, 5 Cerulean, 12 Gold Bar | 60 Favor (Friendly) | +3 only: skip |
| 205 | Nethergeld Cuffs (254061) | BoP | 20 heal, 7 Int (r45) | 18 Bolt of Mageweave, 3 HST, 6 Magenta, 4 Cerulean, 10 Gold Bar, 4 Greater Nether Essence | 60 Favor | Timesaver's best pre-raid wrist by its own weights; Earthenweave Cuffs (22 heal, 10 Spi, 1.6g) is as good: skip |
| 240 | Earthenweave Mantle (254119) | BoE | 26 heal, 12 Spi | 6 Bolt of Runecloth, 1 Essence of Earth, 1 Rune Thread | unknown | mats ≈ 3.3g vs **2.0g on the house: buy, don't craft** |
| 245 | Earthenweave Leggings (254125) | BoE | 37 heal, 16 Spi | 6 Bolt, 2 Essence of Earth, 1 Rune Thread | unknown | mats ≈ 4.9g vs 3.3g: buy |
| 250 | Earthenweave Vest (254121) | BoE | 40 heal, 17 Spi | 8 Bolt, 1 Essence of Earth, 1 Rune Thread | unknown | mats ≈ 3.8g vs 2.0g: buy |
| 255 | Earthenweave Cuffs (254131) | BoE | 22 heal, 10 Spi | 5 Bolt, 1 Essence of Earth, 1 Rune Thread | unknown | mats ≈ 3.0g vs 1.6g: buy |
| 260 | Earthenweave Crown (254137) | BoE | UNKNOWN | 6 Bolt, 3 Essence of Earth, 1 Rune Thread | unknown | mats ≈ 6.6g vs 4.2g: buy |
| 255 | Wisdom of the Timbermaw (19047) | BoE | 31 heal, 14 Int, 9 Spi | 8 Bolt, 3 Essence of Earth, 3 Living Essence, 2 Ironweb Spider Silk | Meilosh, Felwood, 2.2g (Timbermaw rep; standing not in our table) | mats ≈ 33g = house price: no saving |
| 230 | Mooncloth (cloth) | - | - | 2 Felcloth (2.8g) → Mooncloth sells 42.8g | Qia, Winterspring, 2g | cooldown craft: this is the gold maker, see the Tailoring plan |
| 245 / 270 / 270 / 275 | Mooncloth Leggings 14137 / Vest 14138 / Boots 15802 / Robe 18486 | BoE | UNKNOWN | 4 Mooncloth each + runecloth (+2 Black Pearl boots, +2 Golden Pearl robe) | drop / drop / unknown / Shen'dralar Provisioner 4g | ≥171g of Mooncloth each: no |
| 275 | Mooncloth Shoulders (14139) | BoE | 37 heal, 11 Spi | 5 Bolt, 5 Mooncloth, 1 Rune Thread | drop | ≈ 216g mats; house 251g |
| 280 | Mooncloth Circlet (14140) | BoE | 51 heal, 15 Spi | 4 Bolt, 6 Mooncloth, 1 Azerothian Diamond, 2 Enchanted Leather, 2 Rune Thread | drop | ≈ 262g mats; house 225g: buy if ever |
| 280 | Mooncloth Gloves (18409) | BoE | UNKNOWN | 12 Bolt, 6 Mooncloth, 2 Golden Pearl, 2 Rune Thread | unknown | Timesaver's best hands |
| 295 | Swarmtender's Footpads (275609) | BoE | 43 heal | 5 Bolt, 1 Small Brilliant Shard, 3 Essence of Water, 6 Rune Thread | Mishta, Silithus, 7.5g (Cenarion Circle; Method: Honored) | **mats ≈ 14g vs 70g on the house: best craft-for-self AND a seller, if the rep is reachable** |
| 285 / 290 | Swarmtender's Gloves 275607 / Cord 275608 | BoE | UNKNOWN | 4 or 6 Bolt, 1 Small Brilliant Shard, 3 Essence of Water, 6 Rune Thread | Mishta, 7.5g each | house 15g / 22g |
| 295 | **Truefaith Vestments (14154)** | **BoP** | 73 heal, 16 Spi (r57) | 12 Bolt, 8 Mooncloth, 2 Righteous Orb, 2 Golden Pearl, 8 Ghost Dye, 2 Rune Thread, 10 Viridian Dye | drop | ≈ 357g of mats (342g is Mooncloth; 16 Felcloth + 8 cooldowns if he makes his own). Method's and Timesaver's best chest, and Method/CC keep it in the **raid** list |
| 295 | Belt of the Archmage (18405) | BoE | UNKNOWN | 16 Bolt, 8 Ghost Dye, 8 Mooncloth, 10 Essence of Water, 10 Essence of Fire, 4 Large Brilliant Shard… | drop | no |
| 300 | Conviction: Pauldrons / Handguards / Boots / Leggings (2739xx) | BoE | CC: Pauldrons 37 heal 13 Int 15 Spi; Handguards 26 heal 14 Int 13 Spi 5 mp5; Boots 24 heal 21 Int | 3 Malleable Essence of Nature (87g each), 2 Mooncloth, 16 Bolt, 8 Rune Thread (Leggings 5 / 3 / 22) | Aisarra Nightmeadow, Mount Hyjal (price/rep not in our table) | ≈ 350g of mats each; house 400-700g. Tier 1 set piece you can wear before raiding; "one crafted tier piece at a time" (CC, unchecked) |

Reading: for a frugal healer Tailoring's value is (1) **Gilded Gloves at 235 now**, (2) **Truefaith Vestments** as the
long-term chest that only a tailor can have, (3) Swarmtender's Footpads if Cenarion Circle rep comes. Everything
Earthenweave is cheaper to buy than to make (reagent costs above leave out the Rune Thread). No "Favor" healing piece exists above skill 235 in our recipe table.

---

## 6. Tier 0 (Devout) and Tier 0.5 (Virtuous)

- **Vestments of the Virtuous (T0.5), 8 pieces, set bonuses: confirmed on the Forever tooltip today (A)** — table in 1a.
- **Devout (T0) set bonuses: only one line is held**: "3 Devout pieces: +18 healing" (gear.yaml, read from Wowhead's
  Forever tooltip on Dec 21; A-prior). The 2/4/6/8-piece lines are **UNKNOWN in Forever** (the Devout Robe tooltip, 16690,
  was queued and not fetched).
- Devout pieces: Bracers 16697 / Belt 16696 / Gloves 16692 are bind on equip (OWN) and cost ~1.9g each. Sandals 16691
  (Maleki, Strat UD 17%: 11 heal, 10 Int, 17 Spi, r54), Crown 16693 (Gandling), Skirt 16694 (Baron Rivendare 9.3% per
  Timesaver), Mantle 16695, Robe 16690 (Drakkisath, UBRS) are drops; their binding in Forever was not checked.
- T0.5 chain (B: ConquestCapped step numbers, wowtbc.gg quest names; gear.yaml Dec 21: starts at level 58 with Mokvar in
  Orgrimmar, 20g then 80g for the first two steps — **cost and start level unchecked**):

| Step | Trade in → get | Virtuous stats (CC, B unchecked; Crown A) | Quest name (wowtbc.gg) |
|---|---|---|---|
| 1 | Devout Bracers → Virtuous Bracers 226949 | 18 heal, 9 Int, 11 Spi | An Earnest Proposition |
| 2 | Devout Gloves → Virtuous Mitts 226950; Devout Belt → Virtuous Belt 226948 | Mitts 24 heal, 11 Int, 18 Spi; Belt UNKNOWN | Just Compensation |
| 3 | Skirt 226946, Sandals 226952, Mantle 226951 | Skirt 31 heal 16 Int 18 Spi; Sandals 20 heal 13 Int 20 Spi 2 mp5; Mantle 22 heal 13 Int 12 Spi | Anthion's Parting Words |
| 4 | Crown 226947, Robe 226945 | Crown 33 heal 17 Int 16 Spi 1% crit (A); Robe 37 heal 16 Int 15 Spi 1% crit | Saving the Best for Last |

  CC's totals for the full Virtuous-based pre-raid set: 547 heal + 23 (6-piece), 171 Spi, 126 Int, 2% crit, 10 mp5 + 8
  (3-piece). Its "realistic" set: 526 heal + 23, 134 Spi, 137 Int, 26 mp5.
- Phase 1 tier (Vestments of Conviction, 6 pieces; Timesaver + Method, B): 2 = +10 Spirit; 3 = Fear Ward cooldown -60 s;
  4 = +26 healing / +9 damage; 5 = Penance and Prayer of Mending cooldowns -1 s. Method: 4-piece for deep Holy, 5-piece
  for the hybrid build.
- Our client table also holds old-id rows named Virtuous Crown/Robe/Sandals/Skirt/Bracers/Mantle/Belt (22078-22085) and
  placeholder rows 226961-226968 ("Virtuous Wrists", set 1675). Guides and Wowhead use 226945-226952 for the healer set.

---

## 7. Stat weights for healers

| Source | Date | Priority / weights | Derivation shown? |
|---|---|---|---|
| Method | Dec 16 (1.60.1) | Healing ≥ Spirit > mp5 > Int > Sta > Crit | no |
| Icy Veins | Nov 4 (launch day, "preliminary") | Healing > mp5 > Spirit > Int > Crit; 15 mana per Int; ~59.2 Int per 1% spell crit; mana per 2 s tick: out of the 5-second rule 12.5 + Spi/4 + mp5/2.5; inside, with Meditation, (12.5 + Spi/4)×0.5 + mp5/2.5 | formula only |
| Timesaver | Dec 21 | Healing > Int > mp5 > Spirit > Crit > Sta ("weights are its own", numbers not shown) | no |
| RankedBoost | Dec 15-19 | mp5 > Haste > Spell Healing > Spell Power > Int > Crit (per `01-holy-guides.md`: mp5 1.77, Haste 1.12, SP 1.00, Int 0.90, Crit 0.70, Spirit 0.47) | no |
| ConquestCapped | Dec 23 | on a separate stat page, not read | - |
| Ours (`priest-stat-weights.py`) | Dec 21 | short fight: Heal 1, Spirit 0.25, Int 0.07, crit% 3.9; mana-limited 5 min: Heal 1, Spirit 2.0, Int 1.6, mp5 5.7, crit% 3.9 | yes, but built on Icy Veins' unverified regen formula |

No guide publishes a derived weight for Forever. The guides disagree on Spirit vs mp5 vs Int; all agree +healing is first
and crit last. The practical reading for buying: **+healing decides between cheap pieces; Spirit and Int are tiebreakers;
mp5 only matters once fights are long enough to run dry.**

---

## 8. Guide claims unchecked (B; not confirmed on a Forever tooltip)

- Every stat line marked "B unchecked" in section 2 (ConquestCapped's numbers for the Virtuous set except the Crown, Band
  of Mending, Rosewine Circle, Ogreseer Tower Boots, Boots of the Full Moon, Naturopathy Footpads, Maiden's Circle, Tome
  of Divine Right, Thaurissan's Royal Scepter, Masterwork Crimson Hammer, The Hammer of Grace, Staff of Metanoia, Torch of
  Light, Wand of Eternal Light, Mindtap Talisman, Burst of Knowledge, Lei of the Lifegiver, Warden's Signet of Resolve,
  crafted Conviction pieces).
- Drop rates (Timesaver/Wowhead-derived): Ramstein 11%, Baron robe 14%, Darkvire 21%, Roccor 22%, Illyanna 21%, Alzzin
  17%, Argelmach 22%, Flamelash 24%, Mor Grayhoof 20%, Kromcrush 23%, Vosh'gajin 13%, Vectus cloak 3.4%.
- **Band of Mending: Dathrohan about 2% (Timesaver; CC "once in 50"), but about 1 in 5 from "Sothos and Jarien's
  Heirlooms" chest** (CC; Icy Veins names the chest too). That chest is the T0.5-era summoned-boss content: unchecked.
- "Only one crafted tier (Conviction) piece can be worn at a time" (CC, text cut off).
- Enchants the guides attach (Icy Veins / Timesaver; names only, effects unchecked): head Arcanum of Focus (18330) or
  Lesser Arcanum of Voracity (11649); bracer Healing Power (+24); gloves "Minor Haste" (IV) vs "Healing Power +35 heal /
  +12 dmg" (Timesaver); chest Greater Stats or Major Intellect (+10) or **Mystic Rugged Armor Kit (252487)** on chest /
  hands / legs in the affordable list; cloak Superior Defense (+70 armor); boots Speed / Minor Speed / Spirit +5; neck
  Healing Power; 1H weapon Healing Power (+55) or Insight; 2H Mighty Healing Power; off hand Excellent Spirit or
  "Wisdom +6 Int +5 Spi". **Forever lets off-hand frills, necks and (via armor kits) more slots be enchanted.**
- T0.5 costs 20g + 80g and starts at 58 (gear.yaml, from the Dec 21 digest).
- Reals: 1 per level-55+ boss per day, cap 165, about 11 an hour (Dec 21 digest).

## 9. Contradictions

| Topic | Claim A | Claim B | Better supported |
|---|---|---|---|
| Best pre-raid set | T0.5 Virtuous in 6-7 slots (Icy Veins Dec 14, CC Dec 23, RankedBoost) | Crafted Mooncloth/Truefaith/Swarmtender + drops (Method Dec 16, Timesaver Dec 21) | Per piece Virtuous has less +healing (e.g. Robe 37 vs Truefaith 73; Crown 33 vs Mooncloth Circlet 51) but more Int/Spi/crit and the set bonuses (+23 heal at 6, 8 mp5 at 3). For a player with no gold the T0.5 route is the only real one; both are valid |
| Pre-raid wrist | Dryad's Wrist Bindings (Method; PvP rep) | Virtuous Bracers (IV, CC, RB); Nethergeld Cuffs (Timesaver) | no stats read for Dryad's; unresolved |
| Pre-raid neck | Animated Chain Necklace (4 guides) | Jeweled Amulet of Cainwyn (IV full, RB) | 33 heal + 7 Spi vs 18 heal + 18 Int + 10 Spi: the free drop wins on healing; the 170g epic only on the mana-limited score |
| Wand | Wand of Eternal Light (IV, CC, RB) / Bonecreeper Stylus (Method, IV affordable) / Torch of Light (Timesaver, wowtbc) | | Torch of Light is a 294g epic; a wand is 9-17 healing either way: lowest priority slot |
| Devout Bracers healing | gear.yaml: 11 on the item + Lesser Healing Power enchant listed at +16 = 27 | his synced gear shows 29 for the enchanted bracer (enchant id 907) | one of the two numbers is off by 2 (bracer 13, or enchant +18): read both tooltips in game |
| Stat priority | Method: Spirit second | Icy Veins: mp5 second; Timesaver: Int second; RankedBoost: mp5 first, Spirit last | none derived; see section 7 |
| Conviction ids | 2809xx (Method, Icy Veins) | 2739xx (our house data; CC for Boots) | both exist: 2739xx = crafted BoE, 2809xx = raid/token (CC text supports; unchecked) |
| Stormcloth Vest | gear.yaml header: "+58 in Forever, +29 in Classic" | not in any guide read today | our table has it (10020, r40, BoE) but no price on Dec 23; if +58 is right it beats every chest under level 57 except Truefaith — **re-read this tooltip** |

Against "What we already hold" in the brief: nothing in the brief is contradicted by what I read. Additions: Reals pieces
all need level 60 (OWN confirmed); Vestments of the Virtuous bonuses now tooltip-confirmed.

## 10. Unknown in Forever (could not be sourced; not filled from Classic)

1. Which random suffixes give +healing and how much per item level ("of Healing", "of the Prophet", others).
2. Devout set bonuses other than 3-piece +18 healing; whether Devout Crown/Robe/Skirt/Mantle/Sandals bind on pickup.
3. Stats of Earthenweave Crown, Gloves, Boots; Greater Eternal Wand; Brilliant Wand; Mooncloth Gloves/Leggings/Boots/
   Vest/Robe; Swarmtender's Gloves/Cord; Dormant Heart of the Mountain; Virtuous Belt; Devout Crown/Robe/Skirt/Mantle.
4. The Reals vendor's complete list (any item under level 60? any other cloth healer piece?).
5. T0.5 chain: exact level gate, gold cost per step, materials, which dungeons, in Forever.
6. Pattern sources for the Earthenweave line, Mooncloth Gloves/Boots (marked "unknown" in our recipe table), and the
   price/reputation for Aisarra Nightmeadow's Conviction patterns; Timbermaw / Cenarion Circle standing needed for
   Wisdom of the Timbermaw and Swarmtender's patterns (Method says Cenarion Circle Honored for the Footpads).
7. Required level of the Hyjal quest rewards and of Virtuous pieces (tooltip shows none).
8. Whether Royal Seal of Eldre'Thalas's class book is cheap on our house (not in the price tables I searched).

## 11. Tricks and min-max details

- **+95 healing for about 12g by level 54** from four auction pieces (section 3a) — the best value in this whole file.
- **Legs first:** his trousers carry 0 healing; any of Earthenweave Leggings (53), Senior Designer's (BRD), Padre's (56)
  adds 37.
- **Glowing Brightwood Staff is wearable at 49** (150 heal, 29 Int): Icy Veins' and Method's 2H pick even at 60. 220g, so
  not now — but it is the one epic that would last from 52 into raids.
- **Keep (never vendor/disenchant) Devout Bracers, and buy Devout Belt + Gloves at ~1.9g** before 58: they are the T0.5
  turn-ins and the price rises as more players hit 58-60 (Dec 24 lows were already 3.0g and 5.1g).
- **3 Devout pieces = +18 healing** (A-prior): Bracers + Belt + Gloves worn together give 37 + 18 = 55 healing from
  5.6g of gear; but Belt (11) and Gloves (15) would replace a 26 and an 18 piece (-18), so the net healing is about zero
  (he gains their Int/Spirit): bank them for T0.5 rather than wear them, unless the full set-bonus list says otherwise.
- **Bank Reals from 55** (cap 165) and spend at 60: Blessed Band (75) + Drape (75) first = 150 Reals for about +41 net healing
  (ring 9 → 31, cloak 12 → 31), then Serenity Field (125), then Cinch (100).
- **Tailor-only BoP**: Gilded Gloves (skill 235, 29 heal) now, Truefaith Vestments (295) later. Enchanter-only BoP:
  Brilliant Wand (275), Dormant Heart of the Mountain trinket. His two professions each hold one exclusive healer piece.
- Buy Earthenweave, don't craft it: house price is below reagent cost on every piece (crafters level through it).
- Swarmtender's Footpads: ≈14g of reagents against a 70g house price, if he can reach the Cenarion Circle vendor pattern.
- Royal Seal of Eldre'Thalas is in five of six guides and costs only the class book + a Dire Maul library run.
- Fordring's Seal ("In Dreams") is in all six lists: start the Western Plaguelands chain as soon as it opens.

## 12. In-game tests Andrew should run

1. At the auction house search **"of Healing"** and **"of the Prophet"** (level 45-60, cloth + wands + rings/cloaks):
   screenshot one tooltip of each. Settles Unknown 1.
2. Hover **Stormcloth Vest** (is it +58 healing?), **Earthenweave Crown / Gloves / Boots**, **Greater Eternal Wand**,
   **Mooncloth Gloves** in the house or the Tailoring/Enchanting trainer list.
3. Read his own **Devout Bracers** tooltip: bare healing (11 or 13?), the enchant line (+16 or +18?), and the set
   panel — write down **every Devout set bonus line**.
4. At Pix Xizzix in Booty Bay: page through the Reals list and note every cloth/ring/neck/trinket and its cost.
5. In Orgrimmar find Mokvar: does the T0.5 quest show at 52 (level gate), and what does step 1 ask for?
6. Tailoring window: is **Gilded Gloves** learnable (does he own the pattern; what does it sell for), and what does
   Durotar Supply and Logistics still need for Honored / 90 Favor (Gilded Sandals)?
7. Check the Hyjal quest reward tooltips for a "Requires Level" line when he gets there at 55.

## 13. Fetch queue (not read; in priority order)

1. https://www.wowhead.com/forever/guide/item-suffixes-in-wow-forever · https://wowforever.be/guides/item-suffixes/ ·
   https://foreverchanges.pro/item/10247/masters-boots
2. Tooltips `https://nether.wowhead.com/forever/tooltip/item/<id>`: 16690 (Devout set bonuses), 10020, 254137, 254075,
   254093, 249237, 249385, 18409, 226945, 226946, 226948-226952, 16691-16697, 272394, 272407, 272413, 272439, 22334,
   13178, 13282, 18507, 287038, 13001, 22319, 11928, 276404, 11923, 22394, 279246, 22254, 18371, 11832, 19312, 275983,
   19595, 13958, 12626, 273924-273927, 18469, 16058, 18723, 13346, 13360, 15805, 18491, 18386, 12554, 11841.
3. T0.5: https://www.foreverwiki.net/tier-0-5/priest/ · https://conquestcapped.com/guides/wow-forever/wow-forever-tier-0-5-questline/ ·
   https://classicwowforever.com/tier-sets/priest/tier-0-5/ · https://wowcalc.net/en/forever/guides/tier-0-5
4. Reals vendor: https://warcraft.wiki.gg/wiki/Pix_Xizzix
5. Tailoring: https://www.method.gg/wow-forever/all-tailoring-recipes-and-best-tailoring-items-to-craft-in-wow-forever ·
   https://warcraft.wiki.gg/wiki/Forever_tailoring_patterns · https://www.warcrafttavern.com/forever/guides/tailoring-patterns/
6. Method's alternatives + fire-resistance tables (same URL as Method above; only summarised), RankedBoost offset
   100000, warcrafttavern / wow.gg / Wowhead Forever holy priest gear pages (never reached).
