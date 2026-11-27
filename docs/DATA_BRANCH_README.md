# wowgold data branch

Written by the `collect` workflow every 20 minutes and by the Mac sync. Do not edit by hand; see
`docs/DATA.md` on the `main` branch for every schema.

| Path | What | Written by |
|---|---|---|
| `hourly/<house>/<YYYY-MM>/<YYYY-MM-DD>.csv` | one row per tracked item per snapshot | collect |
| `daily/<house>/<YYYY-MM>.csv` | one row per item per market day (all items) | collect |
| `static/items.jsonl`, `static/recipes.jsonl` | item metadata and recipes from the static API | collect |
| `state/*.json` | small run state (last snapshot times, tracked set, health, alert de-dupe) | collect |
| `sync/<account>/WowGold.lua` | raw addon SavedVariables | Mac sync |
| `ledger/inventory.json`, `ledger/events/*.jsonl`, `ledger/autobets.jsonl` | your inventory, AH/mail events, auto-linked bets | collect (ingest) |
| `learn/forecasts/`, `learn/scores.jsonl`, `learn/paper/` | forecast log, forecast scores, paper-traded suggestions | collect |

Full hourly snapshots of every item are archived as release assets (`archive-YYYY-MM`).
