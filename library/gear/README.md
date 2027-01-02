# Gear library: best in slot for every class, spec and level, from every source

Built Jan 2, 2027 (owner: "ensure we have BiS fully accurate for each class/spec/level so we can use it at any point
going forward without having to scrape other databases"). Everything a gear question needs is in this folder; nothing
here fetches anything.

## Ask it
```
wowgold bis                                   # the 25 builds
wowgold bis priest holy --level 45            # the whole best set at 45 (Horde; --side alliance)
wowgold bis rogue combat --level 38 --slot Main hand
wowgold bis warrior fury --level 60 --slot Trinket --source quest,dungeon,crafted
wowgold bis --item "Lucid Slumber"            # every fact we hold on an item
```
`--json` on any of them. In Python: `from wowgold import bis` (`loadout`, `slot_list`, `items`, `find_items`).

## Files
| File | What it holds |
|---|---|
| `items.json.gz` | 11,504 wearable items (white and better): stats, weapon damage and speed, random suffixes, set, effects (Use, Equip, Chance on hit, with their text), creature-type and biome bonuses, the profession or reputation needed to wear it, class and side limits, phase, and every known source (below). Also the live game's tooltip where players' clients read one (1,486 weapons). |
| `bis/<build>.json.gz` | For every level from 1 (or the build's first level) to 60 and every slot: the 15 best pieces from every source (40 at 60), the best 3 from each kind of source, the best pieces that need a profession to wear, set pieces with their scores, and a whole loadout per side with set bonuses (PvP rank rewards stay in the lists but out of the loadout: they need a PvP rank). |
| `bis/<build>.md` | The same loadouts to read: the whole set at the build's first level and at 10, 20 ... 60, and each level's changes in between. |
| `weights.json` | The stat worths behind the scores, per build and level step (10, 15 ... 60), with their source and confidence. |
| `suffixes.json`, `sets.json` | Random suffixes (stats per 10,000 points: a piece's stat is points x its suffix points / 10,000, rounded) and the 198 sets with pieces and bonuses. |

Sources per item: `dungeon`, `raid`, `drop` (a named creature outside instances), `world drop`, `quest` (quest name,
id, level, minimum level, whether the item is given or one of a choice, side), `vendor` (NPC, zone, price by standing,
item costs such as Honor or Tarnished Undermine Reals), `crafted` (profession, recipe spell), `reputation` (faction and
standing), `pvp` (rank gear), and `auction house` for anything that binds when equipped. 610 drops carry a measured
chance (players' loot rolls and loot windows, with the number of kills behind it).

## Builds
Druid Balance, Feral (cat), Feral (bear), Restoration; Hunter ranged and melee; Mage Arcane, Fire, Frost; Paladin
Holy, Protection, Retribution; Priest Holy, Shadow; Rogue Combat (swords/maces/fists) and Daggers; Shaman Elemental,
Enhancement, Restoration; Warlock Affliction, Demonology, Destruction; Warrior Arms (two-hander), Fury (dual wield),
Protection. Each build's talents and rotation at each level are the Dec 26 harness's (research/gear-library/README.md).

## How a piece is scored
- **Stat worths** come from the Forever simulator (github.com/wowsims/forever, built from Forever's client files)
  rebuilt as a character of each level 10, 15 ... 60 (base stats, crit per Agility and Intellect, mana and spell ranks
  of that level), with straight lines between the steps. Levels 10-55 are leveling fights (one mob a level above, 60 s,
  no raid buffs); level 60 uses the simulator's published pre-raid weights where it has them. Healers are scored on a
  2-3 minute dungeon boss with mana mattering; Holy priest at 60 uses his own healing model (research/priest/README.md
  section 11: a 5-minute boss, his rule "one set judged on boss fights").
- **Score** = each stat x its worth (hit and expertise counted up to the cap; spell penetration up to 10) + weapon
  damage per second x its worth, in points of the build's reference stat. `how` says more:
  - `sim`: the piece was simulated on its own at that level (weapons of damage builds, effect pieces);
  - `fx+sim`: its stats plus its effect as simulated (Chance on hit, Equip and Use effects of damage builds; caster
    weapons' spell procs against a plain weapon of the same hand, second pass of Jan 2);
  - `fx-none`: it has an effect, and the effect is worth nothing measurable in a boss fight for this build: the
    simulator ran it and found no gain, or it is crowd-control resistance, movement, a profession, stealth, a PvP spell,
    or a proc this role never triggers (a healer's melee procs, a damage dealer's "when struck");
  - `fx-est`: its effect estimated by a formula (healers: mana from an on-use or a proc as MP5 over a 5-minute fight,
    direct healing as healing power at 1/3.5 per second of casting, one cast every 2 s; tanks: an absorb or self heal
    as HP5 over the fight). Research/gear-library/scripts/effects.py holds every rule;
  - `est`: a weapon the direct runs did not cover, scored by the weights calibrated on the simulated weapons of the
    same slot and level (30 of the 10,000 top-3 weapon places);
  - `use-avg`: healers and tanks: an on-use stat buff averaged over its cooldown;
  - `vs`: its effect works against one creature type only; `biome`: only in some zone types (raid dependent);
  - `''`: stats only; `fx`: **has an effect the score leaves out**. `wowgold bis` prints `! effect not scored: ...`
    under any such pick, and `+open` after another label means part of its effect is still left out.
- **Percent bonuses** the item data keeps apart (Eye of the Beast's 1% spell crit, Blackhand's Breadth, Marksman Bands)
  are counted as ratings: 14 crit rating = 1%, 10 hit = 1% (Forever's own conversion).
- **Set bonuses**: the loadout adds a set when its bonus pays for the pieces it displaces, and reports every bonus its
  final pieces reach. Plain-stat bonuses are counted from their text (hit, crit and expertise with decimals, healing,
  block). For damage builds, every set the simulator implements with a bonus beyond stats (procs, spell changes:
  88 sets) was simulated: k pieces of the set against the same pieces' bare stats, for each bonus count k, at each
  level step the set is worn (`scripts/fx3.py`). Healer set procs with a stated chance (the Tier 0 "5% chance to
  energize for 200 mana") are estimated as above. Bonuses that do nothing in a boss fight (crowd control, movement,
  PvP spell cooldowns, resistances) count 0; the rest are printed as `! not scored`.
- **Available at level L**: the piece's required level; for a quest reward with none, the quest's level; otherwise
  item level minus 5. Proficiencies follow Forever's trainers as players recorded them (EG Link `trainers`): Dual
  Wield at 10 for rogues and 20 for warriors and hunters, Mail and Plate at 40.

## What was checked (Jan 2, 2027)
- **Stats against Forever's tooltips**: every item in any top-10 list, any best-of-source list or any loadout (7,228
  items) against Wowhead's Forever tooltips: 7,216 match in every number (item level, required level, each stat,
  weapon damage). The 12 others are in `research/gear-library/verify-2027-01-02.md`: 7 shields where the simulator's
  data adds the shield's own block to its Block Value (not an error), two pieces 1 Intellect apart (Red Dragonscale
  Leggings 32 vs 31, Frozen Shoulderpads 22 vs 23: unchecked which is current), a rounding, and three throwables.
- **Against the live game**: the 1,486 weapons players' own clients read (EG Link `tooltip_scan`): every stat and
  damage per second match, except 16 weapons not in the game yet (Atiesh, Thunderfury, Ahn'Qiraj, bomb satchels) and
  one mace read on an older build.
- **Against the simulator's published gear sets** (56 pre-raid and raid sets for every class): see
  `research/gear-library/verify-2027-01-02.md` for each piece's place in our list.
- **Priest Holy at 60** agrees with research/priest/bis-60.md (Dec 26) slot for slot but the trinkets, which are now
  Burst of Knowledge and Mindtap Talisman as in research/priest/trinkets.md (Dec 29) once their mana is estimated.
  At 55-59 the Tier 0 Devout set (its 5-piece mana proc, estimated) and Robes of Insight (on-use mana cut, estimated)
  win places; both rest on the estimate's one-cast-every-2-seconds rule.

## Weak spots (say so when using it)
- **Healer and tank effects** are estimated, not simulated (`fx-est`; the healing model is a linear program, not a
  combat log). Estimates of similar size can swap places: at 60 Burst of Knowledge (40.9) and Mindtap Talisman (38.5)
  are within the estimate's error. Tank weapon procs (damage for threat, "when struck" armor or heals) and
  class-specific relic and set effects for healers (a spell's cost, cast time or crit) are still left out and flagged.
- **Set bonuses** the simulator does not implement, and tier bonuses that change a class spell for healers and tanks,
  are not valued; they are printed with the set.
- **Flags** (`!` lines, `⚠` in the .md files): a rare drop (under 5%), a drop with no measured rate, a battleground
  quartermaster (no battlegrounds in Hardcore), a crafted piece whose recipe source nobody recorded (Stormcloth Vest; also patterns such as Devilsaur Leggings whose drop our data does not hold), the
  Tier 0.5 chain (listed in the data as a vendor with no price), a vendor price not recorded. Drop chances measured
  over fewer than 30 kills or loot windows say "rough": Heart of the Fiend reads 43% over 14 loot windows where
  Wowhead Forever shows 19%.
- **Level 60** is one fight per build; raid-specific bonuses (biome stats, creature-type stats) are listed, not scored.
  The priest's per-raid picks are in research/priest/bis-60.md.
- **Drop chances** exist for 610 drops; most raid drops have none yet. The boss named for a shared encounter can be
  its partner (Embrace of the Lycan: Chief Ukorz here, Ruuzlu on Wowhead; Hurley's Tankard: Guzzler here, Hurley
  Blackbreath on Wowhead).
- **Item data** is the simulator's extraction of client 1.60.1.71619 with hotfixes to Dec 25, 2026. A later hotfix to
  an item's stats shows only after a rebuild (research/gear-library/README.md, "Rebuild").
- **Phase 2** items (PvP rank sets from Forever's next phase, Ashbringer ...) are in items.json.gz with `phase: 2`
  and left out of the rankings.

Attribution: item data from wowsims/forever (MIT), extracted from the WoW Forever client; live records from Efficient
Games' EG Link (https://efficient.games), CC BY 4.0; client tables from wago.tools. Game data (c) Blizzard Entertainment.
