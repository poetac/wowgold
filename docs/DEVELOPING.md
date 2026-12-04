# Developing wowgold

How to get a working copy on each machine, and how changes reach `main`. Player setup (API client, tokens, the
addon, the sync) is in [SETUP.md](SETUP.md); this page is for whoever changes the code, a person or a Claude session.

## Which machine does what

| Where | What runs there |
|---|---|
| GitHub Actions | everything that matters: collection, the pipeline, the dashboard, Nixxle, research, backtests. CI runs on Linux. |
| The Mac | the game, the addon, the launchd sync (`mac/`), the heartbeat while awake. |
| The Windows PC, natively | the game, the addon, the scheduled tasks "WowGold sync" and "WowGold heartbeat" (`windows/`). |
| The Windows PC, in WSL | development: tests, local analysis on the data branch, the research scripts (Linux, like CI). |
| A Claude session in the cloud | development through branches and pull requests (below). |

## Mac

```bash
git clone https://github.com/poetac/wowgold.git && cd wowgold
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements/dev.txt --require-hashes && pip install --no-deps -e .
git config core.hooksPath .githooks          # the push guard (below)
pytest -q
```

## Windows, natively (PowerShell)

Good for the game-side scripts (`windows/*.ps1`, their tests run under `pwsh` or `WOWGOLD_PWSH=powershell.exe`) and
for running the toolkit. About 20 tests fail natively for Windows reasons only (`fork`, `\` in paths, the Mac
installer, file locks, text encoding): use WSL for the full suite.

```powershell
git clone https://github.com/poetac/wowgold.git; cd wowgold
git config core.autocrlf false               # keep files exactly as on GitHub (the lab's frozen hashes need it)
git config core.hooksPath .githooks
py -3.12 -m venv .venv; .venv\Scripts\Activate.ps1
pip install -r requirements\dev.txt --require-hashes; pip install --no-deps -e .
```

Git for Windows runs the bash hooks in `.githooks/` itself; nothing else is needed.

## Windows, in WSL (recommended for development on the PC)

WSL gives the PC the same Linux that CI runs, so the whole suite passes and `fork` works (the wager-odds replays
are several times faster than with spawn).

1. Once, in an administrator PowerShell: `wsl --install -d Ubuntu`, restart, pick a user name.
2. In Ubuntu: `sudo apt update && sudo apt install -y python3-venv git`.
3. Clone **inside WSL's own disk** (`~/wowgold`), not under `/mnt/c`: it is much faster and avoids line-ending
   and permission surprises. Then the same lines as on the Mac.
4. The game folder is reachable from WSL at `/mnt/c/Program Files (x86)/World of Warcraft/_forever_/` if a script
   needs to read SavedVariables; the sync itself stays the native scheduled task.

Real data, on any of them: `git fetch origin data && git worktree add datastore origin/data`, copy it
(`cp -r datastore /tmp/ds`) and run with `WOWGOLD_DATA=/tmp/ds` so test runs never write into the data branch.

## How changes reach main

1. **Never commit to `main` by hand.** Start a branch from the latest main: `git switch -c <topic> origin/main`
   (Claude sessions use the `claude/...` branch they are given).
2. Push the branch and open a **draft pull request**. CI (`ruff check src tests`, the config check, `pytest -q`)
   runs on it under Python 3.12 and 3.13.
3. When CI is green and it is ready, mark it ready and **squash-merge** it (one commit per pull request on main).
4. Delete the branch after the merge (GitHub offers the button; turn on Settings > General > "Automatically delete
   head branches" so it happens by itself).
5. A pull request that falls behind main: "Update branch" on GitHub (or `git merge origin/main`), never a force
   push to someone else's branch.

What writes to `main` without a pull request, on purpose: the workflows `research-apply`, `discord` (the decision
inbox), `research` and `forecast-backtest` commit results with the Actions token. The `data` branch is written only by
the workflows and the syncs; never edit it by hand. (The private lab repository has its own rule: the daily block
commits to its `main`; see its CLAUDE.md.)

### The push guard
`.githooks/pre-push` refuses a push to `main` or `data` from a clone where `git config core.hooksPath .githooks` is
set, and runs `ruff check src tests` before any other push when ruff is installed, so a lint error is caught before
CI. Set `WOWGOLD_ALLOW_MAIN=1` for the rare push to main the owner asked for.

### Branch protection (owner, in GitHub settings)
Settings > Rules > Rulesets > New branch ruleset:
- `main`: **Restrict deletions** and **Block force pushes**. Not "Require a pull request": the workflows above push
  results to main with the Actions token, and a personal repository cannot exempt them.
- `data`: **Restrict deletions** (the collect job's weekly squash force-pushes it, so leave force pushes allowed).
- Settings > General: **Automatically delete head branches** on.
