"""The walk-forward backtest (wowgold.backtest) on a small synthetic market: causality, targets, scores."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from wowgold import backtest as bt
from wowgold.store import HOURLY_COLUMNS


def _market(hours: int = 96, items: int = 12, seed: int = 1, start: str = "2026-11-28T07:26Z") -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    ts = pd.date_range(pd.Timestamp(start), periods=hours, freq="h")
    rows = []
    for i in range(items):
        lvl = 1000.0 * (i + 1)
        for k, t in enumerate(ts):
            lvl *= math.exp(rng.normal(0, 0.03))
            if i == items - 1 and k % 3 == 0:          # a thin item: absent most hours
                continue
            p = round(lvl)
            rows.append({"ts": t, "item": 100 + i, "n": 5, "qty": 20, "min": p, "mkt": p, "p10": p, "p25": p, "p50": p,
                         "d5": 5, "d10": 10, "d25": 20, "cost10": 10 * p, "sold_lo": 1, "sold_hi": 2, "new_qty": 1,
                         "gap_h": 1.0, "sold_sure": 0})
    return pd.DataFrame(rows)


def _write_archive(df: pd.DataFrame, d, house: int) -> None:
    out = df.copy()
    out["ts"] = out["ts"].dt.strftime(bt.TS_FORMAT)
    day = (df["ts"] - pd.Timedelta(hours=10)).dt.strftime("%Y-%m-%d")
    for k, g in out.groupby(day):
        g[[c for c in HOURLY_COLUMNS if c in g]].to_csv(d / f"h{house}_{k}.csv.gz", index=False)


def test_load_select_and_origins(tmp_path):
    df = _market()
    _write_archive(df, tmp_path, 111)
    h = bt.load_house(111, tmp_path)
    assert str(h["ts"].dt.tz) == "UTC" and len(h) == len(df)
    items = bt.select_items(h, warmup_h=24, min_presence=0.8)
    assert 111 not in items and len(items) == 11       # the thin item (2/3 of hours) is out
    assert len(bt.select_items(h, max_items=5, seed=3)) == 5
    assert bt.select_items(h, max_items=5, seed=3) == bt.select_items(h, max_items=5, seed=3)
    o = bt.origins(h, warmup_h=24, step_h=6)
    assert o[0] == h["ts"].min() + pd.Timedelta(hours=24)
    assert all((b - a) == pd.Timedelta(hours=6) for a, b in zip(o, o[1:]))
    assert bt.market_day(pd.Timestamp("2026-11-29T09:26Z")) == "2026-11-28"


def test_extension_appends_only_later_rows_of_known_items(tmp_path):
    df = _market(hours=48)
    arch = tmp_path / "arch"
    arch.mkdir()
    _write_archive(df, arch, 117)
    more = _market(hours=60)                              # overlaps the archive, then 12 more hours
    more = pd.concat([more, more.assign(item=999)])     # an item the archive does not have
    d = tmp_path / "ds" / "hourly" / "117" / "2026-11"
    d.mkdir(parents=True)
    m = more.copy()
    m["ts"] = m["ts"].dt.strftime(bt.TS_FORMAT)
    m.to_csv(d / "2026-11-30.csv", index=False)
    h = bt.load_house(117, arch, tmp_path / "ds")
    assert h["ts"].max() == more["ts"].max()
    assert 999 not in set(h["item"])
    assert not h.duplicated(["ts", "item"]).any()


def test_actuals_window_median():
    t0 = pd.Timestamp("2026-11-29T10:26Z")
    full = pd.DataFrame({"ts": [t0 - pd.Timedelta(hours=1), t0, t0 + pd.Timedelta(hours=1), t0 + pd.Timedelta(hours=2)],
                         "item": [1, 1, 1, 1], "mkt": [100, 300, 200, 9999]})
    a = bt.actuals(bt.target_matrix(full), [t0], window_h=1.0)
    assert a[(t0, 1)] == 200
    a0 = bt.actuals(bt.target_matrix(full), [t0], window_h=0.0)
    assert a0[(t0, 1)] == 300


SEEN: list = []


def spy(hist, view, now, horizons, env):
    """A forecaster that records what it was shown (for the causality test)."""
    SEEN.append((hist["ts"].max(), now, view["ts"].max() if "ts" in view else None, tuple(horizons)))
    last = hist[hist["ts"] == hist["ts"].max()].set_index("item")["mkt"]
    return pd.DataFrame([{"item": i, "h": h, "median": v, "p10": v * 0.9, "p90": v * 1.1}
                         for i, v in last.items() for h in horizons])


def test_walk_is_causal_and_scores(tmp_path):
    SEEN.clear()
    df = _market(hours=96)
    env = bt.BacktestEnv(house=111)
    bt.REGISTRY["spy"] = spy
    try:
        res = bt.run_house(111, tmp_path, horizons=(0.25, 1.0, 2.0), forecasters=["engine", "spy", "naive_med12"],
                           hourly=df, env=env, step_h=6)
    finally:
        bt.REGISTRY.pop("spy")
    assert SEEN, "the spy was never asked"
    for hist_max, now, view_ts, hz in SEEN:
        assert hist_max <= now and (view_ts is None or view_ts <= now)
        assert all(now + pd.Timedelta(days=h) <= df["ts"].max() + pd.Timedelta(hours=1) for h in hz)
    rows = res["rows"]
    assert set(rows["forecaster"]) == {"engine", "spy", "naive_med12", "naive_last"}
    assert (rows["origin"] + pd.to_timedelta(rows["h"], unit="D") <= df["ts"].max() + pd.Timedelta(hours=1)).all()
    # the spy is naive_last: identical errors, skill 0
    sc = bt.score(rows, reps=30)
    by = {(p["forecaster"], p["h"]): p for p in sc["pooled"]}
    assert by[("spy", 1.0)]["skill"] == 0 and by[("spy", 1.0)]["coverage"] is not None
    assert by[("engine", 0.25)]["n"] > 0 and "crps" in by[("engine", 0.25)]
    assert sc["by_day"] and sc["bootstrap"]
    b = [x for x in sc["bootstrap"] if x["a"] == "spy" and x["h"] == 1.0][0]
    assert b["skill"] == 0 and b["skill_ci95"][0] <= 0 <= b["skill_ci95"][1]
    md = bt.markdown({"scores": sc, "config": {"step_h": 6}, "houses": [res["info"]]})
    assert "| 1 | spy |" in md


def test_engine_takes_fractional_horizons():
    df = _market(hours=48)
    env = bt.BacktestEnv(house=111)
    now = df["ts"].max()
    view = env.build_view(df)
    fc = env.engine(view, df, now, (0.25, 0.5, 1.0))
    assert set(fc["h"]) == {0.25, 0.5, 1.0}
    assert (fc["p10"] <= fc["median"]).all() and (fc["median"] <= fc["p90"]).all()
    # wider at longer horizons, item by item
    w = fc.assign(w=np.log(fc["p90"] / fc["p10"])).pivot(index="item", columns="h", values="w")
    assert (w[1.0] >= w[0.25] - 1e-9).all()


def test_scores_known_values():
    rows = pd.DataFrame({"house": [1, 1], "origin": pd.to_datetime(["2026-11-29T10:26Z"] * 2), "day": ["2026-11-29"] * 2,
                         "item": [1, 2], "h": [1.0, 1.0], "forecaster": ["naive_last"] * 2,
                         "median": [100.0, 100.0], "p10": [90.0, 90.0], "p90": [110.0, 110.0],
                         "actual": [100.0, 200.0]})
    r = bt._errors(rows)
    assert r["e"].tolist() == pytest.approx([0.0, -math.log(2)])
    assert r["cov"].tolist() == [1.0, 0.0]
    # pinball at q=.9 for the miss: 0.9 * (log 200 - log 110)
    assert r.loc[1, "pin90"] == pytest.approx(0.9 * (math.log(200) - math.log(110)))
    s = bt._summ(r)
    assert s["coverage"] == 0.5 and s["above_p90"] == 0.5


def test_load_variant_from_file(tmp_path):
    p = tmp_path / "v.py"
    p.write_text("def f(hist, view, now, horizons, env):\n    return None\n", encoding="utf-8")
    name, fn = bt.load_variant(f"{p}:f=mine")
    assert name == "mine" and fn(None, None, None, (), None) is None
    assert bt.load_variant("wowgold.backtest:naive_last")[0] == "naive_last"


# ------------------------------------------------------------------------------------------------ GPU bootstrap
def _boot_frames(n_items=60, n_orig=30, seed=1):
    rng = np.random.default_rng(seed)
    idx = pd.MultiIndex.from_product([[111, 113], range(n_orig), range(n_items)],
                                     names=["house", "origin", "item"]).to_frame(index=False)
    idx["h"], idx["day"] = 1.0, (idx["origin"] // 12).astype(str)
    a, b = idx.copy(), idx.copy()
    a["ae"], b["ae"] = np.abs(rng.standard_t(3, len(a))) * 0.15, np.abs(rng.standard_t(3, len(b))) * 0.17
    a["crps"], b["crps"] = a["ae"] * 0.7, b["ae"] * 0.72
    a.loc[rng.random(len(a)) < 0.05, "crps"] = np.nan
    return a, b


def test_bootstrap_stays_on_numpy_unless_asked(monkeypatch):
    monkeypatch.delenv("WOWGOLD_BOOT_DEVICE", raising=False)
    assert bt._torch_device() is None


def test_gpu_bootstrap_matches_numpy(monkeypatch):
    torch = pytest.importorskip("torch")
    if not torch.cuda.is_available():
        pytest.skip("no CUDA device")
    a, b = _boot_frames()
    monkeypatch.delenv("WOWGOLD_BOOT_DEVICE", raising=False)
    cpu = bt.bootstrap_pair(a, b, reps=200, seed=3)
    monkeypatch.setenv("WOWGOLD_BOOT_DEVICE", "cuda")
    assert bt.bootstrap_pair(a, b, reps=200, seed=3) == cpu
