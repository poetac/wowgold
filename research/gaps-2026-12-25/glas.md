# glas: the facts under the mage plan (checked Dec 25-26, 2026)

Sources: Wowhead Forever pages and tooltips (read through the browser, raw in `raw-glas/01`, `05`), the Forever
client tables in `datastore/static/client/` (build 1.60.1.71619), Blizzard's forum (`raw-glas/04`), and house 114
(`datastore/daily/114/2026-12.csv` market days Dec 11-24, `hourly/114/2026-12/2026-12-25.csv`; `raw-glas/02`, `03`).

**Wowhead closed part-way.** After about 30 page reads it served a "confirm you are human" check to the shared
browser and kept it up for the rest of the session (I do not complete those). Read before it closed: the four
transmute/stone spells, their recipe items, 15 rank spells, Halsey, Marsh, and (in a short window later) the
Unstable Trigger, Nightscape Pants and Mithril Coif spell pages. **Not read: the full recipe lists of Roxxik, Nogg,
Una and Saru** (`/forever/npc=11017`, `=3412`, `=3007`, `=3355`), so the skill colours of the other Engineering,
Leatherworking and Blacksmithing steps stay guide-grade.

## Corrections first

| # | Claim as we held it | Answer | Grade | Source | Correction |
|---|---|---|---|---|---|
| C1 | "Keep Alchemy (300 at 35) for the Arcanite transmute" (task; CLAUDE.md "Alchemy kept") | Transmute: Arcanite is learned at **Alchemy 275** (colours 275/275/282/290), from **Recipe: Transmute Arcanite, 5g, Alchemist Pestlezugg in Gadgetzan, unlimited stock**, no trainer. It needs a **Philosopher's Stone** as a tool: recipe 80s from the same vendor, Alchemy 225, made from 4 Iron Bar, 1 Black Vitriol, 4 Purple Lotus, 4 Firebloom (about 69s on house 114 now). The stone has **no level requirement in Forever** (Classic's was 35). So the transmute needs Artisan Alchemy and 50 more skill points past 225 that no plan file prices | sourced | wowhead.com/forever/spell=17187, item=12958, item=9303 (sold-by lists); client `items.jsonl` 9149 has no `rl`, 12958 `rr` 275 | Add to the mage plan: Alchemy **225 -> 275 is unpriced** (a route and buy list are owed), plus 5g Artisan, 5g recipe, 80s + ~69s stone, and a trip to Gadgetzan (Tanaris) at 35 |
| C2 | "Alchemy 300 at 35" (where Artisan is trained) | Artisan Alchemy (skill 200, 5g) is taught for Horde only by **Rogvar (Stonard, Swamp of Sorrows)** and **Master Mycologist Shurome (zone 361, Felwood; new in Forever, both factions)**. No city trainer | sourced | wowhead.com/forever/spell=11611 taught-by-npc | Add the trip to the plan. Halsey stops at Expert |
| C3 | Expert needs level 20, Artisan level 35 (both analysis files; `config/trade_factions.yaml:37`, `config/gathering.yaml:67-69`, `config/professions/*.yaml` ranks) | **Skill and fee are confirmed, the character level is not.** Wowhead's Forever rank spells show only "Requires <trade> (50 / 125 / 200)" and "Training cost 5s / 50s / 5g" for Alchemy, Engineering, Leatherworking, Blacksmithing and Tailoring: no level line on any of them. The trainer rows carry no level either. Levels 10 / 20 / 35 rest on guides (timesaver, icy-veins, wow-professions, method agree) | skill + fee: sourced. Level: **guide, unchecked** | wowhead.com/forever/spell=3101, 3464, 11611, 4037, 4038, 12656, 3104, 3811, 10662, 3100, 3538 (infobox) | Label "level 20 / 35" as guide, unchecked wherever it is stated. His own record cannot settle it: Glas is 19 with Tailoring 126/150 (`ledger/inventory.json`). One-minute check below |
| C4 | Alchemy file line 51: "Journeyman 5s (level 10), Expert 50s (level 20, from Doctor Herbert Halsey)"; "Mana Potion and Elixir of Agility come from Halsey, not ... (Doctor Marsh)" | Right, and simpler: **Halsey teaches all three ranks and every recipe on the route**; Marsh teaches Apprentice and Journeyman and recipes up to skill 140 only. "Felben" is not a Forever Undercity trainer in Wowhead's lists (npc 4900 is Alchemist Narett, Alliance) | sourced | wowhead.com/forever/npc=4611 (31 rows), npc=4609 (20 rows) | Alchemy file: "do all of Alchemy at Halsey". Drop Felben from any note |
| C5 | Alchemy file line 14-15: "Elixir of Minor Fortitude: sources disagree" | It **exists and is trainer-taught**: skill 50, colours 50/80/100/120, 2s 50c, at both Marsh and Halsey | sourced | npc=4611, npc=4609; spell 2334 tooltip | Alchemy file: replace item 7 with "exists, trainer, 50/80/100/120, 2s 50c; not needed" |
| C6 | Alchemy file line 66: "one source has [Elixir of Agility] going green at 220, not 225"; line 148 "unknown" | Elixir of Agility: learned 185, **yellow 205, green 225, grey 245**, fee 65s | sourced | npc=4611 | Remove the caveat and the "unknown" line. Step 6 (185->225, "certain to 205, then yellow") is right |
| C7 | Alchemy file: Greater Mana Potion "the 90s recipe" | Trainer (Halsey), skill 205, colours 205/220/240/260, **90s** | sourced | npc=4611 | None (confirmed) |
| C8 | Salt Shaker / Refined Deeprock Salt "3.05g a day" as mage income | The figure is right for Dec 24 (9.11g a cast after the cut, one cast per 71 h = **3.08g a day**), but (a) the margin **halved in 14 days** (19.35g Dec 11 -> 9.11g Dec 24) and (b) the Salt Shaker **requires Leatherworking 250**, and the plan drops Leatherworking at 225. It is not available to this plan at all | margin: measured (daily/114, 14 market days). LW 250: sourced (client `items.jsonl` 15846 `rr` 250; tooltip) | | Remove Salt from the mage's income, or say it costs a kept Leatherworking slot at 250 (Artisan, Feralas) |
| C9 | "second Mooncloth ... about 42g a cast" (`second-account-2026-12-19.md:21`); STATUS.md:1014 "about 45g" | **38.3g a cast on Dec 24, 36.7g on Dec 25** (Mooncloth 42.0g x 0.95 less 2 Felcloth at 1.60g), falling about 0.6g a day | measured | daily/114 Dec 11-24 (n 14), hourly Dec 25 (n 14) | Update both figures; 36.7g / 95 h = 9.3g a day |

