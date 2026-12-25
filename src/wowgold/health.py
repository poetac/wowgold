"""Is the machine running? One report on how fresh everything is, and one Discord alert per problem (not per run).

GitHub's own schedule almost never fires for this repository: the owner's Mac sync is the heartbeat (docs/RUNBOOK.md
"Scheduling"). While the Mac sleeps nothing is collected, and Blizzard keeps only the current snapshot, so those hours
are gone. Worse, the sales estimate diffs two consecutive snapshots and gives up past `collect.MAX_DIFF_GAP_HOURS`
(6 h): one hole longer than that loses the sales of the whole hole (Dec 1: 7 of 24 snapshots, one 7-hour hole).

`report()` reads only the data branch's small state files, the primary house's hourly files of the last few days
(their `ts` column), and optionally a dump of the Actions runs API. `notify()` posts at most one message per
episode, keyed in state/alerts_sent.json by the snapshot the episode started from, so a check every 5 minutes says
"no snapshot for 4 hours" once, and "collection is back" once when it ends.

What it can't do: run while nothing runs. It is called by Nixxle's workflow, which three things start: the Mac's
ticks while it's awake, the outside tick (`tick.yml`, started by a scheduler outside GitHub: docs/ALWAYS-ON.md), and
GitHub's rare scheduled runs. The runs' titles say which (`collect (external tick)`, `discord (nixxle-tick from the
Mac)`), so the report tells "the Mac is asleep but the outside tick is alive" from "nothing starts anything", and
says once when the outside tick goes quiet (its token expired, the scheduler disabled the job).
"""

from __future__ import annotations

import csv
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

try:  # the one number the gap warning is about; collect pulls in pandas, the fallback keeps this module light
    from .collect import MAX_DIFF_GAP_HOURS
except Exception:  # pragma: no cover
    MAX_DIFF_GAP_HOURS = 6.0

STALE_HOURS = 2.0          # warn when the newest snapshot is this old: an hour's snapshot has been missed (Dec 15)
# A hole between two stored snapshots this long means at least one hourly snapshot was never fetched. Blizzard's own
# minute moves now and then (1.5 h once, Dec 9, of 360 gaps since Nov 28), so a hole counts from 1.75 h.
HOLE_HOURS = 1.75
HOLE_WITHIN_HOURS = 24.0   # holes that ended in the last day are reported (older ones were reported then)
HOUSE_LAG_HOURS = 3.0      # one house this far behind the newest is reported (Blizzard paused that house)
FAIL_STREAK = 3            # a workflow failing this many runs in a row is alerted once
# Workflows that run once a week or on demand: three failures in a row is three weeks, so the first is alerted.
# The weekly forecast backtest failed on Dec 10 and Dec 14, 2026 and nothing said so (data audit, Dec 15): its runs
# were also past the 100 newest runs the check reads, so discord.yml fetches these workflows' own runs.
RARE_WORKFLOWS = (".github/workflows/forecast-backtest.yml", ".github/workflows/research.yml",
                  ".github/workflows/backup.yml")
BAD = {"failure", "timed_out", "startup_failure"}   # "cancelled" is left out: the queue cancels harmlessly
TICK_QUIET_HOURS = 1.0     # the outside tick comes every 5 to 20 minutes: an hour without one means it has stopped
TICK_FORGET_HOURS = 48.0   # after two days a silent tick is taken as turned off, not broken
TICK_WORKFLOW =".github/workflows/tick.yml"
# The scheduled daily study (a Claude session, not a workflow) commits a dated line to research/AGENDA.md every run,
# even on a day with nothing new. Its scheduled task ran nothing from Dec 1 to Dec 5, 2026 and nobody noticed for four
# days: a study quiet this long is said once. The study ends Dec 16 (Phoenix), so the check stops after that.
STUDY_PATH = "research/AGENDA.md"
STUDY_QUIET_HOURS = 36.0   # a daily run, plus half a day for a late or long one
STUDY_UNTIL = "2026-12-18T00:00:00+00:00"


