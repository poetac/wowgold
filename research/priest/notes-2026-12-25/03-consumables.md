# 03 Consumables: Forever priest, Holy/healer and Shadow/caster (researched 2026-12-25)

## Read this first: what was and was not verified
- **The web-fetch budget ran out** (100 fetches an hour shared by all agents; three later attempts were refused). I got
  9 pages through: the Wowhead stacking guide, epiccarry (twice), leprestore, wowforever.be, icy-veins Discipline and
  Shadow, method.gg Shadow, rankedboost armor, and **one** tooltip (Elixir of Greater Defense, 13445).
- **Not read**: method.gg Holy priest (fetch error), icy-veins Holy priest, Wowhead's Dec 7 news post, Wowhead's
  priest class guides, warcrafttavern, skycoach, conquestcapped, raidfold, any Blizzard forum thread on stacking,
  and about 80 tooltips I had queued.
- So the tooltip column below has three states:
  - **T-now** = Forever tooltip fetched by me this session (only 13445).
  - **T-repo** = tooltip already checked by an earlier session and written in the repo
    (`research/coach-2026-12-14/priest-consumables.md`, `coach-2026-12-18/consumables-review.md`,
    `config/consumables.yaml` comments of Dec 25, or BRIEF.md). Not re-fetched today.
  - **UNCHECKED** = id and existence come from a guide or the house price file only; the effect number is NOT
    confirmed for Forever. Do not put a number in the addon for these until the tooltip is read.
- Prices are house 114, `latest_low` from `/home/user/research-out/prices.csv` (hourly 2026-12-25 03:16 UTC), one
  unit, copper shown as g/s. Its caveat applies: one cheap unit sets the low.
- Grades: A = Blizzard or game tooltip; B = Forever-specific guide/database; C = forum/comment/owner report.

## 1. Stacking rules: confirmed wording (all grade B unless said)

Sources read:
- **WH** = Wowhead "Consumables for Raiding Overview Guide", updated 2026/12/09, patch 1.60.1, by Serenal, tested
  with Wowsims ("who have tested this subject thoroughly").
  https://www.wowhead.com/forever/guide/consumables-elixirs-stacking-overview-guide
- **EC** = epiccarry, published Dec 11, updated Dec 13. https://epiccarry.com/blogs/wow-forever-consumables-stacking/
- **LP** = leprestore, published Dec 20. https://leprestore.com/guides/world-of-warcraft-forever/wow-forever-consumables-stacking/
- **WF** = wowforever.be raid consumables, undated. https://wowforever.be/guides/raid-consumables/
- **IV-D** = icy-veins Discipline consumables, updated Dec 12.
  https://www.icy-veins.com/wow-forever/discipline-priest-healer-pve-consumables-consumables
- **IV-S** = icy-veins Shadow consumables, updated Dec 1 (before the Dec 11 hotfix: stale on durations/prices).
  https://www.icy-veins.com/wow-forever/shadow-priest-ranged-dps-pve-consumables-consumables
- **MG-S** = method.gg Shadow enchants and consumables, updated Dec 4, patch 1.60.1 (enchants "Work In Progress").
  https://www.method.gg/wow-forever/class-guides/shadow-priest/enchants-and-consumables
- **RB** = rankedboost armor buffs, published Dec 10 (database page, no testing described).
  https://rankedboost.com/world-of-warcraft/forever/buffs/armor/

EC, LP and WF repeat WH's table almost item for item (same groups, same item order). Treat them as one source
(Wowhead + Wowsims testing), not four independent confirmations. No Blizzard post states the rules.

