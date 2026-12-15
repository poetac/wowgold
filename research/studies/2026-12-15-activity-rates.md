# Gold and XP an hour by activity, measured (Dec 15, 2026)

**Question.** The first Tailoring trip's date and the epic mount forecast rested on a guess for the gold he makes
while questing (the play plan for Dec 15 called it "a rough estimate"). What do his own records say, by activity, and
what dates follow?

**Data.** RestedXP's per-level /played (levels 36-47), Dungeon Journal's run log (24 runs, Nov 20 to Dec 10), his
gold history (Nov 27 to Dec 15) and auction log, and Accountant Classic (installed the evening of Dec 14: 84 minutes
online, no questing yet). Script: `research/studies/activity_rates.py`; numbers: `config/measured_rates.yaml`.

## Findings

| activity | gold a logged-in hour | XP a logged-in hour | over |
|---|---|---|---|
| Questing, levels 42-46 (Dec 11-13) | **1.9g** (1.3g-2.3g) | **22.5k** (14.6k-35.2k) | 20.5-35.1 hours, one stretch |
| Merchant sales (inside questing) | 1.06g | | 1.4 hours (Dec 14 evening): too few |
| Auction sales, net of the cut | 4.8g a day (14 days) | | 176 sales |

Dungeons (Dungeon Journal, focused minutes from first pull to end, no forming or travel; coin plus the merchant value
of his loot):

| dungeon | level | runs | min a run | gold an hour | kill XP an hour | blues won a run |
|---|---|---|---|---|---|---|
| Scarlet Monastery: Library | 34-36 | 4 | 29 | 4.5g | 20.4k | 0.25 |
| Razorfen Downs | 37 | 1 | 49 | 4.9g | 37.9k | 2 |
| The Drowned City | 38 | 2 | 84 | 3.7g | 23.1k | 1.5 |
| Krol'dok Stronghold | 41 | 1 | 111 | 2.7g | 13.3k | 2 |

1. **Questing pays about 1.9g a logged-in hour, net of training, repairs and flights** (Dec 11-13, levels 42-46).
   Gold went 59.5g to 25.1g over the three market days; taking out auction sales (+30.4g) and purchases (-22.0g) and
   putting back the 90g riding purchase leaves 47.2g earned outside the auction house. RestedXP knows /played only at
   level-ups and both ends of the window fall inside a level, so the hours lie between 20.5 and 35.1: the rate is
   1.3g to 2.3g. The data audit's "about 0.5g an hour" (Dec 5-11, levels 40-41) was an earlier, slower stretch, before riding.
2. **Dungeons paid 2.7-4.9g a focused hour at 37-41**, before forming the group and the trip. Not comparable one to one
   with a logged-in questing hour (AFK included). PR 118's section compares them on equal terms once runs sync.
3. **Disenchanting the blues he wins adds 0.2-0.7g an hour of dungeon** at today's shard prices (Classic's table
   assumed on Forever; the blue's merchant value is already in the dungeon gold).
4. **What is still a guess**: greens from questing (his loot log has no questing day yet), the 50s (no level played),
   and the income at 60 (the income plan's, not measured).

## Dates these rates give (Dec 15, 7.3g in hand, 30-40 logged-in hours a week, questing gold only)

| goal | middle | range | hours of play |
|---|---|---|---|
| First Tailoring trip (21g) | Dec 17 | Dec 17-18 | about 7 (6-10) |
| Tailoring switch (40g) | Dec 19 | Dec 18-21 | about 17 (14-24) |
| Level 60 (from 47) | Dec 31 | Dec 24 - Jan 13 | about 80 (51-123) |
| Epic mount (900g; the income plan at 60 from the level-60 date) | Jan 22 | Jan 16 - Feb 3 | |

Auction sales come on top of these (4.8g a day over the last 14 days), so they are the slower side.

## How it updates

`wowgold.rates` (on the coach page, section "Gold and XP an hour, by activity"): the Mac and PC syncs now upload
Accountant Classic's file (GUID lines left out); the pipeline keeps its transactions and its days (gold in and out by
kind, minutes online by hour). A questing day is one with 30 minutes or more online, XP gained, and at most half of it
in dungeon runs. Once those days hold 8 logged-in hours over 3 days, the live line replaces this history line and the
dates move with it; until then the page says the line rests on one stretch. Dungeon runs join by name once addon
0.9.0 (PR 118) syncs them.
