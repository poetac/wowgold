# 02 Raid boss cards: thin spots closed (Dec 25, 2026)

Scope: the 23 boss cards in `research/priest/notes-2026-12-25-minmax/07-raids.md` section 2 and the debuff table in
`research/priest/README.md` section 10. Grades: **T** = Forever tooltip or client data read today (Wowhead Forever
tooltips; client tables on wago.tools, build 1.60.1.71619; the simulator clone), **A** = Blizzard post (read on
ForeverDB's mirror of the forum posts), **B** = Forever guides (count given), **C** = one site, **M** = measured.
Tooltip damage numbers may predate the Dec 16 cuts; types and durations do not depend on that.

## Answers

### Dispel types (all T unless marked)
| Boss | Ability (spell id) | Type | Priest can remove? | Source |
|---|---|---|---|---|
| Bandalar | Entangling Roots (1250381), 9 s, 5 players | **Magic** | Yes | tooltip; Method agrees |
| Ancient of Decay | Mycosis (1258971), lasts until removed | **Disease** | Yes | tooltip |
| Battalion | Fel Kindling (1290729), 20 s | **Magic** | Yes | tooltip, client table |
| Battalion | Arcane Bloom (1313330, 5 s) | **Magic** | Yes, after the player has left the group | tooltip. A second version (1291142, 8 s) has no type: which one lands is not settled |
| Battalion | Curse of the Mountain (1313153), a root | Curse | No | tooltip, client table |
| Sylvestris | Ruination (1272973) | Curse | No | tooltip |
| Kathris | Tortured Mind (1289435), 12 s | **Curse** | No | tooltip, client table |
| Kathris | the mind control after it | still unknown | unknown | spell not found |
| Kathris | Aura of Fear (1294620), 3 s | none; mechanic "fleeing" | Not dispellable. Fear Ward and Will of the Forsaken apply | client table |
| Kathris | Soul Rip (1269555) | none | Nothing to dispel | client table |
| Anara | Lunar Fire (1270650), Umbral Fire (1270651), 20 s | **Magic** | Yes, on a call | tooltip |
| Anara | Lunar Mark (1271351), Umbral Mark (1271352) | **Magic** | Yes, on a call | tooltip |
| Minderel | Prismatic Affliction = Wither (1288560) | **Disease** | **Yes, his** | tooltip |
| Minderel | Bloom (1288559) / Enfeeble (1288558) | Poison / Curse | No | tooltip |
| Minderel | Moonfire (1331079) and Faerie Fire (1288561) | none | Cannot be dispelled | client table; Method agrees |
| Council | Moonfire (1280468), 21 s, leaves an Arcane well | **Magic** | Yes; the tank then steps out of the well | tooltip |
| Council | Mass Insect Swarm (1289133) | Poison | No | tooltip |
| Wild King | Dreadful Screech (1269585), 10 s | **Magic, mechanic "fleeing" (a real fear)** | Yes. Fear Ward blocks it, Will of the Forsaken removes it | tooltip, client table |
| Wild King | Malignancy (1269624) | Poison | No | tooltip |
| Wild King | Dire Laceration (1269603), -50% healing taken | none | No | tooltip |
| Gharalis | Boiling Scream (1263086), Vicious Bite, Reeking Miasma | none | No (Miasma is washed off in water) | tooltip; Method |
| Stillwind | Serrated Barb (1287976) | none | No | tooltip |
| Khalith | Ruinous Blight (1292328) | Poison | No | tooltip |
| Well of Sorrow | Power Overwhelming (1293537) | none | No; cleared in a green puddle | tooltip, client table |
| Ravus and Darlissa | Primal Attraction (1292375/6/7) | **none, and no mechanic tag** | **Dispel Magic does nothing** | tooltip, client table |
| Sonya | Fan of Knives bleed (1292396) | none; mechanic "bleeding" | No | client table |
| Umbrinoth | Mark of Doom (1295704) | Curse | No | tooltip |
| Umbrinoth | Mark of Chaos (1295767) | **Magic** | Yes, in a corner, on a call | tooltip |
| Onyxia | Bellowing Roar (1214028), 1.5 s cast, 4 s fear | none; mechanic "fleeing" | Not dispellable. Fear Ward blocks, Will of the Forsaken removes | tooltip, client table |

### Other questions
| Question | Answer | Grade | Source |
|---|---|---|---|
| Does Fear Ward block Dreadful Screech? | By data yes: the spell carries the fear mechanic and Fear Ward stops "the next Fear effect". Not seen tested. It hits **5 random players**, in a form that comes at random, so a ward on the tank is a guess; the working answer is Dispel Magic on the feared | T for the data, B for the strategy (Method Dec 20, ConquestCapped Dec 20) | nether.wowhead.com/forever/tooltip/spell/1269585; wago.tools SpellCategories |
| Does Dispel Magic free a Primal Attraction target? | No: the aura has no dispel type. It is broken by damage to 50% health, and the target can be stunned, rooted or slowed | T; B (Method Dec 17) | client table; method.gg ravus-and-darlissa |
| Does Will of the Forsaken break Primal Attraction? | **Not proven.** Will of the Forsaken gives immunity to three mechanics (charm, fear, sleep). Primal Attraction is a charm-type aura but carries no mechanic tag in the client table, so the racial may not touch it | T data, my reading | wago.tools SpellEffect 7744 and 1292375 |
| Who gets Primal Attraction? | The **furthest non-tank player** from each boss, every 40 s. Raids park one melee on the far side of each boss as bait | B, 1 guide (Method Dec 17) | same |
| Power Overwhelming on healers? | It lands on 3 random players; nothing excludes healers. All spells cost no mana, +3% haste per stack, Frost pulses within 8 yd | T tooltip; B (Method Dec 17) | tooltip 1293537 |
| Mass Dispel for Forever priests? | **No.** Not in the simulator's priest spells or tooltips; the only client spell of that name is an old Infernal ability | T | simulator `spells_auto_gen.go`; wago.tools SpellName |
| Single-target Shadow Protection? | Yes: rank 1 at 30 (30 resistance), rank 2 at 42 (45), rank 3 at 56 (60), 10 min | T | simulator spell data; ForeverDB spell 10958 |
| Prayer of Shadow Protection / Fortitude II books | Both need level 60 to read. **Neither binds** (no bind line; Brooch of the Wardens on the same check shows "Binds when picked up"). Drop from Barrow Deeps trash (B, Method loot page, earlier pass). **About 1g 48s each on his house, about 100 listed** | T; M | tooltips item 22393, 17414; `/tmp/datastore/daily/114/2026-12.csv` Dec 24 |
| Will of the Forsaken tooltip | "Instantly removes all Charm, Fear and Sleep effects." Instant, 2 min cooldown | T | tooltip spell 7744 |
| Shackle Undead on Fragmented Souls? | The Fragmented Soul (npc 256819) is **Undead**, so the spell can target it. Method says the ghosts can be stunned but not slowed; nobody reports a Shackle. Their health was cut 20% then 80%, so they now die in seconds | T for type; immunity still unknown | tooltip npc 256819; A Dec 15, Dec 16 |
| Fear Ward in Forever | 3 min duration, 3 min cooldown, level 20, 100 mana (2 min with 3 tier pieces) | T | tooltip 6346 |
| Wild King health cut | **40%, not 60%.** Blizzard's Dec 16 list said 60%; the Dec 17 hotfix post calls that a typo | A | foreverdb.net/news/post/forums-us-31374554 |
| Onyxia lockout | Weekly, per ConquestCapped (Dec 19) and Warcraft Tavern; Method's "5-day" stands alone | B, 2 against 1 | see sources |
| Healer counts now | Barrow Deeps: **2 of 10** on all eight bosses (Method pages Dec 17-18), 2-3 (ConquestCapped Dec 24); **3 on Umbrinoth** with one tank (both). Hyjal: **4, or 5 early** of 20 (Method; Wild King page Dec 20 says 2/4/14). Onyxia: 6-8 (Method, Dec 10, pre-nerf) or 8-12 (Tavern) of 40 | B | method.gg boss pages |
| Fire resistance target for Onyxia | No source gives a number | still unknown | |

## The four thin cards, rewritten

**Umbrinoth** (Demon, 2.26 million health, berserk 8:30, not nerfed; A, T, M from the simulator's 15 logged kills,
B Method Dec 22 and ConquestCapped Dec 22, which agree).
- Reached by killing Sonya, then **casting Resurrection on her body**. She opens the way to the Vault of Chains. He
  can do that himself.
- Setup 1 tank, 3 healers, 6 damage. Kills take 7:50 to 8:35.
- Rain of Chaos: 422 Fire every 0.5 s for 6 s on everyone (5,064 a rain), every 31.6 s. This is the healing check.
- Infernal Slash every 20 s: about 8,400 Fire split among everyone in the cone; the raid stacks loosely to share it.
- Marks every 40 s (first at 15 s): Mark of Doom (curse, on the closest player, usually the tank; a mage or druid
  removes it away from others; it kills at 10 s) and Mark of Chaos (**Magic: his dispel**, in an agreed corner; an
  Infernal lands there either way and burns 10 yd around it).
- Portals at 80% (imps: move 10 yd from Phase Explosion), 60% (Felguard, kited), 40% (Felhunters), 20% (all three,
  +15% attack speed). Cave In near 15%: 4 s cast, 2 s stun, so top the tank first. Save cooldowns for 20%.
- Greater Fire Protection Potion before a Rain; Fire Resistance Totem or Aura.

**The Wild King** (two guides, Method Dec 20 and ConquestCapped Dec 20). Forms last 30 s; Method says the order is
random, ConquestCapped says he opens as the spider. Raven: Dreadful Screech fears 5 players 10 s, Dire Laceration on
the tank. Spider: Malignancy on 5, Silken Tomb on 5. Lizard: Savage Slam (2.7 s cast, 4 s stun), Chain Lightning from
the tank to 15 players. 85% Dreamfall (301 Nature every 2 s to the end, Method's post-nerf figure), 65% Wild Spirits
every 8 s, 45% Wild Form: one Screech at its start, pools that heal him, Chain Lightning on the tank. His job: Dispel
Magic on feared players (healers and tanks first), big heals on the tank with Dire Laceration until the swap, stay
far from the tank in Lizard and Wild Form, lead his own Wild Spirit through the boss.

**Sonya Darkhallow** (Method Dec 18, ConquestCapped Dec 22). Where they differ:
1. Darkness phases (75/50/25%, 22 s, three Shadow Barrages): Method says group at a marker and move together
   counter-clockwise; ConquestCapped says most raids do that but staying spread also works and costs the healers
   sight of people. Both are in use; grouped is the default.
2. Healers: Method 2; ConquestCapped "2, or 3 if you keep dying while the Avatar is up".
3. The Avatar: Method "near the start of Phase 4"; ConquestCapped "about 20%, about 3:15 in". Same event.
Both agree: Shadow Sphere is a bolt at the closest player (548-576 Shadow, T). **Nothing says it interrupts casts.**

**Onyxia** (40 players; Method Dec 10, ConquestCapped Dec 19, Warcraft Tavern; simulator logs).
- Health about 4.05 million now (6,044,247 before the 33% cut; M). Her melee fell 25% on Dec 10.
- Phase 1 to 65%: only the tank in front. Flame Breath 5,862-7,535 Fire about every 18 s, Wing Buffet, Cleave, Knock
  Away (-25% threat). Healers and ranged stand at her left side; never behind (Tail Sweep throws players into eggs).
- Phase 2, 65% to 40%, in the air: spread 10 yd; Fireball 2,671-2,952 within 8 yd of the top-threat player (C); Deep
  Breath after a 5 s cast, 5,000-6,500 Fire in a line: move sideways out of it, and the edge dazes 6 s. Whelps from
  both side caves; two Lair Guards on most kills. Do not pre-heal tanks before they hold the whelps.
- Phase 3, from 40%: Bellowing Roar, 1.5 s cast, 4 s fear on everyone, about every 20 s (C), then lava from the
  floor cracks (3,780 Fire, C). **One Fear Ward covers one roar in nine**, so priests take turns on the main tank
  and Tremor Totems carry the rest. His Will of the Forsaken clears one roar every 2 minutes.
- She can be taunted and is not immune to Fire (B, 2 guides). Fire resistance target: none published.

## What changes on each card
**Barrow Deeps** (2 healers; every Method page here is Dec 17 or later except Tangleclaw Dec 10 and Khalith Dec 11)
1. Chillhowl: no dispels, confirmed. Names: Bitter Cold stacks, Rime Slam on the tank, Snowlder Toss. Health -20%
   then -14%, Blizzard damage -10% then -20% (A).
2. Elder Tangleclaw: no change; Crushing Waters confirmed not dispellable. Method's page is pre-nerf: melee -20%,
   Chain Lightning -20%, bubble damage -25% since.
3. Khalith: poison confirmed. Dreadful Pierce -30% (the 5,000-6,000 hit is about 3,500-4,200 now, estimate), Blight
   periodic -15% then -25%.
4. Well of Sorrow: enrage is **5 minutes** (was 4; +60 s on Dec 16, A). Power Overwhelming can land on him: cast
   freely, stand 8 yd from others, clear it in a green puddle when it hurts. Its damage fell 20%, 10%, 25%.
5. Amethrax: no change. Geode Pulse -10% then -25%.
6. Del'lynar Songwood: no change; Runic Tempest not dispellable, -33% and starts 1.5 s later. Two soak groups of one
   tank, one healer, three damage (Method Dec 17).
7. Ravus and Darlissa: replace "Will of the Forsaken removes charm ... the one Undead edge here" with: stand near
   the middle so he is never the furthest player; Dispel Magic does not work; the racial is unproven. Ravish -35%
   (about 6,000-6,600 now, estimate). Charmed players get a health buff (cut 25%, A): do not heal them.
8. Sonya: remove "Shadow Spheres that interrupt casts" and the "instants only" advice. Add Mark of the Raven beams
   (after the first darkness, two after the second) and that his Resurrection on her body opens Umbrinoth.
9. Umbrinoth: full card above. Potion: Greater Fire, confirmed.

**Hyjal Summit** (4-5 healers; Method pages before Dec 17 are pre-nerf: Bandalar, Anara, Gloomlurker Dec 7; Ancient,
Battalion Dec 11; Kathris Dec 12; Sylvestris, Gharalis Dec 13; Minderel, Stillwind Dec 15; Council, Nythus Dec 16)
1. Bandalar: roots are Magic, confirmed by tooltip. Thorns Aura -40% more, Heaven's Wrath -25%.
2. Ancient of Decay: Mycosis is a Disease by tooltip; damage cut 20%, 33%, 40%. Card stands.
3. Time-Lost Battalion: Fel Kindling Magic, now 5 targets. Arcane Bloom Magic (see table). Bosses -40% health.
4. Sylvestris: Ruination now 5 targets, 15 s, every 30-35 s. Still not his.
5. Old Gloomlurker: no dispels. Two healers go with the damage dealers to the Mist-Forgotten Horror, two stay.
6. Gharalis: Boiling Scream cannot be dispelled, confirmed. Scream and Bite cut 30-50%.
7. Kathris: replace "Dispel Magic may free them (untested)" with "unknown". Tortured Mind now hits 5 (was 7). The
   fear comes from standing on her during Soul Tether; it cannot be dispelled. Fragmented Souls are Undead; Shackle
   is allowed by type but pointless after the -80%.
8. Anara: all four debuffs Magic by tooltip. Lunar Mark now hits **3** (was 6). Card stands.
9. Elder Minderel: add "**Wither is a Disease: remove it** (4 players)"; Moonfire (7 players) and Faerie Fire cannot
   be dispelled, so Renew the Moonfire targets. Healing Ala'ro now starts the fight (A, Dec 17).
10. Tracker Stillwind: Serrated Barb now 5 targets, every 15 s longer; Biting Chill removed. Card stands.
11. Council of Thorns: Moonfire Magic, confirmed; the dispel leaves an Arcane well under the tank. Insect Swarm now
    5 targets. Add: Sendariel's aura cuts healing received 15% within 20 yd.
12. Nythus: no change; Unstable Dream confirmed by tooltip. Rootbound Agony -40%.
13. The Wild King: card above; replace "Fear Ward on the main tank before each Raven form" with dispelling.

**Onyxia**: card above.

## What this does for his priest (and mage)
- **Buy both books at 60: about 3g for the pair** on his own house. They are raid utility a group asks for.
- His dispel list: Bandalar roots, Fel Kindling, Arcane Bloom, Anara's four, Council Moonfire, Wild King fear,
  Umbrinoth's Mark of Chaos (Magic); Mycosis and Wither (Disease). Curses and poisons are for others.
- He can open Umbrinoth for a group with Resurrection. Umbrinoth drops healing cloth (Legion Commander Mantle,
  Defiance Waistcord, Umbrinoth's Heart), but needs 3 healers and a strong group.
- Guides before Dec 17 overstate damage by a quarter to a half. Two healers is the Barrow Deeps norm now.
- The mage stops at 35: none of this applies to her.

## Corrections
1. `07-raids.md` 2a Ravus row: "Will of the Forsaken removes charm (T, README): if he is charmed he frees himself".
   Not proven for this spell; and "Whether Dispel Magic clears the charm from others: not stated" is now "no".
2. Same file, Sonya row: "Shadow Spheres that interrupt casts" and "instants ... because casts get interrupted":
   unsupported by the tooltip and by two guides. Remove.
3. Same file, Well of Sorrow row: "4-minute enrage": 5 minutes since Dec 16.
4. Same file, Wild King row: "Fear Ward on the main tank before each Raven form": the fear picks 5 random players.
5. Same file, Kathris row: "Aura of Fear near her" is a 3 s fear during Soul Tether; "Dispel Magic may free them":
   unknown. Minderel row: "Prismatic Affliction (type not stated)": Disease, Poison, Curse.
6. Same file 1a: Lunar Mark "4 targets (was 5)" is now 3. Wild King -40% is right; any "-60%" is Blizzard's typo.
7. Same file 2d: "whether they bind is still not shown": they do not bind; about 1g 48s.
8. Same file section 1 and correction 5: Onyxia lockout is weekly by two guides.
9. `README.md` section 10: rows marked B for Entangling Roots, Mycosis, Fel Kindling, Arcane Bloom, Umbral Mark,
   Tortured Mind, Wither/Bloom/Enfeeble, Council Moonfire, Mass Insect Swarm, Dreadful Screech, Malignancy can be
   regraded to tooltip-checked. Add Minderel's Moonfire: not dispellable.

## Still unknown
- The mind control that follows Tortured Mind: its spell and whether Dispel Magic ends it. A combat log would show.
- Whether Will of the Forsaken breaks Primal Attraction, and whether Shackle Undead holds a Fragmented Soul.
- Which Arcane Bloom aura players carry (1313330 Magic, or 1291142 with no type).
- A fire resistance figure for Onyxia; her post-nerf spell damage (the logs measured are from before Dec 16).
- Post-nerf sizes of several tooltip numbers (Wowhead's copy carries no date).

## In-game checks
1. Open the spellbook: is Shadow Protection rank 2 there, and does the trainer list rank 3 at 56? Report yes or no.
2. At 60, search the auction house for "Codex: Prayer": report the two prices.
3. On the first Ravus and Darlissa kill, if charmed, press Will of the Forsaken: report whether control returned.
4. On Kathris, target a Fragmented Soul and cast Shackle Undead once: report "shackled" or "immune".
5. On Onyxia, read the raid lockout panel afterwards: report the days until reset.

## Sources read
- `/tmp/src/wowsims-forever`: `sim/encounters/umbrinoth_ai.go`, `onyxia_ai.go`; `docs/evidence/EV-0317` (Dec 15-17),
  `EV-0294`, `EV-0287`, `EV-0297`; `assets/database/tooltips_extra.json`; `sim/core/spelldata/spells_auto_gen.go`. T, M.
- nether.wowhead.com/forever/tooltip/spell, item, npc: about 220 ids read Dec 25. T.
- wago.tools/db2/SpellCategories, SpellEffect, SpellName, build 1.60.1.71619 (Dec 24). T.
- foreverdb.net/spell/<id> (client build 71619) and its mirror of Blizzard posts: /news/post/forums-us-31276332
  (Dec 10), 31293259 (Dec 11), 31331033 (Dec 14), 31343771 (Dec 15), 31347239 and 31361305 (Dec 16), 31374554
  (Dec 17), 31387334 (Dec 18, nothing on raids). A through a mirror.
- method.gg/wow-forever/raids: all 23 boss pages (dates above; Onyxia Dec 10, Umbrinoth Dec 22, Wild King Dec 20,
  Sonya Dec 18); class-guides/holy-priest/bis-gear-and-stats (Dec 16). B.
- conquestcapped.com/guides/wow-forever: umbrinoth (Dec 22), sonya-darkhallow (Dec 22), the-wild-king (Dec 20),
  wow-forever-onyxias-lair-guide (Dec 19), wow-forever-barrow-deeps-guide (Dec 24). B.
- warcrafttavern.com/forever/guides/onyxias-lair (no date). B.
- Not readable today: www.wowhead.com Forever pages (403), icy-veins and skycoach (bot check), kami-labs boss pages
  (script-loaded). No WebFetch calls used.
