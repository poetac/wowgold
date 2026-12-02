"""The calibrated-band backtest variant (research/forecast/variants/bands.py) on a small synthetic market."""

from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import numpy as np
import pandas as pd

from wowgold import backtest as bt

ROOT = Path(__file__).resolve().parents[1]


def _mod():
    p = ROOT / "research" / "forecast" / "variants" / "bands.py"
    s = importlib.util.spec_from_file_location("bands_variant_test", p)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def _market(hours: int = 72, items: int = 30, seed: int = 2) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    ts = pd.date_range(pd.Timestamp("2026-11-28T07:26Z"), periods=hours, freq="h")
    rows = []
    for i in range(items):
        lvl, sd = 1000.0 * (i + 1), (0.01 if i % 2 else 0.08)      # odd items calm, even items jumpy
        sold = 5 if i < items // 2 else 0
        for t in ts:
            lvl *= math.exp(rng.normal(0, sd))
            p = round(lvl)
            rows.append({"ts": t, "item": 100 + i, "mkt": p, "min": p, "sold_lo": sold, "sold_hi": sold,
                         "gap_h": 1.0})
    return pd.DataFrame(rows)


class _Env:
    def __init__(self):
        self.cache = {}


def test_pool_is_causal_and_bands_hold_the_median():
    m = _mod()
    df = _market()
    now = df["ts"].min() + pd.Timedelta(hours=40)
    hist = df[df["ts"] <= now]
    env = _Env()
    pool = m._pool("naive_last", hist, now, env, 1.0, 0.0, 1.0)
    assert not pool.empty
    # every pair's whole target window had been seen by `now`
    assert (pool["t_target"] + pd.Timedelta(hours=1) <= now).all()
    assert set(pool["h"].unique()) <= {0.25, 0.5, 1.0}
    fn = m.make("naive_last")
    fc = fn(hist, None, now, (0.25, 1.0, 2.0), env)
    assert {"item", "h", "median", "p10", "p90"} <= set(fc.columns)
    assert (fc["p10"] <= fc["median"]).all() and (fc["median"] <= fc["p90"]).all()
    assert (fc["band_src"] == "pool").all()
    # 2 days has no matured pairs: borrowed from 1 day, wider by sqrt(2) in log terms
    w1 = np.log(fc[fc.h == 1.0]["p90"] / fc[fc.h == 1.0]["p10"]).median()
    w2 = np.log(fc[fc.h == 2.0]["p90"] / fc[fc.h == 2.0]["p10"]).median()
    assert abs(w2 / w1 - math.sqrt(2)) < 0.05


def test_volatility_tier_separates_calm_and_jumpy_items():
    m = _mod()
    df = _market()
    now = df["ts"].max()
    env = _Env()
    fc = m.make("naive_last", by="vol", k=1.0)(df, None, now, (0.25,), env)
    w = np.log(fc["p90"] / fc["p10"])
    calm = w[(fc["item"] - 100) % 2 == 1].median()
    jumpy = w[(fc["item"] - 100) % 2 == 0].median()
    assert jumpy > 2 * calm


def test_no_history_keeps_the_base_band():
    m = _mod()
    df = _market(hours=4)
    now = df["ts"].max()
    fc = m.make("naive_last")(df, None, now, (1.0,), _Env())
    assert (fc["band_src"] == "base").all()


def test_fit_bands_shrinks_small_groups_toward_the_pool():
    m = _mod()
    rng = np.random.default_rng(0)
    n = 2000
    pool = pd.DataFrame({"h": 0.25, "r": rng.normal(0, 0.1, n), "liq": 100.0, "item": rng.integers(0, 200, n),
                         "median": 1000.0, "vol": 0.1})
    small = pd.DataFrame({"h": 0.25, "r": rng.normal(0, 1.0, 60), "liq": 0.0, "item": rng.integers(0, 3, 60),
                          "median": 1000.0, "vol": 0.1})
    q = m.fit_bands(pd.concat([pool, small]), (0.25,), None, k=30.0)
    raw_hi = np.quantile(small["r"], 0.9)
    assert q[(0.25, None, None)][1] < q[(0.25, 0, 0)][1] < raw_hi
