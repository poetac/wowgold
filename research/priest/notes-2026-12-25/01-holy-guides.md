# 01 — Holy / Discipline priest PvE endgame guides, WoW: Forever (read 2026-12-25)

**Read this first: coverage limit.** The session's shared web-fetch budget (100/hour across all agents) ran out after
22 page reads. **No Wowhead Forever tooltip was confirmed in this run** (every tooltip call was refused), so every
number below that is not marked "A (local)" is a guide claim, *unchecked*. "A (local)" = a Blizzard post already
checked by an earlier session and recorded in the repo (`docs/notes/patch-2026-12-15.md`, `patch-2026-12-16.md`,
`research/coach-2026-12-14/priest-talents.md`); I did not re-open those posts.

Pages read in full (as far as the fetcher returned them):
| # | Source | URL | Page date | Grade |
|---|---|---|---|---|
| M0 | Method overview (author Shive) | https://www.method.gg/wow-forever/class-guides/holy-priest | 16 Dec 2026, patch 1.60.1 | B |
| M1 | Method talents | …/holy-priest/talents | 16 Dec 2026 | B |
| M2 | Method rotation | …/holy-priest/rotation-and-playstyle | 16 Dec 2026 | B |
| M3 | Method races/professions | …/holy-priest/races-professions-and-other | 16 Dec 2026 | B |
| I0 | Icy Veins Holy overview | https://www.icy-veins.com/wow-forever/holy-priest-healer-pve-guide | 14 Dec 2026 | B |
| I1 | IV Holy talents | …/holy-priest-healer-pve-spec-builds-talents | 13 Dec 2026 | B |
| I2 | IV Holy rotation | …/holy-priest-healer-pve-rotation-cooldowns-abilities | 29 Nov 2026 (stale) | B- |
| I3 | IV Holy stats | …/holy-priest-healer-pve-stat-priority | 4 Nov 2026 (stale, "preliminary") | B- |
| I4 | IV Holy gear | …/holy-priest-healer-pve-gear-best-in-slot | 14 Dec 2026 | B |
| I5 | IV Holy consumables | …/holy-priest-healer-pve-consumables-consumables | 12 Dec 2026 | B |
| I6 | IV Disc overview | https://www.icy-veins.com/wow-forever/discipline-priest-healer-pve-guide | 14 Dec 2026 | B |
| I7 | IV Disc talents | …/discipline-priest-healer-pve-spec-builds-talents | 4 Nov 2026 (stale) | B- |
| I8 | IV Disc rotation | …/discipline-priest-healer-pve-rotation-cooldowns-abilities | 29 Nov 2026 (stale) | B- |
| T1 | Warcraft Tavern Holy (Cyradys) | https://www.warcrafttavern.com/forever/guides/holy-priest/ | build image "October 15 patch" (pre-launch, stale) | B- |
| T2 | Warcraft Tavern Disc | https://www.warcrafttavern.com/forever/guides/discipline-priest/ | same | B- |
| R1 | RankedBoost Holy build | https://rankedboost.com/world-of-warcraft/forever/build/priest/holy-healing/ | 19 Dec 2026, build 1.60.1.71309 | B (opaque method) |
| R2 | RankedBoost priest downranking | https://rankedboost.com/world-of-warcraft/forever/downranking/priest/ | 12 Dec 2026 | B (Classic-derived, see below) |
| W1 | wowtbc.gg Holy | https://wowtbc.gg/warcraftforever/class-guides/holy-priest/ | undated | C+ (template page, empty talent calc) |
| K1 | wowclassicforever.info talent calc | https://wowclassicforever.info/talent/priest/ | undated; **pre-Dec 15** (Soul Warding still 15%) | B |
| G1 | warcraft.wiki.gg ability list | https://warcraft.wiki.gg/wiki/Priest_abilities_(Forever) | — | B |

**Could NOT be read (budget or site error) — still to do:** Method `bis-gear-and-stats`, `enchants-and-consumables`,
`interface-addons-and-macros` (site client_error, then budget); Method Discipline guide
(https://www.method.gg/wow-forever/class-guides/discipline-priest); wow.gg (`/guides/wow-forever-holy-priest`,
`/guides/priest-holy-forever-overview`); timesaver.gg (`/guides/wow-forever/priest/holy`, `/rotation`); conquestcapped
(holy guide / talents / rotation / disc guide); mobalytics; lfcarry; kami-labs.fr; blazingboost disc; Wowhead Forever
guide; games.gg and epiccarry downranking articles; Blizzard hotfix posts (Dec 11, 15, 16); IV Disc stats/gear/
consumables; IV class overview; **all Wowhead tooltips**. No macros, no addon list, no published sim/spreadsheet and no
log-based data were obtained.

