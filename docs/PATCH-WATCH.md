# Patch watch

Forever changes under the plans every few days: the Dec 8 crates paid only Favor, the Dec 10 raid nerfs, the Dec 11
herb cut, the Dec 15 healer tuning. The weekly research update heard about them days late. The patch watch checks
every new Blizzard post against the facts the plans rest on, says so on Discord the hour it finds one, and a daily
session updates the plan that rests on it.

## The parts
- **The facts** (`config/patch_watch.yaml`): about 30 lines, each a game fact one plan depends on (talents, raid kit,
  raids, professions, reputations, gold, mount, leveling), with its status (confirmed by Blizzard, unconfirmed from
  a guide, or announced and not yet live), its source, the words that name it in a post, and the files a change
  sends a session to recheck.
- **The check** (`wowgold patchwatch check --notify`, `src/wowgold/patch_watch.py`): in every collect run, at most
  once an hour. It reads the Forever hotfix thread and the forum blue tracker (posts that mention Forever), reads each
  new post line by line with its section headings ("Priest" above "Penance ..."), and keeps the posts that name a
  fact in `state/patch_watch.json` on the data branch. Posts before `checked_through` are already in the facts.
- **The callout**: Nixxle posts one message per post: the plans it touches, each fact with Blizzard's line quoted,
  the files to recheck. A post with no fact in it sends nothing (the Dec 14 Discord rule: value per message).
- **The plan update**: the daily patch watch session (6:41 am Phoenix) reads the open hits, and also reads the
  official posts itself in case no collect ran overnight. For each changed fact it updates the plan files named in
  `affects`, moves the fact's `status`, `source` and `checked`, writes what changed in `docs/notes/`, and opens a
  pull request for the owner's OK, with the post's link added under `handled`. A change to a prior or the
  calendar goes through a research update the owner decides (CLAUDE.md rule 5), never straight into the files.

## Sources
Blizzard only: the Forever hotfix thread (forum 2403040), the forum blue tracker, and the living hotfix article on
news.blizzard.com (read by the session, not scraped by the workflow: it has no feed). A fact from a guide stays
`unconfirmed` until a Blizzard line names it.

## Commands
- `wowgold patchwatch check [--force] [--notify]`: read the feeds now.
- `wowgold patchwatch list`: the open hits, the last check and any feed that failed.
- `wowgold patchwatch stale`: facts not read for three weeks, and announced facts still not confirmed after three
  days.
- `wowgold patchwatch close <link> ...`: drop open hits by hand (a data worktree; normally `handled` does it).

## Closing
A hit stays open until its post's link is listed under `handled` in `config/patch_watch.yaml`. The session adds it
in the same pull request that updates the plan, so the owner's merge closes it, and the next check drops it from the
state file. Nobody edits the data branch by hand.
