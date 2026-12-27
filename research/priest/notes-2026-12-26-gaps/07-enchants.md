# enchants: enchants and profession-made items for the priest (Dec 25, 2026)

Agent `enchants`. Scratch and scripts: `/home/user/gaps/work/enchants/` (`ench_spells.txt` = every Enchanting craft
in the game files with skill, rod, reagents and text; `enchants2.txt` = every enchant in the simulator database with
stats and source; `tailoring.txt` = every Tailoring and Enchanting crafted item with stats, skill, pattern and source).

## Sources and what each one is worth

| Key | What | Grade |
|---|---|---|
| TT | `/home/user/sim/assets/database/tooltips.json` and `tooltips_extra.json`: the game's own spell and item text, generated from the client files (build 1.60.1.x; the exact build of the dump is not stated in the files I read). Spell key `k` = profession and skill; item key `b` = binding (1 pickup, 2 equip, none = tradeable), `g` = reputation needed (0 Hated … 7 Exalted) | SOURCED-GAME |
| DB | `/home/user/sim/assets/database/db.json` `enchants[]` / `items[]`: stats, phase, sources. Sources come from the Questie and AllTheThings addon databases (`assets/db_inputs/*_db.json`), so "sold by / dropped by" is addon data, one step below the client files | SOURCED-GAME (stats), SOURCED-SIM (sources) |
| API | `/home/user/datastore/static/recipes.jsonl`, lines without `source`: Blizzard's live recipe API (reagents only) | SOURCED-GAME |
| EV | `/home/user/sim/docs/evidence/EV-*.md`: measured combat logs | SOURCED-SIM (measured) |
| SYNC | `/home/user/datastore/sync/acct-ccecbd46/WowGold.lua`, Edgarr, synced 2026-12-25 22:42 UTC | MEASURED |
| AH | `/home/user/datastore/daily/<house>/2026-1*.csv` | MEASURED |
| WEB | wow-professions.com/forever/npc/beneris (stored copy Dec 25), warcraft.wiki.gg/wiki/Beneris (stored copy Dec 17), timesaver.gg (in our YAML): three sites, no primary | SOURCED-WEB |

**One rule found that changes how to read all of it.** The client files (TT) and Blizzard's live API disagree on the
reagents of 43 of the 262 Enchanting recipes and of many Tailoring recipes (not counted), all Forever-new ones (Merchant's Favor
formulas, raid crafts). The live API is always the higher count (Necklace - Healing Power: 2 Large Radiant Shard in the
client, 5 live; Gilded Sandals: 6 bolts and 6 Gold Bar in the client, 10 and 14 live). `config/gear.yaml:122` records that Wowhead's Forever
tooltip also showed 5 for that necklace (Dec 25). So **reagent counts come from the API table; effects, skill, rod and binding come from TT**
(a hotfix could also have changed an effect, which no local file would show). Full diff:
examples in section 2.

---

## 1. Findings table

### 1a. Every priest enchant by slot (effect, skill, rod: TT; source: DB; "self" = can Andrew cast it at Enchanting 225 with his Truesilver rod)

Trainer recipes carry no skill number in the game files (`k` absent): their skill is from
`config/professions/enchanting.yaml` (timesaver.gg, B). Every one of the 60-odd recipes that DO carry a skill in the
game files matches that YAML exactly, so the YAML's trainer numbers are probably right, but they stay B.

