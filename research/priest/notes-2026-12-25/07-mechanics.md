# 07: Core game mechanics of WoW: Forever (for min-maxing a priest)

Read Dec 25, 2026. Grades: **A** Blizzard post or game tooltip (Wowhead Forever tooltip), **B** Forever-specific
guide or database, **C** forum, comment, video, seller site. "checked" = seen on a primary source by me or by the
repo's patch watch; "unchecked" = a guide's number only.

**Limit of this pass:** the shared web-fetch budget ran out early and stayed nearly empty (about one page every
4 minutes). 27 pages were read; most were stored copies of Dec 23-25. Blizzard's own pages read directly: the
Priest/Warrior deep dive (news 24301514) and one forum thread. Hotfix texts come from the repo's patch watch (which
read Blizzard's posts on the day) plus guide copies. Pages I wanted and could not read are listed at the end.
Nothing below is filled from Classic memory; where a guide itself says "follows the Classic formula", that is noted.

---

## Confirmed facts

### 1. Mana regeneration
| Fact | Source, date | Grade | Status |
|---|---|---|---|
| **The five-second rule exists in Forever.** Spirit regeneration starts only after 5 s without spending mana on a spell. | Wowhead Holy priest stat guide (Spanklord, Dec 11, patch 1.60.1) https://www.wowhead.com/forever/guide/classes/priest/holy/stat-priority-pve-healer ; Wowhead Shadow guide (Jereico, Dec 8) https://www.wowhead.com/forever/guide/classes/priest/shadow/stat-priority-pve-dps ; Icy Veins as quoted by https://loreforeverwow.com/guides/wow-forever-five-second-rule (Oct 24) | B (three guides agree; no Blizzard line found) | unchecked against Blizzard; consistent with Meditation's own tooltip wording ("while casting") |
| **Meditation: 17% at rank 1, 50% at 3/3** of regeneration continues while casting (Classic 5/15%). Blizzard: "Meditation: Mana benefit from spirit increased substantially." | Blizzard deep dive Sep 30 https://news.blizzard.com/en-us/article/24301514 (wording); numbers: foreverchanges.pro/class/priest (build 1.60.1.71619), rankedboost, Wowhead guide | A for the change, B for 17/50 | checked (direction A; 50% in four B sources). Rank 2 value not seen. Tooltip spell 14777 failed to load. |
| Spirit Tap: +100% Spirit for 15 s after a kill that gives XP, and 50% regen while casting during it | rankedboost spirit page (updated Dec 12) https://rankedboost.com/world-of-warcraft/forever/stats/spirit/ ; foreverchanges | B | unchecked on tooltip |
| mp5 (items, Mageblood, oils) is never paused: 1 mp5 = 0.4 mana per 2 s tick, casting or not | Wowhead Holy guide; conquestcapped Holy stat page (Dec 23) https://conquestcapped.com/guides/wow-forever/wow-forever-holy-priest-stat-priority/ | B | unchecked |
| Divine Spirit is a trainer spell at 30 (+40 Spirit at rank 4) | Blizzard deep dive (baseline at 30); rankedboost (rank 4 value) | A / B | checked |
| Drinks restore 25% more mana since Dec 1; mana potions not named | Blizzard hotfix article 24315281 via repo `research/history/forever.md` | A | checked (patch watch) |
| Mobs that drop food/potions drop mana potions twice as often since Dec 17 | Blizzard forum 2403040/28 via `docs/notes/patch-2026-12-18.md` | A | checked |
| Mana Tide Totem gives 25% more mana since Dec 15 (Shaman) | Blizzard "Class Tuning Incoming - December 15" via Warcraft Tavern copy https://www.warcrafttavern.com/forever/news/healer-tuning-warrior-buffs-coming-to-wow-forever/ and repo patch-2026-12-15.md | A | checked |
| Camp buffs (e.g. Alchemy Mana Well) count as 0 while a similar non-camp buff is active (Blessing of Wisdom overrides Mana Well); Camp Chair does not stack with Leader of the Pack / Moonkin Aura | Dec 17 and Dec 18 hotfixes, via conquestcapped patch notes https://conquestcapped.com/guides/wow-forever/wow-forever-patch-notes/ and repo patch-2026-12-18.md | A (copy) | checked for Dec 17; Dec 18 line read from a copy only |
| "Raid buffs last an hour and totems reach the whole raid" | developer interview (Crix), Nov 6, in repo forever.md | C (interview recap) | unchecked in game |

