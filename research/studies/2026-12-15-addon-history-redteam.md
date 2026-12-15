# Red team: what his own addon history says about the plan's assumptions (Dec 15, 2026)

The owner asked for the history in his other addons to be used against the plan's assumptions. Sources, all read
only on his Mac: RestedXP's per-level tracking (levels 11 to 47, /played at each level's start and end, mob and
quest XP), DungeonJournal's run log (21 real runs: first kill to last seen, kill XP, coin, vendor value of loot,
deaths, rolled loot) and its 75 timed flights, Fishbringer's catches, and Goblin Ledger's own auction log and gold
history on the data branch. Script: `research/studies/addon_history_redteam.py`. Aggregates only here: no party
member, loot winner or character name.

Two cautions from the owner shape every reading. Many /played hours were AFK (the baby), so **XP per played hour is a
floor** on his keyboard rate and **played hours a week are a ceiling** on his keyboard hours; their product, XP per
calendar day, has no AFK bias. His dungeon runs are nearly all full effort, so **dungeon timings can be trusted**.

## The findings that change a decision

### 1. The level 60 date is about Jan 1, not Dec 22-25, and the margin to the raid week is one to two weeks

The meter says about 45 hours of play from 46 to 60 (2.2M XP at the guide's 40k XP an hour in the 40s and 51k in the
50s), Dec 22-25 at 30-40 hours a week (`docs/notes/leveling-46-60-2026-12-14.md`).

| Measure (his own) | Value |
|---|---|
| XP left from early 47 | 2.18M |
| XP per played hour, levels 42-46 (24.8 h, five levels) | **22.5k** (single levels 14.6k to 35k; turn-in batching swings them) |
| Same, levels 30-37 / 20-29 | 9.1k / 7.6k |
| XP per calendar day, Dec 9-14 (levels 41-46) | **137k**, at 51 played hours a week |
| Played hours a week: since launch / Dec 1-9 / Dec 9-14 | 32 / 21 / 51 |

At 22.5k a played hour the rest is about 97 played hours (81 if the 50s run 25% faster, as the prior's own ratio
assumes). At his last five days' pace that is about **Dec 30**; at 30 played hours a week, **Jan 2-6**; at 40, Dec 28-31.
The guide's rate is reached by no level he has played, and his dungeons don't reach it either (finding 3).

Why it matters: the plan's slack before Tue Jan 12 shrinks from about three weeks to one or two, before the holidays
and before the Onyxia chain (Kargath at 55). And the date mixes units: a keyboard-hour rate from a guide times hours he
counts loosely. When the addon's XP samples sync, `xp.measured_rate` will count logged-in time too (samples every 15
minutes while logged in, AFK included), read about 22k, and move the date by about two weeks overnight. Either lead
with XP per calendar day, or pair a played-hour rate with played hours; don't pair the guide rate with either.
(The thread "Calibrate the level 60 forecast" owns the meter; this is its input, not a change made here.)

### 2. Dungeon runs at 60 take longer than the income plan assumes

`config/income60.yaml` dungeon `minutes: [75, 60, 45]`, "a clear plus forming the group". His four full-effort 40s
dungeons (levels 37-41) took **49, 82, 87 and 111 minutes** from first kill to last seen, median 85, with forming and
travel not counted; the 50+ dungeons are bigger and 10% harder since Dec 1. The mid case is shorter than every long
run he has done. Proposed `[105, 85, 65]`: dungeon gold an hour at the mid falls by about 30% from time alone.

### 3. Far more blues drop than the plan assumes, which offsets most of finding 2

The plan's basket for a 56-65 blue is `[0.1, 0.3, 0.5]` a run (his share). In his four full 40s dungeons **7.25 blues
were rolled a run and 1.75 a run went to him** (29 and 7; every one of his 20 logged runs had 1 to 10 blues rolled).
Each 56-65 blue disenchants to a Large Brilliant Shard. Proposed `[0.4, 0.8, 1.5]`: under what he saw, because some
are upgrades he will wear and no 50+ run is logged yet. No Enchanting skill is needed: on Forever any item disenchants from skill 1, the yield set by
the item (warcrafttavern.com/forever/guides/disenchanting, wow-professions.com/forever/disenchanting-guide; checked
Dec 15). Those guides key the yield bands by the item's required level, where the income plan's basket names say
item level: worth a look when the baskets are next revised.
level 56-65 blues by then (he is at 150): that is the next thing to check before counting on it.

### 4. The auction house, not questing, is where his gold has come from, and the Tailoring switch drops part of it