---

## 1. Confirmed facts (primary source, via earlier sessions' checks — not re-opened today)

| Fact | Source | Grade |
|---|---|---|
| Dec 15 tuning live: **Penance base healing +100%**; **Soul Warding** discount on Power Word: Shield **60% (was 15%)**; **Power Infusion** always also applies to the priest; **PW:S benefits from Power Infusion** | Kaivax, forum 2447984 (Dec 12); hotfix post 2403040/26 (Dec 15), per `docs/notes/patch-2026-12-16.md` | A (local) |
| Dec 11 hotfix: **PW:S ranks 1-6 absorb +30%, rank 7 +20%, rank 8 +15%, rank 9 +7%, rank 10 unchanged** | news.blizzard.com 24315281 per `docs/notes/patch-2026-12-15.md` | A (local) |
| Prayer of Healing heals the **target's** party | Blizzard deep dive Sep 30 (local) | A (local) |
| Prayer of Mending 10 s cd, 30 s duration, up to 5 jumps; Penance 2 s channel, 12 s cd | Blizzard (local `priest-talents.md`) | A (local) |
| Low ranks "far below your level" get less spell power | character-sheet tooltip / Oct 1 notes (local) | A (local); the curve is C |

Method's guide (16 Dec) is the only read guide that visibly incorporates the Dec 15 numbers (Soul Warding 60%,
Penance doubled). IV talents (13 Dec), IV rotation/stats (Nov), Tavern (Oct) and the K1 calculator are pre-tuning.

## 2. Guide claims — UNCHECKED (no tooltip confirmed)

### 2.1 Talent tree shape (G1 + K1, B; consistent with each other)
Disc: T1 Power in Light 5, Wand Spec 2, Twin Disciplines 5 · T2 Silent Resolve 3, Holy Precision 3, Mental Strength 5,
Martyrdom 2 · T3 Mental Agility 3, Inner Focus 1, Imp PW:S 3, Meditation 3 · T4 Imp Inner Fire 3, Imp Mana Burn 2,
Soul Warding 1 (req Imp PW:S) · T5 Penance 1, Renewed Hope 5 (req Soul Warding) · T6 Divine Aegis 3 · T7 Power
Infusion 1 (req Penance).
Holy: T1 Twilight Focus 3, Imp Renew 3, Holy Specialization 5 · T2 Spell Warding 5, Divine Fury 5 · T3 Holy Nova 1,
Blessed Recovery 3, Inspiration 3 · T4 Holy Reach 2, Improved Healing 3, Searing Light 2 (req Divine Fury), Holy
Binding 1 · T5 Litany of Light 2, Spirit of Redemption 1, Spiritual Guidance 5 · T6 Spiritual Healing 3 · T7 Prayer of
Mending 1 (req Spirit of Redemption).

