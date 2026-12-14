# Economic history: what past launches tell us about Forever

This folder is the evidence behind `config/priors.yaml` and `config/calendar.yaml`. Every assumption the forecasts
use should trace back to something here or to Forever's own data, and every change goes through a research update
(`research/updates/`) that the owner accepts or ignores.

| File | What's in it |
|---|---|
| [launches.md](launches.md) | Each fresh WoW economy since 2004: dates, what moved prices, how much, with sources |
| [patterns.md](patterns.md) | The patterns that repeat across launches, and which prior or tag each one feeds |
| [forever.md](forever.md) | Forever's rules, roadmap, hotfixes and what its first three weeks actually did |
| [phases.md](phases.md) | The updates after Dec 9: what is confirmed or hinted, Classic phase-change analogs, the Dec run-up (Dec 5) |
| [sources.md](sources.md) | Every source mined so far, how much to trust it, and leads not yet followed |
| [phase-unlocks.md](phase-unlocks.md) | How prices answer a content-phase unlock, by tag: Forever's Dec 9 measured beside Classic, SoD and Anniversary phases (Dec 14) |
| [analogs.yaml](analogs.yaml) | The quantitative data points in machine-readable form, for calibration and event studies |

How to use it
- Before changing a prior, find the pattern in `patterns.md`; if it isn't there, research it and add it first.
- When an event happens in Forever (raid unlock, holiday, hotfix), the event study in `learn/` measures the real
  response; compare it with the analogs here and propose the change through a research update.
- Prices from older games are only analogies: different populations, gold supply and rules (Forever has
  region-wide houses per ruleset and faction, a Black Market that caps Black Lotus at 50g, no WoW Token, no GDKP).
  Use them for the shape and direction of a response, and Forever's own data for the size.

Source quality, highest first: Blizzard posts and patch notes; our own data (Auctionator backfill, API snapshots);
datasets with stated methods (AH Ledger medians via timesaver.gg); news sites quoting Blizzard; forum and Reddit
posts (single realm, single person: direction only); gold-seller sites (used only for the price of gold itself, as a
measure of how scarce gold is, never as advice).

Last full pass: 2026-11-27 (Claude session). Add to these files rather than rewriting them, and date new entries.
Weekly passes: 2026-11-29 (scheduled session: web check, November's event studies in
`scripts/november_events.py`, external findings `findings-2026-11-29.yaml`, none proposed).
2026-12-06 (scheduled session: web check, nothing for the economy after Dec 4; the Dec 1 hotfix's event study in
`scripts/hotfix_dec1.py`, external findings in `research/updates/20261206-1950.yaml`).
