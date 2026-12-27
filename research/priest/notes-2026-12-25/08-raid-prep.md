# 08 Raid prep for a healing priest at 60 (beyond gear)

> **Corrected Dec 25 (second pass):** `research/endgame/README.md` lists what in this note was wrong or guessed. Where they differ, that page wins.

Researched Dec 25, 2026. Grades: A = Blizzard post or Forever tooltip (nether.wowhead.com/forever), B = Forever-specific
guide or database, C = forum, video or boosting-site text. "checked" = confirmed on an A source by this agent today;
"unchecked" = a guide says so and nothing primary confirms it.

**Limits of this pass.** The web-fetch budget (100 an hour, shared by all agents) ran out repeatedly, so about 30 pages
were read instead of the 60+ planned. Not read: any per-boss guide except Chillhowl (so the per-boss dispel list is
thin), method.gg's Holy priest consumables page (fetch failed), Wowhead's own raid or healer guides, the Horde Onyxia
attunement walkthrough (Blizzard's own step list was read instead), tooltips for Holy Candle, Prayer of Spirit,
Healthstone, Limited Invulnerability, the other four protection potions, Purification Potion and the EZ-Thro bombs.
Nothing below is filled in from Classic memory; where a Classic id was used to fetch a Forever tooltip, the tooltip
returned is what is recorded.

---

## 1. Confirmed facts (checked on an A source)

### 1a. Raids open now
| Fact | Source | Grade |
|---|---|---|
| Three raids, all opened Dec 9, 2026, level 60, weekly reset: **The Barrow Deeps (10 players, 8 bosses + a hidden 9th)**, **Hyjal Summit (20 players, 13 bosses)**, **Onyxia's Lair (40 players)** | Blizzard, "Raid Overview: Locations, Raid Sizes, and Attunement" (Oct 20), worldofwarcraft.blizzard.com/en-us/news/24303009 | A, checked |
| **There is no Molten Core in Forever right now.** No guide or Blizzard post read lists it. Roadmap per Warcraft Tavern: two more raids in spring (one 10, one 20), a pirate 10-player raid teased, Scarlet Enclave planned, a "revamped iconic raid" in summer | warcrafttavern.com/forever/guides/raids/ | B (roadmap unchecked) |
| Barrow Deeps and Hyjal Summit need **no attunement** | Blizzard post lists an attunement only for Onyxia; Warcraft Tavern says "no attunement" for both | A/B |
| Onyxia's Lair needs the **Drakefire Amulet in your bags** (not equipped) | Blizzard, same post | A, checked |
| Blizzard tells players to "build their fire resistance" for Onyxia; no number given | Blizzard, same post | A, checked |

### 1b. Onyxia attunement, Horde (Blizzard's own step list, grade A)
1. "Blood and Thunder" from Warlord Goretooth, Kargath (Badlands) → 2. "Warlord's Command" in Lower Blackrock Spire →
3. report to Eitrigg in Orgrimmar, then Thrall → 4. "For the Horde!": Warchief Rend Blackhand's head (the post says
Lower Blackrock Spire; Rend is an Upper Spire boss in every other source, so expect UBRS) → 5. "What the Wind Carries",
then Rexxar in Desolace, "The Champion of the Horde" → 6. "The Testament of Rexxar" to Myranda the Hag (Western
Plaguelands) → 7. "Oculus Illusions": Black Dragonspawn Eyes → 8. "Emberstrife" in Dustwallow Marsh (Amulet of Draconic
Subversion) → 9. four "The Test of Skulls" quests (Scryer, Somnus, Chronalis, Axtroz) → 10. "Ascension...": Dull
Drakefire Amulet back to Rexxar → 11. "Blood of the Black Dragon Champion": General Drakkisath, Upper Blackrock Spire →
12. Rexxar gives the Drakefire Amulet.
Needs: an LBRS run, at least one UBRS run with Rend and Drakkisath (two if the Rend step isn't done first), four dragon
kills in the open world (group), and a lot of flying between Desolace, Dustwallow and the Plaguelands.

### 1c. Tooltips confirmed today (nether.wowhead.com/forever/tooltip/...)
| Item or spell (id) | Forever tooltip | Stored-copy date | Note |
|---|---|---|---|
| Demonic Rune (item 12662) | Binds when picked up. Restores 900-1500 mana at the cost of 600-1000 life. **Cooldown 2 minutes.** Stack 20 | not shown | Kills lfcarry's "15-minute timer" claim |
| Whipper Root Tuber (item 11951) | Binds when picked up, requires 45. Restores 700-900 health, 2-minute cooldown. Stack 20 | Nov 17 | Exists in Forever. Stored before the Dec 1 "+25% healing from food and potions" hotfix, so the number may be higher now |
| Night Dragon's Breath (item 11952) | Binds when picked up, requires 45. Restores 394-456 mana and 394-456 health, 2-minute cooldown. Stack 20 | Nov 17 | Exists in Forever. Which cooldown group: UNKNOWN |
| Major Rejuvenation Potion (item 18253) | Requires 50. Restores 1440-1760 mana and health, 2-minute cooldown. Stack 5 | Sep 27 (pre-launch copy, may be stale) | Potion cooldown per guides |
| Greater Frost Protection Potion (item 13456) | Requires 48. Absorbs 1950-3250 frost damage, **lasts 2 minutes**, 2-minute cooldown. Stack 5 | Dec 15 | Confirms method.gg: protection potions are 2 minutes in Forever, not a pre-pull hour |
| Sacred Candle (item 17029) | Item level 60, stack 20, sells to a vendor for 2s 50c | not shown | Vendor buy price not on the tooltip (see unknowns) |
| Prayer of Fortitude (spell 21564) | 3400 mana, instant, requires level 60, **reagent: Sacred Candle**, +70 Stamina for 1 hour to party and raid members | Nov 23 | See next row |
| Codex: Prayer of Fortitude II (item 17414) | Rare, requires 60, Priest. Teaches Prayer of Fortitude (Rank 2): "Power infuses all party and raid members, increasing their Stamina by 70 for 1 hour." Sells for 1g 47s 50c. No bind line shown | not shown | **One cast covers the whole raid.** No bind line suggests it can be traded (unchecked) |
| Codex: Prayer of Shadow Protection (item 22393) | Rare, requires 60, Priest. Teaches Prayer of Shadow Protection (Rank 1): "Power infuses all party and raid members, increasing their Shadow resistance by 60 for 20 min." No bind line shown | Nov 13 | Raid-wide, 20 minutes. Reagent not shown on the item |
| Fear Ward (spell 6346) | Priest, requires level 20, 100 mana, 30 yd, instant, **3-minute cooldown, lasts 3 minutes**. "Wards the friendly target against Fear." No race restriction | Dec 1 | **All priests have it** (Undead included). Also trainer spell at 20 per warcraft.wiki.gg |

Already confirmed in the repository (research/coach-2026-12-14/priest-consumables.md, not re-fetched): Dark Rune 20520
(900-1500 mana for 600-1000 health, 2 min, rune group, tradeable), Major Mana 13444, Superior Mana 13443, Sage's Tea
249870, Lesser Mana Oil 20747, Greater Mageblood 250341, Greater Cleric's 250333, Flask of Distilled Wisdom 13511.

### 1d. World buffs
| Fact | Source | Grade |
|---|---|---|
| World buffs and Darkmoon fortunes **do not work in raids**: the Nov 23 hotfix text is that buffs "will still fall off when entering raid instances" | leprestore.com world-buffs guide (Dec 17) quoting the hotfix; icy-veins news Nov 9; conquestcapped; skycoach. Four sources agree; the Blizzard hotfix post itself was not opened | B (A at second hand) |
| Since Nov 23 they persist through zone changes and **into dungeons** | leprestore (Dec 17) | B, unchecked |

---

## 2. Guide claims, unchecked

### 2a. Protection potion by boss (conquestcapped.com raid-consumables, updated Dec 24; grade B; "about two to five per boss that needs one")
The table is for the whole raid; where it names the tank only, a healer needs none.

| Raid | Boss | Potion the guide names | Healer needs it? |
|---|---|---|---|
| Barrow Deeps | Chillhowl | Greater Frost (13456) | Yes if you stand in Blizzard to heal (method.gg: raid-wide Blizzard within about 35 yd; ranged may step out) |
| | Elder Tangleclaw | Greater Nature (13458) "or healing potions" | Optional |
| | Khalith the Dreadspinner | Greater Nature; Stoneshield for tank | Optional (poison; a priest can't cleanse poison) |
| | Well of Sorrow | Greater Frost **for the tank** | No. Destructoid (Dec 15) lists Frost for this boss without saying tank-only |
| | Amethrax | Greater Arcane (13461) ("crystals cannot be avoided", skycoach) | Yes, the best case for Arcane |
| | Del'lynar Songwood | Greater Arcane before orb soaks | Only if assigned to soak |
| | Ravus and Darlissa | Greater Shadow (13459) | Optional |
| | Sonya Darkhallow | Magic Resistance (9036) at pull, Greater Shadow when the Avatar appears | Optional |
| | Umbrinoth (hidden 9th) | Greater Fire (13457) | Later |
| Hyjal Summit | Bandalar, Ancient of Decay, Council of Thorns, The Wild King | Greater Nature | Nature is the Hyjal school: 4 of 13 bosses |
| | Time-Lost Battalion | Greater Fire or Greater Arcane by position | |
| | Kathris the Haunted | Greater Shadow | |
| | Anara Chillwind | Greater Arcane (lunar phase), Greater Shadow (umbral phase) | |
| | Elder Minderel | Greater Arcane | |
| | Sylvestris, Old Gloomlurker, Tracker Stillwind | Stoneshield (physical) | No |
| | Gharalis, Nythus | none (damage potion) | No |
| Onyxia | Onyxia | Greater Fire at phase 2 and again at phase 3 | Yes: 2 a kill |

Other resistance claims (all B, unchecked): Drakefire Amulet 15 Fire resistance; Fire Resistance Aura or Totem 60;
Juju Ember 15 Fire resistance for 10 min, soulbound, from Winterspring (Winterfall E'ko to Witch Doctor Mau'ari in
Everlook, needs Cache of Mau'ari; destructoid Dec 15), "stacks with raid buffs" (method.gg Dec 16); Flask of Chromatic
Resistance 25 all. Magic Resistance Potion (9036): 50 all resistances for 3 minutes, 10-29s (conquestcapped), does not
stack with a paladin aura or shaman totem (method.gg). No guide read asks for a resistance **gear** set for healers in
any of the three raids; Onyxia is the only place fire resistance is named, and for the tank first.
Price note (conquestcapped, EU+US scan): Nature is the dearest school (1-1.9g), Frost the cheapest (32-64s).

### 2b. Onyxia (warcrafttavern.com/forever/guides/onyxias-lair/, B, no date)
40 players, 8-12 healers. Phase 3 has Bellowing Roar (a fear): "Priests should rotate Fear Ward on the main tank",
shamans drop Tremor Totem. Phase 2 Fireball and Deep Breath, phase 3 Eruption are the fire damage. Forever: bosses
have no damage immunities and Onyxia can be taunted; "heavily nerfed during the first week".

### 2c. Priest duties
| Claim | Source | Grade |
|---|---|---|
| Prayer of Fortitude: level 48, from a Codex book (rank 1); Prayer of Shadow Protection: 56, Codex book; **Prayer of Spirit: 60, trainer**; Divine Spirit 30 trainer; Dispel Magic 18; Cure Disease 14; Abolish Disease 32; Shackle Undead 20; Mind Soothe 20; Fear Ward 20 (trainer, no race); Devouring Plague 20 trainer; Touch of Weakness 10 and Dark Sacrifice 20 are Undead quests | warcraft.wiki.gg/wiki/Priest_abilities_(Forever) | B. The Shadow Protection codex tooltip says "Requires Level 60", not 56: tooltip wins |
| Fear Ward, Cure Disease, Dispel Magic, Mind Soothe, Mana Burn, Shackle Undead are baseline for all specs | icy-veins Holy priest guide (updated Dec 14) | B |
| Priests cannot remove poisons or bleeds; carry **Powerful Anti-Venom (19440)** and **Surgical Tourniquet (255722)**; First Aid skill isn't needed to use them | icy-veins Holy priest consumables (Dec 12) | B, tooltips not fetched |
| Umbrinoth's Mark of Doom "must be dispelled or it kills the target; dispelling deals damage in a 3 m radius" (dispel type not given) | skycoach Barrow Deeps guide (modified Dec 22) | B |
| Ravus and Darlissa: "Love Crazed" players should be slowed and polymorphed (a charm; whether Dispel Magic clears it is not stated) | skycoach, same | B |
| Shackle Undead targets: Gharalis the Abyssal and Kathris the Haunted are Undead bosses (Undergrove wing of Hyjal); no guide read says Shackle is used on their adds | warcrafttavern Hyjal page (creature types only) | B, inference |

### 2d. Healer consumables per night (guides)
| Source (date) | What it says for healers |
|---|---|
| conquestcapped (Dec 24) | Per 3 hours with two wipes: Flask of Distilled Wisdom x2 (30-36g for two); Greater Cleric's x5; Greater Mageblood x5; Elixir of the Owl x5 (or Elixir of Sages for Spirit healers); Sage's Tea or Bat Hachee x12; Lesser Mana Oil 2 bottles (5 charges each, per the page); Major Mana Potion x10 (+ Major Mender's for heavy damage); Dark Runes "for progression". **Cost: cheap kit 2.6-3.9g; full kit without flask 19-26g; with two flasks 50-60g.** Protection potions extra |
| skycoach (updated Dec 18) | Three-hour progression checklist, all roles: flasks 2; primary elixirs 10-15; secondary 5-10; food 20-30; healing potions 5-10; mana potions 10-20; combat potions 5-10; protection potions 5-10; oils 6-10 applications; Dark or Demonic Runes 5-10; Heavy Runecloth Bandages 10-20. Reads as generous and partly stale (it still says "many Forever elixirs last 30 minutes") |
| icy-veins Holy (Dec 12) | Flask of Distilled Wisdom or Natural Swiftness; elixirs "Greater Mageblood, or Greater Cleric's with Owl, or Greater Intellect with Whale/Sages"; "reserve for difficult content due to cost"; Lesser Mana Oil "best choice and more affordable"; food: **Wicked Smoothie "best choice for Spirit and economical"**, Sage's Tea, Prehistoric Pulled Raptor; Kreeg's Stout Beatdown (Spirit, -5 Int); Gizzard Gum; Dark Rune "restores more mana than Demonic Rune" (the two tooltips show the same 900-1500) |
| method.gg Discipline (Dec 16, patch 1.60.1) | Distilled Wisdom, Natural Swiftness, Chromatic Resistance (Onyxia); Greater Cleric's, Greater Mageblood; Sages only for its 2% crit; "drink the first Major Mana at about 2,200 mana missing so the cooldown starts early"; runes on their own cooldown; Brilliant Mana Oil; Juju Ember |
| destructoid (Dec 15) | Distilled Wisdom, Greater Cleric's, Greater Mageblood, Sage's Tea, Major Rejuvenation listed for healers |

### 2e. Other unchecked claims
| Claim | Source | Grade |
|---|---|---|
| **Brilliant Mana Oil and Brilliant Wizard Oil cannot be made now** (recipes belong to Zul'Gurub, not open); use Lesser Mana Oil and Wizard Oil | conquestcapped (Dec 24) | B. Fits our own record: never on house 114. method.gg and skycoach still list Brilliant Mana Oil (recycled text) |
| Classic flasks are much cheaper since the Dec 11 recipe change: Distilled Wisdom 15-18g, Titans 14-18g | conquestcapped (Dec 24); skycoach (Dec 18) still says about 31.5g | B. Check house 114: our notes carry 28-39g |
| Gourmand (Legacy tree talent) doubles food buff duration to 30 minutes | conquestcapped, skycoach | B |
| Demonic Rune drops from Satyrs: Felwood Jadefire Run (52-54), Azshara Legashi Encampment (51-53), Dire Maul East, Blasted Lands Tainted Scar felguards | lfcarry (Dec 2) | C (boosting site, no drop rates) |
| Dark Rune drops in Scholomance from Necromancers, Dark Summoners and four of the six study bosses (Malicia, Polkelt, Ravenian, Lady Illucia Barov); also needed for quests (4 for Falrin Treeshaper, 4 for The Instigator's Enchantment) | magicgameworld (Dec 11-12) | C |
| Rune cooldown is also shared with "Lily Root" | lfcarry | C; the two Felwood plants' group is not stated anywhere read |
| Healthstones got +25% on Dec 8; healing potions, bandages and food +25% on Dec 1; drinks +25% mana | theclick.gg (updated Dec 10) | B |
| Healing-potion crafting moved to First Aid | theclick.gg | B |
| **EZ-Thro Mana Bomb (260818)** (silences, burns caster mana) and **EZ-Thro Thorium Grenade (260816)** (stun): Forever engineering items "anyone can use"; emergencies only because of threat | icy-veins Holy consumables (Dec 12) | B, tooltips not fetched |
| Purification Potion recommended for Barrow Deeps | skycoach | B |
| Limited Invulnerability Potion: immune to physical for 6 seconds, 49-82s; Free Action 7-38s | conquestcapped | B |
| Addons that "work in WoW Forever": VuhDo, HealKit, Grid2, HealBot Continued, Click Casting Tooltip, Decursive, Aptechka, SnapHeal, Forever Meter; **Details! is built into Forever**; Clique's Forever file arrived Nov 8; Cell has no Forever file; "Recount reads the combat log, which WoW Forever closes to addons" | rankedboost healing addons (Nov 9-10) | B, old; the combat-log claim would also limit boss mods and is worth a check |
| Mobalytics: use the game's own Mouseover Cast option and Raid-Style Party Frames | mobalytics healing for beginners (Oct 24, pre-launch) | B |
| Hyjal composition 2 tanks, 5 healers, 14 damage (adds to 21, the page's own slip); Barrow Deeps 2 tanks, 2-3 healers | warcrafttavern | B |
| Last four Barrow Deeps bosses are behind a door needing the Brooch of the Wardens (277136), built from fragments off the first five bosses plus The Watchers reputation (faction 2819) | warcrafttavern; skycoach; the repo's calendar.yaml has Blizzard's Dec 1 note | B/A |
| NA raid reset Tuesdays 7 AM PST | warcrafttavern | B |

---

## 3. Contradictions
| Topic | Side 1 | Side 2 | Better supported |
|---|---|---|---|
| Rune cooldown | lfcarry: Dark/Demonic share a "15-minute" timer | Tooltip 12662: 2 minutes; conquestcapped, skycoach: 2 minutes shared with Healthstones and mana gems | **2 minutes** (A) |
| Demonic Rune on the auction house | icy-veins: "both are buyable from players or the auction house" | Tooltip: binds when picked up | **Not buyable** (A). Keep it off the buy list |
| Dark vs Demonic mana | icy-veins: Dark restores more | Both tooltips: 900-1500 | Same (A) |
| Protection potion duration | skycoach: "shorter durations"; method: 2 min, no pre-potting | Tooltip 13456: lasts 2 minutes | 2 minutes (A). It is used during the fight on the potion cooldown, so each one costs a mana potion |
| Brilliant Mana Oil | method, skycoach, theclick list it as the healer oil | conquestcapped (Dec 24): can't be made; our house data: never listed | Not available now |
| Well of Sorrow frost | destructoid: Frost Protection | conquestcapped: for the tank | conquestcapped (newer, per-role) |
| Best healer food | icy-veins: Wicked Smoothie (+20 Spirit) "best" | conquestcapped, method, wowhead-derived notes: Sage's Tea (+44 healing) | Not settled by sources; settle with the stat-weight script. Both stack with Divine Spirit per the held rule |
| Stat elixir duration | skycoach: "many last 30 minutes" | Blizzard Dec 11 hotfix, conquestcapped Dec 16 note: 1 hour | 1 hour (A) |
| Flask of Distilled Wisdom price | skycoach about 31.5g; our notes 28-39g | conquestcapped Dec 24: 15-18g | Recheck on house 114 |
| Shadow Protection codex level | wiki: 56 | Tooltip: Requires Level 60 | 60 (A) |
| Rend Blackhand's location in the Horde chain | Blizzard post: Lower Blackrock Spire | Warcraft Tavern Onyxia page names UBRS for Drakkisath only; Rend's dungeon in Forever not confirmed | Unresolved: ask the guild or read the quest text |

Against "What we already hold": nothing is overturned. Additions: (a) the brief's raid list should read Barrow Deeps,
Hyjal Summit, Onyxia, with no Molten Core; (b) Elixir of Sages id 250338 and Whale 250348 both give the 2% crit, and
guides prefer **Owl** (250337) for healers since a raid's Arcane Intellect covers its Intellect the same way Divine
Spirit covers Whale's Spirit, so buy whichever is cheaper, as the list already says; (c) the shopping list's
"Hyjal's Snow Giants are frost" has no support in the boss table: Hyjal's school is Nature.

---

## 4. Unknown in Forever (not found in any Forever source read)
- Where Codex: Prayer of Fortitude (rank 1, level 48; id not confirmed), Codex: Prayer of Fortitude II (17414) and Codex:
  Prayer of Shadow Protection (22393) drop or are sold, and whether they are on the auction house. Search house 114.
- The reagent of Prayer of Spirit and of Prayer of Shadow Protection (Sacred Candle is confirmed only for Prayer of
  Fortitude rank 2), whether Prayer of Spirit is raid-wide, and whether **Holy Candle** is used by anything in Forever.
- Sacred Candle's vendor price (the tooltip gives only the 2s 50c sell-back).
- The cooldown group of Whipper Root Tuber and Night Dragon's Breath (potion, rune, or their own), and whether the
  Felwood "Corrupted Songflower / plant" cleansing quests work as before (the items exist; the way to get them was
  not read).
- Per-boss dispel lists (magic, disease, curse) for Barrow Deeps and Hyjal, and any boss fear besides Onyxia's.
- Mana trinkets from quests, and Forever-new on-use healer items other than the EZ-Thro bombs and Mender's potions.
- Whether a mage's Mana Gem can be traded to a priest (guides list it only on the rune cooldown).
- Whether the combat log is closed to addons (so whether a boss-timer addon exists at all).
- A Forever guide for 55-60 dungeon healing consumables: none found (section 5d is our own reading).
- Major Rejuvenation Potion's current numbers and price (tooltip copy is from Sep 27).

---

## 5. What this means for Edgarr (tricks, counts, budget)

### 5a. Reagents and books
- At 60 buy **Codex: Prayer of Fortitude II** if it is on the house, and stock **Sacred Candles: 20 (one stack) a
  night** is more than enough. One cast buffs the whole raid for an hour; a 3-hour night with wipes is about 3 casts
  plus rebuffs for the resurrected, and other priests share it. Budget 5-10 a night; the stack of 20 covers two nights.
- Prayer of Spirit comes from the trainer at 60 (wiki, B): train it before the first raid.
- Fear Ward: 3-minute cooldown and 3-minute duration, so one priest can keep it on one tank permanently. On Onyxia
  phase 3 that is the priest's named job.

### 5b. Per-night kit, in value order (2-3 hours; two nights a week)
| Tier | Item | Per night | Why / source |
|---|---|---|---|
| Budget (the 2.6-3.9g "cheap kit" class) | Sage's Tea | 6-8 (one per 15 min + wipes) | conquestcapped says 12 for 3 h with deaths; our list's 2 a night is too few for a 15-minute buff |
| | Lesser Mana Oil | 1-2 bottles | 30 min a charge; conquestcapped says 5 charges a bottle (unchecked; test) |
| | Superior Mana Potion | 4-6 | two-thirds of a Major's mana for well under half the price (our tooltips) |
| | Sacred Candle | 5-10 | section 5a |
| | Healthstone, mage Mana Gem if offered | free | rune cooldown |
| Standard | Greater Mageblood Elixir | 3 (1 an hour) + 1-2 for deaths | elixirs end on death; our list's 2 a night assumes no deaths |
| | Greater Cleric's Elixir | 3 + 1-2 | same |
| | Major Mana Potion | 4-6 on bosses | guides say 10; reports of healers "potting on cooldown" were before the Dec 10-16 nerfs |
| | Dark Rune | 3-5 | separate 2-min cooldown; costs 600-1000 health |
| | Protection potions | by boss, table 2a | Barrow Deeps first night: 1-2 Greater Frost (Chillhowl), 1-2 Greater Arcane (Amethrax); Nature only if the raid asks |
| Full | Elixir of the Owl or Whale/Sages (cheapest) | 3 | 2% crit only |
| | Flask of Distilled Wisdom | 1 (2 h, survives death) | only if house 114 really shows 15-18g |
| | Major Healing Potion, Powerful Anti-Venom, Surgical Tourniquet | 2 / 2 / 2 | poison and bleeds a priest can't remove |
- Free mana he can farm instead of buying Dark Runes: **Demonic Runes from Felwood satyrs (Jadefire Run)**, where he
  also loots Felcloth for Mooncloth. Same mana, same cooldown, binds on pickup. Drop rate unknown: count them in the
  addon log for an hour.
- Night Dragon's Breath (394-456 mana and health) and Whipper Root Tuber (700-900 health) are free Felwood items; they
  are only worth carrying if their cooldown is separate from potions and runes (test below).
- Each protection potion uses the potion cooldown, so on a mana-tight boss it costs a mana potion. Use it only where
  the damage is unavoidable (Amethrax, Chillhowl's Blizzard if healing from inside, Onyxia phases 2 and 3).

### 5c. Changes to suggest for `config/shopping.yaml` raid-week-1 (for the main session to weigh; not applied)
- Sage's Tea 4 → about 12-16 for two nights (cheap, about 10s each).
- Add Sacred Candle 20 (vendor) and "Codex: Prayer of Fortitude II" as a watch line.
- Add Greater Arcane Protection Potion 2 (Amethrax); change the Frost line's note to Chillhowl only; change the
  Nature note to "Hyjal (Bandalar, Ancient of Decay, Council of Thorns, Wild King) and Barrow Deeps spiders".
- Greater Fire Protection for Onyxia: 2 a kill, not 3; and Onyxia is a 40-player raid behind a long chain, so it
  stays "later".
- Brilliant Mana Oil watch line: note "not craftable until Zul'Gurub (conquestcapped, unchecked)".
- Demonic Rune watch line: remove (binds on pickup, confirmed on the tooltip); it is a farm, not a buy.
- Flask of Distilled Wisdom: re-price; if 15-18g holds on house 114 the "left out on price" reasoning weakens for
  progression nights.

### 5d. Dungeons at 55-60 (no Forever guide found; this is our reading of the same tooltips)
The leveling kit already covers it: Sage's Tea, Lesser Mana Oil, Lesser or Greater Mageblood, Greater/Superior Mana
Potions. Additions from this pass: world buffs **work in dungeons** (leprestore, B), so on a dungeon evening pick up
Warchief's Blessing if it fires while he is in a capital; carry 2 Powerful Anti-Venom for poison; Fear Ward the tank
on fear bosses; Shackle Undead in Scholomance and Stratholme. Scholomance runs also drop Dark Runes (C).

### 5e. World buffs, Horde side (for dungeons and farming only; all B from leprestore Dec 17, numbers "check the tooltip")
| Buff | Effect (guide) | How |
|---|---|---|
| Warchief's Blessing | +300 health, +15% attack and casting speed, 10 mana per 5 sec, 1 h | Someone hands Rend Blackhand's head to Thrall; since Dec 9 it reaches every capital (no longer the Barrens or Durotar). His own "For the Horde!" turn-in on the Onyxia chain fires it |
| Rallying Cry of the Dragonslayer | +10% crit, +140 attack power, +80 spell damage and healing, 2 h | Head of Onyxia handed in at a capital; reaches all capitals |
| Songflower Serenade | +5% crit, +15 all stats | Songflowers in Felwood |
| Dire Maul tribute | Fengus +200 AP and +115 spell damage/healing (halved Nov 23), Mol'dar +15% Stamina, Slip'kik +3% crit | Tribute run in Dire Maul North; end on death |
| Sayge's Dark Fortune | +10% to one stat or damage, or +25 resistances, 2 h (halved Nov 23) | Darkmoon Faire |
All fall off at the raid door. Warchief's Blessing cancels on death (Nov 17).

### 5f. Addons (rankedboost Nov 9-10, B; none tested by us)
Raid frames with click casting: VuhDo, Grid2 (+ Clique), HealBot Continued, or the Forever-made HealKit (spell-rank
control, which matters with the down-ranking penalty). Decursive for dispels. Details! is built in. The game's own
Mouseover Cast and Raid-Style Party Frames are the no-addon route.

---

## 6. In-game tests for Andrew
1. Felwood: eat a Night Dragon's Breath, then look at whether mana potions, Dark Runes and Whipper Root Tuber show a
   cooldown. Same with a Whipper Root Tuber. Settles the cooldown group.
2. Reagent vendor: price of Sacred Candle and whether Holy Candle is sold at all; priest trainer at 60: is Prayer of
   Spirit there, its reagent, and does its tooltip say "party and raid members".
3. Auction house search: "Codex: Prayer" (both Fortitude ranks and Shadow Protection), and their prices.
4. Lesser Mana Oil: does one bottle have 5 charges (conquestcapped) or 1.
5. Hover Major Rejuvenation Potion, Major Mana Potion and Healthstone on the house or in a link: current numbers after
   the Dec 1 and Dec 8 +25% hotfixes.
6. Wicked Smoothie vs Sage's Tea: character-sheet healing and Spirit with Divine Spirit up (feeds the stat-weight
   script; icy-veins and conquestcapped disagree).
7. Jadefire Run satyrs: Demonic Runes per hour from the addon log.
8. House 114 price of Flask of Distilled Wisdom now (15-18g claimed).
9. Quest log text of "For the Horde!": which dungeon holds Rend.
10. Does a boss-timer addon work at all (the "combat log closed to addons" claim)?
