# tailoring: gaps closed (Dec 25-26, 2026)

Game: WoW Forever. Sources: Wowhead Forever pages and tooltips (ids given, read Dec 25-26 through the built-in browser),
the Forever client item table (`static/client/items.jsonl`, build 70790) for base buy prices, house 114 hourly rows of
2026-12-25 23:15 UTC. Raw reads: `raw-tailoring/`. Machine-readable: `research/gaps-2026-12-25/tailoring-sources.json`
(184 recipes: every row of `config/professions/tailoring.yaml` at skill 200+ or with source `unknown`).
Nothing in the repo was edited. Repricing was run in a scratch copy of the repository and of the data branch.

Limits: Wowhead put up "Human Verification" (405/403) four times while the swarm was reading; I waited each time and
did not answer it. Vendor lists on Wowhead NPC pages are filled by script and could not be read, so vendors come from
each pattern's own `sold-by` list. Old-world zone names are from Wowhead's zone ids (not re-read); the four new zones
were read (Hyjal Summit 16597, The Barrow Deeps 16871, Riverglades 16591, Zephras Isle 16593, Shen'dralas 16651).

## 1. Corrections, most important first

| # | claim as held (file, line) | answer | grade | source |
|---|---|---|---|---|
| 1 | Runecloth Bag pattern is "vendor, 1g 20s, Qia (Winterspring), limited" (`tailoring.yaml` L314) | **Not vendor-sold on Forever.** Drop only: Ice Thistle Yeti, Winterspring, 459/49615 (0.93%). Tradable (no bind line). | sourced | wowhead.com/forever/item=14468 (no sold-by list) |
| 2 | Mooncloth Robe pattern is "vendor, 4g, Shen'dralar Provisioner (Dire Maul)" (L385) | **Not vendor-sold.** Drop: Wildspawn Hellcaller, Dire Maul, 10/1296 (0.77%, small sample). Tradable. | sourced | item=18487 |
| 3 | Admiral's Hat pattern is "vendor, 70s, Cowardly Crosby, limited" (L282) | **Not vendor-sold.** Drop: Bloodsail Swabby, Stranglethorn, 102/9021 (1.13%). | sourced | item=10318 |
| 4 | "Expert trainers teach Bolt of Runecloth and Runecloth Belt" (`trainers.horde` L31: Josef Gregorian `teaches_to: 225`) | **No city trainer teaches them.** Bolt of Runecloth (1g, learned at 205), Runecloth Belt (1g, 210), Dreamweave Circlet (75s, 205), Cindercloth Boots (75s, 200) and Artisan (5g, 200) are taught by Daryl Stack (Tarren Mill), Meilosh (Felwood, Timbermaw) and Timothy Worthington (Alliance) only. Josef Gregorian's list (75 recipes) has nothing learned at 195 or above. This is what the owner found. | sourced | spell=18401, spell=18402, spell=12092 (`taught-by-npc`); npc=2399 and npc=4576 (`teaches-recipe`) |
| 5 | "191g with the Hyjal Runecloth Cuffs pattern + Silithus patterns, which need Cenarion Honored" (study section 7) | Split it. **Runecloth Cuffs pattern needs no reputation** (tooltip: Tailoring 250, binds when picked up, nothing else) and is **free from a Horde quest**: Threading a Solution (95769, needs level 54): bring 6 Bolts of Runecloth to Mez'dan in Elderwild, Mount Hyjal; reward Pattern: Runecloth Cuffs. Also sold by Pexmit (Mount Hyjal), unlimited, client base price 10g (Wowhead lists 9g). **Silithus**: Swarmtender's/Venomspew Gloves need Cenarion Circle Friendly; Cord and Footpads need Honored; Mishta sells them (base 7g 50s; Wowhead lists 7g 10s 52c). He is Neutral: none of the six. | sourced | item=254124 (sold-by, reward-from-q), quest=95769, tooltips 254124, 275580-275585 |
| 6 | "Earthenweave pieces are not in the disenchant table and are counted at a merchant ... if a level 60 Cuff does the same [1g 33s], the route is near 215g" (section 7) | **Earthenweave Cuffs disenchant measured on Wowhead: 62 disenchants.** Illusion Dust 39/62 (1 to 3, average 1.69), Greater Eternal Essence 20/62 (1 to 3, average 1.65), Large Brilliant Shard 3/62. At Dec 25 23:15 prices after the 5% cut: **1g 81s a Cuff** (merchant 85s 36c). The essence share's 95% range (21% to 44%) puts it between 1g 30s and 2g 32s. Route with it: **180g 60s** (125g to 227g over that range). Section 2 and 4. | sourced counts, measured prices | item=254131 `disenchanting` with `pctstack`; hourly/114/2026-12/2026-12-25.csv |
| 7 | Cenarion Herb Bag: "vendor 2g, Mishta" with no requirement (L328); the plan's auction table lists it as a craft he can learn | Pattern reads **"Requires Cenarion Circle - Friendly"**, binds when picked up. He is Neutral. | sourced | tooltip item 22310; item=22310 sold-by Mishta |
| 8 | Vestments of Conviction etc. "from a Mount Hyjal vendor ... the Hyjal vendor's requirement is unchecked" (section 7); yaml: vendor, no fee (L415-430) | Aisarra Nightmeadow (Mount Hyjal, "Keeper of Knowledge") sells each pattern for **1 Seal of Armorcrafting** (item 274020, binds when picked up: "Redeem with Aisarra Nightmeadow for an armorcrafting recipe of your choice from her current selection"). Leg patterns (Leggings and Pants of Conviction, Demonheart Leggings, Manaflare Pants): "Become Friendly with Guardians of Hyjal and complete the quest \"Friendly Advice\"". Gloves, shoulders and boots: "Further progress your reputation with Guardians of Hyjal and choose to specialize in Gloves / Shoulders / Boots". All bind when picked up, Tailoring 300. How a Seal is earned: unknown. | sourced | tooltips 273972-273975, 273988-273995, 274008-274011, 274020; item=273988, 273992-273995, 274008, 273972 sold-by |
| 9 | Cloak of Earth and Sky, Fel Cape, Mana-infused Cord, Rime-encrusted Boots, Robes of Fiery Devastation, Felblood Soul Bag: `unknown` (L409-414) | **Drops, not vendor.** All six patterns bind when picked up, Tailoring 300, and drop from elite creatures in **Hyjal Summit and The Barrow Deeps** (19 to 28 creatures listed each, every one under 1%: e.g. Felblood Soul Bag: Frost Elemental 9/28184, Legashi Spiritcaller 3/1993; Fel Cape: Frost Elemental 11/28184, Frostsaber 5/1299). The client gives them a 50g buy price but Wowhead lists no vendor. So he must be in the group when it drops. | sourced | item=279315-279320 |
| 10 | Mooncloth pattern "Qia, 2g" (L334); section 7 "the 2g pattern" | Confirmed: Qia (Everlook), **unlimited stock**, client base 2g (Wowhead lists 1g 90s), **binds when picked up** (the mage must buy her own), needs Tailoring 230 (Classic: 250). Spell cooldown reads 3.958 days. | sourced | item=14526, tooltip, spell 18560 |
| 11 | Truefaith Vestments pattern "8.77% from Grand Crusader Dathrohan" | Confirmed: 1153/13153 = 8.77%, Stratholme. Pattern tradable. | sourced | item=14512 |
| 12 | Mooncloth Circlet / Shoulders / Vest / Leggings patterns: `drop` | World drops: 53 to 66 creatures listed; best rows are raid and world bosses (Circlet: Nefarian 40/17318, Azuregos 30/1352; Shoulders: Nefarian 76/17324, Azuregos 30/1352). Tradable: buy on the house. Mooncloth Gloves (yaml `unknown`): Knot Thimblejack's Cache, Dire Maul, 109/849, binds when picked up. Mooncloth Boots (yaml `unknown`): quest Sacred Cloth (6032). | sourced | item=14509, 14507, 14501, 14497, 18417; spell=19435 |
| 13 | Mooncloth Reagent Bag: vendor Dala Fairmaw, no fee (L372) | Dala Fairmaw (Mount Hyjal, Quartermaster): **10 Deadwood Tribal Beads** (item 263439); pattern "Requires **Barkskin Burrow - Honored**", binds when picked up. | sourced | item=254134, tooltips 254134, 263439 |
| 14 | Merchant's Favor recipes (cuffs, waistcords, sandals, Runecloth Reagent Bag): `favor`, "60 / 90 Merchant's Favor" | Sold by Jim'bek (The Barrens; Alliance: Mivin Shadowweave, Redridge) for 60 Favor (cuffs, waistcords, reagent bag) or 90 (sandals), **and the tooltips add "Requires Friendly with this faction" (sandals: Honored)**. Which faction: not named. | sourced; faction unknown | item=254062, 254082, 254108, 254080; tooltips 254062-254118 |
| 15 | "limited" stock on Runecloth Robe, Cloak, Boots (Darnall), Felcloth Pants (Lorelae Wintersong), Runecloth Gloves (Qia), Tuxedo Shirt (Millie Gregorian) | Wowhead Forever shows stock unlimited (-1) for all six. Millie Gregorian is in Undercity, not Tirisfal. Robe, Cloak, Gloves, Boots, Felcloth Pants patterns bind when picked up. | sourced | item=14469, 14472, 14488, 14483, 14481, 10321 |
| 16 | Satchel of Cenarius, Gaea's Embrace, Sylvan set (Mishta), Bloodvine set (Rin'wosho), Flarecore set (Lokhtos): `vendor` with a fee | Tooltips give the standing (Satchel: Cenarion Revered; Gaea's: Revered; Sylvan Shoulders Friendly, Crown Honored, Vest Revered; Bloodvine Boots Zandalar Friendly, Leggings Honored, Vest Revered; Flarecore Gloves Thorium Brotherhood Friendly, Mantle and Robe Honored, Leggings Revered). **Wowhead Forever lists no vendor for any of the seven pages read**, while Mishta's Herb Bag and glove patterns are listed: the vendors in the yaml are Classic's. | requirement sourced; vendor unknown | tooltips; item=22312, 22683, 22773, 19764, 19766, 17018, 19219 |
| 17 | Timbermaw and Argent patterns: vendor, fee, no requirement | Wisdom of the Timbermaw: Timbermaw Honored; Mantle: Revered (Meilosh). Argent Boots: Argent Dawn Honored; Shoulders: Revered; Horde vendors Argent Quartermaster Lightspark (Western Plaguelands) and Hasana (Tirisfal); the yaml's Miranda Breechlock shows as Alliance-friendly. | sourced | tooltips 19215-19218; item=19215, 19216, 19217, 19218 |
| 18 | Runed Stygian Belt `auction`, Boots `unknown`, Leggings `drop` | All three come from **Decoded True Believer Clippings** (item 20469): Belt 17/306, Leggings 15/306, Boots 4/306. No creature drops. Tradable. | sourced | item=20546-20548 |
| 19 | Shadoweave Boots: trainer (L288) | Taught by Josephine Lister, "Master Shadoweave Tailor", Undercity, 70s. Not on Daryl Stack's list. Whether she needs a quest first: unknown. | sourced | spell=12082 |
| 20 | Loom: `unknown` (L408) | Blueprint: Loom (item 273124, Tailoring 300, tradable) drops from Baroness Anastari, Stratholme, 1275/19401 (6.6%). Its merchant sell price reads 12g. | sourced | item=273124, tooltip |
| 21 | other `unknown` rows | Now sourced as drops, quests or seasonal vendors: see section 3. Still unknown: Novice Arcanist's / Ardent's Sash and Stormcloth Vest (pattern item exists, page lists no source); Green Woolen Robe, Boots of Darkness, Felcloth Bag and the four Glacial pieces (Classic's pattern items do not exist on Forever). | mixed | section 3 |
| 22 | `green_56_60` basket (`config/income60.yaml` L28-36): 1.15 dust, 0.37 essence, 0.03 shard | Holds. Pooled with the Earthenweave Cuffs (404 disenchants of level 57-60 greens): 1.13 Illusion Dust, 0.39 Greater Eternal Essence, 0.03 Large Brilliant Shard. No change needed. It does not cover level 61+ greens: Earthenweave Crown (level 61, 17 disenchants) gave Illusion Dust 15/17 in stacks of 2 to 5 (average 3.73). | sourced | item=254131, 254137; forever_disenchant_observed.json |
| 23 | Wowhead vendor prices | Wowhead's listed cost is 5% to 10% under the client's base price on most patterns read (Mooncloth 1g 90s vs 2g; Runecloth Cuffs 9g vs 10g; Mishta's 7g 10s 52c vs 7g 50s) and above it on two (Enchanted Runecloth Bag 2g 10s 52c vs 2g). The yaml's fees equal the client base prices in every row checked. What he is charged at Neutral: one look at Qia or Pexmit settles it. | unknown | sold-by `cost` vs `static/client/items.jsonl` `p` |

## 2. Earthenweave: disenchant results and patterns

Disenchant lists (Wowhead Forever `disenchanting`, count/outof; stack range; average from `pctstack`):

| craft (item, level) | Illusion Dust | Greater Eternal Essence | Large Brilliant Shard | n | value after cut | merchant |
|---|---|---|---|---|---|---|
| Earthenweave Cuffs (254131, 60) | 39/62, 1-3, avg 1.69 | 20/62, 1-3, avg 1.65 | 3/62 | 62 | 1g 81s (1g 30s to 2g 32s) | 85s 36c |
| Earthenweave Crown (254137, 61) | 15/17, 2-5, avg 3.73 | 1/17, 3 | 1/17 | 17 | 1g 17s (thin) | 1g 24s 26c |
| Earthenweave Gloves 254075, Cord 254077, Boots 254093, Mantle 254119, Vest 254121, Leggings 254125 | no disenchant list on Wowhead | | | 0 | unknown | 54s to 1g 53s |
| Runecloth Belt (13856, 51) | Dream Dust 1037/1395, 2-6 | Lesser Eternal 315/1395, 1-3 | Small Brilliant 42/1395 | 1395 | 1g 3s (table's averages 3.62 / 1.69) | 51s 12c |

Prices used (house 114, 2026-12-25 23:15 UTC, lowest listing): Illusion Dust 17s 47c, Greater Eternal Essence 3g 4s 95c,
Large Brilliant Shard 1g 94s 99c, Dream Dust 23s 69c, Lesser Eternal Essence 1g 11s 65c, Small Brilliant Shard 85s.

Against what the repo assumes:
- `research/tailoring-2026-12-14/data/forever_disenchant_observed.json`: no row for any Earthenweave piece, so `--disenchant`
  counts them at a merchant. Runecloth Belt's row (969 disenchants) is now 1,395 on Wowhead with the same shares (74.3% /
  22.6% / 3.0% against 73.0 / 23.9 / 3.0).
- `src/wowgold/profpath.py`: `DE_MIN_SAMPLE = 30`; the Cuffs' 62 pass it, the Crown's 17 do not.
- Study section 7: "Unmeasured: one disenchant by him settles it" is replaced by the 62 on Wowhead; his own disenchants
  will narrow the essence share (20/62).

Where each pattern drops (one creature each on Wowhead; all tradable, colours equal the yaml's):

| pattern (item) | skill colours | dropped by | count/outof |
|---|---|---|---|
| Earthenweave Gloves (254076) | 215/230/245/260 | Inferno Elemental, Searing Gorge (47-49) | 84/3711 (2.26%) |
| Earthenweave Cord (254078) | 215/230/245/260 | Vilebranch Soothsayer, The Hinterlands (46-47) | 345/26985 (1.28%) |
| Earthenweave Boots (254094) | 225/240/255/270 | Elder Rage Scar, Feralas (48-49) | 62/6077 (1.02%) |
| Earthenweave Mantle (254120) | 240/255/270/285 | Skeletal Terror, Western Plaguelands (52-54) | 83/4765 (1.74%) |
| Earthenweave Leggings (254126) | 245/260/275/290 | Irontree Stomper, Felwood (52-53) | 115/10969 (1.05%) |
| Earthenweave Vest (254122) | 250/265/280/295 | Suffering Highborne, Winterspring (54-55) | 137/9415 (1.46%) |
| Earthenweave Cuffs (254132) | 255/270/285/300 | Tortured Druid, Silithus (55-56) | 80/6635 (1.21%) |
| Earthenweave Crown (254138) | 260/275/290/305 | Searing Ghoul, Western Plaguelands (55-56) | 170/11780 (1.44%) |
| Ghostweave Hood (254136) | 260/275/290/305 | Withered Protector, Felwood (55-56) | 4/299 (1.34%) |

The yaml header's "a 1.15% drop" for the Cuffs pattern is 80/6635 = 1.21% now. Each of these is a level 46-56 creature
he passes while leveling (Skeletal Terror and Searing Ghoul in Western Plaguelands, Suffering Highborne in Winterspring).

## 3. The other rows of tailoring.yaml (skill 200+, and every `unknown`)

Trainer list as read (titles from `taught-by-npc`): Horde: Josef Gregorian "Artisan Tailor" (Undercity; teaches Bolt of
Mageweave, nothing learned at 195+), Rhiannon Davis "Expert Tailor" (Undercity; teaches Bolt of Silk, not Bolt of
Mageweave), Magar (Orgrimmar), Tepa (Thunder Bluff), Mahani (The Barrens): "Expert Tailor", Bolt of Silk but not
Mageweave; Daryl Stack "Master Tailor" (Tarren Mill; everything, Artisan 5g). Neutral: Grarnik Goodstitch (Stranglethorn),
Othesia Evengale and Taleen Shimmerthread (Zephras Isle), Melanori (Shen'dralas), Meilosh (Felwood, Timbermaw). So on
Horde Bolt of Mageweave (175) comes from Josef Gregorian or Daryl Stack only, and everything from 200 from Daryl Stack.
Daryl Stack's page gives `learnedat` 200 for Black Mageweave Headband, Boots and Shoulders, Simple Black Dress and Red
Mageweave Bag, where the yaml has 190 and 195: unverified which is right (below 200, he is past them; it matters for the mage).
Not read: which rank each city trainer trains to (the page lists recipes, not ranks).

Sourced now (yaml said `unknown`):
- Drops, one creature: Earthen Silk Slippers (Witherbark Troll, Arathi 18/1577), Hood (Slitherblade Sea Witch, Desolace
  72/6333), Gloves (Bloodscalp Mystic, Stranglethorn 590/40792); Stormcloth Pants (Maraudine Stormer, Desolace 8/959),
  Headband (Firemane Flamecaller, Dustwallow 33/2237), Shoulders (Glassweb Spider, Searing Gorge 192/12347), Boots
  (Hatecrest Serpent Guard, Feralas 166/11977); Ghostweave Cord (Haldarr Trickster, Azshara 92/7362), Mantle (Dreadmaul
  Warlock, Blasted Lands 8/609), Boots (Plague Ravager, Eastern Plaguelands 42/2079); Bottomless Reagent Bag (Venom
  Belcher, Stratholme 1120/31294).
- Dungeon boss drops: the Cords (Black: Herod 79/8556, Fairbanks 74/9426; Gilded: Sergeant Bly 64/9428; 25 bosses listed)
  and the Gloves (Black and Gilded: Princess Theradras 93-95/12296; 34 bosses listed). Fiery, Frothing, Golden, Radiant:
  tooltips read, drop lists not read (same family).
- Quests: Shadoweave Mask (The Undermarket, 3402), Festival Dress and Suit (Festive Recipes, 8878, Lunar Festival),
  Gordok Ogre Suit (5518/5519), Mooncloth Boots (Sacred Cloth, 6032).
- Seasonal: Green Winter Clothes: Copperpinch vendors in Orgrimmar, Undercity, Thunder Bluff (base 50s; Winter Veil is on
  now). Red Winter Clothes: Alliance vendors only (Jinglepocket, Ironforge and Stormwind). Green Holiday Shirt: Smokywood
  Pastures Special Gift 258/1622, Ticking Present 94/3519.
- Stormcloth Gloves (L249, skill 185, yaml: vendor Gorhak 68s 75c): the pattern (254682) reads "You must be Exalted with
  the Magram Clan Centaur. You must be Honored with the Gelkis Clan Centaur." and binds when picked up.

Confirmed as the yaml has them (source kind and colours; one best row each is in the json): the 39 world-drop patterns
(Frostweave, Brightcloth, Cindercloth, Ghostweave, Wizardweave, Felcloth, Runecloth Tunic/Pants/Headband/Shoulders,
Mooncloth Bag, Bottomless Bag, Gloves of Spell Mastery, Robe of the Archmage: Firebrand Pyromancer 618/3240, Robe of the
Void: Gandling 1710/19950, Core Felcloth Bag and Flarecore Wraps: Molten Core bosses, Big Bag of Enchantment: Magister
Kalendris 497/2743, Cloak of Fire: Overmaster Pyron 477/1586, Robe of Winter Night: Cobalt Mageweaver 57/2264), the
Dire Maul cache patterns (Felcloth Gloves 89/849, Inferno Gloves 77/849, Cloak of Warding 98/849, Belt of the Archmage
16/849, all Knot Thimblejack's Cache), Soul Pouch (Vizzklick, Tanaris; also Stitch Pinwizzle, Riverglades), Enchanted
Runecloth Bag (Kania, Silithus, no requirement in the tooltip). Skill colours: every pattern page read agrees with the
yaml except the two Novice Sashes (Wowhead 35/55/55/55; the pattern tooltip says Tailoring 50, as the yaml).

## 4. The 231-300 path repriced (`wowgold profession tailoring --from 231 --to 300`, prices of Dec 25 23:15 UTC)

Run in the scratch copy with (a) the Earthenweave Cuffs row added to the disenchant table, (b) the section 5 edits (Silithus
and other reputation patterns no longer offered; Josef Gregorian `teaches_to: 200`).

| route | study section 7 (08:15 UTC) | repo as it is, 23:15 UTC | corrected |
|---|---|---|---|
| every craft to a merchant | 280g 9s | 280g 72s | 280g 27s |
| `--disenchant`, stay home | 252g 4s | 255g 69s | **180g 60s** (about 125g to 227g over the essence share's range) |
| + Runecloth Cuffs pattern (Mount Hyjal) | 237g 64s | 234g 77s | at 10g: no saving (the planner stays on 180g 60s); **free from the quest: 176g 63s** (about 122g to 214g) |
| + Silithus | 191g 39s | 193g 68s | not available to him (Cenarion Circle Honored; he is Neutral) |

Corrected `--disenchant` steps: Runecloth Belt 231-254 (84 crafts, 99g 1s of materials, 86g 10s back: **12g 91s net**, was
"about 9g": Dream Dust and Lesser Eternal are cheaper tonight); Earthenweave Mantle 254-255 (1 craft); **Earthenweave Cuffs
255-299** (105 crafts, 325g 82s of materials, 189g 16s back: 136g 66s net); Earthenweave Crown 299-300 (5 crafts, 24g 80s
net). Patterns 3g 90s on the house. With the quest pattern: Belt to 252, Runecloth Cuffs 252-266 (14 crafts), then
Earthenweave Cuffs to 299.

What changes against section 7:
- "254-296 about 160g, 296-300 about 79g" becomes about 137g for 255-299 and 25g for the last point: the Cuffs give back
  more than half their materials, so the planner stays on them (green from 285) instead of paying for Crowns or Hoods.
- The 191g route is not his. The cheapest route he can take today is the stay-home one at about 181g, or about 177g if he
  hands in the Hyjal quest while he is there; the Pexmit purchase (10g) saves nothing.
- Risks, stated: (1) the essence share rests on 62 disenchants; at its low end the route is 227g, still under the old
  252g. (2) **Essence of Earth**: the route needs 105 to 166 (bad luck) and the house lists 120 (66 within 10% of the
  floor): buying it all moves the price; it fell 37% in 14 days. (3) It sells about 56 Greater Eternal Essence (921
  listed) and 112 Illusion Dust (2,493 listed): no depth problem. (4) Cash to buy everything first: 612g.
- Unchanged: the Belt stage any time; the rest after the first raid week is paid.

## 5. Proposed edits (exact)

### 5a. `config/professions/tailoring.yaml`
Header comment (L12): `Wowhead's Forever tooltip for the Cuffs pattern names a 1.15% drop).` ->
`Wowhead Forever: Pattern: Earthenweave Cuffs drops from Tortured Druid, Silithus, 80/6635).` and add after L14:
`# Sources checked Dec 26 against Wowhead Forever (the Dec 26 gap check): `reputation` = a vendor`
`# pattern whose tooltip requires a standing (`requires`); `quest` = taught or given by a quest. Neither is in the default`
`# sources, so the plan offers them only with --sources.`

L27 comment: `# Undercity's three trainers teach to 225; Artisan is a trip to Tarren Mill.` ->
`# Undercity's trainers teach nothing learned at 195 or above (Wowhead Forever npc=4576); Artisan and every recipe from 200 (Bolt of Runecloth, Runecloth Belt) is Daryl Stack at Tarren Mill.`

L31: `    - {teaches_to: 225, stop: Undercity, who: "Josef Gregorian, Undercity 70.6 30.4"}` ->
`    - {teaches_to: 200, stop: Undercity, who: "Josef Gregorian, Undercity 70.6 30.4"}`
(`trainer_for` uses `r.learn < teaches_to`; with 200 the 231-300 plan and tests/test_profpath.py's other checks still run.
Alliance L35 `Georgio Bolero ... teaches_to: 225` is the same case: Bolt of Runecloth is Timothy Worthington only; not changed here, not his faction.)

`tests/test_profpath.py` L143: the allowed source set `{'auction', 'drop', 'favor', 'trainer', 'unknown', 'vendor'}` needs
`'quest'` and `'reputation'` added, or `test_the_profession_files_are_consistent[tailoring]` fails (tried in the scratch copy:
1 failed for that reason, 17 passed).

Recipe rows (old -> new; generated from the file, each new row parsed back as YAML):

L206
- old: `- [Earthen Silk Slippers, 145, 165, 180, 195, unknown, null, null, {Bolt of Silk Cloth: 4, Elemental Earth: 1, Fine Thread: 2, Heavy Leather: 2}, {makes: Earthen Silk Slippers}]`
- new: `- [Earthen Silk Slippers, 145, 165, 180, 195, drop, null, null, {Bolt of Silk Cloth: 4, Elemental Earth: 1, Fine Thread: 2, Heavy Leather: 2}, {makes: Earthen Silk Slippers, where: "drop: Witherbark Troll (Arathi Highlands) 18/1577"}]`
L212
- old: `- [Earthen Silk Hood, 150, 170, 185, 200, unknown, null, null, {Bolt of Silk Cloth: 4, Elemental Earth: 2, Fine Thread: 2}, {makes: Earthen Silk Hood}]`
- new: `- [Earthen Silk Hood, 150, 170, 185, 200, drop, null, null, {Bolt of Silk Cloth: 4, Elemental Earth: 2, Fine Thread: 2}, {makes: Earthen Silk Hood, where: "drop: Slitherblade Sea Witch (Desolace) 72/6333"}]`
L220
- old: `- [Earthen Silk Gloves, 160, 180, 195, 210, unknown, null, null, {Bolt of Silk Cloth: 5, Elemental Earth: 2, Silken Thread: 2}, {makes: Earthen Silk Gloves}]`
- new: `- [Earthen Silk Gloves, 160, 180, 195, 210, drop, null, null, {Bolt of Silk Cloth: 5, Elemental Earth: 2, Silken Thread: 2}, {makes: Earthen Silk Gloves, where: "drop: Bloodscalp Mystic (Stranglethorn Vale) 590/40792"}]`
L250
- old: `- [Stormcloth Pants, 185, 200, 215, 230, unknown, null, null, {Bolt of Mageweave: 4, Globe of Water: 2, Heavy Silken Thread: 2}, {makes: Stormcloth Pants}]`
- new: `- [Stormcloth Pants, 185, 200, 215, 230, drop, null, null, {Bolt of Mageweave: 4, Globe of Water: 2, Heavy Silken Thread: 2}, {makes: Stormcloth Pants, where: "drop: Maraudine Stormer (Desolace) 8/959"}]`
L251
- old: `- [Black Cord, 190, 195, 195, 195, unknown, null, null, {Bolt of Mageweave: 28, Heavy Silken Thread: 4, Magenta Dye: 6, Cerulean Dye: 4, Black Pearl: 12}]`
- new: `- [Black Cord, 190, 195, 195, 195, drop, null, null, {Bolt of Mageweave: 28, Heavy Silken Thread: 4, Magenta Dye: 6, Cerulean Dye: 4, Black Pearl: 12}, {where: "dungeon bosses, e.g. Herod (Scarlet Monastery) 79/8556"}]`
L254
- old: `- [Gilded Cord, 190, 195, 195, 195, unknown, null, null, {Bolt of Mageweave: 28, Heavy Silken Thread: 4, Magenta Dye: 6, Cerulean Dye: 4, Gold Bar: 12}]`
- new: `- [Gilded Cord, 190, 195, 195, 195, drop, null, null, {Bolt of Mageweave: 28, Heavy Silken Thread: 4, Magenta Dye: 6, Cerulean Dye: 4, Gold Bar: 12}, {where: "dungeon bosses, e.g. Sergeant Bly (Zul'Farrak) 64/9428"}]`
L281
- old: `- [Tuxedo Shirt, 200, 205, 210, 215, vendor, 4500, null, {Bolt of Mageweave: 4, Heavy Silken Thread: 2}, {where: "Millie Gregorian (Tirisfal Glades), limited", stop: Undercity, makes: Tuxedo Shirt}]`
- new: `- [Tuxedo Shirt, 200, 205, 210, 215, vendor, 4500, null, {Bolt of Mageweave: 4, Heavy Silken Thread: 2}, {where: Millie Gregorian (Undercity), stop: Undercity, makes: Tuxedo Shirt}]`
L282
- old: `- ["Admiral's Hat", 200, 215, 230, 245, vendor, 7000, null, {Bolt of Mageweave: 3, Long Elegant Feather: 6, Heavy Silken Thread: 2}, {where: "Cowardly Crosby (Stranglethorn Vale), limited", stop: Stranglethorn Vale, makes: "Admiral's Hat"}]`
- new: `- ["Admiral's Hat", 200, 215, 230, 245, drop, null, null, {Bolt of Mageweave: 3, Long Elegant Feather: 6, Heavy Silken Thread: 2}, {where: "drop: Bloodsail Swabby (Stranglethorn Vale) 102/9021", makes: "Admiral's Hat"}]`
L284
- old: `- [Shadoweave Mask, 200, 215, 230, 245, unknown, null, null, {Bolt of Mageweave: 2, Shadow Silk: 8, Heavy Silken Thread: 2}, {makes: Shadoweave Mask}]`
- new: `- [Shadoweave Mask, 200, 215, 230, 245, quest, null, null, {Bolt of Mageweave: 2, Shadow Silk: 8, Heavy Silken Thread: 2}, {makes: Shadoweave Mask, where: quest The Undermarket (3402)}]`
L285
- old: `- [Stormcloth Headband, 200, 215, 230, 245, unknown, null, null, {Bolt of Mageweave: 4, Globe of Water: 4, Heavy Silken Thread: 2}, {makes: Stormcloth Headband}]`
- new: `- [Stormcloth Headband, 200, 215, 230, 245, drop, null, null, {Bolt of Mageweave: 4, Globe of Water: 4, Heavy Silken Thread: 2}, {makes: Stormcloth Headband, where: "drop: Firemane Flamecaller (Dustwallow Marsh) 33/2237"}]`
L286
- old: `- [Stormcloth Shoulders, 200, 215, 230, 245, unknown, null, null, {Bolt of Mageweave: 5, Globe of Water: 6, Heavy Silken Thread: 3}, {makes: Stormcloth Shoulders}]`
- new: `- [Stormcloth Shoulders, 200, 215, 230, 245, drop, null, null, {Bolt of Mageweave: 5, Globe of Water: 6, Heavy Silken Thread: 3}, {makes: Stormcloth Shoulders, where: "drop: Glassweb Spider (Searing Gorge) 192/12347"}]`
L288
- old: `- [Shadoweave Boots, 200, 215, 230, 245, trainer, 7000, null, {Bolt of Mageweave: 6, Shadow Silk: 6, Heavy Silken Thread: 3, Thick Leather: 2}, {makes: Shadoweave Boots}]`
- new: `- [Shadoweave Boots, 200, 215, 230, 245, trainer, 7000, null, {Bolt of Mageweave: 6, Shadow Silk: 6, Heavy Silken Thread: 3, Thick Leather: 2}, {makes: Shadoweave Boots, where: "Josephine Lister, Master Shadoweave Tailor (Undercity)"}]`
L289
- old: `- [Bolt of Runecloth, 205, 210, 212, 215, trainer, 10000, null, {Runecloth: 5}, {makes: Bolt of Runecloth}]`
- new: `- [Bolt of Runecloth, 205, 210, 212, 215, trainer, 10000, null, {Runecloth: 5}, {makes: Bolt of Runecloth, where: "Daryl Stack (Tarren Mill); no city trainer"}]`
L290
- old: `- [Festival Dress, 205, 220, 235, 250, unknown, null, null, {Bolt of Runecloth: 4, Firebloom: 2, Red Dye: 2, Rune Thread: 1}]`
- new: `- [Festival Dress, 205, 220, 235, 250, quest, null, null, {Bolt of Runecloth: 4, Firebloom: 2, Red Dye: 2, Rune Thread: 1}, {where: "quest Festive Recipes (8878), Lunar Festival"}]`
L291
- old: `- [Festival Suit, 205, 220, 235, 250, unknown, null, null, {Bolt of Runecloth: 4, Firebloom: 2, Red Dye: 2, Rune Thread: 1}]`
- new: `- [Festival Suit, 205, 220, 235, 250, quest, null, null, {Bolt of Runecloth: 4, Firebloom: 2, Red Dye: 2, Rune Thread: 1}, {where: "quest Festive Recipes (8878), Lunar Festival"}]`
L294
- old: `- [Nethergeld Cuffs, 205, 220, 235, 250, favor, null, null, {Bolt of Mageweave: 18, Heavy Silken Thread: 3, Magenta Dye: 6, Cerulean Dye: 4, Gold Bar: 10, Greater Nether Essence: 4}, {where: "60 Merchant's Favor"}]`
- new: `- [Nethergeld Cuffs, 205, 220, 235, 250, favor, null, null, {Bolt of Mageweave: 18, Heavy Silken Thread: 3, Magenta Dye: 6, Cerulean Dye: 4, Gold Bar: 10, Greater Nether Essence: 4}, {where: "Jim'bek (The Barrens), 60 Merchant's Favor", requires: Friendly with the vendor faction}]`
L298
- old: `- [Stormcloth Boots, 205, 220, 235, 250, unknown, null, null, {Bolt of Mageweave: 6, Globe of Water: 6, Heavy Silken Thread: 3, Thick Leather: 2}, {makes: Stormcloth Boots}]`
- new: `- [Stormcloth Boots, 205, 220, 235, 250, drop, null, null, {Bolt of Mageweave: 6, Globe of Water: 6, Heavy Silken Thread: 3, Thick Leather: 2}, {makes: Stormcloth Boots, where: "drop: Hatecrest Serpent Guard (Feralas) 166/11977"}]`
L302
- old: `- [Runecloth Belt, 210, 225, 240, 255, trainer, 10000, null, {Bolt of Runecloth: 3, Rune Thread: 1}, {makes: Runecloth Belt}]`
- new: `- [Runecloth Belt, 210, 225, 240, 255, trainer, 10000, null, {Bolt of Runecloth: 3, Rune Thread: 1}, {makes: Runecloth Belt, where: "Daryl Stack (Tarren Mill); no city trainer"}]`
L310
- old: `- [Ghostweave Cord, 215, 230, 245, 260, unknown, null, null, {Bolt of Runecloth: 4, Ghost Dye: 1, Ironweb Spider Silk: 1, Rune Thread: 1}, {makes: Ghostweave Cord}]`
- new: `- [Ghostweave Cord, 215, 230, 245, 260, drop, null, null, {Bolt of Runecloth: 4, Ghost Dye: 1, Ironweb Spider Silk: 1, Rune Thread: 1}, {makes: Ghostweave Cord, where: "drop: Haldarr Trickster (Azshara) 92/7362"}]`
L311
- old: `- [Gilded Waistcord, 215, 230, 245, 260, favor, null, null, {Bolt of Runecloth: 8, Heavy Silken Thread: 4, Magenta Dye: 8, Cerulean Dye: 5, Gold Bar: 12}, {where: "60 Merchant's Favor"}]`
- new: `- [Gilded Waistcord, 215, 230, 245, 260, favor, null, null, {Bolt of Runecloth: 8, Heavy Silken Thread: 4, Magenta Dye: 8, Cerulean Dye: 5, Gold Bar: 12}, {where: "Jim'bek (The Barrens), 60 Merchant's Favor", requires: Friendly with the vendor faction}]`
L314
- old: `- [Runecloth Bag, 215, 230, 245, 260, vendor, 12000, null, {Bolt of Runecloth: 5, Rugged Leather: 2, Rune Thread: 1, Magenta Dye: 4, Cerulean Dye: 2}, {where: "Qia (Winterspring), limited", stop: Winterspring, makes: Runecloth Bag}]`
- new: `- [Runecloth Bag, 215, 230, 245, 260, drop, null, null, {Bolt of Runecloth: 5, Rugged Leather: 2, Rune Thread: 1, Magenta Dye: 4, Cerulean Dye: 2}, {where: "drop: Ice Thistle Yeti (Winterspring) 459/49615", makes: Runecloth Bag}]`
L315
- old: `- [Runecloth Reagent Bag, 215, 230, 245, 260, favor, null, null, {Bolt of Runecloth: 5, Rugged Leather: 2, Rune Thread: 1, Viridian Dye: 1}, {where: "60 Merchant's Favor", makes: Runecloth Reagent Bag}]`
- new: `- [Runecloth Reagent Bag, 215, 230, 245, 260, favor, null, null, {Bolt of Runecloth: 5, Rugged Leather: 2, Rune Thread: 1, Viridian Dye: 1}, {where: "Jim'bek (The Barrens), 60 Merchant's Favor", makes: Runecloth Reagent Bag, requires: Friendly with the vendor faction}]`
L316
- old: `- [Runecloth Robe, 215, 230, 245, 260, vendor, 12000, null, {Bolt of Runecloth: 5, Ironweb Spider Silk: 1, Rune Thread: 1}, {where: "Darnall (Moonglade), limited", stop: Moonglade, makes: Runecloth Robe}]`
- new: `- [Runecloth Robe, 215, 230, 245, 260, vendor, 12000, null, {Bolt of Runecloth: 5, Ironweb Spider Silk: 1, Rune Thread: 1}, {where: Darnall (Moonglade), stop: Moonglade, makes: Runecloth Robe}]`
L320
- old: `- [Runecloth Cloak, 220, 240, 255, 270, vendor, 12000, null, {Bolt of Runecloth: 4, Ironweb Spider Silk: 1, Rune Thread: 1}, {where: "Darnall (Moonglade), limited", stop: Moonglade, makes: Runecloth Cloak}]`
- new: `- [Runecloth Cloak, 220, 240, 255, 270, vendor, 12000, null, {Bolt of Runecloth: 4, Ironweb Spider Silk: 1, Rune Thread: 1}, {where: Darnall (Moonglade), stop: Moonglade, makes: Runecloth Cloak}]`
L328
- old: `- [Cenarion Herb Bag, 230, 245, 260, 275, vendor, 20000, null, {Bolt of Runecloth: 5, Purple Lotus: 10, Morrowgrain: 8, Rune Thread: 2}, {where: Mishta (Silithus), stop: Silithus, makes: Cenarion Herb Bag}]`
- new: `- [Cenarion Herb Bag, 230, 245, 260, 275, reputation, 20000, null, {Bolt of Runecloth: 5, Purple Lotus: 10, Morrowgrain: 8, Rune Thread: 2}, {where: Mishta (Silithus), stop: Silithus, makes: Cenarion Herb Bag, requires: Cenarion Circle - Friendly}]`
L331
- old: `- [Felcloth Pants, 230, 245, 260, 275, vendor, 16000, null, {Bolt of Runecloth: 5, Felcloth: 4, Rune Thread: 1}, {where: "Lorelae Wintersong (Moonglade), limited", stop: Moonglade, makes: Felcloth Pants}]`
- new: `- [Felcloth Pants, 230, 245, 260, 275, vendor, 16000, null, {Bolt of Runecloth: 5, Felcloth: 4, Rune Thread: 1}, {where: Lorelae Wintersong (Moonglade), stop: Moonglade, makes: Felcloth Pants}]`
L332
- old: `- [Runecloth Gloves, 230, 245, 260, 275, vendor, 16000, null, {Bolt of Runecloth: 4, Rugged Leather: 4, Rune Thread: 1}, {where: "Qia (Winterspring), limited", stop: Winterspring, makes: Runecloth Gloves}]`
- new: `- [Runecloth Gloves, 230, 245, 260, 275, vendor, 16000, null, {Bolt of Runecloth: 4, Rugged Leather: 4, Rune Thread: 1}, {where: Qia (Winterspring), stop: Winterspring, makes: Runecloth Gloves}]`
L335
- old: `- [Black Gloves, 235, 240, 240, 240, unknown, null, null, {Bolt of Runecloth: 8, Heavy Silken Thread: 4, Magenta Dye: 4, Cerulean Dye: 4, Black Pearl: 4}]`
- new: `- [Black Gloves, 235, 240, 240, 240, drop, null, null, {Bolt of Runecloth: 8, Heavy Silken Thread: 4, Magenta Dye: 4, Cerulean Dye: 4, Black Pearl: 4}, {where: "dungeon bosses, e.g. Princess Theradras (Maraudon) 93/12296"}]`
L338
- old: `- [Gilded Gloves, 235, 240, 240, 240, unknown, null, null, {Bolt of Runecloth: 8, Heavy Silken Thread: 4, Magenta Dye: 4, Cerulean Dye: 4, Gold Bar: 4}]`
- new: `- [Gilded Gloves, 235, 240, 240, 240, drop, null, null, {Bolt of Runecloth: 8, Heavy Silken Thread: 4, Magenta Dye: 4, Cerulean Dye: 4, Gold Bar: 4}, {where: "dungeon bosses, e.g. Princess Theradras (Maraudon) 95/12296"}]`
L347
- old: `- [Gilded Sandals, 235, 250, 265, 280, favor, null, null, {Bolt of Runecloth: 10, Heavy Silken Thread: 4, Magenta Dye: 10, Cerulean Dye: 6, Gold Bar: 14, Pristine Leather: 4}, {where: "90 Merchant's Favor"}]`
- new: `- [Gilded Sandals, 235, 250, 265, 280, favor, null, null, {Bolt of Runecloth: 10, Heavy Silken Thread: 4, Magenta Dye: 10, Cerulean Dye: 6, Gold Bar: 14, Pristine Leather: 4}, {where: "Jim'bek (The Barrens), 90 Merchant's Favor", requires: Honored with the vendor faction}]`
L350
- old: `- [Runecloth Boots, 235, 250, 265, 280, vendor, 20000, null, {Bolt of Runecloth: 4, Ironweb Spider Silk: 2, Rugged Leather: 4, Rune Thread: 1}, {where: "Darnall (Moonglade), limited", stop: Moonglade, makes: Runecloth Boots}]`
- new: `- [Runecloth Boots, 235, 250, 265, 280, vendor, 20000, null, {Bolt of Runecloth: 4, Ironweb Spider Silk: 2, Rugged Leather: 4, Rune Thread: 1}, {where: Darnall (Moonglade), stop: Moonglade, makes: Runecloth Boots}]`
L361
- old: `- [Green Winter Clothes, 250, 250, 252, 255, unknown, null, null, {Bolt of Runecloth: 4, Bolt of Woolen Cloth: 1, Green Dye: 2, Rune Thread: 1}]`
- new: `- [Green Winter Clothes, 250, 250, 252, 255, vendor, 5000, null, {Bolt of Runecloth: 4, Bolt of Woolen Cloth: 1, Green Dye: 2, Rune Thread: 1}, {where: "Nardstrum Copperpinch (Undercity), Winter Veil only", stop: Undercity}]`
L362
- old: `- [Red Winter Clothes, 250, 250, 252, 255, unknown, null, null, {Bolt of Runecloth: 4, Bolt of Woolen Cloth: 1, Red Dye: 2, Rune Thread: 1}]`
- new: `- [Red Winter Clothes, 250, 250, 252, 255, vendor, 5000, null, {Bolt of Runecloth: 4, Bolt of Woolen Cloth: 1, Red Dye: 2, Rune Thread: 1}, {where: "Wulmort Jinglepocket (Ironforge), Winter Veil only", faction: alliance}]`
L364
- old: `- [Ghostweave Mantle, 250, 265, 280, 295, unknown, null, null, {Bolt of Runecloth: 5, Ghost Dye: 3, Ironweb Spider Silk: 1, Rune Thread: 1}, {makes: Ghostweave Mantle}]`
- new: `- [Ghostweave Mantle, 250, 265, 280, 295, drop, null, null, {Bolt of Runecloth: 5, Ghost Dye: 3, Ironweb Spider Silk: 1, Rune Thread: 1}, {makes: Ghostweave Mantle, where: "drop: Dreadmaul Warlock (Blasted Lands) 8/609"}]`
L365
- old: `- [Runecloth Cuffs, 250, 265, 280, 295, vendor, 100000, null, {Bolt of Runecloth: 5, Ironweb Spider Silk: 1, Rune Thread: 1}, {where: Pexmit (Mount Hyjal), stop: Mount Hyjal, makes: Runecloth Cuffs}]`
- new: `- [Runecloth Cuffs, 250, 265, 280, 295, vendor, 100000, null, {Bolt of Runecloth: 5, Ironweb Spider Silk: 1, Rune Thread: 1}, {where: "Pexmit (Mount Hyjal); or free from the Horde quest Threading a Solution (6 Bolts of Runecloth to Mez'dan, Elderwild)", stop: Mount Hyjal, makes: Runecloth Cuffs}]`
L367
- old: `- [Ghostweave Boots, 255, 265, 280, 295, unknown, null, null, {Bolt of Runecloth: 4, Ghost Dye: 2, Ironweb Spider Silk: 1, Rugged Leather: 2, Rune Thread: 1}, {makes: Ghostweave Boots}]`
- new: `- [Ghostweave Boots, 255, 265, 280, 295, drop, null, null, {Bolt of Runecloth: 4, Ghost Dye: 2, Ironweb Spider Silk: 1, Rugged Leather: 2, Rune Thread: 1}, {makes: Ghostweave Boots, where: "drop: Plague Ravager (Eastern Plaguelands) 42/2079"}]`
L368
- old: `- [Argent Boots, 255, 270, 285, 300, vendor, 22000, null, {Bolt of Runecloth: 6, Enchanted Leather: 4, Golden Pearl: 2, Guardian Stone: 2, Ironweb Spider Silk: 2}, {where: Quartermaster Miranda Breechlock (Eastern Plaguelands), stop: Eastern Plaguelands, makes: Argent Boots}]`
- new: `- [Argent Boots, 255, 270, 285, 300, reputation, 22000, null, {Bolt of Runecloth: 6, Enchanted Leather: 4, Golden Pearl: 2, Guardian Stone: 2, Ironweb Spider Silk: 2}, {where: Argent Quartermaster Lightspark (Western Plaguelands) or Hasana (Tirisfal Glades), stop: Western Plaguelands, makes: Argent Boots, requires: Argent Dawn - Honored}]`
L372
- old: `- [Mooncloth Reagent Bag, 255, 270, 285, 300, vendor, null, null, {Bolt of Runecloth: 4, Mooncloth: 1, Rune Thread: 1, Viridian Dye: 10, Magenta Dye: 1, Cerulean Dye: 1}, {where: Dala Fairmaw (Mount Hyjal), stop: Mount Hyjal, makes: Mooncloth Reagent Bag}]`
- new: `- [Mooncloth Reagent Bag, 255, 270, 285, 300, reputation, null, null, {Bolt of Runecloth: 4, Mooncloth: 1, Rune Thread: 1, Viridian Dye: 10, Magenta Dye: 1, Cerulean Dye: 1}, {where: "Dala Fairmaw (Mount Hyjal), 10 Deadwood Tribal Beads", stop: Mount Hyjal, makes: Mooncloth Reagent Bag, requires: Barkskin Burrow - Honored}]`
L373
- old: `- [Satchel of Cenarius, 255, 270, 285, 300, vendor, 50000, null, {Bolt of Runecloth: 6, Mooncloth: 2, Black Lotus: 1, Ironweb Spider Silk: 4}, {where: Mishta (Silithus), stop: Silithus, makes: Satchel of Cenarius}]`
- new: `- [Satchel of Cenarius, 255, 270, 285, 300, reputation, 50000, null, {Bolt of Runecloth: 6, Mooncloth: 2, Black Lotus: 1, Ironweb Spider Silk: 4}, {where: "Mishta (Silithus): Classic vendor, not on Wowhead Forever", stop: Silithus, makes: Satchel of Cenarius, requires: Cenarion Circle - Revered}]`
L374
- old: `- [Wisdom of the Timbermaw, 255, 270, 285, 300, vendor, 22000, null, {Bolt of Runecloth: 8, Essence of Earth: 3, Living Essence: 3, Ironweb Spider Silk: 2}, {where: Meilosh (Felwood), stop: Felwood, makes: Wisdom of the Timbermaw}]`
- new: `- [Wisdom of the Timbermaw, 255, 270, 285, 300, reputation, 22000, null, {Bolt of Runecloth: 8, Essence of Earth: 3, Living Essence: 3, Ironweb Spider Silk: 2}, {where: Meilosh (Felwood), stop: Felwood, makes: Wisdom of the Timbermaw, requires: Timbermaw Hold - Honored}]`
L382
- old: `- [Gordok Ogre Suit, 270, 285, 290, 295, unknown, null, null, {Bolt of Runecloth: 2, Rugged Leather: 4, Ogre Tannin: 1, Rune Thread: 1}, {makes: Gordok Ogre Suit}]`
- new: `- [Gordok Ogre Suit, 270, 285, 290, 295, quest, null, null, {Bolt of Runecloth: 2, Rugged Leather: 4, Ogre Tannin: 1, Rune Thread: 1}, {makes: Gordok Ogre Suit, where: "quest The Gordok Ogre Suit (5518), Dire Maul"}]`
L384
- old: `- [Mooncloth Boots, 270, 285, 300, 315, unknown, null, null, {Bolt of Runecloth: 6, Mooncloth: 4, Black Pearl: 2, Rune Thread: 1}]`
- new: `- [Mooncloth Boots, 270, 285, 300, 315, quest, null, null, {Bolt of Runecloth: 6, Mooncloth: 4, Black Pearl: 2, Rune Thread: 1}, {where: quest Sacred Cloth (6032)}]`
L385
- old: `- [Mooncloth Robe, 275, 290, 305, 320, vendor, 40000, null, {Bolt of Runecloth: 6, Mooncloth: 4, Golden Pearl: 2, Rune Thread: 2}, {where: "Shen'dralar Provisioner (Dire Maul)", stop: Dire Maul, makes: Mooncloth Robe}]`
- new: `- [Mooncloth Robe, 275, 290, 305, 320, drop, null, null, {Bolt of Runecloth: 6, Mooncloth: 4, Golden Pearl: 2, Rune Thread: 2}, {where: "drop: Wildspawn Hellcaller (Dire Maul) 10/1296", makes: Mooncloth Robe}]`
L391
- old: `- [Mooncloth Gloves, 280, 295, 310, 325, unknown, null, null, {Bolt of Runecloth: 12, Mooncloth: 6, Golden Pearl: 2, Rune Thread: 2}]`
- new: `- [Mooncloth Gloves, 280, 295, 310, 325, drop, null, null, {Bolt of Runecloth: 12, Mooncloth: 6, Golden Pearl: 2, Rune Thread: 2}, {where: "Knot Thimblejack's Cache (Dire Maul) 109/849"}]`
L392
- old: `- ["Swarmtender's Gloves", 285, 290, 292, 295, vendor, 75000, null, {Bolt of Runecloth: 4, Small Brilliant Shard: 1, Essence of Water: 3, Rune Thread: 6}, {where: Mishta (Silithus), stop: Silithus, makes: "Swarmtender's Gloves"}]`
- new: `- ["Swarmtender's Gloves", 285, 290, 292, 295, reputation, 75000, null, {Bolt of Runecloth: 4, Small Brilliant Shard: 1, Essence of Water: 3, Rune Thread: 6}, {where: Mishta (Silithus), stop: Silithus, makes: "Swarmtender's Gloves", requires: Cenarion Circle - Friendly}]`
L393
- old: `- [Venomspew Gloves, 285, 290, 292, 295, vendor, 75000, null, {Bolt of Runecloth: 4, Small Brilliant Shard: 1, Essence of Air: 3, Rune Thread: 6}, {where: Mishta (Silithus), stop: Silithus, makes: Venomspew Gloves}]`
- new: `- [Venomspew Gloves, 285, 290, 292, 295, reputation, 75000, null, {Bolt of Runecloth: 4, Small Brilliant Shard: 1, Essence of Air: 3, Rune Thread: 6}, {where: Mishta (Silithus), stop: Silithus, makes: Venomspew Gloves, requires: Cenarion Circle - Friendly}]`
L395
- old: `- [Runed Stygian Boots, 285, 300, 315, 330, unknown, null, null, {Bolt of Runecloth: 4, Dark Rune: 6, Felcloth: 4, Enchanted Leather: 2, Ironweb Spider Silk: 2}, {makes: Runed Stygian Boots}]`
- new: `- [Runed Stygian Boots, 285, 300, 315, 330, drop, null, null, {Bolt of Runecloth: 4, Dark Rune: 6, Felcloth: 4, Enchanted Leather: 2, Ironweb Spider Silk: 2}, {makes: Runed Stygian Boots, where: "Decoded True Believer Clippings 4/306"}]`
L397
- old: `- ["Swarmtender's Cord", 290, 295, 297, 300, vendor, 75000, null, {Bolt of Runecloth: 6, Small Brilliant Shard: 1, Essence of Water: 3, Rune Thread: 6}, {where: Mishta (Silithus), stop: Silithus, makes: "Swarmtender's Cord"}]`
- new: `- ["Swarmtender's Cord", 290, 295, 297, 300, reputation, 75000, null, {Bolt of Runecloth: 6, Small Brilliant Shard: 1, Essence of Water: 3, Rune Thread: 6}, {where: Mishta (Silithus), stop: Silithus, makes: "Swarmtender's Cord", requires: Cenarion Circle - Honored}]`
L398
- old: `- [Venomspew Cord, 290, 295, 297, 300, vendor, 75000, null, {Bolt of Runecloth: 6, Small Brilliant Shard: 1, Essence of Air: 3, Rune Thread: 6}, {where: Mishta (Silithus), stop: Silithus}]`
- new: `- [Venomspew Cord, 290, 295, 297, 300, reputation, 75000, null, {Bolt of Runecloth: 6, Small Brilliant Shard: 1, Essence of Air: 3, Rune Thread: 6}, {where: Mishta (Silithus), stop: Silithus, requires: Cenarion Circle - Honored}]`
L399
- old: `- [Mantle of the Timbermaw, 290, 305, 319, 334, vendor, 40000, null, {Mooncloth: 5, Essence of Earth: 5, Living Essence: 5, Ironweb Spider Silk: 2}, {where: Meilosh (Felwood), stop: Felwood, makes: Mantle of the Timbermaw}]`
- new: `- [Mantle of the Timbermaw, 290, 305, 319, 334, reputation, 40000, null, {Mooncloth: 5, Essence of Earth: 5, Living Essence: 5, Ironweb Spider Silk: 2}, {where: Meilosh (Felwood), stop: Felwood, makes: Mantle of the Timbermaw, requires: Timbermaw Hold - Revered}]`
L400
- old: `- [Argent Shoulders, 290, 305, 320, 335, vendor, 40000, null, {Mooncloth: 5, Guardian Stone: 2, Ironweb Spider Silk: 2}, {where: Quartermaster Miranda Breechlock (Eastern Plaguelands), stop: Eastern Plaguelands, makes: Argent Shoulders}]`
- new: `- [Argent Shoulders, 290, 305, 320, 335, reputation, 40000, null, {Mooncloth: 5, Guardian Stone: 2, Ironweb Spider Silk: 2}, {where: Argent Quartermaster Lightspark (Western Plaguelands) or Hasana (Tirisfal Glades), stop: Western Plaguelands, makes: Argent Shoulders, requires: Argent Dawn - Revered}]`
L401
- old: `- ["Swarmtender's Footpads", 295, 295, 297, 300, vendor, 75000, null, {Bolt of Runecloth: 5, Small Brilliant Shard: 1, Essence of Water: 3, Rune Thread: 6}, {where: Mishta (Silithus), stop: Silithus, makes: "Swarmtender's Footpads"}]`
- new: `- ["Swarmtender's Footpads", 295, 295, 297, 300, reputation, 75000, null, {Bolt of Runecloth: 5, Small Brilliant Shard: 1, Essence of Water: 3, Rune Thread: 6}, {where: Mishta (Silithus), stop: Silithus, makes: "Swarmtender's Footpads", requires: Cenarion Circle - Honored}]`
L402
- old: `- [Venomspew Footpads, 295, 295, 297, 300, vendor, 75000, null, {Bolt of Runecloth: 5, Small Brilliant Shard: 1, Essence of Air: 3, Rune Thread: 6}, {where: Mishta (Silithus), stop: Silithus, makes: Venomspew Footpads}]`
- new: `- [Venomspew Footpads, 295, 295, 297, 300, reputation, 75000, null, {Bolt of Runecloth: 5, Small Brilliant Shard: 1, Essence of Air: 3, Rune Thread: 6}, {where: Mishta (Silithus), stop: Silithus, makes: Venomspew Footpads, requires: Cenarion Circle - Honored}]`
L408
- old: `- [Loom, 300, 300, 300, 300, unknown, null, null, {Bottled Screams: 1, Bolt of Runecloth: 4, Simple Wood: 4}, {makes: Loom}]`
- new: `- [Loom, 300, 300, 300, 300, drop, null, null, {Bottled Screams: 1, Bolt of Runecloth: 4, Simple Wood: 4}, {makes: Loom, where: "Blueprint: Loom, drop: Baroness Anastari (Stratholme) 1275/19401"}]`
L409
- old: `- [Cloak of Earth and Sky, 300, 310, 317, 325, unknown, null, null, {Malleable Essence of Nature: 1, Mooncloth: 1, Bolt of Runecloth: 5}, {makes: Cloak of Earth and Sky}]`
- new: `- [Cloak of Earth and Sky, 300, 310, 317, 325, drop, null, null, {Malleable Essence of Nature: 1, Mooncloth: 1, Bolt of Runecloth: 5}, {makes: Cloak of Earth and Sky, where: "elite creatures in Hyjal Summit and The Barrow Deeps, e.g. Druid of the Claw (Hyjal Summit) 5/2888; binds when picked up"}]`
L410
- old: `- [Fel Cape, 300, 310, 317, 325, unknown, null, null, {Malleable Essence of Nature: 1, Mooncloth: 1, Bolt of Runecloth: 5}, {makes: Fel Cape}]`
- new: `- [Fel Cape, 300, 310, 317, 325, drop, null, null, {Malleable Essence of Nature: 1, Mooncloth: 1, Bolt of Runecloth: 5}, {makes: Fel Cape, where: "elite creatures in Hyjal Summit and The Barrow Deeps, e.g. Frost Elemental (The Barrow Deeps) 11/28184; binds when picked up"}]`
L411
- old: `- [Felblood Soul Bag, 300, 310, 317, 325, unknown, null, null, {Felcloth: 8, Bolt of Runecloth: 6}, {makes: Felblood Soul Bag}]`
- new: `- [Felblood Soul Bag, 300, 310, 317, 325, drop, null, null, {Felcloth: 8, Bolt of Runecloth: 6}, {makes: Felblood Soul Bag, where: "elite creatures in Hyjal Summit and The Barrow Deeps, e.g. Frost Elemental (The Barrow Deeps) 9/28184; binds when picked up"}]`
L412
- old: `- [Mana-infused Cord, 300, 310, 317, 325, unknown, null, null, {Malleable Essence of Nature: 2, Mooncloth: 2, Bolt of Runecloth: 7}]`
- new: `- [Mana-infused Cord, 300, 310, 317, 325, drop, null, null, {Malleable Essence of Nature: 2, Mooncloth: 2, Bolt of Runecloth: 7}, {where: "elite creatures in Hyjal Summit and The Barrow Deeps, e.g. Frost Elemental (The Barrow Deeps) 11/28184; binds when picked up"}]`
L413
- old: `- [Rime-encrusted Boots, 300, 310, 317, 325, unknown, null, null, {Malleable Essence of Nature: 2, Mooncloth: 2, Bolt of Runecloth: 7}]`
- new: `- [Rime-encrusted Boots, 300, 310, 317, 325, drop, null, null, {Malleable Essence of Nature: 2, Mooncloth: 2, Bolt of Runecloth: 7}, {where: "elite creatures in Hyjal Summit and The Barrow Deeps, e.g. Druid of the Claw (Hyjal Summit) 10/2888; binds when picked up"}]`
L414
- old: `- [Robes of Fiery Devastation, 300, 310, 317, 325, unknown, null, null, {Malleable Essence of Nature: 3, Mooncloth: 3, Bolt of Runecloth: 9}, {makes: Robes of Fiery Devastation}]`
- new: `- [Robes of Fiery Devastation, 300, 310, 317, 325, drop, null, null, {Malleable Essence of Nature: 3, Mooncloth: 3, Bolt of Runecloth: 9}, {makes: Robes of Fiery Devastation, where: "elite creatures in Hyjal Summit and The Barrow Deeps, e.g. Frost Elemental (The Barrow Deeps) 8/28184; binds when picked up"}]`
L415
- old: `- [Boots of Conviction, 300, 320, 325, 330, vendor, null, null, {Malleable Essence of Nature: 3, Mooncloth: 2, Bolt of Runecloth: 16, Rune Thread: 8}, {where: Aisarra Nightmeadow (Mount Hyjal), stop: Mount Hyjal}]`
- new: `- [Boots of Conviction, 300, 320, 325, 330, reputation, null, null, {Malleable Essence of Nature: 3, Mooncloth: 2, Bolt of Runecloth: 16, Rune Thread: 8}, {where: "Aisarra Nightmeadow (Mount Hyjal), 1 Seal of Armorcrafting", stop: Mount Hyjal, requires: more Guardians of Hyjal reputation and the Boots specialization}]`
L416
- old: `- [Demonheart Boots, 300, 320, 325, 330, vendor, null, null, {Malleable Essence of Nature: 3, Mooncloth: 2, Bolt of Runecloth: 16, Rune Thread: 8}, {where: Aisarra Nightmeadow (Mount Hyjal), stop: Mount Hyjal}]`
- new: `- [Demonheart Boots, 300, 320, 325, 330, reputation, null, null, {Malleable Essence of Nature: 3, Mooncloth: 2, Bolt of Runecloth: 16, Rune Thread: 8}, {where: "Aisarra Nightmeadow (Mount Hyjal), 1 Seal of Armorcrafting", stop: Mount Hyjal, requires: more Guardians of Hyjal reputation and the Boots specialization}]`
L417
- old: `- [Demonheart Gloves, 300, 320, 325, 330, vendor, null, null, {Malleable Essence of Nature: 3, Mooncloth: 2, Bolt of Runecloth: 16, Rune Thread: 8}, {where: Aisarra Nightmeadow (Mount Hyjal), stop: Mount Hyjal}]`
- new: `- [Demonheart Gloves, 300, 320, 325, 330, reputation, null, null, {Malleable Essence of Nature: 3, Mooncloth: 2, Bolt of Runecloth: 16, Rune Thread: 8}, {where: "Aisarra Nightmeadow (Mount Hyjal), 1 Seal of Armorcrafting", stop: Mount Hyjal, requires: more Guardians of Hyjal reputation and the Gloves specialization}]`
L418
- old: `- [Demonheart Leggings, 300, 320, 325, 330, vendor, null, null, {Malleable Essence of Nature: 5, Mooncloth: 3, Bolt of Runecloth: 22, Rune Thread: 8}, {where: Aisarra Nightmeadow (Mount Hyjal), stop: Mount Hyjal, makes: Demonheart Leggings}]`
- new: `- [Demonheart Leggings, 300, 320, 325, 330, reputation, null, null, {Malleable Essence of Nature: 5, Mooncloth: 3, Bolt of Runecloth: 22, Rune Thread: 8}, {where: "Aisarra Nightmeadow (Mount Hyjal), 1 Seal of Armorcrafting", stop: Mount Hyjal, makes: Demonheart Leggings, requires: Guardians of Hyjal - Friendly and the quest Friendly Advice}]`
L419
- old: `- [Demonheart Spaulders, 300, 320, 325, 330, vendor, null, null, {Malleable Essence of Nature: 3, Mooncloth: 2, Bolt of Runecloth: 16, Rune Thread: 8}, {where: Aisarra Nightmeadow (Mount Hyjal), stop: Mount Hyjal}]`
- new: `- [Demonheart Spaulders, 300, 320, 325, 330, reputation, null, null, {Malleable Essence of Nature: 3, Mooncloth: 2, Bolt of Runecloth: 16, Rune Thread: 8}, {where: "Aisarra Nightmeadow (Mount Hyjal), 1 Seal of Armorcrafting", stop: Mount Hyjal, requires: more Guardians of Hyjal reputation and the Shoulders specialization}]`
L420
- old: `- [Gloves of Conviction, 300, 320, 325, 330, vendor, null, null, {Malleable Essence of Nature: 3, Mooncloth: 2, Bolt of Runecloth: 16, Rune Thread: 8}, {where: Aisarra Nightmeadow (Mount Hyjal), stop: Mount Hyjal}]`
- new: `- [Gloves of Conviction, 300, 320, 325, 330, reputation, null, null, {Malleable Essence of Nature: 3, Mooncloth: 2, Bolt of Runecloth: 16, Rune Thread: 8}, {where: "Aisarra Nightmeadow (Mount Hyjal), 1 Seal of Armorcrafting", stop: Mount Hyjal, requires: more Guardians of Hyjal reputation and the Gloves specialization}]`
L421
- old: `- [Handguards of Conviction, 300, 320, 325, 330, vendor, null, null, {Malleable Essence of Nature: 3, Mooncloth: 2, Bolt of Runecloth: 16, Rune Thread: 8}, {where: Aisarra Nightmeadow (Mount Hyjal), stop: Mount Hyjal}]`
- new: `- [Handguards of Conviction, 300, 320, 325, 330, reputation, null, null, {Malleable Essence of Nature: 3, Mooncloth: 2, Bolt of Runecloth: 16, Rune Thread: 8}, {where: "Aisarra Nightmeadow (Mount Hyjal), 1 Seal of Armorcrafting", stop: Mount Hyjal, requires: more Guardians of Hyjal reputation and the Gloves specialization}]`
L422
- old: `- [Leggings of Conviction, 300, 320, 325, 330, vendor, null, null, {Malleable Essence of Nature: 5, Mooncloth: 3, Bolt of Runecloth: 22, Rune Thread: 8}, {where: Aisarra Nightmeadow (Mount Hyjal), stop: Mount Hyjal, makes: Leggings of Conviction}]`
- new: `- [Leggings of Conviction, 300, 320, 325, 330, reputation, null, null, {Malleable Essence of Nature: 5, Mooncloth: 3, Bolt of Runecloth: 22, Rune Thread: 8}, {where: "Aisarra Nightmeadow (Mount Hyjal), 1 Seal of Armorcrafting", stop: Mount Hyjal, makes: Leggings of Conviction, requires: Guardians of Hyjal - Friendly and the quest Friendly Advice}]`
L423
- old: `- [Manaflare Boots, 300, 320, 325, 330, vendor, null, null, {Malleable Essence of Nature: 3, Mooncloth: 2, Bolt of Runecloth: 16, Rune Thread: 8}, {where: Aisarra Nightmeadow (Mount Hyjal), stop: Mount Hyjal}]`
- new: `- [Manaflare Boots, 300, 320, 325, 330, reputation, null, null, {Malleable Essence of Nature: 3, Mooncloth: 2, Bolt of Runecloth: 16, Rune Thread: 8}, {where: "Aisarra Nightmeadow (Mount Hyjal), 1 Seal of Armorcrafting", stop: Mount Hyjal, requires: more Guardians of Hyjal reputation and the Boots specialization}]`
L424
- old: `- [Manaflare Gloves, 300, 320, 325, 330, vendor, null, null, {Malleable Essence of Nature: 3, Mooncloth: 2, Bolt of Runecloth: 16, Rune Thread: 8}, {where: Aisarra Nightmeadow (Mount Hyjal), stop: Mount Hyjal}]`
- new: `- [Manaflare Gloves, 300, 320, 325, 330, reputation, null, null, {Malleable Essence of Nature: 3, Mooncloth: 2, Bolt of Runecloth: 16, Rune Thread: 8}, {where: "Aisarra Nightmeadow (Mount Hyjal), 1 Seal of Armorcrafting", stop: Mount Hyjal, requires: more Guardians of Hyjal reputation and the Gloves specialization}]`
L425
- old: `- [Manaflare Mantle, 300, 320, 325, 330, vendor, null, null, {Malleable Essence of Nature: 3, Mooncloth: 2, Bolt of Runecloth: 16, Rune Thread: 8}, {where: Aisarra Nightmeadow (Mount Hyjal), stop: Mount Hyjal}]`
- new: `- [Manaflare Mantle, 300, 320, 325, 330, reputation, null, null, {Malleable Essence of Nature: 3, Mooncloth: 2, Bolt of Runecloth: 16, Rune Thread: 8}, {where: "Aisarra Nightmeadow (Mount Hyjal), 1 Seal of Armorcrafting", stop: Mount Hyjal, requires: more Guardians of Hyjal reputation and the Shoulders specialization}]`
L426
- old: `- [Manaflare Pants, 300, 320, 325, 330, vendor, null, null, {Malleable Essence of Nature: 5, Mooncloth: 3, Bolt of Runecloth: 22, Rune Thread: 8}, {where: Aisarra Nightmeadow (Mount Hyjal), stop: Mount Hyjal, makes: Manaflare Pants}]`
- new: `- [Manaflare Pants, 300, 320, 325, 330, reputation, null, null, {Malleable Essence of Nature: 5, Mooncloth: 3, Bolt of Runecloth: 22, Rune Thread: 8}, {where: "Aisarra Nightmeadow (Mount Hyjal), 1 Seal of Armorcrafting", stop: Mount Hyjal, makes: Manaflare Pants, requires: Guardians of Hyjal - Friendly and the quest Friendly Advice}]`
L427
- old: `- [Mantle of Conviction, 300, 320, 325, 330, vendor, null, null, {Malleable Essence of Nature: 3, Mooncloth: 2, Bolt of Runecloth: 16, Rune Thread: 8}, {where: Aisarra Nightmeadow (Mount Hyjal), stop: Mount Hyjal}]`
- new: `- [Mantle of Conviction, 300, 320, 325, 330, reputation, null, null, {Malleable Essence of Nature: 3, Mooncloth: 2, Bolt of Runecloth: 16, Rune Thread: 8}, {where: "Aisarra Nightmeadow (Mount Hyjal), 1 Seal of Armorcrafting", stop: Mount Hyjal, requires: more Guardians of Hyjal reputation and the Shoulders specialization}]`
L428
- old: `- [Pants of Conviction, 300, 320, 325, 330, vendor, null, null, {Malleable Essence of Nature: 5, Mooncloth: 3, Bolt of Runecloth: 22, Rune Thread: 8}, {where: Aisarra Nightmeadow (Mount Hyjal), stop: Mount Hyjal}]`
- new: `- [Pants of Conviction, 300, 320, 325, 330, reputation, null, null, {Malleable Essence of Nature: 5, Mooncloth: 3, Bolt of Runecloth: 22, Rune Thread: 8}, {where: "Aisarra Nightmeadow (Mount Hyjal), 1 Seal of Armorcrafting", stop: Mount Hyjal, requires: Guardians of Hyjal - Friendly and the quest Friendly Advice}]`
L429
- old: `- [Pauldrons of Conviction, 300, 320, 325, 330, vendor, null, null, {Malleable Essence of Nature: 3, Mooncloth: 2, Bolt of Runecloth: 16, Rune Thread: 8}, {where: Aisarra Nightmeadow (Mount Hyjal), stop: Mount Hyjal}]`
- new: `- [Pauldrons of Conviction, 300, 320, 325, 330, reputation, null, null, {Malleable Essence of Nature: 3, Mooncloth: 2, Bolt of Runecloth: 16, Rune Thread: 8}, {where: "Aisarra Nightmeadow (Mount Hyjal), 1 Seal of Armorcrafting", stop: Mount Hyjal, requires: more Guardians of Hyjal reputation and the Shoulders specialization}]`
L430
- old: `- [Treads of Conviction, 300, 320, 325, 330, vendor, null, null, {Malleable Essence of Nature: 3, Mooncloth: 2, Bolt of Runecloth: 16, Rune Thread: 8}, {where: Aisarra Nightmeadow (Mount Hyjal), stop: Mount Hyjal}]`
- new: `- [Treads of Conviction, 300, 320, 325, 330, reputation, null, null, {Malleable Essence of Nature: 3, Mooncloth: 2, Bolt of Runecloth: 16, Rune Thread: 8}, {where: "Aisarra Nightmeadow (Mount Hyjal), 1 Seal of Armorcrafting", stop: Mount Hyjal, requires: more Guardians of Hyjal reputation and the Boots specialization}]`
L431
- old: `- [Bloodvine Boots, 300, 315, 330, 345, vendor, 50000, null, {Mooncloth: 3, Bloodvine: 3, Enchanted Leather: 4, Bolt of Runecloth: 4, Ironweb Spider Silk: 4}, {where: "Rin'wosho the Trader (Stranglethorn Vale)", stop: Stranglethorn Vale}]`
- new: `- [Bloodvine Boots, 300, 315, 330, 345, reputation, 50000, null, {Mooncloth: 3, Bloodvine: 3, Enchanted Leather: 4, Bolt of Runecloth: 4, Ironweb Spider Silk: 4}, {where: "Rin'wosho the Trader (Stranglethorn Vale)", stop: Stranglethorn Vale, requires: Zandalar Tribe - Friendly}]`
L432
- old: `- [Bloodvine Leggings, 300, 315, 330, 345, vendor, 50000, null, {Mooncloth: 4, Bloodvine: 4, Powerful Mojo: 4, Bolt of Runecloth: 4, Ironweb Spider Silk: 2}, {where: "Rin'wosho the Trader (Stranglethorn Vale)", stop: Stranglethorn Vale}]`
- new: `- [Bloodvine Leggings, 300, 315, 330, 345, reputation, 50000, null, {Mooncloth: 4, Bloodvine: 4, Powerful Mojo: 4, Bolt of Runecloth: 4, Ironweb Spider Silk: 2}, {where: "Rin'wosho the Trader (Stranglethorn Vale)", stop: Stranglethorn Vale, requires: Zandalar Tribe - Honored}]`
L433
- old: `- [Bloodvine Vest, 300, 315, 330, 345, vendor, 50000, null, {Mooncloth: 3, Bloodvine: 5, Powerful Mojo: 4, Bolt of Runecloth: 4, Ironweb Spider Silk: 2}, {where: "Rin'wosho the Trader (Stranglethorn Vale)", stop: Stranglethorn Vale}]`
- new: `- [Bloodvine Vest, 300, 315, 330, 345, reputation, 50000, null, {Mooncloth: 3, Bloodvine: 5, Powerful Mojo: 4, Bolt of Runecloth: 4, Ironweb Spider Silk: 2}, {where: "Rin'wosho the Trader (Stranglethorn Vale)", stop: Stranglethorn Vale, requires: Zandalar Tribe - Revered}]`
L435
- old: `- [Bottomless Reagent Bag, 300, 315, 330, 345, unknown, null, null, {Bolt of Runecloth: 8, Mooncloth: 12, Large Brilliant Shard: 2, Pristine Leather: 5, Rune Thread: 2, Pristine Hide: 5, Pristine Scale: 5}, {makes: Bottomless Reagent Bag}]`
- new: `- [Bottomless Reagent Bag, 300, 315, 330, 345, drop, null, null, {Bolt of Runecloth: 8, Mooncloth: 12, Large Brilliant Shard: 2, Pristine Leather: 5, Rune Thread: 2, Pristine Hide: 5, Pristine Scale: 5}, {makes: Bottomless Reagent Bag, where: "drop: Venom Belcher (Stratholme) 1120/31294"}]`
L437
- old: `- [Flarecore Gloves, 300, 315, 330, 345, vendor, 80000, null, {Bolt of Runecloth: 8, Fiery Core: 6, Essence of Fire: 4, Enchanted Leather: 2, Rune Thread: 2}, {where: Lokhtos Darkbargainer (Blackrock Depths), stop: Blackrock Depths}]`
- new: `- [Flarecore Gloves, 300, 315, 330, 345, reputation, 80000, null, {Bolt of Runecloth: 8, Fiery Core: 6, Essence of Fire: 4, Enchanted Leather: 2, Rune Thread: 2}, {where: Lokhtos Darkbargainer (Blackrock Depths), stop: Blackrock Depths, requires: Thorium Brotherhood - Friendly}]`
L438
- old: `- [Flarecore Leggings, 300, 315, 330, 345, vendor, 90000, null, {Mooncloth: 8, Fiery Core: 5, Lava Core: 3, Essence of Fire: 10, Ironweb Spider Silk: 4}, {where: Lokhtos Darkbargainer (Blackrock Depths), stop: Blackrock Depths}]`
- new: `- [Flarecore Leggings, 300, 315, 330, 345, reputation, 90000, null, {Mooncloth: 8, Fiery Core: 5, Lava Core: 3, Essence of Fire: 10, Ironweb Spider Silk: 4}, {where: Lokhtos Darkbargainer (Blackrock Depths), stop: Blackrock Depths, requires: Thorium Brotherhood - Revered}]`
L439
- old: `- [Flarecore Mantle, 300, 315, 330, 345, vendor, 180000, null, {Bolt of Runecloth: 12, Fiery Core: 4, Lava Core: 4, Enchanted Leather: 6, Rune Thread: 2}, {where: Lokhtos Darkbargainer (Blackrock Depths), stop: Blackrock Depths}]`
- new: `- [Flarecore Mantle, 300, 315, 330, 345, reputation, 180000, null, {Bolt of Runecloth: 12, Fiery Core: 4, Lava Core: 4, Enchanted Leather: 6, Rune Thread: 2}, {where: Lokhtos Darkbargainer (Blackrock Depths), stop: Blackrock Depths, requires: Thorium Brotherhood - Honored}]`
L440
- old: `- [Flarecore Robe, 300, 315, 330, 345, vendor, 60000, null, {Mooncloth: 10, Fiery Core: 2, Lava Core: 3, Essence of Fire: 6, Ironweb Spider Silk: 4}, {where: Lokhtos Darkbargainer (Blackrock Depths), stop: Blackrock Depths}]`
- new: `- [Flarecore Robe, 300, 315, 330, 345, reputation, 60000, null, {Mooncloth: 10, Fiery Core: 2, Lava Core: 3, Essence of Fire: 6, Ironweb Spider Silk: 4}, {where: Lokhtos Darkbargainer (Blackrock Depths), stop: Blackrock Depths, requires: Thorium Brotherhood - Honored}]`
L441
- old: `- ["Gaea's Embrace", 300, 315, 330, 345, vendor, 90000, null, {Bloodvine: 1, Mooncloth: 2, Living Essence: 4, Ironweb Spider Silk: 4}, {where: Mishta (Silithus), stop: Silithus}]`
- new: `- ["Gaea's Embrace", 300, 315, 330, 345, reputation, 90000, null, {Bloodvine: 1, Mooncloth: 2, Living Essence: 4, Ironweb Spider Silk: 4}, {where: Mishta (Silithus), stop: Silithus, requires: Cenarion Circle - Revered}]`
L442
- old: `- [Sylvan Crown, 300, 315, 330, 345, vendor, 50000, null, {Bolt of Runecloth: 4, Mooncloth: 4, Living Essence: 3, Ironweb Spider Silk: 3, Bloodvine: 4}, {where: Mishta (Silithus), stop: Silithus}]`
- new: `- [Sylvan Crown, 300, 315, 330, 345, reputation, 50000, null, {Bolt of Runecloth: 4, Mooncloth: 4, Living Essence: 3, Ironweb Spider Silk: 3, Bloodvine: 4}, {where: Mishta (Silithus), stop: Silithus, requires: Cenarion Circle - Honored}]`
L443
- old: `- [Sylvan Shoulders, 300, 315, 330, 345, vendor, 50000, null, {Bolt of Runecloth: 4, Living Essence: 4, Ironweb Spider Silk: 4, Bloodvine: 3}, {where: Mishta (Silithus), stop: Silithus}]`
- new: `- [Sylvan Shoulders, 300, 315, 330, 345, reputation, 50000, null, {Bolt of Runecloth: 4, Living Essence: 4, Ironweb Spider Silk: 4, Bloodvine: 3}, {where: Mishta (Silithus), stop: Silithus, requires: Cenarion Circle - Friendly}]`
L444
- old: `- [Sylvan Vest, 300, 315, 330, 345, vendor, 50000, null, {Bolt of Runecloth: 4, Bloodvine: 3, Living Essence: 2, Ironweb Spider Silk: 3, Mooncloth: 4}, {where: Mishta (Silithus), stop: Silithus}]`
- new: `- [Sylvan Vest, 300, 315, 330, 345, reputation, 50000, null, {Bolt of Runecloth: 4, Bloodvine: 3, Living Essence: 2, Ironweb Spider Silk: 3, Mooncloth: 4}, {where: Mishta (Silithus), stop: Silithus, requires: Cenarion Circle - Revered}]`

Rows left as they are on purpose: the 39 `drop` rows (confirmed); Earthenweave rows and Ghostweave Hood (`auction`,
confirmed as traded drops); Runed Stygian Belt (`auction`: traded, source is the Clippings); the five-colour siblings of
the favor and Artisan's Tier rows not listed above take the same change as their listed sibling (Netherflame / Netherfroth
/ Netherlight / Netherpearl / Nethershine Cuffs as Nethergeld; Black / Fiery / Frothing / Golden / Radiant Waistcord and
Sandals as Gilded; Fiery / Frothing / Radiant Cord as Black; Fiery / Frothing / Golden / Radiant Gloves as Black).

### 5b. `research/tailoring-2026-12-14/data/forever_disenchant_observed.json`
Add (format `[material, chance, average count, sample]`):
`"254131":[[14344,0.048,1,62],[16203,0.323,1.65,62],[16204,0.629,1.69,62]]`
Optional refresh of `"13856"` to Wowhead's 1,395: `[[11176,0.743,3.62,1395],[14343,0.030,1,1395],[16202,0.226,1.69,1395]]`
(average counts kept from the Dec 14 row; only the shares and the sample are new).
Do not add the Crown (17 disenchants, under `DE_MIN_SAMPLE`).

### 5c. `research/studies/2026-12-25-gold-to-raiding.md` section 7
- Table: replace the four rows with section 4's "corrected" column; drop the Silithus row or mark it "needs Cenarion
  Circle Honored: not his".
- Bullet "By stage on the stay-home route": -> `231-254 costs about 13g net (99g of materials, 86g of dust and essence back); 255-299 about 137g on Earthenweave Cuffs disenchanted (1g 81s a Cuff from 62 disenchants on Wowhead Forever, 1g 30s to 2g 32s); the last point about 25g.`
- Bullet "The Earthenweave pieces are not in the disenchant table ... Unmeasured": -> `Earthenweave Cuffs: 62 disenchants on Wowhead Forever (Illusion Dust 39, Greater Eternal Essence 20, Large Brilliant Shard 3). The other seven pieces have no list.`
- Bullet on Silithus: add `The Hyjal Runecloth Cuffs pattern needs no reputation and is the reward of the Horde quest Threading a Solution (6 Bolts of Runecloth to Mez'dan, Elderwild; level 54).`
- Bullet "What 300 gives a healer": replace "The Hyjal vendor's requirement is unchecked." with `Aisarra Nightmeadow sells each pattern for 1 Seal of Armorcrafting; the leg patterns need Guardians of Hyjal Friendly and the quest "Friendly Advice", the other slots more reputation and a chosen specialization (pattern tooltips). Mooncloth Circlet and Shoulders patterns are world drops (raid and world bosses lead the list): bought on the house.`
- Bullet "The mage": "plus the 2g pattern he buys himself" -> `plus the 2g pattern, which binds when picked up: the mage buys her own from Qia in Everlook (unlimited stock).`

### 5d. `config/income60.yaml`
No value change. L29-31 comment may add: `Earthenweave Cuffs (254131, level 60, 62 disenchants) agree: pooled 404 give 1.13 / 0.39 / 0.03.`

### 5e. `src/wowgold/profpath.py` (proposal, not required by the above)
`load_profession` drops unknown extra keys, so `requires:` is carried only as text. A small follow-up: read `requires`
into `Recipe`, and let `auction_crafts` and the detour list skip a recipe whose `requires` he does not meet (his
reputations are synced by the addon since 0.4.0). Until then the `reputation` source kind keeps them out of the plan,
the auction-crafts table (it listed Swarmtender's and Venomspew Footpads, Cenarion Herb Bag, Mooncloth Reagent Bag and
Wisdom of the Timbermaw as crafts to learn) and the detour list.

## 6. Only the owner can check (each under a minute)
1. At the Tailoring window: disenchant the next Earthenweave Cuffs he makes; the addon logs it (narrows the 20/62).
2. Mount Hyjal, Elderwild: does Mez'dan offer "Threading a Solution" to him (level 54+)? It gives the Runecloth Cuffs pattern for 6 Bolts of Runecloth.
3. Mount Hyjal: Pexmit's price for Pattern: Runecloth Cuffs (10g or 9g) and whether it is greyed out; Aisarra Nightmeadow's list (what she asks for, and whether the Seal of Armorcrafting has a visible source).
4. Everlook: Qia's price for Pattern: Mooncloth (2g or 1g 90s) and whether she still sells Pattern: Runecloth Bag (Wowhead: no).
5. Undercity: open Josef Gregorian's and Rhiannon Davis's trainer windows with "available" unticked: highest skill listed (expected: nothing at 195+ on Josef).
6. Undercity: does Josephine Lister (Shadoweave) show Shadoweave Boots to a priest?
7. Reputation pane: is there a faction for the Merchant's Favor vendor Jim'bek (the patterns say "Friendly with this faction"), and his standing with Guardians of Hyjal and Barkskin Burrow.
8. Silithus, if he passes: Mishta's list (does it show Sylvan / Gaea's / Satchel patterns at all?).

## 7. Still unknown
- How a Seal of Armorcrafting is earned; which faction the Merchant's Favor patterns mean.
- Vendors for Satchel of Cenarius, Gaea's Embrace, Sylvan, Bloodvine and Flarecore patterns on Forever (no vendor on Wowhead).
- Sources of Novice Arcanist's / Ardent's Sash, Stormcloth Vest (patterns exist, no source listed); Green Woolen Robe, Boots of Darkness, Felcloth Bag, the four Glacial recipes (no pattern item on Forever).
- Disenchant results of the six other Earthenweave pieces (no data), and the Crown beyond 17.
- Why Wowhead's vendor costs differ from the client's base prices.
- Colours of the five recipes Daryl Stack's page puts at 200 against the yaml's 190/195.
