"""research/studies/server_lifecycle.py (LC1 to LC4) and power_leveling_goods.py (H10) run end to end on a planted
store before their scheduled days (H10 Dec 16, LC4 Jan 12, M1 Jan 1, M2 Jan 31, M3 Mar 1): a script that breaks on
the day loses the reading, and nothing tested them until Dec 5."""
import importlib.util
import io
import json
import sys
from contextlib import redirect_stdout
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from wowgold.store import DAILY_COLUMNS

STUDIES = Path(__file__).resolve().parents[1] / "research" / "studies"
HOUSES = [114, 111, 113, 116, 117, 120, 124]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, STUDIES / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _span(a, b):
    d0, d1 = date.fromisoformat(a), date.fromisoformat(b)
    return [(d0 + timedelta(days=k)).isoformat() for k in range((d1 - d0).days + 1)]


@pytest.fixture(scope="module")
def planted(tmp_path_factory):
    """Every frozen good of the lifecycle baskets plus 120 control commodities on seven houses, Nov 28 to Feb 28.
    Planted: scarce_endgame +40% from Dec 20 on; leveling_metal -20%; everything else flat."""
    root = tmp_path_factory.mktemp("ds")
    fr = pd.read_csv(STUDIES / "data" / "lifecycle_2026-12-01.csv")
    names = dict(zip(fr["item"], fr["name"]))
    basket = dict(zip(fr["item"], fr["basket"]))
    level = {(int(r.house), int(r.item)): float(r.base) for r in fr.itertuples() if str(r.base) not in ("", "nan")}
    control = list(range(900000, 900120))
    meta = [{"id": int(i), "name": n, "class_id": 7, "subclass_id": 9, "level": 50} for i, n in names.items()]
    meta += [{"id": i, "name": f"Control good {i}", "class_id": 7, "subclass_id": 9, "level": 50} for i in control]
    (root / "static").mkdir()
    (root / "static" / "items.jsonl").write_text("\n".join(json.dumps(r) for r in meta) + "\n", encoding="utf-8")
    rng = np.random.default_rng(5)
    days = _span("2026-11-28", "2027-02-28")
    for h in HOUSES:
        rows = []
        for day in days:
            late = day >= "2026-12-20"
            for i in list(names) + control:
                b = basket.get(i)
                lift = 0.4 if (late and b == "scarce_endgame") else -0.2 if (late and b == "leveling_metal") else 0.0
                p = round(level.get((h, int(i)), 1000) * np.exp(np.log1p(lift) + rng.normal(0, 0.02)))
                rows.append({"day": day, "item": int(i), "obs": 24, "min_low": p, "mkt_avg": p, "mkt_last": p,
                             "p50_avg": p, "qty_avg": 200, "qty_max": 300, "n_avg": 20, "sold_lo": 30, "sold_hi": 40,
                             "new_qty": 30, "min_med": p, "d25_avg": 100, "hours_covered": 24.0, "sold_sure": 5})
        df = pd.DataFrame(rows).reindex(columns=DAILY_COLUMNS)
        out = root / "daily" / str(h)
        out.mkdir(parents=True)
        for month, g in df.groupby(df["day"].str[:7]):
            g.to_csv(out / f"{month}.csv", index=False, encoding="utf-8")
    return root


def _run(module, fn, *args):
    buf = io.StringIO()
    with redirect_stdout(buf):
        getattr(module, fn)(*args)
    return json.loads(buf.getvalue())


@pytest.mark.parametrize("window", ["M1", "M2", "M3"])
def test_lifecycle_scores_find_the_planted_spread(planted, monkeypatch, window):
    monkeypatch.setenv("WOWGOLD_DATA", str(planted))
    monkeypatch.setenv("WOWGOLD_CACHE", str(planted / "cache"))
    m = _load("server_lifecycle")
    out = _run(m, "score", window)
    mid, lo, hi = out["LC1_spread_pct"]
    assert 60 < mid < 90 and lo > 50, out["LC1_spread_pct"]        # +40% against -20%: log spread 0.56, +75%
    assert out["baskets"]["scarce_endgame"]["against_control_pct"][0] == pytest.approx(40, abs=5)
    assert {int(h) for h in out["LC1_spread_by_house_pct"]} == set(HOUSES)
    assert {c["good"] for c in out["calls_house_114"]} == {c[0] for c in m.CALLS}


def test_lifecycle_lc4_and_the_index_run(planted, monkeypatch):
    monkeypatch.setenv("WOWGOLD_DATA", str(planted))
    monkeypatch.setenv("WOWGOLD_CACHE", str(planted / "cache"))
    m = _load("server_lifecycle")
    out = _run(m, "score", "LC4")
    assert "raid_consumable_tag" in out["baskets"] or "raid_goods" in out["baskets"]
    ix = _run(m, "index")
    assert ix["days"][0] == "2026-12-01" and len(ix["by_house"]) == len(HOUSES)


def test_power_leveling_goods_runs_on_api_days(planted, monkeypatch):
    monkeypatch.setenv("WOWGOLD_DATA", str(planted))
    monkeypatch.setenv("WOWGOLD_CACHE", str(planted / "cache"))
    m = _load("power_leveling_goods")
    monkeypatch.setattr(m, "FULL_SCAN", 100)          # a real day lists about 7,000 goods; the planted one about 170
    monkeypatch.setattr(sys, "argv", ["power_leveling_goods.py", "--early-until", "2026-11-30", "--late-from", "2026-12-14"])
    buf = io.StringIO()
    with redirect_stdout(buf):
        m.main()
    out = json.loads(buf.getvalue())
    assert out["late"] and out["late"][0] >= "2026-12-14" and out["goods_compared"] > 0, out["days"][:5]