### 2. Spell power and healing
| Fact | Source, date | Grade | Status |
|---|---|---|---|
| **Two stats still exist: Spell Healing and Spell Damage** (the character sheet names both). **Bonus healing on gear also gives one third as much spell damage; spell damage gear counts fully for healing.** Caster weapons carry damage and healing. | Blizzard Sep 13 panel recap as quoted by rankedboost https://rankedboost.com/world-of-warcraft/forever/stats/spell-power/ ; Method, Sep 15 https://www.method.gg/wow-classic/itemization-updates-in-world-of-warcraft-forever-expertise-spell-damage-more ; Wowhead Holy guide Dec 11 | A (via copies) + B | checked in two independent copies |
| **Spiritual Guidance (5/5): 25% of Spirit as healing, about 8% of Spirit as spell damage** ("the damage bonus is about one third of the healing bonus") | Blizzard deep dive Sep 30; Wowhead Holy guide; rankedboost | A | checked. **Corrects the brief** ("+25% of Spirit as healing AND damage") |
| Wands get no bonus from spell damage | Blizzard forum post Sep 24 as quoted by rankedboost | A (copy) | unchecked directly |
| Hit and crit are single stats shared by melee, ranged and spells | Blizzard Sep 13 recap (rankedboost, Method) | A (copy) | checked in two copies |
| Critical heals: 150%. Spell crits 150%, 200% for Shadow spells in Shadowform | Wowhead Holy and Shadow guides; wowcalc talent text ("100% higher Shadow crit damage bonus") | B | unchecked on tooltip |
| Renew from several priests can sit on one target | Blizzard deep dive Sep 30 | A | checked |
| Prayer of Healing heals the **target's** party and pets; 40 yd | Blizzard deep dive; foreverchanges | A | checked |
| Vampiric Embrace heals for 10% of Shadow damage (was 20%), the priest receives double from it; cannot crit | Nov 16 hotfix / Nov 2 notes, via wowcalc https://wowcalc.net/en/forever/wiki/changes/priest and Wowhead news 383704 | A (copies) | checked |
| Power Infusion: +20% spell damage and healing, 15 s; since Dec 15 always also on the priest, and Power Word: Shield benefits | Blizzard Dec 12/15 | A | checked (patch watch) |

