# Goblin Ledger data branch

Written by the `collect` and `discord` workflows and by the Mac sync. Do not edit by hand; see `docs/DATA.md` on the
`main` branch for every schema.

| Path | What | Written by |
|---|---|---|
| `hourly/<house>/<YYYY-MM>/<YYYY-MM-DD>.csv` | one row per tracked item per snapshot (the last 60 days) | collect |
| `daily/<house>/<YYYY-MM>.csv` (`.csv.gz` when the month is over) | one row per item per market day (all items) | collect |
| `static/` | item metadata, recipes, vendor prices, Forever's client tables (`static/client/`), the gear bases seen with a random suffix (`static/suffix_items.json`) | collect |
| `backfill/auctionator/<realm-key>/<YYYY-MM-DD>.csv` | the owner's Auctionator scans, one row per item per day | collect |
| `backfill/auctionator/<realm-key>/suffix/<YYYY-MM-DD>.csv` | the same scans, one row per random suffix of a gear piece (from Dec 26, 2026) | collect |
| `state/*.json` | small run state (snapshot times, tracked set, health, alert de-dupe, Nixxle) | collect, discord |
| `sync/acct-<alias>/WowGold.lua` | raw addon SavedVariables (random alias chosen on the Mac) | Mac sync |
| `ledger/` | inventory, AH/mail events, auto-linked bets, wager decisions | collect, discord |
| `inbox/decisions.jsonl` | the owner's decisions from Discord and the game | collect, discord |
| `learn/forecasts/`, `learn/scores/`, `learn/odds/`, `learn/paper/` | forecasts, their scores, wager odds, paper trades | collect |
| `arena/` | the Gurubashi Arena's population, books and records | collect |

Release assets: every item's hourly rows (`archive-YYYY-MM`), the first raw snapshot of each day (`raw-YYYY-MM`), and a
monthly bundle of this branch's history (`backup-YYYY-MM`).
