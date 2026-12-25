"""The health check (wowgold.health): missed snapshot hours per market day, the 6-hour gap warning, failing
streaks, and one Discord message per episode however many runs see it."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from wowgold import alerts, health
from wowgold.store import Store

UTC = timezone.utc


def _store(tmp_path):
    return Store(tmp_path / "d", tmp_path / "c")


def _snapshots(st: Store, times: list[datetime], house: int = 114) -> None:
    """Hourly files as the collector writes them: one per UTC day, a few item rows per snapshot."""
    by_day: dict = {}
    for t in times:
        by_day.setdefault(t.date(), []).append(t)
    for day, ts in by_day.items():
        p = st.root / "hourly" / str(house) / day.strftime("%Y-%m") / f"{day.isoformat()}.csv"
        p.parent.mkdir(parents=True, exist_ok=True)
        rows = ["ts,item,n,qty,min"] + [f"{t.strftime('%Y-%m-%dT%H:%MZ')},{i},1,1,100" for t in ts for i in (2589, 2592)]
        p.write_text("\n".join(rows) + "\n", encoding="utf-8")
    newest = max(times)
    st.write_json("state/last_modified.json", {str(house): {"ts": newest.isoformat()}})


def _dec1(hole=range(13, 20)):
    """Market day Dec 1 (10:00 UTC Dec 1 to 10:00 UTC Dec 2), a snapshot at :04 every hour except a 7-hour hole."""
    start = datetime(2026, 12, 1, 10, 4, tzinfo=UTC)
    return [start + timedelta(hours=h) for h in range(24) if h not in hole]


class FakeDiscord(alerts.Discord):
    def __init__(self, store):
        super().__init__(store, {"alerts": {"discord": True}}, webhook="https://example.invalid/hook")
        self.sent: list[dict] = []

    @property
    def enabled(self):
        return True

    def post(self, payload):
        self.sent.append(payload)
        return True


def test_market_days_count_missed_hours_and_flag_a_hole_longer_than_six_hours(tmp_path):
    st = _store(tmp_path)
    _snapshots(st, _dec1())
    rep = health.report(st, now=datetime(2026, 12, 2, 10, 30, tzinfo=UTC))
    day = next(d for d in rep["market_days"] if d["day"] == "2026-12-01")
    assert day["closed"] and day["snapshots"] == 17 and day["missed"] == 7
    assert day["missed_hours"][0] == "23:00" and day["longest_gap_h"] == 8.0 and day["sales_lost"]
    assert any(p["key"] == "day_gap:2026-12-01" for p in rep["problems"])
    # a day whose files aren't checked out is unknown, not "24 of 24 missed"
    assert all(d["day"] != "2026-11-30" for d in rep["market_days"])


def test_a_gap_is_announced_once_before_the_six_hour_deadline_and_its_end_once(tmp_path):
    st = _store(tmp_path)
    times = _dec1(hole=())[:5]                       # last snapshot 14:04 UTC
    _snapshots(st, times)
    disc = FakeDiscord(st)
    early = health.report(st, now=times[-1] + timedelta(hours=1, minutes=30))
    assert early["status"] == "ok" and health.notify(early, disc) == []

    for minutes in (0, 5, 10, 60):                   # every Nixxle run sees it; one message
        now = times[-1] + timedelta(hours=4, minutes=10 + minutes)
        rep = health.report(st, now=now)
        assert rep["status"] == "alert"
        health.notify(rep, disc, now=now)
    assert len(disc.sent) == 1
    msg = disc.sent[0]["embeds"][0]["description"]
    assert "the sales of the whole gap are lost" in msg and "7:04 am" in msg        # Phoenix time of the snapshot
    assert "Wake it" in msg and "the watch on GitHub has stopped" in msg     # nothing known to be starting runs
    awake = {**rep, "runs": {"mac_tick": {"age_h": 0.1}}}
    assert "collector or Blizzard's feed is stuck" in health._why_stale(awake)
    assert disc.state["health:stale_snapshot"]       # the pipeline's own stale alert stays quiet for this gap

    _snapshots(st, times + [times[-1] + timedelta(hours=5)])
    now = times[-1] + timedelta(hours=5, minutes=20)
    for _ in range(3):
        health.notify(health.report(st, now=now), disc, now=now)
    assert len(disc.sent) == 2
    assert "Collection is back" in disc.sent[1]["embeds"][0]["title"]
    assert "still counted" in disc.sent[1]["embeds"][0]["description"]
    assert "4 hours of prices lost" in disc.sent[1]["embeds"][0]["description"]


def test_a_missed_hour_is_said_once_at_the_first_miss(tmp_path):
    """Dec 15: an hour nobody fetched is said when it is noticed, not at the day's close or in the monthly coach.
    A snapshot is stale at 2 hours (one hour missed), and a short hole that closed before any stale alert is said
    on its own."""
    st = _store(tmp_path)
    times = _dec1(hole=())[:5]                       # 10:04 .. 14:04 UTC
    _snapshots(st, times)
    rep = health.report(st, now=times[-1] + timedelta(hours=2, minutes=5))
    assert any(p["key"] == "stale" for p in rep["problems"])

    # 15:04 never fetched; 16:04 was: one hour lost, no stale alert had been sent
    later = times + [times[-1] + timedelta(hours=2), times[-1] + timedelta(hours=3)]
    _snapshots(st, later)
    disc = FakeDiscord(st)
    now = later[-1] + timedelta(minutes=10)
    for _ in range(3):
        health.notify(health.report(st, now=now), disc, now=now)
    assert len(disc.sent) == 1
    e = disc.sent[0]["embeds"][0]
    assert e["title"] == "1 hour of prices missed" and "7:04 am and 9:04 am" in e["description"]
    # a day later it is no longer reported (it was then)
    assert not any(p["key"].startswith("hole:") for p in health.report(st, now=now + timedelta(hours=25))["problems"])


def test_blizzards_minute_moving_is_not_a_missed_hour(tmp_path):
    st = _store(tmp_path)
    t0 = datetime(2026, 12, 9, 18, 23, tzinfo=UTC)
    times = [t0, t0 + timedelta(hours=1), t0 + timedelta(hours=2, minutes=30), t0 + timedelta(hours=3, minutes=30)]
    _snapshots(st, times)
    rep = health.report(st, now=times[-1] + timedelta(minutes=20))
    assert not any(p["key"].startswith("hole:") for p in rep["problems"]) and rep["status"] == "ok"


def test_a_gap_said_while_open_is_not_said_again_as_a_hole(tmp_path):
    st = _store(tmp_path)
    times = _dec1(hole=())[:5]
    _snapshots(st, times)
    disc = FakeDiscord(st)
    now = times[-1] + timedelta(hours=2, minutes=10)
    health.notify(health.report(st, now=now), disc, now=now)
    _snapshots(st, times + [times[-1] + timedelta(hours=3)])
    now = times[-1] + timedelta(hours=3, minutes=10)
    health.notify(health.report(st, now=now), disc, now=now)
    assert [m["embeds"][0]["title"] for m in disc.sent] == ["Collection has stopped", "Collection is back"]


def test_the_pipelines_own_stale_alert_counts_as_said(tmp_path):
    st = _store(tmp_path)
    times = _dec1(hole=())[:3]
    _snapshots(st, times)
    disc = FakeDiscord(st)
    disc.state["health:stale_snapshot"] = (times[-1] + timedelta(hours=4, minutes=1)).isoformat()
    now = times[-1] + timedelta(hours=4, minutes=30)
    assert health.notify(health.report(st, now=now), disc, now=now) == []
    assert disc.sent == []


def _run(i, name, conclusion, minutes, event="repository_dispatch", status="completed"):
    t = datetime(2026, 11, 30, 10, 0, tzinfo=UTC) + timedelta(minutes=minutes)
    return {"id": i, "name": name, "path": f".github/workflows/{name}.yml", "event": event, "status": status,
            "conclusion": conclusion, "created_at": t.isoformat().replace("+00:00", "Z"), "html_url": f"https://x/{i}"}


def test_a_failing_streak_is_alerted_once_and_cancelled_runs_dont_count(tmp_path):
    # Nov 30, 10:02 to 10:32 UTC: three collect runs failed in a row (a NaN in the forecast after the day closed)
    runs = [_run(1, "collect", "success", -15), _run(2, "collect", "failure", 2), _run(3, "collect", "cancelled", 10),
            _run(4, "collect", "failure", 17), _run(5, "collect", "failure", 32), _run(6, "collect", None, 47, status="in_progress"),
            _run(7, "discord", "success", 40), {"id": 8, "name": "Dependabot", "path": "dynamic/x", "conclusion": "failure",
                                                 "status": "completed", "created_at": "2026-11-30T10:41:00Z"}]
    s = health.summarize_runs(runs, datetime(2026, 11, 30, 11, 0, tzinfo=UTC))
    assert s["workflows"]["collect"]["streak"] == 3 and s["workflows"]["collect"]["first_failed"] == 2
    assert s["workflows"]["collect"]["last_success"].startswith("2026-11-30T09:45")
    assert "Dependabot" not in s["workflows"] and s["mac_tick"]["at"].startswith("2026-11-30T10:47")

    st = _store(tmp_path)
    disc = FakeDiscord(st)
    for _ in range(3):
        rep = health.report(st, now=datetime(2026, 11, 30, 11, 0, tzinfo=UTC), runs=runs)
        health.notify(rep, disc)
    assert rep["status"] == "alert" and len(disc.sent) == 1
    assert "failed 3 runs in a row" in disc.sent[0]["embeds"][0]["description"]


def test_health_command_reads_runs_files_and_tolerates_a_broken_one(tmp_path, monkeypatch, capsys):
    from wowgold.cli import main

    st = _store(tmp_path)
    _snapshots(st, _dec1(hole=())[:3])
    monkeypatch.setenv("WOWGOLD_DATA", str(tmp_path / "d"))
    monkeypatch.setenv("WOWGOLD_CACHE", str(tmp_path / "c"))
    good = tmp_path / "runs.json"
    good.write_text(json.dumps({"workflow_runs": [_run(1, "collect", "failure", i) for i in range(1)]}), encoding="utf-8")
    bad = tmp_path / "empty.json"
    bad.write_text("", encoding="utf-8")
    assert main(["health", "--json", "--runs", str(good), "--runs", str(bad)]) == 0
    rep = json.loads(capsys.readouterr().out)
    assert rep["runs"]["workflows"]["collect"]["streak"] == 1
    assert rep["status"] == "alert"                   # the snapshots are days old by now
    assert main(["health", "--strict"]) == 1


def test_webhook_posts_never_ping_and_give_up_on_a_long_rate_limit(tmp_path, monkeypatch):
    calls = []

    class R:
        def __init__(self, code, body):
            self.status_code, self._body, self.text = code, body, json.dumps(body)

        def json(self):
            return self._body

    answers = [R(503, {}), R(429, {"retry_after": 3600})]
    monkeypatch.setattr(alerts.requests, "post", lambda url, json=None, timeout=None: calls.append(json) or answers.pop(0))
    monkeypatch.setattr(alerts.time, "sleep", lambda s: None)

    class S:
        def get(self, k, d=None):
            return d

    d = alerts.Discord(_store(tmp_path), S(), webhook="https://example.invalid/hook")
    assert d.post({"content": "@everyone look"}) is False       # 503 retried, then an hour-long 429: not waited for
    assert len(calls) == 2 and all(c["allowed_mentions"] == {"parse": []} for c in calls)


def _src_run(i, name, minutes, event, title):
    r = _run(i, name, "success", minutes, event=event)
    r["display_title"] = title
    return r


def test_runs_say_which_trigger_started_them_and_a_failed_tick_is_no_sign_of_life():
    now = datetime(2026, 11, 30, 12, 0, tzinfo=UTC)
    runs = [_src_run(1, "collect", 60, "repository_dispatch", "collect (collect-tick from the Mac)"),
            _src_run(2, "collect", 100, "workflow_dispatch", "collect (external tick)"),
            _src_run(3, "tick", 110, "workflow_dispatch", "tick (external)"),
            _src_run(4, "discord", 115, "workflow_dispatch", "discord"),              # woken by collect: not a trigger
            _src_run(5, "collect", 20, "schedule", "collect (schedule)")]
    runs[2]["conclusion"] = "failure"
    s = health.summarize_runs(runs, now)
    assert s["mac_tick"]["at"].startswith("2026-11-30T11:00") and s["mac_tick"]["age_h"] == 1.0
    assert s["external_tick"]["at"].startswith("2026-11-30T11:40")     # the run the tick started, not the failed tick
    assert s["schedule_tick"]["at"].startswith("2026-11-30T10:20")
    # a failed tick started nothing: not the outside tick's sign of life, and its streak counts like any workflow's
    assert s["workflows"]["tick"]["streak"] == 1
    assert [health.run_source(r) for r in runs] == ["mac", "external", "other", "other", "schedule"]
    # the Mac's and the PC's workflow_dispatch ticks (an Actions-only token) say so in their titles
    mine = [_src_run(6, "collect", 5, "workflow_dispatch", "collect (tick from the Mac)"),
            _src_run(7, "discord", 5, "workflow_dispatch", "discord (tick from the PC)"),
            _src_run(8, "collect", 5, "workflow_dispatch", "collect (full)")]
    assert [health.run_source(r) for r in mine] == ["mac", "mac", "other"]


def test_a_stale_gap_names_what_is_alive_and_a_quiet_outside_tick_is_said_once(tmp_path):
    rep = {"runs": {"mac_tick": {"age_h": 7.0}, "external_tick": {"age_h": 0.2}}}
    msg = health._why_stale(rep)
    assert "the outside tick in the last hour" in msg and "stuck" in msg and "your Mac" not in msg
    rep = {"runs": {"mac_tick": {"age_h": 7.0}, "external_tick": {"age_h": 6.5}}}
    assert "outside tick has been quiet for 6.5 hours" in health._why_stale(rep)
    assert "ALWAYS-ON" in health._why_stale({"runs": {}})          # never set up: say how

    st = _store(tmp_path)
    times = _dec1(hole=())[:5]
    disc = FakeDiscord(st)
    last = times[-1] - timedelta(minutes=30)
    ticks = [_src_run(1, "tick", 0, "workflow_dispatch", "tick (external)")]
    ticks[0]["created_at"] = last.isoformat().replace("+00:00", "Z")
    _snapshots(st, times)
    early = health.report(st, now=times[-1] + timedelta(minutes=20), runs=ticks)
    assert not any(p["key"].startswith("tick_quiet") for p in early["problems"])
    for minutes in (40, 45, 90):                   # snapshots keep coming (the Mac is awake): only the tick is quiet
        now = last + timedelta(minutes=minutes + 60)
        _snapshots(st, times + [t for t in (times[-1] + timedelta(hours=1), times[-1] + timedelta(hours=2)) if t <= now])
        rep = health.report(st, now=now, runs=ticks)
        assert rep["status"] == "warn"
        health.notify(rep, disc, now=now)
    assert len(disc.sent) == 1 and "The outside tick stopped" in disc.sent[0]["embeds"][0]["title"]
    assert "outside tick" in health.text(rep)
    gone = health.report(st, now=last + timedelta(hours=49), runs=ticks)     # turned off on purpose: not a problem
    assert not any(p["key"].startswith("tick_quiet") for p in gone["problems"])


def _commit(at: str) -> dict:
    return {"sha": at, "commit": {"committer": {"date": at}, "author": {"date": at}}}


def test_a_quiet_daily_study_is_said_once_and_only_while_it_runs(tmp_path):
    # Dec 1-5, 2026: the daily study's scheduled task ran nothing; its last write to the agenda was Nov 30, 22:20 UTC
    st = _store(tmp_path)
    _snapshots(st, _dec1(hole=()))
    commits = [_commit("2026-11-30T22:20:00Z"), _commit("2026-11-30T21:50:00Z")]
    fresh = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)          # 14 hours later: nothing to say yet
    rep = health.report(st, now=fresh, study_commits=commits)
    assert not [p for p in rep["problems"] if p["key"].startswith("study_quiet")]
    assert rep["study"]["last"].startswith("2026-11-30T22:20")

    disc = FakeDiscord(st)
    late = datetime(2026, 12, 2, 11, 0, tzinfo=UTC)           # 36.7 hours: said, once however often it is checked
    for h in range(3):
        rep = health.report(st, now=late + timedelta(hours=h), study_commits=commits)
        health.notify(rep, disc)
    said = [m for m in disc.sent if "daily study" in m["embeds"][0]["title"]]
    assert len(said) == 1 and "research/AGENDA.md" in said[0]["embeds"][0]["description"]
    assert "daily study: last wrote" in health.text(rep)

    # a new write ends the episode; a later silence is a new one
    commits = [_commit("2026-12-05T22:30:00Z")] + commits
    assert not [p for p in health.report(st, now=datetime(2026, 12, 6, 12, 0, tzinfo=UTC), study_commits=commits)["problems"]
                if p["key"].startswith("study_quiet")]
    # unread commits (the API call failed), or after the study's last day: nothing is said
    assert health.report(st, now=late, study_commits=None)["study"] is None
    assert health.report(st, now=datetime(2026, 12, 20, tzinfo=UTC), study_commits=commits[1:])["study"] is None


def test_health_command_reads_the_study_commits_and_ignores_an_error_answer(tmp_path, monkeypatch, capsys):
    from wowgold.cli import main

    st = _store(tmp_path)
    _snapshots(st, _dec1(hole=())[:3])
    monkeypatch.setenv("WOWGOLD_DATA", str(tmp_path / "d"))
    monkeypatch.setenv("WOWGOLD_CACHE", str(tmp_path / "c"))
    f = tmp_path / "study.json"
    f.write_text(json.dumps([_commit("2026-11-30T22:20:00Z")]), encoding="utf-8")
    assert main(["health", "--json", "--study-commits", str(f)]) == 0
    rep = json.loads(capsys.readouterr().out)
    if rep["study"] is not None:                              # only while the study runs (to Dec 17 UTC)
        assert rep["study"]["last"].startswith("2026-11-30T22:20")
    f.write_text(json.dumps({"message": "Bad credentials"}), encoding="utf-8")
    assert main(["health", "--json", "--study-commits", str(f)]) == 0
    assert json.loads(capsys.readouterr().out)["study"] is None
