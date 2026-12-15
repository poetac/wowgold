# Always on: an outside tick that keeps collecting while the Mac sleeps

## Why
Blizzard keeps only the current auction snapshot and replaces it once an hour, at a fixed minute (:26 until Dec 1,
:04 since; it can move again). An hour nobody fetches is gone for good. The sales estimate compares two snapshots in a
row and gives up when they are more than 6 hours apart, so one long hole also loses the sales of the whole hole.

Something has to start the `collect` workflow every hour. GitHub's own schedule almost never fires for this repository
(docs/RUNBOOK.md "Scheduling"), so the owner's Mac does it while it is awake. While it sleeps nothing runs: on Dec 1 a
7-hour night lost 7 of the market day's 24 snapshots and their sales.

The fix is a scheduler outside GitHub that knocks every 10 minutes. Everything on GitHub's side is built; what is left
is one token and one scheduler job, about 10 minutes of clicking.

## Dec 14, 2026: why the nights are lost, and the night watch
**Measured** (Actions API, all 5,851 runs since Nov 27; primary house 114's hourly files on the data branch):
- GitHub's schedule does fire, but about 4 times a day for the whole repository instead of 360: 33 scheduled
  `collect` runs in 16 days (about 2 a day against the 72 that `4,24,44 * * * *` asks for, 2.9%) and 33 scheduled
  `discord` runs (about 2 a day against 288). Gaps between scheduled runs: median 4.6 h, up to 18 h. The two
  workflows take turns almost strictly (discord, collect, discord, ...), as if the repository got one scheduled run
  at a time. Every one ran on main as `poetac`, so "the schedule belongs to the bot account" (RUNBOOK) is not the
  cause, and the cron minutes are already off the hour (GitHub: "High load times include the start of every hour",
  "some queued jobs may be dropped"). Other repositories report the same thinning in 2026 (a */10 cron: 5 runs of
  76). Nothing in the workflows blocks a scheduled run: no `if:` on the event, no skip, no path filter; the
  data-writer group queues (`queue: max`) and never cancels.
- No `tick` run and no PC-started run exist yet: the outside tick and the PC heartbeat are not set up. 1,111 of the
  1,334 collect runs came from the Mac; they took 299 of the 326 snapshots, the schedule 12.
- Closed market days Nov 28 to Dec 12: 53 of 360 hours lost (15%). Full (20+ hours): 11 of 15; 24 of 24: 3.
  Short: Dec 1 (18: 10-14, 15-17 UTC), Dec 7 (15: 10-12, 19-20, 01-03, 05-07, 08-10), Dec 8 (11: 10-14, 15-16, 22-23,
  02-05, 06-10), Dec 9 (17: 10-13, 05-09). Dec 13 lost 10-16 (a 9.4 h gap, 08:01 to 17:26). The lost hours sit at
  05:00 to 13:00 UTC (39 of 53), the owner's night (22:00 to 06:00 Phoenix), when the Mac sleeps.

**The fix in the repository: the night watch** (`.github/workflows/watch.yml`). Each scheduled collect or Nixxle run
(and the watch's own cron at :17 and :47, one more chance at the schedule) starts it; it asks `tick.py`'s question
every 10 minutes and starts `collect (night watch)` and `discord (night watch)` when due, for up to 5 h 30 min. It
stands down once the owner's computer has started runs in each 20-minute stretch of the last hour (after at least an
hour of watching). One watch runs, one more waits and takes over. It never starts itself and the runs it starts never
start a watch, so there are at most as many watches as GitHub's scheduled runs; no loop. Cost: nothing (standard
runners are free on a public repository); a mostly sleeping job holds one of the 20 concurrent job slots.
**Replayed on Nov 28 to Dec 12** (the real scheduled runs and Mac ticks): about 120 watch hours, 37 of the 53 lost
hours recovered, 15 of 15 days full, 8 of 15 at 24 of 24. Not covered: a night that falls between two scheduled runs
more than about 5.5 h apart, and the minutes before a watch starts.

**What still needs the owner:** the outside tick below (one token, one cron-job.org job, 10 minutes) is the only fix
that does not depend on GitHub's schedule; the watch is a stopgap that leans on the same thin schedule. The PC
heartbeat (`windows/`) would add a second computer awake at other hours.

