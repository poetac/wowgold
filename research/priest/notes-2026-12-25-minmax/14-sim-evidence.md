# 14. The simulator's evidence notes and rulings, digested for a priest (2026-12-25)

Agent 14, second wave. Source: the open-source Forever simulator `github.com/wowsims/forever`, read at commit
`81ff9b7f08928f05adc89a037d4101682f432475` (its database file is dated Dec 24, 2026). Every note cited below is
`https://github.com/wowsims/forever/blob/81ff9b7f08928f05adc89a037d4101682f432475/docs/evidence/EV-xxxx-<slug>.md`; a
ruling is `.../docs/rulings/R-xxxx-<slug>.md`; the stacking write-up is `.../docs/consumables.md`.

**How it was read.** `docs/evidence/` holds 317 notes (ids to EV-0337) and `docs/rulings/` 64 rulings. I listed both
through the GitHub tools, then took the repository's snapshot of that commit into a scratch folder (`/tmp/mm/14/repo`,
nothing run from it) so that every note could be searched for the task's words. 211 files match at least one word; most
are weapon proc rates for melee classes. About 75 bear on a priest, a healer, consumables, stats or the raids, and those
are digested here. Read in full: EV-0057, 0058, 0091, 0092, 0095, 0097, 0100, 0106, 0107, 0110, 0112, 0113, 0114, 0158
(first half), 0162, 0168, 0185, 0240, 0242, 0243, 0244, 0245, 0251, 0253, 0255, 0258, 0260, 0275, 0281, 0282, 0284,
0287, 0290, 0294, 0301, 0315, 0324, 0329, 0332 and rulings R-0003, 0006, 0012 to 0016, 0024 to 0026, 0032 to 0037,
0053, 0054, 0057 to 0061, 0063. Read in part (claim, method, the priest and heal sections): EV-0025, 0094, 0115, 0116,
0131, 0136 (351 KB; priest rows only), 0142, 0144, 0149, 0161, 0169, 0191, 0219, 0229, 0239, 0246, 0267, 0274, 0297,
0302, 0306, 0307, 0317, 0321, 0322, 0326, 0327, 0328. No WebFetch was used.

**Grades.** **B-measured** = an evidence note with a stated count from logs. **B-check** = a note that records an
in-game look with no log (the sim owner's or a tester's). **B-sim** = the simulator's code, rulings without a
measurement, or its generated database (which is read from the game files, so it is close to a tooltip but is not one).
None of these is a **T**. Everything is Forever; the one Classic Era measurement (EV-0090) is marked.

---

## 1. What changes for Edgarr (the short list; details below)

1. **Elixir of the Mongoose's 2% crit is the same aura as the Owl's and it is spell crit too.** B-sim: the game files
   give all five crit elixirs `A_MOD_CRIT_PCT` 2, "which reaches every channel", listed as 2% melee, ranged and spell
   crit (`docs/consumables.md`, "Stats db.json lists outside the parse"). B-check: only one of the five counts
   (EV-0185: the second one's tooltip reads "increased by 0%").
2. **His 11 Elixir of the Sages (13447, +18 Int, +18 Spi, no crit) do nothing useful beside what he drinks.** Three
   independent lines, section 4.2. It is a different item from **Elixir of Sages (250338, +25 Spi, +2% crit, level 55)**.
3. **Scroll of Intellect IV adds nothing beside Elixir of Greater Intellect and cannot even be used under Arcane
   Intellect** (EV-0329, B-check, Dec 20; R-0054).
4. **Stamina is 15 health a point since Dec 1** (EV-0245, B-measured, 199 of 302 players at exactly 15, none at 10).
5. **Warchief's Blessing is 15% cast speed, 300 health and 10 mana per 5 s** (EV-0302, EV-0245, EV-0114). It works in
   dungeons (README), so it is the biggest single dungeon buff a healer can carry.
6. **Insight (the weapon enchant he can buy for 45 Favor) has a 45 s cooldown and procs on about 35 to 40% of
   landings once ready** (EV-0229, B-measured). Its uptime is about one fifth, section 7.
7. **Dormant Heart of the Mountain (249473) is an Enchanting-made trinket, level 50, bind on pickup: +40 healing /
   +13 damage for 15 s on 97.8% of Greater Heal casts** (EV-0322, B-measured, 4,127 of 4,220 casts; stats B-sim). Our
   earlier notes had "stats UNKNOWN". He is an enchanter.
8. **Four "Natural" flasks give a bonus only in Mount Hyjal, Hyjal Summit and The Barrow Deeps** (B-sim): 30 Stamina
   and, by the shipped database, 20 hit / 28 crit / 20 haste / 20 expertise rating there (2% each at the sim's
   10, 14, 10, 10 rating per percent). Not in the README.
9. **Second Wind's "doubled in mountains" applies in Hyjal Summit and Mount Hyjal** (B-sim area table: both are
   Forest/Grassland + Mountainous; EV-0315, B-check: a sub-zone inherits its zone's areas). Not in Onyxia's Lair
   (Cavernous, Volcanic) or The Barrow Deeps (Haunted, Cavernous).
10. **A wand never triggers Vampiric Embrace, not even a Shadow wand** (EV-0242, 0 of 775), and **14% of Mind Flays
    lose their last tick** to an early next cast (EV-0255), the tick Improved Mind Flay makes the strongest.

---

## 2. The notes, one by one

Columns: id and title; the claim; the measurement; date; what it means for an Undead priest (Holy 16/35/0 or 17/34/0,
and Shadow). Numbers are quoted from the notes.

### 2.1 Priest spells and healer mechanics

| Note | Claim | Measurement | Date | Meaning for him | Grade |
|---|---|---|---|---|---|
| **EV-0242** Priest Prayer of Mending, Vampiric Embrace and Prayer of Healing in the logs | PoM's heal takes Twin Disciplines on top of Spiritual Healing; a recast removes the running chain's charges; first heal a median 0.87 s after the cast, each later one 1.55 s after the one before; VE heals off every Shadow spell (racials and item procs included) and off no wand Shoot; Prayer of Healing heals every party member and party pet, past five targets | 832 priest streams in 810 Warcraft Logs reports. PoM: 20,666 first heals (median 866 ms, quartiles 363 to 1,954), 59,149 later heals (1,551 ms); 21,803 chains, **10,681 used all 5 charges, 1,137 healed nothing**; casts at least 9.9 s apart; a recast removed the old aura unused in 6,144 casts. PoM coefficient used: 0.429. VE: self heal / damage **0.20** on Mind Flay (51,027 of 51,297), SW:Pain, Devouring Plague, Mind Blast, SW:Death, Touch of the Grave (854 of 864), Shadowguard, Mana Burn, Touch of Weakness; Starshards 0 of 1,695; **Shoot 0 of 775, of which 0 of 304 from a Shadow wand**. PoH: 3,140 casts; 1,859 hit 5 targets, 925 hit 6, 117 hit 7, 1 hit 8; 1,212 of 16,538 heals on pets | 2026-10-14 to 11-30 | Holy: cast PoM on someone being hit; never recast while charges sit on a target taking damage (half of chains waste charges). Shadow: VE's self heal is 20% of Shadow damage (logs end before the December tuning); wanding a mob heals nobody; Touch of the Grave (his racial proc) does heal through VE | B-measured |
| **EV-0243** How much +healing a low priest heal rank keeps | share = clamp((32 + MaxLevel − level) / 20, 0.1, 1) of the rank's coefficient; base amount is the rank's own; a rank whose MaxLevel is 48 or more is whole at 60. Heals crit for **1.501** times | 727 points, 28 ranks, levels 16 to 60. Heal 4 at 60: 77 groups, 55 priests, median **0.555** (95% 0.549 to 0.573; formula 0.55). At 60: Flash Heal 4 0.763, Flash Heal 5 1.059, Greater Heal 1 0.874, Greater Heal 2 1.042, Renew 6 0.737, Renew 7 0.987, PoH 1 0.638, PoH 2 1.008, PoH 3 1.036, Penance 3 0.954, Lesser Heal 3 0.090, Heal 2 0.104. Top ranks whole: PoH 4 1.017 (114 groups), Renew 9 1.008 (177). RMS residual 13.1 heal points against 80 to 90 with no penalty. Crit 1.501 over 54 groups | 2026-11-11 to 11-30 | Section 5.1 gives the table at 53 to 60. The rule runs on **MaxLevel** (the level the next rank is learned minus 1), which differs from "17 levels after learning" for Prayer of Healing and Penance. No extra below-level-20 penalty | B-measured |
| **EV-0244** Power Word: Shield makes threat for its caster on cast | Threat is made when the shield goes up, before it absorbs. Amount, split, absorb threat and Divine Aegis are not measured; the sim uses half the rank's base absorb, on cast, split across enemies (a Classic addon's model) | Local logs, 1,692 shield casts, 204 on another unit. Mob switched to the priest after 3 of 83 shields on others, 5 of 381 direct heals, **0 of 5,930 idle windows** | 2026-11-05 to 11-20 | Do not shield the tank before the tank has hit the pack. The amount is unknown in Forever | B-measured (that it happens); amount unknown |
| **EV-0057** Holy Light and Flash of Light make 0.25 threat a point healed | Half the rate of "other heals"; also: overhealing makes no threat, heal threat is split between the enemies in combat, **mana potions make 0.5 threat a point of mana restored**, Touch of the Grave's heal makes no threat | "in game threat testing; no counts recorded" | not recorded | The sim's constants are 0.5 threat a point healed and 0.5 a point of mana gained (`sim/core/health.go`, `mana.go`). A mana potion in a fight is a small heal's worth of threat; overheal is free | B-check |
| **EV-0251** Leech heals log as heals that healing taken scales | Devouring Plague, Touch of the Grave and item leeches heal for the damage times a factor the target sets (mostly 0.5 to 1.0); the heal never crits; Mortal Strike halves it; Dampen/Amplify Magic do not change it | 119 local logs plus 1,202 wearer streams; no crit in about 173,000 self heals; factors 0.917 and 0.867 on a level 57 and 58 of one creature, 0.815 on a 59, 1.0 and about 0.73 on a 60 and 61 of another; the sim leaves the factor out | 2026-10-04 to 12-02 | Devouring Plague's self heal is often less than its damage on mobs above his level; do not count on the full tooltip | B-measured |
| **EV-0290** Holy Power scales only the heal crit bonus | A base heal crit is 1.5 times; a talent that raises "critical heal bonus" adds to the 0.5, not to the 1.5 | 81 local logs, 1,512 compared crits, 32 paladins; 4 with no talent read 1.50 to 1.53 | 2026-11-12 to 12-10 | Confirms the 1.5 heal crit from a second class. Any priest talent worded the same way would add to the 0.5 only | B-measured (paladin) |
| **EV-0274** Restoration druid heals | Heal = (base + coefficient × healing power) × talents multiplied together; crits 1.5 times; **each HoT tick rolls its own crit**; Regrowth 5 keeps 0.651 of its coefficients at 60 (the priest formula gives 0.65) | One druid's logs with a stat addon, levels 57 to 60; tick crits 1.4998 to 1.5007 over 7,800 crits | 2026-11-24 to 12-06 | HoT ticks can crit in Forever (druid measured). The sim gives Renew's ticks a crit roll too (`sim/priest/renew.go`), not measured on a priest. The EV-0243 low-rank formula holds for a second class | B-measured (druid); B-sim for Renew |
| **EV-0240** How far a hit pushes back a hardcast and cuts a channel | First hit delays a cast 1.0 s, then 0.8, 0.6, 0.4, 0.2 and 0.2 for each after, each capped at the cast time already done; each hit cuts **a quarter of a channel's full duration** off its end; periodic damage and avoided attacks push nothing | One druid, 13 logs: 177 single-hit casts fit min(1.0 s, e) and 0 fit 0.5 s; unprotected casts pushed 38 of 40; periodic only 0 of 48; Hurricane 8 of 10 one-hit channels ended at 7.49 to 7.51 s | 2026-11-24 to 11-30 | A hit during Mind Flay costs a quarter of the channel (0.75 s if the channel is 3 s; its length was not read here), which is the last, strongest tick. Greater Heal under fire loses 1.0 s to the first hit. DoT damage on him does not push back. Whether a hit his shield fully absorbs pushes back is not in the note | B-measured (druid) |
| **EV-0255** Input delay after the GCD and clip delay after a channel | Players who do not queue start the next cast a median 335 ms late; **Shadow priests 210 ms (fastest quarter 119 ms)**, Holy 360 ms (259), Discipline 394 (281); next cast starts a median 154 ms after Mind Flay's last tick; **14% of Mind Flays lose their last tick to a next cast about 60 ms before it** | 1,764 end-game dungeon runs, 5,512 player runs, 795,566 gaps (69% queued); 13,074 Mind Flay channels | 2026-12-01 to 12-03 | Wait for the last Mind Flay tick before pressing the next spell (a cast bar or a `/stopcasting`-free macro); a Holy priest who queues the next heal gains about a third of a second a cast | B-measured |
| **EV-0149** Revelation (weapon enchant 8217) | Rolls on landed non-crit direct hits of magic spells; at 60 the chance reads **8.65% for priests**; the charge makes the next affected spell crit; Penance's heals crit with the buff up and leave the charge; Mind Flay loses the charge to its first tick, which crits; periodic ticks and leech heals roll nothing | 87 priests among the wearers counted; chance falls with a level ramp clamp((SpellLevel + 32 − level) / 20, 0, 1) | 2026-11-07 to 11-29 | An enchant from the same vendor as Insight (Beneris, the Barrens, by the sim's database). For Shadow only direct hits roll (Mind Blast, SW:Death), so few rolls while questing. Low priority | B-measured |
| **EV-0229** Insight (weapon enchant 8216) once per cast | Rolls once per cast on a heal or a hit, however many targets; **45 s cooldown** (smallest gap between gains 45.0 s); a spell 40 or more levels under the wearer rolls nothing | Chain Heal 43 of 128 (33.6%), Wrath 36.2%, Riptide 32.7%, Regrowth 33.3%; a level 60 mage: spells within 6 levels 267 of 658 (**40.6%**); 0 of 1,217 for spells 40+ levels under; a priest below 60 gained on 5 of 54 Lesser Heals and 6 of 47 Renews, "not explained" | 2026-11-25 to 11-30 | Section 7 works the uptime (about 19%). Low ranks proc less | B-measured |
| **EV-0144** Dungeon set procs | **Vestments of the Devout's 450576 restores mana on 4.91% of Renews (188 of 3,832) and 4.73% of Flash Heals (47 of 994)**; the Virtuous (reissued) 4-piece fires "Sudden Insight" 450554 (seen 34 times on one wearer) | Warcraft Logs, 2026-11-11 to 11-17 | Nov 2026 | Confirms the README's "5% chance of 200 mana": it is 5% per heal cast, and a Renew application counts as a cast | B-measured |
| **EV-0162** Weakness Analyzer's charge | The buff drops on the first crit of a direct hit; periodic ticks never spend it, Mind Flay's included | 12 priest uses; Mind Blast and SW:Death 5 crits before a drop, Mind Flay ticks 0 of 9 | 2026-11-14 to 11-20 | If he ever uses that trinket in Shadow: Mind Flay keeps the buff, Mind Blast spends it | B-measured |
| **EV-0168** Necropile Raiment 3-piece | Necropile Drain on 13.93% [12.97, 14.89] of harmful landings that are not ticks; Mind Blast 18.65%, Mind Flay 13.61%, SW:Pain 11.95%, SW:Death 16.40%; never on a killing blow, a wand or a tick | 4 priests and 1 warlock, 807 procs on 5,793 landings | 2026-11-15 to 11-20 | A Scholomance set for Shadow; the proc is real but "observed", not final | B-measured |
| **R-0015** | Devouring Plague is learnable by every race; Inner Focus's cooldown restarts when the buff is used or runs out | Evidence: pending | - | Inner Focus's cooldown starts when it is spent, so use it at once after pressing | B-sim |

