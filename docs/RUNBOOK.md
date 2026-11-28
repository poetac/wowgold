# Runbook

## The 10-minute routine
1. Phone or PC: open the dashboard (https://poetac.github.io/wowgold/) or read the 7:00 Discord brief.
2. At the auction house: `/wg` opens the same plan in game (it also pops up when you open the AH).
   Click a row to search it. Tick items off on the dashboard as you go (the checklist remembers for the day).
3. **Sell list first** (it frees gold), then **buy list** (play money only), then cooldowns.
4. Posting: match the lowest price instead of undercutting; at equal prices Forever sells the newest listing first.
5. Log out or `/reload` when done: the sync uploads what happened and the plan updates within ~20 minutes.

## Alerts (Discord)
| Alert | What to do |
|---|---|
| Listed under vendor price | Buy the cheap units and vendor them. Risk-free. |
| Above the Black Market fixed price | Buy from Mister Graphed (Powderfuse Port, Riverglades) and list under the AH price. |
| Crashed to X% of its 7-day median | Buy the cheap layer if it's liquid, relist near the median. Skip if supply also surged (a dump). |
| Spiked to Nx its median | Sell what you hold into it, don't buy. |
| Supply fell / jumped | Hold or raise your price / sell early or wait to buy. |
| Whole market moved | Usually a ban wave or hotfix. Check news; consider a research update. |
| Sell target hit | List your bet's quantity at the target. |

## Market research update
**What it is:** a list of findings where the market disagreed with our assumptions (run-ups ahead or behind plan,
event studies after an event, forecast bias, paper-trade hit rates, heavily traded items we don't track, reagents
that should inherit a demand tag, items near their Black Market cap, unconfirmed calendar dates, item names that
don't exist in Forever). Each finding shows evidence and the exact config change. You decide.

**Trigger it**
- Automatic: Sundays 16:17 UTC.
- On demand: GitHub → Actions → `research` → Run workflow (works in the GitHub mobile app). Or the Research tab's button.
- In a Claude session: "run a market research update". The session also researches the web (patch notes, hotfixes,
  datamined raid mechanics, news) and adds those as findings.

**Decide**
- GitHub: open the `research-update` issue, tick the findings to incorporate, **close the issue**. Unticked = ignored.
  The `research-apply` workflow patches `config/`, logs every decision in `research/decisions.jsonl`, and comments.
- Claude session: the session asks you (multi-select), then runs
  `wowgold research apply --update <file> --accept R...,R... --reason "..."` and commits.

**Session procedure (for Claude)**
1. `git fetch origin data && git worktree add datastore origin/data` (or pull it); `export WOWGOLD_DATA=$PWD/datastore`.
2. `wowgold research run --trigger session` → read the new file in `research/updates/`.
3. Web research for anything the data can't see (Blizzard news, hotfix notes, Wowhead/Warcraft Wiki for Forever,
   raid mechanics and resistances, profession changes, ban waves). Write findings to a YAML list with `title, summary,
   evidence, confidence, impact, patch[]` and re-run with `--external that.yaml` (one update file per session).
4. Ask the owner which to incorporate (AskUserQuestion, multiSelect, ≤4 per question; group if more).
5. `wowgold research apply --accept ... --reason "session YYYY-MM-DD"`; `pytest -q`; commit; push.
6. Note the outcome in `docs/STATUS.md`.

## Bets
- Suggestions (best + wild) are on the dashboard, in Discord and in `/wg`. Buying a suggested item within 72 hours
  auto-links it as a play-money bet (needs the addon sync).
- Record anything else by hand: `wowgold bet add --item "Small Flame Sac" --qty 40 --entry 6s --target 9s
  --by 2026-12-08 --thesis "..."` (or edit `ledger/bets.yaml` on GitHub). When it closes, set `status: closed`,
  `exit_price`, and a one-line `lesson`.
- Play money: 5g, at most 1g per bet, at most 25% in wild bets. Graduating to bigger sizes is a research decision
  once the paper track record is positive over 30+ closed bets.

## Troubleshooting
| Symptom | Look at | Usual fix |
|---|---|---|
| Dashboard says prices are hours old | Actions → collect runs; Status tab | Blizzard's feed paused (wait), or a secret expired (recreate the client) |
| `collect` red at "Deploy dashboard" | Settings → Pages | Source must be "GitHub Actions" |
| `collect` red at "Run pipeline" | `state/health.json` on the data branch (errors list) | Fix the step; the others still ran |
| API shape changed | errors mention KeyError/404 in collect | Update `blizzard.py`/`snapshot.parse_auctions`; check docs/API_NOTES.md sources |
| No inventory on the dashboard | `_forever_/WowGoldSync/sync.log` | Token missing (Keychain), agent not loaded (`install-agent.sh`), addon disabled |
| Addon errors in game | `/wg debug`, BugSack | Forever API differences; the mock in `tests/test_addon.py` shows what we assume |
| Plan empty | Status tab | No snapshot yet, or nothing clears the 15% bar (that's fine) |

## Maintenance
- **Data branch size**: hourly files grow ~1 MB/day compressed. Once a year, move hourly files older than a year into
  release assets (they are already archived there daily) and squash the data branch (`git checkout --orphan`), keeping
  `daily/`, `static/`, `ledger/`, `learn/` and `state/`.
- **New Forever patch**: add the event to `config/calendar.yaml` (or accept the research finding), add new items to
  `config/universe.yaml` with tags, and check `docs/API_NOTES.md` still holds.
- **Hardcore launch**: add houses 115/118 to `game.houses.daily_only` (or hourly) to study a fresh economy launch.
- Tests: `pytest -q`. The addon test runs the addon in a mocked WoW API; update the mock when the addon uses new APIs.
