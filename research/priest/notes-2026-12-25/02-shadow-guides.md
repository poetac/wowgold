# 02 — Forever SHADOW priest guides (leveling 50-60 and endgame PvE)

Written 2026-12-25. Grades: A = Blizzard post / game tooltip (Wowhead Forever), B = Forever guide or database, C = forum/comment/video.

## READ THIS FIRST: what was and was not done

- **The shared WebFetch budget (100/hour for all agents) ran out after 24 page reads.** Both attempts to read Wowhead Forever
  tooltips (20 calls, two rounds 7 minutes apart) were refused. **No tooltip was confirmed by this agent. Every number below
  is a guide claim (grade B), "unchecked", unless marked otherwise.** Spell ids are recorded so the next session can confirm
  them at `https://nether.wowhead.com/forever/tooltip/spell/<id>`.
- Pages read (in full unless noted): Icy Veins shadow intro, rotation, leveling (2 of 2 chunks; the reader's answers were
  condensed), talents, stats, consumables, gear (first 100k chars only; enchant table and tail not read); Method.gg shadow
  intro, talents, rotation, BiS/stats, enchants/consumables, priest leveling; Warcraft Tavern shadow guide; wow.gg; timesaver.gg;
  RankedBoost; wowtbc.gg; Mobalytics (Twicks leveling); warcraft.wiki.gg Priest abilities (Forever).
- **Not read** (budget or fetch error): Mobalytics Kargoz 1-60 shadow leveling guide (client error), Mobalytics main shadow
  guide, conquestcapped talents / stat priority / hit cap pages, kami-labs, leprestore, blazingboost, Method races/macros pages,
  Warcraft Tavern priest leveling, metabot.gg Mind Flay page, the Blizzard hotfix posts of Dec 11 / Dec 15 themselves,
  pcgames.de Nov 17 Vampiric Embrace story, Icy Veins priest class quests (Dark Sacrifice).
- Guides often publish talent builds as images or calculator embeds; only timesaver.gg and RankedBoost gave points in text.

## Source list and freshness

| Source | URL | Date shown | Stale? | Notes |
|---|---|---|---|---|
| Icy Veins intro (Anshlun) | icy-veins.com/wow-forever/shadow-priest-ranged-dps-pve-guide | Dec 21, 2026 | no | changelog Dec 21: gear page |
| Icy Veins rotation | .../shadow-priest-ranged-dps-pve-rotation-cooldowns-abilities | Nov 17, 2026 | pre-Dec hotfix | updated for the Nov 17 Vampiric Embrace change |
| Icy Veins leveling | .../shadow-priest-leveling | Nov 17, 2026 | pre-Dec hotfix | |
| Icy Veins talents | .../shadow-priest-ranged-dps-pve-spec-builds-talents | Nov 4, 2026 | launch day | builds in an embed, not text |
| Icy Veins stats | .../shadow-priest-ranged-dps-pve-stat-priority | Nov 4, 2026 | launch day | has the coefficient and hit tables |
| Icy Veins consumables | .../shadow-priest-ranged-dps-pve-consumables-consumables | Dec 1, 2026 | before Dec 11 | no mention of 1-hour elixirs |
| Icy Veins gear | .../shadow-priest-ranged-dps-pve-gear-best-in-slot | Dec 21, 2026 | no | tail not read |
| Method.gg (Amaxagon), all pages | method.gg/wow-forever/class-guides/shadow-priest[/...] | Dec 4, 2026, patch 1.60.1 | before raids/Dec 11 | BiS and enchants "work in progress, from beta and datamining" |
| Method priest leveling | method.gg/wow-forever/wow-forever-priest-leveling-guide-and-talents | Oct 4, 2026 | **pre-launch, discount** | builds are images |
| Warcraft Tavern (Cyradys) | warcrafttavern.com/forever/guides/shadow-priest/ | none; build image "october 15 patch" | **beta-era, discount** | hit-cap statement is in the author's comment |
| wow.gg | wow.gg/guides/wow-forever-shadow-priest | Dec 21, 2026 | no | only source that states the wand 0.5 s rule |
| timesaver.gg | timesaver.gg/guides/wow-forever/priest/shadow | Dec 23, 2026 ("verified after hotfixes") | no | only full text builds; page dates inconsistent (talents checked Dec 3, leveling Dec 8) |
| RankedBoost | rankedboost.com/world-of-warcraft/forever/build/priest/shadow-dps/ | Dec 19, 2026 | **machine-generated, discount numbers** | uses "110 hit rating" and Haste weights: retail-style concepts; says Blizzard announced no hit cap |
| wowtbc.gg | wowtbc.gg/warcraftforever/class-guides/shadow-priest/ | none | unknown | talent embed empty |
| Mobalytics (Twicks) | mobalytics.gg/wow-forever/profile/twicks/classes/shadow-priest-leveling-guide-1-60 | Oct 24, 2026 | **pre-launch, discount** | only levels 10-20 in text |
| warcraft.wiki.gg | warcraft.wiki.gg/wiki/Priest_abilities_(Forever) | none | – | tree layout only, no effect text |
| Repo notes (Blizzard posts, read earlier by the patch watch) | /home/user/wowgold/docs/notes/patch-2026-12-15.md, -16.md, -17.md, -18.md | Dec 15-18 | – | A, via the repo |

