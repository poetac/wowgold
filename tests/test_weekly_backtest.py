"""The weekly forecast backtest (research/forecast/weekly.py): the forward test's date filter and its ledger (a
(model, house, day, horizon) is scored once), the archive download's filters, and the harness's origin-day and
history-window options."""

from __future__ import annotations

import gzip
import importlib.util
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from wowgold import backtest as bt

_P = Path(__file__).parents[1] / "research" / "forecast" / "weekly.py"
_spec = importlib.util.spec_from_file_location("weekly_backtest_t", _P)
wk = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(wk)

MODEL = {"name": "v2", "forecasters": ["engine_v2"], "baselines": ["naive_last"], "commit": "a" * 40,
         "frozen": "2026-12-02"}


def _archive_day(d: Path, house: int, day: str, last: str) -> None:
    """A stand-in archive file: only its name and its last ts matter to the planner."""
    with gzip.open(d / f"h{house}_{day}.csv.gz", "wt") as f:
        f.write(f"ts,item,mkt\n{day}T11:26Z,1,100\n{last},1,100\n")


def _days(d: Path, house: int, first: str, n: int) -> list[str]:
    out = []
    for i in range(n):
        day = (pd.Timestamp(first) + pd.Timedelta(days=i)).strftime("%Y-%m-%d")
        nxt = (pd.Timestamp(day) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
        _archive_day(d, house, day, f"{nxt}T09:26Z")
        out.append(day)
    return out


def test_day_end_and_archive_days(tmp_path):
    assert wk.day_end("2026-12-03").isoformat() == "2026-12-04T10:00:00+00:00"
    _days(tmp_path, 114, "2026-11-28", 3)
    (tmp_path / "raw_114_2026-11-29.csv.gz").write_bytes(b"")          # not an archive day
    assert wk.archive_days(tmp_path, 114) == ["2026-11-28", "2026-11-29", "2026-11-30"]
    assert wk.archive_days(tmp_path, 124) == []
    assert wk.data_end(tmp_path, 114, None) == pd.Timestamp("2026-12-01T09:26Z")


def test_eligible_only_days_after_the_freeze_with_their_targets():
    days = {114: [f"2026-11-{d}" for d in range(28, 31)] + [f"2026-12-0{d}" for d in range(1, 8)], 124: []}
    end = {114: pd.Timestamp("2026-12-08T09:26Z"), 124: pd.Timestamp("2026-12-08T09:26Z")}
    plan = wk.eligible(MODEL, (114, 124), days, end, {"scored": []})
    assert set(plan) == {114}
    assert min(plan[114]) == "2026-12-03"                      # never the freeze day or before
    assert all(d > "2026-12-02" for d in plan[114])
    # Dec 3 closes Dec 4 10:00: +3d needs data to Dec 7 10:00 (there), +5d to Dec 9 (not yet)
    assert plan[114]["2026-12-03"] == [0.25, 0.5, 1.0, 2.0, 3.0]
    # Dec 7 closes Dec 8 10:00, after the data's end: no horizon is complete
    assert "2026-12-07" not in plan[114]
    # Dec 6 closes Dec 7 10:00: +1d lands within the target window of the data's last hour
    assert plan[114]["2026-12-06"] == [0.25, 0.5, 1.0]


def test_eligible_skips_what_the_ledger_has():
    days = {114: ["2026-12-03", "2026-12-04"]}
    end = {114: pd.Timestamp("2026-12-20T09:26Z")}
    led = {"scored": [{"model": "v2", "house": 114, "day": "2026-12-03", "h": 1.0},
                      {"model": "other", "house": 114, "day": "2026-12-04", "h": 1.0}]}
    plan = wk.eligible(MODEL, (114,), days, end, led)
    assert 1.0 not in plan[114]["2026-12-03"] and 0.25 in plan[114]["2026-12-03"]
    assert 1.0 in plan[114]["2026-12-04"]                      # another model's entry does not count


def _rows(house: int, day: str, hs, forecasters=("engine_v2", "naive_last"), items=20, seed=0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    origin = pd.Timestamp(day + "T13:26Z")
    out = []
    for f in forecasters:
        for h in hs:
            for i in range(items):
                a = 1000.0 * (i + 1)
                m = a * math.exp(rng.normal(0, 0.1 if f == "engine_v2" else 0.2))
                out.append({"item": i, "h": float(h), "median": m, "p10": m * 0.8, "p90": m * 1.25, "actual": a,
                            "forecaster": f, "origin": origin, "house": house, "day": day})
    return pd.DataFrame(out)


def test_keep_planned_refuses_days_before_the_freeze():
    plan = {114: {"2026-12-03": [1.0]}}
    rows = pd.concat([_rows(114, "2026-12-03", [1.0, 2.0]), _rows(124, "2026-12-03", [1.0])])
    kept = wk.keep_planned(rows, plan, "2026-12-02")
    assert set(zip(kept["house"], kept["day"], kept["h"])) == {(114, "2026-12-03", 1.0)}
    with pytest.raises(SystemExit):
        wk.keep_planned(_rows(114, "2026-12-02", [1.0]), {114: {"2026-12-02": [1.0]}}, "2026-12-02")


def test_forward_scores_each_day_once(tmp_path):
    arch = tmp_path / "arch"
    arch.mkdir()
    _days(arch, 114, "2026-11-30", 6)            # Nov 30 .. Dec 5; data ends Dec 6 09:26
    frozen = tmp_path / "frozen.json"
    frozen.write_text(json.dumps({"models": [MODEL]}))
    out = tmp_path / "weekly"
    calls = []

    def runner(model, plan, archives, data, hd, tmp):
        calls.append(plan)
        assert all(d > model["frozen"] for days in plan.values() for d in days)
        rows = pd.concat([_rows(h, d, hz, seed=i) for i, (h, days) in enumerate(plan.items())
                          for d, hz in days.items()], ignore_index=True)
        return rows, [{"house": h, "items": 20, "origins": 4} for h in plan]

    s1 = wk.forward(arch, None, out, "2026-12-06", 21, frozen_path=frozen, reps=20, runner=runner)
    assert calls and set(calls[0]) == {114}
    assert set(calls[0][114]) == {"2026-12-03", "2026-12-04"}  # Dec 5 closes Dec 6 10:00, after the data
    led = json.loads((out / "forward.json").read_text())
    keys = {(e["house"], e["day"], e["h"]) for e in led["scored"]}
    assert (114, "2026-12-03", 2.0) in keys and (114, "2026-12-04", 2.0) not in keys
    assert not any(d <= "2026-12-02" for _, d, _ in keys)
    assert (out / "2026-12-06-forward.md").exists() and s1["models"][0]["scored"] == len(keys)
    e = next(x for x in led["scored"] if x["day"] == "2026-12-03" and x["h"] == 1.0)
    assert e["forecasters"]["engine_v2"]["n"] == 20 and "sum_ae_ref" in e["forecasters"]["engine_v2"]

    # the same data again: nothing new, the runner is not even asked, the ledger and the report stay as they were
    calls.clear()
    before = (out / "forward.json").read_text()
    s2 = wk.forward(arch, None, out, "2026-12-06", 21, frozen_path=frozen, reps=20, runner=runner)
    assert calls == [] and s2["models"][0]["scored"] == 0
    assert json.loads((out / "forward.json").read_text())["scored"] == json.loads(before)["scored"]

    # a day later: only what became complete is scored, the report gets a new name
    _days(arch, 114, "2026-12-06", 1)
    wk.forward(arch, None, out, "2026-12-06", 21, frozen_path=frozen, reps=20, runner=runner)
    new = {(h, d, x) for h, days in calls[0].items() for d, hz in days.items() for x in hz}
    assert new and not new & keys
    assert (out / "2026-12-06-forward-2.md").exists()
    led2 = json.loads((out / "forward.json").read_text())
    k2 = [(e["model"], e["house"], e["day"], e["h"]) for e in led2["scored"]]
    assert len(k2) == len(set(k2))
    pooled = wk.pooled_from_ledger(led2, "v2")
    p = next(x for x in pooled if x["forecaster"] == "engine_v2" and x["h"] == 1.0)
    assert p["house_days"] == 3 and p["mae_skill"] > 0
    assert "forward v2" in (out / "LOG.md").read_text()


def test_forward_refuses_a_rescore(tmp_path):
    arch = tmp_path / "arch"
    arch.mkdir()
    _days(arch, 114, "2026-12-03", 2)
    frozen = tmp_path / "frozen.json"
    frozen.write_text(json.dumps({"models": [MODEL]}))
    out = tmp_path / "weekly"
    out.mkdir()
    # the ledger has Dec 3 +0.25d; a runner that returns it anyway (as if planned) must not get it recorded twice
    (out / "forward.json").write_text(json.dumps({"scored": [{"model": "v2", "house": 114, "day": "2026-12-03",
                                                              "h": 0.25, "forecasters": {}}], "runs": []}))

    def runner(model, plan, archives, data, hd, tmp):
        assert 0.25 not in plan[114]["2026-12-03"]
        return _rows(114, "2026-12-03", [0.25, 0.5]), []

    wk.forward(arch, None, out, "2026-12-05", 21, frozen_path=frozen, reps=20, runner=runner)
    led = json.loads((out / "forward.json").read_text())
    k = [(e["day"], e["h"]) for e in led["scored"]]
    assert k.count(("2026-12-03", 0.25)) == 1 and ("2026-12-03", 0.5) in k


class _Resp:
    def __init__(self, data=None, content=b""):
        self._d, self.content = data, content

    def raise_for_status(self):
        return None

    def json(self):
        return self._d


def test_download_keeps_only_archive_days(tmp_path):
    gz = gzip.compress(b"ts,item,mkt\n")
    rel = [{"id": 1, "tag_name": "archive-2026-11"}, {"id": 2, "tag_name": "raw-2026-11"},
           {"id": 3, "tag_name": "sync-auctionator"}]
    assets = {1: [{"id": 10, "name": "h114_2026-11-28.csv.gz", "size": 10},
                  {"id": 11, "name": "rawb114_2026-11-28.csv.gz", "size": 10},
                  {"id": 12, "name": "../h114_2026-11-29.csv.gz", "size": 10},
                  {"id": 13, "name": "h111_2026-11-29.csv.gz", "size": 10},
                  {"id": 14, "name": "h117_2026-11-29.csv.gz", "size": 10**9}],
              2: [{"id": 20, "name": "h114_2026-11-30.csv.gz", "size": 10}]}
    seen = []

    def get(url, headers=None, timeout=None):
        seen.append(url)
        assert headers["Authorization"] == "Bearer t"
        if url.split("?")[0].endswith("/releases"):
            return _Resp(rel if "page=1" in url else [])
        if "/releases/assets/" in url:
            assert headers["Accept"] == "application/octet-stream"
            return _Resp(content=gz if url.endswith("/10") else b"<html>not gzip</html>")
        rid = int(url.split("/releases/")[1].split("/")[0])
        return _Resp(assets.get(rid, []) if "page=1" in url else [])

    got = wk.download_archives(tmp_path / "a", "o/r", "t", get=get)
    assert got == ["h114_2026-11-28.csv.gz"]                  # 13 was not gzip, 14 too big, the rest not ours
    assert sorted(p.name for p in (tmp_path / "a").iterdir()) == ["h114_2026-11-28.csv.gz"]
    assert not any("/releases/2/" in u or "/releases/3/" in u for u in seen)
    with pytest.raises(SystemExit):
        wk.download_archives(tmp_path / "a", "o/r", "t", get=get)   # never into a directory with files


def _market(hours: int = 96, items: int = 6, seed: int = 1) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    ts = pd.date_range(pd.Timestamp("2026-11-28T07:26Z"), periods=hours, freq="h")
    rows = []
    for i in range(items):
        lvl = 1000.0 * (i + 1)
        for t in ts:
            lvl *= math.exp(rng.normal(0, 0.03))
            p = round(lvl)
            rows.append({"ts": t, "item": 100 + i, "n": 5, "qty": 20, "min": p, "mkt": p, "p10": p, "p25": p,
                         "p50": p, "d5": 5, "d10": 10, "d25": 20, "cost10": 10 * p, "sold_lo": 1, "sold_hi": 2,
                         "new_qty": 1, "gap_h": 1.0, "sold_sure": 0})
    return pd.DataFrame(rows)


def test_run_house_origin_days_and_history_window():
    df = _market()
    seen = []

    def probe(hist, view, now, horizons, env):
        seen.append((now, hist["ts"].min()))
        return bt.REGISTRY["naive_last"](hist, view, now, horizons, env)

    bt.REGISTRY["_probe"] = probe
    try:
        env = bt.BacktestEnv(house=111)
        res = bt.run_house(111, "unused", horizons=(0.25,), forecasters=["_probe"], env=env, hourly=df,
                           origin_days={"2026-11-29"}, history_days=0)
    finally:
        bt.REGISTRY.pop("_probe", None)
    assert seen and all(bt.market_day(now) == "2026-11-29" for now, _ in seen)
    assert set(res["rows"]["day"]) == {"2026-11-29"}
    # a window of 0 days: each origin sees its own UTC day only
    assert all(first >= now.floor("D") for now, first in seen)


def test_item_cap_keeps_the_rows_in_budget():
    assert wk.item_cap(4, 5) is None                          # four days: every tracked item
    caps = [wk.item_cap(d, 5) for d in (7, 14, 28)]
    assert caps == sorted(caps, reverse=True) and all(c >= wk.MIN_ITEMS for c in caps)
    c = wk.item_cap(28, 5)
    assert 5 * 112 * 7 * 5 * c <= wk.ROW_BUDGET
