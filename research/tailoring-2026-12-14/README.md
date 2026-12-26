# Tailoring to Mooncloth on the priest, re-priced from Forever's own recipe table (Dec 14, 2026)

The question (owner's thread, Dec 14): the full Tailoring plan from live prices now that the main has Enchanting and
Skinning, plays 30-40 hours a week and is level ~47. Cheapest path per band to 230 and 250, which leveling crafts to
disenchant, what to stockpile, the day to drop Skinning, how to learn Mooncloth, what else a tailor sells.

**Answer: level Tailoring 1-230 in one sitting right before the first Everlook trip (Felwood, ~48-50), and drop Skinning that session, once ~40g is in hand** (rechecked Dec 15 against his sales: leather earns ~6g a week; keeping Skinning to 60 would cost ~110g of Mooncloth, section 5). The road costs about 70g of
materials but about 49g comes back (merchant and disenchanting), so **about 21g net plus ~9g of ranks and recipes**,
bought in four batches whose largest is about 25g. That replaces the 95g savings target (and the coach's 135g
trigger, now 40g). One Mooncloth nets about 45g today, every 95 hours: about 11g a day, which is more than Skinning
earned him in all of December. The only gate left is the trip to Everlook for the pattern, which opens in Felwood at
about level 48-50.

## Dec 15: the War Chest paused, gold goes to the switch first (owner: "lets pause the wager pot and push for tailoring faster")

**The War Chest waits for the switch.** `capital.play_money.paused_until: tailoring230`, a tracked goal (45g: trip 1
and trip 2 of `BUYING.md` with the pattern). No new stake, every card still paper-traded, and its 25g is no longer set
aside. The plan also stopped selling what the Tailoring list buys (it was telling him to vendor 43 Silk and post 17
Mageweave). To resume: `goal done tailoring230` on Discord (or `done: true` in settings); the budget and limits are
unchanged.

**Where the gold stands** (his /reload at 02:20 UTC Dec 15, after he cleared his wager stock at the auction house):

| | gold |
|---|---|
| on his characters | 2.7g |
| sold, in the mail within the hour (Golden Pearls, 141 Light Feathers, page, fish) | ~3g |
| still listed (12 Glowing Scorpid Blood at 15s, Black Pearls, Motes, one 2g piece) | ~3.9g if it sells |
| left in bags worth selling now: 9 Frost Protection Potion (~2.7g), 12 Lesser Mana Oil beyond the raid's 2 (~2g), 10 Long Elegant Feather (~1.6g), 12 Craftsman's Writs: Flask of Chromatic Resistance (~2.6g, thin, a few a day) | ~9g |
| **total within a day or two** | **~18-19g** |

Keep: the 157 Mageweave and 43 Silk (the route), the 6 Superior Mana Potions, 4 Sage's Tea and 2 Lesser Mana Oil the
raid list holds, his leveling potions. The 62 Soul Dust (~3g) is the reserve if trip 1 is short.

**What it needs:** trip 1 (1-205, any trainer town, the day he drops Skinning) peaks at **~21g** cash with ranks
(merchant returns from the cloaks and leggings come back inside the sitting). Trip 2 (205-230: Runecloth, Rune Thread,
belts) is **~24g** less every Runecloth he loots, plus the pattern (1g 90s, Everlook) and 2 Felcloth (~1.5g).

**The fastest path:**
1. Now: sell the bag goods above; buy nothing that is not on the list.
2. **Trip 1 the first evening he has ~21g**, about Dec 16 (18-19g from the sale plus a few hours of questing at
   ~5-8g a day). Sell the leather on hand, unlearn Skinning, train to Artisan, craft 1-205. Buy Mageweave and Silken
   Thread at or under the "good at" prices in `BUYING.md`.
3. Level to 48-50 into Felwood (about Dec 16-18 at his pace) and do the Deadwood quests to Unfriendly with Timbermaw.
4. **Trip 2 once ~24g more is in**, about Dec 19-21; buy the pattern in Everlook; the first Mooncloth the same day
   (2 Felcloth, a moonwell). From then about 11g a day of cooldowns.

The binding gate is gold, not the level: the pattern's tunnel opens about when trip 2 is funded anyway.

## How it was priced
- **Recipes:** Forever's whole Tailoring spell list from Wowhead's Forever database (the `g_listviews.spells` data of
  wowhead.com/forever/spells/professions/tailoring, read in a browser Dec 14 08:35 UTC): skill-up colours
  (orange/yellow/green/grey), reagents, the item made, the source (trainer, vendor, drop, quest) and the trainer fee.
  The subset used is `data/forever_tailoring_recipes.txt` (game data (c) Blizzard, via Wowhead).
- **Prices:** house 114, median of the daily `min_med` (median hourly lowest listing) for market days Dec 11, 12 and 13
  (Dec 13: 15 hours, provisional, from the hourly files). NPC goods at the vendor price when lower (threads, dyes).
  Bolts at the cheaper of the bolt on the AH and its cloth (crafting won for all five).
- **What comes back:** each crafted piece sold to a merchant at **Forever's** price (the client table from wago.tools,
  overridden by what his client reported), or disenchanted at **Forever's observed odds** (Wowhead's Forever
  disenchant counts for 31 items, `data/forever_disenchant_observed.json`; the Classic table only for the linen and
  wool pieces), mats valued at the AH lowest less the 5% cut. The better of the two per piece.
  (Dec 26, 2026: the table has 32 items. Added Earthenweave Cuffs, item 254131: 62 disenchants on Wowhead Forever,
  Illusion Dust 39, Greater Eternal Essence 20, Large Brilliant Shard 3. Runecloth Belt, 13856, refreshed from 969 to
  Wowhead's 1,395: Dream Dust 1037, Lesser Eternal Essence 315, Small Brilliant Shard 42; its average counts are the
  Dec 14 row's. The study's own numbers above are as run on Dec 14. `research/gaps-2026-12-25/tailoring.md`.)
