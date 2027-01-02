# CLAUDE.md: working on wowgold

Read this first, then `docs/STATUS.md` (where things stand) and `docs/DECISIONS.md` (why they are that way).
`docs/REVIEW-2026-11-28.md` is the reevaluation of Nov 28; it ends with the owner's decisions. Two of them steer
everything: the long-term edge is the point (forecasts, wagers, the Arena and the scoring behind them keep being
built; saving for a goal does not freeze that work), and while a reserve goal is open his gold goes to it (riding
was bought Dec 12, 2026; since Dec 13 the goals are fast leveling and gold making, `docs/DECISIONS.md`).

## What this is
Auction house intelligence for **World of Warcraft: Forever** (Blizzard's Classic+, launched 2026-11-04) for one
player: **poetac**, Horde, **Normal ruleset, US** (auction house id **114**). Main: Undead Priest (Edgarr), Holy and Shadow on
dual spec since Dec 24 (Shadow for questing); Tailoring and Enchanting (he dropped Herbalism Dec 14 and Skinning
Dec 23), Cooking, Fishing, First Aid. Alt: Undead Mage (Glas, 19; Tailoring 126, a Skinning she will drop). Plays on
a Mac laptop (the Windows PC is parked, owner Dec 25). His hours swing week to week with work: 15 logged-in hours on
the priest Dec 14-21, 40.9 Dec 19-25 (Accountant Classic), and 3 to 9 hours a day planned for the week from Dec 25
(owner), much of it AFK with the baby. So a date shows the hours it assumes, and plans use the measured hours
(`hours_from: played` in settings). He fishes on stroller walks. Bought Apprentice Riding on Dec 12, 2026 at level 44. Now: level to 60, then regular raiding with no date
set (owner, Dec 28: "No rush to first raid"; Jan 12 is no longer a deadline), and gold as a long-term goal (`capital.goals`). The Tailoring switch to 230 was done Dec 24 (Mooncloth
every 95 hours); at 60 he wants regular raiding, and PvP as updates firm it up (owner, Dec 25). The gold plan from 53
into raiding is `research/studies/2026-12-25-gold-to-raiding.md` (Tailoring to 300 on the priest; its mage lines are
replaced: see the plan below); the route to 60 is
`research/priest/dungeon-plan-preraid.md`, then `route-53-60.md` for quests. The plan leads with a leveling step and a weekly gold scoreboard.

Goal: a market edge that compounds over years: collect everything, forecast from an event calendar + priors, keep
score of every forecast and bet, and let the owner accept or ignore each proposed change to the assumptions.

## Rules that never change without the owner saying so
1. **Mount first.** Bets never use gold reserved for the next goal in `config/settings.yaml: capital.reserve_goals`.
   Owner, Nov 28: "From now on mount is top priority": the plan keeps pressing for an open reserve goal and is not
   softened. Riding at 40 (riding40) was bought Dec 12; the next reserve goal is whatever settings marks
   `reserve: true` (the epic mount, riding60, is tracked but not reserved: owner, Dec 13).
2. **Play money** (the War Chest, `capital.play_money`) is a fixed carve-out; losing it is acceptable, learning is
   the point, and every suggestion is paper-traded either way. It reopened Dec 12 when riding was bought and grew to
   25g on Dec 14, then was **paused again on Dec 15 until the Tailoring switch** (owner: "lets pause the wager pot and
   push for tailoring faster"). The switch was done Dec 24 (Tailoring 230, the first Mooncloth sold) with 6g in his
   bags, so since Dec 25 it **stays paused until he says so** (`paused_until: warchest_go`): it resumes on
   `goal done warchest_go` (Discord) or `done: true` in settings, and not before.
3. **Never automate game actions.** The addon may show buttons you click: every game action is one click of yours
   and it never acts on its own (owner, Nov 28). Searching and buying stay in Auctionator's windows; the addon itself
   takes no game action (its one, "Sell flips" at a merchant, went with merchant flips on Dec 27). No timers, keystrokes or remote triggers that act without a click, no posting or cancelling,
   nothing against Blizzard's terms. No gold buying advice.
4. **Public by design.** The repo, dashboard and bets are public (owner's choice). Never commit secrets; credentials
   live in GitHub secrets (`BLIZZARD_CLIENT_ID`, `BLIZZARD_CLIENT_SECRET`, `DISCORD_WEBHOOK_URL`) and the Mac Keychain.
5. **Assumptions change only through research updates** (`research/`), with evidence, and the owner decides.
   Hand edits to `config/priors.yaml` / `calendar.yaml` should still be logged in `research/decisions.jsonl`
   (use `wowgold research run --trigger session --external file.yaml` + `apply`).

## Standing decisions of Dec 15, 2026 (read before proposing work)
- **Data analytics first** (owner: "keep pushing to ensure our data analytics is top notch"): measure from his own
  records and the collected houses before building screens; one data-health line on the screens he already reads.
- **Strict forecast fallback** (his tap, "Merge, strict fallback"): a kind of good and horizon whose last 28 days
  of scored forecasts show NO EDGE or HARMS against "no change" shows today's price instead
  (`forecast.scorecard_fallback`).
- **No new addon buttons or in-game features merge until they have been tried in the real client.** Code that only
  reads saved data or the repository is not held by this. Open addon PRs wait for his in-game test. (One exception,
  his word for the night of Dec 25 only: the addon PRs open that night, 152, 158, 161 and 170, merged untested, so
  addon 0.10.0 (0.16.3 since Jan 2, merged on his word; 0.16.3 installed on his Mac Dec 31; 0.13.0 he checked) and Goblin Scout 0.3.2 still need their first in-game check.)
- **War Chest paused until `goal done warchest_go`**, his word (rule 2; the Tailoring switch was done Dec 24).
- **24-hour veto (owner's tap, Dec 18)**: a session applies the findings a research update recommends, and merges its
  own fixes, 24 hours after telling him, unless he says no. Not covered: anything touching the addon's in-game code,
  bets, the War Chest or his gold goals, which still wait for his word.

## The plan as of Dec 28, 2026 (check new advice against this)
His answers on the evening of Dec 28 replaced much of the Dec 25 plan. Where an older doc differs, this wins.
- **Level 60**: no deadline ("No rush to first raid"); the level bar's date is the one date. Dungeons first, Mount Hyjal
  between groups, 3 to 5 runs for a wanted drop, then the next best piece (`research/priest/dungeon-plan-preraid.md`;
  quests and XP in `route-53-60.md`).
- **Gear**: one healing set judged on boss fights, no swaps, Forever guides first (`research/priest/preraid-path.md`).
  Shadow gear only when nobody else needs it. His second spec is decided at 60; PvP waits until raiding settles.
- **Gold**: the cheapest thing for the gain comes first. 5g stays in his bags on top of training money, and no time is
  spent just making gold: quests, dungeons and a Mooncloth cast every 95 hours, every cast sold. Raid potions are bought
  early when cheap; flasks only if a guild asks for them; the epic mount is low priority.
- **Professions**: Enchanting goes to 300 before 60 (owner, Dec 28) by the oil route, about 57g net at Dec 30
  prices: the Jan 1 Mooncloth pays 225 to 276, the Jan 5 one 276 to 300; training at 60 comes from the Jan 9 cast
  (`research/studies/2026-12-25-gold-to-raiding.md`, section 10). Tailoring goes to 300 on the priest as gold allows.
- **The mage**: "Assume we only have him at 20" (owner, Dec 28 6:28 pm Phoenix). No level 35, so no Mooncloth, Arcanite or
  Artisan rank on Glas for now: Legacy trades only, up to 225. Skinning is being dropped (`owner.leaving`): no leather
  farming, no Skinning ranks.
- **At 60**: regular raiding as deep Holy with a relaxed guild on Mon, Thu or Sun nights; Warcraft Logs set up then.
- **Healing ranks only** at the trainer from 54. **Play plans** only when he asks for one. **His buddy's gear** is
  checked only when he asks.
- **Camping**: a camp object needs its profession to place. The priest can place a Fish Bowl, not a Camp Tent.
- **Forever-only systems**: `docs/FOREVER-SYSTEMS.md` lists each one and whether he was told. When a new system or
  an unread guide turns up, say what it does for his characters, or say it is unchecked (owner, Dec 25).

## Where his character data comes from
- `sync/acct-<alias>/WowGold.lua`: Goblin Ledger's SavedVariables (bags, bank, gold, mail, auction log, XP samples,
  turned-in quests, character sheet: gear, talents, reputations, professions and his own recipes, from 0.4.0; from
  0.11.0 the quests he is carrying, the quests done, where he is and his hearthstone, talents of both talent groups,
  Legacy perks, sheet stats, lockouts, his RestedXP guide step and flight points: **`wowgold quests` prints them,
  so route advice starts there**, and it says so when a reading has not synced). Uploaded by
  the Mac sync (launchd) and the PC sync (scheduled task) after he plays; ingested into `ledger/` on the data branch.
- `sync/acct-<alias>/Accountant_Classic.lua` (from Dec 15, GUID lines removed): gold in and out by kind and minutes
  online each hour; `ledger/accountant/`, `ledger/accountant_days.json`, read by `rates.py`.
- Auctionator's database: price history (backfill for Nov 6-27, `backfill/auctionator/`) and his posts.
- RestedXP and Dungeon Journal: read once from his Mac into `config/measured_rates.yaml` (Dec 15), and synced live
  by the addon since 0.9.0 (in his game since Dec 16). The repository's addon is 0.16.3 since Jan 2 (Goblin Scout 0.3.2),
  and his Mac has had that build since Dec 31; a newer one shows only after he runs the installer (`bash mac/install.sh`) and reloads.
- What he tells a session (hours he plays, routes, flight paths): `owner.*` in settings, filed as findings.

## Scheduled work (what runs without anyone)
- **GitHub workflows**: `collect` (hourly snapshots of the seven houses, plan, alerts, dashboard; started by the Mac/PC
  heartbeat, the always-on `watch`, `tick` from outside, and GitHub's thin schedule), `watch` (keeps one watcher
  alive around the clock; off switch `WATCH_RELAY=off`), `tick` (outside heartbeat), `discord` (Nixxle about every 5
  min: commands, decision inbox, health alerts), `research` (Monday fallback for the weekly update), `research-apply`
  (closing a research-update issue applies the ticked findings), `forecast-backtest` (weekly), `backup` (monthly;
  collect backs up daily), `ci`, `probe` and `prune-branches` (by hand only; a session cannot delete branches itself).
- **Scheduled Claude sessions** (each opens its own thread and merges its own PR when CI is green; times Phoenix):
  patch watch (daily 6:41 am), weekly research (Sundays 12:38 pm), weekly factory cards (Tuesdays 10:41 am, does
  nothing before Jan 12, 2027), monthly coach (1st of the month, 1:23 pm, to Dec 2027), and one-offs still ahead:
  research update for the Dec 9 raids (Jan 2), lifecycle scorings (Jan 1, Jan 12, Feb 1, Mar 1), Winter Veil test
  scoring (Jan 7). Done and gone: the daily study (last run Dec 16), the raid unlock study (Dec 16), the leather and
  herb card freeze (Dec 19; merged Dec 25).
- The private lab (`poetac/wowgold-lab`) has no scheduled work since Dec 14; its findings are in its `CONCLUSION.md`.

## Layout
- `src/wowgold/`: Python package (pipeline in `pipeline.py`; module map in `__init__.py` docstring).
- `config/`: settings, universe (curated items + tags), calendar (events), priors (event responses). The "why" is in comments.
- `ledger/bets.yaml`: bets recorded by hand; `ledger/placed_terms.yaml`: the terms of cards placed before clicks
  carried them; `ledger/exits.yaml`: wagers he decided to close early (the plan lists them to sell and stops holding
  them). A real wager is a purchase (its cost: the mail's Amount Paid) plus the card he placed (its terms at the
  click); `ledger.bet_book` is the one source for every screen. `research/`: updates + decision log;
  `research/studies/`: studies of the collected houses (a script and its write-up; derived numbers only, the
  archives are read from a directory outside the repo).
- `addon/WowGold/`: in-game addon (Lua, interface 16001). `mac/`: launchd sync. `windows/`: the same sync as a
  scheduled task (`install-sync.ps1`), and the PC heartbeat. `site/`: dashboard (no build step).
- `.github/workflows/`: collect, research (weekly/on demand), research-apply, ci, discord (Nixxle + the decision
  inbox, docs/DISCORD.md). GitHub's own schedule almost never fires for this repository: the Mac sync is the
  heartbeat (an `addon-sync` repository_dispatch starts collect about every 15 minutes and Nixxle every 5 while the
  Mac is awake). Nothing is collected while it sleeps (docs/RUNBOOK.md "Scheduling").
- **`data` branch**: all collected history and synced addon data (never edit by hand). See `docs/DATA.md`.

## How to work
- **Outside claims are labelled, not passed on as fact** (owner, Dec 21, after a commenter's figure was): a number or
  claim from a guide, video, forum or comment names its source and reads "unchecked" until it is checked against a
  primary source (the game's own tooltip, Wowhead's Forever pages, Blizzard's posts) or our own data. Item and
  spending choices are decided by math on checked numbers (`/mnt/project-files/analysis/priest-stat-weights.py`).
- **Every Forever system gets the question "what does this do for his characters?"** (owner, Dec 25, after camping sat
  in our notes for a month as auction goods): `docs/FOREVER-SYSTEMS.md` lists each system Forever added or changed, what
  it does for the priest and the mage, and whether he was told. Read it before advising; add a row when a new system, an
  unread guide or an item in his bags with no advice turns up, and tell him, even if all you can say is "unchecked".
- **Recipe, vendor and trainer facts were rechecked on Dec 26** (`research/gaps-2026-12-25/`: gold, Tailoring,
  Enchanting, the mage's trades, Legacy points, gear listings). Several "vendor" patterns are drops in Forever. Before
  naming a recipe's source, read `config/professions/*.yaml` (each row carries its Wowhead Forever id) or the pattern's
  own Wowhead Forever page (`sold-by`, `dropped-by`, `taught-by-npc`); gear prices come from `wowgold gear-search`.
- **Advice about the priest starts from `research/priest/README.md`** (owner, Dec 25: "dont rely on classic - forever is
  the game"): the checked reference for both specs (stacking rules, every consumable and gear tooltip, his racial and
  talent spells, corrections to earlier advice). A fact that is not there is unknown in Forever until a Forever tooltip
  (`nether.wowhead.com/forever/tooltip/item|spell/<id>`, through the built-in browser) or his client shows it; add it there.
- **A PR under the 24-hour veto says when its window ends**, and STATUS.md's "Open pull requests" lists it until it
  merges: the session that opened it is often gone when the window passes, so the next session that touches the
  repository checks that list first.
- **Branches and pull requests, never a commit to `main`** (docs/DEVELOPING.md): branch from origin/main, push, open a
  draft PR, squash-merge it when CI is green, delete the branch. Run `git config core.hooksPath .githooks` once per
  clone: the push guard refuses pushes to main/data and runs ruff first. Mac, Windows and WSL setup: docs/DEVELOPING.md.
- `pip install -e ".[dev]"` then `pytest -q` (unit tests + addon-in-mock-WoW + end-to-end self test). Keep it green.
- `wowgold selftest` runs the whole pipeline on a simulated market; `WOWGOLD_KEEP_SELFTEST=1` keeps the output so you
  can serve `.../site` and screenshot it (Playwright + Chrome are usually available).
- Real data: `git fetch origin data && git worktree add datastore origin/data`, then `wowgold run --no-collect`
  analyzes it locally (set `WOWGOLD_DATA=datastore`). The live API needs the owner's client id/secret: run against it
  only in GitHub Actions.
- Prices are integers in **copper**. Dates: a "market day" starts 10:00 UTC. The owner is in America/Phoenix (UTC-7).
- GitHub from a Claude session: the `gh` CLI may not be authenticated, but `curl -H "Authorization: Bearer $GH_TOKEN"
  https://api.github.com/...` works for runs, logs, issues and workflow dispatch.

## Data sources
- The Blizzard API is the price source since Nov 27, 2026: hourly snapshots of 7 houses (docs/DATA.md). Auctionator
  (installed in the owner's client) is the backfill for Nov 6-27 (`backfill/auctionator/`; the Mac sync still
  uploads its file) and the in-game workhorse: use its public `Auctionator.API.v1` in the addon; never rebuild what
  Auctionator does (scan, search, sell, shopping lists).
- The addon's log is the owner's own record: purchases, sales, mail, and each fishing catch with its water.
  Advice about his gathering should be measured from it where it can be, not taken from a guide. Facts he tells
  you about himself (how long he walks, the flight paths he has) are `owner.*` settings: file them as findings.
- History of past launches and Forever's own first weeks: `research/history/` (read `patterns.md` before touching
  priors). Local analysis: copy the data worktree first (`cp -r datastore /tmp/ds`) so test runs don't write paper
  trades or state into the real data branch.

## Procedures
- **Market research update** (owner asks "run a research update"): follow `docs/RUNBOOK.md#market-research-update`.
  Data findings come from `wowgold research run`; add web findings (patch notes, hotfixes, news) as `external`
  findings with exact patches; present them for accept/ignore (AskUserQuestion, multi-select); apply; commit.
- **New bet by hand**: `wowgold bet add --item ... --entry 6s --target 9s --by YYYY-MM-DD --thesis "..."`.
- **End of session**: update `docs/STATUS.md` (done / next / open questions) and append to `docs/DECISIONS.md`.