| C10 | Eng file line 71: "No anvil or forge"; line 128 "Unstable Trigger's fee isn't published: allow ~20s" | Unstable Trigger **requires an Anvil** (and the hammer and spanner). Roxxik teaches it: skill 200, **15s**, colours 200/200/220/240 (yellow from the first craft, green at 220, so 220->225 is slow) | sourced | wowhead.com/forever/spell=12591 | Eng file: "Triggers are made at an anvil (Orgrimmar's Valley of Honor has one)"; fee 15s |
| C11 | LW file and `lw-bs-225/leatherworking.yaml:72`: Nightscape Pants learned at 210 (210/225/235/245), "probably" only from Hahrana | Learned at **205** (205/225/235/245), 40s, taught **only by Hahrana Ironhide (Camp Mojache)** for Horde. Una does not teach it: the Feralas trip (or plan B) is certain, not "check first" | sourced | wowhead.com/forever/spell=10548 | yaml: 210 -> 205. LW file: step 9 ends at 205, step 10 is 205->225 (20 pairs, certain; 5 fewer Headbands) |
| C12 | BS file: Mithril Coif "probably" only from Brikk Keencraft | Confirmed: skill 205, 205/225/235/245, 1g 50s, anvil, taught **only by Brikk Keencraft (Booty Bay)**. Saru does not teach it | sourced | wowhead.com/forever/spell=9961 | BS file: drop "check this first" for the Coif |

## 1. Rank gates (Alchemy, Engineering, Leatherworking, Blacksmithing, Tailoring)