| # | Rule | Wording | Sources | Status |
| --- | --- | --- | --- | --- |
| 1 | No battle/guardian split | "Forever does not split elixirs into Battle and Guardian slots." (EC); "Forever has no Battle/Guardian split for elixirs." (LP); "Elixirs no longer split into battle and guardian: they stack as long as the stats differ." (WF). WH does not use the words; its table is "Elixirs/Juju: 1 per stat". | EC, LP, WF, WH table | B, agreed |
| 2 | Elixirs are one per **stat group** | "only the highest one counts" (WH); "only the stronger one counts" (LP) | WH, EC, LP | B, agreed |
| 3 | Class buff blocks the same-stat elixir | WH names only two: Intellect elixirs vs Arcane Intellect, Spirit elixirs vs Divine Spirit. "Intellect elixirs add nothing under Arcane Intellect, and Spirit elixirs add nothing under Divine Spirit." (EC). IV: "same **primary stat**" as a class buff does not stack; the elixir's other bonus (2% crit) still applies. | WH, EC, LP, IV-D, IV-S | B, agreed |
| 4 | Crit elixirs | One 2% crit group: Mongoose, Grizzly, Owl, Sages, Whale. "the 2% crit benefit does not stack, only the other effects" (IV-S). Crit still applies under AI / Divine Spirit. | WH, EC, IV | B |
| 5 | Spell Power group vs school groups | Spell Power group = Greater Arcane, Arcane, Lesser Arcane, Minor Arcane. School elixirs (Shadow, Nature, Fire, Holy, Frost Power) are a separate group: "one school elixir can sit on top of Greater Arcane Elixir" (EC); "works on top of Greater Arcane Elixir" (WF) | WH, EC, WF; IV-S and MG-S both list Greater Arcane AND Shadow Power together | B, agreed |
| 6 | Healing group | Greater Cleric's Elixir is the only item WH/EC list. Cleric's (250332), Lesser Cleric's (250331), Minor Cleric's (250330) exist on the house and are not listed; assumed same group. | WH, EC | B (lower tiers: inference) |
| 7 | Mana Regeneration group | Greater / plain / Lesser / Minor Mageblood **and Elixir of Wicked Regeneration** are one group. Wicked Regeneration is also in Health Regeneration with Troll's Blood. | WH, EC | B. Resolves the repo's Dec 14 assumption: same slot, confirmed by guide |
| 8 | Maximum Health group | Phalanx, Greater Fortitude, Fortitude, Lesser Fortitude, Minor Fortitude. "There is no Stamina elixir in Forever; Fortitude elixirs raise maximum health directly." (EC) | WH, EC | B |
| 9 | Armor group | Phalanx, Greater Defense. Phalanx sits in both Health and Armor: it "overwrites Greater Fortitude and Greater Defense, which stack with each other" (LP) | WH, EC, LP | B |
| 10 | Flask | "One. You can have one flask total." Stacks with every other category; flasks "persist through death" (LP). Natural flasks only work in Mount Hyjal, Hyjal Summit, Barrow Deeps. | WH, EC, LP | B |
| 11 | Food | One Well Fed. Dragonbreath Chili (12217) is its own buff and stacks with any Well Fed. Sage's Tea is listed as a **food** (Well Fed, Healing). Alterac Manna Biscuit (19301) is food, so it can be eaten alongside a mana drink. | WH, EC, LP, WF | B |
| 12 | Alcohol | One alcohol. "Alcohol can be stacked alongside food, elixirs, and raid buffs providing the same stat." (EC) | WH, EC, LP | B |
| 13 | Blasted Lands | "Only one can be active, and you can carry only one of each." (EC). IV-S: Ground Scorpok Assay "stacks with other bonuses". | WH, EC, IV | B |
| 14 | Weapon | "One oil or stone and one weapon imbue can be active on the same weapon." (EC). Oils "can't be applied to an off-hand" (WH): main hand or two-hander only. Wizard Oil stacks with a Warlock Spellstone (an imbue). Wizard Oil and sharpening stones "can't be used together on a weapon" (LP). | WH, EC, LP, WF | B |
| 15 | Scrolls | "Scroll of Strength IV and other scrolls no longer stack with elixirs or class buffs." (EC; same in IV-D, IV-S). WH does not cover stat scrolls. | EC, IV | B, not in WH |
| 16 | Juju | Follows the elixir stat groups. "Juju Power overwrites Greater Strength." Only Juju Power and Juju Might are listed; nothing on Juju Guile/Flurry (asked in WH comments, unanswered). | WH, EC | B |
| 17 | Potions | All potions share one 2-minute cooldown (mana, healing, Spellblasting, Mender's, protection, Discolored). | WH, EC, LP, IV | B (2 min is on tooltips per repo, A) |
| 18 | Rune group | Separate 2-minute cooldown: Healthstones, Dark Rune (20520), Demonic Rune (12662), mage mana gems, Whipper Root Tuber (11951), Night Dragon's Breath (11952), Thistle Tea (7676), Tea with Sugar (15723). | WH, EC, LP, WF | B |
| 19 | Explosives | Separate 1-minute cooldown (bombs, grenades, dynamite, sappers, Scroll of Greater Cryoblast 277499). | WH, EC | B |
| 20 | Stat elixirs last 1 hour | Dec 11 hotfix (Blizzard, us.forums.blizzard.com/en/wow/p/31293259). Greater Defense tooltip fetched today says "Increases armor by 450 for 1 hour". | A | A (already held) |

### The specific questions

| Question | Answer | Evidence | Confidence |
| --- | --- | --- | --- |
| Battle/guardian or per stat? | **Per stat group.** No battle/guardian split. | Rules 1-2 | B, all guides agree |
| Elixir of Greater Defense (13445) with Inner Fire? | **No guide addresses it.** Nothing contradicts the owner's in-game report that it works. The class-buff exclusion is written for Intellect and Spirit only (WH) or "the same primary stat" (IV); armor is not a primary stat, and Greater Defense is in its own Armor group with only Phalanx. RB lists Mark of the Wild, Devotion Aura and the elixirs with no conflict between them (its only armor conflict is Mark of the Wild vs the Enchanted Lute camp buff). | Owner in-game (C) + consistent with B rules | Probable. Confirm once on the character sheet (test 1) |
| Arcane Elixir + Elixir of Shadow Power both count? | **Yes.** Separate groups (rule 5). Both shadow guides list both. | WH, EC, WF, IV-S, MG-S | B, agreed. `consumables.yaml`'s "unchecked" note on Arcane Elixir can be upgraded to "guides say yes" |
| Cleric's + Mageblood + Intellect elixir together? | **Yes by the table**: Healing, Mana Regeneration and Intellect are three groups. IV-D recommends Greater Mageblood and Greater Cleric's and an Owl/Intellect elixir side by side. Intellect is lost under Arcane Intellect. | WH table, IV-D | B (no guide names the exact trio) |
| Elixir of Fortitude under Power Word: Fortitude? | **Probably works.** It is Maximum Health, not Stamina ("There is no Stamina elixir in Forever", EC), and the class-buff rule is per stat. No guide states it outright; WF's wording leaves it open. MG-S lists Greater Fortitude or Phalanx as a defensive elixir for a priest. | EC, WH group, MG-S | Inference, B-. **Contradicts what we hold** ("Stamina elixir under Fortitude" and the repo's "every Stamina elixir ... Lesser to Greater Fortitude: out"). Test 2 |
| Weapon oil with anything? | One oil **or** stone per weapon, plus one "weapon imbue" (shaman weapon, Warlock Spellstone). Oil is main hand only. | Rule 14 | B |
| Sharpening stone on the off-hand? | Not covered by any page read. WH only says oils cannot go on an off-hand. His off-hand is a held item (Opulent Scepter), so nothing applies there anyway. | - | UNKNOWN in Forever (moot for him) |
| Wizard Oil vs Mana Oil | Same slot (one oil per weapon). Guides: Wizard Oil for Shadow (IV-S, MG-S), Lesser Mana Oil top pick for a healer (IV-D). No guide read lists Brilliant Mana Oil or Brilliant Wizard Oil as obtainable now except WF naming Brilliant Wizard Oil (20749); neither is on house 114. | IV, MG, WF, prices.csv | B |
| Food vs "Tea" drinks | Sage's Tea is a Well Fed **food** entry in every guide, so it replaces other Well Fed food (holds with the repo tooltip: drink + Well Fed). "Tea with Sugar" and "Thistle Tea" are different: they sit on the rune cooldown. | WH, EC, WF | B |
| Alcohol | One at a time; stacks with food, elixirs and same-stat class buffs. Named: Rumsey Rum Black Label (21151, Stamina), Kreeg's Stout Beatdown (18284, Spirit, bind on pickup). | WH, EC | B |
| Blasted Lands | One at a time, one of each carried. Cerebral Cortex Compound (8423, Int), Gizzard Gum (8424, Spirit). | WH, EC | B |
| Scrolls | Stack with neither elixirs nor class buffs (stat scrolls). | EC, IV | B |
| Flask vs elixirs | Independent. One flask. | Rule 10 | B |
| Juju | Elixir stat groups. | Rule 16 | B |
| Runes / potions | Two separate 2-minute timers (rules 17-18). A mana potion and a Dark Rune can both be used in the same 2 minutes. | WH | B |
| New potion types | Spellblasting (spell damage, 6 tiers on the house: Minor 250932, Lesser 250933, plain 250934, Greater 250935, Superior 250936, Major 250937), Mender's (healing power, 6 tiers 250944-250949), Discolored Healing (heal then damage back), Frenzy (attack power), Caustic Smog 250951, Dragonfire 250953, Venomous Blood 250950, Elemental Purging 250954, Beast Slaying 250955, "Restored Mana Potion" 282013 and "Combat Mana Potion" 18841 (IV-S lists them; nothing else known). All on the potion timer. | WH, IV-S, prices.csv | B; effects mostly UNCHECKED |