## Dec 14, 2026 (evening): the watch around the clock
**What happened on market day Dec 13** (Actions API; house 114's hourly files): the Mac's last collect tick was
05:19 UTC (10:19 pm Phoenix) and its next 17:26 UTC. GitHub's schedule fired twice in between (collect at 08:01,
Nixxle at 13:41 UTC), but the night watch was merged only at 04:07 UTC on Dec 14, so those runs started nothing
after them. 10:00 to 15:59 UTC (3 to 9 am Phoenix) had no collect run at all: 18 of 24 hours, on all seven houses
(they share one collector). Nothing failed; nothing ran. With the watch as merged, those two scheduled runs would
have covered the night (replay below), and the night of Dec 14, its first, kept every hour.

**Why the watch alone was not enough:** it stood down once the Mac had ticked for an hour, so after each Mac session
it existed again only when GitHub's thin schedule fired (median gap 4.6 h, up to 18 h). A night that started more
than 5.5 h after a scheduled run, or between two of them, was lost as before.

**The change:** one watch is kept alive all the time.
- While the owner's computer has ticked in each of the last three 20-minute stretches, the watch **rests**: it reads
  the state every 10 minutes and starts nothing (no extra runs while the Mac is awake).
- When the computer goes quiet, the next round (at most about 30 minutes later, inside the hour) starts collect and
  Nixxle when they are due, exactly as before.
- At the end of its 5 h 30 min window it **hands over** to one successor (`watch (relay)`), unless another watch is
  already running or waiting. One retry for a blip.
- **Mending:** every collect run from the owner's computer (about every 15 minutes while awake) and every scheduled
  collect or Nixxle run starts a watch when none is running or waiting (`watch (from a tick)`). So a broken chain
  (a failed handover, a GitHub outage) is mended within 15 minutes of the computer waking, or at the next scheduled
  run.
- **Bounds:** one runs, at most one waits (the group's single pending slot); a watch starts at most one successor;
  the runs it starts never start a watch. **Off switch:** set the repository variable `WATCH_RELAY` to `off`
  (Settings > Secrets and variables > Actions > Variables) and the chain ends at its next handover; Actions > watch >
  Disable workflow stops it at once.
- **Cost:** none in money (standard runners are free on a public repository). It holds one of the 20 concurrent job
  slots, almost all of it asleep, and makes three small API reads every 10 minutes.

**Replayed on market days Nov 28 to Dec 13** (the real Mac ticks and scheduled runs, Blizzard's real snapshot
minute; a snapshot counts as kept if some collect run started within its hour): without a watch 58 of 384 hours lost,
11 of 16 days at 20 hours or more; the watch as it was, 12 lost, 16 of 16 at 20+, 9 at 24; the watch around the
clock, 0 lost by scheduling, 16 of 16 at 24. (Four more real hours were lost to collect runs that started but missed
the snapshot: Dec 1, 7 twice, 8. The replay cannot see those.) Relaying alone, without the restarts from the Mac's
ticks, recovered nothing more on this record: the misses that remained all fell where no watch had been started.

**What it does not cover:** GitHub Actions itself down or refusing to start runs, and a collect run that starts but
fails. The outside tick below is still the only trigger that does not live on GitHub; with the watch around the
clock it is a second line, not the first.

## Dec 15, 2026: the gaps of Dec 7-9, the first-miss alert, the alarm outside GitHub
**Why Dec 7-9 lost hours** (the monthly coach's "12 of 17 days full"): the Mac slept and nothing else started
collect: the night watch did not exist until Dec 14 (above). Nothing failed. Since the watch around the clock
(merged Dec 14, 23:07 UTC) every hour of house 114 was kept: Dec 14 00:30 to Dec 15 14:29 UTC, 39 of 39, with the
watch's own runs taking the Mac's nights (Actions API: relays at 04:41 and 10:13 UTC Dec 15, every run a success).

**Can the lost hours be backfilled? No.** Blizzard's API serves only the current snapshot. The only other source of
those days is the owner's own Auctionator scans, which keep one low/high/quantity per item per day, not hours or
sales; and house 114's daily rows already exist for every one of those days (7,420 to 7,472 items on Dec 7-9, built
from the hours that were kept). What the lost hours carried (intraday prices, the sales count across a hole over 6
hours) is gone.

**Found on the way: the Auctionator import had read nothing since Nov 28.** Auctionator now stores a realm as
chunks (`{serialized = true, "<cbor>", ...}`); the reader took that for an old plain table, so 17 days of uploads
imported no prices and said nothing (`backfill/auctionator/` stopped at Nov 27). Fixed (`auctionator.price_db`), and
an upload whose database yields no daily prices is now a health warning. Today's upload holds Nov 6 to Dec 14 (full
scans on 12 of the 17 days); its next import writes them before Auctionator prunes them at 21 days.