| Slot | Enchant (craft spell / effect id) | Effect | Skill | Rod | Formula source | Self at 225? |
|---|---|---|---|---|---|---|
| Weapon 1H | Insight (1248757 / 8216) | 35% per cast to gain +100% Spirit for 10 s, 45 s cooldown (EV-0229, measured: 43/128, 38/105, 33/101, 20/60; smallest gap 45.0 s). Rolls once per cast. Low ranks roll less: full chance down to 12 levels under you, zero from 32 under (`sim/core/aura_helpers.go:742`) | 140 | Silver | Beneris, Barrens: 45 Favor, no standing (WEB x3) | **Yes** once bought. He has 90 Favor |
| Weapon 1H | Revelation (1248805 / 8217) | after a non-periodic spell fails to crit, 8% (observed) to give the next non-periodic spell +100% crit; chance falls as crit rises | 140 | Silver | Beneris, 45 Favor | Yes once bought |
| Weapon 1H | Healing Power (22750 / 2505) | +55 healing, +19 damage | 300 | Arcanite | Formula 18260, **binds on pickup** (TT), drops in **the Barrow Deeps and Hyjal Summit** (DB). Never on any of our 7 houses (AH) | No |
| Weapon 1H | Spell Power (22749 / 2504) | +30 damage and healing (TT text says "damage"; DB gives both) | 300 | Arcanite | Formula 18259, same raids, binds on pickup | No |
| Weapon 1H | Mighty Spirit (23803) / Mighty Intellect (23804) | +22 Spirit / +22 Intellect | 300 | Arcanite | Lokhtos Darkbargainer, BRD: Thorium Brotherhood **Honored / Revered** (TT `g` 5 / 6). He is Neutral 100/3000 (SYNC) | No |
| Weapon 1H | Grand Sorcerer (1231164) | 7% on spell hit: 350-450 mana and +70 spell power 20 s | none in files | Arcanite | no source; 0 of 3,055 raiders wear it (EV-0282) | Not in the game yet |
| Staff (2H) | Lesser Spirit (13380) | +5 Spirit | 110 | Copper | known (SYNC) | **Yes, known** |
| Staff | Lesser Intellect (7793) | +5 Intellect | 100 | Copper | Kithas, Nata Dawnstrider (DB) | Yes once bought |
| Staff | Major Spirit (20035) / Major Intellect (20036) | +9 Spirit / +9 Intellect | **300** / **300** | **Arcanite** | drops: Scholomance trash / Stratholme trash | No |
| Staff | Mighty Healing Power (1248636) | +100 healing, +34 damage | 300 | Arcanite | Beneris, 240 Favor, Honored | No |
| Staff | Mighty Spell Power (1248607) | +55 damage and healing | 300 | Arcanite | Beneris, 240 Favor, Honored | No |
| Staff | Spellblasting (1219580) | +65 spell power | 300 | Arcanite | Beneris, 240 Favor, Honored; needs 1 **Blood of Heroes** (binds on pickup) | No |
| Off-hand (held) | Wisdom (1219579) | +6 Intellect, +5 Spirit | 300 | Arcanite | Beneris, 240 Favor, Honored. 114 raiders wore it Dec 9 (EV-0282) | No |
| Off-hand | Excellent Spirit (1219578) / Superior Intellect (1219577) | +12 Spirit / +9 Intellect | 300 | Arcanite | reward of the quest **Dust to Dust (96422)**; worn by 0 of 3,055 on Dec 9 | No |
| Shield | Spirit, Greater Spirit, Superior Spirit | +5 / +7 / +9 Spirit | 180 / 230 / 280 | | shield only (`enchantType` Shield, DB): not for a held off-hand | n/a |
| Head / legs | Arcanum of Focus (item 18330) | +8 healing and spell damage; "does not stack with other enchantments" for the slot; binds on pickup | none | none | quest Libram of Focus (7484, Dire Maul). Questie lists its items: Libram of Focus, Pristine Black Diamond, Large Brilliant Shard, Skin of Shadow (counts not in the data). Libram 8.0g on house 114 Dec 24 (AH) | anyone |
| Head / legs | Lesser Arcanum of Voracity (11645-11649) | +8 to one stat (11648 Intellect, 11649 Spirit) | none | none | quest Libram of Voracity (4484, Burning Steppes): Black Diamond, Whipper Root Tuber, Crystal Force + libram | anyone |
| Head / legs | Lesser Arcanum of Rumination (11622) | +150 mana | | | quest 4463: Black Diamond, Black Blood of the Tormented, Gizzard Gum + libram | anyone |
| Head / legs | Prophetic Aura (19789), priest only | +10 Stamina, +24 healing, 4 mp5 | | | Zul'Gurub: **not open** (`tools/database/item_phases.go:31`) | Not in the game yet |
| Shoulder | Zandalar Signet of Serenity (20078) | +33 healing | | | Zul'Gurub: not open | Not in the game yet |
| Shoulder | Chromatic Mantle of the Dawn (18182) | +5 all resistances | | | Argent Dawn quartermasters / quest 5517 | anyone |
| Shoulder | Power / Resilience of the Scourge | +15 spell power / +31 healing and 5 mp5 | | | Naxxramas: not open | Not in the game yet |
| Cloak | Resistance (13794) | +3 all resistances | 205 (B) | Truesilver | trainer | **Yes, known; it is on his cloak** (SYNC `e` 903) |
| Cloak | Greater Defense (13746) | +60 armor | 205 (B) | Truesilver | trainer (Hgarth, Annora) | Yes once trained |
| Cloak | Superior Defense (20015) | +70 armor | 285 | Truesilver | Lorelae Wintersong, Moonglade | No |
| Cloak | Greater Resistance (20014) | +5 all resistances | 265 | Truesilver | drop, Sunken Temple trash | No |
| Cloak | Greater Fire / Nature Resistance | +15 | 300 | Arcanite | Kania, Silithus: Cenarion Circle Friendly / Honored | No |
| Cloak | Subtlety (25084) | -2% threat | 300 | Arcanite | Ahn'Qiraj: not open; 0 wearers | Not in the game yet |
| Chest | Minor Intellect (7443) | +2 Intellect | 20 | Copper | known | Yes (worthless) |
| Chest | Greater Intellect (13663) | **+6 Intellect** | 185 (B) | Golden | trainer | Yes once trained |
| Chest | Lesser Stats (13700) | **+2 all stats** | 200 (B) | Golden | trainer | Yes once trained |
| Chest | Superior Intellect (13917) | **+8 Intellect** | 230 (B) | Truesilver | Annora only (trainer x1) | No (Artisan) |
| Chest | Stats (13941) | **+3 all stats** | 245 (B) | Truesilver | Annora only | No |
| Chest | Major Intellect (20028) | +10 Intellect | 290 | Truesilver | drop: Scarlet Enchanter, Eastern Plaguelands | No |
| Chest | Greater Stats (20025) | +4 all stats | 300 | Arcanite | world drop | No |
| Chest | Absorption (1249071) | 25% per hit taken to absorb 50, at most once per 5 s | 220 | **Silver** | Beneris, 120 Favor, Friendly | Yes once bought |
| Chest | Living Stats (1213616) | +4 all stats, +15 Nature resistance | none in files | Arcanite | no source; 0 wearers (EV-0282) | Not in the game yet |
| Chest/legs/hands/feet | Mystic Thick Armor Kit (252462) | +5 spell power, +32 armor; "only usable on items level 25 and above"; requires level 40 | Leatherworking item | | AH | **On his chest and legs** (SYNC `e` 8489) |
| same | Mystic Rugged Armor Kit (252487) | +6 spell power, +40 armor; items level 35+; requires level 50 | | | AH | n/a |
| Bracer | Greater Spirit (13846) | **+7 Spirit** | 220 | Truesilver | world drop | **Known, on his bracers** (SYNC `e` 907) |
| Bracer | Lesser Healing Power (1248498) | **+16 healing, +6 damage** | 205 | Truesilver | Formula 249489 (binds on pickup): quest **Mysterious Mysticism (92755, Desolace)**, which asks for Greater Mystic Essence, or vendors Gorhak / Molkar (Desolace). No reputation on the item itself (TT `g` empty). He has not done 92755 (SYNC) | **Yes once he has the formula** |
| Bracer | Intellect (13822) | +5 Intellect | 210 (B) | Truesilver | trainer | Yes once trained |
| Bracer | Greater Intellect (20008) | +7 Intellect | 255 | Truesilver | drop, Vilebranch Shadowcaster (Hinterlands) | No |
| Bracer | Superior Spirit (20009) | +9 Spirit | **270** | Truesilver | world drop (formula 1.0g on house 114, Dec 24) | No |
| Bracer | Superior Intellect (1248661) | +9 Intellect | 300 | **Truesilver** | Beneris, 240 Favor, Honored | No |
| Bracer | Mana Regeneration (23801) | 4 mana per 5 s | 290 | Arcanite | Argent Dawn quartermasters, **Honored** (TT `g` 5) | No |
| Bracer | Healing Power (23802) | +24 healing, +8 damage | 300 | Arcanite | Argent Dawn quartermasters, **Revered** (TT `g` 6). He is Neutral 550/3000 | No |
| Bracer | Greater Spellpower (1220624) | +16 spell power | 300 | Arcanite | Beneris, 240 Favor, Honored | No |
| Bracer | Spell Power (1217189) | +12 | none | Arcanite | no source, 0 wearers | Not in the game yet |
| Gloves | Minor Haste (13948) | +1% attack and casting speed | 250 (B) | Truesilver | Annora only | No (Artisan + 25 points) |
| Gloves | Healing Power (25079) / Shadow Power (25073) | +35 healing +12 damage / +20 Shadow damage | 300 | Arcanite | Ahn'Qiraj: **not open**; 0 of 3,055 raiders wear either (EV-0282) | Not in the game yet |
| Gloves | Holy Power (1213622) | +20 **Holy damage** (no healing) | 300 | Arcanite | Beneris, 240 Favor, Honored | No; useless to him |
| Boots | Minor Speed (13890) | **+4% movement speed** | 225 (B) | Truesilver | trainer | **Known, on his boots** (SYNC `e` 911) |
| Boots | Lesser Spirit (13687) | +4 Spirit | 190 | Golden | world drop | Yes with the formula |
| Boots | Spirit (20024) | +5 Spirit | 275 | Truesilver | world drop | No |
| Boots | Speed (1328948) | +8% movement speed | 280 | Truesilver | Beneris, 180 Favor, Honored | No |
| Boots | Stamina (13836) | +5 Stamina | 215 (B) | Truesilver | trainer | Yes, known |
| Neck | Healing Power (1249058 / 8219) | +11 healing, +4 damage | 210 | Truesilver | Beneris, 120 Favor, Friendly. Live reagents: 3 Greater Nether Essence, **5** Large Radiant Shard, 4 Dream Dust, 4 Pyrite, 4 Rosecap (API) | **Yes once bought** (needs Friendly: he is Neutral 2000/3000) |
| Neck | Spell Power (1249057 / 8218) | +6 damage and healing | 210 | Truesilver | Beneris, 120 Favor, Friendly. Live reagents: 5 GNE, **3** LRS, 8 Dream Dust, **4** Cerulean, **4** Magenta (API) | Yes once bought |
| Ring | none | no ring enchant exists: none among the 248 enchants in DB (no `type` 11 or 12) | | | | |

Item-level or required-level limits on the item being enchanted: the game text of every Enchanting craft states
none; only the armor kits do (item level 25+ for Thick, 35+ for Rugged). **STILL UNKNOWN** whether a hidden limit
exists (the craft spells' level fields are not in the simulator's data). Check: none needed for his gear (all his
pieces are item level 41+).

**Best self-castable per slot today (Enchanting 225, Truesilver rod):**
- Weapon: nothing he knows. **Insight** after 45 Favor (he has 90).
- Bracer: Greater Spirit +7 (on). **Lesser Healing Power (+16 / +6) is better for both specs** and costs 2 Lesser
  Mystic Essence (about 8s each on house 114, Dec 24); the formula is one Desolace quest (92755) or vendor away.