- **Odds:** a point every craft below yellow, then (grey - skill) / (grey - yellow) (the Classic rule; assumed for
  Forever). No step below a 40% chance. A 50c cost a craft stands in for the time to buy, click and sell.
- **Search:** at every skill point, the recipe with the lowest expected net cost a point (`scripts/opt.py`), trainer
  and vendor recipes only. `scripts/mc.py` replays the route 2,000 times for luck.

Run: `WOWGOLD_DATA=<copy of the data branch> python research/tailoring-2026-12-14/scripts/prices.py`, then
`.../opt.py 1 230 de 6,5 0.4` (start, end, `vendor` or `de`, sources, minimum chance), `.../mc.py`, `.../sells.py`.

## 1. The route to 230 (all trainer recipes: Undercity, then Tarren Mill for Artisan)

| skill | craft (orange/yellow/green/grey) | crafts | bought | back | then |
|---|---|---|---|---|---|
| 1-25 | Bolt of Linen Cloth (0/25/37/50) | 24 | 0.1g | | bolts feed the next steps |
| 25-72 | Brown Linen Pants (25/50/67/85) | 59 | 0.6g | 0.4g | disenchant (Strange Dust) |
| 72-82 | Reinforced Linen Cape (35/60/77/95) | 20 | 0.2g | 0.1g | disenchant |
| 82-97 | Simple Kilt (50/75/92/110) | 27 | 0.7g | 0.4g | disenchant |
| 97-100 | Woolen Cape (55/80/97/115) | 7 | 0.5g | 0.1g | disenchant |
| 100-117 | Bolt of Silk Cloth (100/110/115/120) | 21 | | | |
| 117-120 | Gloves of Meditation (105/125/140/155) | 3 | 0.8g | 0.2g | disenchant |
| 120-137 | Azure Silk Hood (120/130/135/140) | 21 | 3.6g | 2.9g | **disenchant** (Soul Dust: 14s vs 7s at a merchant) |
| 137-150 | Small Silk Pack x5, Bolt of Mageweave x12 | 17 | 1.5g | 1.0g | merchant |
| **1-150** | | **~200** | **~12g** | **~6g** | |
| 150-178 | Long Silken Cloak (150/170/185/200) | 30 | 11.4g | 7.5g | merchant (25s vs 18s) |
| 178-204 | Black Mageweave Leggings (170/185/200/215) | 37 | 24.5g | 17.9g | merchant (48s vs 39s) |
| 204-205 | Black Mageweave Headband | 1 | 1.2g | 0.7g | disenchant |
| **150-205** | | **68** | **~37g** | **~26g** | |
| 205-214 | Bolt of Runecloth (205/210/212/215) | 12 | | | |
| 214-230 | Runecloth Belt (210/225/240/255) | 17 | 21.0g | 17.0g | **disenchant at Enchanting 175** (1.03g vs 51s) |
| **205-230** | | **29** | **~22g** | **~17g** (9g if sold to a merchant) | |
| **1-230** | | **~290** | **~70g** | **~49g** | **net ~21g** |

