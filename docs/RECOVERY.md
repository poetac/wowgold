# Recovery: what survives the loss of the data branch, and how to bring it back

Written Dec 2, 2026, after measuring the repository (branches, releases, Actions runs) read-only. The `data` branch is
where almost all of the project's state lives. This page says what is on it, where else each part exists, what a loss
would cost, and the tested way back. The restore is exercised end to end by `tests/test_recovery.py`.

## Where each kind of data lives

| What | Where it lives | Other copies | Rebuildable? |
|---|---|---|---|
| Code, config, research decisions (`research/decisions.jsonl`), `ledger/bets.yaml`, `placed_terms.yaml`, `exits.yaml` | `main` | every clone of `main` | yes: it is ordinary git |
| Hourly rows of the tracked items (`hourly/`, 30 days) | data branch | `archive-YYYY-MM` releases (every item, every house, 30 days) | yes: `wowgold restore` |
| Daily rows (`daily/`, kept for good) | data branch | backup bundles; the last 30 days also from the archive releases | yes for the last 30 days; older days only from a bundle |
| Gear watch days (`gear/daily/`) | data branch | backup bundles | no (the archives keep no random suffix) |
| Gear watch hourly rows (`gear/hourly/`) | data branch, 30 days | none | no |
| Order-book shape (`learn/book/`), weekly intraday profile (`learn/intraday/`) | data branch | backup bundles; the last 30 days from the archives | yes for the last 30 days |
| Forecasts and their scores, the paper record, the odds log, the Arena (`learn/`, `arena/`) | data branch | backup bundles only | **no**: a forecast made again today would know the answer |
| The owner's decisions: wager Place/Skip (`ledger/wager_decisions.jsonl`), the inbox (`inbox/`), bug reports | data branch | backup bundles only | **no** |
| The owner's purchases, sales and catches (`ledger/events/`, `autobets.jsonl`) | data branch | backup bundles; the addon's own log on the Mac (the last 6,000 lines) | partly: the next sync re-reads what the addon's log still holds |
| The addon upload (`sync/acct-*/WowGold.lua`) | data branch (the private sync repository once it is set up) | the Mac's SavedVariables | yes: the Mac uploads it again at its next change |
| Auctionator scans | `sync-auctionator` release | the Mac | yes |
| Raw auction lists (`raw-YYYY-MM`), all-items hourly files (`archive-YYYY-MM`) | releases, 30 days | none | no, by design (below) |
| The run cache (previous snapshot, today's archive) | Actions cache | none | it refills itself: the first run after a loss has no sales diff for one hour |

The rows marked **no** are the reason the backups exist. They are the owner's record of what he decided and what the
forecasts said before the outcome was known, and nothing else holds them.

## What the backups are

`.github/scripts/squash-data.sh` makes a backup: a git bundle of one commit holding the data branch's tree without
`hourly/` (derived data only, so it can be kept longer than 30 days), attached to the `backup-YYYY-MM` release as
`derived-YYYY-MM-DD.bundle`. Three things make one:
- the weekly history squash in the collect job, just before it replaces the branch's history;
- since Dec 2, the collect job's **Daily backup** step: once a day (one API call per run when today's bundle is
  already there);
- `backup.yml`, by hand or on the 2nd of each month (GitHub's own schedule rarely fires for this repository, so the
  daily step is the one to count on).

Kept: the last 7 days' bundles and the newest bundle of each of the last 6 months.

## The Mac's copy

Every copy above lives on GitHub. Since Dec 2 the Mac sync (`mac/wowgold-sync.sh`, step 3) also keeps the newest
bundle on the owner's Mac, so the derived data survives losing the repository or the account:
- **Where:** `backups/` beside the sync, that is `<World of Warcraft>/_forever_/WowGoldSync/backups/` (the folder
  `install.sh` reports; a `BACKUP_DIR="..."` line in `WowGoldSync/config` moves it, and `BACKUP_KEEP=` changes the
  count: a re-run of `install.sh` rewrites that file, so add them again after one). It holds the newest 4
  `derived-YYYY-MM-DD.bundle` files, a few MB each now.
