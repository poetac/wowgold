"""The outside tick (wowgold.tick, .github/workflows/tick.yml): it starts collect only when Blizzard can have a new
snapshot and none is waiting, and Nixxle unless one is waiting or just ran, so extra ticks never pile up a queue."""

from __future__ import annotations

import ast
import re
import json
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

from wowgold import tick

UTC = timezone.utc
ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 2, 3, 8, tzinfo=UTC)


def _lm(ts: datetime | None, house="114"):
    return {house: {"ts": ts.isoformat()}} if ts else {}


def _run(status="completed", minutes_ago=30):
    return {"status": status, "created_at": (NOW - timedelta(minutes=minutes_ago)).isoformat().replace("+00:00", "Z")}


def test_collect_is_due_an_hour_after_the_snapshot_and_not_before():
    snap = datetime(2026, 12, 2, 2, 4, tzinfo=UTC)             # Blizzard's :04 snapshot
    assert tick.collect_due(_lm(snap), snap + timedelta(minutes=64))[0]
    assert tick.collect_due(_lm(snap), snap + timedelta(minutes=50))[0]
    due, why = tick.collect_due(_lm(snap), snap + timedelta(minutes=24))
    assert not due and "24 minutes old" in why
    # unknown is due: no file, the wrong shape, no primary house, a broken time
    for lm in (None, [], {}, {"111": {"ts": snap.isoformat()}}, {"114": {"ts": "soon"}}, {"114": "x"}):
        assert tick.collect_due(lm, NOW)[0]


def test_the_run_after_a_market_day_ends_is_due_even_with_a_fresh_snapshot():
    snap = datetime(2026, 12, 2, 9, 45, tzinfo=UTC)            # the minute moved to :45; the day ends at 10:00 UTC
    assert not tick.collect_due(_lm(snap), snap + timedelta(minutes=10))[0]
    due, why = tick.collect_due(_lm(snap), snap + timedelta(minutes=20))
    assert due and "market day" in why


def test_a_waiting_collect_run_or_a_recent_nixxle_run_makes_the_tick_start_nothing():
    old = _lm(NOW - timedelta(minutes=64))
    d = tick.decide(old, {"workflow_runs": [_run()]}, {"workflow_runs": [_run(minutes_ago=6)]}, now=NOW)
    assert d["collect"] and d["nixxle"]
    d = tick.decide(old, {"workflow_runs": [_run("pending", 2), _run()]}, {"workflow_runs": [_run("queued", 1)]}, now=NOW)
    assert not d["collect"] and "already waiting" in d["collect_why"]
    assert not d["nixxle"] and "waiting" in d["nixxle_why"]
    d = tick.decide(old, None, [_run(minutes_ago=2)], now=NOW)             # the Mac is awake and just ticked it
    assert d["collect"] and not d["nixxle"]
    # an in-progress collect run doesn't block: it may have fetched before the snapshot came
    assert tick.decide(old, [_run("in_progress", 1)], None, now=NOW)["collect"]


def test_the_command_writes_github_output_lines_and_survives_broken_files(tmp_path, capsys, monkeypatch):
    # the command reads the real clock: pin it, or the run fails in the five minutes after a market day ends (10:00
    # UTC), when a snapshot from before the boundary is due again (CI of Dec 20, 10:02 UTC)
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW.astimezone(tz) if tz else NOW.replace(tzinfo=None)

    monkeypatch.setattr(tick, "datetime", Clock)
    lm = tmp_path / "lm.json"
    lm.write_text(json.dumps(_lm(NOW - timedelta(minutes=5))), encoding="utf-8")
    bad = tmp_path / "bad.json"
    bad.write_text('{"message": "Not Found"', encoding="utf-8")
    assert tick.main(["--last-modified", str(lm), "--collect-runs", str(bad), "--discord-runs", str(tmp_path / "none")]) == 0
    out = capsys.readouterr()
    assert out.out.splitlines() == ["collect=false", "nixxle=true", "owner_steady=false"] and "5 minutes old" in out.err
    tick.main(["--last-modified", str(bad)])
    assert capsys.readouterr().out.splitlines()[0] == "collect=true"      # fail open