## 1. Confirmed facts

Nothing was confirmed on a tooltip by this agent (budget). The only grade-A lines are carried from the repo's patch notes:

| Fact | Source | Grade | Status |
|---|---|---|---|
| Dec 15 class tuning (live Dec 16) has **no Shadow line**: only Penance +100% base healing, Soul Warding 60% off Power Word: Shield, Power Infusion also on the priest, PW:S benefits from it | docs/notes/patch-2026-12-16.md (Blizzard hotfix post) | A (via repo) | checked there, not re-read |
| Dec 17 and Dec 18 hotfix posts: no priest line | docs/notes/patch-2026-12-17.md, -18.md | A (via repo) | same |
| Dec 11: Power Word: Shield ranks buffed (helps leveling) | docs/notes/patch-2026-12-15.md | A (via repo) | same; exact per-rank numbers there were mapped on the Classic rank table, "not confirmed for Forever" |

Multi-source agreement (still B, but 3+ independent Forever guides agree, so better supported than a single guide):

| Claim | Sources agreeing | Spell id |
|---|---|---|
| Devouring Plague is baseline (trainer, level 20), 24 s cooldown | Icy Veins, wiki, Method | 19280 (max rank) |
| Shadow Word: Death exists (trainer, level 32); failing to kill costs you health | Icy Veins (says **30% of your health**), wiki, Method, Tavern | 1309636 (max rank), 1309633 |
| Shadowform: Shadow spells cost 50% less mana and Shadow crits do +100% (double) damage; healing spells break it; **Power Word: Shield does not** | Icy Veins, Method, wowtbc | 15473 |
| New Shadow talents: Improved Mind Flay (2 pts, tier 3), Dark Inspiration (5, tier 4), Devouring Contagion (2, tier 5), Early Demise (2, tier 6), Silence 1 pt tier 5 | wiki, Icy Veins, Method, timesaver, RankedBoost | 1225139, 1326159, 1309950, 1310076, 15487 |
| Shadow Focus 5/5 = +5% Shadow hit | Icy Veins, Method, wow.gg, timesaver | 15260 |
| Boss hit target 17% total = 12% from gear after Shadow Focus | Icy Veins, wow.gg, timesaver, Tavern author comment | – |
| Raid stat order Hit to cap > Spell damage > Crit > Int > Spirit | Method, Tavern, Icy Veins (adds Spell Pierce), wow.gg | – |
| Raid opener: Fade, pre-cast Mind Blast, SW:Pain, Devouring Plague, SW:Death, Vampiric Embrace, Mind Blast, Mind Flay | Icy Veins, Tavern, RankedBoost | – |
| Food +28 spell power: Baked Salmon 13935, Lobster Stew 13933; Wizard Oil 20750; Elixir of Shadow Power 9264; Greater Arcane Elixir 13454; Flask of Supreme Power 13512 | Icy Veins, Method, wow.gg, wowtbc | item ids as shown |

## 2. Guide claims, unchecked

### 2a. Talent builds (points in text)