Talent values (K1 gives rank 1; ×ranks is my extrapolation unless another guide states the max):
| Talent | Claim | Source |
|---|---|---|
| Meditation 3/3 | 17%/rank → **50%** regen while casting | K1; M2, T1 state 50% |
| Mental Strength 5/5 | +2% Int/rank → +10% | K1 |
| Twin Disciplines 5/5 | +1%/rank damage & healing of **instant** spells (Renew, PoM, PW:S?, Holy Nova) | K1; M1 "buffs PoM and Renew" |
| Silent Resolve 3/3 | −10% threat/rank; also shortens stun/fear/silence 5%/rank | K1 |
| Inner Focus | next spell free, +25% crit; **does not break the five-second rule** | K1; M2 |
| Mental Agility 3 | −3%/rank cost of Smite, Holy Fire and instants | K1 |
| Imp PW:S 3/3 | 7%/rank; M1 says **+20%** at 3/3 | K1; M1 |
| Soul Warding | removes PW:S's 4 s cooldown; cost −60% (A local; K1 still shows 15%) | M1 |
| Penance | L60 reference **134 heal per bolt** (K1, *pre-doubling* → ~268 after Dec 15, my arithmetic), instant first tick, 3 bolts over 2 s (count unchecked); trainer ranks 3-4 exist (local) | K1; M1 |
| Renewed Hope 5 | Flash/Lesser/Heal/Greater Heal/Penance gain crit on Weakened Soul targets and shorten Weakened Soul (numbers not given) | K1 |
| Divine Aegis 3 | non-periodic crit heals shield for **5%/rank** of the heal, cap 1200, 12 s. A Tavern commenter says Tavern's description is wrong | K1; T2 |
| Power Infusion | +20% spell damage and healing, 15 s; now also on the priest (A local). Cooldown/mana cost NOT found | K1; T2 |
| Improved Healing 3/3 | −5%/rank cost of "several heals", Penance (and PoM per local note); M1: −15% Penance cost | K1; M1 |
| Holy Specialization 5 | +1% Holy crit/rank | K1 |
| Divine Fury 5 | −0.1 s/rank on Smite, Holy Fire, Heal, Greater Heal | K1 |
| Inspiration 3 | non-periodic crit heals: +8% armor/rank (→ ~25%), 15 s | K1 |
| Holy Reach 2 | +10%/rank range of Smite/Holy Fire and **radius of Prayer of Healing and Holy Nova** | K1 |
| Searing Light 2 | +2% Holy dmg/rank, 5%/rank chance for a free Holy Nova | K1 |
| Holy Binding 1 | **passive**: Flash Heal on another heals you for 50% of it, no threat | K1, M2, T1 |
| Litany of Light 2/2 | casting a heal different from your previous heal refunds **10% of the new spell's base mana cost** | M2 (number), K1/I1/W1 (mechanic) |
| Spiritual Guidance 5 | **healing +5% of Spirit per rank (25%), damage +1% of Spirit per rank (5%)** — see Contradictions | K1 |
| Spiritual Healing 3 | +3% healing/rank (local note: "boosts all spells") | K1 |
| Prayer of Mending | L60 reference heal 172 (K1), 5 jumps, trainer ranks 2-3 | K1 |
| Twilight Focus 3 | 23%/rank pushback resistance (→70%) | K1 |
| Blessed Recovery 3 | heals 8%/rank of a big hit over 6 s | K1 |

### 2.2 Builds
| Build | Split | Points stated | Use | Source |
|---|---|---|---|---|
| **Deep Holy raid** | **16/35/0** | Disc: Meditation 3, Inner Focus 1, Twin Disciplines 5, Silent Resolve 3, Mental Strength 4 (=16; my assembly from M1's text). Holy 35: *not itemised* (includes Holy Reach 2, Litany 2/2, Spiritual Guidance 5, Spiritual Healing, PoM) | Raid progression + farm: max throughput, mana, AoE radius | M1 (16 Dec) |
| swaps | | heavy raid-wide AoE: 2 pts Mental Strength → Twilight Focus; no AoE-radius need: 1 pt Holy Reach → Mental Strength 5/5 | | M1 |
| **Penance / Soul Warding hybrid** | **21/30/0** | Disc 21 incl. Imp PW:S 3/3, Soul Warding 1, Penance 1 (+Meditation etc.); Holy 30 incl. Spiritual Guidance 5/5, Litany 2/2, Improved Healing 3/3. No PoM | **5-mans, the 10-man Barrow Deeps, movement-heavy fights** | M1 |
| Holy raid (older) | 17/34/0 | "Meditation, Mental Strength, Twin Disciplines…"; 21% share, top of a fragmented field | | R1 (19 Dec), Timesaver via local note |
| Holy (pre-launch) | 18/33/0 | image only; optional Mental Agility (Renew build), Holy Precision (offensive dispel) | | T1 |
| IV "Full Throttle Group Healer" | not itemised | core: PoM, Improved Healing, Spiritual Healing, Meditation; takes Imp PW:S + Soul Warding; **mana variant: move those into Mental Strength + Searing Light** | | I1 (13 Dec) |
| Deep Disc "Mitigation Machine" | 31/20/0 | Penance, Renewed Hope, Divine Aegis, Power Infusion, Inspiration | single target/mitigation; weak group healing | I7, T2 |

Why (M1): skip Imp PW:S/Soul Warding in raid "so tanks keep maximum aggro" (shield denies rage); skip Mental Agility
because raid mana goes to cast-time heals; Silent Resolve prevents healing aggro on add spawns.

### 2.3 Which two healing specs at 60 (the decision)
- **Raid (20-man Hyjal Summit, Onyxia): 16/35/0 deep Holy** — Method (post-tuning, B). IV: Holy is the raw-throughput
  healer; Disc "trends lower in throughput", "group healing is inefficient, its only group heal is Holy Nova" (I6, B).
- **Dungeons + 10-man Barrow Deeps + movement fights: 21/30/0 Penance hybrid** — Method (B).
- **Full 31/20 Disc** is nobody's raid recommendation in what I read (Tavern lists it without a raid verdict; local
  note: Skill Capped calls it a poor raid healer). After Dec 15 it gains self-Power-Infusion and PI-boosted cheap
  shields, but no read guide re-evaluated it. → **Unknown whether 31/20 beats 21/30 post-Dec-15; no logs seen.**