def test_tick_module_needs_only_the_standard_library():
    # tick.yml runs it with the runner's python3 and nothing installed
    tree = ast.parse((ROOT / "src" / "wowgold" / "tick.py").read_text(encoding="utf-8"))
    mods = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    mods |= {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module and not n.level}
    assert mods <= set(sys.stdlib_module_names) | {"__future__"}, mods


def test_cloudflare_worker(tmp_path):
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    r = subprocess.run([node, "--test", str(ROOT / "ops" / "cloudflare" / "worker.test.mjs")], capture_output=True,
                       text=True, timeout=120, cwd=tmp_path, encoding="utf-8")
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    toml = (ROOT / "ops" / "cloudflare" / "wrangler.toml").read_text(encoding="utf-8")
    assert "GITHUB_TOKEN" not in toml.split("[vars]", 1)[1]        # the token is a secret, never a var


def _wf(name):
    d = yaml.safe_load((ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8"))
    if True in d:
        d["on"] = d.pop(True)
    return d


def test_tick_workflow_starts_runs_and_writes_nothing():
    d = _wf("tick.yml")
    assert set(d["on"]) == {"workflow_dispatch"}                 # the least-privileged endpoint (Actions: write)
    assert d["permissions"] == {"contents": "read", "actions": "write"}
    assert d["concurrency"]["group"] != "data-writer"            # it holds no lock: a tick never waits behind a run
    runs = "\n".join(st.get("run") or "" for st in d["jobs"]["tick"]["steps"])
    assert "gh workflow run collect.yml -f source=external" in runs
    assert "gh workflow run discord.yml -f source=external" in runs
    assert "git push" not in runs and "commit-push" not in runs
    assert "external" in d["run-name"]


def test_collect_and_nixxle_say_in_their_title_who_started_them():
    # the health check reads `display_title` (health.run_source): the words must match
    for name in ("collect.yml", "discord.yml"):
        d = _wf(name)
        assert d["on"]["workflow_dispatch"]["inputs"]["source"]["default"] == ""
        assert "'external'" in d["run-name"] and "external tick" in d["run-name"]
        assert "repository_dispatch" in d["run-name"]


def test_after_the_day_boundary_one_collect_is_enough():
    """With a snapshot from 09:45 every tick after 10:00 saw "a market day ended" and started another collect that
    found the same snapshot, until Blizzard's next one."""
    snap = datetime(2026, 12, 2, 9, 45, tzinfo=UTC)
    now = datetime(2026, 12, 2, 10, 25, tzinfo=UTC)
    started = {"status": "completed", "created_at": "2026-12-02T10:06:00Z"}
    before = {"status": "completed", "created_at": "2026-12-02T09:46:00Z"}
    assert tick.decide(_lm(snap), [before], None, now=now)["collect"]
    d = tick.decide(_lm(snap), [started, before], None, now=now)
    assert not d["collect"] and "since the market day ended" in d["collect_why"]


def _owner_run(minutes_ago, event="repository_dispatch", title="collect (collect-tick from the Mac)"):
    return {"status": "completed", "event": event, "display_title": title,
            "created_at": (NOW - timedelta(minutes=minutes_ago)).isoformat().replace("+00:00", "Z")}


def test_the_owner_is_steady_only_with_a_run_in_each_third_of_the_last_hour():
    # the Mac's rhythm: collect about every 15 minutes, Nixxle about every 5
    mac = [_owner_run(m) for m in (2, 17, 32, 47)]
    assert tick.owner_steady(mac, None, now=NOW)[0]
    assert tick.owner_steady(None, {"workflow_runs": [_owner_run(m, title="discord (nixxle-tick from the Mac)")
                                                      for m in range(1, 60, 5)]}, now=NOW)[0]
    # the PC's heartbeat counts too
    pc = [_owner_run(m, "workflow_dispatch", "collect (tick from the PC)") for m in (5, 25, 45)]
    assert tick.owner_steady(pc, None, now=NOW)[0]
    # the Mac fell asleep 30 minutes ago; or it just woke up
    steady, why = tick.owner_steady([_owner_run(m) for m in (31, 46)], None, now=NOW)
    assert not steady and "1 of the last three" in why
    assert not tick.owner_steady([_owner_run(1)], None, now=NOW)[0]
    # runs nobody's computer started never count: the schedule, the outside tick, the watch itself, a push
    others = [{**_owner_run(m, "schedule", "collect (schedule)")} for m in (2, 22, 42)]
    others += [_owner_run(m, "workflow_dispatch", t) for m in (3, 23, 43)
               for t in ("collect (external tick)", "collect (night watch)", "collect (full)")]
    assert not tick.owner_steady(others, None, now=NOW)[0]
    assert not tick.owner_steady(None, {"message": "Not Found"}, now=NOW)[0]


def test_the_night_watch_relays_around_the_clock_and_stays_bounded():
    """watch.yml keeps one watch alive around the clock (Dec 14: a watch that stood down while the Mac was awake
    could only come back with GitHub's thin schedule). It rests while the owner's computer ticks, hands over to one
    successor at the end of its window only when no other watch is running or waiting, can be switched off, and
    writes nothing. The runs it starts never start a watch; collect (the owner's ticks, the schedule) and Nixxle (the
    schedule) restart a broken chain only when no watch is alive."""
    d = _wf("watch.yml")
    assert set(d["on"]) == {"workflow_dispatch", "schedule"}
    assert "source" in d["on"]["workflow_dispatch"]["inputs"]
    for c in d["on"]["schedule"]:
        assert all(int(m) % 60 not in (0, 59, 1) for m in c["cron"].split()[0].split(","))   # off the top of the hour
    assert d["permissions"] == {"contents": "read", "actions": "write"}
    assert d["concurrency"] == {"group": "watch", "cancel-in-progress": False}      # one at a time, one waiting
    assert "'relay'" in d["run-name"] and "'owner'" in d["run-name"]
    job = d["jobs"]["watch"]
    assert job["timeout-minutes"] < 360                                              # GitHub's 6-hour job limit
    steps = job["steps"]
    loop = next(st["run"] for st in steps if "while :" in (st.get("run") or ""))
    assert "gh workflow run collect.yml -f source=watch" in loop
    assert "gh workflow run discord.yml -f source=watch" in loop
    assert "watch.yml" not in loop                                                   # the loop never starts a watch
    # it rests (starts nothing) while the owner's computer is steady: both starts sit in the else branch
    rest = loop.index("owner_steady=true"), loop.index("else"), loop.index("gh workflow run collect.yml"), loop.index("gh workflow run discord.yml")
    assert rest[0] < rest[1] < rest[2] < rest[3]
    relay = [st for st in steps if "watch.yml" in (st.get("run") or "")]
    assert len(relay) == 1 and relay[0]["if"] == "${{ !cancelled() && vars.WATCH_RELAY != 'off' }}"   # off switch; relays after a failed loop too
    r = relay[0]["run"]
    assert r.count("-f source=relay") == 2 and 'status != \\"completed\\"' in r and "exit 0" in r
    assert r.index("exit 0") < r.index("gh workflow run watch.yml")                 # no relay while another is alive
    for st in steps:
        assert "git push" not in (st.get("run") or "") and "commit-push" not in (st.get("run") or "")
    loop_end = int(re.search(r'"\$elapsed" -ge (\d+) \]; then\s+echo "::notice title=Watch::window', loop).group(1))
    assert loop_end + 600 + 120 < job["timeout-minutes"] * 60                        # ends itself before the limit
    expect = {"collect.yml": "github.event_name == 'schedule' || github.event_name == 'repository_dispatch' || "
                             "inputs.source == 'mac' || inputs.source == 'pc'",
              "discord.yml": "github.event_name == 'schedule'"}
    for name, cond in expect.items():
        w = _wf(name)
        assert "'watch'" in w["run-name"] and "night watch" in w["run-name"]
        starts = [st for j in w["jobs"].values() for st in j.get("steps") or [] if "watch.yml" in (st.get("run") or "")]
        assert len(starts) == 1 and starts[0]["if"] == cond
        assert starts[0].get("continue-on-error") is True
        assert 'select(.status != "completed")' in starts[0]["run"] and '[ "$alive" = "0" ]' in starts[0]["run"]
    # a watch started by the owner's tick is titled so; a scheduled one is not
    assert "'owner'" in _wf("collect.yml")["jobs"]["run"]["steps"][1]["env"]["SOURCE"]