# Runbook

## The 10-minute routine
1. Phone or PC: open the dashboard (https://poetac.github.io/wowgold/) or read the 7:00 Discord brief.
2. At the auction house: `/gl` opens the same plan in game (it also pops up when you open the AH).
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
event studies after an event, forecast bias, paper-trade hit rates, goods that trade every day and are not on the
list (the scouting report: goods only, one finding per kind of item, a name asked once), reagents
that should inherit a demand tag, items near their Black Market cap, unconfirmed calendar dates, item names that
don't exist in Forever). Each finding shows evidence and the exact config change. You decide.

**The Forever watch** (`src/wowgold/forever_watch.py`, every run since Dec 5, 2026) looks for what Classic never had
or what Forever changed, so the Classic-era list and priors don't miss it: Forever-only goods trading 5g a day or
more and not on the list (read from the daily rows, which cover every item; unnamed ones listed by id),
first listings (a curated good listed for the first time, such as the raid materials after Dec 9, and new Forever
goods), tradeable items added by a new client build (datamined, from wago.tools), curated names whose Classic item
Forever renamed (the line may describe the wrong item), and a Forever test build on wago.tools. Its memory is
`state/forever_watch.json` on the data branch. A session that runs a research update also reads the news for
Forever-only items and changes and files them as external findings (step 3).

**The drift check** (`src/wowgold/tag_drift.py`, test D1 of research/AGENDA.md, every run since Dec 5, 2026) scores each
tag's `lifecycle_drift_per_week` against what its goods did on the seven houses, against the market index and net of
the event priors. It raises a finding only when the agenda's bar is met (10+ market days, 6+ of 7 houses, 2%+ a week);
a tag an event moved in the window gets a finding with no patch.

**Stated tests a Sunday session also reads** (research/AGENDA.md has each one's rule; no scheduled task names them):
C2, how fast the raid run-up fades, each Sunday from Dec 20, its final reading Feb 1; LC3, the spending index
(`research/studies/server_lifecycle.py --index`), each Sunday. Write each reading into the agenda's Log.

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
   raid mechanics and resistances, profession changes, ban waves). Check every Forever watch finding: give the
   Forever-only goods real tags, say what a new build's items are for, fix a curated line whose Classic item was
   renamed, and add what the news says Forever changed against Classic (recipes, merchants, drop sources, XP, gold)
   to `research/history/forever.md`. Write findings to a YAML list with `title, summary,
   evidence, confidence, impact, patch[]` and re-run with `--external that.yaml` (one update file per session).
4. Ask the owner which to incorporate (AskUserQuestion, multiSelect, ≤4 per question; group if more).
5. `wowgold research apply --accept ... --reason "session YYYY-MM-DD"`; `pytest -q`; commit; push.
6. Note the outcome in `docs/STATUS.md`.

## Bets
- Suggestions (best + wild) are on the dashboard, in Discord and in `/gl`. Buying a suggested item within 72 hours
  auto-links it as a play-money bet (needs the addon sync).
- Record anything else by hand: `wowgold bet add --item "Small Flame Sac" --qty 40 --entry 6s --target 9s
  --by 2026-12-08 --thesis "..."` (or edit `ledger/bets.yaml` on GitHub). When it closes, set `status: closed`,
  `exit_price`, and a one-line `lesson`.
- **He decides to sell a wager before its date:** add its wager id to `ledger/exits.yaml` with the day and his
  words. The plan then lists the units to sell at today's posting price (what that nets against what he paid, and
  what waiting out a dip is worth when the lowest listing sits well under its usual level) and no card holds them.
  The line stays as the record once the units are sold; remove it only if he changes his mind.
- Play money: 5g, at most 1g per bet, at most 25% in wild bets. Graduating to bigger sizes is a research decision
  once the paper track record is positive over 30+ closed bets.