- So "Holy + Disc" in practice = **16/35/0 + 21/30/0**, not Holy + deep Disc. Both keep Meditation, Spiritual Guidance,
  Litany → **one gear set and one consumable kit serve both**.

### 2.4 Rotation / priorities (M2, 16 Dec, B unless noted)
Raid: (1) Prayer of Mending on the active tank on cooldown (10 s); (2) PW:S and Penance on cooldown if 21/30;
(3) Inner Focus + Prayer of Healing for burst group damage (free, +25% crit); (4) Flash Heal (Holy Binding heals you
too); (5) downranked Greater Heal / Heal alternated with Renew or PoM (keeps Litany refunds and Inspiration rolling);
(6) cancel-cast and manage the five-second rule.
Dungeon: PoM (every bounce stays in the party), Flash Heal/Holy Binding, Greater Heal on tank, proactive PW:S,
Penance on cooldown, dispel in quiet moments.
Other lists: W1: alternate casts (Litany) > Inner Focus with Greater Heal/PoH > Renew on steady damage > Inspiration on
tank > PoM > PoH > Flash > Greater Heal > Heal. I2/I8 (Nov, generic): PW:S to buy cast time, Lesser Heal, Heal,
Greater Heal timed just after a spike, Renew, Flash "emergencies only", PoH, Holy Nova only on a Searing Light proc.
T1: Renew → PW:S → Flash → Greater Heal (+Inner Focus) → Holy Nova/PoM.

### 2.5 Ranks and downranking
- Method (M2): **Greater Heal Rank 1** as the tank filler, **Heal Rank 2 or 4** for low-mana spot heals, PW:S ranks
  1-9 (rank 10 at 60). No penalty numbers given. → the Heal R2/R4 advice **conflicts with the Forever low-rank
  penalty** (see Contradictions) and reads like carried-over Classic habit.
- RankedBoost (R2, 12 Dec): rank table at level 60, 500 spell power, **no Forever penalty applied** (it states the only
  penalty it models is the Classic "learned below level 20" rule and that Forever "does not necessarily apply this").
  Coefficients (Classic-identical; unchecked for Forever): Renew 1.000 (whole HoT), Heal 0.857, Greater Heal 0.857,
  Flash Heal 0.429, Prayer of Healing 0.286, Lesser Heal 0.429/0.571/0.714.
  Mana costs: Greater Heal R1-R5 = 370/455/545/655/710 (levels 40/46/52/58/60); Flash Heal R1-R7 =
  125/155/185/215/265/315/380 (20/26/32/38/44/50/56); Heal R1-R4 = 155/205/255/305 (16/22/28/34); Renew R1-R10 =
  30/65/105/140/170/205/250/305/365/410 (8…56, 60); Prayer of Healing R1-R5 = 410/560/770/1030/1070 (30/40/50/60/60).
  Healing per mana at 500 SP: Greater Heal 3.4-3.5 all ranks; Flash 2.8-3.3; Renew R10 3.2; PoH 0.7-0.8 per target.
- Local (C): full bonus for ~17 levels after a rank's learn level, then ~5% less per level (measured only to level 30).
  If that holds at 60: Greater Heal R1 (40) loses ~15%, R2+ (46+) lose nothing; Flash Heal R5 (44)+ lose nothing;
  Heal R4 (34) loses ~45%, Heal R2 (22) ~100%; Renew R7 (44)+ fine. **Extrapolation — test in game.**