Base values at build 1.60.1.71619 (foreverchanges.pro/class/priest, B, unchecked on tooltips; Classic value in brackets):
Flash Heal r7 774-910 (828-975), 1.5 s; Greater Heal r5 1853-2067 (1966-2194), 3 s; Heal r4 634-713 (734-827);
Renew r10 830 over 15 s (970); Prayer of Healing r1 179-191 (312-333); Power Word: Shield r10 928 (942), 4 s cooldown;
Prayer of Mending r1 172 per heal; Penance r1 260 healing or 45 damage per second-tick (before the Dec 14/15 doubling:
wowcalc gives 259/408/547/850 at once per rank 1-4 after it); Smite r8 167-186 (384-429); Holy Fire r8 184-232 (355-449),
3.5 s; Mind Blast r9 477-503 (508-537), 8 s cooldown; Mind Flay r1 63 over 3 s (75); Shadow Word: Pain r8 762 (852);
Devouring Plague r6 848 over 24 s (904), **24 s cooldown (was 3 min)**; Shadow Word: Death new, 18 s cooldown on this
page (Blizzard's Sep 30 text said 15 s), two damage figures on the page (294-311 and 444-472: do not use).
**Damage spells were cut far more than heals** (Smite and Holy Fire about half of Classic's base).

### 3. Low ranks (downranking)
| Fact | Source, date | Grade | Status |
|---|---|---|---|
| **Blizzard's wording (character sheet, Spell Healing):** "Spell ranks far below your current level benefit less from Spell Healing and trigger class abilities less often." Dev notes of Oct 1 say "vastly below". **Blizzard gives no numbers.** | foreverchanges.pro/downranking (quotes the sheet; build 1.60.1.71619 header, byline Oct 16) https://foreverchanges.pro/downranking ; rankedboost spell-power page | A (quoted by B) | checked in two copies; **look at the sheet in game** |
| Nov 2 notes: the lower proc chance was removed for most talents; ranks learned more than 12 levels below still proc Arcane Concentration, Frostbite, Fingers of Frost less. The spell-power penalty stayed. | Wowhead news 383704 (Nov 2) https://www.wowhead.com/news/wow-forever-official-development-notes-and-class-tuning-383704 | A (copy) | checked |
| Dec 11 + Dec 14: low ranks of **Power Word: Shield** were raised (ranks 1-6 +30%, r7 +20%, r8 +15%, r9 +7%; r10 unchanged; now 62/120/210/306/393/495/581/699/821/928) | Blizzard hotfix Dec 11; client 71427; wowcalc | A / B | checked |
| The cut itself is **not in the spell data**; only measured | conquestcapped Holy stat page, Dec 23 | B | - |

### 4. Hit, crit, resists
| Fact | Source, date | Grade | Status |
|---|---|---|---|
| Heals cannot miss; hit is worthless for healing | Wowhead Holy guide | B | - |
| **Spells miss a raid boss 17% of the time; cap 17% hit** (4% against an equal-level target) | Wowhead Shadow guide Dec 8; Method Oct 6 https://www.method.gg/wow-forever/how-does-hit-chance-work-in-wow-forever ; conquestcapped Dec 16 (from the character panel tooltip and Oct 15 client data) https://conquestcapped.com/guides/wow-forever/wow-forever-hit-cap/ | B (three agree) | unchecked on the in-game panel; see Contradictions (Warcraft Tavern 3%/16%) |
| Holy Precision (Discipline, 3 ranks): +6/12/18% hit with Holy spells: Smite/Holy Fire are capped on bosses by the talent alone | Blizzard deep dive ("up to 18%"); rankedboost, Method (3 x 6%) | A | checked |
| Shadow Focus now adds Shadow **hit** (not minus resist); also helps Mana Burn (Dec 1) | Blizzard deep dive; wowcalc | A | amount: see Contradictions |
| Priest: 59.2 Intellect = 1% spell crit; 15 mana per Intellect | Wowhead Holy and Shadow guides; conquestcapped ("about 59"; says it follows Classic, untested) | B | unchecked |
| Stamina: 15 health a point above 20 (Dec 1) | Blizzard Dec 1 hotfix | A | checked |
| Shadow resists: Mind Flay, Shadow Word: Death, Touch of Weakness are all-or-nothing; Mind Blast and Devouring Plague take partial resists (10/20/30% off); Shadow Word: Pain partial at a tenth of that rate. A new stat, **Spell Pierce**: 6 more Pierce than the target's resistance at 60 starts giving +10/20/30% bonus hits (not on DoTs). No Holy resistance. | Wowhead Shadow guide Dec 8; Warcraft Tavern stats guide https://www.warcrafttavern.com/forever/guides/stats/ | B (two agree on the 10/20/30%) | unchecked |

### 5. Raids, world buffs
| Fact | Source, date | Grade | Status |
|---|---|---|---|
| Open since Dec 9: **The Barrow Deeps (10), Hyjal Summit (20), Onyxia's Lair (40)**. No Molten Core. One-week lockout on all three, reset Tuesdays 15:00 UTC (Americas). No difficulty modes mentioned anywhere I read. | Blizzard "Raids Go Live December 9" (Dec 3) in repo forever.md; Icy Veins roadmap (Nov 4) https://www.icy-veins.com/wow-forever/roadmap | A | checked (repo) |
| Next: Hardcore "winter" (no date); **Spring 2027** two raids (10 and 20), two dungeons, legendary questline; **Summer 2027** a revamped classic raid, a new raid, profession and Legacy updates | Icy Veins roadmap from Blizzard's roadmap image | A (copy) | checked |
| **World buffs do nothing in raids.** Nov 23 hotfix: they persist through zone changes but "will still fall off when entering raid instances". They work in dungeons and outdoors. | Blizzard Nov 23 hotfix (repo forever.md, forum 2403040/15); Icy Veins Nov 9 https://www.icy-veins.com/wow-forever/news/world-buffs-just-got-benched-from-raids-in-wow-forever-ending-a-classic-headache/ ; leprestore Dec 17 https://leprestore.com/guides/world-of-warcraft-forever/wow-forever-world-buffs/ | A | checked |
| Dec 9: Warchief's Blessing, Might of Stormwind and Rallying Cry reach **all capital cities** (not Durotar/Barrens any more) | Blizzard Dec 9 hotfix via Warcraft Tavern https://www.warcrafttavern.com/forever/news/world-buffs-in-all-cities-wow-forever-hotfixes-for-december-9/ | A (copy) | checked |
| Dire Maul Tribute buffs end at death (Dec 3); Warchief's Blessing cancels on death (Nov 17); Darkmoon buffs and Fengus' spell power halved (Nov 23) | hotfixes via leprestore, conquestcapped | A (copies) | checked in two copies |
| Raid nerfs Dec 10, 11, 14, 15, 16 (health and damage of almost every encounter; Onyxia health -33%; Wild King -40%); raid gear "modestly improved" Dec 14 | repo patch notes Dec 14-18 | A | checked |

### 6. Inner Fire, threat, armor
| Fact | Source | Grade | Status |
|---|---|---|---|
| **Inner Fire rank 6 (spell 10952): 315 mana, +1395 armor, 10 min or 20 charges; each melee or ranged hit taken removes a charge. No spell power, no attack power.** Ranks: 12/20/30/40/50/60 = 315/495/720/945/1170/1395 armor. | Wowhead Forever tooltip https://nether.wowhead.com/forever/tooltip/spell/10952 (stored copy Nov 16); wow-forever.gg (Oct 8) https://wow-forever.gg/spotlight/inner-fire/ | A | checked (tooltip copy is of Nov 16: recheck in game) |
| Improved Inner Fire: +15% armor (Classic 10%) "and 4 charges" | foreverchanges.pro/class/priest | B | unchecked; wording unclear (4 more charges per rank or in all) |
| Fade's threat reduction doubled; Holy Binding's self-heal makes no threat | Blizzard deep dive; Nov 2 notes | A | checked |
| Inspiration: up to 25% armor on the target for 15 s after a crit direct heal (Renew does not trigger it) | Wowhead Holy guide; conquestcapped | B | unchecked |

### 7. Legacy system
| Fact | Source | Grade |
|---|---|---|
| 65 points on the account at launch; **each character may spend 16**. Earned once per account by: each class at level 25/45/60 (27); Alchemy, Blacksmithing, Enchanting, Engineering, Leatherworking, Tailoring at 150/225/300 (18); PvP (12); Adventure (2: Dungeon Set 2 chain, Explore Azeroth); Dungeons (3 tiers); Raids (3: clear Barrow Deeps, clear Hyjal, kill Onyxia). | warcraft.wiki.gg Legacy System (rev Nov 15) https://warcraft.wiki.gg/wiki/Legacy_System ; Icy Veins (Oct 8) https://www.icy-veins.com/wow-forever/legacy-system | B, two agree |
| **Gourmand (3): food buff lasts 33/66/100% longer.** | Icy Veins | B, unchecked in game |
| **Permanence (2, needs Gourmand 3/3 and 5 points in the tree): long party/raid class buffs last 50/100% longer, camp rest benefits too.** | Icy Veins | B |
| **Thrill of Adventure (5): each XP-giving kill restores 1-5% of max health and mana over 10 s; not in dungeons, raids, battlegrounds.** | Icy Veins | B |
| The Quick and the Dead (2): helpful spells cost nothing for 1/2 min after resurrection or until combat (it does cut Divine Spirit's cost: Nov 13 fix). Reagent Economy (1, needs Quick and the Dead 2/2 and 10 points): class spells need no vendor reagents (Sacred/Holy Candles). | Icy Veins; wowcalc hotfix list | B / A |
| Others: Well Rested (5: rested builds 4-20% faster, cap up as much), Talented (5: talent points from level 9-5), Bartering (2: vendor prices -5/10%), Working Overtime (5: skill-ups +4-20%), Master Chef (10-50% extra cooking result), Dedicated Study (+1 skill in the lowest profession, 23 h), Luremaster, Reinforce (5: death durability -8-40%), Diplomat (5: reputation +2-10%), Field Guide, Field Medicine, Frequent Flier, Performance Bonus (5/10/15% to double Merchant's Favor on a crate). | Icy Veins | B |
| No Legacy perk adds a combat stat in raids. | Icy Veins' list | B |

### 8. Reals and other gearing systems
| Fact | Source | Grade |
|---|---|---|
| **Tarnished Undermine Reals:** non-rare dungeon bosses, usually 55+, drop 1 (some 2-3, some 0), **once per boss per day**; also the weekly "In Demand" quest and the Undermine Satchel. **Cap 165 held.** Vendor Pix Xizzix, Booty Bay (28.4, 75.8). Shaper's Terrace bosses drop them since Dec 15. | Method (Celz, Dec 16) https://www.method.gg/wow-forever/tarnished-undermine-reals-in-wow-forever-how-to-farm-them-and-all-items ; Blizzard Dec 15 hotfix (repo) | B / A |
| Prices: belts 100 (Penitent's Cinch, priest; Magician's Cord, cloth casters), cloaks 75 (Drape of Recovery, Arcanoweave Cloak), rings 75 (Blessed Band of Light, Channeler's Ring), trinkets 125 (Serenity Field; **one Undermine trinket worn at a time**; two different Undermine rings allowed), relics 50. All need level 60. | Method; matches `config/gear.yaml` | B |
| Reals per full run: Scholomance 13, Shaper's Terrace 10, LBRS 10, Stratholme Live 8, Undead 7, Blackmaw Hold 7, UBRS 6, Sunken Temple 6, Dire Maul East 5 / West 5 / North 3; BRD unconfirmed. About 11 an hour at best. | Method (work in progress) | B, unchecked |
| Undermine Supply Crates (bought with Reals) give raiding herbs, Dark Rune, Death Lotus since Dec 11 | Blizzard Dec 11; Wowhead news 384201 (repo) | A |
| Merchant's Favor, Durotar Supply and Logistics, Waylaid Crates, Craftsman's Writs (one-time since Dec 8), Black Market: nothing new found in this pass; the repo's `research/history/forever.md` and `research/coach-2026-12-14/facts.md` hold the current picture. | - | - |

### 9. Undead and priest race spells
| Fact | Source | Grade | Status |
|---|---|---|---|
| **Cannibalize: 7% of total health AND 7% of total mana every 2 s for 10 s (35% of each), 2 min cooldown**, humanoid or undead corpse within 5 yd; works while immune to physical (Nov 2). | wowcalc races page ("from the game's own tooltips", build 1.60.1.71619) https://wowcalc.net/en/forever/wiki/races/undead ; rankedboost what's-new | B (tooltip copy), two agree | unchecked on Wowhead tooltip |
| **Will of the Forsaken: instantly removes Charm, Fear and Sleep; 2 min cooldown. No 5 s immunity any more.** | wowcalc | B | unchecked |
| **Touch of the Grave (new passive):** priest/mage/warlock 30% chance on spells and attacks to drain up to 4% of the target's health and restore 5% of your max health; 15 s internal cooldown (Nov 2, was 25 s). | wowcalc; Wowhead news 383704 | B / A | checked for the cooldown |
| Shadow Resistance racial is not in Forever; Underwater Breathing stays | wowcalc | B | - |
| **Dark Sacrifice (new, undead priest, quest at level 20 from Aelthalyste, War Quarter, Undercity): 10 min cooldown; over 15 s burns 1600 of your health for 1600 + 100% of your Spirit as mana.** Does not break crowd control (Nov 2). | wowcalc; conquestcapped priest quests (Dec 23) https://conquestcapped.com/guides/wow-forever/priest-class-quests/ ; Blizzard deep dive (new at 20) | A (exists) / B (numbers) | the 1600 is the build-71619 tooltip as wowcalc shows it; whether it scales with level or has ranks is not stated |
| Touch of Weakness (quest at 10): next melee hit on you deals 56 Shadow and cuts the attacker's attack power by 204 for 2 min (wowcalc's line is garbled); 10 min buff. Blizzard's Sep 30 text said "unchanged". | wowcalc; Blizzard deep dive | B | conflict, low value either way |
| **Devouring Plague and Fear Ward are baseline for every priest at level 20.** Fear Ward: 3 min cooldown (was 30 s), lasts 3 min (was 10). Devouring Plague: 24 s cooldown. Each race has two quest spells (10 and 20): Human Divine Grace, Feedback; Dwarf Desperate Prayer, Chastise; Gnome Confounding Flash, Contingency Plan; Night Elf Starshards, Elune's Grace; Troll Hex of Weakness, Shadowguard; Undead Touch of Weakness, Dark Sacrifice. | Blizzard deep dive; foreverchanges; conquestcapped | A / B | checked. foreverchanges says Desperate Prayer is no longer race-locked: conflicts with Blizzard's list, unresolved |
| **Shadow Word: Death (baseline at 32): since Nov 2 the priest takes 30% of max health if the target survives (was 10%); no backlash on a miss.** | Wowhead news 383704 | A (copy) | checked |

### 10. Priest hotfixes, launch to Dec 25 (dated)
| Date | Change | Source |
|---|---|---|
| Nov 2 (pre-launch) | Shield replaceable by equal/higher rank; SW:Death backlash 30%; Binding Heal became passive Holy Binding (50% of Flash Heal on others also heals you, no threat); Vampiric Embrace cannot crit; Cure/Abolish Disease keep Shadowform; proc penalty on low ranks mostly removed | Wowhead news 383704 (A copy) |
| Nov 9 | Fear Ward no longer drops Shadowform; Power Infusion stays on allies | wowcalc |
| Nov 10-11 | Holy Nova unlearned with the talent; Twilight Focus works in Shadowform | wowcalc |
| Nov 13 | The Quick and the Dead reduces Divine Spirit's cost | wowcalc |
| Nov 16-17 | Vampiric Embrace 10% (was 20%), double on the priest; world buffs cancel on death | wowcalc; leprestore |
| Nov 23 | Dark Inspiration gives the right Spirit; Chastise in Shadowform; Mind Vision no longer triggers effects; world buffs survive zoning, not raids | wowcalc; repo |
| Dec 1 | Soulstone works with Spirit of Redemption; Shadow Focus helps Mana Burn; Stamina 15 hp; drinks +25% mana; food/bandage/healing potions +25% | conquestcapped; repo (A) |
| Dec 4 / Dec 7 | Shadow Weaving 3% a stack (was 2%); Improved Mind Flay 18/25% per later tick (was 10/20%) | Blizzard "Class Tuning Incoming" (Dec 4) via TweakTown https://www.tweaktown.com/news/115110/ and wowcalc |
| Dec 8 | Healthstones, mana biscuits and similar +25% | repo (A) |
| Dec 11 | Low ranks of Power Word: Shield up; stat elixirs 1 hour; flask and potion herb costs cut | repo (A) |
| Dec 14 | Client 71427: Penance and Shield values; raid gear improved; Power Overwhelming stays in raids | wowcalc; repo |
| Dec 15 | Soul Warding: Shield costs 60% less (was 15%); Penance base healing +100%; Power Infusion also on the priest and on Shield | repo (A) |
| Dec 16-18 | Raid nerfs; herbs doubled, mana potion drops doubled; camp buff stacking rules. **No priest line.** | repo patch notes (A) |
| Dec 22 | Mage damage only (build 1.60.1.71619: "no priest buffs or nerfs"). **Blizzard expects more class changes in January.** | conquestcapped patch notes (latest date on the page Dec 22); foreverchanges |
| Announced | Dec 16: consumable cost "missed the mark", targeted changes to be discussed on the January podcast. Dec 18-19 letter: the recent pace of changes "will not be the norm going forward". **A PTR build 1.60.2 exists** (Wowhead's guides carry a separate PTR version); its contents were not read. | repo; Icy Veins Dec 19 https://www.icy-veins.com/wow-forever/news/a-letter-from-the-wow-forever-team-fewer-changes-will-be-the-norm/ ; Wowhead guide headers |

A copy's line "Dec 7: Priest and Hunter talents removed, with points refunded" (conquestcapped) is not in any other
source read: unconfirmed, treat as noise until a talent is seen missing.

---

## Guide claims, unchecked

| Claim | Source | Grade | Note |
|---|---|---|---|
| **Spirit regeneration, not casting: 13 + Spirit/4 mana per 2 s tick** (Wowhead Holy) or **12.5 + Spirit/4** (Wowhead Shadow). | Wowhead guides Dec 8/11 | B | conquestcapped says outright these "follow the Classic formulas" and are untested. rankedboost's calculator, which says it uses "a rate measured on live characters", shows 191 mana per 5 s at 256 Spirit: 12.5 + 64 = 76.5 per tick = 191.25 per 5 s, so **the one measurement fits 12.5 + Spirit/4**. |
| Per point of Spirit at 60 with 3/3 Meditation and 5/5 Spiritual Guidance: 0.25 healing, 0.08 damage, 0.31 mp5 while casting, 0.63 mp5 outside the five-second rule | conquestcapped Dec 23 | B | arithmetic on the formula above |
| Cancelled casts cost nothing and do not reset the five seconds; only a completed cast starts the clock; wands do not | conquestcapped; Icy Veins via loreforeverwow | B | Warcraft Tavern's mage guide says cast *start* triggers it: test |
| **Coefficient rule: cast time / 3.5**: Greater Heal and Heal 85.7%, Flash Heal 42.9%, Smite 71.4%, Holy Fire 75% + 5% a tick, Renew 20% a tick = 100% over 15 s, Prayer of Healing 28.6% per target, Prayer of Mending 42.9% per heal, **Power Word: Shield 10%**, Holy Nova 10.7%, Shadow Word: Pain 20% a tick = 120%, Devouring Plague 80%, Lesser Heal 71.4%; Penance not confirmed | conquestcapped ("from the game's spell data where it shows them"); rankedboost (SW:Pain 120%, Devouring Plague 80%, Fireball 100%); foreverchanges (SW:Pain 20% a tick, Lesser Heal 71.4%) | B | SW:Pain agrees in three sources. The Shield's 10% is odd (and the Dec 15 note says Shield "benefits from Power Infusion"): test. Mind Blast, Mind Flay, SW:Death, Flash Heal after talents: not found. |
| Forever dropped Classic's coefficient cut for spells learned under level 20 (Lesser Heal 71.4% vs 44.6%, Fireball r1 42.9% vs 12.3%, "87 low-rank effects have full share") and replaced it with the level-gap rule | rankedboost spell-power and downranking pages | B | inference from two tables |
| **Downranking curve (players' measurement, beta levels 18-30, DoubleZug videos Oct 3 and Nov 20): full bonus for 17 levels after a rank is learned, then -5% of the bonus per level, floor 10% at 35+ levels.** "Level 60 tooltips in November agree." Lesser Heal keeps 10% at 60; Heal (last rank at 34) keeps 55% at most. | foreverchanges.pro/downranking; games.gg (Nov 17) https://games.gg/world-of-warcraft/guides/wow-forever-downranking-how-to-downrank-spells-and-what-changed/ | C (video measurements relayed by B) | games.gg says nothing remains after 37 levels; foreverchanges says a 10% floor. Not Blizzard's numbers. |
| Mental Strength 2% Intellect a point, 10% at 5/5 | conquestcapped | B | matches the brief |
| World buff values in December: Rallying Cry +10% crit, +140 AP, +80 spell damage/healing, 2 h; Warchief's Blessing +300 health, +15% attack and casting speed, 10 mp5, 1 h; Fengus' +200 AP, +115 spell; Songflower +5% crit, +15 stats; Sayge +10% to one stat, 2 h | leprestore Dec 17 (says "check tooltips") | C | Icy Veins Nov 9 said Fengus' 230 spell damage before the Nov 23 halving: consistent |
| Raid-boss armor cap 75% at about 17,265 armor; resistance cap 75% at 315 | Warcraft Tavern stats guide (undated) | B | page says Forever "utilizes the same stats that exist in WoW Classic"; likely carried over |
| Level-60 medians from Blizzard's API (Dec 22-23): Holy priest Spirit 272, healing 553; Discipline Spirit 254, healing 423; Shadow Spirit 198, spell power 214, **hit 1%** | rankedboost | B | useful yardstick for "average geared 60" |

### Low ranks at level 60 under the community curve (my arithmetic; C until a tooltip is compared)
Share of the spell-power bonus kept = 1 - 0.05 x (60 - 17 - level the rank is learned), full at a gap of 17 or
less, floor 10%.

| Rank learned at | 43+ | 42 | 40 | 38 | 36 | 34 | 32 | 30 | 28 | 26 | 24 and below |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Bonus kept at 60 | 100% | 95% | 85% | 75% | 65% | 55% | 45% | 35% | 25% | 15% | 10% |

With the learn levels the repo holds (`priest-talents.md`): Greater Heal ranks at 46/52/58/60 and Flash Heal ranks
at 44/50/56 keep everything; Greater Heal rank 1 (40) keeps 85%; Heal rank 4 (34) keeps 55%. Learn levels of Renew,
Prayer of Healing and Shield ranks in Forever were not read this pass (the wiki page did not load): read them off the
trainer and apply the table.

---

## Contradictions

| Topic | Version 1 | Version 2 | Better supported |
|---|---|---|---|
| Spell miss, same level / raid boss | 4% / 17% (Method Oct 6; conquestcapped Dec 16 from the panel tooltip; Wowhead Shadow guide Dec 8: 17%) | 3% / 16% (Warcraft Tavern stats guide, undated) | **4% / 17%** |
| Does 1% always miss? | conquestcapped: the panel's wording "suggests" the old 1% floor is gone | Method, Warcraft Tavern: unknown, untested | **Unknown** |
| Shadow Focus | 5% Shadow hit in all (wowcalc: "improves Shadow hit chance by 5%"; Wowhead: "the remaining 12% must come from gear") | 5 ranks of 5% each (rankedboost's table) | **5% in all** (two sources; rankedboost's own level-60 Shadow median hit of 1% says nothing either way) |
| Spirit formula constant | 13 (Wowhead Holy) | 12.5 (Wowhead Shadow; fits rankedboost's measured 191 at 256 Spirit) | **12.5**, weakly |
| Five-second rule trigger | completed cast (Icy Veins, conquestcapped) | cast start (Warcraft Tavern mage guide) | completed cast, weakly |
| Shadow Word: Death cooldown | 15 s (Blizzard Sep 30) | 18 s (foreverchanges, build 71619) | newer data: **18 s**, check tooltip |
| Improved Mind Flay | 18/25% (Blizzard, Dec 4) | 18/35% (wowcalc's Dec 5 client entry; one talent line says 35%) | Blizzard's 18/25% |
| Desperate Prayer | Dwarf quest spell (Blizzard Sep 30; conquestcapped Dec 23) | "not restricted" (foreverchanges) | Blizzard |
| Touch of Weakness | "unchanged" (Blizzard Sep 30) | 56 damage and -204 attack power (wowcalc tooltip copy) | tooltip copy is newer |
| Inner Fire learn level | 12 (rank table) | 30 (same page's Q&A) | 12 |
| Downranking floor | 10% (foreverchanges, Nov 20 video) | 0 after 37 levels (games.gg, Nov 17) | 10%, newer |
| Meditation in foreverchanges | "17%" shown as the rank-3 value in one place | 50% elsewhere and in four other sources | 50% at 3/3 |

Against "What we already hold":
- "Spiritual Guidance +25% of Spirit as healing AND damage": **wrong for damage: about 8%** (A).
- "Devouring Plague baseline": yes, and its cooldown is 24 s, so it is a rotation spell, not a 3-minute one.
- "Shadow Word: Death at 32": yes; the backlash is **30% of max health** when the target lives.
- Everything else in the brief's list stands or was not touched by this pass.

---

## Unknown in Forever

- **Debuff limit on bosses and buff cap on players.** No Blizzard statement found. The only article (wowsod.pro, Sep 17,
  https://wowsod.pro/articles/wow-forever-debuff-limit) says Blizzard had not said. Nothing later was found.
- **Spell batching** and **spell pushback** numbers. Players complain about pushback on the forum (thread 2447328,
  Dec 11); no Blizzard reply and no figures. Whether Forever has a pushback-resist talent for priests beyond what the
  talent calculator shows was not checked.
- **Healing threat** (threat per point healed, any healer modifier). Only Fade doubled and Holy Binding threat-free.
- **Spirit formula from Blizzard**, Meditation rank 2, whether drinking or potions interact with the five-second rule.
- **Innervate** in Forever (no line read; the Druid deep dive was not fetched).
- **Chronoboon Displacer**: no Forever source mentions it. With world buffs off in raids it would have no raid use.
- Songflower, Zul'Gurub heart, Nefarian head: Songflower exists (C); ZG and Nefarian buffs are not listed anywhere
  (those raids are not open).
- Raid difficulty modes: none mentioned.
- Coefficients of Mind Blast, Mind Flay, Shadow Word: Death, Penance; the miss chance against +1 and +2 level mobs.
- What PTR 1.60.2 changes, and the January class changes.
- Dark Sacrifice: whether the 1600 scales with level.
- Hotfixes after Dec 22: the hotfix thread's later posts were not read; a copy dated Dec 22 shows nothing for priests.

---

## Tricks and min-max details

1. **Cannibalize is a mana tool.** 35% of max mana (and health) in 10 s every 2 minutes on any humanoid or undead
   corpse. While questing as Shadow on humanoids or undead (Plaguelands, Blackrock orcs, Scholomance/Stratholme) it
   replaces a drink every other pull.
2. **Dark Sacrifice** every 10 minutes: 1600 + his Spirit as mana for 1600 health. Use at high
   health after a Renew or shield, at the start of a rest window in a dungeon; in raids once or twice a fight.
3. **Thrill of Adventure** (Legacy, Adventure tree, 5 points): up to 5% health and mana per kill outdoors. The best
   leveling perk for a caster if he has points unspent. **Gourmand 3/3** doubles Well Fed (a 30-minute food lasts an
   hour: halves raid food cost); **Permanence** after it doubles Fortitude/Spirit/Shadow Protection duration.
   **Reagent Economy** ends candle costs. He has earned at least: priest 25 and 45 (2), Enchanting 150 and 225 (2),
   Tailoring 150 and 225 (2), plus whatever the mage and other professions give: check the Legacy pane.
4. **Healing gear is leveling gear now.** +healing gives a third as spell damage; spell damage gives full healing. For
   two specs on one bag of consumables, a "spell damage and healing" item (Wizard Oil +24 both) serves both; a pure
   +healing food (Sage's Tea +44) gives Shadow about +15.
5. **Spirit is worth more than in the brief for healing and less for damage**: each Spirit = 0.25 healing but only
   0.08 damage; and with 50% Meditation about 0.31 mp5 in combat, 0.63 out. So 3.2 Spirit = 1 mp5 while casting, plus
   0.8 healing. Spirit beats mp5 point for point on most healer items once Meditation is 3/3.
6. **Holy Precision 3/3 removes hit from Smite/Holy Fire entirely** (18% against a 17% boss miss). Shadow needs about
   12% hit from gear after Shadow Focus: at 52 with no hit gear, expect a real miss rate on +2/+3 mobs; fight mobs at
   or below his level.
7. **Downrank inside the 17-level window.** At 60 every Flash Heal rank from 44 up and Greater Heal from 46 up keeps
   full bonus (community curve). Lesser Heal and Heal are dead ranks. Low Shield ranks were raised Dec 11/14 and Soul
   Warding makes Shield 60% cheaper: with a 10% coefficient (unchecked) a low-rank Shield loses almost nothing from
   the penalty.
8. **World buffs are for leveling and dungeons only.** Rallying Cry and Warchief's Blessing now land in every capital
   (Undercity included): +15% casting speed and 10 mp5 for an hour of questing if he is in a city when a head is
   turned in. Do not buy or plan any world buff for raids.
9. **Stat elixirs under class buffs add nothing** (brief) and camp buffs are zeroed by a similar class buff (Dec 18):
   do not count the Mana Well alongside Blessing of Wisdom-type buffs.
10. **Renew stacks across priests**, and Prayer of Healing follows the target's group: both change raid assignments.
11. **Shadow Word: Death** costs 30% of his health when it does not kill: only as a finisher.
12. Inner Fire has no spell power in Forever: it is armor only, 20 charges. Keep it up while questing; it is not a
    throughput buff.
13. Reals: cap 165, so spend before capping; one Undermine trinket only. Scholomance (13) and Shaper's Terrace (10)
    give the most per run.

---

## In-game tests for Andrew

1. Character sheet, hover **Spell Healing** and **Hit Chance**: copy the exact text (low-rank sentence; the miss
   chance by target level; whether a 1% floor is mentioned).
2. **Spirit regen:** out of combat, note Spirit, stop casting 10 s, read mana gained per 2 s tick (combat log or a
   mana-tick addon). Compare with 12.5 + Spirit/4 and 13 + Spirit/4. Repeat while chain-casting with his Meditation rank.
3. **Five-second rule trigger:** start a Heal and cancel it; see if ticks continue. Then finish one; count seconds to
   the first full tick.
4. **Low ranks:** with gear on, compare the tooltip of Heal rank 4, Greater Heal rank 1 and his top rank with and
   without his +healing gear (unequip the offhand): the difference per rank over the coefficient gives the share kept.
5. **Shield coefficient:** Shield tooltip with and without +healing gear (10% or more?).
6. Tooltips to screenshot: Meditation each rank, Spiritual Guidance, Improved Inner Fire, Shadow Focus, Shadow Word:
   Death (cooldown), Dark Sacrifice (does 1600 change with level?), Cannibalize, Will of the Forsaken.
7. **Legacy pane:** points earned, points spent, and whether Gourmand/Thrill of Adventure are taken.
8. Cast Cannibalize at low mana on a humanoid corpse: confirm mana returns.
9. On a dungeon boss with 5 players' debuffs, watch whether any debuff is pushed off (first hint about a debuff cap).

## Pages not read (budget)
Blizzard hotfix thread posts after Dec 18 (us.forums 2403040/29 and later); Blizzard beta development notes thread
2360696 (site error); warcraft.wiki.gg Priest abilities (Forever); Icy Veins Holy/Discipline guides; Druid and
Mage/Shaman deep dives (24302097); Wowhead tooltips for Meditation (14777, site error), Will of the Forsaken (7744),
Cannibalize, Dark Sacrifice; talentsforever.com/priest/changes; wowforevertierlist healer page; kami-labs builds.