| Rank | Skill needed | Fee | Character level | Horde trainers Wowhead lists |
|---|---|---|---|---|
| Journeyman (to 150) | 50 | 5s | 10 (guide, unchecked) | many |
| Expert (to 225) | 125 | 50s | 20 (guide, unchecked) | Alchemy: Halsey (Undercity), Rogvar, Shurome. Engineering: Roxxik (Orgrimmar), Buzzek Bracketswing (Gadgetzan), Kaylaena Springwhisper (zone 616, new). Leatherworking: Una (Thunder Bluff), Hahrana Ironhide (Feralas), Jarael (zone 16651, new, neutral). Blacksmithing: Saru Steelfury (Orgrimmar), Brikk Keencraft (Booty Bay). Tailoring: Josef Gregorian (Undercity), Daryl Stack (Hillsbrad) |
| Artisan (to 300) | 200 | 5g | 35 (guide, unchecked) | Alchemy: Rogvar, Shurome. Engineering: Buzzek, Kaylaena. Leatherworking: Hahrana. Blacksmithing: Brikk only. Tailoring: Daryl Stack (Tarren Mill), Meilosh (Felwood, Timbermaw) |

Skill, fee and trainers: **sourced** (rank spell pages above; 3910 and 12180 for Tailoring). `config/professions/tailoring.yaml:21-26`
and the two lw-bs yaml `ranks` blocks match on skill and fee. "Una / Saru / Roxxik is the only Horde Expert trainer" in the
plan files is **wrong as worded**: each has a second Horde-usable Expert trainer (Hahrana; Brikk; Buzzek and Kaylaena).
Tailoring 126 -> 230 on Glas needs Artisan (5g, Daryl Stack, Tarren Mill): confirmed.

## 2. Transmutes

| Fact | Answer | Grade | Source |
|---|---|---|---|
| Arcanite cooldown | 1.958 days = 47 h | sourced | spell 17187 tooltip; client `cooldowns.json` 47.0 |
| Iron to Gold, Mithril to Truesilver | Alchemy 225 (225/240/260/280), **1 hour cooldown each** ("this lesser transmutation may only be performed once per hour"); recipes 80s and 72s (the Truesilver one binds on pickup) from Pestlezugg, unlimited. Wowhead also lists them as trainer spells (25s, 1g) but the only trainer shown is Alliance (Matt Johnson) | sourced | spell 11479, 11480; item 9304, 9305 |
| Elemental transmutes | 23 h cooldown | sourced | spell 17559, 17560 tooltips |
| Shared cooldown | **unknown.** The tooltips give each spell's own cooldown and say nothing of a shared one. Blizzard's recipe data files Arcanite under "Greater Transmutations" and the two bar transmutes under "Lesser Transmutations" (`static/recipes.jsonl`), which suggests separate timers but does not prove it | unknown | settle: the "Category" row on wowhead.com/forever/spell=17187 and =11479, or cast one and look at the other in the Alchemy window |
| Level requirement | none on the recipe items or the stone; only skill 275 / 225 (and whatever level Artisan needs, C3) | sourced | tooltips item 12958, 9303, 9149; client rows |

### Margins on house 114, after the 5% cut (measured; daily rows, 14 market days Dec 11-24, each ~24 h covered)

| | Dec 11 | Dec 17 | Dec 24 | first 7 days | last 7 days | Dec 25 (median of 14 hourly) | per day of cooldown (Dec 25) | units sold a day (low-high) |
|---|---|---|---|---|---|---|---|---|
| Arcanite Bar - Thorium Bar - Arcane Crystal | 13.49g | 12.96g | 9.91g | 14.01g | 10.74g | **8.60g** | 4.4g (47 h) | Arcanite 841-1,168; Crystal 506-721 |
| Mooncloth - 2 Felcloth | 42.59g | 42.26g | 38.29g | 44.36g | 39.24g | **36.73g** | 9.3g (95 h) | Mooncloth 452-628; Felcloth 2,097-2,810 |
| Refined Deeprock Salt - Deeprock Salt | 19.35g | 13.88g | 9.11g | 17.76g | 11.39g | **9.04g** | 3.1g (71 h) | Refined 716-994 |

Trend: all three fall. Arcanite's margin fell 27% in two weeks because the Arcane Crystal rose (12.6g -> 15.6g) while the bar
fell (27.7g -> 27.1g after a low of 25.5g). One cast a cooldown is far below what the house absorbs. At the last snapshot
(Dec 25 23:15Z) the Crystal's quarter-point price spiked to 24g with 55 listed and Deeprock Salt to 7s: single snapshots of
these are noisy, use a day's median.