- **When:** at most once a week (`state/backup.time`), while the Mac is awake and online. It lists the public
  repository's releases without a token, picks the newest `derived-*.bundle` across the `backup-*` releases, and
  downloads it into the run's private folder. It is kept only if its size is the one GitHub states, it starts like a
  git bundle, and, where git is installed (the command line tools), `git bundle verify` and a fetch into a scratch
  repository accept every object. Then it is renamed into the folder and the oldest beyond four are removed. One log
  line (`sync.log`, "backup copy: ..."). A failure is logged and tried again an hour later; it runs after
  everything else, so it never holds up the uploads or the data file.
- **Restore from it:** in step 3 below, use the Mac's newest file instead of the release:
  `git clone -b backup-derived "<...>/WowGoldSync/backups/derived-YYYY-MM-DD.bundle" restored`. If GitHub itself is
  gone, the archives of step 4 are gone with it: skip steps 4 and 5 (the restored tree has no hourly rows; the
  collector refills them from its next snapshot) and push the restored branch to the new repository.

What was found on Dec 2:
- One backup existed: `derived-2026-11-28.bundle` (2.7 MB), made by the first squash on Nov 28. The next squash was
  due Dec 5, so a loss on Dec 4 would have cost six days of decisions, forecasts and paper record.
- `backup.yml` had never run (no runs at all; its first scheduled day, Dec 2, did not fire). It would also have
  failed: its runner has no git identity, and `git commit-tree` refuses to guess one on a runner. The script now
  supplies the bot's identity when none is configured; the test runs the backup with identity guessing turned off.
- With the daily step a lost branch costs at most a day of the rows marked **no** above.

## The 30-day archive: what disappears on purpose

The owner decided on Nov 28 to keep raw rows on a rolling 30 days, history included (Blizzard's API terms §2.18;
docs/DATA.md "Retention"). After 30 days these are gone everywhere, and that is intended:
- every item's hourly rows on every house (`archive-YYYY-MM`), and the tracked items' hourly rows (`hourly/`);
- the raw auction lists (`raw-YYYY-MM`: the first two snapshots of each market day, for `wowgold sales-check`);
- git history older than about a week (the weekly squash).

What is computed from them is kept for good: daily rows of every item on every house, the primary house's order-book
shape and weekly intraday profile, flips, buyout-and-relist events, forecasts and scores. Two consequences to know:
- the order-book shape and the intraday profile are kept for the **primary house's tracked items only**; for other
  houses and other items only the daily rows outlive the 30 days;
- any study or rebuild that needs raw rows has to run within 30 days of the market day it reads. `rebuild-daily` and
  `restore` can repair a day only while its archive file is on the release.

`tests/test_ops.py::test_weekly_squash_drops_history_and_backs_up_only_derived_data` checks that the squash keeps
the whole current tree (derived and the recent hourly rows), drops the history, and that the backup holds the derived
data without `hourly/`.

## The squash tripwire

A squash deletes the history that holds every earlier version of the tree. If a bug emptied `daily/`, or the branch
were pushed over with an older tree, the next squash would make that permanent in git (only the bundles would be
left). Since Dec 2 the squash records how many files the kept-for-good folders hold (`daily/ ledger/ learn/ arena/
inbox/`, in `state/maintenance.json: derived_files`) and refuses to run when there are a tenth fewer than at the last
squash. The collect job then posts a health message to Discord (at most once a day). Nothing is deleted while it
refuses; someone looks, restores or explains, and the squash resumes when the count is back (or after
`derived_files` is lowered by hand with a note in the commit saying why).

## Size and growth

Measured Dec 2, 07:00 UTC, four days after the first squash:
- the working tree is 43 MB (17 MB on Nov 28): daily rows grow about 3 MB a day across the seven houses, the
  learning record about 1.4 MB a day (forecasts 1.1 MB), hourly rows about 2 MB a day until the 30-day window fills
  (more since every house went hourly on Dec 2);
- the branch's history since the squash is 3,302 commits, 23 MB packed;
- GitHub reports the repository at 21 MB (its figure lags).

Projection at today's rate: the tree peaks near 300 to 350 MB at a month's end (a month of plain daily rows, 30 days
of hourly rows, a month of plain forecasts) and drops when the month is gzipped on the 3rd. What stays for good
grows about 40 MB a month (gzipped daily rows of seven houses, about 35 MB; forecasts and scores a few MB), so about
half a gigabyte a year. GitHub asks repositories to stay under 1 GB and strongly under 5 GB: at this rate 1 GB comes
in roughly two years, before then the old daily months may move to releases.

