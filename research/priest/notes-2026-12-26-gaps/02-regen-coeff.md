# regen-coeff: mana regeneration, spell coefficients and the two models

Agent `regen-coeff`, Dec 25, 2026. Sources: the simulator at `/home/user/sim` (commit f93a490; "store" below is
`sim/core/spelldata/spells_auto_gen.go`, the game's extracted spell rows), `assets/database/db.json`, the Forever
interface code in `/home/user/uisrc`, and his synced sheet in `/home/user/datastore` (`ledger/inventory.json`,
`chars/Edgarr/stats`, three readings of Dec 25: commits 96b85625 15:36 UTC, cbc92345 18:26 UTC, 468a1e2b 22:13 UTC).
No web call was used (0 of 6). Nothing outside `/home/user/gaps/` was written.

Files for the lead (all in `/home/user/gaps/work/regen-coeff/`):
`heal_model.py`, `shadow_model.py` (corrected), `heal_out.txt`, `shadow_out.txt` (their output),
`heal_model.diff`, `shadow_model.diff` (unified diffs against PR 194's versions in `pr194/`), `orig/` (main's files),
`spells_at_53.txt`, `spells_at_55.txt`, `spells_at_60.txt` (every priest rank with its store line number).

Model numbers below are model outputs. Their inputs and grades are in section 1C. "README" is
`/home/user/wowgold/research/priest/README.md` on main; "PR README" is PR 194's copy (`work/regen-coeff/pr194/README.md`).

## 1. Findings

### 1A. Mana regeneration

| Gap | Answer | Grade | Evidence | Old text and replacement |
|---|---|---|---|---|
| Spirit regeneration formula | Mana a second = Spirit/4 up to 50 Spirit; 6.25 + Spirit/8 above 50. Level does not enter it. At Spirit 245: 36.875 a second = 184.4 per 5 s | MEASURED on his sheet (slope and intercept), SOURCED-SIM for the low branch | Sheet: regen 39.28 at Spirit 245 (two readings) and 40.65 at Spirit 256 = 6.25 + Spirit/8 + 2.40 exactly. `sim/core/mana.go:15-19`; EV-0253 (Blizzard Profile API, 12 characters, build 1.60.1: a measurement) | notes-2026-12-25/07-mechanics.md:151 ("13 + Spirit/4 per 2 s or 12.5 + Spirit/4 ... B"): replace with "Spirit regeneration is 6.25 + Spirit/8 mana a second above 50 Spirit (12.5 + Spirit/4 per 2 s): measured on his sheet Dec 25 (39.28 at 245, 40.65 at 256, less 2.40 from 12 mp5)." |
| What the sheet's "regen" numbers are | `GetManaRegen()` returns mana per SECOND (not casting, casting); the game's own sheet multiplies by 5 to display | SOURCED-GAME | `/home/user/wowgold/addon/WowGold/Extras.lua:98-121`; `/home/user/uisrc/Interface/AddOns/Blizzard_UIPanels_Game/Camelot/PaperDollFrame.lua:1245-1248` | - |
| Meditation per rank | 17 / 33 / 50% of Spirit regeneration continues while casting. He has 3/3 in both talent groups | SOURCED-GAME (ranks), MEASURED (his 50%) | store line 40478, spell 14521 `{17, 33, 50}`; sheet regen_casting 20.84 = 0.5 x 36.875 + 2.40, and 21.53 = 0.5 x 38.25 + 2.40 | 07-mechanics.md:21: grade B "unchecked" becomes "checked: game data and his sheet". README:265 "Next talent points: Meditation to 3/3, Inner Focus" is stale: delete (he has both in the Shadow group) |
| mp5 from gear | Never paused; mp5/5 mana a second on top of both readings | MEASURED | The same 2.40 a second sits in both the casting and the not-casting reading. `mana.go:163-165` | 03-healing-math.md:97 "B" becomes "measured on his sheet" |
| Where his 12 mp5 came from | 2 from Charstone Dirk (item 17710). The other 10 is not on any item he wears | SOURCED-GAME for 2; the 10 is STILL UNKNOWN | db.json item 17710 stat 31 = 2. The 10 came with a 15.00% haste reading; both fit Warchief's Blessing as note 07 line 158 lists it (one site, unchecked). The store has no row for 16609 | In-game check 1 |
| Five-second rule | Spirit regeneration drops to the casting share for 5 s after mana is spent. A hardcast pays (and starts the 5 s) when it completes; a paid channel holds the casting rate until the later of start + 5 s and its end | SOURCED-SIM (reading of the code and ruling R-0036; EV-0107 records NO measurement) | `mana.go:613-620, 634-643`; `mana.go:21-24`; `docs/rulings/R-0036`, `docs/evidence/EV-0107` | 03-healing-math.md:95 and 07-mechanics.md:153 "unsettled": replace with "the simulator starts the 5 s when the cast completes and the mana is paid (its ruling R-0036, not a measurement); in-game check 3 settles it" |
| Regen tick length | The simulator ticks every 100 ms (3.69 mana a tick at Spirit 245). What the client's tick is | STILL UNKNOWN for the client | R-0036 is a ruling without a log. Tried: mana.go, EV-0107 | In-game check 3 (watch the mana bar step) |
| Casting shares combine how | Meditation and Spirit Tap ADD (50% + 50% = 100%, capped at 100%); it is not the larger of the two | SOURCED-SIM (code with a unit test; not a log) | `mana.go:193-205`; `mana_regen_casting_test.go:9-33`; `sim/priest/talents_discipline.go:196-203`; `spelldata/parse_effects_table.go:437-442` | 04-shadow-leveling-math.md:198 "30 mana a second while casting, 60 between pulls" becomes "under Spirit Tap with Meditation 3/3: 67.9 a second casting or not (Spirit 490: 6.25 + 61.25 + 0.4)" |
| Spirit Tap | 20 / 40 / 60 / 80 / 100% chance on a kill that gives XP: +100% Spirit and +50% regeneration while casting for 15 s | SOURCED-GAME | talent 15270 curve; buff 15271, store line 12802 | 07-mechanics.md:22 "unchecked on tooltip" becomes "checked: game data row 15271" |
| Dark Inspiration | +3 / 6 / 9 / 12 / 15% Spirit for 10 s. He has 3/5: 9% | SOURCED-GAME; his rank MEASURED (synced talents) | talent 1326159 curve (store line 40736), buff 1326168 | README:53 "+15%": replace with "+9% Spirit at his 3/5 (15% at 5/5)" |
| Inner Focus | 180 s cooldown; next spell costs 100% less and has +25% crit (not on Shadow Word: Pain, Devouring Plague, Renew, Shield) | SOURCED-GAME | spell 14751, store line 12264; class mask check `work/regen-coeff/masks.py` | Whether a free cast starts the five seconds: STILL UNKNOWN (by `mana.go:634` nothing is paid, so no; not measured). In-game check 3 |
| Shadowform and regeneration | No effect on regeneration. +10% Shadow damage, -15% physical damage taken, -50% Shadow spell cost, crit bonus +100% on Mind Blast, Mind Flay, Pain, Plague, Death; costs 40% of base mana to enter | SOURCED-GAME | spell 15473, store line 12965 | - |
| Divine Spirit | +17 / 23 / 33 / 40 Spirit at levels 30 / 40 / 50 / 60 (285 / 420 / 785 / 970 mana); Prayer of Spirit +40 at 60. No talented or improved form exists in the priest rows | SOURCED-GAME | rank 3 = 14819, store line 12308; Prayer 27681 | README:31 keeps. Whether his 245 Spirit included his own rank 3 (+33) is not synced: in-game check 4 |
| Mental Strength | +2 / 4 / 6 / 8 / 10% Intellect, multiplying. He has 5/5 | SOURCED-GAME; his rank MEASURED | talent 18551 curve; `talents_discipline.go:216-223` | - |
| Mana per Intellect and base mana | Mana = base + 15 x Intellect. At 53 his base is 958 on all three readings (4,753 / 4,588 / 4,768 at Intellect 253 / 242 / 254). At 60 the simulator has 1,096 + 15 x Intellect | MEASURED at 53; SOURCED-SIM at 60 (base stats table) | sheet; `mana.go:84-87`; `base_stats_auto_gen.go:142` | 14-sim-evidence.md:156 "unknown": replace with "15 mana per Intellect, measured on his sheet (three readings, Dec 25)". 03-healing-math.md:101 "1,436 at 60, 1,250 at 55 ASSUMED": "1,096 at 60 (simulator table), 958 at 53 (measured); 55 is unread" |
| Base mana at 54-59 | Not in any source | STILL UNKNOWN | The simulator is level 60 only. The models use 958 + 19.7 a level (a straight line to 1,096): an estimate | In-game check 5 (each level: mana minus 15 x Intellect) |
| Mageblood | Lesser Mageblood (250340) 6 mp5; Greater (250341) 20 mp5; Lesser Mana Oil (20747) 10 mp5 and 20 healing | SOURCED-GAME | db.json consumables, group "Mana Regeneration" | - |
| Worked example, his sheet | Spirit 245, 12 mp5: not casting 36.875 + 2.40 = 39.28 a second (196 per 5 s); casting 18.44 + 2.40 = 20.84 (104 per 5 s). Both equal the synced readings to the last digit. With his own gear only (2 mp5): 37.3 and 18.8. Pool 958 + 15 x 242 = 4,588 (sheet 4,588); 958 + 15 x 253 = 4,753 (sheet 4,753) | MEASURED | `ledger/inventory.json` chars/Edgarr/stats `regen`, `regen_casting`, `mana`, commits above; the corrected heal model prints the same check | - |

### 1B. Spells, coefficients, crit, hit

All rows below are SOURCED-GAME (store rows; line numbers for every rank are in `spells_at_53.txt` and
`spells_at_60.txt`). Every row in both models was compared with the store and agrees. Values at level 53 unless said.

| Spell (his rank 53-60) | Mana | Cast | Base | Coefficient | Store |
|---|---|---|---|---|---|
| Mind Blast r8 (10946); r9 at 58 (10947) | 310; 350 | 1.5 s, 8 s cooldown | 405 + 2.4 a level (52-57); 485 + 2.6 | 0.429 | line 7968 |
| Mind Flay r5 (17314); r6 at 60 (18807) | 165; 205 | 3 s channel | 3 ticks of 98; 130 | 0.167 a tick | line 14499 |
| Shadow Word: Pain r7 (10893); r8 at 58 (10894) | 385; 470 | instant | 97 a tick every 3 s for 18 s (24 s with his Improved Pain 2/2); 127 | 0.2 a tick | |
| Devouring Plague r5 (19279); r6 at 60 | 810; 985 | instant, 24 s cooldown | 8 ticks of 82; 106 | 0.1 a tick | |
| Shadow Word: Death r3 (1309635); r4 (1309636) | 250; 340 | instant, 18 s cooldown | 403 + 2.2 a level (48-53); 448 + 2.5 | 0.429; backlash 30% of maximum health | |
| Vampiric Embrace (15286) | 40 | instant | lasts 30 s; the row's effects read 10% (party) and +100% (self); what share of his damage that heals him I did not derive | - | |
| Holy Fire r6 (15266); r7 at 54 (15267) | 200; 230 | 3.5 s | 139 + 1.7 a level + 5 ticks of 10; 173 + 5 x 13 | 0.75 + 0.05 a tick | |
| Smite r7 (10933); r8 at 54 (10934) | 230; 280 | 2.5 s | 126 + 1.1 a level; 170 | 0.714 | |
| Greater Heal r1-r5 | 370 / 455 / 545 / 655 / 710 | 3.0 s | 844 + 5.1, 1,099 + 5.8, 1,403 + 6.6, 1,782 + 7.5, 1,960 + 8.1 a level | 0.857 | |
| Heal r4 (6064) | 305 | 3.0 s | 651 + 4.5 a level | 0.857 | |
| Flash Heal r5-r7 | 265 / 315 / 380 | 1.5 s | 507 + 3.3, 644 + 3.7, 825 + 4.2 | 0.429 | |
| Renew r7-r10 | 250 / 305 / 365 / 410 | instant | 5 ticks of 74 / 102 / 134 / 166 | 0.2 a tick | |
| Prayer of Healing r3 (10960) | 770 | 3.0 s | 401 + 1.3 a level | 0.286 a target | |
| Prayer of Mending r1-r3 | 210 / 305 / 390 | instant, 10 s cooldown | 172 / 298 / 413 a heal, 5 charges | 0.429 a heal | no MaxLevel: never downranked |
| Penance r1-r4 | 150 / 220 / 270 / 385 | 2 s channel, 12 s cooldown | 3 bolts of 252 + 0.87, 400 + 0.98, 536 + 1.27 a level, 850 | 0.19 a bolt | |
| Power Word: Shield r8 (10899); r9 at 54 (10900); r10 | 355; 425; 500 | instant | absorbs 680 + 3.9 a level; 801 + 4.2; 928 | 0.10 of healing power; cannot crit | |
| Holy Nova r5 (27800 / heal 27804); r6 | 635; 750 | instant | damage 143 + 1.0 a level, heal 238 + 0.8; 187 / 311 | 0.107 | |
| Desperate Prayer | - | - | registered for Dwarves only; not his | - | `sim/priest/priest.go:70-72` |
| Dark Sacrifice r4 (1277327); r5 | health | - | 5 ticks of 258 + 1 a level (50-58): 1,305 at 53, 1,330 at 58; r5 5 x 320 | mana gained = health spent + Spirit | |

| Gap | Answer | Grade | Evidence | Old text and replacement |
|---|---|---|---|---|
| Downranking | Heals only: share of bonus healing = (32 + the rank's top level - his level) / 20, between 0.1 and 1; so full for 12 levels past the rank's top level, then -5% a level. No cut on damage spells in the code. At 60: Greater Heal 1 0.85, Flash Heal 4 0.75, Renew 6 0.75, everything from Flash Heal 5, Renew 7, Greater Heal 2 up is full. At 53 every rank he would use is full | SOURCED-SIM (measured: EV-0243, 727 log points) | `sim/core/aura_helpers.go:739-753`; `sim/priest/priest.go:171`, `renew.go:15`, `penance.go:32` | 07-mechanics.md:156 (players' curve "full for 17 levels after a rank is learned") is the same rule stated from the learn level: grade becomes "matches the simulator's measured rule" |
| Crit multipliers | Heals crit for 1.5 (measured 1.501). Shadow crits 1.5; in Shadowform Mind Blast, Mind Flay, Pain, Plague and Death crit for 2.0 | SOURCED-SIM measured (heals); SOURCED-GAME (Shadowform +100% crit bonus) | EV-0243; spell 15473 effect, `parse_effects_table.go:732` | 07-mechanics.md:38 "unchecked on tooltip" becomes "checked: game data" |
| Do DoTs and HoTs crit | Yes: Shadow Word: Pain, Devouring Plague, Mind Flay, Holy Fire's burn and Renew carry the "periodic can crit" attribute. Shield cannot | SOURCED-GAME (attribute bit; no log of a tick crit read) | attr word 8 bit 0x200, `spelldata/attributes.go:101-103`, `spell.go:437-453` | In-game check 6 |
| His crit | Base 0.8% and 59.5 Intellect per 1% at 60. At 53 his sheet gives 52.4 Intellect per 1% (two-point slope, about plus or minus 5 from rounding) with 11.40% not from Intellect | SOURCED-SIM (60); MEASURED (slope at 53); the 11.40 is STILL UNKNOWN | `base_stats_auto_gen.go:113, 143`; sheet crit 16.23 / 16.02 / 16.25 at Intellect 253 / 242 / 254. The sheet reads `GetSpellCritChance(2)`, the Holy school (Extras.lua:98-121): it includes Holy Specialization, not a Shadow number | 07-mechanics.md:69 "59.2 ... unchecked": "59.5 at 60 (simulator table); about 52 at 53 (his sheet)". In-game check 1 |
| Hit against higher mobs | Miss 4% at equal level, +1% a level, 17% at +3. No 1% floor. Shadow Focus 1-5%: at 5/5 he never misses an equal-level mob and misses +2 1% of the time | SOURCED-SIM (code; Shadow Focus curve is SOURCED-GAME) | `sim/core/target.go:557-564`; `spell_result.go:336-345`; talent 15260 | 04-shadow-leveling-math.md:129 "6% less Shadow Focus (B)" becomes "6% - 5% = 1% at +2 with his Shadow Focus 5/5 (simulator code)" |
| Resistance against higher mobs | Average resist = R / (R + 8 x his level + 19) from the mob's resistance only; a higher-level target resists no more for its level. Ticks resist at a tenth, except Mind Flay and Devouring Plague (full). Holy has none | SOURCED-SIM (code) | `sim/core/spell_resistances.go:74-103` | 04-shadow-leveling-math.md:130 "beyond +2 the resist table turns against him" is wrong: replace with "only the miss chance rises with mob level (+1% a level); there is no level-based resist" |
| Holy Fire and Smite in Shadowform | Not castable: both rows carry "not while shapeshifted" and lack the Shadowform stance bit the Shadow spells, Shield, Fortitude and Dispel carry | SOURCED-GAME | 15266, 10934 attr0 0x10000; `sim/core/shapeshift.go:21-33` | Any "Holy Fire opener" rotation in Shadowform is out (the model no longer ranks them). In-game check 7 |
| Twin Disciplines covers | Renew, Mind Flay, Pain, Plague, Death, Penance, Holy Nova, Mending. Not Mind Blast, not Shield. 1-5% | SOURCED-GAME | talent 1225132 (store line 40703) class mask, `masks.py`; Mending by EV-0242 | README:275-277 agrees |
| Improved Renew | +5 / 10 / 15% Renew. He has 3/3 in the Holy group | SOURCED-GAME; rank MEASURED | talent 14908 curve | The heal model lacked it: now applied |
| Shadow Weaving | 33 / 67 / 100% chance to stack; the model now counts stacks per mob (3% each, 15 s) | SOURCED-GAME for the chance; 3% a stack and 5 stacks as in the simulator's priest code | talent 15257 | - |
| Wand | No spell power, no partial resist, crits on spell crit. Glowstar Rod 50.09 dps, speed 1.5, Arcane. He has NO Wand Specialization (0/2) | SOURCED-SIM (code); SOURCED-GAME (item 15281); MEASURED (talents) | `sim/common/shared/wand_shoot.go:27-34`; db.json item 15281 | 04-shadow-leveling-math.md:60 "50.0 x 1.25 Wand Specialization = 60 a second": "50.1 a second: he has no Wand Specialization" |
| Shadow Word: Death effect 2 (script 150) | What it does | STILL UNKNOWN | 13-sim-spell-data.md:342; the simulator does not use it | TOOLTIPS WANTED |
| Spiritual Guidance in Shadowform | The row excludes Shadowform; the simulator's own TODO says unverified | STILL UNKNOWN | 13-sim-spell-data.md:383 | In-game check 8 |

### 1C. The models: every input, graded

`/mnt/project-files/analysis/priest-stat-weights.py` (the Dec 21 script):

| Input | Grade |
|---|---|
| Pool 1,436 + 15 x Intellect | WRONG: 1,096 + 15 x Intellect at 60 (simulator table); 958 + 15 x at 53 (measured) |
| Mental Strength 1.10 | right (game data; he has 5/5) |
| Regeneration 0.5 x (12.5 + Spirit/4) per 2 s while casting | right with Meditation 3/3 (measured) |
| Coefficient 3 / 3.5 | right (0.857, game data) |
| Base heal 869.5 | right for Greater Heal rank 1 at 45+ (844 + 5.1 x 5); it is not the rank he casts |
| 59.5 Intellect per 1% crit | right at 60; about 52 at 53 (measured) |
| No Prayer of Mending, Litany of Light, Improved Healing, Improved Renew | MISSING: he has all four; this is why it gives 2.0 / 1.6 / 5.7 |
| Two potions of 1,800 | unsourced |

`heal_model.py` (PR 194 version) inputs:

| Input | Grade |
|---|---|
| All spell rows (cost, base, coefficient, cast time) | right (game data) |
| Spirit formula, 15 mana per Intellect, mp5 never paused, Meditation 50% | right (measured) |
| Crit heal 1.5; downrank rule | right (simulator, measured) |
| Spiritual Healing 10%, Spiritual Guidance 25%, Improved Healing 15%, Litany 10%, Divine Fury 0.5 s, Mental Agility, Twilight Focus | right (game data curves; his Holy group has Spiritual Healing 3/3, Litany 2/2, Improved Healing 3/3, Holy Specialization 1) |
| Improved Renew | MISSING, he has 3/3: added |
| heal = 400 | WRONG as his own: 304 on gear (items 275 + suffix 14 + three Mystic Thick Armor Kits 15, game data). The other 96 was a buff of 80 and the Jewel of the Guard Captain's 16 in forest and grassland zones |
| crit_extra 11.15 | unsourced: 10.00 of it fits a world buff. Now base 1.40 + Intellect/52.4; a second case keeps all 16% |
| mp5 12 | WRONG as his own: 2 (Charstone Dirk) |
| Base mana 918 at 55 | unsourced (still an estimate: 997) |
| Well Fed 30 minutes (Sage's Tea, Wicked Smoothie) | WRONG: 15 minutes (README:284-285, tooltip) |
| Dark Sacrifice rank 4 = 1,330 | WRONG at 53: 1,305 (258 + 1 a level) |
| Overheal 15% / 25%, fight lengths, damage intake, potion use | unsourced (assumed scenario) |

`shadow_model.py` (PR 194 version) inputs:

| Input | Grade |
|---|---|
| All spell rows; Improved Mind Flay 18 / 35%; Darkness 10%; Shadow Focus 5%; Devouring Contagion | right (game data; talents synced) |
| Wand 50.0 x 1.25 (Wand Specialization) | WRONG: 50.09 x 1.0, he has 0/2 |
| Meditation 0 | WRONG: 3/3 = 0.5 |
| Twin Disciplines 1.0 | WRONG: 5/5 = 1.05 on Flay, Pain, Plague, Death |
| Dark Inspiration 15% | WRONG: 3/5 = 9% |
| Casting regeneration = the larger of Meditation and Spirit Tap | WRONG: they add (simulator code and unit test) |
| Shadow Word: Pain 18 s | WRONG: 24 s with Improved Pain 2/2 |
| Spell power 325 | WRONG as his own: gear 187 (158 + 14 + 15), 203 with the Jewel's bonus; 325 was 187 + 16 + 80 buff + 42 food and elixir |
| Crit 5% | unsourced; now 6% (1.40 + 242/52.4), with a 16% case |
| Shadow Weaving flat 6% | unsourced; now stacks counted per mob |
| Holy Fire rotations | WRONG: not castable in Shadowform |
| Base mana 840 + 36.6 a level | WRONG: 958 at 53 (measured); 19.7 a level after is an estimate |
| Mob health 3,317 and dps 62.84 at 53 | right (simulator table `base_stats_auto_gen.go:83`); other levels from the same table |
| Pushback, walking 12 s / 30 s, kill XP formula | unsourced (the kill XP formula is another agent's gap) |
| Hit, mp5, healing power on Shield (0.10) | were absent: added |

What changed in the two files, exactly: see `heal_model.diff` (198 lines) and `shadow_model.diff` (398 lines). In words:
- `heal_model.py`: THIRD PASS docstring; talent key `improved_renew` (0 / 0.15) applied to kind "hot" in `cast()`;
  `derive()` takes `base_crit` and `int_per_crit` from the scenario; new `STATS_53` (heal 304, Intellect 220 before
  Mental Strength, Spirit 245, mp5 2, base mana 958, base crit 1.40, 52.4 Intellect per 1%), `STATS_53_SHEETCRIT`
  (crit_extra 10), `STATS_55` (base mana 997, estimate); Well Fed 15 min for the two drinks; Dark Sacrifice 1,305;
  new `requested_table()` (weights at 5 min and when mana lasts for nine cases, tea against smoothie, the regen
  check); section (a0) for level 53.
- `shadow_model.py`: ASSUME block (spell power 203, Intellect 242, crit 0.060, hit 0, mp5 2, heal_power 320,
  swp_duration 24, dark_insp_mult 1.09, twin 1.05, wand 50.09 x 1.0, meditation 0.5, armor 1784); Shadow Weaving
  per mob (`sw()`, `weave()`); `miss()` takes hit; wand crits and misses; regeneration share = min(1, meditation +
  0.5 under Tap), mp5 added; Shield absorbs + 0.10 x healing power; Holy Fire rotations excluded from `best()`;
  section 5 base mana 958 + 19.7 a level; section 7 rows replaced; new section 9 (stat weights).
Both run clean (`python3 heal_model.py`, a few seconds; `python3 shadow_model.py`, about 100 s).

### 1D. Stat weights (model outputs)

**Holy, healing power = 1** (`heal_out.txt`, table from `requested_table()`):

| Case | Spirit | Intellect | 1 mp5 | 1% crit |
|---|---|---|---|---|
| 53 dungeon, 5 min, mana-limited, his talents with Mending | 1.48 | 0.89 | 2.98 | 3.3 |
| 53, when mana lasts | 0.25 | 0.10 | 0 | 4.7 |
| 53, 2 min / 8 min | 1.15 / 1.55 | 1.69 / 0.60 | 2.35 / 3.10 | 3.5 / 3.3 |
| 53, all 16% crit his own | 1.48 | 0.89 | 2.98 | 3.2 |
| 53, no mana potion | 1.63 | 0.97 | 3.26 | 3.2 |
| 53, without Prayer of Mending | 2.43 | 1.56 | 5.37 | 4.0 |
| 55 dungeon, same gear, 5 min | 1.48 | 0.89 | 2.97 | 3.3 |
| 55, when mana lasts | 0.25 | 0.10 | 0 | 4.8 |
| 60 raid, deep Holy, Mending, Improved Renew 3/3, 5 min | 1.06 | 0.63 | 2.00 | 4.2 |
| 60 raid, the same with Improved Renew not taken | 1.34 | 0.84 | 2.70 | 5.4 |
| 60 raid, without Mending | 1.35 | 0.84 | 2.75 | 4.2 |
| 60 dungeon, 5 min | 1.37 | 0.83 | 2.74 | 4.2 |
| 60, when mana lasts | 0.25 | 0.12 | 0 | 6.4 |

Movement: at 53-55 the PR README's 1.6 / 0.95 / 3.2 / 3.5 become 1.48 / 0.89 / 2.98 / 3.3 (about -6%; cause: healing
304 and 2 mp5 instead of 400 and 12, crit 7% instead of 16%, Improved Renew). At 60 the README's 1.34 / 0.84 / 2.7 /
5.4 are reproduced exactly when Improved Renew is left out and become 1.06 / 0.63 / 2.00 / 4.2 with it. One talent
moves the 60 weights by a fifth because the method prices mana by the marginal spell, so treat the 60 weights as a
range: Spirit 1.1-1.35, Intellect 0.6-0.85, mp5 2.0-2.7, 1% crit 4.2-5.4. Inputs: 1C; the level-60 stat block
(healing 563, Intellect 270, 20 mp5) is still ASSUMED.

**Shadow questing** (`shadow_out.txt` section 9; spell damage = 1; finite differences on a step simulator, so
values under about 0.5 are noise):

| Case | XP/h per spell damage point | Spirit | Intellect | mp5 | 1% crit | 1% hit |
|---|---|---|---|---|---|---|
| 53, mob 53, 30 s between kills | 4.5 | 0 | 0.14 | 0 | 8.7 | 0 |
| 53, mob 53, 12 s | 20.2 | 0 | 0.10 | 0 | 6.9 | 0 |
| 53, mob 55, 30 s / 12 s | 7.2 / 16.4 | 0 | 0.21 / 0.26 | 0 | 10.0 / 11.1 | 5.5 / 6.8 |
| 56, mob 56, 30 s / 12 s | 7.5 / 19.1 | 0 | 0.08 / 0.10 | 0 | 7.5 / 7.3 | 0.3 / 0.3 (noise) |
| 59, mob 59, 30 s / 12 s | 6.5 / 19.3 | 0 | 0.26 / 0.26 | 0 | 12.0 / 11.9 | 0.4 / 0.4 (noise) |
| 59, mob 61, 12 s | 22.7 | 0 | 0.14 | 0 | 7.8 | 3.9 |

Reading: he never runs out of mana with the best rotation at either pace (rest 0%), so Spirit and mp5 are worth
nothing for questing; spell damage is worth 0.02% of XP/h a point at his pace and 0.04% in a dense camp; 1% crit is
7 to 12 points of spell damage; hit is worth 4 to 7 points only on mobs 2 levels up (1% miss left at +2, so only the
first 1% counts).

## 2. Wrong facts found

1. README:47 "Dark Sacrifice rank 4 (his, T): 1,330 health": 1,330 is the level-58 value; at 53 it is 1,305 (row 1277327: 258 + 1 a level, five ticks). SOURCED-GAME.
2. README:53 Dark Inspiration "+15%": that is 5/5; he has 3/5 = 9%. SOURCED-GAME + synced talents.
3. README:265 "Next talent points: Meditation to 3/3, Inner Focus": he already has Meditation 3/3 and Inner Focus in the Shadow group (14/0/32). MEASURED (synced talents).
4. 04-shadow-leveling-math.md:60 and README:145 ("+14% wand damage"): the wand lines assume Wand Specialization; he has none, and with the best rotation a wand upgrade is worth 0.0% XP/h (model).
5. PR 194's "the sheet's 400 bonus healing is 111 above the item sum: unexplained": explained as 15 (three Mystic Thick Armor Kits, enchant 8489, +5 each) + 16 (Jewel of the Guard Captain, item 270225, forest and grassland zones) + 80 (one buff; which buff is unchecked). SOURCED-GAME for 31 of the 111.
6. Sheet readings of Dec 25 are buffed: bonus healing 400 / 384, spell power 325 / 283 / 295, crit 16%, haste 15%, 12 mp5 are not his own stats. His own: healing 304, spell damage 187, 2 mp5; crit about 6% if the 10% is a buff (STILL UNKNOWN). Any advice built on "his 400 healing" or "325 spell power" overstates him.
7. 04-shadow-leveling-math.md:130 "beyond +2 the resist table turns against him": no level-based resistance in Forever per the simulator code; only miss rises.
8. 03-healing-math.md:101 and priest-stat-weights.py: base pool 1,436 at 60 is 340 too high (13-sim-spell-data.md:356 already says so); at 53 the measured base is 958.
9. Shadow model (PR 194): Holy Fire rotations cannot be cast in Shadowform (game attribute); casting regeneration under Spirit Tap was the larger of two shares, they add.
10. Heal and consumable tables: Well Fed from Sage's Tea and Wicked Smoothie is 15 minutes, the model had 30 (README:284-285 has the tooltip).
11. The latest synced sheet reading (after 22:13 UTC) is all zeros: a bad scan in `ledger/inventory.json`, not a stat change. Worth a guard in the ingest (section 6).

## 3. Changes to advice

1. Sage's Tea against Wicked Smoothie: no flip. Tea adds 10.4 healing a second on a 5-minute fight at 53 (smoothie 7.0), 19.8 when mana lasts (smoothie 2.3); at 60 15.5 against 7.4. Model, inputs graded above.
2. Healing power against Spirit on greens at 53-55: Spirit 1.48 (was 1.6), Intellect 0.89 (was 0.95), mp5 2.98 (was 3.2): a shift of 6%, too small to reorder pieces unless two were within 6% already. I did not rerun `gear.py`'s ranking. Model.
3. At 60, `gear.py`'s raid profile (Spirit 1.34, Intellect 0.84, mp5 2.7) is the top of the range; with his Improved Renew 3/3 the model gives 1.06 / 0.63 / 2.00. Healing-power pieces gain about 20% against Spirit and Intellect pieces in the raid ranking. Model; fragile (one talent moves it).
4. "Cast to the kill against wand": holds and widens. Flay and Mind Blast to the end beats two Flays then wand by 5.2% at his pace and 9% in a dense camp (README says about +4%; PR 194 had +2% at the buffed 325 spell power); against one Flay then wand +19 to 23%. Model.
5. Best questing rotation: Mind Blast, Pain, Plague, then Flay and Mind Blast to the end without Shield: 27,969 XP/h against 27,204 with Shield (+2.8%; README:261 says level). Shield stays right when the mob will reach him. Model.
6. Wand upgrades (Torch of Austen, Satyr's Touch, Brilliant Wand): +0.0% XP/h with the cast-to-the-kill rotation. Do not buy one for questing. Model.
7. Shadow consumables at his pace are worth less than the README says: Shadow Power +0.7% (README 1.2%), Greater Arcane +0.6% (1.1%), Lobster Stew +0.5% (0.9%), Yellowtail +0.4% (0.6%), Wizard Oil +0.4% (0.7%); the whole kit +1.5%. Unchanged: Well Fed XP 4.8%, mobs one level up +6.1%, 2 s less walking +5.0%, Death as the killing blow +2.8%. Model.
8. Spirit and mp5 gear add nothing to questing speed at his paces (0%); do not keep a Spirit piece on for questing over a spell damage piece. Model.
9. Healing consumables at 53, healing per silver: Lesser Mana Oil 3,067, Lesser Mageblood 1,746, Lesser Wizard Oil 1,244, Lesser Cleric's 855, Greater Cleric's 507, Sage's Tea 376, Bat Hachee 338, Wicked Smoothie 149. Sage's Tea's figure halved only because Well Fed is 15 minutes. Model; prices as in the model's table.
10. Under Spirit Tap he regenerates the same casting or not (67.9 a second at Spirit 245 doubled): chain the next pull inside the 15 s rather than stopping. SOURCED-SIM (code), in-game check 2.
11. On mobs 2 levels up he misses 1% (not 6%); nothing else gets worse with mob level. SOURCED-SIM (code).

## 4. In-game checks only he can do (under a minute each)

1. Buff bar: are Rallying Cry of the Dragonslayer and Warchief's Blessing (or any long buff) on him? Hover each and read crit, spell damage, haste, mp5. Then, with none of them, open the character sheet and read spell crit, haste, bonus healing and Mana Regen. Settles the 11.40% crit, the 80 healing and the 10 mp5.
2. Kill a mob that gives XP, and during Spirit Tap hover Mana Regen on the sheet: casting should equal not casting (about 340 per 5 s at Spirit 245).
3. Out of combat at part mana: cast Greater Heal on himself and watch the mana bar: does regeneration slow at the start of the cast or when it lands, and how often does the bar step (every 2 s or smoothly)? Then the same with Inner Focus on (free cast): does it slow at all?
4. Is his own Divine Spirit on when the sheet reads Spirit 245? (Cancel it: Spirit should drop by 33.)
5. At each level-up, type `/dump UnitPowerMax("player") - 15 * select(2, UnitStat("player", 4))`: the base mana for that level (958 at 53).
6. Combat log: look for one critical tick of Shadow Word: Pain or Renew (any yellow "crit" on a tick line).
7. In Shadowform, is Holy Fire greyed out on the bar?
8. In the Holy group (it has Spiritual Guidance 5/5): only if he ever enters Shadowform there. Otherwise skip: the Shadow group has no Spiritual Guidance, so the open question does not touch him now.
9. Hover Dark Sacrifice rank 4: 1,305 at 53?
10. Shadow crit: `/dump GetSpellCritChance(6)` against `GetSpellCritChance(2)`: the difference should be Holy Specialization (1%).

## 5. TOOLTIPS WANTED

- spell 22888 (Rallying Cry of the Dragonslayer): crit, spell damage and healing, duration.
- spell 16609 (Warchief's Blessing): haste, mp5, health, duration.
- spell 1277327 (Dark Sacrifice rank 4): the number at level 53.
- spell 1309635 (Shadow Word: Death rank 3): any line that explains the unused effect of 150.
- spell 20577 (Cannibalize): usable in Shadowform or not (not in the store's stance data that I read).
- spell 14751 (Inner Focus): wording on what "next spell" excludes.

## 6. Config and code corrections in /home/user/wowgold (described, not applied)

| File | Field or line | Old | New | Grade |
|---|---|---|---|---|
| `research/priest/models/heal_model.py` (PR 194) | whole file | PR 194 version | `/home/user/gaps/work/regen-coeff/heal_model.py` | inputs graded in 1C |
| `research/priest/models/shadow_model.py` (PR 194) | whole file | PR 194 version | `/home/user/gaps/work/regen-coeff/shadow_model.py` | inputs graded in 1C |
| `research/priest/README.md` | line 47 | "rank 4 (his, T): 1,330 health" | "rank 4 (his): 1,305 health at 53, rising 5 a level to 1,330 at 58 (game data)" | SOURCED-GAME |
| same | line 53 | "+15%" (Dark Inspiration) | "+9% Spirit at his 3/5 (15% at 5/5)" | SOURCED-GAME + MEASURED |
| same | lines 259-264 | 27,270 / 21,480; Shield level; consumable percentages | "27,970 kill XP/h (no Shield) against 22,800 for one Flay then wand, 25,850 for two Flays then wand, 12-16k wand-heavy; Shield costs 2.8% when the mob would not reach him. Worth: Well Fed +4.8%, mobs one level up +6.1%, 2 s less walking +5.0%, Death as killing blow +2.8%; Shadow Power +0.7%, Greater Arcane +0.6%, Lobster Stew +0.5%, Yellowtail +0.4%, Wizard Oil +0.4%; wand dps, Spirit, mp5, armor 0%. Inputs: his gear's 203 spell power (187 + 16 in forest zones), crit 6%, his synced talents." | model |
| same | line 265 | "Next talent points: Meditation to 3/3, Inner Focus, then ..." | "Next talent points: Dark Inspiration 4-5/5 or Mental Agility (he has Meditation 3/3 and Inner Focus)" | MEASURED talents |
| same | lines 272-274 | weights at 60 1.34 / 0.84 / 2.70 / 5.4 | add "with his Improved Renew 3/3 the same model gives Spirit 1.06, Intellect 0.63, mp5 2.00, 1% crit 4.2: read the 60 weights as a range. At 53-55 on his gear (healing 304, 2 mp5): Spirit 1.48, Intellect 0.89, mp5 2.98, 1% crit 3.3; when mana lasts 0.25 / 0.10 / 0 / 4.7." | model |
| same | line 275 | "Rules: Spirit regeneration 6.25 + Spirit/8 ..." | add "(measured on his sheet Dec 25); 15 mana per Intellect and base 958 at 53 (measured); Meditation and Spirit Tap add" | MEASURED |
| same | line 145 | "+14% wand damage over Glowstar Rod" | add "worth 0.0% XP/h with the cast-to-the-kill rotation" | model |
| `src/wowgold/gear.py` | lines 44-47, `WEIGHTS["raid"]` | spi 1.34, int 0.84, mp5 2.7 | owner's call: keep (Improved Renew not counted) or 1.06 / 0.63 / 2.0 (his talents). I recommend a midpoint is NOT invented: use 1.06 / 0.63 / 2.0 because it is the model run on his synced talents, and say it is fragile | model |
| `config/measured_rates.yaml` or the priest reference | his own stats | (sheet readings as read) | note that Dec 25 readings carry about +80 healing and damage, +10% crit, +15% haste, +10 mp5 from buffs not synced; own values healing 304, spell damage 187, 2 mp5 | SOURCED-GAME sums; buff identity unknown |
| ingest of `WowGold.lua` sheet stats | `ledger/inventory.json` chars/*/stats | an all-zero reading overwrites the last good one | keep the last non-zero reading when every stat is 0 | MEASURED (the reading after commit 468a1e2b) |
| addon (in-game code: needs his word, not the 24-hour veto) | `Extras.lua:98-121` | records Holy crit only, no buffs | also record Shadow crit (`GetSpellCritChance(6)`) and the names of buffs up at the reading, so own stats can be separated from buffed ones | suggestion |
| `/mnt/project-files/analysis/priest-stat-weights.py` | pool constant | 1,436 | 1,096 at 60; the script is superseded by `heal_model.py` | SOURCED-SIM |

## Flagged lines resolved (question 4), in one list

- 03-healing-math.md:60 Shield costs "unknown": rank 8 355, rank 9 425, rank 10 500; absorbs 680 + 3.9 a level, 801 + 4.2 a level, 928 (SOURCED-GAME).
- 03:61 Penance costs "unknown": 150 / 220 / 270 / 385; bolts 252 + 0.87, 400 + 0.98, 536 + 1.27 a level, 850 (SOURCED-GAME).
- 03:62 Mending ranks 2-3 "unknown": 305 mana, 298 a heal; 390 mana, 413 a heal (SOURCED-GAME).
- 03:75-82 coefficients: Greater Heal and Heal 0.857, Flash Heal 0.429, Renew 0.2 a tick, Prayer of Healing 0.286, Shield 0.10, Holy Nova 0.107 all confirmed in the store; Penance is 0.19 a bolt (0.57 a channel), no longer ASSUMED (SOURCED-GAME). Lesser Heal: rank 1 reads 0.429 in the store; the higher ranks are in `spells_at_60.txt`.
- 03:95 five-second trigger: cast completion (SOURCED-SIM ruling, check 3). 03:97-101: mp5 MEASURED, 15 mana per Intellect MEASURED, crit per Intellect 59.5 at 60 (SOURCED-SIM) and about 52 at 53 (MEASURED), crit heal 1.5 (SOURCED-SIM measured), base mana 1,096 at 60 and 958 at 53.
- 04-shadow-leveling-math.md:31 Mind Flay rank 6: 205 mana, 3 ticks of 130 (SOURCED-GAME). 04:35-36 Shield as above. 04:37 Holy Fire rank 6: 200 mana, 3.5 s, 139 + 1.7 a level + 5 x 10, not castable in Shadowform. 04:38 Spirit Tap confirmed. 04:39 Vampiric Embrace 40 mana. 04:41 Dark Sacrifice rank 4: 1,305 at 53. 04:43-45 Darkness 2-10%, Improved Pain +3 / 6 s, Twin Disciplines 1-5%, Smite rank 7 and 8, Mind Flay rank 6 are now read; Touch of Weakness rank 5, Inner Fire rank 5 and Psychic Scream I did not read (still open). 04:60 wand. 04:74-76 his numbers: spell damage 187 (203 in forest zones), Spirit 245, mana 4,588, health 3,390 (MEASURED and SOURCED-GAME); mob 3,317 health at 53 (simulator table); the kill XP formula is not mine. 04:111 pushback: still assumed. 04:129-130 miss and resist as in 1B. 04:198 Spirit Tap regeneration as in 1A. 04:203 Death backlash on a miss: not checked by me. 04:208-209 stat order: model, section 1D. 04:252 guesses replaced by synced values.
- 13-sim-spell-data.md:338 Power Infusion on Shield, 13:342 Death's effect of 150, 13:383 Spiritual Guidance in Shadowform: STILL UNKNOWN (checks and tooltips above). 13:356-357 confirmed. 13:440 pool at 55: still an estimate (997), check 5.
- 14-sim-evidence.md:156 Intellect to mana: 15, MEASURED. 14:181 "my estimate": superseded by section 1D (model). 14:257 Greater Heal 0.857: confirmed, SOURCED-GAME.
- 07-mechanics.md:20 five-second rule exists: consistent with his sheet (casting reading is half the Spirit part). 07:21-23 Meditation, Spirit Tap, mp5 as in 1A. 07:24 Divine Spirit +40 at rank 4: confirmed. 07:38 crit multipliers: 1B. 07:57 downranking numbers: 1B. 07:65 heals cannot miss: not checked by me. 07:66 17% at +3: simulator code agrees. 07:68 Shadow Focus adds hit, 1% a rank. 07:69: 1B. 07:71 partial resists: the simulator has ticks at a tenth except Flay and Plague, and no level term; "Spell Pierce" not checked by me. 07:151-156: 1A and 1B. 07:158 world buff values: unchecked, TOOLTIPS WANTED; they fit his sheet's extras exactly (+10% crit, +80, +15% haste, +10 mp5), which is evidence for them but not a reading. 07:246 and 07:272 Shield coefficient: 0.10, SOURCED-GAME.
