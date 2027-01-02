# Research for the long-term coach (Dec 14, 2026)

After the Dec 13 audit the project's aim moved to a long-term coach and play caller: horizons of a quarter to a
year, a written prediction before each big event, scored once after. This folder is the research behind that turn,
done in one session with five parallel workers, then checked against each other and the data.

| File | What it holds |
| --- | --- |
| `calendar.md` | Forever's dated events Dec 2026 to Dec 2027, graded A (Blizzard) / B (news, datamine) / C (guess), and 15 corrections to `config/calendar.yaml` and `research/history/forever.md` |
| `analogs.md` | Months 1 to 12 of past fresh Classic servers as ratios, and proposed long-horizon priors (not applied) |
| `baselines.md` | Our own archive, measured on market days to Dec 12: Mooncloth, enchanting materials, the raid kit, the lifecycle baskets, his own saving pace, data health; a table of frozen baselines |
| `facts.md` | The game facts behind the profession plan, checked against Forever sources |
| `priest-talents.md` | Forever priest talent and spell changes, the builds the guides agree on (leveling, raid, dungeon, battleground), respec and dual spec costs, low-rank penalties, trainer costs 44 to 60 |
| `profession-plan.md` | The profession plan re-priced on Dec 11-12 prices: Tailoring to 230 (Mooncloth), Enchanting to 250, what to sell, the order this month |
| `scoring.md` | How long-horizon predictions are stated, frozen and scored; the design `research/predictions/` implements |
| `scripts/` | The scripts behind `baselines.md` (they read a copy of the data branch at `/tmp/datastore`; derived numbers only) |

Corrections made at review: the weighted interval score is (1/3)|y - m| + (1/15)·IS for one 80% interval (scoring.md
first said 2/15); Hardcore has no announced date (a worker's "Jan 20" was dropped).

Nothing here changes `config/`. The proposed changes (calendar corrections, the Mooncloth and raid-consumable drifts, a
`phase_announcement` event type, the Black Market caps) go to the owner through a research update.
Outside sites are references for history and game facts, never price data for Forever.

## Each monthly run: is the auction house tracking paying? (from Feb 1, 2027)
The owner asked on Jan 1, 2027 that the AH tracking's value be checked, not assumed
(`research/studies/2027-01-02-ah-value.md`). The monthly coach reruns it on last month's log:
`python research/studies/ah_value.py --data /tmp/ds --since <first of last month>` and puts one line in its STATUS
entry and its message: gold bought and sold, paid against the 7-day median, the gear spread (paid against the suffix's
median), spike alerts sent and how many sold at the spike, and the shopping lists' wait-call scores. If a part of the
tracking shows no value two months running, name it in the message as a candidate to switch off; switching off is the
owner's decision.
