# preraid: scripts behind ../preraid-path.md (Dec 28, 2026)

`trinkets.py` (Dec 29, output `trinkets_out.txt`) scores trinkets with their use effects; it needs only this repository.
`trinket_pairs.py` (output `trinket_pairs_out.txt`) scores pairs against the two he wears.

Throwaway analysis scripts, kept so the numbers can be rerun. Inputs they read from outside the repo:
- `/tmp/wsf/assets/database/db.json`: `git clone --depth 1 https://github.com/wowsims/forever /tmp/wsf`
- `/tmp/ds/ledger/inventory.json` and `/tmp/ds/gear/hourly/114/...`: the data branch worktree
- `/mnt/project-files/gear-rankings/page/items.json`: every item and suffix with its stat line (PR 202's page data)

Order: `python3 w.py` (stat weights by fight length, `weights_out.txt`), `python3 exact.py` (swaps re-solved,
`swaps_out.txt`), `python3 cand.py` (scores every wearable piece: `cand.json`), `rank.py` (his worn pieces),
`top.py R 60 7` (best per slot), `buy2.py 54 8` (auction buys that gain on every weighting).