### 2.6 Mana regeneration
| Claim | Source | Note |
|---|---|---|
| Five-second rule exists; not spending mana for 5 s → 100% Spirit regen | M2, I3 | |
| Meditation: 50% of Spirit regen continues while casting | M2, T1, K1 | |
| Cancelled casts cost nothing and do not start the 5SR; interrupted casts likewise | M2, I0 | pre-cast Greater Heal on tank, cancel if not needed |
| Inner Focus'd spell does not break 5SR | M2 | |
| Mana per 2 s outside 5SR = 12.5 + Spirit/4 + mp5/2.5; inside with Meditation = (12.5 + Spirit/4)×0.5 + mp5/2.5 | I3 (4 Nov, "preliminary") | this is the Classic priest formula; **not verified for Forever** |
| 1 Int = 15 mana; 59.2 Int = 1% spell crit; crit heal = +50% | I3 | Classic values; unverified |
| Litany of Light 2/2 = 10% of base cost back when the heal differs from the previous one | M2 | |
| mp5 works at all times | I3 | |
Derived (my arithmetic on I3's formula, unchecked): while casting, 1 Spirit = 0.156 mp5 + 0.25 healing (Spiritual
Guidance); 1 mp5 = 6.4 Spirit for in-combat regen. Out of 5SR 1 Spirit = 0.31 mp5.

### 2.7 Stat priority (all four disagree — see Contradictions)
| Source | Order |
|---|---|
| Method (16 Dec) | Healing Power ≥ Spirit > mp5 > Intellect > Stamina > Spell Crit |
| Icy Veins (4 Nov) | Healing Power > mp5 > Spirit > Intellect > Crit |
| Warcraft Tavern (Oct) | Healing Power > Intellect > mp5 > Spirit > Crit |
| RankedBoost (19 Dec) weights | mp5 1.77, Haste 1.12, Spell Power 1.00, Int 0.90, Crit 0.70, Spirit 0.47 (method not shown) |
No caps listed anywhere. Crit: low value (overheal) but feeds Inspiration (and Divine Aegis for Disc) (I3).

### 2.8 Gear (IV, 14 Dec; ids from the page's links; none checked)
- **Affordable pre-raid list** (most useful for him): Devout Crown 16693 (Gandling); Hands of the Exalted Herald 12554
  (BRD Moira); Animated Chain Necklace 18723 (Ramstein); Wisdom of the Timbermaw 19047 (Tailoring); Mantle of the
  Scarlet Crusade 22405; Padre's Trousers 18386 (DM West); Drape of Recovery 272413 (Pix Xizzix, Reals); Ogreseer
  Tower Boots 13282; Robes of the Exalted 13346 (Baron); Blessed Band of Light 272407 (Pix Xizzix); Fordring's Seal
  16058 (quest In Dreams 5944); Second Wind 11819 (BRD Argelmach); Serenity Field 272439 (Pix Xizzix); Verek's Loyal
  Wraps 276884 (BRD Verek); Gift of the Elven Magi 13360; Penelope's Rose 15805; Bonecreeper Stylus 13938.
- **Full pre-raid**: T0.5 Virtuous set (Crown 226947, Mitts 226950, Skirt 226946, Sandals 226952, Robe 226945, Bracers
  226949); Jeweled Amulet of Cainwyn 1443; Penitent's Cinch 272394 (Pix Xizzix, Tarnished Undermine Real 226404);
  Mooncloth Shoulders 14139; Hide of the Wild 18510; Band of Mending 22334; Royal Seal of Eldre'Thalas 18469;
  Serenity Field 272439; Glowing Brightwood Staff 812; Wand of Eternal Light 22254.
- **Raid BiS**: Vestments of Conviction (Halo 280918 Onyxia, Handguards 280913, Pauldrons 280917, Robes 280912, Boots
  280914 **Tailoring**), Belt of Restorative Gales 278272, Lucid Slumber Leggings 278448, Shroud of Vitality 278317,
  Astraea's Promise 278498, Votive Ring 278519, Mindtap Talisman 18371, Serenity Field 272439, Shackles of Lost
  Sisters 278505, Gallowsbough 278664 (2H, Barrow Deeps), Sorrow's Reflection 278667 (wand).
- **Tailoring-made healer pieces** (he is Tailoring 231): Truefaith Vestments 14154 (**+73 healing, +16 Spirit**,
  "beats all Phase 1 raid chests for raw healing" — M3), Boots of Conviction 280914 and other T1 pieces from
  raid-disenchant mats at 300 (M3), Wisdom of the Timbermaw 19047, Mooncloth Shoulders 14139 / Circlet 14140 /
  Leggings 14137 / Boots 15802 / Gloves 18409, Belt of the Archmage 18405, Gilded Gloves 254095, Earthenweave Mantle
  254119 / Cuffs 254131 / Cord 254077, Swarmtender's Footpads 275609.
