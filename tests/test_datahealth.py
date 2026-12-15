"""Data audit of Dec 15, 2026: the data line (wowgold.datahealth), the save's own time on the coach, an older save
never taking back newer skills, and a weekly workflow's first failure said at once."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from wowgold import datahealth, health, ledger
from wowgold.store import Store

from test_health import _dec1, _snapshots

UTC = timezone.utc
NOW = datetime(2026, 12, 2, 12, 0, tzinfo=UTC)


def _store(tmp_path):
    return Store(tmp_path / "d", tmp_path / "c")


def _inv(saved: datetime, version="0.6.0") -> dict:
    return {"addon_version": version, "addon_written": saved.timestamp(),
            "chars": {"Ada": {"name": "Ada", "level": 47, "savedAt": saved.timestamp(),
                              "professions": [{"name": "Enchanting", "rank": 120, "max": 150}]}}}


def test_the_line_says_how_old_each_input_is_and_warns_on_a_hole_and_an_old_save(tmp_path):
    st = _store(tmp_path)
    _snapshots(st, _dec1() + [NOW - timedelta(minutes=50)])
    dh = datahealth.build(st, None, NOW, _inv(NOW - timedelta(hours=30)))
    keys = {i["key"]: i for i in dh["items"]}
    assert dh["status"] == "warn" and dh["line"].startswith("Data: ")
    assert keys["prices"]["ok"] and "50 min old" in keys["prices"]["text"]
    assert not keys["market_day"]["ok"] and "17 of 24 hours" in keys["market_day"]["text"]
    assert not keys["save"]["ok"] and "30 h old" in keys["save"]["text"] and "/reload" in keys["save"]["text"]
    assert dh["save_age_h"] == 30.0


def test_a_fresh_save_and_full_day_read_ok_and_an_older_addon_is_named(tmp_path):
    st = _store(tmp_path)
    _snapshots(st, _dec1(hole=()) + [NOW - timedelta(minutes=10)])
    repo = tmp_path / "repo"
    (repo / "addon" / "WowGold").mkdir(parents=True)
    (repo / "addon" / "WowGold" / "WowGold.lua").write_text('WG.version = "0.7.0"\n', encoding="utf-8")
    dh = datahealth.build(st, None, NOW, _inv(NOW - timedelta(hours=3)), repo)
    keys = {i["key"]: i for i in dh["items"]}
    assert keys["prices"]["ok"] and keys["market_day"]["ok"] and keys["save"]["ok"]
    assert not keys["addon"]["ok"] and "0.6.0" in keys["addon"]["text"] and "0.7.0" in keys["addon"]["text"]
    dh = datahealth.build(st, None, NOW, _inv(NOW - timedelta(hours=3), version="0.7.0"), repo)
    assert dh["status"] == "ok" and "addon" not in {i["key"] for i in dh["items"]}


def test_save_time_is_the_games_write_not_the_upload(tmp_path):
    saved = datetime(2026, 12, 14, 21, 25, tzinfo=UTC)
    inv = _inv(saved)
    inv["updated"] = "2026-12-15T02:09:00+00:00"        # the ingest ran hours later: not the save's age
    assert datahealth.save_time(inv) == saved
    inv["chars"]["Ada"].pop("savedAt")                  # an inventory from before savedAt: the upload's writtenAt
    assert datahealth.save_time(inv) == saved
    assert datahealth.save_time({"chars": {}}) is None


def test_an_older_save_never_takes_back_newer_skills_or_level():
    merged: dict = {}
    new = {"name": "Ada", "level": 47, "professions": [{"name": "Enchanting", "rank": 150}], "recipes": {"Enchanting": {}}}
    old = {"name": "Ada", "level": 46, "professions": [{"name": "Enchanting", "rank": 120}], "recipes": {"Enchanting": {}}}
    ledger._merge_char(merged, new, 2000.0)
    ledger._merge_char(merged, old, 1000.0)            # the other computer's copy, saved before the session
    assert merged["level"] == 47 and merged["professions"][0]["rank"] == 150
    assert merged["savedAt"] == 2000.0 and merged["profsAt"] == 2000.0
    newer = dict(old, level=48, professions=[{"name": "Enchanting", "rank": 160}])
    ledger._merge_char(merged, newer, 3000.0)
    assert merged["level"] == 48 and merged["professions"][0]["rank"] == 160 and merged["savedAt"] == 3000.0


def test_a_weekly_workflow_is_alerted_at_its_first_failure_and_a_frequent_one_at_three():
    now = datetime(2026, 12, 15, 2, 0, tzinfo=UTC)

    def run(i, path, name, concl, h):
        return {"id": i, "path": path, "name": name, "status": "completed", "conclusion": concl,
                "created_at": (now - timedelta(hours=h)).isoformat(), "event": "schedule"}
    runs = [run(1, ".github/workflows/forecast-backtest.yml", "forecast-backtest", "failure", 7),
            run(2, ".github/workflows/forecast-backtest.yml", "forecast-backtest", "success", 300),
            run(3, ".github/workflows/collect.yml", "collect", "failure", 1),
            run(4, ".github/workflows/collect.yml", "collect", "success", 2)]

    class S:
        root = None

        def read_json(self, *_a, **_k):
            return {}
    import wowgold.health as h
    old = h.snapshot_times
    h.snapshot_times = lambda *a, **k: []
    try:
        rep = health.report(S(), now=now, runs=runs)
    finally:
        h.snapshot_times = old
    fails = [p for p in rep["problems"] if p["key"].startswith("fail:")]
    assert [p["workflow"] for p in fails] == ["forecast-backtest"]
    assert "failed its last run" in fails[0]["text"]