Tree layout (wiki, B): Shadow T1 Shadow Focus 5, Blackout 5, Spirit Tap 5; T2 Improved Mind Blast 5, Improved SW:Pain 2, Shadow Reach 2;
T3 Improved Psychic Scream 2 (needs Blackout), Mind Flay 1, Improved Mind Flay 2 (needs Mind Flay); T4 Dark Inspiration 5, Vampiric
Embrace 1, Shadow Weaving 3; T5 Silence 1, Devouring Contagion 2; T6 Early Demise 2, Darkness 5; T7 Shadowform 1 (needs Vampiric Embrace).
Discipline: Wand Specialization T1 (2), Mental Strength T2 (moved there in Forever, Method), Meditation T3 (3). Twilight Focus (3) sits in
Holy (inferred from the 14/3/34 and 15/3/33 builds; unchecked). Silent Resolve (3) is Discipline (inferred from point sums).

| Build | Source, date | Points |
|---|---|---|
| **Leveling / solo, 17/0/34 at 60** | timesaver.gg, Dec 23 | Disc 17: Wand Specialization 2/2, Twin Disciplines 5/5, Mental Strength 3/5, Mental Agility 3/3, Inner Focus 1/1, Meditation 3/3. Shadow 34: Shadow Focus 4/5, Spirit Tap 5/5, Improved SW:Pain 2/2, Shadow Reach 2/2, Mind Flay 1, Improved Mind Flay 2/2, Dark Inspiration 5/5, Vampiric Embrace 1, Shadow Weaving 3/3, Silence 1, Devouring Contagion 2/2, Darkness 5/5, Shadowform 1 |
| **Raid, 15/3/33** | timesaver.gg, Dec 23 (given as a diff; reconstructed here, sums check) | Disc 15: Twin Disciplines 5, Mental Strength 4, Meditation 3, Silent Resolve 3. Holy 3: Twilight Focus 3. Shadow 33: Shadow Focus 5, Improved Mind Blast 4, Improved SW:Pain 2, Shadow Reach 2, Mind Flay 1, Improved Mind Flay 2, Dark Inspiration 5, Vampiric Embrace 1, Shadow Weaving 3, Devouring Contagion 2, Darkness 5, Shadowform 1 |
| **Raid, 14/3/34** | RankedBoost Dec 19 (most-used build, "10% of level-60 shadow priests run exactly this"); Warcraft Tavern also 14/3/34 (image) | Disc 14: Twin Disciplines 5, Mental Strength 3, Meditation 3, Silent Resolve 3. Holy 3: Twilight Focus 3. Shadow 34: as the 15/3/33 build plus Silence 1 |
| **Dungeons at 60, 13/0/38** | timesaver.gg | raid build with Twilight Focus 3 and 2 Mental Strength moved into Spirit Tap 5/5 |

Flex notes (Icy Veins talents Nov 4; Tavern; Method Dec 4): Shadow Weaving's 3rd point optional ("66% trigger chance is enough");
last Mental Strength points optional; Devouring Contagion can be dropped on pure single target; Silence droppable if you do not kick;
Silent Resolve droppable only with good tanks; Early Demise "a small DPS gain" (not in any cookie-cutter build read); Inner Focus
(3 min cooldown) minor; Holy Precision 1309957 one point so Dispel Magic never misses; Shadow Reach +3 yards per point.

**Leveling order (Icy Veins leveling, Nov 17):** Wand Specialization first, then Spirit Tap, Mind Flay, Vampiric Embrace, Devouring
Contagion, Shadowform, then Meditation. Blackout (pure solo) vs Shadow Focus (dungeons/hard quests) is a flex pick. Icy Veins advises
against taking Twilight Focus before Shadowform. Twicks (pre-launch): 10-11 Wand Spec, 12-16 Spirit Tap, 17-18 Improved SW:Pain,
19-20 Shadow Reach. **No source read gives a point-by-point order for 40-60 or a specific level-52 build.**

**Level 52 (43 points), derived by this agent from the timesaver leveling build, not published anywhere:** the 34 Shadow points
(Shadowform, Darkness, Dark Inspiration, Improved Mind Flay, Spirit Tap 5/5, Shadow Focus 4) + Wand Specialization 2 + Twin
Disciplines 5 = 41, then 2 into Mental Strength; levels 53-60 finish Mental Strength 3, Meditation 3, Mental Agility/Inner Focus.
With dual spec, the Shadow spec can be the pure solo build (Spirit Tap 5/5, Wand Spec, no Silent Resolve / Twilight Focus).