## 2. Catalog

Columns: id / req level / effect / tooltip status / price now / role (H = Holy, S = Shadow) / note.

### 2a. Elixirs
| Item | id | Req | Effect | Tooltip | Price | Role | Group, note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Greater Mageblood Elixir | 250341 | 55 | 20 mp5, 1 h | T-repo | 62s | H (S minor) | Mana Regen. Every healer guide lists it |
| Mageblood Elixir | 20007 | 40 | 12 mp5, 1 h | T-repo | not on 114 | H | Mana Regen |
| Lesser Mageblood Elixir | 250340 | 25 | 6 mp5, 1 h | T-repo | 3.5s | H, S | Mana Regen. Best value mp5 |
| Minor Mageblood Elixir | 250339 | ? | 3 mp5 (repo mage kit) | T-repo (Dec 18) | 1.3s | - | Mana Regen |
| Elixir of Wicked Regeneration | 250336 | 55 | 9 health + 10 mana per 5 s, 1 h | T-repo | 75s | - | Mana Regen AND Health Regen: loses to Greater Mageblood. Skip |
| Greater Cleric's Elixir | 250333 | 55 | +40 healing, 1 h | T-repo | 27s | H | Healing |
| Cleric's Elixir | 250332 | 45 | +30 healing, 1 h | T-repo | 64s | H | Healing. Dearer than the Greater: only before 55 |
| Lesser Cleric's Elixir | 250331 | ? | ? | UNCHECKED | 8s | H | Healing (assumed). Read the tooltip: likely the value pick 52-54 |
| Minor Cleric's Elixir | 250330 | ? | ? | UNCHECKED | 1.6s | H | Healing (assumed) |
| Elixir of the Owl | 250337 | 55 | +25 Int, +2% crit, 1 h | T-repo | 1g 18s | H, S | Intellect + Crit groups. Int lost under Arcane Intellect, crit kept |
| Elixir of the Whale | 250348 | 55 | +25 Spirit, +2% crit, 1 h | T-repo | 1g 16s | H, S | Spirit + Crit. Spirit lost under his own Divine Spirit: 2% crit only |
| Elixir of Sages | 250338 | 55 | +25 Spirit, +2% crit | T-repo | 1g 37s | - | Same as Whale, dearer |
| Elixir of the Mongoose | 13452 | ? | Agility + 2% crit (guides put it in the one 2% crit group "all equivalent for crit", IV-S) | UNCHECKED | 30s | S?, H? | **If its crit is spell crit too, it is the 2% crit for a quarter of the Owl's price.** Read the tooltip before buying (test 4) |
| Elixir of the Sages | 13447 | 38 | +18 Int and Spirit, 1 h | T-repo | 31s | leveling only | Int and Spirit groups. Spirit half always lost (Divine Spirit) |
| Elixir of Greater Intellect | 9179 | 37 | +25 Int, 1 h | T-repo | 26s | leveling, no mage | Intellect |
| Elixir of Intellect | 250354 | ? | ? | UNCHECKED | 8s | leveling | Intellect |
| Elixir of Lesser Intellect | 250353 | ? | ? | UNCHECKED | 5.7s | - | Intellect |
| Elixir of Greater Spirit / Spirit / Lesser / Minor | 250347 / 250346 / 250345 / 250344 | 55 / ? | +18 Spirit (Greater, T-repo); others unchecked | mixed | 38s / 10s / 4s / 1.4s | never | Blocked by Divine Spirit |
| Greater Arcane Elixir | 13454 | ? (repo mage kit: from 47) | +35 spell damage, 1 h (repo mage kit note, Dec 18) | T-repo (Dec 18, value as noted in yaml) | 82s | S | Spell Power group. Does it add healing? UNCHECKED |
| Arcane Elixir | 9155 | 37 (yaml) | +20 spell damage, 1 h | T-repo (Dec 25 yaml) | 29s | S | Spell Power |
| Lesser Arcane Elixir | 250342 | 25 (yaml) | +15 spell damage, 1 h | T-repo (Dec 18) | 5.8s | S | Spell Power. **Value pick: 15 for 6s vs 20 for 29s** |
| Minor Arcane Elixir | 247754 | ? | +5 spell damage | T-repo (Dec 18) | 0.4s | - | Spell Power |
| Elixir of Shadow Power | 9264 | 40 (yaml) | +40 Shadow damage, 1 h | T-repo (Dec 25 yaml) | 45s | S | School group: stacks with an Arcane Elixir |
| Elixir of Holy Power | 21546 | 40 | +40 Holy damage (no healing) | T-repo | 34s | Holy DPS only (Smite) | School group. WH files it "under Fire". Not a healing item |
| Elixir of Greater Defense | 13445 | 43 | "Increases armor by 450 for 1 hour." ilvl 53 | **T-now** | 7s | H, S | Armor. Owner: works with Inner Fire. (RB: renamed from Elixir of Superior Defense) |
| Elixir of Defense / Lesser / Minor | 8951 / 3389 / 5997 | 29 / 16 / 1 (RB) | +250 / +150 / +50 armor, 1 h (RB) | UNCHECKED (RB only) | 2.7s / 4.3s / 5c | - | Armor |
| Elixir of Greater Fortitude | 250335 | ? | + max health (amount not read) | UNCHECKED | 27s | H, S survival | Max Health |
| Elixir of Fortitude | 250334 | ? | + max health (amount not read) | UNCHECKED | 16s | H, S survival | Max Health |
| Elixir of Lesser / Minor Fortitude | 3825 / 2458 | ? | ? | UNCHECKED | 6s / 1.5s | - | Max Health |
| Elixir of the Phalanx | 250329 | 55 (RB) | +500 armor and +400 max health (RB, Dec 10: "30 minutes", pre-hotfix) | UNCHECKED (RB only) | 41s | tank item | Occupies both Armor and Health groups |
| Major Troll's Blood Elixir | 20004 | ? | health regen (MG-S lists it) | UNCHECKED | - | - | Health Regen. Not needed |