His gold went from 18.5g (Dec 5) to 66.1g (Dec 11). The auction house paid him 34.4g net in those days: about 72% of
the gain. Since Nov 27 his sales total 85g net, and **leather (about 15g) and cloth (about 18g) are 39% of it**.
The profession switch (drop Skinning for Tailoring at about 50) counts 34g of setup and no lost income: at the pace of
the last 18 days it gives up about 6g a week of leather and uses cloth he now sells (about 7g a week). That doesn't
make the switch wrong (Mooncloth's mid is 49g today, falling), but its payback should carry the lost leather and
cloth, and it should be checked against Rugged Leather's price at 50, which is when he would drop it.

## Assumptions tested

| Assumption (where) | Verdict | What the history shows |
|---|---|---|
| 40k XP an hour in the 40s, 51k in the 50s (`xp.PRIOR_XP_HOUR`) | **Wrong, about 1.8x high** on a played-hour basis | 22.5k a played hour at 42-46; best single level 35k. AFK could explain part, not all: his trusted dungeons give 22k |
| 46 to 60 in about 45 hours, 60 by Dec 22-25 (`docs/notes/leveling-46-60`) | **Wrong** | 81-97 played hours; about Dec 30 at his recent calendar pace, Jan 2-6 at 30 played hours a week |
| 30-40 hours a week (`goals.leveling.hours_week`) | Holds as /played, not as keyboard time | 51 a week the last five days, 32 since launch, 21 in the week of Dec 1 |
| A dungeon at 60 takes 45-75 minutes with forming (`income60 dungeon.minutes`) | **Wrong, too short** | 40s full runs 49-111 minutes before forming, median 85 |
| His share of 56-65 blues: 0.1-0.5 a run (`income60 baskets`) | **Wrong, too low** | 7.25 rolled a run, 1.75 his |
| 1.5-5g of coin and greys a run at 60 (`income60 dungeon.gold`) | Plausible | 40s full runs: coin 0.9-2.9g (mean 1.7g) plus 3.2g of loot at vendor value; coin roughly doubles by 60 |
| Repairs 0.4-1g a run as the healer | Can't test (no repair log) | 1.75 deaths a long run; release-to-return time 5.5% of run time (11 minutes in his worst run) |
| Instance cap of 5 an hour matters | Doesn't bind for him | His fastest stretch (Scarlet Monastery, level 34) was three runs in about 80 minutes |
| Dungeons vs questing for XP | Even in his 40s | Full dungeons 22k kill XP an hour (quest turn-ins not counted, forming not counted) vs 22.5k a played hour questing; Razorfen Downs 38k, Krol'dok 13k. The other thread has the full comparison |
| Quest gold at 48+ / quests at 60: 5-14g an hour (`income60 quests60`) | Can't test yet | Gold not from the auction house, Dec 5-11: about 13g across about 24 played hours, net of training and repairs (about 0.5g an hour, levels 40-41). Weak, but far below 5g |
| Riding outlook prior: 0.4g a day (`riding_forecast.prior_income_gold_day`) | Wrong by about 20x, moot | 7.9g a day Dec 5-11. Riding is bought; nothing reserved reads it now, but anything that does is badly low |
| Flight paths: [Gadgetzan] (`owner.flight_paths`) | **Wrong** | 21 flight points; 75 timed flights, median 3.7 minutes, longest 9.7 |
| Herb nodes 5 per 10 min "on foot, no mount yet" (`gathering.yields`) | Stale, now moot | Riding since Dec 12; Herbalism dropped Dec 14 |
| 8 skins per 10 minutes | Plausible | Questing kill pace at 45-46 about 10 kills per played 10 minutes (all mobs, level 45) |
| 30 casts per 10 minutes | Conservative | His one timed burst: 8 catches in 1.7 minutes. Other catches 30+ minutes apart are idle fishing. Too little to change |
| Listings mostly sell (deposit risk in `selling.vendor_below_x`) | Holds | 213 sale mails against 28 expiry mails since Nov 27 |

## Can't be tested from addon history yet, and what would settle it

- **Gold an hour from questing, repairs, taxis**: Accountant Classic (installed Dec 14). A week of play gives quest
  gold, loot, repairs and flight costs by day.
- **Keyboard hours vs AFK**: Per Hour (installed Dec 14) keeps comparable session rates; set its rates against
  /played over the same days to get his AFK share, and with it a keyboard-hour XP rate.
- **50+ dungeon times and loot**: DungeonJournal will log them; the first five Stratholme, Scholomance or Dire Maul runs
  replace finding 2 and 3's ranges (the income plan's `measured` block already waits for five level-60 runs).
- **Mooncloth's price path, raid night gold, Tailoring payback**: market history and his raid, not addons.
- **Wager win rates and slippage**: his addons hold his buys and sales, not the cards' odds; the paper record and the
  red-team rounds of Dec 14-15 cover them.

## Changes proposed in the same pull request

- `config/settings.yaml` `owner.flight_paths`: his 21 flight points (was Gadgetzan only).
- `config/income60.yaml` dungeon `minutes: [105, 85, 65]` (was [75, 60, 45]) and `blue_56_65: [0.4, 0.8, 1.5]` (was
  [0.1, 0.3, 0.5]).
- Not changed here: the leveling rate and date (thread "Calibrate the level 60 forecast"), and the Tailoring payback
  (finding 4 is for the owner to weigh before the switch at 50).
