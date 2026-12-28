# Scripts behind ../dungeon-plan-preraid.md (Dec 28, 2026)

Throwaway analysis scripts, kept so the numbers can be rerun. Inputs from outside the repo:
- `/tmp/eg`: EG Link output, sparse: `git clone --depth 1 --filter=blob:none --sparse
  https://github.com/JIVESCORP/eg-link-output-wowf /tmp/eg` then `git sparse-checkout set --no-cone
  '/data/wowf/*/loot.json' '/data/wowf/*/encounters.json' '/data/wowf/*/quests.enUS.json'
  '/data/wowf/*/quest_prerequisites.json'` (about 130 MB instead of 490).
- `/tmp/dp/db.json`: `curl -sLo /tmp/dp/db.json https://raw.githubusercontent.com/wowsims/forever/master/assets/database/db.json`

| Script | Gives |
|---|---|
| `drops.py <ids>` | the Forever tooltip's "Dropped by" and "Drop Chance" for each item (`drops.csv`, read Dec 28) |
| `rates.py <ids>` | players' recorded drops per boss (need/greed rolls and group loot windows), as a check on the tooltip |
| `reals.py` | Tarnished Undermine Reals (currency 3469) per boss window, summed per dungeon |
| `runs.py` | mean runs, runs for a 1 in 2 and 3 in 4 chance, and several drops from one dungeon simulated together |
| `q.py <regex> [ids]` | the server's quest record: level, minimum level, rewards, objective text |

Boss-fight points: `healing + 1.06 Spirit + 0.63 Intellect + 2 mp5 + 4.2 per 1% crit`, the 5-minute raid boss weights
of `../preraid-path.md` (PR 236), on the stat columns of the project's `analysis/priest-minmax/healer_items.csv`.