### 2b. New / changed talent and spell effects (all B, unchecked; confirm on tooltip)

| Talent / spell | id | Claimed effect | Source |
|---|---|---|---|
| Improved Mind Flay | 1225139 | "significantly increases Mind Flay damage"; raises each tick. **No number published in the pages read.** | Method, Icy Veins |
| Mind Flay | 18807 (r6), 15407 (r1) | channeled; ticks at 33/66/100% of the channel; **the final tick is worth 44% more: never clip it** | Icy Veins rotation |
| Dark Inspiration | 1326159 | Method: "buffs your and your party's Spirit, near-100% uptime". Icy Veins: "buffs healers' mana". **Sources differ on what it gives; numbers unknown.** | Method, Icy Veins |
| Devouring Contagion | 1309950 | "greatly reduces Devouring Plague's mana cost"; when the target dies the plague spreads to up to 2 targets | Method, Icy Veins |
| Early Demise | 1310076 | wowtbc: "adds an execute phase" (to SW:Death); Icy Veins: small gain. **Numbers unknown.** | wowtbc, Icy Veins |
| Shadow Word: Death | 1309636 | instant, 24 s cooldown, coefficient 42.9%; if it does not kill, you take **30% of your health** | Icy Veins |
| Devouring Plague | 19280 | 24 s cooldown, expensive, 8 ticks, 80% coefficient | Icy Veins |
| Vampiric Embrace | 15286 | instant; heals the **group for 10% of damage dealt** (after the Nov 17 hotfix; pcgames.de headline says group healing was halved); "procs Spirit Tap without a killing blow" (as the reader reported the page: **verify**, it would change leveling sustain) | Icy Veins rotation (Nov 17) |
| Shadow Weaving | 15257 | now boosts only your own Shadow damage, not the raid's | Method |
| Shadowform | 15473 | −50% Shadow mana cost, +100% Shadow crit damage; Icy Veins stats page also says "50% natural regen" in Shadowform (wording unclear) | Method, Icy Veins |
| Twin Disciplines | – | new; small damage boost to instant spells | Method |
| Twilight Focus | 14913 | −70% spell pushback (Icy Veins); "high chance to resist pushback" (Method) | both |
| Meditation | 14521 | "always active" regen while casting (50% per our held claim) | Icy Veins |
| Spirit Tap | 15270 | on killing blow, Spirit regen continues while casting | Icy Veins, Twicks |
| Silence | 15487 | a true interrupt ("kick"), 1 point | Icy Veins, Tavern |
| Wand Specialization | 6057 | +25% wand damage at 2/2 | timesaver |
| Dark Sacrifice (undead, quest, level 20) | 1277328 | **effect not found in any page read** | wow.gg link, wiki |
| Touch of the Grave (undead racial) | 1260201 | exists; undead slightly ahead of troll except vs Beasts; all races within 1% (wowtbc) | Tavern, Icy Veins |
| Shadowguard (troll) / Touch of Weakness | 19312 | coefficients 26.7% per charge / 10.7% | Icy Veins |

### 2c. Spell power coefficients, max rank (Icy Veins stats, Nov 4; B, unchecked)

| Spell | Coefficient |
|---|---|
| Shadow Word: Pain | 120% total (20% per tick) |
| Devouring Plague | 80% total (10% per tick) |
| Mind Blast | 42.9% |
| Shadow Word: Death | 42.9% |
| Mind Flay | 50% total (16.7% per tick) before Improved Mind Flay |
| Starshards | 100% (16.7% per tick) |

Formula: damage = base + spell power × coefficient (100 spell power = +42 Mind Blast, +16 per Mind Flay tick). DoTs can crit in
Forever (Method). These coefficients are the Classic values plus Forever's SW:Death; whether Blizzard retuned any is unchecked.

### 2d. Spell hit (Icy Veins stats; B, unchecked)

| Target level vs you | Miss chance |
|---|---|
| −3 or lower | 1% (floor) |
| −2 | 2% |
| −1 | 3% |
| same | 4% |
| +1 | 5% |
| +2 | 6% |
| +3 (bosses) | 17% |
| +4 | 28% |