## Troubleshooting
| Symptom | Look at | Usual fix |
|---|---|---|
| Dashboard says prices are hours old | Status tab (coverage line); `wowgold health`; Actions > watch | The watch on GitHub starts the collector every hour, and the Mac or PC while awake (see Scheduling, docs/ALWAYS-ON.md): start `watch` by hand if none is running; otherwise Blizzard's feed paused (wait) or a secret expired (recreate the client) |
| Discord: "The collector failed" | the run linked in the message | Fix the step; a broken config says so in `state/health.json` (`fatal`) and `wowgold config check` |
| `collect` red at "Deploy dashboard" | Settings → Pages | Source must be "GitHub Actions" |
| `collect` red at "Analyze" | `state/health.json` on the data branch (errors list) | Fix the step; the others still ran, and the snapshot was committed before it |
| "site incomplete: not deploying it" | the "Check the site" step | Something failed while building the site; the last good dashboard stays up |
| A house is `suspect` | `state/collect_report.json` | Blizzard returned a half-empty snapshot; it's skipped until it looks normal (3 snapshots in a row = the new normal) |
| "Data file X is N MB" | `health.json: large_files` | Rotate that file (monthly files, or gzip) before 90 MB, when commits stop |
| API shape changed | errors mention KeyError/404 in collect | Update `blizzard.py`/`snapshot.parse_auctions`; check docs/API_NOTES.md sources |
| No inventory on the dashboard | `_forever_/WowGoldSync/sync.log` | Token missing (Keychain), agent not loaded (`install-agent.sh`), addon disabled |
| Addon errors in game | `/gl debug`, BugSack | Forever API differences; the mock in `tests/test_addon.py` shows what we assume |
| Plan empty | Status tab | No snapshot yet, or nothing clears the 15% bar (that's fine) |

## Scheduling
GitHub's own schedule almost never fires for this repository (three scheduled runs in all by the evening of Nov 28:
`collect` once, `discord` twice), so the Mac sync is the heartbeat: while the Mac is awake it starts `collect` about
every 15 minutes and Nixxle about every 5. While it sleeps, nothing runs: no snapshots (Blizzard keeps only the
current one, so those hours are gone), no Discord answers.
- **The night watch (built Dec 14, around the clock since the evening of Dec 14):** one `watch.yml` run is always
  alive. It rests while the owner's computer ticks and starts collect and Nixxle when it goes quiet; each 5 h 30 min
  window hands over to the next, and the Mac's collect ticks and GitHub's scheduled runs restart it if the chain
  breaks (docs/ALWAYS-ON.md "the watch around the clock"). Off switch: repository variable `WATCH_RELAY=off`.
- **Owner, 2 minutes (unlikely to help):** GitHub ties a schedule to whoever last edited it. (Dec 14: every scheduled
  run so far ran as `poetac`, so the bot account is probably not the cause.) On github.com (desktop site): open `.github/workflows/collect.yml`, click the pencil,
  change the cron line `"4,24,44 * * * *"` to `"5,25,45 * * * *"`, commit to main. Do the same in `discord.yml`
  (`"*/5 * * * *"` → `"1-59/5 * * * *"`). If Actions then shows runs with the event "schedule" within an hour or two,
  collection no longer needs the Mac.
- **The outside tick (the fix that doesn't depend on GitHub's schedule): docs/ALWAYS-ON.md.** A scheduler outside
  GitHub (cron-job.org, or the Cloudflare Worker in `ops/cloudflare/`) starts `tick.yml` every 10 minutes with a token
  that has only **Actions: read and write**; the tick starts `collect` when Blizzard can have a new snapshot and none
  is waiting, and Nixxle (with its health check) unless one is waiting or just ran (`src/wowgold/tick.py`). Extra
  ticks start nothing, so the Mac's heartbeat and the outside tick run side by side.
- **What Nixxle watches:** every Nixxle run ends with `wowgold health` (`src/wowgold/health.py`): the newest
  snapshot's age, missed hours per market day (from the primary house's hourly files), the last analysis, the last
  Mac tick and outside tick (from the runs' titles), and each workflow's failing streak (from the Actions API).
  Discord hears each problem once: "no snapshot for 4 hours" (`alerts.stale_hours`) while 2 hours remain before the
  gap passes 6 hours and its sales are lost (saying whether runs are still being started: then the collector or
  Blizzard is stuck, not the Mac), "collection is back" when it ends, a workflow failing 3 runs in a row, and "the
  outside tick stopped" after an hour without one. It also says once that the Hardcore houses have opened (docs/DATA.md
  "The Hardcore watch"). It runs whenever Nixxle runs and the webhook is set, even with the
  bot off. Without the outside tick, a gap while the Mac sleeps is seen only by GitHub's rare scheduled runs or by
  the outside check below.
  Run it by hand on a data checkout: `WOWGOLD_DATA=datastore wowgold health` (`--json`, `--strict` exits 1 on an alert).
- **Know when it stops (optional):** create a check at healthchecks.io (free) with a 1-hour period and 1-hour grace,
  put its ping URL in the repository secret `HEALTHCHECK_URL`; a collect run pings it while house 114's newest
  snapshot is under 75 minutes old (since Dec 15), and the service emails you (or posts to Discord) when the pings
  stop: no fresh prices for about 2 hours, whatever the cause (docs/ALWAYS-ON.md, Dec 15).

## Weekly forecast backtest
`.github/workflows/forecast-backtest.yml` (Wednesdays 11:47 UTC when GitHub's schedule fires; by hand: Actions ->
forecast-backtest -> Run workflow, mode both / dev / forward). It downloads every `archive-YYYY-MM` release's
`h<house>_<day>.csv.gz` into the runner's temp directory and runs `research/forecast/weekly.py` twice: the development
houses (111 113 116 117 120) at +6 h to +7 d, then `--forward`, the frozen models on houses 114 and 124 for the market
days after their freeze only (`research/forecast/frozen.json`; each day scored once, `weekly/forward.json`). It commits
`research/forecast/weekly/` to main and nothing else. A scheduled or `repository_dispatch` (`forecast-backtest`) run
skips itself when a dev report from the last 7 days exists (the next run lands on the same weekday), or when a run
failed today or yesterday (`weekly/failed.json`, written by the failed run, cleared by the next dev report: the daily
dispatch then retries every other day, not every day), and so does a manual run unless "force" is ticked. The Mac
heartbeat starts it once a day (`tick forecast-backtest`, after `mac/install.sh` is run again) and the skip keeps it
weekly.
- What a run writes goes to a stage directory first (`--stage`); `weekly.py merge-stage` records it in
  `research/forecast/weekly/` just before the push and is also the push's regenerate command (`commit-push.sh -r`)
  when main moved, so a forward day counts as scored only once its entry is on main.