**The first miss is said at once** (`wowgold health`, every Nixxle run):
- "Collection has stopped" at 2 hours without a new snapshot (was 4): one hourly snapshot has been missed.
- A hole between two snapshots of 1.75 hours or more that closed before any such alert ("1 hour of prices missed")
  is said once, the hours named. Blizzard's own minute moved once (1.5 h, Dec 9, of 360 gaps since Nov 28), so a
  shorter gap is not a miss. "Collection is back" now says how many hours were lost.

**The alarm that doesn't live on GitHub.** Nixxle runs on GitHub, started by the same watch and Mac that start
collect: if GitHub stops starting runs, nothing says so. The collect workflow has had a dead-man's switch since
Nov 28 (the `HEALTHCHECK_URL` secret, docs/RUNBOOK.md), never set up. It now pings only while house 114's newest
snapshot is under 75 minutes old, so its silence means "no fresh prices", whatever the cause. To turn it on (owner,
about 5 minutes): healthchecks.io > sign up (free) > Add Check, name `wowgold prices`, Period 1 hour, Grace 1 hour >
copy its ping URL > GitHub: Settings > Secrets and variables > Actions > New repository secret `HEALTHCHECK_URL` =
that URL. Integrations: email is on by default; Discord can be added there. It then emails within about 2 hours of
the last fresh snapshot.

**Also:** a watch whose loop step fails now still hands over (`!cancelled()`); only cancelling it by hand, or
`WATCH_RELAY=off`, ends the chain.

## How it works
1. The scheduler calls GitHub's API: "start the workflow `tick.yml` on main" (a `workflow_dispatch`).
2. `tick` (`.github/workflows/tick.yml`, about 15 seconds) writes nothing and holds no lock. It reads the newest
   snapshot time from the data branch and the waiting runs, and decides (`src/wowgold/tick.py`):
   - start **collect** when Blizzard can have a new snapshot (the newest one is 50 minutes old or more, or a market
     day ended since it) and no collect run is already waiting in the queue;
   - wake **Nixxle** (`discord.yml`: decisions, Discord answers and the health check) unless one is waiting or one
     started in the last 4 minutes.
3. The runs it starts are titled `collect (external tick)` and `discord (external tick)`; the Mac's are titled
   `collect (collect-tick from the Mac)`. The health check reads those titles, so it can tell "the Mac is asleep but
   the outside tick is alive" from "nothing is starting anything".

So extra ticks are cheap and safe: a tick that finds nothing due starts nothing, and however many arrive, at most one
collect run and one Nixxle run wait in the data branch's queue. The Mac's sync keeps working as before; while it is
awake most outside ticks find the work already done. Actions minutes cost nothing on a public repository.

Why the tick doesn't ask Blizzard directly whether the snapshot changed: that question needs the Blizzard client
secret, and the tick is meant to hold no secret at all. The snapshot's own time (Blizzard's Last-Modified, saved on
the data branch by every collection) answers it well enough: a new one cannot exist until an hour after the last.

## Step 1: the token (GitHub, 3 minutes)
The scheduler needs a token that can start a workflow and nothing more. Of GitHub's two "start something" endpoints,
`workflow_dispatch` needs **Actions: write**, while `repository_dispatch` (what the Mac uses) needs **Contents:
write**, which could also push code. So the outside tick uses `workflow_dispatch`, with a token that has only Actions.

On github.com (desktop site): your picture > **Settings** > **Developer settings** > **Personal access tokens** >
**Fine-grained tokens** > **Generate new token**.
- **Token name:** `wowgold outside tick`. **Description:** "cron-job.org starts tick.yml".
- **Resource owner:** poetac. **Expiration:** a custom date a year out (GitHub emails you before it runs out).
- **Repository access:** *Only select repositories* > `poetac/wowgold`.
- **Permissions** > Repository permissions > **Actions: Read and write**. Leave everything else at "No access"
  (GitHub adds *Metadata: Read* by itself; it can't be removed). Contents is not needed.
- **Generate token**, and copy it (it starts with `github_pat_`). GitHub shows it once.

What someone holding this token could do: start, re-run or cancel this repository's workflows (only as they are
written), delete run logs and caches, turn workflows on or off. It can't read secrets, change code or the data branch,
or touch any other repository. If it leaks: delete it on the same page (that stops it at once) and make a new one.

Rotation: when GitHub's expiry email comes (or once a year), generate a new token the same way, paste it into the
scheduler where the old one was, run the job once by hand, and delete the old token.