def _ts(v) -> datetime | None:
    if v in (None, ""):
        return None
    try:
        if isinstance(v, (int, float)):
            return datetime.fromtimestamp(float(v), tz=timezone.utc)
        s = str(v).replace("Z", "+00:00")
        t = datetime.fromisoformat(s)
    except (TypeError, ValueError, OverflowError, OSError):
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def _hours(a: datetime | None, b: datetime) -> float | None:
    return None if a is None else round((b - a).total_seconds() / 3600, 2)


def _iso(t: datetime | None) -> str | None:
    return t.isoformat(timespec="minutes") if t else None


# ------------------------------------------------------------------------------------------- snapshots
def snapshot_times(store, house: int, since: datetime, until: datetime, found: set | None = None) -> list[datetime]:
    """Every distinct snapshot time of `house` in [since, until], from the hourly files' `ts` column (one file per
    UTC day). The UTC days whose file was there go into `found`: a day without a file is unknown, not empty (Nixxle's
    checkout holds only the last few)."""
    out: set[datetime] = set()
    day = since.date()
    while day <= until.date():
        p = store.root / "hourly" / str(house) / day.strftime("%Y-%m") / f"{day.isoformat()}.csv"
        try:
            with p.open(newline="", encoding="utf-8") as fh:
                last = None
                for row in csv.reader(fh):
                    if not row or row[0] == last or row[0] == "ts":
                        continue
                    last = row[0]
                    t = _ts(row[0])
                    if t and since <= t <= until:
                        out.add(t)
            if found is not None:
                found.add(day)
        except (OSError, UnicodeDecodeError, csv.Error):
            pass
        day += timedelta(days=1)
    return sorted(out)


