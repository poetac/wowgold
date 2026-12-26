# talents: Forever priest talent trees and Edgarr's exact builds (agent `talents`, 2026-12-25)

Sources used (all local unless marked): simulator `wowsims/forever` at commit `f93a490` (Dec 25, 2026):
`ui/sim/talents/trees/priest.json` (layout, prerequisites, spell ids), `assets/database/tooltips.json` and
`tooltips_extra.json` (per-rank text, key `spells.<id>.x`), `sim/core/spelldata/spells_auto_gen.go` (rank curves, line
40477-40736; class masks), `sim/priest/talents_*.go`, `proto/priest.proto`, presets in `ui/specs/priest/`. Interface
code `Gethe/wow-ui-source` branch forever, build 1.60.1 (71619). His sync: `wowgold quests --json` (talents read
2026-12-25 22:42 UTC at level 53; raw `sync/acct-ccecbd46/WowGold.lua`). I also built the simulator's CLI in my scratch
folder (`/home/user/gaps/work/talents/bin/wowsimcli`, nothing written under `/home/user/sim`) and ran talent variants;
those numbers are **model output** and are labelled so. Web: 6 calls, all spent on the "zug zug" Holy build (section 6).

Scratch: `/home/user/gaps/work/talents/` (`trees.txt` = raw dump, `tree.py` = validator/encoder, `shadow_runs.py`,
`heal_runs*.py`, `runs/`).

---

## 1. The complete tree (reference). Grade: SOURCED-GAME for every row

A tier opens at 5 x (tier - 1) points in that tree (`ui/sim/talents/broken_talents.ts:12,34`; MEASURED too: his Holy
spec holds Prayer of Mending, tier 7, with 32 Holy points, and Meditation, tier 3, with exactly 10 points above it).
A prerequisite must be at max rank (`broken_talents.ts:35`). Trees are 7 tiers deep (31 points reach the last talent).
52 talents: Discipline 18 (51 points if all taken), Holy 17 (48), Shadow 17 (49). The Go constant
`TalentTreeSizes = {18, 17, 18}` (`sim/priest/priest.go:11`) is stale for Shadow.

"Generic" = the one line Wowhead's talent tooltip shows (the spell's own base points). **It is wrong for 13 talents**
(marked ⚠): never quote it.

### Discipline
| T | C | Talent (spell id) | Max | Per rank (tooltips.json `x`, curve in spells_auto_gen.go) | Needs | Generic line |
|---|---|---|---|---|---|---|
| 1 | 1 | Power in Light (1309969) | 5 | Smite and Penance +2/4/6/8/10% damage to targets with his Holy Fire or SW:Pain | | ⚠ says 15% |
| 1 | 2 | Wand Specialization (14524) | 2 | wand damage +13/25% | | 25% |
| 1 | 3 | Twin Disciplines (1225132) | 5 | damage and healing of instant spells +1/2/3/4/5%. Scope by class mask (line 32529-30): Renew, SW:Pain, Mind Flay, **Devouring Plague**, SW:Death, Holy Nova, Penance bolts, Prayer of Mending. Not Shield, Mind Blast, Flash Heal, Heal, Greater Heal, Prayer of Healing | | 5% |
| 2 | 1 | Silent Resolve (14523) | 3 | threat of his spells -10/20/30%; Stun, Fear, Silence on him 5/10/15% shorter | | ok |
| 2 | 2 | Holy Precision (1309957) | 3 | Holy spell hit +6/12/18% | | ok |
| 2 | 3 | Mental Strength (18551) | 5 | total Intellect +2/4/6/8/10% (curve line 40586; the Go comment "+3% per rank" is stale) | | ⚠ says 15% |
| 2 | 4 | Martyrdom (14531) | 2 | 50/100% chance of Focused Casting 6 s after a melee/ranged crit on him (no pushback, +20% interrupt resistance). Not modelled in the sim | | ⚠ says 0% |
| 3 | 1 | Mental Agility (14520) | 3 | mana cost of Smite, Holy Fire and instant spells -3/7/10% (named on Renew, Shield, SW:Pain, Devouring Plague, Prayer of Mending, Holy Nova, Vampiric Embrace, Silence, Power Infusion, Shadowform; not Mind Flay, SW:Death, Penance) | | 10% |
| 3 | 2 | Inner Focus (14751) | 1 | next spell costs 100% less and +25% crit (non-periodic). Instant, 3 min cooldown; the cooldown restarts when the buff is used or runs out (ruling R-0015, evidence pending) | | ok |
| 3 | 3 | Improved Power Word: Shield (14748) | 3 | absorb +7/14/20% | | 20% |
| 3 | 4 | Meditation (14521) | 3 | 17/33/50% of mana regeneration continues while casting | | 50% |
| 4 | 1 | Improved Inner Fire (14747) | 3 | Inner Fire armor +15/30/45%, charges +4/8/12 | | ok |
| 4 | 2 | Improved Mana Burn (14750) | 2 | Mana Burn cast -0.5/-1.0 s | | ok |
| 4 | 3 | Soul Warding (402000) | 1 | Shield cooldown -4 s (to none), Shield cost -60% | Imp. Shield 3/3 | ok |
| 5 | 2 | Penance (402174) | 1 | grants Penance: ranks at 30/40/50/60, 150/220/270/385 mana, 260/409/547/850 healing or 45/53/72/92 damage per bolt, 3 bolts (at once, 1 s, 2 s), each +19% of healing/spell power, 12 s cooldown, 40 yd friend / 36 yd enemy. Cost takes Improved Healing | | - |
| 5 | 3 | Renewed Hope (425280) | 5 | Flash Heal, Lesser Heal, Heal, Greater Heal, Penance: +2/4/6/8/10% crit on targets with Weakened Soul, and cut Weakened Soul by 1/2/3/4/5 s | Soul Warding | ok |
| 6 | 3 | Divine Aegis (431622) | 3 | non-periodic crit heals shield for 5/10/15% of the heal, 12 s, cap 20 x his level | | 15% |
| 7 | 2 | Power Infusion (10060) | 1 | +20% spell damage and healing for 15 s on the target and on him; 20% of base mana, 30 yd, 3 min cooldown | Penance | - |

