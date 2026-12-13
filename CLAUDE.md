# CLAUDE.md: working on wowgold

Read this first, then `docs/STATUS.md` (where things stand) and `docs/DECISIONS.md` (why they are that way).
`docs/REVIEW-2026-11-28.md` is the reevaluation of Nov 28; it ends with the owner's decisions. Two of them steer
everything: the long-term edge is the point (forecasts, wagers, the Arena and the scoring behind them keep being
built; saving for a goal does not freeze that work), and while a reserve goal is open his gold goes to it (riding
was bought Dec 12, 2026; since Dec 13 the goals are fast leveling and gold making, `docs/DECISIONS.md`).

## What this is
Auction house intelligence for **World of Warcraft: Forever** (Blizzard's Classic+, launched 2026-11-04) for one
player: **poetac**, Horde, **Normal ruleset, US** (auction house id **114**). Main: Undead Priest (Herbalism, Skinning,
Cooking, Fishing); alt: Undead Mage (Tailoring). Plays on a Mac and a Windows PC; often has only ~10 minutes a day at the keyboard
(fishes on stroller walks). Bought Apprentice Riding on Dec 12, 2026 at level 44 (his gold fell from 66g to about 1g).
Now (owner, Dec 13): level to 60 fast for the raid week of Jan 12 and make gold overall (`capital.goals`); the plan
leads with a leveling step and a weekly gold scoreboard.

Goal: a market edge that compounds over years: collect everything, forecast from an event calendar + priors, keep
score of every forecast and bet, and let the owner accept or ignore each proposed change to the assumptions.

## Rules that never change without the owner saying so
1. **Mount first.** Bets never use gold reserved for the next goal in `config/settings.yaml: capital.reserve_goals`.
   Owner, Nov 28: "From now on mount is top priority": the plan keeps pressing for an open reserve goal and is not
   softened. Riding at 40 (riding40) was bought Dec 12; the next reserve goal is whatever settings marks
   `reserve: true` (the epic mount, riding60, is tracked but not reserved until the owner says so).
2. **Play money** is a fixed carve-out (`capital.play_money`, 5g, max 1g per bet, max 25% in wild bets). Losing it is
   acceptable; learning is the point. Every suggestion is paper-traded either way. It was paused until riding (owner,
   Nov 28: `paused_until: riding40`, "reopens when riding is bought, with no second condition") and **reopened Dec
   12** when riding was bought, under the Dec 11 reset's terms (limit orders only, never a thin good, never above
   craft cost or into a spike; a weekly scoreboard of realized profit; reviewed about Jan 11).
3. **Never automate game actions.** The addon may show buttons you click: every game action is one click of yours
   and it never acts on its own (owner, Nov 28). Searching and buying stay in Auctionator's windows; the only action
   the addon itself takes is "Sell flips" at a merchant, on your click, selling only what you bought as a flip (like
   a junk seller). No timers, keystrokes or remote triggers that act without a click, no posting or cancelling,
   nothing against Blizzard's terms. No gold buying advice.
4. **Public by design.** The repo, dashboard and bets are public (owner's choice). Never commit secrets; credentials
   live in GitHub secrets (`BLIZZARD_CLIENT_ID`, `BLIZZARD_CLIENT_SECRET`, `DISCORD_WEBHOOK_URL`) and the Mac Keychain.
5. **Assumptions change only through research updates** (`research/`), with evidence, and the owner decides.
   Hand edits to `config/priors.yaml` / `calendar.yaml` should still be logged in `research/decisions.jsonl`
   (use `wowgold research run --trigger session --external file.yaml` + `apply`).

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