### 2.2 Stats and regeneration

| Note | Claim | Measurement | Date | Meaning | Grade |
|---|---|---|---|---|---|
| **EV-0253** Spirit mana regen | Spirit/4 mana a second up to 50 Spirit, **6.25 + Spirit/8 above 50**; the same for every class read | Blizzard's profile API, twelve EU characters; priest at 45 Spirit reads 56 per 5 s, priest at 54 reads 65, druid at 164 reads 133, warlock at 211 reads 163 | late Nov 2026 | Per 5 s not casting: 31.25 + 0.625 × Spirit. First wave (note 10) already has it | B-measured |
| **EV-0107 / R-0036** Mana regen ticks | Mana regenerates in 100 ms ticks; a paid channel holds regen at the casting rate until the later of start + 5 s and its end; **a free channel such as Shoot never holds it** | "The body records no measurement, log or count" | not recorded | Wanding does not restart the five-second rule (README's "wand between heals"), but this is a rule the sim states, not a count | B-sim |
| **EV-0114** Innervate | Innervate makes regen 5 × (Spirit regen + MP5); a periodic energize (Blessing of Wisdom, Mana Spring) ticks unchanged; casting regen equals full regen under it; Warchief's Blessing is "2 mana a s" of MP5 | One druid, levels 45 to 47; 31 of 31 ledger lines; BoW 12 of 12 ticks at 30 | 2026-11-13 | If a druid Innervates him, his Mageblood and gear mp5 count five times too. Warchief's Blessing = 10 mp5 | B-measured |
| **EV-0245** Health per Stamina | Max health = class base + 1 for each of the first 20 Stamina + **15** for each point after; changed from 10 on 2026-12-01 at about 21:40 UTC | 59 reports after: 199 of 302 level 60 players at exactly 15, 0 at 10 (priests 31 of 37); 51 reports before: 210 of 297 at exactly 10; one warrior 7,128 to 9,638 between 21:39:45 and 21:40:30; Warchief's Blessing is 300 health | 2026-11-29 to 12-01 | Stamina is worth half again what a November guide says. Fortitude's 70 Stamina (R-0014) is 1,050 health. Elixir of Fortitude's +200 is 13 Stamina's worth, Greater's +400 is 27 | B-measured |
| **EV-0158** Health regen | No base health regenerates in combat; each tick (about 2.02 s) credits 0.404 × HP5 | 116+ local logs; a 31 HP5 priest averaged 12.51 a tick over 288 intervals | 2026-09-27 to 11-25 | HP5 gear is the only in-combat health regen; minor | B-measured |
| **EV-0324** Spells with no defense type crit at the class base spell crit | **Demonic and Dark Runes never miss and crit against their user at the class base spell crit for 200%**; Intellect does not raise it | 1,009 reports. Priests: Demonic Rune 3 crits of 268 (1.12%), Dark Rune 4 of 278 (1.44%); expected at the base alone 2.1 and 2.2; median crit 2.000 | 2026-11-14 to 12-19 | A rune now and then costs 1,200 to 2,000 health instead of 600 to 1,000. The priest base spell crit in the sim is **0.8%** | B-measured |
| **EV-0095, EV-0106, EV-0267, R-0033** Rounding and variance | A hit or heal rounds up with a chance equal to its fraction; base and the power part roll apart, each by ±variance/2 | 9,675 shaman events; heal pairs: Flash Heal 15,743 pairs of 1,609 characters, Greater Heal 8,982, Heal 11,311 | to 2026-12-12 | Nothing to act on; a heal's spread is real, not a hidden modifier | B-measured |
| `sim/core/base_stats_auto_gen.go`, `base_stats.go` | Priest: base spell crit 0.8%; **0.0168% spell crit per Intellect at 60 (59.5 Int per 1%)**; base mana 1,376; level 60 base Intellect 120, Spirit 125, Stamina 50; Undead offsets Intellect −2, Spirit +5, Stamina +1; rating per percent: hit 10, crit 14, haste 10 | Game files (`chancetospellcritbase.txt` etc.) | Dec 24 build | 25 Intellect is 0.42% crit. A 2% crit elixir is 119 Intellect's worth of crit. Mana per Intellect is not in any note read | B-sim |
| `sim/core/mana.go` | "The shares of spirit regen that continue while casting add up to at most all of it" | code | - | Meditation's 50% plus Spirit Tap's 50% is 100%, and nothing above | B-sim |

### 2.3 Spell hit, resistance and Spell Piercing

| Note | Claim | Measurement | Date | Meaning | Grade |
|---|---|---|---|---|---|
| **EV-0091** Spell resistance constant | Average resist a = R / (R + K), K = 8 × caster level + 19 (499 at 60, 443 at 53) | K at 60 from 256,570 mage hits: 509.5 (504.5 to 514.0); by level 179 ± 18 at 20, 417 at 50 | Nov 2026 | The constant behind every piercing number | B-measured |
| **EV-0142** Binary spells, Spell Piercing, tick shares, the 75% step | A spell is all-or-nothing when its damage row also carries a non-damage aura, interrupt, dummy, script or energize. **Mind Flay and Shadow Word: Death are binary**; Mind Blast, Smite and Holy Fire are plain nukes. The piercing bonus is "the negative side of the partial resist roll": share s = p / (p + 8L + 19); **no bonus while s is under 1%**; from 1% a bonus lands on about 7.5 × s of hits, as +10% or +20%. Mind Flay ticks take it at the full share: **3,997 of 38,818 (4,030 expected), 2,912 at +10% and 1,083 at +20%, 76 priests**. SW:Death 19 of 315 (24). **Devouring Plague's ticks meet the target's full resistance (256 of 256, share 0.95); Shadow Word: Pain's ticks meet a tenth (0.11)**. No partial resist takes more than 75% | 213 combat logs and several thousand report streams | 2026-09-27 to 11-27 | Section 3 | B-measured |
| **EV-0092** Spell Piercing on DoT ticks | Devouring Plague's ticks take the piercing bonus (3,454 of 33,099 against 3,332.2 expected, 123 casters); **Shadow Word: Pain's take none** (64 of 80,409 against 8,111 expected) | 9,019 casters in 5,352 reports | 2026-11-19 to 11-27 | Piercing helps Mind Blast, Mind Flay, SW:Death and Devouring Plague; not SW:Pain | B-measured |
| **EV-0301** Spell Piercing lowers the miss chance of binary spells | Each point beyond the target's resistance takes **1/6% (0.167%) off a binary spell's miss**; it does nothing for the miss of a non-binary spell. Priests 0.156% [0.136, 0.178] a point at level 63 | 5,498,742 binary rolls on raid bosses from 44,187 casters (k 0.170 [0.168, 0.170]). Base miss fitted on single-effect spells: **4.8 to 5.1 on eight NPCs, 5.9 to 6.1 on eleven, 16.8 to 17.0 on seventeen raid bosses**; bases 3%, 4%, 5%, 6%, 17% in the tables; no cap seen (1.28% miss at 36 to 39 piercing) | 2026-11-20 to 12-14 | Confirms the README's spell miss table (4 / 5 / 6 / 17%) from logs. In Shadow at 60, 12 piercing is 2% hit on Mind Flay and SW:Death only | B-measured |
| **EV-0236 / R-0061** AoE cap | An area with no target limit deals each enemy min(1, 20 / enemies) | Blizzard and Frost Nova logs | Nov 2026 | Holy Nova on more than 20 mobs is capped; irrelevant at his pulls | B-measured (mage) |
| **EV-0246** Low damage ranks at 60 | A low rank of a **damage** spell takes no level penalty at 60: ranks keep 0.93 to 1.08 of the coefficient. Measured among others on Holy Fire 1 (0.99 over 13,489 hits), Holy Nova's damage, **Shadow Word: Pain 1 (0.97) and 6 (0.96)**; Smite, Mind Flay and Mind Blast are among about 480 thinner points whose median share is 0.99 (Mind Flay 1 alone is "too wide to read") | 1,953 reports | 2026-11-10 to 12-01 | Low-rank Shadow Word: Pain keeps its full 0.2 a tick coefficient at 60 (cheap DoT rank for tagging) | B-measured |
| **EV-0090** Crit suppression | Aura crit suppression only against targets 3 levels above | **Classic Era logs, not Forever** | - | Do not use | not Forever |

### 2.4 Consumables, buffs and stacking

| Note | Claim | Measurement | Date | Meaning | Grade |
|---|---|---|---|---|---|
| **EV-0185** Elixirs count each stat once | With several elixirs up each stat counts only the strongest amount and only one elixir's 2% crit counts. Arcane Intellect overwrites elixir Intellect, Divine Spirit elixir Spirit, Power Word: Fortitude elixir **Stamina**. Elixir crit stacks with Moonkin Aura and Leader of the Pack. Scroll of Intellect does not stack with Arcane Brilliance. Mark of the Wild stacks with elixirs. Greater Mageblood stacks with Mana Spring Totem | Sheet readings relayed with screenshots: Arcane Intellect + Divine Spirit 262 Int, 245 Spi; adding **Elixir of Sages (1250941: 25 Spirit, 2% crit)**: still 245 Spirit, tooltip "Your spirit is increased by 0"; adding Elixir of Cunning: still 262 Int; 195 MP5 with or without Mana Spring; **215 MP5 with Greater Mageblood**. Grizzly beside another crit elixir: "your chance to critically hit is increased by 0%". Fortitude against Brute Force's Stamina: "what was read in game is not recorded" | reported 2026-11-23 and 11-24 | Section 4 | B-check |
| **EV-0329** Mage familiars and Intellect buffs | Cat Familiar stacks with Arcane Brilliance and elixirs. In the Dec 20 check: "**Scroll of Intellect: it cannot be used while Arcane Intellect is up**"; Elixir of Intellect goes up without Arcane Intellect, and "Arcane Intellect cast again **removes the elixir's buff**"; Arcane Brilliance is 31 Intellect | A level 60 mage's log (21 lines) and the owner's check | 2026-12-17 and 12-20 | Under a mage's buff an Intellect elixir is not merely zeroed, its buff is removed (read on Elixir of Intellect; Greater Intellect is the same stat and group, so the same is expected): a drunk elixir is lost when the mage rebuffs | B-check |
| **R-0054** (replaces R-0053 and R-0025) | Each stat counts its strongest elixir **or scroll**; three raid buffs overwrite them (Arcane Intellect, Prayer of Spirit, Power Word: Fortitude for Stamina); the five crit elixirs (Mongoose 13452, Grizzly 250351, Owl 250337, Sages 250338, Whale 250348) share one Critical Strike group; flasks, food and other consumables stack with elixirs and scrolls. "Beside Elixir of Cunning's 25 Intellect, Scroll of Intellect IV adds none of its 16" | Evidence: EV-0185, EV-0329. The scroll part is the owner's ruling "after Juju Power removed Scroll of Strength's buff in game", against "an earlier in-game check [that] read [Scroll of Intellect] as stacking" | 2026-11-23 | The scroll-beside-elixir point is a ruling over a conflicting reading: still worth one look in his client (5s) | B-sim over B-check |
| **R-0026** Holiday consumables | Holiday foods sit in their own row, are not Well Fed and stack with food | Evidence: pending | - | Winter Veil items may stack with his food; untested | B-sim |
| `docs/consumables.md`, "Exclusive groups" | Groups by first aura: Elixir of the Sages 13447, Elixir of Greater Intellect 9179 and Elixir of Intellect 250354 are **one group, "Intellect" (29/3)**; Cleric's elixirs one group "Healing" (135/126); Magebloods "Mana Regeneration" (85/0); Arcane elixirs "Spell Power" (13/126); Elixir of Shadow Power "Shadow Spell Power" (13/32), stacks with an Arcane elixir; Defense elixirs "Armor" (674/1); **Fortitude, Greater Fortitude and Phalanx one group "Health" (34/0)**; a flask shares only a 3 s category with elixirs, so it stacks with all of them; the Blasted Lands buffs are one at a time (1 h category) and belong to no elixir group; rums (Rumsey Rum, Gordok Green Grog, **Kreeg's Stout Beatdown**) stack with food and not with each other | Game files rows; `assets/database/db.json` | Dec 24 build | Section 4 | B-sim |
| `docs/consumables.md`, Natural flasks | Flasks of Natural Accuracy 274273, Aggression 274274, Precision 274275, Swiftness 274276: Stamina, plus a bonus "the text grants in Mount Hyjal, Hyjal Summit and the Barrow Deeps" (hit, crit, less chance to be dodged or parried, haste) | Game files; the write-up says 60 Stamina and 50 / 56 / 50 / 50 rating, the shipped database says **30 Stamina and 20 / 28 / 20 / 20 rating**. One of the two is stale | Dec 24 build | A raid flask for two of his three raids that the README does not list. Needs a tooltip (`nether.wowhead.com/forever/tooltip/item/274274` and `/274276`) | B-sim |
| **EV-0308** Oil of Immolation | Starts no potion timer; 50 Fire every 3 s for 15 s on every enemy in reach, spell power adds nothing | Logs, 59 KB note | Nov-Dec 2026 | Not a priest tool; shows that "potion cooldown" is per item category | B-measured |
| **EV-0302** Pets take the owner's speed | The world buffs (Warchief's Blessing 16609, Might of Stormwind 460939) carry a haste aura of "**15% melee and ranged attack speed, 15% cast speed**"; an Imp's Firebolt reads 2.00 s without the owner's world buff and 1.74 s with it | 46 + 8 pet windows at a ratio of 1.149 to 1.152 | 2026-11-30 to 12-12 | Warchief's Blessing turns a 3.0 s cast into 2.61 s (3.0 / 1.15). Falls off at a raid door (README) | B-measured |
| `assets/database/db.json` consumables | Confirms the README's amounts: Greater Mageblood 20 mp5, Lesser 6; Cleric's 20 / 30 / 40 healing; Sage's Tea 44 healing; Wicked Smoothie 20 Spirit; Lobster Stew and Baked Salmon 28 spell damage, Spotted Yellowtail and Nightfin Soup 22; Lesser Mana Oil 20 healing + 10 mp5; Wizard Oil 24; Grilled Squid 1% crit of every kind; Major Mender's 88 healing on the potion category (4); Dark and Demonic Rune share category 1153, 120 s. **Brilliant Mana Oil 20748 and Brilliant Wizard Oil 20749 are not in the shipped list at all** | generated from game files | Dec 24 | Supports "not obtainable before Zul'Gurub" for the Brilliant oils | B-sim |