- **Enchanting-made**: Brilliant Wand 249385 (crafter-only), Dormant Heart of the Mountain 249473 (trinket), Torch of
  Light 279246 (M3).
- Set bonus: 5-piece Vestments of Conviction = Penance and PoM cooldowns −1 s (M1).
- Method cheat-sheet icons include 278551 (Matron's Call, Onyxia MH) and 19288 (Darkmoon Card: Blue Dragon).

### 2.9 Enchants (IV, 14 Dec; link ids, unchecked — relevant to his Enchanting)
2H: Mighty Healing Power 273622 · MH: Insight 273627 · OH: Excellent Spirit 273599 · Head/Legs: Arcanum of Focus 18330
(affordable legs: Lesser Arcanum of Voracity 11649) · **Neck: Healing Power 273632 (new slot)** · Cloak: Superior
Defense 273552 (raid: Greater Resistance 273551) · Chest: Greater Stats 273558 (cheap: Mystic Rugged Armor Kit 252487,
also gloves) · Bracer: Healing Power 273575 · Gloves: Minor Haste 273544 · Boots: Speed 289559 (cheap: Minor Speed
273530). Effect sizes not given on the page.

### 2.10 Consumables (IV 12 Dec, W1, M3; ids from links; effects not given)
Flask: Distilled Wisdom 13511 or Natural Swiftness 274276 · Elixirs: Greater Cleric's 250333, Greater Mageblood 250341,
Owl 250337, Sages 250338 (IV's flask section links 13447 for Sages — id conflict), Greater Intellect 9179, Whale
250348 · Food: Sage's Tea 249870 (healing), Wicked Smoothie 249876 (Spirit; IV's "recommended"), Prehistoric Pulled
Raptor 250075 (Int); W1 adds Bat Hachee, Soaring Pamplona · Oil: **Lesser Mana Oil 20747 is the only oil IV lists**; W1:
Wizard Oil or Lesser Mana Oil · Potions: Major Mana 13444, Major Mender's 250949 (shares the potion cooldown) · Runes:
Dark 20520 / Demonic 12662 (shared cooldown with Healthstone, not with potions; potions 2 min) · Alcohol: Kreeg's Stout
Beatdown 18284 (Spirit) · Blasted Lands: Gizzard Gum 8424 (Spirit) · Engineering: EZ-Thro Mana Bomb 260818 · W1:
Cerebral Cortex Compound · First Aid: Surgical Tourniquet 255722, Powerful Anti-Venom 19440.
Stacking (IV): alchemy stat consumable + class buff of the same stat don't stack **but the consumable's other effects
still apply** (e.g. its crit); same-stat non-class buffs → highest only; Owl + Sages = only 2% crit total; one flask;
one food; alcohol and Blasted Lands buffs stack with everything; **scrolls no longer stack with class buffs or
elixirs**.

### 2.11 Races / professions / legacy
Undead: Dark Sacrifice 1277328 (mana on long fights), Will of the Forsaken 7744 (heal through fear → keep Fear Ward
6346 for the tank), Cannibalize 20577 (less drinking). Method tier: Human S, Undead A, Troll B. Professions: Tailoring
"mandatory" early (Truefaith), Alchemy+Herbalism for self-supply, Enchanting optional. Legacy talents at 60:
Resourcefulness tree — Reagent Economy, Permanence, Gourmand (no Sacred Candle cost/clutter), The Quick and the Dead,
Reinforce (re-buff the raid for zero mana), Diplomat (M1).

## 3. Contradictions

| Topic | A says | B says | Better supported |
|---|---|---|---|
| **Spiritual Guidance damage part** | We hold: +25% of Spirit as healing AND damage | K1 calc: healing 5%/rank, **damage only 1%/rank** (25% heal / 5% damage) | Unresolved; K1 is the only source showing per-rank numbers. Matters for the Shadow kit's Spirit value. **Check tooltip.** |
| **Stat priority** | Method: Spirit second, above mp5 and Int | IV: mp5 > Spirit; Tavern: Int second; RankedBoost: mp5 1.77 ≫ Spirit 0.47 | Method is the only post-raid, post-tuning author-written page; IV/Tavern pre-date launch data; RankedBoost's method is opaque and lists "Haste" (barely itemised). None publishes a derivation. Decide with our own math once the regen formula is tested. |
| **Holy Binding** | Method, Tavern, K1: passive on Flash Heal | W1, I0: a "Binding Heal" spell | Passive (3 sources incl. the calculator); "Binding Heal" is the Sep 30 preview wording. |
| **Heal R2/R4 downranking** | Method recommends it | Forever low-rank penalty (A that it exists; C curve) would strip most/all spell power from Heal at 60 | Penalty; treat Method's Heal ranks as Classic carry-over until tested. Greater Heal R1/R2 and Flash R5+ are the safe downranks. |
| **RankedBoost downrank table** | "Rank 1 always best per mana at 500 SP" | ignores the Forever penalty by its own admission | Not usable for Forever below ~17 levels under level. |
| **Imp PW:S / Soul Warding in the raid build** | Method: skip (tank rage) | IV (13 Dec): take both; move out only if mana-starved | Method is newer and gives a reason; after Dec 15 Soul Warding is far stronger, which favours 21/30 where tanks tolerate shields. |
| **Flash Heal** | Method: core quick heal (Holy Binding) | IV rotation (Nov): "emergencies only" | Method (IV page is generic/stale). |
| **Weapon oil** | IV: only Lesser Mana Oil | W1: Wizard Oil or Lesser Mana Oil | IV (dated, itemised). Supports Lesser Mana Oil for Holy; Wizard Oil is the Shadow oil. |
| **Elixir duration** | Brief: "Dec 11 hotfix (Blizzard): stat elixirs last 1 hour" | `docs/notes/raid-launch-2026-12-11.md`: "One site says…; Blizzard's hotfix posts don't say so" | The repo's own check says this is **not** in a Blizzard post → grade C, not A, until seen on a tooltip. |
| **Sages id** | 250338 | 13447 | Unknown; check both tooltips. |
| **Raid build split** | Method 16/35 | RankedBoost/Timesaver 17/34, Tavern 18/33 | Same archetype; differences are 1-2 filler points. |

Recycled-Classic warning: IV rotation/stat pages (Lesser Heal/Heal ladder, 12.5+Spi/4, 59.2 Int) and the RankedBoost
table are Classic content re-skinned; Tavern's is pre-launch. Method (Shive) is the only read guide with Forever-only
mechanics throughout (Litany weaving, Penance hybrid, legacy talents, T1 bonus).

## 4. Unknown in Forever (not found in any source read)
- The exact low-rank penalty formula at 60, and per-rank healing coefficients in Forever (only Classic-identical ones seen).
- Spirit regen formula and Int→crit rate in Forever (only IV's Classic numbers).
- Litany of Light: whether instants (Renew, PW:S, PoM, Penance) count as "a different heal", whether the refund is on
  base or discounted cost, whether Inner Focus casts refund.
- Prayer of Mending: coefficient, whether one or several can be active per priest/target, threat, whether Twin
  Disciplines/Spiritual Healing apply per bounce.
- Penance: bolts per cast, coefficient, whether it triggers Litany and counts as "non-periodic" for Inspiration
  (IV says it does proc Renewed Hope/Divine Aegis).
- Power Infusion cooldown and cost; Renewed Hope numbers; Weakened Soul duration.
- The full 35 Holy points of Method's raid build; Method's stat/BiS/enchant/consumable/macro/addon pages.
- Any published stat weights with a derivation, any sim/spreadsheet, any log-based spec popularity for raids.
- Whether Brilliant Mana Oil / healing weapon oils exist in Phase 1 (no guide lists them).
- Any Dec 11/15 change to mana regen itself (none reported).

## 5. Tricks and min-max details (all B, unchecked unless noted)
1. **Weave, never repeat**: with Litany 2/2 every heal that differs from the last refunds 10% — pattern e.g. Greater
   Heal → Renew/PoM/Flash → Greater Heal (M2).
2. **Cancel-cast**: start Greater Heal on the tank, cancel (move/Esc) if not needed — no mana, no 5SR (M2, I0).
3. **Inner Focus + Prayer of Healing** = free top-rank group heal with +25% crit that doesn't break 5SR (M2); W1 says
   Greater Heal or PoH.
4. **PoM pre-pull**: cast ~2 s before the pull, again as the tank engages (cooldown 10 s) (M2). In 5-mans every bounce
   stays useful.
5. **No Renew before the pull** (HoT threat); wait for the tank to gather (M2).
6. **Fear Ward pre-cast** on the main tank; as Undead use Will of the Forsaken on yourself and keep Fear Ward for
   tanks/melee (M2, M3).
7. **Spirit of Redemption**: spam max-rank PoH/PoM/Greater Heal (free); Soulstone now works after it ends (M2).
8. **Fade at once** when adds spawn; Silent Resolve for healing aggro (M1, M2).
9. **Downranked PW:S**: ranks 1-9 got +7-30% absorb on Dec 11 (A local); with Soul Warding (no cooldown, −60% cost)
   cheap shields become the 21/30 filler; Power Infusion now boosts shields and the priest (A local).
10. **Penance hybrid loop** (21/30): Penance on cooldown → Greater/Flash Heal → Penance keeps Litany refunds; Improved
    Healing cuts Penance 15% (M1).
11. **Renew doesn't proc** Inspiration/Divine Aegis/Renewed Hope (periodic); Penance does (I7). Keep a direct heal on
    the tank for Inspiration (W1).
12. **Greater Heal lands best just after a spike** (I2).
13. **Twilight Focus swap** (2 pts from Mental Strength) only for unavoidable raid-wide damage; **Holy Reach** only
    where PoH/Holy Nova radius matters (M1).
14. **Mouseover healing is built in**: Options > Combat; click-cast bindings under Keybindings > Click Casting; keep the
    boss targeted to watch casts (T1, T2).
15. **Wand between heals** to stay out of mana spend (I0, I6); PW:S on casters stops pushback (T2).
16. **T1 5-piece** (Penance/PoM −1 s) pairs with the hybrid (M1); **Truefaith Vestments** from his own Tailoring is the
    Phase 1 best chest for raw healing (M3) — a concrete Tailoring-300 target.
17. **Consumable crit survives the stacking rule**: an elixir whose main stat is overridden by a class buff still
    gives its secondary effect (IV) — relevant to Sages/Owl under Arcane Intellect/Divine Spirit.
18. Renew can be better than dispelling a DoT (I2). Inner Fire "offsets Holy Nova's cost / avoids 5SR" (I2, I8) —
    unexplained, probably an Improved Inner Fire interaction; ignore until seen on a tooltip.
19. Dungeon/raid legacy: Reinforce re-buffs the raid free; Reagent Economy removes candle cost (M1).

## 6. In-game tests Andrew should run (each takes minutes)
1. **Spiritual Guidance tooltip** (and character sheet): is the damage bonus 25% or 5% of Spirit? Read spell damage vs
   healing on the sheet with and without a Spirit piece.
2. **Low-rank penalty**: on a target dummy/self at 52, cast Heal R1-R4, Lesser Heal R3, Flash R1-R4, Greater Heal R1
   with and without his +healing gear; the difference ÷ bonus healing = effective coefficient per rank. Repeat at 60.
3. **Litany of Light**: hover the talent for the exact %; then check the combat log / mana bar for Greater Heal→Renew,
   Renew→PW:S, Flash→Flash, and an Inner Focus cast.
4. **Meditation / 5SR**: note mana ticks (every 2 s) while chain-casting, 5 s after stopping, and after a cancelled
   cast; compare to 12.5 + Spirit/4.
5. **Holy Binding**: passive on Flash Heal? Does the self-heal crit separately, and does it count as a "different heal"?
6. **Elixir duration and overlap**: tooltip duration of Greater Cleric's / Mageblood / Sages; drink Sages under Divine
   Spirit and Arcane Intellect and read Spirit, Int **and crit** on the sheet.
7. **Soul Warding / Power Infusion tooltips** when reachable in a talent preview: PI cooldown and cost.
8. **Prayer of Mending**: can two be out at once; does recasting move it.
9. Hover Lesser Mana Oil vs Wizard Oil vs any healing oil on the auction house for the Holy kit.

## 7. Next research pass (when the fetch budget is back)
Note: the Classic spell id for Spiritual Guidance rank 5 (15031) returned a site error on the Forever tooltip
endpoint, so Forever talent ids may differ from Classic: find ids from Wowhead's Forever talent listing, don't assume.

Tooltips first (Spiritual Guidance, Litany of Light, Holy Binding, PoM, Penance, Power Infusion, Soul Warding,
Meditation; elixirs 250333/250341/250338/13447; enchants 273575/273632/273622/273627/273599), then Method's four
unread pages and its Discipline guide, timesaver, wow.gg, conquestcapped, the Wowhead guide, games.gg/epiccarry
downranking, and the Dec 15 warcrafttavern/icy-veins hotfix news for any post-tuning spec verdict.
