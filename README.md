# wowgold

Auction house intelligence for **World of Warcraft: Forever** (Horde, Normal ruleset, US), built to compound an
edge over years: every hour of market data, every forecast, every bet and every decision is kept and learned from.

**What it does**
- **Collects** Blizzard's hourly auction snapshot (Horde Normal house 114 plus Blackwater and other houses for
  context), keeps per-item order-book stats, and estimates sales from what leaves the book.
- **Forecasts** prices from an event calendar (Dec 9 raids, holidays, 2027 patches) and tag-level priors drawn
  from past launches, then scores itself and revises the priors through **market research updates** you accept
  or ignore.
- **Suggests bets**: a ranked best-bets list, a wild-but-maybe list, and anomaly alerts with an action, all sized
  to your **play money** and never touching the mount fund.
- **Tracks you**: an in-game addon logs what every character holds and every AH buy, sale and listing; a Mac
  background sync uploads it, so the portfolio and the daily plan use what you actually own.
- **Delivers** a 10-minute daily plan on a public dashboard, in Discord, and inside the game (`/wg`).

**Start here**: [docs/SETUP.md](docs/SETUP.md) (one-time setup) · [docs/RUNBOOK.md](docs/RUNBOOK.md) (daily use,
research updates) · [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · [docs/STATUS.md](docs/STATUS.md) (where the
project stands, for the next session).

All of it is public on purpose, including the bets.
