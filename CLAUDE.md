# CLAUDE.md: working on wowgold

Read this first, then `docs/STATUS.md` (where things stand) and `docs/DECISIONS.md` (why they are that way).

## What this is
Auction house intelligence for **World of Warcraft: Forever** (Blizzard's Classic+, launched 2026-11-04) for one
player: **poetac**, Horde, **Normal ruleset, US** (auction house id **114**). Main: Undead Priest (Herbalism, Skinning,
Cooking, Fishing); alt: Undead Mage (Tailoring). Plays on a Mac; often has only ~10 minutes a day at the keyboard
(fishes on stroller walks). Low on gold as of Nov 2026, saving 90g for riding at 40 (Forever: 100g with the first
mount included, 90g at Honored with Undercity).

Goal: a market edge that compounds over years: collect everything, forecast from an event calendar + priors, keep
score of every forecast and bet, and let the owner accept or ignore each proposed change to the assumptions.

## Rules that never change without the owner saying so
1. **Mount first.** Bets never use gold reserved for the next goal in `config/settings.yaml: capital.reserve_goals`.
2. **Play money** is a fixed carve-out (`capital.play_money`, 5g, max 1g per bet, max 25% in wild bets). Losing it is
   acceptable; learning is the point. Every suggestion is paper-traded either way. **Paused until riding** (owner,
   Nov 28: `paused_until: riding40`): no real stakes until riding is bought; the training dummy keeps learning.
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
- `ledger/bets.yaml`: bets recorded by hand. `research/`: updates + decision log.
- `addon/WowGold/`: in-game addon (Lua, interface 16001). `mac/`: launchd sync. `site/`: dashboard (no build step).
- `.github/workflows/`: collect (every 20 min; also when the Mac sync sends an `addon-sync` repository_dispatch),
  research (weekly/on demand), research-apply, ci, discord (every ~5 min: Nixxle + the decision inbox, docs/DISCORD.md).
- **`data` branch**: all collected history and synced addon data (never edit by hand). See `docs/DATA.md`.

## How to work
- `pip install -e ".[dev]"` then `pytest -q` (unit tests + addon-in-mock-WoW + end-to-end self test). Keep it green.
- `wowgold selftest` runs the whole pipeline on a simulated market; `WOWGOLD_KEEP_SELFTEST=1` keeps the output so you
  can serve `.../site` and screenshot it (Playwright + Chrome are usually available).
- Real data: `git fetch origin data && git worktree add datastore origin/data`, then `wowgold run --no-collect`
  analyzes it locally (set `WOWGOLD_DATA=datastore`). The live API needs the owner's client id/secret: run against it
  only in GitHub Actions.
- Prices are integers in **copper**. Dates: a "market day" starts 10:00 UTC. The owner is in America/Phoenix (UTC-7).
- GitHub from a Claude session: the `gh` CLI may not be authenticated, but `curl -H "Authorization: Bearer $GH_TOKEN"
  https://api.github.com/...` works for runs, logs, issues and workflow dispatch.

## Data without the API
- Auctionator (installed in the owner's client) is the price source until the Blizzard secrets exist: its history is
  imported into `backfill/auctionator/` (`wowgold auctionator import --file Auctionator.lua`; the Mac sync uploads it).
  Use Auctionator's public `Auctionator.API.v1` in the addon; never rebuild what Auctionator does (scan, search,
  sell, shopping lists).
- History of past launches and Forever's own first weeks: `research/history/` (read `patterns.md` before touching
  priors). Local analysis: copy the data worktree first (`cp -r datastore /tmp/ds`) so test runs don't write paper
  trades or state into the real data branch.

## Procedures
- **Market research update** (owner asks "run a research update"): follow `docs/RUNBOOK.md#market-research-update`.
  Data findings come from `wowgold research run`; add web findings (patch notes, hotfixes, news) as `external`
  findings with exact patches; present them for accept/ignore (AskUserQuestion, multi-select); apply; commit.
- **New bet by hand**: `wowgold bet add --item ... --entry 6s --target 9s --by YYYY-MM-DD --thesis "..."`.
- **End of session**: update `docs/STATUS.md` (done / next / open questions) and append to `docs/DECISIONS.md`.
