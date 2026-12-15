# Level 60 forecast against his own /played (Dec 14, 2026)

The meter said 60 about Dec 24 at 35 hours a week, from a guide's 40k XP an hour in the 40s and 51k in the 50s
(docs/notes/leveling-46-60-2026-12-14.md). His own record says he levels at about half that rate.

## Source
RestedXP Guides keeps, for each level, the /played seconds when the level started and finished, plus mob XP by zone
and quest XP by quest. Read only from his SavedVariables on Dec 14 (saved 13:56 Phoenix, early in level 47); only the
aggregates below are kept here. /played counts every logged-in minute, auction house and mailbox included: the same
hours as "30-40 hours a week of play".

## XP an hour by stretch
| Levels | Hours of /played | XP | XP an hour |
|---|---|---|---|
| 17-28 | 35.3 | 345,900 | 9.8k |
| 30-34 | 27.9 | 274,100 | 9.8k |
| 35-37 | 26.0 | 214,800 | 8.3k |
| 38-40 | 23.2 | 257,200 | 11.1k |
| 41 | 10.3 | 95,800 | 9.3k |
| 42-46 (Dec 11-14) | 24.8 | 559,800 | **22.5k** |
| 43-46 | 20.0 | 458,800 | 22.9k |

Riding (Dec 12) and the move to Riverglades, Feralas, Stranglethorn and Swamp of Sorrows more than doubled his rate.
The slowest levels were 29 (16.6 hours, Thousand Needles), 35 (12.4 hours, Scarlet Monastery and Undercity),
38-40 (23.2 hours for three) and 41 (10.3 hours, Riverglades). Level 38's and 40's own clocks are broken in the
file (RestedXP lost its start time), so 38-40 is read as one stretch.

## Hours a week
/played between level-ups: Nov 6 to Dec 1, 31 hours a week; Dec 1-9, 21; Dec 9-14, 51 (61 from Dec 11). His
"30-40 hours a week" is below his last five days.

## The date
From level 47 with 6,020 XP (2.18M XP to 60), at 22.5k an hour in the 40s and 28.7k in the 50s (his 40s rate times
the guide's own 50s/40s ratio, a guess until he plays a 50s level): about 80 hours of play.

| Hours a week | 30 | 35 | 40 | 50 |
|---|---|---|---|---|
| Guide's rate (old meter) | Dec 25 | Dec 23 | Dec 22 | Dec 21 |
| His /played rate | Jan 2 | Dec 30 | Dec 28 | Dec 26 |
| His rate, no 50s uplift | Jan 6 | Jan 3 | Dec 31 | Dec 28 |

Likely: about Dec 30, range Dec 26 to Jan 3. Still before the raid week of Jan 12.

## What changed
`goals.leveling.xp_hour: {40: 22500, 50: 28700}` with `xp_hour_from`, and the meter calls that rate his own
(`rate: "played"`; the addon's "(yours)"). Two hours of the addon's own XP samples still replace it once they sync.