### 2.5 Encounters

| Note | Claim | Measurement | Date | Meaning | Grade |
|---|---|---|---|---|---|
| **EV-0294** Onyxia's first ground phase | Health **6,044,247**, armor 3,731, level 63; swings every 2.5 s; phase 1 lasts 122.6 / 145.0 / 169.3 s (p10 / median / p90); Cleave every 6.05 to 16.86 s (7.0 a minute), never crushes or crits; **Flame Breath 2 s cast, 5,862 to 7,535, first at 11.0 / 16.6 / 20.3 s, then every 12.15 to 25.5 s (median 18.19), resisted in full on 65 of 305 breaths and never in part**; Wing Buffet 1 s cast, 3,352 to 5,579, every 16.95 to 35.2 s; she parries a median 11.3 white hits a minute from flank melee, each hastening her next swing. **Tank healing: 75 tanks, damage taken 799 a second, healing received 1,689 a second (2.07 times), a heal on the tank every 0.24 s, overhealing 56%, absorbs 3.1%, Inspiration up 30%** | 40 kills for casts, 40 more for swings, 75 tanks in 79 reports | 2026-12-10 to 12-13 | Section 6 | B-measured |
| **EV-0287** Ancient of Decay (Hyjal Summit) and raid boss melee | Boss melee is its own value times its raid's mod; Hyjal's mod fell from **1.40 to 1.05 on 2026-12-10 (push 114976)**, so every Hyjal boss and Onyxia swings 0.75 as hard as on release night. Ancient of Decay: 3.0 s swing, 6,019 to 6,594 a swing before armor (after the hotfix, under Demoralizing Shout); damage before the hotfix was 53% melee, 17% Putrid Strike (physical), the rest Nature. **Tank healing after the hotfix: damage taken 998 a second, healing 1,267 a second (1.26 times), a heal every 0.63 s, overhealing 32%, Inspiration (with Ancestral Fortitude) 53%**. Other Hyjal bosses named: Basaltus (Time-Lost Battalion), Bandalar, Gharalis, Old Gloomlurker, The Wild King | 60 kills before, 40 after per boss; 20 kills per tank class for healing | 2026-12-09 to 12-13 | Section 6 | B-measured |
| **EV-0317** Umbrinoth (The Barrow Deeps) | Health 2,260,000 (sim row), level 63, a Demon; melee exactly **5,954** a swing before armor (4,874 under Demoralizing Shout), every 2.0 s; **Infernal Slash**: 1.5 s cast, first at 11.6 to 12.6 s, then every 18.16 / 20.65 / 25.56 s; **10,048 split among the players who soak it**, each stack on a player raises his next share by 0.50 × stacks / previous soak size, stacks last 20 s; **Rain of Chaos**: every 31.58 s, 12 ticks of 464 at 0.5 s, the boss does not swing for about 6 s; **Marks of the Legion** every 40 s on one player each (Mark of Doom's dispel splash 2,304 to 2,532; Mark of Chaos ground flames 344); Nether Tear portals: Fel Imps (Fel Blast 270 to 273, Phase Explosion 2,941 to 3,225), an Enraged Felguard, Felhunters; at 20% three portals at once with Might of the Legion, then Cave In (4 s cast, 2 s stun); **Berserk at 8:30.8, swings of 35,726**. Kills last 470.6 to 514.8 s. **Tank healing: 828 a second, a heal every 0.81 s, overhealing 16.6% (1,017,850 of 6,138,866), absorbs 2.55%, Inspiration 24.4%**; in the five wipes the tank got 721 a second; the median lethal Slash dealt 10,048 against 7,674 health left; healers put a median 2,601 into the tank in the second after a Slash; "Blizzard excluded Umbrinoth from the December 16 raid adjustments" | 15 kills and 5 wipes from the speed and damage rankings | 2026-12-15 to 12-17 | Section 6 | B-measured |
| **EV-0275** Lord Valthalak (Upper Blackrock Spire) | Largest normal swing 3,478 before armor (median 2,850) after the 2026-12-01 dungeon damage hotfix | 8 runs, 204 normal hits | 2026-12-05 to 12-06 | A dungeon boss hits a tank for about a third of a raid boss | B-measured |
| **EV-0291** Darkmoon Card: Heroism | Its rate doubles "in Strongholds and Cities"; it reads about 4 a minute "at four bosses of The Barrow Deeps" and 2 in Hyjal Summit and Onyxia's Lair | raid reports 2026-12-09 to 12-11 | Dec 2026 | Shows that items with area clauses do change inside the raids | B-measured |
| **EV-0315** A sub-zone counts as its zone's areas | The Undergrove (Hyjal Summit) is Swamp, Haunted, Cavernous and also inherits Hyjal Summit's Forest, Grassland and Mountainous | one screenshot and one video | posted 2026-12-18 | Second Wind in Hyjal, section 7 | B-check |
| **EV-0323** Skyshatter | Umbrinoth, Ravus and Darlissa are Demons that count as "Winged"; Stormwraith and Howling Matriarch are Beasts | raid reports to 2026-12-20 | Dec 2026 | Boss names and types for The Barrow Deeps and Hyjal | B-measured |
| **R-0063** | Periodic damage from a creature's aura never pushes back a cast | "No log yet tests the rule" | 2026-12-06 | - | B-sim |

### 2.6 Items that touch a priest

| Note | Item | Rate and what rolls | Grade |
|---|---|---|---|
| **EV-0322** | **Dormant Heart of the Mountain 249473** (trinket, Enchanting-made, level 50, bind on pickup, +7 Fire, Frost, Nature and Shadow resistance; buff "Eternal Power": +40 healing, +13 spell damage, 15 s) | fires on casts of Greater Heal (and Healing Touch, Healing Wave, Holy Light): **97.8% [96.3, 99.1], 4,127 of 4,220 rolls on 57 casters**; a flat chance, not per minute; 71 reports, 2026-12-09 to 12-18 | B-measured; stats B-sim |
| **EV-0307** | **Matron's Call 278551** (Onyxia, main-hand mace: 184 healing / 61 damage, 11 Spi, 9 Sta, 5 Int) | Summons an Onyxia Whelpling for 15 s at **3.75 procs a minute on heal landings and HoT applications**, priced on cast time (at least 1.5 s), **45 s cooldown**; 1,383 procs in 8,890 batches; priests 325 procs against 293 expected; "observed" | B-measured |
| **EV-0297** | **Soulrip Staff 278229** (Hyjal Summit; 98 damage and healing, 28 Sta, 19 Int, 28 crit rating) and **Prism of Duality 278304** (Hyjal trinket, 12 hit rating) | Soulrip 2 procs a minute (1.978 [1.935, 2.021], 7,714 procs, 115 casters; priests 1.94), 1 s cooldown, drains 98 mana from a target that has mana; Prism 2.6 a minute, hits of 122 to 202, **three times as much on night elves, the living and the undead**; both roll once per enemy a harmful spell lands on, priced on its cast time (instants as 1.5 s); nothing from Vampiric Embrace's application (0 of 130) | B-measured |
| **EV-0321, 0239, 0219, 0025 / 0108, 0115, 0131** | Spire of Hakkar 1.85, Farraki Kris 1.75, Galgann's Firehammer 2, Depleted Eye of Influence 0.9 (observed), Energetic Rod 2.05, Kindling Stave 1.85 (priests 1.865 over 43,067 rolls), Blade of Eternal Darkness 1.8 (104 mana on every proc, even a resisted one), Moonshadow Stave 1.6, Highborne Research Tablet 2.95; Draconic Infused Emblem 8% a landed harmful hit (priests 6.97%) | One rule for all caster procs: **a roll for each enemy a harmful cast lands on, priced on the cast time, at least 1.5 s; DoT ticks, wand shots and heals never roll** (the Emblem is a flat chance) | B-measured |
| **EV-0136** | **Mana Channeling Wand 18483** (Dire Maul, level 56, 61.3 dps, 2 mp5) | "Mana Channeling" at **4.15 procs a minute on wand shots**, 1,376 procs on 12,482 hits, 47 wearers. What the proc restores is not in the note | B-measured |
| **EV-0169** | Violet Sorcerer's Vestments | 4-piece 1.0 a minute, 5-piece 0.95 a minute after a 15 s cooldown; 34 priest runs among 272 | B-measured |
| **EV-0112, 0097, 0110** | Caster weapons | Implicit spell power matches the tooltips (150 weapons); a caster weapon deals 2/3 (one-hand) or 29/39 (two-hand) of normal weapon damage; a weapon with a suffix "of the Sorcerer, Elder, Channeler, Physician, Prophet, Hierophant, Magic, Healing" takes the same cut | B-check (tooltips) |
| **EV-0258, 0260, 0332, 0282** | What is live | Greater Mystic Wand 217287 is worn by 644 players; Cenarion Hold's quests are open and **Desert Bloom Gloves 20717 (priest, "Armaments of War") are worn by 67 players**; the original PvP rank gear is not in the game, the "Premier" versions are (442,096 sightings); nobody wears glove Healing Power (2617), bracer Spell Power (7655), off-hand Superior Intellect or Excellent Spirit, or the "Grand" weapon enchants, although the off-hand formulas are offered by the quest Dust to Dust (96422) | B-measured |
| `sim/priest/item_sets.go` | Tier 1 in Forever is two sets: **Vestments of Conviction** (Holy/Discipline: 2 pieces +10 Spirit; 3 Fear Ward cooldown −60 s; 4 +26 healing / +9 damage; 5 Penance and Prayer of Mending cooldown −1 s) and **Raiments of Conviction** (Shadow: 2 pieces 1% hit; 3 Shackle Undead +10 s; 4 +14 damage and healing and +21 against Undead; 5 Shadow Word: Death cooldown −3 s). Gloves of Conviction exist crafted (273921, bind on equip) and dropped (280920) and carry 5 or 6 Spell Piercing. Benediction's 2% Holy crit does not reach Renew | Game files | B-sim |

---

## 3. Stat conversions (group a)

| Stat | Conversion in Forever | Source | Grade |
|---|---|---|---|
| Spirit to mana | 6.25 + Spirit/8 mana a second above 50 Spirit, not casting (31.25 + 0.625 × Spirit per 5 s). With Meditation 50%: 15.6 + 0.3125 × Spirit per 5 s while casting. Spirit Tap adds another 50% and the two cap at 100% | EV-0253; `mana.go` | B-measured; cap B-sim |
| Spirit to healing | 25% (Spiritual Guidance; README, T) | README | T |
| Intellect to crit | 0.0168% a point at level 60: 59.5 Intellect = 1% spell crit; base 0.8% | game files via the sim | B-sim |
| Intellect to mana | Not stated in any note read. Unknown in Forever from this source | - | unknown |
| Heal crit | 1.501 times a normal heal (54 groups) | EV-0243, EV-0290 | B-measured |
| Stamina | 15 health a point beyond the first 20 (since 2026-12-01) | EV-0245 | B-measured |
| Spell hit | Base miss 4% on an equal level, 5% at +1, 6% at +2, 17% on a level 63 boss (3% below); hit rating 10 per 1% | EV-0301 fits; sim constant | B-measured; B-sim |
| Crit rating, haste rating | 14 crit rating per 1%, 10 haste rating per 1%; "one rating feeds the physical and the spell percent alike" | sim constants; `docs/consumables.md` | B-sim |
| MP5 under Innervate | counts five times, like Spirit regen | EV-0114 | B-measured |

**Spell Piercing: what it is.** A gear stat (the sim's stat 12, "Spell Piercing"; 108 items carry it, usually 1 to 6 a
piece; a mage talent, Arcane Subtlety, gives 8 or 15). It is resistance the target is treated as not having, and what is
left over beyond the target's real resistance becomes a chance of bonus damage:

- share s = p / (p + 8 × level + 19). At 60, K = 499; at 53, K = 443.
- **Under s = 1% there is no bonus at all.** At 60 that needs 6 points (5 points gave 0.64% of hits, the same as none;
  6 points gave 17 of 231). At 53 it needs 5 points (5 / 448 = 1.12%).
- From there a bonus lands on about 7.5 × s of hits, +10% about 73% of the time and +20% about 27% (Mind Flay: 2,912 to
  1,083), so the mean bonus is about +12.7%.
- Worked at 60 with 10 points: s = 10 / 509 = 1.96%; bonus on 14.7% of hits; damage +1.9% on the spells that take it.
  At 53 with 6 points: s = 6 / 449 = 1.34%; bonus on 10.0%; damage +1.3%.
- **Which priest spells take it**: Mind Blast (plain nuke), Mind Flay's ticks (full share), Shadow Word: Death,
  Devouring Plague's ticks. **Not** Shadow Word: Pain. Smite and Holy Fire's hit do.
- On binary spells (Mind Flay, Shadow Word: Death) each point is also 1/6% hit.
- **For a healer it is worth nothing.** Heals have no resistance roll. A Spell Piercing line on a healing piece is dead
  weight in Holy.
- Rough exchange for Shadow at 60: 10 points = +1.9% on about two thirds of his damage (all but SW:Pain), about +1.3%
  overall, plus 1.7% hit on Mind Flay against bosses. With about 400 spell damage that is of the order of 15 to 20
  spell damage for 10 points (my estimate from the coefficients the sim uses; not measured). So a piece with 3 to 5
  piercing is a small bonus, and only once the total passes the 1% cut.
- Where it comes from for cloth (sim database, B-sim): Vestments of the Atal'ai Prophet (50, Sunken Temple: 3), Beastbond
  Robe (50: 5), High Priestess's Kilt (54: 5), Robes of the Royal Crown (55: 2), Dustfeather Sash (56: 3), Alanna's
  Embrace (57: 5), Witchblade (57 dagger: 4), Crown of the Ogre King (58: 4), Rune of Perfection (trinket, 40: 3;
  vendor), Malice Stone Pendant (60: 13), Gloves of Conviction (60: 5 or 6), Darlissa's Embrace (60: 6).

**Resistance on the target (Shadow).** Shadow Word: Pain's ticks meet only a tenth of a mob's Shadow resistance and
Devouring Plague's ticks meet all of it (EV-0142). Mind Flay is all-or-nothing: a landed channel is never partly
resisted. Against a Shadow-resistant mob: Shadow Word: Pain first, Devouring Plague last.

---

## 4. Consumable and buff stacking (group b)

### 4.1 The rule set, as measured and as the sim rules it

| Rule | Source | Grade |
|---|---|---|
| Elixirs **and scrolls**: for each stat only the strongest amount counts. Two elixirs that share a stat do not add, whatever "kind" they are | EV-0185, R-0054 | B-check |
| Only one 2% crit elixir counts. The five: Mongoose, Grizzly, Owl, Sages (250338), Whale. The crit is every kind of crit, spell included | EV-0185; `docs/consumables.md` (game files: `A_MOD_CRIT_PCT` 2) | B-check; B-sim |
| That 2% still counts under Arcane Intellect, Divine Spirit, Moonkin Aura and Leader of the Pack | EV-0185 (Nov 24 check supersedes the Nov 23 reading) | B-check |
| Arcane Intellect (31) overwrites elixir and scroll Intellect; Prayer of Spirit / Divine Spirit overwrites Spirit; Power Word: Fortitude (70) overwrites **Stamina** | EV-0185, EV-0329, R-0054 | B-check |
| Under Arcane Intellect a Scroll of Intellect cannot be used, and casting Arcane Intellect removes an Intellect elixir's buff | EV-0329 (Dec 20) | B-check |
| Max health elixirs (Fortitude 250334, Greater Fortitude 250335, Phalanx 250329) are one group, "Health", keyed on an increase-health aura, not on Stamina; no raid buff overwrites it in the sim | `docs/consumables.md`, db.json | B-sim (not measured in game) |
| Armor elixirs are one group (Defense 250, Greater Defense 450); Phalanx's 500 armor is the same stat, so beside Greater Defense only 500 counts | per-stat rule + db.json | B-sim |
| A flask stacks with every elixir | `docs/consumables.md` | B-sim |
| Food: one Well Fed. Rums are a second slot that stacks with food (one rum at a time). Blasted Lands buffs are a third (one at a time, 1 h) and are not elixirs, so the sim counts them beside elixirs and class buffs | `docs/consumables.md` | B-sim |
| Mark of the Wild, totems and Battle Shout stack with elixirs; Greater Mageblood stacks with Mana Spring (215 against 195 MP5) | EV-0185 | B-check |
| Potions are category 4 (Major Mender's and the Spellblasting potions included); Dark and Demonic Rune share category 1153, 2 minutes | db.json | B-sim |
| World buffs: Warchief's Blessing = 300 health, 10 mp5, 15% cast and attack speed | EV-0245, EV-0114, EV-0302 | B-measured |

### 4.2 Elixir of the Sages (13447) against Elixir of Sages (250338): the triple check

Two items with nearly the same name:

| Item | Level | Effect | Group in the sim |
|---|---|---|---|
| **Elixir of the Sages 13447** (the 11 in his bags) | 38 | +18 Intellect, +18 Spirit, **no crit** | "Intellect" (29/3), the **same group** as Elixir of Greater Intellect 9179 and Elixir of Intellect 250354 |
| **Elixir of Sages 250338** (spell 1250941) | 55 | +25 Spirit, +2% crit | "Critical Strike" (290/0), with Mongoose, Grizzly, Owl, Whale |

Does 13447 stack in any useful way with what he drinks (Elixir of Greater Intellect, +25 Intellect)?

1. **Per-stat rule (B-check, EV-0185 / R-0054):** only the strongest elixir Intellect counts. 25 beats 18, so its
   Intellect adds 0.
2. **Group (B-sim, game files):** its first aura is Intellect, the same as Greater Intellect's, so the sim treats the
   two as one pick ("only one of them applies"). At best the game lets both buffs sit and counts the stronger.
3. **Its Spirit (B-check, EV-0185):** under Divine Spirit or Prayer of Spirit an elixir's Spirit reads "increased by 0"
   (read on Elixir of Sages 250338, 25 Spirit; 18 is less still). Without a Spirit buff, 18 Spirit is the only thing it
   could add: 4.5 healing and 5.6 mana per 5 s while casting. Wicked Smoothie's Spirit is food and unaffected.
4. Under a mage's Arcane Intellect both its Intellect and Greater Intellect's are gone (EV-0329).

**Verdict:** beside Elixir of Greater Intellect, 13447 is worth at most +18 Spirit, and only when he has no Divine
Spirit; in a group with a Spirit buff it is worth nothing. It never gives crit. The first wave's note 10 (section 1c,
last lines) says his Sages "give only their crit" in a group: that mixed up the two items and is wrong. Sell them, or
drink them alone instead of a Greater Intellect only when Greater Intellect runs out (18 + 18 against 25 + 0).
**Elixir of Intellect 250354 (+10; he has 9)** is the same group and strictly weaker: no use while he owns a Greater.

### 4.3 What the per-stat rule does to the README's list

- Elixir of Greater Intellect + Elixir of the Owl: Intellect counts once (25). The Owl's only gain is the crit, which
  Mongoose gives for a quarter of the price.
- Elixir of Wicked Regeneration (250336, level 55: 10 mp5 and 9 hp5, its own group): beside Greater Mageblood its
  10 mp5 adds nothing. Not worth buying.
- Lesser Mageblood beside Greater Mageblood: same group and same stat. One or the other.
- Scroll of Intellect IV (16) and Scroll of Spirit IV (15): nothing beside a stronger elixir of the stat, nothing under
  the class buff.
- Arcane Elixir + Elixir of Shadow Power: two stats (all-school and Shadow), both count. Confirms README correction 6.
- Not elixirs, so they sit outside all of the above (B-sim, none measured): **Kreeg's Stout Beatdown 18284 (+25
  Spirit, −5 Intellect; rum slot; Dire Maul)**, **Gizzard Gum 8424 (+25 Spirit) and Cerebral Cortex Compound 8423 (+25
  Intellect)** from the Blasted Lands turn-ins (one at a time), Blessed Sunfruit Juice 13813 (+10 Spirit, a food). If
  the game agrees with the sim, Kreeg's is +25 Spirit on top of Divine Spirit, food and elixirs.