Cap vs bosses 17% (5% Shadow Focus + 12% gear); dungeon/raid trash (level 62) 6%. Warcraft Tavern's author (comment, C): the cap is
17% **because the always-1% miss was removed in Forever**. RankedBoost uses 11% and says Blizzard announced no cap (weakest source).
**Leveling consequence:** with Shadow Focus 4-5 points, mobs up to your level +1 never resist; +2 mobs miss 1-2%. Hit on gear is
worth nothing while questing.

### 2e. Stat priority and weights

| Context | Order | Source |
|---|---|---|
| Leveling | Spell power > Crit > Hit (6% vs +2 mobs) > Int > Spirit > Stamina > mp5 | Icy Veins leveling, Nov 17 |
| Leveling | Spell power > Spirit > Int > Stamina > Crit > Hit | Twicks, pre-launch (discount) |
| Raid | Hit to 17% > Spell power > Crit > Spell Pierce > Spirit | Icy Veins stats |
| Raid | Hit to cap > Spell damage > Crit > Int > Spirit | Method, Tavern |
| Raid | Hit > **Crit > Spell/Shadow damage** > Int > Spirit > Stamina | timesaver (odd one out) |
| Raid weights | spell power 1.00, hit 1.98 (1% = 19.8 SP), haste 1.31, crit 0.55 (1% = 7.7 SP), mp5 0.53, Int 0.35 | RankedBoost (machine-generated; discount) |

Conversions (Icy Veins): Int = 15 mana, **54 Int = 1% spell crit** (RankedBoost says 59.5: conflict); Spirit "0.625 mp5 per point"
subject to the five-second rule (looks high; verify); Stamina 10 health; crit value falls as crit rises (0→1% = +1% damage,
30→31% = +0.7%); Spell Pierce 1 point = +0.185% damage at 60 vs 0 resistance ("still being researched"); haste does not speed DoTs,
Mind Flay or cooldowns. "Shadow spell damage" gear counts fully (every damage spell but Smite is Shadow). No guide read publishes
a spell-damage vs Spirit vs Int weight **for leveling**; `analysis/priest-stat-weights.py` remains the only math.

### 2f. Rotation

- **Solo questing 40-60 (Icy Veins leveling):** Power Word: Shield (skip if the mob is not hitting you) → Mind Blast → SW:Pain →
  Devouring Plague and Mind Flay (drop both when mana is low) → **finish with the wand** so regen starts sooner. SW:Death for burst,
  but a failed one costs 30% health.
- **timesaver (Dec 23):** PW:Shield, Mind Blast, SW:Pain, Devouring Plague, Mind Flay, wand when low on mana, **SW:Death as the finisher**.
  Multi-mob: SW:Pain on all, Devouring Plague on the main target, kill it with SW:Death so the plague spreads (Devouring Contagion), wand the rest.
- **wow.gg (Dec 21):** SW:Pain → Mind Blast → Devouring Plague → Mind Flay → wand to finish.
- **Method (Oct 4, stale):** pre-cast PW:Shield, pre-cast Mind Blast, SW:Pain, SW:Death and Mind Blast on cooldown, Mind Flay filler.
- **Raid priority:** SW:Pain and Devouring Plague up (re-apply right after they expire, never early; Method: refresh SW:Pain under 3 s),
  Mind Blast on cooldown (8 s), SW:Death on cooldown, Vampiric Embrace up, Mind Flay filler, never clipped. Skip SW:Pain on anything
  dying in under 9 s. AoE: SW:Pain on all, Devouring Plague on the soonest-dying target; drop Mind Blast/SW:Death at 4+ targets (Tavern).

### 2g. Consumables and enchants in the shadow guides