## Step 2, option A: cron-job.org (recommended, 5 minutes)
Free, nothing to install, and it emails you when calls fail. Sign up at cron-job.org, then **Console** >
**Cronjobs** > **Create cronjob**. (The labels may move a little; the values are what matter.)
- **Common** tab
  - **Title:** `wowgold tick`
  - **URL:** `https://api.github.com/repos/poetac/wowgold/actions/workflows/tick.yml/dispatches`
  - **Execution schedule:** every 10 minutes (*Every 10 minutes*, or custom: minutes `0,10,20,30,40,50`, every hour,
    every day). Blizzard's snapshot then reaches the data branch within about 12 minutes, whatever minute Blizzard
    moves it to. Every 5 minutes also works (Nixxle answers sooner); fewer than every 20 delays snapshots.
- **Advanced** tab
  - **Request method:** `POST`
  - **Headers** (add three):
    `Authorization` = `Bearer github_pat_...` (your token after `Bearer `),
    `Accept` = `application/vnd.github+json`,
    `X-GitHub-Api-Version` = `2022-11-28`
  - **Request body:** `{"ref":"main"}` (exactly this: tick.yml takes no inputs, and any other field is refused with
    422)
  - **Timeout:** 30 seconds is plenty.
- **Notifications** tab: turn on *execution of the cronjob fails* (or "fails N times in a row": 3 is a good number)
  and *the cronjob will be disabled because of too many failures*. cron-job.org disables a job that keeps failing;
  this way you hear about it.
- **Save**, then **Test run**: the answer should be `204` or `200`. A 401 means a wrong or expired token, 403 a token
  without Actions: write, 404 a token that can't see the repository (or tick.yml isn't on main yet), 422 a body
  other than `{"ref":"main"}`.

## Step 2, option B: a Cloudflare Worker (for those who already use Cloudflare)
Also free, runs on Cloudflare's cron, and keeps a log of every call. The code is in `ops/cloudflare/`:
`worker.js` (one POST, the same as above, with one retry when GitHub has a blip) and `wrangler.toml` (the schedule,
every 10 minutes). The token is a Worker secret, never in a file. From a clone, with Node installed:
```
cd ops/cloudflare
npx wrangler login
npx wrangler secret put GITHUB_TOKEN     # paste the token when asked
npx wrangler deploy
```
The Worker has no public URL (`workers_dev = false`) and answers 404 to any web request, so nobody can make it spend
the token. A failed call (an expired token, say) shows as a failed invocation, with the likely cause, under
Workers & Pages > `wowgold-tick` > Logs. Cloudflare doesn't email about failed crons, so the health check below is
the alarm. Test locally: `node --test ops/cloudflare/worker.test.mjs` (pytest runs it too).

## Step 3: check that it works (5 minutes, then the first night)
- **Actions tab:** within 10 minutes the `tick` workflow shows a run titled `tick (external)`. Open it: a notice
  says what was due ("collect: the newest snapshot is 54 minutes old; Nixxle: Nixxle is due"). After a snapshot is
  due, `collect (external tick)` runs follow.
- **The health check** (every Nixxle run, and by hand) now has a line `last outside tick: ... (0.1 h ago)`. By hand,
  on a data checkout:
  ```
  gh api "repos/poetac/wowgold/actions/runs?per_page=100" > runs.json
  gh api "repos/poetac/wowgold/actions/workflows/tick.yml/runs?per_page=5" > tick.json
  WOWGOLD_DATA=datastore wowgold health --runs runs.json --runs tick.json
  ```
- **The real test:** the morning after the Mac slept all night, `wowgold health` (or the Status page) shows the
  market day with 0 hours missed.
- **What Discord says from now on:** if collection stops while the outside tick is alive, the alert says the collector
  or Blizzard's feed is stuck (not "wake your Mac"). If the outside tick itself goes quiet for an hour (an expired
  token, a job the scheduler disabled), you hear it once: "The outside tick stopped". After two days of silence it is
  taken as turned off on purpose and no longer reported.

## Turning it off
- For a while: switch the job off in cron-job.org (the toggle in the job list), or in Cloudflare remove the trigger
  (Workers & Pages > `wowgold-tick` > Settings > Triggers) or run `npx wrangler delete` in `ops/cloudflare`.
- At once, from GitHub alone: Actions > `tick` > `...` > **Disable workflow**. The scheduler's calls are then refused
  (cron-job.org will email that they fail; switch the job off there too).
- For good: also delete the token (Settings > Developer settings > Fine-grained tokens). The Mac's heartbeat goes on
  as before. Discord says "The outside tick stopped" once, about an hour after the last tick.