### Holy
| T | C | Talent (spell id) | Max | Per rank | Needs | Generic line |
|---|---|---|---|---|---|---|
| 1 | 1 | Twilight Focus (14913) | 3 | 23/47/70% chance to lose no casting time when hit | | 70% |
| 1 | 2 | Improved Renew (14908) | 3 | Renew +5/10/15% | | ⚠ says 5% |
| 1 | 3 | Holy Specialization (14889) | 5 | Holy spell crit +1/2/3/4/5% | | ⚠ says 1% |
| 2 | 2 | Spell Warding (27900) | 5 | spell damage taken -2/4/6/8/10% | | 10% |
| 2 | 3 | Divine Fury (18530) | 5 | cast time of Smite, Holy Fire, Heal, Greater Heal -0.1/0.2/0.3/0.4/0.5 s (not Flash Heal, not Prayer of Healing) | | ok |
| 3 | 1 | Holy Nova (15237) | 1 | grants Holy Nova: ranks 1-6 cost 185/290/400/520/635/750 mana; instant; damage to enemies and heal to **party** within 10 yd, +10.7% of power; no threat | | - |
| 3 | 2 | Blessed Recovery (27811) | 3 | after a crit on him or a hit over 30% of his health: heals 8/17/25% of it over 6 s. Not modelled | | ⚠ says 8% |
| 3 | 4 | Inspiration (14892) | 3 | non-periodic crit heals: target armor +8/17/25% for 15 s | | ⚠ says 0% |
| 4 | 1 | Holy Reach (27789) | 2 | Smite/Holy Fire range and Prayer of Healing/Holy Nova radius +10/20%. Prayer of Healing's radius is already **40 yd** (tooltip 10961, 25316) | | ⚠ says 10% |
| 4 | 2 | Improved Healing (14912) | 3 | cost of Lesser Heal, Heal, Greater Heal, Penance, Prayer of Mending -5/10/15% (not Flash Heal, Renew, Prayer of Healing) | | 15% |
| 4 | 3 | Searing Light (14909) | 2 | Holy damage +2/5%; each Holy Fire tick 5/10% chance of a free Holy Nova | Divine Fury 5/5 | ⚠ says 10% damage |
| 4 | 4 | Holy Binding (1328569) | 1 | Flash Heal on someone else heals him for 50% as much, no threat | | ok |
| 5 | 1 | Litany of Light (1317006) | 2 | a heal cast after a different heal returns **5/10%** of its base cost (curve line 40732) | | ⚠ says 20% |
| 5 | 2 | Spirit of Redemption (20711) | 1 | 15 s of free heals after death | | ok |
| 5 | 3 | Spiritual Guidance (14901) | 5 | healing +5/10/15/20/25% of Spirit; spell damage +1/3/5/6/8% of Spirit | | ok |
| 6 | 3 | Spiritual Healing (14898) | 3 | healing +3/7/10% | | ⚠ says 2% |
| 7 | 2 | Prayer of Mending (401859) | 1 | grants Prayer of Mending: ranks at 40/50/60, 210/305/390 mana, 172/298/413 + 42.9% of healing, 10 s cooldown, jumps up to 5 times within 20 yd, 30 s per holder. Cost takes Improved Healing and Mental Agility | Spirit of Redemption | - |

### Shadow Magic
| T | C | Talent (spell id) | Max | Per rank | Needs | Generic line |
|---|---|---|---|---|---|---|
| 1 | 1 | Shadow Focus (15260) | 5 | Shadow hit +1/2/3/4/5% | | 5% |
| 1 | 2 | Blackout (15326) | 5 | Shadow damage spells 2/4/6/8/10% chance to stun 3 s. Not modelled | | 10% |
| 1 | 3 | Spirit Tap (15270) | 5 | 20/40/60/80/100% chance, after killing a non-trivial target or when an enemy under his Vampiric Embrace dies: Spirit +100% for 15 s and 50% of regeneration while casting | | ⚠ says 0% |
| 2 | 1 | Improved Mind Blast (15273) | 5 | Mind Blast cooldown (8 s) -0.5/1/1.5/2/2.5 s | | ok |
| 2 | 3 | Improved Shadow Word: Pain (15275) | 2 | duration (18 s) +3/6 s | | ok |
| 2 | 4 | Shadow Reach (17322) | 2 | range of offensive Shadow spells +10/20% (Mind Flay 20 to 24 yd, others 30 to 36 yd) | | ok |
| 3 | 2 | Improved Psychic Scream (15392) | 2 | Psychic Scream cooldown -2/4 s | Blackout 5/5 | ok |
| 3 | 3 | Mind Flay (15407) | 1 | grants Mind Flay: ranks 1-6 cost 45/70/100/135/165/205, 21/34/51/75/98/130 per tick + 16.7% of spell damage, 3 ticks in 3 s, 50% slow | | - |
| 3 | 4 | Improved Mind Flay (1225139) | 2 | each tick does **18/35%** more than the one before (curve line 40704). At 2/2: 1 : 1.35 : 1.8225 = +39.1% | Mind Flay | ⚠ says 20% |
| 4 | 1 | Dark Inspiration (1326159) | 5 | Mind Blast, or a fully channeled Mind Flay: +3/6/9/12/15% Spirit to him and his party for 10 s | | 15% |
| 4 | 2 | Vampiric Embrace (15286) | 1 | 30 s: party healed for 10% of his Shadow damage, he for double; 40 mana, 30 s cooldown | | - |
| 4 | 3 | Shadow Weaving (15257) | 3 | 33/67/100% chance per Shadow damage spell: +3% Shadow damage the target takes from him, 15 s, 5 stacks | | ok |
| 5 | 1 | Silence (15487) | 1 | silence 5 s, interrupt lock 3 s; 225 mana, 20 yd, 45 s cooldown | | - |
| 5 | 3 | Devouring Contagion (1309950) | 2 | Devouring Plague cost -25/50%; on the target's death it jumps to 2 enemies within 5/10 yd | | ok |
| 6 | 1 | Early Demise (1310076) | 2 | SW:Death +15/30% crit on targets at or below 20% health | | ok |
| 6 | 3 | Darkness (15259) | 5 | Shadow damage +2/4/6/8/10% | | ok |
| 7 | 2 | Shadowform (15473) | 1 | Shadow damage +10%, Shadow spell cost -50%, Shadow crit bonus +100%, physical damage taken -15%, no healing spells; 40% of base mana. No regeneration effect in the spell row | Vampiric Embrace | - |

