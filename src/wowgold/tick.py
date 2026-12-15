"""The outside tick: what a run of `.github/workflows/tick.yml` starts (docs/ALWAYS-ON.md).

GitHub's own schedule almost never fires for this repository and the Mac starts nothing while it sleeps, so an outside
scheduler (cron-job.org or a Cloudflare Worker) starts `tick.yml` every few minutes. That workflow holds no lock and
writes nothing: it reads two small things through the API (the data branch's state/last_modified.json and the newest
runs of collect and Nixxle) and starts only what is worth starting:

- **collect**, when Blizzard can have a new snapshot: the primary house's newest one is at least `DUE_AFTER_MIN`
  minutes old (Blizzard refreshes once an hour, at a fixed minute that has moved before: :26, then :04 from Dec 1),
  or a market day has ended since it (the run that closes the day), or nothing is known (fail open). Never when a
  collect run is already waiting in the data-writer queue: that run will see the same snapshot.
- **Nixxle** (discord.yml: decisions, answers, the health check), unless one is waiting or one started in the last
  `NIXXLE_RECENT_MIN` minutes (the Mac is awake and ticking it).

The night watch (`.github/workflows/watch.yml`, docs/ALWAYS-ON.md "The night watch") asks the same question every 10
minutes around the clock (each 5 h 30 min window hands over to the next) and rests, starting nothing, while the
owner's computer has been ticking steadily for an hour (`owner_steady`).

So ticks that arrive more often than needed, or overlap, cost one small job each and add at most one waiting collect
run and one waiting Nixxle run to the queue, never a pile. Standard library only: the workflow runs it without
installing anything (`PYTHONPATH=src python3 -m wowgold.tick ...`).
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone

DUE_AFTER_MIN = 50          # a snapshot this old may have a successor (they come 60 minutes apart)
NIXXLE_RECENT_MIN = 4       # a Nixxle run started this recently makes another one pointless
OWNER_STEADY_MIN = 60       # the owner's computer started a run in each third of the last hour: the watch can rest
WAITING = {"queued", "pending", "waiting", "requested"}   # not started yet (the concurrency queue says "pending")


def _ts(v) -> datetime | None:
    try:
        t = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def _market_day(t: datetime, boundary_hour: int) -> str:
    return (t - timedelta(hours=boundary_hour)).date().isoformat()


def _runs(d) -> list[dict]:
    """The runs of an Actions runs API answer (or a list of runs); anything else is no runs."""
    rows = d.get("workflow_runs") if isinstance(d, dict) else d
    return [r for r in rows or [] if isinstance(r, dict)]


def collect_due(last_modified, now: datetime, primary: str = "114", boundary_hour: int = 10) -> tuple[bool, str]:
    """Can Blizzard have a snapshot the data branch doesn't? Unknown counts as yes."""
    entry = last_modified.get(str(primary)) if isinstance(last_modified, dict) else None
    snap = _ts(entry.get("ts")) if isinstance(entry, dict) else None
    if snap is None:
        return True, f"no snapshot time known for house {primary}"
    age = (now - snap).total_seconds() / 60
    if age >= DUE_AFTER_MIN:
        return True, f"the newest snapshot is {age:.0f} minutes old"
    if _market_day(snap, boundary_hour) != _market_day(now, boundary_hour):
        return True, "a market day ended since the newest snapshot"
    return False, f"the newest snapshot is {age:.0f} minutes old (the next one is due about {60 - age:.0f} minutes from it)"


def decide(last_modified, collect_runs, discord_runs, now: datetime | None = None, primary: str = "114",
           boundary_hour: int = 10) -> dict:
    now = now or datetime.now(timezone.utc)
    out: dict = {}
    due, why = collect_due(last_modified, now, primary, boundary_hour)
    waiting = [r for r in _runs(collect_runs) if r.get("status") in WAITING]
    if due and waiting:
        due, why = False, f"a collect run is already waiting ({len(waiting)}); it will take the snapshot"
    elif due and why.startswith("a market day ended"):
        # one collect after the boundary closes the day; until Blizzard's next snapshot every later one would only
        # find the same snapshot and hold the writers' lock
        start = now.replace(minute=0, second=0, microsecond=0)
        start -= timedelta(hours=(start.hour - boundary_hour) % 24)
        if any((t := _ts(r.get("created_at"))) and t >= start for r in _runs(collect_runs)):
            due, why = False, "a collect run already started since the market day ended"
    out["collect"], out["collect_why"] = due, why

    nix = _runs(discord_runs)
    recent = [r for r in nix if (t := _ts(r.get("created_at"))) and (now - t) < timedelta(minutes=NIXXLE_RECENT_MIN)]
    if any(r.get("status") in WAITING for r in nix):
        out["nixxle"], out["nixxle_why"] = False, "a Nixxle run is already waiting"
    elif recent:
        out["nixxle"], out["nixxle_why"] = False, f"Nixxle started less than {NIXXLE_RECENT_MIN} minutes ago"
    else:
        out["nixxle"], out["nixxle_why"] = True, "Nixxle is due"
    return out


def _from_owner(r: dict) -> bool:
    """A run the owner's Mac or PC started (the same reading as wowgold.health.run_source's "mac")."""
    if r.get("event") == "repository_dispatch":
        return True
    title = str(r.get("display_title") or "")
    return r.get("event") == "workflow_dispatch" and ("from the Mac)" in title or "from the PC)" in title)


def owner_steady(collect_runs, discord_runs, now: datetime | None = None) -> tuple[bool, str]:
    """Is the owner's computer awake and ticking? Yes when it started a collect or Nixxle run in each of the last
    three 20-minute stretches (it ticks collect about every 15 minutes and Nixxle about every 5)."""
    now = now or datetime.now(timezone.utc)
    times = [t for r in _runs(collect_runs) + _runs(discord_runs) if _from_owner(r) and (t := _ts(r.get("created_at")))]
    third = timedelta(minutes=OWNER_STEADY_MIN / 3)
    quiet = [k for k in range(3) if not any(now - third * (k + 1) <= t < now - third * k for t in times)]
    if quiet:
        return False, f"the owner's computer started nothing in {len(quiet)} of the last three 20-minute stretches"
    return True, f"the owner's computer has started runs all through the last {OWNER_STEADY_MIN} minutes"


def _load(path: str | None):
    if not path:
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):       # a failed `gh api` leaves an empty or error file: decide without it
        return None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m wowgold.tick", description=__doc__.split("\n")[0])
    ap.add_argument("--last-modified", help="state/last_modified.json from the data branch")
    ap.add_argument("--collect-runs", help="the collect workflow's newest runs (Actions API answer)")
    ap.add_argument("--discord-runs", help="the discord workflow's newest runs (Actions API answer)")
    ap.add_argument("--primary", default="114")
    a = ap.parse_args(argv)
    d = decide(_load(a.last_modified), _load(a.collect_runs), _load(a.discord_runs), primary=a.primary)
    # GITHUB_OUTPUT lines: one word each, so nothing in them can break the file's format
    print(f"collect={'true' if d['collect'] else 'false'}")
    print(f"nixxle={'true' if d['nixxle'] else 'false'}")
    steady, steady_why = owner_steady(_load(a.collect_runs), _load(a.discord_runs))
    print(f"owner_steady={'true' if steady else 'false'}")
    print(f"collect: {d['collect_why']}; Nixxle: {d['nixxle_why']}; {steady_why}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