- The token (`GH_TOKEN`) is given only to the download and push steps; the checkout keeps no credentials, and a
  downloaded archive that decompresses past 512 MB is skipped (an archive day is ~18 MB).
- The forward test runs the frozen commit's own code and settings (its `tracking.history_days_for_signals`, which
  windows the market view as well as the forecasters' history), one holdout house after the other, on the archives
  cut to the tracked items in a scratch directory (same rows; peak memory no longer grows with every item of every
  day). The frozen commit is fetched through its pull request's head (`ref` in `frozen.json`: #17 was squash-merged,
  so a1ec8319 is not on main) and must have the recorded `tree`; the extracted `src/` and `config/` are hashed against
  it before anything runs.
- Locally: `python -I research/forecast/weekly.py --archives <dir of archive files> --data <copy of the data branch>`
  (add `--forward` for the forward test; `--download <new empty dir>` with GH_TOKEN fetches the archives first).
- A new frozen model: a new entry in `frozen.json` (name, forecasters, commit, `ref` = the PR head that keeps it,
  `tree` = `git rev-parse <commit>^{tree}`, freeze date) after its exam; never edit an entry's model, and never pass
  the holdout houses to a dev run.

## Maintenance
- **Data branch size and history**: bounded by retention (docs/DATA.md "Retention"): hourly rows leave git after 30
  days, release-archive assets are deleted after 30, finished months are gzipped, and the collect job squashes the
  branch's history once a week (`.github/scripts/squash-data.sh weekly`, after a derived-data backup). A squash
  skips when the branch moved meanwhile (a Mac sync commit) and the next run tries again. `-n` prints what it would do.
- **Restore the data branch**: the full procedure is docs/RECOVERY.md "Restore the data branch" (only after checking
  with the owner: it replaces the branch). In short: stop the writers, clone the newest `derived-YYYY-MM-DD.bundle`
  (`git clone -b backup-derived <bundle> restored`), download the `archive-YYYY-MM` files and run
  `WOWGOLD_DATA=$PWD/restored wowgold restore --archives arch` (the last 30 days of hourly rows, daily rows and
  order-book shapes the bundle lacks), carry over the broken branch's newer log lines, then push with a lease.
- **Check what the sales estimate rests on**: each market day's first two raw snapshots are in the `raw-YYYY-MM`
  release (from the day that starts Nov 29, 2026 10:00 UTC). `gh release download raw-2026-11 --pattern '*114_2026-11-29*'
  -D raw`, then `wowgold sales-check --first raw/raw114_2026-11-29.csv.gz --second raw/rawb114_2026-11-29.csv.gz`:
  the units counted as sold, how many are certain (taken from a listing still there), how many left as whole
  listings and in what sizes, and how many of those look like a cancel and repost at another price. Nothing in it
  knows the truth (the API reports no sale); it shows how much of the number is beyond doubt. `--json` for a study.
- **Repair daily rows** (a bug, a schema change): `gh release download archive-2026-11 --pattern 'h114_*' -D arch`,
  then `wowgold rebuild-daily --house 114 --from arch [--days 2026-11-27]` on a checkout of the data branch; commit.
- **Dependencies**: Dependabot opens PRs. By hand: `uv pip compile requirements/base.in --python-version 3.12
  --generate-hashes -o requirements/base.txt` (and `dev.in` → `dev.txt`), then `pytest -q` with the new locks.
- **Config changes**: `wowgold config check` loads every config file the way the pipeline does; CI and every bot
  commit run it.
- **A shopping list**: `config/shopping.yaml` (a name, the day he needs it, the items and how many). `wowgold config
  check` refuses a list it cannot read and notes a name the item data does not know (a note, never a failure:
  Forever renamed some goods); the run leaves a broken list out and keeps going. Its page is `#shopping`.
- **New Forever patch**: add the event to `config/calendar.yaml` (or accept the research finding), add new items to
  `config/universe.yaml` with tags, and check `docs/API_NOTES.md` still holds.
- **Hardcore launch**: nothing to do by hand. The Hardcore watch (`game.houses.watch`; docs/DATA.md "The Hardcore
  watch") notices the opening, collects 115, 112 and 118 from that hour, says so once on Discord, and the next
  research update proposes the date for the calendar. Keep the opened houses in `watch`: moving one to `hourly` would
  pool it into the analysis. `watch: []` turns the watch off and stops collecting them.
- Tests: `pytest -q`. The addon test runs the addon in a mocked WoW API; update the mock when the addon uses new APIs.