Payback of the Arcanite line at 8.6g a cast: Artisan 5g + recipe 5g + stone ~1.5g = 11.5g fixed, plus the unpriced 225->275.

## 3. Trainers and recipe sources

| Claim (file) | Answer | Grade | Source / what settles it |
|---|---|---|---|
| Undercity Alchemy trainers | Marsh: Apprentice + Journeyman. Halsey: Apprentice + Journeyman + Expert. Felben: not listed | sourced | npc=4609, 4611 |
| Alchemy colours, steps to 225: Minor Rejuvenation 40/70/90/110 (1s 50c), Elixir of Wisdom 90/120/140/160 (5s), Lesser Mana 120/145/165/185 (15s), Mana Potion 160/180/200/220 (50s), Elixir of Agility 185/205/225/245 (65s) | all as the file has them | sourced | npc=4611 |
| Elixir of Minor Defense (step 1, "known") 1->55 | not in the trainer lists (consistent with a starting recipe); colours not read | unknown | wowhead.com/forever/spell=7183 |
| Roxxik teaches Unstable Trigger; fee "allow ~20s"; skill 200 | Yes: Roxxik (also Buzzek in Gadgetzan, Kaylaena). Skill 200, 15s, 200/200/220/240, **needs an Anvil**, Blacksmith Hammer and Arclight Spanner | sourced | wowhead.com/forever/spell=12591 |
| Engineering colours, last ~10 steps | not read on Wowhead. The file's own grade stands (timesaver for seven, original values for the rest) | guide, unchecked | npc=11017 and npc=3412 |
| Una: highest recipe; Nightscape Pants from Hahrana Ironhide | Nightscape Pants (205, 40s) is taught only by Hahrana Ironhide for Horde (C11); she is also the Horde Artisan trainer. Una's own highest recipe: **not read** | Pants: sourced. Una's top recipe: unknown | spell=10548; npc=3007 for Una's list |
| Saru; Mithril Coif from Brikk Keencraft | Mithril Coif (205, 1g 50s) is taught only by Brikk Keencraft, Booty Bay (C12); he is also the only Artisan Blacksmithing trainer. Saru's list (Solid Sharpening Stone, Mithril Plate Pants, Green Iron Bracers): **not read** | Coif: sourced. Rest: guide, unchecked | spell=9961; npc=3355 for Saru's list |
| LW and BS colours, last ~10 steps | not read on Wowhead; the yaml files' timesaver values stand | guide, unchecked | npc=3007, npc=3355 |
| Trainer places are Classic data? | ForeverDB states its own trainer places and lessons are Classic until "seen in Forever". Wowhead's Forever lists do carry Forever-only trainers (Shurome, Kaylaena, Jarael) and Forever-only recipes with fees (Mana Well, the dyes), so they are Forever data | note | foreverdb.net/trainers |

## 4. The buy lists repriced (measured: median quarter-point price of the 24 snapshots of Dec 25 UTC, house 114; the files used one snapshot, Dec 24 14:15Z)

| List (auction part) | File | Now | Change |
|---|---|---|---|
| Alchemy herbs | 5g 22s | 5g 15s | -1% |
| Engineering E1 (1->145) | 5g 58s (+53s flux) | 5g 72s | +2% |
| Engineering E2 (145->200) | 7g 25s | 7g 73s | +7% |
| Engineering E3 200->210 / 210->225 | 2g 23s / 5g 33s | 2g 24s / 5g 34s | 0% |
| Leatherworking L1 (1->150) | 7g 06s (+2g 06s merchant) | 7g 72s | +9% |
| Leatherworking L2 (150->210) | 14g 87s (+4g 08s) | 17g 67s | **+19%** |
| Leatherworking L3 (210->225) | 10g 37s (+3g) | 11g 55s | +11% |
| Blacksmithing B1 (1->150) | 11g 59s (+2g 14s) | 12g 70s | +10% |
| Blacksmithing B2 (150->185) | 7g 25s (+28s) | 7g 80s | +8% |
| Blacksmithing B3 / B4 | 28g 46s / 29g 31s | 29g 40s / 30g 50s | +3% / +4% |