---

## 2. Findings table

| # | Gap | Answer | Grade | Evidence | Old text and replacement |
|---|---|---|---|---|---|
| 1 | Talent points at 60 | **51. Not 53.** "You gain talent points every level starting at level 5 instead of starting at level 10, but you still may not have more than 51 total talent points." | SOURCED-GAME | `tooltips_extra.json` spells.1225474 (Talented); sim `ui/features/results/model/default_warnings.ts:9` (level - 9) | new line for `research/priest/README.md` section 6: "Talent points: 51 at most (Talented tooltip); he has 46 at 53 and reaches 51 at level 58, so levels 59 and 60 give no point." |
| 2 | What Talented 2 adds | +2 points now: he holds 46 points at level 53 (45 spent + 1 free in the Holy group; 46 spent in the Shadow group), where level - 9 = 44. So rank 2 starts points at level 8. He hits the cap at 58 instead of 60 | MEASURED (count) + SOURCED-GAME (cap) | `wowgold quests --json` `talents.specs[].spent/free`, `perks.1188.ranks.Talented = 2`, read 2026-12-25 22:42 UTC. The per-rank start level is not in the data (the tooltip is the 5/5 line): "level 8 at rank 2" is inferred from his count | `notes-2026-12-25-minmax/09-reputation-legacy.md:62` "worthless at 53" -> "gives him 2 points early (46 at 53, MEASURED); the cap stays 51, reached at 58" |
| 3 | Is Inner Focus reachable with 13 in Discipline? | Yes. Tier 3 needs 10 points; he has 13. His Shadow spec already holds it with 14 | SOURCED-GAME + MEASURED | `priest.json` Inner Focus rowIdx 2; his Shadow group ranks | PR 194 README:277 stands |
| 4 | Is Inner Focus the right use of the unspent Holy point? | Yes. It is worth one free top heal every 3 min: Greater Heal r3 at 53 costs 545 x 0.85 = 463 (12.9 mana per 5 s if used on cooldown), Prayer of Healing r3 770 (21 per 5 s), plus +25% crit on that cast. The alternative, Holy Specialization 2/5, is +1% crit = +0.5% direct healing. Sim run, 300 s mana-bound: +1.6% HPS for Inner Focus against +0.5% for the crit point | costs SOURCED-GAME; comparison = model (SOURCED-SIM run, inputs: sim pre-raid gear, level 60, raid buffs, my spam rotation) | tooltips 10964, 10960; `runs/h_his+IF.out.json`, `h_his+HS2.out.json` | - |
| 5 | Litany of Light | 5% at 1/2, 10% at 2/2. He has 2/2 = 10% | SOURCED-GAME | curve `1317006: {{5, 10}}` line 40732; tooltips.json x | `notes-2026-12-25-minmax/17-doublezug-tooltips.md:68,124,171` say 20% "T": replace with "10% at 2/2; Wowhead shows the unranked 20% line" |
| 6 | Improved Mind Flay | 18% at 1/2, 35% at 2/2. He has 2/2 | SOURCED-GAME | curve `1225139: {{18, 35}}` line 40704 | `17-doublezug-tooltips.md:69,140`, `02-talents.md` row "25% or 35%: open" -> "35% at 2/2 (game data)" |
| 7 | Mental Strength | 2% a rank, 10% at 5/5 | SOURCED-GAME | curve `18551` line 40586 | fine in notes; sim comment stale |
| 8 | Twin Disciplines scope | Covers Devouring Plague too (class mask word 3 bit 4 in the periodic effect), with Renew, SW:Pain, Mind Flay; and the direct effect covers SW:Death, Holy Nova. Not Shield, Mind Blast, Flash Heal, Greater Heal | SOURCED-GAME | `spells_auto_gen.go:32529-32530` against rows 19279, 10893, 17314, 1309635, 10946, 10899 | `16-sim-talents-consumables.md` 2.5 "It is not named on Devouring Plague" and 2.7 "Twin Disciplines does not apply to it" -> "Devouring Plague's tooltip is a flat number, but Twin's class mask includes it" |
| 9 | Twin Disciplines value in Shadow | +4.1% raid DPS for 5 points (1019.3 with, 979.0 with Power in Light instead) | model (SOURCED-SIM run, 20,000 iterations, Shadow preset gear, level 60) | `runs/his46.out.json`, `his-Twin5+PiL5.out.json` | `02-talents.md` "Twin Disciplines 5: +0.3%: filler" -> "+0.8% a point (simulator run)" |
| 10 | Meditation with Spirit Tap | They add, capped at 100% of Spirit regeneration while casting | SOURCED-SIM (code reading, no evidence note) | `sim/core/mana.go:197` `min(SpiritRegenRateCasting, 1)`; `talents_discipline.go` applyMeditation `+=` | `model/shadow_model.py:259` uses `max(...)`: see section 9 |
| 11 | Penance and Prayer of Mending in one build | Impossible: Penance needs 21 Discipline, Mending needs 31 Holy = 52 > 51 | SOURCED-GAME (tree arithmetic) | `tree.py` | - |
| 12 | Spell miss by level (Shadow Focus's worth) | 4% at equal level, 5% at +1, 6% at +2, 17% at +3 or more, no 1% floor in the code. So Shadow Focus 5/5 is all used against +1 mobs and bosses, 4/5 against equal level | SOURCED-SIM (code) | `sim/core/target.go:559-563` | `notes-2026-12-25/02-shadow-guides.md:219` "Shadow Focus vs Blackout: open" -> "Shadow Focus: 1% damage a rank up to the mob's miss chance; Blackout is 2% stun a rank, unmodelled" |
| 13 | Prayer of Healing radius / Holy Reach | Prayer of Healing reaches party members within 40 yd before Holy Reach. Holy Reach's radius half only matters for Holy Nova (10 to 12 yd) | SOURCED-GAME | tooltips 10961, 25316 | `01-holy-guides.md` builds table "Holy Reach 2 ... AoE radius": add "(Prayer of Healing is already 40 yd: weak)" |
| 14 | Simulator Holy preset | 16/35/0: Twin 5, Mental Strength 5, Mental Agility 2, Inner Focus 1, Meditation 3; Twilight Focus 3, Imp. Renew 3, Holy Spec 5, Divine Fury 5, Inspiration 3, Imp. Healing 3, Holy Binding 1, Litany 2, Spirit of Redemption 1, Spiritual Guidance 5, Spiritual Healing 3, Mending 1 | SOURCED-SIM | `ui/specs/priest/healer/presets.ts:41` | - |
| 15 | Simulator Disc preset | 31/20/0: Twin 5, Mental Strength 5, Mental Agility 3, Inner Focus 1, Imp. Shield 3, Meditation 3, Soul Warding 1, Penance 1, Renewed Hope 5, Divine Aegis 3, Power Infusion 1; Twilight Focus 3, Imp. Renew 3, Holy Spec 5, Divine Fury 2, Inspiration 3, Imp. Healing 3, Holy Binding 1 | SOURCED-SIM | `presets.ts:40` | - |
| 16 | Simulator Shadow preset | 14/3/34: Twin 5, Silent Resolve 3, Mental Strength 2, Inner Focus 1, Meditation 3; Twilight Focus 3; Shadow Focus 5, Imp. Mind Blast 4, Imp. SW:Pain 2, Shadow Reach 2, Mind Flay 1, Imp. Mind Flay 2, Dark Inspiration 5, Vampiric Embrace 1, Shadow Weaving 3, Silence 1, Devouring Contagion 2, Darkness 5, Shadowform 1 | SOURCED-SIM | `ui/specs/priest/dps/defaults.siml:3` | - |
| 17 | Simulator's own healer test | Holy 700.3 HPS, Disc **482.1** HPS (10-player raid healing, pre-raid gear, test rotations) | SOURCED-SIM | `sim/priest/healer/TestHealerPriest.results:58-70` | `16-sim-talents-consumables.md` 3.1 "Disc 283.9" -> "482.1 at commit f93a490" |
| 18 | 16/35/0 vs 17/34/0 vs 15/36/0 for his last 6 Holy points | Within 1.6% of each other in every run; which wins depends on how many instants he casts (see 4a) | model | `heal_runs.py`, `heal_runs3.py` output | README "16/35/0 ... or 17/34/0" stands; add "the difference is under 2%" |
| 19 | 31/20/0 Discipline vs 21/30/0 hybrid vs deep Holy | Mana-bound 300 s, no shields: Holy 461, hybrid 378, Disc 341 HPS. With Shield on cooldown on 9 targets: hybrid 516, Disc 521. 60 s burst with shields: 756 / 774. So Disc 31/20 and the hybrid are equal within 3%, and both are below Holy unless shields are the job | model (my rotations; the sim does not model overhealing, damage intake or PvP) | `heal_runs4.py` | `01-holy-guides.md:118` "Unknown whether 31/20 beats 21/30" -> "equal within 3% in the simulator (model); no log evidence" |
| 20 | Respec cost | Not in the data. The interface shows it is charged at a class trainer ("talent master") and the price arrives from the server | STILL UNKNOWN (amount); SOURCED-GAME (mechanism) | `Blizzard_StaticPopup_Game/GameDialogDefs.lua:96-99, 2394-2418` | check 1 below |
| 21 | Dual spec switching | Done from the talent pane's "Activate" button; it runs a cast bar (spells "Activate Primary Spec" 63645 / "Activate Secondary Spec" 63644, channeled). The second tab is locked until a second group is learned. Cast length, cooldown, combat or rest-area limits: not in the data | SOURCED-GAME (mechanism); STILL UNKNOWN (cast time, limits) | `Blizzard_PlayerSpells/Camelot/ClassTalents/Blizzard_ClassTalentsFrame.lua:123-125,167,321-326,366-371`; `tooltips_extra.json` 63644, 63645 | check 2 below |
| 22 | A free talent reset | The Legacy perk block holds **"Adaptability": 6 s cast, 4 hour cooldown, "Reset your spent class talent points."** and the data has a currency "Class Talent Reset Charges". Whether Adaptability is a live perk he can buy is not in the data | SOURCED-GAME (the spell exists); STILL UNKNOWN (live, cost in Legacy points) | `tooltips_extra.json` 1225509, 1305967, 1287171 | new row for `docs/FOREVER-SYSTEMS.md` and `09-reputation-legacy.md` perk table; check 3 below |
| 23 | DoubleZug's Holy build | Not found. His only readable priest page is the leveling guide (17/3/31 Shadow, stored copy dated Oct 7, 2026); it has no Holy build | STILL UNKNOWN | section 6 | - |

---

## 3. His two builds, point by point (MEASURED: `wowgold quests --json`, Dec 25 22:42 UTC)

### Holy 13/32/0, 1 unspent (string `00500500003-33105103030121531`)
| Talent | Rank | Verdict | Why (per-rank numbers from section 1) |
|---|---|---|---|
| Twin Disciplines | 5/5 | keep | +5% Renew, Mending, Holy Nova; the 5 points open tier 2. Removing it cost 4.8% HPS in the sim run |
| Mental Strength | 5/5 | keep | +10% Intellect; the 5 points open tier 3 for Meditation |
| Meditation | 3/3 | keep | 50% of Spirit regeneration while casting |
| Twilight Focus | 3/3 | fine | 70% pushback resistance. Does nothing when he is not being hit (most raid fights); right for dungeons and battlegrounds. The simulator's preset takes it too |
| Improved Renew | 3/3 | keep | Renew +15% |
| Holy Specialization | 1/5 | unfinished, not wrong | +1% crit a rank; 3 more ranks are planned below |
| Divine Fury | 5/5 | keep | Greater Heal 3.0 to 2.5 s |
| Holy Nova | 1/1 | the one soft point | An instant party heal (rank 5 at 52: 635 mana) with no threat. Useful when moving in dungeons and battlegrounds; in a raid it reaches only his own party within 10 yd. The simulator's preset has Holy Specialization 5/5 instead: a difference of +1% crit (about 0.5% healing). **Not worth a reset** |
| Inspiration | 3/3 | keep | +25% armor on the target after a crit heal |
| Improved Healing | 3/3 | keep | Heal, Greater Heal, Mending 15% cheaper |
| Holy Binding | 1/1 | keep | Flash Heal on others heals him for 50% |
| Litany of Light | 2/2 | keep | 10% of base cost back when he alternates heals. Removing it cost 3.9% HPS in the mana-bound run |
| Spirit of Redemption | 1/1 | required | prerequisite of Prayer of Mending |
| Spiritual Guidance | 5/5 | keep | healing +25% of Spirit |
| Spiritual Healing | 3/3 | keep | healing +10% |
| Prayer of Mending | 1/1 | keep | rank 2 at 53: 298 + 42.9% per heal, 5 jumps, 10 s cooldown |

**Nothing in it is a mistake.** The unspent point goes to **Inner Focus** (finding 3-4).

### Shadow 14/0/32 (string `00500500103--51502001231312051`)
| Talent | Rank | Verdict | Why |
|---|---|---|---|
| Twin Disciplines | 5/5 | keep: better than the notes said | covers Mind Flay, SW:Pain, Devouring Plague, SW:Death: +4.1% DPS in the sim |
| Mental Strength | 5/5 | keep | +10% Intellect; opens tier 3 |
| Inner Focus | 1/1 | fine | a free Mind Blast or Shield every 3 min (+0.3% raid DPS in the sim) |
| Meditation | 3/3 | keep | adds to Spirit Tap: full Spirit regeneration while casting for 15 s after each kill |
| Shadow Focus | 5/5 | keep | covers the 4-5% miss on equal and +1 level mobs; 1% short of +2 |
| **Blackout** | **1/5** | **the one weak point** | 2% chance of a 3 s stun per Shadow damage spell. Not needed for any gate (he has 25 points below tier 6 without it). Worth under 0.5%; **do not pay to move it** |
| Spirit Tap | 5/5 | keep | 100% chance |
| Improved SW:Pain | 2/2 | fine | +6 s (one third more Pain on anything that lives 24 s) |
| Mind Flay, Improved Mind Flay | 1, 2/2 | keep | 35% a tick, +39.1% Mind Flay |
| Dark Inspiration | 3/5 | fine | +9% Spirit for 10 s after Mind Blast or a full Mind Flay |
| Vampiric Embrace, Shadow Weaving 3, Silence, Devouring Contagion 2, Darkness 5, Shadowform | | keep | core |
Not taken, and correctly so for questing: Wand Specialization (he does not wand to finish any more), Improved Mind
Blast (in the sim only the first point pays, +0.9%, because 7.5 s fits Mind Blast + two Mind Flays), Early Demise
(SW:Death at 20% health already kills a normal mob without a crit).

---

## 4. The exact builds at 60 (51 points; he has all 51 from level 58)

Every build below passed `tree.py` (tier gates, prerequisites, maxima).

### (a) Deep Holy for raids: **16/35/0**, no reset needed. String `00500502103-33405103030121531`
- Discipline 16: Twin Disciplines 5, Mental Strength 5, Mental Agility 2, Inner Focus 1, Meditation 3.
- Holy 35: Twilight Focus 3, Improved Renew 3, Holy Specialization 4, Divine Fury 5, Holy Nova 1, Inspiration 3,
  Improved Healing 3, Holy Binding 1, Litany of Light 2, Spirit of Redemption 1, Spiritual Guidance 5, Spiritual
  Healing 3, Prayer of Mending 1.
- It is the simulator's Holy preset with one point different: he has Holy Nova, the preset has the fifth rank of Holy
  Specialization.

Order from where he is:
| When | Point | Reason from the numbers |
|---|---|---|
| now (unspent) | Inner Focus | free Greater Heal (463 mana after Improved Healing) or Prayer of Healing (770) every 3 min, +25% crit on it |
| 54 | Mental Agility 1/3 | Renew, Mending, Shield, Holy Nova 3% cheaper |
| 55 | Mental Agility 2/3 | 7% at two ranks: the second rank is the big step (4 points of percent). On a Mending + Renew + Shield round at 53 (305 + 305 + 355 base) that is 68 mana |
| 56-58 | Holy Specialization 2, 3, 4 | +1% crit each = +0.5% direct healing each, and more Inspiration |
| 59, 60 | no points | the cap is 51 |

The contested choice is Mental Agility against Holy Specialization for the last five points. Simulator runs (model;
level 60, simulator pre-raid gear, raid buffs, 4,000 iterations each):
| End build from his 13/32 | Renew kept on all 9 targets, 300 s | one Renew, 300 s | one Renew, 120 s |
|---|---|---|---|
| 15/36: Inner Focus, Holy Spec 5, Mental Agility 1 | 674.5 | 464.6 | 464.0 |
| **16/35: Inner Focus, Holy Spec 4, Mental Agility 2** | 689.2 | 460.7 | 462.4 |
| 17/34: Inner Focus, Holy Spec 3, Mental Agility 3 | 699.4 | 459.0 | 458.3 |
| simulator preset 16/35 (no Holy Nova, Holy Spec 5) | 692.3 | 462.9 | 464.4 |
| his 45 points today | 635.6 | 447.4 | 446.9 |
Mental Agility wins by up to 3.7% when most casts are instants and loses by 1.2% when most are Greater Heal and Flash
Heal. 16/35 is the middle. **The whole choice is worth under 2% either way: do not reset for it.**

The notes' builds, settled:
- "Method 16/35/0" (Silent Resolve 3, Mental Strength 4, Holy Reach 2, a flex point): the itemisation was assembled by
  our own notes from Method's prose, so it is SOURCED-WEB, one site, unchecked. It is valid in the tree. Its Holy
  Reach 2 buys little (finding 13). Silent Resolve's -30% threat cannot be measured here.
- "17/34/0 (most played)": no source ever itemised it. A valid 17/34 from his points is the third row above.
- "18/33/0" (Mobalytics, FF, Sep 17 2026, beta): image only, never itemised. Unchecked.

### (b) Penance hybrid for dungeons and battlegrounds: **21/30/0**. String `005005021330011-0350500303012053`
- Discipline 21: Twin Disciplines 5, Mental Strength 5, Mental Agility 2, Inner Focus 1, Improved Power Word: Shield
  3, Meditation 3, Soul Warding 1, Penance 1. (Penance's tier opens at exactly 20.)
- Holy 30: Holy Specialization 5, Improved Renew 3, Divine Fury 5, Inspiration 3, Improved Healing 3, Holy Binding 1,
  Litany of Light 2, Spiritual Guidance 5, Spiritual Healing 3.
- For battlegrounds swap Improved Renew 3 for Twilight Focus 3 (70% pushback resistance): string
  `005005021330011-3050500303012053`. Both valid.
- It cannot hold Prayer of Mending (finding 11), Renewed Hope, Divine Aegis or Power Infusion.
- Against the notes' version: Mental Agility 2 replaces Wand Specialization 2 (Shield costs 500 x (1 - 0.60 - 0.07) at
  60; a wand does nothing for a healer).
- This is a different spec from his Holy one: it needs a talent reset of one slot (price unknown, check 1), and with
  two slots it replaces either Holy or Shadow. There is no point order "from 53" for it without a reset.

The alternative for the same job is the simulator's Disc preset **31/20/0** (finding 15). In the model the two are
equal within 3% (finding 19). 31/20 adds Power Infusion, Divine Aegis and Renewed Hope and gives up Spiritual Guidance,
Spiritual Healing and Litany. **Which is better in battlegrounds is STILL UNKNOWN**: nothing local models PvP.

### (c) Deep Shadow with Discipline regeneration, for questing now: **17/0/34** at 58. String `00500503103--51502001251312051`
- Discipline 17: Twin Disciplines 5, Mental Strength 5, Mental Agility 3, Inner Focus 1, Meditation 3.
- Shadow 34: Shadow Focus 5, Blackout 1, Spirit Tap 5, Improved SW:Pain 2, Mind Flay 1, Improved Mind Flay 2, Dark
  Inspiration 5, Vampiric Embrace 1, Shadow Weaving 3, Silence 1, Devouring Contagion 2, Darkness 5, Shadowform 1.

| Level | Point | Reason |
|---|---|---|
| 54-56 | Mental Agility 1, 2, 3 | Shield (355, 425 from 54), SW:Pain, Devouring Plague and Vampiric Embrace 3/7/10% cheaper. On Shield + Pain that is about 55 mana a kill at 3/3 (6% of a 920-mana kill) |
| 57-58 | Dark Inspiration 4, 5 | +3% Spirit each for 10 s after Mind Blast or a full Mind Flay; also the party's Spirit in dungeons |
**Honest size:** the kill model (PR 194 `shadow_model.py`, rerun with his real talents) shows 0% rest time at his
measured pace, so these five points change kills per hour by about nothing; they pay only in dense camps and
dungeons. No remaining Shadow point is worth more than 1%.

Against the simulator's Shadow preset (14/3/34, a raid build): the preset has no Spirit Tap and no Blackout, and takes
Improved Mind Blast 4, Shadow Reach 2, Silent Resolve 3, Twilight Focus 3. On the simulator's raid boss his 46 points
do 1019.3 DPS against the preset's 1032.8 (-1.3%, model). For solo kills Spirit Tap is the engine, so his build is the
right one for questing and the preset is right only for raiding as Shadow.

---

## 5. Where the simulator's presets differ from his builds (summary)
- Holy: preset = his planned 16/35 with Holy Specialization 5 and no Holy Nova (1 point).
- Disc 31/20/0: he has nothing like it; it is the candidate for a PvP or shield slot.
- Shadow 14/3/34: a raid build; 8 points differ from his (above).
- The healer builds are named "Testing"; their rotations are test scripts (the Holy one still names "Binding Heal",
  which is not in the priest spellbook). Treat every HPS number here as a model.

## 6. The "zug zug" Holy build: STILL UNKNOWN
Six web calls (Dec 25):
1. Search "DoubleZug Holy Priest ... Mobalytics": no DoubleZug Holy page among the results.
2. `mobalytics.gg/wow-forever/holy-priest-build-guides`: site error, nothing read.
3. `icy-veins.com/wow-forever/holy-priest-healer-pve-spec-builds-talents` (Rainy, updated Dec 13 2026, stored copy
   Dec 25): no split and no talent list in the text; names Prayer of Mending, Improved Healing, Spiritual Healing,
   Meditation, Litany of Light. SOURCED-WEB, unchecked, and not DoubleZug.
4. Second search (DoubleZug / zug zug / 13/32 / 16/35 / 18/33): nothing new.
5. `mobalytics.gg/.../doublezug/classes/priest-leveling-guide-...` (stored copy, page dated Oct 7 2026, before
   launch): one build, Shadow **17/3/31**, with a point order; "No separate Holy build is given"; at 60 "go re-spec
   to whatever you want". SOURCED-WEB, unchecked. Its talents all exist in the game data, but his own Shadow build
   (14/0/32) does not follow it (he has no Wand Specialization, Twilight Focus or Improved Shield).
6. `mobalytics.gg/wow-forever/classes/holy-priest-guide`: author FF, Sep 17 2026 (beta), "18/33/0" as an image only.
It no longer matters for advice: his exact points are synced. In-game check is not needed.

## 7. Flagged lines, file by file

**`notes-2026-12-25-minmax/02-talents.md`**
- Tree tables "B, not T": now SOURCED-GAME; every max-rank value there matches the data. Per-rank steps it called
  "not known" (Meditation 17/33/50, Twilight Focus 23/47/70, Improved Inner Fire 15/30/45): section 1.
- "Improved Mind Flay 25% or 35%: open, disputed": 35% (finding 6).
- "Cooldowns of Inner Focus, Power Infusion, Silence; costs of Penance, Mending, Power Infusion; Penance's
  coefficient": 3 min, 3 min, 45 s; 385 (rank 4), 390 (rank 3), 20% of base mana; 19% a bolt. SOURCED-GAME.
- "Whether Meditation and Spirit Tap add": they add (finding 10, SOURCED-SIM code reading).
- "Whether Twin Disciplines counts Mind Flay or Shield": Mind Flay yes, Shield no (finding 8).
- Section 2 "Twin Disciplines +0.3%: filler": wrong, +0.8% a point (finding 9).
- Section 2 "Vampiric Embrace: he heals for 20%": right (10% doubled on him).
- Section 3a "target 17/0/34 Timesaver": unchecked web; replaced by 4(c). The "7 points still to come" table is moot:
  he has 5 to come and already holds Meditation 3/3, Inner Focus, Shadow Focus 5.
- Section 3b "13/31/0 growing into 17/34/0", "Holy Reach 2 at 59-60": replaced by 4(a); no points at 59-60.
- Section 3c "16/35/0", "21/30/0", "31/20/0", "17/34/0", "18/33/0": settled in 4(a), 4(b) and findings 14-19.
- Section 3c logs (922 vs 676 HPS): SOURCED-WEB, one site, still unchecked; the simulator's own test agrees in
  direction (700 vs 482).
- Section 4 respec ladder "1g / 5g / 10g toward 50g, weekly decay", "dual spec 50g", "swap free out of combat": all
  still web claims. Not in the data: STILL UNKNOWN (findings 20-21, checks 1-2).
- Section 4 "Dec 7 hotfix may have left unspent points": his one unspent Holy point is explained by the count (46 at
  53 with Talented 2); nothing suggests a refund.
- Section 7 questions 1-3 (his builds, unspent points): answered by the sync. Checks 1 (Mind Flay %), 2 (Meditation
  stacking), 3 (Weaving 3%), 4 (costs, cooldowns), 6 (Twin scope): answered from data. Check 5 (spec swap) stays.
- Section 8 items 4 and 5 ("reset Holy/Shadow if..."): neither condition is true; no reset.

**`16-sim-talents-consumables.md`** (grades B-sim): the tree tables are right and become SOURCED-GAME.
- 2.5 and 2.7: Twin Disciplines does apply to Devouring Plague (finding 8).
- 3.1: Disc test result 283.9 -> 482.1 at the current commit (finding 17).
- 3.3 "What he most likely has ... The addon cannot read talents": superseded by the sync. Both guessed states were
  wrong (he is 14/0/32 and 13/32/0).
- 3.3 Holy table "56-58 Twilight Focus or Silent Resolve; 59-60 Mental Agility or Holy Reach": replaced by 4(a).
- 3.4 PvP builds "unpublished, calc": still model-free guesses; 4(b) gives the two valid candidates and says the
  battleground question is STILL UNKNOWN.
- "Mongoose", scrolls, consumables: not my area.

**`17-doublezug-tooltips.md`**
- Line 68, 124, 171: "Litany of Light is 20% at 2/2 (T)": **wrong**. Wowhead's page shows the unranked line. 10%.
- Line 69, 140: "Improved Mind Flay: Wowhead still shows 20%; do not write 35% as fact": 35% is the 2/2 value.
- Line 78: "Whether a channel (Mind Flay) counts as instant is still unknown": it counts.
- Lines 51-57 "best guess for his Holy build 18/33/0 or 16/35/0": he is 13/32/0 at 53 (synced).
- A.1 DoubleZug tier list: unchanged, pre-launch, unchecked.

**`notes-2026-12-25/01-holy-guides.md`**
- Talent table (K1, M1 claims): every value now checked against data; all right except "Spiritual Guidance damage
  +1% a rank (5%)": it is 1/3/5/6/8%. "Penance 134 a bolt" is stale: 850 at rank 4, 547 at rank 3. "PoM heal 172" is
  rank 1; 298 at 50, 413 at 60. "Twin Disciplines ... PW:S?": no.
- Line 118 "Unknown whether 31/20 beats 21/30": finding 19 (model).
- Builds table: findings 14-19 and section 4.

**`notes-2026-12-25/02-shadow-guides.md`**
- Line 75 "Twilight Focus is Holy, Silent Resolve is Discipline (inferred)": correct.
- Line 105, 214 Dark Inspiration "sources differ": +3% Spirit a rank to him and his party for 10 s.
- Line 107 Early Demise "numbers unknown": +15/30% SW:Death crit at or below 20% health.
- Line 112 Shadowform "50% natural regen": no such effect in the spell row (four effects: damage +10%, physical taken
  -15%, Shadow cost -50%, crit bonus +100%). SOURCED-GAME `spells_auto_gen.go` id 15473.
- Line 219 Shadow Focus vs Blackout: finding 12.
- Section 4 "exact numbers of Improved Mind Flay, Dark Inspiration, Early Demise, Devouring Contagion, Darkness, Twin
  Disciplines, Blackout; Mind Flay's slow/range and Shadow Reach; Spirit Tap's numbers": all in section 1.
- Section 4 "a published per-level order for 40-60": DoubleZug's (section 6, web, unchecked) exists; not needed.

**README (main, `research/priest/README.md`)**
- Line 265 "Next talent points: Meditation to 3/3, Inner Focus, then Dark Inspiration or Mental Agility": stale; he has
  Meditation 3/3 and Inner Focus in Shadow. Replacement: "Shadow, 5 points left (54-58): Mental Agility 3, then Dark
  Inspiration to 5/5. Holy: the unspent point to Inner Focus, then Mental Agility 2, then Holy Specialization to 4/5."
- Line 278-279 "Builds: raid 16/35/0 (Method, simulator) or 17/34/0 ...; at 53 for dungeons 13/31/0 ...; PvP and the
  second slot: Discipline 31/20/0": replacement: "Builds: his Holy spec grows to 16/35/0 at 58 with no reset (the
  simulator's preset less one point); 51 points is the cap. A Penance slot would be 21/30/0 or 31/20/0 (equal within
  3% in the simulator; battlegrounds unmodelled)."

## 8. Wrong facts found
1. `17-doublezug-tooltips.md:68,124,171`: Litany of Light 20% at 2/2. Game data: 10%.
2. `16-sim-talents-consumables.md` 2.5 / 2.7: Twin Disciplines does not apply to Devouring Plague. Class mask: it does.
3. `02-talents.md` section 2: Twin Disciplines "+0.3% a point, filler" in Shadow. Simulator: +0.8% a point.
4. `09-reputation-legacy.md:62`: Talented "worthless at 53". He has 2 points from it now (MEASURED).
5. Any plan that spends a point at level 59 or 60 (`02-talents.md` 3a, 3b; `16-...md` 3.3): there are none; cap 51.
6. `model/shadow_model.py` (main and PR 194) defaults: `wand_spec=1.25` (he has no Wand Specialization), `twin=1.0`
   (he has 5/5), `meditation=0.0` (he has 3/3), Dark Inspiration as 15% (he has 3/5 = 9%), and line 259 takes the
   larger of Spirit Tap and Meditation where the simulator adds them.
7. `01-holy-guides.md`: Spiritual Guidance spell damage "1% a rank (5%)": 1/3/5/6/8%.
8. Simulator comments (not ours): Mental Strength "+3% per rank", `TalentTreeSizes` Shadow 18, tier comments in
   `talents_discipline.go`. The data wins.

## 9. Changes to advice
1. Spend the unspent Holy point on **Inner Focus** today: about 13-21 mana per 5 s when used on cooldown with a big
   heal. Costs SOURCED-GAME; size is arithmetic.
2. Holy 54-58: Mental Agility 2, then Holy Specialization to 4/5; ends 16/35/0 at **58**. Model; under 2% between
   the options.
3. Shadow 54-58: Mental Agility 3, then Dark Inspiration 5/5; ends 17/0/34. Worth about 6% of mana per kill and
   nothing in kills per hour at his pace (model).
4. **No talent reset is worth paying for in either spec.** The two soft points (Holy Nova, Blackout 1) are each
   worth under 0.5%.
5. Do not plan for points at 59 and 60. Talented 2 gives the cap two levels early (MEASURED + SOURCED-GAME).
6. Use Inner Focus before Prayer of Healing or a top Greater Heal, never before Renew or Mending: in the sim a free
   cheap instant made it worth 0 (model).
7. Do not take Holy Reach for Prayer of Healing: its radius is already 40 yd (SOURCED-GAME).
8. Look for the Legacy perk **Adaptability** (check 3): if it is live it is a talent reset every 4 hours for no gold,
   which would make a third build (Penance) free to try.

## 10. In-game checks only he can do
1. Talk to a priest trainer and click the talent reset option: read the price in the confirmation box, then Cancel.
   (Do it once in each spec: does the price differ?)
2. Open the talent pane (N), click the other spec's tab, click Activate out of combat in the open world: read the
   cast time on the cast bar, and note whether his mana drops and whether it works outside a city.
3. Open the Legacy pane, all three trees: is there a perk named "Adaptability" (reset class talents, 4 hour
   cooldown)? Read its point cost and tier.
4. Hover the Legacy perk Talented at rank 2: read the level it says points start at (expected 8).

## 11. TOOLTIPS WANTED
- spell 1225474 (Talented): the per-rank start level (ranks 1-5).
- spell 1225509 (Adaptability): confirm it is a Legacy perk, its tree and whether the page marks it live.
- spell 63644 / 63645 (Activate Secondary/Primary Spec): cast time.

## 12. Config and code corrections (describe only)
| File | Field | Old | New | Grade |
|---|---|---|---|---|
| `research/priest/notes-2026-12-25-minmax/model/shadow_model.py` (and PR 194's copy) | `ASSUME.wand_spec` | 1.25 | 1.0 | MEASURED (no Wand Specialization in either spec) |
| same | `ASSUME.twin` | 1.0 | 1.05 | MEASURED rank + SOURCED-GAME |
| same | `ASSUME.meditation` | 0.0 | 0.5 | MEASURED rank + SOURCED-GAME |
| same | line 256 `spi *= 1.15` | 15% | 1.09 (Dark Inspiration 3/5) | MEASURED rank + SOURCED-GAME |
| same | line 259 `max(0.5 if tap else 0.0, c["meditation"])` | larger of the two | `min(1.0, (0.5 if tap else 0.0) + c["meditation"])` | SOURCED-SIM (`mana.go:197`) |
| `model/heal_model.py` PR 194 line 179 | `TALENTS_HOLY.mental_agility` | 0.07 "ASSUMED" | 0.07, now the planned 2/3 | plan |
| same, line 175 | `TALENTS_HOLY.holy_spec` | 5.0 | 4.0 (his end build keeps Holy Nova) | plan |
| `research/priest/README.md` | lines 265, 278-279 | see section 7 | see section 7 | - |
| `docs/FOREVER-SYSTEMS.md` | Legacy row | "16 points a character; perks advised" | add "Talented 2 = 46 talent points at 53, cap 51 at 58; Adaptability (talent reset, 4 h cooldown) exists in the data, unchecked in game" | MEASURED / SOURCED-GAME |
With the five shadow model fixes the standard rotation moves from 84.8 to 85.5 kills an hour (model): the corrections
are right but small.
