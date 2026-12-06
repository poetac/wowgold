"""The data branch survives its loss (docs/RECOVERY.md): a backup bundle made by the real script, the branch wiped, the
bundle cloned back and `restore.refill` run over the archive files gives back the same hourly rows, daily rows and
order-book shapes the collector wrote, including the days closed after the backup. And the weekly squash refuses to
erase the history of a tree that lost its derived data."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import pandas as pd
import pytest

from wowgold.store import COMPACT_HOURLY_COLUMNS, Store

REPO = Path(__file__).resolve().parents[1]
HOUSES = [114, 117, 111]


def _git(cwd, *args, env=None):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False, env=env, encoding="utf-8")


def _no_identity_env() -> dict:
    """A runner with no git identity, and git told not to guess one (the backup workflow's situation)."""
    env = {k: v for k, v in os.environ.items()
           if k not in ("GITHUB_REPOSITORY", "GH_TOKEN", "GITHUB_TOKEN") and not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_COUNT="1",
               GIT_CONFIG_KEY_0="user.useConfigOnly", GIT_CONFIG_VALUE_0="true")
    return env


def _backup(data: Path) -> subprocess.CompletedProcess:
    return subprocess.run(["bash", ".github/scripts/squash-data.sh", "-C", str(data), "backup"], capture_output=True,
                          text=True, env=_no_identity_env(), cwd=str(REPO), encoding="utf-8")


def _snapshot(store: Store, end: datetime) -> dict:
    hourly = {}
    for h in HOUSES:
        f = store.load_hourly(h, days=6, end=end)
        hourly[h] = f[f["ts"] < pd.Timestamp(end)].sort_values(["ts", "item"]).reset_index(drop=True)
    daily = {h: store.load_daily(h).sort_values(["day", "item"]).reset_index(drop=True) for h in HOUSES}
    book = {p.name: p.read_bytes() for p in sorted((store.root / "learn" / "book" / "114").glob("*.csv.gz"))}
    return {"hourly": hourly, "daily": daily, "book": book}


@pytest.fixture(scope="module")
def lost_and_restored(tmp_path_factory):
    from wowgold import collect as _collect
    from wowgold.collect import run_collection
    from wowgold.config import Paths, Settings
    from wowgold.restore import refill
    from wowgold.selftest import ITEMS, META, FakeClient, SimMarket

    tmp = tmp_path_factory.mktemp("recovery")
    keep = {k: os.environ.get(k) for k in ("WOWGOLD_DATA", "WOWGOLD_CACHE", "WOWGOLD_SITE_OUT")}
    os.environ["WOWGOLD_DATA"], os.environ["WOWGOLD_CACHE"] = str(tmp / "data"), str(tmp / "cache")
    os.environ["WOWGOLD_SITE_OUT"] = str(tmp / "site")
    try:
        paths = Paths()
        paths.ensure()
        settings = Settings.load(paths)
        settings.raw["game"]["houses"].update(hourly=list(HOUSES), hourly_compact=[111], daily_only=[],
                                              watch=[])      # the simulated API answers every house id
        settings.raw["tracking"]["secondary_hourly_items"] = 5
        store = Store(paths.data, paths.cache)
        store.add_items_meta(META)
        tracked = sorted(ITEMS)
        store.write_json("state/tracked.json", {"day": "2026-11-25", "items": tracked, "complete": True}, indent=None)
        sim = SimMarket(datetime(2026, 11, 26, 0, tzinfo=timezone.utc))
        client = FakeClient(sim)

        def run(steps):
            with mock.patch.object(_collect, "now_utc", lambda: sim.t + timedelta(minutes=1)):
                for _ in range(steps):
                    sim.step()
                    run_collection(client, settings, paths, tracked)

        run(12)                                   # Nov 26 12:00: market day Nov 25 closed
        data = paths.data
        _git(data, "init", "-q", "-b", "data")
        _git(data, "add", "-A")
        _git(data, "-c", "user.name=t", "-c", "user.email=t@example.org", "commit", "-qm", "rows")
        r = _backup(data)                          # the backup, as the workflow runs it: no identity configured
        bundle = tmp / f"derived-{datetime.now(timezone.utc).date().isoformat()}.bundle"
        assert r.returncode == 0 and bundle.exists(), r.stdout + r.stderr

        run(48)                                   # two more market days close after the backup (Nov 26, Nov 27)
        end = datetime(2026, 11, 28, 10, tzinfo=timezone.utc)   # the start of the market day still open
        truth = _snapshot(Store(paths.data, paths.cache), end)

        # the release archives: every closed day's file, named as archive.upload_closed_days names them
        arch = tmp / "arch"
        arch.mkdir()
        for p in sorted(paths.cache.glob("archive_*_*.csv.gz")):
            _, h, day = p.name[: -len(".csv.gz")].split("_", 2)
            shutil.copy(p, arch / f"h{h}_{day}.csv.gz")

        shutil.rmtree(data)                       # the branch is lost
        _git(tmp, "clone", "-q", "-b", "backup-derived", str(bundle), str(data))
        restored = Store(paths.data, tmp / "fresh-cache")
        assert not (data / "hourly").exists()     # the bundle holds derived data only
        before = _snapshot(restored, end)
        now = sim.t + timedelta(minutes=5)
        dry = refill(restored, settings, arch, now=now, dry_run=True)
        rep = refill(restored, settings, arch, now=now)
        again = refill(restored, settings, arch, now=now)
        yield {"truth": truth, "before": before, "after": _snapshot(restored, end), "rep": rep, "dry": dry,
               "again": again, "store": restored, "settings": settings, "arch": arch, "now": now}
    finally:
        for k, val in keep.items():
            if val is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = val


def test_the_backup_lacks_what_came_after_it(lost_and_restored):
    before, truth = lost_and_restored["before"], lost_and_restored["truth"]
    assert all(f.empty for f in before["hourly"].values())
    assert set(before["daily"][114]["day"]) == {"2026-11-25"}
    assert set(truth["daily"][114]["day"]) == {"2026-11-25", "2026-11-26", "2026-11-27"}


def test_refill_gives_back_the_hourly_rows_of_every_house(lost_and_restored):
    truth, after = lost_and_restored["truth"], lost_and_restored["after"]
    for h in HOUSES:
        assert len(truth["hourly"][h]) > 100, h
        pd.testing.assert_frame_equal(after["hourly"][h], truth["hourly"][h], check_dtype=False, obj=f"hourly {h}")


def test_refill_gives_back_the_daily_rows_closed_after_the_backup(lost_and_restored):
    truth, after, rep = lost_and_restored["truth"], lost_and_restored["after"], lost_and_restored["rep"]
    for h in HOUSES:
        pd.testing.assert_frame_equal(after["daily"][h], truth["daily"][h], check_dtype=False, obj=f"daily {h}")
        assert rep["daily_days"][str(h)] == ["2026-11-26", "2026-11-27"]      # the backup's day was left alone


def test_refill_gives_back_the_order_book_shapes_byte_for_byte(lost_and_restored):
    truth, after = lost_and_restored["truth"], lost_and_restored["after"]
    assert truth["book"] and after["book"] == truth["book"]


def test_compact_houses_get_compact_files_and_closed_days_are_gzipped(lost_and_restored):
    store = lost_and_restored["store"]
    p = store.root / "hourly" / "111" / "2026-11" / "2026-11-26.csv.gz"
    assert p.exists() and not p.with_suffix("").exists()
    head = pd.read_csv(p, nrows=0).columns.tolist()
    assert head == COMPACT_HOURLY_COLUMNS
    assert (store.root / "hourly" / "114" / "2026-11" / "2026-11-26.csv").exists()      # the primary stays plain
    plain = pd.read_csv(store.root / "hourly" / "114" / "2026-11" / "2026-11-26.csv", dtype=str)
    assert not plain["qty"].str.contains(".", regex=False).any()       # whole numbers stay whole: no 123.0


def test_refill_is_idempotent_and_the_dry_run_writes_nothing(lost_and_restored):
    rep, dry, again = lost_and_restored["rep"], lost_and_restored["dry"], lost_and_restored["again"]
    assert dry["hourly_rows"] == rep["hourly_rows"] > 0 and dry["daily_days"] == rep["daily_days"]
    assert again["hourly_rows"] == 0 and again["daily_days"] == {} and again["book_days"] == []
    assert rep["not_restorable"]                       # it says what it cannot bring back


def test_restore_cli_refuses_a_broken_archive_file(lost_and_restored, tmp_path, monkeypatch, capsys):
    from wowgold import cli

    bad = tmp_path / "arch"
    bad.mkdir()
    (bad / "h114_2026-11-26.csv.gz").write_text("<html>not found</html>", encoding="utf-8")
    monkeypatch.setenv("WOWGOLD_DATA", str(tmp_path / "d"))
    monkeypatch.setenv("WOWGOLD_CACHE", str(tmp_path / "c"))
    assert cli.main(["restore", "--archives", str(bad)]) == 2
    assert "not a gzip file" in capsys.readouterr().out
    assert not (tmp_path / "d" / "hourly").exists()


# ------------------------------------------------------------------- the squash tripwire
def _repo_with(tmp_path: Path, n_daily: int, recorded: int | None) -> tuple[Path, Path]:
    remote = tmp_path / "remote.git"
    _git(tmp_path, "init", "-q", "--bare", "-b", "data", str(remote))
    a = tmp_path / "a"
    _git(tmp_path, "clone", "-q", str(remote), str(a))
    _git(a, "checkout", "-q", "-b", "data")
    for k, v in (("user.name", "t"), ("user.email", "t@example.org")):
        _git(a, "config", k, v)
    (a / "daily" / "114").mkdir(parents=True)
    for i in range(n_daily):
        (a / "daily" / "114" / f"2026-{i + 1:02d}.csv").write_text("derived\n", encoding="utf-8")
    m = {"squashed": (datetime.now(timezone.utc).date() - timedelta(days=8)).isoformat()}
    if recorded is not None:
        m["derived_files"] = recorded
    (a / "state").mkdir()
    (a / "state" / "maintenance.json").write_text(json.dumps(m), encoding="utf-8")
    _git(a, "add", "-A")
    _git(a, "commit", "-qm", "one")
    (a / "f.txt").write_text("two\n", encoding="utf-8")
    _git(a, "add", "-A")
    _git(a, "commit", "-qm", "two")
    _git(a, "push", "-q", "origin", "data")
    return remote, a


def _weekly(a: Path) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k not in ("GITHUB_REPOSITORY", "GH_TOKEN", "GITHUB_TOKEN")}
    return subprocess.run(["bash", ".github/scripts/squash-data.sh", "-C", str(a), "weekly"], capture_output=True,
                          text=True, env=env, cwd=str(REPO), encoding="utf-8")


def test_the_squash_refuses_a_tree_that_lost_its_derived_data(tmp_path):
    remote, a = _repo_with(tmp_path, n_daily=3, recorded=10)
    r = _weekly(a)
    assert r.returncode == 3 and "squash refused" in r.stdout, r.stdout + r.stderr
    assert int(_git(remote, "rev-list", "--count", "data").stdout) == 2           # history untouched


def test_the_squash_records_the_count_it_checks_next_time(tmp_path):
    remote, a = _repo_with(tmp_path, n_daily=10, recorded=10)
    r = _weekly(a)
    assert r.returncode == 0 and "history before" in r.stdout, r.stdout + r.stderr
    assert int(_git(remote, "rev-list", "--count", "data").stdout) == 1
    m = json.loads(_git(remote, "show", "data:state/maintenance.json").stdout)
    assert m["derived_files"] == 10