| Item | id | Claim | Source |
|---|---|---|---|
| Baked Salmon / Lobster Stew | 13935 / 13933 | +28 spell power; best food | Icy Veins, Method |
| Grilled Squid / Hot Smoked Bass | 13928 / 13929 | +1% crit food, ranked below spell power | Icy Veins |
| Spotted Yellowtail, Nightfin Soup | – | listed as spell-damage foods | wowtbc |
| Wizard Oil / Lesser Wizard Oil | 20750 / 20746 | recommended / cheaper | Icy Veins |
| Elixir of Shadow Power | 9264 | Shadow only; stacks with Arcane Elixir by being listed separately | Icy Veins, Method, timesaver |
| Greater Arcane Elixir / Arcane Elixir | 13454 / 9155 | best / cheaper | Icy Veins |
| Crit elixirs (+2% crit, only one 2% counts): Owl 250337, Sages 250338, Whale 250348, Grizzly 250351, Mongoose 13452 | – | "pick the cheapest"; their other stats still apply | Icy Veins |
| Greater Mageblood / Mageblood | 250341 / 20007 | minor | Icy Veins |
| Flask of Supreme Power | 13512 | best; Flasks of Natural Aggression 274274 / Natural Accuracy 274273 about a fifth of it | Icy Veins |
| Major / Superior Spellblasting Potion | 250937 / 250936 | offensive potion; all potions share one cooldown | Icy Veins, Method |
| Dark Rune 20520 / Demonic Rune 12662 / Night Dragon's Breath 11952 | – | runes share their own cooldown | Icy Veins |
| Cerebral Cortex Compound | 8423 | Blasted Lands buff, stacks with everything | Method, wowtbc |
| timesaver's leveling kit | – | Elixir of Shadow Power + Wizard Oil + Major Mana Potion ≈ 2g 66s (US Horde median, Dec 25) | timesaver |
| Enchants (Method, "work in progress"): 2H Mighty Spell Power 1248607; 1H Revelation 1248805; bracer Greater Spellpower 1220624; boots Speed 1328948; necklace Spell Power 1249057; Arcanum of Focus 18330 head/legs; Mystic Rugged Armor Kit 252487 chest/gloves; cloak Greater Resistance 20014 or Subtlety 25084; Chromatic Mantle of the Dawn 18182 | – | names and ids only, no effect text | Method |

Stacking (Icy Veins, Dec 1) agrees with what we hold and adds: **scrolls no longer stack with elixirs** in Forever; non-class
same-stat buffs do not stack (higher wins); Elixir of the Whale's crit still counts under Divine Spirit.

## 3. Contradictions

| Topic | A says | B says | Better supported |
|---|---|---|---|
| Boss hit cap | 17% (Icy Veins, wow.gg, timesaver, Tavern author) | 11% (RankedBoost) | 17%; RankedBoost is generated and admits no official number |
| Crit vs spell damage | spell damage first (Icy Veins, Method, Tavern, wow.gg, RankedBoost weights) | crit first (timesaver) | spell damage first (5 to 1) |
| Int per 1% crit | 54 (Icy Veins) | 59.5 (RankedBoost) | neither checked; test on the character sheet |
| Dark Inspiration | party Spirit buff (Method) | healers' mana (Icy Veins) | unknown: read tooltip 1326159 |
| Elixirs | "multiple elixirs at once" (Method) | same-stat elixirs do not stack; one 2% crit (Icy Veins, wow.gg) | compatible: different stats stack |
| Method item 250337 | named "Elixir of the Mongoose" | link slug and Icy Veins say Elixir of the Owl | Owl (Mongoose is 13452) |
| Method pre-raid head/shoulders | Virtuous (T0.5) set | Icy Veins: Spellweaver's Turban 22267, etc. | both are lists, not math |
| SW:Death while leveling | on cooldown (Method, Oct) | finisher only (timesaver), burst with risk (Icy Veins) | finisher: newer sources, and the 30% backlash |
| Shadow Focus vs Blackout while leveling | Blackout for solo (Icy Veins) | Shadow Focus 4/5 (timesaver) | open |

Against "What we already hold": **nothing contradicts it.** Additions: scrolls do not stack with elixirs; Icy Veins' consumable page
predates Dec 11 and does not mention 1-hour elixirs; Shadowform does not block Power Word: Shield (only "healing spells").

## 4. Unknown in Forever (not found; do not fill from Classic)

- Exact numbers of Improved Mind Flay, Dark Inspiration, Early Demise, Devouring Contagion (mana cut %), Darkness, Twin Disciplines, Blackout.
- Dark Sacrifice's effect and whether Cannibalize exists for Forever undead.
- The downranking rule (level threshold and penalty formula): no shadow guide read mentions it.
- Wand rule details beyond wow.gg's "stand still half a second; spell power does not add to wand damage" (single source).
- Whether Forever has spell crit suppression, partial resists on bosses, or a shadow-priest threat modifier beyond "130% to pull" (Icy Veins).
- Debuff slots: Icy Veins says **no per-target debuff limit**; one source only.
- Any Dec 11 change to Shadow spells (the Dec 11 post was not re-read; repo notes record only the shield buff and 1-hour elixirs).
- A published per-level talent order for 40-60 and any leveling stat weights.
- Mind Flay's slow/range and whether Shadow Reach affects it; Spirit Tap's exact numbers in Forever.