### 4.4 What a 2% crit elixir is worth to him (my arithmetic, on EV-0243's 1.5 crit)

- Holy: 2% more crits at 0.5 extra each = +1.0% healing before overheal. On a 2,400 Greater Heal at 60 that is 24 a
  cast, the same as about 28 healing power if its coefficient is 3/3.5 (0.857; assumed, not read here); on an 1,100
  Flash Heal 11 a cast, about 26 healing power at 1.5/3.5.
  At 53 with heals of 700 to 1,200 it is 15 to 20 healing power's worth. So Mongoose (30s) is in the same class as
  Greater Cleric's (+40 for 27s) and they stack, being different stats. It also feeds Inspiration.
- Shadow: Shadow crits hit twice as hard in Shadowform (README, T), so 2% crit is +2% on spells that can crit
  (Mind Blast, Shadow Word: Death). Small while questing.

---

## 5. Priest spell mechanics (group c)

### 5.1 Low ranks: share of the +healing coefficient kept, by his level (EV-0243 formula; B-measured at 47 to 60)

share = clamp((32 + MaxLevel − level) / 20, 0.1, 1). MaxLevel as the note lists it.

| Rank | MaxLevel | at 53 | 54 | 55 | 56 | 57 | 58 | 59 | 60 |
|---|---|---|---|---|---|---|---|---|---|
| Heal 4 | 39 | 0.90 | 0.85 | 0.80 | 0.75 | 0.70 | 0.65 | 0.60 | 0.55 |
| Flash Heal 3 | 37 | 0.80 | 0.75 | 0.70 | 0.65 | 0.60 | 0.55 | 0.50 | 0.45 |
| Flash Heal 4 | 43 | 1 | 1 | 1 | 0.95 | 0.90 | 0.85 | 0.80 | 0.75 |
| Flash Heal 5 | 49 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| Greater Heal 1 | 45 | 1 | 1 | 1 | 1 | 1 | 0.95 | 0.90 | 0.85 |
| Greater Heal 2 | 51 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| Renew 5 | 37 | 0.80 | 0.75 | 0.70 | 0.65 | 0.60 | 0.55 | 0.50 | 0.45 |
| Renew 6 | 43 | 1 | 1 | 1 | 0.95 | 0.90 | 0.85 | 0.80 | 0.75 |
| Renew 7 | 49 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| Prayer of Healing 1 | 39 | 0.90 | 0.85 | 0.80 | 0.75 | 0.70 | 0.65 | 0.60 | 0.55 |
| Prayer of Healing 2 | 49 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |

