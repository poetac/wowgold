# The Dec 9 raids, re-read on 24 days of data (Jan 2, 2027)

The research update `research/updates/20270102-1802.yaml` is the event finder's first full reading of `raids-dec9`
(Dec 31's data closed; the hourly tree drops the unlock's first hours after about Jan 7). It was run on a copy of the
data branch as of Jan 2 17:58 UTC. This note checks its six event-study findings against the hand-made readings of
Dec 14 (`research/updates/20261214-0945.yaml` -05 to -09, all accepted then), which saw only 4.5 days after the unlock.

| Tag | Dec 14 by hand | Jan 2 by the finder | Reading |
|---|---|---|---|
| raid_melee (-01) | -05: run-up from ~10 days out, peak on the night, over in 3 days | lead 9.7 d, peak day 1.4, decay 2.8 d; kept level -7% (prior keeps half) | Agrees on timing; the finder now also cuts what is kept, 0.5 to 0.16. Recommend accept. |
| raid_healer | -06: runup 0.28 to 0.37 | no finding (every interval holds the prior) | Agrees. |
| resist_frost (-02) | -07: minor resistances +100-200%, "kept half" at day 4.5; runup set to 0.35 on purpose (the next raid's resistance is unknown) | runup 0.66, decay 10 d, kept -9%; proposes runup 0.51, decay 8, persist 0.09 | The measurement matches Dec 14's; the "kept half" did not last. The runup raise repeats this raid's own fights. Recommend ignore (see below). |
| resist_nature (-03) | same | kept +11%; proposes persist 0.36 only | Recommend accept: the kept half faded. |
| resist_shadow (-04) | same | runup 1.02; proposes runup 0.68 | Recommend ignore: same reason as frost. |
| resist_arcane (-05) | same | runup 1.02, peak day 2.4 (3 goods a house, 2.6 effective houses); proposes runup 0.67, peak day 1 | Recommend ignore: thin and the same reason. |
| pre_raid_bis (-06) | -08: -0.34 slide from day -7 that stays | runup -0.33, decay 12 d; proposes peak day 3 to 2 | Agrees; small timing change. Recommend accept. |
| farm_herb, hyjal_raid, enchanting_mat, endgame_crafting, farm_elemental | -09 | no finding | No change proposed in this window (hyjal_raid included: no second wave large enough to move its interval). |

**Why the resistance run-ups stay at 0.35.** The Dec 14 reading measured 0.70-1.07 and chose 0.35 with a wide sd
because the next raid's resistance needs are unknown until datamined. The Jan 2 finder measures the same 0.66-1.02
and moves halfway toward it by rule. Nothing new says the next raid needs frost, shadow or arcane, so the reason of
Dec 14 still holds. What is new is how much was kept: frost and arcane gave everything back, nature kept about a
sixth of its peak and shadow a third. Only nature's finding carries the cut alone; frost's cut rides with a run-up
raise, so it waits for a later reading or a session finding of its own.

**The Dec 11 hotfix is on the calendar** (`hotfix-dec11-alchemy`, confirmed, 22:00 UTC Dec 11, and the shock
finder's `shock-20261211-23`, both since the Dec 15 update), so its step is not folded into the raids' decay. The
finder keeps both events' tags out of the control goods; it does not take the hotfix's step out of the raid goods
themselves, which is one more reason the herb and healer consumable tags get no proposal from this window.

The two drift findings (-10 pre_raid_bis -13% a week off the priors, -11 collectible -40% a week off) carry no patch:
an event moved those goods in the window. The pre-raid slide matches the raid loot upgrade of about Dec 15.