## 5. Tricks and min-max details (all B unless noted)

1. Finish every mob with the wand: the five-second rule clock starts earlier, and Spirit Tap then runs at full value (Icy Veins, Twicks).
2. Wands need 0.5 s standing still; spell power does nothing for wand damage, so wand DPS is the wand stat (wow.gg). Best pre-raid
   wand named: Skul's Ghastly Touch 13396, 59.7 DPS (Icy Veins).
3. Never clip Mind Flay: its last tick is 44% stronger (Icy Veins).
4. DoTs tag mobs instantly in Forever: open with SW:Pain when racing for a tag (Method).
5. Power Word: Shield before the pull stops cast and wand pushback and keeps Inner Fire charges (20 charges) from being eaten; it
   does not break Shadowform (Icy Veins, Method). Since Dec 11/15 shields are stronger, and cheap with Soul Warding (repo notes, A).
6. Multi-mob: SW:Pain on all, Devouring Plague on the one that dies first, kill it with SW:Death so Devouring Contagion spreads the
   plague to 2 more (timesaver, Method).
7. SW:Death is a finisher: a non-kill costs 30% of your health (Icy Veins). Also usable while moving, with SW:Pain, Devouring Plague
   and Vampiric Embrace: four instants for movement (Icy Veins).
8. Mind Blast has a higher threat modifier: in groups skip the pre-cast or Fade first; 130% threat pulls at range (Icy Veins, Method, Twicks).
9. Drop Devouring Plague and Mind Flay first when mana is low; before 30 they are not needed (Icy Veins).
10. Re-apply DoTs just after they fall off; early refresh loses ticks (Icy Veins).
11. Cooked food = Well Fed + 5% kill XP (Twicks; matches what we hold).
12. Staff vs main hand + off hand: just add up the stats (Icy Veins).
13. Vampiric Embrace heals the group for 10% of your damage; in raids apply it after DoTs unless healing is needed (Method, Icy Veins).
14. Raid: Fortitude on all, Divine Spirit on everyone with mana, Fear Ward on tanks or a shaman for Tremor (Method).
15. Limited Invulnerability Potion 3387 "works like BoP, prevents aggro while active"; Free Action Potion 5634 (Method).
16. Protection potions before the pull: they outlast their cooldown (Icy Veins).
17. Tailoring pre-raid pieces named for shadow: Robe of Winter Night 14136, Belt of the Archmage 18405, Gloves of Spell Mastery 14146,
    Felcloth Gloves 18407 (Icy Veins, Method). Reals items: Arcanoweave Cloak 272411 (75 Reals), Weakness Analyzer 272438 (125),
    Channeler's Ring 272406 (75) (Method).
18. Cheap leveling spell-power items named by Tavern: Philanthropist's Ring 281635 (10 spell power, from Library Books), Cursed
    Murloc Eye 273840.

## 6. In-game tests for the owner

1. Hover Improved Mind Flay, Dark Inspiration, Devouring Contagion, Early Demise, Darkness, Dark Sacrifice in the talent pane and
   spellbook and read the numbers (Goblin Ledger's character sheet sync may already carry them).
2. Cast Vampiric Embrace on a mob, kill it with a DoT tick or wand, and separately watch for the Spirit Tap buff **without** a
   killing blow (Icy Veins' claim).
3. Wand: start Shoot while strafing and time when the first bolt fires (0.5 s standing rule); note whether moving cancels it.
4. Cast rank 1 and a mid rank of Mind Blast with a known spell-power total and compare the tooltip damage (downranking penalty).
5. Use SW:Death on a mob that survives; read the combat log for the backlash amount as a share of maximum health.
6. Character sheet: note spell crit, swap an item with a known Int value, and compute Int per 1% (54 vs 59.5).
7. Cast 100 SW:Pain on mobs at +2 levels with Shadow Focus points and count resists (hit table).
8. Check in Shadowform that Power Word: Shield, Dispel Magic and Abolish Disease do not drop the form.
9. Drink an Elixir of Shadow Power with an Arcane Elixir up and check both spell-damage lines on the character sheet.