The base amount stays the rank's own. At 53 every rank he learned from level 37 on (MaxLevel 41 or more) is whole.

### 5.2 Other spell facts

- **Prayer of Mending**: 5 charges, 0.429 coefficient, takes Spiritual Healing and Twin Disciplines; a 10 s cooldown in
  practice (casts 9.9 s apart at least); "only one target at a time per caster"; recasting throws away what is left.
- **Prayer of Healing**: the target's whole party and their pets, no cap at five.
- **Renew**: an application counts as a "heal cast" for Devout's 5% mana proc, for Matron's Call and for Insight;
  its ticks do not. Twin Disciplines reaches Renew (EV-0243 method). The sim lets its ticks crit (not measured).
- **Penance**: takes Spiritual Healing and Twin Disciplines **added together** (EV-0243 method); rank 3 keeps 0.954
  (5 groups) at 60; its heals crit under Revelation's buff without spending it (EV-0149).
- **Holy Nova's heal**: takes Spiritual Healing × Twin Disciplines; **rank 1 keeps its full coefficient at 60** (1.044
  against the formula's floor, 8 groups): the one heal the low-rank rule does not bite. Its damage is AoE-capped past 20.
- **Power Word: Shield**: threat at the cast. In the sim a shield takes Improved Power Word: Shield but not healing
  power modifiers or healing-taken effects; whether Power Infusion raises it is a TODO there.