- Chest: Greater Intellect +6 or Lesser Stats +2 are learnable, but the Thick kit already on it (+5 spell power) beats
  both on his weights. Keep the kit.
- Legs, gloves: Thick kit (on legs; check gloves).
- Head: nothing from Enchanting. Arcanum of Focus (+8) or Lesser Arcanum of Voracity (+8 Spirit or Intellect) are
  quest items anyone can apply; his Dreamweave Circlet has no enchant (SYNC).
- Boots: Minor Speed 4% (on). Cloak: Resistance +3 (on). Neck: Necklace - Healing Power after Friendly and 120 Favor.
- Off-hand, shoulders, rings: nothing exists that he can reach.

### 1b. Gaps closed (old text and the replacement)

| # | Gap | Answer | Grade | Evidence | Old text → replacement |
|---|---|---|---|---|---|
| 1 | Bracer Greater Spirit amount | +7 Spirit | SOURCED-GAME + MEASURED | TT spell 13846; DB enchant effect 907 = 7 Spirit; his bracers carry 907 | notes-08 1a "Spirit amount not read ... Classic's table has 907 as +7 (unconfirmed)" → "+7 Spirit (game files, spell 13846; his bracers carry effect 907)" |
| 2 | Boots Minor Speed amount | +4% movement speed | SOURCED-GAME | TT spell 13890 | notes-04 1d "slight movement speed" → "+4% movement speed"; README s.5 add "Minor Speed is 4%, Boots - Speed 8%" |
| 3 | His cloak's enchant 903 | Enchant Cloak - Resistance, +3 all resistances | SOURCED-GAME + MEASURED | DB enchant effect 903; spell 13794 | notes-08 1a "hover the cloak to settle it" → settled |
| 4 | Insight proc chance and cooldown | 35% per cast, 45 s internal cooldown, 10 s buff: at most 10 s in 45 s = **22% uptime**, so about +22% Spirit on average while chain-casting max-rank spells. Lower ranks roll less | SOURCED-SIM (measured logs) | EV-0229; DB `enchants` effect 8216 `procRate {rate 35, icdMs 45000, status 2 = game files}`; `sim/common/forever/enchants.go:304-325` | README s.5 "Weapon Insight (chance on cast: +100% Spirit for 10 s" → add "35% per cast, 45 s cooldown (EV-0229): about 22% uptime; down-ranked heals more than 12 levels under him roll less" |
| 5 | Revelation wording and chance | text in 1a; 8% (observed in logs, `status 3`) | SOURCED-GAME / SOURCED-SIM | TT 1248805; DB effect 8217 | notes-04 "unchecked" → confirmed |
| 6 | Chest "Intellect" line: mana or Intellect | Intellect: Minor +2, Lesser +3, Intellect +4, Greater +6, Superior +8, Major +10 | SOURCED-GAME | TT 7443, 7776, 13607, 13663, 13917, 20028 | notes-04 s.4 "unknown whether it gives mana or Intellect" → the list |
| 7 | Chest Lesser Stats / Stats | +2 / +3 all stats | SOURCED-GAME | TT 13700, 13941 | notes-04 1d "not read" → values |
| 8 | Cloak Greater Defense | +60 armor | SOURCED-GAME | TT 13746 | notes-04 "not read" |
| 9 | Skill for the old 265-300 formulas | Bracer Superior Spirit 270; Boots Spirit 275; Chest Major Intellect 290; Chest Greater Stats 300; 2H Major Spirit and Major Intellect **300**; Shield Superior Spirit 280; Cloak Greater Resistance 265 | SOURCED-GAME | TT `k` on each | notes-04 s.4 and 5b "not read" → values |
| 10 | Rod for the 290-300 enchants | Arcanite for all of: Weapon/Bracer/Gloves Healing Power, Spell Power, Mighty Spirit/Intellect, Mana Regeneration, 2H Major Spirit/Intellect, Greater Stats, every Off-Hand, Greater Spellpower, the three 2H Favor enchants, Subtlety. **Truesilver** for Major Intellect (chest), Bracer Superior Spirit/Intellect, Boots Spirit/Speed, Cloak Superior Defense | SOURCED-GAME | TT "Tools:" lines | notes-04 s.4 "which rod: unknown"; YAML `tool_guess` on Mana Regeneration, Superior Defense, Major Stamina, Greater Intellect, Greater Stamina, Necklace, Lesser Healing Power: **all confirmed**, drop the flag |
| 11 | "2H Major Spirit +9 for 39g is the value staff pick" | Wrong as a cheap pick: it needs skill 300 and the Arcanite rod | SOURCED-GAME | TT 20035 | notes-04 5c staff row: strike "best value" |
| 12 | Vendor, price, standing of the Favor formulas | Beneris (Horde), Barrens [49.7, 29.8]. 45 Favor, no standing: Insight, Revelation, Recovery, Glimmering Staff, Soulstaff, Orb of Mystic Insight, Orb of Souls. 120 Favor, Friendly: the five Necklace enchants, Chest Absorption, Dreamstaff, Radiant Staff, Truesilver Conduit, Twisting Essence Jar. 180, Honored: Brilliant Wand, Boots Speed. 240, Honored: 2H Mighty Healing Power / Mighty Spell Power / Spellblasting, Bracer Greater Spellpower / Superior Intellect, Off Hand Wisdom, Gloves Holy/Arcane/Natural Power. Enchanting Certification (title): 1,000 Favor | SOURCED-WEB (three sites agree; none primary). That he is the seller: SOURCED-SIM (DB) | wow-professions, warcraft.wiki.gg, timesaver | notes-04 contradiction "Friendly with DSL or 120 Favor": both, it is one vendor |
| 13 | Bracer Lesser Healing Power source | quest Mysterious Mysticism (92755, Desolace; Questie lists Greater Mystic Essence as its item) or vendors Gorhak / Molkar, Desolace | SOURCED-SIM (addon data) | `assets/db_inputs/questie_db.json`, `allthethings_db.json` item 249489; `questie_quests.json` "92755" | gear.yaml "Exalted with the Magram Clan or Honored with the Gelkis Clan": **no source supports a standing**; see 6 |
| 14 | Weapon Healing Power formula | binds on pickup; drops in the Barrow Deeps and Hyjal Summit | SOURCED-GAME (binding), SOURCED-SIM (source) | TT item 18260 `b` 1; DB enchant 2505 sources | notes-04 "rare, does not bind, drop (source not read)": the "does not bind" came from the Classic dataset line in `static/items.jsonl` (`source: wow-classic-items`). Replace with this row |
| 15 | Bracer Healing Power / Mana Regeneration standing | Revered / Honored with Argent Dawn | SOURCED-GAME | TT items 19447 `g` 6, 19446 `g` 5 | gear.yaml "vendor, Argent Dawn" → "Argent Dawn quartermasters, Revered"; notes "standing not read" |
| 16 | Gloves Healing Power, Shadow Power, Cloak Subtlety | In the files, not obtainable: Ahn'Qiraj drops, raid not open; 0 wearers Dec 9 | SOURCED-SIM | `tools/database/item_phases.go:35` (Ahn'Qiraj not opened); EV-0282 | notes-04 5c/5d and notes-08 1d list them as "best at 60": remove |
| 17 | Zul'Gurub head/leg/shoulder enchants | In the files (Prophetic Aura +10 Sta +24 healing 4 mp5; Signet of Serenity +33 healing), not obtainable: Zul'Gurub not open | SOURCED-GAME / SOURCED-SIM | DB effects 2590, 2604, phase 2 | notes "whether obtainable: not read" |
| 18 | Chest Living Stats, Bracer Spell Power, Grand Sorcerer/Arcanist, "skill 320" | In the files with no formula and no skill; nobody wears them | SOURCED-SIM | `item_phases.go:54` `unknownEnchantSpells`; EV-0282 | notes-08 1c "Method's first chest pick": not obtainable |
| 19 | Off-hand formulas marked "?" | Excellent Spirit and Superior Intellect: reward of quest Dust to Dust (96422). Wisdom: Beneris | SOURCED-SIM | DB sources; EV-0282 notes | notes-04 "?" |
| 20 | Kit slots and limits | chest, legs, hands, feet; Thick: item level 25+, requires 40; Rugged: item level 35+, requires 50 | SOURCED-GAME | TT spells 1254767, 1254770 | notes-04 "Head, Legs, Hands, Boots" (Method) is wrong: chest, not head |
| 21 | Arcanum of Focus | +8 healing and damage, head or legs, binds on pickup, does not stack with another enchant | SOURCED-GAME | TT 22844 | confirmed |
| 22 | Lesser Mana Oil, Wizard Oil | vendor formulas (20754 skill 250, 20755 skill 275; both tradeable), sold by **Kania, Silithus**; 1g and 2g (API `buy` 10000 / 20000); Truesilver rod | SOURCED-GAME + SOURCED-SIM | TT items; Questie + AllTheThings | already corrected in the YAML at HEAD; "unchecked in game" there can become "Questie and AllTheThings both list Kania" |
| 23 | Brilliant Mana / Wizard Oil | exist in the files (15 mp5 +30 healing; +36 and 1% crit); skill 300, Arcanite rod; formulas need **Zandalar Tribe Friendly / Honored** (Rin'wosho the Trader), a Zul'Gurub faction: not obtainable. Never listed (AH) | SOURCED-GAME | TT items 20757 `g` 4, 20756 `g` 5; spells 25130, 25129 | README:285 "No Brilliant oil exists in the data" → "Brilliant oils are in the game files but their formulas need Zandalar Tribe standing (Zul'Gurub is not open)" |
| 24 | Runed Arcanite Rod | vendor formula 16243, binds on pickup, skill 290, Lorelae Wintersong (Moonglade) | SOURCED-GAME + SOURCED-SIM | TT; Questie + ATT | at HEAD already; price still unread (API has no `buy`) |
| 25 | Wand formulas | Twisted Nether (185), Dreambough (215), Lesser Eternal (245), Greater Eternal (275) are **drop formulas that bind on pickup**, not trainer recipes: Boulderfist Magus (Arathi), Dustbelcher Ogre Mage (Badlands), Muculent Ooze (Un'Goro), Flamekin Torcher (Burning Steppes) | SOURCED-GAME / SOURCED-SIM | TT items 249487, 249512, 249515, 249522 | YAML says trainer: see 6 |
| 26 | Smoking Heart of the Mountain | skill 265, no rod; Blood of the Mountain + Essence of Fire + 3 Small Brilliant Shard; **+7 Fire, Frost, Nature and Shadow resistance** trinket, requires 50, binds on pickup; formula 11813 drops from Lord Roccor (BRD), tradeable, 0.42g on house 114 | SOURCED-GAME, MEASURED | DB item 11811; AH | YAML "trainer" → drop. No use to a healer except a resistance fight |
| 27 | Mooncloth Shoulders' Tailoring level | **275**. +37 healing, +13 damage, 11 Spirit, 9 Stamina, requires 56, binds on equip; 5 Bolt of Runecloth, 5 Mooncloth, 1 Rune Thread; pattern 14507 world drop, tradeable, 11.5g on house 114 Dec 24; the shoulders list at 175g | SOURCED-GAME, MEASURED | TT item 14507 `k` 275; DB item 14139; AH | healer-prebis note "Tailoring level unchecked" → 275 |
| 28 | Stormcloth Vest (10020) | +58 healing, +10 damage, 8 Sta, 8 Spi, requires 40, binds on equip; Tailoring 190; 5 Bolt of Mageweave, 3 Globe of Water, 2 Heavy Silken Thread; pattern 254683 is tradeable (no binding) | SOURCED-GAME | DB; TT | README:295 confirmed |
| 29 | Where pattern 254683 comes from | **STILL UNKNOWN.** Not in Questie or AllTheThings; never listed on any of our 7 houses Nov 6 to Dec 24; the vest itself appeared twice, on house 111 only. The wiki page of that name is the unreleased Classic pattern (edited 2023) | STILL UNKNOWN | AH; db_inputs | gear.yaml lists the vest as `get: ah`: it is not buyable on his house. No one-minute in-game check exists; an Auctionator search for "Stormcloth Vest" shows if one is up |
| 30 | Shadoweave specialization | Does not exist. Shadoweave pieces are trainer recipes (no recipe item teaches them) at 175-200; the Mask's pattern is a quest reward (The Undermarket, which he has done) | SOURCED-GAME | TT craft spells 12052-12086 have no teaching item; SYNC done 3402 | notes-08 3e (B) → confirmed from files |
| 31 | Enchant scrolls | still off: 0 listings of ids 273458-273635 on all 7 houses to Dec 24 | MEASURED | AH | unchanged |
| 32 | Sage's Tea | 3,666 mana over 30 s, Well Fed +44 Healing Power for **15 min**, requires 45. Recipe 249884: Cooking 250, binds on pickup, drops from Deadwind Ogre Mage (Deadwind Pass) | SOURCED-GAME / SOURCED-SIM | TT items 249870, 249884 | README:70 "3,525 mana" → 3,666 in the client files (a hotfix could explain the difference: his tooltip decides). notes-08 "recipe source not read" → Deadwind Ogre Mage |
| 33 | Brooch of the Wardens | Unique, binds on pickup, "Grants access to the Vord'anaar Prison within Barrow Deeps"; its use is the lock-opening cast "Opening" (5 yd, 5 s). From the quest Secret of the Barrow Deeps (96266, Winterspring), which Questie lists with Arcanite Bar, Greater Eternal Essence and Intricate Filigree. Intricate Filigree needs **The Watchers Honored** (TT `g` 5), sold by Nelanna Keeneye, Winterspring | SOURCED-GAME (item text), SOURCED-SIM (quest items) | TT items 277136, 277153; `questie_quests.json` "96266" | raid_ready.yaml: the Honored and Filigree parts are now checked. That one Brooch opens the door for the group follows from it being a key that opens a door, but is **not stated in any file**: keep "guides, unchecked" on that half |
| 34 | "Snow Giants are frost" | No creature named Snow Giant is in the simulator's NPC table (1,205 rows). Chillhowl is a Barrow Deeps boss (npc 259867) | SOURCED-SIM (absence) | DB `npcs` | shopping.yaml already withdrew it |

### 1c. Method's enchant lists, every entry (README line 171 "B and unchecked")

Holy list (notes-08 1c) and Shadow list (notes-04 2a). Effects from TT.

| Slot | Method pick | Verdict |
|---|---|---|
| 1H | Weapon - Healing Power | **Confirmed** +55 / +19. Formula is a raid drop that binds: only raiding enchanters have it |
| 1H alt | Insight | Confirmed (35%, 45 s cooldown, measured) |
| 1H alt | Mighty Spirit | Confirmed +22; Thorium Brotherhood Honored |
| 1H (Shadow) | Revelation | Confirmed, 8% observed |
| 2H | Mighty Healing Power | Confirmed +100 / +34 |
| 2H (Shadow) | Mighty Spell Power | Confirmed +55. **Spellblasting is +65** and Method does not pick it: it costs a Blood of Heroes. Both real |
| 2H alt | Major Intellect / Major Spirit | Confirmed +9 / +9; skill 300 |
| Off-hand | Excellent Spirit | Confirmed +12; quest formula; nobody wore it on Dec 9 (114 wore Wisdom) |
| Off-hand alt | Superior Intellect | Confirmed +9 |
| Neck | Healing Power / Spell Power | Confirmed +11 / +4 and +6 |
| Head, legs | Arcanum of Focus | Confirmed +8 |
| Head alt | Lesser Arcanum of Resilience | Confirmed: +20 Fire resistance |
| Shoulders | Chromatic Mantle of the Dawn | Confirmed: +5 all resistances (no healing) |
| Shoulders alt | Flame Mantle of the Dawn | Confirmed: +5 Fire resistance |
| Back | Subtlety | Effect confirmed (-2% threat); **not in Forever yet** (Ahn'Qiraj) |
| Back alt | Greater Nature / Fire Resistance | Confirmed +15; Cenarion Circle Honored / Friendly |
| Back alt | Greater Resistance | Confirmed +5 all; skill 265 |
| Chest | Living Stats | Effect confirmed; **not in Forever yet** |
| Chest alt | Greater Stats | Confirmed +4 all |
| Chest alt | Major Intellect | Confirmed +10 |
| Chest/gloves/legs/feet | Mystic Rugged Armor Kit | Confirmed +6 spell power, +40 armor. Chest is allowed; head is not |
| Wrists | Healing Power | Confirmed +24 / +8; Argent Dawn Revered |
| Wrists alt | Mana Regeneration | Confirmed 4 mp5; Argent Dawn Honored |
| Wrists alt | Superior Spirit | Confirmed +9; skill 270 |
| Wrists (Shadow) | Greater Spellpower | Confirmed +16 |
| Gloves | Healing Power | Effect confirmed (+35 / +12); **not in Forever yet** |
| Gloves alt | Minor Haste | Confirmed +1% attack and casting speed |
| Feet | Boots - Speed | Confirmed 8% |
| Feet alt | Boots - Spirit | Confirmed +5 |
| Oil (Shadow) | Wizard Oil | Confirmed +24 damage and healing, 30 min |

Method's M-list numbers in notes-04 1d: all 24 quoted effects match the game files (Mana Regeneration 4 mp5, Bracer
Healing Power 24/8, Greater Spellpower 16, Superior Intellect 9, Major Intellect 10, Greater Stats 4, Absorption
25%/50, Superior Defense 70, Greater Resistance 5, Subtlety 2%, Gloves Healing Power 35/12, Shadow Power 20, Holy Power
20 Holy damage, Boots Spirit 5, Weapon Healing Power 55/19, Spell Power 30, Mighty Spirit/Intellect 22, 2H Major 9/9,
Mighty Healing 100/34, Mighty Spell Power 55, Spellblasting 65, Wisdom 6/5, Excellent Spirit 12, Shield Superior
Spirit 9). One wrong: kit slots. Three listed as obtainable that are not: Subtlety, Gloves Healing/Shadow Power,
Living Stats.

### 1d. Tailoring a priest cares about (stats DB, skill and pattern TT, reagents are the live API where it differs)

| Item (id) | Stats | Req lvl | Skill | Binds | Reagents | Pattern |
|---|---|---|---|---|---|---|
| Mooncloth Leggings (14137) | 31 healing / 11 dmg, 21 Spi, 12 Sta | 53 | 245 | equip | 6 Bolt of Runecloth, 4 Mooncloth, 1 Rune Thread | 14497 world drop, tradeable |
| Mooncloth Vest (14138) | 26 / 9, 20 Int, 19 Spi | 55 | 270 | equip | 6 bolts, 4 Mooncloth, 1 Rune Thread | 14501 world drop |
| Mooncloth Robe (18486) | 26 / 9, 25 Int, 12 Sta | 56 | 275 | equip | 6 bolts, 4 Mooncloth, 2 Golden Pearl, 2 Rune Thread | 18487 Shen'dralar Provisioner (Dire Maul) |
| Mooncloth Shoulders (14139) | 37 / 13, 11 Spi, 9 Sta | 56 | **275** | equip | 5 bolts, 5 Mooncloth, 1 Rune Thread | 14507 world drop |
| Mooncloth Circlet (14140) | 51 / 17, 15 Spi, 13 Sta | 57 | 280 | equip | 4 bolts, 6 Mooncloth, 1 Azerothian Diamond, 2 Enchanted Leather, 2 Rune Thread | 14509 world drop |
| Mooncloth Gloves (18409) | 33 / 11, 16 Int, 9 Sta | 57 | 280 | equip | 12 bolts, 6 Mooncloth, 2 Golden Pearl, 2 Rune Thread | 18417, binds on pickup, Dire Maul (Knot Thimblejack's Cache) |
| Mooncloth Boots (15802) | 24 / 8, 14 Int, 13 Spi | 51 | 270 (YAML, B; no skill in files) | equip | 6 bolts, 4 Mooncloth, 2 Black Pearl, 1 Rune Thread | **no teaching item in the files: source STILL UNKNOWN** |
| Truefaith Vestments (14154), priest | 73 / 25, 16 Spi, 14 Sta | 57 | 295 | **pickup** | 12 bolts, 8 Mooncloth, 2 Righteous Orb, 2 Golden Pearl, 8 Ghost Dye, 2 Rune Thread, 10 Viridian Dye | 14512, **tradeable** (TT `b` empty; 1.75g on house 114 Dec 24), drops from Balnazzar (Stratholme) |
| Argent Shoulders (19059) | 25 spell power, 7 Spi | 56 | 290 | equip | 5 Mooncloth, 2 Guardian Stone, 2 Ironweb Spider Silk | Argent Dawn Revered |
| Gilded Gloves (254095) | 29 / 10, 10 Int, 8 Spi, 9 Sta | 50 | 235 | pickup | live: 8 bolts, 4 Heavy Silken Thread, 4 Magenta, 4 Cerulean, 4 Gold Bar | 254096 world drop, tradeable |
| Gilded Sandals (254107) | 31 / 11, 13 Sta, 9 Int | 50 | 235 | pickup | live: 10 bolts, 4 thread, 10 Magenta, 6 Cerulean, 14 Gold Bar, 4 Pristine Leather | Jim'bek (Barrens), Favor |
| Earthenweave Leggings / Vest / Crown / Mantle / Cuffs | 37/13 +16 Spi; 40/14 +17 Spi; 40/14 +18 Spi; 26/9 +12 Spi; 22/8 +10 Spi | 53 / 54 / 56 / 52 / 55 | 245 / 250 / 260 / 240 / 255 | equip | 5-8 bolts, 1-3 Essence of Earth, 1 Rune Thread | zone drops (Felwood, Winterspring, W. Plaguelands, Silithus), tradeable |
| Swarmtender's Footpads (275609) | 43 / 14, 10 Sta | 53 | 295 | equip | 5 bolts, 1 Small Brilliant Shard, 3 Essence of Water, 6 Rune Thread | Mishta, Silithus: Cenarion Circle Honored |
| Vestments of Conviction (healing): Boots 273927, Handguards 273925, Leggings 273924, Pauldrons 273926 | Boots 24/8 +21 Int +14 Sta; Handguards 20/6 +12 Int +11 Spi 5 mp5; Leggings 33/11 +16 Int +20 Spi; Pauldrons 32/11 +11 Int +13 Spi | 60 | 300 | equip (the items) | 3 Malleable Essence of Nature + 2 Mooncloth + 16 bolts + 8 Rune Thread (leggings 5 / 3 / 22 / 8) | Aisarra Nightmeadow, Mount Hyjal; patterns bind on pickup |
| Raiments of Conviction (Shadow): Gloves 273921, Mantle 273922, Pants 273920, Treads 273923 | spell power 11-15 with hit, crit, spell piercing | 60 | 300 | equip | same | same vendor |
| **Shadow, makeable now** | | | | | | |
| Ghostweave Pants (14144) | 26 spell power, 20 Spi | 53 | 245 | equip | 6 bolts, 4 Ghost Dye, 1 Rune Thread | 14495 Stratholme, tradeable |
| Felcloth Pants (14107) | 26 Shadow damage, 12 Int | 50 | **230** | equip | 5 bolts, 4 Felcloth, 1 Rune Thread | 14483 Lorelae Wintersong (Moonglade), binds on pickup |
| Felcloth Hood (14111) | 30 Shadow, 10 Int | 53 | 245 | equip | 5 bolts, 4 Felcloth, 1 Rune Thread | world drop |
| Robe of Winter Night (14136) | 40 Frost and Shadow damage, 12 Int | 52 | 245 | equip | 10 bolts, 12 Felcloth, 4 Essence of Undeath, 4 Essence of Water, 1 Rune Thread | Cobalt Mageweaver (Winterspring), binds on pickup |
| Felcloth Robe / Shoulders / Gloves | 36 / 26 / 33 Shadow | 56 / 57 / 57 | 260 / 265 / 280 | equip | Felcloth 8 / 6 / 20 + Demonic Rune | world drops; gloves Dire Maul |
| Shadoweave Robe, Pants, Gloves, Shoulders, Boots, Mask | 21, 21, 17, 17, 14, 24 Shadow | 37-44 | 175-200 | equip | Bolt of Mageweave + Shadow Silk | trainer (Mask: quest pattern). Too low for 53 |
| Robe of the Archmage | mage only (`classAllowlist` [8]) | | | | | n/a |

Bags: Runecloth Bag (215, vendor Qia: YAML, B), Mooncloth Bag (live: 4 bolts, 1 Mooncloth, 1 Rune Thread and dyes; skill
not read), Felcloth Bag (live reagents by item id: 14256 x12, 12810 x6, 20520 x2, 14227 x4; source not
read), Bottomless Bag (12 Mooncloth live), Mooncloth Reagent Bag (255, Dala Fairmaw, Hyjal: YAML, B).
Mooncloth: skill 230, "4 day cooldown" in the tooltip header (the 95 h is from his own cooldown record).

### 1e. Enchanting-made items for a priest

| Item | Stats | Req | Skill | Rod | Formula |
|---|---|---|---|---|---|
| **Dreamstaff (249454)** | staff, **+105 healing / +35 damage, 19 Sta, 19 Spi**, binds on pickup | 45 | **220** | Silver | Beneris, 120 Favor, Friendly. Live reagents: 4 Large Radiant Shard, 4 Small Radiant Shard, 4 Star Wood, 6 Greater Nether Essence, 8 Dream Dust, 2 Cerulean, 4 Magenta |
| Radiant Staff (249453) | staff, +56 spell power, 19 Sta, 19 Int | 45 | 220 | Silver | same vendor and price. Live: 6 LRS, 2 SRS, 4 Star Wood, 4 GNE, 6 Dream Dust, 2 Cerulean, 4 Magenta |
| Truesilver Conduit (249455) | off-hand, +10 spell power, 8 Sta, 8 Int | 45 | 220 | Silver | same |
| Twisting Essence Jar (249456) | off-hand, +19 healing / +6, 8 Sta, 8 Spi | 45 | 220 | Silver | same; 4 Truesilver Bar, 12 GNE, 12 Greater Mystic Essence, dyes |
| Lesser Eternal Wand (249232) | 45.8 dps, +8 spell power, binds on equip | 49 | 245 | Truesilver | drop formula (Muculent Ooze) |
| Greater Eternal Wand (249237) | 53.4 dps, +9 spell power | 55 | 275 | Truesilver | drop formula (Flamekin Torcher) |
| Brilliant Wand (249385) | 59.9 dps (50-93, 1.2 s), +9 spell power, 7 Int, binds on pickup | 55 | 275 | **Arcanite** | Beneris, 180 Favor, Honored |
| Torch of Light (279246) | 76.7 dps, +17 healing / +6, 11 Spi, binds on equip | 60 | 300 | none | drop formula, Barrow Deeps; 2 Malleable Essence of Nature |
| Oils | Lesser Wizard +16 (200, Golden, known); Lesser Mana 10 mp5 +20 healing (250); Wizard +24 (275); Brilliant: not obtainable | | | | Kania, Silithus |
| Enchanted Prayer Tome | in the API recipe table under the category "SEASON OF DISCOVERY" (a leftover row); no skill and no formula in the Forever files | | | | not a Forever craft as far as the files show |

Best wand by level, any source (DB `items`, dps before rounding): 53 Torch of Austen 57.1 (tradeable) or Lethtendris's
Wand 57.1 with +9 spell power (Dire Maul); 54 Satyr's Touch / Wand of Arcane Potency 58.5; 55 Brilliant Wand 59.9
(crafted) = Banshee Finger = Skul's Ghastly Touch (+14 Shadow) = Serpentine Skuller (req 51, Blackrock Spire); 56 Mana
Channeling Wand 61.3 (Dire Maul); 57 Bonecreeper Stylus 62.7 (+11 spell power, Scholomance) / Oblivion's
Touch 62.7; 58 Ritssyn's Wand of Bad Mojo 64.1 (+11 spell power, Stratholme); quest wands with no level:
Stormrager 62.7, Wand of Biting Cold 64.1 (Alterac Valley, The Legend of Korrak); 60 raid: Sorrow's Reflection /
Wand of Pale Light 85.7 (+24 healing), crafted Torch of Light 76.7. The crafted wands never lead except Brilliant
Wand at 55, which ties three dungeon drops.

### 1f. Waylaid Crates and Merchant's Favor (what the system is)

- Crates are items with a "Stock Crate" use: the Expert Textiles crate takes 40 Mageweave Cloth or 20 Heavy Leather;
  the Flowering Artisan Herbs crate takes 20 Dreamfoil, Mountain Silversage, Plaguebloom or Icecap (SOURCED-GAME: TT
  items 248693, 248696). Favor per crate and the three one-time quests: `config/trade_factions.yaml` (B).
- He holds **90 Merchant's Favor** (currency 3402) and is **Neutral 2000/3000** with Durotar Supply and Logistics
  (MEASURED, SYNC Dec 25 22:42 UTC).
- What about 170 Favor at Friendly buys (prices WEB x3): Insight 45 + one 120 formula. The 120 choices that matter to
  him: Necklace - Healing Power (+11 healing for good) or Necklace - Spell Power. Dreamstaff is also 120 but loses to
  what he holds (below).

### 1g. Forever-new enchants with ids (craft spell / enchant effect)

Necklace: Healing Power 1249058 / 8219; Spell Power 1249057 / 8218; Agility 1249059; Strength 1249019; Deflection
1249060. Weapon: Insight 1248757 / 8216; Revelation 1248805 / 8217; Recovery 1248760 / 8721. Bracer: Minor Healing
Power 1248459 / 8208 (+8 / +3, skill 90, drop); Lesser Healing Power 1248498 / 8209; Minor Intellect 1248458; Lesser
Agility 1248460; Agility 1248497; Greater Agility 1248500; Superior Agility 1248599; Superior Intellect 1248661;
Superior Deflection 1248665 / 8214; Greater Spellpower 1220624 / 7665. Chest: Absorption 1249071 / 8220. Boots: Speed
1328948 / 8737. Gloves: Holy Power 1213622 / 7646; Arcane Power 1213626 / 7647; Natural Power 1248645 / 8213; Superior
Strength 1248640; Advanced Skinning 1248528; Lotus Claw 1294054. Cloak: Agility 1219587 / 7667. 2H: Mighty Healing
Power 1248636 / 8212; Mighty Spell Power 1248607 / 8211; Spellblasting 1219580 / 7662; Lesser Agility 1248510; Lesser
Strength 1248511; Strength 1248668. Off-hand: Wisdom 1219579 / 7661; Excellent Spirit 1219578 / 7660; Superior
Intellect 1219577 / 7659. Shield: Excellent Stamina 1219581; Critical Strike 1220623. In the files, not obtainable:
Living Stats 1213616 / 7645; Bracer Spell Power 1217189 / 7655; Bracer Agility 1217203; Grand Sorcerer 1231164 / 7942;
Grand Arcanist 1231139 / 7941; Grand Crusader 1231128; Grand Inquisitor 1232172. No ring enchant.

---

## 2. Wrong facts found

1. **notes-04 5c and 6: "2H Major Spirit +9 (39g mats, formula 0.9g)" as a cheap staff pick, and "cheap formulas
   worth owning".** It is skill 300 with the Arcanite rod (TT 20035). Same for 2H Major Intellect.
2. **notes-04 1d: Weapon Healing Power formula "rare, does not bind, drop".** It binds on pickup and drops in the two
   raids (TT item 18260; DB). The "does not bind" was a Classic dataset row.
3. **notes-04 5c/5d, notes-08 1d and section 8 row 10: Gloves Healing Power (+35) and Shadow Power as level-60 buys.**
   Not obtainable: Ahn'Qiraj is not open and nobody wears them (EV-0282).
4. **notes-08 1c/6: Chest - Living Stats "needs skill 320".** It has no skill and no formula in the files and is
   marked not obtainable; "320" is the wiki's placeholder.
5. **README:285 "No Brilliant oil exists in the data".** They exist; their formulas need Zul'Gurub's faction.
6. **`config/gear.yaml` Bracer - Lesser Healing Power: "Exalted with the Magram Clan or Honored with the Gelkis Clan".**
   No Forever source shows a standing: the formula item carries none, and the addon data gives a quest (92755) and two
   Desolace vendors. Also the effect is +16 healing **and +6 damage**.
7. **`config/professions/enchanting.yaml`: six recipes marked `trainer` are drop formulas** (four wands, Smoking Heart,
   Arcane Salvager), so the path tool plans crafts he cannot learn at a trainer. Three marked `unknown` have sources.
8. **`config/professions/enchanting.yaml` header**: "Left out: Enchant Bracer - Agility ... the two disagree and no
   source is known". Both exist: 1248497 (skill 190, Golden rod, 1 Vision Dust, +5; formula 249488 drops from Mage
   Hunter, Desolace) and 1217203 (+9, Arcanite rod, no source: not obtainable).
9. **Reagent counts read from Wowhead or the client for Favor recipes can be stale.** notes-04 "Necklace Spell Power:
   WH 2/2/2 vs BZ 3/4/4, open": the client files have 2/2/2, the live API 3/4/4; the same pattern holds for 43
   Enchanting recipes, so live is 3 Large Radiant Shard, 4 Cerulean, 4 Magenta. Mighty Spell Power live: 4 Fel Crystal
   and 4 Nexus Crystal (client 2 and 2). Revelation live: 4 Cerulean Dye.
10. **notes-08 2c: Brilliant Wand "+5% wand damage for 7.6g"**: also needs the **Runed Arcanite Rod** (TT 1248650); the Arcanite Rod alone was 85g on
    house 114 on Dec 24 (AH). notes-08 lists only skill and Favor.
11. **`config/gear.yaml` Stormcloth Vest `get: ah`**: never listed on house 114 (0 day-rows Nov 6 to Dec 24).
12. **notes-08 1a**: "A spare kit ... he already has it on chest, legs and gloves". Chest and legs carry 8489 in the
    Dec 25 22:42 sync; the glove slot was not re-read here (the gear block is long): treat gloves as per notes-08.

## 3. Changes to advice

1. **Do the Desolace quest Mysterious Mysticism (92755) or buy the formula there, and put Bracer - Lesser Healing
   Power on his bracers**: +16 healing and +6 damage for 2 Lesser Mystic Essence (about 16s, AH Dec 24), replacing +7 Spirit. On
   the README's raid weights (Spirit 2.0, README:123) that is 16 against 14; on its level-60 weights (Spirit 1.04 to
   1.37, README:272) 16 against 7 to 10. Better for Shadow too (+6 damage against Spirit). Effect and skill SOURCED-GAME; source SOURCED-SIM; whether the vendors ask
   for a clan standing is unknown.
2. **Insight is worth less than "Spirit doubled" suggests: about 22% uptime at best** (35%, 45 s cooldown, 10 s),
   and less on down-ranked heals. Still his best weapon enchant under 300 and it costs 45 Favor he already has.
   Measured (EV-0229).
3. **Spend the next 120 Favor on Necklace - Healing Power, not on Dreamstaff.** Dreamstaff (+105 healing, 19 Spi,
   19 Sta) loses to his Charstone Dirk (+116 healing, 11 Int, 2 mp5) plus any off-hand, and Lorespinner (+124) comes
   at 57. Stats SOURCED-GAME. (For a second healer or the mage, Dreamstaff at 45 is strong.)
4. **Stop planning on Gloves - Healing Power, Subtlety, Living Stats, Zul'Gurub enchants, Brilliant oils.** Not in
   the game yet. At 60 the real glove choices are Minor Haste (+1% cast speed) or a kit (+5 / +6).
5. **At 60 the head slot is free value**: Arcanum of Focus (+8 healing and damage) or Lesser Arcanum of Voracity
   (+8 Spirit, 11649, or +8 Intellect, 11648). His head has no enchant now and kits cannot go there.
6. **Bracer - Healing Power needs an Argent Dawn Revered enchanter; Mana Regeneration an Honored one; Weapon -
   Healing Power an enchanter who looted the formula in a raid.** Ask in the guild before buying materials.
7. **Sage's Tea: the Well Fed buff is 15 minutes**, so full uptime is 4 teas per raid hour. 6 a night covers 90
   minutes. For two 3-hour nights that is 24 (about 2.4g at 10s). The raid length is an assumption; the 15 minutes is
   SOURCED-GAME.
8. **For Shadow questing now he can sew Felcloth Pants (26 Shadow damage, skill 230, he is 231)** if he buys the
   pattern in Moonglade (binds on pickup) and spends 4 Felcloth; and Ghostweave Pants (26 spell power, 20 Spi) at 245.
   Both cost Felcloth or skill he is saving for Mooncloth, so only if Shadow legs are weak. Stats SOURCED-GAME.

## 4. In-game checks only he can do

1. At Beneris (Barrens 49.7, 29.8): hover Formula: Enchant Weapon - Insight and Formula: Enchant Necklace - Healing
   Power; read the Favor cost and the standing line (three sites say 45 / none and 120 / Friendly).
2. In Desolace at Gorhak or Molkar: hover Formula: Enchant Bracer - Lesser Healing Power; read the price and any
   "Requires <clan> - <standing>" line.
3. Open Enchanting, click Enchant Necklace - Healing Power once learned: read the Large Radiant Shard count (5 expected).
4. Hover Sage's Tea in his bags: read the mana number (3,666 in the client files, 3,525 in our README).
5. At any Enchanting trainer below Artisan (Hgarth): read the skill needed for Chest - Greater Intellect, Chest -
   Lesser Stats, Bracer - Intellect, Cloak - Greater Defense (our 185 / 200 / 210 / 205 are from one site).

## 5. TOOLTIPS WANTED

- spell 1249058 and 1249057 (Necklace Healing Power / Spell Power): current reagent counts (live API 5 LRS and 3/4/4).
- spell 1248607 (2H Mighty Spell Power): Fel Crystal and Nexus Crystal counts (API 4 and 4; client 2 and 2).
- item 249489 (Formula: Bracer - Lesser Healing Power): "Sold by" and any reputation line.
- item 254683 (Pattern: Stormcloth Vest): "Dropped by" tab.
- spell 19435 (Mooncloth Boots): skill, and which item teaches it.
- item 249870 (Sage's Tea): mana restored.
- item 16243 (Formula: Runed Arcanite Rod): vendor price.
- quest 96422 (Dust to Dust): where it starts and what it asks; quest 7484 (Libram of Focus): item counts.

## 6. Config and code corrections (describe, not applied)

State at HEAD ce212eea (#195): the four "not yet fixed" items are already changed in the working copy. Checked each:

| File | Field | Now | Should be | Grade |
|---|---|---|---|---|
| `config/gear.yaml` enchants, Necklace - Healing Power | reagents | 5 Large Radiant Shard (fixed) | keep. `effect: +11 healing` → "+11 healing, +4 damage"; `formula` → "Beneris (Barrens), 120 Merchant's Favor, Friendly with Durotar Supply and Logistics" | API; TT; WEB |
| `config/gear.yaml` | Shadow items | none (file is healing gear by design) | if Shadow lines are wanted: Necklace - Spell Power (+6; 5 GNE, 3 LRS, 8 Dream Dust, 4 Cerulean, 4 Magenta; skill 210; Beneris 120 Favor Friendly), Bracer - Greater Spellpower (+16, 300), Ghostweave Pants, Felcloth Pants/Hood, Robe of Winter Night (1d) | TT, API |
| `config/gear.yaml` enchants, Bracer - Lesser Healing Power | effect / formula | "+16 healing" / "Exalted with the Magram Clan or Honored with the Gelkis Clan (Desolace)" | "+16 healing, +6 damage" / "quest Mysterious Mysticism (92755) or vendors Gorhak and Molkar, Desolace (addon data; standing unchecked)" | TT; DB |
| `config/gear.yaml` enchants, Bracer - Healing Power | effect / formula | "+24 healing" / "vendor, Argent Dawn" | "+24 healing, +8 damage" / "Argent Dawn quartermasters, Revered" | TT item 19447 |
| `config/gear.yaml` enchants, Weapon - Healing Power | effect / formula | "+55 healing" / "drop" | "+55 healing, +19 damage" / "drop in the Barrow Deeps and Hyjal Summit, binds on pickup" | TT; DB |
| `config/gear.yaml` enchants, Weapon - Insight | effect | "chance on cast: +100% Spirit for 10 s" | add "35% per cast, 45 s cooldown" | EV-0229 |
| `config/gear.yaml` items, Stormcloth Vest | get | ah | drop the line or mark "not listed on house 114 since launch; pattern source unknown" | AH |
| `config/gear.yaml` items, Gilded Gloves | where | "pattern drops" | keep; reagents live are 8 bolts, 4 thread, 4 Magenta, 4 Cerulean, 4 Gold Bar | API |
| `config/professions/enchanting.yaml` Lesser Mana Oil, Wizard Oil | source | vendor, Kania (fixed) | keep; comment "unchecked in game" → "Questie and AllTheThings list Kania, Silithus" | DB inputs |
| same, Runed Arcanite Rod | source | vendor, Lorelae Wintersong (fixed) | keep | TT; DB inputs |
| same, Twisted Nether Wand, Dreambough Wand, Lesser Eternal Wand, Greater Eternal Wand | source | trainer | drop; pattern "Formula: <name>" (binds on pickup); where: Boulderfist Magus (Arathi) / Dustbelcher Ogre Mage (Badlands) / Muculent Ooze (Un'Goro) / Flamekin Torcher (Burning Steppes) | TT items 249487, 249512, 249515, 249522 |
| same, Smoking Heart of the Mountain | source | trainer | drop, Formula 11813 (Lord Roccor, BRD; tradeable) | TT; DB |
| same, Arcane Salvager | source | trainer | drop (Blueprint: Arcane Salvager 273103, skill 140: dungeon bosses and world drop) | TT; DB inputs |
| same, Enchant Cloak - Minor Protection, Enchant Boots - Minor Stamina | source | unknown | trainer | DB |
| same, Enchant Bracer - Minor Healing Power | source | unknown | drop (Dark Strand Cultist, Ashenvale) | DB |
| same, Enchant Bracer - Lesser Healing Power | source / where | vendor / "Gorhak (Desolace); a quest reward on some sources" | keep vendor; where: "Gorhak or Molkar (Desolace), or the quest Mysterious Mysticism (92755)" | DB |
| same, every `tool_guess: true` (13 lines) | flag | guess | remove: the ones checked (Mana Regeneration, Superior Defense, Major Stamina, Greater Intellect, Greater Stamina, the Necklaces, Lesser Healing Power) match the game files | TT |
| same, Brilliant Wand (if added) | tool | | arcanite | TT 1248650 |
| same, header "Left out: Enchant Bracer - Agility" | | | add it: 190, golden, {Vision Dust: 1}, drop (Mage Hunter, Desolace), pattern 249488 | TT 1248497 |
| `config/professions/tailoring.yaml` Earthenweave (9), Ghostweave Hood | source | auction | drop (tradeable patterns; mobs in 1d) | DB |
| same, Stormcloth Pants/Headband/Shoulders/Boots, Gilded Cord/Gloves, Earthen Silk, Ghostweave Cord/Mantle/Boots, the six raid cloaks and belts | source | unknown | drop (mobs in `/home/user/gaps/work/enchants/tailoring.txt`) | DB |
| same, Mooncloth Gloves | source | unknown | drop, Dire Maul (Knot Thimblejack's Cache), pattern binds on pickup | TT 18417 |
| same, Shadoweave Mask | source | unknown | quest (The Undermarket, 3402) | DB |
| same, Spinning Wheel | source | vendor | drop (Blueprint 273099: Unstable Sentinel, City of Dalaran) | DB inputs |
| `config/raid_ready.yaml` barrow gate comment | | "one player's Brooch opens it for the whole group ... (guides, unchecked)" | split: "Brooch of the Wardens is a unique key (use: Opening) from the quest Secret of the Barrow Deeps (Arcanite Bar, Greater Eternal Essence, Intricate Filigree; the Filigree needs The Watchers Honored): game files and Questie. That one key opens the door for the group: guides, unchecked" | TT 277136, 277153 |
| `config/shopping.yaml` raid list, Sage's Tea | qty / note | 12 / "6 a night" | 24 / "4 an hour keeps the 15-minute Well Fed up; 12 a night for 3 hours" (also `config/consumables.yaml:63` qty 15) | TT (15 min); hours assumed |
| `config/shopping.yaml` Frost potion comment | | Snow Giants withdrawn (fixed) | keep | DB npcs |
| `config/trade_factions.yaml` favor_targets, Enchant Gloves - Holy Power | why | healer glove enchant | remove: +20 Holy damage, no healing | TT 1213622 |
| same | add | | Dreamstaff 120 Friendly (skill 220; for an alt healer), Brilliant Wand 180 Honored needs the Arcanite rod | TT; WEB |
| `research/priest/README.md:171` | | "Everything else on Method's enchant list is B and unchecked" | "Method's enchant numbers all match the game files (gaps/enchants.md 1c); Gloves Healing Power, Subtlety and Living Stats are not obtainable yet" | TT; EV-0282 |

## New facts worth remembering (for the lead)

- Client files and the live recipe API disagree on Favor-recipe reagents; the API is live (found by diffing
  `static/recipes.jsonl` against `tooltips.json`).
- The simulator's `tooltips.json` / `tooltips_extra.json` carry every craft's skill, rod and reagents and every item's
  binding and reputation: a free replacement for most Wowhead tooltip fetches.
- `tools/database/item_phases.go` and EV-0282 say what is not in the game yet (Zul'Gurub, Ahn'Qiraj, Naxxramas items).
- Web budget used: 6 of 6 (2 searches, 4 fetches).