Plus ranks 5.55g (Journeyman 5s, Expert 50s, **Artisan 5g at 200, level 35, Daryl Stack, Tarren Mill**) and recipe
fees about 3.5g. Biggest lines: 435 Mageweave (22g, 8,200 listed), 303 Runecloth (15g, 12,000 listed), 767 Silk (15g,
17,000 listed), 16 Rune Thread (7g), 138 Silken Thread (6g). He holds 25 Silk and 22 Mageweave (~1.6g).

Luck (2,000 replays): 275-304 crafts (p10-p90), net 13-15g excluding bolts' cloth: about **±1-2g**. The dashboard's
route pricer (`src/wowgold/leveling.py`, now with merchant prices; no disenchanting) reads **66g bought, 38g back,
28g net** for the same route.

**Why it is a third of the old plan.** The old route (Wowhead's "fastest") spent 34g on Robe of Power's elementals at
160-170 and used Heavy Silken Thread recipes, and nothing was sold back. The silk cloak and the Mageweave leggings do
the same points with cloth that sits 8,000-17,000 deep, and Forever's merchants pay back 50-75% of their cost.

**Option: Azure Silk Cloak** (140/160/175/190; pattern 15s from Jun'ha, Hammerfall, Arathi Highlands, limited
stock; Horde) does 149-179 for about **2.5g less** (net 18.8g for 1-230) but needs a Hammerfall stop at skill ~140,
before the Tarren Mill trip. Worth it only if he passes there; the route above keeps the trainer's Long Silken Cloak
(`TL_EXCLUDE='Azure Silk Cloak'` reproduces it). The Enchanting thread's `wowgold profession Tailoring` (PR 85,
timesaver.gg's recipe table) gets the same 32g for the merchant-only version, from an independent recipe source.

**Fallbacks** (if a trainer doesn't list a recipe): Crimson Silk Vest 150-170 (150/170/180/190) and Crimson Silk
Pantaloons 160-200 (160/180/190/200) price within about 1g of the cloak; Black Mageweave Vest is the same as the
leggings.

## 2. 230 to 250 (not needed for Mooncloth)
Runecloth Belt to 244, then **Runecloth Gloves** (Pattern: Runecloth Gloves, Qia, 1g 44s, 230/245/260/275) to 250:
about 41g bought, 31g back with the belts and gloves disenchanted, **~10g net** (24g if sold to a merchant). Every
Mooncloth is also a point (orange until 270), so the cooldowns alone take him 230 -> 235 in 20 days: **Gilded Sandals
(235)** come free if he can wait. 250 matters only for the Mooncloth Bag (255), which nets ~0 (it eats a Mooncloth).

## 3. Mooncloth on Forever (verified Dec 14)
- **Skill 230**, 2 Felcloth, 1-minute cast beside a moonwell, **cooldown 3.958 days (95 h)**: Wowhead's Forever
  spell data (it marks the change from Classic's 4 days), method.gg (Dec 12), wowforeverdb (Nov 28), timesaver.gg.
- **Pattern: Mooncloth, 1g 90s, Qia, Everlook (Winterspring 61.2, 37.2), binds on pickup** (Wowhead's Forever vendor
  list for Qia; method.gg says 1g 80s, perhaps with a reputation discount; timesaver 2g). Qia also sells Pattern:
  Runecloth Gloves (1g 44s) and Runecloth Bag (1g 20s).
- **Getting to Everlook at ~48-50 (Horde):** Timbermaw Hold starts at Hostile 2,500/3,000 and its tunnel lets you
  through at **Unfriendly, about 500 reputation** (Polestar, Nov 17; wowforeverclasses, Nov 30). The Deadwood Village
  kills and the Timbermaw Ally chain in Felwood (level 48-50) do it on the way. Then Bloodvenom Post -> the tunnel ->
  the road east to Everlook (15-20 minutes on foot) and its flight master. Winterspring is a 53-60 zone: stay on the
  road. Assumed, not verified: the pattern can be bought before the skill is reached (Classic lets you).
- **Moonwells for a Horde priest:** Ashenvale 60.1, 72.8 (near Splintertree Post), Felwood's corrupted wells (Forever
  lets them work: Destructoid, method.gg), Nighthaven (Moonglade), Cenarion Hold (Silithus). He levels in Felwood next.
- **Felcloth:** 63s on 114 (95s on Dec 3, falling; 760-2,300 listed); Jadefire satyrs in Felwood drop it.

## 4. What a cooldown is worth, and when it pays

| Mooncloth sells for | net a cooldown | a day | cooldowns to repay ~30g (route + fees) |
|---|---|---|---|
| 49g (Dec 11-13; 53g on Dec 13, provisional) | 45g | 11.4g | 1 |
| 30g | 27g | 6.8g | 2 |
| 15g | 13g | 3.3g | 3 |

The frozen card P2026-12-mooncloth-q3 puts Mooncloth at a median ~26g in September 2027 (q10 ~12g). Mooncloth fell
26% in two weeks (64g -> 46-53g) while listings on 114 doubled; 7 certain sales a day. Sell each one within a day of
making it; don't hold them.

**What starting now buys.** The old plan (save 95g first) put the first Mooncloth at Dec 26 to Jan 2. This one puts
it at the first Everlook visit, probably Dec 16-18 at this week's hours. That is **2-4 more cooldowns before Jan 1:
about 90-180g at today's price, 55-110g at 30g.**

## 5. The day to drop Skinning: in Felwood (~48-50) with ~40g in hand, whichever comes later
Rechecked Dec 15 against his addon history (red team, research/studies/2026-12-15-addon-history-redteam.md). The
only gate on Mooncloth is the Everlook trip, so Skinning stays until he goes; the switch also needs the batches' cash
(about 25g working capital plus ~9g of ranks and recipes), which the 40g trigger stands for. He had 0.3g on Dec 14
after Enchanting (now 150), with 25g set aside for wagers.

**What Skinning earns, measured:** his auction sales Nov 28-Dec 15 (the mail log, by name) hold **~14g of leather in
17 days: ~6g a week, ~0.85g a day** (Thick 6.5g, Heavy 5.0g, Heavy Hide 1.2g, Rugged 0.5g), at levels 42-47. The red
team's 13g a week adds cloth (~7g a week), but cloth is looted, not skinned: it keeps coming without Skinning. The
Tailoring route uses about 15g of Silk and 22g of Mageweave once, and those are already priced in its 70g; after 230,
Mooncloth needs only Felcloth, so cloth sales resume. At 50-60, Rugged Leather (7-15s on Dec 15, falling) and
Devilsaur (1.0-1.1g) could lift leather to **1-2g a day**.

**Keeping Skinning to 60 (now Dec 30-Jan 6) instead costs about 110g** (range 40-130g):
- The first Mooncloth moves from ~Dec 19 to ~Jan 2-6: **about 3.5-4.5 cooldowns** lost. Mooncloth is 47-49g on Dec 15
  (Felcloth 68-74s): ~45g a cooldown. On a straight fall to ~20g by Feb 1 those cooldowns are worth **~140-170g**; if it
  fell to 20g at once, ~60-80g. Leather over the same 14-18 days: **12-36g**.
- **What would flip it:** a cooldown netting under about **4-8g** (Mooncloth under ~6-10g) in late December, or no
  cash for the batches. The first is far below every forecast (the lowest, q10 ~12g, is for Sept 2027).
- **The 900g mount:** ~110g sooner is about 5-6 days earlier at 20g a day at 60.

**The cash, in practice:** batch 1 (1-150) ~12g, returns ~6g; batch 2 (150-205) ~37g in buys of 11g and 25g, returns
26g; Artisan 5g in Tarren Mill; batch 3 (205-230) ~22g, returns ~17g with the belts disenchanted (Enchanting 175).
Working capital about 25g at the peak. Using the 25g wager reserve for it pays back in the first cooldown (45g,
four days later), which no wager card on the board offers; that is his call. If he keeps the reserve, Skinning runs
until he has saved ~35-40g, which at 5-8g a day is about the time he reaches Felwood anyway.

Sell the leather on hand before unlearning; Skinning 279 is lost for good.

## 6. Disenchant or sell (the leveling crafts, at Forever's observed odds)

| craft | merchant | disenchanted | Enchanting needed | call |
|---|---|---|---|---|
| Linen and wool pieces (pants, capes, kilts) | 0.6-1.6s | ~2s (Strange Dust, Lesser Magic Essence) | 1 | disenchant: ~110 pieces give roughly the 99 Strange Dust Enchanting 1-130 needs (Classic table, estimate) |
| Azure Silk Hood x21 | 7.5s | 13.9s (Soul Dust 75% x1.5) | 50 | disenchant: ~23 of the 78 Soul Dust Enchanting needs |
| Long Silken Cloak x30 | 25s | 18s | 100 | merchant |
| Black Mageweave Leggings x37 | 48s | 39s (Vision Dust 78% x3.5) | 125 | merchant; buy the 68 Vision Dust (8.4s) instead |
| Runecloth Belt x17 | 51s | **1.03g** (Dream Dust 73% x3.6, Lesser Eternal 24% x1.7) | 175 | **disenchant** |
| Runecloth Gloves (230-250) | 66s | 1.01g | 175 | disenchant |

## 7. Stockpile now? No
Every leveling material has been flat for two weeks with thousands listed (Silk 1.9-2.0s, Runecloth 4.9-5.1s, Bolt
of Runecloth 28-30s, Silken Thread 4.6-5.1s, Rune Thread 44-46s against a 50s vendor). Mageweave is the one riser
(4.4s -> 5.1s since Nov 28): buy it first. Felcloth is falling: buy 2-4 when the pattern is in hand. Buy each batch
when he crafts it.

## 8. What else a tailor sells (house 114, Dec 11-13, profit after the cut)
Only Mooncloth (45g, 180 listed, 7 certain sales a day). Everything else a 230-250 tailor can make is under 1g of
margin or has a handful of listings and no measured sales: Runecloth Bag 0.06g, Red Mageweave Bag 0.18g, Runecloth
Reagent Bag 0.36g, Felcloth Pants 0.35g, Mooncloth Bag 0.14g (uses a Mooncloth), Mooncloth Reagent Bag 4g on 19
listings, Shadoweave/Dreamweave/Cindercloth pieces 0.5-1g with 11-80 listed. Bolts net 0-2s. The tailor's other worth
is his own gear (Nethergeld Cuffs 205, mats ~6.3g; Gilded Sandals 235, ~7.4g; Truefaith later) and the crafted Tier 1
that eats 2-3 Mooncloth a piece at 300.

## Red team (what could make these numbers wrong)
1. **Caught and fixed: Classic merchant prices.** The first pass read the crafted pieces' sell prices from the Classic
   dataset; Forever pays less (Crimson Silk Pantaloons 24s, not 40s; Azure Silk Hood 7.5s, not 12s). That made a
   92-craft pantaloon run look free. Now only Forever's client table or his own client's prices are used (also in
   `leveling.py`).
2. **Caught and fixed: Classic disenchant odds.** Replaced with Forever's observed counts where Wowhead has them
   (130-2,000 disenchants per item). They are close to Classic for these items; Black Mageweave Shoulders were 20% lower.
3. **Skill-up odds are the Classic rule.** Wowhead's own route counts agree with it (Runecloth Belt 214-234: 21 crafts;
   the rule gives 20.6). Luck moves the total by about ±2g.
4. **Depth:** the largest buy (767 Silk) is 4% of what is listed; 435 Mageweave is 5%. The lowest-listing price will
   climb a little: allow +5-10% on the 70g.
5. **Trainer coverage is from Wowhead's "trainer" flag**, not checked at Undercity's trainers (Wowhead's NPC pages
   asked for a human check). Fallbacks in section 1.
6. **Mana Potion at 2.2s** for the cloaks looks cheap but is 2 weeks steady on 114 (800-1,550 listed); at 20s it adds 5g.
7. **Mooncloth's price** is the big unknown: at 15g a cooldown still repays everything in 3 cooldowns (12 days).
8. **Timbermaw:** two fansites agree on the Unfriendly gate and Hostile start; the route at 48-50 through a 53-60 zone
   is the risk, not the gold.
9. Prices are three days (Dec 13 provisional at 15 hours); the route reprices every run on the dashboard.

Sources: [Wowhead Forever Tailoring spells](https://www.wowhead.com/forever/spells/professions/tailoring),
[Wowhead Forever: Qia](https://www.wowhead.com/forever/npc=11189/qia),
[method.gg Mooncloth (Dec 12)](https://www.method.gg/wow-forever/how-to-obtain-the-mooncloth-recipe-and-moonwell-locations-in-wow-forever),
[wowforeverdb Mooncloth](https://wowforeverdb.net/en/guides/mooncloth),
[timesaver.gg Tailoring guide](https://timesaver.gg/blog/wow-forever-tailoring-guide),
[Polestar Timbermaw](https://polestar.guide/guides/reputation/timbermaw-hold),
[wowforeverclasses: Winterspring](https://wowforeverclasses.com/articles/how-to-get-to-winterspring-wow-forever),
[Wowhead Forever Tailoring route](https://www.wowhead.com/forever/profession-leveling-guides/tailoring),
[Warcraft Tavern Forever route](https://www.warcrafttavern.com/forever/guides/tailoring-leveling/).