- **Vampiric Embrace**: self heal 0.20 of Shadow damage; every Shadow spell including Touch of the Grave and Shadow
  item procs; never a wand.
- **Mind Flay**: binary (resisted whole or not at all); ticks take the piercing bonus; a hit taken cuts a quarter of the channel off;
  14% of channels are clipped a hair early by the player.
- **Shadow Word: Death**: binary. **Devouring Plague**: ticks meet full resistance and take piercing; its heal is the
  damage times a per-creature factor and never crits. **Shadow Word: Pain**: ticks meet a tenth of resistance, take no
  piercing, and a low rank keeps its coefficient at 60.
- **Inner Focus**: its cooldown starts when the buff is spent or runs out (R-0015, no measurement).
- **DoTs do not snapshot** (R-0006, no measurement): a tick uses his stats at the moment it lands, so a trinket or
  potion pressed after Shadow Word: Pain still raises its remaining ticks.

---

## 6. Healer mechanics and the three raids (groups d and e)

### 6.1 Healer mechanics

| Mechanic | Value | Source | Grade |
|---|---|---|---|
| Heal threat | 0.5 a point of **effective** healing, split between the enemies in combat; overhealing makes none | sim constant; EV-0057 (in game, no counts) | B-sim / B-check |
| Mana gained (potion) | 0.5 threat a point, split | EV-0057; sim constant | B-check |
| Shield | threat when cast, amount unknown | EV-0244 | B-measured |
| Heal crit | 1.5 times; each HoT tick can roll its own (druid) | EV-0243, EV-0274 | B-measured |
| Healing taken modifiers | Mortal Strike halves leech heals (0.44 to 0.50), Veil of Shadow quarters (0.25), Hex of Weakness 0.79; Dampen and Amplify Magic do not change leech heals | EV-0251 | B-measured |
| Pushback | 1.0, 0.8, 0.6, 0.4, 0.2 s; channels lose a quarter of full length a hit | EV-0240 | B-measured |
| Reaction | Holy priests who do not queue lose a median 360 ms a cast (best quarter 259) | EV-0255 | B-measured |
| Inspiration on raid tanks | up 24% (Umbrinoth), 30% (Onyxia), 53% (Ancient of Decay, counting Ancestral Fortitude) of the fight | EV-0317, 0294, 0287 | B-measured |

### 6.2 What healers face, by raid

