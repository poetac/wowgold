# Gap pass, Dec 26, 2026: nine reports

The owner asked that every guess in the priest's reference be replaced by a checked answer ("fill ALL GAPS"). Nine
research passes ran in parallel, each over one area, with the same rules: no Classic values, every answer graded
MEASURED (his own synced data), SOURCED-GAME (game data in the simulator's database or Forever's interface code),
SOURCED-SIM (simulator code or its evidence notes), SOURCED-TOOLTIP / SOURCED-WEB, or STILL UNKNOWN with a one-minute
in-game check. The summary that wins over older text is section 11 of `../README.md`.

| Note | Area |
|---|---|
| 01-sheet-stats.md | The character sheet: why healing read 400 against 289 on items; stat formulas; sheet labels |
| 02-regen-coeff.md | Mana regeneration, every spell's cost and coefficient, each model input graded, weights rerun |
| 03-talents.md | The whole talent tree with per-rank values; his builds checked; exact end builds |
| 04-mechanics.md | Shadowform, Cannibalize, Dark Sacrifice, wands, miss, pushback, camping, macros |
| 05-consumables.md | Stacking rules from the game data; the strongest legal kits; config corrections |
| 06-suffixes.md | Every random suffix, values by slot and level, prices from his Auctionator database |
| 07-enchants.md | Every enchant and its formula source; Tailoring items; Favor |
| 08-healer-gear.md | Healing gear facts item by item; Reals; reputation; per-slot table at 55, 58, 60 |
| 09-shadow-gear.md | Shadow gear, wands, one set for both specs, spell hit, PvP item facts |

Paths in the notes: `/home/user/sim` is a clone of `github.com/wowsims/forever` (commit f93a490), `/home/user/uisrc`
is `github.com/Gethe/wow-ui-source` branch `forever`, `/home/user/datastore` is this repository's `data` branch,
`/home/user/gaps/work/` was scratch space that is not kept.

## Where a Forever tooltip (read Dec 26) overrules a report

The reports asked for tooltips they could not reach. 90 were read afterwards. These change a report's line:

| Report line | Tooltip | Result |
|---|---|---|
| 05: Sage's Tea restores 3,666 mana (game-file row) | "Restores 3525 mana over 30 sec ... 44 Healing Power for 15 min ... experience gained from kills is increased by 5%" | 3,525 stands; the +5% kill XP is on Sage's Tea and Lobster Stew |
| 07: no source supports a standing on Formula: Enchant Bracer - Lesser Healing Power | "You must be Exalted with the Magram Clan Centaur. You must be Honored with the Gelkis Clan Centaur." | gear.yaml was right; the advice to learn it is withdrawn unless he has the standing |
| 08: two crafted Conviction pieces can be worn | "Unique-Equipped: Artisan's Tier (1)" | one, until he hovers a piece in game |
| 08: "Lei of the Lifegiver at Exalted" is unsupported | "Requires Frostwolf Clan - Exalted" | supported |
| 07: Necklace - Healing Power is 5 Large Radiant Shards (live table) | tooltip lists 2 | still unknown; he reads his own recipe |
| 01, 02: world buff values unchecked | Rallying Cry: 10% crit, 140 attack power, +80 spell damage and healing, 2 hours, no effect in a raid instance. Warchief's Blessing: 300 health, 15% haste, 10 mp5 | confirmed |
| 01: Mental Strength 10% or 15% | "Increases your total Intellect by 15%" | 15% |
| 03: Talented | "talent points every level starting at level 5 instead of 10 ... not more than 51" | confirmed |
| 03: spec switch cast time unknown | Activate Primary / Secondary Spec: 5 sec cast | 5 s |
| 06: suffix values | Councillor's Pants of Healing 55 / 18; of Shadow Wrath 36; of the Prophet 18 Int, 10 Spi, 18 / 6; Magus Long Staff of Healing 25 Int, 94 / 31; Jasper Link of Concentration 6 mp5 | all five match the table |
| 08: Reals cap | "Unique (250)" | 250 |
| 09: Felcloth Boots; Satyr's Touch | "+17 Fire"; "77 - 145 Damage", no school | confirmed; no school |