Moved more than 20%:
- **Briarthorn 55c -> 90c (+64%)** (60 needed: +21s).
- **Heavy Leather 2s 38c -> 3s 06c (+29%)**: 307 needed across L1 and L2, +2g 09s. The file's "Leatherworking is nearly free" leaned on leather having fallen; it turned.
- **Rough Stone 8c -> 12c (+50%)** (263 needed: +11s).
- **Unstable Trigger sale price 35s (file's reference snapshot; it planned on 27s) -> 27s median, 24s at the last snapshot**, with a low of 24s 50c. The file's "38 Triggers at 27s bring ~9g 75s" still holds at the median; at 24s it is 8g 66s. Cost to make is about 21s 25c now (Mithril Bar 12s 25c, Mageweave 5s, 2 Solid Stone 4s).
- Gold Power Core +19%, Gold Bar 12s 24c -> 13s 64c (+11%), Plans: Mithril Spurs 6g 90s -> 8g (+16%, 18 listed), Quickdraw Quiver 41s 50c -> 29s (-30%: plan B for Leatherworking recovers less).
- Not moved: Mithril Bar (12s 25c), Mageweave (5s), Thick Leather (5s 50c, +11% against the file's 4s 94c).

Net effect: Leatherworking to 225 goes from "~6g net" to roughly 10g net (materials +4.6g, merchant returns unchanged);
the others move by under 1g each.

## 5. Mage tuning ("Mage Tuning Incoming - December 22", topic 2457893)

- **Announced: sourced.** Kaivax, Dec 21: "With scheduled weekly maintenance in each region" (US: Tuesday Dec 22): Pyroblast impact +11%, Fire Blast +9%, Fireball impact +13%, Scorch +12%, Arcane Missiles +13%, Arcane Blast +14%, Arcane Wrath +19%; more class changes expected in January.
- **Live: not confirmed by Blizzard.** No follow-up from Blizzard in the topic (733 posts, one by Kaivax); the Forever hotfix thread (topic 2403040) has no entry after Dec 18; forum search finds no other Blizzard post since Dec 20. Grade: unknown from primary sources.
- **Guide, unchecked:** ForeverDB's client reader lists exactly these seven spells as buffs in client build 1.60.1.71619, which it dates Dec 24 (Fireball rank 1 from 14-22 to 16-24, Arcane Missiles rank 1 from 24 to 27 a second, Pyroblast rank 1 from 95-125 to 105-139). Our own client tables are from the same build. So it is very likely in the game.
- Nothing in the mage plan depends on it (Frost is untouched); it makes Fire or Arcane leveling to 35 a little faster.

## Exact corrections

**`/mnt/project-files/analysis/alchemy-engineering-225-2026-12-24.md`**
1. Line 3 "Expert in both trades needs **level 20**" -> add "(guides agree; Wowhead's Forever pages show skill 125 and 50s only: unchecked)".
2. Lines 14-15 (item 7) -> "Elixir of Minor Fortitude exists in Forever: trainer (Marsh and Halsey), skill 50, 50/80/100/120, 2s 50c. The route does not need it."
3. Line 51 -> "Train at Doctor Herbert Halsey for everything: he teaches Apprentice, Journeyman and Expert and every recipe here (Wowhead Forever, npc 4611)."
4. Lines 66-67 (green at 220) and the last clause of line 148 -> delete; Elixir of Agility is 185/205/225/245.
5. Lines 139-141 -> Alchemy colours, fees and trainers are now sourced from Wowhead Forever (npc 4611, 4609), not third-party.
6. Herb table: Briarthorn 55c -> 90c (33s -> 54s); total ~5g 15s.
7. Line 70 "Expert is taught only by Roxxik for Horde" -> "Roxxik in Orgrimmar; Buzzek Bracketswing in Gadgetzan also teaches it".
8. Line 71 "No anvil or forge" -> "Unstable Trigger needs an anvil"; line 128 "allow ~20s" -> "15s (Roxxik)"; line 147 drop "Unstable Trigger's fee" from the unknowns.
8b. Stop E3: Triggers have listed 24s to 35s on Dec 24-25 (median 27s); cost to make ~21s 25c.
9. Add a section: "After 225: the Arcanite transmute needs Alchemy 275, Artisan (5g; Rogvar in Stonard or Shurome in Felwood), Recipe: Transmute Arcanite (5g) and Recipe: Philosopher's Stone (80s) from Alchemist Pestlezugg in Gadgetzan, and a stone (~69s). Margin 8.6g a cast on Dec 25 and falling. 225->275 is not priced yet."

**`/mnt/project-files/analysis/leatherworking-blacksmithing-225-2026-12-24.md`**
1. Line 4 "level 20" -> same label as above.
2. Line 34 "Una is the only Horde Expert trainer" -> "Una in Thunder Bluff; Hahrana Ironhide in Camp Mojache also teaches Expert and is the Horde Artisan trainer".
3. Line 89 "Saru is the only Horde Expert trainer" -> "Saru in Orgrimmar; Brikk Keencraft in Booty Bay also teaches Expert and is the only Artisan trainer".
3b. "Two recipes the city trainers probably don't teach (check this first)" -> "Two recipes the city trainers do not teach (Wowhead Forever)": Nightscape Pants only from Hahrana, **from skill 205**; Mithril Coif only from Brikk. `leatherworking.yaml:72` 210 -> 205.
4. Heavy Leather 2s 38c -> 3s 06c: L1 row 83s -> 1g 07s, L2 row 6g 49s -> 8g 32s; Thick Leather 4s 94c -> 5s 50c: L2 8g 40s -> 9g 35s, L3 10g 37s -> 11g 55s. Short version: Leatherworking "~6g" -> "~10g"; "leather fell ~30%" -> "leather fell, then rose 10-29% by Dec 25".
5. Plan B (Quickdraw Quiver): "the auction house lists them at 48s" -> 29s median, 15s at the last snapshot.
6. "Plans: Mithril Spurs ... 7g 15s, 16 listed" -> 8g, 18 listed.
7. `lw-bs-225/leatherworking.yaml:21`, `blacksmithing.yaml:23` ("the only Horde Expert trainer") -> as items 2 and 3.

**Repository (the repository)**
- `config/trade_factions.yaml:37` "Required level: Apprentice and Journeyman 10, Expert 20, Artisan 35" -> append "(guides; Wowhead Forever's rank spells show skill 50/125/200 and fees only: level unchecked)".
- `config/gathering.yaml:67-69` (`ranks_source` icy-veins) and the `ranks` blocks of `config/professions/tailoring.yaml:21-24`, `enchanting.yaml:27`: skill and fee confirmed on Wowhead Forever; add a comment that `level` is guide-sourced.
- `config/universe.yaml:272` "Refined Deeprock Salt | cooldown_product | Salt Shaker cooldown" -> add "71 h; the Salt Shaker requires Leatherworking 250".
- `config/universe.yaml:278` Arcanite Bar note "transmute cooldown" -> "transmute cooldown 47 h; Alchemy 275; recipe 5g, Pestlezugg, Gadgetzan; needs a Philosopher's Stone".
- `docs/STATUS.md:1014` "about 45g" a Mooncloth cast -> 36.7g on Dec 25.
- `CLAUDE.md` plan section, the mage line ("Alchemy kept"): add "the Arcanite transmute needs Alchemy 275 (Artisan) and Gadgetzan recipes; 225->275 unpriced".
- `docs/FOREVER-SYSTEMS.md`: no row holds these facts; a row for "Profession rank level gates: guide-sourced, unchecked" would fit.

## Only the owner can check (each under a minute)
1. **Level gate for Expert.** On Glas (19, Tailoring 126) open Josef Gregorian, the Expert tailor in Undercity: does "Tailoring (Expert)" show a red "Requires Level 20"? That settles C3 for every trade.
2. **Saru's list.** At Saru Steelfury (Orgrimmar), tick "Unavailable": are Solid Sharpening Stone (175) and Mithril Plate Pants (180) there? (Nightscape Pants, Mithril Coif and Unstable Trigger are settled.)
3. **Mage tuning live.** Glas's spellbook, Fireball Rank 1: base damage 16-24 means the Dec 22 buff is in (14-22 means it is not).
4. **Legacy point survives a dropped trade** (already open in the LW/BS file): the Legacy panel after dropping Skinning.
5. Later, when Glas has both: after casting Transmute: Arcanite, does Iron to Gold show a cooldown in the Alchemy window? (shared cooldown)