| | Onyxia (Onyxia's Lair, 40) | Ancient of Decay (Hyjal Summit, 20) | Umbrinoth (The Barrow Deeps, 10) |
|---|---|---|---|
| Health | 6,044,247 | not in the note | 2,260,000 (sim row) |
| Swing | 2.5 s; 5,480 to 6,012 before armor under a shout, after the Dec 10 hotfix | 3.0 s; 6,019 to 6,594 | 2.0 s; exactly 5,954 (4,874 under a shout) |
| Tank damage taken | 799 a second | 998 a second | about 730 to 790 a second (373,601 a pull over 470.6 to 514.8 s) |
| Healing on the tank | 1,689 a second, a heal every 0.24 s | 1,267 a second, a heal every 0.63 s | 828 a second, a heal every 0.81 s |
| Overheal on the tank | **56%** | 32% | 16.6% |
| Big hits | Flame Breath 5,862 to 7,535 every 12 to 25 s (2 s cast; full resist 21%, never partial); Cleave swing + 365; Wing Buffet 3,352 to 5,579 | Putrid Strike (physical), Nature damage | Infernal Slash 10,048 split among soakers every 18 to 26 s (1.5 s cast), stacking 50% a stack; Rain of Chaos 12 × 464 every 31.6 s; Mark of Doom dispel splash 2,304 to 2,532; Phase Explosion 2,941 to 3,225 from imps |
| Timings | Phase 1 lasts 123 to 169 s (to 65% health) | - | Slash first at 11.6 to 12.6 s; Rain first at 30.5 to 32.3 s; Marks first at 15.5 to 16.2 s then every 40 s; three portals at 20%; **Berserk at 8:30.8** (swings 35,726) |
| Reading for a Holy priest | Forty players bury the tank in heals: more than half is overheal. Spend mana on the raid (breath, buffet, later phases) and cancel tank heals | A steady single-target fight, one heal every 0.6 s across the raid's healers; a third wasted | The tight one. Ten players, little overheal, and the tank dies to a Slash that lands on a low health bar: the median lethal Slash hit a tank at 7,674 health. Top the tank during the 1.5 s Slash cast; in the sim's trial, bringing heals forward when the tank is low or a Slash is being cast (with healing spread by phase as in the logs) cut tank deaths from 57.44% to 28.54% at the same total healing. Wipes had 721 healing a second on the tank against 828 in kills. Marks need a dispel that splashes |

Other notes on the raids: Hyjal bosses and Onyxia were cut to 0.75 of their release melee on Dec 10 (EV-0287); Umbrinoth
was left out of the Dec 16 raid adjustments (EV-0317). Hyjal Summit bosses named in the notes: Ancient of Decay, the
Time-Lost Battalion (Basaltus), Bandalar, Gharalis, Old Gloomlurker, The Wild King, Valdrus Blackthorne, Stormwraith,
Howling Matriarch; the Barrow Deeps: Umbrinoth, Ravus, Darlissa. Only Onyxia, Ancient of Decay and Umbrinoth have
encounter measurements; **nothing in the notes covers raid-wide damage, the other bosses' abilities or what a raid
healer (as against a tank healer) faces**. The notes give no support for or against "Snow Giants are frost" (README
correction 9).

Area types by raid (sim database, B-sim): Hyjal Summit and Mount Hyjal = Forest/Grassland + Mountainous; The Barrow
Deeps = Haunted + Cavernous (and four of its bosses read as Strongholds and Cities for Darkmoon Card: Heroism,
EV-0291); Onyxia's Lair = Cavernous + Volcanic.

---

## 7. Items and set bonuses (group f): the two worked cases

**Insight (Enchant Weapon - Insight, effect 8216; README: "+100% Spirit for 10 s").** Measured: 45 s cooldown; about
35% a landing once ready (40.6% for spells within 6 levels of the caster, 0 for spells 40 or more levels under; the
sim's database carries "35, observed, 45,000 ms"). A heal every 2.5 s gives a mean wait of about 7 s after the cooldown,
so one proc every 52 s or so: **uptime about 19%**. With 250 Spirit at 60 that averages +48 Spirit: +12 healing and +15
mana per 5 s while casting (Meditation). At 53 with about 190 Spirit: +36 Spirit, +9 healing and +11 mana per 5 s.
For 45 Favor and 5.1g of materials (note 08) that is a real enchant, about as good as Lesser Mana Oil's regeneration and
it stacks with an oil. One oddity: a priest below 60 gained on only 5 of 54 Lesser Heals and 6 of 47 Renews ("not
explained"), so cast real ranks.

**Dormant Heart of the Mountain (249473).** B-sim: trinket, required level 50, made by Enchanting (craft spell
1249114), unique, bind on pickup, +7 Fire, Frost, Nature and Shadow resistance, buff "Eternal Power" +40 healing and
+13 spell damage for 15 s. B-measured (EV-0322): the buff follows 97.8% of Greater Heal casts with no sign of a
cooldown (a flat chance fits; 57 casters). In a fight where he casts Greater Heal at least once every 15 s it is a
permanent +40 healing trinket, twice Second Wind's 15, from level 50. Its sisters in the database: Smoking Heart of the
Mountain 11811 (the Classic one: use, 520 Fire resistance), Frozen Heart 249469 (9 hit rating; use +29 Frost and Shadow
damage for 15 s, 5 min, doubled in snowy areas), Molten Heart 249470. **Not known from this source:** the Enchanting
skill, the formula's source and the materials. He is at 225 / 225 and needs Artisan first.

Set bonuses that touch him: Devout 5% a heal cast, Renew included (EV-0144); the Virtuous 4-piece is the same kind of
proc under the name Sudden Insight; Tier 1 Vestments of Conviction and Raiments of Conviction as in section 2.6;
Necropile 3-piece 13.9% (Shadow); Violet Sorcerer's 4-piece 1.0 a minute; the PvP "Premier" sets exist with a Psychic
Scream duration bonus at 3 or 4 pieces.

---

## 8. The README, line by line

| README line (section) | Verdict | Note |
|---|---|---|
| "Elixirs: one per kind counts, and the kinds are separate: healing, mana regeneration, Intellect, Spirit, armor, max health, spell damage, each school's damage, the 2% crit" (1) | **Refined.** The measured rule is per stat, not per kind: the strongest amount of each stat counts, across elixirs **and scrolls**; the 2% crit is one group of five that includes Mongoose and Grizzly | EV-0185, R-0054 |
| "An elixir adds nothing to a stat a class buff gives ... Its second effect (the 2% crit of Owl, Whale, Sages) still counts" (1) | **Confirmed** (sheet readings). Add: casting Arcane Intellect removes the Intellect elixir's buff | EV-0185, EV-0329 |
| "Elixir of Fortitude raises max health, not Stamina, so Power Word: Fortitude should not cancel it; untested" (1) | **Supported, still untested.** The sim groups it as "Health" on an increase-health aura and only Stamina is overwritten; the one Fortitude reading in the notes is on Elixir of Brute Force's Stamina | `docs/consumables.md`; EV-0185 |
| "Elixir of Greater Defense works beside Inner Fire" (1, OWN) | Consistent: no raid or class buff bids on armor in the sim | B-sim |
| "One Well Fed. The teas and smoothies ... replace a food buff" (1) | Consistent (the sim types Sage's Tea and Wicked Smoothie as food). Add: rums are a separate slot | db.json |
| "Food, alcohol and Blasted Lands buffs do stack with class buffs" (1, B) | **Refined:** one rum at a time; one Blasted Lands buff at a time; neither is an elixir | `docs/consumables.md` |
| "A weapon oil ... one oil on the main hand at a time" (1) | Not touched by the notes (the sim treats an oil as a temporary enchant, one per weapon) | - |
| "Potions share one 2-minute cooldown; Dark/Demonic Rune, Healthstone, Night Dragon's Breath and Whipper Root share another" (1) | **Confirmed in part:** potions category 4; both runes category 1153, 120 s. Healthstone, Night Dragon's Breath and Whipper Root not checked | db.json |
| "Low ranks ... full spell power for 17 levels after a rank is learned, then 5% less per level ... Flash Heal ranks from 44 and Greater Heal ranks from 46 are whole at 60" (1, C) | **Confirmed and upgraded to B-measured, with a refinement:** the rule runs on the rank's MaxLevel, floor 0.1, base amount kept. Flash Heal 5 and Greater Heal 2 are whole (1.059, 1.042); Greater Heal 1 is 0.85. Prayer of Healing 1 is 0.55 at 60, not the 0.35 "17 levels" gives; Holy Nova 1 is whole | EV-0243 |
| "World buffs fall off at a raid's door; they work in dungeons" (1) | Not tested in the notes. Add what the buff is: 15% cast speed, 300 health, 10 mp5 | EV-0302, 0245, 0114 |
| "Spell hit: miss 4% ... 5% ... 6% ... 17% on a boss" (1, B) | **Confirmed from logs** (4.8 to 5.1, 5.9 to 6.1, 16.8 to 17.0) | EV-0301 |
| "Meditation ... Spirit Tap ... 50% regeneration while casting" (1) | Add: the two cap at 100% in the sim | `mana.go` |
| "Vampiric Embrace: the party is healed for 10% of his Shadow damage, he for twice that" (2) | **Confirmed:** self heal 0.20 on every Shadow spell (to Nov 30). Add: no wand | EV-0242 |
| "Improved Mind Flay ... never cut a Mind Flay short" (2) | **Reinforced:** 14% of players' channels lose the last tick; a hit taken costs a quarter of the channel | EV-0255, EV-0240 |
| "Devouring Plague ... heals him" (2) | **Refined:** for the damage times a per-creature factor (0.73 to 1.0 seen), never a crit | EV-0251 |
| "Elixir of the Owl / Whale / Sages (250337 / 250348 / 250338) ... only the crit counts for him in a raid" (3) | **Confirmed.** Note the name: 250338 is "Elixir of Sages"; 13447 is "Elixir of the Sages" and has no crit. The sim's database gives the Whale +25 Spirit like Sages (the README has "Int or Spirit"): worth one tooltip | EV-0185; db.json |
| "Elixir of the Mongoose ... **test**: if it moves spell crit it is the Owl's crit for a quarter of the price" (3) | **Answered at B-sim / B-check:** same aura, all crit kinds, one group. His sheet is still the proof (check 1) | `docs/consumables.md`; EV-0185 |
| "Elixir of Intellect (250354); Elixir of the Sages (13447) ... not worth drinking beside the Greater" (3) | **Confirmed three ways** (section 4.2) | EV-0185, R-0054, db.json |
| "Scroll of Intellect IV ... guides disagree on whether a scroll counts beside an elixir or class buff: untested" (3) | **Answered:** not beside the class buff (cannot be used; B-check). Beside an elixir the sim's ruling says no, over one earlier reading that said yes | EV-0329, R-0054 |
| "Elixir of the Phalanx: +400 health and +500 armor (takes both kinds)" (3) | **Confirmed in the sim's terms:** it is in the Health group and its armor is the Armor stat. Beside Greater Defense only 500 armor counts | db.json |
| "Flask of Distilled Wisdom ... raid luxury" (3) | Add the four Natural flasks (zone bonus in Hyjal and the Barrow Deeps) as the alternative to price | `docs/consumables.md` |
| "Brilliant Mana Oil ... reportedly not craftable before Zul'Gurub" (3, B) | Supported: neither Brilliant oil is in the sim's shipped consumables | db.json |
| "Dark Rune; Demonic Rune" (3) | Add: they can crit on him for double (about 1.1 to 1.4% of uses) | EV-0324 |
| "Second Wind (54, BRD: 15 healing, use: 630 mana in 10 s, doubled in mountains)" (4) | **Refined:** 15-minute cooldown in the sim's row; "mountains" includes Hyjal Summit and Mount Hyjal | db.json; EV-0315 |
| "Guides say spell power adds nothing to wand damage" (4, B) | Not in the notes. Add: wands never heal through Vampiric Embrace; Mana Channeling Wand procs 4.15 a minute | EV-0242, EV-0136 |
| "Virtuous set ... 8 mp5 at 3, 5% chance of 200 mana at 4, +23 at 6" (4) | **Confirmed for the chance** on Devout (4.91% of Renews, 4.73% of Flash Heals); Renew applications count | EV-0144 |
| "Weapon Insight (chance on cast: +100% Spirit for 10 s ...)" (5) | **Refined:** 45 s cooldown, about 35 to 40% a landing when ready, uptime about 19% | EV-0229 |
| "Everything else on Method's enchant list is B and unchecked" (5) | Add: nobody wears glove Healing Power, bracer Spell Power (7655), off-hand Excellent Spirit or Superior Intellect in 3,055 players on Dec 9; 114 wear "Wisdom" on the off-hand | EV-0282 |
| "Stat priority for healing ... Spirit 2.0, Intellect 1.6, 1 mp5 5.7" (6) | Not contradicted. The Spirit number rests on EV-0253's formula (note 10 already checked). The Intellect weight should carry 0.0168% crit a point | EV-0253; sim |
| "Holy tricks: ... Prayer of Mending before the pull; no Renew before the tank has the pack ... wand between heals" (6) | **Reinforced:** add "no shield before the tank has the pack" (EV-0244) and "do not recast Prayer of Mending onto a second target" (EV-0242). Wanding does not hold regen (B-sim) | EV-0244, 0242, R-0036 |
| "Wands need half a second standing still (one guide)" (6) | Not in the notes | - |
| "Raids open: The Barrow Deeps (10), Hyjal Summit (20), Onyxia's Lair (40)" (6) | Consistent; boss names and three encounter data sets in section 6 | EV-0294, 0287, 0317 |
| "Protection potions by boss: Nature in Hyjal, Frost and Arcane in Barrow Deeps, Fire for Onyxia" (6, B) | **Partly supported:** Ancient of Decay deals Nature; Onyxia's breath is Fire and is resisted in full 21% of the time on tanks. **Umbrinoth's damage is Fire (Rain of Chaos, the tank preset wears 209 Fire and 163 Shadow resistance)**, which the README's "Frost and Arcane" does not cover; other Barrow bosses are not in the notes | EV-0287, 0294, 0317 |
| Correction 2, "Elixir of Fortitude ... is not cancelled by Fortitude as far as any source says" (7) | Stands (B-sim support) | - |
| Correction 6, "Arcane Elixir and Elixir of Shadow Power count together" (7) | **Confirmed** (two stats, two groups) | `docs/consumables.md` |
| Check 1 (Mongoose), check 2 (Fortitude elixir), check 3 (scroll beside elixir) (8) | 1 and 3 have an answer from another player's client; 2 has only the sim's grouping. All three are still worth his own look | - |

First-wave notes this pass corrects: **note 10, section 1c** ("His bags hold 11 Elixir of the Sages ... the Sages give
only their crit when a mage and his own Divine Spirit are up"): 13447 has no crit; the crit elixir is 250338. Notes 05
(first wave of Dec 25) list Dormant Heart of the Mountain as "stats UNKNOWN": now known at B-sim.

---

## 9. Open in-game checks

**The notes themselves call these open:**

1. Power Word: Shield's threat: the amount, the split, threat from an absorb, Divine Aegis (EV-0244 gives the test:
   shield an idle ally while a tank holds one mob, then two, and read the threat display).
2. Whether Power Infusion raises a shield (TODO in `sim/priest/power_word_shield.go`).
3. Desperate Prayer's low-rank share (EV-0243: "not measured").
4. Mind Blast, Mind Flay and Smite low ranks at 60 (EV-0246 did not fit them separately).
5. Why a low-level priest's Lesser Heal and Renew proc Insight less (EV-0229, "not explained").
6. Scroll of Intellect beside an Intellect elixir: one reading said it stacks, the ruling says it does not (R-0054).
7. What was read in game for Power Word: Fortitude against an elixir's Stamina (EV-0185: "not recorded").
8. The Natural flasks' real amounts (the sim's write-up and its database disagree).
9. Touch of Weakness and piercing ("unsettled", EV-0142); the leech heal's per-creature factor (EV-0251).
10. Rulings with "Evidence: pending": DoTs do not snapshot (R-0006), Inner Focus's cooldown (R-0015), holiday food
    stacking with Well Fed (R-0026), every DoT tick rolls its amount (R-0034), aura damage never pushes back (R-0063).
11. Raid-wide damage and every boss but Onyxia, Ancient of Decay and Umbrinoth.

**For his client (cheap, in order of value):**

1. Drink Elixir of the Mongoose and read spell crit: expected +2.00% (README check 1; now B-sim and B-check).
2. Hover Flask of Natural Aggression and Natural Swiftness on the auction house: Stamina, the bonus, the zones, and
   whether the crit is spell crit.
3. Ask an enchanting trainer or the auction house for "Formula: Dormant Heart of the Mountain": skill, materials,
   source.
4. Elixir of Fortitude under his own Fortitude: +200 max health? (README check 2).
5. With Elixir of Greater Intellect up, use Scroll of Intellect IV: does Intellect move? Then try Elixir of the Sages
   on top: does Spirit rise by 18, and does the Greater Intellect buff stay?
6. Kreeg's Stout Beatdown or Gizzard Gum under Divine Spirit: does Spirit rise by 25?
7. Second Wind in Hyjal (when he has it): is the mana doubled?
8. Read the Elixir of the Whale tooltip (Intellect, Spirit or Stamina?).

---

## 10. The ten facts most worth acting on

| # | Fact | Do | Value | Grade |
|---|---|---|---|---|
| 1 | Mongoose's 2% crit is the Owl's crit, spell crit included, and counts under every class buff | At 60 (and now, at 53: it is level 46) buy Mongoose at 30s for hard runs; never buy Owl, Sages (250338) or Whale for the crit | about +1% healing, 15 to 28 healing power's worth, for 30s an hour; saves about 90s an hour against the Owl | B-sim + B-check; one sheet look confirms |
| 2 | Elixir of the Sages 13447 and Elixir of Intellect 250354 add nothing beside Elixir of Greater Intellect (same Intellect stat; Spirit dies under Divine Spirit) | Sell the 11 Sages and 9 Elixir of Intellect; keep Greater Intellect only, and skip it too whenever a mage is in the group (the mage's buff removes it) | frees two bag slots; about 31s + 8s each at README prices | B-check + B-sim + T |
| 3 | Scroll of Intellect IV: unusable under Arcane Intellect, nothing beside a 25 Intellect elixir | Do not buy scrolls | saves 5s an hour and a slot | B-check / B-sim |
| 4 | Warchief's Blessing: 15% cast speed, 300 health, 10 mp5, and it works in dungeons | Pick it up before a dungeon run when one is fired in Orgrimmar | a 3.0 s cast becomes 2.61 s; free | B-measured |
| 5 | Insight: 45 s cooldown, about 19% uptime, about +9 healing and +11 mp5 at his Spirit now, more at 60 | Buy the formula (45 Favor) and put it on the weapon he keeps; cast full ranks | 5.1g once; beats no enchant by about a Lesser Mana Oil | B-measured |
| 6 | Dormant Heart of the Mountain: +40 healing for 15 s on 97.8% of Greater Heal casts, level 50, enchanter-made | Find the formula's skill and source; if reachable after Artisan, it is his best pre-raid healing trinket | +40 healing while Greater Heal is in the rotation | B-measured (proc), B-sim (stats); recipe unknown |
| 7 | Prayer of Mending: half of all chains waste charges; a recast deletes the old chain; shield and heals pull at the cast | Mending on the tank just before the pull lands, not on a second target while charges remain; no shield or Renew before the tank has the pack | free healing and fewer loose mobs | B-measured |
| 8 | Shadow: wand shots never heal through Vampiric Embrace; 14% of Mind Flays lose the last (strongest) tick; a hit taken cuts a quarter off the channel; Devouring Plague heals less than its damage on higher mobs | Shield before channeling, wait for the third tick, do not count on wand healing | a few percent of questing damage and less downtime | B-measured |
| 9 | Stamina is 15 health a point since Dec 1; Spell Piercing is worth nothing to a healer and needs 5 points at 53 (6 at 60) before it does anything in Shadow | Weigh Stamina half again higher than November guides do; ignore piercing on healing gear and below the threshold | better gear choices | B-measured |
| 10 | Raids: Umbrinoth's tank dies to Infernal Slash on a low bar (10,048 split, every 18 to 26 s, 1.5 s cast), overheal there is 17%; on Onyxia it is 56%; Umbrinoth's raid damage is Fire; Hyjal and the Barrow Deeps have their own flasks; Second Wind doubles in Hyjal | In the Barrow Deeps land a heal during each Slash cast and bring Fire protection; on Onyxia cancel tank heals and save mana; price the Natural flasks against Distilled Wisdom | fewer wipes; cheaper flask | B-measured; flasks B-sim |

## 11. What could not be verified here

- Nothing in the repository is a tooltip. The stacking readings (EV-0185, EV-0329) are another player's in-game looks
  without logs; the Mongoose point rests on the game files as the sim reads them.
- The Natural flasks' numbers, the Dormant Heart recipe, mana per Intellect, the Whale's stat, and whether Kreeg's and
  the Blasted Lands buffs survive Divine Spirit are B-sim or unknown.
- Vampiric Embrace's 0.20 and the Prayer of Mending numbers come from logs that end Nov 30, before the December priest
  tuning; the sim's code (Dec 24) still uses them.
- The repository's snapshot was taken into a scratch folder to search all 317 notes; the task named the GitHub tools,
  which were used for the listings and the two index files. Same commit, same text, read-only.
