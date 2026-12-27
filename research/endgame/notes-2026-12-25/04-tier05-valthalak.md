# 04: Tier 0.5 (Devout to Virtuous), Lord Valthalak and the Argent Dawn

Written Dec 25, 2026 for a Horde Holy priest (level 53, 60 about Jan 3, raiding from Jan 12). Grades: measured (his
records or our house data), sourced-T (Forever tooltip, quest tooltip or simulator database read today), sourced-A
(Blizzard post), sourced-B (Forever guides, with the count that agree), sourced-C (one site), still unknown.
Weights used at 60: 1 healing = 1, Spirit 1.34, Intellect 0.84, mp5 2.7, 1% crit 5.4. "Points" below are in that unit.

The short version: the chain exists in Forever, close to the original, with three changes (pieces per spec, a new
summoned boss in place of the Duke of Cynders, a vendor for the other spec's pieces). It costs about **496g** at our
Dec 24 house prices, not 220g: 220g is only the fees. "The Valthalak chain" is not a separate chain: it is the last
stage of this one. Piece for piece the Virtuous set only ties the best free pre-raid drops; its value is the set
bonuses, and the two pieces from the Valthalak stage (Crown, Robe) are not upgrades at all.

## Answers

| Question | Answer | Grade | Source |
|---|---|---|---|
| Does the chain exist in Forever? | Yes, all 29 steps, from An Earnest Proposition to Saving the Best for Last. Every quest has a Forever tooltip with the original requirements | sourced-T; sourced-B (4 guides) | nether quest tooltips 8913-9020; Tavern, ConquestCapped, Method, kami-labs |
| What changed from the original? | (1) The rewards are reissued items (ids 226945-226960), one version per spec: he picks the Holy version at each hand-in. (2) Three Kings of Flame asks for the Ash of Asharell from **Executor Asharell** (level 62 elite, about 92,000 health, summoned at the Forgotten Brazier in a cave in southern Burning Steppes, 72.6 68.8, full group of five): the Duke of Cynders, the Silithus summoning and Cenarion Circle reputation are gone. (3) Mokvar is also a vendor (npc 230317): he sells the other spec's version of each piece | T (database "soldBy Mokvar"; quest 8961 tooltip names Ash of Asharell); B (4 guides) | db.json items 226945-226960; quest tooltip 8961 |
| Start NPC and level | Mokvar, Grommash Hold, Orgrimmar (35.0, 38.3). Needs level 58; the quests are level 60 | B (Tavern, ConquestCapped, Method, kami-labs all say 58). The quest tooltip shows only "Level 60" (T) | guides; tooltip 8916 |
| Which step needs Argent Dawn Honored? | Only step 19, Three Kings of Flame: the **Hallowed Brazier** tooltip reads "Requires Argent Dawn - Honored". Nothing before the Crown and Robe stage needs any reputation. Method says Honored is needed "to progress through Part 3" (boots, legs, shoulders); that is not supported by the quest data or the other three guides | sourced-T | nether item 22014; conflict: method.gg |
| Fees (gold paid to NPCs) | 20g (step 1) + 40g (Ectoplasmic Distiller, step 3) + 40g (Fel Elemental Rod from Vi'el, Winterspring) + 120g (Hallowed Brazier at the Bulwark; 135g at Light's Hope Chapel per ConquestCapped) = **220g** | T for 20g and 40g (quest tooltips 8916, 8921 show "Money: 20", "Money: 40"); B (4 guides) for the rod and the brazier. The brazier's sell price is 33g 33s 33c (T), which fits a 133g base price less 10% at Honored. One guide repeats a player report of 50g for the rod once the quest is taken (C) | tooltips; guides |
| Materials at house 114, Dec 24 (median of the day's lowest price) | Delicate Arcanite Converter 29.99g; 4 Greater Eternal Essence 12.12g; 10 Stonescale Oil 0.10g; 3 Dark Iron Bar 21.00g; 20 Enchanted Leather 26.20g; **3 Mooncloth 128.52g**; 4 Cured Rugged Hide 21.24g; 4 Dark Rune 5.48g; 8 Large Brilliant Shard 15.20g; 1 Flask of Supreme Power 16.00g. Total **275.85g** | measured | /tmp/datastore/daily/114/2026-12.csv, day 2026-12-24, column min_med |
| Whole chain | **About 496g** (220 + 276). ConquestCapped (Dec 25) says 470 to 500g. Method's table says 600 to 700g and kami-labs repeats that figure from wowforever.be: those are older price levels for the same chain. If he casts the 3 Mooncloth himself it is 367g in cash plus three cooldowns (12 days of casts, about 115 to 128g of sales given up) | measured + B | our data; conquestcapped.com; method.gg |
| Cost by stage (cumulative) | Stage 1, bracers: 20g. Stage 2, belt and gloves: +122g (40 + 40 + converter, essence, oil) = 142g. Stage 3, sandals, skirt, mantle: +218g of materials = 360g. Stage 4, crown and robe: +136g (brazier, flask) = 496g | measured + T | same |
| Devout pieces to hand in | Stage 1: Bracers. Stage 2: Belt and Gloves. Stage 3: Sandals (Maleki the Pallid, Stratholme undead side, 16.78%), Skirt (Baron Rivendare, 9.37%), Mantle (Solakar Flamewreath, Upper Blackrock Spire, 18.97%). Stage 4: Crown (Darkmaster Gandling, Scholomance, 9.31%), Robe (General Drakkisath, 9.91%). The last five bind on pickup | sourced-T | nether item tooltips 16690-16697 |
| What he owns | Devout Bracers and Devout Belt worn, Devout Gloves in the bank (bought Dec 22 for 1.80g each). None of the five bind-on-pickup pieces | measured | /tmp/datastore/ledger/inventory.json; sync auction log |
| Dungeons and groups | Stratholme undead side with the Baron dead within **45 minutes** of opening the Gauntlet Gate (Dead Man's Plea; a failed timer means another run); Dire Maul library (Crescent Key or a group), 25 Ogre Warbeads from Dire Maul or Lower Blackrock Spire ogres, Jeering Spectre's Essence in Dire Maul West; Blackrock Depths arena with the Banner of Provocation (Theldren's team, a PvP-style fight with no threat); Lord Incendius (BRD); Emberseer (UBRS); Executor Asharell; Kormok summoned in Ras Frostwhisper's room (Scholomance) after Soul Ashes of the Banished from Purgation Isle; 20 Bloodkelp on Alcaz Island (level 59-62 elite naga, or baskets); Brilliant Sword of Zealotry at Tyr's Hand; Jarien and Sothos summoned in Balnazzar's room (Stratholme, Scarlet side); 40 Blackrock Bracers from Spire orcs; Lord Valthalak summoned in The Beast's room, UBRS | T for each quest's requirement; B (3 guides) for places and the priest's order of summons | quest tooltips 8945, 9015, 8961, 8969, 8970, 8991, 8994, 8995; ConquestCapped class table; Tavern |
| Quest drops before the quest? | No. Warbeads, Blackrock Bracers, Volcanic Ash, Bloodkelp, the Incendicite and the Ember drop only with their quest in the log. The rod, the brazier and all auction materials can be bought early | sourced-C | ConquestCapped FAQ |
| Lord Valthalak: who it needs | UBRS, up to 10 players (Method: "10-man dungeon/raid"; kami-labs: "ten players at most"). Three phases (40%, 15%), Spectral Assassins that must die, healers stand more than 30 yards out. Blizzard raised UBRS health and damage on Nov 17 ("again requires a full complement of diligent players") and made Valthalak Elite on Dec 10. The simulator measured his largest swing at 3,478 before armor after the Dec 1 hotfix | sourced-A + B (2) + T | Blizzard hotfix thread; method.gg; EV-0275 |
| Valthalak's rewards for a priest | His own drops (about 23 to 25% each): Lord Valthalak's Staff of Command (two-hand, 72 damage and healing, 21 Int, 1% hit), Rune Band of Wizardry (13 damage and healing, 1% hit), Draconian Aegis (shield), Leggings of Torment (34 Shadow damage): Shadow items, nothing for Holy. The chain then gives the Brazier of Invocation (resummon the chain's bosses), the Crown and Robe, and the Legacy point | sourced-T | nether items 22335, 22339, 22336, 22342 |
| Summoned-boss loot worth knowing | Kormok: Hammer of Divine Might (two-hand mace, **135 healing**, 26 Int, 19.57%). Jarien and Sothos chest: Band of Mending (31 healing), Amulet of the Redeemed (15 healing, 10 Int, 8 Spi). Chest loot goes to the whole party since Dec 1 | T; A | nether 22333, 22334, 22327; hotfix Dec 1 |
| Legacy point | "Lord Valthalak Laid to Rest" (Adventure): 1 point, on handing in Saving the Best for Last, once per account. Blizzard fixed the credit on Nov 25 | sourced-A + B (3) | Blizzard hotfix thread; Tavern legacy guide; ConquestCapped; Method |
| Marginal cost of that one point | If he stops after stage 3: +136g, Argent Dawn Honored, the Devout Crown and Robe (about 11 Gandling kills and 10 Drakkisath kills on average at 9.3% and 9.9%, before other priests roll), five more group stops and a 10-player Valthalak kill. From zero: the whole 496g | estimate from T drop rates | 1 / drop chance |
| Virtuous tooltips (Holy version) | Bracers 226949: 18 healing, 9 Int, 11 Spi. Belt 226948: 20, 13 Int, 12 Spi, 2 mp5. Mitts 226950 (epic): 24, 11 Int, 18 Spi. Sandals 226952 (epic): 20, 13 Int, 20 Spi, 2 mp5. Skirt 226946: 31, 16 Int, 18 Spi. Mantle 226951: 22, 13 Int, 12 Spi. Crown 226947 (epic): 33, 17 Int, 16 Spi, 1% crit. Robe 226945 (epic): 37, 16 Int, 15 Spi, 1% crit. All bind on pickup, priest only, no level shown | sourced-T | nether items; db.json |
| Set bonuses | 2: +8 all resistances. 3: 8 mp5. 4: spell casts have a 5% chance to restore 200 mana. 5: 2% when struck, 488 absorb shield (once a minute). 6: +23 damage and healing. Nothing past 6. Shadow and Holy versions count toward the same set. The simulator's rate row for the 4-piece is a flat 5% per cast that costs mana, and logs show the same proc on the Devout set firing on 4.9% of Renews and 4.7% of Flash Heals | sourced-T | nether 226953; db.json setBonusProcRates set 1675; EV-0144 |
| Shadow version | Wraps 8 damage and healing, Cord 11, Hands 19, Slippers 22, Leggings 25, Epaulets 19 and 1% hit, Cowl 26 and 1% crit, Gown 26 (ids 226953-226960). Mokvar sells the other version of a slot once that slot has been upgraded, about 5 to 25g a piece, about 75g for a priest's full second set | T for stats; C for the price and the unlock rule ("players report") | nether; ConquestCapped |
| Argent Dawn: his standing | Priest Neutral 550/3000, mage Neutral 650/3000. Honored needs 8,450 more on the priest | measured | sync/acct-*/WowGold.lua, faction 529 |
| Argent Dawn: sources | Undead kills: 5 each in the open Plaguelands (counts to Friendly), 5 each for Stratholme and Scholomance trash (to Honored), Cauldron Lords 15 (to Honored), dungeon bosses 25, Baron Rivendare and Ras Frostwhisper 50 (to Exalted). Scourgestones (need the Argent Dawn Commission trinket worn, a level 50 quest at the Bulwark; the stones bind on pickup): 20 Minion's, 10 Invader's or 1 Corruptor's = 25 reputation plus a Valor Token worth 25 more. Plaguelands quests: over 1,000 in each zone and about 1,000 more from the two dungeons' quests. Cauldrons: 100 each first time, then 25 repeatable. Healthy Dragon Scale (Scholomance): 50 | sourced-B (2 guides agree: ConquestCapped Nov 14, Method) | conquestcapped.com Argent Dawn; method.gg Argent Dawn |
| Reputation per dungeon run | Bosses alone: about 475 for a full Stratholme, about 450 for Scholomance (C, ConquestCapped). With trash before Honored: about 1,200 to 1,500 a full run. That second figure is my **estimate** (150 to 200 undead at 5 each): nobody published a trash count | sourced-C + estimate | ConquestCapped |
| What the ranks give him | Friendly: Enriched Manna Biscuit (5,302 mana and 2,585 health over 30 s). Honored: Hallowed Brazier; Formula: Enchant Bracer - Mana Regeneration (4 mp5, Enchanting 290); Pattern: Argent Boots (Tailoring 255: 21 Sta, 8 damage and healing, no use to him); First Aid formula Powerful Anti-Venom (300). Revered: **Formula: Enchant Bracer - Healing (+24 healing, Enchanting 300)**; Pattern: Argent Shoulders (Tailoring 290: 25 damage and healing, 7 Spi, binds on equip, 5 Mooncloth); Blessed Sunfruit Juice (5,302 mana and +10 Spirit for 10 min); the quest Mantles of the Dawn (10 Valor Tokens): shoulder enchants of +5 to one resistance, 11g 25s each. Exalted: Chromatic Mantle (+5 all resistances, 25 tokens, 45g). No rank is needed to enter a raid | T for every "Requires Argent Dawn" line and stat; B (2) for the token costs | nether items 13724, 19446, 19216, 19447, 19217, 13813, 18169, 18182 |
| Hotfixes that touched the chain | Nov 17 UBRS health and damage raised; Nov 25 Legacy credit fixed and the Horde hunter's last quest fixed; Dec 1 Asharell no longer despawns, Jarien and Sothos loot goes to the party; Dec 3 Baron opens the outer gate on death; Dec 9 Dathrohan always transforms; Dec 10 Valthalak, Rend and Emberseer classed Elite; Dec 14 Miranda Breechlock's replacement-commission dialog fixed for Horde. None changed a cost | sourced-A | us.forums.blizzard.com/en/wow/t/2403040 (updated Dec 19) |

## What this does for his priest (and mage)

**Slot by slot, Holy weights at 60** (Virtuous piece against the best free or cheap alternative already in note 06):

| Slot | Virtuous | Best alternative | Difference |
|---|---|---|---|
| Wrist | Bracers 40.3 | Verek's Loyal Wraps 38.8 (drop, 29.7%) | +1.5 |
| Waist | Belt 52.4 | Penitent's Cinch 55.2 (100 Reals); Whipvine Cord 52.8 (drop) | -2.8 |
| Hands | Mitts 57.4 | Hands of the Exalted Herald 58.0 (Moira, 22%) | -0.6 |
| Feet | Sandals 63.1 | Ogreseer Tower Boots 54.3 (29.6%) | +8.8 |
| Legs | Skirt 68.6 | Padre's Trousers 72.7 (21%) | -4.1 |
| Shoulder | Mantle 49.0 | Mantle of the Scarlet Crusade 46.2 (16.6%) | +2.8 |
| Head | Crown 74.1 | Bad Hat 74.1 (free quest) | 0 |
| Chest | Robe 75.9 | Robes of the Exalted 80.2 (Baron, 14%); Truefaith 94.4 | -4.3 or worse |

So the pieces themselves are a wash (the first six sum to +5.6). What the set adds is its bonuses: 8 mp5 (21.6
points) at three pieces, the 200 mana proc at four, +23 healing at six. The proc is worth about 13 to 17 mp5 at 15 to
20 mana-costing casts a minute (10 mana a cast on average): about 34 to 45 points. **That is an estimate**; the rate
itself is T. Six Holy pieces are therefore worth about **+90 points** over the best free gear in those slots, or about
+50 if the proc is left out.

**Stage by stage, is it worth the gold?**

1. **Stage 1 alone (20g): no.** It breaks his Devout three-piece (+18 healing): net loss, as note 06 found.
2. **Stages 1 and 2 (142g, about 4 to 6 hours, no dungeon): weak.** Three Virtuous with the 8 mp5 score 171.7 against
   his Devout trio with its bonus at 135.2: +36 points. Against the free trio he can wear at 60 (Verek's, Herald,
   Cinch: 152.0) it is only +20. About 4 to 7g a point.
3. **Stage 3 (another 218g, 360g in all): the only stage with real value, and the most expensive in time.** It turns
   on the mana proc and the +23. But it needs Devout Sandals, Skirt and Mantle from bosses: on average about 6 Maleki
   kills, 11 Baron kills and 5 Solakar kills (UBRS) before any other priest rolls, plus a timed Stratholme, a Dire
   Maul visit and the BRD arena. Per gold it beats Truefaith Vestments (about 357g for +14 over Robes of the Exalted).
4. **Stage 4, the Valthalak stage (another 136g, 496g in all): skip for gear.** The Crown ties a free quest hat and
   the Robe loses to a Baron drop. Six pieces already give every bonus. It buys one Legacy point and the Brazier of
   Invocation, and costs Argent Dawn Honored, about 21 more boss kills for the Crown and Robe, five group stops and a
   10-player UBRS that agrees to summon Valthalak.

**For a priest who raids within two weeks of 60: do none of it before the first raid week.** He has 6g; the raid kit
comes first; and the raid's tier tokens land in exactly these slots (shoulders, feet, hands, legs), so a six-piece
Virtuous set would start coming apart within weeks. Keep the Devout trio on, as note 06 says. Look again after three
raid weeks: if four or more of wrist, waist, hands, feet, legs and shoulders are still pre-raid pieces and gold is
past the kit, stages 1 to 3 are a fair buy at about 360g (or 232g in cash if he casts the three Mooncloth himself).
Until then, **keep every Devout Sandals, Skirt or Mantle that drops for him**, and keep the three he owns out of the
vendor: they cost nothing to bank.

**Lord Valthalak for one Legacy point: not worth a detour.** It is the most expensive point on his list. Take it
only as the tail of a chain he is already six pieces into, and only with a guild group.

**Argent Dawn.** Nothing he needs before raiding sits behind it. The one real prize is at **Revered**: the +24
healing bracer formula, which also needs Enchanting 300 (his is parked at 225). Honored only matters for the brazier
and a 4 mp5 bracer formula at Enchanting 290. His 53 to 60 route (Sunken Temple, BRD, Blackmaw Hold, Dire Maul East,
LBRS) has no Plaguelands quests and no Stratholme or Scholomance, so this reputation will **not** come by itself.
The cheap way to fold it in: at 55, take the Argent Dawn Commission at the Bulwark (five minutes; wear it only inside
Stratholme, Scholomance and the Plaguelands) and bank the Scourgestones unspent until Honored, since trash kills stop
counting there and stones do not. From Neutral 550, Honored is about 2,000 from Plaguelands quests, 1,000 from dungeon
quests and four or five full runs. Any Baron farming for the Devout Skirt would cover it on its own. Revered is
12,000 more from bosses, stones and quests only: a project for after the raid kit, tied to taking Enchanting to 300.

**Shadow.** Once a slot is upgraded, Mokvar is reported to sell the Shadow version for 5 to 25g. That is the cheap
route to a second set later (C, unchecked).

**The mage** stops at 35: none of this applies. Her Argent Dawn 650 is from the new level 10 Tirisfal quests.

## Corrections

1. `docs/FOREVER-SYSTEMS.md:53`, "Tier 0.5 chain (58, Honored Argent Dawn, about 220g)": should read "level 58;
   about 496g at Dec 24 house prices (220g fees + 276g materials, 3 Mooncloth are 129g of it); Argent Dawn Honored only
   for the last stage (Hallowed Brazier)". The same fix in `research/priest/README.md:159` and `:298`.
2. `research/priest/notes-2026-12-25-minmax/06-preraid-gear.md:263`, "Gate: Level 58, Honored with the Argent Dawn":
   Honored gates step 19 only (T). Line 269, "a summoned boss needing a full group": it is Executor Asharell, new in
   Forever; the row also leaves out the priest's first summon (Kormok in Scholomance, after Soul Ashes of the Banished
   from Purgation Isle). Line 273, "about 220g in fees plus a flask, three Mooncloth...": the total is about 496g.
   Line 405, "T0.5 steps 1+8 at about 100g": 142g. Line 268, "plan on these being so too": confirmed, Sandals, Skirt
   and Mantle bind on pickup (T). Line 338, the Jarien and Sothos chest: its loot goes to the whole party since Dec 1.
3. `research/priest/notes-2026-12-25-minmax/09-reputation-legacy.md:44` and `:225`, "the T0.5 chain he is going to do
   anyway (starts at 58; 20g + 80g)": the Legacy point needs the whole chain (496g, all eight Devout pieces, Honored,
   a Valthalak kill); he is not doing it "anyway". Line 127, "Comes with questing and the 55+ dungeons. No grind
   before 60": his route has neither the Plaguelands nor the two Scourge dungeons; and "Honored for the formula" is
   the 4 mp5 formula (Enchanting 290). The +24 healing formula needs **Revered** and Enchanting 300 (T).
4. `config/gear.yaml:50`, "20g + 80g for those two steps": 20g + 40g + 40g in fees plus about 42g of materials =
   142g. Lines 51-53 "where": Devout Bracers are Stratholme trash (not Scholomance), Devout Belt is Blackrock Spire
   trash (not Stratholme), Devout Gloves drop from Archivist Galford in Stratholme, 18.2% (not Scholomance) (T).
   Line 136, "formula: vendor, Argent Dawn": add "Revered".
5. `research/priest/notes-2026-12-25/05-healer-gear.md:561`, "T0.5 costs 20g + 80g": as above.
6. "Valthalak chain 600-700g, one unchecked guide": it is the whole Tier 0.5 chain, not a separate one. The figure is
   Method's table (and wowforever.be, quoted by kami-labs). Checked against our own prices it is about 496g on Dec 24;
   ConquestCapped's Dec 25 scan says 470 to 500g. I did not open raiddex.
7. Earlier belief "he owns three Devout pieces, so he is three eighths of the way": the three he owns are the cheap
   bind-on-equip ones (1.80g each). The five that matter are boss drops at 9 to 19%.

## Still unknown

- **The exact required level in the client** (58 from four guides; the quest tooltip shows only the quest level).
  Settled by standing at Mokvar at 57 and 58. Wowhead's quest page refused the browser today (HTTP 403).
- **Mokvar's vendor prices and unlock rule** for the Shadow pieces (one guide, "players report").
- **Hallowed Brazier price at each quartermaster** (120g Bulwark, 135g Light's Hope: one guide; 120g: three guides).
- **Trash reputation per full Stratholme or Scholomance run**: no source; my 1,200 to 1,500 is an estimate.
- **Whether the level 10 Tirisfal Argent quests still pay at 53** and which of the six he has done (550 fits four).
- **The mana proc's real worth in a raid**: needs his casts per minute from a raid log.
- **Whether Theldren's team drops the amulet piece reliably** (an unconfirmed bug report of Dec 8, via kami-labs).
- **Fel Elemental Rod: 40g or 50g** once the quest is taken (one player report).

## In-game checks

1. At 58, talk to Mokvar (Grommash Hold, Orgrimmar): report whether An Earnest Proposition is offered and whether
   the reward window shows both Virtuous Bracers and Virtuous Wraps.
2. Open Mokvar's vendor window now: report what he sells and the prices.
3. At the Bulwark, open Argent Quartermaster Hasana's window and hover the Hallowed Brazier and the bracer formulas:
   report the prices and the red "Requires" lines.
4. Open the reputation pane: report the Argent Dawn number. Check bags and bank for an Argent Dawn Commission.
5. Open the Legacy pane, Adventure: report the wording and reward of "Lord Valthalak Laid to Rest".
6. At the Bulwark or Brill, see whether an Argent quest (The Argent Emissary line) still shows for him.

## Sources read

| Source | Date | Grade |
|---|---|---|
| nether.wowhead.com/forever/tooltip/quest/8866-9034 (all chain quests), item tooltips 226945-226960, 16690-16697, 22014, 21939, 22046-22057, 22333-22342, 19216, 19217, 19446, 19447, 13724, 13813, 18169, 18182, 12846, 12844, 13209, 19812; spells 23801, 23802, 450576, 27778; npcs 230317, 16042 | read Dec 25 | T |
| /tmp/src/wowsims-forever/assets/database/db.json (items, sources, setBonusProcRates); sim/common/forever/items_sets.go; docs/evidence/EV-0144, EV-0275 | repository as cloned | T |
| /tmp/datastore/daily/114/2026-12.csv (Dec 23 and 24); ledger/inventory.json; sync/acct-*/WowGold.lua | Dec 24-25 | measured |
| https://us.forums.blizzard.com/en/wow/t/2403040 (WoW: Forever Hotfixes, first post) | updated Dec 19 | A |
| https://www.warcrafttavern.com/forever/guides/dungeon-set-2-quests/ ; /forever/guides/legacy/ ; Stratholme and Scholomance guides | undated, comments from late Nov | B |
| https://conquestcapped.com/guides/wow-forever/wow-forever-tier-0-5-questline/ | updated Dec 25 | B |
| https://conquestcapped.com/guides/wow-forever/wow-forever-argent-dawn-reputation/ | Nov 14 | B |
| https://www.method.gg/wow-forever/dungeon-tier-sets-and-full-tier-dungeon-set-quest-chain-guide-in-wow-forever | undated | B |
| https://www.method.gg/wow-forever/argent-dawn-reputation-guide-in-wow-forever-how-to-earn-rep-all-argent-dawn-items | undated | B |
| https://kami-labs.fr/en/wow-forever/quete-du-t0-5-wow-forever/ (quotes wowforever.be and the Blizzard hotfix page) | about Dec 9 | B |
| Not read: raiddex, Icy Veins Argent Dawn guide, destructoid, foreverdb.net. Wowhead full pages refused (403) | - | - |
