# Forever systems: what each does for his characters

Why this file exists (owner, Dec 25, 2026: "the camping is a big part of the game and you managed not to know about
it?"): camping was in our notes from Nov 29 as auction goods (research/updates/20261129-2144.yaml), and the Dec 25
leveling notes listed its guide as not fetched, yet nobody told him what it does for his priest. The research was
organised around the house, so a new system was filed as items to price.

**The rule.** One row per system Forever added or changed. A session reads this before giving advice, and:
1. when a Forever-only system, item kind or rule turns up anywhere (a hotfix, a guide, his bags), it adds a row and
   answers "what does this do for HIS characters?", or writes "unchecked" and tells him so;
2. a guide left unread ("not fetched") is a row with status `unread`, and he is told the gap exists;
3. it scans his synced bags and bank (`ledger/inventory.json` on the data branch) for items no advice covers;
4. a row moves to `told` only with the date and the place he was told (a document, a PR, a thread).

Status: `told` (he has advice for his character) · `open` (advice given, something still unchecked) · `untold`
(known to us, never explained to him) · `unread` (a guide exists and nobody opened it) · `n/a` (no use to him now).
Sources are Forever-only: Blizzard's posts, Wowhead's Forever tooltips (`nether.wowhead.com/forever/tooltip/item/<id>`),
Forever guides (Warcraft Tavern's index at warcrafttavern.com/forever/guides/ lists a guide per system). First filled
Dec 25, 2026 from that index, Blizzard's "What's New and What Feels Familiar" (news 24315821), 48 tooltips and his
sync of Dec 25 07:35 UTC (priest 53: Tailoring 231, Enchanting 225, First Aid 210, Fishing 300, Cooking 289; mage 19:
Tailoring 126, Skinning 75).

## Systems new in Forever
| System | What it does for him | Status | Unchecked / next |
|---|---|---|---|
| Camping: campfire + one profession object per character per hour | He can place Fish Bowl (8% all stats), Enchanted Lute (13 all stats, armor, 22 resists); his Faction Banner and First Aid Kit are cancelled by his own Divine Spirit and Fortitude. Camp Tent needs Leatherworking 20 and Camp Chair Skinning 20 to place (tooltips), so the tent is someone else's to place; it only tops rested XP up to 5% of a level | told Dec 25 (camping thread, "Forever features we missed" doc) | buff durations; tent placement by a non-leatherworker, in game |
| Camping, tier 2-3 objects | Trade ready-made and need only the skill: Arcane Salvager (Enchanting 140, "more efficient disenchanting"), Fishing Rack (140, uncommon fish, lures), Fishing Hut (300, rare fish), Toxin Study (First Aid 140, healing potions and anti-venom). The blueprints (13-93g) are not needed | told Dec 25 | the size of each gain: measure from his log |
| Cozy Sleeping Bag | In his bags. Up to 3% XP for 2 h (1 min a stack), through death, stacks with food and camp; lying on it counts as an inn for rested XP | told Dec 17 (edges doc), use explained Dec 25 | kills only, or quests too |
| Legacy points and perks | 16 points a character; perks advised for both characters (legacy study, Dec 19 and 25) | open | which perks he has spent (addon 0.9.2 syncs it) |
| Library books | 10/20/25/35 books handed in at Undercity (Owen Thadd, Magic Quarter): Philanthropist's Ring at 20 (+5 Int, +10 damage and healing), Museum Keeper's Chain at 35 and level 50 (+10 Sta, +10 Int, +11 damage and healing). Books bind on pickup. A mage's first book teaches Research (scrolls) | told Dec 25 | how many he has handed in; 5 were in his bags unturned |
| Trade factions, Waylaid Crates, Craftsman's Writs, Merchant's Favor | Gold plan and profession plans | told | |
| Tarnished Undermine Reals, weekly "In Demand" quest at 60 | Gold and gear plans | told | Reals from which dungeon level |
| Black Market (Mister Graphed's fixed prices, Gift of Galloping) | Price caps for the market; nothing for his priest before 60 | n/a | |
| Biomes: items, trinkets most, gain power by the wearer's biome | Wowhead's article names nine biome types, two or three items each (Forest and Grassland over twenty), raid biomes not known yet; nothing matched to his gear | open | Wowhead's Biomes Guide item list |
| Rulesets, Hardcore (Feb 4, 2027), Self-Found | Market events only | n/a | |
| Skyborne race, new race/class pairs | none | n/a | |
| Collections, transmog, barbershop, gamepad, Cooldown Manager, Damage Meter, built-in mouseover casting | Toys, pets and mounts take no bag space; mouseover macros are in the raid playbook | told Dec 25 | |

## Changed from the original game
| System | What it does for him | Status | Unchecked / next |
|---|---|---|---|
| Bags and bank: a sixth slot for a reagent bag, 48-slot bank + 8 bag slots, 4 backpack slots with the Authenticator, new 16-18 slot quest bags | Reagent bags 12-14 slots at about 2g; enchanting bag 20 slots; Red Bag (Beach Bot, Tanaris), Demon Hide Sack (Blasted Lands), Wayfarer's Knapsack (BRD) on his route | told Dec 25 | what is in his reagent slot (not in the sync); Authenticator slots |
| First Aid: healing potions and curatives | He knows Greater Healing Potion. Superior (manual drops from Gordunni Shaman, Feralas; 23s on the house) is not worth crafting: the potion is 2.6s on house 114. Major at 290 is (24s each; manual from Pexmit, Mount Hyjal, or 4.2g). Artisan through Triage (Hammerfall) at 225 | told Dec 25 | Major potion materials |
| Cooking: Well Fed gives +5% kill XP; fish foods raise Fishing skill | Consumable kits, leveling tricks | told | |
| Fishing: uncommon and rare fish, Chef's Knife (Fishing 275), tournament with many winners | Fishing analysis of Dec 15 predates racks and huts | open | rare fish value; Chef's Knife |
| Enchanting: wands with spell power, necklace enchants, Dust to Motes | Leveling gear notes | open | what Motes of Unstable Magic are for (he holds an Elemental Attractor) |
| Tailoring: reagent and dyed bags, crafted Tier 1, Mooncloth 95 h | Tailoring plan | told | |
| PvP: rank from games played (100 a win, 25 a loss) and weekly Field of Honor quests at 60 (Gadgetzan); honor is a currency; blue "Premier" set at 55 with no rank, 4,500-9,350 honor and 10-15 marks a piece, about 59,000 honor for eight; Darkspear Islands | His goal at 60 includes battleground healing; nothing to do before 60 | told Dec 25 | stats of the healer set |
| Racials: Cannibalize restores mana, Touch of the Grave, Will of the Forsaken only removes | Priest reference | told | |
| Class: priest talents and spells | `research/priest/README.md` | told | its own open list |
| XP: dungeon kill XP lower, quest XP higher, rested 150% cap, reset cap 5 an hour | Route 53-60 | told | |
| Riding: 100g at 40 with the mount, 1,000g at 60; dual spec 50g | Done or planned | told | |
| Raids, attunements, Watchers and Hyjal reputations, Tier 0.5 chain (58, Honored Argent Dawn, about 220g) | Raid readiness, gear notes | open | he is Neutral with the Argent Dawn: plan the reputation from 53 |
| Darkmoon Faire (monthly), Winter Veil | Market events. Sayge: +10% damage (answers 1, 1) or +10% Intellect or Spirit for 2 hours, lost on death, no effect in raids; the Faire alternates Mulgore and Elwynn Forest (Warcraft Tavern) | told Dec 25 (this file) | where the Jan 4 Faire stands; tickets for the 14-slot box |
| Items in his bags with no advice | Slumber Sand: 5 from the level 9 Tirisfal quest A New Plague, sleeps an enemy 20 s, used up. Elemental Attractor: the tool of the level 60 Earthen Ring quest Unstable Magic (Nuara Tremorhoof; 500 reputation) | told Dec 25 | whether the sand works on level 53 mobs; where Unstable Magic sends him |

## Guides not yet read (each is a gap he has been told about)
Warcraft Tavern: riding, rulesets, weapon-trainers, council-of-thorns and the per-dungeon quest pages
beyond Sunken Temple; Wowhead news 384011 (biomes); Wowhead's Biomes Guide; Lady Palanseer's vendor list (PvP armor stats).
