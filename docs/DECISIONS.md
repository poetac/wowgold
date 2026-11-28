# Decisions

Append-only. Newest last. Each entry: date, decision, why, alternatives considered. Assumption changes that come
from research updates are logged in `research/decisions.jsonl` instead.

## 2026-11-27: project scope (owner answers)
- **Bet types first:** event holds, swing trades, crafting & cooldowns. Cross-house arbitrage is detected (anomalies)
  but not a focus.
- **Inventory:** custom addon + automatic Mac sync (launchd). Owner approved installing it for him.
- **Audience:** owner's edge first (Horde Normal US); public but not promoted; generalize later.
- **Time budget:** ~10 minutes a day: the plan is a short checklist.
- **Alerts:** Discord webhook.
- **Mount first:** bets never touch the riding reserve.
- **Play money:** 5g carve-out (owner asked for 1-5g; we chose 5g so 6-10 small bets can run at once), ≤1g per bet,
  ≤25% wild. Every suggestion is paper-traded.
- **Research updates** with accept/ignore are the only way assumptions change; triggered weekly, on demand, or in a
  Claude session.

## 2026-11-27: data source = Blizzard's Forever web API
Undocumented but stable since ~Nov 6: `dynamic-forever-us`, `/data/wow/ruleset/2/auctions/114` (+`/commodities`).
House map from Erorus (Blizzard API forum). Alternatives: third-party sites (no bulk export, unstable, terms),
TSM (no Forever build at launch).

## 2026-11-27: storage = git `data` branch + Actions cache + release archives
Append-only text in git keeps history small via deltas and makes data readable by anyone (and any future session).
Hourly rows only for tracked items on the primary house (1,500) and Blackwater (300); daily rollups for all items on
seven houses; the full hourly book of every item goes to monthly releases. Previous snapshot and the day's
accumulator live in the Actions cache (losing it only costs one hour of sales estimates).
Alternatives: SQLite in releases (whole-file rewrites), external DB (accounts, cost).

## 2026-11-27: sales inference rules
Forever's AH is retail-style. Commodities fill from the cheapest unit up (newest first at equal price), so consumption
from the bottom is a sale and anything vanishing above a surviving cheaper listing is a cancel. Listings with SHORT or
MEDIUM time left that vanish count only toward the upper bound (they may have expired between hourly snapshots).
Relist detection requires the same quantity *and* price (stacks of 20 are too common to match on quantity).
Validated on the simulated market: true sales fall inside [lo, hi] for most items.

## 2026-11-27: forecasting = calendar × tag priors, not ML (yet)
Forever is three weeks old; there is no history to train on. Priors from past launches are explicit, editable and
scoreable. Every forecast is logged and graded; the research loop revises priors from evidence. An ML layer can come
later as a challenger once there are a few months of scored forecasts.

## 2026-11-27: addon design
Read-only (posting/buying stay manual and ToS-safe). Writes everything each session and lets the server merge, because
the Forever beta failed to read SavedVariables back (the bug appears fixed at launch: Auctionator's 4 MB database
persists, but the design doesn't depend on it). Data flows back in via a generated `WowGold_Data.lua` the game loads at
login.

## 2026-11-27: Mac sync = launchd + GitHub contents API + Keychain token
macOS built-ins only (no Python on the Mac). The folder-access approval for `~/Library/LaunchAgents` was refused by
the session's safety classifier, so the agent ships in `_forever_/WowGoldSync/` with `install-agent.sh` for the owner
to run once.

## 2026-11-27: dashboard
Static GitHub Pages, no build step. Night-indigo surfaces, parchment ink, coin-colored money units (the one bold
element), Atkinson Hyperlegible for reading on a phone outdoors. Charts follow the dataviz method; series colors
validated (blue/orange, both modes). See docs/DESIGN.md.