Guards: `storage_guard` warns at 40 MB for one file and refuses to commit at 90 MB (GitHub refuses 100 MB). Since
Dec 2 it also warns (Discord, once a week) when the whole tree passes 600 MB. One file to watch: a month of forecasts
(`learn/forecasts/YYYY-MM.jsonl`) reaches about 34 MB at the current 4,600 rows a day, close to the 40 MB warning.
Since Dec 2 a finished month is gzipped on the 3rd of the next (`YYYY-MM.jsonl.gz`, like daily rows; every reader
takes both forms), so only the current month is plain. That month alone still nears the warning by its 31st: if the
forecast set grows by about a sixth (5,400 rows a day), the current month should rotate twice a month.

## Restore the data branch

Do this only with the owner's OK: step 7 replaces the branch.

1. **Stop the writers.** Actions: disable `collect`, `discord`, `research` and `research-apply` (each workflow's
   "..." menu, Disable workflow), so nothing commits over the branch while it is being repaired. The Mac sync may go on
   uploading: its files are put back in step 8.
2. **Keep what the broken branch still has.** `git fetch origin data && git branch broken origin/data`. Even a broken
   branch may hold decisions and events newer than the backup.
3. **Get the newest backup.** `gh release list --limit 20 | grep backup-`, then
   `gh release download backup-YYYY-MM --pattern 'derived-*.bundle' -D bk` and pick the newest file;
   `git clone -b backup-derived bk/derived-YYYY-MM-DD.bundle restored`.
4. **Get the archives** of the last 30 days (this month's and last month's releases):
   `mkdir arch && gh release download archive-YYYY-MM --pattern 'h*_*.csv.gz' -D arch` (repeat for the other month).
5. **Refill what the archives can rebuild.** In the repository with the package installed:
   `WOWGOLD_DATA=$PWD/restored wowgold restore --archives arch --dry-run`, read the report, then the same without
   `--dry-run`. It brings back the tracked items' hourly rows of the last 30 days, the daily rows of every archived
   day the backup lacks, and the primary house's order-book shapes and weekly intraday profiles where missing. It never
   replaces a row that is there, so it can be run again safely; it refuses archive files it cannot read (a failed
   download) before writing anything. Its report ends with what it cannot bring back.
6. **Carry over the append-only logs from the broken branch.** For each of `ledger/events/*.jsonl`,
   `ledger/wager_decisions.jsonl`, `ledger/autobets.jsonl`, `inbox/*.jsonl`, `learn/*/*.jsonl` that `broken` has, add
   the lines the restored file lacks (`git show broken:<path>` and keep the restored file's lines first; these files
   merge by union on the branch anyway). A closed month of forecasts is `learn/forecasts*/YYYY-MM.jsonl.gz`: compare
   it decompressed (`git show broken:<path> | gunzip`) and write it back gzipped. Skip anything that looks damaged: that is what went wrong.
7. **Put it back.** In `restored`: `git add -A && git commit -m "data: restored from derived-YYYY-MM-DD and the
   archives"`, then `git push --force-with-lease=data:<sha of broken> <repo url> HEAD:data`.
8. **Re-enable the workflows**, then let the Mac upload once: play and `/reload` (the sync uploads only when
   SavedVariables change). The next collect run re-reads the addon's log; its events are de-duplicated by key, so
   events the backup already had are not doubled.
9. **Check**: `wowgold run --no-collect` on a checkout of the restored branch reports no step errors; the dashboard's
   Status page shows the snapshots coming in again. The first run after a restore has no sales diff for one hour (the
   run cache's previous snapshot may be older than the branch); that is expected.

A repair of rows that are there but wrong (a bug, a schema change) is `wowgold rebuild-daily` (docs/RUNBOOK.md), not
this procedure.

## For the owner to decide

- **A copy outside GitHub.** Decided and built Dec 2: "The Mac's copy" above. Four bundles is about 10 MB now and
  grows with the derived data (up to about 2 GB for four bundles a year from now).
- **The kept-for-good order-book and intraday data cover only the primary house's tracked items.** Widening it
  (another house, more items) costs space and needs a research update; once 30 days pass, what was not kept is gone.
