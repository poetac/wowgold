# Gold from level 53 into raiding (Dec 25, 2026)

_House 114, daily rows through market day Dec 23 and hourly rows through Dec 25 07:15 UTC; his sync of Dec 25 07:35
UTC (level 53, 6g 7s, Tailoring 231, Enchanting 225). Script: `research/studies/gold_to_raiding.py` (reads a copy of
the data branch; derived numbers only). Asked for by the owner (Dec 25: spend the night on the project's goals; at 60
he wants regular raiding, and PvP as updates firm it up; 3 to 9 hours a day; dungeons beside his questing zones).
Outside claims are named and marked unchecked._

_Rechecked Dec 25 23:15 UTC and Dec 26 (the gap-closing pass: `research/gaps-2026-12-25/goldplan.md`, `tailoring.md`,
`enchanting.md`, `farms.md`). He had 2g 88s in his bags at the Dec 25 3:42 pm Phoenix sync (measured), not 6g. Numbers
changed by the recheck are edited in place below and say so; each carries its grade: measured (our data), sourced (a
Forever primary source) or estimate (a projection). Section 8 holds what the recheck added._

## What it decides
- Whether he must farm gold to raid (no).
- Whether to stock the raid kit now (no: it halved in nine days and was still falling).
- Whether Tailoring past 231 or Enchanting past 225 pays before 60 (neither).
- What the plan's settings should say now that the Tailoring switch is done (below, "What changed").

## 1. Mooncloth
| | Mooncloth | Felcloth | a cast nets |
|---|---|---|---|
| Dec 3 | 60g | 95s | |
| Dec 15 | 47g | 77s | |
| Dec 25 (to 12:15 am Phoenix) | 42g 40s | 1g 34s | 37g 60s |
| Jan 5, three drifts of the daily price (-2.0%, -1.0%, -0.3% a day: the 21-day, 10-to-14-day and last-5-day slopes) | 33g 22s / 37g 46s / 40g 74s | 1g 40s | 28g 76s / 32g 78s / 35g 90s |
| Jan 12, the same three drifts | 28g 88s / 34g 93s / 39g 89s | 1g 40s (it rose 5.6% a day for 14 days: each 1g more takes 2g off a cast) | 24g 64s / 30g 38s / 35g 10s |
| Feb 1, the same three drifts | 19g 36s / 28g 59s / 37g 57s | 1g 40s | 15g 59s / 24g 36s / 32g 89s |

The three dated rows are estimates (recheck of Dec 25, from the Dec 22-24 median of 42g 23s). The first version of the
Jan 12 row carried only the last 7 to 10 days' slide (0.6% to 1.0% a day) and held Felcloth at the day's price, which
understated the 14-day fall (-1.33% a day, measured) and hid Felcloth's rise. We have 28 days of history: carrying a
10-day trend 11 days ahead missed by 17% on average (7 starts, Dec 7-13) and "no change" by 18%, so no range for Feb 1
can be checked against data.

- His first cast sold Dec 24, 36 seconds after he posted it, for 43g 0s 98c: 40g 86s after the 5% cut (the mail's
  40g 94s includes his 8s deposit back). He paid 1g 49s each for the Felcloth, so it netted 37g 87s (measured, one
  sale). The cooldown is 3.958 days (Wowhead's Forever tooltip, spell
  18560, checked Dec 25): four casts fit before Jan 12 if none waits, about 135g (121g to 144g on the three drifts:
  estimate). His sync shows the next cast ready Dec 28 8:01 am Phoenix.
- Felcloth doubled from its Dec 13 low (60s) while Mooncloth fell a third from Dec 6: the margin is squeezed from both
  sides. The forecast has not beaten "no change" on cloth (scorecard), so the Jan 12 row is a trend line, not a call.
