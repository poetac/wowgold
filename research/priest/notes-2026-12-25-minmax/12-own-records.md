# 12. His own records: how Edgarr levels, earns and spends (Dec 14-25, 2026)

Research agent 12, Dec 25, 2026. Everything here is graded **OWN** (his addon sync of Dec 25 07:35 UTC, Accountant
Classic to Dec 24 20:36 Phoenix, and our hourly snapshots of house 114; last snapshot used: 2026-12-25 07:15 UTC)
unless marked. No web page was read for this note. Times are Phoenix. Scripts: `/tmp/mm/12/` (`common.py` loader,
`xp.py`, `gold.py`, `prices.py`, `run_prices.py`; intermediate `intervals.json`, `prices.json`).

**How active time is defined.** Every stamp the addon wrote for Edgarr (XP and reputation samples, coin changes,
loot, quest turn-ins, auction posts and buys; 3,725 stamps) is put on one line. A gap of 10 minutes or less between
two stamps counts as played; a longer gap counts as nothing. So a flight or a long walk counts, an hour away from the
keyboard does not, and time in town at the auction house or the tailoring window **does** count. Check against
Accountant's minutes online: Dec 20: 352 active of 393 online; Dec 22: 180 of 195; Dec 23: 446 of 628; Dec 24: 513
active (Accountant's file ends at 20:36). With a 5-minute gap the totals fall by about a quarter, with 15 they rise
by about 10%. XP between two samples is split into quest XP (the turn-ins logged in that window) and the rest ("kill
XP": kills, plus the little discovery XP). The zone is the dungeon run's name if a run was open, else the zone of
the nearest loot within 15 minutes, else "town / travel".

## 1. XP per active hour

**Total, level 47 (6,020 XP in) to 53 (17,836 in), Dec 14 12:34 to Dec 25 00:34: 879,016 XP in 33.75 active hours =
26,000 XP an hour.** 57% of it was quest XP. 123,600 XP (14%) was rested bonus; without it the rate is 22,400.
**9.8 of the 33.75 hours (29%) earned no XP at all** (auction house, tailoring, bank, waiting); the hours that earned
any XP ran at 36,700 an hour.

**Last three days (Dec 23 00:00 to Dec 25 00:34, level 50.5 to 53.1): 399,271 XP in 16.58 active hours = 24,100 an
hour**; 63% quest XP; 35,500 rested bonus (21,900 an hour without it); 5.7 hours (34%) earned nothing.

By level (the level he was at the start of each sample window):

| Level | active h | XP | quest XP | kill XP | rested bonus in it | XP/h | quest share |
|---|---|---|---|---|---|---|---|
| 47 | 7.21 | 142,652 | 63,935 | 78,717 | 30,355 | 19,800 | 45% |
| 48 | 3.05 | 121,627 | 53,457 | 68,170 | 30,935 | 39,900 | 44% |
| 49 | 5.20 | 139,693 | 77,203 | 62,490 | 16,471 | 26,800 | 55% |
| 50 | 3.55 | 146,833 | 83,123 | 63,710 | 20,479 | 41,400 | 57% |
| 51 | 8.93 | 160,147 | 115,101 | 45,046 | 13,488 | 17,900 | 72% |
| 52 | 5.60 | 156,786 | 95,159 | 61,627 | 11,919 | 28,000 | 61% |

Level 47 holds the work week (Dec 14-18: 4.6 active hours, most of it professions); level 51 holds the 3-hour
tailoring evening of Dec 23 and the auction-house morning of Dec 24.

By day:

| Day | active h | XP | quest XP | kill XP | rested bonus | XP/h |
|---|---|---|---|---|---|---|
| Dec 14 | 2.69 | 0 | 0 | 0 | 0 | 0 |
| Dec 16 | 0.90 | 12,730 | 11,637 | 1,093 | 0 | 14,100 |
| Dec 17 | 1.41 | 33,690 | 23,999 | 9,691 | 2,818 | 23,900 |
| Dec 18 | 0.63 | 2,349 | 695 | 1,654 | 0 | 3,700 |
| Dec 19 | 1.95 | 116,749 | 50,470 | 66,279 | 27,537 | 59,700 |
| Dec 20 | 5.86 | 185,962 | 89,203 | 96,759 | 30,935 | 31,700 |
| Dec 21 | 0.72 | 23,227 | 18,591 | 4,636 | 2,187 | 32,200 |
| Dec 22 | 3.01 | 105,038 | 52,023 | 53,015 | 24,667 | 34,900 |
| Dec 23 | 7.44 | 182,342 | 124,880 | 57,462 | 12,421 | 24,500 |
| Dec 24 | 8.80 | 199,058 | 111,227 | 87,831 | 23,082 | 22,600 |
| Dec 25 (to 00:34) | 0.34 | 17,871 | 16,531 | 1,340 | 0 | 52,100 |

By zone, levels 47-53 (quest XP sits where it was **turned in**, so a hub gets the credit for quests done elsewhere):

| Zone | active h | XP | quest XP | kill XP | XP/h |
|---|---|---|---|---|---|
| The Hinterlands | 7.26 | 244,654 | 133,053 | 111,601 | 33,700 |
| Zul'Farrak (2 runs and the turn-ins right after) | 2.66 | 152,239 | 43,672 | 108,567 | 57,100 |
| Tanaris | 4.30 | 137,711 | 82,046 | 55,665 | 32,000 |
| town / travel (no loot within 15 min) | 8.98 | 92,817 | 90,723 | 2,094 | 10,300 |
| Alcaz Prison (run and its quests) | 1.27 | 59,004 | 46,813 | 12,191 | 46,400 |
| Maraudon | 1.78 | 51,830 | 7,102 | 44,728 | 29,000 |
| Azshara | 2.19 | 40,890 | 15,222 | 25,668 | 18,700 |
| Searing Gorge | 1.44 | 36,000 | 22,978 | 13,022 | 25,000 |
| Burning Steppes | 0.34 | 17,871 | 16,531 | 1,340 | 52,100 |
| Felwood | 0.31 | 15,887 | 12,257 | 3,630 | 50,700 |
| The Deadmines trip | 1.67 | 12,025 | 11,896 | 129 | 7,200 |
| Winterspring | 0.53 | 1,120 | 0 | 1,120 | 2,100 |

Last three days by zone: The Hinterlands 104,721 XP in 2.34 h (44,800/h); Alcaz 59,004 in 1.27 h (46,400/h);
Maraudon 51,830 in 1.78 h (29,000/h); Azshara 40,890 in 2.19 h (18,700/h); Searing Gorge 36,000 in 1.44 h
(25,000/h); town / travel 49,982 in 4.39 h; the Deadmines trip 12,025 in 1.67 h; Winterspring 1,120 in 0.53 h.

Open world against dungeons (time inside the instance only; quest XP only if turned in inside):

| Where | active h | XP | kill XP | rested bonus in it | kill XP/h | kill XP/h without rested |
|---|---|---|---|---|---|---|
| Open world (all) | 29.38 | 689,886 | 228,065 | 63,528 | 7,800 | 5,600 |
| Zul'Farrak, 2 runs | 2.00 | 97,362 | 97,362 | 48,681 | 48,700 | 24,300 |
| Maraudon, 1 run | 1.65 | 50,250 | 43,148 | 9,235 | 26,100 | 20,600 |
| Alcaz Prison, 1 run | 0.48 | 41,518 | 11,185 | 2,203 | 23,300 | 18,700 |

A dungeon gives 3 to 4 times the kill XP an hour of the open world, but open-world questing earns 15,700 quest XP an
hour on top of its kills, so the two come out level once the dungeon's quests are done: see section 2.

**Best hours** (clock hours with at least 40 active minutes; 25 such hours, median 19,000 XP):

| Hour | XP | of it quest | What he was doing |
|---|---|---|---|
| Dec 19 23:00 | 81,800 | 61,300 | end of Zul'Farrak run 1, then five ZF quests turned in in 30 minutes |
| Dec 24 18:00 | 57,400 | 41,100 | Jintha'Alor in a group, then eight Revantusk quests turned in at 18:54-19:02 |
| Dec 20 13:00 | 56,700 | 52,200 | fifteen Tanaris quests turned in at Gadgetzan and Steamwheedle in 20 minutes |
| Dec 22 21:00 | 51,900 | 37,100 | Hinterlands kills (rested), then eight Revantusk turn-ins at 21:57 |
| Dec 20 10:00 | 47,400 | 16,100 | Zul'Farrak run 2 (rested) and two turn-ins |
| Dec 23 18:00 | 46,500 | 34,400 | Alcaz Prison, quests turned in inside |
| Dec 19 22:00 | 45,700 | 0 | Zul'Farrak run 1, all kills, all rested |

**Worst hours**: Dec 23 21:00-23:00 (0 XP in 91 active minutes: tailoring and the auction house in Undercity; he
bought 83g of cloth that day), Dec 14 13:00 and 19:00 (0 XP, professions), Dec 20 14:00 (6,500: Orgrimmar),
Dec 16 23:00 (5,100: travel and small turn-ins), Dec 24 20:00 and 22:00 (10,700 and 12,000: Azshara, with a long
auction-house stop at 20:17-20:29 and travel). Azshara as a zone ran at 18,700 an hour against 33,700 for The
Hinterlands.

The pattern in every top hour: **a stack of finished quests handed in at one hub**. The collecting hours before them
run at 15-25k; the hand-in hour pays 40-60k.

### Rested XP
- The sample's `rest` field is the rested pool in XP. In kill-only windows the pool falls by exactly the XP gained
  (Zul'Farrak run 1: +55,074 XP, pool -55,074), so every kill was doubled and **the bonus is half of what the pool
  loses**.
- Offline it grows at **0.72-0.75% of the level's XP an hour** on every one of ten breaks (936 XP/h at 47, 1,155/h
  at 51): 17-18% of a level a day, about 29,000 pool at 53, worth **about 14,500 bonus XP for a day offline** (0.6 of
  an active hour at his rate). He logged out where it accrues at this rate every time.
- Burned (bonus XP): Dec 17 2,800; Dec 19 27,500 (ZF run 1, from a pool of 108,440 built over the work week); Dec 20
  30,900 (ZF run 2 and Tanaris; pool empty at 11:30); Dec 21 2,200; Dec 22 24,700; Dec 23 12,400; Dec 24 23,100.
  Total 123,600 = 14% of all XP. The pool was at 72 when he logged out on Dec 25: nothing is banked.
- **Four unexplained jumps of about +7,700 pool (5% of a level) within minutes while online**: Dec 22-23 overnight
  (the 10.5 hours gave 18,200 where the rate predicts 10,800), Dec 23 19:33-19:38 (Moonbrook, after vendoring), Dec
  24 18:21-18:39 (in combat in Jintha'Alor), Dec 24 22:48-23:06 (mail, a turn-in, then Searing Gorge). No quest,
  loot or log line in those windows explains them. Something in Forever hands out 5% of a level of rested XP about
  once a day: see "Open in-game checks".

## 2. Dungeon runs since level 45

There are five (none between Krol'dok Stronghold on Dec 10, level 43, and Zul'Farrak on Dec 19). "Door to door" runs
from the last thing he did before heading there to the last of that dungeon's quests turned in.

| Run | Start | Inside (min) | Door to door (min; active) | Kills | Kill XP (addon) | Dungeon quest XP (quests) | XP total | Kill XP/h inside | XP/h door to door | Coin | Item value (addon) | Quest coin | Gold/h door to door | Deaths |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Zul'Farrak 1 | Dec 19 22:07 | 63 | 114 (114) | 340 | 55,074 (half rested) | 61,285 (5) | 116,359 | 52,200 | **61,200** | 2.28g | 5.47g | 2.05g | 5.2g | 0 |
| Zul'Farrak 2 | Dec 20 09:44 | 56 | 77 (66) | 282 | 42,288 (half rested) | 16,068 (2) | 58,356 | 45,500 | 45,500 | 2.01g | 3.15g | 2.60g | 6.0g | 0 |
| Maraudon | Dec 23 11:28 | 99 | 221 (124) | 306 | 31,968 (9,200 rested) | 53,353 (5) | 85,321 | 19,500 | 23,200 (41,300 per active h) | 1.53g | 11.88g | 1.93g | 4.2g | 0 |
| Alcaz Prison | Dec 23 18:26 | 29 | 72 (72) | 79 | 11,185 (2,200 rested) | 46,813 (9) | 57,998 | 23,300 | **48,300** | 3.92g | 3.47g | 2.98g | **8.6g** | 0 |
| The Deadmines (quest trip, 3 kills) | Dec 23 19:38 | 14 | 46 (33) | 3 | 0 | 11,896 (1) | 11,896 | 0 | 15,500 | 0.26g | 0.80g | 0 | 1.4g (see below) | 1 |

- Zul'Farrak's quests gave 87,344 XP in all (The Spider God 9,991 came later; Troll Temper and Scarab Shells are in
  run 2's line). Maraudon's sixth quest, Seed of Life (12,257 XP, 1.61g), was turned in on Dec 24.
- **Best XP: Zul'Farrak 1** (61k an hour door to door) because of five quests and a full rested pool. Without rested
  it would have been about 47k. **Best gold and best XP for the time: Alcaz Prison**: 58,000 XP and 10.4g in 72
  minutes with nine quests (48k an hour, 8.6g an hour).
- A repeat run with no quests and no rested is worth its kill XP only: 19-24k an hour inside, less with travel. That
  is his questing rate (24k), not better. **One clear of each dungeon with every quest; repeat only on a full rested
  pool.**
- Maraudon cost 221 minutes door to door for 99 inside (45 minutes to get in, 77 after; 97 of those minutes he was
  away from the keyboard). "Item value" is the addon's estimate at pickup, not gold received.
- The Deadmines trip paid in gold, not XP: at Moonbrook he vendored a **Document Box (item 274041) for 25g 00s** at
  19:31 and eight more items for 9g 96s at 19:28, right after turning in More Valuable Than Gold (96337). 35g for 46
  minutes; a one-off.

## 3. Gold

### Income and spending, last 7 days (Dec 18 00:34 to Dec 25 00:34; 28.75 active hours)
Accountant's kinds to Dec 24 20:36, the addon's coin samples after that.

| Kind | In | Out | In per active hour |
|---|---|---|---|
| Quest rewards | 58.24g | 0 | 2.03g |
| Coin looted | 17.23g | 0.50g | 0.60g |
| Vendor sales (all) | 120.91g | 10.01g bought | 4.21g |
| of that: the Document Box | 25.00g | | one-off |
| of that: field vendors (Gadgetzan, Revantusk, Shadowprey, Moonbrook without the box, Dec 20 01:28) | about 41g | | 1.4g |
| of that: city vendors (Undercity Magic Quarter 24.5g, others about 20g): tailoring output and saved-up loot | about 45g | | pays back part of the cloth |
| Auction sales (addon log, net of the cut): Mooncloth 40.86g; 87 other sales 30.6g (Furious Falchion 4.22g, Linen 3.33g, Thick Leather 2.81g, Rugged Leather 1.92g, Runecloth Belts 1.90g, Potent Cape 1.80g) | 71.44g | | 1.06g without Mooncloth |
| Auction purchases (addon log, 105 buys) | | 157.04g | |
| Training | | 63.06g | |
| One payment of exactly 50.00g, Dec 24 16:01, at The Pools of Vision (Thunder Bluff; Accountant filed it as mail) | | 50.00g | |
| Repairs | | 3.09g | 0.11g out |
| Flights | | 1.92g | 0.07g out |
| Bank slot | | 1.00g | |

What the 157g of auction purchases were: **tailoring 76.7g** (Mageweave 271 for 11.96g, Runecloth 245 for 12.13g,
six Red Mageweave Bags 10.79g, Rune Thread 7.92g, Silk 320 for 6.15g, Bolts of Silk 5.06g, Felcloth 4 for 5.97g,
Silken Thread, Linen 2,100, wool bolts), **consumables 36.5g** (Elixir of the Sages 16 for 6.26g, Shadow Power 8 for
3.90g, Mystic Thick Armor Kits 7 for 3.78g, Morning Glory Dew 60 for 2.94g, Sage's Tea 20, Cleric's 3 for 1.98g,
Major Mana 2 for 1.86g, Greater Intellect 8 for 1.86g, Wizard Oil 3 for 1.73g, Superior Mana 4 for 1.53g, Wicked
Smoothie 10 for 1.35g), **gear 34.4g** (Aristocratic Cuffs 8.89g, Glowstar Rod 4.00g, Dreamweave Circlet 3.86g,
Dalewind Trousers 2.00g, Dreamweave Vest 1.97g, Devout Gloves / Bracers / Belt 1.80g each, Opulent Scepter 1.59g,
Dreamweave Gloves 1.51g, Shadowskin Gloves 1.48g, three Nightscape pieces 1.88g, two Abjurer's pieces 1.86g),
**enchanting 7.9g**, other 1.5g.

Training bills: level 48 (Dec 20) 11.61g; level 50 (Dec 22) 16.20g; Dec 24: 4.50g at Tarren Mill, 4.96g at The Pools
of Vision at 16:02, and 17.01g for the level-52 ranks at 19:15.

### Why 6g tonight
His balance: Dec 22 end 24.37g; Dec 23 end 20.62g; **peak 56.63g on Dec 24 at 15:54**; Dec 25 00:34: 6.07g.
- Dec 23: in 93g (vendors 69g including the Document Box, auctions 12.5g, quests 6.8g), out 97g: **83g at the
  auction house** (cloth and thread for Tailoring about 51g, Aristocratic Cuffs 8.89g, the three Devout pieces
  5.39g, consumables about 12g).
- Dec 24 morning: 21g more at the auction house (six Red Mageweave Bags 10.79g, Felcloth 5.97g, Runecloth 4.47g, Rune
  Thread 3.52g), 4.50g of training, then the **Mooncloth sold for 40.94g net** at 10:09 (posted at 43.01g at 09:08,
  sold within the hour) and three small sales took him to 56.63g.
- **Dec 24 16:01: 50.00g in one payment at The Pools of Vision**, then 4.96g of training and a 1.04g purchase: 0.03g
  at 16:05. The 50g is almost certainly the second talent spec (he is at the priest trainers, there is no other
  record of it, and his mage did not receive it: Glas holds 1.24g). The owner should confirm.
- Dec 24 evening: quests and vendors rebuilt 31.7g by 19:02; **level-52 training took 19.49g at 19:15** (Accountant:
  17.01g of ranks plus smaller ones); **12.4g at the auction house at 20:17-20:29** (Glowstar Rod 4.00g, Elixir of
  the Sages 10 for 3.10g, Shadow Power 6 for 2.70g, Greater Intellect 5 for 1.29g, Lobster Stew, oils); quests took
  him back to 6.07g.

So the 50g went to one purchase, and the rest of the week's income went to Tailoring (77g), training (63g),
consumables (36g) and gear (34g). Net of everything the week was about -4g (9.69g to 6.07g).

### Projected gold by level 60
- XP left: 149,264 in level 53 plus 1,149,700 for 54-59 = **1,298,964**. At 24,100 an hour: **54 active hours**.
- Earned while leveling (quests 2.03g + coin 0.60g + field vendor 1.4g - repairs 0.11g - flights 0.07g) = **3.85g an
  active hour, about 208g over 54 hours**. Loot sold at auction adds up to 1g an hour (the week's figure includes old
  leather stock, so count half: about 30g).
- Training still to pay: his bills grew 11.6g, 16.2g, about 19.5g at 48, 50 and 52. Extrapolated (unchecked: no
  Forever trainer table read) 54, 56, 58 and 60 cost about **90-100g** together.
- **Mooncloth**: cooldown is 4 days (ready Dec 28 08:01 Phoenix, exactly 4 days after the last). Four more before
  Jan 12 (Dec 28, Jan 1, Jan 5, Jan 9). Each is 42.40g x 0.95 - 2 Felcloth at 1.34g = **37.6g net today**; at the
  14-day slope (about -1% a day for Mooncloth, +5% a day for Felcloth) about 34-36g: **about 140g for four**.
- **At 60: about 6 + 208 + 30 - 95 = 150g without Mooncloth, about 290g selling all four**, before anything he buys
  at the auction house. Last week he spent 157g there; at that pace nothing is left. The epic mount is not in reach
  by Jan 12 on any of these lines.

## 4. Consumables on hand against the README's kits

"Hours covered" = units x how long one lasts (elixir 1 h; a food's Well Fed 15 min; an oil 5 charges of 30 min).
He needs about 54 more active hours to 60; in the last three days about 15% of his XP time was in dungeons, so call
it 45 hours Shadow and 9 hours Holy. Prices: lowest buyout on house 114 at Dec 25 07:15 UTC, and the 7-day median
of the hourly lowest.

| Item (id) | Spec | Bags | Bank | Hours covered | Now | 7-day median | Verdict |
|---|---|---|---|---|---|---|---|
| Lesser Mageblood Elixir (250340) | Holy | 5 | 0 | 5 h | 3.5s | 4.8s | enough for 5 runs |
| Sage's Tea (249870) | Holy | 15 | 0 | 3.75 h | 9.6s | 10.8s | enough for now |
| Lesser Cleric's Elixir (250331) | Holy | 0 | 0 | 0 | 8.0s | 8.5s | not needed yet: drink the 3 Cleric's first |
| Cleric's Elixir (250332) | Holy | 3 | 0 | 3 h | 64.0s | 65.0s | already paid for (1.98g); use on the next three runs or sell at 64s and buy Lesser |
| Lesser Mana Oil (20747) | Holy | 1 | 4 | 12.5 h | 12.0s | 17.1s | more than he needs to 60 |
| Spotted Yellowtail (6887) | Shadow | 15 | 20 | 8.75 h | 0.7s | 0.4s | cook more from his own catch |
| Lobster Stew (13933) | Shadow | 7 | 0 | 1.75 h | 5.0s | 5.5s | eat them; do not rebuy |
| Lesser Wizard Oil (20746) | Shadow | 2 | 0 | 5 h | 10.8s | 10.8s | fine; he can make it |
| Wizard Oil (20750) | Shadow | 1 | 2 | 7.5 h | 45.0s | 48.9s | already paid for; use |
| Lesser Arcane Elixir (250342) | Shadow | 0 | 0 | 0 | 5.4s | 7.0s | **missing**: the cheapest damage there is |
| Arcane Elixir (9155) | Shadow | 3 | 0 | 3 h | 31.5s | 32.8s | use, then the Lesser |
| Elixir of Shadow Power (9264) | Shadow | 7 | 0 | 7 h | 50.0s | 62.6s | 3.50g on hand; hard pulls and elites only |
| Elixir of Greater Intellect (9179) | Both | 7 | 0 | 7 h | 25.0s | 27.4s | fine |
| Elixir of Greater Defense (13445) | Both | 8 | 0 | 8 h | 8.0s | 9.2s | fine |
| Elixir of Fortitude (250334) | Both | 0 | 1 | 1 h | 16.0s | 18.0s | the one to test (README check 2) |
| **Elixir of the Sages (13447)** | surplus | 11 | 0 | 11 h | 42.4s | 57.0s | **sell**: 4.66g at today's low, 6.3g at the median; 446 sell a day |
| **Elixir of Intellect (250354)** | surplus | 9 | 0 | 9 h | 8.0s | 9.3s | 72s in all: not worth a listing; drink them when the Greater runs out |
| **Wicked Smoothie (249876)** | surplus | 16 | 0 | 4 h | 16.0s | 15.0s | **sell**: 2.56g; 1,432 sell a day |
| Bat Hachee (250067) | surplus | 0 | 10 | 2.5 h | 8.4s | 10.0s | sell (84s) or eat while questing |
| Greater Mana Potion (6149) | Both | 13 | 5 | | 1.6s | 2.0s | kit asks 15: fine |
| **Superior Mana Potion (13443)** | Both | 5 | 5 | | 26.5s | 35.6s | kit asks 2: **sell 8** (2.1g now, 2.8g at the median) |
| Major Mana Potion (13444) | Both | 2 | 0 | | 78.0s | 99.0s | keep for 60 |
| Superior Healing Potion (3928) | Both | 1 | 13 | | 7.0s | 2.7s | kit asks 10: fine. Today's 7s is a spike: do not buy |
| Morning Glory Dew (8766) | Both | 55 | 0 | | 4.0s | 4.4s | kit asks 20: he bought 60 at 4.9s; no more |
| Mystic Thick Armor Kit (252462) | Both | 0 | 1 | | 59.6s | 60.0s | a spare in the bank: it goes on the next chest or leg piece; do not buy another |

**Nothing he holds is wasted by a stacking rule except the three Intellect elixirs at once**: Greater Intellect (+25),
Sages (+18 Intellect, +18 Spirit) and Elixir of Intellect (+10) are all the Intellect kind on the README's table (B),
so 27 of his elixir-hours overlap. He said the +10 "has been working" beside something; which pair that was is an
in-game check.

**Surplus he can turn into gold tonight: about 9.5g at today's lows, about 12g at the 7-day medians** (Sages 11,
Smoothies 16, Superior Mana 8, Bat Hachee 10), after the 5% cut. That is more than he has.

**Missing, to buy (house 114, Dec 25 07:15 UTC):**

| Buy | Qty | Each now | 7-day median | Cost | When |
|---|---|---|---|---|---|
| Lesser Arcane Elixir (250342) | 10 | 5.4s | 7.0s | 54s | now (evenings 21-24h ran 7% under the day) |
| Lesser Cleric's Elixir (250331) | 3 | 8.0s | 8.5s | 24s | only after the 3 Cleric's are gone, and only to 54 |
| Greater Cleric's Elixir (250333) | 5 | 27.4s | 41.9s | 1.37g | at 55 |
| Major Healing Potion (13446) | 3 | 22.3s | 24.4s | 67s | at 55 |
| Greater Mageblood Elixir (250341) | 3 | 55.8s | 71.7s | 1.67g | at 55, hard runs only |
| Sweetpaw Jam (267341) | 10 | 5.1s | 9.0s | 51s | at 55, for Hyjal |

That is 54s today and about 4.5g at 55. What a played hour costs in consumables at these prices: Shadow questing on
the cheap kit (Yellowtail, Lesser Wizard Oil, Lesser Arcane) 12s; with Greater Intellect, Shadow Power and Greater
Defense 95s. Holy (Lesser Mageblood, Lesser Cleric's, Lesser Mana Oil, four teas) 55s. He earns 3.85g an hour.

**Hour of day and weekday.** Across 49 consumables the cheapest 3-hour block is within 5% of the day's median for
almost all of them; the exceptions are Lesser Mana Oil and Wizard Oil (12:00-15:00 Phoenix, 18% and 13% under),
Lesser Mageblood (21:00-24:00, 10% under) and Morning Glory Dew (00:00-03:00, 10% under). Weekday lows fall on
Friday and Saturday for most potions and elixirs, but with two of each weekday in the window and prices falling the
whole time that is not established. **The real pattern is the trend: every consumable fell 40-80% in 14 days and
today is below the 7-day median for nearly all of them** (table in section 5). Buy what the next few hours need;
buy the raid kit in the last days before Jan 12, not now.

## 5. Prices on house 114 (Dec 25 07:15 UTC; 14-day trend = median of the first 3 days against the last 3)

Gear (thin markets: 4-60 listed, so "now" moves a lot):

| Item (id) | Now | 7-day median | 7-day low | 14-day trend | Listed / sold a day |
|---|---|---|---|---|---|
| Earthenweave Leggings (254125) | 3.20g | 3.26g | 1.50g | 0% | 4 / 4 |
| Earthenweave Vest (254121) | **2.00g** | 2.41g | 1.90g | -52% (4.20g to 2.01g) | 7 / 4 |
| Earthenweave Mantle (254119) | **2.00g** | 3.14g | 1.58g | +61% (1.98g to 3.19g) | 17 / 6 |
| Earthenweave Crown (254137) | 2.51g | 2.60g | 2.45g | -32% | 62 / 16 |
| Earthenweave Gloves (254075) | 3.41g | 3.70g | 2.00g | +1% | 23 / 2 |
| Earthenweave Cord (254077) | 2.39g | 2.99g | 2.00g | -17% | 10 / 3 |
| Earthenweave Boots (254093) | 4.00g | 4.80g | 2.99g | -11% | 21 / 3 |
| Earthenweave Cuffs (254131) | 1.57g | 1.61g | 1.48g | -15% | 53 / 63 |
| Ghostweave Boots (254129) | 1.91g | 3.00g | 1.91g | -13% | 18 / 6 |
| Runecloth Cuffs (254123) | 1.51g | 1.54g | 1.20g | -13% | 189 / 461 |
| Devout Belt (16696) | 2.09g | 2.10g | 1.79g | -26% (2.50g to 1.85g) | 158 / 35 |
| Devout Gloves (16692) | 2.90g | 3.50g | 1.80g | -84% (12.00g to 1.87g) | 129 / 21 |
| Devout Bracers (16697) | 1.95g | 2.05g | 1.61g | -28% (2.55g to 1.84g) | 153 / 48 |
| Devout Sandals, Robe, Skirt, Crown, Mantle (16691, 16690, 16694, 16693, 16695) | never listed on any of our houses; not in the static item file | | | | |
| Truefaith Vestments (14154) | never listed (only the patterns 14512 and 29120 are in the item file) | | | | |
| Cassandra's Grace (13102) | 4.50g | 7.20g | 4.50g | -12% | 13 / 7 |
| Torch of Austen (13004) | 3.39g | 3.50g | 3.39g | -3% | 13 / 2 |
| Satyr's Touch (287036) | 3.75g | 3.65g | 3.49g | -9% | 28 / 6 |
| Wand of Arcane Potency (18338) | 4.00g | 4.45g | 3.70g | -18% (4.90g to 4.01g) | 11 / 3 |
| Umbral Crystal (13029) | 1.98g | 3.00g | 1.34g | +9% | 7 / 9 |
| Felcloth Pants (14107) | 8.22g | 6.56g | 5.75g | | 36 / 1 |
| Grove Subjugator's Blade (287034) | 6.69g | 8.76g | 5.01g | | 17 / 8 |
| Robe of Winter Night (14136) | 40.91g | 43.20g | 35.00g | +5% | 26 / 11 |

Materials:

| Item (id) | Now | 7-day median | 7-day low | 14-day trend | Listed / sold a day |
|---|---|---|---|---|---|
| **Felcloth (14256)** | 1.34g | 1.01g | 78.0s | **+110%** (63.9s to 1.34g) | 778 / 1,873 |
| **Mooncloth (14342)** | 42.40g | 43.03g | 39.99g | -8% (46.03g to 42.49g; 56.91g on Dec 8) | 319 / 498 |
| Runecloth (14047) | 4.8s | 5.0s | 1.0s | +1% | 11,592 / 71,690 |
| Bolt of Runecloth (14048) | 27.9s | 27.9s | 25.6s | -2% | 2,947 / 7,540 |
| Rune Thread (14341) | 44.7s | 44.0s | 42.0s | 0% | 626 / 4,238 |
| Mageweave Cloth (4338) | 4.4s | 4.8s | 2.0s | -9% | 9,709 / 36,211 |
| Large Brilliant Shard (14344) | 2.01g | 2.02g | 1.06g | -24% | 1,222 / 1,863 |
| Small Brilliant Shard (14343) | 74.7s | 75.0s | 61.0s | -8% | 272 / 382 |
| Illusion Dust (16204) | 19.0s | 17.7s | 12.5s | +43% | 4,916 / 8,522 |
| Greater Eternal Essence (16203) | 2.94g | 3.19g | 2.85g | -22% | 1,779 / 2,525 |
| Lesser Eternal Essence (16202) | 1.06g | 1.11g | 99.0s | -22% | 410 / 2,085 |
| Dream Dust (11176) | 25.0s | 24.4s | 19.3s | +13% | 4,628 / 11,310 |
| Large Radiant Shard (11178) | 95.8s | 1.00g | 80.0s | -31% | 1,037 / 1,119 |
| Small Radiant Shard (11177) | 95.0s | 82.2s | 75.0s | 0% | 1,050 / 1,137 |
| Greater Nether Essence (11175) | 1.55g | 1.63g | 1.44g | -13% | 419 / 1,465 |
| Lesser Nether Essence (11174) | 52.8s | 55.0s | 49.2s | -5% | 1,111 / 1,002 |
| Arcanite Bar (12360) | 26.61g | 25.80g | 24.00g | -2% | 237 / 860 |

Consumables:

| Item (id) | Now | 7-day median | 7-day low | 14-day trend |
|---|---|---|---|---|
| Greater Mageblood Elixir (250341) | 55.8s | 71.7s | 55.5s | -75% (2.64g to 65s) |
| Lesser Mageblood Elixir (250340) | 3.5s | 4.8s | 3.0s | -78% |
| Greater Cleric's Elixir (250333) | 27.4s | 41.9s | 27.4s | -82% (2.14g to 37.5s) |
| Lesser Cleric's Elixir (250331) | 8.0s | 8.5s | 7.1s | -69% |
| Cleric's Elixir (250332) | 64.0s | 65.0s | 40.0s | -39% |
| Major Mana Potion (13444) | 78.0s | 99.0s | 78.0s | -59% (2.16g to 88s) |
| Superior Mana Potion (13443) | 26.5s | 35.6s | 19.0s | -68% |
| Greater Mana Potion (6149) | 1.6s | 2.0s | 1.3s | -83% |
| Dark Rune (20520) | 1.39g | 1.52g | 1.00g | -27% |
| Flask of Distilled Wisdom (13511) | 15.59g | 20.46g | 14.51g | -54% (36.35g to 16.89g) |
| Flask of Supreme Power (13512) | 14.80g | 19.66g | 14.80g | -55% |
| Greater Fire Protection Potion (13457) | 47.3s | 60.0s | 40.0s | -41% |
| Greater Frost Protection Potion (13456) | 25.4s | 47.7s | 25.0s | -62% |
| Greater Nature Protection Potion (13458) | 95.0s | 1.00g | 70.0s | -13% |
| Greater Shadow Protection Potion (13459) | 71.0s | 85.9s | 71.0s | -19% |
| Greater Arcane Protection Potion (13461) | 49.9s | 65.7s | 39.9s | -26% |
| Greater Holy Protection Potion (13460) | never listed | | | |
| Sage's Tea (249870) | 9.6s | 10.8s | 9.6s | -60% |
| Wicked Smoothie (249876) | 16.0s | 15.0s | 11.9s | +27% |
| Lesser Mana Oil (20747) | 12.0s | 17.1s | 10.9s | -12% |
| Lesser Wizard Oil (20746) | 10.8s | 10.8s | 10.0s | |
| Wizard Oil (20750) | 45.0s | 48.9s | 32.5s | +45% |
| Elixir of Greater Intellect (9179) | 25.0s | 27.4s | 18.2s | -37% |
| Elixir of Greater Defense (13445) | 8.0s | 9.2s | 6.0s | -39% |
| Lesser Arcane Elixir (250342) | 5.4s | 7.0s | 4.8s | -74% |
| Arcane Elixir (9155) | 31.5s | 32.8s | 25.0s | -47% |
| Greater Arcane Elixir (13454) | 82.3s | 99.0s | 82.3s | -61% |
| Elixir of Shadow Power (9264) | 50.0s | 62.6s | 44.0s | -80% (2.73g to 53.9s) |
| Major Healing Potion (13446) | 22.3s | 24.4s | 20.3s | -38% |
| Elixir of the Sages (13447) | 42.4s | 57.0s | 30.9s | -29% |
| Elixir of the Owl / Whale / Sages (250337 / 250348 / 250338) | 1.14g / 1.15g / 1.20g | 1.40g / 1.27g / 1.49g | | -63% / -49% / -59% |
| Elixir of the Mongoose (13452) | 30.8s | 40.9s | 28.9s | -55% |
| Elixir of Greater Fortitude (250335), of the Phalanx (250329) | 28.0s, 40.7s | 39.5s, 55.0s | | -77%, -77% |
| Major Spellblasting (250937), Major Mender's (250949) | 75.0s, 50.0s | 96.9s, 80.0s | | -54%, -66% |
| Limited Invulnerability Potion (3387) | 68.2s | 69.8s | 40.4s | -58% |
| Scroll of Intellect IV (10308) | 5.0s | 9.8s | 4.0s | -47% |
| Mystic Thick Armor Kit (252462) | 59.6s | 60.0s | 45.9s | -5% |

### Mooncloth economics
- Recipe (static recipe file, and his own craft): 2 Felcloth, one Mooncloth, a 4-day cooldown (his: made Dec 24
  08:01, ready Dec 28 08:01).
- His one sale: 4 Felcloth bought for 5.97g at 07:00, one Mooncloth posted at 43.01g at 09:08, sold by 10:09 for
  **40.94g net**. Cost of the two Felcloth used: 2.99g. Profit 37.95g for a few minutes at a moonwell.
- Today: 42.40g x 0.95 - 2 x 1.34g = **37.6g a cooldown, 9.4g a day**. That is 2.4 active hours of questing income
  every four days for no playing time. Mooncloth has slid from 56.91g (Dec 8) to 42.2g (Dec 23), about 1% a day
  since Dec 15; Felcloth has doubled in 14 days (63.9s to 1.34g) and sells 1,873 a day against 778 listed.
- He holds 2 Felcloth (bank): the Dec 28 cooldown is covered. The three after it need 6 more: 8.0g today, 6.1g at
  the 7-day median. Felcloth is the one material here going up; buy the 6 when the surplus is sold.
- Against keeping it: Truefaith Vestments and the Mooncloth pieces need Tailoring 290-300 and he is at 231. Every
  Mooncloth made before he can use it should be sold while it is 42g; the price is falling.

## 6. Odd things in the records

1. **Devout Gloves (16692) in the bank**: bought Dec 23 for 1.80g; they need level 54 (static item file: required
   level 54). They are worth 2.90g today (7-day median 3.50g). Wear them at 54 (about 3 hours away).
2. **90 Mageweave Cloth** (13 bags, 77 bank): 3.9g at 4.4s. It is left over from the 271 bought Dec 23 for
   Tailoring. Keep only if the next Tailoring points still use Mageweave; otherwise it is a third of his gold.
3. **Recipe: Elixir of Holy Power (21547)**, looted Dec 24 23:19 in Searing Gorge: he is not an alchemist. It
   vendors for 25s; the auction house's lowest is 27.0s (25.7s after the cut; 7-day median 34.4s, 11 sold a day of
   30 listed). Post at 33s once or vendor it.
4. **Noggenfogger Elixir x5** (bank, soulbound, vendor 1.75s each): no sale value. What it does in Forever is not
   on the README: unknown.
5. **Waylaid Crates** (Expert Textiles x1, Flowering Artisan Herbs x2): 5.5s and 1.9s each. Durotar Supply and
   Logistics is at Neutral 2,000/3,000 in his reputations; if filled crates are what raise it, they are worth more
   handed in than sold. What that reputation gives is unknown here.
6. **Mystic Thick Armor Kit x1 in the bank** (60s): unused. Chest, legs and gloves already have it; it belongs on
   the Earthenweave Leggings or Vest when he buys them.
7. **No auctions are open and no mail is waiting** (auction list and mailbox both empty at the last scan). Of 101
   posts in 7 days 88 sold; 15 expired (Darkmist Mantle of the Owl four times, Turtle Scale 17, Blue Dye 20, a Frost
   Protection Potion on Dec 25 00:03). He cancelled 207 listings in the week, which is his undercut-and-repost habit.
8. **10 Superior Mana Potions** against a kit of 2 (section 4).
9. Filet of Redgill x19 (bank; 0.2s each), Light Feather x34 (0.4s), Stag Meat x6 (2.4s), Aquamarine (11.2s), Ichor
   of Undeath (4.0s), Deeprock Salt x2, Solid Stone x3: under 60s together. Vendor or use.
10. **The addon's level log is broken for 50-52** (`levelLog` holds `s: 2, f: 0` for 51 and no end for 50) and its
    level stamps run exactly one hour ahead of the XP samples (level 48 at 00:16 in `levelLog`, 23:16 in `progress`).
    This note uses the XP samples. A method finding for the public repository.

### Level-ups and the honest date for 60
| Level reached | When (Phoenix) | Days since the last |
|---|---|---|
| 45 | Dec 13 14:39 | |
| 46 | Dec 13 21:50 | 0.3 |
| 47 | Dec 14 10:36 | 0.5 |
| 48 | Dec 19 23:16 | 5.5 (the work week: 4.6 active hours) |
| 49 | Dec 20 11:17 | 0.5 |
| 50 | Dec 22 16:16 | 2.2 |
| 51 | Dec 23 12:27 | 0.8 |
| 52 | Dec 24 17:34 | 1.2 |
| 53 | Dec 25 00:14 | 0.3 |

(45-47 from `levelLog` less its hour; 48-53 from the XP samples.)

1,298,964 XP are left. Three paces from his own record:
- **Holiday pace** (Dec 19-24: 813,000 XP in 6 days, 135,500 a day, 4.6 active hours a day): 9.6 days: **Jan 3-4**.
- **The whole record** (Dec 14-25: 879,000 XP in 10.5 days, 83,700 a day): 15.5 days: **Jan 9-10**.
- **A work week like Dec 14-18** (48,800 XP in 5 days): 10,000 a day: not by Jan 12, nor in January.

To be 60 on Jan 11 he needs **76,400 XP a day: 3.2 active hours a day, 22 a week**, at 24,100 an hour. Two more
work weeks like Dec 14-18 between now and then would leave about 8 days to do it all (6.7 active hours a day). The
honest answer: **Jan 9-10 if the next 17 days look like the last 11; Jan 3-4 if the holiday continues; at risk if a
work week returns before level 57.** Each day offline in an inn adds about 14,500 XP of rested bonus (0.6 hours).

## Corrections to the README
1. "What he wears" lists a Briny Sash; tonight's sync shows **Devout Belt (16696)** on the waist and an Opulent
   Scepter of the Channeler in the off hand. The header still says level 52.
2. Devout Belt and Gloves "usually about 1.9g and 2.7g": the belt is 2.09g (7-day median 2.10g); the **gloves are
   2.90g with a 7-day median of 3.50g** and were 12g two weeks ago. The gloves need level 54 (static item file).
3. Prices that have moved since Dec 25 03:16 UTC or were off: Earthenweave Vest 2.00g (README 2.4g), Mantle 2.00g
   (1.9g; its 7-day median is 3.14g, so today is a low), Leggings 3.20g (3.0g), Ghostweave Boots 1.91g (2.6g),
   Cassandra's Grace 4.50g ("about 5g"; 7-day median 7.20g), Umbral Crystal 1.98g ("about 3g"), **Wand of Arcane
   Potency 4.00g (6g)**, Felcloth Pants 8.22g (6-8g), Superior Healing Potion 7.0s today against a 2.7s median
   (README's "about 3s" is the normal price).
4. The Mooncloth line is missing from the README: 2 Felcloth, 4-day cooldown, 37.6g a cooldown today. It is his
   largest income.
5. `config/consumables.yaml` asks for 2 Superior Mana Potions and 20 Morning Glory Dew; he holds 10 and 55. No
   change to the file; the surplus is the point.

## Open in-game checks
1. **What gives +5% of a level of rested XP?** Four times in two days his rested pool jumped by about 7,700 within
   minutes while he was online (Dec 23 19:33-19:38 at Moonbrook; Dec 24 18:21-18:39 in Jintha'Alor; Dec 24
   22:48-23:06). Watch the chat log, buffs and bags when the rested bar moves. If it is a consumable, a daily or an
   event buff, it is worth 3,850 XP each time and may be repeatable.
2. **Was the 50.00g at The Pools of Vision on Dec 24 16:01 the second talent spec?** (So the gold record can name it.)
3. Which Intellect elixirs count together: drink Elixir of Greater Intellect, then Elixir of the Sages, then Elixir
   of Intellect, and read Intellect on the character sheet after each.
4. Does the Tailoring trainer list still show orange or yellow Mageweave recipes at 231? (Decides the 90 Mageweave.)
5. What Noggenfogger Elixir does in Forever (read its tooltip), and what Durotar Supply and Logistics sells at
   Friendly (he is 1,000 short; Waylaid Crates in his bags).
6. The level-54, 56, 58 and 60 training bills (the projection assumes about 20-27g each).

## Recommendations for Edgarr, by value for the gold or the hour
1. **Make and sell Mooncloth every four days** (Dec 28 08:01, Jan 1, Jan 5, Jan 9). 37.6g each at today's prices
   for two Felcloth; the Felcloth for Dec 28 is in the bank. About 140g by Jan 12, as much as 36 hours of questing
   income. Sell each one at once: the price falls about 1% a day.
2. **Sell the surplus tonight: about 9.5-12g** for goods he will not use: 11 Elixir of the Sages (list near 50s;
   today's lowest 42.4s is under the 57s median), 16 Wicked Smoothies (16s), 8 of the 10 Superior Mana Potions (27-35s),
   10 Bat Hachee (8-10s); vendor the Recipe: Elixir of Holy Power (25s) or list it at 33s.
3. **With that gold, in this order**: Earthenweave Vest 2.00g (near its 7-day low of 1.90g; wear at 54; +22
   healing), Earthenweave Mantle 2.00g (a low against a 3.14g median; +15 healing), 6 Felcloth for the January
   cooldowns (8.0g, rising 5% a day), then Earthenweave Leggings when one is listed under 3g (7-day low 1.50g; only
   4 are listed). Put the banked Mystic Thick Armor Kit on the Vest or Leggings. Wear the banked Devout Gloves at 54.
4. **Buy 10 Lesser Arcane Elixirs (54s)** and nothing else from the consumables list before 55. He holds 7 hours or
   more of every other line.
5. **Stop buying consumables ahead.** He spent 36.5g on them in a week and holds about 25g of them, while every
   price fell 40-80% in two weeks and is still under its 7-day median. Buy the raid kit in the last days before
   Jan 12.
6. **Keep the hand-in pattern**: his five best hours (47-82k XP) were all stacked turn-ins at one hub or a first
   dungeon clear with every quest. Azshara ran at 18,700 an hour; The Hinterlands at 33,700; hubs with many quests
   beat scattered ones.
7. **One clear of each new dungeon with every quest in the log** (Alcaz: 58,000 XP and 10.4g in 72 minutes;
   Zul'Farrak 1: 116,000 XP in 114 minutes). A repeat without quests or rested is no better than questing.
8. **A third of his played time earns no XP** (5.7 of the last 16.6 active hours: auction house and tailoring). At
   24,100 an hour that is 137,000 XP in three days, most of a level. If 60 by Jan 12 is the goal, the tailoring and
   the reposting are what to cut; the Tailoring week cost 77g and earned no Mooncloth it would not have earned at 231.
9. **Log out in an inn or city every time**: 14,500 bonus XP for each day offline at 53 (measured 0.72-0.75% of the
   level an hour), about 20% of what is left if he does it for 18 days and kills enough to burn it.
10. **Training will take about 90-100g of the roughly 240g he earns on the way to 60** (unchecked extrapolation).
    The gold for an epic mount is not there by Jan 12; Mooncloth is the only line that changes that.