### 2b. Flasks (one at a time; persists through death, LP)
| Item | id | Req | Effect | Tooltip | Price | Role |
| --- | --- | --- | --- | --- | --- | --- |
| Flask of Distilled Wisdom | 13511 | 50 | +2,000 max mana, 2 h | T-repo | 15g 00s (7-day median 19g 79s) | H |
| Flask of Supreme Power | 13512 | ? | spell damage (amount not read) | UNCHECKED | 15g 00s (median 19g) | S. "Our best option, by far" (IV-S) |
| Flask of Natural Swiftness | 274276 | 55 | +30 Stamina, 2% haste in Hyjal and Barrow Deeps, 2 h | T-repo | 35g 64s | H alt (IV-D) |
| Flask of Natural Aggression | 274274 | ? | ? | UNCHECKED | 32g | S alt; IV-S (Dec 1): "about a fifth of the damage gain" of Supreme Power |
| Flask of Natural Accuracy / Precision | 274273 / 274275 | ? | ? | UNCHECKED | 25g / 24.8g | - |
Flask prices have fallen since Dec 14 (Distilled Wisdom about 34g then, 15g now).

### 2c. Food and drink (one Well Fed; every cooked food +5% kill XP per what we hold)
| Item | id | Req | Effect | Tooltip | Price | Role |
| --- | --- | --- | --- | --- | --- | --- |
| Sage's Tea | 249870 | 45 | 3,525 mana over 30 s; Well Fed +44 healing 15 min | T-repo | 9.7s | H best |
| Sunny Tea | 249869 | 35 | 2,394 mana; +33 healing | T-repo | 17.8s | - (dearer and weaker than Sage's) |
| Triage Tea | 249868 | 25 | 1,679 mana; +22 healing | T-repo | 6.5s | - |
| Peace Tea / Royal Tea / Root Tea | 249865 / 249866 / 249867 | ? | ? | UNCHECKED | 2s / 1.7s / 3.9s | lower tea tiers; effects unknown |
| Wicked Smoothie | 249876 | 45 | 3,525 mana; Well Fed +20 Spirit | T-repo | 16.8s | H alt. Food Spirit DOES stack with Divine Spirit |
| Calcified / Spicy / Slimy / Venomous Smoothie | 249874 / 249875 / 249872 / 249871 | ? | ? | UNCHECKED | 5.4s / 39s / 1.4s / 3.8s | unknown |
| Prehistoric Pulled Raptor | 250075 | 45 | health; +20 Int | T-repo | 9s | IV-D's top healer food ("Intellect") |
| Bat Hachee | 250067 | 45 | health; +20 Int | T-repo | 8.5s | same effect, cheaper |
| Soaring Pamplona | 250066 | ? | Intellect (WH) | UNCHECKED | - | - |
| Lobster Stew | 13933 | 45 (yaml) | Well Fed +28 spell damage 15 min | T-repo (Dec 25) | 5s | S best |
| Baked Salmon | 13935 | ? | +28 spell damage | T-repo (Dec 25) | 7s | S, same as Lobster Stew |
| Spotted Yellowtail | 6887 | ? | +22 spell damage | T-repo (BRIEF) | 1s (median 0.25s) | S value |
| Nightfin Soup | 13931 | 35 | +22 spell damage (not mp5) | T-repo | 1s | S value |
| Grilled Squid / Hot Smoked Bass | 13928 / 13929 | ? | "+1% crit chance" (IV-S, second tier for DPS) | UNCHECKED | 1.7s / - | S alt |
| Sagefish Delight / Smoked Sagefish | 21217 / 21072 | ? | ? in Forever (Classic's mp5 food; Nightfin changed, so do not assume) | UNCHECKED | 2s / 1.3s | read tooltip |
| Dragonbreath Chili | 12217 | ? | own buff, stacks with Well Fed (fire breath proc; amount not read) | UNCHECKED | 28.6s | luxury |
| Alterac Manna Biscuit | 19301 | ? | food+drink, counts as food | UNCHECKED | - | - |
| Enriched Manna Biscuit | 13724 | ? | ? | UNCHECKED | 12s | - |
| Sweetpaw Jam | 267341 | 55 | Well Fed, +5% kill XP, 15% run speed in Hyjal (yaml) | T-repo | 5.3s | Hyjal questing |
| Morning Glory Dew | 8766 | 45 | plain water | T-repo | 4.4s | both |
| Rumsey Rum Black Label | 21151 | ? | alcohol, Stamina (amount not read); stacks with Fortitude | UNCHECKED | 12.8s | raid survival, optional |
| Kreeg's Stout Beatdown | 18284 | ? | alcohol, Spirit (+25 per repo), bind on pickup (Dire Maul) | T-repo | not sold | H raid, free if farmed |

### 2d. Weapon oils (main hand only; one oil per weapon; 30 min)
| Item | id | Req | Effect | Tooltip | Price | Role |
| --- | --- | --- | --- | --- | --- | --- |
| Brilliant Mana Oil | 20748 | 45 | 15 mp5, +30 healing | T-repo | not on 114 | H best if he can make it (Enchanting 300; formula source in Forever UNKNOWN) |
| Lesser Mana Oil | 20747 | 40 | 10 mp5, +20 healing | T-repo | 14s | H (IV-D top pick) |
| Minor Mana Oil | 20745 | 20 | 5 mp5, +10 healing | T-repo | 5s | - |
| Brilliant Wizard Oil | 20749 | ? | ? (named only by WF) | UNCHECKED | not on 114 | S best if it exists for players now |
| Wizard Oil | 20750 | 40 | +24 spell damage and healing | T-repo | 55s (median 35s) | S (IV-S, MG-S) |
| Lesser Wizard Oil | 20746 | 30 | +16 spell damage and healing | T-repo (yaml) | 10.7s | S value. He can craft it (Enchanting 200) |
| Minor Wizard Oil | 20744 | ? | ? | UNCHECKED | 2.5s | - |
| Shadow Oil / Frost Oil | 3824 / 3829 | ? | proc damage; "scale with spell power" (WH) vs "fixed damage" (WF) - sources disagree | UNCHECKED | 20s / 27s | melee item, not for a caster |

### 2e. Potions (one shared 2-minute timer)
| Item | id | Req | Effect | Tooltip | Price | Role |
| --- | --- | --- | --- | --- | --- | --- |
| Major Mana Potion | 13444 | 49 | 1,350-2,250 mana | T-repo | 84s | H raid |
| Superior Mana Potion | 13443 | 41 | 900-1,500 mana | T-repo | 31s | H value |
| Greater Mana Potion | 6149 | 31 | 700-900 mana | T-repo | 1.6s | both, leveling |
| Major Mender's Potion | 250949 | 55 | +88 healing for 30 s | T-repo | 50s | "weaker than a mana potion for most healers" (WF). Skip |
| Greater Mender's Potion | 250947 | 35 | +44 healing for 30 s | T-repo | 0.4s | costs nothing, but burns the potion timer |
| Superior / plain / Lesser / Minor Mender's | 250948 / 250946 / 250945 / 250944 | ? | ? | UNCHECKED | 23s / 35s / 8s / 2.5s | - |
| Major Spellblasting Potion | 250937 | ? | spell damage for a short time (amount not read) | UNCHECKED | 75s | S raid: "usually prioritize" (MG-S), first offensive potion (IV-S) |
| Superior Spellblasting Potion | 250936 | ? | ? | UNCHECKED | 50.5s | S |
| Greater / plain / Lesser / Minor Spellblasting | 250935 / 250934 / 250933 / 250932 | ? | a low tier is "+11 spell damage for 30 sec" (repo Dec 18, tier not named) | UNCHECKED | 10.9s / 10s / 0.5s / 0.9s | S leveling: not worth the timer |
| Potion of Elemental Purging | 250954 | ? | "against elementals" (MG-S) | UNCHECKED | 65.5s | S situational |
| Caustic Smog Potion | 250951 | ? | damage potion | UNCHECKED | 75s | S situational (IV-S) |
| Dragonfire Potion | 250953 | ? | "on mass aoe" (MG-S) | UNCHECKED | 65s | situational |
| Major Rejuvenation Potion | 18253 | ? | health + mana | UNCHECKED | 1g 30s | - |
| Restored Mana Potion / Combat Mana Potion | 282013 / 18841 | ? | ? (IV-S "resource potions") | UNCHECKED | - | unknown |
| Major Healing Potion | 13446 | 55 (yaml) | 1,313-2,188 health | T-repo | 22s | both |
| Superior Healing Potion | 3928 | 35 | 875-1,125 health | T-repo | 2.4s | both, leveling |
| Major / Superior Discolored Healing | 241650 / 247242 | 60 / 35 | big heal, 75% returned as poison or disease | T-repo | 22s / 18.6s | skip |
| Greater Shadow / Arcane / Nature / Fire / Frost Protection | 13459 / 13461 / 13458 / 13457 / 13456 | ? | absorb | UNCHECKED | 80s / 50s / 95s / 43s / 25s | both, per boss |
| Magic Resistance Potion | 9036 | ? | resistances; does not stack with aura/totem (method.gg Holy per repo, one source) | UNCHECKED | 7.5s | skip in raid |
| Limited Invulnerability Potion | 3387 | ? | "Works like BoP, prevents aggro while it is active" (MG-S) | UNCHECKED | 72.5s | S threat tool |
| Free Action Potion | 5634 | ? | - | UNCHECKED | 8.9s | situational |

### 2f. Rune group (separate 2-minute timer)
| Item | id | Effect | Tooltip | Price | Note |
| --- | --- | --- | --- | --- | --- |
| Dark Rune | 20520 | 900-1,500 mana for 600-1,000 health | T-repo | 1g 40s | tradeable |
| Demonic Rune | 12662 | same job (guides: interchangeable) | UNCHECKED | bind on pickup | Dire Maul / overworld demons |
| Night Dragon's Breath | 11952 | health + mana (amounts not read) | UNCHECKED | free (Felwood) | on the rune timer in Forever |
| Whipper Root Tuber | 11951 | health | UNCHECKED | free (Felwood) | rune timer |
| Tea with Sugar | 15723 | health + mana | UNCHECKED | - | rune timer (not a Well Fed tea) |
| Healthstone | 5509 | health | - | warlock | rune timer |

### 2g. Scrolls, Blasted Lands, other
| Item | id | Effect | Tooltip | Price | Note |
| --- | --- | --- | --- | --- | --- |
| Scroll of Intellect IV / Spirit IV / Stamina IV / Protection IV | 10308 / 10306 / 10307 / 10305 | Protection IV +240 armor 30 min, level 45 (RB); others not read | UNCHECKED | 4.9s / 2.3s / 12s / 2.5s | Stat scrolls stack with neither elixirs nor class buffs: Spirit, Stamina useless to him; Intellect only with no mage and no Int elixir. Whether Protection (armor) stacks with Inner Fire or Greater Defense: UNKNOWN |
| Scroll of Imbue Manablade / Spark / Quickening / Accuracy / Precision / Striking ... | 277498 / 277489 / 277495 / 277494 / 277502 / 277486 | not read | UNCHECKED | 75c to 6s | Forever-new "imbue" scrolls. The repo calls the Flame ones "mage-only staff imbues". Whether a priest can use any (Manablade?) is UNKNOWN: read the tooltips in game (test 6). If usable, an imbue stacks with an oil (rule 14) |
| Scroll of Cat / Frog / Rat Familiar | 277493 / 277483 / 275069 | Frog: +6 Int for an hour (repo) | partly T-repo | 39.6s / 2.9s / 75c | class limit unknown |
| Cerebral Cortex Compound | 8423 | Int, Blasted Lands quest | UNCHECKED amount | not sold | IV-D main Blasted Lands pick; MG-S lists it for Shadow |
| Gizzard Gum | 8424 | Spirit | UNCHECKED amount | not sold | H alt |
| Surgical Tourniquet | 255722 | First Aid (IV-D mentions) | UNCHECKED | - | new Forever First Aid item |
| Powerful Anti-Venom | 19440 | cure poison | UNCHECKED | - | a priest cannot cure poison |
| EZ-Thro Mana Bomb | 260818 | Engineering bomb usable by anyone? (IV-D lists for a priest) | UNCHECKED | - | 1-minute explosives timer |

## 3. Best and best-value per slot

Value figures use only T-repo/T-now numbers. "Raid" assumes a mage (Arcane Intellect) and his own Divine Spirit,
Fortitude and Inner Fire.

### Holy / healer
| Slot | Best | Best value | Tier at 60 raid | 52-60 dungeons |
| --- | --- | --- | --- | --- |
| Food | Sage's Tea +44 healing, 9.7s (IV-D prefers Pulled Raptor +20 Int, 9s; settle it with the stat-weights script) | Sage's Tea (also his drink) | must-have | yes |
| Weapon oil | Brilliant Mana Oil if obtainable (15 mp5 +30 healing) | Lesser Mana Oil 14s | must-have | yes |
| Flask | Flask of Distilled Wisdom 15g | none | luxury | no |
| Elixir: mana regen | Greater Mageblood 62s (20 mp5 = 3.1s per mp5) | Lesser Mageblood 3.5s (6 mp5 = 0.6s per mp5) | must-have (Greater) | Lesser |
| Elixir: healing | Greater Cleric's 27s (+40 = 0.7s per point) | same; before 55 read Lesser Cleric's tooltip (8s) | must-have, cheap | optional |
| Elixir: crit | Owl or Whale 1g 16s for 2% crit only | Mongoose 30s IF its crit covers spells (unchecked) | luxury | no |
| Elixir: intellect | none in raid (mage) | Elixir of Greater Intellect 26s only with no mage | skip in raid | optional solo |
| Elixir: armor | Greater Defense 7s (+450) | same | cheap extra | cheap extra |
| Elixir: health | Greater Fortitude 27s (amount unchecked) | Fortitude 16s | optional, after test 2 | no |
| Potion | Major Mana 84s | Superior Mana 31s (two thirds of the mana for 37% of the price); Greater Mana 1.6s leveling | must-have | Greater Mana |
| Rune | Dark Rune 1g 40s / Demonic Rune (free, farmed) | Night Dragon's Breath (free, Felwood; amounts unchecked) | Dark Rune: luxury at his gold | no |
| Alcohol / Blasted Lands | Kreeg's (+25 Spirit, stacks with Divine Spirit), Cerebral Cortex Compound | both free, farmed | luxury (time) | no |

### Shadow / caster DPS
| Slot | Best | Best value | Tier at 60 raid | 52-60 questing |
| --- | --- | --- | --- | --- |
| Food | Lobster Stew 5s or Baked Salmon 7s (+28) | Spotted Yellowtail / Nightfin Soup 1s (+22): 6 less damage for a fifth of the price | must-have | Yellowtail (he holds 42), then Nightfin |
| Weapon oil | Wizard Oil 55s (+24 = 2.3s per point) | Lesser Wizard Oil 10.7s (+16 = 0.67s per point), craftable | must-have (Wizard) | Lesser Wizard |
| Flask | Flask of Supreme Power 15g | none | luxury | no |
| Elixir: school | Elixir of Shadow Power 45s (+40 = 1.1s per point) | same: best spell power per silver of any raid elixir | must-have | optional for hard elites |
| Elixir: spell power | Greater Arcane 82s (+35 = 2.3s per point) | Lesser Arcane 5.8s (+15 = 0.4s per point); Arcane Elixir 29s (+20) is the worst value of the three | Greater Arcane: worth it | Lesser Arcane |
| Elixir: crit | Owl / Whale 1g 16s (2% crit) | Mongoose 30s if confirmed | luxury | no |
| Elixir: mana regen | Greater Mageblood (IV-S: minor, only if running dry) | Lesser Mageblood 3.5s | optional | Lesser |
| Elixir: armor / health | Greater Defense 7s; Greater Fortitude 27s (MG-S defensive list) | Greater Defense | cheap extra | Greater Defense for elites |
| Potion | Major Spellblasting 75s (effect unchecked) | Major Mana 84s when mana is the limit; none while leveling beyond Greater Mana | worth it only once the tooltip is read | Greater Mana |
| Rune | Dark / Demonic Rune (Shadow runs dry on long fights) | Night Dragon's Breath | optional | no |
| Blasted Lands | Cerebral Cortex Compound (MG-S) | free | luxury | no |

Order to buy for Shadow by spell power per silver (checked numbers): Yellowtail/Nightfin (+22 for 1s per 15 min),
Lesser Arcane (+15 for 5.8s per hour), Lesser Wizard Oil (+16 for 10.7s per 30 min), Shadow Power (+40 for 45s per
hour), Lobster Stew (+6 more for 4s per 15 min), Wizard Oil (+8 more for 44s per 30 min), Greater Arcane (+20 more
than Lesser for 76s per hour).

## 4. Guide claims still unchecked
- Mongoose/Grizzly 2% crit counts for spells (IV-S "all equivalent for crit"). Tooltip not read.
- Major Spellblasting amount and duration; all Mender's/Spellblasting lower tiers.
- Flask of Supreme Power amount; Greater Arcane +35 (repo note only); whether Arcane elixirs add healing.
- Phalanx +500 armor / +400 health and its duration (RB Dec 10 says 30 min; the hotfix made stat elixirs 1 h).
- Scroll of Protection IV +240 armor (RB).
- Natural Aggression/Accuracy "about a fifth of the damage gain" of Supreme Power (IV-S, Dec 1).
- Brilliant Wizard Oil / Brilliant Mana Oil availability to players now.
- IV-D's food order (Pulled Raptor Int above Sage's Tea healing): no math shown.
- Lesser/Minor Cleric's, Elixir of Intellect, Greater/plain Fortitude amounts.

## 5. Contradictions
| Topic | Side A | Side B | Better supported |
| --- | --- | --- | --- |
| "Stamina elixir under Fortitude" (what we hold; repo: all Fortitude elixirs out) | Repo Dec 14, BRIEF | EC: "There is no Stamina elixir in Forever; Fortitude elixirs raise maximum health directly"; WH group is "Max Health"; class-buff rule named only for Int and Spirit | **B.** The held claim rests on Classic's naming. Health elixirs most likely work under PW:Fortitude. Needs test 2 |
| Wicked Regeneration vs Mageblood (repo: "assumed same slot") | - | WH/EC: both in Mana Regeneration | Confirmed same slot (B) |
| Arcane Elixir beside Shadow Power (yaml: "unchecked") | - | WH/EC/WF/IV-S/MG-S | Stack (B) |
| Shadow Oil / Frost Oil | WH: "scale with spell power" | WF: "fixed damage" | WH (tested, dated). Irrelevant to a caster |
| method.gg Shadow "Elixir Of The Mongoose" | name says Mongoose | its link is item 250337, Elixir of the Owl | The page is sloppy (Dec 4, pre-raid); meant a 2% crit elixir |
| Healer food | IV-D: Pulled Raptor (Int) first | WF, WH table, repo: Sage's Tea (healing) | Undecided: run the stat weights |
| Phalanx duration | RB: 30 min (Dec 10) | Blizzard Dec 11: stat elixirs 1 h | Blizzard, but re-read the tooltip |
| Staff imbue vs oil (repo Dec 18 assumption: same slot) | repo | WH: "Weapon imbue: 1 per weapon, stacks with oil/stone" | WH, if the mage scrolls count as an imbue (unchecked) |

Recycled-Classic check: WH, EC, LP, WF, IV all name Forever-only items (Owl, Whale, Phalanx, Spellblasting, Natural
flasks, Sage's Tea), so they are Forever-specific. MG-S is thin and pre-raid.

## 6. Unknown in Forever
- Whether Mark of the Wild (stats, armor) blocks Intellect/Spirit/armor elixirs. No source read covers it.
- Whether Inner Fire, Devotion Aura or Scroll of Protection conflict with armor elixirs (only the owner's report).
- Whether Blessing of Wisdom or Mana Spring conflict with Mageblood (asked in WH comments, unanswered).
- Off-hand stones; any priest-usable imbue scroll.
- Juju Guile / Flurry; Darkmoon fortunes vs consumables.
- Where Brilliant Mana / Wizard Oil formulas come from now.
- Any Blizzard statement of the rules (none found; not all forums read).

## 7. Tricks and min-max details
- **Two timers**: a mana potion and a Dark/Demonic Rune (or free Night Dragon's Breath) in the same 2 minutes.
- **Shadow Power before Arcane**: 40 shadow damage for 45s beats 35 for 82s, and they stack, so the second elixir
  is the Arcane one. While leveling, Lesser Arcane at 6s is the cheap half.
- **Cheap 2% crit**: the crit group includes Mongoose (30s) and Grizzly (95s). If the Mongoose tooltip's crit is not
  melee-only, never buy Owl/Whale in a raid (their Int/Spirit is dead under Arcane Intellect/Divine Spirit).
- **Food and alcohol and Blasted Lands dodge the class-buff rule**: Wicked Smoothie Spirit, Kreeg's, Gizzard Gum and
  Cerebral Cortex all add on top of Divine Spirit / Arcane Intellect; the same stat from an elixir or scroll does not.
- **Greater Defense at 7s** is the cheapest survivability on the house, and Health (Fortitude) is a separate group
  that stacks with it. Phalanx replaces both: never drink it with either.
- **Sage's Tea is drink and food at once**: it replaces water in a dungeon, so its real cost is about 5s over
  Morning Glory Dew.
- **Dragonbreath Chili** is a second food-type buff on top of Well Fed (28.6s; luxury).
- **Flasks persist through death** (LP); elixirs presumably do not (not stated).
- **Greater Mender's Potion costs 0.4s** (+44 healing for 30 s) but locks out a mana potion for 2 minutes: only for
  a burst-healing phase when mana is fine.
- Cleric's Elixir (64s) costs more than Greater Cleric's (27s): at 52-54 skip it or check Lesser Cleric's.
- Swap sets by spec with one oil each: the oil is on the weapon, so a Mana Oil stays on in Shadow. Oil the weapon
  for the spec he will spend the next 30 minutes in.

## 8. In-game tests Andrew should run (each is a look at the character sheet before and after)
1. Inner Fire up, note armor; drink Elixir of Greater Defense: armor should rise by exactly 450. Then recast Inner
   Fire and check that neither buff fell off.
2. Power Word: Fortitude up, note max health; drink an Elixir of Fortitude (16s): does health rise by the tooltip
   amount? Then Greater Defense on top: both buffs should stay (separate groups).
3. Arcane Elixir (or Lesser) then Elixir of Shadow Power: shadow spell damage on the sheet should rise by both.
4. Read the Elixir of the Mongoose tooltip in the auction house: "critical strike" in general, or melee? If
   general, drink one and watch spell crit.
5. Lesser Mageblood then any Cleric's Elixir with Sage's Tea and Lesser Mana Oil on: healing and mp5 should show all
   four.
6. Shift-click the Scroll of Imbue Manablade / Spark tooltips in the auction house: class restriction and effect.
7. Auction-house tooltips to read and report (not fetched today): Lesser Cleric's Elixir, Elixir of Intellect,
   Elixir of Greater Fortitude, Major and Superior Spellblasting Potion, Flask of Supreme Power, Greater Arcane
   Elixir (does it say healing?), Sagefish Delight, Rumsey Rum Black Label.
8. With a druid in a group: does Mark of the Wild remove or blunt an Intellect elixir or Greater Defense?

## 9. Suggested changes to `config/consumables.yaml` (for the owner to decide; nothing edited)
- Arcane Elixir note: drop "unchecked", say guides agree it stacks with Shadow Power; and prefer **Lesser Arcane
  Elixir** (6s) as the leveling line, Arcane Elixir is poor value.
- Add **Elixir of Greater Defense** (7s, from 43) as a cheap line for both specs.
- Shadow food: Nightfin Soup (1s, +22) after the Yellowtail runs out, Lobster Stew for dungeons/raids.
- Cleric's Elixir 45-54 at 64s is dearer than Greater Cleric's at 55: keep it tier 4 or drop it.
- Raid list at 60: Greater Mageblood + Greater Cleric's + Sage's Tea + Lesser Mana Oil + Major/Superior Mana for
  Holy; Shadow Power + Greater Arcane + Lobster Stew + Wizard Oil for Shadow; flasks and Owl/Whale as tier 4.