def market_days(times: list[datetime], now: datetime, boundary_hour: int = 10, days: int = 3,
                found: set | None = None) -> list[dict]:
    """Per market day (10:00 UTC to 10:00 UTC), newest first: snapshots seen, hours that had none, the longest hole.
    An hour "had none" when no snapshot falls in it; the current day counts only the hours already over. With
    `found` (the UTC days that had a file), a day missing one of its files is left out rather than called empty."""
    out = []
    start_today = now.replace(minute=0, second=0, microsecond=0)
    start_today -= timedelta(hours=(start_today.hour - boundary_hour) % 24)
    for k in range(days):
        start = start_today - timedelta(days=k)
        end = min(start + timedelta(days=1), now.replace(minute=0, second=0, microsecond=0))
        if found is not None and not {start.date(), (end - timedelta(seconds=1)).date()} <= found:
            continue
        mine = [t for t in times if start <= t < start + timedelta(days=1)]
        buckets = {t.replace(minute=0, second=0, microsecond=0) for t in mine}
        hours = int((end - start).total_seconds() // 3600)
        missed = [start + timedelta(hours=h) for h in range(hours) if start + timedelta(hours=h) not in buckets]
        # the longest hole between consecutive snapshots, the day's edges included (a gap opened yesterday counts)
        edges = [t for t in times if t < start][-1:] + mine
        holes = [(b - a).total_seconds() / 3600 for a, b in zip(edges, edges[1:])]
        if k == 0 and edges:
            holes.append((now - edges[-1]).total_seconds() / 3600)
        longest = round(max(holes), 1) if holes else None
        out.append({"day": start.strftime("%Y-%m-%d"), "closed": k > 0, "snapshots": len(mine), "hours": hours,
                    "missed": len(missed), "missed_hours": [m.strftime("%H:00") for m in missed],
                    "longest_gap_h": longest,
                    "sales_lost": bool(longest is not None and longest > MAX_DIFF_GAP_HOURS)})
    return out


def holes(times: list[datetime], now: datetime, min_gap_h: float = HOLE_HOURS,
          within_h: float = HOLE_WITHIN_HOURS) -> list[tuple[datetime, datetime]]:
    """Pairs of consecutive stored snapshots (oldest first) far enough apart that an hourly snapshot between them was
    never fetched, for holes that ended in the last `within_h` hours. An hour nobody fetched is gone for good, so
    each one is said at once rather than found at the day's close or in a monthly report."""
    cut = now - timedelta(hours=within_h)
    return [(a, b) for a, b in zip(times, times[1:])
            if b >= cut and (b - a).total_seconds() / 3600 >= min_gap_h]


# ------------------------------------------------------------------------------------------- workflow runs
def run_source(r: dict) -> str:
    """What started a run: "external" (the outside tick, or a run it started: their titles say "external tick"),
    "mac" (the owner's own computers: a repository_dispatch, which only they send, or a workflow_dispatch whose
    title says "from the Mac" / "from the PC"), "schedule", or "other" (by hand, a push, a run
    started by another workflow)."""
    if str(r.get("path") or "") == TICK_WORKFLOW:
        # a tick that failed (its gate crashed, its dispatch refused) started nothing: it is no sign of life
        if r.get("status") == "completed" and r.get("conclusion") != "success":
            return "other"
        return "external"
    if "external tick" in str(r.get("display_title") or ""):
        return "external"
    if r.get("event") == "repository_dispatch":
        return "mac"
    title = str(r.get("display_title") or "")
    if r.get("event") == "workflow_dispatch" and ("from the Mac)" in title or "from the PC)" in title):
        return "mac"
    if r.get("event") == "schedule":
        return "schedule"
    return "other"


def summarize_runs(runs: list[dict], now: datetime) -> dict:
    """From the Actions runs API (`workflow_runs` items): the last run each trigger started (`mac_tick`,
    `external_tick`, `schedule_tick`: see run_source) and, per workflow, the last success and how many of its latest
    finished runs failed in a row."""
    seen: dict = {}
    wf = ".github/workflows/"
    for r in runs or []:
        # only this repository's workflow files (Dependabot's dynamic runs are not the machine)
        if isinstance(r, dict) and r.get("id") is not None and str(r.get("path") or wf).startswith(wf):
            seen[r["id"]] = r
    rows = sorted(seen.values(), key=lambda r: str(r.get("created_at") or ""), reverse=True)
    out: dict = {"workflows": {}}
    for src in ("mac", "external", "schedule"):
        tick = next((r for r in rows if run_source(r) == src), None)
        if tick:
            t = _ts(tick.get("created_at"))
            out[f"{src}_tick"] = {"at": _iso(t), "age_h": _hours(t, now)}
    for r in rows:
        name = str(r.get("name") or r.get("path") or "?")
        w = out["workflows"].setdefault(name, {"streak": 0, "streak_open": True, "last_success": None,
                                               "first_failed": None, "first_failed_at": None,
                                               "path": str(r.get("path") or "")})
        if r.get("status") != "completed":
            continue
        c = r.get("conclusion")
        if c == "success":
            w["streak_open"] = False
            if w["last_success"] is None:
                w["last_success"] = _iso(_ts(r.get("created_at")))
        elif c in BAD and w["streak_open"]:
            w["streak"] += 1
            w["first_failed"] = r.get("id")          # the oldest of the streak, since rows go newest first
            w["first_failed_at"] = _iso(_ts(r.get("created_at")))
            w.setdefault("url", r.get("html_url"))
    for w in out["workflows"].values():
        w.pop("streak_open", None)
    return out


# ------------------------------------------------------------------------------------------- the report
def study_last(commits) -> datetime | None:
    """The newest commit time in a GitHub commits API answer (`commits?path=research/AGENDA.md`), or None."""
    times = []
    for c in commits or []:
        if isinstance(c, dict):
            info = c.get("commit") or {}
            t = _ts((info.get("committer") or {}).get("date") or (info.get("author") or {}).get("date"))
            if t:
                times.append(t)
    return max(times, default=None)


def report(store, settings=None, now: datetime | None = None, runs: list[dict] | None = None,
           study_commits: list[dict] | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    get = settings.get if settings is not None else (lambda k, d=None: d)
    stale_h = float(get("alerts.stale_hours", STALE_HOURS))
    primary = int(get("game.houses.primary", 114))
    boundary = int(get("time.day_boundary_utc_hour", 10))
    problems: list[dict] = []

    lm = store.read_json("state/last_modified.json", {}) or {}
    houses = {}
    for h, v in lm.items():
        t = _ts((v or {}).get("ts")) if isinstance(v, dict) else None
        if t:
            houses[str(h)] = {"ts": _iso(t), "age_h": _hours(t, now)}
    health = store.read_json("state/health.json", {}) or {}
    source = health.get("data_source")

    found: set = set()
    times = snapshot_times(store, primary, now - timedelta(days=4), now, found)
    newest = max([_ts(v["ts"]) for v in houses.values()] + times[-1:], default=None)
    prim = _ts((houses.get(str(primary)) or {}).get("ts")) or (times[-1] if times else None)
    snap = {"newest": _iso(newest), "age_h": _hours(newest, now), "primary_age_h": _hours(prim, now),
            "deadline": _iso(prim + timedelta(hours=MAX_DIFF_GAP_HOURS)) if prim else None}
    days = market_days(times, now, boundary, found=found) if times else []

    if prim is None:
        if source == "api":
            problems.append({"key": "no_snapshot", "level": "warn", "text": "No API snapshot of the primary house found."})
    else:
        age = (now - prim).total_seconds() / 3600
        if age >= stale_h:
            left = MAX_DIFF_GAP_HOURS - age
            problems.append({"key": "stale", "level": "alert", "since": _iso(prim), "age_h": round(age, 1),
                             "text": f"No new snapshot for {age:.1f} hours" + (
                                 f": {left:.1f} hours left before the gap passes {MAX_DIFF_GAP_HOURS:g} hours and its sales "
                                 "are lost." if left > 0 else f": past {MAX_DIFF_GAP_HOURS:g} hours, this gap's sales are lost.")})
        if newest:
            for h, v in houses.items():
                lag = (newest - _ts(v["ts"])).total_seconds() / 3600
                if lag >= HOUSE_LAG_HOURS:
                    problems.append({"key": f"house_lag:{h}", "level": "warn",
                                     "text": f"House {h} is {lag:.0f} hours behind the others."})
    for a, b in holes(times, now):
        lost = round((b - a).total_seconds() / 3600) - 1
        problems.append({"key": f"hole:{_iso(a)}", "level": "alert", "since": _iso(a), "until": _iso(b),
                         "lost": lost, "gap_h": round((b - a).total_seconds() / 3600, 1),
                         "text": f"{lost} hourly snapshot{'s' if lost != 1 else ''} lost between {_iso(a)} and {_iso(b)}"
                                 + (" (over 6 hours: its sales are not counted)." if (b - a).total_seconds() / 3600
                                    > MAX_DIFF_GAP_HOURS else ".")})
    for d in days:
        if d["closed"] and d["sales_lost"]:
            problems.append({"key": f"day_gap:{d['day']}", "level": "info",
                             "text": f"Market day {d['day']}: {d['missed']} of 24 hours missed, a {d['longest_gap_h']:g}-hour "
                                     "hole (its sales are not counted)."})

    finished = _ts(health.get("finished"))
    pipe = {"finished": _iso(finished), "age_h": _hours(finished, now), "errors": list(health.get("errors") or [])[:5],
            "data_source": source}
    if pipe["errors"]:
        problems.append({"key": "pipeline_errors", "level": "warn",
                         "text": f"The last analysis had {len(health.get('errors') or [])} error(s): {pipe['errors'][0][:160]}"})

    game = None
    inv = store.read_json("ledger/inventory.json", {}) or {}
    seen = [_ts(c.get("moneyAt")) for c in (inv.get("chars") or {}).values() if isinstance(c, dict)]
    seen = [t for t in seen if t]
    if seen:
        game = {"last_seen": _iso(max(seen)), "age_h": _hours(max(seen), now)}

    rs = summarize_runs(runs, now) if runs is not None else None
    for name, w in ((rs or {}).get("workflows") or {}).items():
        if w["streak"] >= (1 if w.get("path") in RARE_WORKFLOWS else FAIL_STREAK):
            problems.append({"key": f"fail:{name}:{w['first_failed']}", "level": "alert", "workflow": name,
                             "text": (f"`{name}` failed its last run ({w['first_failed_at']})." if w["streak"] == 1 else
                                      f"`{name}` has failed {w['streak']} runs in a row (since {w['first_failed_at']}).")})

    # The outside tick, once seen, should keep coming: one that stops (an expired token, a job the scheduler disabled
    # after failures) is said once per silence, keyed by its last tick. Never seen: not set up, nothing to say; quiet
    # for over TICK_FORGET_HOURS: turned off on purpose, or said long ago.
    ext = (rs or {}).get("external_tick")
    if ext and ext.get("age_h") is not None and TICK_QUIET_HOURS <= ext["age_h"] < TICK_FORGET_HOURS:
        problems.append({"key": f"tick_quiet:{ext['at']}", "level": "warn", "since": ext["at"],
                         "text": f"The outside tick last started a run {ext['age_h']:.1f} hours ago: check the scheduler "
                                 "and its token (docs/ALWAYS-ON.md)."})

    # The daily study: only when its commits were read (None: the API call failed, nothing to say) and while it runs.
    study = None
    until = _ts(get("health.study_until", STUDY_UNTIL))
    if study_commits is not None and until and now < until:
        quiet_h = float(get("health.study_quiet_hours", STUDY_QUIET_HOURS))
        last = study_last(study_commits)
        study = {"last": _iso(last), "age_h": _hours(last, now)}
        if last is None or (now - last).total_seconds() / 3600 >= quiet_h:
            ago = f"for {study['age_h']:.0f} hours (last {study['last'][:16].replace('T', ' ')} UTC)" if last else "at all"
            problems.append({"key": f"study_quiet:{study['last'] or 'never'}", "level": "warn",
                             "text": f"The daily study has not written to {STUDY_PATH} {ago}: its scheduled session "
                                     "(\"wowgold daily study\") may not be running."})

    # The Hardcore watch (hardcore.py): which houses are still closed, the last look, and the opening. Not a problem:
    # it never changes the status, and a watch that cannot be read is left out of the report.
    try:
        from . import hardcore
        launch = hardcore.status(store, settings, now)
    except Exception:  # noqa: BLE001
        launch = None

    level = "ok"
    if any(p["level"] == "alert" for p in problems):
        level = "alert"
    elif any(p["level"] == "warn" for p in problems):
        level = "warn"
    return {"now": _iso(now), "status": level, "snapshot": snap, "houses": houses, "market_days": days,
            "pipeline": pipe, "game": game, "data_mb": (health.get("coverage") or {}).get("data_mb"),
            "runs": rs, "study": study, "hardcore": launch, "problems": problems}


def text(rep: dict) -> str:
    """The report in a few lines (the command's default output)."""
    s = rep["snapshot"]
    lines = [f"status: {rep['status']}",
             f"newest snapshot: {s['newest'] or '-'} ({s['age_h']} h ago); the 6-hour deadline: {s['deadline'] or '-'}"]
    for d in rep["market_days"]:
        lines.append(f"market day {d['day']}{'' if d['closed'] else ' (so far)'}: {d['snapshots']} snapshots, "
                     f"{d['missed']}/{d['hours']} hours missed, longest gap {d['longest_gap_h']} h"
                     + (" (sales lost)" if d["sales_lost"] else ""))
    p = rep["pipeline"]
    lines.append(f"last analysis: {p['finished'] or '-'} ({p['age_h']} h ago), {len(p['errors'])} error(s)")
    if rep.get("game"):
        lines.append(f"addon data: last seen in game {rep['game']['last_seen']}")
    if rep.get("data_mb") is not None:
        lines.append(f"data branch: {rep['data_mb']} MB")
    rs = rep.get("runs") or {}
    for src, label in (("mac", "Mac tick"), ("external", "outside tick"), ("schedule", "GitHub schedule")):
        t = rs.get(f"{src}_tick")
        if t:
            lines.append(f"last {label}: {t['at']} ({t['age_h']} h ago)")
    if rs and not rs.get("external_tick"):
        lines.append("outside tick: none seen (docs/ALWAYS-ON.md)")
    for name, w in sorted((rs.get("workflows") or {}).items()):
        lines.append(f"{name}: last success {w['last_success'] or '-'}, failing streak {w['streak']}")
    if rep.get("study"):
        lines.append(f"daily study: last wrote {rep['study']['last'] or '-'} ({rep['study']['age_h']} h ago)")
    if rep.get("hardcore"):
        from . import hardcore
        lines.append(hardcore.text(rep["hardcore"]))
    lines += [f"{p['level']}: {p['text']}" for p in rep["problems"]]
    return "\n".join(lines)


# ------------------------------------------------------------------------------------------- alerts
def _local(t: datetime, tz: str) -> str:
    return t.astimezone(ZoneInfo(tz)).strftime("%I:%M %p").lstrip("0").lower()


def _why_stale(rep: dict) -> str:
    """The likely cause. A trigger that started a run within the hour (the Mac's or the outside tick) means runs are
    being started, so the collector or Blizzard's feed is stuck; otherwise nothing is starting them."""
    rs = rep.get("runs") or {}
    mac = (rs.get("mac_tick") or {}).get("age_h")
    ext = (rs.get("external_tick") or {}).get("age_h")
    alive = [name for name, age in (("your Mac", mac), ("the outside tick", ext)) if age is not None and age < 1]
    if alive:
        return (f"Runs are being started ({' and '.join(alive)} in the last hour), so the collector or Blizzard's feed "
                "is stuck: see the latest `collect` run in the Actions tab.")
    if ext is not None:
        return (f"Nothing is starting runs: your Mac is asleep and the outside tick has been quiet for {ext:.1f} hours "
                "(check the scheduler and its token: docs/ALWAYS-ON.md). Run `collect` from the GitHub app meanwhile.")
    return ("Nothing has started a run: the watch on GitHub has stopped and your Mac or PC is asleep. Wake it (a "
            "waking computer restarts the watch within 15 minutes), or run `watch` or `collect` from the GitHub app "
            "(docs/ALWAYS-ON.md).")


def notify(rep: dict, disc, tz: str = "America/Phoenix", now: datetime | None = None) -> list[str]:
    """One Discord message per episode. Keys live in state/alerts_sent.json (pruned after 14 days):
    `watch:stale:<snapshot ts>` for a gap (its start never changes while it lasts), `watch:back:<same>` when it ends,
    `watch:fail:<workflow>:<first failed run>` for a failing streak, `watch:tick_quiet:<last tick>` for an outside
    tick that stopped, `watch:study_quiet:<last study commit>` for a daily study that stopped writing,
    `watch:hardcore_open:<opening>` for the hour the Hardcore houses opened. The caller saves `disc`."""
    now = now or datetime.now(timezone.utc)
    sent: list[str] = []
    state = disc.state
    stale = next((p for p in rep["problems"] if p["key"] == "stale"), None)
    if stale:
        key = f"watch:stale:{stale['since']}"
        since = _ts(stale["since"])
        # the pipeline's own stale alert (pipeline.send_alerts) for this same gap counts as said
        prior = _ts(state.get("health:stale_snapshot"))
        if key not in state and prior and since and prior > since:
            state[key] = state["health:stale_snapshot"]
        if key not in state:
            deadline = since + timedelta(hours=MAX_DIFF_GAP_HOURS)
            msg = (f"No new auction snapshot since {_local(since, tz)} ({stale['age_h']:.1f} hours). "
                   + (f"If none comes by {_local(deadline, tz)}, the sales of the whole gap are lost. "
                      if deadline > now else "The gap is past 6 hours: its sales are lost. ")
                   + _why_stale(rep))
            if disc.once(key, "Collection has stopped", msg):
                state["health:stale_snapshot"] = state[key]   # and the pipeline doesn't say it again
                sent.append(key)
    newest = _ts(rep["snapshot"].get("newest"))
    for key in [k for k in list(state) if k.startswith("watch:stale:")]:
        since = _ts(key.split(":", 2)[2])
        back = "watch:back:" + key.split(":", 2)[2]
        if stale and key == f"watch:stale:{stale['since']}" or back in state or not since or not newest or newest <= since:
            continue
        gap = (newest - since).total_seconds() / 3600
        lost = max(0, round(gap) - 1)
        msg = (f"Collection is back: a snapshot at {_local(newest, tz)} after a {gap:.1f}-hour gap, "
               f"{lost} hour{'s' if lost != 1 else ''} of prices lost"
               + (f" (over {MAX_DIFF_GAP_HOURS:g} hours: the sales in it are not counted)." if gap > MAX_DIFF_GAP_HOURS
                  else " (the sales in it are still counted)."))
        if disc.once(back, "Collection is back", msg, color=0x2ECC71):
            sent.append(back)
    # A hole between two snapshots: the hours in it are lost. Said once, unless the same gap was already said while it
    # was open (its "stopped" and "back" messages cover it): a short miss that no stale alert caught is said here.
    for p in rep["problems"]:
        if not p["key"].startswith("hole:"):
            continue
        key = "watch:" + p["key"]
        if key in state or f"watch:stale:{p['since']}" in state:
            continue
        a, b = _ts(p["since"]), _ts(p["until"])
        msg = (f"No snapshot was collected between {_local(a, tz)} and {_local(b, tz)}: {p['lost']} hour"
               f"{'s' if p['lost'] != 1 else ''} of prices lost for good (Blizzard keeps only the current one). "
               + ("The sales in that gap are not counted. " if p["gap_h"] > MAX_DIFF_GAP_HOURS else "")
               + "Collect runs were not started, or started and missed the snapshot: see the `watch` and `collect` "
               "runs of that time in the Actions tab.")
        if disc.once(key, f"{p['lost']} hour{'s' if p['lost'] != 1 else ''} of prices missed", msg):
            sent.append(key)
    for p in rep["problems"]:
        if p["key"].startswith("tick_quiet:"):
            key = "watch:" + p["key"]
            msg = (p["text"] + " Collection still runs from the watch on GitHub and while your Mac or PC is awake. A "
                   "fine-grained token that expired is the usual cause: make a new one and paste it into the scheduler.")
            if disc.once(key, "The outside tick stopped", msg):
                sent.append(key)
        if p["key"].startswith("study_quiet:"):
            key = "watch:" + p["key"]
            msg = (p["text"] + " Its readings and the private lab's scoring wait until it runs again: check the "
                   "scheduled task in the Claude app, or ask a session to run it once.")
            if disc.once(key, "The daily study has gone quiet", msg):
                sent.append(key)
        if p["key"].startswith("fail:"):
            key = "watch:" + p["key"]
            if disc.once(key, "A workflow keeps failing", p["text"] + " Each run says why in its log (Actions tab)."):
                sent.append(key)
    # The Hardcore houses opened (hardcore.py): good news, said once. The key is the opening itself, and the report
    # offers it for a week only (keys are forgotten after two), so neither a restart nor the pruning sends it twice.
    # Last and guarded: an extra never costs the alerts above.
    if rep.get("hardcore"):
        try:
            from . import hardcore
            said = hardcore.announcement(rep["hardcore"], tz)
            if said and disc.once(said[0], said[1], said[2], color=0x2ECC71):
                sent.append(said[0])
        except Exception as exc:  # noqa: BLE001
            print(f"hardcore announcement skipped: {type(exc).__name__}")
    return sent