- Mooncloth does not move with the hour (every three-hour block within 2% of the day's middle; 592 snapshots).
  Felcloth does: 16% over the day's middle from 9 am to noon Phoenix (9 of 12 days), 4.8% under from 9 pm to midnight
  (under the day's middle on 11 of 12 days, Dec 12-25; about 13s a cast), and the day's lowest hour is 14% under its
  middle. Buy Felcloth late, keep a few casts' worth in the bank. (Measured; the first version read 14% and 2%.)
- 13 to 33 Mooncloth a day were certainly bought on Dec 22-24 (4 to 32 a day over 14 days, median 12), against 74 to
  319 listed: one at a time sells.
- A Mooncloth Bag (Tailoring 255, pattern 6g on the house) lists about 5g over the cloth and its dyes after the cut
  (53g 25s against 45g 57s, measured prices; no certain sale is recorded for it, so whether one sells is unknown).

## 2. A raid night
Per night as Holy: 4 Major Mana Potion, 3 Superior Mana Potion, 2 Greater Mageblood Elixir, 3 Dark Rune, 4 Sage's
Tea, a bottle of Lesser Mana Oil (core); extras 2 Greater Cleric's, 2 Greater Intellect, an Elixir of the Whale, 2
Major Healing Potion, 2 Greater Nature, 1 Greater Frost and 1 Greater Arcane Protection Potion.

| | core night | with extras | Flask of Distilled Wisdom |
|---|---|---|---|
| Dec 9 | 28g 32s | 42g 26s | 36g 97s |
| Dec 16 | 17g 83s | 28g 14s | 36g 64s |
| Dec 23 | 11g 77s | 18g 21s | 18g 99s |
| last 24 hourly snapshots (to Dec 25 07:15 UTC) | 10g 46s | 16g 29s | 16g 62s |
| last 24 hourly snapshots (to Dec 25 23:15 UTC) | 9g 58s | 14g 81s | 15g 0s |

A week on the last row: two core nights 19g, three full nights 44g, with a flask each 89g, on this study's per-night
list (measured prices; the 07:15 row gave 21g, 49g and 99g). The shopping list he is shown (`config/shopping.yaml`: 6
tea, 1 Major Healing Potion a night, half a Nature potion, no Greater Intellect) is a different list: 19g 54s for two
core nights and 25g with its extras. Dark Rune (1g 33s, down 1.5% a day over the last 7 days) is 42% of the core.
The core night fell in steps on hotfix days (Dec 11, Dec 17) and is flat between. Repairs at 60 are not measured.

## 3. His own gold, Dec 19 to Dec 25 (Accountant Classic, 41.1 logged-in hours with the rest of Dec 25)
Quests 70g and loot 20g in over 41.1 hours (2g 18s a logged-in hour; 9g 67s per 100,000 XP); merchants 127g in (most
of it Tailoring crafts sold back); the auction house 184g out and 82g in after the cut (his auction log: 128 purchases,
93 sales, 41g of the sales the Mooncloth), 50g of the buying elixirs, potions and food; training and profession ranks
63g; the second talent spec 50g (Dec 24); repairs and flights 6g 65s. All measured. The week's low gold is two
professions and a spec bought at once, not low income, with one addition: consumables at 1g 21s an hour are more than
half of what questing and loot bring. About 53 (37 to 68) logged-in hours of XP are left to 60 at his 22,500 an hour
(1,203,134 XP left at the Dec 25 3:42 pm sync): 120g to 175g of quest gold, coin and merchant sales, two to four casts
of Mooncloth, less class training: 14g 40s for 54-60, the healing ranks only (2g 25s at 54, 4g 68s at 56, 2g 43s at
58, 5g 4s at 60: the table of `capital.goals.gold.budget`). Owner, Dec 25, 2026: "I'll stick to healing ranks only
now". Up to 52 he bought every rank and his bills were 11g 61s at 48, 16g 20s at 50 and 19g 49s at 52 (measured), so
the Dec 26 recheck had put 54-60 at 50g to 75g; his answer takes it back to the table. The first version counted
35.6 hours and 14g of training. The band for the day he reaches 60 is in section 8.

## 4. Tailoring and Enchanting past where he is (`wowgold profession`, Dec 25 07:15 UTC)
- Enchanting 225-300: 42g 93s (9g 63s to 250 with the Artisan rank). A Legacy point at 300 and his own healing
  enchants. Lesser Eternal Wand (245) sells 1g 44s over its reagents on 8 or 9 market sales a day. (Recheck, Dec 26,
  sourced: the wand formulas bind when picked up and only drop, so he can make that wand only if its formula drops
  for him. Repriced at Dec 25 23:15 UTC with the corrected file: 42g 17s by the oils, whose vendor Kania in Cenarion
  Hold is now a checked fact, or 60g 62s staying home; 7g 64s to 250. Annora in Uldaman is the only Artisan trainer.)
- Tailoring 231-250: 29g 70s with the belts sold to a merchant. Disenchanted instead (Runecloth Belt: 1g 5s of Dream
  Dust and Lesser Eternal Essence after the cut on Forever's counts, n=969, against 51s at a merchant) about 6g.
- Tailoring 250-300: about 218g more; no cheap recipe covers 255-294.
- Truefaith Vestments (Forever tooltip: level 57, +73 healing, priest only, binds when picked up; Tailoring 295)
  takes 8 Mooncloth in Forever's recipe table: about 355g, most of it eight of his own casts.

## 5. Crafts that sell far over their reagents (thin markets)
| craft | sells | reagents | listed | left the book a day | needs |
|---|---|---|---|---|---|
| Swarmtender's Footpads (level 53, +43 healing) | 41g to 60g where listings leave the book (median 45g) | 15g 43s | 4 | at most 3.8 leave the bottom, 20 new a day | Tailoring 295; pattern 7g 50s, Mishta, Silithus; Cenarion Circle Honored (pattern tooltip, sourced). He is Neutral |
| Venomspew Footpads (level 53, +22 damage and healing) | 28g to 39g (median 35g) | 5g 64s | 4 | at most 4.4 | the same |
| Felblood Soul Bag (level 60, warlock) | 20g to 25g | 10g 79s | 10 to 26 | 10 to 20 | Tailoring 300; the pattern binds when picked up and drops from elite creatures in Hyjal Summit and the Barrow Deeps, each under 1% (Wowhead Forever, items 279315-279320) |
| Idols, Librams, Totems, Torch of Light (Enchanting 300) | 164g to 299g | 126g to 207g | 2 to 16 | 0 to 7 | Malleable Essence of Nature; it fell 3.4% a day Dec 11-24, all of it before Dec 17, and is flat since |

The Footpads rows are the recheck's (hourly rows Dec 12-25, 297 snapshots; the first version read 55g to 75g and 35g
to 45g off the listings). A pair of Swarmtender's Footpads is about 24g to 28g over its reagents after the cut, and
only if every listing that leaves the book is a sale: no sale is certain (8-hour listings churn).

"Left the book" counts whole listings gone from the bottom, cancels included: no certain sale is recorded for a
one-of-a-kind item. The boots are 70g to 150g on the other houses that list them. A watch item for after 60.

**Malleable Essence of Nature** (Forever tooltip: "Acquired from disenchanting items from Hyjal Summit or Barrow
Deeps"): 68g 80s to 73g on Dec 21-23, 108g 50s on Dec 12; 15 a day certainly bought (Dec 24: 80g 75s; 1 to 35
certain sales a day, median 10, over 16 days of history). Wowhead lists 48 items that disenchant into it, all epics
of item level 65-70 from the bosses of those two raids. He is an enchanter: what his raid
does with unwanted drops is worth more than every other line here. Not counted in any income figure.

## 6. Checked and dropped
- Fishing: every catch lists at 9s or less (the Dec 15 note's 1g to 6g an hour stands).
- Buying to disenchant: of the 31 items with Forever counts, none lists under 90% of what it disenchants into.
- Crafting to disenchant: no Tailoring craft with counts returns its reagents; it only beats the merchant.
- The Blackwater house (117): Mooncloth within 4% of 114, with a quarter of the certain sales.
- Cooking: no recipe he knows sells more than 3s over its ingredients.

## 7. Added later on Dec 25: Tailoring to 300 on the priest, a second Mooncloth from the mage

Owner, Dec 25 (1:44 am Phoenix): "ill go to 300 on the priest and just to mooncloth on the mage". This replaces
section 4's "wait" for Tailoring. Priced with `wowgold profession tailoring --from 231 --to 300` at Dec 25 08:15 UTC.

_Rewritten Dec 26 after every Tailoring pattern from skill 200 was checked on Wowhead Forever
(`research/gaps-2026-12-25/tailoring.md`). The first version's four routes read 280g 9s, 252g 4s, 237g 64s and
191g 39s at 08:15 UTC; two of them rested on facts that were wrong._

Priced again at Dec 25 23:15 UTC with the corrected profession file and the Earthenweave Cuffs in the disenchant table:

| route | cost | grade | needs |
|---|---|---|---|
| every craft to a merchant | 280g 27s | measured prices | two traded patterns |
| `--disenchant`: Runecloth Belt to 253, Earthenweave Cuffs 255 to 299, Earthenweave Crown to 300 | 181g 35s, about 125g to 227g over the range of the Cuffs' essence share | measured prices, sourced disenchant counts (62) | three traded patterns, 3g 90s |
| the same with the Runecloth Cuffs pattern from Mount Hyjal | bought from Pexmit for 10g it saves nothing; free from the quest it saves about 4g | sourced pattern, estimate | the Horde quest Threading a Solution (level 54) |
| the Silithus patterns (Venomspew Cord and Footpads from 290) | not his: was 191g 39s | sourced | Cenarion Circle Honored; he is Neutral |

So 231 to 300 is about 180g with disenchanting, not 252g, and the 191g route is not open to him.

- By stage on the stay-home route: 231-253 costs about 11g net (81g of materials, 70g of dust and essence back; a
  Runecloth Belt disenchants into about 1g 3s against 51s at a merchant, 1,395 disenchants on Wowhead Forever);
  two Earthenweave Mantles to 255; 255-299 about 137g on Earthenweave Cuffs disenchanted (326g of materials, 189g
  back: 1g 81s a Cuff from 62 disenchants on Wowhead Forever, 1g 30s to 2g 32s over the essence share's 95% range);
  the last point about 25g on five Crowns. The first version read 9g 41s for the Belt stage (Dream Dust and Lesser
  Eternal Essence cost more that morning), about 160g for 254-296 and about 79g for 296-300.
- Earthenweave Cuffs (item 254131, level 60): 62 disenchants on Wowhead Forever gave Illusion Dust 39 times (1 to 3),
  Greater Eternal Essence 20 times (1 to 3) and a Large Brilliant Shard 3 times (sourced). The first version had no
  count and sold them to a merchant for 85s. The Crown has 17 disenchants, too few to use; the other six pieces have
  no list. His own disenchants will narrow the essence share (20 of 62).
- The Earthenweave, Ghostweave Hood and Runed Stygian Belt patterns are world drops traded on house 114 every day
  (Cuffs 1g 10s to 2g, Hood about 22g, Belt 24g to 39g, Dec 19-23); the profession file had them as "unknown". The
  Cuffs pattern drops from Tortured Druid in Silithus, 80 of 6,635 (Wowhead Forever, item 254132).
- The Hyjal Runecloth Cuffs pattern needs no reputation (tooltip: Tailoring 250, binds when picked up) and is the
  reward of the Horde quest Threading a Solution (6 Bolts of Runecloth to Mez'dan in Elderwild, Mount Hyjal; level
  54; quest 95769). Pexmit also sells it for 10g (the client's base price; Wowhead lists 9g).
- The Silithus patterns are not available at Neutral: Swarmtender's and Venomspew Gloves need Cenarion Circle
  Friendly, the Cords and Footpads Honored (pattern tooltips, items 275580-275585; Mishta sells them for 7g 50s).
- Stated risks of the 181g route: the essence share rests on 62 disenchants (at its low end the route is 227g, still
  under the first version's 252g); it needs 105 to 166 Essence of Earth and the house lists about 120, so buying it
  all moves the price; cash to buy everything first is about 590g, so he buys by stage.
- Essence of Earth (1g 42s at 23:15 UTC) is most of the Cuffs' cost and fell 37% in 14 days; Runecloth is the
  largest line of the list at 4s 95c, and what he loots comes off it.
- **When**: the Belt stage any time in batches of ten (about 12g tied up a batch). The rest after the first raid
  week is paid for: the four Mooncloths before Jan 12 are about 135g (121g to 144g) against training and the first
  kit, and nothing at 300 is usable before he has raid essences.
- **What 300 gives a healer** (Forever tooltips, Dec 25): the Vestments of Conviction pieces from a Mount Hyjal
  vendor (Leggings 33 healing, 20 Spirit; Pauldrons 32; Boots 24; Handguards 20 and 5 mana per 5 s; "Unique-Equipped:
  Artisan's Tier (1)", so one at a time; 3 to 5 Malleable Essence of Nature and 2 to 3 Mooncloth each, 300g to 475g
  of materials against listings of 400g to 700g with no certain sale); Truefaith Vestments (73 healing, binds when
  made, 8 Mooncloth, pattern 8.77% from Grand Crusader Dathrohan, 1,153 of 13,153); Mooncloth Circlet (51 healing)
  and Shoulders (37). Aisarra Nightmeadow sells each Conviction pattern for 1 Seal of Armorcrafting; the leg patterns
  need Guardians of Hyjal Friendly and the quest "Friendly Advice", the other slots more reputation and a chosen
  specialization (pattern tooltips, sourced). How a Seal is earned is unknown. The Mooncloth Circlet and Shoulders
  patterns are world drops (raid and world bosses lead the list): bought on the house.
- **The mage**: level 19, Tailoring 126; Artisan is 5g from Daryl Stack in Tarren Mill at skill 200 (sourced; that it
  needs level 35 is a guide's figure, unchecked). 126 to 230 is 29g 68s, plus the 2g pattern, which binds when picked
  up: the mage buys her own from Qia in Everlook (unlimited stock). A cast nets 37g 60s today, so the first one
  repays it. 4 to 32 Mooncloth a day are certainly bought (median 12); the 480 that leave the bottom of the book
  are mostly cancels and reposts against 195 listed, so that figure is not demand. One more cast every four days is
  small beside the certain sales. The three drifts of section 1 put a cast at about 30g net in mid-January and
  about 24g on Feb 1: a projection. Her Tailoring earns no Legacy point (the priest earned 150 and 225).

## 8. Added by the recheck of Dec 25-26

**Gold on the day he reaches 60** (a projection; every input named):

| input | low | mid | high | basis |
|---|---|---|---|---|
| gold now | 2g 88s | 2g 88s | 2g 88s | measured |
| quests and coin on 1,203,000 XP | 93g | 116g | 128g | measured per XP (9g 67s to 10g 60s per 100,000); the low is 80% of it for a dungeon-led route with fewer quests |
| merchant sales from play | 0 | 42g | 84g | estimate: 7g per 100,000 XP on three days without crafting |
| auction sales of drops | 0 | 20g | 40g | estimate: 41g in the week, part of it leather he no longer farms |
| repairs and flights | -9g | -9g | -9g | measured, 16s an hour |
| Mooncloth casts of Dec 28 and Jan 1 | 63g | 71g | 74g | estimate (section 1) |
| class training 54 to 60 | -14g 40s | -14g 40s | -14g 40s | the healing ranks only, the settings table (owner, Dec 25: "I'll stick to healing ranks only now"); his own bill at the trainer wins when it syncs |
| consumables | -64g | -32g | -15g | low: the week's 5g 40s per 100,000 XP carried on |
| **gold at 60** | **about 71g** | **about 196g** | **about 290g** | the sum of the rows above |

Before his answer the training row read -74g / -53g / -14g (every rank scaled by his three bills; every rank on the
table; healing ranks only) and the band 12g / 160g / 290g. Only that row changed: the low rises by 59g 60s, the mid
by 38g 60s, the high is as it was. The other rows are the recheck's, not rerun.

Not counted: Tailoring 231-253 (about 11g), gear, anything he buys for the mage. The casts of Jan 5 and Jan 9 add
about 60g before Jan 12 in every case, and the shopping list's core kit for the first raid week is 19g 54s. So "no
farming is needed to raid" holds for the core kit in all three cases, and for the full kit with flasks (89g) from
the mid case up at 60 itself; at the low case it takes the casts of Jan 5 and Jan 9 as well (about 71g and 60g).

- **Income at 60.** The "about 130g a week after the kit" figure is the coach page's mid week. Nothing in it is
  measured from level-60 play, and 55% of it is one unmeasured line (23 hours of dungeons at 5g an hour). With every
  assumed input at its low case it is 35g a week after a 49g kit at Feb 1's Mooncloth price, 19g if Mooncloth is low
  too (estimate). His four runs at 47-52 paid 8g 42s a run, above the model's mid of 7g 10s, so the low case looks
  too dark on gold a run; minutes a run with forming are unmeasured.
- **How he posts.** All 375 of his logged posts are 8-hour posts (39 ran to exactly 8.0 hours, none longer: measured).
  The Dec 18 study says to list for 24 hours; on Dec 18-25 a made-up 24-hour post sold 95% of the time against 88% for
  8 hours (74% against 44% on the certain-sales reading). Forever's lengths are 2, 8 and 24 hours. The house keeps 5%
  (314 sale mails) and an 8-hour deposit is 20% of the merchant price (243 mails), both measured; the 2-hour and
  24-hour deposits are unmeasured.
- **Dungeon vendor loot.** Six endgame boss materials sell to a vendor for 50s (sourced); that they were 2g 50s
  before about Dec 9 is a blog's reading with no Blizzard post. Boss blues still sell for 0.5g to 5.6g. Blizzard's
  reset line reads "each dungeon a maximum of 5 times per hour"; whether that is per dungeon, character or account
  is unknown (`research/gaps-2026-12-25/farms.md`); the Dec 27 recheck plans it as five per account, all dungeons
  together, from player reports (`research/gaps-2026-12-25/gold60-recheck-2026-12-27.md`, which also reprices this plan).

## 9. Repriced Dec 27 (owner's yes, Dec 27, 2026)
The owner said yes to the repricing that the Dec 27 checks proposed (thread "Apply all approved findings and updates";
`research/studies/2026-12-27-price-calls.md`, `research/gaps-2026-12-25/gold60-recheck-2026-12-27.md`). These numbers
replace the Dec 25 ones above where they differ. Rerun of this script on Dec 27 20:00 UTC data:
- **Mooncloth falls about 1.5% a day**, not 0.6% to 1.0% (this script: -1.60% to -1.46% a day; 39.99g on Dec 27). A
  cast nets 34.84g today; the casts of Dec 28, Jan 1, Jan 5 and Jan 9 net about 33g, 31g, 29g and 27g (about 120g,
  not 150g). `config/income60.yaml`'s middle case (0.10 a week, log) already matches the pace.
- **Felcloth about 1.6g to 1.7g**, not 1.39g, and cheapest from midnight to 6 am Phoenix (-10% to -13%), not 9 pm to
  midnight (-4%).
- **Malleable Essence of Nature about 96g** on house 114 (was about 70g).
- **Tailoring 231 to 300 about 213g** with disenchanting at Dec 27 prices (the Runecloth Belts to 253 about 11g net,
  the rest after the first raid week); the 181g of section 7 was Dec 25's prices.
- **Class training at 60 is 10g 8s**, not 5g 4s: Forever's level 60 trainer lists four healing ranks at Honored
  (`research/consistency-2026-12-27.md`). `capital.goals.gold.budget`'s training line now carries it (19g 44s for 54
  to 60).
- **One raid shopping list**: this script now reads a raid night from `config/shopping.yaml` (`raid-week-1`, half of
  each core and extra line), the list the coach page prices, instead of a list of its own. A raid night's core is
  10.26g today (11.66g a week ago), with the extras 12.56g.
The order of the plan does not change: no farming is needed to raid; Mooncloth still pays training and the first
raid week's core, with less to spare.

## 10. Replanned Dec 29 from his Dec 28 late save (43g 88s)
The Dec 28 evening plans were built on 17g 72s, about 5g 60s of it free. His last save (Dec 28, 10:58 pm Phoenix) holds
43g 88s.

- **Where it came from**: 26 auctions collected that night, 29g 77s after the cut: green gear and drops 13g 49s, elixirs, food and
  potions he had stopped using 11g 28s, cloth and materials 5g. Quests, loot and merchants added 2g 90s; he spent 5g 63s, nearly
  all on eight Greater Protection Potions, and about 90s on flights, deposits and small fees. It is a one-time clear-out
  (nothing is left listed), so no forecast counts on it again.
- **What else changed**: 55 still (110,666 of 180,800 XP, +7,635); one quest done (Forging the Shaft), five taken, so the
  quest log is full at 40 of 40 with six ready to hand in. Bank, professions (Tailoring 232, Enchanting 225) and Favor (90)
  did not change. He logged out in Undercity's Trade Quarter.
- **Free gold**: 43g 88s less the 5g cushion and 7g 11s for the 56 and 58 trainers = **31g 77s**.
- **A cheaper way to 300** (`wowgold profession enchanting`, Dec 29 18:15 UTC): Gloves - Agility to 256, Lesser Mana Oil to
  275, Wizard Oil to 298, Shield - Greater Stamina to 300. The tool left it out because it counted both oil formulas as a
  Silithus trip; both are traded on house 114 (about 1g 47s and 2g 87s on Dec 28; Kania in Cenarion Hold sells them for 1g
  and 2g). `config/professions/enchanting.yaml` now prices them from the house, so the default plan is this one.

| 225 to 300, Dec 29 prices | Average luck, net | Cash up front, bad luck |
|---|---|---|
| Vision and Dream Dust only (the Dec 28 plan) | 58g 13s | 67g 80s |
| With the two oils | 46g 77s | 62g 00s |

  The net counts each oil at a merchant's 10s. Wizard Oil lists at about 69s (44s to 85s over the week), so 31 of them could
  bring 10g to 17g more. That is not counted: oils are listed one at a time, so our data cannot tell a sale from a
  pulled listing, and he has not sold a Wizard Oil yet.

| When | What | Gold |
|---|---|---|
| Next login, Undercity | 2 Felcloth; both oil formulas; Shield - Greater Stamina formula; 54 Vision Dust; 37 each of Dream Dust, Purple Lotus and Crystal Vial | about 25g |
| Next Blackrock Depths day | Artisan from Annora (Uldaman), then 225 to 275 | 5g |
| Fri Jan 1, 10:15 am | Mooncloth, about 36g after the cut; 105 Illusion Dust, 70 Firebloom, 35 Crystal Vial, 28 Dream Dust; 275 to 300 | about 36g |
| Tue Jan 5, 9:15 am | Mooncloth, about 34g after the cut: no longer Enchanting's | training at 60, 10g 8s, first |

- **What moves**: Enchanting 300 from the Jan 5 sale to the Jan 1 sale. The first two rows use about 30g of the free 31g 77s,
  so nothing else fits before Jan 1 unless play pays for it; the Durotar Supply crates (about 2g) come first if it does.
- **What does not move**: Insight's materials (5g 79s today) still wait for Gift of the Elven Magi. The formula costs 45
  Favor and no gold, so it can be learned any time. The Truefaith decision is his and is not assumed either way.
- **At risk**: Illusion Dust rose 34% in 14 days; a late Mooncloth sale moves the last leg by the same days.

## What changed (this PR)
- `config/settings.yaml`: `tailoring230` and `dualspec40` marked done on Dec 24 (his sync and his gold log). The War
  Chest does not reopen on that: `paused_until` now names `warchest_go`, a switch that waits for his word (he held 6g).
  The gold budget's Enchanting-to-225 line is done.
- `config/shopping.yaml`: the finished `tailoring-230` list is gone; the raid list waits for a new `level60` gate
  instead of the Tailoring switch, so the page does not say "buy now" for raid potions at 53.
- `rates.forecasts`: no date is forecast for a Tailoring switch that is done (the coach page still read "First
  Tailoring trip (21g): Dec 26" for a tailor at 231).

## Not measured
- What an hour of level-60 dungeons pays him (the income plan's largest line; his runs at 47-51 paid 8g 18s per
  focused hour: four runs, Dec 19-23, forming not counted).
- Repairs at 60; his trainer's bill at 54.
- Whether disenchanting needs a minimum skill (wow-professions.com says none, unchecked; it matters only above item
  level 60, and one disenchant of a level 56+ green at 225 settles it).
- The deposit for 2-hour and 24-hour posts (only the 8-hour rate is measured: section 8).

Answered by the recheck (sourced): the weekly "In Demand" satchel's contents are on Wowhead Forever (5,853 opened:
Gold Nugget 2,861, Huge Quartz Gem 1,171, Silver Necklace 576, Gold Ring 264, then materials), about 21g a week; the
bosses of Sunken Temple and every later dungeon drop Tarnished Undermine Reals (83 bosses; not Maraudon, Zul'Farrak or
Alcaz Prison).

Sources read Dec 25: Wowhead Forever tooltips (items 275609, 275606, 279271, 274030, 14154, 14526; spell 18560);
Blizzard, "How PvP Progression in World of Warcraft: Forever Works" (gear costs Honor, no gold named);
rankedboost.com (Pattern: Swarmtender's Footpads); destructoid.com (the In Demand weekly, Dec 15);
conquestcapped.com (level 60 gold farms, Dec 24); wow-professions.com (disenchanting); lfcarry.com (Mooncloth, Dec 9).
Outside price sites are references only; every price here is from our own house 114 rows.
Read Dec 25-26 for the recheck: the Wowhead Forever item pages and tooltips listed in
`research/gaps-2026-12-25/tailoring.md` (items 254124, 254131, 254132, 275580-275585, 273972-274020, 14526, quest
95769) and `enchanting.md`; Blizzard's hotfix thread (the Nov 20 reset line).
